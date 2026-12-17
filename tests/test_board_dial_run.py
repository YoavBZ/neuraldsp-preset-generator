"""brd-dial's entry runner (N2 of the brd-dial next plan): the guards, the seals, the carrier check, the control, DKS's
score and read, the released count; every render faked."""

import ast
import json
import math
import pathlib

import pytest

from learn import board_dial as D
from learn import board_dial_run as DR

REPO = pathlib.Path(__file__).resolve().parents[1]
TQ = lambda df: 2.0                                                                               # noqa: E731


def test_the_module_imports_only_the_standard_library_at_module_level():
    tree = ast.parse((REPO / "learn" / "board_dial_run.py").read_text())
    names = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            names.add((node.module or "").split(".")[0])
    assert names <= {"__future__", "argparse", "hashlib", "json", "math", "pathlib", "shutil", "sys", "time", "learn"}


def test_the_rows_and_rung_are_the_products():
    from learn import board_tame as T

    assert (DR.DIAL_ROW, DR.TAME_ROW) == ("brd-dial", "brd-tame") and DR.TMK_RUNG == T.rung_row(T.EPS)


# --- the pure checks ---------------------------------------------------------------------------------------------------------------

def test_the_carrier_check_refuses_only_at_the_stored_class():
    assert DR.carrier_check("clean", "clean", "a", "a") == {"same_class": True, "same_carrier": True, "refusal": None}
    assert "stored class" in DR.carrier_check("clean", "clean", "a", "b")["refusal"]
    got = DR.carrier_check("crunch", "clean", "a", "b")                    # a class clash levels by its own class
    assert got["refusal"] is None and not got["same_class"] and not got["same_carrier"]


def test_the_control_songs_and_verdict():
    built = [["brdd-1", "d1"], ["brda-1", "a2"], ["brda-1", "a1"]]
    rel = [["released-2", "b"], ["released", "a"], ["released", "c"]]
    cls = {"a": "clean", "b": "crunch", "c": "crunch"}
    assert DR.control_songs(built, rel, lambda s, t: cls[t]) == [["brda-1", "a2"], ["released-2", "b"]]  # by class
    with pytest.raises(SystemExit, match="cover both classes"):
        DR.control_songs(built, rel, lambda s, t: "clean")
    row = {"got": "x", "want": "x", "carrier_same": True}
    assert DR.control_verdict([row, row]) and not DR.control_verdict([])
    assert not DR.control_verdict([row, {**row, "want": "y"}]) and not DR.control_verdict([{**row, "carrier_same": 0}])


def test_brd_tames_preset_must_be_the_sealed_one():
    from learn import board_tame as T

    e = {T.KEY_TRIM_RECORDS: {"sha256": "r"}}
    rec = {"files": {f"brda-1/t/presets/{DR.TMK_RUNG}.json": "p"}}
    assert DR.tame_refusal("brda-1", "t", "p", e, rec, "r") is None
    assert "not the sealed one" in DR.tame_refusal("brda-1", "t", "q", e, rec, "r")
    assert "records.json" in DR.tame_refusal("brda-1", "t", "p", e, rec, "other")
    k = T.SONG_SETS["released"]["key"]
    e = {k: {"phase2_records": {"t": {f"presets/{T.TAME}.json": "p"}}}}
    assert DR.tame_refusal("released", "t", "p", e) is None
    assert "brd-tame preset" in DR.tame_refusal("released", "t", "q", e)


def test_the_heard_and_freeze_and_records_seals():
    from learn import board_tame as T

    k = T.SONG_SETS["released-2"]["key"]
    e = {k: {"key_sha256": "k", "match_sha256": "m"}}
    assert DR.heard_refusal("released-2", e, "k", "m") is None and DR.heard_refusal("released-2", e, "k", "x")
    assert "seal freeze.json first" in DR.freeze_refusal({}, "a")
    assert DR.freeze_refusal({D.KEY_FREEZE: {"sha256": "a"}}, "a") is None
    assert "is not" in DR.freeze_refusal({D.KEY_FREEZE: {"sha256": "b"}}, "a")
    assert "seal records.json first" in DR.records_refusal({}, "a")
    assert DR.records_refusal({D.KEY_BUILT: {"sha256": "a"}}, "a") is None


def test_the_page_needs_six_differing_cards():
    assert DR.page_refusal(D.MIN_DIFF_CARDS) is None
    why = DR.page_refusal(D.MIN_DIFF_CARDS - 1)
    assert "no page" in why and D.brdi_reason("BRDI-level-thin", {}) in why


