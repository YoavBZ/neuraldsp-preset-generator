"""brd-tame's Phase 1 runner, the built-song check (ledger `board` `phase_board_tame_trim`; the rules and the read
TMK in `learn/board_tame.py`): brd-tame on the built songs where the current route won, brda-1's 19 clean real-amp
songs and brdd-1's 13 crunch songs, from their stored searches (read only), scored through the true DI on half B.

    $MAIN -m learn.board_tame_built declare                                         # zero renders: the ledger body
    $MAIN -m learn.board_tame_built plan --data-dir ~/ndsp-presets                  # zero renders: plan.json, once
    $MAIN -u -m learn.board_tame_built run --shard k/3 --data-dir ~/ndsp-presets    # renders: trim, then score
    $MAIN -m learn.board_tame_built records --data-dir ~/ndsp-presets               # zero renders: records.json, once
    $MAIN -m learn.board_tame_built summary --data-dir ~/ndsp-presets               # zero renders: the raw numbers,
                                                                                    # only after records (N1)
    ... records.json's sha256 sealed under phase_board_tame_trim_records on origin/main, then:
    $MAIN -m learn.board_tame_built read --data-dir ~/ndsp-presets                  # zero renders: read.json, once

Every render step refuses unless origin/main's ledger holds `phase_board_tame_trim` equal to this code's declaration
(`board_tame.trim_declaration`), HEAD is on origin/main with nothing uncommitted under learn/ or scripts/ and is the
plan's commit, the renderer reports the decided render path (`phase_product_render_path`), and the stock and model data
equal plan.json's. Before each song's renders: its stored files as planned, the disk guard (15 GB) and the machine
check (no separation beside, a render slot, at most 3 render servers). Writes go under <data>/board-tame/trim/ only;
the stored runs (board-realamp/, board-dyn/crunch/) are read only.

**trim** (per song, written once to trim/<set>/<tag>/trim.json): the stored search replayed (strict), brd-model's
live-stock loudness step (4 renders), then in one renderer process primed with the answer: the answer (within
START_TOL of the record's fresh final, one rerun, else every rung falls back "reference"); then each rung in
`board_tame.RUNGS` through `board_tame_run.trim_rung` (the trim-back, the inert tidy, the fresh final, the loudness step
on the 2 live stock DIs, the level miss once, the fallback), the rungs sharing the evaluations, the fresh finals and
the loudness steps by the canonical setting. Each rung's preset, or brd-model's on a fallback, goes to presets/.

**score** (per song, written once to score.json): the seven rows (`board_tame.ROWS`) through the song's true DI with
the set's own scorer (brda-1: J0 against the amp track at the measured lag; brdd-1: J0 against the true guitar, lag 0),
fresh and primed (`board_realamp_run.render_card`), 2 renders a distinct preset. The control (the stored answer) must
reproduce its stored J0 on half B within `board_tame.SCORE_TOL`, else the song is dropped from the read and counted.
The shipped row (`board_tame_run.ship` of the stored answer: what the product ships today) is the deciding base (B1).
A song whose rungs fell back for "reference" is dropped from the deciding interval and counted (B2).

Standard library at import.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board_tame as T  # noqa: E402  (stdlib at import)
from learn import board_tame_run as TR  # noqa: E402

SCHEMA = {k: f"board-tame-built-{k}-1" for k in ("plan", "trim", "score", "records", "read", "preset")}
read = TR.read
file_sha = T.file_sha


# --- the paths and the write guard -------------------------------------------------------------------------------------------

def trim_root(data=None):
    return T.root(data) / T.TRIM_DIR


def plan_path(data=None):
    return trim_root(data) / "plan.json"


def song_dir(s, t, data=None):
    return trim_root(data) / s / t


def trim_path(s, t, data=None):
    return song_dir(s, t, data) / "trim.json"


def score_path(s, t, data=None):
    return song_dir(s, t, data) / "score.json"


def preset_path(s, t, row, data=None):
    return song_dir(s, t, data) / "presets" / f"{row}.json"


def records_path(data=None):
    return trim_root(data) / "records.json"


def read_path(data=None):
    return trim_root(data) / "read.json"


def write_refusal(p, data=None):
    """(Pure.) Every write lands under <data>/board-tame/trim/."""
    try:
        pathlib.Path(p).resolve().relative_to(trim_root(data).resolve())
    except ValueError:
        return f"{p} is outside {trim_root(data)}: refused"
    return None


def save_once(p, obj, data=None):
    why = write_refusal(p, data)
    if why:
        raise SystemExit(why)
    p = pathlib.Path(p)
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=float) + "\n")
    tmp.replace(p)
    return p


def save_same(p, doc, data=None):
    """A preset file written once, or left as it is when it already holds the same preset (by `preset_sha`): a run
    resumed after a crash finds its own files. A different preset there refuses."""
    p = pathlib.Path(p)
    if p.exists():
        if preset_sha(read(p)) != preset_sha(doc):
            raise SystemExit(f"{p} holds another preset: refused")
        return p
    return save_once(p, doc, data)


def ensure_presets(s, t, body, data=None):
    """(N2.) trim.json carries each rung's preset (written first, atomically); the preset files follow it and are
    written, or found equal, on every call, so a crash between the two resumes."""
    for row, r in body["rungs"].items():
        save_same(preset_path(s, t, row, data), r["preset"], data)


# --- the stored runs (read only) ----------------------------------------------------------------------------------------------

def stored_root(s, data=None):
    return T.data_root(data) / T.BUILT_SETS[s]["root"]


def stored_plan_path(s, data=None):
    return T.data_root(data) / T.BUILT_SETS[s]["work"] / "plan.json"


def record_path(s, t, data=None):
    return T.data_root(data) / T.BUILT_SETS[s]["work"] / "runs" / t / "search.json"


def rerun_path(s, t, data=None):
    return record_path(s, t, data).with_name("search-rerun.json")


def entry_dir(s, data=None):
    return stored_root(s, data) / "entries" / T.BUILT_SETS[s]["entry"]


def entry_preset_path(s, t, data=None):
    return entry_dir(s, data) / "presets" / f"{t}.json"


def entry_score_path(s, data=None):
    return entry_dir(s, data) / "score.json"


def model_preset_path(s, t, data=None):
    return stored_root(s, data) / "screen" / t / "model" / "preset.json"


def set_songs(s, data=None):
    """The set's songs: its stored plan's order, the songs with a carrier and a stored search."""
    plan = read(stored_plan_path(s, data))
    if plan is None:
        raise SystemExit(f"{s}: no stored plan.json")
    return [t for t in plan["order"] if (plan["songs"][t].get("carrier") and record_path(s, t, data).exists())]


def song_files(s, t, data=None):
    """The song's stored files' sha256 (what plan.json pins and each song re-checks before its renders)."""
    return {"search.json": file_sha(record_path(s, t, data)), "model_preset": file_sha(model_preset_path(s, t, data)),
            "entry_preset": file_sha(entry_preset_path(s, t, data)), "entry_score": file_sha(entry_score_path(s, data)),
            "stored_plan": file_sha(stored_plan_path(s, data))}


def preset_sha(doc):
    from learn import board as B

    return hashlib.sha256(B.preset_bytes(B.preset_doc(int(doc["select"]), doc["settings"]))).hexdigest()


def song_problems(s, t, rec, entry_preset, score_song, model_pre, stored_plan_sha, path_id):
    """(Pure.) Why song t of set s is not the stored run the plan says it is: the record (no refusal, no rerun, the
    stored plan's, the lag), the entry preset equal to the stored answer and to the score's preset, the model preset's
    class, the record's render path where it names one."""
    from learn import board_rebuild as RB

    out = []
    if rec.get("refused") or "answer" not in rec:
        out.append("the stored search refused")
        return out
    if rec.get("plan_sha256") != stored_plan_sha:
        out.append("the record is not the stored plan's")
    if rec.get("lag") != RB.LAG:
        out.append(f"the record's lag {rec.get('lag')} is not {RB.LAG}")
    if (int(entry_preset["select"]) != int(rec["answer"]["select"])
            or dict(entry_preset["settings"]) != dict(rec["answer"]["settings"])):
        out.append("the entry's preset is not the stored answer")
    if preset_sha(entry_preset) != (score_song or {}).get("preset_sha256"):
        out.append("the entry's preset is not the one its score.json scored")
    if model_pre.get("cls") != T.BUILT_SETS[s]["cls"]:
        out.append(f"brd-model's preset is {model_pre.get('cls')}, not {T.BUILT_SETS[s]['cls']}")
    if rec.get("render_path") not in (None, path_id):
        out.append(f"the record rendered on {rec.get('render_path')!r}")
    return out


# --- the guards ----------------------------------------------------------------------------------------------------------------

def declared_refusal(entry):
    """(Pure.) Why no step may run: origin/main's ledger must hold phase_board_tame_trim equal to this code's."""
    rec = (entry or {}).get(T.KEY_TRIM)
    if not isinstance(rec, dict):
        return f"origin/main's ledger has no {T.KEY_TRIM}: the declaration PR merges first"
    want = json.loads(json.dumps(T.trim_declaration()))
    diff = sorted(k for k in set(want) | set(rec) if rec.get(k) != want.get(k))
    return f"{T.KEY_TRIM} on origin/main is not this code's ({diff})" if diff else None


def guard(entry=None, code=None):
    from learn import product_parity as PP

    entry = PP.main_entry() if entry is None else entry
    why = declared_refusal(entry)
    if why:
        raise SystemExit(why)
    on, dirty, head = TR.code_state() if code is None else code
    why = TR.code_refusal(on, dirty)
    if why:
        raise SystemExit(why)
    return entry, head


def records_refusal(entry, sha):
    """(Pure.) The read waits for phase_board_tame_trim_records to hold records.json's sha256 on origin/main."""
    rec = (entry or {}).get(T.KEY_TRIM_RECORDS)
    if not isinstance(rec, dict) or not rec.get("sha256"):
        return f"origin/main's ledger has no {T.KEY_TRIM_RECORDS} sha256: seal the records first"
    if rec["sha256"] != sha:
        return f"records.json's sha256 {sha[:12]} is not {T.KEY_TRIM_RECORDS}'s {rec['sha256'][:12]}"
    return None


# --- the plan (zero renders) -------------------------------------------------------------------------------------------------

def plan_doc(data=None, entry=None, head=None, stock=None, path_id=None, sessions=None):
    """plan.json's body: per set its stored plan's and score's sha256 and per song its stored files' sha256, class, amp,
    the stored control J0 and the session; the stock and model data now; the decided render path; the code commit."""
    from learn import product_parity as PP
    from learn import product_stock as S

    want = PP.wanted_path(entry) if path_id is None else path_id
    sess = S.sessions_of(data) if sessions is None else sessions
    sets, order = {}, []
    for s in T.BUILT_SETS:
        sp = stored_plan_path(s, data)
        sc = read(entry_score_path(s, data))
        if sc is None or sc.get("held") != "B":
            raise SystemExit(f"{s}: the entry's score.json is missing or not held on half B")
        if sc.get("render_path") != want:
            raise SystemExit(f"{s}: the entry was scored on {sc.get('render_path')!r}, not {want!r}")
        songs = {}
        for t in set_songs(s, data):
            if rerun_path(s, t, data).exists():
                raise SystemExit(f"{s} {t}: a rerun record exists: not planned for")
            rec, pre = read(record_path(s, t, data)), read(model_preset_path(s, t, data))
            ep = read(entry_preset_path(s, t, data))
            bad = song_problems(s, t, rec, ep, sc["songs"].get(t), pre, file_sha(sp), want)
            if bad:
                raise SystemExit(f"{s} {t}: {bad}")
            songs[t] = {"cls": pre["cls"], "amp": pre["amp"], "files": song_files(s, t, data),
                        "control_stored": dict(sc["songs"][t]["j0_by_half"]),
                        "control_sha256": sc["songs"][t]["preset_sha256"], "session": sess.get(t)}
            order.append([s, t])
        sets[s] = {"songs": songs, "stored_plan_sha256": file_sha(sp), "entry_score_sha256": file_sha(
            entry_score_path(s, data)), **{k: T.BUILT_SETS[s][k] for k in ("cls", "entry", "work", "scorer")}}
    return {"schema": SCHEMA["plan"], "phase": T.KEY_TRIM, "sets": sets, "order": order, "render_path": want,
            "stock": S.stock_now(data) if stock is None else stock, "commit": head, "rungs": list(T.RUNGS),
            "rows": list(T.ROWS), "score_tol": T.SCORE_TOL, "level_tol_db": T.LEVEL_TOL_DB,
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}


def do_plan(data=None, entry=None, code=None):
    entry, head = guard(entry, code)
    doc = plan_doc(data, entry, head)
    save_once(plan_path(data), doc, data)
    return doc, file_sha(plan_path(data))


def the_plan(data=None):
    p = plan_path(data)
    if not p.exists():
        raise SystemExit(f"{p}: no plan (`plan` first)")
    return json.loads(p.read_text())


def song_refusal(s, t, plan, now_files, now_stock):
    """(Pure.) Why song t's stored files or the stock are not plan.json's, or None."""
    from learn import product_stock as S

    want = plan["sets"][s]["songs"][t]["files"]
    bad = sorted(f for f in set(want) | set(now_files) if want.get(f) != now_files.get(f))
    if bad:
        return f"{s} {t}: the stored files changed since the plan ({bad})"
    return S.stock_refusal(plan["stock"], now_stock)


def song_checks(s, t, plan, data=None):
    from learn import product_parity as PP
    from learn import product_stock as S

    why = song_refusal(s, t, plan, song_files(s, t, data), S.stock_now(data))
    if why:
        raise SystemExit(why)
    PP.disk_guard()
    PP.machine_check()


# --- the contexts and inputs (the stored runs' own loaders) --------------------------------------------------------------------

def set_ctx(s, data=None, log=print):
    """The stored run's context, so its own `song_inputs` loads and checks the song (zero renders)."""
    from learn import board_rebuild2_run as P2

    if s == "brda-1":
        from learn import board_realamp_run as RAR

        return RAR.make_ctx(data, log=log)
    from learn import board_dyn_page_run as PDR

    return P2.Ctx(data=data, log=log, pg=PDR.PAGE)


def song_inputs(s, t, data=None, ctx=None):
    """(part, carrier float32, the stem blanked outside half A, brd-model's doc, the stem), every hash checked by the
    stored run's own loader (`board_rebuild2_run.song_inputs`) against the stored plan."""
    from learn import board_rebuild2_run as P2

    return P2.song_inputs(ctx or set_ctx(s, data), t, read(stored_plan_path(s, data)))


def scorer(s, t, data=None):
    """The set's true-DI scorer for song t (zero renders to build): -> (the DI, judge(y) -> {"A", "B"})."""
    from learn import board as B
    from learn import board_realamp_run as RAR

    if T.BUILT_SETS[s]["scorer"] == "realamp":
        parts = RAR.card_parts(t, RAR.root(data))
        lag = int(parts["place"]["lag"])
        return parts["di"], lambda y: RAR.judge_amp(parts["amp"], y, parts["di"], lag)
    parts = B.song_parts(t, stored_root(s, data))
    return parts["di"], lambda y: B.judge_truth(parts["truth"], y, parts["di"])


# --- the counts (pure) -------------------------------------------------------------------------------------------------------

def counts(start, settings, specs, amp):
    """(Pure.) Range-end controls (N5) and EQ bands at +-12 dB of one preset against the search's start."""
    e = T.end_counts(start, settings, specs)
    return {"at_end": e["at_end"], "moved_to_end": e["moved_to_end"], "already_at_end": e["already_at_end"],
            "eq_at_12": T.eq_at_12(settings, amp)}


def rung_summary(r, start, answer, specs, amp, pre, sel):
    """(Pure.) One rung's record: its outcome, the counts after, the level lost on the carrier and the stock
    shortfall, the repairs; the preset doc (brd-model's on a fallback)."""
    from learn import board as B

    if r["result"] is None:
        doc = B.preset_doc(int(pre["select"]), pre["settings"])
    else:
        doc = B.preset_doc(int(sel), r["result"])
    last = r["passes"][-1] if r["passes"] else {}
    lv = (last.get("trim") or {}).get("level") or {}
    lost = {"before": (lv["start_lufs"] - lv["answer_lufs"]) if "answer_lufs" in lv else None,
            "after": (lv["start_lufs"] - lv["final_lufs"]) if "final_lufs" in lv else None}
    repaired = any(((p.get("trim") or {}).get("level") or {}).get("repaired") for p in r["passes"])
    return doc, {"kept": r["kept"], "fallback": r["reason"] if r["result"] is None else None,
                 "passes": r["passes"], "renders": r["renders"], "preset_sha256": preset_sha(doc),
                 "after": counts(start, doc["settings"], specs, amp), "carrier_level_lost_db": lost,
                 "stock_short_db": (last.get("level") or {}).get("short"), "repaired": bool(repaired),
                 "second_pass": len(r["passes"]) > 1,
                 "carrier_loss": (last.get("final_fresh") or {}).get("loss")}


# --- one song: the trim (renders) ----------------------------------------------------------------------------------------------

def trim_built(s, t, plan, data=None, make=None, lists=None, log=print, inputs=None):
    """One song's three rungs, written once. -> trim.json's body."""
    from learn import board as B
    from learn import board_rebuild as RB
    from learn import board_search_run as BSR
    from learn import product_rebuild as PR
    from learn import scratch_search as SS

    out = trim_path(s, t, data)
    if out.exists():
        body = read(out)
        ensure_presets(s, t, body, data)
        return body
    rec, pre = read(record_path(s, t, data)), read(model_preset_path(s, t, data))
    amp, cls = pre["amp"], pre["cls"]
    part, x32, ref, doc, stem = song_inputs(s, t, data) if inputs is None else inputs
    lists = PR.default_lists() if lists is None else lists
    rp = T.replay(rec, lists)
    judge = BSR.j0_judge(x32, ref, RB.LAG, B.SEARCH_HALF)
    canon = TR.canon_of(amp)
    answer = rec["answer"]["settings"]
    shipped = TR.ship(answer, pre)
    start, specs, bound = rec["start_settings"], rec["searched_dims"], rec["step1"]["bound"]
    sel = rec["answer"]["select"]
    mk = make or TR.path_gate(plan)
    model_level = TR.loudness(mk, pre["select"], pre["settings"], amp, cls)
    renders = model_level["renders"]
    cache, reference = {}, None
    for attempt in range(1 + TR.REFERENCE_RERUNS):
        ev = TR.Evaluator(mk, x32, sel, judge, canon, answer, cache={})
        try:
            e = ev(answer)
        finally:
            renders += ev.renders
            ev.close()
        miss = abs(T.loss(e["value"], rec["final_fresh"]["value"]))
        reference = {"value": e["value"], "stored": rec["final_fresh"]["value"], "ln": miss, "attempt": attempt}
        if miss <= SS.START_TOL:
            cache = ev.cache
            break
    else:
        cache = None
    finals, louds, rungs = {}, {}, {}
    for eps in T.RUNGS:
        if cache is None:
            r = {"result": None, "kept": "fallback", "reason": "reference", "passes": [], "renders": 0}
        else:
            r = TR.trim_rung(mk, x32, sel, judge, canon, answer, cache, shipped, start, specs, rp["path_values"], eps,
                             bound, model_level, amp, cls, finals, louds)
        renders += r["renders"]
        pdoc, summ = rung_summary(r, start, answer, specs, amp, pre, sel)
        row = T.rung_row(eps)
        rungs[row] = {"eps": eps, **summ, "preset": {**pdoc, "amp": amp, "cls": cls, "row": row,
                                                     "fallback": summ["fallback"]}}
    shipped_moves = sorted(k for k in set(answer) | set(shipped) if answer.get(k) != shipped.get(k))
    body = {"schema": SCHEMA["trim"], "set": s, "tag": t, "cls": cls, "amp": amp,
            "record": {"file": record_path(s, t, data).name, "sha256": file_sha(record_path(s, t, data))},
            "replay": {"answer_matches": rp["answer_matches"], "path_states": len(rp["path"])},
            "reference": reference, "model_level": model_level, "shipped_changes": shipped_moves,
            "before": counts(start, answer, specs, amp), "start_counts": counts(start, start, specs, amp),
            "rungs": rungs, "renders": renders, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, body, data)
    ensure_presets(s, t, body, data)
    e = rungs[T.rung_row(T.ENTRY_RUNG)]
    log(f"TRIM {s} {t}: entry {e['kept']}{' (' + e['fallback'] + ')' if e['fallback'] else ''}, carrier loss "
        f"{e['carrier_loss'] if e['carrier_loss'] is None else round(e['carrier_loss'], 4)}, stock short "
        f"{e['stock_short_db']}; {renders} renders")
    return body


# --- one song: the score (renders) ---------------------------------------------------------------------------------------------

def row_docs(s, t, trim, data=None):
    """(Zero renders.) The seven rows' preset docs, each checked: the control against the plan's stored sha256, each
    rung against trim.json; the shipped row (`board_tame_run.ship` of the stored answer, B1) and the group rows built
    from the stored answer and written once. -> ({row: doc}, {row: changed})."""
    from learn import board as B

    ensure_presets(s, t, trim, data)              # N2: a crash after trim.json, before its presets, resumes here
    rec = read(record_path(s, t, data))
    ep = read(entry_preset_path(s, t, data))
    pre = read(model_preset_path(s, t, data))
    docs = {T.CONTROL: B.preset_doc(int(ep["select"]), ep["settings"])}
    ans = rec["answer"]["settings"]
    shipped = TR.ship(ans, pre)
    docs[T.SHIPPED] = B.preset_doc(int(rec["answer"]["select"]), shipped)
    save_same(preset_path(s, t, T.SHIPPED, data), {**docs[T.SHIPPED], "amp": trim["amp"], "cls": trim["cls"],
                                                   "row": T.SHIPPED}, data)
    for eps in T.RUNGS:
        row = T.rung_row(eps)
        p = read(preset_path(s, t, row, data))
        d = B.preset_doc(int(p["select"]), p["settings"])
        if preset_sha(d) != trim["rungs"][row]["preset_sha256"]:
            raise SystemExit(f"{s} {t}: the {row} preset is not trim.json's")
        docs[row] = d
    changed = {}
    for g in T.GROUP_ROWS:
        st, ch = T.group_row(rec["answer"]["settings"], rec["start_settings"], trim["amp"], g)
        d = B.preset_doc(int(rec["answer"]["select"]), st)
        save_same(preset_path(s, t, g, data), {**d, "amp": trim["amp"], "cls": trim["cls"], "row": g, "changed": ch},
                  data)
        docs[g], changed[g] = d, ch
    changed[T.SHIPPED] = sorted(k for k in set(ans) | set(shipped) if ans.get(k) != shipped.get(k))
    return docs, changed


def score_built(s, t, plan, data=None, make=None, log=print, score_parts=None):
    """One song's seven rows through the true DI (2 renders a distinct preset), written once. -> score.json's body."""
    from learn import audibility_measure as AM
    from learn import board_realamp_run as RAR

    out = score_path(s, t, data)
    if out.exists():
        return read(out)
    trim = read(trim_path(s, t, data))
    if trim is None:
        raise SystemExit(f"{s} {t}: no trim.json")
    docs, changed = row_docs(s, t, trim, data)
    sp = plan["sets"][s]["songs"][t]
    if preset_sha(docs[T.CONTROL]) != sp["control_sha256"]:
        raise SystemExit(f"{s} {t}: the control is not the preset the stored score scored")
    di, judge = scorer(s, t, data) if score_parts is None else score_parts
    mk = make or TR.path_gate(plan)
    by_sha, rows, renders = {}, {}, 0
    for row in T.ROWS:
        sha = preset_sha(docs[row])
        if sha not in by_sha:
            y, pre_s = RAR.render_card(di, docs[row], mk)
            renders += 2
            by_sha[sha] = {"j0": dict(judge(y)), "render_sha256": AM.audio_sha(y), "preroll_s": pre_s, "row": row}
        got = by_sha[sha]
        rows[row] = {"preset_sha256": sha, "j0": got["j0"], "render_sha256": got["render_sha256"],
                     "preroll_s": got["preroll_s"], "same_as": None if got["row"] == row else got["row"],
                     **({"changed": changed[row]} if row in changed else {})}
    stored = sp["control_stored"]
    ln = {h: T.ln_of(rows[T.CONTROL]["j0"][h], stored[h]) for h in ("A", "B")}
    ok = abs(ln["B"]) <= T.SCORE_TOL
    body = {"schema": SCHEMA["score"], "set": s, "tag": t, "cls": trim["cls"], "rows": rows,
            "control": {"stored": stored, "ln": ln, "ok": ok}, "renders": renders,
            "render_path": mk.path() if hasattr(mk, "path") else None, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, body, data)
    log(f"SCORE {s} {t}: control ln {ln['B']:+.4f} ({'ok' if ok else 'DROPPED'}); {renders} renders")
    return body


def do_run(plan, shard, data=None, make=None, log=print, checks=None, lists=None):
    """One shard of the songs (plan.json's order across both sets): trim, then score. -> renders."""
    total, t0 = 0, time.time()
    for s, t in TR.mine(plan["order"], shard):
        if score_path(s, t, data).exists():
            continue
        (checks or song_checks)(s, t, plan, data)
        if not trim_path(s, t, data).exists():
            total += int(trim_built(s, t, plan, data, make=make, lists=lists, log=log)["renders"])
        total += int(score_built(s, t, plan, data, make=make, log=log)["renders"])
        log(f"  shard {shard[0]}/{shard[1]}: {total} renders in {time.time() - t0:.0f} s")
    return total


# --- the records, the summary and the read (zero renders) ---------------------------------------------------------------------

def song_records(plan, data=None):
    """Every planned song's trim.json, score.json and presets, loaded; refuses while any is missing."""
    out, miss = {}, []
    for s, t in plan["order"]:
        tr, sc = read(trim_path(s, t, data)), read(score_path(s, t, data))
        if tr is None or sc is None:
            miss.append(f"{s}/{t}")
            continue
        out[(s, t)] = (tr, sc)
    if miss:
        raise SystemExit(f"{len(miss)} songs not done: {miss[:4]}")
    return out


def record_files(plan, data=None):
    files = {}
    for s, t in plan["order"]:
        d = song_dir(s, t, data)
        for p in sorted([d / "trim.json", d / "score.json", *sorted((d / "presets").glob("*.json"))]):
            files[str(p.relative_to(trim_root(data)))] = file_sha(p)
    return files


def do_records(data=None):
    plan = the_plan(data)
    recs = song_records(plan, data)
    doc = {"schema": SCHEMA["records"], "plan_sha256": file_sha(plan_path(data)), "songs": len(recs),
           "files": record_files(plan, data), "renders": sum(int(a["renders"]) + int(b["renders"])
                                                             for a, b in recs.values()),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(records_path(data), doc, data)
    return doc, file_sha(records_path(data))


def reference_miss(tr):
    """(Pure.) A song whose rungs fell back for "reference" (B2: dropped from the deciding interval and counted)."""
    return any(r["fallback"] == "reference" for r in tr["rungs"].values())


def read_songs(plan, recs):
    """(Pure.) `board_tame.tmk_read`'s input from the records."""
    out = {}
    for (s, t), (tr, sc) in recs.items():
        out[t] = {"set": s, "cls": tr["cls"], "control_ok": bool(sc["control"]["ok"]),
                  "reference_miss": reference_miss(tr),
                  "j0": {row: sc["rows"][row]["j0"] for row in T.ROWS},
                  "carrier_loss": {row: r.get("carrier_loss") for row, r in tr["rungs"].items()}}
    return out


def summary(plan, recs):
    """(Pure.) The reported counts per class (no code): range ends and EQ bands at +-12 dB before and after, level lost
    on the carrier before and after, the live-stock shortfalls, repairs, fallbacks, kept, dropped songs, the controls,
    the renders; the drop counts first (N3: control, reference); and per song each row's ln on half B against its
    read's base (`board_tame.BASE`: the rungs against shipped, shipped and the group rows against the stored answer)
    and every row against the stored answer."""
    out = {}
    for cls in T.CLASSES:
        mine = {k: v for k, v in recs.items() if v[0]["cls"] == cls}
        if not mine:
            continue
        ctl = sorted(t for (s, t), (tr, sc) in mine.items() if not sc["control"]["ok"])
        ref = sorted(t for (s, t), (tr, sc) in mine.items() if sc["control"]["ok"] and reference_miss(tr))
        c = {"drops": {"control": len(ctl), "reference": len(ref), "deciding_songs": len(mine) - len(ctl) - len(ref)},
             "songs": len(mine), "dropped": ctl, "reference_misses": ref,
             "control_ln_B": {t: sc["control"]["ln"]["B"] for (s, t), (tr, sc) in mine.items()},
             "reference_ln": {t: tr["reference"]["ln"] for (s, t), (tr, _) in mine.items()},
             "before": {"at_end": sum(tr["before"]["at_end"] for tr, _ in mine.values()),
                        "moved_to_end": sum(tr["before"]["moved_to_end"] for tr, _ in mine.values()),
                        "eq_at_12": sum(tr["before"]["eq_at_12"] for tr, _ in mine.values()),
                        "songs_eq_at_12": sum(tr["before"]["eq_at_12"] > 0 for tr, _ in mine.values())},
             "model_stock_short_db": {t: tr["model_level"]["short"] for (s, t), (tr, _) in mine.items()},
             "renders": {"trim": sum(int(tr["renders"]) for tr, _ in mine.values()),
                         "score": sum(int(sc["renders"]) for _, sc in mine.values())},
             "rungs": {}, "ln_B": {}, "ln_B_against_stored": {}}
        for eps in T.RUNGS:
            row = T.rung_row(eps)
            rs = {t: tr["rungs"][row] for (s, t), (tr, _) in mine.items()}
            fb = {}
            for r in rs.values():
                if r["fallback"]:
                    fb[r["fallback"]] = fb.get(r["fallback"], 0) + 1
            lost = [r["carrier_level_lost_db"] for r in rs.values()]
            c["rungs"][row] = {
                "kept": {k: sum(r["kept"] == k for r in rs.values()) for k in ("trim", "search_answer", "fallback")},
                "fallbacks": fb, "repaired": sorted(t for t, r in rs.items() if r["repaired"]),
                "second_pass": sorted(t for t, r in rs.items() if r["second_pass"]),
                "after": {"at_end": sum(r["after"]["at_end"] for r in rs.values()),
                          "moved_to_end": sum(r["after"]["moved_to_end"] for r in rs.values()),
                          "eq_at_12": sum(r["after"]["eq_at_12"] for r in rs.values()),
                          "songs_eq_at_12": sum(r["after"]["eq_at_12"] > 0 for r in rs.values())},
                "carrier_level_lost_db": {"before": _mean([x["before"] for x in lost]),
                                          "after": _mean([x["after"] for x in lost])},
                "stock_short_db": {t: r["stock_short_db"] for t, r in rs.items()},
                "carrier_loss": {t: r["carrier_loss"] for t, r in rs.items()}}
        for row in T.ROWS[1:]:
            c["ln_B"][row] = {t: T.ln_of(sc["rows"][row]["j0"]["B"], sc["rows"][T.BASE[row]]["j0"]["B"])
                              for (s, t), (_, sc) in mine.items()}
            c["ln_B_against_stored"][row] = {t: T.ln_of(sc["rows"][row]["j0"]["B"], sc["rows"][T.CONTROL]["j0"]["B"])
                                             for (s, t), (_, sc) in mine.items()}
        out[cls] = c
    return out


def _mean(xs):
    xs = [x for x in xs if isinstance(x, (int, float))]
    return sum(xs) / len(xs) if xs else None


def do_summary(data=None):
    """(N1.) The raw numbers, only once records.json has fixed the record set (and every file still matches it)."""
    if not records_path(data).exists():
        raise SystemExit(f"{records_path(data)}: no records (`records` first): the numbers wait for a fixed record set")
    plan = the_plan(data)
    rd = read(records_path(data))
    if rd["files"] != record_files(plan, data):
        raise SystemExit("the records changed since records.json")
    return summary(plan, song_records(plan, data))


def do_read(data=None, entry=None):
    """TMK, once (zero renders): refuses before phase_board_tame_trim_records holds records.json's sha256 on origin/main
    and after a read; every record re-checked against records.json. -> (read.json's body, sha256)."""
    from learn import product_parity as PP

    if read_path(data).exists():
        raise SystemExit(f"{read_path(data)} exists: TMK is read once")
    entry = PP.main_entry() if entry is None else entry
    why = records_refusal(entry, file_sha(records_path(data)))
    if why:
        raise SystemExit(why)
    rd = read(records_path(data))
    plan = the_plan(data)
    if rd["plan_sha256"] != file_sha(plan_path(data)):
        raise SystemExit("records.json was made from another plan.json")
    now = record_files(plan, data)
    if now != rd["files"]:
        moved = sorted(k for k in set(now) | set(rd["files"]) if now.get(k) != rd["files"].get(k))
        raise SystemExit(f"the records changed since records.json: {moved[:4]}")
    recs = song_records(plan, data)
    sess = {t: plan["sets"][s]["songs"][t].get("session") for s, t in plan["order"]}
    outcome = T.tmk_read(read_songs(plan, recs), {t: v for t, v in sess.items() if v})
    body = {"schema": SCHEMA["read"], "phase": T.KEY_TRIM_OUTCOME, "records_sha256": file_sha(records_path(data)),
            **outcome, "summary": summary(plan, recs), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(read_path(data), body, data)
    return body, file_sha(read_path(data))


# --- the command line ----------------------------------------------------------------------------------------------------------

def plan_commit_refusal(plan, head):
    return TR.plan_commit_refusal(plan, head)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_tame_built", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("declare")
    for name in ("plan", "run", "summary", "records", "read"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(T.data_root()))
        if name == "run":
            p.add_argument("--shard", type=TR.shard, default=(0, 1))
    a = ap.parse_args(argv)
    log = (lambda m: print(m, flush=True))
    if a.cmd == "declare":
        print(json.dumps({T.KEY_TRIM: T.trim_declaration()}, indent=1, ensure_ascii=False))
        return
    if a.cmd == "plan":
        doc, sha = do_plan(a.data_dir)
        per_set = ", ".join(f"{s} {len(v['songs'])}" for s, v in doc["sets"].items())
        print(f"PLAN DONE: {len(doc['order'])} songs ({per_set}); plan.json sha256 {sha}")
    elif a.cmd == "run":
        entry, head = guard()
        plan = the_plan(a.data_dir)
        why = plan_commit_refusal(plan, head)
        if why:
            raise SystemExit(why)
        n = do_run(plan, a.shard, a.data_dir, log=log)
        print(f"RUN DONE {a.shard[0]}/{a.shard[1]}: {n} renders")
    elif a.cmd == "summary":
        print(json.dumps(do_summary(a.data_dir), indent=1, default=float))
    elif a.cmd == "records":
        doc, sha = do_records(a.data_dir)
        print(f"RECORDS DONE: {doc['songs']} songs, {len(doc['files'])} files, {doc['renders']} renders; for "
              f"{T.KEY_TRIM_RECORDS}: sha256 {sha}")
    elif a.cmd == "read":
        body, sha = do_read(a.data_dir)
        for cls, c in body["classes"].items():
            e = c["reads"][T.rung_row(T.ENTRY_RUNG)]["read"]
            print(f"TMK {cls}: {c['entry_code']} (n {e['n']}, mean {e['mean']}, 90% [{e['lo90']}, {e['hi90']}]); "
                  f"low rung {c['low_code']}; action {c['action']}: {c['then']}")
        print(f"for {T.KEY_TRIM_OUTCOME}: read.json sha256 {sha}")


if __name__ == "__main__":
    main()
