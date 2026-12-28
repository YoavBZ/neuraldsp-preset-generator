"""The tremolo reading, on renders whose tremolo is known because the test put it there.

The fixture is the first four seconds of a shipped riff through the synthetic chain, which has no tremolo of its own:
a target with a drive pedal on, against a render at the chain's defaults.
"""

from __future__ import annotations

import pathlib

import pytest

pytest.importorskip("numpy", reason="needs the analysis extra")
pytest.importorskip("scipy", reason="needs the analysis extra")
pytest.importorskip("soundfile", reason="needs the analysis extra")

import numpy as np

from analysis import io, refchain, tremolo

SR = 48000
RATES = (0.15, 15.0)
RIFF = pathlib.Path(__file__).resolve().parents[1] / "samples" / "riffs" / "chords-mid.flac"
DRIVEN = {"sw50rAmp/sw50rVolume": 50.0, "drive1/drive1Active": True, "drive1/drive1Drive": 70.0}


def mono(audio):
    audio = np.asarray(audio, dtype=np.float64)
    return audio.mean(axis=1) if audio.ndim > 1 else audio


@pytest.fixture(scope="module")
def riff():
    return mono(io.load(str(RIFF)).samples)[:4 * SR].astype(np.float32)


@pytest.fixture(scope="module")
def render(riff):
    return mono(refchain.render(riff, None))


@pytest.fixture(scope="module")
def target(riff):
    return mono(refchain.render(riff, DRIVEN))


def index_of(swing_db):
    return float(np.tanh(swing_db * np.log(10) / 40))


def with_tremolo(audio, rate_hz, swing_db, phase=0.7):
    t = np.arange(len(audio)) / SR
    return audio * (1 + index_of(swing_db) * np.sin(2 * np.pi * rate_hz * t + phase))


def test_other_settings_alone_are_not_a_tremolo(target, render, riff):
    """The case that failed: today's one-rate reading calls this riff through a drive pedal a 3.5 Hz tremolo."""
    from analysis import features

    one_rate = features.modulation(target, SR)
    assert one_rate["am_rate_hz"] == pytest.approx(3.5, abs=0.1) and one_rate["am_confidence"] >= 0.75
    got = tremolo.read(target, render, riff, SR, RATES)
    assert not got.found
    assert got.share < 0.2 and "not most of it" in got.reason


@pytest.mark.parametrize("rate_hz", [1.5, 2.9, 5.0, 7.75, 12.0])
def test_a_strong_tremolo_is_found_at_its_rate(target, render, riff, rate_hz):
    got = tremolo.read(with_tremolo(target, rate_hz, 6.0), render, riff, SR, RATES)
    assert got.found and got.reason == ""
    assert got.rate_hz == pytest.approx(rate_hz, abs=0.125)
    assert 0.5 <= got.index / index_of(6.0) <= 1.0
    assert all(abs(r - got.rate_hz) <= 0.5 for r in got.half_rates_hz)


def test_a_faint_tremolo_is_missed_and_not_misread(target, render, riff):
    """The loss this reading accepts, held here so that nobody takes it for covered."""
    assert not tremolo.read(with_tremolo(target, 5.0, 1.0), render, riff, SR, RATES).found


def test_a_delays_repeats_are_not_a_tremolo(riff, render):
    echoed = mono(refchain.render(riff, {**DRIVEN, "delay/delayActive": True, "delay/delayTime": 420.0,
                                         "delay/delayMix": 60.0, "delay/delayFeedback": 35.0}))
    got = tremolo.read(echoed, render, riff, SR, RATES)
    assert not got.found and got.share == pytest.approx(0.20, abs=0.005)        # the plan's own figure


def test_whether_the_templates_own_tremolo_would_have_shown(target, render, riff):
    strong, faint = with_tremolo(render, 5.0, 6.0), with_tremolo(render, 5.0, 1.0)
    shown = tremolo.would_show(target, render, strong, riff, SR, RATES)
    assert shown.found and shown.rate_hz == pytest.approx(5.0, abs=0.125)
    assert not tremolo.would_show(target, render, faint, riff, SR, RATES).found
    # The same tremolo in the target is found whatever its phase: two takes never start it at one point.
    assert tremolo.read(with_tremolo(target, 5.0, 6.0, phase=2.9), render, riff, SR, RATES).found


def test_a_gated_target_reads_as_nothing(render, riff, monkeypatch):
    """A noise gate that leaves only the first of each stroke leaves fewer moments than the reading fits numbers, and then
    any sine fits: with the count not asked for, one at 14.8 Hz is most of what is left of a target with no tremolo."""
    gated = mono(refchain.render(riff, {**DRIVEN, "parameters/gateActive": True, "parameters/gateThreshold": -13.75}))
    got = tremolo.read(gated, render, riff, SR, RATES)
    assert not got.found and "too little" in got.reason
    assert got.rate_hz is None, "no rate is offered from numbers that fit anything"
    needed = tremolo.PLAYING_NUMBERS + tremolo.SINE_NUMBERS
    assert needed == 25 >= min(got.compared_frames) > 0, "a constant and 21 levels of the DI, and the sine's three"

    monkeypatch.setattr(tremolo, "PLAYING_NUMBERS", -tremolo.SINE_NUMBERS)
    assert tremolo.read(gated, render, riff, SR, RATES).share > tremolo.MOST


def test_each_half_alone_needs_more_moments_than_numbers(target, render, riff):
    """Enough in the whole is not enough: a half that holds none agrees with nothing."""
    first_half = with_tremolo(target, 5.0, 12.0)
    first_half[2 * SR:] = 0.0
    got = tremolo.read(first_half, render, riff, SR, RATES)
    assert not got.found and got.compared_frames[0] > 25 >= got.compared_frames[1]


def test_silence_and_a_scrap_of_audio_are_not_errors(target, render, riff):
    assert not tremolo.read(np.zeros_like(target), render, riff, SR, RATES).found
    assert not tremolo.read(target[:0], render[:0], riff[:0], SR, RATES).found
    assert not tremolo.read(target[:40], render[:40], riff[:40], SR, RATES).found


def test_only_the_target_is_moved_to_line_up(target, render, riff):
    late = 2400
    for shift in (late, -late):
        moved = (np.concatenate([np.zeros(shift), target]) if shift > 0 else target[-shift:])
        got, (r, d), alignment = tremolo.line_up(moved, (render, riff), SR)
        assert alignment.trustworthy and alignment.offset_samples == shift
        at = 0 if shift > 0 else -shift
        assert np.array_equal(r, render[at:at + len(r)]) and np.array_equal(d, mono(riff)[at:at + len(d)])
        assert np.array_equal(got, target[at:at + len(got)])
        assert len(got) == len(r) == len(d) >= len(target) - late


def test_the_excerpt_is_cut_from_all_of_them_at_once(target, render, riff):
    """The excerpt is named in the target's time, which starts 0.05 s before the render's here."""
    moved = np.concatenate([np.zeros(2400), target])
    got, (r, d), _ = tremolo.line_up(moved, (render, riff), SR, start_s=1.05, end_s=3.05)
    assert len(got) == 2 * SR
    assert np.array_equal(got, target[SR:3 * SR]) and np.array_equal(r, render[SR:3 * SR])
    assert np.array_equal(d, mono(riff)[SR:3 * SR])


def test_two_recordings_with_no_common_timing_are_not_moved(render, riff):
    noise = np.random.default_rng(3).normal(0, 0.1, len(render))
    got, (r, _), alignment = tremolo.line_up(noise, (render, riff), SR)
    assert not alignment.trustworthy
    assert np.array_equal(got, noise) and np.array_equal(r, render)
