"""Tone King X's search route (unit U2 of the tk-groundwork plan, 2026-12-18; the rules, the schemas, the guards and the
signatures are `learn/board_tk.py`'s, ledger `board` `phase_board_tk`). brd-tame's route on Tone King's space: Morgan's
staged search (`board_search_run.stage`), then the trim-back and the output level (`board_tame_run.trim_rung`).

    $MAIN -u -m learn.tk_route check                   # Phase A2: two fits and one song through the whole route
    $MAIN -u -m learn.tk_route check --rerun           # after TKS-fault, once: what faulted, again
    $MAIN -u -m learn.tk_route check --reread          # after TKS-more, once: one more unit
    $MAIN -u -m learn.tk_route check --song-again      # after hold_b and its recorded fix, once: the song's route alone
    $MAIN -u -m learn.tk_route song TAG [--pass2]      # Phase B: one song from its brd-tk-now preset; --pass2: its one more pass

**What is mirrored and what is imported.** Morgan-wired functions are mirrored here (`board_tk.MORGAN_WIRED`): `stage`,
`first_evaluation`, `start_reference`, `j0_judge`, `replay`, and the trim's rung and its evaluator, which measure level on
Morgan's table. Everything that takes its space or numbers as arguments is imported: `coord_search`, `knob_search`,
`at_limit`, `step1_choice`, `best_index`, `usable`, `trim_back`, `tidy_inert`, `level_ok`, `level_record`, `do_carrier`.
`_dry_stages` is both the search's step 2 and the replay's, so the two cannot drift.

**Never start a separation beside A2.** The separation jobs' own check for renders (`local_objective.RENDERS`) does not know
this command, so they would not wait for it, and this command looks for a separation once a process, before its first
render. A2 waits for one that already runs; whoever launches it keeps new ones off until it ends (the orchestrator, with the
ML session). The same holds for `song`.

**Records.** Every record is written once, atomically, in the search's own folder (`board_tk.RUN_FILES`), and is taken up
again only for the same given preset, render input, render configuration and sealed recipe (RECORD_RECIPE_RULE). The first song's search record also holds `start_again`: its
start rendered once more at the end of step 1, in the same process (START_AGAIN_RULE). `renders` in a record counts everything
behind it: a rerun's includes the start's and the missed attempt's. Renders lost to an interruption before a record was
written are not counted.

**Silence is never scored, and a plugin that is not ready is no silence** (SILENCE_RULE). The server renders only once the plugin has
sounded, so a render that is exact zeros is the settings' own silence: it stops the run (`board_tk.silence_stops`), no record of it is
written and no rerun is spent. A plugin that never sounded (`board_tk.NotReady`) stops the run too, whatever the settings: no record, no
fault.json, nothing spent, and the same command goes on once the cause is known.

**A song of Phase B** (ledger `phase_board_tk_amend_5` and `_6`; songs/ and songs-pass2/) goes the same way with these differences; A2's
folders keep A2's form. Its judge is `window_judge`: the mean of the two halves' scores, each call's halves written to
halves.jsonl. Every renderer is behind `never_both_off`: a setting with both cabs off is answered with silence and the plugin is not
asked. Its folder keeps three fresh renders (`board_tk.SONG_KEPT`). `checked_route` records a stop (`fault.json`) and that folder
never runs again; `pre_doc` reads a check song's folder into the record its cell comes from.

**What stops and what is a fault.** A refusal (a guard, a missing or changed input, the disk) raises SystemExit and
writes nothing; so do a silent render and a plugin that was not ready. A crash raises a RuntimeError: `check` records it for A2's
song (`fault.json`, so a resumed check reads it and does not try again). Any other error is the set-up's, not the plugin's: it
passes on, and no record is written.

**What the orchestrator sees after A2**, beside the TKS cell and never deciding it (`beside`): the mean d and each unit's with its
class; `mixed`, when it reads that the search works although a unit did not gain; and `hold_b`, when the song fell back: the cell
stands, and Phase B stays shut until its cause and fix are on main, and after them the record of the song's one more run
(`--song-again`), which must reach the search with no new hold (`board_tk.hold_b_refusal`). That run has a folder and a record of
its own: nothing is moved or replaced.

Standard library at import. Tests: tests/test_tk_route.py.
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

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board_tk as T  # noqa: E402  (stdlib at import)

PLAN_DOC = "the tk-groundwork plan, unit U2 (ledger " + T.KEY + ")"
COPIED = ("window.npz", "rebuilt.npy", "rebuild.json")    # what do_carrier reads of a stored run
FAULT_FILE = T.RUN_FILES["fault"]                         # why a song's route raised: A2's song, and any song of Phase B
FAULT_SCHEMA = "tk-song-fault-1"
AGAIN_SCHEMA = "tk-a2-song-again-1"                       # FILES' `song_again`: the song's one more run after a hold
REFUSED_FIELDS = ("step1", "step2", "final_fresh", "fallback", "answer", "searched_dims", "at_limit")
CARRIER_CODES = {"assets": "rebuild"}                     # product_rebuild's codes that board_tk names otherwise


# --- files -------------------------------------------------------------------------------------------------------------------

def read_json(path):
    path = pathlib.Path(path)
    return json.loads(path.read_text()) if path.exists() else None


def save_once(path, rec, schema=None):
    """Writes a record once and atomically; schema: the SCHEMAS name it must fit. -> rec."""
    path = pathlib.Path(path)
    if path.exists():
        raise SystemExit(f"{path} exists: it is written once")
    bad = T.record_problems(schema, rec) if schema else []
    if bad:
        raise RuntimeError(f"not a {schema} record: {bad}")
    text = json.dumps(rec, indent=1, default=float) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text)
    tmp.replace(path)
    return rec


def own_path(path):
    """A record's path below board-tk/ (its folder and name when it is elsewhere, as in a test)."""
    parts = pathlib.Path(path).parts
    at = [i for i, part in enumerate(parts) if part == T.ROOT_DIR]
    return "/".join(parts[at[-1] + 1:] if at else parts[-2:])


def take_up(path, p, input_sha256, older=False, **same):
    """A stored record, or None when there is none. SystemExit when it was made from another given preset or input
    (`resume_refusal`), with another recipe or none (`recipe_refusal`; older: A2's, which names none, is taken as it is), or with
    another value of `same` (the lag, the latency, the mode, ...)."""
    rec = None if path is None else read_json(path)
    if rec is None:
        return None
    why = T.resume_refusal(rec, p["given_sha256"], input_sha256)
    off = sorted(k for k, v in same.items() if rec.get(k) != v)
    if why is None:
        sha = T.recipe_sha()
        why = None if older and T.record_recipe(rec, sha) == T.KEY_RECIPE_2 else T.recipe_refusal(rec, sha)
    if why is None and off:
        why = f"the stored record was made with another {', '.join(off)}"
    if why:
        raise SystemExit(f"{path}: {why}")
    return rec


# --- the judge --------------------------------------------------------------------------------------------------------------------

def judge_lag(lag, latency):
    """LATENCY_RULE: a lag stored against Morgan renders, for a plugin of another latency."""
    return int(lag) + T.MORGAN_LATENCY - int(latency)


def _section():
    from learn import pretrain_set as PS

    return slice(int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))


def _half_distance(ref, y, di, lag, half, latency):
    """`note_replay.half_distance` with the latency passed in (Morgan's is hard-coded there); a refusal is the worst."""
    from analysis.aligned import aligned_distance

    from learn import knob_ceiling as K

    a, b = K.R.HALVES[half]
    d = aligned_distance(ref, y, di, lag=judge_lag(lag, latency), render_latency=int(latency), start_s=a, end_s=b).distance
    return math.inf if d is None else d


def j0_judge(x32, ref_blank, lag, search, latency):
    """`board_search_run.j0_judge` at the plugin's own latency, equal to it at Morgan's. x32: the render input with its
    lead-in; ref_blank: the judged section without it; lag: as stored. -> judge(y, xs=None) -> (J0, peak dBFS, sha256)."""
    import numpy as np

    from learn import arm_a_mega53 as A
    from learn import audibility_measure as AM

    cut = _section()
    dj = np.asarray(x32, np.float64)[cut]

    def judge(y, xs=None):
        y = np.asarray(y, np.float64)[cut]
        if not np.isfinite(y).all():
            return math.inf, None, AM.audio_sha(np.nan_to_num(y))
        return _half_distance(ref_blank, y, dj, lag, search, latency), A.peak_dbfs(y, trim_s=0.0), AM.audio_sha(y)
    return judge


def half_judge(x32, ref, lag, latency):
    """`j0_judge`'s reading of one render on either half. x32, ref and lag as there, ref not blanked.
    -> judge(y, half) -> J0 on half 'A' or 'B'."""
    import numpy as np

    cut = _section()
    dj = np.asarray(x32, np.float64)[cut]

    def judge(y, half):
        y = np.asarray(y, np.float64)[cut]
        return _half_distance(ref, y, dj, lag, half, latency) if np.isfinite(y).all() else math.inf
    return judge


