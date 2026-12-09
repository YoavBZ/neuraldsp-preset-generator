"""brd-ampfit's runner, U1 (ledger `board` `phase_board_ampfit`; the rules in `learn/board_ampfit.py`): ampfit-n3 and
the grid on the 26 sealed parity songs (21 routed), every amp searched with `product_rebuild.do_search` unchanged.

    $MAIN -m learn.board_ampfit_run tables | declare                                 # zero renders
    $MAIN -m learn.board_ampfit_run n3 --data-dir ~/ndsp-presets                     # zero renders, after the swap's
                                                                                     # sealed S3 outcome; seal _n3
    $MAIN -m learn.board_ampfit_run plan [--dry-run] --data-dir ~/ndsp-presets       # zero renders; seal _plan (hash PR)
    $MAIN -u -m learn.board_ampfit_run search --shard k/3 --data-dir ~/ndsp-presets  # 2 searches a routed song (~264)
    $MAIN -u -m learn.board_ampfit_run feat --shard k/3 --data-dir ~/ndsp-presets    # 3 renders a routed song
    $MAIN -u -m learn.board_ampfit_run cards --shard k/3 --data-dir ~/ndsp-presets   # 2 a searched preset; control 4
    $TORCH -m learn.board_ampfit_run outcome [--no-feat] --data-dir ~/ndsp-presets   # own-feat (torch; refused else); AFG
    $MAIN -m learn.board_ampfit_run manifest-check --data-dir ~/ndsp-presets         # the sealed folders unchanged

Every write goes under <data>/board-ampfit/ (guarded); the sealed parity folders are only read, and their sha256
manifest is taken at `plan` and checked at the outcome. The stock and model data (`product_stock.stock_now`) are
recorded at `plan` and checked before every search and card: a change stops the run (AFG-stopped). No run marker is
written (it would sit under product-stock/); the swap's live check sees these runs in the process table
(`learn.board_*`). Standard library at import.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import shutil
import sys
import time

from learn import board_ampfit as A
from learn import product_parity as PP
from learn import product_parity_crunch as PC
from learn import product_stock as S

SCHEMA = {k: f"board-ampfit-{k}-1" for k in ("plan", "n3", "feat", "cards", "outcome")}
CHECKPOINTS = {"at50": "50", "at100": "100"}           # the search record's checkpoints (N2's pickers)
ROUTE_HASHES = ("stem", "di", "carrier", "net", "average")   # every search input but the start
FEAT_RENDERS = len(A.AMPS)


# --- paths and guarded writes ----------------------------------------------------------------------------------------------

def data_root(data=None):
    return pathlib.Path(data or "~/ndsp-presets").expanduser()


def root(data=None):
    return data_root(data) / A.ROOT_DIR


def grid_root(data=None):
    return root(data) / "grid"


def song_root(t, data=None):
    return grid_root(data) / t


def amp_dir(t, amp, data=None):
    return song_root(t, data) / amp


def plan_path(data=None):
    return grid_root(data) / "plan.json"


def manifest_path(data=None):
    return grid_root(data) / "sealed-manifest.json"


def card_path(t, data=None):
    """Song t's cards (F1): one file a song, written only by the shard that holds the song, so parallel shards never
    share a file; `cards_of` merges them for the outcome."""
    return song_root(t, data) / "cards.json"


def outcome_path(data=None):
    return grid_root(data) / "outcome.json"


def n3_path(data=None):
    return root(data) / "n3.json"


def write_refusal(p, data=None):
    """(Pure on paths.) Writes go under <data>/board-ampfit/ only, never in a sealed folder: why not, or None."""
    p = pathlib.Path(p).expanduser().resolve()
    mine = root(data).resolve()
    if p != mine and mine not in p.parents:
        return f"{p}: writes go under {mine} only"
    for r in S.SEALED_ROOTS:
        if (data_root(data) / r).resolve() in p.parents:
            return f"{p}: a sealed folder"
    return None


def _guard(p, data=None):
    why = write_refusal(p, data)
    if why:
        raise SystemExit(why)


def save_once(p, obj, data=None):
    _guard(p, data)
    p = pathlib.Path(p)
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=float) + "\n")
    tmp.replace(p)
    return obj


def save(p, obj, data=None):
    _guard(p, data)
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=float) + "\n")
    tmp.replace(p)
    return obj


read = S.read
file_sha = S.file_sha


# --- the plan (zero renders) -----------------------------------------------------------------------------------------------

def table_file(entry):
    """The s-table that made the sealed picks: the live one, or its Cambridge copy once the swap has adopted."""
    rel = S.LIVE_FILES["s_table"]
    if (entry or {}).get(S.KEY_ADOPTED):
        rel = dict(S.adoption_moves(""))[rel]           # the Cambridge copy beside the live file (B6)
    return S.pf_dir() / rel


def search_record(d):
    """The search record a route was made from (the rerun when there is one)."""
    d = pathlib.Path(d)
    return read(d / "search-rerun.json") or read(d / "search.json")


def n3_refusal(entry):
    """(Pure.) ampfit-n3 sealed AFN-against before the grid stops the grid (the AFN table); else None."""
    rec = (entry or {}).get(A.KEY_N3) or {}
    return f"{A.KEY_N3} is AFN-against: the grid does not run (park)" if rec.get("code") == "AFN-against" else None


def plan_doc(data=None, entry=None, table=None, stock=None, sessions=None):
    """The grid's plan (zero renders): per song the sealed folder's file hashes, its route and pick, the session and
    the crunch truth's amp beside; which (song, amp) searches exist (the sealed amp) and which the grid runs; the
    table, checked: a forced start for the sealed amp must reproduce the sealed preset.json body on all 26 and the
    sealed start_sha256 on every routed song; the stock and model data now, the render path and the known J0s."""
    from learn import board as B
    from learn import product_rebuild as PR

    entry = PP.main_entry() if entry is None else entry
    for key, src in ((PP.KEY_OUTCOME, PP.CLEAN), (PC.KEY_OUTCOME, PC.CRUNCH)):
        why = PP.seal_refusal(entry, key, file_sha(PP.root(data, src) / "outcome.json"))
        if why:
            raise SystemExit(f"{why}: AFG-stopped")
    why = n3_refusal(entry)
    if why:
        raise SystemExit(why)
    if table is None:
        tp = table_file(entry)
        table = {"file": tp.name, "sha256": file_sha(tp), "table": json.loads(tp.read_text())["table"]}
    sess = S.sessions_of(data) if sessions is None else sessions
    songs, problems = {}, []
    for t, cls, src in S.song_list():
        d = S.sealed_work(t, cls, data)
        files = {f: file_sha(d / f) for f in S.SEALED_FILES if (d / f).exists()}
        for f in ("answers.json", "renders.json", "preset.json", "route.json", "window.json"):
            if f not in files:
                raise SystemExit(f"{t}: the sealed {f} is missing: AFG-stopped")
        pre, route = read(d / "preset.json"), read(d / "route.json")
        ans, rec = read(d / "answers.json"), read(d / "renders.json")
        body = A.forced_preset(ans, rec, table["table"], pre["amp"], pre.get("distances"))
        diff = S.preset_diff(body, pre)
        if diff:
            problems.append(f"{t}: the forced start for the sealed amp differs from preset.json in {diff}")
        routed = route["route"] == "rebuild"
        if routed and PR.preset_sha(PR.model_doc(body)) != route.get("start_sha256"):
            problems.append(f"{t}: the forced start's sha256 is not the sealed start_sha256")
        truth = None
        if cls == "crunch":
            tp_ = read(B.truth_dir(t, PC.dyn_root(data)) / B.TRUTH_FILES["preset"]) or {}
            truth = tp_.get("amp")
        songs[t] = {"cls": cls, "source": src.name, "files": files, "amp_old": pre["amp"], "routed": routed,
                    "route": route["route"], "reason": route.get("reason"), "session": sess.get(t),
                    "truth_amp": truth,
                    "searches": ({a: ("sealed" if a == pre["amp"] else "grid") for a in A.AMPS} if routed else {})}
    if problems:
        raise SystemExit("the table does not reproduce the sealed picks: " + "; ".join(problems) + ": AFG-stopped")
    order = [t for t, _, _ in S.song_list()]
    return {"schema": SCHEMA["plan"], "phase": A.KEY_PLAN, "order": order, "songs": songs,
            "routed": [t for t in order if songs[t]["routed"]], "table": table,
            "render_path": PP.wanted_path(entry), "stock": S.stock_now(data) if stock is None else stock,
            "known_j0": {c: S.known_j0(c, data) for c in A.CLASSES}, "control_songs": list(S.CONTROL_SONGS),
            "searches": sum(v == "grid" for s in songs.values() for v in s["searches"].values()),
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}


def do_plan(data=None, entry=None, dry_run=False, **k):
    """plan.json and the sealed folders' manifest, once each (dry-run: printed, nothing written)."""
    plan = plan_doc(data, entry, **k)
    if dry_run:
        return plan, None, None
    save_once(plan_path(data), plan, data)
    save_once(manifest_path(data), S.manifest_now(data), data)
    return plan, file_sha(plan_path(data)), file_sha(manifest_path(data))


