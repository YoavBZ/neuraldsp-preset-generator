"""Comparison: named distances, honest gaps, and weights that live in data."""

from __future__ import annotations

import pytest

pytest.importorskip("numpy", reason="needs the analysis extra")
pytest.importorskip("scipy", reason="needs the analysis extra")

from analysis import io
from analysis.compare import (
    DIMENSIONS, Objectives, ProfileError, band_delta, compare, list_profiles,
    load_profile, scalar,
)
from analysis.fingerprint import Fingerprint, fingerprint
from tests import fixtures_audio as fx

SR = fx.SAMPLE_RATE


def make(samples, regime="probe"):
    return fingerprint(io.from_samples(samples, SR), regime=regime)


def test_identical_fingerprints_score_zero():
    fp = make(fx.stereo(fx.band_limited(seconds=3.0), width=0.3))
    objectives = compare(fp, fp)
    for name, value in objectives.measured().items():
        assert value == pytest.approx(0.0, abs=1e-9), name
    assert scalar(objectives) == pytest.approx(0.0, abs=1e-9)


def test_every_dimension_is_named():
    fp = make(fx.band_limited(seconds=2.0))
    assert set(compare(fp, fp).values) == set(DIMENSIONS)


def test_a_brighter_candidate_costs_timbre():
    dark = make(fx.band_limited(seconds=3.0, high=2000, seed=3))
    bright = make(fx.band_limited(seconds=3.0, high=8000, seed=3))
    assert compare(dark, bright)["timbre"] > 0.5


def test_a_closer_candidate_scores_lower():
    """The property an optimiser depends on: closer must mean smaller."""
    target = make(fx.band_limited(seconds=3.0, high=4000, seed=3))
    near = make(fx.band_limited(seconds=3.0, high=4400, seed=3))
    far = make(fx.band_limited(seconds=3.0, high=9000, seed=3))
    assert compare(target, near)["timbre"] < compare(target, far)["timbre"]
    assert scalar(compare(target, near)) < scalar(compare(target, far))


def test_turning_up_real_audio_is_not_a_timbre_difference():
    """Turning it up must not look like a tone change; that is what `level` is for.

    End to end, through the fingerprint and its loudness normalisation. The
    arithmetic underneath is checked separately by
    `test_a_pure_level_difference_is_not_a_timbre_difference`, which builds band
    curves by hand — the two were previously named almost identically, so a
    failure in one sent a reader to the other.
    """
    signal = fx.band_limited(seconds=3.0)
    quiet, loud = make(signal * 0.1), make(signal * 0.6)
    objectives = compare(quiet, loud)
    assert objectives["timbre"] == pytest.approx(0.0, abs=0.02)
    assert objectives["level"] > 0.5


def test_unmeasurable_dimensions_are_none_not_zero():
    """Mono noise has no harmonic series and no stereo field.

    The docstring used to say "ambience and harmonic" while asserting harmonic and
    spatial. `ambience` is not assertable from this fixture — with no `rt60_s` on
    either side it is `None` however the confidence gates behave — so naming it
    here claimed a check that could not exist.
    """
    fp = make(fx.noise(seconds=3.0))
    objectives = compare(fp, fp)
    assert objectives["harmonic"] is None
    assert objectives["spatial"] is None


def test_an_echo_on_only_one_side_is_a_full_unit_of_wrong():
    dry = make(fx.plucks(seconds=8.0))
    wet = make(fx.with_echo(fx.plucks(seconds=8.0), 0.42, 0.35))
    assert compare(dry, wet).detail["ambience"]["delay_present"] == 1.0


