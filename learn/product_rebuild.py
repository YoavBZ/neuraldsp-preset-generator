"""The clean route's stage: brd-rebuild's chain run by the product (clean-route plan, 2026-12-06; ledger `board`
`phase_product_clean_route`). After the model path (`learn/product_path.py`: separate, answers, render, pick) has
written brd-model's preset into DIR, this stage rebuilds a dry guitar from the window's X-LANCE stem and searches every
dry setting against the stem through it, starting from brd-model's preset, exactly as the board's brd-rebuild did:

    OMP_NUM_THREADS=2 $TORCH_PY -m learn.product_rebuild rebuild DIR [--data-dir D]        # the demucs venv, CPU
    $MAIN -m learn.product_rebuild search DIR [--route auto|model|rebuild] [--delay-reader] [--data-dir D]

The chain (the plan's table, review amendment A4):
- **rebuild** (DIR/rebuilt.npy, DIR/rebuild.json): C′ fold 2 (`board_rebuild.NETS[2]`, sha256 checked) on the stem,
  fold 2's recipe `to_lufs(eq_to(x, avg - avg))` (`board_rebuild_run.torch_recipe`; the average checked against
  `board_rebuild.AVERAGE_SHA`), finite and the stem's length.
- **carrier** (DIR/carrier.npy, DIR/carrier.json; the first step of `search`, zero renders): `silence_plus` on the DI
  and the stem, then the carrier check with its levelling by class (`LEVELLING`, names of `board_dyn.LEVELLINGS`;
  crunch-route plan, 2026-12-07, ledger `phase_product_crunch_route`):
  - clean, "rule": `board_build.carrier_checks`, whose `song_bank.measure` applies the average-guitar balance re-EQ
    (bins clipped to +-15 dB) and -22.9 LUFS, then the activity check and the place. `song_bank.measure` reads the
    average through `confirm_run.AVERAGE`; its sha256 is checked against `AVERAGE_SHA` first. As shipped in 0.7.132.
  - crunch, "lufs": brd-dyn's carrier, `board_dyn.carrier_check(..., "lufs")` (brdd-1's `PageDyn.carrier_checks`): the
    LUFS step only, no re-EQ, so no average is read and none is pinned here (the rebuild's own pin stays); every other
    check unchanged. A folder whose carrier.json holds another levelling is refused (a missing one reads "rule").
  - both: the DI's place in time against the stem is read by `carrier_placement`'s PHASE (since the flow audit of
    2026-12-30; before, the boards' ENVELOPE, which refused right carriers). carrier.json's `check` names the reading
    and holds the raw delay, the peak's height and, on a refusal, what was found. A replay of a run sealed under the
    boards' reading passes `placement=carrier_placement.ENVELOPE` and gets the sealed carrier.json.
- **search** (DIR/search.json, DIR/route.json): `board_search_run.stage` with brda-1's arguments: the J0 judge on the
  carrier against the stem blanked outside half A (`board_ceil.blank_truth`), lag 0, `scratch_search.START_TOL`,
  budget=`scratch_search.BUDGET` (step 1, 200), step 2's rooms (16) and mics and EQ (48) by their defaults; no `space`,
  `step1_only` or `search_kw`. Before it, `board_rebuild_run.start_reference` (2 renders, the lag estimate beside).
  A technical start refusal is rerun once (`board_rebuild_run.TECHNICAL`).

The route (`ROUTES`, `route_decision`): rebuild on both classes, decided before any stage (A5): only
`--version stem` (the version heard) and no delay reader take the rebuild route. Every declared failure of the
rebuild route gives brd-model's preset with a named reason (`FALLBACKS`); none raises. route.json says which, the
entry it made (`ENTRIES`: brd-rebuild for clean, brd-dyn for crunch, brd-model on the model route), the levelling and
the stem's rms (`stem_rms_db`; under `board_rebuild2.NO_REBUILD_STEM_DB` a warning says the separator found almost no
guitar; the preset is unchanged). Crunch takes brd-dyn's chain by default since 0.7.133 (the crunch-route plan's U3,
the user's "Switch now", 2026-12-07; released only after the crunch parity is sealed and audited, review A1).

The searched answer is the board's preset; `route.json`'s `settings` are that answer with the inert time effects
(reverb, delay, tremolo, doubler: all off) set to brd-model's values (`reset_inert_effects`, review amendment A8), so a
research spec that switches one on gets the model route's parameters. `answer_sha256` is the board preset's hash
before that reset (the parity check's).

The output level (0.7.139; the brd-tame plan review's B1, the user's decision 2026-12-13): the search never moves the
output gain (no searched space holds it), so the answer kept brd-model's, matched for brd-model's sound, and played
4.7-45.6 dB quieter on the released songs. The adopted F84 rule brd-model already gets (`product_path.cmd_render`'s
fresh primed trimmed renders on the class's two stock DIs, `cmd_pick`'s `loudness_step.matched_gain` against S's LUFS;
`board_search_run.level_song`'s rule; 4 renders) sets it on the preset as the product writes it (the gate by
`GATE_FROM`, as `scripts/model_preset.canonical_gate` sets it). Only `parameters/outputGain` changes, clamped to the
plugin's +-24 dB; route.json's `output_gain` records the gain before and after, the change wanted and the shortfall (0
unless clamped), and the printed line names a shortfall. A silent or failed stock render stops the stage
(`silent_refusal`).

brd-tame's steps (0.7.140; ledger `board` `phase_board_tame_trim_outcome`: TMK-keeps on both classes, "no cost shown by
the score on the built songs", crunch "keeps, narrowly"): `tame` runs, on both rebuild routes, after the search and
before route.json, exactly `learn/board_tame_run.py`'s steps for the brd-tame entry the user heard (brdu-1) and Phase
1 scored:
- brd-model's level on the class's two stock DIs (`board_tame_run.loudness`, 4 renders): the level condition's base.
- The reference: the stored answer rendered in one process primed with it must score within `scratch_search.START_TOL`
  of the search's fresh final (one rerun in a new process); else brd-model's preset ("tame_reference").
- The trim-back at `board_tame.EPS` (0.05) on the answer as shipped (`shipped`: the inert reset, then brd-model's
  gate), along the replayed search's own path (`board_tame.replay`, zero renders; a record that does not replay gives
  brd-model's preset, "tame_replay"), with the carrier's level condition; the inert tidy; the result rendered fresh
  (unusable: the shipped answer stands) (`board_tame_run.trim_rung`).
- The output level, always last: the F84 rule above on the trimmed preset (4 renders), and the level condition checked
  on it (the shortfall within brd-model's own plus 1 dB); a miss goes back to the trim-back once with the measured
  excess, then gives brd-model's preset ("tame_level"). So a preset left far below level is repaired (by the output
  gain or by the trim-back's level repair) or refused, never shipped silent.
route.json's `tame` records the reference, the passes, brd-model's level and the renders; search.json and
`answer_sha256` are unchanged.

This module and the route never call git, read the ledger or read origin/board (review amendment A2): every pin is a
code constant. Standard library at import; numpy, torch and the board's modules are imported where used.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pathlib
import sys
import time

SCHEMA = "product-route-1"
SCHEMA_REBUILD = "product-rebuild-1"
SCHEMA_CARRIER = "product-carrier-1"
ROUTES = {"clean": "rebuild", "crunch": "rebuild"}    # the board's current best per class (clean 2026-12-06, D1;
#                                                       crunch brd-dyn 2026-12-07, the crunch-route plan's U3)
ROUTE_CHOICES = ("auto", "model", "rebuild")
LEVELLING = {"clean": "rule", "crunch": "lufs"}       # the carrier's levelling per class (board_dyn.LEVELLINGS names)
ENTRIES = {"clean": "brd-rebuild", "crunch": "brd-dyn"}   # the board entry each class's rebuild route reproduces
MODEL_ENTRY = "brd-model"
NEAR_SILENT_WARNING = ("the separator found almost no guitar in this part (stem rms {db:.1f} dB, under {floor:.0f} dB): "
                       "the model's preset was also read from an almost empty stem; try another part")
HEARD_VERSION = "stem"                                # the only separation version brd-rebuild was heard on (A5)
FOLD = 2                                              # the product's C′ fold (brda-1's fold-2 songs)
OMP_THREADS = "2"
TIME_EFFECT_KEYS = {"reverb/reverbActive": ("reverb/",), "delay/delayActive": ("delay/",),
                    "tremolo/tremoloActive": ("tremolo/",), "parameters/doublerActive": ("parameters/doubler",)}
OUTPUT = "parameters/outputGain"                      # loudness_step.OUTPUT (a test holds it)
# The gate the product writes on the rebuild route's preset: scripts/model_preset.GATE_FROM and GATE_KEYS (a test holds
# them equal). The level is measured on the preset as written, so its renders take the same gate.
GATE_FROM = {"clean": "model", "crunch": "model"}
GATE_KEYS = ("parameters/gateActive", "parameters/gateThreshold")

# Why a song takes the model route without trying the rebuild (decided before any stage; not fallbacks).
NOT_ROUTED = {
    "class": "the class routes to the model",
    "forced": "the model route was asked for (--route model)",
    "version": "version not heard",
    "delay_reader": "the delay reader is on (not heard with the rebuild route)",
}
# The rebuild route's declared failures: each gives brd-model's preset with this reason (the plan's list).
FALLBACKS = {
    "assets": "the rebuild's assets are missing or not the pinned ones",
    "rebuild": "the rebuild is not finite or not the stem's length",
    "average": "the carrier's average guitar is not the pinned one",
    "carrier": "the carrier failed its checks",                        # board_rebuild.FALLBACK_REASONS[0]
    "reference": "the stem's search half is blank",
    "start_forms": "both start forms change what sounds",             # board_rebuild.FALLBACK_REASONS[1]
    "start_score": "the start's score is not finite",
    "start_miss": "the start check missed",                           # board_rebuild.FALLBACK_REASONS[2], after a rerun
    "time_effects": "time effects are on in the answer",
    "tame_replay": "the search's record does not replay for the trim-back",                      # brd-tame (0.7.140)
    "tame_reference": "the answer did not render back within the start tolerance (twice)",
    "tame_level": "the trimmed preset cannot reach brd-model's level with the output gain",
}
TAME_FALLBACKS = ("tame_replay", "tame_reference", "tame_level")   # added at 0.7.140, after the sealed declarations

FILES = {"window": "window.npz", "window_json": "window.json", "preset": "preset.json", "rebuilt": "rebuilt.npy",
         "rebuild": "rebuild.json", "carrier": "carrier.npy", "carrier_json": "carrier.json", "start": "start.json",
         "search": "search.json", "rerun": "search-rerun.json", "route": "route.json"}


# --- the pure parts -----------------------------------------------------------------------------------------------------

def route_decision(cls, version, delay_reader=False, route="auto"):
    """(Pure.) The route before any stage (A5): -> (route, reason code or None). `route`: auto (by `ROUTES`), model
    (forced) or rebuild (asked; still only on the heard version, without the delay reader)."""
    if route not in ROUTE_CHOICES:
        raise ValueError(f"route must be one of {ROUTE_CHOICES}, not {route!r}")
    if cls not in ROUTES:
        raise ValueError(f"class must be one of {sorted(ROUTES)}, not {cls!r}")
    if route == "model":
        return "model", "forced"
    if route == "auto" and ROUTES[cls] == "model":
        return "model", "class"
    if version != HEARD_VERSION:
        return "model", "version"
    if delay_reader:
        return "model", "delay_reader"
    return "rebuild", None


def reason_text(code):
    """(Pure.) A reason code's words."""
    return NOT_ROUTED.get(code) or FALLBACKS.get(code) or code


