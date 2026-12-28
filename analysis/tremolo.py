"""Is there a tremolo in one recording that another of the same playing does not have?

A tremolo is a gain that rises and falls at a steady rate. The playing makes the level rise and fall too, so one recording
alone cannot tell the two apart: a riff's envelope has many clean pulse lines of its own (`features.modulation` names one
of them). Two recordings of one DI share the playing. So divide the target's envelope by that of a render of the same DI
whose tremolo is off: what is left is the gain between the two settings over time, and in it

1. the playing is taken out: one setting compresses or sustains more than the other, so the gain still follows the DI's
   own level, now and over the last second. Least squares finds that part and it is subtracted;
2. a sine is fitted at every rate the plugin has. A tremolo is found only if one sine is more than half of what is left,
   and each half of the recording, fitted alone, finds the same rate.

It sees strong tremolos only. By the plan's counts on the synthetic chain it finds 116 of 168 at 12 dB of swing, 58 at 6 dB
and 2 at 2.5 dB; under about 6 dB a real one is usually missed (docs/tone-matching-plan.md, section 12t). And a tremolo in time
with the playing is usually missed however strong it is: a second of the DI's level repeats with the beat, so step 1 can follow
such a tremolo and takes it out as playing.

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
# Nothing hangs on the value: from -20 to -70 dB no false tremolo was read on the stored plugin pairs.
FLOOR_DB = -40.0
# The DI's level now and up to a second back, every 50 ms: how long a compressor or a decaying note remembers a stroke.
# 0.5 and 2 s gave no false one either.
HISTORY_S, HISTORY_STEP_S = 1.0, 0.05
HISTORY = round(HISTORY_S / HISTORY_STEP_S) + 1
# How many numbers a reading fits: the playing (a constant and each level), and the sine (sine, cosine and a constant).
PLAYING_NUMBERS = 1 + HISTORY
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
    swing_db: Optional[float] = None            # peak to trough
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
    (heard, reference, played), rate = _envelopes((target, render, di), sample_rate)
    return _read(heard, reference, played, rate, rates_hz)


def would_show(target, render_off, render_on, di, sample_rate: int, rates_hz: Tuple[float, float]) -> Reading:
    """`read`, had `target` the tremolo of `render_on` too: found means that its absence can be told.

    The two renders differ in the tremolo's switch only, so the gain between them is that tremolo; the target is given it."""
    import numpy as np

    (heard, off, on, played), rate = _envelopes((target, render_off, render_on, di), sample_rate)
    n = min(len(heard), len(off), len(on))
    return _read(heard[:n] * on[:n] / np.maximum(off[:n], 1e-12), off[:n], played, rate, rates_hz)


def _read(target, render, di, rate: float, rates_hz) -> Reading:
    import numpy as np

    n = min(len(target), len(render), len(di))
    half = n // 2
    halves = (slice(0, half), slice(half, n))
    gain, weight = _gain_db(target[:n], render[:n])
    compared = tuple(int((weight[part] > 0).sum()) for part in halves)
    needed = PLAYING_NUMBERS + SINE_NUMBERS
    if min(compared) <= needed:
        return Reading(False, f"too little of both recordings sounds at once to read a rate from: {min(compared)} "
                              f"moments of 10 ms in one half, where the reading fits {needed} numbers",
                       compared_frames=compared)
    left = _without_playing(gain, weight, di[:n], rate)

    half_s = half / rate
    # Four rates to each one the whole recording can tell apart.
    rates = np.arange(max(rates_hz[0], CYCLES_IN_A_HALF / half_s), rates_hz[1] + 1e-9, 0.25 * rate / n)
    if not len(rates):
        return Reading(False, "the recording is too short to hold a cycle and a half of any rate in each half",
                       compared_frames=compared)
    swing, share = _sines(left, weight, rate, rates)
    best = int(np.argmax(share))
    half_rates = tuple(float(rates[int(np.argmax(_sines(left[part], weight[part], rate, rates)[1]))]) for part in halves)
    # 1 / half_s: rates closer than that are one rate to half of the recording.
    agree = all(abs(r - rates[best]) <= 1.0 / half_s for r in half_rates)
    if share[best] <= MOST:
        reason = f"no steady rise and fall of the level: the best sine is {share[best]:.2f} of what differs, not most of it"
    elif not agree:
        reason = "the two halves do not rise and fall at one rate"
    else:
        reason = ""
    return Reading(not reason, reason, float(rates[best]), float(swing[best]), float(share[best]), half_rates, compared)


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
    gain = np.where(both, 20 * np.log10(np.maximum(target, 1e-30) / np.maximum(render, 1e-30)), 0.0)
    return gain, np.where(both, np.minimum(a, b), 0.0)


def _without_playing(gain, weight, di, rate: float):
    """The gain less what the DI's level, now and over the last second, predicts of it (weighted least squares)."""
    import numpy as np

    n = len(gain)
    level = 20 * np.log10(np.maximum(di, max(di.max(), 1e-30) * 10 ** (FLOOR_DB / 20)))
    columns = [np.ones(n)]
    for i in range(HISTORY):
        back = min(n, round(i * HISTORY_STEP_S * rate))
        columns.append(np.concatenate([np.full(back, level[0]), level[:n - back]]))
    X, W = np.stack(columns, 1), weight / weight.sum()
    normal = X.T @ (X * W[:, None])
    # Levels 50 ms apart are nearly the same column; a millionth of the diagonal keeps the solve steady and moves nothing.
    normal += 1e-6 * np.trace(normal) / len(normal) * np.eye(len(normal))
    return gain - X @ np.linalg.solve(normal, X.T @ (W * gain))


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
