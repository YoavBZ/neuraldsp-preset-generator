"""One fixed tone topology: an amp selected, its effects held off.

The signal and recording benchmarks (`match/signal_benchmark.py`, the research
benchmark scripts) sample targets inside one topology so a comparison measures
starting values, not which switches were on. These helpers came out of the retired
response atlas (M7, `docs/retired-experiments.md`), whose topology rule they keep.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, Mapping, Optional, Sequence


class TopologyError(ValueError):
    """A topology request that cannot be met safely."""


# What a fixed tone topology pins, per pack, and to what. Mostly effects held off;
# for Tone King also two amp options a user-supplied template would otherwise decide.
# Tone-shaping controls stay live — amp, EQ, level, cabinet — while anything that
# adds time, movement or dynamics processing is bypassed, so a fingerprint describes
# the voice rather than a delay tail or a tremolo phase.
#
# Morgan bypasses everything with switches. Tone King has no gate switch and no
# tremolo switch: its gate is off at the bottom of its threshold and its tremolo is
# off at zero depth, which is how its own manifest's calibration neutral turns them
# off. Those two are continuous, so pinning them also takes them out of the swept
# set — otherwise sampling would put them straight back.
#
# Deliberately an explicit table rather than the pack's calibration neutral
# (`packs.calibration.signal_paths(...).settings`). That neutral exists to measure
# an amp alone, so for Tone King it also pins input gain, the amp's spring reverb
# and the whole EQ — all of which the Morgan topology samples.
PINS_BY_PACK: Dict[str, Dict[str, Any]] = {
    "morgan": {
        "parameters/gateActive": False,
        "parameters/doublerActive": False,
        "compressor/compressorActive": False,
        "drive1/drive1Active": False,
        "drive2/drive2Active": False,
        "tremolo/tremoloActive": False,
        "reverb/reverbActive": False,
        "delay/delayActive": False,
        # Both cab mics on, as in the bundled example. Pinned because the neutral
        # seed turns them off, so a topology built without a template would otherwise be the amp with no
        # speaker — and would render loud and non-silent, so nothing would refuse it.
        "cabParameters/leftCabActive": True,
        "cabParameters/rightCabActive": True,
    },
    "toneking": {
        "gateThreshold": -96.0,
        "compActive": False,
        "wahActive": False,
        "drive1Active": False,
        "drive2Active": False,
        "ampTremoloDepth": 0.0,
        # Dead once depth is zero. Sweeping it would spend a dimension of every
        # sample on a control that cannot change the audio.
        "ampTremoloSpeed": 0.0,
        "chorusActive": False,
        "delayActive": False,
        "reverbActive": False,
        # Not effects: amp options. Tone King ships no preset, and the first user
        # preset tried as a template pinned the attenuator at -24 dB — a heavily
        # attenuated power amp baked into every sample, the same failure as a
        # tone recipe switching SW50R's Bright off. Pinned to the pack's own
        # calibration neutral, so a topology does not depend on which preset (if
        # any) was the template.
        "ampAttenuation": "0 dB",
        "ampHfc": "NORMAL",
        # Both cabinets on, as both of Morgan's cab mics are. The pack's neutral
        # seed leaves them off, which would make a template-free topology the amp with no speaker at all.
        "cab1Active": True,
        "cab2Active": True,
    },
}


def pins(pack_id: str) -> Dict[str, Any]:
    """The controls a topology for ``pack_id`` holds, or a refusal.

    Refused rather than defaulted: a topology with no bypass declared would keep the
    template's delay and reverb and still call itself a tone topology.
    """
    try:
        return dict(PINS_BY_PACK[pack_id])
    except KeyError:
        raise TopologyError(
            f"no tone topology is declared for pack {pack_id!r}: add its tone-effect "
            f"bypasses to PINS_BY_PACK in match/topology.py"
        ) from None


def selected_path(space, values: Mapping) -> Optional[str]:
    """The amp or signal path ``values`` select, for any pack.

    Through `packs.calibration`, which already answers this for both packs:
    Tone King declares `calibration.signal_paths` selected by `ampType`, and Morgan's
    paths are derived from `amp_modules` and selected by `selectedAmp`. Not
    `space.amp_prefix`, which only knows `selectedAmp` and so would refuse every
    Tone King topology; this is the route the search takes too.
    """
    from packs.calibration import CalibrationError, selected_signal_path
    from packs.loader import load_pack

    try:
        return selected_signal_path(load_pack(space.pack_id), values)
    except CalibrationError as error:
        raise TopologyError(str(error)) from error


def fixed_topology_seed(space, amp: str) -> Dict[Any, Any]:
    """A complete neutral seed with ``amp`` selected and effects frozen off."""
    from match import invert
    from match.benchmark import centre_seed

    seed = centre_seed(space)
    try:
        selection = invert.signal_path_selection(space.pack_id, amp)
    except invert.InversionError as error:
        raise TopologyError(str(error)) from error
    seed = invert.apply_to(seed, selection, space)
    if selected_path(space, seed) != amp:
        raise TopologyError(f"{amp!r} could not be selected in pack {space.pack_id!r}")
    return seed


def tone_topology(values: Mapping, space, amp: str) -> Dict[Any, Any]:
    """Freeze a preset's topology and bypass non-tone effects."""
    fixed = dict(values)
    selected = selected_path(space, fixed)
    if selected != amp:
        raise TopologyError(
            f"the topology selects {selected or 'no recognised amp or signal path'}, "
            f"not {amp}"
        )
    held = pins(space.pack_id)
    pack = None
    for dimension in space.dimensions:
        if dimension.path not in held:
            continue
        value = held[dimension.path]
        if dimension.kind == "enum":
            # Written as a label for readability and converted to the pack's stored
            # form. Not necessarily the form every other value in a topology takes —
            # a decoded seed can hold an enum as an index or a label — but every
            # consumer (spec, apply) goes through the pack and accepts all of
            # them.
            from packs.loader import load_pack

            pack = pack or load_pack(space.pack_id)
            spec = pack.parameters[f"{dimension.module}/{dimension.key}"]
            value = pack.to_stored(spec, value, warnings=[])
        fixed[(dimension.module, dimension.key)] = value
    return fixed


def sampling_dimensions(space, fixed: Mapping,
                        supported: Optional[Iterable] = None):
    """Continuous, live dimensions accepted by this renderer."""
    paths = _supported_paths(supported)
    # A bypass pinned on a continuous control (Tone King's gate threshold and
    # tremolo depth) must not be swept, or the hypercube undoes the bypass.
    pinned = set(PINS_BY_PACK.get(space.pack_id, {}))
    return [dimension for dimension in space.active(fixed)
            if dimension.continuous
            and dimension.path not in pinned
            and (paths is None or dimension.path in paths)]


def neutral_settings(fixed: Mapping, dimensions: Sequence) -> Dict[str, Any]:
    """The fixed topology with every sampled control at its range midpoint."""
    settings = {_path(key): value for key, value in fixed.items()}
    for dimension in dimensions:
        low, high = dimension.bounds()
        settings[dimension.path] = dimension.quantise((low + high) / 2.0)
    return settings


def _supported_paths(supported: Optional[Iterable]) -> Optional[set]:
    if supported is None:
        return None
    return {_path(key) for key in supported}


def _path(key) -> str:
    if isinstance(key, str):
        return key.lstrip("/")
    module, name = key
    return f"{module}/{name}" if module else str(name)
