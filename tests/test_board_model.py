"""brd-model's runner (`learn/board_model.py`, T3 unit U1): the argv of section 2 (amendment 4), the class and its
refusals, the static import closure and the files' check against main, the declaration's check, one run a song, the
first two songs' check, the folder rule and collect's refusals (amendment 5). Pure parts only; nothing runs. Test keys
are plainly made up; no numpy."""

import argparse
import json
import pathlib
import subprocess
import sys

import pytest

from learn import board as B
from learn import board_model as M

REPO = pathlib.Path(__file__).resolve().parents[1]
BUILT = {"tag": "aaaaaaaaaaaa", "kind": "built", "song": "/x/songs/aaaaaaaaaaaa/song.wav", "span": [0.0, 10.0],
         "class_answer": "crunch"}
REAL = {"tag": "bbbbbbbbbbbb", "kind": "real", "song": "/x/made-up.mp3", "sha256": "0" * 64, "span": [157.7, 181.0],
        "title": "Made-Up Song", "artist": "Made-Up Band", "part": "solo", "guitar": None}
SEEDS = ("11", "12")
DATA = {k: str(i) * 64 for i, k in enumerate(B.model_data_keys(SEEDS), 1)}


def research(cls="crunch", spec=None, xml="1" * 64, run="made"):
    return {"run": run, "cls": cls, "spec": spec or {"name": "x", "parameters": []}, "preset_class": cls,
            "xml_sha256": xml, "amp": "sw50r"}


def now_preset(on=False, xml="1" * 64):
    return {"settings": {"delay/delayActive": "true" if on else "false", "sw50rAmp/sw50rGain": "0.5"},
            "xml_sha256": xml}


def plan_of(songs=None):
    songs = songs or {"aaaaaaaaaaaa": M.plan_song(BUILT, research(), now_preset(), "/py", "/s", "/w1", "/o1"),
                      "bbbbbbbbbbbb": M.plan_song(REAL, research("clean"), now_preset(), "/py", "/s", "/w2", "/o2")}
    return {"schema": M.PLAN_SCHEMA, "commit": "c" * 40, "model_data": dict(DATA), "songs": songs}


# --- the argv and the class ---------------------------------------------------------------------------------------------

def test_the_argv_is_section_2s_for_a_built_and_a_real_song():
    b = M.song_argv(BUILT, "crunch", "/py", "/r/scripts/model_preset.py", "/w", "/w/model.xml")
    assert b == ["/py", "/r/scripts/model_preset.py", "--song", BUILT["song"], "--cls", "crunch", "--work", "/w",
                 "--out", "/w/model.xml", "--start", "0"]
    r = M.song_argv(REAL, "clean", "/py", "/r/scripts/model_preset.py", "/w", "/w/model.xml")
    assert r[-5:] == ["--part", "157.700000", "181.000000", "--part-from", "the user"]
    for a in (b, r):                             # the version and the delay reader stay at their defaults
        assert "--version" not in a and "--delay-reader" not in a and "--force" not in a
    assert B.MODEL_PART_FROM == "the user" and tuple(b[-2:]) == B.MODEL_BUILT_WINDOW
    with pytest.raises(SystemExit):
        M.song_argv(BUILT, "heavy", "/py", "/s", "/w", "/o")


class Seen(dict):
    def __init__(self, *a):
        super().__init__(*a)
        self.read = set()

    def __getitem__(self, k):
        self.read.add(k)
        return super().__getitem__(k)

    def get(self, k, d=None):
        self.read.add(k)
        return super().get(k, d)


def test_entry_inputs_is_the_only_source_of_the_song_and_the_span(tmp_path):
    root = B.board_root(tmp_path)
    s = {"tag": B.tag("made-up-unit"), "kind": "built", "class": "clean", "span": [0.0, 10.0], "excerpt": [0.0, 10.0],
         "carrier": B.CARRIER_TRUE, "added_in": 1, "status": "open",
         "seen_by": {"models": [], "lender_session": "s", "label_source": "l", "carrier_recipe": B.CARRIER_TRUE}}
    board = {"songs": [s]}
    inp = B.entry_inputs(board, s["tag"], root)
    seen = Seen(inp)
    argv = M.song_argv(seen, inp["class_answer"], "/py", "/s", "/w", "/o")
    assert seen.read <= {"tag", "kind", "song", "span"}          # nothing else is read
    assert argv[argv.index("--song") + 1] == str(B.song_dir(s["tag"], root) / "song.wav")
    assert not any("truth" in a for a in argv)
    real = Seen(REAL)
    argv = M.song_argv(real, "crunch", "/py", "/s", "/w", "/o")
    assert real.read <= {"tag", "kind", "song", "span"} and argv[3] == REAL["song"]