def level_note(level):
    """(Pure.) What the route line adds for the output level: nothing unless the clamp bound, else the gain it stopped
    at and the shortfall in dB ("+N dB short" at the top, still quieter; "N dB too loud" at the bottom) (`scripts/model_preset.level_note`'s words; a test holds them equal)."""
    short = (level or {}).get("shortfall") or 0.0
    if not short:
        return ""
    if short < 0:                                   # clamped at the bottom: it plays louder than the rule wants
        return f"; output gain clamped at {level['to']:+.1f} dB, {-short:.1f} dB too loud"
    return f"; output gain clamped at {level['to']:+.1f} dB, {short:+.1f} dB short"


def route_line(route, cls, code=None, level=None):
    """(Pure.) The line printed for the user: which route made the preset, and why; on the rebuild route, a clamped
    output gain's shortfall (`level_note`)."""
    if route == "rebuild":
        return f"Route: rebuild and search ({cls})" + level_note(level)
    if code is None or code == "class":
        return f"Route: the model ({cls})"
    if code in FALLBACKS:
        return f"Route: the model (fallback: {FALLBACKS[code]})"
    return f"Route: the model ({reason_text(code)})"


def effect_on(v):
    """(Pure.) A stored switch value read as on."""
    return str(v).strip().lower() in ("true", "1", "1.0", "on")


