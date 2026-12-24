"""Render a Morgan or Tone King X listening alternative in a fresh AU process.

Use before building a comparison whenever the active amp may be AC20. The
private output record binds the exact DI, settings, audio and renderer policy.
No earlier audition or judgment is changed by a new render.

Supply either a full effective settings JSON object or a plugin preset. A
preset is read whole, every declared writable control and not just search
dimensions, in the pack's own control names whichever edition's layout it is
in (`packs/layout.py`), and rendered as knob edits on the plugin's own state.
Morgan renders on Morgan Amps Suite X and Tone King on Tone King Imperial MKII X
(`--pack toneking_x`); the original Tone King's pack is retired, so its files are
refused here. For a plugin that omits opening notes while starting, --preroll-s
renders silence before the DI and crops exactly those frames from the output;
Tone King X opens every render with 27 ms of exact zeros, so it refuses less.
The sidecar records both the audible DI and the longer render-input hash, and for
Tone King X the render server it used.
"""
from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from _cli import guarded, renderer_paths
from build_rab_audition import _write_audio, _write_text


def _sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


# Below this peak (-120 dBFS) a render is silence. The quietest real answer seen,
# a guitar all but turned off by a no-DI search, peaked at 1.4e-4.
SILENCE_PEAK = 1e-6


def _silent_preroll(di, sample_rate: int, seconds: float):
    """Start the plugin on silence without replaying or shifting the audible DI."""
    import numpy as np

    if not 0.0 <= seconds <= 10.0:
        raise ValueError("--preroll-s must be between 0 and 10 seconds")
    frames = round(seconds * sample_rate)
    if frames == 0:
        return di, 0
    return np.concatenate((np.zeros(frames, dtype=np.asarray(di).dtype), di)), frames


# The control that says which amp or channel a preset plays, per pack this renders.
SELECTORS = {"morgan": "/selectedAmp", "toneking_x": "ampParameters/ampChannel"}
PACKS = tuple(SELECTORS)


def _selector(pack):
    if pack.pack_id not in SELECTORS:
        raise ValueError(f"listening renders {', '.join(PACKS)} presets, not {pack.display_name}"
                         + (f": {pack.retired['note']}" if pack.retired else ""))
    return pack.parameters[SELECTORS[pack.pack_id]]


def _amp(settings, pack):
    selector = _selector(pack)
    selected = settings.get(selector.path, settings.get("/" + selector.path))
    if selected is None:
        raise ValueError(f"{pack.display_name} settings need an explicit {selector.path}")
    stored = pack.to_stored(selector, selected)
    return selector.members[stored]


def _all_writable_settings(settings, pack, supported, *, warnings=None):
    """Preserve every supplied writable control, including non-search controls."""
    applied = {}
    for name, value in settings.items():
        if not isinstance(name, str) or not name or name == "/":
            raise ValueError(f"invalid setting path {name!r}")
        path = name[1:] if name.startswith("/") else name
        if not path or path.startswith("/"):
            raise ValueError(f"invalid setting path {name!r}")
        if path in NOT_RENDERED:
            continue
        spec = pack.parameters.get("/" + path if "/" not in path else path)
        if spec is None or not spec.writable or (supported is not None and path not in supported):
            raise ValueError(f"unsupported or read-only setting {name!r}")
        if path in applied and applied[path] != value:
            raise ValueError(f"conflicting spellings for setting {path!r}")
        pack.to_stored(spec, value, warnings=warnings)
        applied[path] = value
    selector = _selector(pack).path
    if selector not in applied:
        raise ValueError(f"effective settings omit {selector}")
    return applied


# Writable in the preset file but not a control of the plugin's state: sending
# it to the plugin fails ("no name attribute"), and it changes no sound.
NOT_RENDERED = {"name"}