def test_two_different_echoes_are_compared_rather_than_only_counted():
    """The branch where *both* sides have a delay, which nothing covered.

    Deleting it outright — `if target_has and candidate_has:` → `if False:` — left
    all 498 tests passing, while a 180 ms echo against a 420 ms one silently scored
    as no ambience difference at all. Setting a delay time is the single thing M3
    inverts from this dimension.
    """
    short = make(fx.with_echo(fx.plucks(seconds=8.0), 0.180, 0.35))
    long = make(fx.with_echo(fx.plucks(seconds=8.0), 0.420, 0.35))

    detail = compare(short, long).detail["ambience"]
    assert "delay_present" not in detail, "both sides have one; it is not a mismatch"
    assert detail["delay_time"] > 1.0, (
        f"240 ms apart at a 40 ms scale should be several units: {detail}"
    )
    assert compare(short, long)["ambience"] > 0.5

    # And two identical echoes must cost nothing on that term.
    same = compare(long, make(fx.with_echo(fx.plucks(seconds=8.0), 0.420, 0.35)))
    assert same.detail["ambience"]["delay_time"] == pytest.approx(0.0, abs=0.1)


def test_prior_and_complexity_are_passed_in():
    """They are the optimiser's business, not a property of two recordings."""
    fp = make(fx.band_limited(seconds=2.0))
    objectives = compare(fp, fp, prior_deviation=0.4, complexity=0.2)
    assert objectives["prior_deviation"] == 0.4
    assert objectives["complexity"] == 0.2


def test_band_delta_reads_as_what_the_candidate_is_missing():
    """Positive means the candidate is short in that band."""
    dark = make(fx.band_limited(seconds=3.0, high=2000, seed=3))
    bright = make(fx.band_limited(seconds=3.0, high=8000, seed=3))
    rows = {row["centre_hz"]: row["delta_db"] for row in band_delta(dark, bright)}
    assert rows[6300] < -3.0   # the candidate has too much up there
    assert rows[250] > 1.0     # and not enough down here


def test_profiles_are_data():
    """Weights are tunable without editing code, and both shipped ones parse."""
    assert "unpaired-v1" in list_profiles()
    assert "paired-v1" in list_profiles()
    for name in list_profiles():
        profile = load_profile(name)
        assert set(profile["weights"]) == set(DIMENSIONS)
        assert profile["scales"]["band_db"] > 0


def test_unknown_profile_is_refused():
    with pytest.raises(ProfileError, match="unknown loss profile"):
        load_profile("vibes-v3")


def test_paired_profile_weights_time_features_higher():
    """The stated reason paired-v1 exists: the performance is the same, so the
    envelope means what it says."""
    unpaired = load_profile("unpaired-v1")["weights"]
    paired = load_profile("paired-v1")["weights"]
    assert paired["dynamics"] > unpaired["dynamics"]
    assert paired["ambience"] > unpaired["ambience"]


def test_an_abstaining_dimension_is_dropped_and_not_scored_as_perfect():
    """`scalar()`'s headline invariant, against arithmetic rather than a bound.

    The previous version asserted only `min(measured) <= scalar <= max(measured)`,
    which a weighted mean of any subset satisfies by construction — so it could not
    fail. Two mutations passed it: scoring `None` as 0.0 (the exact thing the
    module docstring says must never happen), and renormalising over a count
    instead of over the weights.

    Here the expected value is computed by hand from the profile's own weights, so
    both mutations produce a different number.
    """
    weights = load_profile("unpaired-v1")["weights"]
    objectives = Objectives(
        values={"timbre": 0.4, "dynamics": 1.0, "ambience": None,
                "level": None, "harmonic": None, "spatial": None,
                "residual": None, "prior_deviation": None, "complexity": None},
        profile="unpaired-v1",
    )

    expected = ((0.4 * weights["timbre"] + 1.0 * weights["dynamics"])
                / (weights["timbre"] + weights["dynamics"]))
    assert scalar(objectives) == pytest.approx(expected)

    # Scoring the six absent dimensions as zero would drag it far below this.
    assert scalar(objectives) > 0.5
    # And weighting by count rather than by weight would give the plain mean.
    assert scalar(objectives) != pytest.approx((0.4 + 1.0) / 2)


