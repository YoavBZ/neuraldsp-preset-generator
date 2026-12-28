"""Is there a tremolo in one recording that another of the same playing does not have?

A tremolo is a gain that rises and falls at a steady rate. The playing makes the level rise and fall too, so one recording
alone cannot tell the two apart: a riff's envelope has many clean pulse lines of its own (`features.modulation` names one
of them). Two recordings of one DI share the playing. So divide the target's envelope by that of a render of the same DI
whose tremolo is off: what is left is the gain between the two settings over time, and in it

1. the playing is taken out. Two settings answer it differently in two ways, and both leave a rise and fall that is no
   tremolo. Loudness: one compresses or sustains more, so the gain follows the DI's level, now and as a compressor, a gate
   or a decaying note remembers it. Tone: one passes more bass or more treble, so the gain follows which notes sound, and
   goes up and down when a bass note and a chord take turns at one loudness; the DI's level in three bands says that.
   Least squares finds what all of these predict of the gain, and it is subtracted;
2. a sine is fitted at every rate the plugin has. A tremolo is found only if one sine is more than half of what is left,
   and each half of the recording, fitted alone, finds the same rate.

What step 1 can copy of a tremolo is lost to step 2, and on playing with a beat that is the danger: the DI's level then
rises and falls at the beat's rate and its multiples, and so may a tremolo in time with it. Free levels over the last
second copied so much of it that most were missed. The few numbers used now copy under a third at twice and three
times the beat, but about half or more at a slow beat's own rate, and a tremolo of which over half is copied can't be
found. So one pulse to the beat is often missed, however strong it is, at a beat of about 0.75 s or slower, and on a line
of single notes at any beat. So are many under about 6 dB of swing, and deep ones that are no smooth sine: the plugin's own
can be flat for most of the cycle and then dip, and one sine is too little of that. Most real tremolos are missed
(docs/tone-matching-plan.md, section 12t).

Pure functions on arrays. The three recordings have to share one clock: `line_up` sees to the target's.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Sequence, Tuple

from . import require
from .align import Alignment, find_alignment
from .features import ENVELOPE_RATE, envelope

# The envelope is read every tenth of its own samples, 100 a second: more than six to a cycle of a 15 Hz tremolo.
EVERY = ENVELOPE_RATE // 100
# Compared only where both sides are above this, under their own peak: lower down, hiss, gates and tails make the ratio.
FLOOR_DB = -40.0
# How long the chain remembers a stroke: the DI's level now, and smoothed by one pole with each of these times. 60 and
# 120 ms are the releases of the gate and the compressor in `refchain`. No time is known for the plugin (its compressor's
# release is a fast/slow switch), so the row goes on in octaves to 1 s: no memory in between is over half an octave from one.
MEMORY_S = (0.060, 0.120, 0.240, 0.480, 0.960)
# Which notes sound: the DI's level now under, between and over these. One set, tried once and not tuned.
BANDS_HZ = (200.0, 800.0)
# How many numbers a reading fits: the playing (a constant and each level), and the sine (sine, cosine and a constant).
PLAYING_NUMBERS = 2 + len(MEMORY_S) + len(BANDS_HZ) + 1
SINE_NUMBERS = 3
# A sine is most of what is left when it outweighs everything else together.
MOST = 0.5
# A slope is not a rate: a half has to hold this many cycles of the slowest one tried.
CYCLES_IN_A_HALF = 1.5


@dataclass(frozen=True)
class Reading:
    """`found`, the best sine whether it was found or not, and why it does not count when it does not."""

    found: bool
    reason: str                                 # "" when found
    rate_hz: Optional[float] = None
    swing_db: Optional[float] = None            # of the fitted sine, peak to trough; the level itself may dip far deeper
    share: Optional[float] = None               # of what is left of the gain once the playing is out
    half_rates_hz: Tuple[Optional[float], ...] = ()
    compared_frames: Tuple[int, ...] = ()       # in each half

    @property
    def index(self) -> Optional[float]:
        """The swing as a modulation index, 0 to 1: a gain of 1 + index * sin swings by 20 log10((1 + i) / (1 - i))."""
        import math

        return None if self.swing_db is None else math.tanh(self.swing_db * math.log(10) / 40.0)


def line_up(target, together: Sequence, sample_rate: int, start_s: Optional[float] = None,
            end_s: Optional[float] = None):
    """(target, together, alignment): mono, and index i the same instant in all of them.

    `together` are the recordings that already share a clock, a render first and its DI among them: they are cut, never
    moved against each other. The target is the one that is moved, onto the render. `start_s` and `end_s` are the
    excerpt that was measured, in the target's own time; all of them are cut to it. An untrusted alignment moves nothing,
    and the caller has to look at it."""
    target, together = _mono(target), [_mono(x) for x in together]
    alignment = find_alignment(together[0], target, sample_rate)
    late = alignment.offset_samples if alignment.trustworthy else 0
    target_head, other_head = max(late, 0), max(-late, 0)
    begin = 0 if start_s is None else max(0, round(start_s * sample_rate) - target_head)
    end = None if end_s is None else max(0, round(end_s * sample_rate) - target_head)
    target = target[target_head:][begin:end]
    together = [x[other_head:][begin:end] for x in together]
    length = min(len(target), *(len(x) for x in together))
    return target[:length], [x[:length] for x in together], alignment


def read(target, render, di, sample_rate: int, rates_hz: Tuple[float, float]) -> Reading:
    """The tremolo `target` has and `render` does not. rates_hz: the slowest and the fastest the plugin has.

    `render` must be made with its tremolo off; a sine in the gain says that the two differ, not which side has it."""
    (heard, reference, *played), rate = _envelopes((target, render, *_in_bands(di, sample_rate)), sample_rate)
    return _read(heard, reference, played, rate, rates_hz)


@dataclass(frozen=True)
class Absence:
    """Whether a target lacks the template's tremolo, and why that can't be said when it can't."""

    shown: bool
    reason: str                                 # "" when shown
    rate_hz: Optional[float] = None             # of the template's tremolo, as heard
    share: Optional[float] = None               # of it, against what is left of the target


