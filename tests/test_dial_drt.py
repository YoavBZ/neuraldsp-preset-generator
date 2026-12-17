"""brd-dial's DRT (`learn/dial_drt.py`): the draw, the hold-out rule, the combined readout, the record and the guards.
The pure parts are standard library (CI has no numpy or torch)."""

import ast
import json
import pathlib

import pytest

from learn import board_dial as D
from learn import dial_drt as T

REPO = pathlib.Path(__file__).resolve().parents[1]


def test_the_module_imports_only_the_standard_library_at_module_level():
    tree = ast.parse((REPO / "learn" / "dial_drt.py").read_text())
    mods = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module.split(".")[0])
    assert mods <= {"__future__", "argparse", "hashlib", "json", "random", "time", "learn"}


def _unit(s, unit, amp, di, band="B", cls="clean", player=None):
    return {"set": s, "unit": unit, "amp": amp,
            "prt": {"di": di, "band": band, "cls": cls, "sd": "/x", "track": "t.wav", "start_s": 0.25,
                    **({"player": player} if player else {})}}


PLAYERS = {"one": {"goatplayer1"}, "two": {"goatplayer2", "goatplayer4", "ccband"}}


def test_parts_group_the_labelled_rows_by_unit():
    units = [_unit("bks", "set5/S/1DI.wav@10#2Reamp.wav", a, "set5/S/1DI.wav", "BKS", "crunch") for a in D.AMPS]
    units += [_unit("goat", "goat/item_3@140.0#amp_1", "pr12", "goat/item_3", "GOAT player1"),
              _unit("cap1", "cap/zz#ac20", "ac20", "goat/item_4", "cycle", player="player2"),
              _unit("n12", "n/1", "pr12", "x"), _unit("goat", "goat/item_5@1#amp_2", "sw50r", "goat/item_5")]
    labels = {(u["unit"], u["amp"]): {"output_key": f"{u['unit']}|{u['amp']}"} for u in units[:5] + [units[5]]}
    parts = T.parts_of(units, labels, PLAYERS)
    assert sorted(p["set"] for p in parts) == ["bks", "cap1", "goat"]                    # n12 out; an unlabelled unit out
    bks = next(p for p in parts if p["set"] == "bks")
    assert [r["amp"] for r in bks["rows"]] == list(D.AMPS) and bks["session"] == "set5/S"
    assert bks["bases"] == ["set5/S/1DI.wav@10"] and bks["player"] == "bks" and bks["groups"] == []   # in neither group
    cap = next(p for p in parts if p["set"] == "cap1")
    assert cap["bases"] == ["cap/zz"] and cap["session"] == "goat/item_4" and len(cap["id"]) == 12
    assert cap["player"] == "goatplayer2" and cap["groups"] == ["two"]                   # its DI's GOAT player
    goat = next(p for p in parts if p["set"] == "goat")
    assert goat["groups"] == ["one"]
    assert T.group_players([{"group": "one", "player": "GOAT player1"}, {"group": "two", "player": None,
                                                                        "band": "CC Band"}]) == \
        {"one": {"goatplayer1"}, "two": {"ccband"}}


def _rows():
    rows = []
    for g in D.GROUPS:
        for f in range(D.LABEL_FOLDS):
            rows.append({"id": f"{g}{f}", "group": g, "fold": f, "di": f"goat/{g}{f}",
                         "centre": f"cap/{g}{f}#pr12|pr12", "centre_any": f"cap/{g}{f}#pr12|pr12"})
            rows.append({"id": f"{g}{f}w", "group": g, "fold": f, "di": f"goat/{g}{f}", "centre": None,
                         "centre_any": "cap/wide#pr12|pr12"})
    return rows


