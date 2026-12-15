"""brd-tame's released presets for brdu-1 (`learn/board_tame_page.py`): who is on a card, the blind letters, the
level match's pure parts, the install's refusal and what it moves aside (never the user's own presets). Test keys are
plainly made up."""

import json
import math

import pytest

from learn import board_tame as T
from learn import board_tame_page as P


def test_the_one_page_holds_brd_model_and_brd_tame_only():
    """2026-12-13: brdu-1 is one page, brd-tame against brd-model; Product and brd-tame-lock are left off and named."""
    lv = {"model": {"short": 0.0}, "product": {"short": 0.0, "fits": True}}
    on, off = P.members(lv, {T.TAME: {}, T.TAME_LOCK: {}})
    assert on == sorted([T.MODEL, T.TAME]) and sorted(off) == sorted([T.PRODUCT, T.TAME_LOCK])
    assert "one page" in off[T.PRODUCT] and "fits True" in off[T.PRODUCT] and "dropped" in off[T.TAME_LOCK]
    on, off = P.members(lv, {})
    assert on == [T.MODEL] and off[T.TAME] == "not made"
    assert P.PAGE_MEMBERS == (T.MODEL, T.TAME) and tuple(sorted(T.DECIDING)) == tuple(sorted(P.PAGE_MEMBERS))


def test_the_full_card_rule_still_holds_when_asked_for():
    lv = {"model": {"short": 0.9}, "product": {"short": 5.6, "fits": False}}
    on, off = P.members(lv, {T.TAME: {}, T.TAME_LOCK: {}}, page=P.MEMBERS)
    assert on == sorted([T.MODEL, T.TAME, T.TAME_LOCK]) and list(off) == [T.PRODUCT] and "+5.6" in off[T.PRODUCT]
    on, off = P.members({**lv, "product": {"short": 1.0, "fits": True}}, {T.TAME: {}}, page=P.MEMBERS)
    assert on == sorted([T.MODEL, T.PRODUCT, T.TAME]) and off == {T.TAME_LOCK: "not made"}


def test_survey3_retired_lets_the_install_run_without_its_answers(tmp_path):
    seal = {"key_sha256": "k", "match_sha256": "m", "survey3": P.SURVEY3_RETIRED}
    assert P.install_refusal({T.KEY_RELEASED: seal}, "k", "m", tmp_path) is None
    assert P.install_refusal({T.KEY_RELEASED: {**seal, "survey3": "retired"}}, "k", "m", tmp_path)
    assert P.install_refusal({T.KEY_RELEASED: {**seal, "key_sha256": "x"}}, "k", "m", tmp_path)


def test_the_seal_holds_hashes_and_counts_but_not_the_key():
    key = {"songs": {"s1": {"title": "Song", "letters": {"A": [T.TAME], "B": [T.MODEL]}, "shared": {},
                            "left_off": {T.PRODUCT: "x", T.TAME_LOCK: "y"}}}}
    match = {"renders": 8, "songs": {"s1": {"target_lufs": -8.53, "why": "w", "spread_db": 0.01,
                                            "letters": {"A": {"null_db": -120.0, "gain_after": 3.1},
                                                        "B": {"null_db": -130.0, "gain_after": 7.7}}}}}
    d = P.seal_doc(key, "k" * 64, match, "m" * 64, {"renders": 1852, "plan_sha256": "p", "files": {}})
    text = json.dumps(d)
    assert d["survey3"] == P.SURVEY3_RETIRED and d["members"] == [T.MODEL, T.TAME] and d["beside"] == []
    assert d["songs"]["s1"]["letters"] == 2 and d["songs"]["s1"]["worst_null_db"] == -120.0
    assert '"A"' not in json.dumps(d["songs"]) and "3.1" not in text and "7.7" not in text   # no key, no gains
    assert d["renders"] == {"match": 8, "phase2": 1852}


def test_the_letters_are_seeded_per_song_and_name_nothing():
    on = [T.MODEL, T.PRODUCT, T.TAME, T.TAME_LOCK]
    a, b = P.letters_of("song-1", on), P.letters_of("song-1", list(reversed(on)))
    assert a == b and sorted(a) == ["A", "B", "C", "D"] and sorted(e for g in a.values() for e in g) == sorted(on)
    assert any(P.letters_of(f"song-{i}", on) != a for i in range(2, 12))         # the order differs between songs
    assert P.file_name("Hotel California Felder 1", "D") == "Hotel California Felder 1 - D"
    assert len(P.file_name("Hotel California Felder 1", "D")) <= P.NAME_MAX