def test_same_sound_ignores_only_the_output_gain_on_canonical_values():
    from learn import board_tame as T

    ident = lambda x: x                                                                      # noqa: E731
    a = {"select": 0, "settings": {"m/a": "0.5", T.OUTPUT: "1"}}
    assert DR.same_sound(a, "pr12", {"select": 0, "settings": {"m/a": "0.5", T.OUTPUT: "-3"}}, "pr12", ident)
    assert not DR.same_sound(a, "pr12", {"select": 0, "settings": {"m/a": "0.51", T.OUTPUT: "1"}}, "pr12", ident)
    assert not DR.same_sound(a, "pr12", {"select": 1, "settings": {"m/a": "0.5", T.OUTPUT: "1"}}, "pr12", ident)
    assert not DR.same_sound(a, "pr12", a, "ac20", ident)
    # an inert value (an off pedal's knob) does not count once canonical; the stored-value rule still sees it
    off = lambda x: {k: ("0" if k == "d/knob" and x.get("d/on") == "false" else v) for k, v in x.items()}  # noqa: E731
    b1 = {"select": 0, "settings": {"d/on": "false", "d/knob": "0.2"}}
    b2 = {"select": 0, "settings": {"d/on": "false", "d/knob": "0.9"}}
    assert DR.same_sound(b1, "pr12", b2, "pr12", off) and not DR.same_sound_stored(b1, b2)


def test_same_sound_through_the_products_canonical_form():
    pytest.importorskip("numpy")
    from learn import board_tame as T

    a = {"select": 0, "settings": {"drive1/drive1Active": "false", "drive1/drive1Drive": "0.2", T.OUTPUT: "0"}}
    b = {"select": 0, "settings": {"drive1/drive1Active": "false", "drive1/drive1Drive": "0.8", T.OUTPUT: "2"}}
    got = DR.same_sound(a, "pr12", b, "pr12")
    assert isinstance(got, bool)


def test_shards_and_writes():
    assert DR.shard("1/3") == (1, 3) and DR.mine(list(range(7)), (1, 3)) == [1, 4]


def test_writes_stay_under_the_run_folder(tmp_path):
    with pytest.raises(SystemExit, match="outside"):
        DR.save_once(tmp_path / "x.json", {}, tmp_path)
    p = DR.run_root(tmp_path) / "a.json"
    DR.save_once(p, {"a": 1}, tmp_path)
    with pytest.raises(SystemExit, match="written once"):
        DR.save_once(p, {"a": 1}, tmp_path)


def test_a_coded_stop_halts_every_later_step(tmp_path):
    with pytest.raises(SystemExit, match="STOP"):
        DR.stop(DR.STOPS[0], "x", tmp_path)
    with pytest.raises(SystemExit, match="stopped earlier"):
        DR.halt_if_stopped(tmp_path)


# --- the guards ------------------------------------------------------------------------------------------------------------------

def test_the_guard_needs_the_growth_end_then_the_freeze_seal_then_clean_code(tmp_path, monkeypatch):
    fz, _ = DR.freeze_paths(tmp_path)
    fz.parent.mkdir(parents=True, exist_ok=True)
    fz.write_text("{}")
    ge = {D.KEY_GROWTH_END: D.growth_end()}
    with pytest.raises(SystemExit, match="merges first"):
        DR.guard(tmp_path, {}, (True, "", "h"))
    with pytest.raises(SystemExit, match="seal freeze.json first"):
        DR.guard(tmp_path, ge, (True, "", "h"))
    e = {**ge, D.KEY_FREEZE: {"sha256": DR.file_sha(fz)}}
    with pytest.raises(SystemExit, match="seal draw.json first"):                         # finding 3
        DR.guard(tmp_path, e, (True, "", "h"))
    from learn import board_multi as M

    M.save_once(M.draw_path(tmp_path), {"commit": "h"}, tmp_path)
    with pytest.raises(SystemExit, match="is not"):
        DR.guard(tmp_path, {**e, M.KEY_DRAW: {"sha256": "other"}}, (True, "", "h"))
    e = {**e, M.KEY_DRAW: {"sha256": DR.file_sha(M.draw_path(tmp_path))}}
    with pytest.raises(SystemExit, match="origin/main"):
        DR.guard(tmp_path, e, (False, "", "h"))
    assert DR.guard(tmp_path, e, (True, "", "h")) == (e, "h")
    with pytest.raises(SystemExit, match="no plan"):
        DR.run_guard(tmp_path, e, (True, "", "h"))
    DR.save_once(DR.plan_path(tmp_path), {"commit": "g"}, tmp_path)
    with pytest.raises(SystemExit, match="not plan.json's commit"):
        DR.run_guard(tmp_path, e, (True, "", "h"))


def test_the_released_songs_are_brdus_11():
    assert len(DR.released_songs()) == D.RELEASED_N == 11