def test_cell_infos_and_the_draw():
    rows = _rows()
    bs = {r["id"]: f"sess-{r['group']}" for r in rows}
    infos = T.cell_infos(rows, bs)
    assert set(infos) == {f"{g}|{f}" for g, f in D.PHASE0_CELLS}
    one0 = infos["one|0"]
    assert one0["dis"] == {f"goat/one{f}" for f in range(1, D.LABEL_FOLDS)} and one0["sessions"] == {"sess-one"}
    assert one0["group"] == "one" and infos["two|3"]["group"] == "two"
    assert "cap/wide" not in one0["bases"]                                    # a wide draw carries no label values
    pool = {"one": [{"sid": "s1", "session": "sess-one", "band": "b1", "start_s": 0.0}],
            "two": [{"sid": "s2", "session": "sess-two", "band": "b2", "start_s": 0.0}]}
    parts = [{"id": "p1", "unit": "u1", "set": "bks", "groups": [], "di": "set5/S/1.wav", "session": "set5/S", "band": "BKS",
              "cls": "clean", "bases": ["set5/S/1.wav@1"], "rows": [{"amp": "pr12", "label": "k"}], "audio": {}},
             {"id": "p2", "unit": "u2", "set": "cap1", "groups": ["one"], "di": "goat/one1", "session": "goat/one1",
              "band": "c",
              "cls": "clean", "bases": ["cap/one1"], "rows": [{"amp": "pr12", "label": "cap/one1#pr12|pr12"}],
              "audio": {}},
             {"id": "p3", "unit": "u3", "set": "goat", "groups": [], "di": "goat/one1", "session": "goat/one1",
              "band": "c",
              "cls": "clean", "bases": [f"cap/{g}{f}" for g in D.GROUPS for f in range(D.LABEL_FOLDS)],
              "rows": [{"amp": "pr12", "label": "cap/two1#pr12|pr12"}],
              "audio": {}}]
    doc = T.draw_doc(parts, infos, pool)
    by = {p["id"]: p for p in doc["parts"]}
    assert set(by["p1"]["held"]) and by["p1"]["backing"]["group"] in D.GROUPS
    p2 = by["p2"]                                    # a group-one player: only group two's cells, group one's backing
    assert p2["held"] == [f"two|{f}" for f in range(D.LABEL_FOLDS)] and p2["backing"]["group"] == "one"
    assert all(c.split("|")[0] != p["backing"]["group"] for p in doc["parts"] for c in p["held"])
    assert doc["counts"]["cap1"]["held_by_more"] == 1 and doc["counts"]["bks"]["drawn"] == 1
    assert "p3" not in by and doc["counts"]["goat"] == {"parts": 1, "eligible": 0, "drawn": 0, "rows": 0, "held_by_one_cell": 0, "held_by_more": 0}
    assert doc["key"] == D.KEY_REALAMP_DRAW and doc["renders"] == 0 and doc["separations"] == 2
    assert T.draw_doc(parts, infos, pool) == doc                                          # seeded
    for p in doc["parts"]:
        assert {"g2r_db", "mid_lufs", "mastered", "pan"} <= set(p) and p["backing"]["session"] != p["session"]


def test_combine_and_cen_ids():
    a = {"cont": {"x": 0.2}, "sw": {"s": 0.4}, "cat": {"m": 1}, "cls_p": 0.2}
    b = {"cont": {"x": 0.4}, "sw": {"s": 0.8}, "cat": {"m": 2}, "cls_p": 0.6}
    c = {"cont": {"x": 0.6}, "sw": {"s": 0.6}, "cat": {"m": 2}, "cls_p": 0.4}
    got = T.combine([a, b, c])
    assert abs(got["cont"]["x"] - 0.4) < 1e-12 and abs(got["sw"]["s"] - 0.6) < 1e-12 and got["cat"]["m"] == 2
    assert T.combine([a, b])["cat"]["m"] == 1                                              # a tie: the smaller index
    assert T.held_ids({"one|0": ["b", "a"], "two|0": ["c", "a"], "one|1": ["z"]}, ["one|0", "two|0"]) == ["a", "b", "c"]


def test_the_record_from_fake_cells(monkeypatch):
    from learn import dial_read as R

    heads = (D.CLASS_HEAD, D.INPUT_GAIN, "drive2/drive2Active")
    monkeypatch.setattr(R, "all_heads", lambda: heads)
    monkeypatch.setattr(R, "part_of", lambda h: "sw" if h.endswith("Active") else "cont")
    cells, preds = {}, {}
    for i in range(40):
        cls = "crunch" if i % 2 else "clean"
        rid = f"p{i}|pr12"
        preds[rid] = {"cont": {D.INPUT_GAIN: 0.5 + (0.01 if i % 3 else -0.01)}, "sw": {"drive2/drive2Active": 0.1 if i % 2 else 0.9},
                      "cat": {}, "cls_p": 0.8 if i % 2 else 0.2}
        cen = {"cont": {D.INPUT_GAIN: 0.2}, "sw": {"drive2/drive2Active": 1}, "cat": {}}
        consts = {"given": {"cells": {f"pr12|{c}": cen for c in D.CLASSES}}}
        test = [{"id": rid, "di": f"d{i % 10}", "label": f"L{i}", "group": "bks" if i < 20 else "goat",
                 "render_lufs": None, "cls": cls, "amp": "pr12", "cont": {D.INPUT_GAIN: 0.5},
                 "sw": {"drive2/drive2Active": i % 2}, "cat": {}}]
        cells[f"p{i}"] = {"test": test, "consts": consts, "set": "bks" if i < 20 else "goat"}
    rep = {"every_head": {"holm_preview": {"ships": [D.CLASS_HEAD, D.INPUT_GAIN, "delay/delayActive"]}}}
    rec = T.record_doc({"parts": [{}] * 40}, cells, preds, rep, n=200)
    assert rec["heads"] == [D.INPUT_GAIN] and rec["code"] == "DRT-transfers"
    assert rec["removed"] == ["drive2/drive2Active"]                     # decided worse than Cen; not a pilot ship either
    assert rec["beside"]["class_auc"]["auc"] == 1.0 and set(rec["beside"]["bks_alone"]) == {D.INPUT_GAIN}
    assert rec["counts"] == {"parts": 40, "rows": 40, "by_set": {"bks": 20, "goat": 20, "cap1": 0}}
    assert rec["renders"] == 0 and rec["key"] == D.KEY_REALAMP and isinstance(rec["removed"], list)