def test_a_dimension_with_no_weight_cannot_influence_the_scalar():
    """`complexity` ships at 0.0 in both profiles, so it must be inert until a
    profile asks for it. Otherwise M4 pays for a term nobody chose."""
    base = Objectives(values={"timbre": 0.5, "complexity": None},
                      profile="unpaired-v1")
    loaded = Objectives(values={"timbre": 0.5, "complexity": 99.0},
                        profile="unpaired-v1")
    assert scalar(loaded) == pytest.approx(scalar(base))


def _spectrum(band_db, centres=(125.0, 250.0, 500.0, 1000.0, 2000.0, 4000.0)):
    """A fingerprint carrying nothing but a band curve, built by hand.

    The sections are plain dicts by design, which makes the comparison functions
    testable against curves whose answer is arithmetic rather than a measurement.
    """
    return Fingerprint(
        source={"channels": 2, "regime": "probe", "lufs_i": -23.0},
        spectrum={"band_centres_hz": list(centres), "band_db": list(band_db)},
    )


def test_a_pure_level_difference_is_not_a_timbre_difference():
    """Every band up by 6 dB is the output gain, and `level` already has it.

    Leaving the mean in makes the optimiser chase volume instead of tone: the
    cheapest way to reduce a band-shape error becomes turning the amp down.
    """
    shape = [-4.0, -1.0, 0.0, 1.0, -2.0, -6.0]
    quiet = _spectrum(shape)
    loud = _spectrum([db + 6.0 for db in shape])

    objectives = compare(quiet, loud, profile="unpaired-v1")
    assert objectives.detail["timbre"]["band_shape"] == pytest.approx(0.0, abs=1e-9)

    # And a real shape change is still counted.
    tilted = _spectrum([db + 6.0 * i for i, db in enumerate(shape)])
    assert compare(quiet, tilted)["timbre"] > 0.5


def test_band_delta_removes_the_same_offset():
    """The table a person reads agrees with the objective about what a level is."""
    shape = [-4.0, -1.0, 0.0, 1.0, -2.0, -6.0]
    rows = band_delta(_spectrum(shape), _spectrum([db + 6.0 for db in shape]))
    assert all(abs(row["delta_db"]) < 1e-9 for row in rows), rows


def test_distortion_character_is_dropped_when_neither_side_could_measure_it():
    """HNR and odd/even measured across a chord describe the chord.

    The confidence gate is what keeps a search from chasing them. Without it a
    reference with no sustained monophonic note still produces harmonic numbers,
    and they move the optimiser as hard as real ones.
    """
    def with_harmonic(hnr, confidence):
        fp = _spectrum([0.0] * 6)
        fp.harmonic = {"hnr_db": hnr, "odd_even_ratio": 1.0,
                       "hf_residual_index": 0.1, "confidence": confidence}
        return fp

    unsure = compare(with_harmonic(20.0, 0.1), with_harmonic(6.0, 0.1))
    assert unsure["harmonic"] is None, unsure.detail["harmonic"]

    # One side being sure is not enough — the other still cannot support it.
    half = compare(with_harmonic(20.0, 0.9), with_harmonic(6.0, 0.1))
    assert half["harmonic"] is None

    confident = compare(with_harmonic(20.0, 0.9), with_harmonic(6.0, 0.9))
    assert confident["harmonic"] is not None and confident["harmonic"] > 0


def test_only_the_paired_profile_counts_the_waveform_residual():
    """What made paired-v1 paired, and was missing.

    The profile claimed time-domain features "mean what they say", but there was
    no waveform term at all — `align.residual_db` existed and nothing consumed
    it. Subtracting a commercial master from a render measures the difference
    between two performances, so the unpaired profile must not count it.
    """
    assert load_profile("paired-v1")["weights"]["residual"] > 0.5
    assert load_profile("unpaired-v1")["weights"]["residual"] == 0.0


