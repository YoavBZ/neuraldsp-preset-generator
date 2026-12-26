"""Morgan's renderer for `match`: the installed plugin through the offline render server.

`match.renderer_au` drives `scripts/au_render_server.swift`, which keeps one plugin instance and never tells it that
nobody is listening in real time. Two things follow on Morgan Amps Suite X, both measured on 2026-12-26
(docs/measuring-against-the-plugin.md, "Match on the offline server"):

- once a state switches the effects section off, that render and every later one in the process is exact silence;
- a reused instance carries the last setting into the next render, so a score depends on the order of the search.

`scripts/au_render_server_offline.swift` tells the plugin that it renders offline and opens a new instance for every
render. The same setting then comes back bit for bit, whatever was rendered before it. So this backend reports
`reproducible=True`, and it has no warm-up on a changed state: one that ran only on a change would make a repeated
setting differ from its own first render.

`match_renderer` is the one way `match` gets its plugin renderer: the matcher, the benchmark, the paired reference and
the EQ basis all come through it, because a basis or a paired reference is refused by any other renderer.
"""

from __future__ import annotations

import hashlib
from dataclasses import replace
from typing import Mapping, Optional

from .preroll import PrerolledRenderer
from .renderer import PluginFault, RenderMetadata
from .renderer_au import LAYOUT_SOURCE, PLUGIN_ROOT, RENDERER_SOURCE, AudioUnitError, AudioUnitRenderer

SERVER_SOURCE = PLUGIN_ROOT / "scripts" / "au_render_server_offline.swift"
# Everything that decides what the plugin is sent and which samples come back. The server's source and not its binary:
# the bytes of a build differ by compiler and by Mac, and a basis measured on one would be refused on the next.
BUILD_SOURCES = (
    SERVER_SOURCE,
    RENDERER_SOURCE,
    PLUGIN_ROOT / "match" / "renderer_offline.py",
    PLUGIN_ROOT / "match" / "preroll.py",
    LAYOUT_SOURCE,
    PLUGIN_ROOT / "packs" / "loader.py",            # a human value to the plugin's stored one
    PLUGIN_ROOT / "format" / "translate.py",
)
# Silence rendered before the DI and cut off again. Every render of that server opens with 1,280 exact zeros (27 ms),
# which would cut the DI's first note. 1.5 s is far past them, it is what the listening page uses, and it is enough: 4 s
# instead moves a dry render by nothing that can be heard. The one thing that does move with the length (-35 to -50 dB)
# is the PR12's and SW50R's spring reverb, whose modulator starts with the render: so the length is part of a render's
# identity, and changing it needs a new EQ basis.
LEAD_IN_S = 1.5
NOT_READY = "NOT READY"                             # how that server's error starts when the plugin never sounded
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

    def metadata(self) -> RenderMetadata:
        process = "one new process per render" if self.process_policy == "fresh" else "one process for all renders"
        return replace(super().metadata(), notes=(
            f"{self.pack_id} through {self._au_triple_text()}, {SERVER_SOURCE.name}: a new plugin instance per render, "
            f"told that it renders offline; {process}",
            "the state is written once, before the plugin allocates; the render starts after the plugin has sounded on a "
            "quiet tone and has allocated again",
            "a setting repeats bit for bit, whatever was rendered before it",
        ))

    def _render(self, di, settings: Optional[Mapping]):
        # A value the pack refuses is that candidate's own error and is raised as it is. Whatever fails after it is not.
        self._edit_command(settings)
        try:
            return super()._render(di, settings)
        except AudioUnitError as e:
            raise _fault(e) from e

    def _ensure_server(self) -> None:
        try:
            if self._binary is None:
                binary = self._workdir / SERVER_SOURCE.stem
                self._compile(SERVER_SOURCE, binary)
                self._binary = binary
            super()._ensure_server()
        except AudioUnitError as e:
            raise _fault(e) from e

    def _renderer_build(self) -> str:
        digest = hashlib.sha256()
        for source in BUILD_SOURCES:
            digest.update(source.relative_to(PLUGIN_ROOT).as_posix().encode("utf-8") + b"\0")
            digest.update(source.read_bytes() + b"\0")
        return f"audio-unit-renderer-offline-{digest.hexdigest()[:12]}"

    def _quality_identity(self) -> str:
        return super()._quality_identity().replace("isolate=false", SERVER_IDENTITY)


def _fault(error: AudioUnitError) -> PluginFault:
    what = ("the plugin never started to sound" if NOT_READY in str(error)
            else "the plugin or its render server failed")
    return PluginFault(f"{what}. This is a fault of the plugin or its render server, whatever the settings, so nothing "
                       f"more is rendered and this render gets no score.\n  {error}")


def match_renderer(pack_id: str = "morgan", process_policy: str = "reuse"):
    """The installed plugin as `match` renders it; the caller closes it. Morgan goes through the offline server."""
    if pack_id != "morgan":
        return AudioUnitRenderer(pack_id, process_policy=process_policy)
    return PrerolledRenderer(OfflineRenderer(pack_id, process_policy=process_policy), LEAD_IN_S)


def predates_offline(recorded, current) -> bool:
    """Whether a record is from Morgan's old match renderer (before 0.7.145), on the plugin version installed now."""
    recorded, current = dict(recorded or {}), dict(current or {})
    if (SERVER_IDENTITY not in str(current.get("quality_mode"))
            or SERVER_IDENTITY in str(recorded.get("quality_mode"))):
        return False
    return all(recorded.get(k) == current.get(k) for k in ("renderer_id", "plugin_version"))


PREDATES_OFFLINE = ("before 0.7.145, when Morgan rendered through a reused plugin instance (a setting's sound depended on "
                    "what was rendered before it, and the effects section off left every later render silent); the plugin "
                    "did not change")
