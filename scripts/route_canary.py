#!/usr/bin/env python3
"""One fixed canary render for a song-file `generate` run (product-parity audit, sec. 6, 2026-12-07).

    python scripts/route_canary.py --out WORK_DIR/canary.json        # the main venv (numpy, soundfile, the plugin)

The search does not repeat its draw when the renderer moves by even 1e-8, so a run records what its renderer
did on a fixed input: the shipped example preset (`samples/Example_Clean_PR12.xml`) with its time effects off,
through the shipped open-chord riff (`samples/riffs/chords.flac`, 10 s, sha256 checked against riffs.json), on
the renderer the route's stages use (`learn.cc_build.new_renderer`: a render slot, the recipe check, Morgan Amps
Suite X through learn's bounded server), in a new process: one discarded priming render, then the kept one
(2 renders). The record holds the kept render's sha256, the plugin and its version, the server's sha256, and
whether the sha256 is the one pinned at release for that render path (`RELEASE_PINS`). It is beside the run:
`model_preset.py` goes on without it.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN_ROOT))

SCHEMA = "product-canary-1"
PRESET = PLUGIN_ROOT / "samples" / "Example_Clean_PR12.xml"
DI = PLUGIN_ROOT / "samples" / "riffs" / "chords.flac"
RIFFS = PLUGIN_ROOT / "samples" / "riffs" / "riffs.json"
TIME_EFFECTS_OFF = {("reverb", "reverbActive"): "false", ("delay", "delayActive"): "false",
                    ("tremolo", "tremoloActive"): "false", ("parameters", "doublerActive"): "false"}
# The kept render's sha256 measured at release, per render path "bundle|version|server sha256" (0.7.132, 2026-12-07,
# on the machine the parity ran on). Another value on the same path means the renderer drifted.
RELEASE_PINS = {
    "Morgan Amps Suite X.component|1.0.0|a4bff5118236e81b088c9f33cb945fd9fd770a92c5a327d00aa7a3653a2dfd3c":
        "b6e1edc42aaadfdf84b4fe6698b8787f741d9b7c31aaf05897c045e88a179053",
}


def path_key(rp) -> str:
    """(Pure.) A render path record {bundle, version, server_sha256} as one string."""
    if isinstance(rp, dict):
        return f"{rp.get('bundle')}|{rp.get('version')}|{rp.get('server_sha256')}"
    return str(rp)


def same_as_release(key: str, sha: str):
    """(Pure.) True or False against the release pin for this render path; None when none is pinned."""
    return None if key not in RELEASE_PINS else RELEASE_PINS[key] == sha


def file_sha(p) -> str:
    return hashlib.sha256(pathlib.Path(p).read_bytes()).hexdigest()


def di_checked():
    import numpy as np
    import soundfile as sf

    want = json.loads(RIFFS.read_text())["riffs"]["chords"]["sha256"]
    if file_sha(DI) != want:
        raise SystemExit(f"{DI.name} is not the shipped riff (sha256 {want[:12]})")
    x, sr = sf.read(str(DI), dtype="float32", always_2d=False)
    if sr != 48000:
        raise SystemExit(f"{DI.name} is at {sr} Hz, not 48 kHz")
    return np.ascontiguousarray(x if x.ndim == 1 else x.mean(1), np.float32)


def render():
    """-> (kept render float64, render path record). 2 renders in one new renderer process."""
    import numpy as np
    from packs.loader import load_pack

    from learn import cc_build as CB
    from learn import r1_ear as R1

    sel, ed = R1.parse_preset(PRESET, load_pack("morgan"))
    ed = {**ed, **TIME_EFFECTS_OFF}
    di = di_checked()
    rr = CB.new_renderer()
    try:
        rr.render(di, sel, ed)
        y = np.asarray(rr.render(di, sel, ed), np.float64)
        rp = rr.render_path
    finally:
        rr.close()
    return y, rp


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--out", type=pathlib.Path, required=True)
    a = ap.parse_args(argv)
    import numpy as np

    from learn import audibility_measure as AM

    t0 = time.time()
    y, rp = render()
    sha = AM.audio_sha(y)
    key = path_key(rp)
    peak = float(np.max(np.abs(y))) if len(y) else 0.0
    rec = {"schema": SCHEMA, "render_sha256": sha, "render_path": key,
           "plugin": (rp or {}).get("bundle") if isinstance(rp, dict) else str(rp),
           "plugin_version": (rp or {}).get("version") if isinstance(rp, dict) else None,
           "same_as_release": same_as_release(key, sha), "renders": 2,
           "preset": PRESET.name, "preset_sha256": file_sha(PRESET), "di": DI.name, "di_sha256": file_sha(DI),
           "time_effects_off": ["/".join(k) for k in TIME_EFFECTS_OFF], "samples": int(len(y)),
           "peak_dbfs": round(20 * np.log10(peak), 3) if peak > 0 else None,
           "seconds": round(time.time() - t0, 2), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    a.out.parent.mkdir(parents=True, exist_ok=True)
    tmp = a.out.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec, indent=1) + "\n")
    tmp.replace(a.out)
    print(f"CANARY: {sha[:12]} on {key}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