def test_the_residual_dimension_is_supplied_not_derived():
    """Two fingerprints cannot produce it: a fingerprint drops the waveform."""
    a = make(fx.noise(seconds=2.0, seed=1))
    b = make(fx.noise(seconds=2.0, seed=2))

    assert compare(a, b, profile="paired-v1")["residual"] is None

    supplied = compare(a, b, profile="paired-v1", residual_db=-5.0)["residual"]
    assert supplied is not None and supplied > 0


def test_a_residual_at_the_render_noise_floor_scores_as_a_match():
    """M0 measured two renders of the *same* parameters differing by -17 dB.

    A paired objective that demanded better than that would rank the plugin's own
    per-render variation as an error no preset can fix.
    """
    a = make(fx.noise(seconds=2.0, seed=1))
    b = make(fx.noise(seconds=2.0, seed=2))

    assert compare(a, b, profile="paired-v1", residual_db=-17.0)["residual"] == 0.0
    assert compare(a, b, profile="paired-v1", residual_db=-40.0)["residual"] == 0.0
    # And worse than the floor is scored, in proportion.
    near = compare(a, b, profile="paired-v1", residual_db=-11.0)["residual"]
    far = compare(a, b, profile="paired-v1", residual_db=-5.0)["residual"]
    assert 0 < near < far


def test_the_residual_reaches_the_scalar_only_when_the_profile_wants_it():
    a = make(fx.noise(seconds=2.0, seed=1))
    b = make(fx.noise(seconds=2.0, seed=2))

    paired_without = scalar(compare(a, b, profile="paired-v1"))
    paired_with = scalar(compare(a, b, profile="paired-v1", residual_db=0.0))
    assert paired_with > paired_without, "a bad residual must cost something"

    unpaired_without = scalar(compare(a, b, profile="unpaired-v1"))
    unpaired_with = scalar(compare(a, b, profile="unpaired-v1", residual_db=0.0))
    assert unpaired_with == pytest.approx(unpaired_without), (
        "weighted zero, so it must not move the unpaired scalar at all"
    )


def test_the_v2_profiles_are_v1_without_the_rt60_term():
    """-v2 changes one thing: the RT60 estimate, which on played material follows
    note sustain rather than reverb, no longer enters `ambience`. Everything else
    stays as -v1 measured it."""
    for base in ("unpaired", "paired"):
        v1, v2 = load_profile(f"{base}-v1"), load_profile(f"{base}-v2")
        assert v2["weights"] == v1["weights"]
        assert "rt60_s" in v1["scales"] and "rt60_s" not in v2["scales"]
        assert {k: v for k, v in v1["scales"].items() if k != "rt60_s"} == v2["scales"]

    short = make(fx.decaying_bursts(rt60_s=0.6, seconds=8.0, seed=2))
    long = make(fx.decaying_bursts(rt60_s=2.4, seconds=8.0, seed=2))
    assert min(short.time_fx["rt60_confidence"], long.time_fx["rt60_confidence"]) >= 0.3
    assert "rt60" in compare(short, long, profile="unpaired-v1").detail["ambience"]
    assert "rt60" not in compare(short, long, profile="unpaired-v2").detail["ambience"]


def test_later_profiles_leave_the_frozen_file_alone(tmp_path, monkeypatch):
    """-v1 numbers and frozen listening scores depend on `loss_profiles.json`
    byte for byte, so newer profiles live beside it — and a name defined in two
    files is refused rather than silently shadowed."""
    import json

    from analysis import compare as C

    import hashlib

    # The hash every -v1 number and every frozen listening score was made with.
    assert hashlib.sha256(C.PROFILE_PATH.read_bytes()).hexdigest() == (
        "5ba11bffadc2cb1210e3d515949c67f21be0cd4e92287253690730ab3dcfd183")
    frozen = json.loads(C.PROFILE_PATH.read_text(encoding="utf-8"))
    assert "unpaired-v2" not in frozen and "paired-v2" not in frozen
    # The later files are not edited either: the numbers made with them still stand.
    for later, digest in zip(C.PROFILE_PATHS[1:], (
            "701eebd8ebd0d317b1876dc7c66d5d9187f7627bc49967666c84af468343a9e8",
            "abb5b11fc4cfb321274d4e5c859229a649527f9ffe5247259abd595f2614fa95")):
        assert hashlib.sha256(later.read_bytes()).hexdigest() == digest, later.name
    assert {"unpaired-v2", "paired-v2"} <= set(list_profiles())

    clash = tmp_path / "clash.json"
    clash.write_text(json.dumps({"unpaired-v1": frozen["unpaired-v1"]}))
    monkeypatch.setattr(C, "PROFILE_PATHS", (C.PROFILE_PATH, clash))
    with pytest.raises(ProfileError, match="defined twice"):
        list_profiles()


