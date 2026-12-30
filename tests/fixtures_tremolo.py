"""A riff, a target and a synthetic renderer that has a tremolo, with every answer known.

The synthetic chain models no tremolo. This one adds the plainest there is, a gain of 1 + depth/100 * sin at the rate, after
the chain, so a depth is its own modulation index. It says nothing about how the plugin's tremolo sounds.
"""

from __future__ import annotations

import pathlib

import numpy as np

from analysis import io, refchain
from match.renderer_synth import SyntheticRenderer

SR = 48000
RIFF = pathlib.Path(__file__).resolve().parents[1] / "samples" / "riffs" / "chords-mid.flac"
# The one-rate rule of 0.7.146 wrote a 3.5 Hz tremolo into this target, which has none.
DRIVEN = {"sw50rAmp/sw50rVolume": 50.0, "drive1/drive1Active": True, "drive1/drive1Drive": 70.0}
ACTIVE, RATE, DEPTH = ("tremolo/tremoloActive", "tremolo/tremoloRate", "tremolo/tremoloDepth")


def mono(audio):
    audio = np.asarray(audio, dtype=np.float64)
    return audio.mean(axis=1) if audio.ndim > 1 else audio


def riff(seconds: float = 4.0):
    return mono(io.load(str(RIFF)).samples)[:round(seconds * SR)].astype(np.float32)


def strums(period_s: float, seconds: float = 4.0):
    """One chord struck again every period, dying away in between: playing whose level keeps the beat and nothing else."""
    t = np.arange(round(period_s * SR)) / SR
    one = sum(np.sin(2 * np.pi * f0 * h * t) / h * np.exp(-t * (1 + 0.3 * h) / 0.6)
              for f0 in (110.0, 164.8, 220.0) for h in range(1, 9)) * np.minimum(t / 0.003, 1)
    out = np.tile(one, int(np.ceil(seconds / period_s)))[:round(seconds * SR)]
    return (0.3 * out / np.abs(out).max()).astype(np.float32)


def bass_and_chord(each_s: float, seconds: float = 4.0):
    """A bass note and a high chord in turn, equally loud: the level says little about which of them sounds."""
    t = np.arange(round(each_s * SR)) / SR

    def strike(notes):
        x = sum(np.sin(2 * np.pi * f0 * h * t + f0) / h for f0 in notes for h in (1, 2, 3))
        x = x * np.minimum(t / 0.003, 1) * np.exp(-t / 2)
        return x / np.sqrt((x * x).mean())

    both = np.concatenate([strike((82.4,)), strike((659.3, 880.0, 1108.7))])
    out = np.tile(both, int(np.ceil(seconds / (2 * each_s))))[:round(seconds * SR)]
    return (0.3 * out / np.abs(out).max()).astype(np.float32)


def index_of(swing_db: float) -> float:
    """The modulation index of a tremolo this many dB from trough to peak."""
    return float(np.tanh(swing_db * np.log(10) / 40))


def with_tremolo(audio, rate_hz, swing_db, phase=0.7):
    t = np.arange(len(audio)) / SR
    return mono(audio) * (1 + index_of(swing_db) * np.sin(2 * np.pi * rate_hz * t + phase))


class TremoloRenderer(SyntheticRenderer):
    """The synthetic chain with a tremolo, counting what it renders."""

    def __init__(self):
        super().__init__()
        self.asked = []

    def parameter_specs(self):
        from packs.loader import load_pack

        pack = load_pack("morgan").parameters
        return {**super().parameter_specs(),
                **{tuple(path.split("/")): pack[path] for path in (ACTIVE, RATE, DEPTH)}}

    def _render(self, di, settings):
        named = {key if isinstance(key, str) else "/".join(key): value
                 for key, value in (settings or {}).items()}
        self.asked.append(dict(named))
        on, rate, depth = (named.pop(path, None) for path in (ACTIVE, RATE, DEPTH))
        audio = refchain.render(di, named, sample_rate=self.sample_rate)
        if not on:
            return audio
        t = np.arange(len(audio)) / self.sample_rate
        gain = 1 + (depth or 0.0) / 100 * np.sin(2 * np.pi * rate * t + 0.7)
        return (audio * (gain[:, None] if audio.ndim > 1 else gain)).astype(np.float32)
