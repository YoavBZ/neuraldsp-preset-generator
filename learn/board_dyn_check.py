"""brd-dyn's premise check P1 (unit U1 of the brd-dyn plan; ledger `board` `phase_board_dyn`, `_premise`,
`_premise_stop`, `_premise_outcome`; the rules in `learn/board_dyn.py`). The only module of brd-dyn that reads the truth:
the true DIs, the true guitars and the truth presets of the 14 stored crunch songs (board and screen roots). Its rows
are oracle rows: drift-signal diagnostics that gate the training (DYNP_TABLE), never results.

    $MAIN -m learn.board_dyn_check rows --data-dir ~/ndsp-presets            # zero renders, once: both rows' carriers
    $MAIN -m learn.board_dyn_check plan --data-dir ~/ndsp-presets            # zero renders, once; seal _premise
    $MAIN -u -m learn.board_dyn_check repro --data-dir ~/ndsp-presets        # A6: 4 renders, the first two songs
    $MAIN -u -m learn.board_dyn_check search --row dyn-true-di --shard 0/1 --first 2 --data-dir ~/ndsp-presets
    $MAIN -u -m learn.board_dyn_check search --row dyn-true-di --shard k/3 --data-dir ~/ndsp-presets   # k = 0, 1, 2
    $MAIN -u -m learn.board_dyn_check search --row dyn-true-di --shard 0/1 --rerun --data-dir ~/ndsp-presets
    $MAIN -u -m learn.board_dyn_check score --row dyn-true-di --shard k/3 --data-dir ~/ndsp-presets    # 2 a song
    $MAIN -m learn.board_dyn_check need-level --data-dir ~/ndsp-presets      # exit 0: the level row runs; 10: not
    (the same four search/score steps with --row dyn-true-level, only after need-level exits 0)
    $MAIN -m learn.board_dyn_check outcome --phase premise --data-dir ~/ndsp-presets   # DYNP, outcome.json once

Every file lives under <data>/board-dyn/premise/ (`board_dyn.premise_root`) and is written once, its record last:
- **rows** (main venv, zero renders): per song, brd-rebuild's sealed inputs (its plan and entry on the song's root,
  checked against origin/board), the stem, brd-rebuild's stored rebuilt DI and carrier, the true DI. First the
  zero-render reproduction: the carrier rule on the stored rebuilt DI must give the stored carrier bit-exact. Then the
  two carriers (board_dyn.ROW_RULE): dyn-true-di (the true DI through the carrier rule, exempt from placement only: Q2)
  and dyn-true-level (C′'s output times the oracle gain, Q1 (a′), checked before the carrier rule within 0.5 dB, then
  the full rule). A song with a failing carrier is dropped from both rows; 3 or more dropped, a reproduction miss or a
  level-check miss writes stop.json (DYNP-stopped) and nothing else. Beside each song: the lag, the level errors before
  and after the rule (against the stored DI and against the true-DI row's carrier), quiet, loud, crest and the 1-ms
  spread of each carrier, the long-term-spectrum change, the placement figures, brd-model's and the truth's amps.
- **plan** (zero renders, once): refuses unless origin/board holds `phase_board_dyn` equal to the code's declaration,
  rows.json was made at this commit, and the code is frozen. Per song its root, session, amps, start (brd-model's
  sealed preset, by sha256), the stem's and the carriers' sha256, brd-model's and brd-rebuild's stored half-B J0; the
  first two songs; the stored scores' sha256. rows.json's and plan.json's sha256 go into `phase_board_dyn_premise`.
- **repro** (renders, 2 a song): A6 on the plan's first two songs with October's stored carrier: brd-rebuild's start
  reference re-rendered on this path within phase_board_x_carry's per-song floor; a miss or a skip is a stop.
- **search --row R** (renders): refuses unless the premise plan is sealed, repro passed and no stop stands; the level
  row also refuses unless the true-DI row is fully scored and DYNP calls it (`board_dyn.level_runs`). brd-rebuild's
  search, unchanged, through the row's carrier (board_dyn.SEARCH_RULE); the first two alone; a first-two lag estimate
  beyond +-96 samples writes stop.json; a technical refusal reruns once (--rerun).
- **score --row R** (renders, 2 a song): each searched preset through the true DI, J0 against the true guitar on both
  halves; ln against brd-model's stored half-B J0. A song still refused scores ln 0 with no render (brd-model's preset).
- **need-level**, **outcome --phase premise** (zero renders): the rows (board_dyn.PREMISE_RULE) and DYNP's cell;
  outcome.json once. `outcome --phase stored` refuses until U3 (O1).

No module on the entry's path imports this one (tests/test_board_dyn_check.py). No numpy or torch at import.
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
from learn import board_rebuild as RB  # noqa: E402
from learn import board_rebuild2 as R2  # noqa: E402
from learn import board_rebuild2_run as P2  # noqa: E402
from learn import board_rebuild_run as R  # noqa: E402
from learn import board_search as S  # noqa: E402
from learn import board_search_run as BSR  # noqa: E402

COMPARE_FIELDS = BSR.COMPARE_FIELDS
FIRST = 2
TECHNICAL = R.TECHNICAL                   # ("start",): a start-check miss reruns once
REFUSED_KEYS = R.REFUSED_KEYS
CHECK_KEYS = ("why", "finite", "samples", "activity", "placement_ms")   # a carrier check's record
LEVEL_EXIT = {True: 0, False: 10}         # need-level's exit codes: the level row runs, or the cell is final
ROOT_SEALS = {"board": {"plan": RB.KEY_PLAN, "entry": (RB.KEY_ENTRY, None)},
              "screen": {"plan": R2.KEY2_PLAN, "entry": (R2.KEY2_ENTRY, "rebuild")}}

# --- paths ---------------------------------------------------------------------------------------------------------------------


def proot(data=None):
    return D.premise_root(data)


def rows_path(data=None):
    return proot(data) / "rows.json"


def plan_path(data=None):
    return proot(data) / "plan.json"


def carrier_path(row, t, data=None):
    return proot(data) / "carriers" / row / f"{t}.npy"


def repro_start_path(t, data=None):
    return proot(data) / "repro" / t / "start.json"


def repro_path(data=None):
    return proot(data) / "repro.json"


def start_path(row, t, data=None):
    return proot(data) / row / "runs" / t / "start.json"


def search_path(row, t, data=None):
    return proot(data) / row / "runs" / t / "search.json"


def rerun_path(row, t, data=None):
    return proot(data) / row / "runs" / t / "search-rerun.json"


def score_path(row, t, data=None):
    return proot(data) / row / "score" / f"{t}.json"


def stop_path(data=None):
    return proot(data) / "stop.json"


def outcome_path(data=None):
    return proot(data) / "outcome.json"


save_once, read_json = BSR.save_once, BSR.read_json


def npy_sha(x):
    from learn import scratch_search as SS

    return SS.npy_sha(x)


def silence_plus(x):
    import numpy as np

    return np.concatenate([np.zeros(D.LEAD), np.asarray(x, np.float64)])


# --- the context -----------------------------------------------------------------------------------------------------------------

class Ctx(BSR.Ctx):
    """brd-search's run context (the ledger, the renderer, the mic lists, the code and machine checks) with the screen
    root and this check's injectables: `roots` (default the board and screen roots), `carrier_checks` (default
    `board_build.carrier_checks`), `measure` (the carrier rule's levelling, default `song_bank.measure`) and `parts`
    (the truth reader, default `board.song_parts`)."""

    def __init__(self, *a, roots=None, carrier_checks=None, measure=None, parts=None, **k):
        super().__init__(*a, **k)
        self.sroot = S.screen_root(self.data)
        self.roots = tuple(roots or D.PREMISE_ROOTS)
        self._carrier_checks, self._measure, self._parts = carrier_checks, measure, parts

    def root_of(self, which):
        return self.root if which == "board" else self.sroot

    def carrier_checks(self, x, gin):
        if self._carrier_checks is not None:
            return self._carrier_checks(x, gin)
        from learn import board_build as BB

        return BB.carrier_checks(x, gin)

    def measure(self, x):
        import numpy as np

        if self._measure is not None:
            return np.asarray(self._measure(x), np.float32)
        from learn import song_bank as SB

        return np.asarray(SB.measure(np.asarray(x, np.float64)), np.float32)

    def parts(self, t, which):
        return (self._parts or B.song_parts)(t, self.root_of(which))


def _ctx(args):
    return Ctx(data=args.data_dir, log=lambda m: print(m, flush=True))


# --- the stop ---------------------------------------------------------------------------------------------------------------------

def require_no_stop(data=None):
    s = read_json(stop_path(data))
    if s is not None:
        raise SystemExit(f"{s.get('code')} at {s.get('step')}: {s.get('reason')}; seal it under {D.KEY_PREMISE_STOP} "
                         f"(sha256 {B.file_sha(stop_path(data))})")


def write_stop(ctx, reason, numbers, step):
    """stop.json, written once; then the step refuses with its sha256 for phase_board_dyn_premise_stop."""
    rec = {"schema": D.SCHEMAS["stop"], "code": "DYNP-stopped", "reason": reason, "numbers": numbers, "step": step,
           "next": "nothing proceeds; to the orchestrator", "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(stop_path(ctx.data), json.loads(json.dumps(rec, default=float)))
    raise SystemExit(f"DYNP-stopped: {reason} ({step}); for the ledger's {D.KEY_PREMISE_STOP}: "
                     f"{json.dumps({'code': 'DYNP-stopped', 'sha256': B.file_sha(stop_path(ctx.data))})}")


# --- the stored sources (brd-rebuild's sealed plan and entry per root) ----------------------------------------------------------

def sources(ctx, which):
    """One root's sealed sources: brd-rebuild's plan (its sha256 in the ledger), brd-rebuild's entry (likewise), the
    draw, brd-model's and brd-rebuild's score.json. -> {name: (doc, sha256)}."""
    root = pathlib.Path(ctx.root_of(which))
    led, seals = ctx.ledger(), ROOT_SEALS[which]
    p = root / RB.REBUILD_DIR / "plan.json"
    if not p.exists():
        raise SystemExit(f"{which}: brd-rebuild's plan is missing")
    why = B.seal_refusal(led, seals["plan"], B.file_sha(p))
    if why:
        raise SystemExit(f"{which}: brd-rebuild's plan: {why}")
    key, field = seals["entry"]
    ep = B.entry_json(B.REBUILD, root)
    rec = (led or {}).get(key) or {}
    want = (rec.get(field) or {}) if field else rec
    if not ep.exists() or want.get("sha256") != B.file_sha(ep):
        raise SystemExit(f"{which}: brd-rebuild's entry.json is not the one {key} seals")
    out = {"rebuild_plan": (json.loads(p.read_text()), B.file_sha(p)),
           "rebuild_entry": (json.loads(ep.read_text()), B.file_sha(ep)),
           "draw": (json.loads((root / "draw.json").read_text()), B.file_sha(root / "draw.json"))}
    for name in (B.MODEL, B.REBUILD):
        sp = B.score_json(name, root)
        if not sp.exists():
            raise SystemExit(f"{which}: {name}'s score.json is missing")
        out[f"score:{name}"] = (json.loads(sp.read_text()), B.file_sha(sp))
    return out


def stored_crunch(ctx, srcs):
    """The stored crunch songs (board_dyn.STORED_RULE) in run order: the roots in order, each in tag order.
    -> [{"tag", "root", "session"}]."""
    out = []
    for which in ctx.roots:
        s = srcs[which]
        draw = {x["tag"]: x for x in s["draw"][0]["songs"]}
        for t in D.stored_songs(list(draw.values()), s["rebuild_entry"][0], "crunch"):
            pr = s["rebuild_plan"][0]["songs"].get(t)
            if not pr or not pr.get("carrier"):
                raise SystemExit(f"{t}: brd-rebuild's plan holds no carrier for a searched song")
            out.append({"tag": t, "root": which,
                        "session": str((draw[t].get("lender") or {}).get("session") or "").split("/")[-1]})
    tags = [s["tag"] for s in out]
    if len(set(tags)) != len(tags):
        raise SystemExit("a tag is on two roots: stop and audit")
    if tuple(ctx.roots) == D.PREMISE_ROOTS and len(out) != D.STORED_COUNTS["crunch"]:
        raise SystemExit(f"{len(out)} stored crunch songs, declared {D.STORED_COUNTS['crunch']}: stop and audit")
    return out


def window_file(ctx, s):
    t = s["tag"]
    return R.window_path(t, ctx.root) if s["root"] == "board" else P2.window_path(t, ctx.sroot)


def stem_of(ctx, s, want):
    import numpy as np

    stem = np.asarray(np.load(window_file(ctx, s))["stem"], np.float64)
    if npy_sha(stem) != want:
        raise SystemExit(f"{s['tag']}: the stem is not the one brd-rebuild's plan names")
    return stem


def stored_rebuild(ctx, s, pr):
    """brd-rebuild's stored rebuilt DI (C′'s output) and carrier, each checked against its sealed plan."""
    import numpy as np

    w = pathlib.Path(ctx.root_of(s["root"])) / RB.REBUILD_DIR
    dp, cp = w / "di" / f"{s['tag']}.npy", w / "carriers" / f"{s['tag']}.npy"
    if B.file_sha(dp) != pr["di_sha256"]:
        raise SystemExit(f"{s['tag']}: the stored rebuilt DI is not the plan's")
    car = np.load(cp).astype(np.float32)
    if npy_sha(car) != pr["carrier"]["sha256"]:
        raise SystemExit(f"{s['tag']}: the stored carrier is not the plan's")
    return np.asarray(np.load(dp), np.float64), car


# --- rows (zero renders) -------------------------------------------------------------------------------------------------------

def true_di_carrier(ctx, di, gin):
    """Q2: the true DI through the carrier rule, exempt from the placement check only. -> (carrier or None, check,
    placement exempted?)."""
    car, chk = ctx.carrier_checks(di, gin)
    if car is not None:
        return car, chk, False
    if B.carrier_refusal({**chk, "placement_ms": 0.0}) is None:          # only the placement failed
        return ctx.measure(di), chk, True
    return None, chk, False


def level_row(c, di):
    """(numpy.) The level oracle (board_dyn.LEVEL_RULE): the lag, the aligned DI section, the gain and its output.
    -> (output, lag, aligned DI, target, active, refinement history)."""
    import numpy as np

    from learn import rank_margin as RM

    lag = int(RM.gcc_lag(c, np.asarray(di, np.float64)[D.LEAD:], below_hz=D.LAG_BELOW_HZ, maxlag=D.LAG_MAX))
    da = D.aligned_section(di, lag, len(c))
    g, tgt, act, hist = D.oracle_gain(c, da)
    return c * D.gain_curve(g, len(c)), lag, da, tgt, act, hist


def beside(cprime_car, level_car, true_car, da, lag, tgt, act):
    """(numpy.) The carriers' figures beside (A1): each carrier's stats against the aligned stored DI, its 5-ms error
    against the target, the level carrier against the true-DI carrier, the long-term-spectrum change of the level
    carrier against C′'s carrier."""
    import numpy as np

    from learn import rank_margin as RM

    body = {k: (None if v is None else np.asarray(v, np.float64)[D.LEAD:])
            for k, v in (("cprime", cprime_car), ("level", level_car), ("true_di", true_car))}
    out = {}
    if body["true_di"] is not None:
        body["true_di"] = D.aligned_section(np.concatenate([np.zeros(D.LEAD), body["true_di"]]), lag, len(da))
    for k, x in body.items():
        if x is not None:
            out[k] = {**D.level_stats(x, da), "level_error_5ms": D.level_error(x, tgt, act)}
    if body["level"] is not None and body["true_di"] is not None:
        tt, ta = D.level_target(body["true_di"])
        out["level_vs_true_di_carrier_5ms"] = D.level_error(body["level"], tt, ta)
    if body["level"] is not None and body["cprime"] is not None:
        out["long_term_db"] = {f"{a}-{b} Hz": v for (a, b), v in
                               zip(RM.BANDS, RM.band_levels(body["level"], body["cprime"]))}
    return out