def test_the_class_comes_from_the_class_line_or_brd_nows_research_run():
    b = M.plan_song(BUILT, research("clean"), now_preset(), "/py", "/s", "/w", "/o")
    assert b["cls"] == "crunch" and b["cls_from"] == "class_answer" and b["research_cls"] == "clean"
    r = M.plan_song(REAL, research("clean", run="qwert"), now_preset(), "/py", "/s", "/w", "/o")
    assert r["cls"] == "clean" and r["cls_from"] == "brd-now research run qwert" and r["song_sha256"] == "0" * 64
    assert r["argv"][r["argv"].index("--cls") + 1] == "clean" and r["spec_effects"] == []


def test_plan_refuses_a_class_an_effect_in_the_spec_and_a_time_effect_on():
    with pytest.raises(SystemExit, match="not clean or crunch"):
        M.plan_song(REAL, research("heavy"), now_preset(), "/py", "/s", "/w", "/o")
    with pytest.raises(SystemExit, match="not clean or crunch"):
        M.plan_song(BUILT, research(""), now_preset(), "/py", "/s", "/w", "/o")
    for p in ({"module": "delay", "key": "delayMix", "value": 0.2}, {"module": "parameters", "key": "doublerActive"},
              {"module": "sw50rAmp", "key": "sw50rReverb", "value": 0.1}):
        with pytest.raises(SystemExit, match="effects"):
            M.plan_song(REAL, research(spec={"parameters": [p]}), now_preset(), "/py", "/s", "/w", "/o")
    ok = {"parameters": [{"module": "sw50rAmp", "key": "sw50rMid", "value": 0.6},
                         {"module": "drive2", "key": "drive2Gain", "value": 0.3}]}
    assert M.plan_song(REAL, research(spec=ok), now_preset(), "/py", "/s", "/w", "/o")["spec_effects"] == []
    with pytest.raises(SystemExit, match="time effects on"):
        M.plan_song(REAL, research(), now_preset(on=True), "/py", "/s", "/w", "/o")
    with pytest.raises(SystemExit, match="not its chosen research run"):
        M.plan_song(REAL, research(), now_preset(xml="2" * 64), "/py", "/s", "/w", "/o")


def test_now_research_reads_the_chosen_run_and_refuses_a_song_without_one():
    c = {"chosen": {"t1": "abcde"}, "runs": {"abcde": {"excluded": False, "result": {"gain_class": " Crunch",
                                                                                     "spec": {"parameters": []}},
                                                      "preset": {"class": "crunch", "xml_sha256": "1" * 64,
                                                                 "amp": "ac20"}}}}
    r = M.now_research(c, "t1")
    assert r["cls"] == "crunch" and r["run"] == "abcde" and r["amp"] == "ac20"
    with pytest.raises(SystemExit):
        M.now_research(c, "t2")
    c["runs"]["abcde"]["excluded"] = True
    with pytest.raises(SystemExit):
        M.now_research(c, "t1")


# --- the files, the declaration, the frozen run ----------------------------------------------------------------------------

def test_the_import_closure_follows_lazy_relative_and_from_imports(tmp_path):
    (tmp_path / "learn").mkdir()
    (tmp_path / "scripts").mkdir()
    (tmp_path / "learn" / "__init__.py").write_text("")
    (tmp_path / "scripts" / "go.py").write_text("import json\nfrom _helper import x\n"
                                                "def f():\n    from learn import deep as D\n")
    (tmp_path / "scripts" / "_helper.py").write_text("x = 1\n")
    (tmp_path / "learn" / "deep.py").write_text("def g():\n    import learn.deeper\n    from . import rel\n")
    (tmp_path / "learn" / "deeper.py").write_text("import numpy\n")
    (tmp_path / "learn" / "rel.py").write_text("")
    (tmp_path / "learn" / "unused.py").write_text("")
    got = M.import_closure(tmp_path, ("scripts/go.py",))
    assert got == ["learn/__init__.py", "learn/deep.py", "learn/deeper.py", "learn/rel.py", "scripts/_helper.py",
                   "scripts/go.py"]


