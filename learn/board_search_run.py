"""brd-search's run: the search and the entry (unit U4 of the brd-search plan; ledger `board` `phase_board_search`,
`phase_board_search_plan`, `phase_board_entry_brd-search`; the interface in `learn/board_search.py`'s docstring).

    $MAIN -m learn.board_search_run plan --data-dir ~/ndsp-presets                 # zero renders: the run plan, once
    $MAIN -u -m learn.board_search_run start --shard k/3 --data-dir ~/ndsp-presets  # each song's start reference (2)
    $MAIN -u -m learn.board_search_run search --shard 0/1 --first 2 --data-dir ~/ndsp-presets   # the first two, checked
    $MAIN -u -m learn.board_search_run search --shard k/3 --data-dir ~/ndsp-presets  # k = 0, 1, 2; `--rerun`: refused
    $MAIN -u -m learn.board_search_run level --shard k/3 --data-dir ~/ndsp-presets  # the output gain (4 renders a song)
    $MAIN -m learn.board_search_run answers --data-dir ~/ndsp-presets              # zero renders: the entry, once

**plan** (zero renders, written once; its sha256 into `phase_board_search_plan` before any board song is touched):
refuses unless origin/board holds `phase_board_search_screen_outcome` with a code that proceeds (`-pass` or `-other`)
and `phase_board_search_transfer_outcome` with `BRDS-transfer-go` (`config_refusal`; `SCREEN_FIELDS` name what the
screen's outcome must hold: the carrying row, the band's weight, the start tolerances), and unless brd-model's entry is
sealed (`board.entry_seal_refusal`). Per live song (`board.live_tags`, 20): its kind and `entry_inputs`' fields, brd-model's
class and amp, brd-model's sealed preset by sha256 (the start), its run folder tied to that preset (`folder_refusal`:
model.xml's sha256 is the preset's `xml_sha256`, run.json exit 0 at brd-model's plan commit; window.npz's sha256
recorded), its carriers (`matched-4` from the stem by `board_carriers.song_carriers`, or `fixed-2`) with each carrier's
audio sha256, and the code commit, the pool's, the band's and U1's weights' sha256, the model's data (as brd-model's
plan held it), `JOIN_GAP_S`, the budgets and the tolerances.

**start**, **search**: refuse unless `phase_board_search_plan` on origin/board names plan.json's sha256. Every input is
re-read and checked against plan.json's hashes; the run reads only `entry_inputs`, brd-model's sealed preset and run
folder, the pool's carriers and the band (never truth/, a board carrier, draw.json or a board score: the test runs the
whole path with every truth and carrier reader patched to raise). The song's carriers are joined (`board_carriers.join`,
`JOIN_GAP_S` of silence between them) and rendered in one process; each render is cut back into the carriers'
segments (`board_carriers.split`) and valued by `board_judge`: the objective (U1, served by a CPU feature process at
`MACHINE["feature_threads"]` torch threads) plus the band's weight times `board_search.penalty`. The start
(`choose_start`): `full_controls.c1a_start` of brd-model's preset with the gate on, else with the gate as stored, the
first whose changes do not sound (`full_controls.audible_change`); its reference is the first evaluation rendered in
its own fresh primed process (`start_reference`, 2 renders, written once). The staging (`stage`) is C2's, as
`scratch_search.run_part` runs it, with the evaluator injected: step 1 is the pinned `step1_search` and `step1_choice`
(a copy only when the plan's step-1 tolerance is not START_TOL, `step1`), then a copy of C1b's rooms (16) and
mics-and-EQ (48) stages whose first evaluation must be within the plan's tolerance (`within`), the final rendered
fresh, C2's peak guard and fallbacks. A test proves the copy equal to `run_part` with one carrier and the J0 judge on a
stub renderer. Per-song records only (`runs/<tag>/search.json`; no per-evaluation audio or mel). A song that refuses
(`FALLBACK_REASONS`: both start forms sound different, the start check missed, the feature process failed) is
recorded and gets brd-model's sealed preset (`fallback_of`). The rest waits for `--first 2` and their start checks
(`first_refusal`); the free disk is printed at the first-2 check.

**level** (4 renders a song): the shipped loudness step (`loudness_step.matched_gain` against S's LUFS, `product_path`'s
pick) on the class's two stock DIs, the answer's output gain re-matched; a fallback song keeps brd-model's (matched
already). **answers** (zero renders, written once): every live song searched or refused, leveled; one board preset a
song through `board.write_entry` (scope all, a product candidate), then entry.json rewritten with
`"fallbacks": {tag: board_search.fallback_record}` (empty when none), and the hashes printed for
`phase_board_entry_brd-search`: presets_sha256, entry.json's final sha256, plan.json's sha256.

Pure parts and the stubbed path are tested in tests/test_board_search_run.py; no numpy at import.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_carriers as BC  # noqa: E402
from learn import board_search as S  # noqa: E402

PLAN_SCHEMA, RUN_SCHEMA = S.SCHEMAS["plan"], S.SCHEMAS["run"]
PLAN_DOC = "the brd-search plan (handover plans/brd-search-plan.md; docs/board-plan.md, T4)"
FIRST = 2                                     # `--first 2`: the first built and the first real song (`first_two`)
ABOUT = ("brd-search: a song-only search over every dry setting from brd-model's preset on brd-model's amp; candidates "
         "rendered through stock dry guitars (other players' DI sections, joined in one process) and compared with the "
         "song's X-LANCE stem by the screen's carrying objective plus a soft pull toward real labels (the band); C2's "
         "staging; the output gain re-matched by the shipped loudness step; dry (time effects off). A refused song "
         "keeps brd-model's preset (fallbacks)")
SCREEN_FIELDS = ("code", "carrying_row", "band_weight", "start_tols")   # phase_board_search_screen_outcome must hold
TRANSFER_GO = "BRDS-transfer-go"
SCREEN_PROCEEDS = tuple(c["code"] for c in S.BRDS_SCREEN_TABLE if c["proceeds"])
START_FORMS = ("gate-on", "gate-as-stored")   # `full_controls.c1a_start(label, amp, gate)`: True, then False
REFUSED_KEYS = {"start_changes_what_sounds": S.FALLBACK_REASONS[0], "start": S.FALLBACK_REASONS[1],
                "feature": S.FALLBACK_REASONS[2]}
COMPARE_FIELDS = ("step1", "step2", "final_fresh", "fallback", "answer", "renders", "searched_dims", "start_settings")


# --- paths -----------------------------------------------------------------------------------------------------------------

def plan_path(data=None):
    return S.search_root(data) / "plan.json"


def run_dir(t, data=None):
    return S.search_root(data) / "runs" / t


def start_path(t, data=None):
    return run_dir(t, data) / "start.json"


def search_path(t, data=None):
    return run_dir(t, data) / "search.json"


def rerun_path(t, data=None):
    return run_dir(t, data) / "search-rerun.json"


def level_path(t, data=None):
    return run_dir(t, data) / "level.json"


def answers_path(data=None):
    return S.search_root(data) / "answers.json"


def save_once(p, obj):
    BC.save_once(p, obj)


def read_json(p):
    p = pathlib.Path(p)
    return json.loads(p.read_text()) if p.exists() else None


# --- the plan's configuration (pure) ---------------------------------------------------------------------------------------

def parse_row(row):
    """(Pure.) "<objective>|<carriers>|<target>" -> (objective, carriers, target). The board run has only the stem."""
    try:
        o, c, t = str(row).split("|")
    except ValueError:
        raise SystemExit(f"{row!r} is not a row id") from None
    if o not in S.OBJECTIVES or c not in S.CARRIER_SETS or t != S.STEM:
        raise SystemExit(f"{row!r}: the board run takes a declared objective, carrier set and the stem")
    return o, c, t


def config_refusal(entry):
    """(Pure.) Why the board run may not be planned from origin/board's ledger entry, or None: the screen's outcome
    must proceed and hold SCREEN_FIELDS, and the transfer check must read BRDS-transfer-go."""
    so = (entry or {}).get(S.KEY_SCREEN_OUT)
    if not isinstance(so, dict):
        return f"{B.BOARD_REF} has no {S.KEY_SCREEN_OUT}: the screen's audited outcome first"
    miss = [f for f in SCREEN_FIELDS if f not in so]
    if miss:
        return f"{S.KEY_SCREEN_OUT} lacks {miss}"
    if so["code"] not in SCREEN_PROCEEDS:
        return f"the screen read {so['code']}: no board run"
    to = (entry or {}).get(S.KEY_TRANSFER_OUT)
    if not isinstance(to, dict) or to.get("code") != TRANSFER_GO:
        return f"{S.KEY_TRANSFER_OUT} is not {TRANSFER_GO} on {B.BOARD_REF}: no board run"
    o, _, _ = parse_row(so["carrying_row"])
    w = so["band_weight"]
    if not (isinstance(w, (int, float)) and not isinstance(w, bool) and math.isfinite(w) and w >= 0):
        return f"the band's weight {w!r} is not a finite non-negative number"
    tols = so["start_tols"]
    if not isinstance(tols, dict) or not S._pos(tols.get(o)):
        return f"the start tolerances hold no positive value for {o}"
    if o == S.TS_BOTH and not all(S._pos((so.get("both_scales") or {}).get(k)) for k in (S.TS_EMBED, S.TS_HAND)):
        return "ts-both carries the run: the screen's outcome must hold both_scales (ts-embed, ts-hand)"
    return None


def config_of(entry):
    """(Pure.) The run's configuration from the screen's outcome (after `config_refusal`)."""
    so = entry[S.KEY_SCREEN_OUT]
    o, c, t = parse_row(so["carrying_row"])
    return {"row": so["carrying_row"], "objective": o, "carriers": c, "target": t, "screen_code": so["code"],
            "band_weight": float(so["band_weight"]), "start_tols": {k: float(v) for k, v in so["start_tols"].items()},
            "both_scales": so.get("both_scales") if o == S.TS_BOTH else None,
            "transfer_code": entry[S.KEY_TRANSFER_OUT]["code"]}


def code_refusal(head, plan, on_branch, dirty):
    """(Pure.) Why the code may not run the board's steps, or None: HEAD must be on origin/board, no uncommitted change
    under learn/ (`dirty`: git status --porcelain), and after the plan HEAD must be the plan's commit."""
    if not on_branch:
        return f"HEAD {head[:12]} is not on {B.BOARD_REF}: push the code first"
    if str(dirty).strip():
        return f"uncommitted changes under learn/: {str(dirty).strip().splitlines()[:3]}"
    if plan is not None and plan.get("commit") != head:
        return f"HEAD {head[:12]} is not the plan's commit {str(plan.get('commit'))[:12]}"
    return None