def the_plan(data=None, entry=None):
    """plan.json, refused unless its sha256 is origin/main's KEY_PLAN."""
    return S.sealed_doc(plan_path(data), A.KEY_PLAN, entry)


def check_stock(plan, data=None, now=None):
    why = S.stock_refusal(plan["stock"], S.stock_now(data) if now is None else now)
    if why:
        raise SystemExit(why.replace("(B4)", "") + ": AFG-stopped")


# --- ampfit-n3 (zero renders) ----------------------------------------------------------------------------------------------

def do_n3(data=None, entry=None, tq=None):
    """ampfit-n3, once: only the swap's sealed, audited S3 outcome (its _outcome seal on origin/main), its cards and
    the two route records of each changed-amp song. -> (n3 doc, sha256)."""
    entry = PP.main_entry() if entry is None else entry
    seal = entry.get(S.KEY_OUTCOME) or {}
    name = seal.get("set")
    if not name:
        raise SystemExit(f"origin/main's ledger has no {S.KEY_OUTCOME} with its set: ampfit-n3 waits for it")
    out = S.sealed_doc(S.work_root(name, data) / "outcome.json", S.KEY_OUTCOME, entry)
    cards = (read(S.work_root(name, data) / "cards.json") or {}).get("songs") or {}
    cls_of = {t: c for t, c, _ in S.song_list()}
    routes = {t: {"old": read(S.sealed_work(t, cls_of[t], data) / "route.json"),
                  "new": read(S.work(name, t, data) / "route.json")} for t in out.get("changed") or []}
    rows = A.n3_rows(out, cards, routes)
    doc = {"schema": SCHEMA["n3"], "phase": A.KEY_N3, "set": name, "swap_outcome_sha256": seal.get("sha256"),
           "rows": rows, **A.n3_read(rows, tq), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(n3_path(data), doc, data)
    return doc, file_sha(n3_path(data))


# --- the searches (renders) -------------------------------------------------------------------------------------------------

def prepare(t, amp, plan, data=None):
    """The forced-amp folder <grid>/<tag>/<amp>/: COPY_FILES from the sealed folder (each hash the plan's), then
    preset.json = `forced_preset` on the amp (an existing one must equal it). -> the folder."""
    s = plan["songs"][t]
    d, src = amp_dir(t, amp, data), S.sealed_work(t, s["cls"], data)
    _guard(d, data)
    d.mkdir(parents=True, exist_ok=True)
    for f in S.COPY_FILES:
        want = s["files"].get(f)
        if want is None:
            continue
        if not (d / f).exists():
            if file_sha(src / f) != want:
                raise SystemExit(f"{t}: the sealed {f} is not the plan's: AFG-stopped")
            shutil.copy2(src / f, d / f)
        if file_sha(d / f) != want:
            raise SystemExit(f"{t} {amp}: the copied {f} is not the plan's: AFG-stopped")
    for f in ("renders.json", "preset.json"):
        if file_sha(src / f) != s["files"][f]:
            raise SystemExit(f"{t}: the sealed {f} is not the plan's: AFG-stopped")
    pre = read(src / "preset.json")
    body = A.forced_preset(read(d / "answers.json"), read(src / "renders.json"), plan["table"]["table"], amp,
                           pre.get("distances"))
    have = read(d / "preset.json")
    if have is None:
        save_once(d / "preset.json", {**body, "time": time.strftime("%Y-%m-%d %H:%M:%S")}, data)
    elif S.preset_diff(have, body):
        raise SystemExit(f"{t} {amp}: preset.json is not the forced start ({S.preset_diff(have, body)}): AFG-stopped")
    return d


def search_jobs(plan, tags):
    """(Pure.) The (song, amp) searches the grid runs, in plan order: every routed song's amps but the sealed one."""
    return [(t, a) for t in tags for a in A.AMPS if plan["songs"][t]["searches"].get(a) == "grid"]


def do_search(plan, tags, data=None, log=print, make=None, stage=None, stock_now=None):
    """One shard of the grid's searches: `product_rebuild.do_search` unchanged in each forced-amp folder without a
    route.json (a stopped run resumes there; an existing route is never searched again). -> renders."""
    from learn import product_rebuild as PR

    stage = stage or PR.do_search
    total = 0
    for t, a in search_jobs(plan, tags):
        d = amp_dir(t, a, data)
        if (d / "route.json").exists():
            continue
        check_stock(plan, data, stock_now() if stock_now else None)
        prepare(t, a, plan, data)
        PP.disk_guard()
        PP.machine_check()
        r = stage(d, make=make or PP.gate_for(plan), log=log)
        total += int(r.get("renders") or 0)
        log(f"AMPFIT SEARCH {t} {a}: {r['route']} ({r.get('reason')}); final {r.get('final_value')}; "
            f"{r.get('renders')} renders")
    return total


# --- own-feat's renders (3 a song) ---------------------------------------------------------------------------------------------

def feat_render(carrier, ans, amp, make):
    """(numpy.) One amp's model answer through the carrier, as `product_path.cmd_render` renders it through a stock DI
    (fresh, primed, trimmed), and its model-input mel on the half at the model's input gain. -> (m8, lufs)."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import direct_existing as DE
    from learn import direct_stems as DS
    from learn import local_objective as LO
    from learn import pretrain_set as PS
    from learn import product_path as PPa

    trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
    x = ans["answers"][amp]
    st = LO.tdict(x["settings"])
    y = np.asarray(AM.fresh_render(make, np.asarray(carrier, np.float32), x["select"], st, st), np.float64)
    y = y[trim[0]:trim[1]]
    g = DE.inference_gain_db(y, ans["model_lufs"])
    m8, _, lu, _ = DS.step4_half(y, y, PPa.HALF, g)
    return m8, float(lu)


def do_feat(plan, tags, data=None, log=print, make=None, render=None, stock_now=None):
    """One shard of own-feat's renders: each routed song's three model answers through its carrier (the sealed
    carrier.npy, hash-checked) -> <grid>/<tag>/feat.npz and feat.json (the marker, written last). -> renders."""
    import numpy as np

    from learn import board_realamp_run as RAR
    from learn import cc_build as CB

    total = 0
    for t in tags:
        if not plan["songs"][t]["routed"]:
            continue
        out = song_root(t, data) / "feat.json"
        if out.exists():
            continue
        check_stock(plan, data, stock_now() if stock_now else None)
        s = plan["songs"][t]
        src = S.sealed_work(t, s["cls"], data)
        for f in ("carrier.npy", "answers.json"):
            if file_sha(src / f) != s["files"].get(f):
                raise SystemExit(f"{t}: the sealed {f} is not the plan's: AFG-stopped")
        PP.disk_guard()
        PP.machine_check()
        car = np.load(src / "carrier.npy")
        ans = read(src / "answers.json")
        mk = make or RAR.PathGate(CB.new_renderer, plan["render_path"])
        z = {}
        for a in A.AMPS:
            m8, lu = (render or feat_render)(car, ans, a, mk)
            z[f"{a}_0"], z[f"{a}_0_lufs"] = np.asarray(m8), np.array([lu], np.float32)
        npz = song_root(t, data) / "feat.npz"
        _guard(npz, data)
        npz.parent.mkdir(parents=True, exist_ok=True)
        np.savez(npz, **z)
        save_once(out, {"schema": SCHEMA["feat"], "tag": t, "renders": FEAT_RENDERS, "npz_sha256": file_sha(npz),
                        "carrier_sha256": s["files"]["carrier.npy"], "render_path": plan["render_path"],
                        "time": time.strftime("%Y-%m-%d %H:%M:%S")}, data)
        total += FEAT_RENDERS
        log(f"AMPFIT FEAT {t}: {FEAT_RENDERS} renders")
    return total


def feat_distances(plan, data=None, nets=None):
    """(torch.) own-feat's cosine distances {tag: {amp: distance}} from feat.npz (`product_stock.render_feats`, one
    render an amp) against answers.json's stem features (`product_path.pick_amp`); a song without feat.json is left
    out."""
    import numpy as np

    from learn import product_path as PPa

    if nets is None:
        nets, _, _ = PPa._adopted()
    out = {}
    for t in plan["routed"]:
        fj = read(song_root(t, data) / "feat.json")
        npz = song_root(t, data) / "feat.npz"
        if fj is None or not npz.exists() or file_sha(npz) != fj["npz_sha256"]:
            continue
        ans = read(S.sealed_work(t, plan["songs"][t]["cls"], data) / "answers.json")
        feats = S.render_feats(nets, np.load(npz), 1, ans["cls"])
        _, dist = PPa.pick_amp(ans["stem_feat"], feats)
        out[t] = dist
    return out


# --- the cards (renders) ---------------------------------------------------------------------------------------------------

def route_of(t, amp, plan, data=None):
    """The route record of song t's search on `amp`: the sealed one for the sealed amp, else the grid's (None when not
    run)."""
    s = plan["songs"][t]
    if s["searches"].get(amp) == "sealed":
        return read(S.sealed_work(t, s["cls"], data) / "route.json")
    return read(amp_dir(t, amp, data) / "route.json")


def amp_doc(t, amp, plan, data=None):
    """The product's preset on `amp` for song t, as the product writes it (`board_fx_set.prod_doc`: route.json's
    settings with brd-model's canonical gate): the sealed brd-prod preset on the sealed amp. None when that amp's
    search refused (it is not a candidate)."""
    from learn import board_fx_set as FS
    from learn import product_rebuild as PR

    s = plan["songs"][t]
    if s["searches"].get(amp) == "sealed":
        return S.old_doc(t, s["cls"], data)
    d = amp_dir(t, amp, data)
    r = read(d / "route.json")
    if r is None or r.get("route") != "rebuild":
        return None
    return FS.prod_doc(r, PR.model_preset(d))


def cards_of(plan, data=None):
    """(Zero renders.) Every routed song's cards, merged from the per-song files: {tag: {amp or "ctl": record}}."""
    out = {}
    for t in plan["routed"]:
        doc = read(card_path(t, data))
        if doc:
            if doc.get("tag") != t:
                raise SystemExit(f"{card_path(t, data)} names {doc.get('tag')}: AFG-stopped")
            out[t] = doc.get("cards") or {}
    return out