def reset_inert_effects(answer, model):
    """(Pure.) A8: the answer's settings with every key of each time effect that is off in the answer set to brd-model's
    value (the effect's module keys; the doubler's `parameters/doubler*`). Parameters only: an effect's on/off switch
    (every `TIME_EFFECT_KEYS` key) is never changed, so the reset can never switch on an effect the heard preset had
    off (the review's U1-1). -> (settings, [keys changed])."""
    out, changed = dict(answer), []
    for active, prefixes in TIME_EFFECT_KEYS.items():
        if effect_on(answer.get(active)):
            continue
        for k in sorted(answer):
            if k in TIME_EFFECT_KEYS:
                continue
            if k.startswith(prefixes) and k in model and answer[k] != model[k]:
                out[k] = model[k]
                changed.append(k)
    return out, changed


def preset_sha(doc):
    """sha256 of a board preset's canonical bytes (`board.preset_bytes`)."""
    from learn import board as B

    return hashlib.sha256(B.preset_bytes(doc)).hexdigest()


def board_doc(select, settings):
    """A board preset (`board.preset_doc`)."""
    from learn import board as B

    return B.preset_doc(select, settings)


def route_doc(route, cls, model_pre, code=None, answer=None, extra=None):
    """(Pure.) route.json's body: the interface U3 reads ({schema, route, cls, fallback, amp, select, settings, renders,
    lag_estimate, hashes}, plus the reason and the line). `model_pre`: brd-model's preset.json; `answer`: the search's
    product (settings, renders, lag_estimate, hashes) on the rebuild route."""
    extra = dict(extra or {})
    level = None
    if route == "rebuild":
        body = {"amp": model_pre["amp"], "select": int(answer["select"]), "settings": answer["settings"],
                "renders": answer["renders"], "lag_estimate": answer.get("lag_estimate"),
                "hashes": answer.get("hashes") or {}}
        if answer.get("output_gain") is not None:
            level = body["output_gain"] = answer["output_gain"]
        fallback = None
    else:
        body = {"amp": model_pre["amp"], "select": int(model_pre["select"]), "settings": dict(model_pre["settings"]),
                "renders": int(extra.pop("renders", 0) or 0), "lag_estimate": None, "hashes": extra.pop("hashes", {})}
        fallback = reason_text(code) if code in FALLBACKS else None
    return {"schema": SCHEMA, "route": route, "cls": cls, "fallback": fallback, "reason": code,
            "line": route_line(route, cls, code, level), **body, **extra, "time": time.strftime("%Y-%m-%d %H:%M:%S")}