def test_a_missing_reamp_suggests_the_current_unpaired_profile():
    from analysis.compare import unpaired_counterpart

    assert unpaired_counterpart("paired-v1") == "unpaired-v1"
    assert unpaired_counterpart("paired-v2") == "unpaired-v3"
    assert unpaired_counterpart("paired-v3") == "unpaired-v3"
    assert unpaired_counterpart("something-else") == "unpaired-v3"


def test_unpaired_v3_is_unpaired_v2_without_the_harmonic_dimension():
    """Measured on played passages, the harmonic terms follow the passage more
    than the amp (research/study_harmonic.py), so -v3 weights them zero and
    changes nothing else."""
    from analysis.compare import load_profile

    v2, v3 = load_profile("unpaired-v2"), load_profile("unpaired-v3")
    assert v3["weights"]["harmonic"] == 0.0 and v2["weights"]["harmonic"] > 0
    assert {k: v for k, v in v3["weights"].items() if k != "harmonic"} == {
        k: v for k, v in v2["weights"].items() if k != "harmonic"}
    assert v3["scales"] == v2["scales"]


def test_every_profile_file_ships_with_the_package():
    """An installed plugin reads the profiles from package data; a file left out
    there is a FileNotFoundError on the first comparison."""
    import pathlib
    import re

    from analysis import compare as C

    # tomllib is 3.11+, and CI still runs 3.10: read the one line by pattern.
    root = pathlib.Path(__file__).resolve().parents[1]
    text = (root / "pyproject.toml").read_text(encoding="utf-8")
    section = text.split("[tool.setuptools.package-data]", 1)[1]
    line = re.search(r'^analysis = \[(.*)\]$', section, re.MULTILINE).group(1)
    shipped = set(re.findall(r'"([^"]+)"', line))
    assert {path.name for path in C.PROFILE_PATHS} <= shipped


# --- paired-v3, and what must not move ----------------------------------------

OLD_PROFILES = ("unpaired-v1", "unpaired-v2", "unpaired-v3", "paired-v1", "paired-v2")
PULSES = ("am_depth", "am_rate")


def _side(second=False, echo=False, readings=False, confidence=0.6):
    """A fingerprint built by hand, one of two that differ in every dimension.
    `readings` adds the pulse and the reverb time; `echo` a delay."""
    n = float(second)
    time_fx = {"delay_ms": 300.0 + 10 * n, "delay_confidence": 0.5 if echo else 0.05,
               "delay_feedback_est": 0.3 + 0.1 * n}
    modulation = {"am_rate_hz": None, "am_depth": None, "am_confidence": 0.0}
    if readings:
        time_fx.update(rt60_s=0.8 + n, rt60_confidence=0.6)
        modulation = {"am_rate_hz": 3.0 + 4 * n, "am_depth": 0.2 + 0.1 * n,
                      "am_confidence": min(1.0, confidence + 0.2 * n)}
    return Fingerprint(
        source={"channels": 2, "regime": "probe", "lufs_i": -23.0 + n},
        spectrum={"band_centres_hz": [125.0, 500.0, 2000.0],
                  "band_db": [-4.0, 0.0, -2.0 + 3 * n], "tilt_db_per_decade": -6.0 + n,
                  "centroid_hz": {"p50": 1500.0 + 200 * n},
                  "rolloff85_hz": {"p50": 3000.0 + 500 * n}},
        dynamics={"crest_db": 12.0 - n, "attack_ms": 10.0 + 5 * n, "decay_db_per_s": 6.0 + n,
                  "lra_lu": 4.0 + n, "rms_percentiles_db": {"p10": -40.0, "p90": -20.0 + n}},
        harmonic={"confidence": 0.8, "hnr_db": 20.0 - 4 * n, "odd_even_ratio": 1.0 + 0.2 * n,
                  "hf_residual_index": 0.1},
        time_fx=time_fx, modulation=modulation,
        spatial={"width": 0.3 + 0.1 * n, "correlation": 0.8},
        cepstral={"mfcc_mean": [-200.0, 50.0, 10.0 + 4 * n]},
    )