def folder_refusal(t, preset_doc, run, model_plan, xml_sha):
    """(Pure.) Why brd-model's run folder is not covered by its sealed preset, or None: the preset's `xml_sha256` is
    the folder's model.xml, and run.json finished (exit 0) at brd-model's plan commit."""
    if not run or run.get("exit") != 0:
        return f"{t}: brd-model's run.json is missing or did not exit 0"
    if run.get("commit") != model_plan.get("commit"):
        return f"{t}: brd-model's run is at another commit than its plan's"
    if preset_doc.get("xml_sha256") != xml_sha:
        return f"{t}: model.xml is not the one brd-model's sealed preset names"
    return None


# --- the start (pure apart from full_controls) -------------------------------------------------------------------------

def choose_start(settings, amp):
    """The search's start from brd-model's preset (`START_FORMS`): `full_controls.c1a_start` with the gate on (C2's and
    run_part's), else with the gate as stored (C1a's Amendment 1), the first whose changes from the preset cannot sound
    (`full_controls.audible_change`, nothing declared). -> (form, start {(module, key): v}, {form: audible changes});
    (None, None, changes) when both forms change what sounds."""
    from learn import full_controls as F

    bad = {}
    for form, gate in zip(START_FORMS, (True, False)):
        start = F.c1a_start(settings, amp, gate=gate)
        why = F.audible_change(start, settings, amp, declared=())
        if not why:
            return form, start, bad
        bad[form] = why
    return None, None, bad


def first_evaluation(start, amp):
    """(Pure apart from full_controls.) The settings step 1 renders first, in the renderer's form (`coord_search`
    evaluates its start through C1a's canon, then `sx1`); `scratch_notes.first_evaluation` for a start."""
    from learn import full_controls as F
    from learn import local_objective as LO

    return LO.tdict(LO.sdict(F.make_canon(amp)(start)))


# --- the evaluator ---------------------------------------------------------------------------------------------------------

def j0_judge(x32, ref_blank, lag, search):
    """`run_part`'s judge as an injected evaluator (J0 on the search half against the blanked reference; the dry
    guitar's trimmed section; a non-finite render the worst). -> judge(y, xs) -> (value, peak dBFS, sha256)."""
    import numpy as np

    from learn import arm_a_mega53 as A
    from learn import audibility_measure as AM
    from learn import note_replay as NR
    from learn import pretrain_set as PS

    trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
    dj = np.asarray(x32, np.float64)[trim[0]:trim[1]]

    def judge(y, xs=None):
        y = np.asarray(y, np.float64)[trim[0]:trim[1]]
        if not np.isfinite(y).all():
            return math.inf, None, AM.audio_sha(np.nan_to_num(y))
        return NR.half_distance(ref_blank, y, dj, lag, search), A.peak_dbfs(y, trim_s=0.0), AM.audio_sha(y)
    return judge


class FeatureFailed(Exception):
    """The objective's feature process failed: the song refuses ("the feature process failed")."""


