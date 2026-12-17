"""brd-multi (N3 of the brd-dial next plan): the tables, the pick, the random draw, the reads and the seals; renders faked."""

import ast
import json
import math
import pathlib

import pytest

from learn import board_dial as D
from learn import board_multi as M

REPO = pathlib.Path(__file__).resolve().parents[1]
TQ = lambda df: 2.0                                                                               # noqa: E731


def test_the_module_imports_only_the_standard_library_at_module_level():
    tree = ast.parse((REPO / "learn" / "board_multi.py").read_text())
    names = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            names.add((node.module or "").split(".")[0])
    assert names <= {"__future__", "argparse", "json", "math", "pathlib", "random", "sys", "time", "learn"}


def test_every_table_passes_its_guard():
    assert M.table_report() == {"MSB": [], "BRDJ": []}


def test_the_pick_eps_is_the_trim_backs():
    from learn import board_tame as T

    assert M.PICK_EPS == T.EPS == 0.05 and M.ALTERNATES == D.ALTERNATES == 3


# --- the pick ----------------------------------------------------------------------------------------------------------------

def test_the_pick_keeps_the_dial_inside_the_tolerance():
    ok = {"model": True, "random": True}
    assert M.pick({"dial": 1.0, "model": 0.96, "random": 0.97}, ok)["pick"] == "dial"     # ln -0.041 inside 0.05
    got = M.pick({"dial": 1.0, "model": 0.94, "random": 0.90}, ok)
    assert got["pick"] == "random" and math.isclose(got["ln"]["random"], math.log(0.9))
    assert M.pick({"dial": 1.0, "model": 0.90, "random": 0.90}, ok)["pick"] == "model"    # a tie: the start order
    assert M.pick({"dial": 1.0, "model": 0.5}, {"model": False})["pick"] == "dial"       # ineligible never picked
    assert M.pick({"dial": math.nan, "model": 0.5}, ok)["pick"] == "dial"
    assert M.pick({"dial": 1.0, "random": math.inf}, ok)["pick"] == "dial"


def test_the_subset_picks_leave_each_start_out_at_zero_renders():
    v, ok = {"dial": 1.0, "model": 0.90, "random": 0.80}, {"model": True, "random": True}
    assert M.subset_picks(v, ok) == {"dial+model": "model", "dial+random": "random", "all": "random"}


def test_eligible_needs_the_dials_amp_and_class():
    assert M.eligible("pr12", "clean", "pr12", "clean")
    assert not M.eligible("ac20", "clean", "pr12", "clean") and not M.eligible("pr12", "crunch", "pr12", "clean")


# --- the random draw --------------------------------------------------------------------------------------------------------

def test_the_random_units_are_seeded_by_song_and_draw():
    names = ["a/x", "b/y", "c/z"]
    one = M.random_units(names, "t1", 0)
    assert one == M.random_units(names, "t1", 0) and one != M.random_units(names, "t1", 1)
    assert one != M.random_units(names, "t2", 0) and all(0 <= v < 1 for v in one.values())
    assert M.seed_str("t1", 0) == f"{D.DIAL_SEED}|brd-multi|t1|0"


def test_the_redraw_set_is_the_continuous_coordinates_only():
    specs = [{"module": "m", "key": "a", "kind": "cont"}, {"module": "m", "key": "b", "kind": "switch"},
             {"module": "m", "key": "c", "kind": "log", "lo": 20.0, "hi": 2000.0},
             {"module": "parameters", "key": "gateThreshold", "kind": "cont", "lo": -96.0, "hi": 0.0}]
    assert [s["key"] for s in M.redraw_specs(specs)] == ["a", "c", "gateThreshold"]


