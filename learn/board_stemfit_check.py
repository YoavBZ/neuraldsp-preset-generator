"""brd-stemfit-lufs's score cell SFL, Phase A's runner (unit U1 of the stemfit-lufs plan; ledger `board`
`phase_board_stemfit_lufs`, `_plan`, `_stop`, `_outcome`; the rules in `learn/board_stemfit.py`). The only module of
this cell that reads the truth: the true DIs, the true guitars and the truth presets of the 19 stored clean songs (board
and screen roots), in `rows` (the carriers' distances beside) and `score` only.

    $MAIN -m learn.board_stemfit_check rows --data-dir ~/ndsp-presets       # zero renders, once
    $MAIN -m learn.board_stemfit_check plan --data-dir ~/ndsp-presets       # zero renders, once; seal _plan
    $MAIN -u -m learn.board_stemfit_check repro --data-dir ~/ndsp-presets   # A6: 4 renders, the first two songs
    $MAIN -u -m learn.board_stemfit_check search --shard 0/1 --first 2 --data-dir ~/ndsp-presets
    $MAIN -u -m learn.board_stemfit_check search --shard k/3 --data-dir ~/ndsp-presets      # k = 0, 1, 2
    $MAIN -u -m learn.board_stemfit_check search --shard 0/1 --rerun --data-dir ~/ndsp-presets
    $MAIN -u -m learn.board_stemfit_check score --shard k/3 --data-dir ~/ndsp-presets       # 2 a distinct preset
    $MAIN -m learn.board_stemfit_check outcome --data-dir ~/ndsp-presets    # SFL, outcome.json once

Every file lives under <data>/board-stemfit/cell/ (`board_stemfit.cell_root`) and is written once, its record last:
- **rows** (main venv, zero renders): the sealed inputs (brd-rebuild's plan and entry on each root through
  `board_dyn_check.sources`; brd-rebuild-2's run plan, assign.json and entries; D0's pinned leak table), then per clean
  song of brd-rebuild-2's run plan: A1's start_fold0 kind, its stored stemfit DI against the sealed plan's sha256,
  levelling "rule" against brd-rebuild-2's stored carrier (bit-exact), levelling "lufs" (the row's carrier, through
  `board_dyn.carrier_check`), and beside each song the carriers' octave-shape distance from its true DI. A rule miss,
  an A1 miss, 3 or more failures beyond the preview, or a preview that does not reproduce writes stop.json
  (SFL-stopped) and nothing else.
- **plan** (zero renders, once): refuses unless origin/board holds `phase_board_stemfit_lufs` equal to the code's
  declaration, rows.json was made at this commit and the code is frozen. Per song: its root, net, brd-rebuild's status
  (searched, fallback, flagged), preset, fold and stored carrier, brd-model's start, the stem's and the carrier's
  sha256 and the stored J0s (beside only). rows.json's and plan.json's sha256 go into `phase_board_stemfit_lufs_plan`.
- **repro** (renders, 2 a song): A6 on the plan's first two songs with October's stored carrier
  (`board_dyn_check.start_reference`, `stored_start`); a miss or a skip writes stop.json.
- **search** (renders): refuses unless the plan is sealed, repro passed and no stop stands; brd-rebuild's search,
  unchanged (`board_dyn_check.run_song`), through the row's carrier; the first two alone; a first-two lag estimate
  beyond +-96 samples writes stop.json; any refusal reruns once (--rerun).
- **score** (renders): a refusal left after its rerun writes stop.json; then per song each distinct preset among the
  row's, brd-rebuild's and brd-model's through the true DI on X (board.render_preset, 2 renders a preset), J0 against
  the true guitar; a J0 that is not finite or not positive writes stop.json.
- **outcome** (zero renders): SFL_TABLE's cell over the deciding songs, the rows beside (A4), outcome.json once; it
  refuses unless every record it reads shares one render path (`board.render_path_refusal`).

The search path (repro, search) reads no truth (tests/test_board_stemfit_check.py runs it with the truth readers
patched to raise). No module on an entry's path imports this one. No numpy or torch at import.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_dyn as D  # noqa: E402
from learn import board_dyn_check as DC  # noqa: E402
from learn import board_rebuild as RB  # noqa: E402
from learn import board_rebuild_run as R  # noqa: E402
from learn import board_retrain_run as M  # noqa: E402
from learn import board_search_run as BSR  # noqa: E402
from learn import board_stemfit as SF  # noqa: E402

FIRST = 2
ROW = SF.ROW
CHECK_KEYS = DC.CHECK_KEYS
PRESETS = (SF.ROW, B.REBUILD, B.MODEL)    # the presets each song's score renders (each distinct one once)

# --- paths ---------------------------------------------------------------------------------------------------------------------


def croot(data=None):
    return SF.cell_root(data)


def rows_path(data=None):
    return croot(data) / "rows.json"


def plan_path(data=None):
    return croot(data) / "plan.json"


def repro_path(data=None):
    return croot(data) / "repro.json"


def repro_start_path(t, data=None):
    return croot(data) / "repro" / t / "start.json"


def carrier_path(t, data=None, row=ROW):
    return croot(data) / "carriers" / row / f"{t}.npy"


def start_path(t, data=None, row=ROW):
    return croot(data) / row / "runs" / t / "start.json"


def search_path(t, data=None, row=ROW):
    return croot(data) / row / "runs" / t / "search.json"


def rerun_path(t, data=None, row=ROW):
    return croot(data) / row / "runs" / t / "search-rerun.json"


def score_path(t, data=None, row=ROW):
    return croot(data) / row / "score" / f"{t}.json"


def stop_path(data=None):
    return croot(data) / "stop.json"


def outcome_path(data=None):
    return croot(data) / "outcome.json"


save_once, read_json = BSR.save_once, BSR.read_json
npy_sha, silence_plus = DC.npy_sha, DC.silence_plus


# --- the context -----------------------------------------------------------------------------------------------------------------

class Ctx(DC.Ctx):
    """board_dyn_check's context (brd-search's run context with the screen root, the carrier rule's levelling steps
    `measure` and `lufs`, and the truth reader `parts`, each injectable), on the board and screen roots."""

    def __init__(self, *a, roots=None, **k):
        super().__init__(*a, roots=roots or SF.ROOTS, **k)


def _ctx(args):
    return Ctx(data=args.data_dir, log=lambda m: print(m, flush=True))


# --- the stop -------------------------------------------------------------------------------------------------------------------

def require_no_stop(data=None):
    s = read_json(stop_path(data))
    if s is not None:
        raise SystemExit(f"{s.get('code')} at {s.get('step')}: {s.get('reason')}; seal it under {SF.KEY_STOP} "
                         f"(sha256 {B.file_sha(stop_path(data))})")


def write_stop(ctx, reason, numbers, step):
    """stop.json, written once (SFL-stopped); then the step refuses with its sha256 for the ledger."""
    p = stop_path(ctx.data)
    rec = {"schema": SF.SCHEMAS["stop"], "code": "SFL-stopped", "reason": reason, "numbers": numbers, "step": step,
           "next": "nothing proceeds; to the orchestrator", "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(p, json.loads(json.dumps(rec, default=float)))
    raise SystemExit(f"SFL-stopped: {reason} ({step}); for {SF.KEY_STOP}: "
                     f"{json.dumps({'code': 'SFL-stopped', 'sha256': B.file_sha(p)})}")


# --- the sealed inputs ------------------------------------------------------------------------------------------------------------

def retrain_inputs(ctx):
    """brd-rebuild-2's sealed run plan (`phase_board_retrain_plan`), its assign.json (named by that plan), its entries
    on both roots (`phase_board_entry_brd-rebuild-2`) and its stored score.json files (beside only). -> dict."""
    plan, psha = M.require_plan_seal(ctx)
    ap = M.assign_path(ctx.data)
    if not ap.exists() or B.file_sha(ap) != (plan.get("inputs") or {}).get("assign"):
        raise SystemExit("assign.json is missing or not the one brd-rebuild-2's sealed plan names")
    why = M.entry_seal_refusal(ctx.ledger(), ctx.data)
    if why:
        raise SystemExit(why)
    out = {"plan": (plan, psha), "assign": (json.loads(ap.read_text()), B.file_sha(ap)), "entry": {}, "score": {}}
    for w in SF.ROOTS:
        root = ctx.root_of(w)
        ep, sp = B.entry_json(B.REBUILD2, root), B.score_json(B.REBUILD2, root)
        if not sp.exists():
            raise SystemExit(f"{w}: brd-rebuild-2's score.json is missing")
        out["entry"][w] = (json.loads(ep.read_text()), B.file_sha(ep))
        out["score"][w] = (json.loads(sp.read_text()), B.file_sha(sp))
    return out


def clean_songs(ctx, rplan, assign, srcs):
    """SONG_RULE: the clean songs of brd-rebuild-2's run plan in its order, each with its net from assign.json (the same
    as the plan's) and its class checked against its root's draw. -> [{"tag", "root", "net", "net_sha256",
    "session"}]."""
    out = []
    for t in rplan["order"]:
        r = rplan["songs"][t]
        if r.get("cls") != SF.CLS:
            continue
        a = (assign.get("songs") or {}).get(t) or {}
        if a.get("net") != r["net"] or a.get("net_sha256") != r["net_sha256"] or a.get("root") != r["root"]:
            raise SystemExit(f"{t}: assign.json and brd-rebuild-2's plan name another net or root")
        draw = {s["tag"]: s for s in srcs[r["root"]]["draw"][0]["songs"]}
        if (draw.get(t) or {}).get("cls") != SF.CLS:
            raise SystemExit(f"{t}: its root's draw does not hold it as clean")
        out.append({"tag": t, "root": r["root"], "net": r["net"], "net_sha256": r["net_sha256"],
                    "session": str(((draw[t].get("lender") or {}).get("session")) or "").split("/")[-1]})
    return out


def song_counts(songs):
    """(Pure.) SONG_COUNTS' shape over the songs."""
    return {"songs": len(songs),
            "by_root": {w: sum(s["root"] == w for s in songs) for w in SF.ROOTS},
            "by_net": {n: sum(s["net"] == n for s in songs) for n in SF.NETS}}