def sounding_halves(ref):
    """(numpy.) WINDOW_RULE: the halves whose stretch of the reference holds any sound. -> [half]."""
    import numpy as np

    from learn import knob_ceiling as K
    from learn import pretrain_set as PS
    from learn import scratch_search as SS

    spans = {h: SS.search_window(h, K.R.HALVES, PS.SR) for h in sorted(K.R.HALVES)}
    return [h for h, (lo, hi) in spans.items() if np.any(np.asarray(ref)[lo:hi])]


def window_judge(x32, ref, lag, latency, path=None):
    """WINDOW_RULE's judge in `j0_judge`'s form: the mean of `half_judge` on both halves, or the one half that is not blank. ref: the
    stem, not blanked. path: halves.jsonl, one line a call as it is judged, under `judge.part`; a half left out is null, an unusable
    one Infinity. -> judge(y, xs=None) -> (score, peak dBFS, sha256), with `used`, `blank` and `part`."""
    import numpy as np

    from learn import arm_a_mega53 as A
    from learn import audibility_measure as AM
    from learn import knob_ceiling as K

    half, cut = half_judge(x32, ref, lag, latency), _section()

    def judge(y, xs=None):
        got = {h: half(y, h) if h in judge.used else None for h in sorted(K.R.HALVES)}
        read = [v for v in got.values() if v is not None]
        value = sum(read) / len(read) if read else math.inf
        y = np.asarray(y, np.float64)[cut]
        whole = bool(np.isfinite(y).all())
        sha = AM.audio_sha(y if whole else np.nan_to_num(y))
        if path is not None:
            _add_line(path, {"part": judge.part, "value": value, **{h.lower(): v for h, v in got.items()}, "render_sha256": sha})
        return value, A.peak_dbfs(y, trim_s=0.0) if whole else None, sha
    judge.used, judge.part = sounding_halves(ref), "search"
    judge.blank = [h for h in sorted(K.R.HALVES) if h not in judge.used]
    return judge


def _add_line(path, line):
    """One JSON line appended; a line that an interruption cut off is closed first, so it spoils only itself."""
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "ab+") as f:
        if f.tell():
            f.seek(-1, os.SEEK_END)
            if f.read(1) != b"\n":
                f.write(b"\n")
        f.write((json.dumps(line, default=float) + "\n").encode())


def read_halves(path):
    """halves.jsonl's lines, in order, without any that were cut off; [] when there is no file."""
    out = []
    for text in pathlib.Path(path).read_text().splitlines() if pathlib.Path(path).exists() else ():
        try:
            out.append(json.loads(text))
        except ValueError:
            continue
    return out


def trial_lines(rec, halves):
    """(Pure.) The lines of a search record's own trials: (step 1's, step 2's), or None when they do not match it value for value.
    The record's search was written in one go: step 1, a first start of step 2 that missed, step 2, the fresh final. What
    stands before it is an earlier attempt's."""
    s1, s2, final = rec.get("step1"), rec.get("step2") or {}, rec.get("final_fresh")
    if not s1 or not final:
        return None
    one, two = [t["value"] for t in s1["trials"]], [t["value"] for t in s2.get("trace") or []]
    missed = [v for _, v in sorted((s2.get("first_start_miss") or {}).items())]    # 'canonical' was tried before 'raw_after_miss'
    want = [*one, *missed, *two, final["value"]]
    got = [x for x in halves if x.get("part") == "search"][-len(want):]
    if [x.get("value") for x in got] != want or got[-1].get("render_sha256") != final["render_sha256"]:
        return None
    return got[:len(one)], got[len(one) + len(missed):-1]


def apart_judge(x32, latency):
    """A1's `apart`: one render read against another as its reference, both of the same input and latency, so with no lag between
    them. -> judge(y, twin) -> J0 on the search's half; inf when it cannot be read."""
    import numpy as np

    from learn import board as B

    def judge(y, twin):
        ref = np.asarray(twin, np.float64)[_section()]
        return half_judge(x32, ref, int(latency) - T.MORGAN_LATENCY, latency)(y, B.SEARCH_HALF)
    return judge


# --- the guard before every render of a song (BOTH_OFF_RULE) -----------------------------------------------------------------------

def never_both_off(make):
    """BOTH_OFF_RULE's one guard, around `silence_stops(make)`: a renderer asked for a setting with both cabs off answers silence and
    the plugin is not asked, so the judge gives it the worst value and nothing stops. -> make, with `turned_away` (the calls answered so,
    two a setting in fresh mode: they are no renders) and `both_off` (the settings, by sha256). It cannot tell a trial from a
    start, a final or a level check: those are `song_route`'s to check."""
    class Guarded:
        def __init__(self, r):
            self._r = r

        def __getattr__(self, name):
            return getattr(self._r, name)

        def render(self, di32, select, x):
            import numpy as np

            s = T.to_s(x)
            if not T.both_cabs_off(s):
                return self._r.render(di32, select, x)
            guarded.turned_away += 1
            guarded.both_off.add(T.settings_sha(s))
            return np.zeros(len(di32))

    def guarded():
        return Guarded(make())
    guarded.turned_away, guarded.both_off, guarded.stops_on_silence = 0, set(), True
    return guarded


def sounds_or_fault(settings, what):
    """BOTH_OFF_RULE: a start, a final or a level check with both cabs off is a fault of ours."""
    if T.both_cabs_off(settings):
        raise RuntimeError(f"{what} has both cabs off: the route never renders that")


# --- the search: Morgan's staging over step_dims and open_session ----------------------------------------------------------------

def not_dry(settings):
    """(Pure.) The keys that are not as DRY_OFF has them: what no search may render with."""
    return sorted(k for k, v in T.DRY_OFF.items() if settings.get(k) != v)


def range_ends(specs, settings, start):
    """`knob_ceiling.at_limit` over a search's dims, each once: the continuous controls moved to an end. S in, [key] out."""
    from learn import board_tame as BT
    from learn import knob_ceiling as K
    from learn import scratch_search as SS

    dims = [SS.dim_of(s) for s in BT.specs_by_name(specs).values()]
    return K.at_limit(dims, T.to_x(settings), T.to_x(start))


def first_evaluation(start, factory):
    """The X step 1 renders first: `coord_search` evaluates its start through the canonical form."""
    from learn import tk_render as R

    return T.to_x(T.to_s(R.make_canon(factory)(start)))


def start_reference(p, x32, judge, make, factory, start, lag, config, path=None, keep=None):
    """`board_rebuild_run.start_reference` without Morgan's plan: the first evaluation in its own fresh primed process, judged
    as the search judges. The start record is written once to path. p: {'pkey', 'channel', 'given_sha256'}.
    keep('start', y) when it renders. -> (J0, renders used: 0 when the record was there)."""
    from learn import audibility_measure as AM
    from learn import scratch_search as SS

    sha, lag, latency = SS.npy_sha(x32), int(lag), int(config["latency"])
    old = take_up(path, p, sha, lag=lag, latency=latency)
    if old is not None:
        return old["value"], 0
    first = first_evaluation(start, factory)
    if first != dict(start):
        raise SystemExit(f"{p['pkey']}: the start is not in its canonical form (choose_start gives it)")
    y = AM.fresh_render(make, x32, T.SELECT, first, first)
    v, pk, rsha = judge(y, first)
    if path is not None:
        save_once(path, {"schema": T.SCHEMAS["start"][0], "recipe_sha256": T.recipe_sha(), "part": p["pkey"], "given_sha256": p["given_sha256"],
                         "input_sha256": sha, "value": v, "peak_dbfs": pk, "render_sha256": rsha, "lag": lag,
                         "latency": latency, "renders": 2, "time": time.strftime("%Y-%m-%d %H:%M:%S")}, "start")
    if keep is not None:
        keep("start", y)
    return v, 2


def _base(p, config, start, budget, tol):
    """The fields a search record has whether it searched or refused."""
    return {"plan": PLAN_DOC, "recipe_sha256": T.recipe_sha(), "part": p["pkey"], "given_sha256": p["given_sha256"], "channel": p["channel"],
            "mode": config["mode"], "dropped": sorted(config["dropped"]), "latency": int(config["latency"]), "budget": budget,
            "start_settings": T.to_s(start), "tolerance": tol, "refused": None}


def _dry_stages(x0, canon, dims_of, bound, evaluate):
    """Step 2 (`board_search_run.stage`'s `dry_stages`; `board_tame._replay_step2`): stage A over step 2A's dims, stage B over
    step 2B's. canon: None on the raw path. evaluate(stage, x) -> {"value", "peak_dbfs"}, once a distinct setting; it raises
    to stop. -> {"xa", "xb", "keys": [in order], "seen", "xs", "n_a", "trace_a", "hist_b", "dims"}."""
    from learn import full_controls_c1b as C
    from learn import knob_ceiling as K
    from learn import scratch_search as SS

    seen, xs, stage_of, at = {}, {}, {}, ["A"]

    def f(x):
        k = K.key(x)
        if k not in seen:
            seen[k] = evaluate(at[0], x)
            xs[k], stage_of[k] = dict(x), at[0]
        return seen[k]["value"]

    cn = canon or (lambda x: x)

    def best_of(keys, fallback):
        i = SS.best_index([seen[k] for k in keys], bound)
        return cn(xs[keys[i]]) if i is not None else fallback
    dims_a = dims_of("2A", x0)
    _, _, trace_a = K.coord_search(dims_a, x0, f, T.BUDGETS["rooms"], C.SEED, cats="levels", canon=canon)
    n_a = len(seen)
    xa = best_of([k for k in seen if stage_of[k] == "A"], cn(x0))
    at[0] = "B"
    dims_b = dims_of("2B", xa)
    _, _, hist_b, _ = K.knob_search(dims_b, xa, f, T.BUDGETS["mics_eq"], C.SEED + 1, shares=C.STAGE_B_SHARES, canon=canon)
    xb = best_of([K.key(xa)] + [k for k in seen if stage_of[k] == "B"], xa)
    return {"xa": xa, "xb": xb, "keys": list(seen), "seen": seen, "xs": xs, "n_a": n_a, "trace_a": trace_a,
            "hist_b": hist_b, "dims": [SS.dim_spec(d) for d in dims_a + dims_b]}