def test_draw_song_redraws_the_continuous_keys_and_keeps_the_rest():
    pre = {"amp": "pr12", "cls": "clean", "settings": {"m/a": "0.5", "m/b": "true"}}
    start = {("m", "a"): "0.5", ("m", "b"): "true", ("m", "c"): "200"}
    specs = [{"module": "m", "key": "a", "kind": "cont", "lo": 0.0, "hi": 1.0, "values": []},
             {"module": "m", "key": "b", "kind": "switch", "lo": 0.0, "hi": 1.0, "values": []},
             {"module": "m", "key": "c", "kind": "log", "lo": 20.0, "hi": 2000.0, "values": []}]
    got = M.draw_song(pre, "t1", start_of=lambda s, a: ("gate_on", start, {}), space_of=lambda a, s: specs)
    assert got["form"] == "gate_on" and got["start"] == {"m/a": "0.5", "m/b": "true", "m/c": "200"}
    assert len(got["draws"]) == 1 + M.ALTERNATES and all(set(d) == {"m/a", "m/c"} for d in got["draws"])
    u = M.random_units(["m/a", "m/c"], "t1", 0)
    assert got["draws"][0]["m/a"] == f"{u['m/a']:.6g}"
    assert got["draws"][0]["m/c"] == f"{20.0 * 100.0 ** u['m/c']:.6g}"                       # on its log scale
    assert M.draw_song(pre, "t1", start_of=lambda s, a: (None, None, {"x": 1}))["form"] is None
    st = M.start_settings(got, 1, canon=lambda x: x)
    assert st["m/b"] == "true" and st["m/a"] == got["draws"][1]["m/a"]


def test_draw_matches_plan():
    plan = {"freeze_sha256": "f", "songs": {"s/t": {"dial": {"sha256": "a"}}}}
    assert M.draw_matches_plan({"freeze_sha256": "f", "songs": {"s/t": {"dial_sha256": "a"}}}, plan) is None
    assert "another freeze" in M.draw_matches_plan({"freeze_sha256": "g", "songs": {}}, plan)
    assert "not the plan's" in M.draw_matches_plan({"freeze_sha256": "f", "songs": {"s/t": {"dial_sha256": "b"}}},
                                                   plan)


def test_the_trim_wrap_passes_the_reference_and_restores():
    from learn import board_tame_run as TR

    seen, orig = [], TR.trim_rung
    try:
        TR.trim_rung = lambda *a, **k: seen.append(a[8]) or "ok"
        with M.trim_toward({"m/a": "0.5"}):
            assert TR.trim_rung(*range(8), {"m/a": "0.9"}, "specs") == "ok"
        assert seen == [{"m/a": "0.5"}]
        fake = TR.trim_rung
    finally:
        TR.trim_rung = orig
    assert fake is not orig


def test_the_quiet_refusal():
    pytest.importorskip("numpy")
    dial = {"short": 1.0}
    assert M.quiet_refusal({"lufs": [-20.0, -21.0], "short": 1.5}, dial) is None
    assert "level condition" in M.quiet_refusal({"lufs": [-20.0, -21.0], "short": 9.0}, dial)
    assert M.quiet_refusal({"lufs": [-120.0, -121.0], "short": 0.0}, dial)


# --- MSB ----------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("by, code", [
    ({"clean": {"mean": -0.1, "lo90": -0.2, "hi90": -0.06}, "crunch": {"mean": 0, "lo90": -0.01, "hi90": 0.01}},
     "MSB-gains"),
    ({"clean": {"mean": -0.1, "lo90": -0.2, "hi90": -0.06}, "crunch": {"mean": 0.1, "lo90": 0.06, "hi90": 0.2}},
     "MSB-costs"),
    ({"clean": {"mean": 0, "lo90": -0.02, "hi90": 0.02}, "crunch": {"mean": 0, "lo90": -0.04, "hi90": 0.04}},
     "MSB-level"),
    ({"clean": {"mean": 0, "lo90": -0.1, "hi90": 0.1}, "crunch": {"mean": 0, "lo90": -0.04, "hi90": 0.04}},
     "MSB-undecided"),
    ({"clean": {"mean": None, "lo90": None, "hi90": None}, "crunch": {"mean": 0, "lo90": -0.04, "hi90": 0.04}},
     "MSB-open"),
])
def test_msb_cells(by, code):
    assert M.msb_code(by) == code


def test_msb_level_keeps_the_single_start_and_phase8_needs_gains_or_undecided():
    cell = next(c for c in M.MSB_TABLE if c["code"] == "MSB-level")
    assert "single start stays" in cell["then"] and "user decision 1" in cell["then"]
    assert "no released" in M.phase8_refusal({M.KEY_BUILT_OUT: {"code": "MSB-level"}})
    assert M.phase8_refusal({M.KEY_BUILT_OUT: {"code": "MSB-undecided"}}) is None
    assert M.phase8_refusal({M.KEY_BUILT_OUT: {"code": "MSB-gains"}}) is None
    assert "MSB read first" in M.phase8_refusal({})