ECHOES = {"none": (False, False), "target": (True, False),
          "candidate": (False, True), "both": (True, True)}


def _compared(profile, echo, readings, **sides):
    target, candidate = ECHOES[echo]
    return compare(_side(echo=target, readings=readings, **sides),
                   _side(second=True, echo=candidate, readings=readings, **sides),
                   profile=profile, residual_db=-11.0, prior_deviation=0.4)


# What `compare` and `scalar` gave for these pairs on 10eb508a (0.7.146), before the
# `no_echo_agrees` key existed: copied from a run of that commit, not from this code.
# The totals: without and with the readings.
WAS = {
    "unpaired": {
        "others": {"timbre": 0.3942809041582064, "dynamics": 0.26666666666666666,
                   "level": 0.3333333333333333, "harmonic": 0.26666666666666666,
                   "spatial": 0.3333333333333335, "residual": 1.0,
                   "prior_deviation": 0.4, "complexity": None},
        "both": {"delay_time": 0.25, "delay_feedback": 0.5000000000000001},
        "pulse": {"am_depth": 0.4000000000000002, "am_rate": 3.0}, "rt60": 2.5},
    "paired": {
        "others": {"timbre": 0.5747546895706428, "dynamics": 0.4166666666666667,
                   "level": 0.5, "harmonic": 0.39999999999999997,
                   "spatial": 0.5000000000000001, "residual": 1.0,
                   "prior_deviation": 0.4, "complexity": None},
        "both": {"delay_time": 0.5, "delay_feedback": 0.8333333333333336},
        "pulse": {"am_depth": 0.6000000000000001, "am_rate": 6.0}, "rt60": 4.0},
}
WAS_TOTAL = {
    "unpaired-v1": {"none": (0.3409916974600898, 0.6312907991041214),
                    "one": (0.45867175148507383, 0.5881360371993595),
                    "both": (0.34706460862793087, 0.5176003229136452)},
    "unpaired-v2": {"none": (0.3409916974600898, 0.5836717514850739),
                    "one": (0.45867175148507383, 0.5420050848184071),
                    "both": (0.34706460862793087, 0.4653681800565023)},
    "unpaired-v3": {"none": (0.3566390723639683, 0.6365059322881417),
                    "one": (0.4906725989548083, 0.5878948211770306),
                    "both": (0.3604642656214749, 0.49848509895480825)},
    "paired-v1": {"none": (0.5922165909521894, 1.072398916238907),
                  "one": (0.6587934740620359, 0.968997555694689),
                  "both": (0.604371705354553, 0.8851880318851654)},
    "paired-v2": {"none": (0.5922165909521894, 1.034303678143669),
                  "one": (0.6587934740620359, 0.9091336101164578),
                  "both": (0.604371705354553, 0.8193376917491108)},
}


