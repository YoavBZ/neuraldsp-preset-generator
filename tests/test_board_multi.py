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
    assert [s["key"] for s in M.redraw_specs(specs)] == ["a", "c"]                        # the gate is product-fixed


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
    assert {k for k in board if k.startswith(M.KEY)} <= set(M.KEYS)
    if M.KEY_DRAW in board:                                       # sealed with the freeze, in that order (hashes only)
        assert set(board[M.KEY_DRAW]) == {"sha256"} and keys.index(D.KEY_FREEZE) < keys.index(M.KEY_DRAW)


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


# --- the PR #749 review's findings 1, 2 and 4 --------------------------------------------------------------------------------

def test_the_wrap_is_pinned_to_trim_rungs_real_signature_and_tames_call():
    """Finding 2: the wrap replaces positional argument 8; trim_rung names it start and product_rebuild.tame passes the
    record's start there, positionally."""
    import inspect
    import re

    from learn import board_tame_run as TR
    from learn import product_rebuild as PR

    assert list(inspect.signature(TR.trim_rung).parameters)[8] == "start"
    src = inspect.getsource(PR.tame)
    call = re.search(r"TR\.trim_rung\(([^)]*)\)", src, re.S).group(1)
    args = [a.strip() for a in call.split(",")]
    assert args[8] == "start" and "=" not in "".join(args[:9])
    assert 'start, specs, bound = rec["start_settings"]' in src


def test_a_random_start_that_fell_back_is_no_candidate(tmp_path, monkeypatch):
    """Finding 1: a fallback writes the unsearched dial preset; it never enters the pick, and it is counted beside."""
    pytest.importorskip("numpy")
    from learn import board_dial_run as DR

    s, t, plan, draw = _world(tmp_path, monkeypatch)
    d = M.random_folder("built", s, t, tmp_path)
    d.mkdir(parents=True)
    route = {"route": "model", "reason": "start_score", "select": 0, "amp": "pr12", "cls": "clean",
             "settings": {"m/a": "0.5", "m/b": "true"}}
    (d / "route.json").write_text(json.dumps(route))
    M.save_once(M.song_dir("built", s, t, tmp_path) / "random.json",
                {"ran": True, "route": "model", "reason": "start_score"}, tmp_path)
    assert set(M.candidates_of(s, t, plan, tmp_path)) == {"dial", "model"}
    assert M.random_route("built", s, t, tmp_path) == {"route": "model", "reason": "start_score"}
    (d / "route.json").write_text(json.dumps({**route, "route": "rebuild"}))
    assert set(M.candidates_of(s, t, plan, tmp_path)) == {"dial", "model", "random"}
    assert DR.read(d / "route.json")["route"] == "rebuild"


def test_msb_counts_the_random_fallbacks_beside():
    songs = {f"c{i}": {**_song("clean", {"dial": 1.0, "model": 1.0, "random": 1.0}),
                       "random_route": {"route": "rebuild" if i else "model", "reason": None if i else "level"}}
             for i in range(3)}
    songs["c3"] = {**_song("clean", {"dial": 1.0, "model": 1.0, "random": None}, values={"dial": 1.0, "model": 1.0},
                           elig={"dial": True, "model": True}), "random_route": {"route": "none", "reason": "quiet"}}
    songs["k0"] = {**_song("crunch", {"dial": 1.0, "model": 1.0, "random": 1.0}),
                   "random_route": {"route": "rebuild"}}
    songs["k1"] = {**_song("crunch", {"dial": 1.0, "model": 0.99, "random": 1.0}),
                   "random_route": {"route": "rebuild"}}
    got = M.msb_read(songs, {}, TQ)
    assert sorted(got["classes"]["clean"]["random_fallback"]) == ["c0", "c3"]
    assert got["classes"]["crunch"]["random_fallback"] == {}