# --- files --------------------------------------------------------------------------------------------------------------

def _p(d, name):
    return pathlib.Path(d) / FILES[name]


def _read(p):
    p = pathlib.Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def _save_once(p, obj):
    p = pathlib.Path(p)
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    tmp = p.with_suffix(p.suffix + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=float) + "\n")
    tmp.replace(p)
    return obj


def file_sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def model_preset(d):
    """brd-model's preset.json (from product_path pick), refused if missing."""
    pre = _read(_p(d, "preset"))
    if pre is None:
        raise SystemExit(f"{_p(d, 'preset')}: no brd-model preset (run product_path's stages first)")
    return pre


def window_version(d):
    w = _read(_p(d, "window_json"))
    if w is None:
        raise SystemExit(f"{_p(d, 'window_json')}: no window (product_path separate first)")
    return w.get("version", HEARD_VERSION)


def stem_of(d):
    import numpy as np

    return np.asarray(np.load(_p(d, "window"))["stem"], np.float64)


def stem_rms_db(d):
    """The window's stem rms in dBFS (`board_rebuild2_run.stem_rms_db`, brdd-1's no-rebuild measure)."""
    from learn import board_rebuild2_run as P2

    return P2.stem_rms_db(stem_of(d))


def model_doc(pre):
    """brd-model's board preset with its amp (`board_rebuild2_run.model_doc`, brda-1's start)."""
    from learn import board_rebuild2_run as P2

    return P2.model_doc(pre)


# --- the rebuild (the demucs venv, CPU) ---------------------------------------------------------------------------------

def do_rebuild(d, data=None, recipe=None):
    """DIR/rebuilt.npy and DIR/rebuild.json, once. A failure is recorded as a fallback reason (no DI), never raised.
    `recipe(fold, stem)`: injected by tests; default `board_rebuild_run.torch_recipe(data)` after the pins are checked.
    -> rebuild.json's body."""
    import numpy as np

    from learn import board_rebuild as RB
    from learn import board_rebuild_run as R
    from learn import scratch_search as SS

    d = pathlib.Path(d)
    out = _p(d, "rebuild")
    if out.exists():
        return _read(out)
    stem = stem_of(d)
    base = {"schema": SCHEMA_REBUILD, "fold": FOLD, "net_sha256": RB.NETS[FOLD], "average_sha256": RB.AVERAGE_SHA,
            "stem_sha256": SS.npy_sha(stem), "recipe": RB.RECIPE_RULE}
    if recipe is None:
        if os.environ.get("OMP_NUM_THREADS") != OMP_THREADS:
            raise SystemExit(f"rebuild runs with OMP_NUM_THREADS={OMP_THREADS} (got {os.environ.get('OMP_NUM_THREADS')!r})")
        try:
            R.net_checked(FOLD, data)
            R.average_checked(data)
        except SystemExit as e:
            return _save_once(out, {**base, "fallback": "assets", "why": str(e)})
        recipe = R.torch_recipe(data)
    t0 = time.time()
    x = np.asarray(recipe(FOLD, stem), np.float64)
    if len(x) != len(stem) or not np.isfinite(x).all():
        return _save_once(out, {**base, "fallback": "rebuild", "why": f"{len(x)} samples, finite "
                                                                      f"{bool(np.isfinite(x).all())}"})
    np.save(_p(d, "rebuilt"), x)
    return _save_once(out, {**base, "fallback": None, "di_sha256": file_sha(_p(d, "rebuilt")),
                            "seconds": round(time.time() - t0, 3),
                            "versions": getattr(recipe, "versions", None), "time": time.strftime("%Y-%m-%d %H:%M:%S")})


# --- the carrier (zero renders) -----------------------------------------------------------------------------------------

def average_refusal(path=None):
    """A4: why the average `song_bank.measure` reads (`confirm_run.AVERAGE`) is not the pinned one, or None."""
    from learn import board_rebuild as RB

    if path is None:
        from learn import confirm_run as CR

        path = CR.AVERAGE
    p = pathlib.Path(path)
    if not p.exists():
        return f"{p.name} is missing"
    if file_sha(p) != RB.AVERAGE_SHA:
        return f"{p.name} is not the pinned average ({RB.AVERAGE_SHA[:12]})"
    return None


def levelling_refusal(cj, levelling):
    """(Pure.) Why an existing carrier.json was made with another levelling than the one asked for, or None (a
    carrier.json without the field was made by 0.7.132's clean route: "rule")."""
    have = (cj or {}).get("levelling", "rule")
    if have != levelling:
        return f"carrier.json was levelled {have!r}, this route levels {levelling!r}: another route's folder"
    return None