def _song(cls, b, ok=True, values=None, elig=None):
    return {"cls": cls, "control_ok": ok, "j0": {k: {"A": 1.0, "B": v} for k, v in b.items()},
            "values": values or {"dial": 1.0, "model": 1.0, "random": 1.0},
            "ok": elig or {"dial": True, "model": True, "random": True}}


def test_msb_read_dilution_wins_and_ineligible():
    songs = {"c1": _song("clean", {"dial": 1.0, "model": 1.0, "random": 0.8}, values={"dial": 1.0, "model": 1.0,
                                                                                      "random": 0.8}),
             "c2": _song("clean", {"dial": 1.0, "model": 0.9, "random": 1.0}, values={"dial": 1.0, "model": 0.9,
                                                                                      "random": 1.0}),
             "c3": _song("clean", {"dial": 1.0, "model": 1.0, "random": 1.0}),
             "c4": _song("clean", {"dial": 1.0, "model": 1.0, "random": 1.0}, ok=False),
             "k1": _song("crunch", {"dial": 1.0, "model": 1.2, "random": 1.0},
                         elig={"dial": True, "model": False, "random": True}),
             "k2": _song("crunch", {"dial": 1.0, "model": 1.0, "random": 1.0})}
    got = M.msb_read(songs, {}, TQ)
    c = got["classes"]["clean"]
    assert c["deciding_songs"] == 3 and c["dropped"] == ["c4"] and c["wins"] == {"dial": 1, "model": 1, "random": 1}
    assert math.isclose(c["d"]["c1"], math.log(0.8)) and math.isclose(c["d"]["c2"], math.log(0.9))
    assert c["dilution"]["moved"] == 2 and c["free_starts"]["n"] == 3
    assert got["classes"]["crunch"]["ineligible"]["model"] == ["k1"] and got["code"] in {c["code"] for c in M.MSB_TABLE}


# --- BRDJ, the agreement, the removal ----------------------------------------------------------------------------------------------

@pytest.mark.parametrize("args, code", [
    ((False, D.NOT_KNOWN, 0.5, 8), "BRDJ-void"),
    ((True, D.HEARD_ABOVE, 0.9, 5), "BRDJ-thin"),
    ((True, D.HEARD_ABOVE, 0.9, 8), "BRDJ-above"),
    ((True, D.HEARD_BELOW, 0.1, 8), "BRDJ-below"),
    ((True, D.NOT_KNOWN, 0.5, 8), "BRDJ-level-keep"),
    ((True, D.NOT_KNOWN, 0.4, 8), "BRDJ-lean-keep"),
])
def test_brdj_cells(args, code):
    assert M.brdj_code(*args) == code


def test_brdj_level_keeps_the_single_start_with_the_stated_reason():
    cell = next(c for c in M.BRDJ_TABLE if c["code"] == "BRDJ-level-keep")
    assert cell["best"] == M.OPPONENT and "three times the search" in cell["then"]
    assert next(c for c in M.BRDJ_TABLE if c["code"] == "BRDJ-above")["best"] == M.MULTI


def test_the_agreement_read():
    cards = [(True, 1.0), (True, 0.0), (False, 0.0), (False, 0.5), (True, 1.0)]
    got = M.agree_read(cards)
    p, s = 3 / 5, (1 + 0 + 0 + 0.5 + 1) / 5
    assert math.isclose(got["agreement"], (1 + 0 + 1 + 0.5 + 1) / 5)
    assert math.isclose(got["expected"], p * s + (1 - p) * (1 - s)) and got["readable"] == "descriptive"
    assert M.agree_read([(True, 1.0)] * 5 + [(False, 0.0)])["readable"] == "not readable: one-sided pick"
    assert M.agree_read([])["readable"] == "not readable: no cards"


def test_the_removal_rule():
    assert M.removal_refusal("random", ["dial", "model"]) is None
    assert "goes to the user" in M.removal_refusal("model", ["model", "dial"])
    assert "goes to the user" not in M.removal_refusal("random", ["random"])


# --- the seals ------------------------------------------------------------------------------------------------------------------

