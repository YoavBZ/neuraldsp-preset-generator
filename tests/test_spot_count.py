"""learn/spot_count.py, the pure part: the built mixes' recipes, the steering's names, the measure and the count."""
import pathlib
import sys

import pytest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))

from learn import spot_count as C  # noqa: E402


def test_at_least_eight_songs_and_a_held_out_half():
    groups = [v[0] for v in C.SONGS.values()]
    assert len(groups) >= 8 and [groups.count(k) for k in ("dev", "held", "fresh")] == [7, 7, 7]


def test_every_distance_is_met_loud_and_quiet_on_both_sides():
    seen = {}
    for t in C.SONGS:
        for k in C.kinds_of(t):
            for p, level in C.recipe(t, k)["g"]:
                seen.setdefault((abs(p), level), set()).add(p > 0)
    for p in C.POSITIONS:
        for level in (C.LOUD_DB, C.QUIET_DB):
            assert seen[(p, level)] == {True, False}, (p, level)


def test_recipes_hold_what_their_name_says():
    for t in C.SONGS:
        assert C.recipe(t, "one") == {"t": [0.0], "g": [], "room": None, "wide": None, "record": False, "mono": False}
        assert C.recipe(t, "one-record")["record"] and not C.recipe(t, "one-record")["g"]
        assert abs(C.recipe(t, "own-side")["t"][0]) in (0.3, 0.6, 1.0)
        assert C.recipe(t, "swap")["g"] == [(0.0, C.LOUD_DB)]
        assert len(C.recipe(t, "double")["t"]) == 2 and len(C.recipe(t, "side-pair")["g"]) == 2


def test_steers_are_novembers_positions_on_both_sides():
    assert sorted({abs(p) for p in C.STEERS}) == [0.3, 0.45, 0.6, 1.0] and len(C.STEERS) == 8
    assert C.stem_name(0.0) == "middle" and C.stem_name(-0.3) == "side-0.30"


def _m(own=-30.0, follows=0.2, keep=-0.5, sides=-30.0, gone=-30.0, sides_follow=0.2, p=0.6):
    m = {"keep": keep, "own": {x: -40.0 for x in C.STEERS}, "follows": {x: 0.2 for x in C.STEERS},
         "at": {x: -40.0 for x in C.STEERS}, "sides": sides, "gone": gone, "sides_follow": sides_follow}
    m["own"][p], m["follows"][p], m["at"][p] = own, follows, own
    return m


def test_the_call():
    assert C.call(_m())["call"] == "no"
    assert C.call(_m(own=-5.0)) == {"call": "yes", "at": 0.6, "switch": True}
    assert C.call(_m(own=-12.0))["call"] == "unclear"
    assert C.call(_m(own=-5.0, follows=0.8))["call"] == "no"                  # the same playing as the middle's
    assert C.call(_m(sides=-5.0, gone=-6.0)) == {"call": "yes", "at": "both", "switch": True}
    assert C.call(_m(sides=-5.0, gone=-20.0))["call"] == "no"                 # it is not in today's mono stem
    assert C.call(_m(own=2.0, keep=-6.0)) == {"call": "side", "at": None, "switch": False}


def test_the_switch_is_the_plans():
    assert C.call(_m(keep=-2.99))["switch"] and not C.call(_m(keep=-3.0))["switch"]


def test_the_truth_of_a_built_mix_is_what_its_stems_hold():
    level = lambda t, g: (t, g, -20.0)                                                                 # noqa: E731
    assert C.truth("one", None) == "no" and C.truth("double", None) == "side" and C.truth("swap", {}) == "side"
    assert C.truth("loud-a", {"today": level(-20, -23), "middle": level(-20, -40)}) == "yes"
    assert C.truth("loud-a", {"today": level(-20, -23), "middle": level(-20, -24)}) == "no"            # it stays
    assert C.truth("far-under", {"today": level(-20, -45), "middle": level(-20, -80)}) == "no"         # too faint
    assert C.truth("quiet-a", {"today": level(-20, -33), "middle": level(-20, -80)}) == "either"


def test_the_second_definition_needs_the_switch():
    assert C.counted("yes", True) == "yes" and C.counted("yes", False) == "kept"
    assert all(C.counted(t, s) == t for t in ("no", "side", "either") for s in (True, False))


def test_the_fresh_songs_leave_the_earlier_recipes_alone():
    assert C.recipe("abc49f27f30c", "loud-a")["g"] == [(-0.45, C.LOUD_DB)]
    assert [t for t in C.SONGS if C.SONGS[t][0] == "fresh"] == list(C.SONGS)[-7:]


def test_the_reading_and_its_odds():
    assert [C.reading(*x) for x in ((7, 0), (6, 0), (5, 1), (5, 2), (0, 7))] == [
        "7 or more", "6 or fewer", "6 or fewer", "open", "open"]
    sure = C.count_odds(6, {"yes": 1.0, "unclear": 0.0}, {"yes": 0.0, "unclear": 0.0})
    assert sure["error"] == 0 and sure["within 1"] == 1 and sure["6 or fewer"] == 1
    half = C.count_odds(6, {"yes": 0.5, "unclear": 0.0}, {"yes": 0.0, "unclear": 0.0})
    assert abs(half["error"] - 3.0) < 1e-9 and abs(sum(half[k] for k in ("7 or more", "6 or fewer", "open")) - 1) < 1e-9


def test_the_count_prints_totals_only():
    out = C.totals([_m(own=-5.0)] * 3 + [_m(own=-12.0)] * 2 + [_m()] * 5 + [_m(own=2.0, keep=-6.0)])
    assert out["calls"] == {"yes": 3, "unclear": 2, "no": 5, "side": 1} and out["estimate"] == 4.0
    assert out["yes, by distance"] == {"0.6": 3} and out["reading"] == "6 or fewer"
    assert out["the switch takes the middle stem"] == 10
    assert all(not isinstance(v, list) or len(v) <= 5 for v in out.values())


def test_a_reverb_is_the_middles_and_another_player_is_not():
    np = pytest.importorskip("numpy")
    signal = pytest.importorskip("scipy.signal")
    rng = np.random.default_rng(0)

    def player(seed):
        r = np.random.default_rng(seed)
        e = np.zeros(10 * C.FS)
        for k in np.sort(r.integers(0, len(e) - 4000, 30)):
            e[k:] = np.maximum(e[k:], np.exp(-np.arange(len(e) - k) / 4000.0))
        return e * r.standard_normal(len(e)) * 0.1

    a, b = player(1), player(2)
    tail = rng.standard_normal(6000) * np.exp(-np.arange(6000) / 1500.0)
    wet = signal.fftconvolve(a, tail / np.sqrt((tail ** 2).sum()))[:len(a)] * 0.5
    quiet = {C.stem_name(p): a * 1e-4 for p in C.STEERS}

    def m(side):
        stems = {"middle": a, "today": a + side, "sides": side, **quiet, "side+0.60": side}
        return C.measure(stems, {"middle": -20.0, "today": -19.0})

    other, room = m(b * 0.5), m(wet)
    assert C.call(other) == {"call": "yes", "at": 0.6, "switch": True}
    assert room["own"][0.6] < other["own"][0.6] - 6
    assert m(a * 0.5)["own"][0.6] < -20                                       # the same guitar, only panned