class _Ev:
    made = []

    def __init__(self, make, x32, select, judge, canon, prime, cache=None):
        self.prime, self.cache, self.renders, self.judge = prime, cache, 1, judge
        _Ev.made.append(self)

    def __call__(self, settings):
        self.renders += 1
        return {"value": float(settings["m/a"])}

    def close(self):
        self.closed = True


def test_the_rescore_runs_one_primed_process_on_the_search_half_and_never_the_true_di(tmp_path, monkeypatch):
    """Finding 2 (amendment 5(a)): one Evaluator primed with the dial's output, the search half's judge, no true-DI
    scorer; finding 4: a wet candidate refuses before any render."""
    from learn import board as B
    from learn import board_search_run as BSR
    from learn import board_tame_built as TB
    from learn import board_tame_run as TR
    from learn import product_rebuild as PR

    halves = []
    monkeypatch.setattr(PR, "search_inputs", lambda d: (None, "x32", "ref", None, None, None))
    monkeypatch.setattr(BSR, "j0_judge", lambda x32, ref, lag, half: halves.append(half) or "judge")
    monkeypatch.setattr(TR, "Evaluator", _Ev)
    monkeypatch.setattr(TR, "canon_of", lambda amp: (lambda x: x))
    monkeypatch.setattr(TB, "scorer", lambda *a, **k: pytest.fail("the pick read a true-DI number"))
    _Ev.made = []
    dial = {"select": 0, "settings": {"m/a": "0.9"}}
    cands = {"dial": (dial, "pr12", "clean"), "model": ({"select": 0, "settings": {"m/a": "0.8"}}, "pr12", "clean"),
             "random": ({"select": 0, "settings": {"m/a": "0.7"}}, "pr12", "clean")}
    vals, n = M.rescore("brda-1", "t1", cands, tmp_path, make=object())
    assert vals == {"dial": 0.9, "model": 0.8, "random": 0.7} and n == 4 and halves == [B.SEARCH_HALF]
    assert len(_Ev.made) == 1 and _Ev.made[0].prime == dial["settings"] and _Ev.made[0].closed
    wet = {**cands, "random": ({"select": 0, "settings": {"m/a": "0.7", "reverb/reverbActive": "true"}}, "pr12",
                               "clean")}
    with pytest.raises(SystemExit, match="dry rule"):
        M.rescore("brda-1", "t1", wet, tmp_path, make=object())
    assert len(_Ev.made) == 1


def test_wet_keys_reads_time_effects_and_effect_switches():
    assert M.wet_keys({"delay/delayActive": "false", "m/a": "1"}) == []
    assert M.wet_keys({"tremolo/tremoloActive": "1"}) == ["tremolo/tremoloActive"]
    assert M.wet_refusal({"a": {"settings": {}}}) is None


def test_the_two_start_pick_rescores_the_eligible_starts_only(tmp_path, monkeypatch):
    from learn import board_dial_run as DR

    plan = {"released": [["released", "r1"], ["released", "r2"]]}
    monkeypatch.setattr(M, "guard", lambda data=None, entry=None, code=None, draw=False: ({}, plan))
    dial = {"select": 0, "settings": {"m/a": "0.9"}}
    model = {"select": 0, "settings": {"m/a": "0.5"}}
    amps = {"r1": "pr12", "r2": "ac20"}
    monkeypatch.setattr(M, "candidates_of", lambda s, t, p, data=None, part="built", with_random=True: {
        "dial": (dial, "pr12", "clean"), "model": (model, amps[t], "clean")})
    asked = {}

    def rescore(s, t, cands, data=None, make=None):
        asked[t] = sorted(cands)
        return {st: float(doc["settings"]["m/a"]) for st, (doc, _, _) in cands.items()}, len(cands) + 1
    monkeypatch.setattr(M, "rescore", rescore)
    doc, sha = M.do_pick2(tmp_path, make=object(), log=lambda m: None)
    assert asked == {"r1": ["dial", "model"], "r2": ["dial"]} and doc["renders"] == 5
    assert doc["songs"]["r1"]["pick"] == "model" and doc["songs"]["r2"]["pick"] == "dial"
    assert doc["songs"]["r2"]["ok"]["model"] is False and DR.file_sha(M.picks2_path(tmp_path)) == sha