def test_the_guards(tmp_path, monkeypatch):
    from learn import dial_fans as DF
    from learn import dial_read as R

    monkeypatch.setattr(DF, "guard_amend", lambda data=None, entry=None: (entry, {}))
    with pytest.raises(SystemExit, match="no phase_board_dial_freeze_amend"):
        T.guard(tmp_path, {})
    with pytest.raises(SystemExit, match="not this code's"):
        T.guard(tmp_path, {D.KEY_FREEZE_AMEND: {"x": 1}})
    rp = R.read_paths(D.PILOT_PART, tmp_path)
    monkeypatch.setattr(R, "sealed_pilot", lambda data=None, entry=None: rp)
    e = {D.KEY_FREEZE_AMEND: D.freeze_amend()}
    with pytest.raises(SystemExit, match="no phase_board_dial_pilot_outcome"):
        T.guard(tmp_path, e)
    from learn import board as B

    for code, ok in (("DHR-fx", False), ("DHR-drive-grow", True)):
        p = tmp_path / code / "outcome.json"
        p.parent.mkdir()
        p.write_text(json.dumps({"code": code}))
        rp = dict(rp, outcome=p)
        monkeypatch.setattr(R, "sealed_pilot", lambda data=None, entry=None, rp=rp: rp)
        e2 = dict(e, **{D.KEY_PILOT_OUT: {"sha256": B.file_sha(p), "code": code}})
        if not ok:
            with pytest.raises(SystemExit, match="does not lead to DRT"):
                T.guard(tmp_path, e2)
            continue
        with pytest.raises(SystemExit, match="phase_board_dial_realamp_draw"):
            T.guard(tmp_path, e2)
        assert T.guard(tmp_path, e2, draw=False)[2]["code"] == code
        d = T.drt_paths(tmp_path)["draw"]
        d.parent.mkdir(parents=True)
        d.write_text("{}")
        assert T.guard(tmp_path, dict(e2, **{D.KEY_REALAMP_DRAW: {"sha256": B.file_sha(d)}}))[2]["code"] == code
    assert R.drt_path(tmp_path) == T.drt_paths(tmp_path)["record"]                          # the freeze reads this file


def test_the_read_after_phase_2b_is_refused(tmp_path):
    """The PR #745 review's F3: no after-2b read until Phase 2b is coded with its own nets, record and key."""
    with pytest.raises(SystemExit, match="Phase 2b is not coded"):
        T.main(["read", "--after-2b", "--data-dir", str(tmp_path)])


def test_the_outcome_follows_the_sealed_report(tmp_path, monkeypatch):
    """F6: drt.json (the report) is sealed first; the outcome is written once from it, sealed apart."""
    from learn import board as B
    from learn import dial_read as R

    e = {}
    monkeypatch.setattr(T, "guard", lambda data=None, entry=None, draw=True: (entry, None, None))
    rec = T.drt_paths(tmp_path)["record"]
    rec.parent.mkdir(parents=True)
    rec.write_text(json.dumps({"code": "DRT-transfers", "removed": ["drive2/drive2Active"], "then": "x"}))
    with pytest.raises(SystemExit, match="phase_board_dial_realamp sha256"):
        T.outcome(tmp_path, e, log=lambda *_: None)
    e[D.KEY_REALAMP] = {"sha256": B.file_sha(rec)}
    doc = T.outcome(tmp_path, e, log=lambda *_: None)
    assert doc["code"] == "DRT-transfers" and doc["removed"] == ["drive2/drive2Active"]
    assert doc["report_sha256"] == B.file_sha(rec) and R.drt_outcome_path(tmp_path).exists()
    with pytest.raises(SystemExit):
        T.outcome(tmp_path, e, log=lambda *_: None)                                        # written once
    assert "realamp_outcome" in D.DRT_OUTCOME_RULE and D.KEY_REALAMP_OUT == "phase_board_dial_realamp_outcome"
