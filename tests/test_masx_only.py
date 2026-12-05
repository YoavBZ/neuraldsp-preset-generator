"""The product is on the X editions only (0.7.131, docs/masx-only-plan.md).

The static check: what ships with the plugin (the skills, their references and the code they run) names Morgan Amps
Suite X and Tone King Imperial MKII X, never the original editions by name or by Audio Unit subtype. What may still
name them is an explicit file:line list, each with its reason (the plan's v2 re-check, amendment 5: no judgement), and
the retired Tone King pack, which is the original's record.
"""

from __future__ import annotations

import json
import pathlib
import re
import subprocess

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
SHIPPED = ("README.md", ".claude-plugin", "skills", "reference", "scripts", "packs", "match", "analysis", "format")
ORIGINAL = re.compile(r"Morgan Amps Suite(?! X)|Tone King Imperial MKII(?! X)|\bNMAS\b|\bTKI2\b")
EXEMPT_DIRS = ("packs/toneking/",)        # the retired original Tone King's record (packs/toneking/manifest.json)
EXEMPT = {
    "format/markers.py:7": "where the format was first read: the original edition's own samples",
    "reference/preset-spec.md:187": "the count of presets the format survey read, across both editions",
    "packs/morgan/warm_start_benchmark_pr12.json:20": "the original's record: the plugin that benchmark rendered",
    "scripts/au_render_server.swift:198": "learn's MAIN-LOOP-PRIME block, kept byte for byte: the originals skip it",
}


def _shipped_files():
    listed = subprocess.run(["git", "ls-files", "--", *SHIPPED], cwd=ROOT, capture_output=True, text=True)
    if listed.returncode != 0:
        pytest.skip("needs a git checkout")
    return [p for p in listed.stdout.splitlines() if (ROOT / p).is_file()]


def _hits():
    hits = {}
    for rel in _shipped_files():
        if rel.startswith(EXEMPT_DIRS):
            continue
        try:
            text = (ROOT / rel).read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue                       # audio and other binaries name nothing
        for number, line in enumerate(text.splitlines(), 1):
            if ORIGINAL.search(line):
                hits[f"{rel}:{number}"] = line.strip()
    return hits


def test_shipped_files_name_only_the_x_editions():
    unexpected = {where: line for where, line in _hits().items() if where not in EXEMPT}
    assert not unexpected, (
        "the original editions named in shipped files (name the X edition, or add file:line to EXEMPT with its "
        f"reason): {unexpected}")


def test_every_exemption_still_points_at_a_naming_line():
    """A stale entry would let the next sentence at that line through unchecked."""
    hits = _hits()
    assert set(EXEMPT) <= set(hits), sorted(set(EXEMPT) - set(hits))


def test_morgan_renders_and_installs_for_morgan_amps_suite_x():
    manifest = json.loads((ROOT / "packs" / "morgan" / "manifest.json").read_text())
    assert manifest["display_name"] == "Morgan Amps Suite X"
    assert {k: manifest["audio_unit"][k] for k in ("type", "subtype", "manufacturer")} == {
        "type": "aumf", "subtype": "MASX", "manufacturer": "NDSP"}
    assert manifest["calibration"]["change_warmup_s"] == 1.0         # learn's X_CHANGE_WARMUP_S
    assert manifest["x_layout"]["audio_unit_subtypes"] == ["MASX"]
    # The basis measured on the original (1.1.1) was removed; Phase 2 measured X's (eq-basis, MQ-basis-ships).
    basis = json.loads((ROOT / "packs" / "morgan" / "eq_basis.json").read_text())
    assert basis["renderer"]["plugin_version"] == "1.0.0"
    assert basis["renderer"]["quality_mode"].endswith(";isolate=true;process=reuse;change_warmup_s=1")


def test_the_phase_2_outcomes_are_applied():
    tk = json.loads((ROOT / "packs" / "toneking_x" / "manifest.json").read_text())["calibration"]
    assert tk["fresh_process_reproducible"] is True and tk["change_warmup_s"] == 0.0
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    import audition

    assert audition.LISTENING_PREROLL_S == 1.5          # past the 48,128-frame warm-up of 1 s


def test_the_renderer_folds_and_warms_for_morgan_from_its_manifest():
    from match.renderer_au import AudioUnitRenderer
    from packs import layout

    made = AudioUnitRenderer("morgan")
    try:
        assert made._au_triple()["subtype"] in layout.subtypes(made._pack())
        assert made.change_warmup_s == 1.0
        assert made._quality_identity().endswith(";change_warmup_s=1")
    finally:
        made.close()
    tk = AudioUnitRenderer("toneking_x")
    try:
        assert tk._au_triple()["subtype"] == "NTKX" and tk.change_warmup_s == 0.0
    finally:
        tk.close()


def test_the_x_folders_are_where_presets_come_from_and_go():
    installing = (ROOT / "reference" / "installing.md").read_text()
    assert "`Morgan Amps Suite X` for pack `morgan`" in installing
    assert "`Tone King Imperial MKII X` for pack" in installing
    skill = (ROOT / "skills" / "generate" / "SKILL.md").read_text()
    assert "Neural DSP/Morgan Amps Suite/" not in skill and "Neural DSP/Tone King Imperial MKII/" not in skill
