"""brd-ampfit's grid page brdg-1 (`learn/board_ampfit_gridpage.py`, B4): the draw only on the cells that offer it and
with the user's words, the songs own-value's changed-amp songs against the live opponent, one stock a page, the board
for the entries, the page's leak words, and the read's cells on synthetic cards. Standard library only."""

import json

import pytest

from learn import board as B
from learn import board_ampfit as A
from learn import board_ampfit_gridpage as G
from learn import board_ampfit_run as RUN
from learn import product_stock as S

STOCK = {"model_data": {"m": "1"}, "stock_audio": {"clean": ["a"], "crunch": ["b"]}}


def _plan():
    songs = {"t0": {"cls": "clean", "amp_old": "ac20", "session": "s0", "routed": True},
             "t1": {"cls": "crunch", "amp_old": "sw50r", "session": "s1", "routed": True},
             "t2": {"cls": "crunch", "amp_old": "ac20", "session": "s1", "routed": True}}
    return {"order": list(songs), "songs": songs, "routed": list(songs), "stock": STOCK}


def _outcome(code="AFG-open", changed=("t0", "t1")):
    picks = {"t0": "pr12", "t1": "pr12", "t2": "ac20"}
    return {"code": code, "pickers": {A.OPP_PROD: {A.PRIMARY: {"changed": list(changed), "picks": picks}},
                                      A.OPP_OPEN: {A.PRIMARY: {"changed": [], "picks": {}}}}}


def test_the_draw_is_offered_only_on_the_users_cells_and_needs_the_users_words():
    for code in A.AFG_CODES:
        why = G.draw_refusal(_outcome(code), A.OPP_PROD, "yes, the grid page")
        assert (why is None) == (code in A.AFG_TO_USER), code
    assert "user's yes" in G.draw_refusal(_outcome(), A.OPP_PROD, " ")
    assert "no read against" in G.draw_refusal({"code": "AFG-open", "pickers": {}}, A.OPP_PROD, "yes")


def test_the_songs_are_own_values_changed_songs_against_the_live_opponent():
    songs = G.draw_songs(_outcome(), _plan(), A.OPP_PROD)
    assert [s["tag"] for s in songs] == ["t0", "t1"]
    assert songs[0] == {"tag": "t0", "cls": "clean", "kind": "realamp", "amp": "pr12", "opp_amp": "ac20",
                        "session": "s0"}
    assert songs[1]["kind"] == "built" and songs[1]["opp_amp"] == "sw50r"
    assert G.draw_songs(_outcome(), _plan(), A.OPP_OPEN) == []


def test_do_draw_dry_run_writes_nothing(tmp_path, monkeypatch):
    monkeypatch.setattr(S, "old_stock_record", lambda data=None: STOCK)
    doc, sha = G.do_draw("yes", tmp_path, entry={}, dry_run=True, outcome=_outcome(), plan=_plan())
    assert sha is None and doc["second"] == A.OPP_PROD and doc["first"] == A.ENTRY and doc["read"] == A.READ_GRID
    assert doc["stock_base"] == STOCK and doc["user_yes"]["said"] == "yes" and doc["caveats"]
    assert not any(tmp_path.rglob("*"))
    with pytest.raises(SystemExit, match="no changed-amp song"):
        G.do_draw("yes", tmp_path, entry={}, dry_run=True, outcome=_outcome(changed=()), plan=_plan())
    with pytest.raises(SystemExit, match="offered only"):
        G.do_draw("yes", tmp_path, entry={}, dry_run=True, outcome=_outcome("AFG-worse"), plan=_plan())


def test_one_stock_a_page(monkeypatch):
    draw = {"first": A.ENTRY, "second": A.OPP_PROD}
    monkeypatch.setattr(S, "old_stock_record", lambda data=None: STOCK)
    assert S.mixed_stock_refusal(G.stock_records(draw, _plan()), STOCK) is None
    moved = {**_plan(), "stock": {**STOCK, "model_data": {"m": "2"}}}
    assert S.mixed_stock_refusal(G.stock_records(draw, moved), STOCK)
    monkeypatch.setattr(S, "stock_now", lambda data=None: STOCK)
    assert S.mixed_stock_refusal(G.stock_records({**draw, "second": A.OPP_OPEN}, _plan()), STOCK) is None


def test_the_page_board_and_songs_are_built_kind_and_the_leak_words():
    draw = {"second": A.OPP_PROD, "songs": G.draw_songs(_outcome(), _plan(), A.OPP_PROD)}
    board = G.page_board(draw["songs"])
    assert [s["tag"] for s in board["songs"]] == ["t0", "t1"] and {s["kind"] for s in board["songs"]} == {"built"}
    assert {s["kind"] for s in G.page_songs(draw)} == {"built"}
    words = G.leak_words({"second": A.OPP_PROD, "songs": [{"tag": "0123456789ab", "session": "sess-x"}]})
    assert words == {"0123456789ab", "sess-x", A.ENTRY, A.OPP_PROD}


def test_writes_stay_under_the_page_root(tmp_path):
    assert G.gp_root(tmp_path) == RUN.root(tmp_path) / "gridpage"
    assert RUN.write_refusal(G.draw_path(tmp_path), tmp_path) is None
    assert RUN.write_refusal(B.board_root(tmp_path) / "x.json", tmp_path)


def _card(i, rf, rs, cls="crunch"):
    a, b = A.ENTRY, A.OPP_PROD
    letters = {"A": [a], "B": [b]} if i % 2 else {"A": [b], "B": [a]}
    heard = None if rf is None else {a: {"rank": rf, "close": 2}, b: {"rank": rs, "close": 1}}
    return {"tag": f"made-up-{i:02d}", "kind": "built", "cls": cls, "artist": None, "repeat": False,
            "item": {"letters": letters}, "heard": heard, "j0": {a: 0.8, b: 1.0}}


def test_the_read_cells():
    a, b = A.ENTRY, A.OPP_PROD
    above = [_card(i, 1, 2, "clean" if i < 4 else "crunch") for i in range(12)]
    r = G.grid_read(above, 12, a, b, sim_draws=0)
    assert r["code"] == "BRDG-above" and "not the board's current best yet" in r["then"]
    assert r["beside"]["leak_free_clean_realamp"]["cards"] == 4 and A.HOME_GROUND == r["beside"]["home_ground"]
    assert G.grid_read([_card(i, 2, 1) for i in range(12)], 12, a, b, sim_draws=0)["code"] == "BRDG-below"
    split = [_card(i, 1 + i % 2, 2 - i % 2) for i in range(12)]
    assert G.grid_read(split, 12, a, b, sim_draws=0)["code"] == "BRDG-unknown"
    thin = [_card(i, 1, 2) for i in range(6)] + [_card(i, None, None) for i in range(6, 12)]
    assert G.grid_read(thin, 12, a, b, sim_draws=0)["code"] == "BRDG-void"
    assert G.grid_read([], 0, a, b, stopped=True)["code"] == "BRDG-void"


def test_the_outcome_lines_end_with_the_ledger_record():
    a, b = A.ENTRY, A.OPP_PROD
    r = G.grid_read([_card(i, 1, 2) for i in range(12)], 12, a, b, sim_draws=0)
    lines = G.outcome_lines(json.loads(json.dumps(r, default=str)), "f" * 64)
    assert lines[0].startswith("BRDG-above") and f"{B.READ_KEY_PREFIX}{A.READ_GRID}_outcome" in lines[-1]
