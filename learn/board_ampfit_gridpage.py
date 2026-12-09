"""brd-ampfit's grid page brdg-1 (the brd-ampfit plan's review B4; ledger `board` `phase_board_ampfit`, its
`grid_page` block; the rules in `learn/board_ampfit.py`). On AFG-thin, AFG-lean or AFG-open, and only with the user's
yes: the grid's changed-amp songs, heard. brd-ampfit (own-value, frozen before the grid) against the product live at
the draw, both through each song's true DI in its backing, one card a song in the regular layout. The grid already
holds both presets, so the page costs only card renders.

    $MAIN -m learn.board_ampfit_gridpage draw --user-yes "WORDS" [--dry-run] --data-dir ~/ndsp-presets   # seal _gridpage_draw
    $MAIN -m learn.board_ampfit_gridpage copy --data-dir ~/ndsp-presets       # the songs' files, zero renders
    $MAIN -m learn.board_ampfit_gridpage entries --data-dir ~/ndsp-presets    # both entries; seal _gridpage_entries
    $MAIN -u -m learn.board_ampfit_gridpage cards --shard k/3 --data-dir ~/ndsp-presets   # 2 a letter (+4 a built song)
    $MAIN -m learn.board_ampfit_gridpage page --data-dir ~/ndsp-presets       # seal phase_board_read_brdg-1, publish
    $MAIN -m learn.board_ampfit_gridpage read --answers FILE | --stopped --data-dir ~/ndsp-presets
    $MAIN -m learn.board_ampfit_gridpage outcome --data-dir ~/ndsp-presets    # for phase_board_read_brdg-1_outcome

The songs are copied from brdd-1's and brda-1's roots (read only; each copy checked against its build record) to
<data>/board-ampfit/gridpage/, where the entries, controls and clips live; the key, the page and the read under the
board root's reads/brdg-1. Every seal is read from origin/main's ledger. Standard library at import.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import shutil
import sys
import time

from learn import board as B
from learn import board_ampfit as A
from learn import board_ampfit_run as RUN
from learn import product_parity as PP
from learn import product_parity_crunch as PC
from learn import product_stock as S

SCHEMA = {k: f"board-ampfit-gridpage-{k}-1" for k in ("draw", "copy", "entries", "read")}
KINDS = {"crunch": "built", "clean": "realamp"}         # brdd-1's built crunch songs, brda-1's real-amp clean songs
ABOUT = {A.ENTRY: ("brd-ampfit on the grid's changed-amp songs: the product's preset with the amp own-value names "
                   "(each amp searched through the song's own carrier, product_rebuild.do_search unchanged), as the "
                   "product writes it"),
         A.OPP_PROD: "the product's preset at 0.7.133 (the sealed parity folder's route with brd-model's gate)",
         A.OPP_OPEN: "the product's preset on the swap's stock (its S3 folder's route with brd-model's gate)"}


# --- paths ------------------------------------------------------------------------------------------------------------------

def gp_root(data=None):
    return RUN.root(data) / "gridpage"


def draw_path(data=None):
    return gp_root(data) / "draw.json"


def copy_path(data=None):
    return gp_root(data) / "copy.json"


def entries_path(data=None):
    return gp_root(data) / "entries.json"


def source_root(cls, data=None):
    """The song's own root: brdd-1's for the crunch songs, brda-1's for the clean real-amp songs."""
    from learn import board_realamp_run as RAR

    return PC.dyn_root(data) if cls == "crunch" else RAR.root(data)


def _entry(entry):
    return PP.main_entry() if entry is None else entry


# --- the draw (zero renders) -----------------------------------------------------------------------------------------------

def draw_refusal(outcome, live, user_yes):
    """(Pure.) Why the grid page may not be drawn, or None: the grid's sealed cell offers it to the user (B4), the user
    said yes, and the live opponent has a read in the outcome."""
    if outcome.get("code") not in A.AFG_TO_USER:
        return f"the grid reads {outcome.get('code')}: the grid page is offered only on {list(A.AFG_TO_USER)}"
    if not (isinstance(user_yes, str) and user_yes.strip()):
        return "the grid page needs the user's yes (B4): pass --user-yes with the user's words"
    if live not in (outcome.get("pickers") or {}):
        return f"the grid's outcome has no read against {live}"
    return None