def do_rows(ctx):
    """Both rows' carriers (zero renders), once. -> (rows, sha256)."""
    import numpy as np

    require_no_stop(ctx.data)
    ctx.code_check()
    out = rows_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the rows are written once")
    srcs = {w: sources(ctx, w) for w in ctx.roots}
    songs = stored_crunch(ctx, srcs)
    recs, cars, miss_repro, miss_level, dropped = {}, {}, {}, {}, []
    for s in songs:
        t = s["tag"]
        pr = srcs[s["root"]]["rebuild_plan"][0]["songs"][t]
        stem = stem_of(ctx, s, pr["stem_sha256"])
        gin = silence_plus(stem)
        c, stored = stored_rebuild(ctx, s, pr)
        again, _ = ctx.carrier_checks(silence_plus(c), gin)
        if again is None or npy_sha(np.asarray(again, np.float32)) != pr["carrier"]["sha256"]:
            miss_repro[t] = "the carrier rule on the stored rebuilt DI is not the stored carrier"
        parts = ctx.parts(t, s["root"])
        di = np.asarray(parts["di"], np.float64)
        tcar, tchk, exempt = true_di_carrier(ctx, di, gin)
        y, lag, da, tgt, act, hist = level_row(c, di)
        pre = D.level_error(y, tgt, act)
        if not pre["median"] <= D.LEVEL_TOL_DB:
            miss_level[t] = pre
        lcar, lchk = ctx.carrier_checks(silence_plus(y), gin)
        drop = [w for w, x in ((D.ROW_TRUE_DI, tcar), (D.ROW_TRUE_LEVEL, lcar)) if x is None]
        if drop:
            dropped.append(t)
        cars[t] = {D.ROW_TRUE_DI: tcar, D.ROW_TRUE_LEVEL: lcar}
        recs[t] = {"root": s["root"], "session": s["session"], "fold": pr.get("fold"),
                   "amp": pr["amp"], "truth_amp": parts["truth_preset"]["amp"],
                   "right_amp": pr["amp"] == parts["truth_preset"]["amp"],
                   "inputs": {"stem_sha256": pr["stem_sha256"], "rebuilt_di_sha256": pr["di_sha256"],
                              "stored_carrier_sha256": pr["carrier"]["sha256"],
                              "true_di_sha256": npy_sha(np.asarray(parts["di"], np.float32))},
                   "lag_samples": lag, "level_check": {**pre, "refinements": hist, "tol_db": D.LEVEL_TOL_DB},
                   "checks": {D.ROW_TRUE_DI: {**{k: tchk.get(k) for k in CHECK_KEYS},
                                              "placement_exempt": exempt},
                              D.ROW_TRUE_LEVEL: {k: lchk.get(k) for k in CHECK_KEYS}},
                   "carriers": {w: (None if x is None else npy_sha(np.asarray(x, np.float32)))
                                for w, x in cars[t].items()},
                   "dropped": drop or None,
                   "beside": beside(stored, lcar, tcar, da, lag, tgt, act)}
        ctx.log(f"{t} ({s['root']}): lag {lag}; level before the rule {pre['median']:.3f} dB (p95 {pre['p95']:.2f}); "
                f"true DI {tchk.get('why') or 'passes'}{' (placement exempt)' if exempt else ''}; level carrier "
                f"{lchk.get('why') or 'passes'}")
    if miss_repro:
        write_stop(ctx, D.STOP_REASONS[0], miss_repro, "rows")
    if miss_level:
        write_stop(ctx, D.STOP_REASONS[2], miss_level, "rows")
    if len(dropped) >= D.FALLBACK_STOP:
        write_stop(ctx, D.STOP_REASONS[1], {t: recs[t]["checks"] for t in dropped}, "rows")
    for t, by in cars.items():
        if t in dropped:
            continue
        for w, x in by.items():
            p = carrier_path(w, t, ctx.data)
            if p.exists():
                raise SystemExit(f"{p} exists: never overwritten")
            p.parent.mkdir(parents=True, exist_ok=True)
            np.save(p, np.asarray(x, np.float32))
            if npy_sha(np.load(p)) != recs[t]["carriers"][w]:
                raise SystemExit(f"{t}: the stored {w} carrier is not the checked one")
    doc = {"schema": D.SCHEMAS["rows"], "commit": ctx.commit(), "rule": D.ROW_RULE, "level": D.LEVEL_RULE,
           "order": [s["tag"] for s in songs], "songs": recs, "dropped": dropped,
           "sources": {w: {k: v[1] for k, v in srcs[w].items()} for w in ctx.roots},
           "counts": {"songs": len(songs), "used": len(songs) - len(dropped), "dropped": len(dropped),
                      "right_amp": sum(1 for t in recs if recs[t]["right_amp"] and t not in dropped),
                      "placement_exempt": sum(1 for r in recs.values()
                                              if r["checks"][D.ROW_TRUE_DI]["placement_exempt"])},
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, json.loads(json.dumps(doc, default=float)))
    return doc, B.file_sha(out)