def _memory(session):
    """The plugin process's memory in MB, None from a renderer that has none to read."""
    return getattr(session.r, "memory_mb", lambda: None)()


def _start_again(session, first, log):
    """START_AGAIN_RULE: the start once more in step 1's process, against its first scored render there, whole. No score is read."""
    import numpy as np

    y = session.render(first["x"])
    out = {"bit_exact": bool(np.array_equal(y, first["y"])), "renders": [first["renders"], session.renders],
           "memory_mb": [first["memory_mb"], _memory(session)]}
    log(f"the start once more in one process: {out}")
    return out


def stage(p, x32, judge, make, factory, start, start_ref, tol, config, log=print, budget=None, keep=None, again=False):
    """`board_search_run.stage` over `step_dims` and `open_session`: step 1 (its start check against start_ref, a miss
    refuses), step 2 in a new session from step 1's best (its first evaluation within tol of that best's value, twice, the
    second time without the canonical form), then the final, fresh, with Morgan's fallbacks (step 1's best, else the start).
    start: X, dry and canonical. keep('final', y): that render, also when it turns out unusable. again: START_AGAIN_RULE's render,
    read into `start_again`.
    -> the search record's fields, `renders` this call's own."""
    from learn import audibility_measure as AM
    from learn import board_search_run as BSR
    from learn import full_controls as F
    from learn import knob_ceiling as K
    from learn import scratch_search as SS
    from learn import tk_render as R

    budget, t0 = T.BUDGETS["step1"] if budget is None else int(budget), time.time()
    start, canon, dropped = dict(start), R.make_canon(factory), tuple(config["dropped"])
    base = _base(p, config, start, budget, tol)
    wet = not_dry(base["start_settings"])
    if wet:
        raise SystemExit(f"{p['pkey']}: the search starts dry: {wet}")

    def dims_of(step, x):
        return R.step_dims(step, x, factory, dropped)

    # --- step 1 ---
    dims1, evals = dims_of("1", start), []
    names = [d.name for d in dims1]
    session, first = R.open_session(make, x32, start, config["mode"]), {}

    def step1(x):
        y = session.render(x)
        if again and not first:
            first.update(x=dict(x), y=y, renders=session.renders, memory_mb=_memory(session))
        v, pk, sha = judge(y, x)
        if not evals:
            if not SS.start_check(v, start_ref, tol=tol):
                raise SS.StartRefused({"value": v, "ref_value": start_ref, "sha": sha})
            if SS.usable(v, pk, None):
                raise SS.StartRefused({"value": v, "why": SS.usable(v, pk, None)})
        evals.append({"value": v, "peak_dbfs": pk, "render_sha256": sha, "x": dict(x),
                      "t": {n: x.get(tuple(n.rsplit("/", 1))) for n in names}})
        return v
    try:
        K.coord_search(dims1, start, step1, budget, F.SEED, cats="levels", canon=canon)
        if again:
            base["start_again"] = _start_again(session, first, log)
    except SS.StartRefused as e:
        return {**base, **dict.fromkeys(REFUSED_FIELDS), "refused": {"start": e.args[0]}, "renders": session.renders,
                "seconds": time.time() - t0}
    finally:
        session.close()
    renders = session.renders
    bound, i1, marks = SS.step1_choice(evals, budget)
    best1 = evals[i1]
    s1 = {"evaluations": len(evals), "curve": [e["value"] for e in evals], "searched_keys": names,
          "trials": [{"t": e["t"], "value": e["value"], "peak_dbfs": e["peak_dbfs"]} for e in evals],
          "start": {"value": evals[0]["value"], "ref_value": start_ref, "peak_dbfs": evals[0]["peak_dbfs"],
                    "render_sha256": evals[0]["render_sha256"]},
          "bound": bound, "best_index": i1, "best_value": best1["value"],
          "checkpoints": {str(c): {"index": i, "value": evals[i]["value"], "settings": T.to_s(evals[i]["x"])}
                          for c, i in marks.items() if i is not None}}

    # --- step 2 ---
    kind, missed, two, trace = None, None, None, []
    for kind, form in (("canonical", canon), ("raw_after_miss", None)):
        trace, session = [], R.open_session(make, x32, best1["x"], config["mode"])

        def step2(which, x):
            v, pk, sha = judge(session.render(x), x)
            if not trace and not BSR.within(v, best1["value"], tol):
                raise F.StartMiss(v, sha)
            trace.append({"stage": which, "value": v, "peak_dbfs": pk})
            return {"value": v, "peak_dbfs": pk}
        try:
            two = _dry_stages(best1["x"], form, dims_of, bound, step2)
            break
        except F.StartMiss as m:
            missed = {**(missed or {}), kind: m.value}
        finally:
            renders += session.renders
            session.close()
    else:
        kind, trace = "refused", None

    # --- the final, fresh ---
    final = two["xb"] if two else best1["x"]
    y = AM.fresh_render(make, x32, T.SELECT, final, final)
    renders += 2
    if keep is not None:
        keep("final", y)
    vf, pkf, shaf = judge(y, final)
    why, fallback, answer = SS.usable(vf, pkf, bound), None, final
    specs = [SS.dim_spec(d) for d in dims1] + (two["dims"] if two else [])
    if why:
        first = trace[0] if two else None
        if first is not None and SS.usable(first["value"], first["peak_dbfs"], bound) is None:
            fallback, answer, specs = "step1", best1["x"], [SS.dim_spec(d) for d in dims1]
        else:
            fallback, answer, specs = "start", start, []
    answer = T.to_s(answer)
    log(f"{p['pkey']}: step 1 {len(evals)} + step 2 {len(trace or [])} ({kind}"
        f"{', fallback ' + fallback if fallback else ''}); {renders} renders, {time.time() - t0:.0f} s")
    return {**base, "step1": s1,
            "step2": {"start_kind": kind, "first_start_miss": missed, "trace": trace,
                      "best_value": two["seen"][K.key(two["xb"])]["value"] if two else None},
            "final_fresh": {"value": vf, "peak_dbfs": pkf, "render_sha256": shaf, "unusable": why}, "fallback": fallback,
            "answer": {"settings": answer}, "searched_dims": specs,
            "at_limit": range_ends(specs, answer, base["start_settings"]), "renders": renders, "seconds": time.time() - t0}


def search(p, x32, judge, make, factory, start, config, folder, lag, log=print, budget=None, keep=None, again=False):
    """One search in its own folder: the start reference, the stage, one rerun in new processes on a start miss (as
    `product_rebuild.do_search`, against the same start record). Each record is written once and taken up again only
    for the same given preset, input and configuration. keep: the two fresh renders, as they are made; a record taken up
    calls nothing. again: `stage`'s. -> the record in force; its `renders` hold the start's and a missed attempt's too."""
    from learn import scratch_search as SS

    folder, sha, lag, make = pathlib.Path(folder), SS.npy_sha(x32), int(lag), T.silence_stops(make, log)
    budget = T.BUDGETS["step1"] if budget is None else int(budget)
    same = {"lag": lag, "latency": int(config["latency"]), "mode": config["mode"], "dropped": sorted(config["dropped"]),
            "budget": budget}
    old = None
    for name in ("search", "rerun"):
        path = folder / T.RUN_FILES[name]
        rec = take_up(path, p, sha, **same)
        if rec is None:
            t0, start_path = time.time(), folder / T.RUN_FILES["start"]
            ref, _ = start_reference(p, x32, judge, make, factory, start, lag, config, start_path, keep)
            before = read_json(start_path)["renders"] if old is None else old["renders"]
            if SS.finite_pos(ref):
                rec = stage(p, x32, judge, make, factory, start, ref, T.SEARCH_TOL, config, log, budget, keep, again)
            else:
                rec = {**_base(p, config, start, budget, T.SEARCH_TOL), **dict.fromkeys(REFUSED_FIELDS),
                       "refused": {"start_score": ref}, "renders": 0}
            rec = save_once(path, {"schema": T.SCHEMAS["search"][0], **rec, "input_sha256": sha, "lag": lag,
                                   "path": own_path(path), "stage_renders": rec["renders"],
                                   "renders": before + rec["renders"],
                                   "seconds": time.time() - t0 + (old or {}).get("seconds", 0.0),
                                   "time": time.strftime("%Y-%m-%d %H:%M:%S")}, "search")
        if "start" not in (rec["refused"] or {}):
            return rec
        old = rec
    return old


