"""The any-Mac plan's U1 (`learn/product_records.py` and the three learn edits): the sealed records stand in for their
sources only where the sources are absent, a wrong record refuses, set3's `classify` is never imported with GOAT's
sources hidden, the portable recipe is accepted, the factory starts' table rebuilds the menu, the product files are
byte-unchanged, and the ledger row is the code's. Standard library only, apart from the real-data tests (skipped where
the records are absent: CI)."""

import ast
import hashlib
import json
import os
import pathlib
import subprocess
import sys

import pytest

from learn import direct_stems as DS
from learn import full_controls_c1b as C1B
from learn import full_controls_c3 as C3
from learn import product_records as PRC

REPO = pathlib.Path(__file__).resolve().parents[1]
DATA = pathlib.Path("~/ndsp-presets").expanduser()
UNION = {"ac20": {("ac20Amp", "ac20Bright"), ("cabParameters", "leftMicType")}, "pr12": {("pr12Amp", "pr12Mid")}}
LISTS = {"ac20": {"leftMicType": ["3", "8"], "rightMicType": ["4"]}, "pr12": {"leftMicType": ["9", "3"]}}


def sha(b):
    return hashlib.sha256(b).hexdigest()


# --- the pure parts -------------------------------------------------------------------------------------------------------

def test_the_union_record_round_trips():
    doc = PRC.union_doc("c2", UNION)
    assert doc["union"]["ac20"] == ["ac20Amp/ac20Bright", "cabParameters/leftMicType"]
    assert PRC.union_of(json.loads(PRC.dumps(doc))) == UNION


def test_the_mic_lists_compare_with_order():
    assert PRC.same_json(PRC.mics_doc(LISTS), json.loads(PRC.dumps(PRC.mics_doc(LISTS))))
    flipped = {"ac20": {"leftMicType": ["8", "3"], "rightMicType": ["4"]}, "pr12": LISTS["pr12"]}
    assert not PRC.same_json(PRC.mics_doc(LISTS), PRC.mics_doc(flipped))


def test_the_portable_recipe_changes_only_the_average():
    doc = {"plugin_version": "1.0.0", "average": "/Users/x/ndsp-presets/" + PRC.AVERAGE_REL, "average_sha256": "s"}
    raw = json.dumps(doc, indent=1).encode()
    out = json.loads(PRC.portable_recipe(raw))
    assert out == {**doc, "average": PRC.AVERAGE_REL} and list(out) == list(doc)
    with pytest.raises(SystemExit):
        PRC.portable_recipe(raw + b"\n")                       # not the written form
    with pytest.raises(SystemExit):
        PRC.portable_recipe(json.dumps({**doc, "average": "/elsewhere/a.npy"}, indent=1).encode())


def test_read_pinned_refuses_a_wrong_record(tmp_path):
    p = tmp_path / "r.json"
    assert PRC.read_pinned(p, "x", "t") is None
    p.write_bytes(b"{}\n")
    assert PRC.read_pinned(p, sha(b"{}\n"), "t") == {}
    for pin in ("0" * 64, ""):
        with pytest.raises(SystemExit):
            PRC.read_pinned(p, pin, "t")


def _menu():
    return {"pr12": {"clean": {"select": 1, "settings": {"a/x": "0.5", "a/sw": "false", "c/leftCabStereo": "true",
                                                          "a/rev": "0"}}}}


def _values():
    return {("pr12", "clean"): (1, {"selectedAmp": "1", "a/x": "0.5", "a/sw": "true", "a/rev": "0.67",
                                    "c/cabStereo": "true"})}