# --- the control, the score, the read and the count, renders faked -----------------------------------------------------------------

def _plan(tmp_path, built=(("brda-1", "a1"), ("brdd-1", "d1")), released=(("released", "r1"),)):
    songs = {}
    for s, t in list(built) + list(released):
        songs[f"{s}/{t}"] = {"dial": {"sha256": "x", "amp": "pr12", "cls": DR.BUILT_CLS.get(s, "clean")},
                             "tame": {"sha256": None, "preset_sha256": None, "amp": "pr12"}}
    return {"built": [list(x) for x in built], "released": [list(x) for x in released],
            "control": [list(built[0]), list(released[0])], "songs": songs}


def _route(d, settings, route="rebuild"):
    d.mkdir(parents=True, exist_ok=True)
    r = {"route": route, "select": 0, "amp": "pr12", "cls": "clean", "settings": settings, "renders": 10,
         "tame": {"renders": 5, "kept": "trim"}}
    (d / "route.json").write_text(json.dumps(r))
    return r


def test_the_control_passes_only_on_the_sealed_output(tmp_path, monkeypatch):
    from learn import board_tame as T

    plan = _plan(tmp_path)
    tame = {"select": 0, "settings": {"m/a": "0.5", T.OUTPUT: "1"}}
    for s, t in plan["control"]:
        plan["songs"][f"{s}/{t}"]["tame"]["preset_sha256"] = DR.doc_sha(tame)
        d = DR.folder("control", s, t, tmp_path)
        d.mkdir(parents=True)
        (d / "search.json").write_text(json.dumps({"carrier_sha256": "c"}))
        (d / "carrier.json").write_text(json.dumps({"carrier_sha256": "c"}))
    DR.save_once(DR.prepare_path(tmp_path), {}, tmp_path)
    monkeypatch.setattr(DR, "run_guard", lambda data=None, entry=None, code=None: ({}, plan))
    doc = DR.do_control(tmp_path, make=object(), log=lambda m: None,
                        search=lambda d, make=None, lists=None, log=None: _route(d, tame["settings"]))
    assert doc["ok"] and doc["renders"] == 10 and DR.control_refusal(tmp_path) is None
    p2 = tmp_path / "two"
    for s, t in plan["control"]:
        d = DR.folder("control", s, t, p2)
        d.mkdir(parents=True)
        (d / "search.json").write_text(json.dumps({"carrier_sha256": "c"}))
        (d / "carrier.json").write_text(json.dumps({"carrier_sha256": "c"}))
    DR.save_once(DR.prepare_path(p2), {}, p2)
    with pytest.raises(SystemExit, match="STOP"):
        DR.do_control(p2, make=object(), log=lambda m: None,
                      search=lambda d, make=None, lists=None, log=None: _route(d, {"m/a": "0.9", T.OUTPUT: "1"}))
    assert "has not passed" in DR.control_refusal(p2)