def test_identical_presets_share_one_letter_and_read_as_a_tie():
    """F1: a brd-tame fallback to brd-model's preset (the output gain apart) is one letter with brd-model."""
    model = {"select": 1, "settings": {"a/b": "1", "parameters/outputGain": "10.0"}}
    docs = {T.MODEL: model, T.TAME: {"select": 1, "settings": {"a/b": "1", "parameters/outputGain": "12.3"}},
            T.TAME_LOCK: {"select": 1, "settings": {"a/b": "2", "parameters/outputGain": "10.0"}},
            T.PRODUCT: {"select": 2, "settings": {"a/b": "1", "parameters/outputGain": "10.0"}}}
    groups = P.groups_of(list(docs), docs)
    assert sorted(groups) == sorted([(T.MODEL, T.TAME), (T.PRODUCT,), (T.TAME_LOCK,)])
    lt = P.letters_of("song-1", groups)
    assert sorted(lt) == ["A", "B", "C"] and [T.MODEL, T.TAME] in lt.values()
    assert P.pair_tied(lt, T.TAME, T.MODEL) and not P.pair_tied(lt, T.TAME, T.PRODUCT)
    assert P.letters_of("song-1", groups) == lt
    assert len(P.groups_of([T.MODEL, T.TAME_LOCK], docs)) == 2


def test_the_target_and_the_gain_solve():
    assert P.target_of({"A": -5.0, "B": -7.0}, -8.53) == (-8.53, "the 2026-12-13 page's Model median")
    t, why = P.target_of({"A": -5.0, "B": -11.3}, -8.53)
    assert t == -11.3 and "+24" in why
    d = P.gain_for(lambda x: -20.0 + 0.9 * x, -11.0, 0.0)                        # a meter slightly off linear
    assert abs(-20.0 + 0.9 * d + 11.0) < 1e-5
    assert P.grid(3.14) == 3.1 and P.grid(-0.05) in (-0.0, 0.0, -0.1)


def test_values_diff_compares_numbers_as_numbers():
    assert P.values_diff({"a": "1.0", "b": "true"}, {"a": "1", "b": "True"}, ["a", "b"]) == []
    assert P.values_diff({"a": "1.0"}, {"a": "1.1"}, ["a"]) == ["a"]


def test_the_install_waits_for_the_seal_and_survey3s_answers(tmp_path):
    assert P.install_refusal({}, "k", "m", tmp_path)
    assert P.install_refusal({T.KEY_RELEASED: {"key_sha256": "k", "match_sha256": "x"}}, "k", "m", tmp_path)
    seal = {"key_sha256": "k", "match_sha256": "m"}
    assert "survey3" in P.install_refusal({T.KEY_RELEASED: seal}, "k", "m", tmp_path)          # N3
    ans = tmp_path / "survey3" / "answers.json"
    ans.parent.mkdir()
    ans.write_text("{}")
    seal = {**seal, "survey3_answers": "survey3/answers.json", "survey3_answers_sha256": T.file_sha(ans)}
    assert P.install_refusal({T.KEY_RELEASED: seal}, "k", "m", tmp_path) is None
    ans.write_text('{"x": 1}')
    assert "not the sealed file" in P.install_refusal({T.KEY_RELEASED: seal}, "k", "m", tmp_path)


def test_the_cards_carry_the_controls_seen_box_inside_each_card():
    assert P.SEEN_BOX["kind"] == "checkbox" and P.SEEN_BOX["id"] == "controls_seen"     # N6


def test_the_install_moves_aside_only_this_pages_files(tmp_path):
    for n in ("Cut It Out - Model.xml", "Cut It Out - Product.xml", "Cut It Out - B.xml",
              "Cut It Out - Gary Moore Lead.xml", "Cut It Out - Gary Moore crunch.xml", "Cut It Out Live - A.xml",
              "Hotel California Felder 1 - Model.xml"):
        (tmp_path / n).write_text("x")
    got = [p.name for p in P.moved_aside(tmp_path, "Cut It Out")]
    assert got == ["Cut It Out - B.xml", "Cut It Out - Model.xml", "Cut It Out - Product.xml"]


def test_the_null_is_minus_infinity_for_a_pure_gain():
    np = pytest.importorskip("numpy")
    y = np.sin(np.arange(4800) / 7.0)
    assert P.null_db(y * 10 ** (3 / 20), y, 3.0) < -200 or P.null_db(y * 10 ** (3 / 20), y, 3.0) == -math.inf
    assert P.null_db(y * 1.1, y, 0.0) > -30