def lufs_carrier_checks(x, gin, placement=None):
    """brd-dyn's carrier check (brdd-1's `PageDyn.carrier_checks` with ENVELOPE): `board_dyn.carrier_check(x, gin,
    "lufs")`."""
    from learn import board_dyn as D

    return D.carrier_check(x, gin, "lufs", placement=placement)


def near_silent_warning(stem_rms_db, floor=None):
    """(Pure.) The near-silent stem's warning, or None: only under `board_rebuild2.NO_REBUILD_STEM_DB` (-50 dB)."""
    if floor is None:
        from learn import board_rebuild2 as R2

        floor = R2.NO_REBUILD_STEM_DB
    if isinstance(stem_rms_db, (int, float)) and not math.isnan(stem_rms_db) and stem_rms_db < floor:
        return NEAR_SILENT_WARNING.format(db=stem_rms_db, floor=floor)
    return None


def do_carrier(d, carrier_checks=None, average_path=None, levelling="rule", placement=None):
    """DIR/carrier.npy and DIR/carrier.json, once (zero renders): `silence_plus` on the DI and the stem, then the carrier
    check of `levelling` (`LEVELLING`): "rule" `board_build.carrier_checks` after the average's pin (A4), "lufs"
    `board_dyn.carrier_check(..., "lufs")` with no average read. `placement`: the reading of the DI's place
    (`carrier_placement`, None: PHASE; ENVELOPE only to replay a run sealed under it). An existing carrier.json of
    another levelling is refused; one of another reading stands. -> carrier.json's body (`fallback` a reason code or
    None)."""
    import numpy as np

    from learn import board_rebuild_run as R
    from learn import carrier_placement as CP
    from learn import scratch_search as SS

    if levelling not in ("rule", "lufs"):
        raise SystemExit(f"no levelling {levelling!r}")
    d = pathlib.Path(d)
    out = _p(d, "carrier_json")
    if out.exists():
        old = _read(out)
        why = levelling_refusal(old, levelling)
        if why:
            raise SystemExit(f"{out}: {why}")
        return old
    rb = _read(_p(d, "rebuild"))
    if rb is None:
        raise SystemExit(f"{_p(d, 'rebuild')}: no rebuild (`rebuild` first)")
    base = {"schema": SCHEMA_CARRIER, "rebuild_sha256": file_sha(_p(d, "rebuild")), "levelling": levelling}
    if rb.get("fallback"):
        return _save_once(out, {**base, "fallback": rb["fallback"], "carrier_sha256": None})
    if file_sha(_p(d, "rebuilt")) != rb["di_sha256"]:
        raise SystemExit(f"{_p(d, 'rebuilt')} is not the DI rebuild.json names")
    if levelling == "rule":
        why = average_refusal(average_path)
        if why:
            return _save_once(out, {**base, "fallback": "average", "why": why, "carrier_sha256": None})
    stem = stem_of(d)
    if SS.npy_sha(stem) != rb["stem_sha256"]:
        raise SystemExit("the window's stem is not the one rebuilt")
    di, gin = R.silence_plus(np.load(_p(d, "rebuilt"))), R.silence_plus(stem)
    if carrier_checks is not None:
        car, chk = carrier_checks(di, gin)
    elif levelling == "lufs":
        car, chk = lufs_carrier_checks(di, gin, placement=placement)
    else:
        from learn import board_build as BB

        car, chk = BB.carrier_checks(di, gin, placement=placement)
    check = {**{k: chk.get(k) for k in ("why", "finite", "samples", "activity", "placement_ms")}, **CP.fields(chk)}
    if car is None:
        return _save_once(out, {**base, "fallback": "carrier", "check": check, "carrier_sha256": None})
    car = np.asarray(car, np.float32)
    np.save(_p(d, "carrier"), car)
    sha = SS.npy_sha(np.load(_p(d, "carrier")))
    if sha != SS.npy_sha(car):
        raise SystemExit("the stored carrier is not the checked one")
    return _save_once(out, {**base, "fallback": None, "check": check, "carrier_sha256": sha})


# --- the search (renders) -----------------------------------------------------------------------------------------------

class _Ctx:
    """What `board_rebuild_run.start_reference` reads of a context: the renderer factory. No ledger, no git."""

    def __init__(self, make, data=None):
        self._make, self.data = make, data

    def renderer(self):
        return self._make


def default_renderer():
    from learn import cc_build as CB

    return CB.new_renderer


def default_lists():
    from learn import full_controls_c1b as C

    return C.mic_lists()


def search_inputs(d):
    """(part, carrier float32, the stem blanked outside half A, brd-model's board doc, the stem, its why) from DIR's
    files, every hash checked against carrier.json. `why` is a fallback code (a blank search half) or None."""
    import numpy as np

    from learn import board_ceil as BCE
    from learn import scratch_search as SS

    cj = _read(_p(d, "carrier_json"))
    x32 = np.load(_p(d, "carrier")).astype(np.float32)
    if SS.npy_sha(x32) != cj["carrier_sha256"]:
        raise SystemExit("the carrier is not the one carrier.json names")
    stem = stem_of(d)
    ref = BCE.blank_truth(stem)
    doc = model_doc(model_preset(d))
    part = {"pkey": pathlib.Path(d).name, "amp": doc["amp"], "select": doc["select"]}
    return part, x32, ref, doc, stem, ("reference" if BCE.blank_refusal(ref) else None)