def board_judge(objective, band, weight, layout):
    """The board run's evaluator for one song: a joined render cut into its carriers' trimmed segments
    (`board_carriers.split`), valued by `objective.value(segments)` plus `weight * board_search.penalty(the rendered
    settings, the song's band)`; a non-finite render the worst (inf); the peak the loudest segment's. Any exception from
    the objective is a FeatureFailed. judge.last holds the last evaluation's parts. -> judge(y, xs)."""
    import numpy as np

    from learn import arm_a_mega53 as A
    from learn import audibility_measure as AM
    from learn import local_objective as LO

    def judge(y, xs):
        y = np.asarray(y, np.float64)
        pen = S.penalty(LO.sdict(xs), band) if xs is not None else 0.0
        if not np.isfinite(y).all():
            judge.last = {"objective": math.inf, "penalty": pen}
            return math.inf, None, AM.audio_sha(np.nan_to_num(y))
        segs = BC.split(y, layout)
        try:
            v = float(objective.value(segs))
        except Exception as e:                      # noqa: BLE001  (the feature process: a refusal, never a crash)
            raise FeatureFailed(repr(e)) from e
        judge.last = {"objective": v, "penalty": pen}
        tot = v + weight * pen if math.isfinite(v) else math.inf
        return tot, max(A.peak_dbfs(s, trim_s=0.0) for s in segs), AM.audio_sha(y)
    judge.last = None
    return judge


# --- the staging: C2's, as run_part runs it, the evaluator injected -------------------------------------------------------

def within(value, ref, tol):
    return S.within(value, ref, tol)


def step1(amp, start, evaluate, start_ref, budget, tol, space=None):
    """Step 1: the pinned `scratch_search.step1_search` when the tolerance is START_TOL and no space is given; else the
    same search with the start check at `tol` over `space(amp, start)` (default `full_controls.c1a_space`, the pinned
    one's): a copy, tested equal to the pinned one at START_TOL. A restricted space (brd-split's variants,
    `learn/board_split.py`) always runs the copy, and the record says so. -> (evals, names, dims, "pinned" | "copy")."""
    from learn import scratch_search as SS

    if tol == SS.START_TOL and space is None:
        return (*SS.step1_search(amp, start, evaluate, start_ref, budget=budget), "pinned")
    from learn import full_controls as F
    from learn import knob_ceiling as K

    dims = (space or F.c1a_space)(amp, start)
    names = [d.name for d in dims]
    evals = []

    def f(x):
        v, pk, sha = evaluate(x)
        if not evals:
            if not SS.start_check(v, start_ref, tol=tol):
                raise SS.StartRefused({"value": v, "ref_value": start_ref, "sha": sha})
            if SS.usable(v, pk, None):
                raise SS.StartRefused({"value": v, "why": SS.usable(v, pk, None)})
        evals.append({"value": v, "peak_dbfs": pk, "render_sha256": sha, "x": dict(x),
                      "t": {nm: x.get(tuple(nm.rsplit("/", 1))) for nm in names}})
        return v
    K.coord_search(dims, start, f, budget, F.SEED, cats="levels", canon=F.make_canon(amp))
    return evals, names, dims, "copy"


def stage(p, x32, judge, new_renderer, lists, start, start_ref, tol, log=print, budget=None, step1_only=False,
          space=None, step1_answer=False):
    """One song's search: `scratch_search.run_part`'s staging copied with the evaluator injected. p: {"pkey", "amp",
    "select"}; x32: the render input (the joined carriers); judge(y, xs) -> (value, peak dBFS, sha256); start: the
    chosen start ({(module, key): v}); start_ref: the start reference; tol: the start tolerance for step 1's start check
    and step 2's first evaluation (amendment 4). Step 1 (C2's, `step1`), step 2 (C1b's rooms then mics and EQ, a fresh
    process primed with step 1's best, its first evaluation within `tol` of step 1's best value, canonical then raw on a
    miss), the final rendered fresh, C2's fallbacks (F70's peak guard). -> the song's record (run_part's fields).

    `space` (None: C1a's, the pinned search): step 1's space, `space(amp, start)` -> dims, recorded by its `name` (the
    copy path runs: `step1`). `step1_only`: stop after step 1 with no answer (the search checks'); with `step1_answer`
    too, step 2 is skipped and step 1's best is the answer, rendered fresh with C2's fallbacks (brd-split's V1',
    whose step 2 has nothing to search: `learn/board_split.py`). With neither set the record is unchanged."""
    from learn import full_controls as F
    from learn import full_controls_c1b as C
    from learn import knob_ceiling as K
    from learn import local_objective as LO
    from learn import scratch_search as SS

    budget = SS.BUDGET if budget is None else budget
    amp, sel = p["amp"], p["select"]
    renders = [0]

    def sx1(x):
        return LO.tdict(LO.sdict(x))

    def sorted_x(x):
        return LO.tdict(LO.sdict(C.plugin(x, amp)))

    base = {"plan": PLAN_DOC, "part": p["pkey"], "amp": amp, "select": sel, "budget": budget,
            "start_settings": LO.sdict(start), "tolerance": tol}
    if space is not None:
        base["space"] = getattr(space, "name", None) or repr(space)
    t0 = time.time()
    # --- step 1 ---
    rr = new_renderer()
    try:
        rr.render(x32, sel, sx1(start))
        renders[0] += 1

        def ev1(x):
            renders[0] += 1
            xs = sx1(x)
            return judge(rr.render(x32, sel, xs), xs)
        try:
            evals, names, dims1, how = step1(amp, start, ev1, start_ref, budget, tol, space=space)
        except SS.StartRefused as e:
            return {**base, "refused": {"start": e.args[0]}, "renders": renders[0], "seconds": time.time() - t0}
    finally:
        rr.close()
    bound, i1, cps = SS.step1_choice(evals, budget)
    best1 = evals[i1]
    bx = best1["x"]
    s1 = {"evaluations": len(evals), "curve": [e["value"] for e in evals], "searched_keys": names,
          "trials": [{"t": e["t"], "value": e["value"], "peak_dbfs": e["peak_dbfs"]} for e in evals],
          "start": {"value": evals[0]["value"], "ref_value": start_ref, "peak_dbfs": evals[0]["peak_dbfs"],
                    "render_sha256": evals[0]["render_sha256"]},
          "bound": bound, "best_index": i1, "best_value": best1["value"],
          "checkpoints": {str(c): {"index": i, "value": evals[i]["value"], "settings": LO.sdict(sx1(evals[i]["x"]))}
                          for c, i in cps.items() if i is not None}}
    base["step1_search"] = how
    if step1_only and not step1_answer:
        return {**base, "step1": s1, "step1_only": True, "renders": renders[0], "seconds": time.time() - t0}
    if step1_only:                                   # step 1's best is the answer: no step 2 (brd-split's V1')
        base["step1_only"] = True
        kind, miss2, s2rec, final, form = STEP1_ONLY_KIND, None, None, bx, "step1"
        return _final(p, x32, judge, new_renderer, start, base, s1, dims1, bound, bx, kind, miss2, s2rec,
                      final, form, renders, t0, log)
    # --- step 2: C1b's stages A and B ---
    label1 = LO.sdict(bx)
    wet = C.dry_start_problems(LO.tdict(label1), amp)
    if wet:
        raise SystemExit(f"{p['pkey']}: step 2's start must be dry: {wet} on")

    def dry_stages(x0, canon, ref2):
        seen, xs, stage_of, trace, stage_ = {}, {}, {}, [], ["A"]
        rr2 = new_renderer()
        try:
            rr2.render(x32, sel, sorted_x(x0))
            renders[0] += 1

            def f(x):
                k = K.key(x)
                if k in seen:
                    return seen[k]["value"]
                renders[0] += 1
                xr = sorted_x(x)
                v, pk, sha = judge(rr2.render(x32, sel, xr), xr)
                if not trace and not within(v, ref2, tol):
                    raise F.StartMiss(v, sha)
                seen[k], xs[k], stage_of[k] = {"value": v, "peak_dbfs": pk}, dict(x), stage_[0]
                trace.append({"stage": stage_[0], "value": v, "peak_dbfs": pk})
                return v

            cn = canon or (lambda x: x)

            def best_of(ks, fallback):
                i = SS.best_index([seen[q] for q in ks], bound)
                return cn(xs[ks[i]]) if i is not None else fallback
            K.coord_search(C.rooms_dims(x0), x0, f, C.BUDGET_ROOMS, C.SEED, cats="levels", canon=canon)
            xa = best_of([q for q in seen if stage_of[q] == "A"], cn(x0))
            stage_[0] = "B"
            dims_b = C.mics_eq_dims(xa, amp, lists)
            K.knob_search(dims_b, xa, f, C.BUDGET_MICS_EQ, C.SEED + 1, shares=C.STAGE_B_SHARES, canon=canon)
            xb = best_of([K.key(xa)] + [q for q in seen if stage_of[q] == "B"], xa)
        finally:
            rr2.close()
        return xa, xb, {"trace": trace, "start": seen[K.key(x0)], "b": seen[K.key(xb)],
                        "dims": [SS.dim_spec(d) for d in C.rooms_dims(x0)] + [SS.dim_spec(d) for d in dims_b]}

    kind, miss2, s2rec, final, form = "canonical", None, None, None, None
    for kind, x0, canon in (("canonical", C.c1b_start(label1, amp), C.make_canon(amp)),
                            ("raw_after_miss", C.raw_start(label1, amp), None)):
        if kind == "canonical" and C.audible_change(x0, label1, amp):
            raise SystemExit(f"{p['pkey']}: step 2's start changes what sounds")
        try:
            xa, xb, s2rec = dry_stages(x0, canon, best1["value"])
            final, form = xb, "plugin"
            break
        except F.StartMiss as m:
            miss2 = dict(miss2 or {}, **{kind: m.value})
    else:
        kind = "refused"
        final, form = bx, "step1"
    return _final(p, x32, judge, new_renderer, start, base, s1, dims1, bound, bx, kind, miss2, s2rec, final,
                  form, renders, t0, log)