def absent(target, render_off, render_on, di, sample_rate: int, rates_hz: Tuple[float, float]) -> Absence:
    """Is the tremolo of `render_on` missing from `target`, in which `read` found none?

    The two renders differ in the tremolo's switch only, so the gain between them is that tremolo. It is set beside the
    target, never laid on it: a target that has it already would then seem to show it twice over. Its absence is shown if

    - what the playing cannot copy of it outweighs all that is left of the target, so it could not have been overlooked;
    - and the target's own best sine, too weak to count, is at another rate. At the same one it may be that very tremolo."""
    (heard, off, on, *played), rate = _envelopes((target, render_off, render_on, *_in_bands(di, sample_rate)),
                                                 sample_rate)
    n = min(len(x) for x in (heard, off, on, *played))
    gain, weight = _gain_db(heard[:n], off[:n])
    of_target = _read(heard, off, played, rate, rates_hz)
    if of_target.rate_hz is None:
        return Absence(False, of_target.reason)
    own = _ratio_db(on[:n], off[:n])
    # Its rate is read from the plain ratio, where a tremolo is a sine at any depth; in dB a deep one is all spikes.
    of_own = _steady(10 ** (own / 20), weight, rate, rates_hz)
    if not of_own.found:
        return Absence(False, "the template's own tremolo cannot be read over this excerpt")
    levels = _levels([x[:n] for x in played], rate)
    mine, theirs = (_power(_without_playing(x, weight, levels), weight) for x in (own, gain))
    share = mine / (mine + theirs) if mine + theirs > 0 else 0.0
    if share <= MOST:
        reason = "the template's own tremolo would not have stood out in it"
    elif abs(of_target.rate_hz - of_own.rate_hz) <= _one_rate(n, rate):
        reason = "what little rises and falls in it does so at the rate of the template's own tremolo"
    else:
        reason = ""
    return Absence(not reason, reason, of_own.rate_hz, float(share))


def _read(target, render, played, rate: float, rates_hz) -> Reading:
    n = min(len(x) for x in (target, render, *played))
    gain, weight = _gain_db(target[:n], render[:n])
    compared = tuple(int((weight[part] > 0).sum()) for part in _halves(n))
    needed = PLAYING_NUMBERS + SINE_NUMBERS
    if min(compared) <= needed:
        return Reading(False, f"too little of both recordings sounds at once to read a rate from: {min(compared)} "
                              f"moments of 10 ms in one half, where the reading fits {needed} numbers",
                       compared_frames=compared)
    return _steady(_without_playing(gain, weight, _levels([x[:n] for x in played], rate)), weight, rate, rates_hz, compared)