def run_stage(d, part, x32, ref, start, stem, make, lists, log, out):
    """One search (brda-1's `search_song`'s calls): the J0 judge, the start reference (2 renders, kept in start.json),
    then `board_search_run.stage` with brda-1's arguments. The record is written once to `out`. -> the record."""
    from learn import board_rebuild as RB
    from learn import board_rebuild_run as R
    from learn import board_search_run as BSR
    from learn import scratch_search as SS

    rec_old = _read(out)
    if rec_old is not None:
        return rec_old
    judge = BSR.j0_judge(x32, ref, RB.LAG, search_half())
    key = {"sha256": hashlib.sha256((SS.npy_sha(x32) + preset_sha(board_doc(part["select"], {
        "/".join(k): v for k, v in start.items()}))).encode()).hexdigest()}
    sref, used, lag = R.start_reference(_Ctx(make), part["pkey"], key, part, x32, judge, start, stem,
                                        path=_p(d, "start"))
    base = {"carrier_sha256": SS.npy_sha(x32), "lag": RB.LAG, "start_renders": used, "lag_estimate": lag,
            "lag_flagged": RB.lag_flag(lag)}
    if not (isinstance(sref, (int, float)) and math.isfinite(sref)):
        return _save_once(out, {**base, "refused": {"start_score": sref}, "renders": 0})
    rec = BSR.stage(part, x32, judge, make, lists, start, sref, SS.START_TOL, log=log, budget=SS.BUDGET)
    return _save_once(out, {**base, **rec})


def search_half():
    from learn import board as B

    return B.SEARCH_HALF


def refusal_code(rec):
    """(Pure.) A search record's fallback code, or None when it searched."""
    ref = (rec or {}).get("refused") or {}
    if not ref:
        return None
    if "start_changes_what_sounds" in ref:
        return "start_forms"
    if "start_score" in ref:
        return "start_score"
    if "start" in ref:
        return "start_miss"
    raise SystemExit(f"an unknown refusal {sorted(ref)}")


def render_path_id():
    from learn import board as B

    return B.render_path_id(B.RENDER_PATH)


# --- the output level (B1, 0.7.139) and brd-tame's steps (0.7.140) -------------------------------------------------------

def shipped_settings(settings, model, cls):
    """(Pure.) route.json's settings as `scripts/model_preset.canonical_gate` writes them: every `GATE_KEYS` key
    brd-model's where `GATE_FROM[cls]` is "model"; nothing else changes."""
    out = dict(settings)
    if GATE_FROM[cls] == "model":
        for k in GATE_KEYS:
            if k in model:
                out[k] = model[k]
    return out


def shipped(answer, pre):
    """(Pure.) The searched answer as the product ships it: `reset_inert_effects` against brd-model's settings, then
    brd-model's gate (`shipped_settings`); `board_tame_run.ship`'s form (a test holds them equal). -> (settings, [keys
    the inert reset changed])."""
    settings, changed = reset_inert_effects(answer, pre["settings"])
    return shipped_settings(settings, pre["settings"], pre["cls"]), changed


def level_record(g0, s_stock, ans_stock):
    """(Pure but for loudness_step's import.) The F84 rule (`loudness_step.matched_gain`): the output gain that brings
    the preset to S's LUFS on the stock DIs, clamped to the plugin's range on its 0.1 dB grid. -> {"from", "to",
    "wanted", "shortfall" (dB the clamp left: 0 unless clamped; + means still too quiet), "range", "s_lufs", "lufs"}."""
    from learn import loudness_step as L

    gain, want, short = L.matched_gain(float(g0), list(s_stock), list(ans_stock))
    return {"from": float(g0), "to": gain, "wanted": want, "shortfall": short, "range": list(L.RANGE),
            "s_lufs": list(s_stock), "lufs": list(ans_stock)}


SILENT_LUFS = -70.0                  # song_aug.lufs's floor: a silent or failed render reads at or under it


def silent_refusal(lufs, floor=SILENT_LUFS):
    """(Pure.) Why the stock renders cannot set a level (any LUFS not finite or at or under the floor: a silent or
    failed render, which would push the gain to the clamp), or None (the review of #722, note 1)."""
    bad = [i for i, v in enumerate(lufs) if not (isinstance(v, (int, float)) and math.isfinite(v) and v > floor)]
    if bad:
        return (f"the output level's stock render(s) {bad} read {[lufs[i] for i in bad]} LUFS (at or under {floor:.0f}: "
                "silent or failed); the level step stops before route.json, rerun to try again")
    return None


