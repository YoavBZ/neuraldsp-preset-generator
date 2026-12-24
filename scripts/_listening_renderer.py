"""The plugin renderer both listening tools use (audition.py, render_listening_guitar.py)."""

from __future__ import annotations

import contextlib
import hashlib
import pathlib

from _cli import die

# Tone King X's own render server, learn/au_render_server_offline.swift byte for byte: it tells the plugin that it renders
# offline, without which a change of amp channel, or the effects section off, leaves every render silent (its header).
TONE_KING_X_SERVER = pathlib.Path(__file__).resolve().parent / "au_render_server_offline.swift"
LEAD_ZEROS = 1280            # the exact zeros every render of that server starts with: a pre-roll must hold them
NOT_READY = "render failed: NOT READY"      # that server's error, as the renderer raises it: the plugin never sounded


def listening_renderer(pack_id: str):
    """An `AudioUnitRenderer` that starts a new plugin process per render; the caller closes it.

    Tone King X gets `TONE_KING_X_SERVER`, built into the renderer's own work folder, so `close` removes it. That server
    ignores `isolate`, but the renderer does not: left on auto, it takes a silent first render for a plugin that needs
    isolating, starts a second process and renders again. A preset that is silent there is silent, so auto is off."""
    from match.renderer_au import AudioUnitRenderer

    if pack_id != "toneking_x":
        return AudioUnitRenderer(pack_id, process_policy="fresh")
    renderer = AudioUnitRenderer(pack_id, process_policy="fresh", isolate=True)
    try:
        binary = renderer._workdir / TONE_KING_X_SERVER.stem
        renderer._compile(TONE_KING_X_SERVER, binary)
        renderer._binary = binary
    except BaseException:
        renderer.close()
        raise
    return renderer


def check_preroll(pack_id: str, seconds: float) -> None:
    """Refuse a pre-roll that would let Tone King X's opening zeros into what is heard."""
    from match.renderer_au import SAMPLE_RATE

    if pack_id == "toneking_x" and round(seconds * SAMPLE_RATE) < LEAD_ZEROS:
        raise ValueError(f"--preroll-s {seconds:g} is too short for Tone King X: every render opens with "
                         f"{1000 * LEAD_ZEROS / SAMPLE_RATE:.0f} ms of exact zeros, which would cut the DI's first notes. "
                         "Leave it at the default")


def render_server(pack_id: str) -> dict:
    """What a render record adds for Tone King X: the server's source file. The renderer's own note there describes
    `isolate`, which this server ignores. Nothing for any other pack."""
    if pack_id != "toneking_x":
        return {}
    return {"render_server": {"file": TONE_KING_X_SERVER.name,
                              "sha256": hashlib.sha256(TONE_KING_X_SERVER.read_bytes()).hexdigest()}}


@contextlib.contextmanager
def stop_on_plugin_fault(pack_id: str, name: str):
    """Around rendering `name`: on Tone King X, whatever the plugin or its server fails at stops the tool with a message
    that says whose fault it is. Any other pack's error passes as it is."""
    from match.renderer_au import AudioUnitError

    try:
        yield
    except AudioUnitError as e:
        if pack_id != "toneking_x":
            raise
        what = "the plugin never started to sound" if NOT_READY in str(e) else "the plugin or its render server failed"
        die(f"{name} was not rendered: {what}. This is a fault of the plugin or its render server, whatever the preset; "
            f"it does not mean the preset is silent.\n  {e}")