def test_the_real_closure_holds_the_scripts_stages_and_their_modules():
    got = M.import_closure(REPO)
    for f in ("scripts/model_preset.py", "learn/product_path.py", "scripts/_cli.py", "learn/pipeline_fix.py",
              "learn/full_controls_c3.py", "learn/loudness_step.py", "learn/knob_ceiling.py", "format/parser.py",
              "learn/direct_stems.py", "learn/amp_di_compare.py"):
        assert f in got
    # The clean route's review, A3 option (a): brd-model's frozen recipe (learn/product_path.py's closure) stays free
    # of the board's modules. The rebuild route (learn/product_rebuild.py) may import them; it sits outside this
    # closure, and tests/test_product_rebuild.py's no-git, no-ledger test covers it instead.
    assert "learn/board.py" not in got and "learn/board_model.py" not in got
    assert "learn/product_rebuild.py" not in got and "learn/product_parity.py" not in got


def test_files_refusal_wants_every_file_equal_to_mains():
    here = {"a.py": "1" * 64, "b.py": "2" * 64}
    assert M.files_refusal(here, dict(here)) is None
    assert "differ" in M.files_refusal(here, {"a.py": "1" * 64, "b.py": "3" * 64})
    assert "not on origin/main" in M.files_refusal(here, {"a.py": "1" * 64, "b.py": None})
    assert "missing here" in M.files_refusal({"a.py": None}, {"a.py": "1" * 64})
    assert M.files_refusal({}, {}) is not None


def test_run_refuses_without_the_declaration_on_origin_board():
    assert "no phase_board_model" in M.declared_refusal(None)
    assert "no phase_board_model" in M.declared_refusal({"phase_board": {}})
    led = json.loads((REPO / B.LEDGER_PATH).read_text())
    entry = next(t for t in led["tests"] if t["test_id"] == B.LEDGER_ID)
    assert M.declared_refusal(entry) is None                     # this branch's ledger holds the reviewed declaration
    bad = json.loads(json.dumps(entry))
    bad[B.KEY_MODEL_AMEND]["entry"]["version"] = "xlst_mdxc"
    assert "'entry'" in M.declared_refusal(bad)
    bad = json.loads(json.dumps(entry))
    bad[B.KEY_MODEL_AMEND]["model_data"]["files"]["adopted"] = "other.json"
    assert "'model_data'" in M.declared_refusal(bad)
    base_only = {k: v for k, v in entry.items() if k != B.KEY_MODEL_AMEND}   # the amendment not pushed yet
    assert "phase_board_model's 'entry' is not this code's" in M.declared_refusal(base_only)
    no_base = {k: v for k, v in entry.items() if k != B.KEY_MODEL}
    assert "no phase_board_model" in M.declared_refusal(no_base)


def test_the_data_root_must_be_the_one_the_stages_read(tmp_path):
    assert M.data_root_refusal(None) is None
    assert M.data_root_refusal("~/ndsp-presets") is None
    assert "is not" in M.data_root_refusal(tmp_path)


# --- one run a song, the first two ----------------------------------------------------------------------------------------

def test_the_plans_model_data_check_takes_the_keys_in_any_order():
    seeds = (20261042, 20261043)
    data = {k: "a" * 64 for k in ("adopted", "hold_state", "input_lufs", "net_20261042", "net_20261043", "s_table",
                                  "stock_dis")}
    assert M.data_refusal(data, seeds) is None                   # sorted keys: the order the real plan read them
    assert "is not" in M.data_refusal({k: v for k, v in data.items() if k != "s_table"}, seeds)
    assert "is not" in M.data_refusal({k: v for k, v in data.items() if k != "hold_state"}, seeds)
    assert "no sha256" in M.data_refusal(dict(data, adopted="x"), seeds)