def do_cards(plan, tags, data=None, log=print, card=None, stock_now=None):
    """One shard of the cards: every routed song's searched amps through the true DI (`product_stock.card`: the
    parity cards' path, 2 renders a preset), and the card-path control on the control songs (the parity's own sealed
    preset). Each song's file (`card_path`) is rewritten after each of its cards (resumes); a song is only ever in
    one shard, so shards running in parallel never overwrite each other (F1). -> this shard's songs' rows."""
    card = card or (lambda t, cls, doc: S.card(t, cls, doc, plan["render_path"], data))
    have = {}
    for t in tags:
        s = plan["songs"][t]
        if not s["routed"]:
            continue
        row = have[t] = dict((read(card_path(t, data)) or {}).get("cards") or {})
        jobs = []
        for a in A.AMPS:
            if a in row:
                continue
            r = route_of(t, a, plan, data)
            if r is None:
                raise SystemExit(f"{t} {a}: not searched yet (`search` first): AFG-stopped")
            if r.get("route") == "rebuild":
                jobs.append((a, lambda a=a: amp_doc(t, a, plan, data)))
        if t in plan["control_songs"] and "ctl" not in row:
            jobs.append(("ctl", lambda: S.ctl_doc(t, s["cls"], data)))
        for k, mk in jobs:
            check_stock(plan, data, stock_now() if stock_now else None)
            row[k] = card(t, s["cls"], mk())
            save(card_path(t, data), {"schema": SCHEMA["cards"], "tag": t, "cards": row,
                                      "render_path": plan["render_path"]}, data)
        log(f"AMPFIT CARDS {t}: {sorted(row)}")
    return have


