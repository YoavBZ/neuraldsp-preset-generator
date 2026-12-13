"""The fixed tone topology the signal and recording benchmarks sample inside.

Moved from the retired response-atlas tests (M7, docs/retired-experiments.md);
the topology rule is unchanged.
"""

from __future__ import annotations

import json
import pathlib

import pytest

pytest.importorskip("numpy")

from match import space as space_module
from match import topology
from scripts.match_preset import _seed_from_template


ROOT = pathlib.Path(__file__).resolve().parents[1]
MORGAN_EFFECT_BYPASSES = [path for path, value in topology.PINS_BY_PACK["morgan"].items()
                          if value is False]


def test_pr12_topology_selects_pr12_and_only_samples_live_continuous_controls():
    space = space_module.build("morgan", amp="pr12")
    values, _ = _seed_from_template(
        ROOT / "samples" / "Example_Clean_PR12.xml", space, "morgan")
    fixed = topology.tone_topology(values, space, "pr12")
    dimensions = topology.sampling_dimensions(space, fixed)

    assert fixed[("", "selectedAmp")] in (1, "1")
    assert len(dimensions) == 26
    assert "pr12Amp/pr12Volume" in {dimension.path for dimension in dimensions}
    assert "cabParameters/rightCabDistance" in {
        dimension.path for dimension in dimensions}
    assert all(d.continuous for d in dimensions)
    assert not any("sw50r" in d.path or "Active" in d.path for d in dimensions)
    assert all(fixed.get(tuple(path.split("/"))) is False
               for path in MORGAN_EFFECT_BYPASSES)


def test_neutral_baseline_centres_sampled_controls_but_keeps_the_topology():
    space = space_module.build("morgan", amp="pr12")
    fixed = {
        "selectedAmp": 1,
        "pr12EQ/pr12EQActive": True,
        "pr12Amp/pr12Treble": 87.0,
        "pr12EQ/pr12EQBand1": -9.0,
    }
    dimensions = [
        space.by_path("pr12Amp", "pr12Treble"),
        space.by_path("pr12EQ", "pr12EQBand1"),
    ]

    neutral = topology.neutral_settings(fixed, dimensions)

    assert neutral["selectedAmp"] == 1
    assert neutral["pr12EQ/pr12EQActive"] is True
    assert neutral["pr12Amp/pr12Treble"] == 50.0
    assert neutral["pr12EQ/pr12EQBand1"] == 0.0


# --- Tone King, through the pack's own signal paths ------------------------
#
# Resolving an amp through `space.amp_prefix` reads Morgan's `selectedAmp` and
# nothing else, so it refused every Tone King topology; these go through
# `packs.calibration.signal_paths`, as the search does. None needs a Tone King
# preset: none may ship.


def _toneking_topology(amp):
    space = space_module.build("toneking", amp=amp)
    fixed = topology.tone_topology(topology.fixed_topology_seed(space, amp), space, amp)
    return space, fixed


@pytest.mark.parametrize("amp,own,other", [
    ("rhythm", "rhythmAmp", "leadAmp"),
    ("lead", "leadAmp", "rhythmAmp"),
])
def test_a_tone_king_channel_sweeps_its_own_amp_and_not_the_other(amp, own, other):
    space, fixed = _toneking_topology(amp)
    assert topology.selected_path(space, fixed) == amp
    swept = {dimension.path for dimension in topology.sampling_dimensions(space, fixed)}
    assert any(path.startswith(own) for path in swept), swept
    assert not any(path.startswith(other) for path in swept), (
        "the silent channel's controls cannot change the audio; sweeping them would "
        "spend samples on nothing"
    )


def test_tone_king_topology_holds_effects_off_and_keeps_both_cabinets_live():
    space, fixed = _toneking_topology("rhythm")
    for key in ("compActive", "drive1Active", "drive2Active", "wahActive",
                "chorusActive", "delayActive", "reverbActive"):
        assert fixed[("", key)] is False, key
    # The pack's neutral seed turns both cabinets off, which would make this the
    # amp with no speaker.
    assert fixed[("", "cab1Active")] is True
    assert fixed[("", "cab2Active")] is True
    swept = {dimension.path for dimension in topology.sampling_dimensions(space, fixed)}
    assert {"cab1Level", "cab2Level"} <= swept
    # Pinned continuous controls must not be re-swept, or sampling undoes the
    # bypass: gate off at its floor, tremolo off at zero depth (and speed then dead).
    assert not {"gateThreshold", "ampTremoloDepth", "ampTremoloSpeed"} & swept
    # ...and they hold the value that turns them off. Checking only that they were
    # unswept once let a pin loop that skipped continuous controls leave the gate
    # at -48 dB and the tremolo at half depth, with the whole suite green.
    assert fixed[("", "gateThreshold")] == -96.0
    assert fixed[("", "ampTremoloDepth")] == 0.0
    assert fixed[("", "ampTremoloSpeed")] == 0.0


def test_a_templates_attenuator_does_not_become_the_topologys_amp():
    """The first real Tone King template pinned the attenuator at -24 dB: the
    template's taste would have become the topology's definition of the amp."""
    space = space_module.build("toneking", amp="rhythm")
    seed = topology.fixed_topology_seed(space, "rhythm")
    seed[("", "ampAttenuation")] = "1"  # -24 dB
    fixed = topology.tone_topology(seed, space, "rhythm")
    assert fixed[("", "ampAttenuation")] == "5", "0 dB, the pack's calibration neutral"


def test_an_undeclared_pack_is_refused_rather_than_left_unbypassed():
    with pytest.raises(topology.TopologyError, match="no tone topology is declared"):
        topology.pins("gojira")


@pytest.mark.parametrize("amp", ["pr12", "sw50r", "ac20"])
def test_a_morgan_topology_without_a_template_still_has_a_speaker(amp):
    """The neutral seed turns Morgan's cab mics off, and an amp with no cabinet
    renders loud and non-silent, so nothing downstream would refuse it."""
    space = space_module.build("morgan", amp=amp)
    fixed = topology.tone_topology(topology.fixed_topology_seed(space, amp), space, amp)
    assert fixed[("cabParameters", "leftCabActive")] is True
    assert fixed[("cabParameters", "rightCabActive")] is True
    swept = {dimension.path for dimension in topology.sampling_dimensions(space, fixed)}
    assert "cabParameters/leftCabDistance" in swept


def test_the_templates_still_give_the_recorded_topologies():
    """Each bundled template still yields the fixed settings recorded for it (frozen
    from the retired atlases, git commit 55490f9), so the documented benchmark
    commands still sample the same topologies."""
    frozen = json.loads((ROOT / "tests" / "tone_topologies.json").read_text())
    for amp, recorded in frozen.items():
        space = space_module.build("morgan", amp=amp)
        values, _ = _seed_from_template(ROOT / recorded["template"], space, "morgan")
        recomputed = {topology._path(key): value for key, value in
                      topology.tone_topology(values, space, amp).items()}
        for key, value in recorded["fixed_settings"].items():
            assert recomputed.get(key) == value, f"{amp}: {key}"