def test_plan_refuses_an_input_level_record_other_than_the_declared_one():
    assert M.input_lufs_refusal({"input_lufs": B.MODEL_INPUT_LUFS["sha256"]}) is None
    assert "not the declared" in M.input_lufs_refusal({"input_lufs": "0" * 64})
    assert "not the declared" in M.input_lufs_refusal({})


def test_the_hold_files_are_every_file_named_and_every_file_in_its_folders(tmp_path, monkeypatch):
    monkeypatch.setattr(B, "MODEL_HOLD", {"files": ["a/records.json"], "dirs": ["a/search"], "hash": "x"})
    with pytest.raises(SystemExit, match="missing"):
        M.hold_files(tmp_path)
    (tmp_path / "a" / "search").mkdir(parents=True)
    (tmp_path / "a" / "records.json").write_text("{}")
    with pytest.raises(SystemExit, match="empty"):
        M.hold_files(tmp_path)
    (tmp_path / "a" / "search" / "x|ac20.json").write_text("1")
    (tmp_path / "a" / "search" / "y|pr12.json").write_text("2")
    got = M.hold_files(tmp_path)
    assert sorted(got) == ["a/records.json", "a/search/x|ac20.json", "a/search/y|pr12.json"]
    before = B.hold_state_sha(got)
    (tmp_path / "a" / "search" / "y|pr12.json").write_text("3")
    assert B.hold_state_sha(M.hold_files(tmp_path)) != before


def test_the_first_two_are_one_built_and_one_real_song_then_the_rest():
    p = plan_of({"cc": {"kind": "built"}, "aa": {"kind": "real"}, "bb": {"kind": "built"}, "dd": {"kind": "real"}})
    assert M.first_two(p) == ["bb", "aa"]
    assert M.run_order(p) == ["bb", "aa", "cc", "dd"]
    with pytest.raises(SystemExit):
        M.first_two(plan_of({"aa": {"kind": "built"}}))


def test_a_song_is_done_once_and_stops_after_two_failures():
    assert M.song_state([], None) == "todo"
    assert M.song_state([{"exit": 1}], None) == "todo"           # resumed once with the same command
    assert M.song_state([{"exit": 1}, {"exit": 2}], None) == "failed"
    assert M.song_state([{"exit": 1}, {"exit": 2}], None, xml_ok=True) == "failed"
    assert M.song_state([{"exit": 1}, {"exit": 0}], {"exit": 0}) == "done"
    assert M.MAX_ATTEMPTS == 2


def test_a_lost_run_json_is_recovered_from_the_attempt_never_rerun():
    # the runner stopped after the attempt ended with exit 0, or during it (exit None), and model.xml is a preset
    assert M.song_state([{"exit": 0}], None, xml_ok=True) == "recover"
    assert M.song_state([{"exit": 1}, {"exit": None}], None, xml_ok=True) == "recover"
    assert M.song_state([{"exit": 0}], None, xml_ok=False) == "todo"
    assert M.song_state([{"exit": None}], None) == "todo"        # stopped with no XML: resumed, not a failure
    assert M.failures([{"exit": None}, {"exit": 1}, {"exit": 0}]) == 1
    assert M.song_state([{"exit": 1}], None, xml_ok=True) == "todo"   # a failed last attempt is never taken


PATS = (r"-m learn\.local_objective (render|pregain)\b",) + M.BOARD_RENDERS


def test_a_separation_waits_for_every_render_slot_holder_server_and_render_job():
    py = "/v/.venv/bin/python"
    ps = [(10, f"{py} -m learn.board render brd-now --shard 0/3 --data-dir /d"),
          (11, "/x/au_render_server --port 1"),
          (12, f"{py} -m learn.local_objective render --x"),
          (13, f"{py} -m learn.product_path render /w"),
          (14, f"{py} -m learn.board_ceil search"),
          (20, f"{py} -m learn.board_model run"),                 # this runner
          (21, f"{py} -m learn.board score brd-now"),             # not a render
          (22, "zsh -c 'python -m learn.board render'"),          # a shell wrapper, not the job
          (23, "/usr/bin/vim learn/board.py")]
    got = M.render_blockers(ps, [], own={20}, patterns=PATS)
    assert sorted(p for p, _ in got) == [10, 11, 12, 13, 14]
    held = M.render_blockers([], [30, None, 20], own={20}, patterns=PATS)
    assert held == [(30, "holds a render slot"), (None, "holds a render slot")]
    assert M.render_blockers(ps[5:], [], own={20}, patterns=PATS) == []