STEP1_ONLY_KIND = "step1_only"                     # step2.start_kind when step 1's best is the answer (step1_answer)


def _final(p, x32, judge, new_renderer, start, base, s1, dims1, bound, bx, kind, miss2, s2rec, final, form,
           renders, t0, log):
    """`stage`'s end: the final rendered fresh, C2's fallbacks (F70's peak guard), the record."""
    from learn import audibility_measure as AM
    from learn import local_objective as LO
    from learn import scratch_search as SS

    amp = p["amp"]
    sel = p["select"]

    def sx1(x):
        return LO.tdict(LO.sdict(x))

    def sorted_x(x):
        from learn import full_controls_c1b as C

        return LO.tdict(LO.sdict(C.plugin(x, amp)))
    # --- the final, fresh; C2's fallbacks ---
    xs_final = sorted_x(final) if form == "plugin" else sx1(final)
    renders[0] += 2
    vf, pkf, shaf = judge(AM.fresh_render(new_renderer, x32, sel, xs_final, xs_final), xs_final)
    why = SS.usable(vf, pkf, bound)
    fallback = None
    answer = LO.sdict(xs_final)
    specs = [SS.dim_spec(d) for d in dims1] + ((s2rec or {}).get("dims") or [] if form == "plugin" else [])
    if why:
        st = (s2rec or {}).get("start")
        why1 = SS.usable(st["value"], st["peak_dbfs"], bound) if st else why
        if why1 is None:
            fallback, answer, specs = "step1", LO.sdict(sx1(bx)), [SS.dim_spec(d) for d in dims1]
        else:
            fallback, answer, specs = "start", LO.sdict(sx1(start)), []
    log(f"{p['pkey'][-60:]}: step 1 {s1['evaluations']} + step 2 {len((s2rec or {}).get('trace') or [])} ({kind}"
        f"{', fallback ' + fallback if fallback else ''}); {renders[0]} renders, {time.time() - t0:.0f} s")
    return {**base, "step1": s1, "step2": {"start_kind": kind, "first_start_miss": miss2,
                                            "trace": (s2rec or {}).get("trace"),
                                            "best_value": ((s2rec or {}).get("b") or {}).get("value")},
            "final_fresh": {"value": vf, "peak_dbfs": pkf, "render_sha256": shaf, "unusable": why},
            "fallback": fallback, "answer": {"select": sel, "settings": answer}, "searched_dims": specs,
            "renders": renders[0], "seconds": time.time() - t0, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "checkpoints": {str(c): s1["checkpoints"].get(str(c)) for c in S.CHECKPOINTS}}


# --- records, fallbacks, the entry (pure) ---------------------------------------------------------------------------------

def refusal_reason(rec):
    """(Pure.) A song record's FALLBACK_REASONS reason, or None when it searched."""
    ref = (rec or {}).get("refused") or {}
    for k, why in REFUSED_KEYS.items():
        if k in ref:
            return why
    if ref:
        raise SystemExit(f"an unknown refusal {sorted(ref)}: for the orchestrator")
    return None


def first_refusal(first_tags, records):
    """(Pure.) The rest waits for `--first 2`: each first song searched with its start check passed (a song whose start
    forms both sound different has no start check and passes as recorded). -> why, or None."""
    for t in first_tags:
        r = records.get(t)
        if r is None:
            return f"run `search --first {len(first_tags)}` first: {t} is not searched"
        if "start" in (r.get("refused") or {}) or "feature" in (r.get("refused") or {}):
            return f"{t} refused at its first check ({r['refused']}): look before the rest"
    return None


def chosen_record(main, rerun):
    """(Pure.) A song's record in force: a rerun (one, after a refusal) when it exists, else the first."""
    if rerun is not None:
        if not (main or {}).get("refused"):
            raise SystemExit("a rerun exists for a song that did not refuse")
        return rerun, "rerun"
    return main, "first"


def fallback_of(rec, start_sha):
    """(Pure.) The fallback record for a refused song (`board_search.fallback_record`), or None."""
    why = refusal_reason(rec)
    return None if why is None else S.fallback_record(why, start_sha)


def song_preset(rec, level, start_doc):
    """(Pure.) One song's board preset: the search's answer with the output gain `level` set, or brd-model's sealed
    preset for a refused song. -> (doc, "search" | "fallback")."""
    from learn import loudness_step as L

    if refusal_reason(rec) is not None:
        return B.preset_doc(start_doc["select"], start_doc["settings"]), "fallback"
    if not level or level.get("tag") != rec.get("part"):
        raise SystemExit(f"{rec.get('part')}: no level record")
    st = L.with_output(rec["answer"]["settings"], level["to"])
    return B.preset_doc(rec["answer"]["select"], st), "search"


