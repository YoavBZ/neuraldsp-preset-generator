"""A Morgan Amps Suite X layout file built from the shipped original-layout sample.

No factory preset ships with the repository, so tests make X's layout here, the way X saves it:
the header `morgan-x`, empty `subModels` children left out, one `cabStereo` switch and the two
`*IsCustomIR` flags where the original has `leftCabStereo` and `rightCabStereo`, and browser tags
(a `tags` node of `tag` children, each with one `value`).
"""

from __future__ import annotations

import pathlib

from tests.test_valuetree import _read, _write, _x_layout

ROOT = pathlib.Path(__file__).resolve().parents[1]
SAMPLE = ROOT / "samples" / "Example_Clean_PR12.xml"
TAGS = ("Clean", "Ambient")


def text(value: str) -> bytes:
    """A JUCE string property value."""
    raw = value.encode() + b"\x00"
    return bytes([1, len(raw) + 1, 5]) + raw


def _cab_x(node, stereo: str):
    kind, props, children = node
    if kind == "cabParameters":
        kept = [(k, v) for k, v in props if k not in ("leftCabStereo", "rightCabStereo")]
        props = kept + [("cabStereo", text(stereo)), ("leftIsCustomIR", text("false")),
                        ("rightIsCustomIR", text("false"))]
    return kind, props, [_cab_x(c, stereo) for c in children]


def _set(node, key: str, value: str):
    kind, props, children = node
    props = [(k, text(value) if k == key else v) for k, v in props]
    return kind, props, [_set(c, key, value) for c in children]


def legacy_bytes(stereo: str = "false") -> bytes:
    """The shipped sample (original layout), with both cab stereo switches at `stereo`."""
    tree = _read(SAMPLE.read_bytes())[0]
    tree = _set(_set(tree, "leftCabStereo", stereo), "rightCabStereo", stereo)
    return _write(tree)


def x_bytes(stereo: str = "false", tags=TAGS) -> bytes:
    """The shipped sample re-laid as Morgan Amps Suite X saves it, cabStereo at `stereo`."""
    kind, props, children = _x_layout(_cab_x(_read(SAMPLE.read_bytes())[0], stereo))
    assert kind == "morgan"
    tag_node = ("tags", [], [("tag", [("value", text(t))], []) for t in tags])
    return _write(("morgan-x", props, [tag_node] + children))