def _steady(left, weight, rate: float, rates_hz, compared: Tuple[int, ...] = ()) -> Reading:
    """Is one sine most of `left`, and the same one in each half?"""
    import numpy as np

    n = len(left)
    # Four rates to each one the whole recording can tell apart.
    slowest = max(rates_hz[0], CYCLES_IN_A_HALF / (n // 2 / rate))
    rates = np.arange(slowest, rates_hz[1] + 1e-9, 0.25 * rate / n)
    if not len(rates):
        return Reading(False, "the recording is too short to hold a cycle and a half of any rate in each half",
                       compared_frames=compared)
    swing, share = _sines(left, weight, rate, rates)
    best = int(np.argmax(share))
    half_rates = tuple(float(rates[int(np.argmax(_sines(left[part], weight[part], rate, rates)[1]))])
                       for part in _halves(n))
    agree = all(abs(r - rates[best]) <= _one_rate(n, rate) for r in half_rates)
    if share[best] <= MOST:
        reason = f"no steady rise and fall of the level: the best sine is {share[best]:.2f} of what differs, not most of it"
    elif not agree:
        reason = "the two halves do not rise and fall at one rate"
    else:
        reason = ""
    return Reading(not reason, reason, float(rates[best]), float(swing[best]), float(share[best]), half_rates, compared)


def _halves(n: int):
    return slice(0, n // 2), slice(n // 2, n)


def _one_rate(n: int, rate: float) -> float:
    """Rates closer than one over a half's length are one rate to that half."""
    return rate / (n // 2)


def _mono(samples):
    import numpy as np

    array = np.asarray(samples, dtype=np.float64)
    return array.mean(axis=1) if array.ndim > 1 else array


def _envelopes(recordings, sample_rate: int):
    """([envelope], their rate): thinned from the fingerprint's own envelope."""
    require("reading a tremolo")
    found = [envelope(_mono(x), sample_rate) for x in recordings]
    return [e[::EVERY] for e, _ in found], found[0][1] / EVERY


def _gain_db(target, render):
    """The gain from render to target in dB, and its weight: the quieter side against its own peak, 0 where not compared."""
    import numpy as np

    if not len(target) or target.max() <= 0 or render.max() <= 0:
        return np.zeros(len(target)), np.zeros(len(target))
    floor = 10 ** (FLOOR_DB / 20)
    a, b = target / target.max(), render / render.max()
    both = (a > floor) & (b > floor)
    return np.where(both, _ratio_db(target, render), 0.0), np.where(both, np.minimum(a, b), 0.0)


def _ratio_db(a, b):
    import numpy as np

    return 20 * np.log10(np.maximum(a, 1e-30) / np.maximum(b, 1e-30))


def _in_bands(di, sample_rate: int):
    """The DI, and what of it lies under, between and over `BANDS_HZ`."""
    from scipy import signal

    di = _mono(di)
    if len(di) < 64:                            # too short to filter, and far too short to read
        return (di,) * (len(BANDS_HZ) + 2)
    low, high = BANDS_HZ
    return (di, *(signal.sosfiltfilt(signal.butter(3, edge, kind, fs=sample_rate, output="sos"), di)
                  for edge, kind in ((low, "low"), ((low, high), "band"), (high, "high"))))


def _levels(played, rate: float):
    """What the playing may do to the gain, one column each: a constant, the DI's level, that level smoothed, and the
    level in each band. played: the envelopes of `_in_bands`."""
    import numpy as np
    from scipy import signal

    level, *bands = (20 * np.log10(np.maximum(x, max(x.max(), 1e-30) * 10 ** (FLOOR_DB / 20))) for x in played)
    columns = [np.ones(len(level)), level]
    for seconds in MEMORY_S:
        kept = np.exp(-1.0 / (seconds * rate))
        columns.append(signal.lfilter([1 - kept], [1, -kept], level, zi=[kept * level[0]])[0])
    return np.stack(columns + bands, 1)


def _without_playing(gain, weight, levels):
    """The gain less what the DI's levels predict of it (weighted least squares)."""
    import numpy as np

    W = weight / weight.sum()
    normal = levels.T @ (levels * W[:, None])
    # Neighbouring levels are nearly the same column; a millionth of the diagonal keeps the solve steady and moves nothing.
    normal += 1e-6 * np.trace(normal) / len(normal) * np.eye(len(normal))
    return gain - levels @ np.linalg.solve(normal, levels.T @ (W * gain))


def _power(values, weight) -> float:
    return float((weight * values * values).sum() / weight.sum())


def _sines(gain, weight, rate: float, rates):
    """(peak-to-trough dB, share of the weighted variance) of the best sine at each rate (weighted least squares)."""
    import numpy as np

    t, W = np.arange(len(gain)) / rate, weight / weight.sum()
    y = gain - (W * gain).sum()
    variance = (W * y * y).sum()
    swing, share = np.zeros(len(rates)), np.zeros(len(rates))
    if variance <= 0:
        return swing, share
    for i, f in enumerate(rates):
        X = np.stack([np.sin(2 * np.pi * f * t), np.cos(2 * np.pi * f * t), np.ones_like(t)], 1)
        fit = np.linalg.solve(X.T @ (X * W[:, None]) + 1e-12 * np.eye(SINE_NUMBERS), X.T @ (W * y))
        rest = y - X @ fit
        swing[i], share[i] = 2 * np.hypot(fit[0], fit[1]), 1 - (W * rest * rest).sum() / variance
    return swing, share
