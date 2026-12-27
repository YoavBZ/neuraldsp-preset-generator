"""apply_spec on a Morgan Amps Suite X layout template: the pack's names reach X's keys (0.7.131)."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys

import pytest

from format.parser import parse_file
from format.structured import build
from packs import layout as L
from packs.loader import load_pack
from tests import morgan_x_fixture as F

ROOT = pathlib.Path(__file__).resolve().parents[1]
APPLY = ROOT / "scripts" / "apply_spec.py"
CAB = "cabParameters"


def _template(tmp_path, data: bytes, name="t.xml"):
    path = tmp_path / name
    path.write_bytes(data)
    return path


def _apply(template, out, *, spec=None, recipes=(), dry=False):
    cmd = [sys.executable, str(APPLY), "--template", str(template), "--out", str(out)]
    if spec is not None:
        spec_path = out.with_suffix(".spec.json")
        spec_path.write_text(json.dumps({"parameters": spec}))
        cmd += ["--spec", str(spec_path)]
    for r in recipes:
        cmd += ["--recipe", r]
    if dry:
        cmd.append("--dry-run")
    return subprocess.run(cmd, capture_output=True, text=True)


def _canonical(path):
    items = [(L.path_of(*k), p.value) for k, p in build(parse_file(str(path))).by_path.items()]
    return dict(L.canonical_items(load_pack("morgan"), items))


def _stored(path):
    return {L.path_of(*k): p.value for k, p in build(parse_file(str(path))).by_path.items()}


def _cab(key, value):
    return {"module": CAB, "key": key, "value": value}


def test_the_left_switch_is_written_to_xs_cab_stereo(tmp_path):
    out = tmp_path / "o.xml"
    r = _apply(_template(tmp_path, F.x_bytes("false")), out,
               spec=[_cab("leftCabStereo", True), _cab("rightCabStereo", True)])
    assert r.returncode == 0, r.stderr
    # Only the note for stereo on with the doubler off (packs/set_by_plugin.py).
    assert r.stderr.count("warning") == 1 and "check the cab's stereo switch" in r.stderr
    assert f"{CAB}/cabStereo" in r.stdout
    stored = _stored(out)
    assert stored[f"{CAB}/cabStereo"] == "true"
    assert f"{CAB}/leftCabStereo" not in stored and f"{CAB}/rightCabStereo" not in stored
    assert _canonical(out)[f"{CAB}/rightCabStereo"] == "true"


@pytest.mark.parametrize("left, right", [(True, False), (False, True)])
def test_a_right_switch_that_differs_is_not_written_and_warned(tmp_path, left, right):
    out = tmp_path / "o.xml"
    r = _apply(_template(tmp_path, F.x_bytes("false")), out,
               spec=[_cab("rightCabStereo", right), _cab("leftCabStereo", left)])
    assert r.returncode == 0, r.stderr
    assert "rightCabStereo" in r.stderr and "was not written" in r.stderr
    assert _stored(out)[f"{CAB}/cabStereo"] == str(left).lower()


def test_a_right_switch_alone_is_checked_against_the_template(tmp_path):
    out = tmp_path / "o.xml"
    r = _apply(_template(tmp_path, F.x_bytes("true")), out, spec=[_cab("rightCabStereo", True)])
    assert r.returncode == 0 and "warning" not in r.stderr
    r = _apply(_template(tmp_path, F.x_bytes("true")), tmp_path / "p.xml", spec=[_cab("rightCabStereo", False)])
    assert r.returncode == 0 and "was not written" in r.stderr


def test_the_crunch_start_applies_to_an_x_template(tmp_path):
    """Today's failure on X's factory files ('leftCabStereo is not present in this template'), on the fixture."""
    x_out, legacy_out = tmp_path / "x.xml", tmp_path / "legacy.xml"
    recipes = ("dry/pr12", "start/crunch-pr12")
    r = _apply(_template(tmp_path, F.x_bytes("true"), "x-t.xml"), x_out, recipes=recipes)
    assert r.returncode == 0, r.stderr
    r = _apply(_template(tmp_path, F.legacy_bytes("true"), "l-t.xml"), legacy_out, recipes=recipes)
    assert r.returncode == 0, r.stderr
    x, legacy = _canonical(x_out), _canonical(legacy_out)
    x.pop("/version"), legacy.pop("/version")
    assert x == legacy
    assert x[f"{CAB}/leftCabStereo"] == "false"           # crunch-pr12 turns it off on both


def test_a_dry_run_on_x_reports_and_writes_nothing(tmp_path):
    out = tmp_path / "o.xml"
    r = _apply(_template(tmp_path, F.x_bytes("false")), out, spec=[_cab("leftCabStereo", True)], dry=True)
    assert r.returncode == 0 and "Dry run" in r.stdout and not out.exists()


def test_legacy_template_with_cab_stereo_on_warns(tmp_path):
    out = tmp_path / "o.xml"
    r = _apply(_template(tmp_path, F.legacy_bytes("false")), out, spec=[_cab("leftCabStereo", True)])
    assert r.returncode == 0, r.stderr
    assert "original edition's layout" in r.stderr and "X edition's own" in r.stderr
    assert _stored(out)[f"{CAB}/leftCabStereo"] == "true"     # written as asked, in the file's own layout


@pytest.mark.parametrize("data", [F.legacy_bytes("false"), F.x_bytes("true")])
def test_no_stereo_warning_when_off_or_on_an_x_template(tmp_path, data):
    out = tmp_path / "o.xml"
    r = _apply(_template(tmp_path, data), out, spec=[{"module": "pr12Amp", "key": "pr12Volume", "value": 40}])
    assert r.returncode == 0, r.stderr
    assert "layout" not in r.stderr


def test_the_shipped_samples_have_cab_stereo_off():
    """Why the legacy warning is quiet on the product's own fallback templates."""
    for sample in sorted((ROOT / "samples").glob("*.xml")):
        stored = _stored(sample)
        assert stored.get(f"{CAB}/leftCabStereo") == stored.get(f"{CAB}/rightCabStereo") == "false", sample.name


def test_an_x_only_key_is_still_refused_by_its_pack_name(tmp_path):
    r = _apply(_template(tmp_path, F.legacy_bytes()), tmp_path / "o.xml", spec=[_cab("cabStereo", True)])
    assert r.returncode != 0 and "not present in this template" in (r.stdout + r.stderr)
    r = _apply(_template(tmp_path, F.x_bytes()), tmp_path / "p.xml", spec=[_cab("cabStereo", True)])
    assert r.returncode != 0 and "not a parameter" in (r.stdout + r.stderr)