def test_the_menu_table_holds_only_switches_and_zeros_and_rebuilds_the_menu():
    t = PRC.menu_table(_menu(), {"clean": {"pr12": "factory:A/B"}}, _values())
    assert t["starts"]["pr12|clean"]["overrides"] == {"a/sw": "false", "c/leftCabStereo": "true", "a/rev": "0"}
    assert "0.5" not in json.dumps(t)                              # no factory knob value
    assert PRC.same_json(PRC.menu_from(t, _values()), _menu())     # key order kept
    with pytest.raises(SystemExit):                                # a knob that differs: D7
        PRC.menu_table({"pr12": {"clean": {"select": 1, "settings": {"a/x": "0.6"}}}}, {"clean": {"pr12": "f"}},
                       _values())
    with pytest.raises(SystemExit):                                # another amp
        PRC.menu_table({"pr12": {"clean": {"select": 2, "settings": {}}}}, {"clean": {"pr12": "f"}}, _values())
    with pytest.raises(SystemExit):                                # a key the factory start lacks
        PRC.menu_from(t, {("pr12", "clean"): (1, {"a/sw": "true"})})


def test_write_menu_s_writes_only_the_pinned_menu(tmp_path, monkeypatch):
    """Setup's step on a stand-in factory folder (a real X preset copied, standard library parse)."""
    src = REPO / "samples" / "Example_Clean_PR12.xml"
    fac = tmp_path / "factory" / "A"
    fac.mkdir(parents=True)
    (fac / "B.xml").write_bytes(src.read_bytes())
    sel, vals = PRC.preset_values(src)
    keys = [k for k in vals if "/" in k][:6]
    menu = {"pr12": {"clean": {"select": sel, "settings": {k: vals[k] for k in keys}}}}
    t = PRC.menu_table(menu, {"clean": {"pr12": "factory:A/B"}}, {("pr12", "clean"): (sel, vals)})
    tp = tmp_path / "table.json"
    tp.write_bytes(PRC.dumps(t))
    want = json.dumps(menu).encode()
    monkeypatch.setitem(PRC.PINS, "menu_table", sha(tp.read_bytes()))
    monkeypatch.setitem(PRC.PINS, "menu_s", sha(want))
    out = tmp_path / "home" / "menu-S.json"
    assert PRC.write_menu_s(out, tp, tmp_path / "factory") == sha(want) and out.read_bytes() == want
    monkeypatch.setitem(PRC.PINS, "menu_s", "0" * 64)
    with pytest.raises(SystemExit):
        PRC.write_menu_s(tmp_path / "other.json", tp, tmp_path / "factory")
    assert not (tmp_path / "other.json").exists()


def test_the_recipe_refusal_accepts_the_portable_seal():
    entry = {DS.RECIPE_X_PHASE: {"recipe_sha256": "a" * 64}}
    assert DS.recipe_x_refusal("b" * 64, entry) is not None
    entry[DS.RECIPE_X_PORTABLE_PHASE] = {"recipe_portable_sha256": "b" * 64}
    assert DS.recipe_x_refusal("b" * 64, entry) is None and DS.recipe_x_refusal("a" * 64, entry) is None
    assert DS.recipe_x_refusal("c" * 64, entry) is not None
    assert DS.recipe_x_refusal("b" * 64, {DS.RECIPE_X_PORTABLE_PHASE: {"recipe_portable_sha256": "b" * 64}})


# --- sources present: computed, checked against a record (in process) -----------------------------------------------------

@pytest.fixture
def fake_root(tmp_path, monkeypatch):
    from learn import full_controls_c2 as C2
    from learn import pipeline_fix as P

    out = tmp_path / "pf"
    (out / "c2").mkdir(parents=True)
    (out / "goat").mkdir()
    monkeypatch.setattr(P, "out_dir", lambda root=None: out)
    monkeypatch.setattr(C2, "c2_dir", lambda: out / "c2")
    monkeypatch.setattr(C3, "_STATE", {})
    return out


def test_c3_sources_present_record_absent_is_todays(fake_root, monkeypatch):
    (fake_root / "c2" / "records.json").write_text("{}")
    monkeypatch.setattr(C3, "c2_state", lambda partial=False: {"sha256": "s", "records": [], "outputs": {}})
    monkeypatch.setattr(C3, "trained_union", lambda st: UNION)
    assert C3.c2_sha() == "s" and C3._union_state()[1] == UNION