def opponent_changed(outcome, live):
    """(Pure.) N-e: the grid's cell was read against `outcome["live"]`; when the live product at the draw is the other
    opponent, the page reads that one (its own picker row in the same grid) and the draw records the change. -> None, or
    {"outcome": ..., "draw": ..., "note": ...}."""
    if outcome.get("live") in (None, live):
        return None
    return {"outcome": outcome.get("live"), "draw": live,
            "note": (f"the AFG cell {outcome.get('code')} was read against {outcome.get('live')}; the page plays "
                     f"against {live}, the product live at the draw, with own-value's picks against it from the same "
                     "grid (beside in the outcome)")}


def draw_songs(outcome, plan, live):
    """(Pure.) The page's songs: own-value's changed-amp songs against the live opponent, every one a two-letter card
    (no one-letter cards), with the amps, the class, the kind and the session."""
    r = outcome["pickers"][live][A.PRIMARY]
    opp_amp = {t: plan["songs"][t]["amp_old"] for t in plan["routed"]} if live == A.OPP_PROD else None
    out = []
    for t in r["changed"]:
        s = plan["songs"][t]
        out.append({"tag": t, "cls": s["cls"], "kind": KINDS[s["cls"]], "amp": r["picks"][t],
                    "opp_amp": opp_amp[t] if opp_amp else None, "session": s.get("session")})
    return out


def _sha_or_none(p):
    return RUN.file_sha(p) if p.exists() else None