def output_record(own, s_stock):
    """(Pure but for loudness_step's import.) The output level's record from the last stock-DI measurement of the
    trimmed preset (`board_tame_run.loudness`'s dict): `level_record` on its gain and LUFS, the stock DIs' names and
    the renders. Refuses (SystemExit) when the measurement and the rule disagree on the gain."""
    rec = {**level_record(own["from"], s_stock, own["lufs"]), "stock": list(own["stock"]), "renders": own["renders"]}
    if rec["to"] != own["to"]:
        raise SystemExit(f"the output level's gain {rec['to']} is not the trim's {own['to']}")
    return rec


def tame(rec, pre, x32, ref, make, lists, log=print):
    """brd-tame's steps on a search record (`board_tame_run.trim_song`'s, at `board_tame.EPS`): brd-model's level,
    the reference, the trim-back with the level condition, the inert tidy, the fresh final, then the output level.
    -> {"settings": the preset with its output gain, or None; "fallback": a `FALLBACKS` code or None; "level": the
    output level's record (`output_record`) or None; "record": route.json's `tame`; "renders"}. A silent or failed
    stock render stops the stage (SystemExit, `silent_refusal`)."""
    from learn import board as B
    from learn import board_rebuild as RB
    from learn import board_search_run as BSR
    from learn import board_tame as T
    from learn import board_tame_run as TR
    from learn import scratch_search as SS

    amp, cls = pre["amp"], pre["cls"]
    answer = rec["answer"]["settings"]
    sel = rec["answer"]["select"]
    ship, _ = shipped(answer, pre)
    start, specs, bound = rec["start_settings"], rec["searched_dims"], rec["step1"]["bound"]
    body = {"eps": T.EPS, "reference": None, "model_level": None, "passes": [], "kept": None, "renders": 0}

    def out(settings=None, fallback=None, level=None):
        return {"settings": settings, "fallback": fallback, "level": level, "record": body, "renders": body["renders"]}
    try:
        rp = T.replay(rec, lists)
    except T.ReplayMismatch as e:
        body.update(kept="fallback", replay_error=str(e))
        return out(fallback="tame_replay")
    body["replay"] = {"answer_matches": rp["answer_matches"], "path_states": len(rp["path"])}
    judge = BSR.j0_judge(x32, ref, RB.LAG, B.SEARCH_HALF)
    canon = TR.canon_of(amp)
    model_level = TR.loudness(make, pre["select"], pre["settings"], amp, cls)
    body["renders"] += model_level["renders"]
    body["model_level"] = model_level
    why = silent_refusal(model_level["lufs"])
    if why:
        raise SystemExit(f"brd-model's level: {why}")
    cache = None
    for attempt in range(1 + TR.REFERENCE_RERUNS):
        ev = TR.Evaluator(make, x32, sel, judge, canon, answer, cache={})
        try:
            e = ev(answer)
        finally:
            body["renders"] += ev.renders
            ev.close()
        miss = abs(T.loss(e["value"], rec["final_fresh"]["value"]))
        body["reference"] = {"value": e["value"], "stored": rec["final_fresh"]["value"], "ln": miss, "attempt": attempt}
        if miss <= SS.START_TOL:
            cache = ev.cache
            break
    if cache is None:
        body["kept"] = "fallback"
        return out(fallback="tame_reference")
    r = TR.trim_rung(make, x32, sel, judge, canon, answer, cache, ship, start, specs, rp["path_values"], T.EPS, bound,
                     model_level, amp, cls)
    body["renders"] += r["renders"]
    body.update(passes=r["passes"], kept=r["kept"])
    for p in r["passes"]:
        why = silent_refusal((p.get("level") or {}).get("lufs") or [])
        if p.get("level") is not None and why:
            raise SystemExit(why)
    if r["result"] is None:
        return out(fallback="tame_level")
    own = r["passes"][-1]["level"]
    level = output_record(own, TR.s_table()[amp][cls])
    body["preset_sha256"] = preset_sha(board_doc(sel, r["result"]))
    log(f"TAME: {len(r['passes'][-1]['trim']['steps'])} step(s) back of {len(r['passes'][-1]['trim']['moved'])} moved; "
        f"kept {r['kept']}; output gain {level['from']:+.1f} -> {level['to']:+.1f} dB; {body['renders']} renders")
    return out(settings=r["result"], level=level)