# --- the replay (zero renders) -----------------------------------------------------------------------------------------------------

def replay(rec, factory, strict=True):
    """`board_tame.replay` over `step_dims`: the stored search run again on its stored values; every trial of step 1 and the
    answer must come out the same. Step 2 is replayed when it started canonically, as there. -> {"step1", "step2", "answer_matches":
    bool or None, "path": [S], "path_values": {key: [values]}}. Raises board_tame.ReplayMismatch; with strict=False a
    step-2 mismatch is kept in "step2_error"."""
    from learn import board_tame as BT
    from learn import full_controls as F
    from learn import knob_ceiling as K
    from learn import scratch_search as SS
    from learn import tk_render as R

    start, canon, s1 = T.to_x(rec["start_settings"]), R.make_canon(factory), rec["step1"]

    def dims_of(step, x):
        return R.step_dims(step, x, factory, tuple(rec["dropped"]))
    dims, trials = dims_of("1", start), s1["trials"]
    names, xs = [d.name for d in dims], []
    if names != s1["searched_keys"]:
        raise BT.ReplayMismatch("step 1's searched keys are not the space's")

    def step1(x):
        i = len(xs)
        if i >= len(trials):
            raise BT.ReplayMismatch("the replay asks for more evaluations than step 1 stored")
        if {n: x.get(tuple(n.rsplit("/", 1))) for n in names} != trials[i]["t"]:
            raise BT.ReplayMismatch(f"step 1's evaluation {i} is not the stored trial")
        xs.append(dict(x))
        return trials[i]["value"]
    gains, sweeps, walked = {}, [], _Dims(dims)

    def went():                                    # a sweep starts, unless this is the improved sweep's own pattern step
        best = min(t["value"] for t in trials[:len(xs)])
        if sweeps and not sweeps[-1]["over"] and best < sweeps[-1]["best"] - 1e-12:
            sweeps[-1]["over"] = True
        else:
            sweeps.append({"from": len(xs), "best": best, "over": False})
    walked.seen = went
    _, _, trace = K.coord_search(walked, start, step1, rec["budget"], F.SEED, cats="levels", canon=canon, gains=gains)
    if len(xs) != len(trials):
        raise BT.ReplayMismatch(f"step 1 replayed {len(xs)} of {len(trials)} evaluations")
    values, best = [t["value"] for t in trials], s1["best_index"]
    accepted = BT.accepted_states(len(xs), values, trace)
    path = [T.to_s(xs[i]) for _, i in accepted if i <= best]
    if not path or path[-1] != T.to_s(xs[best]):
        path.append(T.to_s(xs[best]))
    out = {"step1": {"x": xs, "values": values, "peaks": [t["peak_dbfs"] for t in trials], "accepted": accepted,
                     "best_index": best, "gains": gains, "dims": [SS.dim_spec(d) for d in dims],
                     "sweeps": [s["from"] for s in sweeps]},
           "step2": None, "answer_matches": None}
    s2 = rec["step2"] or {}
    if s2.get("start_kind") == "canonical" and s2.get("trace"):
        try:
            two = _replay_step2(xs[best], canon, dims_of, s1["bound"], s2["trace"])
            if rec["fallback"] is None:
                out["answer_matches"] = T.to_s(two["xb"]) == rec["answer"]["settings"]
                if not out["answer_matches"]:
                    raise BT.ReplayMismatch("the replayed answer is not the stored one")
        except BT.ReplayMismatch as e:
            if strict:
                raise
            out["step2_error"] = str(e)
        else:
            out["step2"] = two
            path += [T.to_s(x) for x in two["path"]]
    return {**out, "path": path, "path_values": BT.path_values(path)}


class _Dims(list):
    """`coord_search`'s dims, telling when it goes through them: at the start of every sweep, and once more before the pattern moves of
    one that improved."""
    seen = None

    def __iter__(self):
        if self.seen is not None:
            self.seen()
        return super().__iter__()


def _replay_step2(x0, canon, dims_of, bound, trace):
    """`_dry_stages` on the stored trace, with the states it accepted ("path", as `board_tame._replay_step2`'s)."""
    from learn import board_tame as BT

    used = []

    def stored(which, x):
        j = len(used)
        if j >= len(trace) or trace[j]["stage"] != which:
            raise BT.ReplayMismatch(f"step 2's evaluation {j} is not the stored trace's")
        used.append(j)
        return {"value": trace[j]["value"], "peak_dbfs": trace[j]["peak_dbfs"]}
    two = _dry_stages(x0, canon, dims_of, bound, stored)
    if len(used) != len(trace):
        raise BT.ReplayMismatch(f"step 2 replayed {len(used)} of {len(trace)} evaluations")
    values, kept, best = [t["value"] for t in trace], [], math.inf
    accepted = [i for _, i in BT.accepted_states(two["n_a"], values[:two["n_a"]], two["trace_a"])]
    for _, b in two["hist_b"]:                     # stage B's first entry is xa, found where stage A held it
        if b < best:
            if b not in values:
                raise BT.ReplayMismatch(f"no step-2 evaluation holds stage B's best {b}")
            kept.append(values.index(b))
            best = b
    return {**two, "path": [two["xs"][two["keys"][i]] for i in accepted + kept]}


def _best_line(lines, records, bound, field):
    """The trial with the lowest `field` ('a', 'b' or 'value') of its line that `usable` lets stand, or None."""
    from learn import scratch_search as SS

    return SS.best_index([{"value": x[field], "peak_dbfs": r["peak_dbfs"]} for x, r in zip(lines, records)], bound)


def _switch_tries(rec, rep):
    """{switch: {'tried', 'kept'}} over step 1 and step 2's stage A, the two that move switches: a trial with the switch other than in
    the state the search then stood at, and those of them it moved to."""
    from learn import board_tame as BT

    two, one = rep["step2"], rep["step1"]
    parts = [(one["x"], [i for _, i in one["accepted"]])]
    if two:
        n, values = two["n_a"], [two["seen"][k]["value"] for k in two["keys"]]
        parts.append(([two["xs"][k] for k in two["keys"][:n]], [i for _, i in BT.accepted_states(n, values[:n], two["trace_a"])]))
    out = {k: {"tried": 0, "kept": 0} for k in dict.fromkeys(f"{d['module']}/{d['key']}" for d in rec["searched_dims"]) if T.SPEC[k][0] == "switch"}
    for xs, accepted in parts:
        states, at = [T.to_s(x) for x in xs], 0
        for i, s in enumerate(states[1:], 1):
            for k, n in out.items():
                if s[k] != states[at][k]:
                    n["tried"] += 1
                    n["kept"] += i in accepted
            at = i if i in accepted else at
    return out


def song_beside(rec, halves, factory=None):
    """(Pure.) ROUTE_STEPS' beside line from a search record and halves.jsonl's lines, never deciding: the trial half A alone would have
    picked in either step (None when half A was left out or the lines are not the record's); the share of step 1's gain, in ln, by each of
    GAIN_TRIALS; the trial at which a sweep without one gain of SEARCH_TOL in ln would first have halved the step; how often each switch
    was tried and kept. The last two walk the search again (`replay`), so they need the factory record."""
    from learn import board_tame as BT

    s1, trace = rec["step1"], (rec["step2"] or {}).get("trace") or []
    out = {"half_a_pick": None, "gain_share": None, "least_gain_trial": None, "switches": None}
    lines, bound = trial_lines(rec, halves), s1["bound"]
    if lines and all(x["a"] is not None for part in lines for x in part):
        (one, two), trials = lines, s1["trials"]
        a = _best_line(one, trials, bound, "a"), _best_line(two, trace, bound, "a")
        both = _best_line(one, trials, bound, "value"), _best_line(two, trace, bound, "value")
        out["half_a_pick"] = {"step1": a[0], "step2": a[1], "same": a == both}
    curve = [min(s1["curve"][:i + 1]) for i in range(len(s1["curve"]))]
    whole = math.log(curve[0] / curve[-1])
    if whole > 0:
        out["gain_share"] = {str(c): math.log(curve[0] / curve[min(c, len(curve)) - 1]) / whole for c in T.GAIN_TRIALS}
    if factory is None:
        return out
    try:
        rep = replay(rec, factory, strict=False)
    except BT.ReplayMismatch:                      # the trim names it ('tame_replay')
        return out
    moves = [(n, s1["curve"][i]) for n, i in rep["step1"]["accepted"]]
    gains = [(n, math.log(was / now)) for (_, was), (n, now) in zip(moves, moves[1:])]
    starts = rep["step1"]["sweeps"]
    out["least_gain_trial"] = next((hi for lo, hi in zip(starts, starts[1:]) if not any(
        g >= T.SEARCH_TOL for n, g in gains if lo < n <= hi)), None)
    out["switches"] = _switch_tries(rec, rep)
    return out


# --- the trim-back and the output level -----------------------------------------------------------------------------------------------

