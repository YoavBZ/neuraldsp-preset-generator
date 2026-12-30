"""The tremolo reading, on renders whose tremolo is known because the test put it there.

The fixture is the first four seconds of a shipped riff through the synthetic chain, which has no tremolo of its own:
a target with a drive pedal on, against a render at the chain's defaults.
"""

from __future__ import annotations

import pytest

pytest.importorskip("numpy", reason="needs the analysis extra")
pytest.importorskip("scipy", reason="needs the analysis extra")
pytest.importorskip("soundfile", reason="needs the analysis extra")

import numpy as np

from analysis import refchain, tremolo
from tests import fixtures_tremolo as ft
from tests.fixtures_tremolo import DRIVEN, SR, index_of, mono, with_tremolo

RATES = (0.15, 15.0)


@pytest.fixture(scope="module")
def riff():
    return ft.riff()


@pytest.fixture(scope="module")
def render(riff):
    return mono(refchain.render(riff, None))


@pytest.fixture(scope="module")
def target(riff):
    return mono(refchain.render(riff, DRIVEN))


def test_other_settings_alone_are_not_a_tremolo(target, render, riff):
    """The case that failed: the one-rate reading calls this riff through a drive pedal a 3.5 Hz tremolo."""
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


@pytest.mark.parametrize("rate_hz", [2.0, 4.0, 8.0])
def test_a_strong_tremolo_in_time_with_the_playing_is_found(target, render, riff, rate_hz):
    """The riff keeps a beat of about 2 a second. Free levels over the last second copied most of a tremolo in time with
    it, and took it out as playing."""
    got = tremolo.read(with_tremolo(target, rate_hz, 12.0), render, riff, SR, RATES)
    assert got.found and got.rate_hz == pytest.approx(rate_hz, abs=0.125)


def test_a_tremolo_of_one_pulse_to_a_slow_beat_is_missed():
    """The other loss: with one stroke a second the level itself goes round once a second, and the playing copies most of
    a tremolo that does the same. Between the beats the same tremolo is found."""
    di = ft.strums(1.0)
    off, on = mono(refchain.render(di, None)), mono(refchain.render(di, DRIVEN))
    with_beat, between = (tremolo.read(with_tremolo(on, hz, 12.0), off, di, SR, RATES) for hz in (1.0, 1.5))
    assert not with_beat.found and between.found and between.rate_hz == pytest.approx(1.5, abs=0.125)


@pytest.mark.parametrize("each_s", [0.25, 0.5])
def test_a_bass_note_and_a_chord_in_turn_are_not_a_tremolo(each_s):
    """Two tone stacks and nothing else between them. The gain goes up and down with which of the two sounds, at a loudness
    that hardly moves: with the DI's level alone as the playing, that was a tremolo at the rate they take turns."""
    di = ft.bass_and_chord(each_s)
    dark, bright = (mono(refchain.render(di, {"sw50rAmp/sw50rBass": bass, "sw50rAmp/sw50rTreble": 100.0 - bass}))
                    for bass in (100.0, 0.0))
    for one, other in ((dark, bright), (bright, dark)):
        got = tremolo.read(one, other, di, SR, RATES)
        assert not got.found and got.share < 0.3
    # Nor does it hide a real one.
    got = tremolo.read(with_tremolo(dark, 5.0, 6.0), bright, di, SR, RATES)
    assert got.found and got.rate_hz == pytest.approx(5.0, abs=0.125)


def test_the_templates_tremolo_is_absent_although_the_notes_change_the_tone():
    """The same bass note and chord, now with a tremolo in the template and none in the target. With the DI's level alone
    as the playing, the difference in tone is all that is left of the target, and the tremolo would not stand out in it."""
    di = ft.bass_and_chord(0.5)
    dark, bright = (mono(refchain.render(di, {"sw50rAmp/sw50rBass": bass, "sw50rAmp/sw50rTreble": 100.0 - bass}))
                    for bass in (100.0, 0.0))
    got = tremolo.absent(dark, bright, with_tremolo(bright, 5.0, 6.0), di, SR, RATES)
    assert got.shown and got.rate_hz == pytest.approx(5.0, abs=0.125) and got.share > 0.7


def test_two_halves_at_different_rates_are_not_one_tremolo(target, render, riff):
    """The first half is loud and weighs the most, so its rate alone is most of what is left of the whole."""
    quiet = np.where(np.arange(len(riff)) < 2 * SR, 1.0, 0.1)
    changing = np.where(np.arange(len(riff)) < 2 * SR, with_tremolo(target, 5.0, 12.0), with_tremolo(target, 9.0, 6.0))
    got = tremolo.read(changing * quiet, render * quiet, riff * quiet, SR, RATES)
    assert got.share > tremolo.MOST
    assert got.half_rates_hz == pytest.approx((5.0, 9.0), abs=0.25)
    assert not got.found and "two halves" in got.reason