# --- the plan ---------------------------------------------------------------------------------------------------------------------

def declaration_refusal(led):
    """(Pure.) Why P1 may not be planned from origin/board's ledger entry, or None."""
    d = (led or {}).get(D.KEY)
    if not isinstance(d, dict):
        return f"{B.BOARD_REF} has no {D.KEY}: the declaration first"
    diff = sorted(k for k, v in D.declaration().items() if d.get(k) != v)
    if diff:
        return f"{D.KEY} on {B.BOARD_REF} is not the code's declaration ({diff})"
    return None


def j0_of(score_doc, t, half):
    v = (((score_doc.get("songs") or {}).get(t) or {}).get("j0_by_half") or {}).get(half)
    return float(v) if isinstance(v, (int, float)) and math.isfinite(v) and v > 0 else None


def do_plan(ctx):
    """P1's run plan (zero renders), once. -> (plan, sha256)."""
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
    srcs = {w: sources(ctx, w) for w in ctx.roots}
    if {w: {k: v[1] for k, v in srcs[w].items()} for w in ctx.roots} != rows["sources"]:
        raise SystemExit("a sealed source changed since rows.json")
    songs = {}
    for t in rows["order"]:
        if t in rows["dropped"]:
            continue
        r = rows["songs"][t]
        src = srcs[r["root"]]
        pr = src["rebuild_plan"][0]["songs"][t]
        for w in D.ROWS:
            if npy_sha(np.load(carrier_path(w, t, ctx.data))) != r["carriers"][w]:
                raise SystemExit(f"{t}: the stored {w} carrier is not the one rows.json names")
        mB, rB = j0_of(src[f"score:{B.MODEL}"][0], t, "B"), j0_of(src[f"score:{B.REBUILD}"][0], t, "B")
        if mB is None:
            raise SystemExit(f"{t}: brd-model's stored half-B J0 is missing")
        songs[t] = {"root": r["root"], "session": r["session"], "amp": pr["amp"], "select": pr["select"],
                    "truth_amp": r["truth_amp"], "right_amp": r["right_amp"], "start_sha256": pr["start_sha256"],
                    "stem_sha256": pr["stem_sha256"], "stored_carrier_sha256": pr["carrier"]["sha256"],
                    "carriers": r["carriers"], "model_j0": {h: j0_of(src[f"score:{B.MODEL}"][0], t, h) for h in "AB"},
                    "rebuild_j0": {h: j0_of(src[f"score:{B.REBUILD}"][0], t, h) for h in "AB"},
                    "rebuild_plan_sha256": src["rebuild_plan"][1], "rebuild_j0B": rB}
    order = [t for t in rows["order"] if t in songs]
    plan = {"schema": D.SCHEMAS["plan"], "commit": ctx.commit(), "rows_sha256": B.file_sha(rows_path(ctx.data)),
            "search_rule": D.SEARCH_RULE, "score_rule": D.SCORE_RULE,
            "budgets": {"step1": RB.SEARCH_RULE["step1"], "rooms": RB.SEARCH_RULE["rooms"],
                        "mics_eq": RB.SEARCH_RULE["mics_eq"]},
            "tolerance": SS.START_TOL, "lag": RB.LAG, "lag_flag_samples": D.LAG_FLAG_SAMPLES, "half": B.SEARCH_HALF,
            "held_half": B.HELD_HALF, "x_floor": D.X_FLOOR, "order": order, "first": order[:FIRST], "songs": songs,
            "dropped": rows["dropped"], "sources": rows["sources"], "render_path": B.RENDER_PATH,
            "time": time.strftime("%Y-%m-%d %H:%M:%S"), "ledger": f"{B.LEDGER_ID} {D.KEY_PREMISE}"}
    save_once(out, json.loads(json.dumps(plan, default=float)))
    return plan, B.file_sha(out)