@pytest.mark.parametrize("random_doc, renders, j0_random", [
    (None, 3, None),                                               # no random candidate
    ({"select": 0, "settings": {"m/a": "0.9"}}, 3, "dial"),        # the same preset as the dial: its row reused
    ({"select": 0, "settings": {"m/a": "0.3"}}, 5, "fresh"),       # a distinct preset: 2 renders through the true DI
])
def test_built_song_assembles_the_rows(tmp_path, monkeypatch, random_doc, renders, j0_random):
    pytest.importorskip("numpy")
    from learn import audibility_measure as AM
    from learn import board_dial_run as DR
    from learn import board_realamp_run as RAR

    s, t = "brda-1", "t1"
    DR.save_once(DR.score_path(s, t, tmp_path), {"cls": "clean", "control": {"ok": True}, "rows": {
        DR.DIAL_ROW: {"j0": {"A": 1.0, "B": 1.0}}, DR.TAME_ROW: {"j0": {"A": 1.1, "B": 1.1}}}}, tmp_path)
    monkeypatch.setattr(M, "random_song", lambda *a, **k: 0)
    cands = {"dial": ({"select": 0, "settings": {"m/a": "0.9"}}, "pr12", "clean"),
             "model": ({"select": 0, "settings": {"m/a": "0.5"}}, "pr12", "clean")}
    if random_doc:
        cands["random"] = (random_doc, "pr12", "clean")
    monkeypatch.setattr(M, "candidates_of", lambda *a, **k: cands)
    monkeypatch.setattr(M, "rescore", lambda s_, t_, c, data=None, make=None: (
        {st: float(doc["settings"]["m/a"]) for st, (doc, _, _) in c.items()}, 1 + len(c)))
    monkeypatch.setattr(RAR, "render_card", lambda di, doc, make: ("y", 0.0))
    monkeypatch.setattr(AM, "audio_sha", lambda y: "sha")
    n = M.built_song(s, t, {}, {}, tmp_path, make=object(), score_parts=(None, lambda y: {"A": 0.7, "B": 0.6}))
    rec = json.loads((M.song_dir("built", s, t, tmp_path) / "msb.json").read_text())
    assert n == renders + (1 if random_doc else 0) and rec["renders"] == n
    assert rec["j0"]["dial"] == {"A": 1.0, "B": 1.0} and rec["j0"]["model"] == {"A": 1.1, "B": 1.1}
    want = {None: None, "dial": {"A": 1.0, "B": 1.0}, "fresh": {"A": 0.7, "B": 0.6}}[j0_random]
    assert rec["j0"]["random"] == want and rec["random_route"] == {"route": "none", "reason": None}


def _draw_world(tmp_path, monkeypatch, n_built=32, n_rel=11):
    from learn import board_dial_run as DR

    built = [["brda-1", f"b{i}"] for i in range(n_built)]
    rel = [["released", f"r{i}"] for i in range(n_rel)]
    monkeypatch.setattr(DR, "built_songs", lambda data=None: built)
    monkeypatch.setattr(DR, "released_songs", lambda: rel)
    fz, fp = DR.freeze_paths(tmp_path)
    picks = {}
    for s, t in built + rel:
        p = fp / f"{DR.pick_kind(s)}-{t}" / "preset.json"
        p.parent.mkdir(parents=True)
        p.write_text(json.dumps({"amp": "pr12", "cls": "clean", "select": 0, "settings": {"m/a": "0.5"}}))
        picks[f"{DR.pick_kind(s)}-{t}"] = {"sha256": DR.file_sha(p)}
    fz.parent.mkdir(parents=True, exist_ok=True)
    fz.write_text(json.dumps({"picks": picks}))
    return {M.KEY: M.declaration(), D.KEY_GROWTH_END: D.growth_end()}, fp