def do_draw(user_yes, data=None, entry=None, dry_run=False, outcome=None, plan=None):
    """draw.json, once (zero renders): the grid's sealed outcome and plan, the live opponent now, the user's words,
    the songs, the page's stock base (B4: one stock). -> (doc, sha256 or None)."""
    entry = _entry(entry)
    plan = plan or RUN.the_plan(data, entry)
    outcome = outcome or S.sealed_doc(RUN.outcome_path(data), A.KEY_OUTCOME, entry)
    live = RUN.live_opponent(entry)
    why = draw_refusal(outcome, live, user_yes)
    if why:
        raise SystemExit(why)
    songs = draw_songs(outcome, plan, live)
    if live == A.OPP_OPEN:
        amps = RUN.open_amps(data, entry)
        for s in songs:
            s["opp_amp"] = amps.get(s["tag"])
    if not songs:
        raise SystemExit("no changed-amp song against the live opponent: no page")
    base = S.old_stock_record(data) if live == A.OPP_PROD else S.stock_now(data)
    doc = {"schema": SCHEMA["draw"], "phase": A.KEY_GRIDPAGE_DRAW, "read": A.READ_GRID, "first": A.ENTRY,
           "second": live, "grid_code": outcome["code"], "picker": A.PRIMARY, "songs": songs,
           "user_yes": {"said": user_yes.strip(), "time": time.strftime("%Y-%m-%d %H:%M:%S")},
           "outcome_live": outcome.get("live"), "opponent_changed": opponent_changed(outcome, live),
           "stock_base": base, "plan_sha256": _sha_or_none(RUN.plan_path(data)),
           "outcome_sha256": _sha_or_none(RUN.outcome_path(data)), "caveats": A.declaration()["grid_page"]["caveats"],
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    if dry_run:
        return doc, None
    RUN.save_once(draw_path(data), doc, data)
    return doc, RUN.file_sha(draw_path(data))


def sealed_draw(data=None, entry=None):
    doc = S.sealed_doc(draw_path(data), A.KEY_GRIDPAGE_DRAW, _entry(entry))
    if RUN.live_opponent(_entry(entry)) != doc["second"]:
        raise SystemExit(f"the live product is no longer {doc['second']}: the page's draw is void; draw again")
    return doc


# --- the songs' files (zero renders) ---------------------------------------------------------------------------------------

def files_refusal(t, cls, root):
    """Why a song's files under `root` are not its build's, or None (brdd-1's or brda-1's rule)."""
    from learn import board_build as BB
    from learn import board_realamp_run as RAR

    return BB.song_files_refusal(t, root) if cls == "crunch" else RAR.song_files_refusal(t, root)


def copy_song(t, cls, src, dst, data=None):
    """Song t's songs/<tag>/ and truth/<tag>/ files from `src` to `dst`, never overwritten, each copy's set checked
    against the build record (`files_refusal`) before and after. -> {relative file: sha256}."""
    why = files_refusal(t, cls, src)
    if why:
        raise SystemExit(f"the source: {why}")
    got = {}
    for d in (B.song_dir(t, src), B.truth_dir(t, src)):
        rel = d.relative_to(src)
        for f in sorted(d.iterdir()):
            if not f.is_file():
                continue
            out = dst / rel / f.name
            RUN._guard(out, data)
            out.parent.mkdir(parents=True, exist_ok=True)
            if not out.exists():
                shutil.copy2(f, out)
            if RUN.file_sha(out) != RUN.file_sha(f):
                raise SystemExit(f"{t}: the copy of {rel / f.name} is not the source's")
            got[(rel / f.name).as_posix()] = RUN.file_sha(out)
    why = files_refusal(t, cls, dst)
    if why:
        raise SystemExit(f"the copy: {why}")
    return got


def do_copy(data=None, entry=None):
    """Every page song's files under the page root, then copy.json once. -> the doc."""
    draw = sealed_draw(data, entry)
    if copy_path(data).exists():
        raise SystemExit(f"{copy_path(data)} exists: written once")
    files = {s["tag"]: copy_song(s["tag"], s["cls"], source_root(s["cls"], data), gp_root(data), data)
             for s in draw["songs"]}
    return RUN.save_once(copy_path(data), {"schema": SCHEMA["copy"], "files": files,
                                           "draw_sha256": RUN.file_sha(draw_path(data)),
                                           "time": time.strftime("%Y-%m-%d %H:%M:%S")}, data)


# --- the entries (zero renders) -------------------------------------------------------------------------------------------

def regain(doc, amp, cls, table, lufs, g0):
    """(Pure apart from `loudness_step`.) A preset at the output gain another stock's loudness step gives its amp
    (`loudness_step.matched_gain` on that stock's table and renders, from the model's own gain g0)."""
    from learn import loudness_step as L

    gain, _, _ = L.matched_gain(g0, table[amp][cls], lufs[amp])
    return {**doc, "settings": L.with_output(doc["settings"], gain)}


def page_docs(draw, plan, data=None):
    """{name: {tag: board preset}}: brd-ampfit's on own-value's amp (`board_ampfit_run.amp_doc`), the live product's
    own; on the swap's stock (its entry live) brd-ampfit's preset takes that stock's output gain (one stock a page)."""
    first, second = draw["first"], draw["second"]
    docs = {first: {}, second: {}}
    if second == A.OPP_OPEN:
        answers = S.the_answers(data)
        name = S.scored_set(answers)
        splan = S.the_plan(data)
        kinds = S.kinds_for(name, splan, answers, data)
        table = (read_json(S.work_root(name, data) / "s-table.json") or {}).get("table")
        if table is None:
            raise SystemExit(f"no s-table for {name}")
    for s in draw["songs"]:
        t, cls = s["tag"], s["cls"]
        doc = RUN.amp_doc(t, s["amp"], plan, data)
        if doc is None:
            raise SystemExit(f"{t}: own-value's amp {s['amp']} has no searched preset: stop and audit")
        if second == A.OPP_PROD:
            docs[second][t] = S.old_doc(t, cls, data)
        else:
            row = answers["rows"][name][t]
            docs[second][t] = S.new_doc(name, t, cls, kinds[t], row, data)
            ans = read_json(S.sealed_work(t, cls, data) / "answers.json")
            rec = read_json(S.work(name, t, data) / "renders.json")
            g0 = float(ans["answers"][s["amp"]]["settings"]["parameters/outputGain"])
            doc = regain(doc, s["amp"], cls, table, rec["lufs"], g0)
        docs[first][t] = doc
    return docs


def read_json(p):
    return RUN.read(p)


def stock_records(draw, plan, data=None):
    """B4's one stock: {letter set: its stock record}. Against brd-prod: brd-ampfit's letters carry the grid's plan
    record (its starts take the sealed stock renders' gains) and brd-prod's the 0.7.133 record. Against the swap's
    entry: both carry the stock live now (brd-ampfit's re-gained to it; the swap's adopted presets on it)."""
    if draw["second"] == A.OPP_PROD:
        return {draw["first"]: plan["stock"], draw["second"]: S.old_stock_record(data)}
    now = S.stock_now(data)
    return {draw["first"]: now, draw["second"]: now}


def page_board(songs):
    """(Pure.) A board dict over the page's songs for `board.write_entry` (open; kind "built": every song has a true DI
    and a stored guitar; the clean ones are brda-1's real-amp songs, read apart as the clean row)."""
    return {"songs": [{"tag": s["tag"], "kind": "built", "status": "open", "class": s["cls"]}
                      for s in sorted(songs, key=lambda x: x["tag"])]}


def do_entries(data=None, entry=None, log=print, docs=None, commit=None):
    """Both entries under the page root, written once, and entries.json (zero renders): one stock for every song
    (`product_stock.mixed_stock_refusal` against the draw's base). -> the doc."""
    entry = _entry(entry)
    draw = sealed_draw(data, entry)
    if not copy_path(data).exists():
        raise SystemExit("the songs are not copied (`copy` first)")
    if entries_path(data).exists():
        raise SystemExit(f"{entries_path(data)} exists: written once")
    plan = RUN.the_plan(data, entry)
    why = S.mixed_stock_refusal(stock_records(draw, plan, data), draw["stock_base"])
    if why:
        raise SystemExit(why)
    docs = docs or page_docs(draw, plan, data)
    for name, d in docs.items():
        for t, doc in d.items():
            on = B.time_effects_on(doc["settings"])
            if on:
                raise SystemExit(f"{name} {t}: time effects on {on}: stop")
    same = sorted(t for t in docs[draw["first"]] if B.preset_bytes(docs[draw["first"]][t]) ==
                  B.preset_bytes(docs[draw["second"]][t]))
    if same:
        raise SystemExit(f"{same}: the two letters are one preset on a changed-amp song: stop and audit")
    board = page_board(draw["songs"])
    commit = commit or B.head_commit()
    out = {}
    for name in (draw["first"], draw["second"]):
        e, sha = B.write_entry(name, {t: B.preset_doc(d["select"], d["settings"]) for t, d in docs[name].items()},
                               ABOUT[name], commit, "all", name == A.ENTRY, board, gp_root(data))
        out[name] = {"presets_sha256": e["presets_sha256"], "sha256": sha}
    doc = RUN.save_once(entries_path(data), {"schema": SCHEMA["entries"], "entries": out,
                                             "songs": [s["tag"] for s in draw["songs"]],
                                             "draw_sha256": RUN.file_sha(draw_path(data)),
                                             "time": time.strftime("%Y-%m-%d %H:%M:%S")}, data)
    log(f"for the ledger's {A.KEY_GRIDPAGE_ENTRIES}: "
        f"{json.dumps({'sha256': RUN.file_sha(entries_path(data)), 'entries': out})}")
    return doc


def entries_sealed(data=None, entry=None):
    """entries.json sealed on origin/main and both entries the ones it names. -> {name: {tag: doc}}."""
    entry = _entry(entry)
    ent = S.sealed_doc(entries_path(data), A.KEY_GRIDPAGE_ENTRIES, entry)
    docs = {}
    for name, want in ent["entries"].items():
        e, sha, d = B.load_entry(name, gp_root(data))
        if {"presets_sha256": e["presets_sha256"], "sha256": sha} != want:
            raise SystemExit(f"{name}: entries.json names another entry")
        docs[name] = d
    return docs


# --- the cards (renders) ----------------------------------------------------------------------------------------------------

def render_letter(name, t, cls, doc, want, data=None):
    """One letter (2 renders): crunch by `board.render_song` on the page root (its truth control first, 4 renders
    once), clean by brda-1's `card_song`; both on the sealed render path. -> the clip record."""
    from learn import board_realamp_run as RAR
    from learn import cc_build as CB

    if cls == "crunch":
        with PC.on_path(want):
            return B.render_song(name, t, doc, gp_root(data))
    return RAR.card_song(name, t, doc, gp_root(data), RAR.PathGate(CB.new_renderer, want))


def do_cards(data=None, shard=(0, 1), entry=None, log=print, render=None):
    """One shard of the letters: every page song, both entries, under the sealed entries and one stock. -> renders."""
    entry = _entry(entry)
    draw = sealed_draw(data, entry)
    docs = entries_sealed(data, entry)
    plan = RUN.the_plan(data, entry)
    render = render or (lambda name, t, cls, doc: render_letter(name, t, cls, doc, plan["render_path"], data))
    total = 0
    for s in PP.mine(draw["songs"], shard):
        for name in (draw["first"], draw["second"]):
            if B.clip_paths(name, s["tag"], gp_root(data))[2].exists():
                continue
            why = S.stock_refusal(draw["stock_base"], S.stock_now(data)) if draw["second"] == A.OPP_OPEN else None
            if why:
                raise SystemExit(why)
            PP.disk_guard()
            PP.machine_check()
            rec = render(name, s["tag"], s["cls"], docs[name][s["tag"]])
            total += int(rec.get("renders") or 0)
            log(f"{name} {s['tag']}: J0 A {rec['j0']['A']:.4f} B {rec['j0']['B']:.4f}")
    return total


# --- the page (zero renders) -------------------------------------------------------------------------------------------------

def leak_words(draw):
    """(Pure.) What the page may not show beyond the board's words: the tags, the sessions, the entry names."""
    words = {A.ENTRY, draw["second"]}
    for s in draw["songs"]:
        words |= {str(s.get("tag") or ""), str(s.get("session") or "")}
    return {w for w in words if len(w) > 2}


def page_songs(draw):
    return [{"tag": s["tag"], "kind": "built", "class": s["cls"], "status": "open"} for s in draw["songs"]]


def do_page(data=None, entry=None, build=None, board=None):
    """brdg-1's page (`board_page.build_read_page`, the regular layout): every page song once, two repeats, blind
    letters, ties allowed. Refused before every letter is rendered or on unsealed entries."""
    from learn import board_page as P

    entry = _entry(entry)
    draw = sealed_draw(data, entry)
    entries_sealed(data, entry)
    miss = [(n, s["tag"]) for s in draw["songs"] for n in (draw["first"], draw["second"])
            if not B.clip_paths(n, s["tag"], gp_root(data))[2].exists()]
    if miss:
        raise SystemExit(f"letters not rendered: {miss[:3]} ({len(miss)})")
    broot = B.board_root(data)
    board = board if board is not None else B.load_board(broot)
    songs = page_songs(draw)
    roots = {s["tag"]: gp_root(data) for s in songs}
    extra = {"draw_sha256": RUN.file_sha(draw_path(data)), "entries_sha256": RUN.file_sha(entries_path(data)),
             "page_root": f"{A.ROOT_DIR}/gridpage", "grid_code": draw["grid_code"], "picker": draw["picker"]}
    (build or P.build_read_page)(None, A.READ_GRID, draw["first"], draw["second"], songs, board, broot, roots=roots,
                                 words=leak_words(draw), extra=extra)
    return json.loads(B.key_path(A.READ_GRID, broot).read_text())


# --- the read (zero renders) ---------------------------------------------------------------------------------------------------

def j0s_of(draw, data=None):
    """{tag: {"j0": {first: J0 B, second: J0 B}, "by_half": {...}}} from the clip records (beside only)."""
    out = {}
    for s in draw["songs"]:
        recs = {n: RUN.read(B.clip_paths(n, s["tag"], gp_root(data))[2]) for n in (draw["first"], draw["second"])}
        if any(r is None for r in recs.values()):
            continue
        out[s["tag"]] = {"j0": {n: r["j0"]["B"] for n, r in recs.items()},
                         "by_half": {h: {n: r["j0"][h] for n, r in recs.items()} for h in ("A", "B")}}
    return out


def grid_read(cards, n_first, first, second, sessions=None, stopped=False, sim_draws=B.POWER_DRAWS):
    """(Pure apart from the interval helpers and the power simulation.) brdg-1's coded cell (BRDG_TABLE) and its rows:
    the all row decides (90%, songs the clusters); beside, never deciding: by class (clean: the leak-free real-amp
    songs; crunch: the built songs, B7's home ground), clustered by backing session, the power when not known."""
    from learn import board_rebuild2 as R2

    if stopped:
        code = A.page_code(A.BRDG_TABLE, stopped=True)
        return {"code": code, "then": A.cell(A.BRDG_TABLE, code)["then"], "stopped": True}
    got, need = B.answered(cards), B.min_read(n_first)
    rows = B.read_rows(cards, first, second)
    row = rows["all"] or {}
    read = got >= need
    code = A.page_code(A.BRDG_TABLE, read=read, reading=row.get("reading") or B.NOT_KNOWN)
    out = {"code": code, "then": A.cell(A.BRDG_TABLE, code)["then"], "answered": got, "min_read": need,
           "first_hearings": n_first, "cant_judge": B.cant_judge(cards), "unanswered": B.unanswered(cards),
           "rows": rows, "interval": "90%",
           "beside": {"leak_free_clean_realamp": rows.get("clean"), "built_crunch_home_ground": rows.get("crunch"),
                      "clustered_by_session": R2.cluster_row(cards, sessions or {}, (first, second)) if sessions
                      else None, "home_ground": A.HOME_GROUND}}
    if read and code == "BRDG-unknown" and sim_draws:
        out["power"] = B.not_heard_power(rows["all"], draws=sim_draws)
    return out


def do_read(data=None, answers_file=None, stopped=False, entry=None, sim_draws=B.POWER_DRAWS):
    """brdg-1's read, once: the coded cell (BRDG_TABLE). --stopped: a technical stop (BRDG-void). -> read.json."""
    from learn import board_page as P

    entry = _entry(entry)
    rid, broot = A.READ_GRID, B.board_root(data)
    rj = B.read_json(rid, broot)
    if rj.exists():
        raise SystemExit(f"{rid}: read.json exists: a page is read once")
    draw = S.sealed_doc(draw_path(data), A.KEY_GRIDPAGE_DRAW, entry)
    if stopped:
        out = {"read": rid, "first": draw["first"], "second": draw["second"], **grid_read([], 0, draw["first"],
                                                                                          draw["second"], stopped=True),
               "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    else:
        kp = B.key_path(rid, broot)
        if not kp.exists():
            raise SystemExit(f"{rid}: no key")
        why = B.read_once_refusal(B.read_log(broot), rid)
        if why:
            raise SystemExit(why)
        B.require_seal(P.seal_key(rid), kp, entry=entry)
        key = json.loads(kp.read_text())
        from learn import ear_eat as EE      # numpy (bakeoff_render): the answers path only

        raw = pathlib.Path(answers_file).read_text()
        ex = EE.stored_answers(raw)
        if ex.get("build") != key["build"]:
            raise SystemExit(f"{answers_file}: build {ex.get('build')}, this page's is {key['build']}")
        answers = ex.get("answers") or {}
        cards = P.read_cards(key, answers, j0s_of(draw, data))
        n_first = P.first_hearings(key["items"])
        got, need = B.answered(cards), B.min_read(n_first)
        if got < need:
            B.append_read({"read": rid, "event": "void", "first": key["first"], "second": key["second"],
                           "key_sha256": B.file_sha(kp), "answered": got, "first_hearings": n_first}, broot)
            raise SystemExit(f"BRDG-void ({rid}): {got} of {n_first} first hearings answered, under {need}: finish "
                             "the page")
        sessions = {s["tag"]: s.get("session") for s in draw["songs"] if s.get("session")}
        B.answers_path(rid, broot).write_text(raw)
        out = {"read": rid, "first": key["first"], "second": key["second"], "build": key["build"],
               **grid_read(cards, n_first, key["first"], key["second"], sessions, sim_draws=sim_draws),
               "key_sha256": B.file_sha(kp), "answers_sha256": B.file_sha(B.answers_path(rid, broot)),
               "device": answers.get("device"), "repeats": P.repeats_agree(key, answers),
               "caveats": draw.get("caveats"), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    rj.parent.mkdir(parents=True, exist_ok=True)
    rj.write_text(json.dumps(out, indent=1, default=str) + "\n")
    B.append_read({"read": rid, "event": "read", "first": out["first"], "second": out["second"], "code": out["code"]},
                  broot)
    return out


def outcome_lines(r, read_sha):
    """(Pure.) brdg-1's outcome: the cell, the deciding row, the rows beside, the caveats, the ledger's record."""
    from learn import board_page as P

    out = [f"{r['code']}: {A.cell(A.BRDG_TABLE, r['code'])['when']}", f"  -> {r['then']}"]
    rows = r.get("rows")
    if rows:
        out += ["rows (the all row decides, 90%; the rest beside, never deciding):", P._row_line("all", rows.get("all")),
                P._row_line("clean (leak-free, real-amp)", rows.get("clean")),
                P._row_line("crunch (built, home ground)", rows.get("crunch"))]
        cs = (r.get("beside") or {}).get("clustered_by_session")
        if cs:
            out.append(f"  clustered by backing session: share {cs.get('share')} (90% {cs.get('lo90')} to "
                       f"{cs.get('hi90')}); {cs.get('reading')}")
        out.append(f"answered {r.get('answered')} of {r.get('first_hearings')} first hearings (needed "
                   f"{r.get('min_read')}); can't-judge {r.get('cant_judge')}")
        if r.get("power"):
            out.append(f"power: {json.dumps(r['power'], default=str)}")
    if r.get("caveats"):
        out.append(f"caveats: {r['caveats']}")
    out.append(f"for the ledger's {B.READ_KEY_PREFIX}{A.READ_GRID}_outcome: "
               f"{json.dumps({'code': r['code'], 'read_sha256': read_sha})}")
    return out


# --- the command line -------------------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_ampfit_gridpage", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("draw", "copy", "entries", "cards", "page", "read", "outcome"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        if name == "draw":
            p.add_argument("--user-yes", required=True)
            p.add_argument("--dry-run", action="store_true")
        if name == "cards":
            p.add_argument("--shard", type=PP.parse_shard, default=(0, 1))
        if name == "read":
            g = p.add_mutually_exclusive_group(required=True)
            g.add_argument("--answers")
            g.add_argument("--stopped", action="store_true")
    a = ap.parse_args(argv)
    log = lambda m: print(m, flush=True)            # noqa: E731
    if a.cmd == "draw":
        doc, sha = do_draw(a.user_yes, a.data_dir, dry_run=a.dry_run)
        print(f"BRDG DRAW: {len(doc['songs'])} songs against {doc['second']} (grid {doc['grid_code']})"
              + ("; dry run" if a.dry_run else ""))
        if sha:
            print(f"for the ledger's {A.KEY_GRIDPAGE_DRAW}: "
                  f"{json.dumps({'sha256': sha, 'songs': len(doc['songs']), 'second': doc['second']})}")
    elif a.cmd == "copy":
        doc = do_copy(a.data_dir)
        print(f"BRDG COPY: {len(doc['files'])} songs")
    elif a.cmd == "entries":
        do_entries(a.data_dir, log=log)
    elif a.cmd == "cards":
        print(f"BRDG CARDS {a.shard[0]}/{a.shard[1]}: {do_cards(a.data_dir, a.shard, log=log)} renders")
    elif a.cmd == "page":
        key = do_page(a.data_dir)
        print(f"BRDG PAGE: {len(key['items'])} cards")
    elif a.cmd == "read":
        r = do_read(a.data_dir, a.answers, a.stopped)
        print(f"BRDG READ: {r['code']}")
    elif a.cmd == "outcome":
        rj = B.read_json(A.READ_GRID, B.board_root(a.data_dir))
        if not rj.exists():
            raise SystemExit(f"{A.READ_GRID} is not read yet")
        print("\n".join(outcome_lines(json.loads(rj.read_text()), B.file_sha(rj))))


if __name__ == "__main__":
    sys.exit(main())