def test_held_slots_reads_the_holders_and_leaves_free_slots_free(tmp_path):
    import fcntl
    import os

    for i in range(3):
        (tmp_path / f"slot-{i}.lock").write_text(f"{900 + i}\n")
    fd = os.open(tmp_path / "slot-1.lock", os.O_RDWR)
    fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
    try:
        assert M.held_slots(tmp_path) == [901]
    finally:
        os.close(fd)
    assert M.held_slots(tmp_path) == []
    assert (tmp_path / "slot-0.lock").read_text() == "900\n"     # a free slot's file is left as it was
    assert M.held_slots(tmp_path / "none") == []


def win(kind="real", **kw):
    w = {"chosen_by": "selector: the medoid tone of the windows steady and present", "start_s": 160.0,
         "part_s": [157.7, 181.0], "part_from": "the user", "version": "stem", "candidates": 12}
    if kind == "built":
        w = {"chosen_by": "given", "start_s": 0.0, "version": "stem"}
    w.update(kw)
    return w


def test_the_window_is_given_at_0_on_a_built_song_and_chosen_inside_the_span_on_a_real_song():
    assert M.window_refusal("built", [0.0, 10.0], win("built")) is None
    assert M.window_refusal("built", [0.0, 10.0], win("built", start_s=1.0)) is not None
    assert M.window_refusal("built", [0.0, 10.0], win("built", chosen_by="selector: x")) is not None
    span = [157.7, 181.0]
    assert M.window_refusal("real", span, win()) is None
    assert "outside the span" in M.window_refusal("real", span, win(start_s=175.0))
    assert "not 'the user'" in M.window_refusal("real", span, win(part_from="research"))
    assert "not the span" in M.window_refusal("real", span, win(part_s=[150.0, 181.0]))
    assert "given" in M.window_refusal("real", span, win(chosen_by="given"))
    assert "version" in M.window_refusal("real", span, win(version="stem_C"))


def doc(on=False):
    return B.preset_doc(2, {"sw50rAmp/sw50rGain": "0.5", "reverb/reverbActive": "true" if on else "false"})


def test_the_first_check_passes_only_when_both_songs_pass_every_check():
    p = plan_of()
    good = {"aaaaaaaaaaaa": M.song_check("aaaaaaaaaaaa", p["songs"]["aaaaaaaaaaaa"], {"exit": 0}, doc(),
                                         {"cls": "crunch"}, win("built")),
            "bbbbbbbbbbbb": M.song_check("bbbbbbbbbbbb", p["songs"]["bbbbbbbbbbbb"], {"exit": 0}, doc(),
                                         {"cls": "clean"}, win())}
    c = M.first_check(p, good)
    assert c["passes"] and c["songs"] == ["aaaaaaaaaaaa", "bbbbbbbbbbbb"] and not c["why"]
    bad = dict(good, bbbbbbbbbbbb=M.song_check("bbbbbbbbbbbb", p["songs"]["bbbbbbbbbbbb"], {"exit": 0}, doc(on=True),
                                               {"cls": "crunch"}, win()))
    c = M.first_check(p, bad)
    assert not c["passes"] and set(c["why"]["bbbbbbbbbbbb"]) == {"no time effect on", "class as planned"}
    c = M.first_check(p, {"aaaaaaaaaaaa": good["aaaaaaaaaaaa"]})
    assert not c["passes"] and "bbbbbbbbbbbb" in c["why"]
    miss = M.song_check("aaaaaaaaaaaa", p["songs"]["aaaaaaaaaaaa"], {"exit": 3}, None, None, None)
    assert miss["exit 0"] and miss["xml written"] and miss["window"]


# --- collect ---------------------------------------------------------------------------------------------------------------