def test_a_delays_repeats_are_not_a_tremolo(riff, render):
    echoed = mono(refchain.render(riff, {**DRIVEN, "delay/delayActive": True, "delay/delayTime": 420.0,
                                         "delay/delayMix": 60.0, "delay/delayFeedback": 35.0}))
    got = tremolo.read(echoed, render, riff, SR, RATES)
    assert not got.found and got.share < 0.3


def test_the_templates_own_tremolo_is_absent_only_when_it_would_have_stood_out(target, render, riff):
    strong, faint = with_tremolo(render, 5.0, 6.0), with_tremolo(render, 5.0, 1.0)
    got = tremolo.absent(target, render, strong, riff, SR, RATES)
    assert got.shown and got.reason == "" and got.rate_hz == pytest.approx(5.0, abs=0.125) and got.share > 0.5
    # At full depth too, where its troughs reach silence.
    full = render * (1 + np.sin(2 * np.pi * 15.0 * np.arange(len(render)) / SR))
    got = tremolo.absent(target, render, full, riff, SR, RATES)
    assert got.shown and got.rate_hz == pytest.approx(15.0, abs=0.125)
    got = tremolo.absent(target, render, faint, riff, SR, RATES)
    assert not got.shown and "not have stood out" in got.reason


def test_a_target_with_the_templates_tremolo_never_counts_as_without_it(target, render, riff):
    """Too weak in the target to be called one, strong in the template. Laid on top of the target it stood out, whenever the
    two ran in step: the target's own was then switched off."""
    strong = with_tremolo(render, 5.0, 6.0)
    for phase in np.arange(8) * np.pi / 4:
        has_it = with_tremolo(target, 5.0, 1.0, phase=phase)
        assert not tremolo.read(has_it, render, riff, SR, RATES).found
        got = tremolo.absent(has_it, render, strong, riff, SR, RATES)
        assert not got.shown and "at the rate of the template's own" in got.reason, phase


@pytest.mark.parametrize("template_hz, shown", [(5.3, False), (4.7, False), (5.8, True), (4.2, True)])
def test_the_templates_rate_is_the_targets_within_what_half_the_excerpt_can_tell(target, render, riff, template_hz, shown):
    """Halves of 2 s tell rates 0.5 Hz apart, and the target's own faint tremolo is at 5 Hz."""
    got = tremolo.absent(with_tremolo(target, 5.0, 1.5), render, with_tremolo(render, template_hz, 6.0), riff, SR, RATES)
    assert got.rate_hz == pytest.approx(template_hz, abs=0.125) and got.shown is shown


def test_a_template_tremolo_too_slow_to_read_is_not_called_absent(target, render, riff):
    got = tremolo.absent(target, render, with_tremolo(render, 0.3, 12.0), riff, SR, RATES)
    assert not got.shown and "cannot be read" in got.reason
    got = tremolo.absent(target[:4800], render[:4800], render[:4800], riff[:4800], SR, RATES)
    assert not got.shown and got.rate_hz is None


def test_a_gated_target_reads_as_nothing(render, riff, monkeypatch):
    """A noise gate that leaves only the first of each stroke leaves fewer moments than the reading fits numbers, and then
    any sine fits: with the count not asked for, one at 14.8 Hz is most of what is left of a target with no tremolo."""
    gated = mono(refchain.render(riff, {**DRIVEN, "parameters/gateActive": True, "parameters/gateThreshold": -13.75}))
    got = tremolo.read(gated, render, riff, SR, RATES)
    assert not got.found and "too little" in got.reason
    assert got.rate_hz is None, "no rate is offered from numbers that fit anything"
    needed = tremolo.PLAYING_NUMBERS + tremolo.SINE_NUMBERS
    assert needed == 13 >= min(got.compared_frames) > 0, "a constant, 6 levels of the DI, 3 of its bands, the sine's three"

    monkeypatch.setattr(tremolo, "PLAYING_NUMBERS", -tremolo.SINE_NUMBERS)
    assert tremolo.read(gated, render, riff, SR, RATES).share > tremolo.MOST


def test_each_half_alone_needs_more_moments_than_numbers(target, render, riff):
    """Enough in the whole is not enough: a half that holds none agrees with nothing."""
    first_half = with_tremolo(target, 5.0, 12.0)
    first_half[2 * SR:] = 0.0
    got = tremolo.read(first_half, render, riff, SR, RATES)
    assert not got.found and got.compared_frames[0] > 13 >= got.compared_frames[1]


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
