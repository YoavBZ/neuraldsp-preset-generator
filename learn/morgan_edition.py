"""Which Morgan plugin learn renders through, and how a render reaches Morgan Amps Suite X.

Learn renders Morgan Amps Suite X only (AU `aumf MASX NDSP`, 1.0.0; the user's X-only decision, 2026-12-05).
"original" is Morgan Amps Suite (`NMAS`, 1.1.1), which rendered every record sealed before then. It is a label old
records carry, read through `render_path("original")`; a new render can no longer select it, because the Morgan pack
declares MASX and a render asked for "original" would run X under the original's label. A record's `render_path` is
`render_path()`: X's {bundle, version, server_sha256} (board.RENDER_PATH_RULE).

Three things differ on X, all measured 2026-12-05 (docs/measuring-against-the-plugin.md, "The X editions"):

- X renders exact zeros until the host's main run loop turns once after its first render. The learn-owned bounded
  server does that turn (its MAIN-LOOP-PRIME block), so X always renders through that server.
- X has one `cabStereo` switch where the original has `leftCabStereo` and `rightCabStereo`. Edits and preset files
  keep the original's layout everywhere in learn; the translation happens here, on the way to the plugin
  (`x_edit_dicts`, which refuses a right switch alone) and on the way out of an X preset file (`per_side_cab_stereo`).
- After a setting change, a reused X instance carries the previous setting audibly for about 1.5 s (-16.5 dB in
  the first 0.5 s, -41 dB in the next, -71 dB in the next), where the original settles within 0.5 s. The product's
  `match/renderer_au.py` therefore warms a changed-state render with the pack's `calibration.change_warmup_s`
  (`X_CHANGE_WARMUP_S`, 1 s of the render's own input, discarded). It alone owns that rule.

Learn's X renders are NOT warmed: `EditionRenderer` sets the parent's `change_warmup_s` to 0. That is what every learn render has
done since the board code met 0.7.131 (#673, 2026-12-07), including the shipped generate route's searches and the
canary pinned at release: this class then also tracked the state and overwrote it before the parent looked, so
neither warmed while records said 1 s (the duplicate was removed 2026-12-12). Starting the warm-up here would change the product's audited render path.
Measured 2026-12-12 on the canary preset and riff, isolate=True, a knob change before the render: unwarmed, the
render differs from the board's fresh-process kept render by -22.6 dB in the first 0.25 s, -48 dB to 0.5 s and the
-79 dB floor after; warmed, it matches a warmed fresh first render (-59 to -75 dB) but sits -33 to -43 dB from
the board's kept render throughout (docs/measuring-against-the-plugin.md, "Learn's X renders are not warmed").
"""

from __future__ import annotations

import os
import pathlib
import shutil
import sys
import tempfile

REPO = pathlib.Path(__file__).resolve().parents[1]
EDITION_ENV = "NDSP_MORGAN_EDITION"
EDITIONS = ("x",)                       # what a new render may select
ORIGINAL = "original"                   # the label of records rendered before 2026-12-05; read-only
DEFAULT_EDITION = "x"
X_AUDIO_UNIT = {"type": "aumf", "subtype": "MASX", "manufacturer": "NDSP"}
X_PLUGIN_VERSION = "1.0.0"
X_CAB_STEREO = ("leftCabStereo", "rightCabStereo")
X_CHANGE_WARMUP_S = 1.0
PRESETS_ROOT = pathlib.Path("/Library/Audio/Presets/Neural DSP")
# The X edition's preset folder. Its 108 factory presets carry the original's names and settings: after the cab
# stereo mapping, 106 of 108 are identical and two artist presets have cabStereo off where the original had both
# sides on (2026-12-05). Learn reads presets from here, whichever edition renders.
FACTORY = PRESETS_ROOT / "Morgan Amps Suite X"
ORIGINAL_FACTORY = PRESETS_ROOT / "Morgan Amps Suite"
BOUNDED_SERVER_SOURCE = REPO / "learn" / "au_render_server_bounded.swift"


def edition(name=None):
    """The Morgan edition to render through: `name`, else $NDSP_MORGAN_EDITION, else "x". "original" is refused:
    the Morgan pack declares MASX, so a render asked for it would run X under the original's label."""
    name = name if name is not None else (os.environ.get(EDITION_ENV) or DEFAULT_EDITION)
    if name == ORIGINAL:
        raise ValueError("the original Morgan Amps Suite is retired for new renders (X only since 2026-12-05): "
                         f"unset {EDITION_ENV} or set it to 'x'. Old records keep their 'original' label "
                         "(render_path('original'))")
    if name not in EDITIONS:
        raise ValueError(f"unknown Morgan edition {name!r}; expected one of {EDITIONS}")
    return name