def require_plan_seal(ctx):
    """Refuse unless origin/board's `phase_board_dyn_premise` names plan.json's and rows.json's sha256. -> plan."""
    p = plan_path(ctx.data)
    if not p.exists():
        raise SystemExit(f"{p}: no plan (`plan` first)")
    sha = B.file_sha(p)
    led = ctx.ledger()
    why = B.seal_refusal(led, D.KEY_PREMISE, sha) or B.seal_refusal(led, D.KEY_PREMISE, B.file_sha(rows_path(ctx.data)),
                                                                    "rows_sha256")
    if why:
        raise SystemExit(why)
    plan = json.loads(p.read_text())
    plan["sha256"] = sha
    return plan


# --- the song's inputs ------------------------------------------------------------------------------------------------------------

def start_doc(ctx, t, sr):
    """brd-model's sealed preset for the song on its root (the start), checked against the plan."""
    if sr["root"] == "board":
        e, docs = BSR.model_entry(ctx)
        sha, doc = e["presets"][t], docs[t]
    else:
        why = P2.entries_seal_refusal(ctx.ledger(), ctx.sroot)
        if why:
            raise SystemExit(f"the screen root's entries: {why}")
        doc = P2.model_doc(json.loads(P2.preset_path(t, ctx.sroot).read_text()))
        sha = hashlib.sha256(B.preset_bytes(doc)).hexdigest()
    if sha != sr["start_sha256"]:
        raise SystemExit(f"{t}: brd-model's sealed preset is not the plan's start")
    return doc