@pytest.mark.parametrize("readings", (False, True))
@pytest.mark.parametrize("echo", ECHOES)
@pytest.mark.parametrize("profile", OLD_PROFILES)
def test_the_earlier_profiles_give_the_numbers_they_gave(profile, echo, readings):
    was = WAS[profile.split("-")[0]]
    ambience = {"none": {}, "both": was["both"]}.get(echo, {"delay_present": 1.0})
    if readings:
        ambience = {**ambience, **was["pulse"]}
        if profile.endswith("-v1"):
            ambience["rt60"] = was["rt60"]

    found = _compared(profile, echo, readings)
    assert found.detail["ambience"] == pytest.approx(ambience, abs=1e-12)
    assert (found["ambience"] is None) == (not ambience), "no echo and no reading: unmeasured"
    others = {k: v for k, v in found.values.items() if k != "ambience"}
    assert others.pop("complexity") is None
    assert others == pytest.approx(
        {k: v for k, v in was["others"].items() if k != "complexity"}, abs=1e-12)
    total = WAS_TOTAL[profile].get(echo) or WAS_TOTAL[profile]["one"]
    assert scalar(found) == pytest.approx(total[readings], abs=1e-12)


def test_paired_v3_is_paired_v2_without_the_two_pulse_scales():
    v2, v3 = load_profile("paired-v2"), load_profile("paired-v3")
    assert v3["weights"] == v2["weights"]
    assert v3["scales"] == {k: v for k, v in v2["scales"].items()
                            if k not in ("am_rate_hz", "am_depth")}
    assert set(v3) - set(v2) == {"no_echo_agrees"} and v3["no_echo_agrees"] is True
    assert not any("no_echo_agrees" in load_profile(name) for name in OLD_PROFILES)


@pytest.mark.parametrize("confidence", (0.0, 0.1, 0.6, 1.0))
@pytest.mark.parametrize("echo", ECHOES)
def test_paired_v3_never_scores_the_pulse(echo, confidence):
    found = _compared("paired-v3", echo, True, confidence=confidence)
    assert not set(found.detail["ambience"]) & set(PULSES)
    if confidence:
        assert set(_compared("paired-v2", echo, True, confidence=confidence)
                   .detail["ambience"]) >= set(PULSES)
    # And the pulse moves nothing else: the same number with it and without it.
    assert scalar(found) == scalar(_compared("paired-v3", echo, False))


def test_under_paired_v3_no_echo_on_either_side_is_agreement():
    for readings in (False, True):
        none = _compared("paired-v3", "none", readings)
        assert none["ambience"] == 0.0
        assert none.detail["ambience"] == {"delay_present": 0.0}
        for one in ("target", "candidate"):
            found = _compared("paired-v3", one, readings)
            assert found["ambience"] == 1.0
            assert found.detail["ambience"] == {"delay_present": 1.0}
        both = _compared("paired-v3", "both", readings).detail["ambience"]
        assert both == _compared("paired-v2", "both", False).detail["ambience"]
        assert set(both) == {"delay_time", "delay_feedback"}


def test_with_no_echo_paired_v3_is_paired_v2_with_its_pulse_terms_at_zero():
    """No weight and no scale moves: only the pulse part leaves the total."""
    v2, v3 = (_compared(profile, "none", True) for profile in ("paired-v2", "paired-v3"))
    assert set(v2.detail["ambience"]) == set(PULSES) and v2["ambience"] > 0
    without = Objectives(values={**v2.values, "ambience": 0.0}, profile="paired-v2")
    assert scalar(v3) == scalar(without)
    assert {k: v for k, v in v3.values.items() if k != "ambience"} == {
        k: v for k, v in v2.values.items() if k != "ambience"}


def test_under_paired_v3_an_echo_the_target_lacks_always_costs():
    """What the key is for. Unmeasured without an echo and 1 with one, ambience would
    lower any total above 1 for a false echo; `far` is such a total."""
    def far(echo):
        found = _compared("paired-v3", echo, False)
        found.values["timbre"] = 5.0
        return found

    none, false_echo = far("none"), far("candidate")
    assert scalar(false_echo) > scalar(none) > 1.0
    dropped = Objectives(values={**none.values, "ambience": None}, profile="paired-v3")
    assert scalar(false_echo) < scalar(dropped)
