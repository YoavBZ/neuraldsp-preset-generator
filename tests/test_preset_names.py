"""The X editions' preset-name rule (packs/preset_names.py): 4-35 characters of letters, digits, spaces and
# % ( ) ~ ' - ^ _ $ ! { } @ &; anything else raises "Invalid Preset Name(s)" at start-up (checked 2026-12-05)."""

from __future__ import annotations

import json
import pathlib
import subprocess
import sys

import pytest

from packs import preset_names as N
from packs.loader import load_pack
from tests import morgan_x_fixture as F

ROOT = pathlib.Path(__file__).resolve().parents[1]
RULE = {"min": 4, "max": 35, "specials": "#%()~'-^_$!{}@&"}


@pytest.mark.parametrize("pack_id", ["morgan", "toneking_x"])
def test_both_x_packs_declare_the_rule(pack_id):
    assert load_pack(pack_id).preset_name_rule == RULE


def test_the_retired_pack_has_no_rule():
    assert load_pack("toneking").preset_name_rule == {}


@pytest.mark.parametrize("name", ["Hotel California Lead", "abcd", "x" * 35, "Lead #2 (live) ~ 50% & more!",
                                  "Rhythm_{a}@$^'"])
def test_an_accepted_name_is_unchanged(name):
    assert N.problems(name, RULE) == [] and N.sanitize(name, RULE) == (name, [])


@pytest.mark.parametrize("name, want", [
    ("Lo", "Lo__"),
    ("", "Preset"),
    ("???", "Preset"),
    ("x" * 40, "x" * 35),
    ("AC/DC: Back In Black", "AC-DC- Back In Black"),
    ("Café Crème", "Cafe Creme"),
    ("a.b,c+d", "a-b-c-d"),
    ("Long name that ends right at a space here", "Long name that ends right at a spac"),
    ("ab?", "ab-_"),
])
def test_a_refused_name_becomes_the_nearest_accepted_one(name, want):
    fixed, why = N.sanitize(name, RULE)
    assert fixed == want and why
    assert N.problems(fixed, RULE) == []


def test_preset_folders_are_recognised():
    assert N.in_preset_folder(pathlib.Path("/Library/Audio/Presets/Neural DSP/Morgan Amps Suite X/User/a.xml"))
    assert N.in_preset_folder(pathlib.Path("~/Documents/Neural DSP/Morgan Amps Suite X/User/a.xml"))
    assert not N.in_preset_folder(pathlib.Path("/tmp/runs/a.xml"))


def test_a_bad_rule_is_named():
    assert N.validate({"min": 5, "max": 4, "specials": ""}) and N.validate({"min": 4, "max": 35})
    assert N.validate(RULE) == []


def _apply(template, out, name):
    return subprocess.run([sys.executable, str(ROOT / "scripts" / "apply_spec.py"), "--template", str(template),
                           "--out", str(out), "--name", name, "--spec", str(_spec(out))],
                          capture_output=True, text=True)


def _spec(out):
    path = out.parent / "spec.json"
    path.write_text(json.dumps({"parameters": [{"module": "pr12Amp", "key": "pr12Volume", "value": 40}]}))
    return path


def _stored_name(path):
    from format.parser import parse_file
    from format.structured import build

    return build(parse_file(str(path))).by_path[("", "name")].value


def test_apply_spec_writes_an_accepted_name_and_says_so(tmp_path):
    template = tmp_path / "t.xml"
    template.write_bytes(F.x_bytes())
    out = tmp_path / "o.xml"
    done = _apply(template, out, "AC/DC: Back In Black")
    assert done.returncode == 0, done.stderr
    assert "becomes 'AC-DC- Back In Black'" in done.stderr
    assert _stored_name(out) == "AC-DC- Back In Black"
    assert out.exists()                                  # outside a preset folder the file name is the caller's


def test_apply_spec_renames_the_file_it_installs(tmp_path):
    folder = tmp_path / "Audio" / "Presets" / "Neural DSP" / "Morgan Amps Suite X" / "User"
    folder.mkdir(parents=True)
    template = tmp_path / "t.xml"
    template.write_bytes(F.legacy_bytes())
    done = _apply(template, folder / "Hotel: Lead.xml", "Hotel Lead")
    assert done.returncode == 0, done.stderr
    assert "writing 'Hotel- Lead.xml' instead of 'Hotel: Lead.xml'" in done.stderr
    assert (folder / "Hotel- Lead.xml").exists() and not (folder / "Hotel: Lead.xml").exists()
    assert _stored_name(folder / "Hotel- Lead.xml") == "Hotel Lead"


def test_a_tone_king_x_name_is_held_to_the_rule_too(tmp_path):
    from tests.test_toneking_x import _preset

    template = tmp_path / "t.xml"
    template.write_bytes(_preset())
    out = tmp_path / "o.xml"
    done = subprocess.run([sys.executable, str(ROOT / "scripts" / "apply_spec.py"), "--template", str(template),
                           "--out", str(out), "--name", "TK", "--recipe", "dry/toneking"],
                          capture_output=True, text=True)
    if done.returncode != 0 and "not present in this template" in done.stderr:
        spec = tmp_path / "s.json"
        spec.write_text(json.dumps({"parameters": [{"module": "ampParameters", "key": "rhythmVolume",
                                                    "value": 40}]}))
        done = subprocess.run([sys.executable, str(ROOT / "scripts" / "apply_spec.py"), "--template",
                               str(template), "--out", str(out), "--name", "TK", "--spec", str(spec)],
                              capture_output=True, text=True)
    assert done.returncode == 0, done.stderr
    assert _stored_name(out) == "TK__" and "becomes 'TK__'" in done.stderr


def test_model_preset_holds_the_name_and_the_installed_file_name(tmp_path, capsys):
    sys.path.insert(0, str(ROOT / "scripts"))
    import model_preset as M

    folder = tmp_path / "Presets" / "Neural DSP" / "Morgan Amps Suite X" / "User"
    assert M.installed_path(folder / "a.xml") == folder / "a___.xml"
    assert M.installed_path(tmp_path / "a.xml") == tmp_path / "a.xml"
    out = tmp_path / "m.xml"
    result = {"amp": "pr12", "cls": "clean", "select": 1, "settings": {"parameters/outputGain": "7.3"}}
    M.write_preset(result, out, "Song: Verse/Chorus", ROOT / "samples" / "Example_Clean_PR12.xml")
    assert _stored_name(out) == "Song- Verse-Chorus"
    assert "becomes 'Song- Verse-Chorus'" in capsys.readouterr().err