def test_c3_sources_present_record_must_equal(fake_root, monkeypatch):
    (fake_root / "c2" / "records.json").write_text("{}")
    monkeypatch.setattr(C3, "c2_state", lambda partial=False: {"sha256": "s", "records": [], "outputs": {}})
    monkeypatch.setattr(C3, "trained_union", lambda st: UNION)
    (fake_root / "c3").mkdir()
    b = PRC.dumps(PRC.union_doc("s", UNION))
    (fake_root / "c3" / "trained-union.json").write_bytes(b)
    monkeypatch.setitem(PRC.PINS, "trained_union", sha(b))
    assert C3._union_state() == ("s", UNION)
    monkeypatch.setattr(C3, "_STATE", {})
    b2 = PRC.dumps(PRC.union_doc("other", UNION))
    (fake_root / "c3" / "trained-union.json").write_bytes(b2)
    monkeypatch.setitem(PRC.PINS, "trained_union", sha(b2))
    with pytest.raises(SystemExit):
        C3._union_state()


def test_c3_nothing_here_refuses(fake_root):
    with pytest.raises(SystemExit):
        C3.hold_for("C3-cabS")


def test_mic_lists_sources_present_record_must_equal(fake_root, monkeypatch):
    (fake_root / "goat" / "units.json").write_text("{}")
    monkeypatch.setattr(C1B, "compute_mic_lists", lambda: LISTS)
    assert C1B.mic_lists() == LISTS                                  # no record: today's
    b = PRC.dumps(PRC.mics_doc({**LISTS, "pr12": {"leftMicType": ["3", "9"]}}))
    (fake_root / "goat" / "mic-lists.json").write_bytes(b)
    monkeypatch.setitem(PRC.PINS, "mic_lists", sha(b))
    with pytest.raises(SystemExit):
        C1B.mic_lists()


# --- sources hidden: a test data root in a fresh process (HOME) -----------------------------------------------------------

DRIVER = """
import json, sys
from learn import product_records as PRC
PRC.PINS.update(json.loads(sys.argv[1]))
from learn import full_controls_c1b as C1B, full_controls_c3 as C3
out = {}
try:
    out["union"] = PRC.union_doc(C3.c2_sha(), C3._union_state()[1])["union"]
    C3.hold_for("C3-cabS")
    out["lists"] = C1B.mic_lists()
except SystemExit as e:
    out["refused"] = str(e)
out["imported"] = sorted(m for m in sys.modules if m.split(".")[-1] in ("classify", "goat_ear_page", "night2"))
print(json.dumps(out))
"""


def _hidden(home, pins):
    env = {"HOME": str(home), "PATH": "/usr/bin:/bin"}
    r = subprocess.run([sys.executable, "-c", DRIVER, json.dumps(pins)], cwd=REPO, env=env, capture_output=True,
                       text=True)
    assert r.returncode == 0, r.stderr
    return json.loads(r.stdout)


def _lay(home, union_b, mics_b):
    pf = home / "ndsp-presets" / PRC.PF
    (pf / "c3").mkdir(parents=True)
    (pf / "goat").mkdir(parents=True)
    (pf / "c3" / "trained-union.json").write_bytes(union_b)
    (pf / "goat" / "mic-lists.json").write_bytes(mics_b)


def test_sources_hidden_read_the_records_and_never_import_classify(tmp_path):
    ub, mb = PRC.dumps(PRC.union_doc("c2sha", UNION)), PRC.dumps(PRC.mics_doc(LISTS))
    _lay(tmp_path, ub, mb)
    out = _hidden(tmp_path, {"trained_union": sha(ub), "mic_lists": sha(mb)})
    assert out["union"] == PRC.union_doc("c2sha", UNION)["union"] and out["lists"] == LISTS
    assert out["imported"] == []