# --- the outcome (zero renders; the torch venv for own-feat) ---------------------------------------------------------------------

def rows_of(plan, data=None):
    """{tag: {amp: {searched, value, start, at50, at100, reason}}} for the routed songs (zero renders)."""
    out = {}
    for t in plan["routed"]:
        s = plan["songs"][t]
        out[t] = {}
        for a in A.AMPS:
            r = route_of(t, a, plan, data)
            if r is None:
                continue
            d = S.sealed_work(t, s["cls"], data) if s["searches"][a] == "sealed" else amp_dir(t, a, data)
            st = read(d / "start.json") or {}
            rec = search_record(d) or {}
            cps = rec.get("checkpoints") or ((rec.get("step1") or {}).get("checkpoints")) or {}
            out[t][a] = {"searched": r.get("route") == "rebuild", "reason": r.get("reason"),
                         "value": r.get("final_value"), "start": st.get("value"),
                         **{k: (cps.get(c) or {}).get("value") for k, c in CHECKPOINTS.items()},
                         "renders": r.get("renders")}
    return out


def control_stops(plan, rows, cards, data=None, manifest_why=None, stock_why=None):
    """(Pure apart from reading the route records.) Every AFG-stopped control as a reason: the manifest, the stock,
    a needed search or card missing, a grid search's inputs not the sealed ones, the card-path control."""
    stop = [w for w in (manifest_why, stock_why) if w]
    known = plan.get("known_j0") or {}
    ctl = {}
    for t in plan["routed"]:
        s = plan["songs"][t]
        sealed = route_of(t, s["amp_old"], plan, data) or {}
        for a in A.AMPS:
            r = (rows.get(t) or {}).get(a)
            if r is None:
                stop.append(f"{t} {a}: not searched")
                continue
            if r["searched"] and a not in (cards.get(t) or {}):
                stop.append(f"{t} {a}: no card")
            if s["searches"][a] == "grid":
                g = route_of(t, a, plan, data) or {}
                bad = [k for k in ROUTE_HASHES if (g.get("hashes") or {}).get(k) != (sealed.get("hashes") or {}).get(k)]
                if bad:
                    stop.append(f"{t} {a}: the search inputs {bad} are not the sealed ones")
        if t in plan["control_songs"]:
            c = (cards.get(t) or {}).get("ctl")
            k = (known.get(s["cls"]) or {}).get((c or {}).get("preset_sha256"))
            if c is None or k is None:
                stop.append(f"{t}: no card-path control with a sealed J0")
            else:
                ctl[t] = abs(c["j0"]["B"] / k - 1)
    bad = sorted(t for t, v in ctl.items() if v > A.CONTROL_REL)
    if bad:
        stop.append(f"the card-path control is off its sealed J0 on {bad}")
    return stop, ctl