class _Evaluator:
    """`board_tame_run.Evaluator` over `open_session`: evaluate(S) -> {"value", "peak_dbfs", "lufs", "sha"}, once a canonical
    setting. The session opens on the first setting the cache does not hold, primed with `prime`."""

    def __init__(self, make, x32, judge, canon, prime, mode, cache):
        self.args, self.judge, self.canon, self.cache, self.session = (make, x32, T.to_x(prime), mode), judge, canon, cache, None

    @property
    def renders(self):
        return 0 if self.session is None else self.session.renders

    def __call__(self, settings):
        from learn import board_tame_run as TR
        from learn import tk_render as R

        k = TR.setting_key(self.canon(settings))
        if k not in self.cache:
            if self.session is None:
                self.session = R.open_session(*self.args)
            x = T.to_x(settings)
            y = self.session.render(x)
            v, pk, sha = self.judge(y, x)
            self.cache[k] = {"value": v, "peak_dbfs": pk, "lufs": TR.trim_lufs(y), "sha": sha}
        return self.cache[k]

    def close(self):
        if self.session is not None:
            self.session.close()


def stock_lufs(make, settings, cls):
    """-> [LUFS] of a preset, as given with its effects, on the class's two live stock DIs, each in its own fresh primed
    process. A silent or failed render raises: no level can be set from it."""
    from learn import audibility_measure as AM
    from learn import board_tame_run as TR
    from learn import product_rebuild as PR

    x = T.to_x(settings)
    out = [TR.trim_lufs(AM.fresh_render(make, di, T.SELECT, x, x)) for di in TR.stock_dis(cls)[1]]
    why = PR.silent_refusal(out)
    if why:
        raise RuntimeError(why)
    return out


def set_level(make, settings, given_lufs, cls, own_lufs=None):
    """The output level, last: the output gain that brings the preset to the given preset's level on the stock DIs
    (`loudness_step.matched_gain`, through `product_rebuild.level_record`). own_lufs: the preset's own, when the trim has
    measured it. -> (S with that gain, {'from', 'to', 'wanted', 'shortfall', ...}, renders)."""
    from learn import loudness_step as L
    from learn import product_rebuild as PR

    lufs = stock_lufs(make, settings, cls) if own_lufs is None else own_lufs
    rec = PR.level_record(settings[T.OUTPUT], given_lufs, lufs)
    return L.with_output(settings, rec["to"]), rec, 2 * len(lufs) if own_lufs is None else 0


def trim(rec, given, cls, given_lufs, x32, judge, make, factory, config, log=print, keep=None):
    """brd-tame's steps on a search record (`product_rebuild.tame`, `board_tame_run.trim_rung`): the replay; the stored answer
    rendered back within the tolerance of its fresh final, two tries; then, with the given preset's gate, the trim-back
    under the level condition, the inert tidy, the result rendered fresh (unusable: the untrimmed answer stands) and its
    level on the stock DIs with the given preset's block on; a miss is trimmed once more with the measured excess.
    given: S with its effects; given_lufs: its `stock_lufs`; keep('final', y): the trimmed answer's fresh render, each pass's. -> {'settings': S (dry) or None, 'fallback': None or a FALLBACKS
    code, 'record', 'lufs': the result's, 'renders'}."""
    from learn import audibility_measure as AM
    from learn import board_tame as BT
    from learn import board_tame_run as TR
    from learn import loudness_step as L
    from learn import product_rebuild as PR
    from learn import scratch_search as SS

    answer, start, specs, block = rec["answer"]["settings"], rec["start_settings"], rec["searched_dims"], T.dry(given)[1]
    bound, stored, renders = rec["step1"]["bound"], rec["final_fresh"]["value"], 0
    body = {"eps": T.TRIM_EPS, "given_lufs": list(given_lufs), "reference": None, "kept": None, "passes": []}

    def canon(s):
        return T.canon(s, factory["neutral"])

    def done(settings=None, fallback=None, lufs=None):
        body["kept"] = "fallback" if fallback else body["kept"]
        return {"settings": settings, "fallback": fallback, "record": body, "lufs": lufs, "renders": renders}

    def evaluator(cache):
        return _Evaluator(make, x32, judge, canon, answer, config["mode"], cache)
    try:
        path_values = replay(rec, factory)["path_values"]
    except BT.ReplayMismatch as e:
        body["replay_error"] = str(e)
        return done(fallback="tame_replay")
    if rec["fallback"]:                            # the fresh final was unusable and is not the answer's: nothing to render back to
        body["reference"] = {"search_fallback": rec["fallback"]}
        return done(fallback="tame_reference")
    for attempt in range(1 + TR.REFERENCE_RERUNS):
        cache = {}
        ev = evaluator(cache)
        try:
            v = ev(answer)["value"]
        finally:
            renders += ev.renders
            ev.close()
        body["reference"] = {"value": v, "stored": stored, "ln": abs(BT.loss(v, stored)), "attempt": attempt}
        if body["reference"]["ln"] <= T.SEARCH_TOL:
            break
    else:
        return done(fallback="tame_reference")
    shipped = {**answer, **{k: given[k] for k in T.GATE}}
    wanted = float(given[T.OUTPUT])                # the given preset plays at the level asked for at its own gain
    level, theirs = TR.level_dict({"w": wanted}), {"short": BT.short_of(wanted, *L.RANGE)}
    for _ in range(2):                             # the second only after a miss on the stock DIs
        ev, unmet = evaluator(cache), None
        try:
            tb = BT.trim_back(shipped, start, specs, path_values, ev, T.TRIM_EPS, bound, level, canon)
        except BT.Fallback as e:
            tb, unmet = e.record, e.reason
        finally:
            renders += ev.renders
            ev.close()
        if unmet:                                  # no step back makes the level fit
            body["passes"].append({"trim": TR._public_trim(tb), "fallback": unmet, "level_extra": level["extra"]})
            return done(fallback="tame_level")
        result, tidied = BT.tidy_inert(tb["result"], start, specs, canon)
        x = T.to_x(result)
        y = AM.fresh_render(make, x32, T.SELECT, x, x)
        if keep is not None:
            keep("final", y)
        vf, pkf, shaf = judge(y, x)
        unusable, lf = SS.usable(vf, pkf, bound), BT.loss(vf, tb["v_ref"])
        result, body["kept"] = (shipped, "search_answer") if unusable else (result, "trim")
        lufs = stock_lufs(make, T.merge_block(result, block), cls)
        renders += 2 + 2 * len(lufs)
        own = PR.level_record(result[T.OUTPUT], given_lufs, lufs)
        ok, extra = TR.level_ok({"short": own["shortfall"]}, theirs)
        body["passes"].append({
            "trim": TR._public_trim(tb), "tidied": tidied, "kept": body["kept"],
            "final_fresh": {"value": vf, "peak_dbfs": pkf, "render_sha256": shaf, "unusable": unusable, "loss": lf,
                            "over_eps": bool(lf > T.TRIM_EPS + T.SEARCH_TOL)},
            "level": own, "level_ok": ok, "level_extra": level["extra"]})
        if ok:
            log(f"{rec['part']}: {len(tb['steps'])} step(s) back of {len(tb['moved'])} moved; {renders} renders")
            if body["passes"][-1]["final_fresh"]["over_eps"] and body["kept"] == "trim":        # reported, never a stop
                log(f"{rec['part']}: the trimmed preset scores {lf:.3f} worse than the search's answer; the trim-back "
                    f"allows {T.TRIM_EPS}")
            return done(result, lufs=lufs)
        level = {**level, "extra": level["extra"] + extra}
    return done(fallback="tame_level")


# --- one song -----------------------------------------------------------------------------------------------------------------------

def stored_run(tag, data=None):
    """A released song's stored Morgan run (read only). -> {"files": {name: path}, "cls", "carrier_sha256", "placement":
    the reading its carrier's place was checked with}."""
    from learn import board_dial_run as DR
    from learn import carrier_placement as CP

    sets = {t: s for s, t in DR.released_songs()}
    if tag not in sets:
        raise SystemExit(f"{tag} is not one of the released songs")
    files = DR.stored_files(sets[tag], tag, data)
    missing = sorted(set(COPIED + ("preset.json", "carrier.json")) - set(files))
    if missing:
        raise SystemExit(f"{tag}: the stored run has no {', '.join(missing)}")
    cj = read_json(files["carrier.json"])
    return {"files": files, "cls": read_json(files["preset.json"])["cls"], "carrier_sha256": cj["carrier_sha256"],
            "placement": CP.reading_of(cj)}


def prepare_song(tag, cls, data=None, folder=None):
    """The song's folder (zero renders, resumes): the stored window and rebuilt DI copied in, each equal to the stored
    one, then `product_rebuild.do_carrier` at LEVELLING[cls], its place read as the stored run read it (the songs sealed
    before 2026-12-30: the boards' ENVELOPE; a later Morgan run: the product's PHASE). At the song's stored class the
    carrier must be the stored run's (`board_dial_run.carrier_check`). -> the folder; a carrier that failed is named in
    its carrier.json."""
    from learn import board_dial_run as DR
    from learn import product_rebuild as PR

    folder = T.path_of("song", data, tag=tag) if folder is None else pathlib.Path(folder)
    run = stored_run(tag, data)
    folder.mkdir(parents=True, exist_ok=True)
    for name in COPIED:
        src, dst = run["files"][name], folder / name
        if not dst.exists():
            tmp = folder / f"{name}.{os.getpid()}.tmp"
            shutil.copyfile(src, tmp)
            tmp.replace(dst)
        if PR.file_sha(src) != PR.file_sha(dst):
            raise SystemExit(f"{dst} is not the stored run's")
    cj = PR.do_carrier(folder, levelling=T.LEVELLING[cls], placement=run["placement"])
    if not cj.get("fallback"):
        why = DR.carrier_check(cls, run["cls"], cj["carrier_sha256"], run["carrier_sha256"])["refusal"]
        if why:
            raise SystemExit(f"{tag}: {why}")
    return folder