def test_the_score_rows_and_the_tmk_control(tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    from learn import audibility_measure as AM
    from learn import board_realamp_run as RAR
    from learn import board_tame_built as TB

    s, t = "brda-1", "a1"
    plan = _plan(tmp_path)
    tame = tmp_path / "tame.json"
    tame.write_text(json.dumps({"select": 0, "settings": {"m/a": "0.5"}}))
    plan["songs"][f"{s}/{t}"]["tame"]["sha256"] = DR.file_sha(tame)
    monkeypatch.setattr(DR, "tame_source", lambda s_, t_, data=None: tame)
    _route(DR.folder("dial", s, t, tmp_path), {"m/a": "0.6"})
    stored = tmp_path / "score.json"
    stored.write_text(json.dumps({"rows": {DR.TMK_RUNG: {"j0": {"A": 1.0, "B": 1.002}}}}))
    monkeypatch.setattr(TB, "score_path", lambda s_, t_, data=None: stored)
    values = {"0.5": 1.0, "0.6": 0.9}
    monkeypatch.setattr(RAR, "render_card", lambda di, doc, make: (doc["settings"]["m/a"], 0.0))
    monkeypatch.setattr(AM, "audio_sha", lambda y: f"sha-{y}")
    judge = lambda y: {"A": values[y], "B": values[y]}                                         # noqa: E731
    sc = DR.score_song(s, t, plan, tmp_path, make=object(), log=lambda m: None, score_parts=(None, judge))
    assert sc["renders"] == 4 and sc["control"]["ok"] and abs(sc["control"]["ln"] - math.log(1 / 1.002)) < 1e-12
    assert sc["rows"][DR.DIAL_ROW]["j0"]["B"] == 0.9 and sc["rows"][DR.TAME_ROW]["same_as"] is None
    assert DR.read(DR.preset_path(s, t, DR.DIAL_ROW, tmp_path))["settings"] == {"m/a": "0.6"}
    assert DR.score_song(s, t, plan, tmp_path) == sc                                               # written once


def test_a_score_that_is_not_finite_stops(tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    from learn import audibility_measure as AM
    from learn import board_realamp_run as RAR

    s, t = "brda-1", "a1"
    plan = _plan(tmp_path)
    tame = tmp_path / "tame.json"
    tame.write_text(json.dumps({"select": 0, "settings": {"m/a": "0.5"}}))
    plan["songs"][f"{s}/{t}"]["tame"]["sha256"] = DR.file_sha(tame)
    monkeypatch.setattr(DR, "tame_source", lambda s_, t_, data=None: tame)
    _route(DR.folder("dial", s, t, tmp_path), {"m/a": "0.6"})
    monkeypatch.setattr(RAR, "render_card", lambda di, doc, make: (1, 0.0))
    monkeypatch.setattr(AM, "audio_sha", lambda y: "x")
    with pytest.raises(SystemExit, match="STOP"):
        DR.score_song(s, t, plan, tmp_path, make=object(), log=lambda m: None,
                      score_parts=(None, lambda y: {"A": math.nan, "B": 1.0}))


def _row(cls, dial, tame, ok=True, route="rebuild", dial_cls=None, dial_amp="pr12"):
    return {"cls": cls, "control_ok": ok, "j0": {DR.DIAL_ROW: {"B": dial}, DR.TAME_ROW: {"B": tame}},
            "dial_cls": dial_cls or cls, "dial_amp": dial_amp, "tame_amp": "pr12", "route": route}


def test_dks_read_per_class_with_the_beside_rows():
    songs = {"a1": _row("clean", 0.9, 1.0), "a2": _row("clean", 0.92, 1.0), "a3": _row("clean", 0.91, 1.0),
             "a4": _row("clean", 2.0, 1.0, ok=False),
             "d1": _row("crunch", 1.0, 1.0, route="model", dial_cls="clean"), "d2": _row("crunch", 1.01, 1.0),
             "d3": _row("crunch", 0.99, 1.0, dial_amp="ac20")}
    got = DR.dks_read(songs, {}, TQ)
    c, k = got["classes"]["clean"], got["classes"]["crunch"]
    assert c["deciding_songs"] == 3 and c["dropped"] == ["a4"] and c["code"] == D.dks_code(c["read"])
    assert k["class_clash"] == ["d1"] and k["fallback"] == ["d1"] and k["other_amp"] == ["d3"]
    assert got["next"] == D.dks_next(got["codes"])


def test_the_released_run_and_the_count(tmp_path, monkeypatch):
    from learn import board_tame as T

    plan = _plan(tmp_path, released=(("released", "r1"), ("released", "r2")))
    tame = tmp_path / "tame.json"
    tame.write_text(json.dumps({"select": 0, "amp": "pr12", "cls": "clean", "settings": {"m/a": "0.5", T.OUTPUT: "2"}}))
    for t in ("r1", "r2"):
        plan["songs"][f"released/{t}"]["tame"]["sha256"] = DR.file_sha(tame)
    monkeypatch.setattr(DR, "tame_source", lambda s_, t_, data=None: tame)
    DR.save_once(DR.control_path(tmp_path), {"ok": True}, tmp_path)
    out = {"r1": {"m/a": "0.5", T.OUTPUT: "-1"}, "r2": {"m/a": "0.7", T.OUTPUT: "-1"}}

    def search(d, make=None, lists=None, log=None):
        return _route(d, out[d.parent.name])
    n = DR.do_released(plan, (0, 1), tmp_path, make=object(), log=lambda m: None, checks=lambda: None, search=search)
    assert n == 30
    assert DR.read(DR.released_record_path("released", "r1", tmp_path))["same_sound"] is True
    assert DR.read(DR.released_record_path("released", "r2", tmp_path))["same_sound"] is False
    assert DR.read(DR.released_record_path("released", "r1", tmp_path))["same_sound_stored"] is True
    monkeypatch.setattr(DR, "the_plan", lambda data=None: plan)
    doc = DR.do_count(tmp_path)
    assert doc["diff_cards"] == 1 and doc["page"] is False and "no page" in doc["why"]


def test_the_dial_steps_wait_for_the_control(tmp_path):
    plan = _plan(tmp_path)
    with pytest.raises(SystemExit, match="has not passed"):
        DR.do_built(plan, (0, 1), tmp_path)
    with pytest.raises(SystemExit, match="has not passed"):
        DR.do_released(plan, (0, 1), tmp_path)
