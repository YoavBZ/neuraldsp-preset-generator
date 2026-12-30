"""brd-tame: the search route without free level and without cheap extremes (the brd-tame plan, 2026-12-13, with its
review's binding amendments B1-B8; ledger `board` `phase_board_tame`). The pure core, the declaration and the reduced
diagnosis (Phase 0, B3); Phase 1's read TMK (`TMK_TABLE`, `TMK_ACTIONS`, `tmk_read`, ledger `phase_board_tame_trim`).
The runners are `learn/board_tame_run.py` (Phase 2's renders), `learn/board_tame_built.py` (Phase 1's built-song
check) and `learn/board_tame_page.py` (the released presets' level match, letters, install and cards).

    $MAIN -m learn.board_tame table | power | declare                     # zero renders
    $MAIN -m learn.board_tame diag --data-dir ~/ndsp-presets             # zero renders: diag.json, once

**The entries.**
- **brd-tame**: the product's rebuild route (clean brd-rebuild, crunch brd-dyn), its stored search unchanged, then three
  steps: the trim-back, the level condition, the loudness step.
- **brd-tame-lock** (beside): a new search from brd-model's preset with the amp's level knob (`LOCK_KNOB`, by T-class)
  and the nine graphic EQ bands locked at brd-model's values, in step 1 (`LockSpace`) and in step 2 (B4: stage A's and
  stage B's dims less the locked keys, `locked_stage`); then the same three steps.
- The read **brdu-1**: the user's ear on the 5 released songs, Morgan X, level-matched, blind letters (`BRDU_TABLE`).

**The trim-back** (`trim_back`, pure apart from the injected evaluator). Loss is ln(value / v_ref) by the search's own
judge (J0, half A, the carrier against the stem), v_ref the shipped answer's value; a step is kept while the loss
stays within `EPS` (0.05: the audited ear-check resolution and the user's rule, 2026-11-19) of the search's best, its
render passes `scratch_search.usable` under the search's peak bound, and the level condition holds.
- Round 1: each moved key back at the start's value (full step), alone on the answer.
- The level repair, before the walk and only when the answer fails the level condition: full steps back in the order
  of level regained per unit of loss (`repair_order`), whatever the rung, until it fits; else the fallback "level".
- The walk: keys by their round-1 loss, smallest first (ties: the larger unit move, then the name). Each key tries the
  start's value, then the values that key held on the search's own path (B7: `path_values`, from the replayed stored
  trials, nearest the start first; no fixed fraction); the first accepted is kept. Passes repeat until one keeps
  nothing. Every candidate is nearer the start than the key's current value, so the walk ends.
- The product's own resets come first (the gate from brd-model by `GATE_FROM`, the inert time effects), so what is
  trimmed is what ships; those keys never move (`PRODUCT_FIXED`).

**The level condition** (`level_fit`). A preset must play at the reference loudness with the output control alone. On
the carrier: the drop G = L(start) - L(x) (LUFS, the judged 10 s) moves brd-model's wanted output gain w to w + G; the
shortfall past the output range (`loudness_step.RANGE`) may exceed brd-model's own by at most `LEVEL_TOL_DB` (1 dB: the
loudness step's measured match error, F84). After the walk the shipped loudness step (`loudness_step.matched_gain` on
the class's two live stock DIs, 4 renders) checks it for real; a miss goes back to the repair once with the measured
excess, then falls back with "level".

**Range ends** (N5, `range_end`): a continuous or log control within 1e-6 of either end in unit space; the filters'
"off" ends (the high-pass at its lowest, the low-pass at its highest: `OFF_ENDS`) are not counted. "Moved to an end"
(the start not at that end) is counted apart from "already at an end in the start".

**Pattern moves** (B6). `knob_ceiling.coord_search` follows an improving sweep with Hooke-Jeeves moves of 1x-3x the
sweep's whole move; they reach the range ends and carry much of the gain. `replay` re-runs each stored search with its
stored values (zero renders; the step-1 trials' settings must match exactly and the replayed answer must equal the
stored one); `move_split` splits the gain along the replayed path into single-key and multi-key moves.

Standard library at import; numpy and the search's modules are imported where used. Tests: tests/test_board_tame.py.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import statistics
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

# --- names (grepped unused in docs, learn, tests, scripts, the ledger and the handover folder, 2026-12-13) ------------------

TAME, TAME_LOCK, MODEL, PRODUCT = "brd-tame", "brd-tame-lock", "brd-model", "brd-prod"
READ = "brdu-1"
KEY = "phase_board_tame"                          # the declaration (with the diagnosis's sha256)
KEY_RELEASED = KEY + "_released"                  # Phase 2's records, the letters' key: sealed before any install
KEY_TRIM_RECORDS, KEY_TRIM_OUTCOME = KEY + "_trim_records", KEY + "_trim_outcome"   # Phase 1 (reserved, not run now)
KEY_READ, KEY_READ_OUT = "phase_board_read_" + READ, "phase_board_read_" + READ + "_outcome"
ROOT_DIR = "board-tame"
SCHEMA = {k: f"board-tame-{k}-1" for k in ("diag", "trim", "lock", "level", "preset", "match", "key", "cards")}
PAGE_DB = "survey4"                               # the page's db prefix (survey4/<song-id>), the orchestrator's U3

# --- the rule's numbers (each with its evidence; none tuned) --------------------------------------------------------------

EPS = 0.05                  # the released rung (B2: fixed at 0.05): the audited ear-check resolution (2026-11-19)
RUNGS = (0.025, 0.05, 0.10)  # Phase 1's rungs (reserved; TMK is declared with Phase 1)
LEVEL_TOL_DB = 1.0          # the loudness step's measured match error (F84: 21 of 29 within 1 dB)
UNIT_TOL = 1e-6             # unit-space equality and the range ends (knob_ceiling.at_limit's)
STEP_TOL = 1e-3             # a quarter or an eighth step in unit space, through fmt's 6 significant digits
QUARTER, EIGHTH = 0.25, 0.125
DB_TOL = 1e-3               # dB read through fmt's 6 significant digits (-16.2291 less -8.22911 is 7.99999)

# --- the released songs (the 5 the user already knows; product 0.7.133 runs of 2026-12-08) --------------------------------

RELEASED_DIR = "auditions/product-2026-12-08"
RELEASED = {"0aa35f8558e8": "Cut It Out", "259c124f27b8": "Long Road Out of Eden", "8442bb1833b0": "Still Got the Blues",
            "cd46415907dd": "Hotel California Felder 1", "d33017144a46": "Frail Grasp Big Picture"}

# --- the song sets (2026-12-13: brdu-1 not known at 5 cards is BRDU_TABLE's "more released songs") ---------------------
# `released` is the 5 songs above, as sealed in `phase_board_tame_released` (its paths and outputs unchanged).
# `released-2` is 6 more released songs (the user's downloads and two R1 songs, 2026-12-13): today's product runs
# (main 5c8789a6, 0.7.139) under RELEASED_2_DIR, brd-tame only (brd-tame-lock dropped from brdu-1), cards 6-11 on the
# same page and db, sealed in KEY_RELEASED_2. Titles and part names only; spans, files and settings stay out of git.

RELEASED_2_DIR = "auditions/product-2026-12-13"
RELEASED_2 = {"51ec2f53205c": "Back In Black", "164f3095d02f": "Sultans of Swing", "9ffda3cedbd3": "Wonderful Tonight",
              "cfc165f7b89d": "Gravity", "e387c6e0ae1e": "Autumn Leaves", "2f61d289fe40": "How Long"}
RELEASED_2_PARTS = {"51ec2f53205c": "solo", "164f3095d02f": "middle solo", "9ffda3cedbd3": "intro lead",
                    "cfc165f7b89d": "solo", "e387c6e0ae1e": "outro lead", "2f61d289fe40": "solo"}
RELEASED_2_NOTES = {"51ec2f53205c": ("re-run on the solo (crunch) so that the card can differ: the first run (the intro "
                                     "riff, tag 91a5b623c17e, kept) found no steady window ('none steady') and fell "
                                     "back to brd-model, so brd-tame could only equal it"),
                    "cfc165f7b89d": ("re-run on the solo (crunch) so that the card can differ: the first run (the intro, "
                                     "clean, tag bd72bde8fbfb, kept) found no steady window ('none steady') and fell "
                                     "back to brd-model, so brd-tame could only equal it"),
                    "164f3095d02f": "the file is an edit of the album cut; its middle solo is intact",
                    "2f61d289fe40": ("the solo, not R1's main part: the main part's span holds singing (the user's "
                                     "scope note) and its intro is too short for a 10-s window clear of the start")}
KEY_RELEASED_2 = KEY + "_released_2"
DEFAULT_SET = "released"
SONG_SETS = {
    "released": {"dir": RELEASED_DIR, "songs": RELEASED, "key": KEY_RELEASED, "first_card": 1, "lock": True,
                 "parts": {}, "notes": {}},
    "released-2": {"dir": RELEASED_2_DIR, "songs": RELEASED_2, "key": KEY_RELEASED_2,
                   "first_card": len(RELEASED) + 1, "lock": False, "parts": RELEASED_2_PARTS, "notes": RELEASED_2_NOTES},
}

# --- the lock (B4) --------------------------------------------------------------------------------------------------------

LOCK_KNOB = {"pr12": "pr12Amp/pr12Volume", "sw50r": "sw50rAmp/sw50rVolume", "ac20": "ac20Amp/ac20Power"}
LOCK_RULE = ("per amp, the amp-section knob (`<amp>Amp`, continuous) with the largest median level change (|peak dBFS|) "
             "over the stored step-1 trials that moved it alone by a quarter of its range from the accepted state "
             "(T-class); diag refuses if the rule picks another knob")
AMPS = ("pr12", "sw50r", "ac20")
LOCK_SPACE_NAME = "tame-lock"


def eq_bands(amp):
    return [f"{amp}EQ/{amp}EQBand{i}" for i in range(1, 10)]


def locked_keys(amp):
    """(Pure.) The keys brd-tame-lock holds at brd-model's values: the amp's level knob and its nine EQ bands. The
    high-pass and low-pass stay searched (their range ends are "off", not extreme)."""
    return (LOCK_KNOB[amp], *eq_bands(amp))


class LockSpace:
    """brd-tame-lock's step-1 space: C1a's (`full_controls.c1a_space(amp, start)`) less the locked keys;
    `board_search_run.step1` calls it as `space(amp, start)` and the record names it by `name`."""

    name = LOCK_SPACE_NAME

    def __call__(self, amp, start):
        from learn import full_controls as F

        lock = set(locked_keys(amp))
        dims = [d for d in F.c1a_space(amp, start) if d.name not in lock]
        missing = lock - {d.name for d in F.c1a_space(amp, start)}
        if missing:
            raise SystemExit(f"{sorted(missing)} are not in C1a's space on {amp}: the lock would hold nothing")
        return dims

    def __repr__(self):
        return f"LockSpace({self.name!r})"


class _Step2Locked:
    """`full_controls_c1b` with stage A's rooms dims and stage B's mics-and-EQ dims less the locked keys; every other
    name passes through to the module unchanged."""

    def __init__(self, C, lock):
        self._C, self._lock = C, frozenset(lock)

    def __getattr__(self, n):
        return getattr(self._C, n)

    def rooms_dims(self, *a, **k):
        return [d for d in self._C.rooms_dims(*a, **k) if d.name not in self._lock]

    def mics_eq_dims(self, *a, **k):
        return [d for d in self._C.mics_eq_dims(*a, **k) if d.name not in self._lock]


def locked_stage(*args, amp, **kw):
    """`board_search_run.stage` with brd-tame-lock's lock in both steps (B4): step 1 on `LockSpace`, step 2's dims less
    `locked_keys(amp)`. `board_search_run.py` stays byte for byte as frozen (brd-fx's freeze pins it): `stage` imports
    `full_controls_c1b` inside the call, so for the call's length the package attribute `learn.full_controls_c1b` is
    the filtering proxy above, restored after (one search process; nothing else imports it in between). The record
    gains `step2_lock`. -> stage's record."""
    import learn
    from learn import board_search_run as BSR
    from learn import full_controls_c1b as C

    lock = locked_keys(amp)
    if kw.get("space") is not None and getattr(kw["space"], "name", None) != LOCK_SPACE_NAME:
        raise ValueError("locked_stage runs on LockSpace only")
    kw["space"] = LockSpace()
    learn.full_controls_c1b = _Step2Locked(C, lock)
    try:
        rec = BSR.stage(*args, **kw)
    finally:
        learn.full_controls_c1b = C
    return {**rec, "step2_lock": sorted(lock)}


# --- the product's own resets (never trimmed) -------------------------------------------------------------------------------

GATE_KEYS = ("parameters/gateActive", "parameters/gateThreshold")       # model_preset.GATE_KEYS
OUTPUT = "parameters/outputGain"                                          # loudness_step.OUTPUT


def product_fixed(name):
    """(Pure.) A key the product sets itself after the search: the gate (`GATE_FROM`: brd-model's), the time effects
    (`product_rebuild.reset_inert_effects`), the output gain (the loudness step)."""
    m = str(name).split("/", 1)[0]
    return name in GATE_KEYS or name == OUTPUT or m in ("reverb", "delay", "tremolo") or name.startswith(
        "parameters/doubler")


# --- dims, values, range ends (pure) ----------------------------------------------------------------------------------------

OFF_ENDS = {"EQHpf": "lo", "EQLpf": "hi"}        # a filter at this end is off: not an extreme (N5)


def dim_of(spec):
    from learn.knob_ceiling import Dim

    return Dim(spec["module"], spec["key"], spec["kind"], spec.get("lo", 0.0), spec.get("hi", 1.0),
               values=tuple(spec.get("values") or ()))


def specs_by_name(specs):
    """(Pure.) The first spec of each name (step 1's and step 2's dims overlap on the EQ). -> {name: spec}."""
    out = {}
    for s in specs:
        out.setdefault(f"{s['module']}/{s['key']}", s)
    return out


def unit(spec, v):
    """(Pure.) A stored value in the dim's unit space (`knob_ceiling.Dim.to_unit`), clamped to [0, 1]."""
    lo, hi = float(spec.get("lo", 0.0)), float(spec.get("hi", 1.0))
    x = min(max(float(v), lo), hi)
    if spec["kind"] == "log":
        return math.log(x / lo) / math.log(hi / lo)
    return (x - lo) / (hi - lo)


def _truthy(v):
    return str(v).strip().lower() in ("true", "1", "1.0", "on")


def same_value(spec, a, b):
    """(Pure.) Two stored values of one dim are the same setting: within UNIT_TOL in unit space (continuous, log), the
    same truth (switches), the same string (categories)."""
    if a is None or b is None:
        return a is b
    if spec["kind"] in ("cont", "log"):
        return abs(unit(spec, a) - unit(spec, b)) <= UNIT_TOL
    if spec["kind"] == "switch":
        return _truthy(a) == _truthy(b)
    return str(a) == str(b)


def unit_move(spec, a, b):
    """(Pure.) How far a dim moved: |du| for continuous and log dims, 1 for a changed switch or category, else 0."""
    if spec["kind"] in ("cont", "log"):
        return abs(unit(spec, a) - unit(spec, b))
    return 0.0 if same_value(spec, a, b) else 1.0


def range_end(spec, v):
    """(Pure, N5.) "lo" or "hi" when a continuous or log control sits within UNIT_TOL of that end of its range, else
    None. A filter at its "off" end (`OFF_ENDS`: the high-pass at its lowest, the low-pass at its highest) is None."""
    if spec["kind"] not in ("cont", "log") or v is None:
        return None
    u = unit(spec, v)
    end = "lo" if u <= UNIT_TOL else "hi" if u >= 1 - UNIT_TOL else None
    for suffix, off in OFF_ENDS.items():
        if spec["key"].endswith(suffix) and end == off:
            return None
    return end


def end_counts(start, answer, specs):
    """(Pure, N5.) Over the searched dims: controls at a range end in the answer, split into moved to that end (the
    start not at it) and already there in the start; and whether any graphic EQ band sits at +-12 dB.
    start, answer: {"module/key": stored}; specs: `searched_dims`. -> dict."""
    at, moved, already, bands = [], [], [], []
    for name, s in specs_by_name(specs).items():
        e = range_end(s, answer.get(name))
        if e is None:
            continue
        at.append(name)
        (already if range_end(s, start.get(name)) == e else moved).append(name)
        if "EQBand" in s["key"]:
            bands.append(name)
    return {"at_end": len(at), "moved_to_end": len(moved), "already_at_end": len(already), "eq_band_at_end": bool(bands),
            "names": sorted(at)}


def moved_keys(start, shipped, specs, canon=None):
    """(Pure apart from `canon`.) The searched keys, each once, whose value differs between the shipped answer and the
    start, read through `canon` ({"module/key": v} -> same form; the product's canonical form, so an off pedal's knobs
    or an off room's level never count), the product's own keys left out (`product_fixed`). Sorted by name."""
    a = canon(start) if canon else start
    b = canon(shipped) if canon else shipped
    out = []
    for name, s in specs_by_name(specs).items():
        if product_fixed(name):
            continue
        if name not in start or name not in shipped:
            raise SystemExit(f"{name} is searched but missing from the start or the answer")
        if not same_value(s, a.get(name), b.get(name)):
            out.append(name)
    return sorted(out)


# --- the trim-back (pure apart from the injected evaluator) -------------------------------------------------------------------

def loss(v, v_ref):
    """(Pure.) ln(v / v_ref); a non-finite or non-positive value is +inf."""
    try:
        v = float(v)
    except (TypeError, ValueError):
        return math.inf
    if not (math.isfinite(v) and v > 0):
        return math.inf
    return math.log(v / v_ref)


def candidates(spec, start_v, cur_v, path_vals):
    """(Pure, B7.) The values a key tries in the walk, in order: the start's value, then the values the key held on the
    search's own path that are nearer the start than its current value (continuous and log: by unit distance, nearest
    the start first, the lower value first on a tie; categories: path order; switches: the start only). The current value and duplicates are left out.
    -> [stored values]."""
    if same_value(spec, cur_v, start_v):
        return []
    out = [start_v]
    if spec["kind"] == "switch":
        return out
    if spec["kind"] in ("cont", "log"):
        d_cur = abs(unit(spec, cur_v) - unit(spec, start_v))
        near = []
        for v in path_vals:
            d = abs(unit(spec, v) - unit(spec, start_v))
            if UNIT_TOL < d < d_cur - UNIT_TOL:
                near.append((d, unit(spec, v), v))
        near.sort(key=lambda t: (t[0], t[1]))
        vals = [v for _, _, v in near]
    else:                                        # categories: the path's values before the current one, earliest first
        seq = [str(v) for v in path_vals]
        upto = seq.index(str(cur_v)) if str(cur_v) in seq else len(seq)
        vals = [v for v in path_vals[:upto] if str(v) != str(start_v)]
    for v in vals:
        if not any(same_value(spec, v, w) for w in out):
            out.append(v)
    return out


def walk_order(round1, moves):
    """(Pure.) The walk's key order: round 1's full-step loss, smallest first; ties: the larger unit move, then the name.
    round1: {name: {"loss"}}; moves: {name: unit move}."""
    return sorted(round1, key=lambda k: (round1[k]["loss"], -moves.get(k, 0.0), k))


def accept(l, eps, unusable, fits=True):
    """(Pure.) A step back is kept when its loss is within eps of the search's best, its render is usable under the
    search's bound (`unusable` None) and the level condition holds."""
    return l <= eps and unusable is None and bool(fits)


def short_of(w, lo, hi):
    """(Pure.) How far a wanted output gain w lies outside [lo, hi] (dB; 0 inside, signed)."""
    return w - min(hi, max(lo, w))


def level_fit(drop_db, level):
    """(Pure.) The level condition on the carrier. drop_db: L(start) - L(x) in LUFS; level: {"w_model": brd-model's
    wanted output gain on the live stock DIs, "lo", "hi": the output's range, "tol": LEVEL_TOL_DB, "extra": dB the
    stock-DI check asked for beyond the carrier's (0 at first)}. -> (fits, excess dB over the allowance)."""
    w = level["w_model"] + drop_db + level.get("extra", 0.0)
    allow = abs(short_of(level["w_model"], level["lo"], level["hi"])) + level["tol"]
    excess = max(0.0, abs(short_of(w, level["lo"], level["hi"])) - allow)
    return excess <= 0.0, excess


def repair_order(round1, excess_now):
    """(Pure.) The level repair's order over round 1's keys: only keys whose full step back lowers the excess; those
    whose loss is not positive first (by the excess they remove), then by excess removed per unit of loss; the name last.
    round1: {name: {"loss", "excess"}}; excess_now: the answer's excess. -> [names]."""
    gain = {k: excess_now - r["excess"] for k, r in round1.items()}
    keys = [k for k in round1 if gain[k] > 0 and math.isfinite(round1[k]["loss"])]

    def rank(k):
        l = round1[k]["loss"]
        return (0, -gain[k], k) if l <= 0 else (1, -gain[k] / l, k)
    return sorted(keys, key=rank)


class Fallback(Exception):
    """The trim-back gives brd-model's preset: `reason` ("level")."""

    def __init__(self, reason, record):
        super().__init__(reason)
        self.reason, self.record = reason, record


def trim_back(shipped, start, specs, path_vals, evaluate, eps, bound, level=None, canon=None):
    """The trim-back (steps 2 to 6 of the plan's "The trim-back, exactly", with B7's path values). Pure apart from
    `evaluate(settings) -> {"value", "peak_dbfs", "lufs"}` (the caller caches and renders).
    shipped: the answer as the product ships it ({"module/key": stored}); start: the search's start, in the same form;
    specs: the searched dims; path_vals: {name: [stored values on the search's path]}; eps: the rung; bound: the
    search's peak bound; level: `level_fit`'s dict or None (no level condition); canon: the canonical form for
    `moved_keys`. -> the record {"result", "v_ref", "moved", "round1", "steps", "passes", "level": {...}}. Raises
    Fallback("level") when no step back makes the level fit."""
    from learn import scratch_search as SS

    by = specs_by_name(specs)
    moved = moved_keys(start, shipped, specs, canon)
    e_ref = evaluate(shipped)
    v_ref = float(e_ref["value"])
    if not (math.isfinite(v_ref) and v_ref > 0):
        raise SystemExit("the shipped answer's value is not finite")
    full = dict(shipped)
    for k in moved:
        full[k] = start[k]
    l_start = evaluate(full)["lufs"]

    def fits(e):
        if level is None:
            return True, 0.0
        return level_fit(l_start - e["lufs"], level)

    round1, moves = {}, {}
    for k in moved:
        y = dict(shipped)
        y[k] = start[k]
        e = evaluate(y)
        round1[k] = {"loss": loss(e["value"], v_ref), "lufs": e["lufs"], "peak_dbfs": e["peak_dbfs"],
                     "excess": fits(e)[1], "unusable": SS.usable(e["value"], e["peak_dbfs"], bound)}
        moves[k] = unit_move(by[k], start[k], shipped[k])
    cur, steps = dict(shipped), []
    ok, excess = fits(e_ref)
    lvl = {"start_lufs": l_start, "answer_lufs": e_ref["lufs"], "answer_excess": excess, "repaired": not ok}
    if not ok:
        for k in repair_order(round1, excess):
            cur[k] = start[k]
            e = evaluate(cur)
            ok, excess = fits(e)
            steps.append({"kind": "repair", "key": k, "to": start[k], "loss": loss(e["value"], v_ref),
                          "lufs": e["lufs"], "excess": excess})
            if ok:
                break
        if not ok:
            raise Fallback("level", {"v_ref": v_ref, "moved": moved, "round1": round1, "steps": steps,
                                     "level": {**lvl, "final_excess": excess}})
    order = walk_order(round1, moves)
    passes, kept = 0, True
    while kept:
        kept, passes = False, passes + 1
        for k in order:
            for v in candidates(by[k], start[k], cur[k], path_vals.get(k) or []):
                y = dict(cur)
                y[k] = v
                e = evaluate(y)
                l = loss(e["value"], v_ref)
                f, ex = fits(e)
                if accept(l, eps, SS.usable(e["value"], e["peak_dbfs"], bound), f):
                    cur = y
                    steps.append({"kind": "full" if same_value(by[k], v, start[k]) else "path", "key": k, "to": v,
                                  "loss": l, "lufs": e["lufs"], "excess": ex, "pass": passes})
                    kept = True
                    break
    e = evaluate(cur)
    return {"result": cur, "v_ref": v_ref, "moved": moved, "round1": round1, "order": order, "steps": steps,
            "passes": passes, "left": [k for k in moved if not same_value(by[k], cur[k], start[k])],
            "loss": loss(e["value"], v_ref), "level": {**lvl, "final_lufs": e["lufs"], "final_excess": fits(e)[1]}}


def tidy_inert(result, start, specs, canon):
    """(Pure apart from `canon`.) Every searched key that cannot sound in the result (an off pedal's knobs, an off room's
    level) takes the start's stored value, so the preset reads as the start wherever it sounds the same. Two tests: the
    key's canonical value equals the start's, and the result's whole canonical form stays as it is with the start's value
    in. The first alone is not enough: a silent key's canonical value is one that a sounding key can hold too (an off
    room reads -6, and a room can play at -6), so equal values can mean that the key is silent in the start only. The
    evaluator keeps its scores by the canonical form, so the settings returned are the ones that were scored. One key at
    a time, on the result so far. The product's own keys are left. -> (settings, [names])."""
    a, b = canon(result), canon(start)
    out, changed = dict(result), []
    for name, s in specs_by_name(specs).items():
        if product_fixed(name) or name not in start:
            continue
        if same_value(s, a.get(name), b.get(name)) and not same_value(s, result.get(name), start.get(name)):
            back = {**out, name: start[name]}
            if canon(back) == a:                                       # a: canon(out) too, at every step
                out = back
                changed.append(name)
    return out, sorted(changed)


# --- the replay of a stored search (zero renders) ------------------------------------------------------------------------------

class ReplayMismatch(Exception):
    """A stored search does not replay: its trials or its answer differ from the replay's."""


def accepted_states(n_evals, values, trace):
    """(Pure.) The accepted states of one `coord_search` run from its trace [(evaluations so far, best)]: each new best
    is the evaluation (among the first n) holding that value. -> [(effective from evaluation index n, state index)]."""
    out, best = [], math.inf
    for n, b in trace:
        if b is None or not b < best:
            continue
        idx = next((i for i in range(min(n, n_evals)) if values[i] == b), None)
        if idx is None:
            raise ReplayMismatch(f"no evaluation holds the trace's best {b}")
        out.append((n, idx))
        best = b
    return out


def replay(rec, lists, space=None, step2_lock=(), strict=True):
    """Re-run a stored search with its stored values (zero renders): step 1's `coord_search` over its space (the record's
    searched keys must equal it, and every trial's settings must equal the stored ones), then step 2's stages A and B
    (`board_search_run.stage`'s calls, their values from the stored trace in order) when step 2 started canonically.
    -> {"step1": {"x", "values", "peaks", "accepted", "best_index", "gains", "dims"}, "step2": {...} or None,
    "answer_matches": bool or None (None: step 2 not replayable here), "path": [settings {"module/key": v}],
    "path_values": {name: [values]}}. Raises ReplayMismatch; with strict=False a step-2 mismatch is kept in
    "step2_error" and the step-1 parts stand."""
    from learn import full_controls as F
    from learn import full_controls_c1b as C
    from learn import knob_ceiling as K
    from learn import local_objective as LO
    from learn import scratch_search as SS

    amp = rec["amp"]
    start = LO.tdict(rec["start_settings"])
    s1 = rec["step1"]
    dims = (space or F.c1a_space)(amp, start)
    names = [d.name for d in dims]
    if names != s1["searched_keys"]:
        raise ReplayMismatch("step 1's searched keys are not the space's")
    trials = s1["trials"]
    xs, vals, peaks = [], [], []

    def f1(x):
        i = len(xs)
        if i >= len(trials):
            raise ReplayMismatch("the replay asks for more evaluations than step 1 stored")
        t = {nm: x.get(tuple(nm.rsplit("/", 1))) for nm in names}
        if t != trials[i]["t"]:
            raise ReplayMismatch(f"step 1's evaluation {i} is not the stored trial")
        xs.append(dict(x))
        vals.append(trials[i]["value"])
        peaks.append(trials[i]["peak_dbfs"])
        return trials[i]["value"]
    gains = {}
    _, _, trace1 = K.coord_search(dims, start, f1, rec["budget"], F.SEED, cats="levels", canon=F.make_canon(amp),
                                  gains=gains)
    if len(xs) != len(trials):
        raise ReplayMismatch(f"step 1 replayed {len(xs)} of {len(trials)} evaluations")
    acc1 = accepted_states(len(xs), vals, trace1)
    i1 = s1["best_index"]
    out = {"step1": {"x": xs, "values": vals, "peaks": peaks, "accepted": acc1, "best_index": i1, "gains": gains,
                     "dims": [SS.dim_spec(d) for d in dims]}, "step2": None, "answer_matches": None}
    path = [LO.sdict(xs[i]) for _, i in acc1 if i <= i1]
    if not path or path[-1] != LO.sdict(xs[i1]):
        path.append(LO.sdict(xs[i1]))
    s2 = rec.get("step2") or {}
    if s2.get("start_kind") == "canonical" and s2.get("trace"):
        try:
            st = _replay_step2(rec, xs[i1], lists, step2_lock, C, K, LO, SS)
            final = LO.sdict(C.plugin(st["xb"], amp))
            if rec.get("fallback") is None:
                out["answer_matches"] = LO.sdict(LO.tdict(final)) == rec["answer"]["settings"]
                if not out["answer_matches"]:
                    raise ReplayMismatch("the replayed answer is not the stored one")
        except ReplayMismatch as e:
            if strict:
                raise
            out["step2_error"] = str(e)
        else:
            out["step2"] = st
            path += [LO.sdict(x) for x in st["path"]]
    out["path"] = path
    out["path_values"] = path_values(path)
    return out


def _replay_step2(rec, bx, lists, step2_lock, C, K, LO, SS):
    """Step 2's stages A and B replayed from the stored trace (`board_search_run.stage`'s `dry_stages`, canonical)."""
    amp = rec["amp"]
    bound = rec["step1"]["bound"]
    trace = rec["step2"]["trace"]
    lock = set(step2_lock or ())
    label1 = LO.sdict(bx)
    x0 = C.c1b_start(label1, amp)
    canon = C.make_canon(amp)
    seen, xs, stage_of, order, stage_ = {}, {}, {}, [], ["A"]

    def f(x):
        k = K.key(x)
        if k in seen:
            return seen[k]["value"]
        j = len(order)
        if j >= len(trace) or trace[j]["stage"] != stage_[0]:
            raise ReplayMismatch(f"step 2's evaluation {j} is not the stored trace's")
        seen[k], xs[k], stage_of[k] = {"value": trace[j]["value"], "peak_dbfs": trace[j]["peak_dbfs"]}, dict(x), stage_[0]
        order.append(k)
        return trace[j]["value"]

    def best_of(ks, fallback):
        i = SS.best_index([seen[q] for q in ks], bound)
        return canon(xs[ks[i]]) if i is not None else fallback
    dims_a = [d for d in C.rooms_dims(x0) if d.name not in lock]
    _, _, trace_a = K.coord_search(dims_a, x0, f, C.BUDGET_ROOMS, C.SEED, cats="levels", canon=canon)
    n_a = len(order)
    xa = best_of([q for q in order if stage_of[q] == "A"], canon(x0))
    stage_[0] = "B"
    dims_b = [d for d in C.mics_eq_dims(xa, amp, lists) if d.name not in lock]
    _, _, hist_b, _ = K.knob_search(dims_b, xa, f, C.BUDGET_MICS_EQ, C.SEED + 1, shares=C.STAGE_B_SHARES, canon=canon)
    xb = best_of([K.key(xa)] + [q for q in order if stage_of[q] == "B"], xa)
    if len(order) != len(trace):
        raise ReplayMismatch(f"step 2 replayed {len(order)} of {len(trace)} evaluations")
    vals = [seen[k]["value"] for k in order]
    acc_a = accepted_states(n_a, vals[:n_a], trace_a)
    rec_b = []                                           # stage B: knob_search's running best (its own trace; its
    best = math.inf                                      # first entry is xa, found in stage A when stage A held it)
    for _, b in hist_b:
        if b < best:
            idx = next((i for i in range(len(vals)) if vals[i] == b), None)
            if idx is None:
                raise ReplayMismatch(f"no step-2 evaluation holds stage B's best {b}")
            rec_b.append(idx)
            best = b
    path = [xs[order[i]] for _, i in acc_a] + [xs[order[i]] for i in rec_b]
    return {"xa": xa, "xb": xb, "values": vals, "n_a": n_a, "accepted_a": acc_a, "records_b": rec_b, "path": path,
            "order_x": [xs[k] for k in order], "dims": [SS.dim_spec(d) for d in dims_a + dims_b]}


def path_values(path):
    """(Pure.) {name: the distinct values the key held along the path, in path order}."""
    out = {}
    for st in path:
        for k, v in st.items():
            vs = out.setdefault(k, [])
            if not vs or vs[-1] != v:
                if v not in vs:
                    vs.append(v)
    return out


def changed_names(a, b, specs):
    """(Pure.) The searched names whose values differ between two settings ({"module/key": v})."""
    return [n for n, s in specs_by_name(specs).items() if not same_value(s, a.get(n), b.get(n))]


def move_kind(a, b, specs):
    """(Pure.) One move between two states ({(module, key): v}) over the searched dims `specs` ({name: spec}):
    "single" when it changes a switch (a coordinate move: a switch's knobs may follow it through the canonical form) or
    exactly one other dim, "multi" when it changes two or more continuous, log or categorical dims (a pattern move, or
    stage B's mic change with its re-tune), None when nothing searched changed."""
    changed = [n for n in specs if a.get(tuple(n.rsplit("/", 1))) != b.get(tuple(n.rsplit("/", 1)))]
    if not changed:
        return None
    if any(specs[n]["kind"] == "switch" for n in changed) or len(changed) == 1:
        return "single"
    return "multi"


def move_split(rp, rec):
    """(B6.) The search's gain split by move along the replayed path. Step 1 exactly: `coord_search`'s per-dim gains
    count its coordinate moves only, so step 1's pattern-move share is 1 less their sum over its total. Along the whole
    replayed path (step 1's accepted states, stage A's, stage B's running best), each move's ln gain is "single" or
    "multi" (`move_kind`); the restart between the stages and the final's fresh render are the rest. -> dict (ln)."""
    s1 = rp["step1"]
    vals = s1["values"]
    acc = [i for _, i in s1["accepted"] if i <= s1["best_index"]]
    v0, v1 = vals[0], vals[acc[-1]]
    coord = sum(s1["gains"].values())
    out = {"step1_total": math.log(v0 / v1),
           "step1_pattern_share": (1 - coord / (v0 - v1)) if v0 > v1 else None}
    sp1 = {f"{s['module']}/{s['key']}": s for s in s1["dims"]}
    moves = [(move_kind(s1["x"][i], s1["x"][j], sp1), math.log(vals[i] / vals[j])) for i, j in zip(acc, acc[1:])]
    st = rp["step2"]
    if st is not None:
        sp2 = {f"{s['module']}/{s['key']}": s for s in st["dims"]}
        idx = [i for _, i in st["accepted_a"]] + st["records_b"]
        moves += [(move_kind(st["order_x"][i], st["order_x"][j], sp2), math.log(st["values"][i] / st["values"][j]))
                  for i, j in zip(idx, idx[1:])]
    fin = (rec.get("final_fresh") or {}).get("value")
    total = math.log(v0 / fin) if fin else None
    multi = sum(g for k, g in moves if k == "multi")
    single = sum(g for k, g in moves if k == "single")
    out.update({"total": total, "multi_key": multi, "single_key": single,
                "rest": (total - multi - single) if total is not None else None,
                "multi_share": (multi / total) if total else None, "moves": len(moves),
                "multi_moves": sum(1 for k, _ in moves if k == "multi"), "step2_replayed": st is not None})
    return out


def step_reach(rp):
    """(Pure on a replay.) Step 1's smallest step: the unit move of every evaluation that differs from its accepted
    state in exactly one continuous or log dim, neither end at a range end (a clamped move is shorter than the step).
    -> {"smallest": du or None, "under_quarter": bool, "eighth": bool}."""
    s1 = rp["step1"]
    specs = {f"{s['module']}/{s['key']}": s for s in s1["dims"]}
    acc = s1["accepted"]
    smallest = None
    for i, x in enumerate(s1["x"]):
        inc = None
        for n, j in acc:
            if n <= i:
                inc = j
        if inc is None or inc == i:
            continue
        y = s1["x"][inc]
        diff = [k for k in specs if x.get(tuple(k.rsplit("/", 1))) != y.get(tuple(k.rsplit("/", 1)))]
        if len(diff) != 1 or specs[diff[0]]["kind"] not in ("cont", "log"):
            continue
        s, kt = specs[diff[0]], tuple(diff[0].rsplit("/", 1))
        if x.get(kt) is None or y.get(kt) is None or range_end_any(s, x[kt]) or range_end_any(s, y[kt]):
            continue
        du = abs(unit(s, x[kt]) - unit(s, y[kt]))
        smallest = du if smallest is None else min(smallest, du)
    return {"smallest": smallest, "under_quarter": smallest is not None and smallest < QUARTER - STEP_TOL,
            "eighth": smallest is not None and abs(smallest - EIGHTH) <= STEP_TOL}


def range_end_any(spec, v):
    """(Pure.) Within UNIT_TOL of either end, the filters' off ends included (a clamp, for `step_reach`)."""
    u = unit(spec, v)
    return u <= UNIT_TOL or u >= 1 - UNIT_TOL


def quarter_trials(rp, amp):
    """(Pure on a replay.) T-class's rows: every step-1 evaluation that moved one `<amp>Amp` continuous knob alone by
    a quarter of its range from its accepted state, neither end at a range end. -> [(knob, |peak change| dB,
    |ln value change|)]."""
    s1 = rp["step1"]
    specs = {f"{s['module']}/{s['key']}": s for s in s1["dims"]}
    acc = s1["accepted"]
    out = []
    for i, x in enumerate(s1["x"]):
        inc = None
        for n, j in acc:
            if n <= i:
                inc = j
        if inc is None or inc == i:
            continue
        y = s1["x"][inc]
        diff = [k for k in specs if x.get(tuple(k.rsplit("/", 1))) != y.get(tuple(k.rsplit("/", 1)))]
        if len(diff) != 1 or not diff[0].startswith(f"{amp}Amp/") or specs[diff[0]]["kind"] != "cont":
            continue
        s, kt = specs[diff[0]], tuple(diff[0].rsplit("/", 1))
        if x.get(kt) is None or y.get(kt) is None or range_end_any(s, x[kt]) or range_end_any(s, y[kt]):
            continue
        if abs(abs(unit(s, x[kt]) - unit(s, y[kt])) - QUARTER) > STEP_TOL:
            continue
        pa, pb = s1["peaks"][i], s1["peaks"][inc]
        va, vb = s1["values"][i], s1["values"][inc]
        if None in (pa, pb) or not (va > 0 and vb > 0):
            continue
        out.append((diff[0], abs(pa - pb), abs(math.log(va / vb))))
    return out


def control_class(rows_by_amp):
    """(Pure.) T-class: per amp and knob the median level and score change of its quarter-step trials, and the lock
    knob by `LOCK_RULE` (the largest median level change). rows_by_amp: {amp: [(knob, level, score)]}."""
    out = {}
    for amp, rows in sorted(rows_by_amp.items()):
        by = {}
        for k, lv, sc in rows:
            by.setdefault(k, []).append((lv, sc))
        tab = {k: {"trials": len(v), "level_db_median": statistics.median(a for a, _ in v),
                   "score_ln_median": statistics.median(b for _, b in v)} for k, v in sorted(by.items())}
        pick = max(tab, key=lambda k: (tab[k]["level_db_median"], k)) if tab else None
        out[amp] = {"knobs": tab, "lock_knob": pick}
    return out


# --- brdu-1's coded outcome (B5) ------------------------------------------------------------------------------------------------

HEARD_ABOVE, HEARD_BELOW, NOT_KNOWN = "heard above", "heard below", "not known by ear"   # board.READINGS
READINGS = (HEARD_ABOVE, HEARD_BELOW, NOT_KNOWN)
DECIDING = (TAME, MODEL)                     # brd-tame over brd-model
BESIDE = ((TAME, PRODUCT), (TAME_LOCK, MODEL), (TAME_LOCK, PRODUCT), (PRODUCT, MODEL))
UNDONE = "brda-1 16/3/0 (clean, real-amp built), brdd-1 8/3/2 (crunch, built)"
BRDU_TABLE = (
    {"code": "BRDU-void", "match": {"read": False},
     "when": "under 85% of the cards answered (`board.min_read`)",
     "then": "the sheet is not read; finish it", "best": MODEL},
    {"code": "BRDU-above", "match": {"read": True, "reading": HEARD_ABOVE},
     "when": "brd-tame heard above brd-model on the released songs (the board's share rule)",
     "then": ("the user's call on the product switch (U4: the rebuild route gains the added step), after Phase 1's TMK "
              "is read on the built songs (B2: TMK feeds U4, never the sitting)"), "best": TAME},
    {"code": "BRDU-not-known", "match": {"read": True, "reading": NOT_KNOWN},
     "when": "brd-tame over brd-model not known by ear (the likeliest result at 5 cards)",
     "then": ("more released songs: the user downloads a few, each one product run and its separation; brd-tame and "
              "brd-tame-lock are made on them and read again. Never a drop or a product switch (B5; undecided is not "
              "failed)"), "best": MODEL},
    {"code": "BRDU-below", "match": {"read": True, "reading": HEARD_BELOW},
     "when": "brd-tame heard below brd-model on the released songs",
     "then": ("brd-tame is dropped. Whether the product ships brd-model for every song file is the user's call, "
              "presented beside what it would undo on built songs: " + UNDONE), "best": MODEL},
)
BRDU_BESTS = (MODEL, TAME)


def brdu_states():
    return [{"read": r, "reading": x} for r in (False, True) for x in READINGS]


def brdu_table_problems(table=BRDU_TABLE):
    """(Pure.) The guard: every reachable state hits exactly one cell, every cell is reached, codes unique, bests
    declared (`board.table_problems`)."""
    from learn import board as B

    return B.table_problems(table, BRDU_BESTS, brdu_states())


def brdu_code(read, reading, table=BRDU_TABLE):
    from learn import board as B

    got = B.cells_of({"read": bool(read), "reading": reading}, table)
    if len(got) != 1:
        raise SystemExit(f"BRDU_TABLE: ({read}, {reading}) hits {got}")
    return got[0]


POWER_CARDS = (5, 10)
POWER_SHARES = (0.9, 0.8, 0.75, 0.5)
POWER_TIES = (0.0, 0.2)


def power_rows(draws=None):
    """(B5.) The power of the deciding read at 5 and 10 cards (`board.power`: the board's share rule, one song one
    cluster, the board's SIM_SEED). numpy. -> [{"cards", "share", "tie", "power"}]."""
    from learn import board as B

    draws = draws or B.POWER_DRAWS
    return [{"cards": n, "share": s, "tie": t, "power": round(B.power(n, s, t, draws), 4)}
            for n in POWER_CARDS for s in POWER_SHARES for t in POWER_TIES]


# --- Phase 1: the built-song check and its read TMK (zero renders; ledger phase_board_tame_trim) ---------------------------

KEY_TRIM = KEY + "_trim"                          # Phase 1's declaration; records and outcome: KEY_TRIM_RECORDS, _OUTCOME
TRIM_DIR = "trim"                                 # <data>/board-tame/trim/
BUILT_SETS = {                                    # the built songs where the current route won, each set's stored run
    "brda-1": {"cls": "clean", "entry": "brd-rebuild", "root": "board-realamp", "work": "board-realamp/work",
               "scorer": "realamp", "won": "brda-1: brd-rebuild heard above brd-model 16/3/0 (real-amp clean)"},
    "brdd-1": {"cls": "crunch", "entry": "brd-dyn", "root": "board-dyn/crunch", "work": "board-dyn/crunch/rebuild",
               "scorer": "built", "won": "brdd-1: brd-dyn heard above brd-model 8/3/2 (built crunch)"},
}
CLASSES = ("clean", "crunch")
ENTRY_RUNG, LOW_RUNG = EPS, RUNGS[0]              # the entry's rung (0.05) and the rung read after a cost (0.025)


def rung_row(eps):
    return f"trim-{eps:g}"


CONTROL = "control"                               # the stored answer again: the reproduction control (drops a song)
SHIPPED = "shipped"                               # B1: the stored answer as the product ships it today: the base
GROUP_ROWS = ("eq-back", "level-back")            # N1: the graphic EQ put back; the amp level knob put back
RUNG_ROWS = tuple(rung_row(e) for e in (ENTRY_RUNG, *(e for e in RUNGS if e != ENTRY_RUNG)))
ROWS = (CONTROL, SHIPPED, *RUNG_ROWS, *GROUP_ROWS)
BASE = {**{r: SHIPPED for r in RUNG_ROWS}, **{r: CONTROL for r in GROUP_ROWS}, SHIPPED: CONTROL}   # each row's read
SCORE_TOL = 0.005                                 # the control row: |ln(J0 fresh / J0 stored)| on half B
TMK_KEEP_MEAN, TMK_KEEP_HI, TMK_COST_MEAN = 0.05, 0.10, 0.05
TMK_KEEPS, TMK_COSTS, TMK_OPEN = "TMK-keeps", "TMK-costs", "TMK-open"
TMK_TABLE = (
    {"code": TMK_KEEPS, "when": "the mean at or under +0.05 and the 90% interval's upper end under +0.10",
     "reads": "the trim-back keeps the gain"},
    {"code": TMK_COSTS, "when": "the mean above +0.05 and the 90% interval wholly above 0",
     "reads": "the trim-back costs"},
    {"code": TMK_OPEN, "when": ("anything else: neither of the above, or no interval (under 2 readable songs, or a "
                                "non-finite score)"), "reads": "open"},
)
_TMK_WHEN = {
    TMK_KEEPS: lambda s: s["finite"] and s["mean_le"] and s["hi_lt"],
    TMK_COSTS: lambda s: s["finite"] and not s["mean_le"] and s["lo_gt"],
    TMK_OPEN: lambda s: not s["finite"] or (s["mean_le"] and not s["hi_lt"]) or (not s["mean_le"] and not s["lo_gt"]),
}


def tmk_state(read):
    """(Pure.) The features TMK reads off a 90% interval ({"mean", "lo90", "hi90"}, `product_stock.interval`)."""
    m, lo, hi = (read or {}).get("mean"), (read or {}).get("lo90"), (read or {}).get("hi90")
    fin = all(isinstance(v, (int, float)) and math.isfinite(v) for v in (m, lo, hi))
    return {"finite": fin, "mean_le": fin and m <= TMK_KEEP_MEAN, "hi_lt": fin and hi < TMK_KEEP_HI,
            "lo_gt": fin and lo > 0}


def tmk_states():
    return [{"finite": f, "mean_le": m, "hi_lt": h, "lo_gt": lo} for f in (False, True) for m in (False, True)
            for h in (False, True) for lo in (False, True) if f or not (m or h or lo)]


def tmk_cells(state):
    return [c["code"] for c in TMK_TABLE if _TMK_WHEN[c["code"]](state)]


def tmk_table_problems():
    """(Pure.) The guard: every state hits exactly one cell, every cell is reached, the codes are unique."""
    out, hit = [], set()
    codes = [c["code"] for c in TMK_TABLE]
    if len(set(codes)) != len(codes) or set(codes) != set(_TMK_WHEN):
        out.append("the codes are not unique or not the predicates'")
    for s in tmk_states():
        got = tmk_cells(s)
        if len(got) != 1:
            out.append(f"{s} hits {got or 'no cell'}")
        hit.update(got)
    return out + [f"{c} is never reached" for c in codes if c not in hit]


def tmk_code(read):
    got = tmk_cells(tmk_state(read))
    if len(got) != 1:
        raise SystemExit(f"TMK_TABLE: {read} hits {got}")
    return got[0]


STOP_REPORT = "stop and report; the 41 reserve songs (brdr-1, brdr-2, brdr-3; about 5.1k renders) only after the report"
TMK_ACTIONS = (                                    # per class: the entry's code, then the low rung's when it costs
    {"entry": TMK_KEEPS, "low": None, "action": "ship-0.05",
     "then": "a product unit ships the tamed step at 0.05 on this class's route (Phase 5)"},
    {"entry": TMK_COSTS, "low": TMK_KEEPS, "action": "ship-0.025",
     "then": "a product unit ships the tamed step at 0.025 on this class's route (Phase 5)"},
    {"entry": TMK_COSTS, "low": TMK_COSTS, "action": "as-shipped",
     "then": "the product stays as shipped on this class (the output-level step only)"},
    {"entry": TMK_COSTS, "low": TMK_OPEN, "action": "stop", "then": STOP_REPORT},
    {"entry": TMK_OPEN, "low": None, "action": "stop", "then": STOP_REPORT},
)


def tmk_action(entry_code, low_code):
    """(Pure.) The class's action: the entry rung's code; the low rung is read only when the entry costs."""
    low = low_code if entry_code == TMK_COSTS else None
    got = [a for a in TMK_ACTIONS if a["entry"] == entry_code and a["low"] == low]
    if len(got) != 1:
        raise SystemExit(f"TMK_ACTIONS: ({entry_code}, {low}) hits {len(got)} rows")
    return got[0]


def tmk_action_problems():
    """(Pure.) The guard: every (entry, low) pair the read can give reaches exactly one row; every row is reached."""
    out, hit = [], set()
    codes = [c["code"] for c in TMK_TABLE]
    for e in codes:
        for lo in codes:
            low = lo if e == TMK_COSTS else None
            got = [i for i, a in enumerate(TMK_ACTIONS) if a["entry"] == e and a["low"] == low]
            if len(got) != 1:
                out.append(f"({e}, {lo}) reaches {len(got)} rows")
            hit.update(got)
    return out + [f"row {i} is never reached" for i in range(len(TMK_ACTIONS)) if i not in hit]


def group_row(answer, start, amp, row):
    """(Pure.) A group row's settings: the stored answer with the group put back at the search's start ("eq-back": the
    nine graphic EQ bands; "level-back": the amp's level knob, `LOCK_KNOB`). -> (settings, [keys changed])."""
    keys = eq_bands(amp) if row == "eq-back" else (LOCK_KNOB[amp],) if row == "level-back" else None
    if keys is None:
        raise SystemExit(f"no group row {row!r}")
    out, changed = dict(answer), []
    for k in keys:
        if k in start and k in answer and str(answer[k]) != str(start[k]):
            out[k] = start[k]
            changed.append(k)
    return out, sorted(changed)


def ln_of(v, ref):
    """(Pure.) ln(v / ref), +inf when either is not a finite positive number."""
    ok = all(isinstance(x, (int, float)) and math.isfinite(x) and x > 0 for x in (v, ref))
    return math.log(v / ref) if ok else math.inf


def eq_at_12(settings, amp):
    """(Pure.) The graphic EQ bands at +-12 dB (within DB_TOL)."""
    return sum(abs(abs(float(settings[b])) - 12.0) <= DB_TOL for b in eq_bands(amp) if b in settings)


def deciding(s):
    """(Pure.) A song enters the deciding interval: its control reproduced (within SCORE_TOL) and no reference miss
    (B2: a miss is a failed measurement, dropped and counted; a level fallback stays in as brd-model's preset)."""
    return bool(s["control_ok"]) and not s.get("reference_miss")


def tmk_rows(songs, row, base=None, keep=deciding):
    """(Pure.) {tag: ln(J0_B row / J0_B base)} over the songs `keep` admits; base defaults to the row's `BASE`."""
    b = base or BASE[row]
    return {t: ln_of(s["j0"][row]["B"], s["j0"][b]["B"]) for t, s in sorted(songs.items()) if keep(s)}


def jackknife(d, tq=None):
    """(Pure, beside.) Delete one song at a time: each remainder's interval and TMK code. -> {"codes", "same",
    "max_mean", "max_hi90"}."""
    from learn import product_stock as S

    full = tmk_code(S.interval(list(d.values()), tq))
    codes, means, his = {}, [], []
    for t in d:
        r = S.interval([v for k, v in d.items() if k != t], tq)
        codes[t] = tmk_code(r)
        if r["mean"] is not None:
            means.append(r["mean"])
            his.append(r["hi90"])
    return {"codes": codes, "same": all(c == full for c in codes.values()),
            "max_mean": max(means) if means else None, "max_hi90": max(his) if his else None}


def _one_read(d, sessions, tq):
    from learn import product_stock as S

    r = S.interval(list(d.values()), tq)
    return {"d": d, "read": r, "code": tmk_code(r),
            "by_session": S.cluster_interval(d, sessions or {}, tq) if sessions is not None else None,
            "jackknife": jackknife(d, tq)}


def tmk_read(songs, sessions=None, tq=None):
    """(Pure.) TMK per class. songs: {tag: {"set", "cls", "control_ok", "reference_miss", "j0": {row: {"A", "B"}},
    "carrier_loss": {row: ln}}}; sessions: {tag: session} (beside).
    Deciding (B1): the per-song 90% t interval (df n - 1) of ln(J0_B entry / J0_B shipped) over the class's deciding
    songs (`deciding`: the control reproduced, no reference miss), `tmk_code`; the low rung read the same way when the
    entry costs; `tmk_action`. Beside: each row against its `BASE` (the other rung; the group rows and shipped against
    the stored answer), the rungs against the stored answer, the read with the reference misses scored as brd-model's
    preset (B2), the session-clustered interval, the delete-one-song jackknife, N3's carrier loss beside the true-DI
    change. -> {"classes": {cls: ...}}."""
    out = {}
    for cls in CLASSES:
        mine = {t: s for t, s in songs.items() if s["cls"] == cls}
        if not mine:
            continue
        reads = {row: _one_read(tmk_rows(mine, row), sessions, tq) for row in ROWS[1:]}
        ctl_ok = (lambda s: bool(s["control_ok"]))
        beside = {"against_stored": {row: _one_read(tmk_rows(mine, row, CONTROL), sessions, tq) for row in RUNG_ROWS},
                  "with_reference_misses": {row: _one_read(tmk_rows(mine, row, keep=ctl_ok), sessions, tq)
                                            for row in RUNG_ROWS}}
        e, lo = rung_row(ENTRY_RUNG), rung_row(LOW_RUNG)
        ent, low = reads[e]["code"], reads[lo]["code"]
        act = tmk_action(ent, low)
        out[cls] = {"songs": len(mine), "deciding_songs": sum(deciding(s) for s in mine.values()),
                    "dropped": {"control": sorted(t for t, s in mine.items() if not s["control_ok"]),
                                "reference": sorted(t for t, s in mine.items()
                                                    if s["control_ok"] and s.get("reference_miss"))},
                    "entry_code": ent, "low_code": low if ent == TMK_COSTS else None, "action": act["action"],
                    "then": act["then"], "reads": reads, "beside": beside,
                    "n3": {t: {"carrier_loss": (mine[t].get("carrier_loss") or {}).get(e), "true_di_ln": v}
                           for t, v in reads[e]["d"].items()}}
    return {"classes": out}


def trim_declaration():
    """`phase_board_tame_trim`'s body (zero renders; deterministic: the run refuses unless origin/main's ledger holds
    exactly this)."""
    return {
        "declared": ("2026-12-15, Phase 1 of the brd-tame plan (78a377ed...), the review's N1 cut (rows: the stored "
                     "answer, the trim-back at 0.05, 0.025 and 0.10, the EQ put back, the level knob put back) plus "
                     "the Phase 1 review's B1 (the shipped row, the deciding base) and B2 (a reference miss dropped "
                     "and counted); the user's yes 2026-12-15; zero renders at declaration"),
        "gate": {
            "board_entry": ("brd-tame (the product's search, then the trim-back at 0.05, the level condition and the "
                            "loudness step) against what the product ships today, on the built songs where the "
                            "current route won: " +
                            "; ".join(s["won"] for s in BUILT_SETS.values())),
            "product_change": ("TMK keeps on a class: the product's search route ships tamed on that class in the "
                               "any-Mac release (Phase 5); costs: the 0.025 rung read the same way, then the product "
                               "stays as shipped; open: stop and report"),
            "cheapest": ("the stored searches replayed (zero renders), the trim-back at three rungs sharing one "
                         "cache, seven rows through the true DI; about 4.0k renders; no reserve songs unless TMK reads "
                         "open, and then only after a report"),
            "next": "TMK_ACTIONS",
            "end_to_end": ("by the score through the true DI on the held half B, beside the ear wins brda-1 16/3/0 "
                           "and brdd-1 8/3/2; brdu-1 was level, 6/5/0")},
        "sets": {k: {f: v[f] for f in ("cls", "entry", "work", "scorer")} for k, v in BUILT_SETS.items()},
        "songs": ("each set's stored plan.json order, the songs with a carrier and a stored search (brda-1 19, "
                  "brdd-1 13); fallbacks to brd-model are not part of the set"),
        "rows": {CONTROL: "the stored answer (the entry's preset as heard), re-rendered: within SCORE_TOL of its "
                          "stored J0 on half B, else the song is dropped and counted (the reproduction control)",
                 SHIPPED: ("the stored answer as the product ships it today (board_tame_run.ship: the inert time "
                           "effects reset, brd-model's gate by GATE_FROM), output gain as stored (J0 normalises "
                           "loudness, so the output-level step cannot move it): the deciding base (B1); a song whose "
                           "shipped form equals the stored answer reuses its render"),
                 **{rung_row(e): f"the trim-back at {e:g}, the level condition, the loudness step "
                                 f"({'the entry' if e == ENTRY_RUNG else 'beside'}); a fallback is brd-model's preset"
                    for e in RUNGS},
                 "eq-back": "the stored answer with the nine graphic EQ bands at the search's start (beside)",
                 "level-back": "the stored answer with the amp's level knob (LOCK_KNOB) at the search's start (beside)"},
        "scorer": {"brda-1": ("board_realamp_run.render_card + judge_amp: J0 against the amp track through the true "
                              "DI at the song's measured lag"),
                   "brdd-1": "board_realamp_run.render_card + board.judge_truth: J0 against the true guitar, lag 0",
                   "half": "B (held); A beside", "renders": "2 a distinct preset; a row equal to another reuses it"},
        "by_the_score": ("TMK is a read by the score, never a heard result; a keeps reads 'no cost shown by the score "
                         "on the built songs', with the session-clustered hi90 and the jackknife beside"),
        "trim_back": ("as phase_board_tame declares it (board_tame_run.trim_rung): the reference within START_TOL "
                      "of the record's final_fresh (one rerun, else every rung falls back 'reference'); brd-model's "
                      "live-stock level measured once a song (4 renders); the three rungs share the evaluations, the "
                      "fresh finals and the loudness steps by the canonical setting; a level fallback is "
                      "brd-model's preset and stays in the read (what the tamed product would ship)"),
        "read": {"code": "TMK", "deciding": f"ln(J0_B {rung_row(ENTRY_RUNG)} / J0_B {SHIPPED}) per song, per class",
                 "songs": ("a song enters the deciding interval when its control reproduces and no rung fell back "
                           "for 'reference' (B2: a reference miss is a failed measurement, dropped and counted; "
                           "beside, the read with those songs scored as brd-model's preset)"),
                 "interval": "the 90% t interval over songs (df n - 1; product_stock.interval)",
                 "table": [{k: c[k] for k in ("code", "when", "reads")} for c in TMK_TABLE],
                 "actions": [dict(a) for a in TMK_ACTIONS],
                 "low_rung": f"{rung_row(LOW_RUNG)}, read the same way only when the entry costs",
                 "beside": ["the 0.10 rung against shipped", "the rungs against the stored answer",
                            "shipped against the stored answer (the gate's own share)",
                            "the two group rows against the stored answer",
                            "the read with the reference misses scored as brd-model's preset (B2)",
                            "the session-clustered interval "
                            "(product_stock.sessions_of)", "the delete-one-song jackknife (codes; 'same' or not)",
                            "N3: each song's carrier trim loss beside its true-DI change"],
                 "pooled": "none: per class only",
                 "score_tol": SCORE_TOL, "thresholds": {"keep_mean": TMK_KEEP_MEAN, "keep_hi90": TMK_KEEP_HI,
                                                        "cost_mean": TMK_COST_MEAN},
                 "refusal": ("read refuses before phase_board_tame_trim_records holds records.json's sha256 on "
                             "origin/main, and refuses a second read")},
        "reported": ["range-end controls before and after (N5)", "EQ bands at +-12 dB before and after",
                     "level lost on the carrier before and after; the live-stock shortfalls", "level repairs",
                     "fallbacks by reason", "the drop counts per class (control, reference), leading the hand-back",
                     "renders"],
        "keys": {"declaration": KEY_TRIM, "records": KEY_TRIM_RECORDS, "outcome": KEY_TRIM_OUTCOME},
        "code": ["learn/board_tame.py", "learn/board_tame_run.py (trim_rung)", "learn/board_tame_built.py"],
        "renders": {"expected_about": 4000, "shipped_row_at_most": 64, "note": "an expectation, not a limit (F2)",
                    "declaration": 0},
        "names": "phase_board_tame_trim, TMK-keeps/-costs/-open, eq-back, level-back, board-tame/trim/ grepped "
                 "unused 2026-12-15 (learn, tests, docs, scripts, the ledger)",
    }


# --- the diagnosis (zero renders; B3's reduced Phase 0) --------------------------------------------------------------------------

DIAG_SETS = {                                   # name: (relative folder holding <tag>/search.json, role)
    "released": (RELEASED_DIR, "released"),
    "brda-1": ("board-realamp/work/runs", "deciding"),
    "brdd-1": ("board-dyn/crunch/rebuild/runs", "deciding"),
    "brdr-1": ("board/rebuild/runs", "reserve"),
    "brdr-2": ("board-screen/rebuild/runs", "reserve"),
    "brdr-3": ("board-clean3/rebuild/runs", "reserve"),
    "parity-clean": ("product-parity/work", "parity"),
    "parity-crunch": ("product-parity-crunch/work", "parity"),
    "stemfit": ("board-stemfit/cell/sfl-clean/runs", "diagnosis"),
    "retrain-screen": ("board-screen/retrain/runs", "diagnosis"),
    "retrain-board": ("board/retrain/runs", "diagnosis"),
}
EXPECT = {                                       # the figures to reproduce (the plan's preview, the review's recount)
    "records": 145,
    "never_under_quarter": 129, "reach_eighth": 16,
    "quieter_12db": 32,
    "eq_band_at_12": {"released": 4, "brda-1": 17, "brdr-1": 14, "brdr-2": 11, "brdr-3": 10, "brdd-1": 10},
    "brda1_audit": {"eq_band_at_12": 17, "compressor_on": 12, "input_moved_8db": 8},
    "gains": {"brda-1": -0.17782792510279705, "brdd-1": -0.17877869900639165},
}
GAIN_READS = {                                   # read id: (entries folder, entry, the read row)
    "brda-1": ("board-realamp/entries", "brd-rebuild", "clean"),
    "brdd-1": ("board-dyn/crunch/entries", "brd-dyn", "built"),
}
QUIETER_DB = 12.0


def data_root(data=None):
    return pathlib.Path(data or "~/ndsp-presets").expanduser()


def root(data=None):
    return data_root(data) / ROOT_DIR


def diag_path(data=None):
    return root(data) / "diag" / "diag.json"


def read_json(p):
    p = pathlib.Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def file_sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def stored_records(data=None):
    """{set: {tag: (record, file name)}} over DIAG_SETS (a rerun when there is one)."""
    out = {}
    for name, (rel, _) in DIAG_SETS.items():
        d = data_root(data) / rel
        got = {}
        for p in sorted(d.glob("*/search.json")):
            rr = p.parent / "search-rerun.json"
            use = rr if rr.exists() else p
            got[p.parent.name] = (json.loads(use.read_text()), use.name)
        out[name] = got
    return out


def brda1_counts(recs):
    """(Pure.) The brda-1 audit's three counts over brda-1's answers: an EQ band at +-12 dB, the compressor on, the
    input moved 8 dB or more from the start."""
    eq = comp = inp = 0
    for rec, _ in recs.values():
        if "answer" not in rec:
            continue
        a, s = rec["answer"]["settings"], rec["start_settings"]
        amp = rec["amp"]
        eq += any(abs(float(a[b]) - 12.0) < 1e-6 or abs(float(a[b]) + 12.0) < 1e-6 for b in eq_bands(amp))
        comp += _truthy(a.get("compressor/compressorActive"))
        inp += abs(float(a["parameters/inputGain"]) - float(s["parameters/inputGain"])) >= 8.0 - DB_TOL
    return {"eq_band_at_12": eq, "compressor_on": comp, "input_moved_8db": inp}


def read_gain(data, rid):
    """The stored true-DI gain of a read (ln(J0 entry / J0 brd-model) on half B, the read's own cards) recomputed from
    the entries' score files with the board's own read code; beside it the read.json's j0_mean."""
    from learn import board as B
    from learn import board_page as BP

    ed, ent, row = GAIN_READS[rid]
    rd = data_root(data) / "board" / "reads" / rid
    key, ans = read_json(rd / "key.json"), read_json(rd / "answers.json")["answers"]
    want = read_json(rd / "read.json")["rows"][row]["j0_mean"]
    sc = {n: read_json(data_root(data) / ed / n / "score.json")["songs"] for n in (ent, MODEL)}
    use = []
    for c in BP.read_cards(key, ans, {}):
        if c["repeat"] or not c["heard"]:
            continue
        if (row in ("clean", "crunch") and c["cls"] != row) or (row == "built" and c["kind"] != "built"):
            continue
        c["j0"] = {ent: sc[ent][c["tag"]]["j0"], MODEL: sc[MODEL][c["tag"]]["j0"]}
        use.append(c)
    got = B._row(use, ent, MODEL, "tag")["j0_mean"]
    return {"cards": len(use), "recomputed": got, "stored": want, "abs_diff": abs(got - want)}


def diag_doc(data=None, lists=None):
    """The reduced Phase 0 (B3), zero renders: the reproduction checks (the 145 records, step reach, the peak-quieter
    count, EQ bands at +-12, the brda-1 audit's counts, the stored true-DI gains of brda-1 and brdd-1), B6's move split,
    N5's range ends per set, and T-class (the lock knob per amp). -> diag.json's body."""
    from learn import full_controls_c1b as C

    lists = C.mic_lists() if lists is None else lists
    sets = stored_records(data)
    per, replays, classes = {}, {}, {a: [] for a in AMPS}
    for name, recs in sets.items():
        rows = {}
        for t, (rec, fname) in recs.items():
            row = {"file": fname, "amp": rec.get("amp"), "answered": "answer" in rec}
            if "answer" not in rec:
                rows[t] = row
                continue
            ff = rec.get("final_fresh") or {}
            sp = ((rec.get("step1") or {}).get("start") or {}).get("peak_dbfs")
            row["peak_drop_db"] = (sp - ff["peak_dbfs"]) if (sp is not None and ff.get("peak_dbfs") is not None) else None
            row["ends"] = end_counts(rec["start_settings"], rec["answer"]["settings"], rec["searched_dims"])
            row["fallback"] = rec.get("fallback")
            try:
                rp = replay(rec, lists, space=None, strict=False)
                row["replay"] = {"step1": True, "step2": rp["step2"] is not None, "answer_matches": rp["answer_matches"],
                                 "step2_error": rp.get("step2_error")}
                row["reach"] = step_reach(rp)
                row["split"] = move_split(rp, rec)
                classes[rec["amp"]] += quarter_trials(rp, rec["amp"])
            except Exception as e:                                    # noqa: BLE001  (a record that does not replay)
                row["replay"] = {"error": repr(e)[:300]}
            rows[t] = row
        per[name] = rows
        replays[name] = sum(1 for r in rows.values() if (r.get("replay") or {}).get("step1"))
    answered = [r for rows in per.values() for r in rows.values() if r["answered"]]
    reach = [r["reach"] for r in answered if "reach" in r]
    tclass = control_class(classes)
    by_set = {}
    for name, rows in per.items():
        ans = [r for r in rows.values() if r["answered"]]
        sp = [r["split"] for r in ans if "split" in r and r["split"].get("multi_share") is not None]
        by_set[name] = {
            "records": len(rows), "answered": len(ans), "replayed": replays[name],
            "eq_band_at_12": sum(r["ends"]["eq_band_at_end"] for r in ans),
            "at_end_mean": statistics.fmean(r["ends"]["at_end"] for r in ans) if ans else None,
            "moved_to_end_mean": statistics.fmean(r["ends"]["moved_to_end"] for r in ans) if ans else None,
            "already_at_end_mean": statistics.fmean(r["ends"]["already_at_end"] for r in ans) if ans else None,
            "quieter_12db": sum(1 for r in ans if (r.get("peak_drop_db") or 0) > QUIETER_DB),
            "multi_share_median": statistics.median(s["multi_share"] for s in sp) if sp else None,
            "step1_pattern_share_median": _median([s["split"]["step1_pattern_share"] for s in ans if "split" in s])}
    checks = {
        "records": {"got": sum(len(r) for r in per.values()), "want": EXPECT["records"]},
        "never_under_quarter": {"got": sum(1 for r in reach if not r["under_quarter"]),
                                "want": EXPECT["never_under_quarter"], "of": len(reach)},
        "reach_eighth": {"got": sum(1 for r in reach if r["eighth"]), "want": EXPECT["reach_eighth"]},
        "quieter_12db": {"got": sum(1 for r in answered if (r.get("peak_drop_db") or 0) > QUIETER_DB),
                         "want": EXPECT["quieter_12db"], "of": len(answered)},
        "eq_band_at_12": {k: {"got": by_set[k]["eq_band_at_12"], "want": v, "of": by_set[k]["answered"]}
                          for k, v in EXPECT["eq_band_at_12"].items()},
        "brda1_audit": {"got": brda1_counts(sets["brda-1"]), "want": EXPECT["brda1_audit"]},
        "gains": {rid: {**read_gain(data, rid), "want": EXPECT["gains"][rid]} for rid in GAIN_READS},
        "lock_knob": {"got": {a: tclass[a]["lock_knob"] for a in AMPS}, "want": dict(LOCK_KNOB)},
    }
    released = {t: {"title": RELEASED[t], "split": per["released"][t].get("split"),
                    "ends": per["released"][t].get("ends"), "replay": per["released"][t].get("replay")}
                for t in RELEASED}
    return {"schema": SCHEMA["diag"], "phase": KEY, "checks": checks, "verdicts": diag_verdicts(checks),
            "by_set": by_set, "t_class": tclass, "lock_rule": LOCK_RULE, "released": released,
            "range_end_rule": range_end.__doc__.split("\n")[0] + " " + " ".join(
                l.strip() for l in range_end.__doc__.split("\n")[1:]).strip(),
            "per_record": per, "renders": 0, "time": time.strftime("%Y-%m-%d %H:%M:%S")}


def _median(xs):
    xs = [x for x in xs if x is not None]
    return statistics.median(xs) if xs else None


def diag_verdicts(checks):
    """(Pure.) Each reproduction check: "reproduced" or "differs" (the hand-back explains a difference). The lock knob
    must be the pinned one, else the declaration stops."""
    out = {}
    for k in ("records", "never_under_quarter", "reach_eighth", "quieter_12db"):
        out[k] = "reproduced" if checks[k]["got"] == checks[k]["want"] else "differs"
    out["eq_band_at_12"] = ("reproduced" if all(v["got"] == v["want"] for v in checks["eq_band_at_12"].values())
                            else "differs")
    out["brda1_audit"] = "reproduced" if checks["brda1_audit"]["got"] == checks["brda1_audit"]["want"] else "differs"
    out["gains"] = ("reproduced" if all(v["abs_diff"] <= 1e-9 and abs(v["recomputed"] - v["want"]) <= 1e-9
                                        for v in checks["gains"].values()) else "differs")
    out["lock_knob"] = "pinned" if checks["lock_knob"]["got"] == checks["lock_knob"]["want"] else "differs: stop"
    return out


def do_diag(data=None, lists=None):
    """diag.json, once (zero renders). -> (doc, sha256)."""
    p = diag_path(data)
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    doc = diag_doc(data, lists)
    if doc["verdicts"]["lock_knob"] != "pinned":
        raise SystemExit(f"T-class picks {doc['checks']['lock_knob']['got']}, not the pinned LOCK_KNOB: stop and report")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=1, default=float) + "\n")
    return doc, file_sha(p)