def rebuild_status(entry, t):
    """(Pure.) brd-rebuild's status for a song in its sealed entry: "flagged", "fallback" or "searched"."""
    if t in (entry.get("flagged") or {}):
        return "flagged"
    if t in (entry.get("fallbacks") or {}):
        return "fallback"
    if t in (entry.get("presets") or {}):
        return "searched"
    raise SystemExit(f"{t}: brd-rebuild's sealed entry holds no preset for it")


# --- rows (zero renders) -------------------------------------------------------------------------------------------------------

def distances(ctx, s, cars):
    """(numpy; reads the truth, beside only.) Each carrier's octave-shape distance from the song's true DI (A4's
    'distance' row). cars: {name: carrier (with its lead-in) or None}."""
    import numpy as np

    di = np.asarray(ctx.parts(s["tag"], s["root"])["di"], np.float64)
    body = di[D.LEAD:] if len(di) > D.LEAD else di
    out = {}
    for name, x in cars.items():
        if x is not None:
            x = np.asarray(x, np.float64)
            out[name] = SF.shape_distance(x[len(x) - len(body):] if len(x) > len(body) else x, body)
    return out


def do_rows(ctx):
    """The row's carriers (zero renders), once. -> (rows, sha256)."""
    import numpy as np

    require_no_stop(ctx.data)
    ctx.code_check()
    out = rows_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the rows are written once")
    srcs = {w: DC.sources(ctx, w) for w in SF.ROOTS}
    rt = retrain_inputs(ctx)
    rplan, rpsha = rt["plan"]
    songs = clean_songs(ctx, rplan, rt["assign"][0], srcs)
    counts = song_counts(songs)
    if counts != SF.SONG_COUNTS:
        raise SystemExit(f"the clean songs {counts} are not the declared {SF.SONG_COUNTS}: stop and audit")
    ctx.log("rows reads D0's pinned leak table for A1's start_fold0 kind (folds_clean_di_and_session only)")
    leak = {r["tag"]: r for r in R.d0_checked(ctx, "leak.json")}
    recs, cars, checks = {}, {}, {}
    miss_rule, miss_leak = {}, []
    for s in songs:
        t, w = s["tag"], s["root"]
        pr = rplan["songs"][t]
        lr = leak.get(t)
        if lr is None or lr.get("which") != w:
            raise SystemExit(f"{t}: not in D0's leak table under {w}")
        if not SF.start_fold0_clean(lr):
            miss_leak.append(t)
        dp = M.di_path(t, ctx.root_of(w))
        if not dp.exists() or B.file_sha(dp) != pr["di_sha256"]:
            raise SystemExit(f"{t}: the stored stemfit DI is not the one brd-rebuild-2's sealed plan names")
        stem = DC.stem_of(ctx, s, pr["stem_sha256"])
        x = np.asarray(np.load(dp), np.float64)
        gin = silence_plus(stem)
        rcar, rchk = DC.checked_carrier(ctx, silence_plus(x), gin, "rule")
        want = (pr.get("carrier") or {}).get("sha256")
        got = None if rcar is None else npy_sha(np.asarray(rcar, np.float32))
        stored = None
        if want is not None:
            stored = np.load(M.carrier_path(t, ctx.root_of(w))).astype(np.float32)
            if npy_sha(stored) != want:
                raise SystemExit(f"{t}: brd-rebuild-2's stored carrier is not its plan's")
        if got != want:
            miss_rule[t] = {"rule_carrier_sha256": got, "stored_sha256": want, "why": rchk.get("why")}
        car, chk = DC.checked_carrier(ctx, silence_plus(x), gin, SF.LEVELLING)
        checks[t] = {**{k: chk.get(k) for k in CHECK_KEYS}, "kind": SF.fail_kind(chk), "levelling": SF.LEVELLING}
        cars[t] = car
        e = srcs[w]["rebuild_entry"][0]
        bpr = srcs[w]["rebuild_plan"][0]["songs"].get(t) or {}
        oct_sha = (bpr.get("carrier") or {}).get("sha256")
        oct_car = None
        if oct_sha is not None:
            oct_car = np.load(pathlib.Path(ctx.root_of(w)) / RB.REBUILD_DIR / "carriers" / f"{t}.npy").astype(np.float32)
            if npy_sha(oct_car) != oct_sha:
                raise SystemExit(f"{t}: brd-rebuild's stored carrier is not its plan's")
        recs[t] = {"root": w, "net": s["net"], "net_sha256": s["net_sha256"], "session": s["session"],
                   "start_fold0": SF.start_fold0_clean(lr),
                   "inputs": {"stemfit_di_sha256": pr["di_sha256"], "stem_sha256": pr["stem_sha256"],
                              "rule_carrier_sha256": want},
                   "checks": {SF.LEVELLING: checks[t], "rule": {**{k: rchk.get(k) for k in CHECK_KEYS},
                                                                "kind": SF.fail_kind(rchk)}},
                   "carrier_sha256": None if car is None else npy_sha(np.asarray(car, np.float32)),
                   "fallback": None if car is not None else f"the carrier failed: {chk.get('why')}",
                   "rebuild": {"status": rebuild_status(e, t), "preset_sha256": e["presets"][t],
                               "fold": (e.get("folds") or {}).get(t), "carrier_sha256": oct_sha,
                               "plan_sha256": srcs[w]["rebuild_plan"][1]},
                   "beside": {"distance": distances(ctx, s, {SF.ROW: car, "stemfit_rule": stored,
                                                             "october_rule": oct_car})}}
        ctx.log(f"{t} ({w}, {s['net']}): sfl-clean carrier {chk.get('why') or 'passes'}; rule "
                f"{'reproduces' if got == want else 'DIFFERS'}; start_fold0 {recs[t]['start_fold0']}")
    fails = sorted(t for t, c in cars.items() if c is None)
    extra = SF.extra_fails(fails)
    problems = SF.preview_problems(checks)
    if miss_rule:
        write_stop(ctx, SF.STOP_REASONS[6], miss_rule, "rows")
    if miss_leak:
        write_stop(ctx, SF.STOP_REASONS[7], {"songs": miss_leak}, "rows")
    if len(extra) >= SF.FALLBACK_STOP:
        write_stop(ctx, SF.STOP_REASONS[2], {"extra": extra, "fails": fails}, "rows")
    if problems:
        write_stop(ctx, SF.STOP_REASONS[5], {"problems": problems, "checks": checks}, "rows")
    for t, car in cars.items():
        if car is None:
            continue
        p = carrier_path(t, ctx.data)
        if p.exists():
            raise SystemExit(f"{p} exists: never overwritten")
        p.parent.mkdir(parents=True, exist_ok=True)
        np.save(p, np.asarray(car, np.float32))
        if npy_sha(np.load(p)) != recs[t]["carrier_sha256"]:
            raise SystemExit(f"{t}: the stored carrier is not the checked one")
    doc = {"schema": SF.SCHEMAS["rows"], "commit": ctx.commit(), "row": SF.ROW, "rule": SF.CARRIER_RULE,
           "order": [s["tag"] for s in songs], "songs": recs, "fails": fails, "extra_fails": extra,
           "preview": {**SF.PREVIEW, "fails": list(SF.PREVIEW["fails"]), "reproduced": not problems},
           "counts": {**counts, "passes": len(songs) - len(fails), "fails": len(fails)},
           "sources": {w: {k: v[1] for k, v in srcs[w].items()} for w in SF.ROOTS},
           "retrain": {"plan_sha256": rpsha, "assign_sha256": rt["assign"][1],
                       "entries_sha256": {w: v[1] for w, v in rt["entry"].items()},
                       "scores_sha256": {w: v[1] for w, v in rt["score"].items()},
                       "leak_sha256": RB.D0_HASHES["leak.json"]},
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, json.loads(json.dumps(doc, default=float)))
    return doc, B.file_sha(out)