def do_search(d, route="auto", delay_reader=False, data=None, make=None, lists=None, log=print,
              carrier_checks=None, average_path=None):
    """The search stage, ending in DIR/route.json (written once; an existing one is returned). Decides the route (A5),
    runs the carrier, the search (a technical start miss rerun once), and falls back to brd-model's preset with a
    named reason on every declared failure. -> route.json's body."""
    d = pathlib.Path(d)
    old = _read(_p(d, "route"))
    if old is not None:
        return old
    pre = model_preset(d)
    cls = pre.get("cls")
    chosen, code = route_decision(cls, window_version(d), delay_reader, route)
    rms = stem_rms_db(d)
    seen = {"stem_rms_db": rms, "warning": near_silent_warning(rms)}
    if chosen == "model":
        return _save_once(_p(d, "route"), route_doc("model", cls, pre, code, extra={
            "render_path": None, "entry": MODEL_ENTRY, "levelling": None, **seen}))
    levelling = LEVELLING[cls]
    model_route = {"entry": MODEL_ENTRY, "levelling": levelling, **seen}       # a fallback: brd-model's preset
    rb = _read(_p(d, "rebuild"))
    if rb is None:
        raise SystemExit(f"{_p(d, 'rebuild')}: no rebuild (`rebuild` first)")
    cj = do_carrier(d, carrier_checks=carrier_checks, average_path=average_path, levelling=levelling)
    hashes = {"stem": rb.get("stem_sha256"), "di": rb.get("di_sha256"), "carrier": cj.get("carrier_sha256"),
              "net": rb.get("net_sha256"), "average": rb.get("average_sha256")}
    if cj.get("fallback"):
        return _save_once(_p(d, "route"), route_doc("model", cls, pre, cj["fallback"], extra={
            "hashes": hashes, "render_path": None, "placement_ms": (cj.get("check") or {}).get("placement_ms"),
            **model_route}))
    part, x32, ref, doc, stem, why = search_inputs(d)
    hashes["start"] = preset_sha(doc)
    if why:
        return _save_once(_p(d, "route"), route_doc("model", cls, pre, why, extra={"hashes": hashes,
                                                                                 "render_path": None, **model_route}))
    from learn import board_search_run as BSR

    form, start, bad = BSR.choose_start(doc["settings"], part["amp"])
    if form is None:
        return _save_once(_p(d, "route"), route_doc("model", cls, pre, "start_forms",
                                                    extra={"hashes": hashes, "start_form_changes": bad,
                                                           "render_path": None, **model_route}))
    make = make or default_renderer()
    lists = lists if lists is not None else default_lists()
    rec = run_stage(d, part, x32, ref, start, stem, make, lists, log, _p(d, "search"))
    renders = int(rec.get("renders") or 0) + int(rec.get("start_renders") or 0)
    code = refusal_code(rec)
    if code == "start_miss":                                     # technical: rerun once (board_rebuild_run.TECHNICAL)
        rec = run_stage(d, part, x32, ref, start, stem, make, lists, log, _p(d, "rerun"))
        renders += int(rec.get("renders") or 0)
        code = refusal_code(rec)
    rp = render_path_id()
    if code:
        return _save_once(_p(d, "route"), route_doc("model", cls, pre, code, extra={
            "hashes": hashes, "renders": renders, "render_path": rp, **model_route}))
    from learn import board as B

    ans = board_doc(rec["answer"]["select"], rec["answer"]["settings"])
    if B.time_effects_on(ans["settings"]):
        return _save_once(_p(d, "route"), route_doc("model", cls, pre, "time_effects", extra={
            "hashes": hashes, "renders": renders, "render_path": rp, **model_route}))
    _, changed = reset_inert_effects(ans["settings"], doc["settings"])
    hashes["answer"] = preset_sha(ans)
    tm = tame(rec, pre, x32, ref, make, lists, log)        # brd-tame (0.7.140): the trim-back, then the output level
    if tm["fallback"]:
        return _save_once(_p(d, "route"), route_doc("model", cls, pre, tm["fallback"], extra={
            "hashes": hashes, "renders": renders, "render_path": rp, "tame": tm["record"], **model_route}))
    answer = {"select": ans["select"], "settings": tm["settings"], "renders": renders,
              "lag_estimate": rec.get("lag_estimate"), "hashes": hashes, "output_gain": tm["level"]}
    return _save_once(_p(d, "route"), route_doc("rebuild", cls, pre, answer=answer, extra={
        "answer_sha256": hashes["answer"], "start_sha256": hashes["start"], "start_form": form,
        "inert_reset": changed, "final_value": (rec.get("final_fresh") or {}).get("value"),
        "search_fallback": rec.get("fallback"), "render_path": rp, "entry": ENTRIES[cls], "levelling": levelling,
        "tame": tm["record"], **seen}))


# --- the command line ---------------------------------------------------------------------------------------------------

def cmd_rebuild(a):
    pre = _read(_p(a.dir, "preset"))                 # absent when the rebuild runs before the model path's pick
    chosen, code = route_decision((pre or {}).get("cls", "clean"), window_version(a.dir), a.delay_reader, a.route)
    if chosen == "model":
        print(f"REBUILD: skipped ({reason_text(code)})")
        return
    rb = do_rebuild(a.dir, a.data_dir)
    print(f"REBUILD: {'fallback: ' + reason_text(rb['fallback']) if rb.get('fallback') else 'done'}")


def cmd_search(a):
    r = do_search(a.dir, route=a.route, delay_reader=a.delay_reader, data=a.data_dir,
                  log=lambda m: print(m, flush=True))
    if r.get("warning"):
        print(f"warning: {r['warning']}", file=sys.stderr, flush=True)
    print(r["line"])


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.product_rebuild", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("rebuild", cmd_rebuild), ("search", cmd_search)):
        p = sub.add_parser(name)
        p.add_argument("dir", type=pathlib.Path)
        p.add_argument("--route", choices=ROUTE_CHOICES, default="auto")
        p.add_argument("--delay-reader", action="store_true")
        p.add_argument("--data-dir", default=None)
        p.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