def open_amps(data=None, entry=None):
    """{tag: the swap's new amp} from its sealed _answers (its chosen set), or {} when not sealed."""
    if not (entry or {}).get(S.KEY_ANSWERS):
        return {}
    ans = S.the_answers(data, entry)
    return {t: r["amp_new"] for t, r in ans["rows"][ans["chosen"]].items()}


def live_opponent(entry):
    """(Pure.) The product at outcome time: the swap's entry once its adoption is sealed on origin/main."""
    return A.OPP_OPEN if (entry or {}).get(S.KEY_ADOPTED) else A.OPP_PROD


def open_b3_refusal(entry, data=None):
    """N1: the swap's entry as the deciding opponent rests on its B3 (a): why it cannot, or None."""
    seal = (entry or {}).get(S.KEY_OUTCOME) or {}
    if not seal.get("set"):
        return "the swap's outcome is not sealed: its B3 is unknown"
    out = S.sealed_doc(S.work_root(seal["set"], data) / "outcome.json", S.KEY_OUTCOME, entry)
    if not (out.get("b3") or {}).get("a_ok"):
        return "the swap's B3 (a) did not pass: the grid's searches do not stand for its presets"
    return None


def swap_extras(entry, data=None):
    """Beside only, from the swap's S3 records when present (unsealed reads, never deciding): S's LUFS by amp (N4) and
    the swap's own new-preset J0s (N1's gain check). -> (lufs_s {tag: {amp: LUFS}}, new_j0 {tag: (amp, J0 B)})."""
    seal = (entry or {}).get(S.KEY_ANSWERS) or {}
    name = seal.get("chosen") or ((entry or {}).get(S.KEY_OUTCOME) or {}).get("set")
    if not name:
        return {}, {}
    cards = (read(S.work_root(name, data) / "cards.json") or {}).get("songs") or {}
    ans = read(S.root(data) / "answers.json") or {}
    rows = (ans.get("rows") or {}).get(name) or {}
    lufs_s, new_j0 = {}, {}
    for t, c in cards.items():
        r = rows.get(t) or {}
        for k, amp in (("s_old", r.get("amp_old")), ("s_new", r.get("amp_new"))):
            if amp and (c.get(k) or {}).get("lufs") is not None:
                lufs_s.setdefault(t, {})[amp] = c[k]["lufs"]
        if r.get("changed") and ((c.get("new") or {}).get("j0") or {}).get("B") is not None:
            new_j0[t] = (r["amp_new"], c["new"]["j0"]["B"])
    return lufs_s, new_j0