def song_inputs(ctx, t, plan):
    """(part, the stem blanked outside half A, brd-model's preset doc, the stem), every hash checked."""
    from learn import board_ceil as BCE

    sr = plan["songs"][t]
    doc = start_doc(ctx, t, sr)
    stem = stem_of(ctx, {"tag": t, "root": sr["root"]}, sr["stem_sha256"])
    ref = BCE.blank_truth(stem)
    why = BCE.blank_refusal(ref)
    if why:
        raise SystemExit(f"{t}: {why}")
    return {"pkey": t, "amp": sr["amp"], "select": sr["select"]}, ref, doc, stem


def row_carrier(ctx, row, t, plan):
    import numpy as np

    x32 = np.load(carrier_path(row, t, ctx.data)).astype(np.float32)
    if npy_sha(x32) != plan["songs"][t]["carriers"][row]:
        raise SystemExit(f"{t}: the {row} carrier is not the plan's")
    return x32


def run_song(ctx, t, plan, x32, out, start_out, base):
    """One song's search through the carrier x32 (renders), its record written once to `out`: brd-rebuild's
    (`board_search_run.stage`, the J0 judge on the carrier against the blanked stem, lag 0, START_TOL, budget 200);
    the start reference by `board_rebuild_run.start_reference` at `start_out`. -> the record."""
    from learn import scratch_search as SS

    part, ref, sdoc, stem = song_inputs(ctx, t, plan)
    base = {**base, "tag": t, "plan_sha256": plan["sha256"], "carrier_sha256": npy_sha(x32), "lag": RB.LAG}
    form, start, bad = BSR.choose_start(sdoc["settings"], part["amp"])
    if form is None:
        rec = {**base, "part": t, "refused": {"start_changes_what_sounds": bad}, "renders": 0, "start_renders": 0}
        save_once(out, rec)
        return rec
    judge = BSR.j0_judge(x32, ref, RB.LAG, B.SEARCH_HALF)
    sref, used, lag = R.start_reference(ctx, t, plan, part, x32, judge, start, stem, path=start_out)
    rec = BSR.stage(part, x32, judge, ctx.renderer(), ctx.lists(), start, sref, SS.START_TOL, log=ctx.log,
                    budget=SS.BUDGET)
    rec = {**base, **rec, "start_form": form, "start_form_changes": bad, "start_renders": used, "lag_estimate": lag,
           "lag_flagged": RB.lag_flag(lag)}
    save_once(out, rec)
    return rec


# --- repro (A6; renders) -------------------------------------------------------------------------------------------------------

def stored_start(ctx, t, sr):
    """brd-rebuild's stored start reference for the song (its own run folder), tied to its plan and carrier."""
    p = pathlib.Path(ctx.root_of(sr["root"])) / RB.REBUILD_DIR / "runs" / t / "start.json"
    rec = read_json(p)
    if rec is None or rec.get("input_sha256") != sr["stored_carrier_sha256"] \
            or rec.get("plan_sha256") != sr["rebuild_plan_sha256"]:
        return None
    return rec