def stock_ready(cls):
    """The class's stock DIs read once before anything of a song renders. A missing list or a recording that does not read (soundfile's
    errors are RuntimeErrors) stops here: it is not the plugin's fault."""
    from learn import board_tame_run as TR

    try:
        TR.stock_dis(cls)
    except Exception as e:                         # noqa: BLE001
        raise SystemExit(f"the {cls} stock DIs do not read: {type(e).__name__}: {e}") from e


def before_renders(make):
    """LAUNCH_RULE's machine checks, when the plugin itself is about to render (no `make` handed in): the disk guard, no
    separation beside, a render slot."""
    if make is None:
        from learn import product_parity as PP

        PP.disk_guard()
        PP.machine_check()


class _Kept:
    """The three fresh renders a Phase B song's folder keeps (SONG_KEPT): saved as they are made, checked by their record's hash, and
    made again, held to the stored score, when an interruption lost one."""

    def __init__(self, tag, folder, x32, judge, make):
        self.tag, self.folder, self.args, self.judge, self.shas, self.renders = tag, folder, (make, x32), judge, {}, 0

    def path(self, name):
        return self.folder / T.RUN_FILES["kept"].format(which=name)

    def hook(self, **names):
        """`search`'s or `trim`'s `keep`. names: {what it calls a render: its SONG_KEPT name}. Exact silence here is the guard's answer (the
        plugin's own stops the run before this)."""
        def keep(which, y):
            import numpy as np

            from learn import stem_pairs as SP

            if not np.any(y):
                raise RuntimeError(f"{self.tag}: the {names[which]} render has both cabs off: the route never renders that")
            SP.save_array(self.path(names[which]), np.asarray(y, np.float64))
        return keep

    def held(self, name, sha):
        """Is the kept file the render of that sha256? Then it is named."""
        if kept_sha(self.path(name)) != sha:
            return False
        self.shas[name] = sha
        return True

    def render(self, name, settings, stored=None):
        """One more fresh render of S, kept; stored: the score it must come back to."""
        from learn import audibility_measure as AM

        make, x32 = self.args
        x = T.to_x(settings)
        y = AM.fresh_render(make, x32, T.SELECT, x, x)
        self.renders += 2
        self.hook(again=name)("again", y)
        self.judge.part = "kept"
        value, _, self.shas[name] = self.judge(y, x)
        if stored is not None and not (value > 0 and abs(math.log(value / stored)) <= T.SEARCH_TOL):
            raise RuntimeError(f"{self.tag}: the {name} did not render back to its stored score")


def kept_sha(path):
    """A kept render's sha256 as the judge takes it (its judged section), or None when there is no such file."""
    import numpy as np

    from learn import audibility_measure as AM

    path = pathlib.Path(path)
    return AM.audio_sha(np.asarray(np.load(path), np.float64)[_section()]) if path.exists() else None