# --- the declaration (pure) -------------------------------------------------------------------------------------------------------

def declaration(diag_sha=None, diag=None, power=None):
    """`phase_board_tame`'s body (zero renders)."""
    return {
        "declared": ("2026-12-13, the brd-tame plan (Fable; sha256 78a377ed...) with its review PASS WITH AMENDMENTS "
                     "(B1-B8 binding, all accepted; N1, N4 (range end in code) and N5 adopted); scope now: Phase 0 "
                     "reduced (B3) and Phase 2's code; zero renders at declaration"),
        "gate": {
            "board_entry": ("brd-tame (the product's rebuild route, its stored search, then the trim-back, the level "
                            "condition and the loudness step) and brd-tame-lock beside (a search with the amp's level "
                            "knob and the nine graphic EQ bands locked in steps 1 and 2, then the same steps), on the 5 "
                            "released songs; the read brdu-1 against brd-model, Product beside"),
            "product_change": ("if heard above: the rebuild route gains the added step (U4, the user's call, after "
                               "Phase 1's TMK); the output-level step alone is B1's product unit, offered now by the "
                               "product session"),
            "cheapest": ("Phase 0 cut to the reproduction checks and T-class (zero renders); Phase 2 about 2.5k "
                         "renders on the 5 released songs (levels 40, brd-tame's trim-back about 0.55k, the lock "
                         "search about 1.32k, brd-tame-lock's trim-back about 0.55k, the match about 80; F2); "
                         "Phase 1 later"),
            "next": "BRDU_TABLE: above -> the user's switch call; not known -> more released songs; below -> drop, "
                    "the user's call on brd-model shown beside " + UNDONE,
            "end_to_end": "the user's ear on released songs, song to preset in Morgan X, level-matched, blind letters"},
        "drift": ("Phase 0 studies why the route falls short (named; bounded to the reproduction checks and the lock "
                  "table, B3); the trim-back anchors on brd-model's preset as a prior, no step tunes the start; the "
                  "move split and the range-end counts are diagnostics only"),
        "entries": {"deciding": TAME, "beside": TAME_LOCK, "opponent": MODEL, "also": PRODUCT},
        "read": {"id": READ, "deciding": list(DECIDING), "beside": [list(p) for p in BESIDE], "page_db": PAGE_DB,
                 "gated": "published only after survey3 is read, the gate re-run on its result (B2)",
                 "bias": ("Morgan X shows the knobs, and the user's prior is that extreme values are bad: the letters "
                          "are not blind on the dimension under test (B8). The sitting asks the user to switch letters "
                          "without viewing the EQ and amp pages where the host allows; each card records whether the "
                          "controls were seen (a 'controls seen' checkbox inside each existing card, the regular "
                          "layout, N6); the read is reported with all cards and without those where the controls "
                          "were seen"),
                 "level": "every preset on a card is level-matched, so brdu-1 cannot test level (B1)",
                 "identical": ("members whose presets are the same but for the output gain share one letter (F1; "
                               "the board's rule, board_page.clip_groups); a deciding or beside pair on one letter "
                               "is coded a tie (no preference), whatever was answered (board_tame_page.pair_tied)"),
                 "install": ("the install moves survey3's files aside, so it refuses until phase_board_tame_released "
                             "holds key.json's and match.json's sha256 and survey3's answers file and its sha256 "
                             "(N3)")},
        "songs": dict(RELEASED),
        "trim_back": {"eps": EPS, "loss": "ln(v / v_ref), J0 on half A, the carrier against the stem, v_ref the "
                                         "shipped answer's value; measured against the best, not step by step",
                      "candidates": "the start's value, then the key's values on the search's replayed path nearer "
                                    "the start, nearest first (B7; no fixed fraction)",
                      "order": "round 1's full-step loss, smallest first; ties: larger unit move, then name",
                      "accept": "loss <= eps, usable under the search's peak bound, the level condition holds",
                      "fixed": "the gate (brd-model's, GATE_FROM), the time effects, the output gain: never trimmed",
                      "repeat": "passes until one keeps nothing"},
        "level": {"tol_db": LEVEL_TOL_DB, "carrier": "w_model + (L(start) - L(x)); the shortfall past [-24, +24] "
                                                     "within brd-model's own plus the tolerance",
                  "stock": ("the loudness step on the class's two live stock DIs (product_stock.stock_now recorded "
                            "and checked); brd-model's own wanted gain measured the same way (4 renders)"),
                  "miss": "back to the repair once with the measured excess, then brd-model's preset ('level')"},
        "lock": {"knobs": dict(LOCK_KNOB), "rule": LOCK_RULE, "bands": "the nine graphic EQ bands",
                 "kept": "the high-pass and low-pass stay searched",
                 "step2": "stage A's and stage B's dims less the locked keys (`locked_stage`; board_search_run.py unchanged, as brd-fx's freeze pins it)",
                 "test": "tests/test_board_tame.py: no locked key moves in either step (B4)"},
        "range_end": "N5: within 1e-6 of an end in unit space; the high-pass low end and the low-pass high end are "
                     "'off', not counted; moved-to-end counted apart from already-at-end",
        "brdu_table": [{k: c[k] for k in ("code", "when", "then", "best")} for c in BRDU_TABLE],
        "power": power,
        "diag": ({"sha256": diag_sha, "verdicts": (diag or {}).get("verdicts"),
                  "checks": (diag or {}).get("checks")} if diag_sha else None),
        "phases": {"now": ["Phase 0 (reduced, B3)", "Phase 2 (5 released songs)"],
                   "later": ["Phase 1 (TMK on brda-1 and brdd-1; its own declaration)", "Phase 3 (brdu-1's page, "
                             "after survey3)", "Phase 4 (lock on built songs, only if heard at least level)",
                             "U4 (product, the user's go)"]},
        "keys": {"released": KEY_RELEASED, "trim_records": KEY_TRIM_RECORDS, "trim_outcome": KEY_TRIM_OUTCOME,
                 "read": KEY_READ, "read_outcome": KEY_READ_OUT},
        "code": ["learn/board_tame.py", "learn/board_tame_run.py", "learn/board_tame_page.py"],
        "unchanged": ["learn/product_rebuild.py", "learn/product_path.py", "scripts/model_preset.py",
                      "learn/board_search_run.py (brd-fx's freeze pins it)"],
        "renders": {"expected": {"phase2_levels": 40, "phase2_trim_tame": 550, "phase2_lock": 1320,
                                 "phase2_trim_lock": 550, "page_match": 80, "total_about": 2540},
                    "note": ("an expectation, not a limit (F2); plus any reference reruns and second level passes"),
                    "declaration": 0},
        "names": "brd-tame, brd-tame-lock, brdu-1, BRDU-, TMK-, phase_board_tame*, board-tame/ grepped unused "
                 "2026-12-13 (docs, learn, tests, scripts, the ledger, the handover folder)",
    }


# --- the command line ---------------------------------------------------------------------------------------------------------------

def cmd_table(_a):
    why = brdu_table_problems()
    print(json.dumps({"BRDU_TABLE": [{k: c[k] for k in ("code", "when", "then", "best")} for c in BRDU_TABLE],
                      "problems": why}, indent=1))
    if why:
        raise SystemExit("BRDU_TABLE fails its guard")


def cmd_power(a):
    print(json.dumps(power_rows(a.draws), indent=1))


def cmd_diag(a):
    doc, sha = do_diag(a.data_dir)
    print(json.dumps({"verdicts": doc["verdicts"], "checks": doc["checks"], "by_set": doc["by_set"],
                      "t_class": doc["t_class"]}, indent=1, default=float))
    print(f"DIAG sha256 {sha}")


def cmd_declare(a):
    diag = read_json(diag_path(a.data_dir))
    sha = file_sha(diag_path(a.data_dir)) if diag else None
    print(json.dumps({KEY: declaration(sha, diag, power_rows(a.draws))}, indent=1, default=float))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_tame", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("table", cmd_table), ("power", cmd_power), ("diag", cmd_diag), ("declare", cmd_declare)):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        p.add_argument("--draws", type=int, default=None)
        p.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
