"""Inspect Morgan commands at the handoff revision. No plugin, audio, Swift build or model needed."""
import io
import json
from pathlib import Path
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from match.renderer_au import AudioUnitRenderer
from learn.morgan_edition import EditionRenderer


def probe(label, renderer):
    renderer._readline = lambda timeout: {"ok": True}
    seconds = []
    try:
        for i, amp in enumerate((1, 1, 2, 2)):
            if i in (0, 3):
                renderer._process = SimpleNamespace(stdin=io.StringIO())
            renderer._exchange({
                "selectAmp": amp,
                "out": "example",
                "edits": [{"module": "cabParameters", "key": "leftCabStereo", "value": "true"}],
            }, timeout=10)
            cmd = json.loads(renderer._process.stdin.getvalue().splitlines()[-1])
            seconds.append(cmd.get("warmup", 0.0))
        print(label, renderer._au_triple()["subtype"], getattr(renderer, "render_path", None), seconds)
    finally:
        renderer._process = None
        renderer.close()


if __name__ == "__main__":
    options = dict(binary=Path("unused"), workdir=Path("."))
    probe("base", AudioUnitRenderer("morgan", **options))
    for name in ("x", "original"):
        probe(name, EditionRenderer("morgan", edition_name=name, **options))