X_BUNDLE = "Morgan Amps Suite X.component"


def server_sha256():
    """The render server's identity in a render path: the sha256 of learn's bounded server source, from which every
    X render's binary is compiled per process (a binary's bytes also follow the Swift toolchain, which renders do not)."""
    import hashlib

    return hashlib.sha256(BOUNDED_SERVER_SOURCE.read_bytes()).hexdigest()


def render_path(name=None, version=None):
    """The value a record's `render_path` carries (`board.RENDER_PATH_RULE`): X's record {bundle, version,
    server_sha256}, `version` the plugin's own when a renderer has read it. `name` "original" gives the label old
    records carry (read only: no renderer selects it)."""
    if name == ORIGINAL:
        return ORIGINAL
    edition(name)
    return {"bundle": X_BUNDLE, "version": version or X_PLUGIN_VERSION, "server_sha256": server_sha256()}


def x_edits(edits):
    """(Pure.) Edits [(module, key, value)] in the original's layout, as X stores them: the two per-side cab stereo
    switches become X's one `cabStereo`, set from the left switch; everything else is unchanged. A right switch alone
    is refused. The left rule is measured: through the board's mono render on the original, (left true, right false)
    rendered bit-identical to (true, true), and (false, true) the same as (false, false); X with cabStereo="true"
    matched (true, false) at -50.0 and -52.4 dB (2026-12-05, two true presets)."""
    out, sides = [], {}
    for m, k, v in edits:
        if m == "cabParameters" and k in X_CAB_STEREO:
            sides[k] = str(v)
        else:
            out.append((m, k, v))
    if sides:
        if "leftCabStereo" not in sides:
            raise ValueError("rightCabStereo without leftCabStereo: Morgan Amps Suite X's cabStereo follows the left")
        out.append(("cabParameters", "cabStereo", sides["leftCabStereo"]))
    return out


def x_edit_dicts(edits):
    """`x_edits` for the server's edit objects [{"module", "key", "value"}]."""
    return [{"module": m, "key": k, "value": v}
            for m, k, v in x_edits([(e["module"], e["key"], e["value"]) for e in edits])]


def per_side_cab_stereo(settings):
    """(Pure.) A preset read from an X file ({"module/key": value} or {(module, key): value}) in the original's layout:
    X's `cabStereo` becomes both per-side switches, unless the file already has them (a legacy-layout file)."""
    tuple_keys = any(isinstance(k, tuple) for k in settings)
    key = (lambda m, k: (m, k)) if tuple_keys else (lambda m, k: f"{m}/{k}")
    out = {k: v for k, v in settings.items() if k != key("cabParameters", "cabStereo")}
    x = settings.get(key("cabParameters", "cabStereo"))
    if x is not None and key("cabParameters", "leftCabStereo") not in settings:
        out[key("cabParameters", "leftCabStereo")] = x
        out[key("cabParameters", "rightCabStereo")] = x
    return out


def build_bounded_server(directory):
    """Compile learn's bounded server (the one with X's MAIN-LOOP-PRIME) into `directory` -> the binary."""
    if str(REPO / "scripts") not in sys.path:
        sys.path.insert(0, str(REPO / "scripts"))
    from _swift import compile_swift
    from match.renderer_au import AudioUnitError

    output = pathlib.Path(directory) / BOUNDED_SERVER_SOURCE.stem
    built, error = compile_swift(BOUNDED_SERVER_SOURCE, output)
    if built is None or built.returncode != 0:
        raise AudioUnitError(f"could not build {BOUNDED_SERVER_SOURCE.name}:\n{error}")
    return output


# Tone King: learn's renderers (every_control.ToneKingRenderer, tk_baseline) drive the original Tone King Imperial
# MKII (TKI2), whose state and presets are binary PARAM records. Tone King X (NTKX) keeps XML in the `toneking_x`
# pack's layout, with chorus depth and rate stored crossed, so porting them is a translation, not a repoint. They
# are retired once the original is uninstalled (the orchestrator's call by the gate, 2026-12-05: no board entry
# renders Tone King) and ported only when a board entry needs Tone King.
ORIGINAL_TONE_KING_COMPONENT = pathlib.Path("/Library/Audio/Plug-Ins/Components/Tone King Imperial MKII.component")
ORIGINAL_TONE_KING_PRESETS = PRESETS_ROOT / "Tone King Imperial MKII"