def entry_with_fallbacks(entry, fallbacks):
    """(Pure.) entry.json's body with `"fallbacks": {tag: record}` (sorted; empty when none). The extra key leaves
    `board.entry_refusal` and the presets' hash unchanged."""
    return {**entry, "fallbacks": {t: fallbacks[t] for t in sorted(fallbacks)}}


def answers_report(tags, recs, how, levels, fallbacks, plan):
    """(Pure.) answers.json's report: per song its status, the staging's own fallback, the renders, the start check,
    the checkpoints' values, how far the answer moved and its band penalty (beside, never deciding)."""
    songs, total = {}, 0
    for t in tags:
        r = recs[t]
        total += int(r.get("renders") or 0) + int((levels.get(t) or {}).get("renders") or 0)
        songs[t] = {"record": how[t], "refused": refusal_reason(r), "staging_fallback": r.get("fallback"),
                    "renders": r.get("renders"), "start_kind": (r.get("step2") or {}).get("start_kind"),
                    "start_value": ((r.get("step1") or {}).get("start") or {}).get("value"),
                    "start_ref": ((r.get("step1") or {}).get("start") or {}).get("ref_value"),
                    "final": (r.get("final_fresh") or {}).get("value"),
                    "checkpoints": {c: (v or {}).get("value") for c, v in (r.get("checkpoints") or {}).items()},
                    "output_gain": None if t in fallbacks else {k: (levels.get(t) or {}).get(k)
                                                                 for k in ("from", "to", "wanted", "shortfall")}}
    return {"schema": RUN_SCHEMA, "plan_sha256": plan["sha256"], "songs": songs, "renders": total,
            "fallbacks": len(fallbacks), "searched": len(tags) - len(fallbacks)}


# --- the context: everything the run reads, injectable for the tests -------------------------------------------------------

class Ctx:
    """The run's inputs. The defaults read the machine (the plugin, the feature process, the ledger on origin/board);
    the tests inject stubs. Nothing here reads truth/, draw.json, a board carrier or a board score."""

    def __init__(self, data=None, ledger=None, new_renderer=None, objective_for=None, carrier_audio=None, lists=None,
                 stock=None, s_table=None, model_data=None, commit=None, load_board=None, log=print, guard=True):
        self.data = data
        self.root = B.board_root(data)
        self._ledger = ledger
        self.new_renderer = new_renderer
        self.objective_for = objective_for
        self.carrier_audio = carrier_audio or BC.carrier_audio
        self._lists = lists
        self._stock = stock
        self._s_table = s_table
        self._model_data = model_data
        self._commit = commit
        self.load_board = load_board or (lambda: B.load_board(self.root))
        self.log = log
        self.guard = guard

    def ledger(self):
        if self._ledger is None:
            self._ledger = B.branch_entry()
        return self._ledger

    def renderer(self):
        if self.new_renderer is None:
            from learn import cc_build as CB

            self.new_renderer = CB.new_renderer
        return self.new_renderer

    def lists(self):
        if self._lists is None:
            from learn import full_controls_c1b as C

            self._lists = C.mic_lists()
        return self._lists

    def stock(self, cls):
        if self._stock is None:
            self._stock = BC.a1_plan()
        return self._stock["stock"][cls]

    def s_table(self):
        if self._s_table is None:
            from learn import pipeline_fix as P

            self._s_table = json.loads((P.out_dir() / "ls" / "s-table.json").read_text())["table"]
        return self._s_table

    def model_data(self):
        if self._model_data is None:
            from learn import board_model as BM

            self._model_data = BM.model_data_now()
        return self._model_data

    def commit(self):
        return self._commit or B.head_commit()

    def code_check(self, plan=None):
        """The code is frozen (the plan's commit): HEAD on origin/board with no uncommitted change under learn/; after
        the plan, HEAD is the plan's commit. Skipped with the guard off (the tests)."""
        if not self.guard:
            return
        head = B.head_commit()
        why = code_refusal(head, plan, B.git("merge-base", "--is-ancestor", head, B.BOARD_REF).returncode == 0,
                           B.git("status", "--porcelain", "--", "learn").stdout)
        if why:
            raise SystemExit(why)

    def objective(self, plan, stem, mix, cls):
        """The song's objective (`.value(segments)` -> the distance): the injected factory, else U1's
        (`u1_objective`), its feature process started once for this process and closed by `close`."""
        if self.objective_for is not None:
            return self.objective_for(plan, stem, mix, cls)
        return u1_objective(self, plan, stem, mix, cls)

    def close(self):
        c = getattr(self, "_client", None)
        if c is not None:
            c.close()
            self._client = None

    def machine_check(self):
        """Before renders: no separation beside, a render slot held, the disk guard."""
        if not self.guard:
            return
        from learn import local_objective as LO
        from learn import note_replay as NR

        NR.no_separation_beside()
        LO._wait_cap()

    def disk_guard(self):
        if not self.guard:
            return
        from learn import pretrain_set as PS

        if PS.free_gb() < B.DISK_GUARD_GB:
            raise SystemExit(f"DISK GUARD: free disk below {B.DISK_GUARD_GB:.0f} GB")


class U1Objective:
    """U1's song objective (`tone_stats.song_objective`, no band: the band's penalty is `board_judge`'s) as
    `.value(segments)`; U1's FeatureFailure (a SystemExit) becomes FeatureFailed, a refusal of the song."""

    def __init__(self, obj, failure):
        self.obj, self.failure = obj, failure

    def value(self, segments):
        try:
            return self.obj.value(segments)
        except self.failure as e:
            raise FeatureFailed(str(e)) from e


def u1_objective(ctx, plan, stem, mix, cls):
    """U1's objective for one song through its entry point `tone_stats.song_objective`: the feature process
    (`EmbedClient`, torch at MACHINE["feature_threads"]) started once a run process and closed by `Ctx.close`; ts-hand's
    weights from the plan's sealed weights.json; ts-both's scales from the screen's outcome. -> U1Objective."""
    from learn import tone_stats as TS

    cfg = plan["config"]
    o = cfg["objective"]
    weights = TS.load_weights(ctx.data, sha=plan["inputs"]["weights"]) if o in (S.TS_HAND, S.TS_BOTH) else None
    scales = cfg.get("both_scales") if o == S.TS_BOTH else None
    try:
        if getattr(ctx, "_client", None) is None:
            ctx._client = TS.EmbedClient(threads=S.MACHINE["feature_threads"])
        obj = TS.song_objective(o, stem, mix, client=ctx._client, weights=weights, scales=scales, data=ctx.data,
                                cls=cls)
    except TS.FeatureFailure as e:
        raise FeatureFailed(str(e)) from e
    return U1Objective(obj, TS.FeatureFailure)


# --- the song's inputs ----------------------------------------------------------------------------------------------------

def model_folder(t, root):
    return B._r(root) / "model" / t


def song_record(ctx, t, board, model_entry, model_docs, model_plan):
    """One song's plan record (zero renders): `entry_inputs`' fields, brd-model's class and amp, its sealed preset's
    sha256 (the start), its run folder's files' sha256 (tied to the preset), the stem's descriptors and carriers."""
    import numpy as np

    inp = B.entry_inputs(board, t, ctx.root)
    doc = model_docs[t]
    folder = model_folder(t, ctx.root)
    run = read_json(folder / "run.json")
    why = folder_refusal(t, doc, run, model_plan, B.file_sha(folder / "model.xml"))
    if why:
        raise SystemExit(why)
    cls = model_plan["songs"][t]["cls"]
    w = np.load(folder / "work" / "window.npz")
    stem = np.asarray(w["stem"], np.float64)
    desc = BC.descriptors(stem)
    return {"kind": inp["kind"], "inputs": {k: v for k, v in inp.items() if k != "song"}, "cls": cls,
            "amp": doc["amp"], "select": doc["select"], "start_sha256": model_entry["presets"][t],
            "files": {"window.npz": B.file_sha(folder / "work" / "window.npz"),
                      "model.xml": B.file_sha(folder / "model.xml"), "run.json": B.file_sha(folder / "run.json")},
            "stem_descriptors": desc}


def carriers_of(ctx, rec, carriers, pool):
    """The song's carrier rows by the plan's carrier set, each with its audio's sha256 (zero renders)."""
    from learn import scratch_search as SS

    if carriers == S.MATCHED:
        m = BC.song_carriers(rec["stem_descriptors"], rec["cls"], pool)
        rows = m["carriers"]
    else:
        rows = BC.fixed_rows(rec["cls"], {"stock": {rec["cls"]: ctx.stock(rec["cls"])}})["carriers"]
    return [{**r, "audio_sha256": SS.npy_sha(ctx.carrier_audio(r))} for r in rows]


def require_plan_seal(ctx):
    """Refuse unless origin/board's `phase_board_search_plan` names plan.json's sha256. -> (plan, sha)."""
    p = plan_path(ctx.data)
    if not p.exists():
        raise SystemExit(f"{p}: no run plan (`plan` first)")
    sha = B.file_sha(p)
    why = B.seal_refusal(ctx.ledger(), S.KEY_PLAN, sha)
    if why:
        raise SystemExit(why)
    plan = json.loads(p.read_text())
    plan["sha256"] = sha
    return plan, sha


def model_entry(ctx):
    """brd-model's sealed entry: entry.json and its presets, checked against the ledger. -> (entry, docs)."""
    e, sha, docs = B.load_entry(B.MODEL, ctx.root)
    why = B.entry_seal_refusal(ctx.ledger(), e, sha)
    if why:
        raise SystemExit(f"brd-model: {why}")
    return e, docs


def song_inputs(ctx, t, plan):
    """One song's search inputs, every hash checked against plan.json: (part, joined input, layout, stem, mix, start
    doc, band). Reads `entry_inputs`, brd-model's sealed preset and run folder, the plan's carriers, the band."""
    import numpy as np

    from learn import scratch_search as SS

    sr = plan["songs"][t]
    board = ctx.load_board()
    inp = B.entry_inputs(board, t, ctx.root)
    if {k: v for k, v in inp.items() if k != "song"} != sr["inputs"]:
        raise SystemExit(f"{t}: entry_inputs changed since the plan")
    e, docs = model_entry(ctx)
    if e["presets"][t] != sr["start_sha256"]:
        raise SystemExit(f"{t}: brd-model's sealed preset is not the plan's start")
    folder = model_folder(t, ctx.root)
    for name, rel in (("window.npz", "work/window.npz"), ("model.xml", "model.xml"), ("run.json", "run.json")):
        if B.file_sha(folder / rel) != sr["files"][name]:
            raise SystemExit(f"{t}: brd-model's {name} is not the plan's")
    w = np.load(folder / "work" / "window.npz")
    stem, mix = np.asarray(w["stem"], np.float64), np.asarray(w["mix"], np.float64)
    xs = []
    for c in sr["carriers"]:
        x = ctx.carrier_audio(c)
        if SS.npy_sha(x) != c["audio_sha256"]:
            raise SystemExit(f"{t}: carrier {c['id']}'s audio is not the plan's")
        xs.append(x)
    x32, layout = BC.join(xs, plan["join_gap_s"])
    band_doc = json.loads(BC.band_path(ctx.data).read_text())
    if B.file_sha(BC.band_path(ctx.data)) != plan["inputs"]["band"]:
        raise SystemExit("band.json is not the plan's")
    band = BC.band_of_song(band_doc, sr["cls"], sr["amp"])
    part = {"pkey": t, "amp": sr["amp"], "select": sr["select"]}
    return part, x32, layout, stem, mix, docs[t], band


def start_reference(ctx, t, plan, part, x32, judge, start, data=None):
    """The song's start reference (2 renders), written once: the first evaluation step 1 asks for, rendered in its own
    fresh primed process through the joined carriers and valued as the search values it. -> (value, renders used)."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import local_objective as LO
    from learn import scratch_search as SS

    path = start_path(t, ctx.data)
    sha = SS.npy_sha(x32)
    if path.exists():
        rec = json.loads(path.read_text())
        if rec["input_sha256"] != sha or rec["plan_sha256"] != plan["sha256"]:
            raise SystemExit(f"{t}: start.json was made for another input or plan")
        return rec["value"], 0
    xs = first_evaluation(start, part["amp"])
    if xs != LO.tdict(LO.sdict(start)):
        raise SystemExit(f"{t}: the first evaluation is not the priming sx1(start)")
    y = np.asarray(AM.fresh_render(ctx.renderer(), x32, part["select"], xs, xs), np.float64)
    v, pk, rsha = judge(y, xs)
    save_once(path, {"tag": t, "plan_sha256": plan["sha256"], "input_sha256": sha, "value": v, "peak_dbfs": pk,
                     "parts": judge.last, "render_sha256": rsha, "renders": 2,
                     "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    return v, 2


def search_song(ctx, t, plan, out):
    """One song's search (renders), its record written once to `out`. -> the record."""
    from learn import scratch_search as SS

    cfg = plan["config"]
    part, x32, layout, stem, mix, start_doc, band = song_inputs(ctx, t, plan)
    base = {"schema": RUN_SCHEMA, "tag": t, "plan_sha256": plan["sha256"], "input_sha256": SS.npy_sha(x32),
            "carriers": [c["id"] for c in plan["songs"][t]["carriers"]], "join_gap_s": plan["join_gap_s"],
            "objective": cfg["objective"], "band_weight": cfg["band_weight"]}
    form, start, bad = choose_start(start_doc["settings"], part["amp"])
    if form is None:
        rec = {**base, "part": t, "refused": {"start_changes_what_sounds": bad}, "renders": 0}
        save_once(out, rec)
        return rec
    tol = float(cfg["start_tols"][cfg["objective"]])
    try:
        obj = ctx.objective(plan, stem, mix, plan["songs"][t]["cls"])
        judge = board_judge(obj, band, cfg["band_weight"], layout)
        sref, used = start_reference(ctx, t, plan, part, x32, judge, start)
        rec = stage(part, x32, judge, ctx.renderer(), ctx.lists(), start, sref, tol, log=ctx.log)
        rec["renders"] += used
    except FeatureFailed as e:
        rec = {"part": t, "refused": {"feature": str(e)}, "renders": None}
    rec = {**base, **rec, "start_form": form, "start_form_changes": bad,
           "carrier_renders": None if rec.get("renders") is None else rec["renders"] * len(base["carriers"])}
    save_once(out, rec)
    return rec


def level_song(ctx, t, plan, rec):
    """The answer's output gain re-matched (4 renders): `loudness_step.matched_gain` against S's LUFS on the class's
    two stock DIs (`product_path.cmd_render`'s fresh primed trimmed renders, `cmd_pick`'s rule). -> level.json."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import local_objective as LO
    from learn import loudness_step as L
    from learn import pretrain_set as PS
    from learn import song_aug as SA

    sr = plan["songs"][t]
    trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
    st = LO.tdict(rec["answer"]["settings"])
    lufs = []
    for s in ctx.stock(sr["cls"]):
        di = ctx.carrier_audio({"path": s["di_path"], "start_s": s["start_s"]})
        y = np.asarray(AM.fresh_render(ctx.renderer(), di, rec["answer"]["select"], st, st), np.float64)
        lufs.append(float(SA.lufs(y[trim[0]:trim[1]])))
    g0 = float(rec["answer"]["settings"][L.OUTPUT])
    gain, want, short = L.matched_gain(g0, ctx.s_table()[sr["amp"]][sr["cls"]], lufs)
    doc = {"tag": t, "plan_sha256": plan["sha256"], "from": g0, "to": gain, "wanted": want, "shortfall": short,
           "lufs": lufs, "renders": 2 * len(lufs), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(level_path(t, ctx.data), doc)
    return doc


def record_of(ctx, t):
    """A song's record in force (`chosen_record`). -> (record or None, "first" | "rerun")."""
    return chosen_record(read_json(search_path(t, ctx.data)), read_json(rerun_path(t, ctx.data)))


# --- the steps -------------------------------------------------------------------------------------------------------------

def do_plan(ctx):
    """The run plan (zero renders), written once. -> (plan, sha256)."""
    out = plan_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the run plan is written once (a rerun is a new entry name)")
    led = ctx.ledger()
    if not led or S.KEY_SEARCH not in led:
        raise SystemExit(f"{B.BOARD_REF} has no {S.KEY_SEARCH}: the declaration first")
    why = config_refusal(led)
    if why:
        raise SystemExit(why)
    ctx.code_check()
    cfg = config_of(led)
    if B.entry_json(S.SEARCH, ctx.root).exists() or B.entry_dir(S.SEARCH, ctx.root).exists():
        raise SystemExit(f"{S.SEARCH} exists on the board: an entry is never overwritten")
    board = ctx.load_board()
    tags = B.live_tags(board, "all")
    e, docs = model_entry(ctx)
    mplan = json.loads((B._r(ctx.root) / "model" / "plan.json").read_text())
    pool = json.loads(BC.pool_path(ctx.data).read_text())
    if pool.get("class_tags") is not None and pool["class_tags"] != json.loads(json.dumps(BC.CLASS_TAGS)):
        raise SystemExit("pool.json was written under another class-to-tag rule than board_carriers.CLASS_TAGS")
    inputs = {"pool": B.file_sha(BC.pool_path(ctx.data)), "band": B.file_sha(BC.band_path(ctx.data)),
              "model_plan": B.file_sha(B._r(ctx.root) / "model" / "plan.json"),
              "model_entry": B.file_sha(B.entry_json(B.MODEL, ctx.root))}
    weights = S.search_root(ctx.data) / "weights.json"
    if cfg["objective"] in (S.TS_HAND, S.TS_BOTH):
        if not weights.exists():
            raise SystemExit(f"{cfg['objective']} needs U1's weights.json")
        inputs["weights"] = B.file_sha(weights)
    songs = {}
    for t in tags:
        if t not in docs:
            raise SystemExit(f"{t}: brd-model holds no preset for a live song")
        rec = song_record(ctx, t, board, e, docs, mplan)
        rec["carriers"] = carriers_of(ctx, rec, cfg["carriers"], pool)
        songs[t] = rec
    plan = {"schema": PLAN_SCHEMA, "plan": PLAN_DOC, "commit": ctx.commit(), "config": cfg,
            "search_rule": S.SEARCH_RULE, "budgets": {"step1": S.SEARCH_RULE["step1"], "rooms": S.SEARCH_RULE["rooms"],
                                                      "mics_eq": S.SEARCH_RULE["mics_eq"]},
            "checkpoints": list(S.CHECKPOINTS), "join_gap_s": BC.JOIN_GAP_S, "start_forms": list(START_FORMS),
            "class_tags": BC.CLASS_TAGS, "class_tags_call": BC.CLASS_TAGS_CALL,
            "pool_class_tags": pool.get("class_tags"),
            "fallback_rule": S.FALLBACK_RULE, "machine": S.MACHINE, "inputs": inputs,
            "model_data": ctx.model_data(), "first": first_two(board, tags), "songs": songs,
            "time": time.strftime("%Y-%m-%d %H:%M:%S"), "ledger": f"{B.LEDGER_ID} {S.KEY_PLAN}"}
    save_once(out, plan)
    return plan, B.file_sha(out)


def first_two(board, tags):
    """(Pure.) The songs checked before the rest: the first built and the first real song in tag order (brd-model's
    rule), else the first two."""
    kind = {s["tag"]: s["kind"] for s in board.get("songs") or []}
    out = [next((t for t in sorted(tags) if kind.get(t) == k), None) for k in B.KINDS]
    out = [t for t in out if t]
    return out if len(out) == FIRST else sorted(tags)[:FIRST]


def mine(tags, shard):
    k, n = shard
    return [t for j, t in enumerate(sorted(tags)) if j % n == k]


def do_start(ctx, shard=(0, 1)):
    """Each song's start reference (2 renders a song). -> renders used."""
    plan, _ = require_plan_seal(ctx)
    ctx.code_check(plan)
    ctx.machine_check()
    total = 0
    for t in mine(plan["songs"], shard):
        part, x32, layout, stem, mix, start_doc, band = song_inputs(ctx, t, plan)
        form, start, _ = choose_start(start_doc["settings"], part["amp"])
        if form is None:
            ctx.log(f"{t}: both start forms change what sounds: the song will refuse (fallback)")
            continue
        cfg = plan["config"]
        judge = board_judge(ctx.objective(plan, stem, mix, plan["songs"][t]["cls"]), band, cfg["band_weight"], layout)
        v, used = start_reference(ctx, t, plan, part, x32, judge, start)
        total += used
        ctx.log(f"{t}: start reference {v:.5f}; renders so far {total}")
    return total