def do_repro(ctx):
    """A6: brd-rebuild's start reference on the plan's first two songs, through October's stored carrier on this path
    (2 renders a song). -> the record."""
    import numpy as np

    plan = require_plan_seal(ctx)
    ctx.code_check(plan)
    require_no_stop(ctx.data)
    if repro_path(ctx.data).exists():
        return read_json(repro_path(ctx.data))
    ctx.machine_check()
    songs, bad = {}, {}
    for t in plan["first"]:
        sr = plan["songs"][t]
        root = pathlib.Path(ctx.root_of(sr["root"])) / RB.REBUILD_DIR / "carriers" / f"{t}.npy"
        x32 = np.load(root).astype(np.float32)
        if npy_sha(x32) != sr["stored_carrier_sha256"]:
            raise SystemExit(f"{t}: brd-rebuild's stored carrier is not the plan's")
        st = stored_start(ctx, t, sr)
        part, ref, sdoc, stem = song_inputs(ctx, t, plan)
        form, start, _ = BSR.choose_start(sdoc["settings"], part["amp"])
        if st is None or form is None:
            bad[t] = "skipped: no stored start reference for this carrier and plan, or no start form"
            songs[t] = {"skipped": True}
            continue
        ctx.disk_guard()
        judge = BSR.j0_judge(x32, ref, RB.LAG, B.SEARCH_HALF)
        v, used, lag = R.start_reference(ctx, t, plan, part, x32, judge, start, stem, path=repro_start_path(t, ctx.data))
        d = abs(math.log(v / st["value"])) if v > 0 and st["value"] > 0 else math.inf
        songs[t] = {"value": v, "stored": st["value"], "abs_ln": d, "renders": used, "lag_estimate": lag,
                    "passed": d <= D.X_FLOOR}
        if d > D.X_FLOOR:
            bad[t] = f"|ln| {d:.4f} over {D.X_FLOOR}"
        ctx.log(f"{t}: start reference {v:.5f} against the stored {st['value']:.5f}: |ln| {d:.4f}")
    if bad:
        write_stop(ctx, D.STOP_REASONS[3], {"songs": songs, "bad": bad}, "repro")
    rec = {"schema": D.SCHEMAS["repro"], "plan_sha256": plan["sha256"], "rule": D.REPRO_RULE, "songs": songs,
           "passed": True, "render_path": B.RENDER_PATH, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(repro_path(ctx.data), rec)
    return rec


def require_repro(ctx, plan):
    r = read_json(repro_path(ctx.data))
    if not r or not r.get("passed") or r.get("plan_sha256") != plan["sha256"]:
        raise SystemExit("A6's reproduction has not passed for this plan (`repro` first)")


# --- search (renders) -------------------------------------------------------------------------------------------------------------

def record_of(ctx, row, t):
    return BSR.chosen_record(read_json(search_path(row, t, ctx.data)), read_json(rerun_path(row, t, ctx.data)))


def refusal_reason(rec):
    """(Pure.) A record's refusal reason (brd-rebuild's), or None when it searched."""
    return R.refusal_reason(rec)


def first_lag_stop(ctx, row, plan):
    bad = {}
    for t in plan["first"]:
        s = read_json(start_path(row, t, ctx.data))
        if s is not None and RB.lag_flag(s.get("lag_estimate")):
            bad[t] = {"lag_estimate": s.get("lag_estimate"), "lag_error": s.get("lag_error")}
    if bad:
        write_stop(ctx, D.STOP_REASONS[4], {"row": row, "songs": bad}, f"search --row {row} --first 2")


def row_refusal(ctx, row, plan):
    """Why a row may not search, or None: the level row runs only on DYNP's call."""
    if row not in D.ROWS:
        return f"no row {row!r}: {D.ROWS}"
    if row == D.ROW_TRUE_LEVEL:
        di = row_view(ctx, D.ROW_TRUE_DI, plan)
        if di is None:
            return "dyn-true-di is not scored on every song yet: the level row waits"
        if not D.level_runs(di["all"]):
            return f"DYNP does not call the level row (dyn-true-di's mean {di['all']['mean']:+.4f}, above -0.10)"
    return None


def do_search(ctx, row, shard=(0, 1), first=0, rerun=False):
    """One shard of a row's searches (renders); each record written once. -> (renders, refused tags)."""
    plan = require_plan_seal(ctx)
    ctx.code_check(plan)
    require_no_stop(ctx.data)
    require_repro(ctx, plan)
    why = row_refusal(ctx, row, plan)
    if why:
        raise SystemExit(why)
    todo = R.mine(plan["order"], shard)
    if first:
        todo = [t for t in plan["first"] if t in todo][:first]
    elif not rerun:
        why = BSR.first_refusal(plan["first"], {t: record_of(ctx, row, t)[0] for t in plan["first"]})
        if why:
            raise SystemExit(why)
        first_lag_stop(ctx, row, plan)
    ctx.machine_check()
    total, refused, t0 = 0, [], time.time()
    for t in todo:
        out = search_path(row, t, ctx.data)
        if rerun:
            main = read_json(out)
            if main is None or not main.get("refused") or rerun_path(row, t, ctx.data).exists():
                continue
            out = rerun_path(row, t, ctx.data)
        if out.exists():
            continue
        ctx.disk_guard()
        x32 = row_carrier(ctx, row, t, plan)
        rec = run_song(ctx, t, plan, x32, out, start_path(row, t, ctx.data),
                       {"schema": D.SCHEMAS["run"], "row": row, "root": plan["songs"][t]["root"]})
        n = (rec.get("renders") or 0) + (rec.get("start_renders") or 0)
        total += n
        if rec.get("refused"):
            refused.append(t)
            ctx.log(f"{row} {t}: REFUSED ({refusal_reason(rec)})")
        ctx.log(f"{row} {t}: {n} renders (lag estimate {rec.get('lag_estimate')}); shard total {total} in "
                f"{time.time() - t0:.0f} s ({total / max(1.0, time.time() - t0) * 3600:.0f} an hour)")
    if first:
        first_lag_stop(ctx, row, plan)
    return total, refused


# --- score (renders) --------------------------------------------------------------------------------------------------------------

def control_refusal(ctx, t, which):
    """The song's stored truth control must exist and have passed (it is never re-rendered here)."""
    c = read_json(B.control_path(t, ctx.root_of(which)))
    if c is None or not c.get("passed"):
        return f"{t}: the stored truth control is missing or did not pass"
    return None


def do_score(ctx, row, shard=(0, 1)):
    """One shard of a row's scores (renders, 2 a song), each written once. -> renders."""
    plan = require_plan_seal(ctx)
    ctx.code_check(plan)
    require_no_stop(ctx.data)
    if row not in D.ROWS:
        raise SystemExit(f"no row {row!r}")
    todo = R.mine(plan["order"], shard)
    recs = {}
    for t in todo:
        rec, how = record_of(ctx, row, t)
        if rec is None:
            raise SystemExit(f"{row} {t}: not searched")
        if rec.get("plan_sha256") != plan["sha256"]:
            raise SystemExit(f"{row} {t}: searched under another plan")
        if refusal_reason(rec) and how == "first" and any(k in rec["refused"] for k in TECHNICAL):
            raise SystemExit(f"{row} {t}: a technical refusal not yet rerun once (`search --rerun` first)")
        recs[t] = rec
    ctx.machine_check()
    total = 0
    for t in todo:
        out = score_path(row, t, ctx.data)
        if out.exists():
            continue
        sr, rec = plan["songs"][t], recs[t]
        base = {"schema": D.SCHEMAS["score"], "row": row, "tag": t, "plan_sha256": plan["sha256"],
                "model_j0": sr["model_j0"], "rebuild_j0": sr["rebuild_j0"], "render_path": B.RENDER_PATH,
                "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        why = refusal_reason(rec)
        if why:
            save_once(out, {**base, "fallback": why, "j0": None, "ln_B": 0.0, "ln_A": 0.0, "renders": 0})
            ctx.log(f"{row} {t}: fallback ({why}): ln 0, no render")
            continue
        doc = B.preset_doc(rec["answer"]["select"], rec["answer"]["settings"])
        on = B.time_effects_on(doc["settings"])
        if on:
            raise SystemExit(f"{row} {t}: time effects on {on}: stop, for the orchestrator")
        why = control_refusal(ctx, t, sr["root"])
        if why:
            raise SystemExit(why)
        ctx.disk_guard()
        parts = ctx.parts(t, sr["root"])
        y, pre = B.render_preset(parts["di"], doc)
        j0 = B.judge_truth(parts["truth"], y, parts["di"])
        ln = {h: (math.log(j0[h] / sr["model_j0"][h]) if sr["model_j0"].get(h) and math.isfinite(j0[h]) and j0[h] > 0
                  else None) for h in "AB"}
        from learn import audibility_measure as AM

        save_once(out, json.loads(json.dumps(
            {**base, "fallback": None, "j0": j0, "ln_B": ln["B"], "ln_A": ln["A"], "renders": 2, "preroll_s": pre,
             "preset_sha256": hashlib.sha256(B.preset_bytes(doc)).hexdigest(), "render_sha256": AM.audio_sha(y),
             "knobs": B.knob_record(doc, parts["truth_preset"])}, default=float)))
        total += 2
        ctx.log(f"{row} {t}: J0 A {j0['A']:.4f} B {j0['B']:.4f}; ln B against brd-model {ln['B']}")
    return total


# --- the rows' reads and DYNP (zero renders) --------------------------------------------------------------------------------------

def _jk(pairs):
    return S.jk_row(pairs)


def row_view(ctx, row, plan):
    """A row's read (board_dyn.PREMISE_RULE) when every plan song is scored, else None: "all" (deciding), and beside
    "by_amp", "by_session", "half_A", "search_view" (the search's own half-A view through its carrier: ln(final /
    start reference)), "rebuild_stored" (brd-rebuild / brd-model on the same songs), "fallbacks", "songs"."""
    recs = {t: read_json(score_path(row, t, ctx.data)) for t in plan["order"]}
    if any(r is None for r in recs.values()):
        return None
    songs = plan["songs"]
    pairs = [(t, r["ln_B"]) for t, r in recs.items()]
    out = {"all": _jk(pairs),
           "by_amp": {"right": _jk([(t, v) for t, v in pairs if songs[t]["right_amp"]]),
                      "wrong": _jk([(t, v) for t, v in pairs if not songs[t]["right_amp"]])},
           "by_session": {s: _jk([(t, v) for t, v in pairs if songs[t]["session"] == s])
                          for s in sorted({songs[t]["session"] for t in recs})},
           "half_A": _jk([(t, r["ln_A"]) for t, r in recs.items()]),
           "fallbacks": sorted(t for t, r in recs.items() if r.get("fallback"))}
    view = []
    for t in recs:
        rec, _ = record_of(ctx, row, t)
        fin = ((rec or {}).get("final_fresh") or {}).get("value")
        ref = (((rec or {}).get("step1") or {}).get("start") or {}).get("ref_value")
        view.append((t, math.log(fin / ref) if fin and ref and fin > 0 and ref > 0 else None))
    out["search_view"] = _jk(view)
    out["rebuild_stored"] = _jk([(t, math.log(songs[t]["rebuild_j0"]["B"] / songs[t]["model_j0"]["B"]))
                                 for t in recs if songs[t]["rebuild_j0"].get("B")])
    out["songs"] = {t: {"ln_B": r["ln_B"], "ln_A": r["ln_A"], "fallback": r.get("fallback"),
                        "right_amp": songs[t]["right_amp"], "session": songs[t]["session"],
                        "search_view": dict(view)[t]} for t, r in recs.items()}
    return out


def fallback_stop(ctx, plan, view, row):
    n = len(plan.get("dropped") or []) + len(view["fallbacks"])
    if n >= D.FALLBACK_STOP:
        write_stop(ctx, D.STOP_REASONS[1], {"row": row, "dropped": plan.get("dropped"),
                                            "fallbacks": view["fallbacks"]}, f"outcome ({row})")


def do_need_level(ctx):
    """DYNP's call for the second row (zero renders): True when dyn-true-level runs."""
    plan = require_plan_seal(ctx)
    require_no_stop(ctx.data)
    di = row_view(ctx, D.ROW_TRUE_DI, plan)
    if di is None:
        raise SystemExit("dyn-true-di is not scored on every song")
    fallback_stop(ctx, plan, di, D.ROW_TRUE_DI)
    return D.level_runs(di["all"]), di["all"]


def do_outcome(ctx, phase):
    """P1's coded cell (zero renders): outcome.json once. -> (outcome, sha256)."""
    if phase != "premise":
        raise SystemExit("`outcome --phase stored` waits for U3 (O1: no code beyond P1 before its cell)")
    plan = require_plan_seal(ctx)
    out = outcome_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    stop = read_json(stop_path(ctx.data))
    views = {}
    if stop is None:
        views[D.ROW_TRUE_DI] = row_view(ctx, D.ROW_TRUE_DI, plan)
        if views[D.ROW_TRUE_DI] is None:
            raise SystemExit("dyn-true-di is not scored on every song")
        fallback_stop(ctx, plan, views[D.ROW_TRUE_DI], D.ROW_TRUE_DI)
        if D.level_runs(views[D.ROW_TRUE_DI]["all"]):
            views[D.ROW_TRUE_LEVEL] = row_view(ctx, D.ROW_TRUE_LEVEL, plan)
            if views[D.ROW_TRUE_LEVEL] is None:
                raise SystemExit("dyn-true-level is not scored on every song: DYNP calls it before the cell")
            fallback_stop(ctx, plan, views[D.ROW_TRUE_LEVEL], D.ROW_TRUE_LEVEL)
    cell = D.dynp_outcome({w: (v or {}).get("all") and {**v["all"], "by_amp": v["by_amp"]} for w, v in views.items()},
                          stopped=stop)
    doc = {"schema": D.SCHEMAS["outcome"], "phase": "premise", "plan_sha256": plan["sha256"], "cell": cell,
           "rows": views, "stop": stop, "oracle_note": D.DRIFT_SIGNALS[0], "home_ground": D.HOME_GROUND_NOTE,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, json.loads(json.dumps(doc, default=float)))
    return doc, B.file_sha(out)


# --- the command line ------------------------------------------------------------------------------------------------------------

def cmd_rows(args):
    doc, sha = do_rows(_ctx(args))
    for t in doc["order"]:
        r = doc["songs"][t]
        print(f"{t} {r['root']:6s} {r['session'][:24]:24s} {r['amp']}/{r['truth_amp']} lag {r['lag_samples']:+d} "
              f"level {r['level_check']['median']:.3f} dB; true DI {r['checks'][D.ROW_TRUE_DI]['why'] or 'passes'}"
              f"{' (placement exempt)' if r['checks'][D.ROW_TRUE_DI]['placement_exempt'] else ''}; level carrier "
              f"{r['checks'][D.ROW_TRUE_LEVEL]['why'] or 'passes'}{' DROPPED' if r['dropped'] else ''}")
    print(f"BOARD-DYN ROWS DONE: {doc['counts']}; rows.json sha256 {sha}")


def cmd_plan(args):
    plan, sha = do_plan(_ctx(args))
    print(f"BOARD-DYN PLAN DONE: {len(plan['order'])} songs, first {plan['first']}; for {D.KEY_PREMISE}: "
          f"{json.dumps({'sha256': sha, 'rows_sha256': plan['rows_sha256'], 'commit': plan['commit']})}")


def cmd_repro(args):
    rec = do_repro(_ctx(args))
    print(f"BOARD-DYN REPRO PASSED: {json.dumps({t: s.get('abs_ln') for t, s in rec['songs'].items()})}", flush=True)


def cmd_search(args):
    n, refused = do_search(_ctx(args), args.row, args.shard, args.first, args.rerun)
    print(f"BOARD-DYN SEARCH DONE {args.row} {args.shard[0]}/{args.shard[1]}: {n} renders; refused {refused}", flush=True)


def cmd_score(args):
    n = do_score(_ctx(args), args.row, args.shard)
    print(f"BOARD-DYN SCORE DONE {args.row} {args.shard[0]}/{args.shard[1]}: {n} renders", flush=True)


def cmd_need_level(args):
    runs, row = do_need_level(_ctx(args))
    print(f"dyn-true-di: mean {row['mean']:+.4f} [{row.get('lo90')}, {row.get('hi90')}] over {row['songs']} songs; "
          f"the level row {'RUNS' if runs else 'does not run (the cell is final)'}", flush=True)
    sys.exit(LEVEL_EXIT[runs])


def cmd_outcome(args):
    doc, sha = do_outcome(_ctx(args), args.phase)
    c = doc["cell"]
    print(f"BOARD-DYN OUTCOME {c['code']}: {c['then']}\nstate {json.dumps(c['state'])}")
    for w, v in doc["rows"].items():
        a = v["all"]
        print(f"  {w}: mean {a['mean']:+.4f} [{a.get('lo90')}, {a.get('hi90')}] over {a['songs']} songs (oracle row, "
              "a diagnostic)")
    print(f"for {D.KEY_PREMISE_OUT}: {json.dumps({'code': c['code'], 'sha256': sha})}")


def main(argv=None):
    from learn import board_build as BB

    ap = argparse.ArgumentParser(prog="learn.board_dyn_check", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("rows", cmd_rows), ("plan", cmd_plan), ("repro", cmd_repro), ("search", cmd_search),
                     ("score", cmd_score), ("need-level", cmd_need_level), ("outcome", cmd_outcome)):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(B.DATA))
        if name in ("search", "score"):
            p.add_argument("--row", required=True, choices=D.ROWS)
            p.add_argument("--shard", type=BB.shard, default=(0, 1))
        if name == "search":
            p.add_argument("--first", type=int, default=0)
            p.add_argument("--rerun", action="store_true")
        if name == "outcome":
            p.add_argument("--phase", required=True, choices=("premise", "stored"))
        p.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