def _settings_from_preset(path, pack, supported, *, warnings=None):
    """Read a complete Morgan or Tone King X preset before applying knob edits.

    Read in the pack's control names (`packs.layout.canonical_items`): an X-layout
    Morgan file's one `cabStereo` reads as both per-side switches, and its tags and
    custom-IR flags, which are no controls, are skipped."""
    _selector(pack)                      # a pack this renders, or the reason it does not
    from format.parser import parse_file
    from format.structured import build
    from format.translate import from_binary
    from packs import layout
    from packs.loader import detect_pack

    preset = build(parse_file(str(path)))
    detected = detect_pack(preset.file_header)
    if detected is None or detected.pack_id != pack.pack_id:
        raise ValueError(f"{path} is not a {pack.display_name} preset")
    items = [(layout.path_of(p.module_path, p.key), p.value) for p in preset.parameters]
    values = {}
    for full, stored in layout.canonical_items(pack, items):
        spec = pack.parameters.get(full)
        name = full[1:] if full.startswith("/") else full
        if spec is None:
            raise ValueError(f"preset contains an undeclared control: {name}")
        if not spec.writable or name in NOT_RENDERED:
            continue
        if supported is not None and name not in supported:
            raise ValueError(f"preset control cannot be rendered: {name}")
        value = from_binary(spec.kind, stored, spec.unit)
        if name in values and values[name] != value:
            raise ValueError(f"preset states conflicting values for {name}")
        values[name] = value
    selector = _selector(pack).path
    if selector not in values:
        raise ValueError(f"{pack.display_name} preset omits {selector}")
    required = {spec.path for spec in pack.parameters.values()
                if spec.writable and spec.path not in NOT_RENDERED}
    missing = sorted(required - values.keys())
    if missing:
        names = ", ".join(missing[:5])
        suffix = f" (and {len(missing) - 5} more)" if len(missing) > 5 else ""
        raise ValueError(f"preset omits {len(missing)} writable control(s): {names}{suffix}; "
                         "rendering it would substitute plugin defaults")
    # Opaque enums read from this exact preset are preserved as stored. Their
    # musical meaning is still unknown; keep the warning in the render record.
    return _all_writable_settings(values, pack, supported,
                                  warnings=[] if warnings is None else warnings)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", choices=PACKS, default="morgan")
    parser.add_argument("--di", required=True, type=pathlib.Path)
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument("--settings-json", type=pathlib.Path,
                             help="full effective settings as one JSON object")
    input_group.add_argument("--preset", type=pathlib.Path,
                             help="a preset of the pack: every writable control is applied")
    parser.add_argument("--settings-key", help="dot-separated object path within settings JSON, e.g. settings.ac20")
    parser.add_argument("--preroll-s", type=float, default=1.5,
                        help="render this much silence before the DI, then crop it from the output "
                             "(default 1.5, the listening page's: on the X editions it keeps the warm-up's "
                             "tail and Tone King X's silent opening out of the audio)")
    parser.add_argument("--out", required=True, type=pathlib.Path,
                        help="new private WAV under runs/")
    args = parser.parse_args()
    if not 0.0 <= args.preroll_s <= 10.0:
        raise ValueError("--preroll-s must be between 0 and 10 seconds")
    di_path = args.di.expanduser().resolve()
    source_path = (args.settings_json or args.preset).expanduser().resolve()
    out = args.out.expanduser().resolve()
    if args.settings_key and args.preset:
        raise ValueError("--settings-key applies only to --settings-json")
    if out.suffix.lower() != ".wav" or ROOT / "runs" not in out.parents:
        raise ValueError("--out must be a new private WAV under this project's runs/")
    sidecar = out.with_suffix(out.suffix + ".render.json")
    if out.exists() or sidecar.exists() or out in (di_path, source_path):
        raise ValueError("output already exists or aliases an input")
    if not source_path.is_file():
        raise ValueError(f"input settings or preset does not exist: {source_path}")
    settings = None
    if args.settings_json:
        settings = json.loads(source_path.read_text())
        if args.settings_key:
            for key in args.settings_key.split("."):
                if not isinstance(settings, dict) or key not in settings:
                    raise ValueError(f"settings key {args.settings_key!r} is missing")
                settings = settings[key]
        if not isinstance(settings, dict):
            raise ValueError("settings JSON must be an object")
    from packs.loader import load_pack
    pack = load_pack(args.pack)
    from analysis import io
    from match.renderer import _hash_audio
    from _listening_renderer import check_preroll, listening_renderer, render_server, stop_on_plugin_fault

    check_preroll(args.pack, args.preroll_s)
    source_sha = _sha(source_path)
    di_sha = _sha(di_path)
    source_warnings = []
    mapped = (_settings_from_preset(source_path, pack, None,
                                    warnings=source_warnings) if args.preset
              else _all_writable_settings(settings, pack, None))
    amp = _amp(mapped, pack)
    di_audio = io.load(di_path)
    di = di_audio.mono()
    with (stop_on_plugin_fault(args.pack, source_path.name),
          contextlib.closing(listening_renderer(args.pack)) as renderer):
        metadata = renderer.metadata()
        if "process=fresh" not in metadata.quality_mode:
            raise ValueError("renderer did not report a fresh process")
        if di_audio.sample_rate != metadata.sample_rate:
            raise ValueError("DI and renderer sample rates differ")
        render_di, preroll_frames = _silent_preroll(di, metadata.sample_rate, args.preroll_s)
        supported = renderer_paths(renderer)
        if supported is not None:
            unsupported = sorted(set(mapped) - supported)
            if unsupported:
                raise ValueError(f"preset control cannot be rendered: {unsupported[0]}")
        result = renderer.render(render_di, mapped, di_sha256=_hash_audio(render_di))
        if len(result.audio) != len(render_di):
            raise ValueError("renderer returned the wrong number of frames")
        audible = result.audio[preroll_frames:]
        # A peak, not "any sample non-zero": one stray denormal is not a guitar.
        if not len(audible) or float(abs(audible).max()) < SILENCE_PEAK:
            raise ValueError("the preset rendered silence; no listening alternative was written")
        if _sha(source_path) != source_sha or _sha(di_path) != di_sha:
            raise ValueError("the preset/settings or DI changed during rendering")
        out.parent.mkdir(parents=True, exist_ok=True)
        _write_audio(out, audible, metadata.sample_rate)
        record = {"schema": "listening-fresh-render-v1", "amp_model": amp,
                  "process_policy": "fresh", "pack": args.pack,
                  "audio": {"path": str(out), "sha256": _sha(out)},
                  "di": {"path": str(di_path), "sha256": di_sha,
                         "audio_sha256": _hash_audio(di)},
                  "render_input": {"audio_sha256": _hash_audio(render_di),
                                   "leading_silence_frames": preroll_frames,
                                   "cropped_start_frame": preroll_frames},
                  "settings": ({"path": str(source_path), "sha256": source_sha,
                                "key": args.settings_key} if args.settings_json else None),
                  "preset": ({"path": str(source_path), "sha256": source_sha}
                             if args.preset else None),
                  "state_source": "plugin_base_with_edits",
                  "state_preflight": None,
                  "applied_settings": mapped,
                  "source_warnings": source_warnings,
                  "renderer": metadata.as_dict(),
                  **render_server(args.pack)}
        _write_text(sidecar, json.dumps(record, indent=2, allow_nan=False) + "\n")
        print(json.dumps({"audio": str(out), "record": str(sidecar),
                          "amp_model": amp, "process_policy": "fresh"}))


if __name__ == "__main__":
    guarded(main)