def test_the_draw_covers_43_songs_records_its_commit_and_checks_the_freeze_picks(tmp_path, monkeypatch):
    """Finding 2 and 3: do_draw's 43-song check, the freeze-pick refusal and the commit in draw.json."""
    pytest.importorskip("numpy")
    e, fp = _draw_world(tmp_path, monkeypatch)
    seams = {"start_of": lambda st, amp: ("gate_on", {("m", "a"): "0.5"}, {}),
             "space_of": lambda amp, start: [{"module": "m", "key": "a", "kind": "cont", "lo": 0.0, "hi": 1.0,
                                              "values": []}]}
    with pytest.raises(SystemExit, match="merges first"):
        M.do_draw(tmp_path, {}, (True, "", "h"), **seams)
    with pytest.raises(SystemExit, match="origin/main"):
        M.do_draw(tmp_path, e, (False, "", "h"), **seams)
    doc, sha = M.do_draw(tmp_path, e, (True, "", "abc"), **seams)
    assert doc["commit"] == "abc" and len(doc["songs"]) == 43 and doc["renders"] == 0
    assert all(len(v["draws"]) == 1 + M.ALTERNATES for v in doc["songs"].values())


def test_the_draw_refuses_a_changed_pick_and_a_short_song_list(tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    seams = {"start_of": lambda st, amp: ("gate_on", {("m", "a"): "0.5"}, {}), "space_of": lambda amp, start: []}
    e, fp = _draw_world(tmp_path / "a", monkeypatch)
    (fp / "dcl-b0" / "preset.json").write_text("{}")
    with pytest.raises(SystemExit, match="freeze pick"):
        M.do_draw(tmp_path / "a", e, (True, "", "h"), **seams)
    e, _ = _draw_world(tmp_path / "b", monkeypatch, n_built=31)
    with pytest.raises(SystemExit, match="not the 43"):
        M.do_draw(tmp_path / "b", e, (True, "", "h"), **seams)


def test_the_outcome_waits_for_the_built_records_seal(tmp_path, monkeypatch):
    from learn import board_dial_run as DR

    rp = M.records_path(tmp_path)
    M.save_once(M.song_dir("built", "brda-1", "t1", tmp_path) / "msb.json", {"x": 1}, tmp_path)
    f = "built/brda-1/t1/msb.json"
    M.save_once(rp, {"files": {f: DR.file_sha(M.mroot(tmp_path) / f)}}, tmp_path)
    with pytest.raises(SystemExit, match="does not hold"):
        M.do_outcome(tmp_path, {})
    with pytest.raises(SystemExit, match="does not hold"):
        M.do_outcome(tmp_path, {M.KEY_BUILT: {"sha256": "other"}})
    monkeypatch.setattr(DR, "the_plan", lambda data=None: {})
    songs = {f"c{i}": {**_song("clean", {"dial": 1.0, "model": 1.0, "random": 0.99 - i / 100}),
                       "random_route": {"route": "rebuild"}} for i in range(3)}
    songs.update({f"k{i}": {**_song("crunch", {"dial": 1.0, "model": 1.0, "random": 1.0}),
                            "random_route": {"route": "rebuild"}} for i in range(3)})
    monkeypatch.setattr(M, "msb_songs", lambda plan, data=None: songs)
    e = {M.KEY_BUILT: {"sha256": DR.file_sha(rp)}}
    doc, sha = M.do_outcome(tmp_path, e, sessions={}, tq=TQ)
    assert doc["code"] in {c["code"] for c in M.MSB_TABLE} and doc["records_sha256"] == DR.file_sha(rp)
    with pytest.raises(SystemExit, match="written once"):
        M.do_outcome(tmp_path, e, sessions={}, tq=TQ)
    (M.mroot(tmp_path) / f).write_text("changed")
    with pytest.raises(SystemExit, match="changed after"):
        M.do_outcome(tmp_path, e, sessions={}, tq=TQ)
