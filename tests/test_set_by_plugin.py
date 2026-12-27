"""The writer sets cab stereo as the X plugins do when a spec changes the doubler (packs/set_by_plugin.py)."""

import json
import pathlib
import subprocess
import sys

import pytest

from format.parser import parse_file
from format.structured import build
from packs import set_by_plugin as P
from packs.loader import list_packs, load_pack
from tests import morgan_x_fixture as F

ROOT = pathlib.Path(__file__).resolve().parents[1]
STEREO, DOUBLER = "cabParameters/cabStereo", "parameters/doublerActive"
CHECK = "check the cab's stereo switch after loading this preset"
CANT = "off with the doubler on can't be loaded from a preset"


def template(tmp_path, doubler, stereo, legacy=False):
    tree = F._read((F.legacy_bytes if legacy else F.x_bytes)(stereo))[0]
    path = tmp_path / "t.xml"
    path.write_bytes(F._write(F._set(tree, "doublerActive", doubler)))
    return path


def apply(tmp_path, start, doubler=None, stereo=None, right=None, raw=False, extra=()):
    entries = [{"module": m, "key": k, "value": str(v).lower() if raw else v, **({"raw": True} if raw else {})}
               for m, k, v in (("parameters", "doublerActive", doubler), ("cabParameters", "leftCabStereo", stereo),
                               ("cabParameters", "rightCabStereo", right)) if v is not None] + list(extra)
    spec, out = tmp_path / "s.json", tmp_path / "o.xml"
    spec.write_text(json.dumps({"parameters": entries}))
    r = subprocess.run([sys.executable, str(ROOT / "scripts/apply_spec.py"), "--template", str(start), "--spec",
                        str(spec), "--out", str(out), "--force"], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    got = {f"{m}/{k}": p.value for (m, k), p in build(parse_file(str(out))).by_path.items()}
    return got, r


@pytest.mark.parametrize("before, after", [("false", True), ("true", False)])
def test_a_changed_doubler_takes_stereo_with_it_and_says_so(tmp_path, before, after):
    got, r = apply(tmp_path, template(tmp_path, before, before), doubler=after)
    assert got[STEREO] == got[DOUBLER] == str(after).lower()
    line = next(x for x in r.stdout.splitlines() if STEREO in x)
    assert "set with parameters/doublerActive, as the plugin does" in line
    assert "warning" not in r.stderr


@pytest.mark.parametrize("before", ["false", "true"])
@pytest.mark.parametrize("raw", [False, True])
def test_doubler_on_with_stereo_off_is_written_on_and_warned(tmp_path, before, raw):
    got, r = apply(tmp_path, template(tmp_path, before, before), doubler=True, stereo=False, right=False, raw=raw)
    assert got[STEREO] == got[DOUBLER] == "true"
    assert r.stderr.count("warning") == 1 and CANT in r.stderr


@pytest.mark.parametrize("before", ["false", "true"])
def test_doubler_off_with_stereo_on_is_written_with_the_note(tmp_path, before):
    got, r = apply(tmp_path, template(tmp_path, before, before), doubler=False, stereo=True, right=True)
    assert got[STEREO] == "true" and got[DOUBLER] == "false"
    assert r.stderr.count("warning") == 1 and CHECK in r.stderr
    assert "not checked in the plugin's own preset browser" in r.stderr


@pytest.mark.parametrize("doubler, stereo", [(d, s) for d in ("false", "true") for s in ("false", "true")])
def test_a_doubler_left_alone_or_said_again_writes_nothing_extra(tmp_path, doubler, stereo):
    start = template(tmp_path, doubler, stereo)
    gain = {"module": "parameters", "key": "outputGain", "value": -3}
    for said in (None, doubler == "true"):
        got, r = apply(tmp_path, start, doubler=said, extra=[gain])
        assert got[STEREO] == stereo and got[DOUBLER] == doubler
        assert STEREO not in r.stdout and "warning" not in r.stderr


def test_stereo_off_alone_on_a_doubler_on_template_is_written_as_asked_and_warned(tmp_path):
    got, r = apply(tmp_path, template(tmp_path, "true", "true"), stereo=False)
    assert got[STEREO] == "false" and "will play on" in r.stderr and CANT in r.stderr


def test_a_legacy_layout_template_gets_both_switches(tmp_path):
    got, _ = apply(tmp_path, template(tmp_path, "false", "false", legacy=True), doubler=True)
    assert got["cabParameters/leftCabStereo"] == got["cabParameters/rightCabStereo"] == "true"


def test_tone_king_x_goes_through_the_same_place():
    pack = load_pack("toneking_x")
    off, on = {DOUBLER: "false", STEREO: "false"}, {DOUBLER: "true", STEREO: "false"}
    assert P.settle(pack, off, on, {DOUBLER}) == ({STEREO: ("true", DOUBLER)}, [])
    assert P.settle(pack, on, on, {DOUBLER}) == ({}, [])
    assert P.settle(pack, off, off, set()) == ({}, [])


def test_both_x_packs_state_it_and_morgans_search_condition_agrees():
    said = {p: load_pack(p).set_by_plugin for p in list_packs()}
    assert {p for p, s in said.items() if s} == {"morgan", "toneking_x"}
    morgan = said["morgan"][DOUBLER]
    assert {k: morgan[k] for k in ("why", "check")} == {k: said["toneking_x"][DOUBLER][k] for k in ("why", "check")}
    rows = {c: r for c, r in load_pack("morgan").search_conditions.items() if isinstance(r, dict) and "set_by" in r}
    assert sorted(rows) == sorted(morgan["controls"])
    assert all(r == {"set_by": DOUBLER, "to": True, "why": morgan["why"]} for r in rows.values())


@pytest.mark.parametrize("block, why", [
    ([], "must be an object"),
    ({"parameters/outputGain": {"controls": [STEREO], "why": "x", "check": "x"}}, "not a declared switch"),
    ({DOUBLER: {"controls": [STEREO], "why": "x"}}, "needs"),
    ({DOUBLER: {"controls": [], "why": "x", "check": "x"}}, "no controls"),
    ({DOUBLER: {"controls": ["cabParameters/nope"], "why": "x", "check": "x"}}, "not a declared control"),
    ({DOUBLER: {"controls": [STEREO], "why": " ", "check": "x"}}, "no `why` text"),
])
def test_a_block_that_makes_no_sense_is_refused(block, why):
    assert any(why in p for p in P.validate(block, load_pack("toneking_x").parameters))
