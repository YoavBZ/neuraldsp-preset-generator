"""brd-tame's released presets for brdu-1 (`learn/board_tame_page.py`): who is on a card, the blind letters, the
level match's pure parts, the install's refusal and what it moves aside (never the user's own presets). Test keys are
plainly made up."""

import math

import pytest

from learn import board_tame as T
from learn import board_tame_page as P


def test_the_card_keeps_product_only_when_it_meets_the_level_condition():
    lv = {"model": {"short": 0.9}, "product": {"short": 5.6, "fits": False}}
    on, off = P.members(lv, {T.TAME: {}, T.TAME_LOCK: {}})
    assert on == sorted([T.MODEL, T.TAME, T.TAME_LOCK]) and list(off) == [T.PRODUCT] and "+5.6" in off[T.PRODUCT]
    on, off = P.members({**lv, "product": {"short": 1.0, "fits": True}}, {T.TAME: {}})
    assert on == sorted([T.MODEL, T.PRODUCT, T.TAME]) and off == {T.TAME_LOCK: "not made"}


def test_the_letters_are_seeded_per_song_and_name_nothing():
    on = [T.MODEL, T.PRODUCT, T.TAME, T.TAME_LOCK]
    a, b = P.letters_of("song-1", on), P.letters_of("song-1", list(reversed(on)))
    assert a == b and sorted(a) == ["A", "B", "C", "D"] and sorted(a.values()) == sorted(on)
    assert any(P.letters_of(f"song-{i}", on) != a for i in range(2, 12))         # the order differs between songs
    assert P.file_name("Hotel California Felder 1", "D") == "Hotel California Felder 1 - D"
    assert len(P.file_name("Hotel California Felder 1", "D")) <= P.NAME_MAX


def test_same_preset_letters_are_named_in_the_key():
    d = {"select": 1, "settings": {"a/b": "1"}}
    assert P.same_preset({"A": d, "B": {"select": 1, "settings": {"a/b": "2"}}, "C": dict(d)}) == [["A", "C"]]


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


def test_the_install_waits_for_the_seal_and_moves_aside_only_this_pages_files(tmp_path):
    assert P.install_refusal({}, "k", "m")
    assert P.install_refusal({T.KEY_RELEASED: {"key_sha256": "k", "match_sha256": "x"}}, "k", "m")
    assert P.install_refusal({T.KEY_RELEASED: {"key_sha256": "k", "match_sha256": "m"}}, "k", "m") is None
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