def test_a_second_run_folder_or_an_unplanned_folder_is_refused():
    songs = {"aaaaaaaaaaaa": {}, "bbbbbbbbbbbb": {}}
    assert M.folder_refusal(["aaaaaaaaaaaa", "bbbbbbbbbbbb"], songs, {"aaaaaaaaaaaa": ["work"]}) is None
    assert "no song planned" in M.folder_refusal(["aaaaaaaaaaaa", "aaaaaaaaaaaa-2"], songs, {})
    assert "second run folder" in M.folder_refusal(["aaaaaaaaaaaa"], songs, {"aaaaaaaaaaaa": ["work", "work2"]})


def recs(**kw):
    r = {"exit": 0, "commit": "c" * 40, "model_data": dict(DATA), "model_data_end": dict(DATA)}
    r.update(kw)
    return r


def test_collect_refuses_a_missing_song_a_time_effect_a_class_and_changed_model_data():
    p = plan_of()
    R = {"aaaaaaaaaaaa": recs(), "bbbbbbbbbbbb": recs()}
    D = {"aaaaaaaaaaaa": doc(), "bbbbbbbbbbbb": doc()}
    P = {"aaaaaaaaaaaa": {"cls": "crunch"}, "bbbbbbbbbbbb": {"cls": "clean"}}
    assert M.collect_refusal(p, R, D, P, dict(DATA)) is None
    assert "no finished run" in M.collect_refusal(p, {"aaaaaaaaaaaa": recs()}, D, P, dict(DATA))
    assert "no finished run" in M.collect_refusal(p, dict(R, bbbbbbbbbbbb=recs(exit=1)), D, P, dict(DATA))
    assert "no finished run" in M.collect_refusal(p, R, {"aaaaaaaaaaaa": doc()}, P, dict(DATA))
    assert "time effects on" in M.collect_refusal(p, R, dict(D, aaaaaaaaaaaa=doc(on=True)), P, dict(DATA))
    assert "planned" in M.collect_refusal(p, R, D, dict(P, bbbbbbbbbbbb={"cls": "crunch"}), dict(DATA))
    assert "plan's commit" in M.collect_refusal(p, dict(R, aaaaaaaaaaaa=recs(commit="d" * 40)), D, P, dict(DATA))
    changed = dict(DATA, net_12="9" * 64)
    assert "net_12" in M.collect_refusal(p, dict(R, bbbbbbbbbbbb=recs(model_data=changed)), D, P, dict(DATA))
    assert "model_data_end" in M.collect_refusal(p, dict(R, bbbbbbbbbbbb=recs(model_data_end=changed)), D, P,
                                                 dict(DATA))
    assert M.collect_refusal(p, R, D, P, changed).startswith("now:")
    assert "model data is not" in M.collect_refusal(p, dict(R, aaaaaaaaaaaa=recs(model_data={})), D, P, dict(DATA))


def test_collect_never_overwrites_an_entry_and_files_are_written_once(tmp_path):
    root = B.board_root(tmp_path)
    M.save(M.plan_path(root), plan_of())
    B.entry_dir(B.MODEL, root).mkdir(parents=True)
    with pytest.raises(SystemExit, match="never overwritten"):
        M.cmd_collect(argparse.Namespace(data_dir=tmp_path))
    with pytest.raises(SystemExit, match="written once"):
        M.save_once(M.plan_path(root), {})
    with pytest.raises(SystemExit, match="written once"):
        M.cmd_plan(argparse.Namespace(data_dir=tmp_path))


def test_the_preset_record_is_a_board_preset_with_its_xml():
    r = M.preset_record("aaaaaaaaaaaa", "1" * 64, doc(), "sw50r")
    assert B.preset_refusal(r) is None and r["entry"] == B.MODEL and r["xml"] == "aaaaaaaaaaaa.xml"
    assert r["amp"] == "sw50r" and r["xml_sha256"] == "1" * 64


def test_paths_sit_under_the_board_root(tmp_path):
    root = B.board_root(tmp_path)
    assert M.plan_path(root) == root / "model" / "plan.json"
    assert M.work_dir("aaaaaaaaaaaa", root) == root / "model" / "aaaaaaaaaaaa" / "work"
    assert M.xml_path("aaaaaaaaaaaa", root).name == "model.xml"
    with pytest.raises(ValueError):
        M.song_root("../x", root)


def test_the_module_imports_no_numpy_at_import():
    code = "import sys; import learn.board_model; print('numpy' in sys.modules, 'scipy' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr
