#!/usr/bin/env python3
"""Phase 2 of the product's move to the X editions (docs/masx-only-plan.md; ledger `phase_masx_product_checks`).

Each check's measure and rule are coded here, and tested on synthetic arrays, before any of them renders:

    .venv/bin/python research/masx_checks.py rules                       # the declared rows and codes, no render
    .venv/bin/python research/masx_checks.py run --out ~/ndsp-presets/runs/masx-checks \\
        --learn-worktree WORKTREE_AT_85fdbf41 [--rows morgan-parity,bit-identity,...]
    .venv/bin/python research/masx_checks.py decide --out ~/ndsp-presets/runs/masx-checks

`run` renders the rows in their declared order, one plugin process at a time, and writes each row's raw measures and
its decision to OUT/<row>.json; a row whose rule says "stop" ends the run there. `decide` re-applies every rule to the
stored measures and prints the outcomes. The renders read factory presets from the installed plugins' own folders and
write only under OUT (never into the repository), except `eq-basis`, which measures straight into
packs/morgan/eq_basis.json, the file it decides on (moved out to OUT when it does not load).

Rows, in the order they run (the amendments are the plan's v2 re-check, binding):

- `morgan-parity` (6 renders): the three dry clean baselines through the product's listening path (a fresh process),
  on Morgan Amps Suite X and on the original (a check-only triple override, `_OriginalMorgan`, which renders with no
  changed-state warm-up, as the original always rendered and as ML's anchor compared it). Relative difference of X
  from the original from 0.25 s on (amendment 1, below; the whole-render value is recorded beside it); worse than
  -40 dB on any: stop and report.
- `bit-identity` (12 renders, amendment 1): the product renderer against learn's `EditionRenderer` at 85fdbf41, built
  with the same kwargs (pack, isolate, amplitude, settle_ms, warmup_s, process_policy), run from a separate worktree
  of that commit, on the same DI bytes: two presets, each in a new process, as a changed state and as a same-state
  repeat (the branch with no warm-up). Not bit-identical: stop and report.
- `warmup-tail` (4 renders, amendment 2): one preset with its reverb on (a factory preset as installed), warm-up
  alone against a 1 s silent pre-roll plus warm-up, each as the listening page renders; the reference is the same
  state rendered after a same-state repeat in one process. The warm-up-alone render's first 0.5 s above -40 dB
  relative to the reference: the listening page takes a 1 s silent pre-roll on the X packs; if the pre-roll arm is
  above -40 dB too, the outcome says that fallback is adopted without evidence that it helps.
- `eq-basis` (69 renders): `scripts/measure_eq_basis.py --pack morgan`. It must load through `match.invert` for
  every amp; its measured floor above 0.23 dB goes into Morgan's `calibration.reused_instance_band_noise_db`; if it
  does not load, no basis ships.
- `model-path` (12 renders): declared, not run in this PR: it waits on the ML session's X recipe check.
- `tk-first` (1 render, 2 if the auto-isolate retry runs): Tone King X's first render in a fresh process. Silent
  after the retry: the listening page refuses Tone King X (generate and edit still ship) and no other Tone King row
  runs.
- `tk-arms` (16 renders, amendment 2; run before `tk-parity`, amendment 3): three arms, cheapest first: none, a 1 s
  changed-state warm-up, a 1.5 s silent pre-roll; on the two dry baselines. For each arm, two processes (one per
  order of the baselines): the first render's leading run of exact zeros (onset); the changed-state render's first
  0.5 s against the same arm's first render of that baseline in a new process (carry-over, amendment 2); and every
  render's output during the DI's exact-zero lead-in against its steady level (amendment 2). The cheapest arm with
  every onset at most 10 ms, every carry-over at most -40 dB and every lead-in at most -40 dB sets Tone King X's
  `change_warmup_s` and the page's pre-roll; if none passes, the listening page refuses Tone King X. The 4 renders of
  each baseline after a same-state repeat in one process (amendment 1's reference, which starts soft on X) are
  recorded beside, not ruled on.
- `tk-parity` (6 renders, amendment 3): the two dry baselines on Tone King X (the chosen arm; the pre-roll arm if
  none passed) and twice each on the original (its exact preset state, its own 1.5 s pre-roll). Level-matched
  third-octave mean difference, 80 Hz-8 kHz, X against the original, bounded by the original's own repeat spread
  in the same measure: within it on both, the baselines' evidence carries to X; else the skill says unconfirmed on X.
- `tk-repeat` (2 renders, amendment 4): the clean dry baseline twice in fresh processes on Tone King X. Bit-exact:
  `fresh_process_reproducible` true; else false, with `fresh_process_band_noise_db` the largest third-octave band
  difference measured by `analysis.features.third_octave_bands` (the bands and method of measure_eq_basis's repeat
  check, which is how the renderer's band-noise floor is read), never below 1e-6 dB.
- `tk-chorus` (2 renders): a 440 Hz sine through the clean dry baseline with the chorus on (mix 50), rate 90 and
  depth 20, then rate 20 and depth 90. The faster wobble with the key named rate high: the manifest stands; else
  report, and the recipes change in a follow-up.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
from typing import Dict, Iterable, List, Mapping, Optional, Sequence

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

SR = 48000
PHASE = "phase_masx_product_checks"
LEARN_COMMIT = "85fdbf41113bca7aa6f6966a89f63548e7270f38"
PRESETS = pathlib.Path("/Library/Audio/Presets/Neural DSP")
MORGAN_X = PRESETS / "Morgan Amps Suite X"
TONEKING_X = PRESETS / "Tone King Imperial MKII X"
TONEKING_ORIGINAL = PRESETS / "Tone King Imperial MKII"
DI = ROOT / "samples" / "riffs" / "chords.flac"      # a shipped CC BY riff, 10 s, 48 kHz mono
DISK_GUARD_GB = 15.0

# The declared bounds.
STOP_REL_DB = -40.0          # morgan-parity: worse (higher) than this on any baseline stops the run
# morgan-parity compares from here on (phase_masx_product_checks_amendment_1, the orchestrator's technical call after
# the first attempt stopped; its reason as corrected in phase_masx_product_checks_outcome.correction_to_amendment_1):
# two start effects of similar size sit in the first 0.25 s, the original's cold start (about 21 ms of exact zeros,
# full level by 60-100 ms) and X's warm-up tail. ML's anchor trimmed the same 0.25 s.
PARITY_START_S = 0.25
CARRY_REL_DB = -40.0         # warmup-tail and tk-arms: the first 0.5 s against the reference
CARRY_WINDOW_S = 0.5
ZERO_RUN_MS = 10.0           # tk-arms: the longest leading run of exact zeros allowed
LEAD_IN_REL_DB = -40.0       # tk-arms (amendment 2): output in the DI's exact-zero lead-in, against steady
STEADY_FROM_S = 0.5          # ... the steady level is the render's RMS from here to its end
REPEAT_FLOOR_MIN_DB = 1e-6  # tk-repeat: the smallest floor a non-bit-exact repeat records
BASIS_FLOOR_DB = 0.23        # eq-basis: the reused-instance band-noise floor the renderer assumes today
SILENCE_PEAK = 1e-6          # tk-first: render_listening_guitar.SILENCE_PEAK
BAND_LO_HZ, BAND_HI_HZ = 80.0, 8000.0
TONEKING_PREROLL_S = 1.5     # match.preroll.TONEKING_PREROLL_S, the original's
MORGAN_PAGE_PREROLL_S = 1.0  # warmup-tail's fallback for the X packs' listening page

# (arm, change_warmup_s, silent pre-roll s), cheapest first.
ARMS = (("none", 0.0, 0.0), ("warm", 1.0, 0.0), ("preroll", 0.0, 1.5))

# The dry baselines (skills/generate/SKILL.md step 4; learn.knob_ceiling.START["clean"]), by amp.
MORGAN_CLEAN = {"pr12": "Artists/Mark Johnston/Royally Ambient.xml",
                "sw50r": "Artists/Mark Johnston/Pedal Platform Clean.xml",
                "ac20": "Artists/Royce Whittaker/Low-Watt Americana.xml"}
MORGAN_REVERB = MORGAN_CLEAN["pr12"]                 # as installed: its reverb (and delay) on
TONEKING_BASELINES = {"clean": "Artists/Richard Henshall/Vintage Trem.xml",
                      "crunch": "Artists/Adam Christianson/Squishy Lead.xml"}
CHORUS_ARMS = (("rate-high", 90, 20), ("rate-low", 20, 90))   # (arm, chorusRate, chorusDepth), percent

ROW_ORDER = ("morgan-parity", "bit-identity", "warmup-tail", "eq-basis", "model-path",
             "tk-first", "tk-arms", "tk-parity", "tk-repeat", "tk-chorus")
RENDERS = {"morgan-parity": 6, "bit-identity": 12, "warmup-tail": 4, "eq-basis": 69, "model-path": 12,
           "tk-first": 1, "tk-arms": 16, "tk-parity": 6, "tk-repeat": 2, "tk-chorus": 2}
NOT_RUN = ("model-path",)

# Every outcome code, what it means and what it does. Mirrored in the ledger declaration (tested).
CODES = {
    "MQ-parity-holds": "morgan-parity: X within -40 dB of the original on all three baselines; go on",
    "MQ-parity-stop": "morgan-parity: X worse than -40 dB from the original on a baseline; stop and report",
    "MQ-same": "bit-identity: every product render equals learn's EditionRenderer's, bit for bit; go on",
    "MQ-differs-stop": "bit-identity: a render differs; stop and report",
    "MQ-tail-quiet": "warmup-tail: warm-up alone within -40 dB over the first 0.5 s; the page keeps no pre-roll",
    "MQ-tail-preroll": "warmup-tail: warm-up alone above -40 dB, the 1 s pre-roll arm within it; the listening "
                       "page takes a 1 s silent pre-roll on the X packs",
    "MQ-tail-unproven": "warmup-tail: both arms above -40 dB; the listening page takes the 1 s silent pre-roll on "
                        "the X packs as the declared fallback, adopted without evidence that it helps; report",
    "MQ-basis-ships": "eq-basis: loads through invert for every amp, floor at most 0.23 dB; the basis ships",
    "MQ-basis-floor": "eq-basis: loads, floor above 0.23 dB; the basis ships and the floor goes into Morgan's "
                      "calibration.reused_instance_band_noise_db",
    "MQ-basis-none": "eq-basis: does not load (or was not measured); no basis ships, inversion uses textbook curves",
    "MQ-model-waits": "model-path: not run in this PR; waits on the ML session's X recipe check",
    "MQ-tk-renders": "tk-first: Tone King X renders sound; the other Tone King rows run",
    "MQ-tk-silent": "tk-first: silent after the retry; the listening page refuses Tone King X, generate and edit "
                    "ship; no other Tone King row runs",
    "MQ-arm-none": "tk-arms: no warm-up and no pre-roll needed; change_warmup_s 0, page pre-roll 0",
    "MQ-arm-warm": "tk-arms: the 1 s warm-up passes; change_warmup_s 1, page pre-roll 0",
    "MQ-arm-preroll": "tk-arms: the 1.5 s silent pre-roll passes; change_warmup_s 0, page pre-roll 1.5 s",
    "MQ-arm-fails": "tk-arms: no arm passes; the listening page refuses Tone King X (generate and edit ship)",
    "MQ-tk-carries": "tk-parity: within the original's own repeat spread on both baselines; their evidence "
                     "carries to X",
    "MQ-tk-unconfirmed": "tk-parity: outside it on a baseline; the generate skill says the baselines are "
                         "unconfirmed on X",
    "MQ-repeat-exact": "tk-repeat: fresh processes bit-exact; fresh_process_reproducible true",
    "MQ-repeat-noise": "tk-repeat: not bit-exact; fresh_process_reproducible false, fresh_process_band_noise_db "
                       "the largest band difference measured (at least 1e-6 dB)",
    "MQ-chorus-labels": "tk-chorus: the wobble follows the key named rate; the manifest stands",
    "MQ-chorus-crossed": "tk-chorus: it follows the key named depth; report, the recipes change in a follow-up",
    "MQ-chorus-unread": "tk-chorus: no wobble read on an arm; report, nothing changes",
}


# --- measures (pure) -----------------------------------------------------------------------------------------------

def _np():
    import numpy as np

    return np


def _array(audio):
    np = _np()
    a = np.asarray(audio, dtype=np.float64)
    if a.ndim not in (1, 2):
        raise ValueError("audio must be (frames,) or (frames, channels)")
    return a


def _mono(audio):
    a = _array(audio)
    return a.mean(axis=1) if a.ndim == 2 else a


def _rms(a) -> float:
    np = _np()
    return float(np.sqrt(np.mean(np.square(a)))) if a.size else 0.0


def rel_diff_db(audio, reference, seconds: Optional[float] = None, sr: int = SR, start_s: float = 0.0) -> float:
    """20 log10(rms(audio - reference) / rms(reference)), from `start_s` over the next `seconds` (to the end, if
    None). -inf when equal."""
    a, ref = _array(audio), _array(reference)
    if a.shape[1:] != ref.shape[1:]:
        raise ValueError("the two renders have different channel counts")
    first = int(round(start_s * sr))
    a, ref = a[first:], ref[first:]
    n = min(len(a), len(ref))
    if seconds is not None:
        n = min(n, int(round(seconds * sr)))
    a, ref = a[:n], ref[:n]
    den = _rms(ref)
    if den == 0.0:
        raise ValueError("the reference is silent over the compared span")
    num = _rms(a - ref)
    return -math.inf if num == 0.0 else 20.0 * math.log10(num / den)


def leading_zero_ms(audio, sr: int = SR) -> float:
    """How long the render stays at exact zero on every channel before its first non-zero sample."""
    np = _np()
    a = _array(audio)
    live = np.abs(a) > 0.0 if a.ndim == 1 else np.any(np.abs(a) > 0.0, axis=1)
    first = int(np.argmax(live)) if live.any() else len(a)
    return 1000.0 * first / sr


def di_lead_frames(di) -> int:
    """How many exact-zero frames the DI starts with (the shipped riff: 961, 20 ms)."""
    np = _np()
    a = _array(di)
    live = np.abs(a) > 0.0 if a.ndim == 1 else np.any(np.abs(a) > 0.0, axis=1)
    return int(np.argmax(live)) if live.any() else len(a)


def lead_in_db(audio, lead_frames: int, sr: int = SR) -> float:
    """The render's RMS over the DI's exact-zero lead-in against its RMS from `STEADY_FROM_S` on, dB. A warmed X
    render starts with the tail of its warm-up there (the warm-up restarts the input with no reset); -inf when the
    lead-in is silent."""
    a = _array(audio)
    if lead_frames <= 0:
        raise ValueError("the DI has no exact-zero lead-in to read")
    steady = _rms(a[int(STEADY_FROM_S * sr):])
    if steady == 0.0:
        raise ValueError("the render is silent from its steady point on")
    lead = _rms(a[:lead_frames])
    return -math.inf if lead == 0.0 else 20.0 * math.log10(lead / steady)


def band_centres() -> List[float]:
    """Third-octave centres from 80 Hz to 8 kHz nominal (base 2, 1 kHz reference: 78.7 Hz to 8 kHz), 21 bands."""
    return [1000.0 * 2.0 ** (k / 3.0) for k in range(-11, 10)]


def third_octave_db(audio, sr: int = SR):
    """Band levels (dB) of the mono mix over the whole render, at `band_centres()`."""
    np = _np()
    x = _mono(audio)
    if not x.size:
        raise ValueError("an empty render has no spectrum")
    power = np.abs(np.fft.rfft(x)) ** 2
    freqs = np.fft.rfftfreq(len(x), 1.0 / sr)
    levels = []
    for fc in band_centres():
        mask = (freqs >= fc * 2 ** (-1 / 6)) & (freqs < fc * 2 ** (1 / 6))
        levels.append(10.0 * math.log10(float(power[mask].sum()) + 1e-30))
    return np.asarray(levels)


def level_matched_mean_diff_db(audio, reference, sr: int = SR) -> float:
    """Mean |band difference| after the mean band difference (the level) is taken out, 80 Hz-8 kHz."""
    np = _np()
    d = third_octave_db(audio, sr) - third_octave_db(reference, sr)
    return float(np.mean(np.abs(d - d.mean())))


def repeat_floor_db(audio, reference, sr: int = SR) -> float:
    """The largest |band difference| between two renders of one state, levels as rendered, by
    `analysis.features.third_octave_bands` on the channel mean: the bands and method of measure_eq_basis's repeat
    check, which sets the band-noise floors the renderer reports."""
    from analysis.features import third_octave_bands

    np = _np()
    a = third_octave_bands(_mono(audio), sr)
    b = third_octave_bands(_mono(reference), sr)
    if a["band_centres_hz"] != b["band_centres_hz"]:
        raise ValueError("the two renders gave different analysis bands")
    return float(np.max(np.abs(np.asarray(a["band_db"]) - np.asarray(b["band_db"]))))


def wobble_hz(audio, sr: int = SR, skip_s: float = 0.5, lo: float = 0.2, hi: float = 20.0,
              prominence: float = 4.0, min_depth: float = 0.005) -> Optional[float]:
    """The modulation rate (Hz) of a chorused sine: the peak of its amplitude envelope's spectrum in [lo, hi], or
    None (no wobble read) when the envelope barely moves (its standard deviation under `min_depth` of its mean) or
    that peak is less than `prominence` times the band's median."""
    np = _np()
    x = _mono(audio)[int(skip_s * sr):]
    if len(x) < sr:
        raise ValueError("at least 1 s past the skipped start is needed")
    spectrum = np.fft.fft(x)
    h = np.zeros(len(x))
    h[0] = 1.0
    if len(x) % 2 == 0:
        h[len(x) // 2] = 1.0
        h[1:len(x) // 2] = 2.0
    else:
        h[1:(len(x) + 1) // 2] = 2.0
    envelope = np.abs(np.fft.ifft(spectrum * h))
    step = sr // 1000
    frames = envelope[:len(envelope) // step * step].reshape(-1, step).mean(axis=1)
    level = float(frames.mean())
    if level <= 0.0 or float(frames.std()) < min_depth * level:
        return None
    frames = frames - level
    n = max(len(frames), 20000)                       # 0.05 Hz bins at 1 kHz
    power = np.abs(np.fft.rfft(frames * np.hanning(len(frames)), n)) ** 2
    freqs = np.fft.rfftfreq(n, 1.0 / 1000.0)
    band = (freqs >= lo) & (freqs <= hi)
    if not band.any():
        return None
    p, f = power[band], freqs[band]
    peak = int(np.argmax(p))
    median = float(np.median(p))
    if median > 0 and p[peak] < prominence * median:
        return None
    return float(f[peak])


# --- the rules (pure) ----------------------------------------------------------------------------------------------

def _row(code: str, **extra) -> Dict:
    if code not in CODES:
        raise KeyError(code)
    return {"code": code, "means": CODES[code], **extra}


def morgan_parity_rule(rel_db: Mapping[str, float]) -> Dict:
    """{baseline: X against the original, dB} -> MQ-parity-holds or MQ-parity-stop."""
    if not rel_db:
        raise ValueError("no baseline was measured")
    worst = max(rel_db, key=lambda k: rel_db[k])
    if rel_db[worst] > STOP_REL_DB:
        return _row("MQ-parity-stop", stop=True, worst=worst)
    return _row("MQ-parity-holds", stop=False, worst=worst)


def bit_identity_rule(pairs: Mapping[str, tuple]) -> Dict:
    """{render: (product audio, learn audio)} -> MQ-same, or MQ-differs-stop naming the renders that differ."""
    np = _np()
    if not pairs:
        raise ValueError("no render was compared")
    differ = sorted(name for name, (a, b) in pairs.items()
                    if np.asarray(a).shape != np.asarray(b).shape or not np.array_equal(a, b))
    if differ:
        return _row("MQ-differs-stop", stop=True, differ=differ)
    return _row("MQ-same", stop=False, differ=[])


def warmup_tail_rule(warm_alone_db: float, preroll_db: float) -> Dict:
    """The first 0.5 s against the reference, dB, for warm-up alone and for pre-roll plus warm-up."""
    preroll_passes = preroll_db <= CARRY_REL_DB
    if warm_alone_db <= CARRY_REL_DB:
        return _row("MQ-tail-quiet", stop=False, page_preroll_s=0.0, preroll_arm_db=preroll_db,
                    preroll_arm_passes=preroll_passes)
    return _row("MQ-tail-preroll" if preroll_passes else "MQ-tail-unproven", stop=False,
                page_preroll_s=MORGAN_PAGE_PREROLL_S, preroll_arm_db=preroll_db, preroll_arm_passes=preroll_passes)


def eq_basis_rule(loads: bool, floor_db: Optional[float]) -> Dict:
    """Whether the measured basis loads through invert for every amp, and its measured floor."""
    if not loads or floor_db is None:
        return _row("MQ-basis-none", stop=False, calibration={})
    if floor_db > BASIS_FLOOR_DB:
        return _row("MQ-basis-floor", stop=False,
                    calibration={"reused_instance_band_noise_db": round(float(floor_db), 6)})
    return _row("MQ-basis-ships", stop=False, calibration={})


def tk_first_rule(peak: float) -> Dict:
    if not peak >= SILENCE_PEAK:
        return _row("MQ-tk-silent", stop=False, skip_tone_king=True)
    return _row("MQ-tk-renders", stop=False, skip_tone_king=False)


def tk_arm_rule(results: Mapping[str, Mapping[str, Sequence[float]]]) -> Dict:
    """{arm: {"onset_ms", "carry_db", "lead_in_db": [...]}} -> the cheapest arm that passes on every render, or none.

    Amendment 2: `carry_db` is the changed-state render against the same arm's first render of that baseline in a
    new process (first 0.5 s), and `lead_in_db` (every render's output during the DI's exact-zero lead-in, against
    its steady level) must be at most -40 dB too."""
    for name, warm, preroll in ARMS:
        r = results[name]
        if "lead_in_db" not in r:
            raise ValueError(f"arm {name} was measured before amendment 2 (no lead-in)")
        if not r["onset_ms"] or not r["carry_db"] or not r["lead_in_db"]:
            raise ValueError(f"arm {name} has no measures")
        if (max(r["onset_ms"]) <= ZERO_RUN_MS and max(r["carry_db"]) <= CARRY_REL_DB
                and max(r["lead_in_db"]) <= LEAD_IN_REL_DB):
            return _row(f"MQ-arm-{name}", stop=False, arm=name,
                        calibration={"change_warmup_s": warm}, page_preroll_s=preroll)
    return _row("MQ-arm-fails", stop=False, arm=None, calibration={}, page_preroll_s=None)


def parity_arm(arm_rule: Mapping) -> str:
    """The arm `tk-parity` and the rows after it render with: the chosen one, else the pre-roll (amendment 3)."""
    return arm_rule.get("arm") or "preroll"


def tk_parity_rule(per_baseline: Mapping[str, Mapping[str, float]]) -> Dict:
    """{baseline: {"x_vs_original_db", "original_repeat_db"}}, the level-matched mean differences."""
    if not per_baseline:
        raise ValueError("no baseline was measured")
    outside = sorted(b for b, r in per_baseline.items() if r["x_vs_original_db"] > r["original_repeat_db"])
    if outside:
        return _row("MQ-tk-unconfirmed", stop=False, outside=outside)
    return _row("MQ-tk-carries", stop=False, outside=[])


def tk_repeat_rule(bit_exact: bool, max_band_db: float) -> Dict:
    if bit_exact:
        return _row("MQ-repeat-exact", stop=False, calibration={"fresh_process_reproducible": True})
    # Not bit-exact is a positive floor, however small: the renderer refuses a non-reproducible policy at 0.
    return _row("MQ-repeat-noise", stop=False, calibration={
        "fresh_process_reproducible": False,
        "fresh_process_band_noise_db": max(round(float(max_band_db), 6), REPEAT_FLOOR_MIN_DB)})


def tk_chorus_rule(rate_high_hz: Optional[float], rate_low_hz: Optional[float]) -> Dict:
    """The wobble with the key named rate at 90 (depth 20) against rate 20 (depth 90)."""
    if rate_high_hz is None or rate_low_hz is None or rate_high_hz == rate_low_hz:
        return _row("MQ-chorus-unread", stop=False)
    if rate_high_hz > rate_low_hz:
        return _row("MQ-chorus-labels", stop=False)
    return _row("MQ-chorus-crossed", stop=False)


def decide(row: str, measures: Mapping) -> Dict:
    """The declared rule for one row, applied to its stored measures."""
    np = _np()
    if row == "morgan-parity":
        return morgan_parity_rule(measures["rel_db"])
    if row == "bit-identity":
        return bit_identity_rule({k: (np.asarray(v[0]), np.asarray(v[1])) for k, v in measures["pairs"].items()})
    if row == "warmup-tail":
        return warmup_tail_rule(measures["warm_alone_db"], measures["preroll_db"])
    if row == "eq-basis":
        return eq_basis_rule(measures["loads"], measures.get("floor_db"))
    if row == "model-path":
        return _row("MQ-model-waits", stop=False)
    if row == "tk-first":
        return tk_first_rule(measures["peak"])
    if row == "tk-arms":
        return tk_arm_rule(measures["arms"])
    if row == "tk-parity":
        return tk_parity_rule(measures["baselines"])
    if row == "tk-repeat":
        return tk_repeat_rule(measures["bit_exact"], measures["max_band_db"])
    if row == "tk-chorus":
        return tk_chorus_rule(measures["rate_high_hz"], measures["rate_low_hz"])
    raise KeyError(row)


# --- the renders ---------------------------------------------------------------------------------------------------

def _di():
    import soundfile as sf

    np = _np()
    audio, rate = sf.read(str(DI), dtype="float32", always_2d=False)
    if rate != SR or audio.ndim != 1:
        raise SystemExit(f"{DI} must be {SR} Hz mono")
    return np.ascontiguousarray(audio)


def _sine(seconds: float = 6.0, hz: float = 440.0, amplitude: float = 0.1):
    np = _np()
    t = np.arange(int(seconds * SR)) / SR
    return (amplitude * np.sin(2 * np.pi * hz * t)).astype(np.float32)


def _apply(template: pathlib.Path, recipes: Iterable[str], out: pathlib.Path, spec=None) -> pathlib.Path:
    """A preset made with apply_spec (--strip-irs), as generate makes one."""
    cmd = [sys.executable, str(ROOT / "scripts" / "apply_spec.py"), "--template", str(template),
           "--out", str(out), "--strip-irs", "--force"]
    for r in recipes:
        cmd += ["--recipe", r]
    if spec is not None:
        spec_path = out.with_suffix(".spec.json")
        spec_path.write_text(json.dumps({"parameters": spec}))
        cmd += ["--spec", str(spec_path)]
    done = subprocess.run(cmd, capture_output=True, text=True)
    if done.returncode != 0:
        raise SystemExit(f"apply_spec failed on {template.name}:\n{done.stderr}")
    return out


def _settings(path: pathlib.Path, pack_id: str) -> Dict:
    from packs.loader import load_pack
    from render_listening_guitar import _settings_from_preset

    return _settings_from_preset(path, load_pack(pack_id), None, warnings=[])


def _original_morgan_class():
    """The product's renderer with the original Morgan's triple: a check-only override (morgan-parity)."""
    from match.renderer_au import AudioUnitRenderer

    class _OriginalMorgan(AudioUnitRenderer):
        def __init__(self, *args, **kw):
            super().__init__(*args, **kw)
            # The original settles within 0.5 s and always rendered unwarmed; ML's -42.6/-52.4 dB anchor compared X
            # against it that way.
            self.change_warmup_s = 0.0

        def _au_triple(self):
            return {"type": "aumf", "subtype": "NMAS", "manufacturer": "NDSP"}

    return _OriginalMorgan


def _render(renderer, di, settings, preroll_s: float = 0.0):
    """One render; a silent pre-roll is put in front and cut off."""
    from match.preroll import silent_preroll

    np = _np()
    padded, frames = silent_preroll(di, SR, preroll_s)
    audio = np.asarray(renderer.render(padded, settings).audio)
    return audio[frames:frames + len(di)]


def _save(out: pathlib.Path, name: str, audio) -> str:
    np = _np()
    path = out / "audio" / f"{name}.npy"
    path.parent.mkdir(parents=True, exist_ok=True)
    np.save(path, np.asarray(audio, dtype=np.float32))
    return str(path)


def _load(path: str):
    return _np().load(path)


def _fresh(pack_id: str, **kw):
    from match.renderer_au import AudioUnitRenderer

    return AudioUnitRenderer(pack_id, process_policy="fresh", **kw)


def _reuse(pack_id: str, **kw):
    from match.renderer_au import AudioUnitRenderer

    return AudioUnitRenderer(pack_id, process_policy="reuse", **kw)


def _one(make, di, settings, preroll_s=0.0):
    renderer = make()
    try:
        return _render(renderer, di, settings, preroll_s), renderer.metadata().as_dict(), list(renderer.warnings)
    finally:
        renderer.close()


def _morgan_presets(out: pathlib.Path) -> Dict[str, pathlib.Path]:
    made = {}
    for amp, rel in MORGAN_CLEAN.items():
        made[amp] = _apply(MORGAN_X / rel, [f"dry/{amp}"], out / "presets" / f"morgan-{amp}-dry.xml")
    return made


def _toneking_presets(out: pathlib.Path, folder: pathlib.Path, tag: str) -> Dict[str, pathlib.Path]:
    return {name: _apply(folder / rel, ["dry/toneking"], out / "presets" / f"{tag}-{name}-dry.xml")
            for name, rel in TONEKING_BASELINES.items()}


def run_morgan_parity(out, di, state):
    presets = _morgan_presets(out)
    rel, whole, files = {}, {}, {}
    for amp, path in presets.items():
        settings = _settings(path, "morgan")
        x, x_meta, _ = _one(lambda: _fresh("morgan"), di, settings)
        o, o_meta, _ = _one(lambda: _original_morgan_class()("morgan", process_policy="fresh"), di, settings)
        rel[amp] = rel_diff_db(x, o, start_s=PARITY_START_S)
        whole[amp] = rel_diff_db(x, o)
        files[amp] = {"x": _save(out, f"parity-{amp}-x", x), "original": _save(out, f"parity-{amp}-original", o),
                      "x_plugin": x_meta["plugin_version"], "original_plugin": o_meta["plugin_version"]}
    return {"rel_db": rel, "rel_db_whole": whole, "start_s": PARITY_START_S, "files": files}


LEARN_SNIPPET = r"""
import json, sys
import numpy as np
import soundfile as sf
sys.path.insert(0, ".")
from learn.morgan_edition import EditionRenderer
job = json.load(open(sys.argv[1]))
di = sf.read(job["di"], dtype="float32", always_2d=False)[0]
for steps in job["processes"]:
    r = EditionRenderer("morgan", edition_name="x", **job["kwargs"])
    try:
        for step in steps:
            np.save(step["out"], np.asarray(r.render(di, step["settings"]).audio, dtype=np.float32))
    finally:
        r.close()
"""


def _check_learn_worktree(path: pathlib.Path) -> pathlib.Path:
    path = path.expanduser().resolve()
    head = subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"], capture_output=True, text=True)
    if head.returncode != 0 or head.stdout.strip() != LEARN_COMMIT:
        raise SystemExit(f"--learn-worktree must be a checkout of {LEARN_COMMIT}")
    dirs = subprocess.run(["git", "-C", str(path), "rev-parse", "--git-dir", "--git-common-dir"],
                          capture_output=True, text=True).stdout.split()
    if len(dirs) != 2 or pathlib.Path(path, dirs[0]).resolve() == pathlib.Path(path, dirs[1]).resolve():
        raise SystemExit("--learn-worktree must be a separate worktree, never the main checkout (amendment 1)")
    if path == ROOT:
        raise SystemExit("--learn-worktree must not be this worktree")
    return path


def run_bit_identity(out, di, state):
    import soundfile as sf

    learn = _check_learn_worktree(pathlib.Path(state["learn_worktree"]))
    presets = _morgan_presets(out)
    first, second = (_settings(presets[a], "morgan") for a in ("pr12", "sw50r"))
    # The product renderer's kwargs: match_preset._renderer for Morgan (the path the basis and a search render on).
    kwargs = {"isolate": True, "amplitude": 1.0, "settle_ms": 0.0, "warmup_s": 0.0, "process_policy": "reuse"}
    # Each preset first in a new process (warmed), then as a changed state (warmed), then repeated (not warmed).
    processes = [[("p1-new", first), ("p2-changed", second), ("p2-same", second)],
                 [("p2-new", second), ("p1-changed", first), ("p1-same", first)]]
    di_path = out / "audio" / "di.wav"
    di_path.parent.mkdir(parents=True, exist_ok=True)
    sf.write(str(di_path), di, SR, subtype="FLOAT")
    same_di = _np().ascontiguousarray(sf.read(str(di_path), dtype="float32", always_2d=False)[0])
    product = {}
    for steps in processes:
        renderer = _reuse("morgan", **{k: v for k, v in kwargs.items() if k != "process_policy"})
        try:
            for name, settings in steps:
                product[name] = _save(out, f"bit-{name}-product",
                                      _np().asarray(renderer.render(same_di, settings).audio))
        finally:
            renderer.close()
    job = {"di": str(di_path), "kwargs": kwargs,
           "processes": [[{"out": str(out / "audio" / f"bit-{name}-learn.npy"), "settings": settings}
                          for name, settings in steps] for steps in processes]}
    job_path = out / "bit-identity-job.json"
    job_path.write_text(json.dumps(job))
    done = subprocess.run([sys.executable, "-c", LEARN_SNIPPET, str(job_path)], cwd=str(learn),
                          capture_output=True, text=True, env=dict(os.environ, PYTHONPATH=str(learn)))
    if done.returncode != 0:
        raise SystemExit(f"learn's EditionRenderer failed:\n{done.stderr[-4000:]}")
    pairs = {name: [product[name], str(out / "audio" / f"bit-{name}-learn.npy")] for steps in processes
             for name, _ in steps}
    return {"pairs_files": pairs, "kwargs": kwargs}


def run_warmup_tail(out, di, state):
    path = _apply(MORGAN_X / MORGAN_REVERB, [], out / "presets" / "morgan-reverb.xml",
                  spec=[{"module": "reverb", "key": "reverbActive", "value": True}])
    settings = _settings(path, "morgan")
    reference_r = _reuse("morgan")
    try:
        _render(reference_r, di, settings)                 # warmed: a new process
        reference = _render(reference_r, di, settings)     # the same state again: not warmed
    finally:
        reference_r.close()
    alone, _, _ = _one(lambda: _fresh("morgan"), di, settings)
    rolled, _, _ = _one(lambda: _fresh("morgan"), di, settings, preroll_s=MORGAN_PAGE_PREROLL_S)
    return {"warm_alone_db": rel_diff_db(alone, reference, CARRY_WINDOW_S),
            "preroll_db": rel_diff_db(rolled, reference, CARRY_WINDOW_S),
            "files": {"reference": _save(out, "tail-reference", reference), "alone": _save(out, "tail-alone", alone),
                      "preroll": _save(out, "tail-preroll", rolled)}}


def run_eq_basis(out, di, state):
    target = ROOT / "packs" / "morgan" / "eq_basis.json"
    if target.exists():
        raise SystemExit(f"{target} exists: this row measures a new one (U7 removed the stale file)")
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / "measure_eq_basis.py"), "--pack", "morgan"],
                          capture_output=True, text=True)
    (out / "eq-basis.log").write_text(done.stdout + done.stderr)
    if done.returncode != 0 or not target.exists():
        return {"loads": False, "floor_db": None, "error": done.stderr[-2000:]}
    loads, error = _basis_loads(target)
    floor = max(float(r["repeat_verification"]["max_band_difference_db"])
                for r in json.loads(target.read_text())["amps"].values())
    if not loads:
        shutil.move(str(target), str(out / "eq_basis.refused.json"))
    return {"loads": loads, "floor_db": floor, "error": error}


def _basis_loads(path: pathlib.Path):
    """Whether every amp's basis loads through match.invert and passes its provenance check against the renderer
    that inverts it (match_preset's Morgan renderer)."""
    from match import invert
    from match.renderer_au import AudioUnitRenderer

    document = json.loads(path.read_text())
    centres = [float(c) for c in document["analysis_centres_hz"]]
    renderer = AudioUnitRenderer("morgan", isolate=True)
    try:
        version = renderer.metadata().plugin_version
        for amp in document["amps"]:
            found = invert.measured_basis("morgan", amp, centres, expected_plugin_version=version)
            if found is None:
                return False, f"{amp}: measured_basis returned None"
            invert._validate_basis_provenance(found, renderer)
    except (invert.InversionError, ValueError) as e:
        return False, str(e)
    finally:
        renderer.close()
    return True, None


def run_tk_first(out, di, state):
    presets = _toneking_presets(out, TONEKING_X, "tkx")
    settings = _settings(presets["clean"], "toneking_x")
    renderer = _fresh("toneking_x")
    try:
        audio = _render(renderer, di, settings)
        note = renderer.metadata().notes
    finally:
        renderer.close()
    np = _np()
    return {"peak": float(np.abs(audio).max()) if audio.size else 0.0, "notes": list(note),
            "file": _save(out, "tk-first", audio)}


def _tk_renderer(arm: str, policy: str):
    warm = dict((a, w) for a, w, _ in ARMS)[arm]
    r = _fresh("toneking_x") if policy == "fresh" else _reuse("toneking_x")
    r.change_warmup_s = warm                           # check-only: the arm's warm-up
    return r


def _arm_preroll(arm: str) -> float:
    return dict((a, p) for a, _, p in ARMS)[arm]


def run_tk_arms(out, di, state):
    presets = _toneking_presets(out, TONEKING_X, "tkx")
    settings = {name: _settings(path, "toneking_x") for name, path in presets.items()}
    names = list(TONEKING_BASELINES)
    reference = {}
    for name in names:
        r = _tk_renderer("none", "reuse")
        try:
            _render(r, di, settings[name])
            reference[name] = _render(r, di, settings[name])
        finally:
            r.close()
        _save(out, f"arms-reference-{name}", reference[name])
    lead = di_lead_frames(di)
    arms = {}
    for arm, _, _ in ARMS:
        first_of, changed_of = {}, {}
        for first, then in ((names[0], names[1]), (names[1], names[0])):
            r = _tk_renderer(arm, "reuse")
            try:
                first_of[first] = _render(r, di, settings[first], _arm_preroll(arm))
                changed_of[then] = _render(r, di, settings[then], _arm_preroll(arm))
            finally:
                r.close()
            _save(out, f"arms-{arm}-{first}-first", first_of[first])
            _save(out, f"arms-{arm}-{then}-changed", changed_of[then])
        # Amendment 2: each changed-state render against the same arm's first render of that baseline in a new
        # process (no state before it to carry), over the first 0.5 s; the same-state-after-reset reference starts
        # soft on X, so it is recorded beside, not ruled on.
        arms[arm] = {
            "onset_ms": [leading_zero_ms(first_of[n]) for n in names],
            "carry_db": [rel_diff_db(changed_of[n], first_of[n], CARRY_WINDOW_S) for n in names],
            "lead_in_db": [lead_in_db(x, lead) for n in names for x in (first_of[n], changed_of[n])],
            "carry_db_against_reference": [rel_diff_db(changed_of[n], reference[n], CARRY_WINDOW_S) for n in names],
            "baselines": names, "lead_in_frames": lead}
    return {"arms": arms}


def run_tk_parity(out, di, state):
    from match.renderer_preset import ToneKingPresetRenderer

    arm = state["arm"]
    x_presets = _toneking_presets(out, TONEKING_X, "tkx")
    original = _toneking_presets(out, TONEKING_ORIGINAL, "tk")
    baselines = {}
    for name in TONEKING_BASELINES:
        r = _tk_renderer(arm, "fresh")
        try:
            x = _render(r, di, _settings(x_presets[name], "toneking_x"), _arm_preroll(arm))
        finally:
            r.close()
        repeats = []
        for _ in range(2):
            o = ToneKingPresetRenderer(original[name], process_policy="fresh")
            try:
                o.verify_preset_state()
                repeats.append(_render(o, di, {}, TONEKING_PREROLL_S))
            finally:
                o.close()
        baselines[name] = {"x_vs_original_db": level_matched_mean_diff_db(x, repeats[0]),
                           "original_repeat_db": level_matched_mean_diff_db(repeats[1], repeats[0])}
        _save(out, f"tkparity-{name}-x", x)
        for i, o in enumerate(repeats):
            _save(out, f"tkparity-{name}-original-{i}", o)
    return {"arm": arm, "baselines": baselines}


def run_tk_repeat(out, di, state):
    np = _np()
    arm = state["arm"]
    settings = _settings(_toneking_presets(out, TONEKING_X, "tkx")["clean"], "toneking_x")
    renders = []
    for i in range(2):
        r = _tk_renderer(arm, "fresh")
        try:
            renders.append(_render(r, di, settings, _arm_preroll(arm)))
        finally:
            r.close()
        _save(out, f"tkrepeat-{i}", renders[-1])
    return {"arm": arm, "bit_exact": bool(np.array_equal(renders[0], renders[1])),
            "max_band_db": repeat_floor_db(renders[1], renders[0])}


def run_tk_chorus(out, di, state):
    arm = state["arm"]
    base = _toneking_presets(out, TONEKING_X, "tkx")["clean"]
    sine = _sine()
    rates = {}
    for name, rate, depth in CHORUS_ARMS:
        path = _apply(base, [], out / "presets" / f"tkx-chorus-{name}.xml", spec=[
            {"module": "chorus", "key": "chorusActive", "value": True},
            {"module": "chorus", "key": "chorusMix", "value": 50},
            {"module": "chorus", "key": "chorusRate", "value": rate},
            {"module": "chorus", "key": "chorusDepth", "value": depth}])
        r = _tk_renderer(arm, "fresh")
        try:
            audio = _render(r, sine, _settings(path, "toneking_x"), _arm_preroll(arm))
        finally:
            r.close()
        rates[name] = wobble_hz(audio)
        _save(out, f"tkchorus-{name}", audio)
    return {"arm": arm, "rate_high_hz": rates["rate-high"], "rate_low_hz": rates["rate-low"]}


RUNNERS = {"morgan-parity": run_morgan_parity, "bit-identity": run_bit_identity, "warmup-tail": run_warmup_tail,
           "eq-basis": run_eq_basis, "tk-first": run_tk_first, "tk-arms": run_tk_arms,
           "tk-parity": run_tk_parity, "tk-repeat": run_tk_repeat, "tk-chorus": run_tk_chorus}


def _measures_for_decision(row: str, measures: Dict) -> Dict:
    if row == "bit-identity":
        return {"pairs": {k: (_load(a), _load(b)) for k, (a, b) in measures["pairs_files"].items()}}
    return measures


def _guards(out: pathlib.Path) -> None:
    free = shutil.disk_usage(pathlib.Path.home()).free / 1e9
    if free < DISK_GUARD_GB:
        raise SystemExit(f"DISK GUARD: {free:.1f} GB free, below {DISK_GUARD_GB:g} GB")
    if ROOT in out.resolve().parents or out.resolve() == ROOT:
        raise SystemExit("--out must be outside the repository")


def cmd_run(args) -> None:
    out = pathlib.Path(args.out).expanduser().resolve()
    _guards(out)
    out.mkdir(parents=True, exist_ok=True)
    chosen = set(args.rows.split(",")) if args.rows else set(ROW_ORDER)
    unknown = chosen - set(ROW_ORDER)
    if unknown:
        raise SystemExit(f"unknown row(s): {', '.join(sorted(unknown))}")
    di = _di()
    state = {"learn_worktree": args.learn_worktree, "arm": "preroll"}
    for row in ROW_ORDER:
        stored = out / f"{row}.json"
        if stored.exists():                 # a stored row is not rendered again, and its decision still steers
            record = json.loads(stored.read_text())
        elif row in NOT_RUN or row not in chosen:
            continue
        else:
            _guards(out)
            if row.startswith("tk-") and row != "tk-first" and state.get("skip_tone_king"):
                print(f"[{row}] skipped: Tone King X rendered silence (tk-first)", flush=True)
                continue
            print(f"[{row}] {RENDERS[row]} renders", flush=True)
            measures = RUNNERS[row](out, di, state)
            record = {"row": row, "measures": measures,
                      "decision": decide(row, _measures_for_decision(row, measures))}
            stored.write_text(json.dumps(record, indent=1, default=float) + "\n")
        decision = record["decision"]
        print(f"[{row}] {decision['code']}: {decision['means']}", flush=True)
        if row == "tk-first":
            state["skip_tone_king"] = decision.get("skip_tone_king", False)
        if row == "tk-arms":
            state["arm"] = parity_arm(decision)
        if decision.get("stop"):
            raise SystemExit(f"stopped at {row}: {decision['code']}")


def cmd_decide(args) -> None:
    out = pathlib.Path(args.out).expanduser().resolve()
    for row in ROW_ORDER:
        stored = out / f"{row}.json"
        if row in NOT_RUN:
            print(f"{row}: {decide(row, {})['code']}")
            continue
        if not stored.exists():
            print(f"{row}: not run")
            continue
        record = json.loads(stored.read_text())
        decision = decide(row, _measures_for_decision(row, record["measures"]))
        print(f"{row}: {decision['code']}" + ("" if decision == record["decision"] else "  (differs from stored!)"))


def cmd_rules(_args) -> None:
    for row in ROW_ORDER:
        print(f"{row}: {RENDERS[row]} renders" + (" (declared, not run)" if row in NOT_RUN else ""))
    for code, means in CODES.items():
        print(f"  {code}: {means}")


def main(argv=None) -> None:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--out", required=True)
    r.add_argument("--learn-worktree", default=None, help=f"a separate worktree at {LEARN_COMMIT[:8]}")
    r.add_argument("--rows", default=None, help="comma-separated rows (default: every row that runs)")
    d = sub.add_parser("decide")
    d.add_argument("--out", required=True)
    sub.add_parser("rules")
    args = ap.parse_args(argv)
    if args.cmd == "run" and (not args.rows or "bit-identity" in args.rows) and not args.learn_worktree:
        ap.error("the bit-identity row needs --learn-worktree")
    {"run": cmd_run, "decide": cmd_decide, "rules": cmd_rules}[args.cmd](args)


if __name__ == "__main__":
    main()