# --- the plan --------------------------------------------------------------------------------------------------------------------

def declaration_refusal(led):
    """(Pure.) Why the cell may not be planned from origin/board's ledger entry, or None: `phase_board_stemfit_lufs`
    holds the code's declaration."""
    d = (led or {}).get(SF.KEY)
    if not isinstance(d, dict):
        return f"{B.BOARD_REF} has no {SF.KEY}: the declaration first"
    diff = sorted(k for k, v in SF.declaration().items() if d.get(k) != v)
    return f"{SF.KEY} on {B.BOARD_REF} is not the code's declaration ({diff})" if diff else None


def j0_pair(doc, t):
    return {h: DC.j0_of(doc, t, h) for h in "AB"}


def plans_differ(pr, bpr):
    """(Pure.) Where brd-rebuild's plan row `bpr` names another start, stem, amp or select than brd-rebuild-2's `pr`
    (a field brd-rebuild's row lacks is not compared), or None."""
    bad = [k for k in ("start_sha256", "stem_sha256", "amp", "select") if bpr.get(k) is not None and bpr[k] != pr[k]]
    return ", ".join(bad) or None


def do_plan(ctx):
    """Phase A's run plan (zero renders), once. -> (plan, sha256)."""
    import numpy as np

    from learn import scratch_search as SS

    require_no_stop(ctx.data)
    out = plan_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the plan is written once")
    why = declaration_refusal(ctx.ledger())
    if why:
        raise SystemExit(why)
    ctx.code_check()
    rows = read_json(rows_path(ctx.data))
    if rows is None:
        raise SystemExit("rows.json is missing (`rows` first)")
    if rows.get("commit") != ctx.commit():
        raise SystemExit("rows.json was made at another commit than the plan's")
    srcs = {w: DC.sources(ctx, w) for w in SF.ROOTS}
    if {w: {k: v[1] for k, v in srcs[w].items()} for w in SF.ROOTS} != rows["sources"]:
        raise SystemExit("a sealed source changed since rows.json")
    rt = retrain_inputs(ctx)
    if rt["plan"][1] != rows["retrain"]["plan_sha256"] or rt["assign"][1] != rows["retrain"]["assign_sha256"] or \
            {w: v[1] for w, v in rt["score"].items()} != rows["retrain"]["scores_sha256"]:
        raise SystemExit("brd-rebuild-2's sealed inputs changed since rows.json")
    rplan = rt["plan"][0]
    songs = {}
    for t in rows["order"]:
        r = rows["songs"][t]
        w = r["root"]
        if r["carrier_sha256"] is not None and npy_sha(np.load(carrier_path(t, ctx.data))) != r["carrier_sha256"]:
            raise SystemExit(f"{t}: the stored carrier is not the one rows.json names")
        pr, bpr = rplan["songs"][t], srcs[w]["rebuild_plan"][0]["songs"].get(t) or {}
        why = plans_differ(pr, bpr)
        if why:
            raise SystemExit(f"{t}: brd-rebuild's and brd-rebuild-2's plans name another {why}")
        songs[t] = {"root": w, "net": r["net"], "session": r["session"], "cls": SF.CLS,
                    "flagged": r["rebuild"]["status"] == "flagged", "searched": r["carrier_sha256"] is not None,
                    "fallback": r["fallback"], "rebuild_status": r["rebuild"]["status"],
                    "rebuild_preset_sha256": r["rebuild"]["preset_sha256"], "rebuild_fold": r["rebuild"]["fold"],
                    "amp": pr["amp"], "select": pr["select"], "start_sha256": pr["start_sha256"],
                    "stem_sha256": pr["stem_sha256"], "carriers": {SF.ROW: r["carrier_sha256"]},
                    "stored_carrier_sha256": r["rebuild"]["carrier_sha256"],
                    "rebuild_plan_sha256": r["rebuild"]["plan_sha256"],
                    "model_j0": j0_pair(srcs[w][f"score:{B.MODEL}"][0], t),
                    "rebuild_j0": j0_pair(srcs[w][f"score:{B.REBUILD}"][0], t),
                    "rebuild2_j0": j0_pair(rt["score"][w][0], t)}
        if songs[t]["rebuild_j0"]["B"] is None:
            raise SystemExit(f"{t}: brd-rebuild's stored half-B J0 is missing")
    order = list(rows["order"])
    searched = [t for t in order if songs[t]["searched"]]
    deciding = SF.deciding_songs(songs, order)
    plan = {"schema": SF.SCHEMAS["plan"], "commit": ctx.commit(), "row": SF.ROW,
            "rows_sha256": B.file_sha(rows_path(ctx.data)), "search_rule": SF.SEARCH_RULE,
            "score_rule": SF.SCORE_RULE, "deciding_rule": SF.DECIDING_RULE,
            "budgets": {"step1": RB.SEARCH_RULE["step1"], "rooms": RB.SEARCH_RULE["rooms"],
                        "mics_eq": RB.SEARCH_RULE["mics_eq"]},
            "tolerance": SS.START_TOL, "lag": RB.LAG, "lag_flag_samples": SF.LAG_FLAG_SAMPLES, "half": B.SEARCH_HALF,
            "held_half": B.HELD_HALF, "x_floor": SF.X_FLOOR, "order": order, "searched": searched,
            "first": searched[:FIRST], "deciding": deciding, "both_searched": SF.both_searched(songs, order),
            "songs": songs, "sources": rows["sources"], "retrain": rows["retrain"], "render_path": B.RENDER_PATH,
            "time": time.strftime("%Y-%m-%d %H:%M:%S"), "ledger": f"{B.LEDGER_ID} {SF.KEY_PLAN}"}
    save_once(out, json.loads(json.dumps(plan, default=float)))
    return plan, B.file_sha(out)