def gain_check_rows(new_j0, j0s, live=None):
    """(Pure.) N1 beside: ln(J0 of the swap's own new preset / J0 of the grid's on the same amp), half B. With the
    swap's entry live it is a flagged control (N-c): the songs beyond GAIN_CHECK_LN are named."""
    out = {t: math.log(j / j0s[t][a]["B"]) for t, (a, j) in new_j0.items()
           if (j0s.get(t) or {}).get(a, {}).get("B")}
    flagged = sorted(t for t, v in out.items() if abs(v) > A.GAIN_CHECK_LN) if live == A.OPP_OPEN else []
    return {"songs": out, "max_abs": max((abs(v) for v in out.values()), default=None), "tol_ln": A.GAIN_CHECK_LN,
            "flagged": flagged, "control": live == A.OPP_OPEN}


def feat_refusal(plan, feats, no_feat=False):
    """(Pure.) N-a: the outcome is written once, so it refuses to leave own-feat (a declared beside row) out silently:
    every routed song needs its distances unless --no-feat says so. -> why, or None."""
    if no_feat:
        return None
    miss = [t for t in plan["routed"] if t not in (feats or {})]
    if miss:
        return (f"own-feat's distances are missing on {len(miss)} routed songs ({miss[:3]}): run `feat` and then "
                "`outcome` in the torch venv, or pass --no-feat to leave own-feat out on the record")
    return None