def test_the_seal_refusals():
    assert "merges first" in M.declared_refusal({})
    assert "moved after the seal" in M.declared_refusal({M.KEY: {"x": 1}})
    assert M.declared_refusal({M.KEY: M.declaration()}) is None
    assert "seal draw.json first" in M.draw_refusal({}, "a")
    assert "is not" in M.draw_refusal({M.KEY_DRAW: {"sha256": "b"}}, "a")
    assert M.draw_refusal({M.KEY_DRAW: {"sha256": "a"}}, "a") is None


def test_the_declaration_is_stable_and_complete():
    d = M.declaration()
    assert d == M.declaration() and json.loads(json.dumps(d)) == d
    assert set(d["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    assert d["names"]["page_db"] == "survey7" and d["names"]["read"] == "brdj-1" and d["pick"]["eps"] == 0.05
    assert [c["code"] for c in d["msb"]["cells"]] == [c["code"] for c in M.MSB_TABLE]
    assert [c["code"] for c in d["brdj"]["cells"]] == [c["code"] for c in M.BRDJ_TABLE]
    assert d["keys"]["draw"] == "phase_board_multi_draw" and d["starts"]["names"] == ["dial", "model", "random"]


def test_the_ledger_holds_the_declaration_before_the_pilot_draw():
    doc = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    board = next(t for t in doc["tests"] if t.get("test_id") == "board")
    assert board[M.KEY] == M.declaration()
    keys = list(board)
    assert keys.index(D.KEY_GROWTH_END) < keys.index(M.KEY) < keys.index(D.KEY_PILOT_DRAW)
    assert not [k for k in board if k.startswith(M.KEY) and k != M.KEY]


def test_the_docs_name_the_entry_and_its_cells():
    plan = (REPO / "docs" / "board-plan.md").read_text()
    for c in M.MSB_TABLE + M.BRDJ_TABLE:
        assert c["code"] in plan, c["code"]
    for f in ("DOCS-INDEX.md", "ROADMAP.md", "board-plan.md"):
        text = (REPO / "docs" / f).read_text()
        assert M.MULTI in text and M.KEY in text, f


def test_the_command_line(capsys):
    M.main(["table"])
    out = capsys.readouterr().out
    assert "MSB_TABLE: passes its guard" in out and "BRDJ_TABLE: passes its guard" in out
    M.main(["declare"])
    assert json.loads(capsys.readouterr().out)[M.KEY] == M.declaration()


# --- the steps, renders faked ------------------------------------------------------------------------------------------------------

def _world(tmp_path, monkeypatch):
    """A dial folder for one built song with its route, a brd-tame preset, a draw and a plan; every render faked."""
    from learn import board_dial_run as DR
    from learn import product_rebuild as PR

    s, t = "brda-1", "t1"
    src = DR.folder("dial", s, t, tmp_path)
    src.mkdir(parents=True)
    pre = {"select": 0, "amp": "pr12", "cls": "clean", "settings": {"m/a": "0.5", "m/b": "true"}}
    for n in ("window.npz", "window.json", "rebuilt.npy", "rebuild.json"):
        (src / n).write_text(n)
    (src / "preset.json").write_text(json.dumps(pre))
    (src / "carrier.json").write_text(json.dumps({"carrier_sha256": "c0"}))
    (src / "route.json").write_text(json.dumps({"route": "rebuild", "select": 0, "amp": "pr12", "cls": "clean",
                                                "settings": {"m/a": "0.6", "m/b": "true"}}))
    tame = tmp_path / "tame.json"
    tame.write_text(json.dumps({"select": 0, "amp": "pr12", "cls": "clean", "settings": {"m/a": "0.7", "m/b": "true"}}))
    monkeypatch.setattr(DR, "tame_source", lambda s_, t_, data=None: tame)
    plan = {"songs": {f"{s}/{t}": {"tame": {"sha256": DR.file_sha(tame)}, "dial": {"sha256": "x"}}}}
    draw = {"songs": {f"{s}/{t}": {"form": "gate_on", "amp": "pr12", "cls": "clean", "start": {"m/a": "0.6"},
                                   "draws": [{"m/a": "0.1"}, {"m/a": "0.2"}, {"m/a": "0.3"}, {"m/a": "0.4"}]}}}
    monkeypatch.setattr(PR, "do_carrier", lambda d, **k: {"carrier_sha256": "c0"})
    return s, t, plan, draw


def test_the_random_start_takes_the_first_loud_draw_and_trims_toward_the_dial(tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    from learn import board_tame_run as TR

    s, t, plan, draw = _world(tmp_path, monkeypatch)
    louds = iter([{"lufs": [-20.0, -20.0], "short": 0.0, "renders": 4},            # the dial preset
                  {"lufs": [-20.0, -20.0], "short": 9.0, "renders": 4},            # draw 0: quiet
                  {"lufs": [-20.0, -20.0], "short": 0.5, "renders": 4}])           # draw 1: kept
    got = {}

    def chain(d, lev, make=None, lists=None, log=None, search=None):
        got["start"] = search(d, None, None, None, "ignored", None, None, None, None)
        got["trim_start"] = TR.trim_rung(*range(8), {"m/a": "0.2"})
        (d / "route.json").write_text(json.dumps({"route": "rebuild", "select": 0, "amp": "pr12", "cls": "clean",
                                                  "settings": {"m/a": "0.3", "m/b": "true"}, "renders": 100}))
        return {"route": "rebuild", "renders": 100}
    from learn import board_one as O

    monkeypatch.setattr(O, "product_search", lambda d, part, x32, ref, start, *a: start)
    monkeypatch.setattr(TR, "trim_rung", lambda *a, **k: a[8])
    n = M.random_song("built", s, t, plan, draw, tmp_path, chain=chain, loud=lambda *a: next(louds),
                      canon=lambda x: x)
    rec = json.loads((M.song_dir("built", s, t, tmp_path) / "random.json").read_text())
    assert rec["draw"] == 1 and rec["tried"][0]["refused"] and rec["tried"][1]["refused"] is None
    assert got["start"] == {("m", "a"): "0.2"} and got["trim_start"] == {"m/a": "0.6"}               # the dial's form
    assert n == 12 + 100 and rec["renders"] == n
    assert M.random_song("built", s, t, plan, draw, tmp_path) == 0                                  # written once


def test_a_song_with_every_draw_quiet_has_no_random_start(tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    s, t, plan, draw = _world(tmp_path, monkeypatch)
    loud = lambda *a: {"lufs": [-20.0, -20.0], "short": 0.0 if a[2] == {"m/a": "0.5", "m/b": "true"} else 9.0,  # noqa
                       "renders": 4}
    n = M.random_song("built", s, t, plan, draw, tmp_path, chain=lambda *a, **k: pytest.fail("searched"), loud=loud,
                      canon=lambda x: x)
    rec = json.loads((M.song_dir("built", s, t, tmp_path) / "random.json").read_text())
    assert rec["ran"] is False and len(rec["tried"]) == 1 + M.ALTERNATES and n == 4 * (2 + M.ALTERNATES)


def test_a_random_folder_off_the_dials_carrier_refuses(tmp_path, monkeypatch):
    s, t, plan, draw = _world(tmp_path, monkeypatch)
    with pytest.raises(SystemExit, match="not the dial folder's"):
        M.random_song("built", s, t, plan, draw, tmp_path, carrier=lambda d, **k: {"carrier_sha256": "other"})


def test_the_candidates_check_brd_tames_seal_and_the_pick_record(tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    s, t, plan, draw = _world(tmp_path, monkeypatch)
    c = M.candidates_of(s, t, plan, tmp_path)
    assert set(c) == {"dial", "model"} and c["dial"][0]["settings"]["m/a"] == "0.6"
    rec = M.pick_song(s, t, c, {"dial": 1.0, "model": 0.8})
    assert rec["pick"] == "model" and rec["ok"] == {"dial": True, "model": True}
    plan["songs"][f"{s}/{t}"]["tame"]["sha256"] = "other"
    with pytest.raises(SystemExit, match="amendment 9"):
        M.candidates_of(s, t, plan, tmp_path)


def test_writes_stay_under_the_multi_folder(tmp_path):
    with pytest.raises(SystemExit, match="outside"):
        M.save_once(tmp_path / "x.json", {}, tmp_path)
    M.save_once(M.mroot(tmp_path) / "a.json", {"a": 1}, tmp_path)
    with pytest.raises(SystemExit, match="written once"):
        M.save_once(M.mroot(tmp_path) / "a.json", {"a": 1}, tmp_path)


def test_the_declaration_names_no_private_word_or_path():
    from learn import board as B
    from tests.test_board_rebuild2 import _private_words

    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(M.declaration(), ensure_ascii=False), _private_words(), patterns=hexless) == []