def require_plan_seal(ctx):
    """Refuse unless origin/board's `phase_board_stemfit_lufs_plan` names plan.json's and rows.json's sha256. -> plan."""
    p, rp = plan_path(ctx.data), rows_path(ctx.data)
    if not p.exists():
        raise SystemExit(f"{p}: no plan (`plan` first)")
    sha = B.file_sha(p)
    led = ctx.ledger()
    why = B.seal_refusal(led, SF.KEY_PLAN, sha) or B.seal_refusal(led, SF.KEY_PLAN, B.file_sha(rp), "rows_sha256")
    if why:
        raise SystemExit(why)
    plan = json.loads(p.read_text())
    plan["sha256"] = sha
    return plan


# --- repro (A6; renders) ------------------------------------------------------------------------------------------------------

def do_repro(ctx):
    """A6 (board_dyn's, reused): brd-rebuild's start reference on the plan's first two songs through October's stored
    carrier on this path (2 renders a song). -> the record."""
    import numpy as np

    plan = require_plan_seal(ctx)
    ctx.code_check(plan)
    require_no_stop(ctx.data)
    DC.require_path(plan)
    if repro_path(ctx.data).exists():
        return read_json(repro_path(ctx.data))
    ctx.machine_check()
    songs, bad = {}, {}
    for t in plan["first"]:
        sr = plan["songs"][t]
        st = DC.stored_start(ctx, t, sr) if sr.get("stored_carrier_sha256") else None
        part, ref, sdoc, stem = DC.song_inputs(ctx, t, plan)
        form, start, _ = BSR.choose_start(sdoc["settings"], part["amp"])
        if st is None or form is None:
            bad[t] = "skipped: no stored start reference for brd-rebuild's carrier and plan, or no start form"
            songs[t] = {"skipped": True}
            continue
        x32 = np.load(pathlib.Path(ctx.root_of(sr["root"])) / RB.REBUILD_DIR / "carriers" / f"{t}.npy").astype(
            np.float32)
        if npy_sha(x32) != sr["stored_carrier_sha256"]:
            raise SystemExit(f"{t}: brd-rebuild's stored carrier is not the plan's")
        ctx.disk_guard()
        judge = BSR.j0_judge(x32, ref, RB.LAG, B.SEARCH_HALF)
        v, used, lag = DC.start_reference(ctx, t, plan, part, x32, judge, start, stem, repro_start_path(t, ctx.data))
        d = abs(math.log(v / st["value"])) if v > 0 and st["value"] > 0 else math.inf
        songs[t] = {"value": v, "stored": st["value"], "abs_ln": d, "renders": used, "lag_estimate": lag,
                    "passed": d <= SF.X_FLOOR}
        if d > SF.X_FLOOR:
            bad[t] = f"|ln| {d:.4f} over {SF.X_FLOOR}"
        ctx.log(f"{t}: start reference {v:.5f} against the stored {st['value']:.5f}: |ln| {d:.4f}")
    if bad:
        write_stop(ctx, SF.STOP_REASONS[0], {"songs": songs, "bad": bad}, "repro")
    rec = {"schema": SF.SCHEMAS["repro"], "plan_sha256": plan["sha256"], "rule": SF.REPRO_RULE, "songs": songs,
           "passed": True, "render_path": B.RENDER_PATH, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(repro_path(ctx.data), rec)
    return rec


def require_repro(ctx, plan):
    r = read_json(repro_path(ctx.data))
    if not r or not r.get("passed") or r.get("plan_sha256") != plan["sha256"]:
        raise SystemExit("A6's reproduction has not passed for this plan (`repro` first)")


# --- search (renders) ------------------------------------------------------------------------------------------------------------

def record_of(ctx, t):
    return BSR.chosen_record(read_json(search_path(t, ctx.data)), read_json(rerun_path(t, ctx.data)))


def row_carrier(ctx, t, plan):
    import numpy as np

    x32 = np.load(carrier_path(t, ctx.data)).astype(np.float32)
    if npy_sha(x32) != plan["songs"][t]["carriers"][SF.ROW]:
        raise SystemExit(f"{t}: the carrier is not the plan's")
    return x32


def first_lag_stop(ctx, plan):
    bad = {}
    for t in plan["first"]:
        s = read_json(start_path(t, ctx.data))
        if s is not None and RB.lag_flag(s.get("lag_estimate")):
            bad[t] = {"lag_estimate": s.get("lag_estimate"), "lag_error": s.get("lag_error")}
    if bad:
        write_stop(ctx, SF.STOP_REASONS[1], {"songs": bad}, "search --first 2")


def do_search(ctx, shard=(0, 1), first=0, rerun=False):
    """One shard of the row's searches (renders); each record written once. -> (renders, refused tags)."""
    plan = require_plan_seal(ctx)
    ctx.code_check(plan)
    require_no_stop(ctx.data)
    require_repro(ctx, plan)
    DC.require_path(plan)
    todo = R.mine(plan["searched"], shard)
    if first:
        todo = [t for t in plan["first"] if t in todo][:first]
    elif not rerun:
        why = BSR.first_refusal(plan["first"], {t: record_of(ctx, t)[0] for t in plan["first"]})
        if why:
            raise SystemExit(why)
        first_lag_stop(ctx, plan)
    ctx.machine_check()
    total, refused, t0 = 0, [], time.time()
    for t in todo:
        out = search_path(t, ctx.data)
        if rerun:
            main = read_json(out)
            if main is None or not main.get("refused") or rerun_path(t, ctx.data).exists():
                continue
            out = rerun_path(t, ctx.data)
        if out.exists():
            continue
        ctx.disk_guard()
        x32 = row_carrier(ctx, t, plan)
        sr = plan["songs"][t]
        rec = DC.run_song(ctx, t, plan, x32, out, start_path(t, ctx.data),
                          {"schema": SF.SCHEMAS["run"], "row": SF.ROW, "root": sr["root"], "net": sr["net"]})
        n = (rec.get("renders") or 0) + (rec.get("start_renders") or 0)
        total += n
        if rec.get("refused"):
            refused.append(t)
            ctx.log(f"{SF.ROW} {t}: REFUSED ({DC.refusal_reason(rec)})")
        ctx.log(f"{SF.ROW} {t}: {n} renders (lag estimate {rec.get('lag_estimate')}); shard total {total} in "
                f"{time.time() - t0:.0f} s ({total / max(1.0, time.time() - t0) * 3600:.0f} an hour)")
    if first:
        first_lag_stop(ctx, plan)
    return total, refused


# --- score (renders) -------------------------------------------------------------------------------------------------------------

def song_presets(ctx, t, plan, cache):
    """The song's three presets {name: doc}, each checked against the plan: the row's (its search answer in force, or
    brd-rebuild's for a carrier fallback), brd-rebuild's sealed preset, brd-model's sealed preset (the start)."""
    sr = plan["songs"][t]
    w = sr["root"]
    if w not in cache:
        DC.sources(ctx, w)                                    # brd-rebuild's entry.json against its ledger seal
        cache[w] = B.load_entry(B.REBUILD, ctx.root_of(w))[2]
    reb = cache[w][t]
    if hashlib.sha256(B.preset_bytes(reb)).hexdigest() != sr["rebuild_preset_sha256"]:
        raise SystemExit(f"{t}: brd-rebuild's sealed preset is not the plan's")
    docs = {B.REBUILD: reb, B.MODEL: DC.start_doc(ctx, t, sr)}
    if sr["searched"]:
        rec, _ = record_of(ctx, t)
        docs[SF.ROW] = B.preset_doc(rec["answer"]["select"], rec["answer"]["settings"])
    else:
        docs[SF.ROW] = reb
    for name, doc in docs.items():
        on = B.time_effects_on(doc["settings"])
        if on:
            raise SystemExit(f"{t} {name}: time effects on {on}: stop, for the orchestrator")
    return docs


def ln_of(a, b):
    return math.log(a / b) if a and b and a > 0 and b > 0 else None


def do_score(ctx, shard=(0, 1)):
    """One shard of the scores (renders, 2 a distinct preset), each written once. -> renders."""
    plan = require_plan_seal(ctx)
    ctx.code_check(plan)
    require_no_stop(ctx.data)
    DC.require_path(plan)
    todo = R.mine(plan["order"], shard)
    for t in [t for t in plan["searched"] if t in todo]:
        rec, how = record_of(ctx, t)
        if rec is None:
            raise SystemExit(f"{t}: not searched")
        if rec.get("plan_sha256") != plan["sha256"]:
            raise SystemExit(f"{t}: searched under another plan")
        if rec.get("refused"):
            if how == "first":
                raise SystemExit(f"{t}: a refusal not yet rerun once (`search --rerun` first)")
            write_stop(ctx, SF.STOP_REASONS[3], {"tag": t, "refused": rec["refused"]}, "score")
    ctx.machine_check()
    from learn import audibility_measure as AM

    total, cache = 0, {}
    for t in todo:
        out = score_path(t, ctx.data)
        if out.exists():
            continue
        sr = plan["songs"][t]
        why = DC.control_refusal(ctx, t, sr["root"])
        if why:
            raise SystemExit(why)
        docs = song_presets(ctx, t, plan, cache)
        shas = {n: hashlib.sha256(B.preset_bytes(d)).hexdigest() for n, d in docs.items()}
        ctx.disk_guard()
        parts = ctx.parts(t, sr["root"])
        by_sha, j0, rsha, pre, n = {}, {}, {}, None, 0
        for name in PRESETS:
            s = shas[name]
            if s not in by_sha:
                y, pre = B.render_preset(parts["di"], docs[name])
                by_sha[s] = (B.judge_truth(parts["truth"], y, parts["di"]), AM.audio_sha(y))
                n += 2
            j0[name], rsha[name] = by_sha[s]
        bad = {k: v for k, v in j0.items() if not all(isinstance(x, (int, float)) and math.isfinite(x) and x > 0
                                                         for x in v.values())}
        if bad:
            write_stop(ctx, SF.STOP_REASONS[4], {"tag": t, "j0": j0}, "score")
        ln = {h: (ln_of(j0[SF.ROW][h], j0[B.REBUILD][h]) if sr["searched"] else 0.0) for h in "AB"}
        rec = {"schema": SF.SCHEMAS["score"], "row": SF.ROW, "tag": t, "plan_sha256": plan["sha256"],
               "render_path": B.RENDER_PATH, "searched": sr["searched"], "fallback": sr["fallback"],
               "presets_sha256": shas, "j0": j0, "render_sha256": rsha, "renders": n, "preroll_s": pre,
               "ln_B": ln["B"], "ln_A": ln["A"],
               "ln_B_model": ln_of(j0[SF.ROW]["B"], j0[B.MODEL]["B"]),
               "ln_B_rebuild_x_vs_stored": ln_of(j0[B.REBUILD]["B"], sr["rebuild_j0"]["B"]),
               "ln_B_model_x_vs_stored": ln_of(j0[B.MODEL]["B"], sr["model_j0"]["B"]),
               "ln_B_row_vs_stored_rule": ln_of(j0[SF.ROW]["B"], sr["rebuild2_j0"]["B"]),
               "knobs": B.knob_record(docs[SF.ROW], parts["truth_preset"]),
               "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        save_once(out, json.loads(json.dumps(rec, default=float)))
        total += n
        ctx.log(f"{SF.ROW} {t}: J0 B row {j0[SF.ROW]['B']:.4f}, brd-rebuild {j0[B.REBUILD]['B']:.4f}, brd-model "
                f"{j0[B.MODEL]['B']:.4f}; ln B {ln['B']}; {n} renders")
    return total


# --- outcome (zero renders) -------------------------------------------------------------------------------------------------------

def path_docs(ctx, plan):
    """{label: record} of everything the cell rests on, for `board.render_path_refusal`: the plan, the repro and its
    start records, and every start, search, rerun and score record that exists."""
    docs = {"plan": plan}
    rp = read_json(repro_path(ctx.data))
    if rp is not None:
        docs["repro"] = rp
    for t in plan["first"]:
        s = read_json(repro_start_path(t, ctx.data))
        if s is not None:
            docs[f"repro/{t}"] = s
    for t in plan["order"]:
        for name, p in (("start", start_path(t, ctx.data)), ("search", search_path(t, ctx.data)),
                        ("rerun", rerun_path(t, ctx.data)), ("score", score_path(t, ctx.data))):
            r = read_json(p)
            if r is not None:
                docs[f"{name}/{t}"] = r
    return docs


def jk(pairs):
    return DC._jk(pairs)


def beside_rows(plan, recs, rows, view):
    """(Pure apart from the interval helpers.) A4's rows and the plan's, never deciding."""
    songs, dec = plan["songs"], plan["deciding"]
    both = plan["both_searched"]

    def stored_rule(tags):
        return jk([(t, ln_of(songs[t]["rebuild2_j0"]["B"], songs[t]["rebuild_j0"]["B"])) for t in tags])

    def field(name, tags):
        return jk([(t, recs[t].get(name)) for t in tags])

    by_root = {w: jk([(t, recs[t]["ln_B"]) for t in dec if songs[t]["root"] == w]) for w in SF.ROOTS}
    return {
        "a_both_searched": {"songs": both, "row": jk([(t, recs[t]["ln_B"]) for t in both])},
        "b_opponent_x_shift": {"row": field("ln_B_rebuild_x_vs_stored", dec),
                               "songs": {t: recs[t]["ln_B_rebuild_x_vs_stored"] for t in plan["order"]},
                               "max_abs": max(abs(recs[t]["ln_B_rebuild_x_vs_stored"]) for t in plan["order"])},
        "c_stored_rule": {"deciding": stored_rule(dec), "both_searched": stored_rule(both)},
        "d_opponent_fold": {t: {"fold": songs[t]["rebuild_fold"], "status": songs[t]["rebuild_status"]}
                            for t in plan["order"]},
        "model": field("ln_B_model", dec),
        "model_x_shift": field("ln_B_model_x_vs_stored", dec),
        "row_vs_stored_rule": field("ln_B_row_vs_stored_rule", dec),
        "by_root": {"rows": by_root, "nets": {w: sorted({songs[t]["net"] for t in plan["order"]
                                                         if songs[t]["root"] == w}) for w in SF.ROOTS},
                    "note": SF.BESIDE["by_root"]},
        "half_A": jk([(t, recs[t]["ln_A"]) for t in dec]),
        "search_view": view,
        "flagged": {t: {k: recs[t].get(k) for k in ("ln_B", "ln_A", "ln_B_model", "fallback", "searched")}
                    for t in plan["order"] if songs[t]["flagged"]},
        "distance": {t: rows["songs"][t]["beside"]["distance"] for t in plan["order"]},
        "fallbacks": {"carrier": [t for t in plan["order"] if not songs[t]["searched"]],
                      "brd-rebuild": [t for t in plan["order"] if songs[t]["rebuild_status"] == "fallback"]},
    }


def do_outcome(ctx, carry=None):
    """The cell (zero renders), outcome.json once. -> (outcome, sha256)."""
    plan = require_plan_seal(ctx)
    out = outcome_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    why = B.render_path_refusal(path_docs(ctx, plan), carry)
    if why:
        raise SystemExit(f"the cell's records: {why}")
    stop = read_json(stop_path(ctx.data))
    doc = {"schema": SF.SCHEMAS["outcome"], "plan_sha256": plan["sha256"], "row": SF.ROW, "stop": stop,
           "home_ground": SF.HOME_GROUND_NOTE, "drift_signals": list(SF.DRIFT_SIGNALS),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    if stop is not None:
        doc["cell"] = SF.sfl_outcome(None, stopped=stop)
    else:
        recs = {t: read_json(score_path(t, ctx.data)) for t in plan["order"]}
        missing = sorted(t for t, r in recs.items() if r is None or r.get("plan_sha256") != plan["sha256"])
        if missing:
            raise SystemExit(f"not scored under this plan: {missing}")
        pairs = SF.cell_pairs({t: r["ln_B"] for t, r in recs.items()}, plan["deciding"])
        row = jk(pairs)
        view = []
        for t in plan["searched"]:
            rec, _ = record_of(ctx, t)
            fin = ((rec or {}).get("final_fresh") or {}).get("value")
            ref = (((rec or {}).get("step1") or {}).get("start") or {}).get("ref_value")
            view.append((t, ln_of(fin, ref)))
        rows = read_json(rows_path(ctx.data))
        side = beside_rows(plan, recs, rows, jk(view))
        doc.update({"cell": SF.sfl_outcome(row, side["a_both_searched"]["row"]), "deciding": row,
                    "pairs": dict(pairs), "beside": side,
                    "renders": {"score": sum(r["renders"] for r in recs.values())}})
    save_once(out, json.loads(json.dumps(doc, default=float)))
    return doc, B.file_sha(out)


# --- the command line -------------------------------------------------------------------------------------------------------------

def cmd_rows(args):
    doc, sha = do_rows(_ctx(args))
    for t in doc["order"]:
        r = doc["songs"][t]
        c = r["checks"][SF.LEVELLING]
        print(f"{t} {r['root']:6s} {r['net']:12s} brd-rebuild {r['rebuild']['status']:8s} carrier "
              f"{c['why'] or 'passes'} (placement {c['placement_ms']} ms)")
    print(f"BOARD-STEMFIT ROWS DONE: {doc['counts']}; preview reproduced {doc['preview']['reproduced']}; rows.json "
          f"sha256 {sha}")


def cmd_plan(args):
    plan, sha = do_plan(_ctx(args))
    print(f"BOARD-STEMFIT PLAN DONE: {len(plan['order'])} songs, {len(plan['searched'])} to search, "
          f"{len(plan['deciding'])} deciding, first {plan['first']}; for {SF.KEY_PLAN}: "
          f"{json.dumps({'sha256': sha, 'rows_sha256': plan['rows_sha256'], 'commit': plan['commit']})}")


def cmd_repro(args):
    rec = do_repro(_ctx(args))
    print(f"BOARD-STEMFIT REPRO PASSED: {json.dumps({t: s.get('abs_ln') for t, s in rec['songs'].items()})}",
          flush=True)


def cmd_search(args):
    n, refused = do_search(_ctx(args), args.shard, args.first, args.rerun)
    print(f"BOARD-STEMFIT SEARCH DONE {args.shard[0]}/{args.shard[1]}: {n} renders; refused {refused}", flush=True)


def cmd_score(args):
    n = do_score(_ctx(args), args.shard)
    print(f"BOARD-STEMFIT SCORE DONE {args.shard[0]}/{args.shard[1]}: {n} renders", flush=True)


def cmd_outcome(args):
    doc, sha = do_outcome(_ctx(args))
    c = doc["cell"]
    if c.get("first_line"):
        print(f"FIRST LINE (A4): {c['first_line']}")
    a = doc.get("deciding") or {}
    print(f"BOARD-STEMFIT {c['code']}: mean {a.get('mean')} [{a.get('lo90')}, {a.get('hi90')}] over "
          f"{a.get('songs')} songs, by the score; decided better {c.get('decided_better')}; beside "
          f"{c.get('read_beside')}\n{c['then']}\nfor {SF.KEY_OUT}: {json.dumps({'code': c['code'], 'sha256': sha})}")


def main(argv=None):
    from learn import board_build as BB

    ap = argparse.ArgumentParser(prog="learn.board_stemfit_check", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("rows", cmd_rows), ("plan", cmd_plan), ("repro", cmd_repro), ("search", cmd_search),
                     ("score", cmd_score), ("outcome", cmd_outcome)):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(B.DATA))
        if name in ("search", "score"):
            p.add_argument("--shard", type=BB.shard, default=(0, 1))
        if name == "search":
            p.add_argument("--first", type=int, default=0)
            p.add_argument("--rerun", action="store_true")
        p.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