def do_outcome(plan, data=None, entry=None, feats=None, tq=None, no_feat=False):
    """outcome.json, once (zero renders): the controls, the rows, own-feat's distances (computed by the caller in the
    torch venv; refused when missing unless no_feat), both opponents, AFG. -> (doc, sha256)."""
    why = feat_refusal(plan, feats, no_feat)
    if why:
        raise SystemExit(why)
    entry = PP.main_entry() if entry is None else entry
    rows = rows_of(plan, data)
    cards = cards_of(plan, data)
    man = S.manifest_refusal(read(manifest_path(data)), S.manifest_now(data))
    stk = S.stock_refusal(plan["stock"], S.stock_now(data))
    stop, ctl = control_stops(plan, rows, cards, data, man, stk)
    live = live_opponent(entry)
    if live == A.OPP_OPEN:
        why = open_b3_refusal(entry, data)
        if why:
            stop.append(why)
    amps_open = open_amps(data, entry)
    p2 = json.loads(json.dumps(plan))
    for t in p2["order"]:
        p2["songs"][t]["amp_open"] = amps_open.get(t)
    j0s = {t: {a: {**c["j0"], "lufs": c.get("lufs")} for a, c in row.items() if a in A.AMPS}
           for t, row in cards.items()}
    lufs_s, new_j0 = swap_extras(entry, data)
    body = A.afg_outcome(p2, rows, j0s, stop, live, tq, feats=feats, lufs_s=lufs_s)
    body.update({"schema": SCHEMA["outcome"], "phase": A.KEY_OUTCOME,
                 "plan_sha256": file_sha(plan_path(data)), "rows": rows,
                 "control": {"songs": len(ctl), "rel": ctl, "tol": A.CONTROL_REL},
                 "own_feat_read_on": sorted(feats or {}), "own_feat_left_out": bool(no_feat),
                 "n1_gain_check": gain_check_rows(new_j0, j0s, live),
                 "renders": {"searches": sum(int(r.get("renders") or 0) for t in rows for a, r in rows[t].items()
                                             if plan["songs"][t]["searches"][a] == "grid"),
                             "feat": sum(int((read(song_root(t, data) / "feat.json") or {}).get("renders") or 0)
                                         for t in plan["routed"]),
                             "cards": sum(int(c.get("renders") or 0) for r in cards.values() for c in r.values())},
                 "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    save_once(outcome_path(data), body, data)
    return body, file_sha(outcome_path(data))


# --- the command line -------------------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_ampfit_run", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("tables", "declare", "n3", "plan", "search", "feat", "cards", "outcome", "manifest-check"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        if name in ("search", "feat", "cards"):
            p.add_argument("--shard", type=PP.parse_shard, default=(0, 1))
        if name == "plan":
            p.add_argument("--dry-run", action="store_true")
        if name == "outcome":
            p.add_argument("--no-feat", action="store_true", help="leave own-feat out, on the record (N-a)")
    a = ap.parse_args(argv)
    log = lambda m: print(m, flush=True)            # noqa: E731
    if a.cmd == "tables":
        print(json.dumps({"afn": A.AFN_TABLE, "afn_problems": A.afn_table_problems(), "afg": A.AFG_TABLE,
                          "afg_problems": A.afg_table_problems(), "brdn": A.BRDN_TABLE,
                          "brdn_problems": A.brdn_table_problems(), "brdg": A.BRDG_TABLE,
                          "brdg_problems": A.brdg_table_problems()}, indent=1))
        return
    if a.cmd == "declare":
        print(json.dumps({A.PHASE: A.declaration()}, indent=1, ensure_ascii=False))
        return
    if a.cmd == "manifest-check":
        why = S.manifest_refusal(read(manifest_path(a.data_dir)), S.manifest_now(a.data_dir))
        print(why or "sealed folders unchanged")
        return 1 if why else 0
    if a.cmd == "n3":
        doc, sha = do_n3(a.data_dir)
        print(f"AMPFIT N3 {doc['code']} on {doc['n']} songs: {doc['then']}")
        print(f"for the ledger's {A.KEY_N3}: {json.dumps({'code': doc['code'], 'n': doc['n'], 'sha256': sha})}")
        return
    if a.cmd == "plan":
        plan, ps, ms = do_plan(a.data_dir, dry_run=a.dry_run)
        print(f"AMPFIT PLAN: {len(plan['routed'])} routed songs, {plan['searches']} searches; table "
              f"{plan['table']['file']}; {'dry run, nothing written' if a.dry_run else f'plan.json {ps[:12]}'}")
        if not a.dry_run:
            print(f"for the ledger's {A.KEY_PLAN}: {json.dumps({'sha256': ps, 'manifest_sha256': ms})}")
        return
    plan = the_plan(a.data_dir)
    if a.cmd == "search":
        print(f"AMPFIT SEARCH {a.shard[0]}/{a.shard[1]}: "
              f"{do_search(plan, PP.mine(plan['routed'], a.shard), a.data_dir, log)} renders")
    elif a.cmd == "feat":
        print(f"AMPFIT FEAT {a.shard[0]}/{a.shard[1]}: "
              f"{do_feat(plan, PP.mine(plan['routed'], a.shard), a.data_dir, log)} renders")
    elif a.cmd == "cards":
        have = do_cards(plan, PP.mine(plan["routed"], a.shard), a.data_dir, log)
        print(f"AMPFIT CARDS {a.shard[0]}/{a.shard[1]}: {len(have)} songs")
    elif a.cmd == "outcome":
        feats = None
        if not a.no_feat:
            try:
                feats = feat_distances(plan, a.data_dir)
            except ImportError as e:                # not the torch venv: refused (N-a), nothing written
                raise SystemExit(f"own-feat needs the torch venv ({e}): run `outcome` there, or pass --no-feat")
        doc, sha = do_outcome(plan, a.data_dir, feats=feats, no_feat=a.no_feat)
        g = doc["n1_gain_check"]
        if g["flagged"]:
            print(f"N1 GAIN CHECK FLAGGED (beyond {g['tol_ln']} in ln): {g['flagged']}; max |ln| {g['max_abs']}")
        print(f"AMPFIT {doc['code']} (against {doc['live']}, {len(doc['changed'])} changed songs): {doc['then']}")
        print(f"for the ledger's {A.KEY_OUTCOME}: {json.dumps({'code': doc['code'], 'live': doc['live'], 'sha256': sha})}")


if __name__ == "__main__":
    sys.exit(main())