def tone_king_retired_refusal(component=None, presets=None):
    """Why learn's Tone King renderers cannot run, or None: they need the original Tone King, plugin and presets."""
    component = ORIGINAL_TONE_KING_COMPONENT if component is None else pathlib.Path(component)
    presets = ORIGINAL_TONE_KING_PRESETS if presets is None else pathlib.Path(presets)
    missing = [str(p) for p in (component, presets) if not p.exists()]
    if not missing:
        return None
    return ("learn's Tone King renderers are retired: they drive the original Tone King Imperial MKII, which is not "
            f"installed ({', '.join(missing)} missing). Tone King X keeps another state layout (the toneking_x pack); "
            "port them when a board entry needs Tone King (learn/morgan_edition.py, docs/measuring-against-the-plugin.md)")


def require_original_tone_king():
    why = tone_king_retired_refusal()
    if why:
        raise SystemExit(why)


_CLASS = None


def _edition_renderer_class():
    global _CLASS
    if _CLASS is not None:
        return _CLASS
    from match.renderer_au import AudioUnitRenderer

    class EditionRenderer(AudioUnitRenderer):
        """`AudioUnitRenderer` for Morgan Amps Suite X: loads MASX through learn's bounded server (built into a
        directory it owns, unless a binary is given), writes edits in X's layout (refusing a right cab stereo switch
        alone) and stops a silent first render per process. The change warm-up is the parent's alone; this class
        sets its value to 0 unless the caller passes `change_warmup_s` (the module docstring). Any other pack is the plain
        `AudioUnitRenderer`, byte for byte the same commands."""

        def __init__(self, pack_id="morgan", *args, edition_name=None, **kw):
            self.edition = edition(edition_name) if pack_id == "morgan" else None
            self._edition_bin_dir = None
            self._guarded_process = None
            # Learn's X renders are not warmed (the module docstring); a caller may ask for a warm-up. The
            # parent applies it: this sets only the value it reads.
            warmup = float(kw.pop("change_warmup_s", 0.0))
            if not 0.0 <= warmup <= 10.0:
                raise ValueError("change_warmup_s must be between 0 and 10 seconds")
            if self.edition == "x" and kw.get("binary") is None:
                self._edition_bin_dir = pathlib.Path(tempfile.mkdtemp(prefix="au-bounded-x-"))
                try:
                    kw["binary"] = build_bounded_server(self._edition_bin_dir)
                except BaseException:
                    shutil.rmtree(self._edition_bin_dir, ignore_errors=True)
                    raise
            try:
                super().__init__(pack_id, *args, **kw)
                if self.edition == "x":
                    self.change_warmup_s = warmup
            except BaseException:
                if self._edition_bin_dir is not None:
                    shutil.rmtree(self._edition_bin_dir, ignore_errors=True)
                raise

        @property
        def render_path(self):
            """This renderer's `render_path` record (the plugin's own version once its server has started)."""
            return render_path(self.edition, self._plugin_version) if self.edition else None

        def _one_render(self, di, settings, frames):
            import numpy as np

            audio = super()._one_render(di, settings, frames)
            if self.edition == "x" and self._process is not self._guarded_process:
                # The first render of each X server process: exact zeros for a non-zero input mean the engine never
                # started (MAIN-LOOP-PRIME). Raise before the parent's auto-isolate retry can return the silence.
                self._guarded_process = self._process
                if np.any(np.asarray(di)) and not np.any(np.asarray(audio)):
                    from match.renderer_au import AudioUnitError

                    raise AudioUnitError("Morgan Amps Suite X rendered exact silence on its first render in this "
                                         "process: its engine did not start (MAIN-LOOP-PRIME in "
                                         "learn/au_render_server_bounded.swift)")
            return audio

        def _au_triple(self):
            return dict(X_AUDIO_UNIT) if self.edition == "x" else super()._au_triple()

        def _exchange(self, command, timeout=None):
            if self.edition == "x" and "out" in command and command.get("edits") is not None:
                command = dict(command, edits=x_edit_dicts(command["edits"]))
            return super()._exchange(command, timeout)

        def _renderer_build(self):
            base = super()._renderer_build()
            if self.edition != "x":
                return base
            import hashlib

            # This module translates X's edits: a change to it can change what reaches the plugin.
            return base + "+edition-" + hashlib.sha256(pathlib.Path(__file__).read_bytes()).hexdigest()[:12]

        def _quality_identity(self):
            base = super()._quality_identity()
            return base + ";edition=x" if self.edition == "x" else base

        def close(self):
            try:
                super().close()
            finally:
                if self._edition_bin_dir is not None:
                    shutil.rmtree(self._edition_bin_dir, ignore_errors=True)

    _CLASS = EditionRenderer
    return _CLASS


def __getattr__(name):
    if name == "EditionRenderer":
        return _edition_renderer_class()
    raise AttributeError(name)
