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
    $MAIN -u -m learn.board_dyn_check ruleflip --shard k/3 --data-dir ~/ndsp-presets   # the rule-flip check, 12 a song
    $MAIN -m learn.board_dyn_check ruleflip-outcome --data-dir ~/ndsp-presets          # DYNR, ruleflip.json once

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

After the code review (PASS WITH AMENDMENTS, 2026-12-06; ledger `phase_board_dyn_amend`, which `plan` compares):
- rows.json also holds, at zero renders, the offered raw-DI carrier (dyn-raw-di: the stored true DI with the LUFS step
  only; searched and scored only once origin/board holds `phase_board_dyn_raw_di`, the user's yes; never deciding),
  and beside each song: the true-DI carrier against the raw DI, brd-rebuild's stored carrier against raw C′, and the
  oracle gain's range and largest step (amendment 1 and its note).
- Every start, search and score record carries `render_path`; repro, search and score refuse a render path other than
  the plan's; outcome refuses unless `board.render_path_refusal` passes over everything it reads (amendment 2).
- A scored song whose J0 is not finite or not positive writes stop.json: no song leaves a row unseen (amendment 4).
- Beside each row: ln against brd-model's X-rendered half-B J0 where phase_board_x_parity holds it (the note).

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
ALL_ROWS = D.ROWS + (D.ROW_RAW_DI, D.ROW_CPRIME_LUFS)   # the premise rows, the raw-DI row, the deployable row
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

    def __init__(self, *a, roots=None, carrier_checks=None, measure=None, parts=None, lufs=None, **k):
        super().__init__(*a, **k)
        self.sroot = S.screen_root(self.data)
        self.roots = tuple(roots or D.PREMISE_ROOTS)
        self._carrier_checks, self._measure, self._parts, self._lufs = carrier_checks, measure, parts, lufs

    def lufs(self, x):
        """The LUFS step alone (`direc_check.to_lufs`, -22.9 LUFS, no EQ): the raw-DI row's levelling."""
        import numpy as np

        if self._lufs is not None:
            return np.asarray(self._lufs(x), np.float32)
        from learn.direc_check import to_lufs

        return np.asarray(to_lufs(np.asarray(x, np.float64)), np.float32)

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

def is_cprime(plan):
    """(Pure.) The dyn-cprime-lufs row's own plan (it has a parent: P1's sealed plan)."""
    return bool((plan or {}).get("parent_plan_sha256"))


def require_no_stop(data=None, plan=None):
    """P1's stop.json stops every step; the dyn-cprime-lufs row's own stop (cprime-stop.json) stops that row only."""
    for p, key in ((stop_path(data), D.KEY_PREMISE_STOP),) + (((proot(data) / "cprime-stop.json", D.KEY_CPRIME),)
                                                              if is_cprime(plan) else ()):
        s = read_json(p)
        if s is not None:
            raise SystemExit(f"{s.get('code')} at {s.get('step')}: {s.get('reason')}; seal it under {key} "
                             f"(sha256 {B.file_sha(p)})")


def write_stop(ctx, reason, numbers, step, plan=None):
    """stop.json (or, for the dyn-cprime-lufs row, cprime-stop.json), written once; then the step refuses with its
    sha256 for the ledger."""
    cp = is_cprime(plan)
    code, p = ("DYNC-stopped", proot(ctx.data) / "cprime-stop.json") if cp else ("DYNP-stopped", stop_path(ctx.data))
    rec = {"schema": D.SCHEMAS["stop"], "code": code, "reason": reason, "numbers": numbers, "step": step,
           "next": "nothing proceeds; to the orchestrator", "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(p, json.loads(json.dumps(rec, default=float)))
    raise SystemExit(f"{code}: {reason} ({step}); for the ledger: {json.dumps({'code': code, 'sha256': B.file_sha(p)})}")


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
    return c * D.gain_curve(g, len(c)), lag, da, tgt, act, hist, g


def raw_di_carrier(ctx, di):
    """The offered raw-DI row's carrier (board_dyn.RAW_DI_RULE): the stored true DI with the LUFS step only, checked
    for finite, length and activity (placement exempt, as Q2). -> (carrier or None, check)."""
    import numpy as np

    from learn import ear_vreal as E

    x = ctx.lufs(di)
    rec = {"finite": bool(np.isfinite(x).all()), "samples": int(len(x)), "activity": None, "placement_ms": None}
    if rec["finite"] and len(x) > D.LEAD and np.any(x):
        rec["activity"] = E.activity(np.asarray(x[D.LEAD:], np.float64))
    rec["why"] = B.carrier_refusal({**rec, "placement_ms": 0.0}) if rec["activity"] else "silent or not finite"
    return (x if rec["why"] is None else None), rec


def versus(x, ref):
    """(numpy.) x against ref at unit RMS, same timing: the review's stats, the correlation and the three-band
    long-term difference (`rank_margin.band_levels`)."""
    import numpy as np

    from learn import rank_margin as RM

    n = min(len(x), len(ref))
    a, b = np.asarray(x, np.float64)[:n], np.asarray(ref, np.float64)[:n]
    return {**D.level_stats(a, b), "correlation": float(np.corrcoef(a, b)[0, 1]),
            "bands_db": {f"{lo}-{hi} Hz": v for (lo, hi), v in zip(RM.BANDS, RM.band_levels(a, b))}}


def gain_figures(g):
    """(numpy.) The oracle gain's range and its largest frame-to-frame step, in dB (the review's note)."""
    import numpy as np

    g = np.asarray(g, np.float64)
    return {"min_db": float(g.min()), "max_db": float(g.max()),
            "largest_step_db": float(np.max(np.abs(np.diff(g)))) if len(g) > 1 else 0.0}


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
        rcar, rchk = raw_di_carrier(ctx, di)
        y, lag, da, tgt, act, hist, g = level_row(c, di)
        pre = D.level_error(y, tgt, act)
        if not pre["median"] <= D.LEVEL_TOL_DB:
            miss_level[t] = pre
        lcar, lchk = ctx.carrier_checks(silence_plus(y), gin)
        drop = [w for w, x in ((D.ROW_TRUE_DI, tcar), (D.ROW_TRUE_LEVEL, lcar)) if x is None]
        if drop:
            dropped.append(t)
        cars[t] = {D.ROW_TRUE_DI: tcar, D.ROW_TRUE_LEVEL: lcar, D.ROW_RAW_DI: rcar}
        side = beside(stored, lcar, tcar, da, lag, tgt, act)
        side["oracle_gain"] = gain_figures(g)
        side["raw_cprime_vs_stored_carrier"] = versus(np.asarray(stored, np.float64)[D.LEAD:], c)
        if tcar is not None:
            side["true_di_carrier_vs_raw_di"] = versus(np.asarray(tcar, np.float64)[D.LEAD:], di[D.LEAD:])
        recs[t] = {"root": s["root"], "session": s["session"], "fold": pr.get("fold"),
                   "amp": pr["amp"], "truth_amp": parts["truth_preset"]["amp"],
                   "right_amp": pr["amp"] == parts["truth_preset"]["amp"],
                   "inputs": {"stem_sha256": pr["stem_sha256"], "rebuilt_di_sha256": pr["di_sha256"],
                              "stored_carrier_sha256": pr["carrier"]["sha256"],
                              "true_di_sha256": npy_sha(np.asarray(parts["di"], np.float32))},
                   "lag_samples": lag, "level_check": {**pre, "refinements": hist, "tol_db": D.LEVEL_TOL_DB},
                   "checks": {D.ROW_TRUE_DI: {**{k: tchk.get(k) for k in CHECK_KEYS},
                                              "placement_exempt": exempt},
                              D.ROW_TRUE_LEVEL: {k: lchk.get(k) for k in CHECK_KEYS},
                              D.ROW_RAW_DI: {**{k: rchk.get(k) for k in CHECK_KEYS}, "placement_exempt": True}},
                   "carriers": {w: (None if x is None else npy_sha(np.asarray(x, np.float32)))
                                for w, x in cars[t].items()},
                   "dropped": drop or None,
                   "beside": side}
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
            if x is None:                                  # the raw-DI row's carrier only: no drop rule (an offer)
                continue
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
    """(Pure.) Why P1 may not be planned from origin/board's ledger entry, or None: `phase_board_dyn` holds the
    declaration as declared, and `phase_board_dyn_amend` (the code review's amendments) the code's current one."""
    for key, want in ((D.KEY, D.declaration(v1=True)), (D.KEY_AMEND, D.declaration())):
        d = (led or {}).get(key)
        if not isinstance(d, dict):
            return f"{B.BOARD_REF} has no {key}: the declaration first"
        diff = sorted(k for k, v in want.items() if d.get(k) != v)
        if diff:
            return f"{key} on {B.BOARD_REF} is not the code's declaration ({diff})"
    return None


def model_x(ctx, which):
    """brd-model's X-rendered J0 per song from phase_board_x_parity's sealed x-parity.json (the board root only; the
    review's note, beside). -> ({tag: {"preset_sha256", "j0_x"}}, sha256) or ({}, None)."""
    if which != "board":
        return {}, None
    p = pathlib.Path(ctx.root) / "x-parity.json"
    if not p.exists() or B.seal_refusal(ctx.ledger(), "phase_board_x_parity", B.file_sha(p)):
        return {}, None
    rows = json.loads(p.read_text()).get("rows") or []
    return ({r["tag"]: {"preset_sha256": r.get("preset_sha256"), "j0_x": r.get("j0_x")} for r in rows
             if r.get("entry") == B.MODEL}, B.file_sha(p))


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
    xs = {w: model_x(ctx, w) for w in ctx.roots}
    songs = {}
    for t in rows["order"]:
        if t in rows["dropped"]:
            continue
        r = rows["songs"][t]
        src = srcs[r["root"]]
        pr = src["rebuild_plan"][0]["songs"][t]
        for w in ALL_ROWS:
            if r["carriers"].get(w) is not None and \
                    npy_sha(np.load(carrier_path(w, t, ctx.data))) != r["carriers"][w]:
                raise SystemExit(f"{t}: the stored {w} carrier is not the one rows.json names")
        xr = xs[r["root"]][0].get(t) or {}
        mx = xr.get("j0_x") if xr.get("preset_sha256") == pr["start_sha256"] else None
        mB, rB = j0_of(src[f"score:{B.MODEL}"][0], t, "B"), j0_of(src[f"score:{B.REBUILD}"][0], t, "B")
        if mB is None:
            raise SystemExit(f"{t}: brd-model's stored half-B J0 is missing")
        songs[t] = {"root": r["root"], "session": r["session"], "amp": pr["amp"], "select": pr["select"],
                    "truth_amp": r["truth_amp"], "right_amp": r["right_amp"], "start_sha256": pr["start_sha256"],
                    "stem_sha256": pr["stem_sha256"], "stored_carrier_sha256": pr["carrier"]["sha256"],
                    "carriers": r["carriers"], "model_j0": {h: j0_of(src[f"score:{B.MODEL}"][0], t, h) for h in "AB"},
                    "rebuild_j0": {h: j0_of(src[f"score:{B.REBUILD}"][0], t, h) for h in "AB"},
                    "rebuild_plan_sha256": src["rebuild_plan"][1], "rebuild_j0B": rB, "model_j0_x": mx}
    order = [t for t in rows["order"] if t in songs]
    rows_order = {w: list(order) for w in D.ROWS}
    rows_order[D.ROW_RAW_DI] = [t for t in order if songs[t]["carriers"].get(D.ROW_RAW_DI)]
    plan = {"schema": D.SCHEMAS["plan"], "commit": ctx.commit(), "rows_sha256": B.file_sha(rows_path(ctx.data)),
            "search_rule": D.SEARCH_RULE, "score_rule": D.SCORE_RULE,
            "budgets": {"step1": RB.SEARCH_RULE["step1"], "rooms": RB.SEARCH_RULE["rooms"],
                        "mics_eq": RB.SEARCH_RULE["mics_eq"]},
            "tolerance": SS.START_TOL, "lag": RB.LAG, "lag_flag_samples": D.LAG_FLAG_SAMPLES, "half": B.SEARCH_HALF,
            "held_half": B.HELD_HALF, "x_floor": D.X_FLOOR, "order": order, "first": order[:FIRST], "songs": songs,
            "rows_order": rows_order, "model_x_sha256": {w: xs[w][1] for w in ctx.roots},
            "dropped": rows["dropped"], "sources": rows["sources"], "render_path": B.RENDER_PATH,
            "time": time.strftime("%Y-%m-%d %H:%M:%S"), "ledger": f"{B.LEDGER_ID} {D.KEY_PREMISE}"}
    save_once(out, json.loads(json.dumps(plan, default=float)))
    return plan, B.file_sha(out)


EXT_PLANS = {"cprime": ("cprime-plan.json", "cprime-rows.json", D.KEY_CPRIME_PLAN),           # the row's 12 songs
             "cprime-add": ("cprime-add-plan.json", "cprime-add-rows.json", D.KEY_CPRIME_ADD_PLAN)}   # the amendment


def require_plan_seal(ctx, row=None, ext=None):
    """Refuse unless origin/board's `phase_board_dyn_premise` names plan.json's and rows.json's sha256. For the
    dyn-cprime-lufs row, its own plans (EXT_PLANS: "cprime" by default, sealed as `phase_board_dyn_cprime_lufs_plan`;
    "cprime-add", the amendment's added songs, as `phase_board_dyn_cprime_lufs_amend_plan`). -> plan."""
    p, rp, key = plan_path(ctx.data), rows_path(ctx.data), D.KEY_PREMISE
    if row == D.ROW_CPRIME_LUFS:
        name, rows_name, key = EXT_PLANS[ext or "cprime"]
        p, rp = proot(ctx.data) / name, proot(ctx.data) / rows_name
    elif ext is not None:
        raise SystemExit(f"the plan {ext!r} is the dyn-cprime-lufs row's only")
    if not p.exists():
        raise SystemExit(f"{p}: no plan (`plan` first)")
    sha = B.file_sha(p)
    led = ctx.ledger()
    why = B.seal_refusal(led, key, sha) or B.seal_refusal(led, key, B.file_sha(rp), "rows_sha256")
    if why:
        raise SystemExit(why)
    plan = json.loads(p.read_text())
    plan["sha256"] = sha
    return plan


def cprime_plan_path(data=None):
    return proot(data) / "cprime-plan.json"


def cprime_rows_path(data=None):
    return proot(data) / "cprime-rows.json"


def cprime_stop_path(data=None):
    return proot(data) / "cprime-stop.json"


def cprime_outcome_path(data=None):
    return proot(data) / "cprime-outcome.json"


LEVEL_STEPS = {"rule": lambda ctx, x: ctx.measure(x), "lufs": lambda ctx, x: ctx.lufs(x)}   # board_dyn.LEVELLINGS


def checked_carrier(ctx, raw, gin, levelling):
    """`board_build.carrier_checks` with its levelling step a declared parameter (board_dyn.LEVELLINGS): "rule" is the
    board's carrier rule (song_bank.measure) and equals carrier_checks (tested); "lufs" is the LUFS step alone. Every
    other check unchanged: finite, length, both halves active, placed within 2 ms of the input. -> (carrier or None,
    check)."""
    import numpy as np

    from learn import ear_vreal as E
    from learn import scratch_codec as SC

    if levelling not in D.LEVELLINGS:
        raise SystemExit(f"no levelling {levelling!r}: {sorted(D.LEVELLINGS)}")
    raw = np.asarray(raw, np.float64)
    rec = {"finite": bool(np.isfinite(raw).all()), "samples": int(len(raw)), "activity": None, "placement_ms": None,
           "levelling": levelling}
    car = None
    if rec["finite"] and np.any(raw):
        car = np.asarray(LEVEL_STEPS[levelling](ctx, raw), np.float32)
        rec["finite"] = bool(np.isfinite(car).all())
    if car is not None and rec["finite"] and len(car) > D.LEAD:
        rec["activity"] = E.activity(np.asarray(car[D.LEAD:], np.float64))
        gin = np.asarray(gin, np.float64)
        if len(gin) == len(car):
            rec["placement_ms"] = float(SC.envelope_lag_ms(gin[D.LEAD:], np.asarray(car[D.LEAD:], np.float64)))
    rec["why"] = B.carrier_refusal(rec) if car is not None else ("silent" if rec["finite"] else "not finite")
    return (car if rec["why"] is None else None), rec


def do_cprime_rows(ctx):
    """dyn-cprime-lufs's carriers (zero renders), once: P1's 13 songs, brd-rebuild's stored rebuilt DI checked against
    its sealed plan, LUFS-levelled, the other checks unchanged. 3 or more dropped write cprime-stop.json. -> (doc, sha)."""
    import numpy as np

    base = require_plan_seal(ctx)
    ctx.code_check()
    out = cprime_rows_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    if read_json(cprime_stop_path(ctx.data)) is not None:
        raise SystemExit("cprime-stop.json stands: the row is stopped")
    srcs = {}
    songs, cars, dropped = {}, {}, []
    for t in base["order"]:
        sr = base["songs"][t]
        if sr["root"] not in srcs:
            srcs[sr["root"]] = sources(ctx, sr["root"])
        pr = srcs[sr["root"]]["rebuild_plan"][0]["songs"][t]
        if pr["carrier"]["sha256"] != sr["stored_carrier_sha256"]:
            raise SystemExit(f"{t}: brd-rebuild's plan is not the one P1's plan names")
        stem = stem_of(ctx, {"tag": t, "root": sr["root"]}, sr["stem_sha256"])
        c, _ = stored_rebuild(ctx, {"tag": t, "root": sr["root"]}, pr)
        car, chk = checked_carrier(ctx, silence_plus(c), silence_plus(stem), D.CPRIME_LEVELLING)
        songs[t] = {"check": chk, "rebuilt_di_sha256": pr["di_sha256"],
                    "carrier_sha256": None if car is None else npy_sha(car)}
        if car is None:
            dropped.append(t)
        else:
            cars[t] = car
        ctx.log(f"{t}: dyn-cprime-lufs carrier {chk['why'] or 'passes'} (placement {chk['placement_ms']} ms)")
    if len(dropped) >= D.FALLBACK_STOP:
        save_once(cprime_stop_path(ctx.data), {"code": "DYNC-stopped", "reason": D.STOP_REASONS[1],
                                                "dropped": {t: songs[t]["check"] for t in dropped}})
        raise SystemExit(f"dyn-cprime-lufs: {len(dropped)} carriers fail: stopped (cprime-stop.json)")
    for t, car in cars.items():
        p = carrier_path(D.ROW_CPRIME_LUFS, t, ctx.data)
        if p.exists():
            raise SystemExit(f"{p} exists: never overwritten")
        p.parent.mkdir(parents=True, exist_ok=True)
        np.save(p, np.asarray(car, np.float32))
        if npy_sha(np.load(p)) != songs[t]["carrier_sha256"]:
            raise SystemExit(f"{t}: the stored carrier is not the checked one")
    doc = {"schema": "board-dyn-cprime-rows-1", "commit": ctx.commit(), "parent_plan_sha256": base["sha256"],
           "rule": D.CPRIME_RULE, "levelling": D.CPRIME_LEVELLING, "order": list(base["order"]), "songs": songs,
           "dropped": dropped, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, json.loads(json.dumps(doc, default=float)))
    return doc, B.file_sha(out)


def do_cprime_plan(ctx):
    """dyn-cprime-lufs's own plan (zero renders), once: P1's sealed plan's songs, starts and scores, with this row's
    carriers, at this commit. Refuses unless origin/board holds phase_board_dyn_cprime_lufs equal to the code's
    declaration. -> (plan, sha256)."""
    import numpy as np

    out = cprime_plan_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    d = (ctx.ledger() or {}).get(D.KEY_CPRIME)
    if not isinstance(d, dict) or any(d.get(k) != v for k, v in D.cprime_declaration().items()):
        raise SystemExit(f"{D.KEY_CPRIME} on {B.BOARD_REF} is missing or not the code's declaration")
    ctx.code_check()
    base = require_plan_seal(ctx)
    rows = read_json(cprime_rows_path(ctx.data))
    if rows is None or rows.get("parent_plan_sha256") != base["sha256"] or rows.get("commit") != ctx.commit():
        raise SystemExit("cprime-rows.json is missing, or not made from P1's plan at this commit")
    used = [t for t in base["order"] if t not in rows["dropped"]]
    songs = {}
    for t in used:
        sha = rows["songs"][t]["carrier_sha256"]
        if npy_sha(np.load(carrier_path(D.ROW_CPRIME_LUFS, t, ctx.data))) != sha:
            raise SystemExit(f"{t}: the stored dyn-cprime-lufs carrier is not the one cprime-rows.json names")
        songs[t] = {**base["songs"][t], "carriers": {**base["songs"][t]["carriers"], D.ROW_CPRIME_LUFS: sha}}
    plan = {**{k: v for k, v in base.items() if k != "sha256"}, "schema": "board-dyn-cprime-plan-1",
            "commit": ctx.commit(), "parent_plan_sha256": base["sha256"],
            "rows_sha256": B.file_sha(cprime_rows_path(ctx.data)), "rule": D.CPRIME_RULE,
            "order": used, "first": used[:FIRST], "rows_order": {D.ROW_CPRIME_LUFS: used}, "songs": songs,
            "dropped": sorted(set(base["dropped"]) | set(rows["dropped"])),
            "time": time.strftime("%Y-%m-%d %H:%M:%S"), "ledger": f"{B.LEDGER_ID} {D.KEY_CPRIME_PLAN}"}
    save_once(out, json.loads(json.dumps(plan, default=float)))
    return plan, B.file_sha(out)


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


def start_reference(ctx, t, plan, part, x32, judge, start, stem, path):
    """`board_rebuild_run.start_reference`, line for line, with the record's `render_path` (the code review's
    amendment 2): the first evaluation step 1 asks for, rendered once in a fresh primed process through the carrier and
    judged as the search judges; the lag estimate beside (never used). Written once. -> (value, renders, lag)."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import local_objective as LO
    from learn import pretrain_set as PS

    path = pathlib.Path(path)
    sha = npy_sha(x32)
    if path.exists():
        rec = json.loads(path.read_text())
        if rec["input_sha256"] != sha or rec["plan_sha256"] != plan["sha256"]:
            raise SystemExit(f"{t}: start.json was made for another carrier or plan")
        return rec["value"], 0, rec.get("lag_estimate")
    xs = BSR.first_evaluation(start, part["amp"])
    if xs != LO.tdict(LO.sdict(start)):
        raise SystemExit(f"{t}: the first evaluation is not the priming sx1(start)")
    y = np.asarray(AM.fresh_render(ctx.renderer(), x32, part["select"], xs, xs), np.float64)
    v, pk, rsha = judge(y, xs)
    trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
    lag, err = None, None
    try:
        from analysis.aligned import estimate_lag

        lag = int(estimate_lag(np.asarray(stem, np.float64), [y[trim[0]:trim[1]]]))
    except Exception as ex:                       # noqa: BLE001  (beside only: an estimate that refuses is flagged)
        err = repr(ex)[:300]
    save_once(path, {"tag": t, "plan_sha256": plan["sha256"], "input_sha256": sha, "value": v, "peak_dbfs": pk,
                     "render_sha256": rsha, "renders": 2, "lag_estimate": lag, "lag_error": err,
                     "lag_flagged": RB.lag_flag(lag), "render_path": B.RENDER_PATH,
                     "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    return v, 2, lag


def path_refusal(plan):
    """(Pure.) Amendment 2: this process's render path must be the plan's."""
    now, want = B.render_path_id(B.RENDER_PATH), B.render_path_id(plan.get("render_path"))
    return None if now == want else f"this process renders on {now}, the plan on {want}: refused (render path)"


def require_path(plan):
    why = path_refusal(plan)
    if why:
        raise SystemExit(why)


def run_song(ctx, t, plan, x32, out, start_out, base):
    """One song's search through the carrier x32 (renders), its record written once to `out`: brd-rebuild's
    (`board_search_run.stage`, the J0 judge on the carrier against the blanked stem, lag 0, START_TOL, budget 200);
    the start reference by `start_reference` at `start_out`. -> the record (with its render_path)."""
    from learn import scratch_search as SS

    part, ref, sdoc, stem = song_inputs(ctx, t, plan)
    base = {**base, "tag": t, "plan_sha256": plan["sha256"], "carrier_sha256": npy_sha(x32), "lag": RB.LAG,
            "render_path": B.RENDER_PATH}
    form, start, bad = BSR.choose_start(sdoc["settings"], part["amp"])
    if form is None:
        rec = {**base, "part": t, "refused": {"start_changes_what_sounds": bad}, "renders": 0, "start_renders": 0}
        save_once(out, rec)
        return rec
    judge = BSR.j0_judge(x32, ref, RB.LAG, B.SEARCH_HALF)
    sref, used, lag = start_reference(ctx, t, plan, part, x32, judge, start, stem, start_out)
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
    require_path(plan)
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
        v, used, lag = start_reference(ctx, t, plan, part, x32, judge, start, stem, repro_start_path(t, ctx.data))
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
    """A6's reproduction passed for this plan (for the dyn-cprime-lufs row: for its parent, P1's plan: one path)."""
    r = read_json(repro_path(ctx.data))
    if not r or not r.get("passed") or r.get("plan_sha256") != (plan.get("parent_plan_sha256") or plan["sha256"]):
        raise SystemExit("A6's reproduction has not passed for this plan (`repro` first)")


# --- search (renders) -------------------------------------------------------------------------------------------------------------

def record_of(ctx, row, t):
    return BSR.chosen_record(read_json(search_path(row, t, ctx.data)), read_json(rerun_path(row, t, ctx.data)))


def refusal_reason(rec):
    """(Pure.) A record's refusal reason (brd-rebuild's), or None when it searched."""
    return R.refusal_reason(rec)


def row_order(plan, row):
    """(Pure.) A row's songs in run order: the plan's rows_order where it has one (the raw-DI row's: the songs whose
    raw carrier passed; the dyn-cprime-lufs plan's: its own row only), else the plan's order."""
    ro = plan.get("rows_order")
    if ro is not None:
        return list(ro.get(row) or [])
    return [] if row == D.ROW_RAW_DI else list(plan["order"])


def first_of(plan, row):
    return row_order(plan, row)[:FIRST]


def first_lag_stop(ctx, row, plan):
    bad = {}
    for t in first_of(plan, row):
        s = read_json(start_path(row, t, ctx.data))
        if s is not None and RB.lag_flag(s.get("lag_estimate")):
            bad[t] = {"lag_estimate": s.get("lag_estimate"), "lag_error": s.get("lag_error")}
    if bad:
        write_stop(ctx, D.STOP_REASONS[4], {"row": row, "songs": bad}, f"search --row {row} --first 2", plan)


def row_refusal(ctx, row, plan):
    """Why a row may not search, or None: the level row runs only on DYNP's call; the raw-DI row only on the user's
    yes (origin/board holds phase_board_dyn_raw_di)."""
    if row not in ALL_ROWS:
        return f"no row {row!r}: {ALL_ROWS}"
    if row == D.ROW_CPRIME_LUFS:
        if not is_cprime(plan) or not isinstance((ctx.ledger() or {}).get(plan.get("seal_key", D.KEY_CPRIME_PLAN)), dict):
            return f"dyn-cprime-lufs runs only on its own plan, sealed as {D.KEY_CPRIME_PLAN}"
    elif is_cprime(plan):
        return f"the dyn-cprime-lufs plan runs that row only, not {row}"
    if row == D.ROW_RAW_DI:
        if not isinstance((ctx.ledger() or {}).get(D.KEY_RAW_DI), dict):
            return f"dyn-raw-di is an offer: it runs only once {B.BOARD_REF} holds {D.KEY_RAW_DI} (the user's yes)"
        if not row_order(plan, row):
            return "dyn-raw-di has no song with a passing carrier"
    if row == D.ROW_TRUE_LEVEL:
        di = row_view(ctx, D.ROW_TRUE_DI, plan)
        if di is None:
            return "dyn-true-di is not scored on every song yet: the level row waits"
        if not D.level_runs(di["all"]):
            return f"DYNP does not call the level row (dyn-true-di's mean {di['all']['mean']:+.4f}, above -0.10)"
    return None


def do_search(ctx, row, shard=(0, 1), first=0, rerun=False, ext=None):
    """One shard of a row's searches (renders); each record written once. -> (renders, refused tags)."""
    plan = require_plan_seal(ctx, row, ext)
    ctx.code_check(plan)
    require_no_stop(ctx.data, plan)
    require_repro(ctx, plan)
    require_path(plan)
    why = row_refusal(ctx, row, plan)
    if why:
        raise SystemExit(why)
    todo = R.mine(row_order(plan, row), shard)
    if first:
        todo = [t for t in first_of(plan, row) if t in todo][:first]
    elif not rerun:
        why = BSR.first_refusal(first_of(plan, row), {t: record_of(ctx, row, t)[0] for t in first_of(plan, row)})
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


def do_score(ctx, row, shard=(0, 1), ext=None):
    """One shard of a row's scores (renders, 2 a song), each written once. -> renders."""
    plan = require_plan_seal(ctx, row, ext)
    ctx.code_check(plan)
    require_no_stop(ctx.data, plan)
    require_path(plan)
    if row not in ALL_ROWS:
        raise SystemExit(f"no row {row!r}")
    if row in (D.ROW_RAW_DI, D.ROW_CPRIME_LUFS) or is_cprime(plan):
        why = row_refusal(ctx, row, plan)
        if why:
            raise SystemExit(why)
    todo = R.mine(row_order(plan, row), shard)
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
        if ln["B"] is None:                              # amendment 4: no song leaves a row unseen
            write_stop(ctx, D.STOP_REASONS[5], {"row": row, "tag": t, "j0": j0, "model_j0": sr["model_j0"]},
                       f"score --row {row}", plan)
        mx = (sr.get("model_j0_x") or {}).get("B")
        from learn import audibility_measure as AM

        save_once(out, json.loads(json.dumps(
            {**base, "fallback": None, "j0": j0, "ln_B": ln["B"], "ln_A": ln["A"], "renders": 2, "preroll_s": pre,
             "ln_B_model_x": math.log(j0["B"] / mx) if mx else None,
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
    order = row_order(plan, row)
    recs = {t: read_json(score_path(row, t, ctx.data)) for t in order}
    if not order or any(r is None for r in recs.values()):
        return None
    gone = sorted(t for t, r in recs.items() if not isinstance(r.get("ln_B"), (int, float)) or
                  not math.isfinite(r["ln_B"]))
    if gone:                                              # amendment 4: never left out of the mean unseen
        raise SystemExit(f"{row}: songs with no finite ln on half B {gone}: stop and audit")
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
    out["model_x"] = _jk([(t, r.get("ln_B_model_x")) for t, r in recs.items()
                          if r.get("ln_B_model_x") is not None])     # the review's note: no path mix, beside
    out["songs"] = {t: {"ln_B": r["ln_B"], "ln_A": r["ln_A"], "fallback": r.get("fallback"),
                        "right_amp": songs[t]["right_amp"], "session": songs[t]["session"],
                        "search_view": dict(view)[t]} for t, r in recs.items()}
    return out


def fallback_stop(ctx, plan, view, row):
    n = len(plan.get("dropped") or []) + len(view["fallbacks"])
    if n >= D.FALLBACK_STOP:
        write_stop(ctx, D.STOP_REASONS[1], {"row": row, "dropped": plan.get("dropped"),
                                            "fallbacks": view["fallbacks"]}, f"outcome ({row})", plan)


def do_need_level(ctx):
    """DYNP's call for the second row (zero renders): True when dyn-true-level runs."""
    plan = require_plan_seal(ctx)
    require_no_stop(ctx.data)
    di = row_view(ctx, D.ROW_TRUE_DI, plan)
    if di is None:
        raise SystemExit("dyn-true-di is not scored on every song")
    fallback_stop(ctx, plan, di, D.ROW_TRUE_DI)
    return D.level_runs(di["all"]), di["all"]


def path_docs(ctx, plan):
    """{label: record} of everything P1's read rests on, for `board.render_path_refusal` (amendment 2): the plan, the
    repro and its start records, every row's start, search and score records that exist, and brd-model's stored
    score.json on each root (no render_path: 'original', carried to X by the ledger's phase_board_x_carry)."""
    docs = {"plan": plan}
    rp = read_json(repro_path(ctx.data))
    if rp is not None:
        docs["repro"] = rp
    for t in plan["first"]:
        s = read_json(repro_start_path(t, ctx.data))
        if s is not None:
            docs[f"repro/{t}"] = s
    for row in ALL_ROWS:
        for t in row_order(plan, row):
            for name, p in (("start", start_path(row, t, ctx.data)), ("search", search_path(row, t, ctx.data)),
                            ("rerun", rerun_path(row, t, ctx.data)), ("score", score_path(row, t, ctx.data))):
                r = read_json(p)
                if r is not None:
                    docs[f"{row}/{name}/{t}"] = r
    for w in sorted({s["root"] for s in plan["songs"].values()}):
        p = B.score_json(B.MODEL, ctx.root_of(w))
        if p.exists():
            docs[f"{B.MODEL}/score.json@{w}"] = json.loads(p.read_text())
    return docs


def do_outcome(ctx, phase, carry=None):
    """P1's coded cell (zero renders): outcome.json once (phase premise); or the offered raw-DI row's read beside it,
    raw-outcome.json once (phase raw: after the user's yes; DYNP's cell unchanged). -> (outcome, sha256)."""
    if phase not in ("premise", "raw", "cprime"):
        raise SystemExit("`outcome --phase stored` waits for U3 (O1: no code beyond P1 before its cell)")
    if phase == "cprime":
        return do_cprime_outcome(ctx, carry)
    plan = require_plan_seal(ctx)
    why = B.render_path_refusal(path_docs(ctx, plan), carry)
    if why:
        raise SystemExit(f"P1's records: {why}")
    if phase == "raw":
        out = proot(ctx.data) / "raw-outcome.json"
        if out.exists():
            raise SystemExit(f"{out} exists: written once")
        why = row_refusal(ctx, D.ROW_RAW_DI, plan)
        view = None if why else row_view(ctx, D.ROW_RAW_DI, plan)
        if view is None:
            raise SystemExit(why or "dyn-raw-di is not scored on every song")
        doc = {"schema": D.SCHEMAS["outcome"], "phase": "raw", "plan_sha256": plan["sha256"], "row": view,
               "rule": D.RAW_DI_RULE, "oracle_note": D.DRIFT_SIGNALS[0], "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        save_once(out, json.loads(json.dumps(doc, default=float)))
        return doc, B.file_sha(out)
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


# --- the rule-flip check (phase_board_dyn_ruleflip; renders, 12 a song) ----------------------------------------------------------

def ruleflip_path(t, data=None):
    return proot(data) / "ruleflip" / f"{t}.json"


def ruleflip_out_path(data=None):
    return proot(data) / "ruleflip.json"


def ruleflip_refusal(led):
    """(Pure.) Why the rule-flip check may not render, or None: P1's cell sealed, and the declaration on origin/board
    equal to the code's."""
    if not isinstance((led or {}).get(D.KEY_PREMISE_OUT), dict):
        return f"{B.BOARD_REF} has no {D.KEY_PREMISE_OUT}: P1's cell is sealed first"
    d = (led or {}).get(D.KEY_RULEFLIP)
    if not isinstance(d, dict):
        return f"{B.BOARD_REF} has no {D.KEY_RULEFLIP}: the declaration first"
    diff = sorted(k for k, v in D.ruleflip_declaration().items() if d.get(k) != v)
    return f"{D.KEY_RULEFLIP} on {B.BOARD_REF} is not the code's declaration ({diff})" if diff else None


def rf_presets(ctx, t, plan, cache):
    """The three sealed presets of one song: brd-model's start (the plan's), brd-rebuild's entry (its entry.json sealed
    on its root), dyn-true-di's answer (P1's search record in force, under this plan, not refused)."""
    sr = plan["songs"][t]
    if sr["root"] not in cache:
        sources(ctx, sr["root"])                          # brd-rebuild's entry.json against its ledger seal
        cache[sr["root"]] = B.load_entry(B.REBUILD, ctx.root_of(sr["root"]))[2]
    rec, _ = record_of(ctx, D.ROW_TRUE_DI, t)
    if rec is None or rec.get("plan_sha256") != plan["sha256"] or refusal_reason(rec):
        raise SystemExit(f"{t}: dyn-true-di's search record is missing, refused or under another plan")
    out = {B.MODEL: start_doc(ctx, t, sr), B.REBUILD: cache[sr["root"]][t],
           D.ROW_TRUE_DI: B.preset_doc(rec["answer"]["select"], rec["answer"]["settings"])}
    for name, doc in out.items():
        on = B.time_effects_on(doc["settings"])
        if on:
            raise SystemExit(f"{t} {name}: time effects on {on}: stop, for the orchestrator")
    return out, rec


def do_ruleflip(ctx, shard=(0, 1)):
    """One shard of the rule-flip renders (D.RF_MEASURE), one record a song, written once. -> renders."""
    plan = require_plan_seal(ctx)
    require_no_stop(ctx.data)
    ctx.code_check()
    require_path(plan)
    why = ruleflip_refusal(ctx.ledger())
    if why:
        raise SystemExit(why)
    ctx.machine_check()
    cache, total, t0 = {}, 0, time.time()
    for t in R.mine(plan["order"], shard):
        out = ruleflip_path(t, ctx.data)
        if out.exists():
            continue
        ctx.disk_guard()
        sr = plan["songs"][t]
        cars = {c: row_carrier(ctx, w, t, plan) for c, w in D.RF_CARRIER_ROWS.items()}
        stem = stem_of(ctx, {"tag": t, "root": sr["root"]}, sr["stem_sha256"])
        truth = ctx.parts(t, sr["root"])["truth"]
        docs, rec = rf_presets(ctx, t, plan, cache)
        j0s, j0t = {}, {}
        for name, doc in docs.items():
            for c, x32 in cars.items():
                y, _ = B.render_preset(x32, doc)
                js, jt = B.judge_truth(stem, y, x32), B.judge_truth(truth, y, x32)
                if not all(math.isfinite(v) and v > 0 for v in list(js.values()) + list(jt.values())):
                    raise SystemExit(f"{t} {name} {c}: a J0 that is not finite or not positive: stop and audit")
                j0s.setdefault(name, {})[c] = js
                j0t.setdefault(name, {})[c] = jt
                total += 2
        save_once(out, json.loads(json.dumps({
            "schema": "board-dyn-ruleflip-1", "tag": t, "commit": ctx.commit(), "plan_sha256": plan["sha256"],
            "render_path": B.RENDER_PATH, "renders": D.RF_RENDERS,
            "presets_sha256": {n: hashlib.sha256(B.preset_bytes(d)).hexdigest() for n, d in docs.items()},
            "carriers_sha256": {c: npy_sha(x) for c, x in cars.items()}, "j0_stem": j0s, "j0_truth": j0t,
            "search_final_fresh": ((rec.get("final_fresh") or {}).get("value")),
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}, default=float)))
        ctx.log(f"ruleflip {t}: " + "; ".join(f"{n} {c} A {j0s[n][c]['A']:.4f}" for n in j0s for c in j0s[n])
                + f"; shard total {total} in {time.time() - t0:.0f} s")
    return total


def do_ruleflip_outcome(ctx, carry=None):
    """DYNR's cell (zero renders), ruleflip.json once. -> (doc, sha256)."""
    plan = require_plan_seal(ctx)
    why = ruleflip_refusal(ctx.ledger())
    if why:
        raise SystemExit(why)
    out = ruleflip_out_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    recs = {t: read_json(ruleflip_path(t, ctx.data)) for t in plan["order"]}
    missing = sorted(t for t, r in recs.items() if r is None or r.get("plan_sha256") != plan["sha256"])
    if missing:
        raise SystemExit(f"the rule-flip records are missing or under another plan: {missing}")
    why = B.render_path_refusal({"plan": plan, **{f"ruleflip/{t}": r for t, r in recs.items()}}, carry)
    if why:
        raise SystemExit(f"the rule-flip records: {why}")
    a = {t: {n: {c: r["j0_stem"][n][c]["A"] for c in D.RF_CARRIERS} for n in D.RF_PRESETS} for t, r in recs.items()}
    per = {t: D.ruleflip_d(v) for t, v in a.items()}
    deciding = D.deciding_songs({t: plan["songs"][t] for t in plan["order"]})
    cell = D.ruleflip_outcome(per, deciding)

    def lnt(t, n, c, h):
        r = recs[t]["j0_truth"]
        return math.log(r[n][c][h] / r[B.MODEL][c][h])

    songs = {t: {"session": plan["songs"][t]["session"], "right_amp": plan["songs"][t]["right_amp"],
                 "deciding": t in deciding, "d_stem_A": per[t],
                 "d_stem_B": {n: {c: math.log(recs[t]["j0_stem"][n][c]["B"] / recs[t]["j0_stem"][B.MODEL][c]["B"])
                                  for c in D.RF_CARRIERS} for n in D.RF_PRESETS[1:]},
                 "d_truth": {n: {c: {h: lnt(t, n, c, h) for h in "AB"} for c in D.RF_CARRIERS}
                             for n in D.RF_PRESETS[1:]},
                 "search_final_fresh": recs[t].get("search_final_fresh"),
                 "j0_stem_A_measured_true_di": a[t][D.ROW_TRUE_DI]["measured"]} for t in plan["order"]}
    doc = {"schema": "board-dyn-ruleflip-outcome-1", "plan_sha256": plan["sha256"], "cell": cell, "deciding": deciding,
           "songs": songs, "renders": sum(r["renders"] for r in recs.values()),
           "records_sha256": {t: B.file_sha(ruleflip_path(t, ctx.data)) for t in plan["order"]},
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, json.loads(json.dumps(doc, default=float)))
    return doc, B.file_sha(out)


def cmd_ruleflip(args):
    n = do_ruleflip(_ctx(args), args.shard)
    print(f"BOARD-DYN RULEFLIP DONE {args.shard[0]}/{args.shard[1]}: {n} renders", flush=True)


def cmd_ruleflip_outcome(args):
    doc, sha = do_ruleflip_outcome(_ctx(args))
    c = doc["cell"]
    print(f"BOARD-DYN RULEFLIP {c['code']}: {c['then']}\ndeciding {doc['deciding']}: {json.dumps(c['deciding'])}\n"
          f"for {D.KEY_RULEFLIP_OUT}: {json.dumps({'code': c['code'], 'sha256': sha, 'renders': doc['renders']})}")


def do_cprime_outcome(ctx, carry=None):
    """dyn-cprime-lufs's cell (zero renders), cprime-outcome.json once: DYNC on its own plan's row, with P1's rows,
    dyn-raw-di's (when scored) and brd-rebuild's stored row on the same songs beside. -> (doc, sha256)."""
    plan = require_plan_seal(ctx, D.ROW_CPRIME_LUFS)
    require_no_stop(ctx.data, plan)
    out = cprime_outcome_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    why = B.render_path_refusal(path_docs(ctx, plan), carry)
    if why:
        raise SystemExit(f"the dyn-cprime-lufs records: {why}")
    view = row_view(ctx, D.ROW_CPRIME_LUFS, plan)
    if view is None:
        raise SystemExit("dyn-cprime-lufs is not scored on every song")
    fallback_stop(ctx, plan, view, D.ROW_CPRIME_LUFS)
    base = require_plan_seal(ctx)
    keep = set(plan["order"])
    sub = {**base, "order": [t for t in base["order"] if t in keep],
           "rows_order": {w: [t for t in row_order(base, w) if t in keep] for w in (*D.ROWS, D.ROW_RAW_DI)}}
    beside = {}
    for w in (*D.ROWS, D.ROW_RAW_DI):
        v = row_view(ctx, w, sub)
        if v is not None:
            beside[w] = {k: v[k] for k in ("all", "by_amp", "half_A", "rebuild_stored", "model_x")}
    doc = {"schema": "board-dyn-cprime-outcome-1", "plan_sha256": plan["sha256"], "cell": D.dync_outcome(view["all"]),
           "row": view, "beside_rows": beside, "rule": D.CPRIME_RULE, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, json.loads(json.dumps(doc, default=float)))
    return doc, B.file_sha(out)


# --- the amendment: the deployable row's own song set (phase_board_dyn_cprime_lufs_amend) ---------------------------------------

def cprime_add_rows_path(data=None):
    return proot(data) / EXT_PLANS["cprime-add"][1]


def cprime14_outcome_path(data=None):
    return proot(data) / "cprime14-outcome.json"


def amend_refusal(led):
    """(Pure.) The amendment must be on origin/board, equal to the code's, before its renders."""
    d = (led or {}).get(D.KEY_CPRIME_AMEND)
    if not isinstance(d, dict) or any(d.get(k) != v for k, v in D.cprime_amend_declaration().items()):
        return f"{D.KEY_CPRIME_AMEND} on {B.BOARD_REF} is missing or not the code's declaration"
    return None


def do_cprime_add_rows(ctx):
    """The amendment's song set (zero renders), once: every stored crunch song of P1's rows by this row's own carrier
    check; those the row has not yet searched get their carrier (3655ef); a song whose carrier fails is brd-model's
    fallback. -> (doc, sha256)."""
    import numpy as np

    why = amend_refusal(ctx.ledger())
    if why:
        raise SystemExit(why)
    base = require_plan_seal(ctx)
    cp = require_plan_seal(ctx, D.ROW_CPRIME_LUFS, "cprime")
    ctx.code_check()
    out = cprime_add_rows_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    rows, cprows = read_json(rows_path(ctx.data)), read_json(cprime_rows_path(ctx.data))
    srcs, songs, added, failed = {}, {}, [], []
    for t in rows["order"]:
        if t in cprows["songs"]:
            continue
        r = rows["songs"][t]
        if r["root"] not in srcs:
            srcs[r["root"]] = sources(ctx, r["root"])
        pr = srcs[r["root"]]["rebuild_plan"][0]["songs"][t]
        if pr["stem_sha256"] != r["inputs"]["stem_sha256"] or pr["di_sha256"] != r["inputs"]["rebuilt_di_sha256"]:
            raise SystemExit(f"{t}: brd-rebuild's plan is not the one P1's rows name")
        stem = stem_of(ctx, {"tag": t, "root": r["root"]}, pr["stem_sha256"])
        c, _ = stored_rebuild(ctx, {"tag": t, "root": r["root"]}, pr)
        car, chk = checked_carrier(ctx, silence_plus(c), silence_plus(stem), D.CPRIME_LEVELLING)
        songs[t] = {"check": chk, "rebuilt_di_sha256": pr["di_sha256"],
                    "carrier_sha256": None if car is None else npy_sha(car)}
        if car is None:
            failed.append(t)
            continue
        p = carrier_path(D.ROW_CPRIME_LUFS, t, ctx.data)
        if p.exists():
            raise SystemExit(f"{p} exists: never overwritten")
        p.parent.mkdir(parents=True, exist_ok=True)
        np.save(p, np.asarray(car, np.float32))
        if npy_sha(np.load(p)) != songs[t]["carrier_sha256"]:
            raise SystemExit(f"{t}: the stored carrier is not the checked one")
        added.append(t)
        ctx.log(f"{t}: dyn-cprime-lufs carrier {chk['why'] or 'passes'} (placement {chk['placement_ms']} ms)")
    fallbacks = sorted(set(cprows["dropped"]) | set(failed))
    doc = {"schema": "board-dyn-cprime-add-rows-1", "commit": ctx.commit(), "parent_plan_sha256": base["sha256"],
           "cprime_plan_sha256": cp["sha256"], "cprime_rows_sha256": B.file_sha(cprime_rows_path(ctx.data)),
           "rule": D.CPRIME14_RULE, "order": list(rows["order"]), "added": added, "fallbacks": fallbacks,
           "songs": songs, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    if len(rows["order"]) != D.CPRIME14_SONGS and tuple(ctx.roots) == D.PREMISE_ROOTS:
        raise SystemExit(f"{len(rows['order'])} stored songs, declared {D.CPRIME14_SONGS}: stop and audit")
    if len(fallbacks) >= D.FALLBACK_STOP:
        save_once(cprime_stop_path(ctx.data), {"code": "DYNC-stopped", "reason": D.STOP_REASONS[1],
                                                "fallbacks": fallbacks})
        raise SystemExit(f"dyn-cprime-lufs: {len(fallbacks)} fallbacks: stopped (cprime-stop.json)")
    save_once(out, json.loads(json.dumps(doc, default=float)))
    return doc, B.file_sha(out)


def do_cprime_add_plan(ctx):
    """The added songs' plan (zero renders), once: the row's first plan with the added songs only, at this commit.
    -> (plan, sha256)."""
    import numpy as np

    out = proot(ctx.data) / EXT_PLANS["cprime-add"][0]
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    why = amend_refusal(ctx.ledger())
    if why:
        raise SystemExit(why)
    ctx.code_check()
    base = require_plan_seal(ctx)
    cp = require_plan_seal(ctx, D.ROW_CPRIME_LUFS, "cprime")
    add = read_json(cprime_add_rows_path(ctx.data))
    if add is None or add.get("commit") != ctx.commit() or add.get("cprime_plan_sha256") != cp["sha256"]:
        raise SystemExit("cprime-add-rows.json is missing, or not made from the row's plan at this commit")
    rows = read_json(rows_path(ctx.data))
    srcs, songs = {}, {}
    for t in add["added"]:
        r = rows["songs"][t]
        if r["root"] not in srcs:
            srcs[r["root"]] = (sources(ctx, r["root"]), model_x(ctx, r["root"])[0])
        src, xs = srcs[r["root"]]
        pr = src["rebuild_plan"][0]["songs"][t]
        sha = add["songs"][t]["carrier_sha256"]
        if npy_sha(np.load(carrier_path(D.ROW_CPRIME_LUFS, t, ctx.data))) != sha:
            raise SystemExit(f"{t}: the stored dyn-cprime-lufs carrier is not the one cprime-add-rows.json names")
        mB = j0_of(src[f"score:{B.MODEL}"][0], t, "B")
        if mB is None:
            raise SystemExit(f"{t}: brd-model's stored half-B J0 is missing")
        xr = xs.get(t) or {}
        songs[t] = {"root": r["root"], "session": r["session"], "amp": pr["amp"], "select": pr["select"],
                    "truth_amp": r["truth_amp"], "right_amp": r["right_amp"], "start_sha256": pr["start_sha256"],
                    "stem_sha256": pr["stem_sha256"], "stored_carrier_sha256": pr["carrier"]["sha256"],
                    "carriers": {D.ROW_CPRIME_LUFS: sha},
                    "model_j0": {h: j0_of(src[f"score:{B.MODEL}"][0], t, h) for h in "AB"},
                    "rebuild_j0": {h: j0_of(src[f"score:{B.REBUILD}"][0], t, h) for h in "AB"},
                    "rebuild_plan_sha256": src["rebuild_plan"][1],
                    "rebuild_j0B": j0_of(src[f"score:{B.REBUILD}"][0], t, "B"),
                    "model_j0_x": xr.get("j0_x") if xr.get("preset_sha256") == pr["start_sha256"] else None}
    order = list(add["added"])
    plan = {**{k: v for k, v in cp.items() if k != "sha256"}, "schema": "board-dyn-cprime-add-plan-1",
            "commit": ctx.commit(), "parent_plan_sha256": base["sha256"], "cprime_plan_sha256": cp["sha256"],
            "seal_key": D.KEY_CPRIME_ADD_PLAN, "rows_sha256": B.file_sha(cprime_add_rows_path(ctx.data)),
            "rule": D.CPRIME14_RULE, "order": order, "first": order[:FIRST],
            "rows_order": {D.ROW_CPRIME_LUFS: order}, "songs": songs, "dropped": [],
            "fallbacks": add["fallbacks"], "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "ledger": f"{B.LEDGER_ID} {D.KEY_CPRIME_ADD_PLAN}"}
    save_once(out, json.loads(json.dumps(plan, default=float)))
    return plan, B.file_sha(out)


def do_cprime14_outcome(ctx, carry=None):
    """The 14-song cell (zero renders), cprime14-outcome.json once: the row's scored songs under both its plans, the
    carrier fallbacks at brd-model's preset (ln 0), DYNC by the amendment's rule; the 13- and 12-song figures, the amp
    and session splits and brd-rebuild's stored row beside. -> (doc, sha256)."""
    why = amend_refusal(ctx.ledger())
    if why:
        raise SystemExit(why)
    base = require_plan_seal(ctx)
    cp = require_plan_seal(ctx, D.ROW_CPRIME_LUFS, "cprime")
    ap = require_plan_seal(ctx, D.ROW_CPRIME_LUFS, "cprime-add")
    require_no_stop(ctx.data, ap)
    out = cprime14_outcome_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: written once")
    add = read_json(cprime_add_rows_path(ctx.data))
    docs = {**{f"cprime/{k}": v for k, v in path_docs(ctx, cp).items()},
            **{f"cprime-add/{k}": v for k, v in path_docs(ctx, ap).items()}}
    why = B.render_path_refusal(docs, carry)
    if why:
        raise SystemExit(f"the dyn-cprime-lufs records: {why}")
    scored, meta, search_fb = {}, {}, []
    for plan in (cp, ap):
        for t in plan["order"]:
            r = read_json(score_path(D.ROW_CPRIME_LUFS, t, ctx.data))
            if r is None or r.get("plan_sha256") != plan["sha256"]:
                raise SystemExit(f"{t}: not scored under its plan")
            if not isinstance(r.get("ln_B"), (int, float)) or not math.isfinite(r["ln_B"]):
                raise SystemExit(f"{t}: no finite ln on half B: stop and audit")
            scored[t] = float(r["ln_B"])
            if r.get("fallback"):
                search_fb.append(t)
            s = plan["songs"][t]
            meta[t] = {"right_amp": s["right_amp"], "session": s["session"], "rebuild_j0B": s["rebuild_j0"].get("B"),
                       "model_j0B": s["model_j0"]["B"], "plan": "cprime" if plan is cp else "cprime-add"}
    for t in add["fallbacks"]:
        s = base["songs"].get(t) or {}
        meta[t] = {"right_amp": s.get("right_amp"), "session": s.get("session"),
                   "rebuild_j0B": (s.get("rebuild_j0") or {}).get("B"), "model_j0B": (s.get("model_j0") or {}).get("B"),
                   "plan": "fallback (brd-model's preset)"}
    if len(add["fallbacks"]) + len(search_fb) >= D.FALLBACK_STOP:
        write_stop(ctx, D.STOP_REASONS[1], {"fallbacks": add["fallbacks"], "search_fallbacks": search_fb},
                   "cprime14-outcome", ap)
    pairs = D.cprime14_pairs(scored, add["fallbacks"])
    if len(pairs) != D.CPRIME14_SONGS and tuple(ctx.roots) == D.PREMISE_ROOTS:
        raise SystemExit(f"{len(pairs)} songs, declared {D.CPRIME14_SONGS}: stop and audit")
    v = dict(pairs)

    def sub(keep):
        return _jk([(t, x) for t, x in pairs if keep(t)])

    added = set(ap["order"])
    rows = {"all14": _jk(pairs), "without_added_13": sub(lambda t: t not in added),
            "row_first_plan_12": sub(lambda t: t in cp["order"]),
            "right_amp": sub(lambda t: meta[t]["right_amp"]), "wrong_amp": sub(lambda t: not meta[t]["right_amp"]),
            "by_session": {s: sub(lambda t, s=s: meta[t]["session"] == s) for s in sorted({m["session"]
                                                                                       for m in meta.values()})},
            "rebuild_stored": _jk([(t, math.log(m["rebuild_j0B"] / m["model_j0B"])) for t, m in meta.items()
                                   if m["rebuild_j0B"] and m["model_j0B"]])}
    cell = D.cprime14_outcome(rows["all14"])
    doc = {"schema": "board-dyn-cprime14-outcome-1", "cell": cell, "rows": rows, "rule": D.CPRIME14_RULE,
           "songs": {t: {**meta[t], "ln_B": v[t]} for t in sorted(meta)}, "fallbacks": add["fallbacks"],
           "search_fallbacks": search_fb, "added": ap["order"],
           "plans_sha256": {"premise": base["sha256"], "cprime": cp["sha256"], "cprime-add": ap["sha256"]},
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, json.loads(json.dumps(doc, default=float)))
    return doc, B.file_sha(out)


def cmd_cprime_rows(args):
    doc, sha = do_cprime_rows(_ctx(args))
    print(f"BOARD-DYN CPRIME ROWS: {len(doc['order']) - len(doc['dropped'])} used, dropped {doc['dropped']}; "
          f"cprime-rows.json sha256 {sha}")


def cmd_cprime_plan(args):
    plan, sha = do_cprime_plan(_ctx(args))
    print(f"BOARD-DYN CPRIME PLAN: {len(plan['order'])} songs, first {plan['first']}; for {D.KEY_CPRIME_PLAN}: "
          f"{json.dumps({'sha256': sha, 'rows_sha256': plan['rows_sha256'], 'commit': plan['commit']})}")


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
    n, refused = do_search(_ctx(args), args.row, args.shard, args.first, args.rerun, args.plan)
    print(f"BOARD-DYN SEARCH DONE {args.row} {args.shard[0]}/{args.shard[1]}: {n} renders; refused {refused}", flush=True)


def cmd_score(args):
    n = do_score(_ctx(args), args.row, args.shard, args.plan)
    print(f"BOARD-DYN SCORE DONE {args.row} {args.shard[0]}/{args.shard[1]}: {n} renders", flush=True)


def cmd_need_level(args):
    runs, row = do_need_level(_ctx(args))
    print(f"dyn-true-di: mean {row['mean']:+.4f} [{row.get('lo90')}, {row.get('hi90')}] over {row['songs']} songs; "
          f"the level row {'RUNS' if runs else 'does not run (the cell is final)'}", flush=True)
    sys.exit(LEVEL_EXIT[runs])


def cmd_outcome(args):
    doc, sha = do_outcome(_ctx(args), args.phase)
    if args.phase == "cprime":
        a, c = doc["row"]["all"], doc["cell"]
        print(f"BOARD-DYN CPRIME-LUFS {c['code']}: mean {a['mean']:+.4f} [{a.get('lo90')}, {a.get('hi90')}] over "
              f"{a['songs']} songs; decided {c['decided_better']}\n{c['then']}\nfor {D.KEY_CPRIME_OUT}: "
              f"{json.dumps({'code': c['code'], 'sha256': sha})}")
        return
    if args.phase == "raw":
        a = doc["row"]["all"]
        print(f"BOARD-DYN RAW-DI ROW (beside DYNP, never deciding): mean {a['mean']:+.4f} [{a.get('lo90')}, "
              f"{a.get('hi90')}] over {a['songs']} songs; raw-outcome.json sha256 {sha}")
        return
    c = doc["cell"]
    print(f"BOARD-DYN OUTCOME {c['code']}: {c['then']}\nstate {json.dumps(c['state'])}")
    for w, v in doc["rows"].items():
        a = v["all"]
        print(f"  {w}: mean {a['mean']:+.4f} [{a.get('lo90')}, {a.get('hi90')}] over {a['songs']} songs (oracle row, "
              "a diagnostic)")
    print(f"for {D.KEY_PREMISE_OUT}: {json.dumps({'code': c['code'], 'sha256': sha})}")


def cmd_cprime_add_rows(args):
    doc, sha = do_cprime_add_rows(_ctx(args))
    print(f"BOARD-DYN CPRIME ADD ROWS: searched {doc['added']}, fallbacks {doc['fallbacks']}; cprime-add-rows.json "
          f"sha256 {sha}")


def cmd_cprime_add_plan(args):
    plan, sha = do_cprime_add_plan(_ctx(args))
    print(f"BOARD-DYN CPRIME ADD PLAN: {plan['order']}; for {D.KEY_CPRIME_ADD_PLAN}: "
          f"{json.dumps({'sha256': sha, 'rows_sha256': plan['rows_sha256'], 'commit': plan['commit']})}")


def cmd_cprime14_outcome(args):
    doc, sha = do_cprime14_outcome(_ctx(args))
    a, c = doc["rows"]["all14"], doc["cell"]
    print(f"BOARD-DYN CPRIME14 {c['code']}: mean {a['mean']:+.4f} [{a.get('lo90')}, {a.get('hi90')}] over {a['songs']} "
          f"songs; decided {c['decided_better']}\n{c['then']}\nfor {D.KEY_CPRIME14_OUT}: "
          f"{json.dumps({'code': c['code'], 'sha256': sha})}")


def main(argv=None):
    from learn import board_build as BB

    ap = argparse.ArgumentParser(prog="learn.board_dyn_check", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("rows", cmd_rows), ("plan", cmd_plan), ("repro", cmd_repro), ("search", cmd_search),
                     ("score", cmd_score), ("need-level", cmd_need_level), ("outcome", cmd_outcome),
                     ("ruleflip", cmd_ruleflip), ("ruleflip-outcome", cmd_ruleflip_outcome),
                     ("cprime-rows", cmd_cprime_rows), ("cprime-plan", cmd_cprime_plan),
                     ("cprime-add-rows", cmd_cprime_add_rows), ("cprime-add-plan", cmd_cprime_add_plan),
                     ("cprime14-outcome", cmd_cprime14_outcome)):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(B.DATA))
        if name in ("search", "score"):
            p.add_argument("--row", required=True, choices=ALL_ROWS)
            p.add_argument("--plan", default=None, choices=sorted(EXT_PLANS),
                           help="the dyn-cprime-lufs row's plan (default its first, 'cprime')")
        if name in ("search", "score", "ruleflip"):
            p.add_argument("--shard", type=BB.shard, default=(0, 1))
        if name == "search":
            p.add_argument("--first", type=int, default=0)
            p.add_argument("--rerun", action="store_true")
        if name == "outcome":
            p.add_argument("--phase", required=True, choices=("premise", "raw", "cprime", "stored"))
        p.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
