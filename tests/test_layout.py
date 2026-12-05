"""The X editions' layout bridge (`packs/layout.py`): an X-layout file reads in the pack's own control names."""

from __future__ import annotations

import pytest

from format.parser import parse
from format.structured import build
from packs import layout as L
from packs.loader import PackError, detect_pack, load_pack
from tests import morgan_x_fixture as F

CAB = "cabParameters"


def _items(buf: bytes):
    return [(L.path_of(p.module_path, p.key), p.value) for p in build(parse(buf)).parameters]


@pytest.mark.parametrize("stereo", ["false", "true"])
def test_x_layout_and_legacy_files_give_equal_canonical_values(stereo):
    pack = load_pack("morgan")
    legacy = dict(L.canonical_items(pack, _items(F.legacy_bytes(stereo))))
    x = dict(L.canonical_items(pack, _items(F.x_bytes(stereo))))
    assert legacy.pop("/version") and x.pop("/version")
    assert x == legacy
    assert x[f"{CAB}/leftCabStereo"] == x[f"{CAB}/rightCabStereo"] == stereo
    assert set(x) <= set(pack.parameters)          # every key read is a declared control


def test_a_legacy_file_passes_through_unchanged():
    pack = load_pack("morgan")
    items = _items(F.legacy_bytes("true"))
    assert L.canonical_items(pack, items) == items
    assert not L.is_x_file(pack, [p for p, _ in items])


def test_the_x_file_is_recognised_and_its_tags_and_flags_are_not_controls():
    pack = load_pack("morgan")
    items = _items(F.x_bytes())
    present = [p for p, _ in items]
    assert L.is_x_file(pack, present)
    assert "/value" in present and f"{CAB}/leftIsCustomIR" in present
    read = [p for p, _ in L.canonical_items(pack, items)]
    assert "/value" not in read and f"{CAB}/leftIsCustomIR" not in read and f"{CAB}/cabStereo" not in read


def test_holder_names_the_key_a_file_keeps_a_control_under():
    pack = load_pack("morgan")
    x = [p for p, _ in _items(F.x_bytes())]
    legacy = [p for p, _ in _items(F.legacy_bytes())]
    assert L.holder(pack, f"{CAB}/leftCabStereo", x) == f"{CAB}/cabStereo"
    assert L.holder(pack, f"{CAB}/rightCabStereo", x) == f"{CAB}/cabStereo"
    assert L.holder(pack, f"{CAB}/leftCabStereo", legacy) == f"{CAB}/leftCabStereo"
    assert L.holder(pack, "pr12Amp/pr12Volume", x) == "pr12Amp/pr12Volume"
    assert L.holder(pack, "nothing/here", x) is None
    assert L.followers(pack) == {f"{CAB}/rightCabStereo"}


def _edit(key, value, module=CAB):
    return {"module": module, "key": key, "value": value}


def test_edits_fold_like_learns_x_edits():
    """Same edits, same order as learn's `x_edits` (a71065c0): others in order, cabStereo last, from the left."""
    pack = load_pack("morgan")
    edits = [_edit("leftCabStereo", "true"), _edit("pr12Bass", "0.4", "pr12Amp"),
             _edit("rightCabStereo", "true"), _edit("leftMicType", "3")]
    folded, warnings = L.fold_edits(pack, edits)
    assert folded == [_edit("pr12Bass", "0.4", "pr12Amp"), _edit("leftMicType", "3"), _edit("cabStereo", "true")]
    assert warnings == []
    assert L.fold_edits(pack, [_edit("pr12Bass", "0.4", "pr12Amp")]) == ([_edit("pr12Bass", "0.4", "pr12Amp")], [])


@pytest.mark.parametrize("left, right, x", [("true", "false", "true"), ("false", "true", "false")])
def test_unequal_sides_follow_the_left_and_warn(left, right, x):
    folded, warnings = L.fold_edits(load_pack("morgan"), [_edit("rightCabStereo", right), _edit("leftCabStereo", left)])
    assert folded == [_edit("cabStereo", x)]
    assert len(warnings) == 1 and "follows" in warnings[0]


def test_a_right_switch_alone_is_dropped_with_a_warning():
    folded, warnings = L.fold_edits(load_pack("morgan"), [_edit("rightCabStereo", "true")])
    assert folded == [] and "not written" in warnings[0]


def test_a_pack_with_no_x_layout_changes_nothing():
    pack = load_pack("toneking")
    edits = [_edit("leftCabStereo", "true")]
    assert L.fold_edits(pack, edits) == (edits, [])
    assert L.subtypes(pack) == frozenset() and L.merged(pack) == {}


def test_tone_king_x_skips_its_tags_only():
    pack = load_pack("toneking_x")
    assert L.not_controls(pack) == {"/value"} and L.merged(pack) == {}
    items = [("/value", "Clean"), ("ampParameters/ampChannel", "false")]
    assert L.canonical_items(pack, items) == [("ampParameters/ampChannel", "false")]


def test_the_manifests_name_the_subtypes_and_the_retired_pack():
    assert L.subtypes(load_pack("morgan")) == {"MASX"}
    retired = load_pack("toneking").retired
    assert retired["successor"] == "toneking_x" and "Tone King Imperial MKII X" in retired["note"]
    assert not load_pack("morgan").retired and not load_pack("toneking_x").retired
    assert detect_pack("morgan-x").pack_id == "morgan"


@pytest.mark.parametrize("block, said", [
    ({"merged": {"cabParameters/leftCabStereo": ["cabParameters/rightCabStereo"]}}, "declared parameter, not an X key"),
    ({"merged": {"cabParameters/cabStereo": ["cabParameters/nope"]}}, "not a declared parameter"),
    ({"not_controls": ["cabParameters/leftCabStereo"]}, "not_controls"),
    ({"audio_unit_subtypes": ["MASXX"]}, "four-character"),
])
def test_a_bad_x_layout_block_is_named(block, said):
    problems = L.validate(block, load_pack("morgan").parameters)
    assert any(said in p for p in problems), problems


def test_the_loader_refuses_a_bad_block(tmp_path, monkeypatch):
    import json

    from packs import loader

    raw = json.loads((loader.PACKS_DIR / "morgan" / "manifest.json").read_text())
    raw["x_layout"]["merged"] = {"cabParameters/cabStereo": ["cabParameters/nope"]}
    (tmp_path / "morgan").mkdir()
    (tmp_path / "morgan" / "manifest.json").write_text(json.dumps(raw))
    monkeypatch.setattr(loader, "PACKS_DIR", tmp_path)
    with pytest.raises(PackError, match="x_layout"):
        loader.load_pack("morgan")