def song_route(tag, given, cls, data=None, make=None, factory=None, config=None, log=print, folder=None):
    """ROUTE_STEPS for one song. given: S, its own effects included; cls: the class brd-tk-now chose. A declared failure
    gives the given preset, unchanged, with its FALLBACKS code; anything else raises. -> the route record, written once in
    folder (None: songs/{tag}); one that is there is returned if it was made from this preset and class."""
    T.require_song(tag, folder, data)
    import numpy as np

    from learn import board as B
    from learn import board_ceil as BCE
    from learn import board_rebuild as RB
    from learn import product_rebuild as PR
    from learn import scratch_search as SS
    from learn import tk_render as R

    if cls not in T.CLASSES:
        raise SystemExit(f"{tag}: no class {cls!r}")
    folder = T.path_of("song", data, tag=tag) if folder is None else pathlib.Path(folder)
    in_b = T.song_phase(tag, folder, data, tag) == "B"    # A2's folders keep A2's form
    if (folder / FAULT_FILE).exists():
        raise SystemExit(f"{tag}: its route stopped in this folder ({FAULT_FILE}), and a folder that stopped never runs again")
    given, t0 = {k: str(v) for k, v in given.items()}, time.time()
    path, given_sha = folder / T.RUN_FILES["route"], T.settings_sha(given)
    p = {"pkey": tag, "channel": T.channel_of(given), "given_sha256": given_sha}
    old = take_up(path, p, None, older=folder == T.path_of("check_song", data, tag=tag), cls=cls)
    if old is not None:
        if "recipe_sha256" not in old:
            log(f"{tag}: this route was made before {T.KEY_RECIPE_3}, with {T.KEY_RECIPE_2}")
        return old
    factory = R.load_factory(data) if factory is None else factory
    config = T.search_config(data) if config is None else config
    stored_cls = stored_run(tag, data)["cls"]
    prepare_song(tag, cls, data, folder)
    cj, rb = read_json(folder / PR.FILES["carrier_json"]), read_json(folder / PR.FILES["rebuild"])
    body = {"schema": T.SCHEMAS["route"][0], "recipe_sha256": T.recipe_sha(), "tag": tag, "cls": cls, "stored_cls": stored_cls, "class_clash": cls != stored_cls,
            "levelling": T.LEVELLING[cls], "given_sha256": given_sha, "start_form": None, "block": T.dry(given)[1],
            "wah": T.wah_on(given), "trim": None, "at_limit": {"before": [], "after": []}, "level": None, "renders": 0,
            "hashes": {"stem": rb["stem_sha256"], "di": rb["di_sha256"], "carrier": cj["carrier_sha256"], "answer": None}}
    guard, kept, halves = None, None, folder / T.RUN_FILES["halves"]
    if in_b:
        body.update(untrimmed=None, halves=None, kept={}, both_off=0, beside=None)

    def write(settings, code=None):
        if guard is not None:                      # what the guard answered itself was no render
            body.update(renders=body["renders"] + kept.renders - guard.turned_away, both_off=len(guard.both_off), kept=kept.shas,
                        halves={**body["halves"], "sha256": PR.file_sha(halves) if halves.exists() else None})
        rec = {**body, "route": "fallback" if code else "search", "code": code, "reason": T.FALLBACKS[code] if code else None,
               "settings": settings, "seconds": time.time() - t0, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        log(f"{tag}: {rec['route']}{' (' + code + ')' if code else ''}; {rec['renders']} renders")
        return save_once(path, rec, "route")

    if cj.get("fallback"):
        return write(given, CARRIER_CODES.get(cj["fallback"], cj["fallback"]))
    x32 = np.load(folder / PR.FILES["carrier"]).astype(np.float32)
    if SS.npy_sha(x32) != cj["carrier_sha256"]:
        raise SystemExit(f"{tag}: the carrier is not the one carrier.json names")
    ref = PR.stem_of(folder)
    if in_b:
        judge = window_judge(x32, ref, RB.LAG, config["latency"], halves)
        body["halves"], blank = {"used": judge.used, "blank": judge.blank, "sha256": None}, not judge.used
    else:
        ref = BCE.blank_truth(ref)
        judge, blank = j0_judge(x32, ref, RB.LAG, B.SEARCH_HALF, config["latency"]), BCE.blank_refusal(ref)
    if blank:
        return write(given, "reference")
    code = T.start_refusal(given)
    if code:
        return write(given, code)
    body["start_form"], start, body["start_form_changes"] = R.choose_start(given, factory)
    if start is None:
        return write(given, "start_forms")

    stock_ready(cls)
    before_renders(make)
    make = T.silence_stops(R.new_renderer if make is None else make, log)
    keep_search = keep_trim = None
    if in_b:
        make = guard = never_both_off(make)
        kept = _Kept(tag, folder, x32, judge, make)
        keep_search, keep_trim = kept.hook(start="start", final="untrimmed"), kept.hook(final="trimmed")
        sounds_or_fault(T.to_s(start), f"{tag}: the start")
    first_song = in_b and tag == T.a2_song(T.released_tags(T.board_entry()))
    rec = search(p, x32, judge, make, factory, start, config, folder, RB.LAG, log, keep=keep_search, again=first_song)
    body.update(renders=rec["renders"], search={"path": rec["path"], "fallback": rec["fallback"]})
    code = PR.refusal_code(rec)
    if in_b:
        first = read_json(folder / T.RUN_FILES["start"])
        if not kept.held("start", first["render_sha256"]) and not code:
            kept.render("start", T.to_s(first_evaluation(start, factory)), first["value"])
    if code:
        return write(given, code)
    if in_b:
        answer, final = rec["answer"]["settings"], rec["final_fresh"]
        sounds_or_fault(answer, f"{tag}: the final")
        body.update(untrimmed=answer, beside=song_beside(rec, read_halves(halves), factory))
        if not rec["fallback"] and not kept.held("untrimmed", final["render_sha256"]):    # after a fallback the final is not the answer's
            kept.render("untrimmed", answer, final["value"])
        judge.part = "trim"
    body["hashes"]["answer"] = T.settings_sha(rec["answer"]["settings"])
    body["at_limit"]["before"] = rec["at_limit"]
    if not_dry(rec["answer"]["settings"]):
        return write(given, "time_effects")
    given_lufs = stock_lufs(make, given, cls)
    tm = trim(rec, given, cls, given_lufs, x32, judge, make, factory, config, log, keep=keep_trim)
    body["trim"] = tm["record"]
    body["renders"] += 2 * len(given_lufs) + tm["renders"]
    if tm["fallback"]:
        return write(given, tm["fallback"])
    if in_b:
        sounds_or_fault(tm["settings"], f"{tag}: the level check")
        if tm["record"]["kept"] != "trim" or not kept.held("trimmed", tm["record"]["passes"][-1]["final_fresh"]["render_sha256"]):
            kept.render("trimmed", tm["settings"])    # the trimmed render was unusable, so the search's answer stands: its own render
    body["at_limit"]["after"] = range_ends(rec["searched_dims"], tm["settings"], rec["start_settings"])
    settings, body["level"], used = set_level(make, T.merge_block(tm["settings"], body["block"]), given_lufs, cls, tm["lufs"])
    body["renders"] += used
    return write(settings)


def checked_route(tag, given, cls, data=None, make=None, factory=None, config=None, log=print, pass2=False):
    """A Phase B song's `song_route`, its stop recorded: in songs/{tag}, or its one more pass in songs-pass2/{tag}. A RuntimeError, or a
    SilentTrial (FIRST_SONG_RULE, STOPPED_RULE), is written once to that folder's fault.json, which then never runs again; any other
    refusal, a plugin that was not ready among them (NotReady), passes on and spends nothing. -> the route record, or None when it stopped."""
    folder = T.path_of("song_pass2" if pass2 else "song", data, tag=tag)
    if (folder / FAULT_FILE).exists():
        return None
    try:
        return song_route(tag, given, cls, data=data, make=make, factory=factory, config=config, log=log, folder=folder)
    except (RuntimeError, T.SilentTrial) as e:
        fault = save_once(folder / FAULT_FILE, _fault(tag, e))
        log(f"{tag}: stopped: {fault['why']}")
        return None


def _fault(tag, e):
    return {"schema": FAULT_SCHEMA, "tag": tag, "why": f"{type(e).__name__}: {e}"[:500], "time": time.strftime("%Y-%m-%d %H:%M:%S")}


def _count_halves(route, found, folder):
    """`pre`'s halves: the search's trials and how many hold a score of both halves. An infinite score is a score (a setting too quiet
    to read); a half left out, or a line that is not the trial's, is not."""
    from learn import product_rebuild as PR

    path = folder / T.RUN_FILES["halves"]
    trials = len((found.get("step1") or {}).get("trials") or ()) + len((found.get("step2") or {}).get("trace") or ())
    own = path.exists() and PR.file_sha(path) == (route["halves"] or {}).get("sha256")
    lines = trial_lines(found, read_halves(path)) if own else None
    both = sum(all(isinstance(x.get(h), float) and not math.isnan(x[h]) for h in ("a", "b")) for part in lines or () for x in part)
    return {"trials": trials, "both": both, "blank": (route["halves"] or {}).get("blank") or []}


def pre_doc(tag, check, data=None, pass2=False):
    """FIRST_SONG_RULE's `pre` record of a check song, read from its folder's files alone (zero renders, nothing written); its cell is
    `board_tk.tkp_code`'s. After a stop the renders and seconds are those of the search records written before it."""
    from learn import product_rebuild as PR
    from learn import scratch_search as SS

    folder = T.path_of("song_pass2" if pass2 else "song", data, tag=tag)
    fault, route = read_json(folder / FAULT_FILE), read_json(folder / T.RUN_FILES["route"])
    found = read_json(folder / T.RUN_FILES["rerun"]) or read_json(folder / T.RUN_FILES["search"]) or {}
    if fault is None and route is None:
        raise SystemExit(f"{tag}: its route has not come to an end in {folder.name}")
    sha = T.recipe_sha()
    off = [f"{what}: {why}" for what, rec in (("search", found), ("route", route)) if rec for why in (T.recipe_refusal(rec, sha),) if why]
    if off:
        raise SystemExit(f"{tag}: {'; '.join(off)}")
    out = {"schema": T.SCHEMAS["pre"][0], "tag": tag, "check": check, "pass": 2 if pass2 else 1}
    if fault is not None:
        return {**out, "route": None, "code": None, "fault": fault["why"], "route_sha256": PR.file_sha(folder / FAULT_FILE), "halves": None,
                "kept": [], "final_ln": None, "start_again": found.get("start_again"),
                "renders": int(found.get("renders") or 0), "seconds": float(found.get("seconds") or 0.0)}
    bad = T.record_problems("route", route) + ([] if route.get("tag") == tag else ["it is another song's"])
    if bad:
        raise SystemExit(f"{tag}: {'; '.join(bad)}")
    final, own = (found.get("final_fresh") or {}).get("value"), ((found.get("step2") or {}).get("best_value")
                                                                 or (found.get("step1") or {}).get("best_value"))
    names = [k for k in T.SONG_KEPT if route["kept"].get(k) and kept_sha(folder / T.RUN_FILES["kept"].format(which=k)) == route["kept"][k]]
    return {**out, "route": route["route"], "code": route["code"], "fault": None, "route_sha256": PR.file_sha(folder / T.RUN_FILES["route"]),
            "halves": _count_halves(route, found, folder), "kept": names,
            "final_ln": math.log(final / own) if SS.finite_pos(final) and SS.finite_pos(own) else None,
            "renders": int(route["renders"]), "seconds": float(route["seconds"]), "start_again": found.get("start_again")}


# --- Phase A2 ---------------------------------------------------------------------------------------------------------------------------

A2_NAMES = ("a2", "a2_rerun", "a2_reread")


def a2_codes(data=None):
    """{name: its TKS cell} of the A2 records that exist, read from them."""
    recs = {n: read_json(T.path_of(n, data)) for n in A2_NAMES}
    return {n: T.a2_code(r) for n, r in recs.items() if r is not None}


def _read_record(path, schema, **want):
    """A stored record and its file's sha256; SystemExit when it is missing, not the schema's, or another item's."""
    from learn import product_rebuild as PR

    rec = read_json(path)
    bad = ["it is missing"] if rec is None else T.record_problems(schema, rec) + [
        f"its {k} is {rec.get(k)!r}, not {v!r}" for k, v in want.items() if rec.get(k) != v]
    if bad:
        raise SystemExit(f"{path}: {'; '.join(bad)}")
    return rec, PR.file_sha(path)


def a2_doc(rows, tag, data=None):
    """An A2 record from the stored records alone: rows, the fits' ({'unit', 'cls', 'channel'}), in order; tag, the song's.
    A refused fit has no d and is named in `faults`; so is the song when its route raised or wrote neither a preset nor a
    named fallback. A fit has no trim, so its `after` is None. `renders` and `seconds` are those records' own."""
    from learn import product_rebuild as PR

    units, faults, ends, renders, seconds = [], [], {}, 0, 0.0
    for row in rows:
        rec, sha = _read_record(T.path_of("fit", data, **row), "fit", **row)
        d, found = (rec["held"] or {}).get("d"), rec["search"] or {}
        ok = bool(rec["usable"]) and isinstance(d, (int, float)) and math.isfinite(d)
        units.append({"unit": row["unit"], "cls": row["cls"], "d": d if ok else None, "record_sha256": sha})
        if not ok:
            faults.append(f"{row['unit']}: {rec['why'] or 'no finite d'}")
        ends[row["unit"]] = {"before": len(found.get("at_limit") or []), "after": None}
        renders, seconds = renders + int(rec["renders"]), seconds + float(found.get("seconds") or 0.0)
    song, fault, end, used, took = song_row(T.path_of("check_song", data, tag=tag), tag)
    if fault:
        faults.append(fault)
    if end:
        ends[tag] = end
    return {"schema": T.SCHEMAS["a2"][0], "units": units, "song": song, "faults": faults, "at_limit": ends,
            "mean": T.tks_mean(units), "mixed": None if faults else T.tks_mixed(units), "hold_b": hold_b(song),
            "renders": renders + used, "seconds": seconds + took}


def song_row(folder, tag):
    """A2's song as its folder's records have it. -> (the a2 record's `song`, its fault as text or None, its controls at a range
    end or None, renders, seconds)."""
    from learn import product_rebuild as PR

    song = {"tag": tag, "route": None, "code": None, "record_sha256": None, "wah": None}
    fault = read_json(folder / FAULT_FILE)
    if fault is not None:
        song["record_sha256"] = PR.file_sha(folder / FAULT_FILE)
        return song, f"the song: {fault['why']}", None, 0, 0.0
    rec, song["record_sha256"] = _read_record(folder / T.RUN_FILES["route"], "route", tag=tag)
    named, why = rec["route"] == "search" or (rec["route"] == "fallback" and rec["code"] in T.FALLBACKS), None
    if named and rec["settings"]:
        song.update(route=rec["route"], code=rec["code"], wah=rec["wah"])
    else:
        why = "the song: its route wrote neither a preset nor a named fallback"
    return (song, why, {k: len(rec["at_limit"][k]) for k in ("before", "after")}, int(rec["renders"]),
            float(rec.get("seconds") or 0.0))


def hold_b(song):
    """(Pure.) Why Phase B is not asked for yet although the cell may allow it, or None: A2's song came back with its given preset, and
    in Phase B every song might. song: the a2 record's. A faulted one is TKS-fault's."""
    if song["route"] in (None, "search"):
        return None
    return (f"orchestrator: do not ask for Phase B. The song's route did not finish: {song['route']} '{song['code']}' "
            f"({T.FALLBACKS[song['code']]}). Find the cause first")


def beside(rec):
    """(Pure.) -> [text]: what is printed with an A2 record's cell and never decides it."""
    return T.tks_notes(rec["units"]) + [rec[k] for k in ("mixed", "hold_b") if rec[k]]


def _changed(old, new):
    """(Pure.) What an earlier A2 record read that the new one, meant to keep it, reads otherwise. -> [unit or tag]."""
    by = {u["unit"]: u["record_sha256"] for u in new["units"]}
    out = [u["unit"] for u in old["units"] if u["d"] is not None and by.get(u["unit"]) != u["record_sha256"]]
    was, now = old["song"], new["song"]
    return out + ([was["tag"]] if was["route"] and was["record_sha256"] != now["record_sha256"] else [])


def _check_song(tag, data, make, factory, config, log, where="check_song"):
    """A2's song from its class's dry factory start, in the check's own folder (where: its FILES name). A RuntimeError (the plugin's, as in
    `tk_fit.fit_one`) is its fault, kept in `fault.json`; a refusal (SystemExit) or any other error is not one and passes on."""
    from learn import tk_render as R

    folder = T.path_of(where, data, tag=tag)
    if (folder / FAULT_FILE).exists():
        return
    cls = stored_run(tag, data)["cls"]
    given, _ = T.dry(R.factory_start(cls, "rhythm")[1])
    try:
        song_route(tag, given, cls, data=data, make=make, factory=factory, config=config, log=log, folder=folder)
    except RuntimeError as e:                      # TKS-fault, recorded by its name
        save_once(folder / FAULT_FILE, _fault(tag, e))


def a1_hold(data=None, seen=None):
    """`board_tk.hold_refusal` on A1's last record as stored."""
    from learn import product_rebuild as PR

    path = T.last_record("a1", data)
    if path is None:
        return "A1 has no record: whether it holds A2 is not known"
    return T.hold_refusal(read_json(path), PR.file_sha(path), seen)


def run_song_again(data, make, factory, config, log):
    """The song's route alone, once more after a hold whose cause and fix are on main (`board_tk.song_again_refusal`), in a
    folder of its own from the same start. A2's records are read, never changed. An interrupted run resumes. -> its record."""
    from learn import product_rebuild as PR

    done, last, entry = T.path_of("song_again", data), T.last_record("a2", data), T.board_entry()
    old = None if last is None else read_json(last)
    T._stop(T.song_again_refusal(old, entry, done.exists()))
    tag = old["song"]["tag"]
    if song_row(T.path_of("check_song", data, tag=tag), tag)[0] != old["song"]:
        raise SystemExit(f"{tag}: not the record {last.name} read")
    _check_song(tag, data, make, factory, config, log, "check_song_again")
    song, fault, end, used, took = song_row(T.path_of("check_song_again", data, tag=tag), tag)
    held = "the song's route faulted again" if fault else hold_b(song)
    doc = save_once(done, {"schema": AGAIN_SCHEMA, "a2": {"record": last.name, "sha256": PR.file_sha(last)}, "first": old["song"],
                           "song": song, "fault": fault, "hold_b": held, "at_limit": end, "renders": used, "seconds": took,
                           "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    log(f"A2's song, once more: {song['route'] or 'fault'}; {used} renders, {took:.0f} s")
    for line in (fault, held):
        if line:
            log(line)
    log(f"for the ledger's {T.KEY_SONG_AGAIN}: {json.dumps({'sha256': PR.file_sha(done), 'route': song['route'], 'hold_b': held})}")
    return doc


def check(data=None, make=None, rerun=False, reread=False, log=print, song_again=False):
    """Phase A2 -> the a2 record, written once (a2, a2-rerun or a2-reread, ATTEMPT_RULE), its cell read from the stored
    records only. The first read: the sealed draw's two units and `a2_song`. rerun: what faulted, moved aside and run
    again. reread: one more unit, the draw's next (`next_row`), by `reread_step`. song_again: after a hold,
    the song alone (`run_song_again`'s record is returned, A2's stands). An interrupted run resumes. Never start a separation beside it (the module's docstring)."""
    from learn import tk_fit
    from learn import tk_render as R
    T.require_phase("A2")
    if rerun + reread + song_again > 1:
        raise SystemExit("a rerun, a re-read or the song again: one at a time")
    name = "a2_rerun" if rerun else "a2_reread" if reread else "a2"
    if not song_again:
        T._stop(T.attempt_refusal(name, a2_codes(data)))
    config, factory = T.search_config(data), R.load_factory(data)
    seen = read_json(T.path_of("dropped_seen", data))
    T._stop(T.a2_refusal(config, seen))
    T._stop(a1_hold(data, seen))
    if song_again:
        return run_song_again(data, make, factory, config, log)
    draw, tag, done = T.sealed_draw(data), T.a2_song(T.released_tags(T.board_entry())), T.path_of(name, data)
    last = T.last_record("a2", data)
    old, rows = None if last is None else read_json(last), list(draw["a2"])

    def fit(row):
        before_renders(make)
        tk_fit.fit_one(row, data=data, make=make, factory=factory, config=config, log=log)

    def aside(row):
        for which in ("fit_run", "fit"):           # the run folder, then its record
            T.set_aside(T.path_of(which, data, **row), done)

    if name == "a2_rerun":
        bad = {u["unit"] for u in old["units"] if u["d"] is None}
        for row in rows:
            if row["unit"] in bad:
                aside(row)
        if old["song"]["route"] is None:
            T.set_aside(T.path_of("check_song", data, tag=tag), done)
    if name == "a2_reread":
        third = T.next_row(draw)
        path = T.path_of("fit", data, **third)
        while (step := T.reread_step(read_json(path), T.aside_path(path).exists())) != "write":
            (aside if step == "again" else fit)(third)
        rows.append(third)
    else:
        for row in rows:
            fit(row)
        _check_song(tag, data, make, factory, config, log)
    doc = a2_doc(rows, tag, data)
    off = [] if old is None else _changed(old, doc)
    if off:
        raise SystemExit(f"{', '.join(off)}: not the record {last.name} read")
    code = T.a2_code(doc)
    save_once(done, doc, "a2")
    log(f"A2 ({done.name}): {code}; {doc['renders']} renders, {doc['seconds']:.0f} s")
    for line in beside(doc):
        log(line)
    log(f"for the ledger's {T.KEY_CHECK}: {json.dumps({'tks': code, 'hold_b': doc['hold_b']})}")
    return doc


# --- the command line ---------------------------------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.tk_route", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    alone = ("Never start a separation while this runs: the separation jobs do not see this command and would not wait for it. "
             "Agree it with the ML session first.")
    c = sub.add_parser("check", help=f"A2, about 860 renders. {alone}", description=f"Phase A2, about 860 renders. {alone}")
    which = c.add_mutually_exclusive_group()
    which.add_argument("--rerun", action="store_true")
    which.add_argument("--reread", action="store_true")
    which.add_argument("--song-again", action="store_true", help="once, after hold_b and its fix recorded on main")
    s = sub.add_parser("song", help=f"Phase B, one song. {alone}", description=f"Phase B, one song. {alone}")
    s.add_argument("tag")
    s.add_argument("--pass2", action="store_true", help="a check song's one more pass, or a stopped song's, in songs-pass2/")
    for q in (c, s):
        q.add_argument("--data-dir", default=None)
    a = ap.parse_args(argv)

    def log(m):
        print(m, flush=True)
    if a.cmd == "check":
        check(a.data_dir, rerun=a.rerun, reread=a.reread, log=log, song_again=a.song_again)
        return
    T.require_song(a.tag, T.path_of("song_pass2" if a.pass2 else "song", a.data_dir, tag=a.tag), a.data_dir)    # before the entry is read
    from learn import board_tk_now as N

    entry = N.load_entry(a.data_dir)
    if a.tag not in entry:
        raise SystemExit(f"{a.tag}: {T.NOW} holds no preset for it")
    if checked_route(a.tag, entry[a.tag]["settings"], entry[a.tag]["cls"], data=a.data_dir, log=log, pass2=a.pass2) is None:
        raise SystemExit(f"{a.tag}: its route stopped; {FAULT_FILE} in its folder says why")


if __name__ == "__main__":
    main()