def do_search(ctx, shard=(0, 1), first=0, rerun=False):
    """One shard of the searches (renders); each record written once. -> (renders, refused tags)."""
    plan, _ = require_plan_seal(ctx)
    ctx.code_check(plan)
    tags = sorted(plan["songs"])
    todo = mine(tags, shard)
    if first:
        todo = [t for t in plan["first"] if t in todo][:first]
    elif not rerun:
        recs = {t: record_of(ctx, t)[0] for t in plan["first"]}
        why = first_refusal(plan["first"], recs)
        if why:
            raise SystemExit(why)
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
        rec = search_song(ctx, t, plan, out)
        total += rec.get("renders") or 0
        if rec.get("refused"):
            refused.append(t)
            ctx.log(f"{t}: REFUSED ({refusal_reason(rec)}): {json.dumps(rec['refused'], default=str)[:300]}")
            if "feature" in rec["refused"]:
                raise SystemExit(f"{t}: the feature process failed; the shard stops (`--rerun` reruns it once)")
        ctx.log(f"{t}: {rec.get('renders')} renders; shard total {total} in {time.time() - t0:.0f} s "
                f"({total / max(1.0, time.time() - t0) * 3600:.0f} an hour)")
    return total, refused


def do_level(ctx, shard=(0, 1)):
    """The output gain of every searched song in the shard (4 renders a song). -> renders used."""
    plan, _ = require_plan_seal(ctx)
    ctx.code_check(plan)
    ctx.machine_check()
    total = 0
    for t in mine(plan["songs"], shard):
        if level_path(t, ctx.data).exists():
            continue
        rec, _ = record_of(ctx, t)
        if rec is None:
            raise SystemExit(f"{t}: not searched")
        if refusal_reason(rec) is not None:
            continue
        ctx.disk_guard()
        total += level_song(ctx, t, plan, rec)["renders"]
    return total


def do_answers(ctx):
    """brd-search's entry (zero renders), written once. -> (entry, entry.json's sha256, report)."""
    plan, plan_sha = require_plan_seal(ctx)
    ctx.code_check(plan)
    if answers_path(ctx.data).exists():
        raise SystemExit(f"{answers_path(ctx.data)} exists: the answers are written once")
    board = ctx.load_board()
    tags = B.live_tags(board, "all")
    if sorted(tags) != sorted(plan["songs"]):
        raise SystemExit("the board's live songs are not the plan's")
    e, docs_model = model_entry(ctx)
    recs, how, levels, fallbacks, docs = {}, {}, {}, {}, {}
    for t in tags:
        rec, how[t] = record_of(ctx, t)
        if rec is None:
            raise SystemExit(f"{t}: not searched")
        if rec.get("plan_sha256") != plan_sha:
            raise SystemExit(f"{t}: searched under another plan")
        recs[t] = rec
        if e["presets"][t] != plan["songs"][t]["start_sha256"]:
            raise SystemExit(f"{t}: brd-model's sealed preset is not the plan's start")
        fb = fallback_of(rec, plan["songs"][t]["start_sha256"])
        if fb:
            fallbacks[t] = fb
        else:
            levels[t] = read_json(level_path(t, ctx.data))
            if not levels[t] or levels[t].get("plan_sha256") != plan_sha:
                raise SystemExit(f"{t}: no level record under this plan (`level` first)")
        docs[t], _ = song_preset(rec, levels.get(t), docs_model[t])
        on = B.time_effects_on(docs[t]["settings"])
        if on:
            raise SystemExit(f"{t}: time effects on {on}: stop, for the orchestrator")
    entry, _ = B.write_entry(S.SEARCH, docs, ABOUT, plan["commit"], "all", True, board, ctx.root)
    full = entry_with_fallbacks(entry, fallbacks)
    why = B.entry_refusal(full, board)
    if why:
        raise SystemExit(f"the entry with its fallbacks: {why}")
    B.entry_json(S.SEARCH, ctx.root).write_text(json.dumps(full, indent=1) + "\n")
    sha = B.file_sha(B.entry_json(S.SEARCH, ctx.root))
    rep = answers_report(tags, recs, how, levels, fallbacks, plan)
    rep.update({"presets_sha256": full["presets_sha256"], "entry_sha256": sha,
                "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    save_once(answers_path(ctx.data), rep)
    return full, sha, rep


# --- the command line --------------------------------------------------------------------------------------------------------

def _ctx(args):
    return Ctx(data=args.data_dir, log=lambda m: print(m, flush=True))


def cmd_plan(args):
    plan, sha = do_plan(_ctx(args))
    for t, r in sorted(plan["songs"].items()):
        print(f"{t} {r['kind']:5s} {r['cls']:6s} {r['amp']:5s} carriers {', '.join(c['id'] for c in r['carriers'])}")
    print(f"BOARD-SEARCH PLAN DONE: {len(plan['songs'])} songs, row {plan['config']['row']}, band weight "
          f"{plan['config']['band_weight']}, join gap {plan['join_gap_s']} s; for {S.KEY_PLAN}: sha256 {sha}, commit "
          f"{plan['commit']}")


def cmd_start(args):
    ctx = _ctx(args)
    try:
        n = do_start(ctx, args.shard)
    finally:
        ctx.close()
    print(f"BOARD-SEARCH START DONE {args.shard[0]}/{args.shard[1]}: {n} renders", flush=True)


def cmd_search(args):
    ctx = _ctx(args)
    try:
        n, refused = do_search(ctx, args.shard, args.first, args.rerun)
    finally:
        ctx.close()
    if args.first:
        from learn import pretrain_set as PS

        print(f"FIRST-{args.first} CHECK: free disk {PS.free_gb():.1f} GB (decimal); refused {refused}", flush=True)
    print(f"BOARD-SEARCH SEARCH DONE {args.shard[0]}/{args.shard[1]}: {n} renders; refused {refused}", flush=True)


def cmd_level(args):
    n = do_level(_ctx(args), args.shard)
    print(f"BOARD-SEARCH LEVEL DONE {args.shard[0]}/{args.shard[1]}: {n} renders", flush=True)


def cmd_answers(args):
    full, sha, rep = do_answers(_ctx(args))
    print(f"BOARD-SEARCH ANSWERS: {len(full['presets'])} presets ({rep['searched']} searched, {rep['fallbacks']} "
          f"fallbacks {sorted(full['fallbacks'])}), {rep['renders']} renders; for {S.KEY_ENTRY}: presets_sha256 "
          f"{full['presets_sha256']}, sha256 {sha} (entry.json, with its fallbacks), plan_sha256 {rep['plan_sha256']}")


def _shard(s):
    from learn import board_build as BB

    return BB.shard(s)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_search_run", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("plan", cmd_plan), ("start", cmd_start), ("search", cmd_search), ("level", cmd_level),
                     ("answers", cmd_answers)):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(B.DATA))
        if name in ("start", "search", "level"):
            p.add_argument("--shard", type=_shard, default=(0, 1))
        if name == "search":
            p.add_argument("--first", type=int, default=0)
            p.add_argument("--rerun", action="store_true")
        p.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