def test_sources_hidden_a_wrong_record_refuses(tmp_path):
    ub, mb = PRC.dumps(PRC.union_doc("c2sha", UNION)), PRC.dumps(PRC.mics_doc(LISTS))
    _lay(tmp_path, ub, mb)
    out = _hidden(tmp_path, {"trained_union": "0" * 64, "mic_lists": sha(mb)})
    assert "refused" in out["refused"]


# --- this Mac (skipped where the sources or the records are absent: CI) -----------------------------------------------------

REAL = all((DATA / p).exists() for p in (PRC.TRAINED_UNION, PRC.MIC_LISTS, PRC.MENU_TABLE, PRC.RECIPE_PORTABLE,
                                          PRC.PF + "/c2/records.json", PRC.PF + "/goat/units.json"))
real = pytest.mark.skipif(not REAL or not pathlib.Path(PRC.FACTORY).exists(), reason="no records or sources here")


@real
def test_on_this_mac_computed_equals_record():
    out = PRC.check()
    assert all(v["equal"] for v in out.values()), out


@real
def test_on_this_mac_hidden_sources_give_the_computed_values(tmp_path):
    ub, mb = (DATA / PRC.TRAINED_UNION).read_bytes(), (DATA / PRC.MIC_LISTS).read_bytes()
    _lay(tmp_path, ub, mb)
    out = _hidden(tmp_path, {})
    st = C3.c2_state()
    assert out["union"] == PRC.union_doc(st["sha256"], C3.trained_union(st))["union"]
    assert PRC.same_json(out["lists"], C1B.compute_mic_lists()) and out["imported"] == []


@real
def test_on_this_mac_the_portable_recipe_is_sealed():
    led = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    entry = next(t for t in led["tests"] if t["test_id"] == "board")
    b = (DATA / PRC.RECIPE_PORTABLE).read_bytes()
    assert DS.recipe_x_refusal(sha(b), entry) is None
    assert DS.recipe_x_refusal(sha((DATA / PRC.RECIPE_X).read_bytes()), entry) is None
    assert b"/Users/" not in b


# --- unchanged files, the ledger, the module --------------------------------------------------------------------------------

