"""Morgan's renderer for `match`: the installed plugin through the offline render server.

`match.renderer_au` drives `scripts/au_render_server.swift`, which keeps one plugin instance and never tells it that
nobody is listening in real time. Two things follow on Morgan Amps Suite X, both measured on 2026-12-26
(docs/measuring-against-the-plugin.md, "Match on the offline server"):

- once a state switches the effects section off, that render and every later one in the process is exact silence;
- a reused instance carries the last setting into the next render, so a score depends on the order of the search.

`scripts/au_render_server_match.swift` tells the plugin that it renders offline and opens a new instance for every
render. The same setting then comes back bit for bit, whatever was rendered before it. So this backend reports
`reproducible=True`, and it has no warm-up on a changed state: one that ran only on a change would make a repeated
setting differ from its own first render.

Before each render that server plays a quiet tone until the plugin sounds. A valid state can give exact zeros on it, so
that says nothing by itself: the DI is rendered anyway and judged here (`OfflineRenderer._render`). Sound is a normal
render. No sound is a silent setting only if a state known to sound does sound and the setting, rendered once more, is
silent again. Anything else is a fault of the plugin and stops the run: no sound is ever accepted from a second try.

`match_renderer` is the one way `match` gets its plugin renderer: the matcher, the benchmark, the paired reference and
the EQ basis all come through it, because a basis or a paired reference is refused by any other renderer.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import replace
from typing import Any, List, Mapping, Optional, Set, Tuple

from .preroll import PrerolledRenderer
from .renderer import PluginFault, RenderMetadata, _hash_audio, canonical_settings
from .renderer_au import PLUGIN_ROOT, RENDERER_SOURCE, AudioUnitError, AudioUnitRenderer

SERVER_SOURCE = PLUGIN_ROOT / "scripts" / "au_render_server_match.swift"
# The code that drives a render. The server's source and not its binary: the bytes of a build differ by compiler and by
# Mac, and a basis measured on one would be refused on the next. What the pack's manifest and its readers decide, the
# edits a value becomes, is hashed as those edits instead (`OfflineRenderer._sent`).
BUILD_SOURCES = (
    SERVER_SOURCE,
    RENDERER_SOURCE,
    PLUGIN_ROOT / "match" / "renderer_offline.py",
    PLUGIN_ROOT / "match" / "preroll.py",
)
# Where each numeric control is read for that hash, as fractions of its range.
GRID = tuple(i / 10 for i in range(11)) + (1 / 3,)
# Silence rendered before the DI and cut off again. A render of that server opens with exact zeros (1,280 of them, 27 ms,
# on Tone King X; not counted on Morgan), which would cut the DI's first note. 1.5 s is what the listening page uses.
# Against 4 s, 7 of 12 dry factory presets rendered the same and 5 moved by -35 to -50 dB, all five with the amp's
# spring reverb up. So the length is part of a render's identity.
LEAD_IN_S = 1.5
# The state that tells a silent setting from a plugin that is down: an amp with every other section off, and the gate
# too, so nothing in it can close on the server's tone.
KNOWN_TO_SOUND = {
    "selectedAmp": "PR12", "ampParameters/sectionActive": True, "pr12Amp/pr12Volume": 50.0,
    "parameters/inputGain": 0.0, "parameters/outputGain": 0.0, "parameters/gateActive": False,
    "parameters/doublerActive": False, "pedalParameters/sectionActive": False, "eqParameters/sectionActive": False,
    "cabParameters/sectionActive": False, "fxParameters/sectionActive": False,
}
PROBE_S = 0.25
NEVER_SOUNDED = "the plugin never started to sound"
SERVER_IDENTITY = "server=offline;instance=new"


class OfflineRenderer(AudioUnitRenderer):
    """`AudioUnitRenderer` through the offline server: a new plugin instance per render, the same samples every time.

    `process_policy="fresh"` also starts a new server process per render. It renders the same thing more slowly."""

    def __init__(self, pack_id: str = "morgan", *, process_policy: str = "reuse"):
        # The server ignores `isolate`; left on auto, a silent first render would be rendered again in a second process.
        super().__init__(pack_id, process_policy=process_policy, isolate=False)
        self.change_warmup_s = 0.0
        self.reproducible = True
        self.band_noise_db = 0.0
        self._build: Optional[str] = None
        self._tone_sounded = True
        self._silent: Set[Tuple[str, str]] = set()      # (setting, DI) shown to be silent
        self.check_renders = 0                          # renders made to show that, on top of the ones asked for

    def metadata(self) -> RenderMetadata:
        process = "one new process per render" if self.process_policy == "fresh" else "one process for all renders"
        return replace(super().metadata(), notes=(
            f"{self.pack_id} through {self._au_triple_text()}, {SERVER_SOURCE.name}: a new plugin instance per render, "
            f"told that it renders offline; {process}",
            "the state is written once, before the plugin allocates; the render starts after the plugin has sounded on a "
            "quiet tone, or has had about a second to, and has allocated again",
            "a setting repeats bit for bit, whatever was rendered before it",
        ))

    def _render(self, di, settings: Optional[Mapping]):
        # A value the pack refuses is that candidate's own error and is raised as it is. Whatever fails after it is not.
        self._edit_command(settings)
        try:
            audio = super()._render(di, settings)
            if not self._tone_sounded and not audio.any():
                self._silent_and_not_down(di, settings)
            return audio
        except AudioUnitError as e:
            raise _fault(e) from e

    def _silent_and_not_down(self, di, settings: Optional[Mapping]) -> None:
        """No sound from the tone nor from the DI: is it the setting, or this plugin instance?

        `KNOWN_TO_SOUND` has to sound in a new instance, and then the setting has to be silent again in another. Two
        renders, once per setting and DI. Sound the second time is a fault, not a result: the first instance was bad."""
        import numpy as np

        asked = canonical_settings(settings), _hash_audio(di)
        if asked in self._silent:
            return
        probe = 0.1 * np.sin(np.arange(round(PROBE_S * self.sample_rate)) * (2 * np.pi * 440.0 / self.sample_rate))
        self.check_renders += 1
        if not super()._render(probe, KNOWN_TO_SOUND).any() and not self._tone_sounded:
            raise AudioUnitError(f"{NEVER_SOUNDED}: this setting gave no sound, and neither did a state known to sound")
        self.check_renders += 1
        if super()._render(di, settings).any():
            raise AudioUnitError("the same setting gave no sound in one plugin instance and sound in another")
        self._silent.add(asked)

    def _exchange(self, command, timeout=None):
        reply = super()._exchange(command, timeout)
        if "out" in command:
            self._tone_sounded = bool(reply["tone_sounded"])
        return reply

    def _ensure_server(self) -> None:
        try:
            if self._binary is None:
                binary = self._workdir / SERVER_SOURCE.stem
                self._compile(SERVER_SOURCE, binary)
                self._binary = binary
            super()._ensure_server()
        except AudioUnitError as e:
            raise _fault(e) from e

    def _read_render(self, path, frames: int):
        try:
            audio = super()._read_render(path, frames)
        except AudioUnitError:
            raise
        except (OSError, RuntimeError) as e:            # soundfile's own error is a RuntimeError
            raise AudioUnitError(f"the render server reported success but its file cannot be read: {e}") from e
        if len(audio) < frames:
            raise AudioUnitError(f"the render server reported success but wrote {len(audio)} of {frames} frames")
        return audio

    def _renderer_build(self) -> str:
        if self._build is None:
            digest = hashlib.sha256()
            for source in BUILD_SOURCES:
                digest.update(source.relative_to(PLUGIN_ROOT).as_posix().encode("utf-8") + b"\0")
                digest.update(source.read_bytes() + b"\0")
            digest.update(json.dumps([self._au_triple(), self._sent()], sort_keys=True).encode("utf-8"))
            self._build = f"audio-unit-renderer-offline-{digest.hexdigest()[:12]}"
        return self._build

    def _sent(self) -> List[Any]:
        """[control, value, what the server is told] over a fixed grid of every writable control, through the render's
        own path: a changed manifest table is another build, and a reworded note or comment is not."""
        kept, rows = list(self.warnings), []
        for path, spec in sorted(self._pack().parameters.items()):
            for value in _grid(spec) if spec.writable else ():
                try:
                    command, _ = self._prepared(self._edit_command({path: value}), None)
                except AudioUnitError:
                    command = {"refused": True}
                rows.append([path, value, command])
        self.warnings[:] = kept                         # notes about the grid, not about anybody's preset
        return rows

    def _quality_identity(self) -> str:
        return super()._quality_identity().replace("isolate=false", SERVER_IDENTITY)


def _grid(spec) -> List[Any]:
    if spec.kind == "switch":
        return [True, False]
    if spec.kind == "enum":                             # by the plugin's own name and by the stored number
        return [form for pair in sorted((spec.members or {}).items()) for form in pair] or [0, 1, 2, 3]
    if spec.kind in ("path", "string"):
        return ["x"]
    low, high = {"rotation": (0.0, 100.0), "fraction": (0.0, 1.0)}.get(spec.kind, (spec.min, spec.max))
    low, high = 0.0 if low is None else low, 1.0 if high is None else high
    return [low + (high - low) * at for at in GRID]


def _fault(error: AudioUnitError) -> PluginFault:
    what = (NEVER_SOUNDED if NEVER_SOUNDED in str(error)
            else "the plugin or its render server failed")
    return PluginFault(f"{what}. This is a fault of the plugin or its render server, whatever the settings, so nothing "
                       f"more is rendered and this render gets no score.\n  {error}")


def match_renderer(pack_id: str = "morgan", process_policy: str = "reuse"):
    """The installed plugin as `match` renders it; the caller closes it. Morgan goes through the offline server."""
    if pack_id != "morgan":
        return AudioUnitRenderer(pack_id, process_policy=process_policy)
    return PrerolledRenderer(OfflineRenderer(pack_id, process_policy=process_policy), LEAD_IN_S)


def new_instance_per_render(identity: Optional[Mapping]) -> bool:
    """Whether a recorded render identity is this renderer's: nothing rendered earlier can be in the sound."""
    return SERVER_IDENTITY in str((identity or {}).get("quality_mode"))


def predates_offline(recorded, current) -> bool:
    """Whether a record is from Morgan's old match renderer (before 0.7.145), on the plugin version installed now."""
    recorded, current = dict(recorded or {}), dict(current or {})
    if not new_instance_per_render(current) or new_instance_per_render(recorded):
        return False
    return all(recorded.get(k) == current.get(k) for k in ("renderer_id", "plugin_version"))


PREDATES_OFFLINE = ("before 0.7.145, when Morgan rendered through a reused plugin instance (a setting's sound depended on "
                    "what was rendered before it, and the effects section off left every later render silent); the plugin "
                    "did not change")