UNCHANGED = {   # at origin/main 6e0b3265 (the any-Mac U1 brief: byte-unchanged)
    "learn/product_path.py": "235b67fec4382dae9a3b5cbb2a9992fefff2a9465e404578825f5f8e8a8d8f18",
    # moved by the output-level step (B1, 0.7.139; was f60957e5...): outputGain by F84's rule on the rebuild route only;
    # then by brd-tame (0.7.140, Phase 5; was 03360397...): the trim-back and the level condition before it; then by the
    # flow audit's R-1 (2026-12-30; was 08cd7262...): the rebuilt guitar's place read by the phase (`carrier_placement`)
    "learn/product_rebuild.py": "a98e6ca2ff75a8f9c4572bb9ddde253844a2f1f98a37bc10a80321d399fb1b1e",
    # moved by any-Mac U4 (the plan's interpreter choice; was 5e73a967... at 0.7.133, 861f819c): with no product-venv
    # the choice is 0.7.133's, pinned in tests/test_model_preset_route.py; then by B1 (0.7.139; was c1cf6b63...): the
    # rebuild route's output_gain record and its shortfall on the route line; then by brd-tame (0.7.140; was
    # 517a3691...): the docstring and the Note line for a route record made before the trim-back; then by the
    # "audio matching" wording (0.7.142; was 4a4f3a9d...): the docstring, --song's help and the missing-data message;
    # then by the cab stereo note (0.7.146; was 3a0f055b...): a line on stderr after the file is written, no byte of it;
    # then by the words for a refused rebuilt guitar (2026-12-30, R-1; was 60f455c5...): the `Route:` line's reason from
    # carrier.json and the Note line for a folder the older check refused, no byte of a preset; then by the same for
    # route.json's other reasons (2026-12-30; was 4a4d0385...): plain words, and what to do where a user can do something;
    # then by the same words in the notes, the `Search:` line and the warnings (2026-12-30; was c42d25cf...): "the model's"
    # then by that change's review (2026-12-30; was 0cdde220...): what to do about an unreadable search record, and two
    # record forms no code writes no longer stop the script
    # then by PR-5 of the audit's second list: a failed stage's message gives its reason and the research path
    # (2026-12-30; was cb16ce0a...)
    # then by PR-3: a missing song file, or one nothing here can read, is said before the first stage
    # (2026-12-30; was 7f75aa36...)
    # then by PR-2: a work folder answers only the song file and the part it was made with (2026-12-30; was
    # 373ea748...)
    # then by PR-4: a part or file whose every window is near the track's ends gets the one farthest from them
    # (2026-12-30; was 3a45f409...)
    # then by PR-1 and model-2: a window with almost no guitar in it stops before the model's answer
    # (2026-12-30; was adbb1726...)
    # then by model-3: a silent stock render is said (2026-12-30; was 982857d8...)
    # then by RO-2: the writer checks every value against the pack, and stops on one the plugin can't hold
    # (2026-12-30; was ec4775c9...)
    # then by RO-3: an environment made from another lock is refused, and setup named (2026-12-30; was
    # 6bb65eb8...)
    # then by RO-4: a drifted canary is a warning in the summary (2026-12-30; was b81b8835...)
    # then by the review's fixes: words that send nobody to silence, a quiet file called quiet, and the stages
    # run as before PR-5 (2026-12-30; was 7780070d...)
    # then by a failed stage asks for one rerun, and a silent render's warning covers an almost silent one
    # (2026-12-30; was 16398fbc...)
    "scripts/model_preset.py": "bcceedefa46032979c4ea854b2456ff6c0b65fd1e70b3b0d8ff8f3b169e79391",
}


def test_the_product_files_are_unchanged():
    for f, h in UNCHANGED.items():
        assert sha((REPO / f).read_bytes()) == h, f


def test_the_edited_files_are_neither_frozen_nor_pinned():
    from learn import board_fx_run as R
    from learn import board_fx_set as S
    from learn import board_rebuild2 as B2

    edited = {"learn/direct_stems.py", "learn/full_controls_c3.py", "learn/full_controls_c1b.py",
              "learn/product_records.py"}
    for files in (S.FROZEN_FILES, R.PINNED, B2.GUARD_FILES):
        assert not edited & {str(f) for f in files}


def test_the_ledger_row_is_the_declaration():
    led = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    e = next(t for t in led["tests"] if t["test_id"] == "board")
    assert json.loads(json.dumps(e[PRC.KEY])) == json.loads(json.dumps(PRC.declaration()))
    assert set(e[PRC.KEY]["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    assert e[PRC.KEY]["recipe_portable_sha256"] == PRC.PINS["recipe_portable"] == \
        e[DS.RECIPE_X_PORTABLE_PHASE]["recipe_portable_sha256"]
    ks = list(e)
    assert ks.index(PRC.KEY) > ks.index("phase_product_anymac")
    assert all(len(v) == 64 for v in PRC.PINS.values())


def test_the_declaration_is_public_safe():
    text = json.dumps(PRC.declaration(), ensure_ascii=False)
    assert not any(p in text for p in ("/Users/", "~/", "ndsp-presets", ".wav", "yoavbz"))


def test_standard_library_at_import():
    tree = ast.parse((REPO / "learn" / "product_records.py").read_text())
    top = {a.name.split(".")[0] for n in tree.body if isinstance(n, ast.Import) for a in n.names}
    top |= {n.module.split(".")[0] for n in tree.body if isinstance(n, ast.ImportFrom) and n.module}
    assert top <= {"__future__", "argparse", "hashlib", "json", "pathlib", "sys"}
