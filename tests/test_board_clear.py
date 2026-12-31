"""brd-clear's stop test, the pure part (`learn/board_clear.py`): the songs and renders, the statistics, every outcome and
every flag reached, what each blocks, the arms R3 runs, and the ledger's three phases equal to the code. No numpy."""

import json
import math
import pathlib
import subprocess
import sys

import pytest

from learn import board_clear as C

REPO = pathlib.Path(__file__).resolve().parents[1]


def spread(tags, mean, sd=0.05):
    """A value a song: each session at `mean` + or - `sd` in turn, the mean of the session means being `mean`."""
    names = list(dict.fromkeys(C.SESSION[t] for t in tags))
    v = {n: mean + (sd if i % 2 else -sd) for i, n in enumerate(names)}
    if len(names) % 2:
        v[names[-1]] = mean
    return {t: v[C.SESSION[t]] for t in tags}


def errors(sum_less_today, sd=0.05):
    d = spread(C.SECOND_DRY, sum_less_today, sd) | dict.fromkeys(C.ONE_GUITAR, 0.0)
    return {t: {"today": 0.4, "true": 0.4 + v / 2, "sum": 0.4 + v} for t, v in d.items()}


def r1(x=-0.1):
    return C.r1_read(errors(x))


def r2(values):
    return C.r2_read(values)


ALL = tuple(C.SONGS)
TWICE = [t for t in ALL if sum(C.SESSION[u] == C.SESSION[t] for u in ALL) == 2]        # 10 songs, 5 sessions


def test_no_numpy_at_import():
    code = "import sys; import learn.board_clear; print('numpy' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False", out.stderr


def test_the_songs_and_the_renders():
    assert len(C.SONGS) == len(set(C.SONGS)) == 15
    assert set(C.SONGS) == set(C.SECOND_DRY) | set(C.ONE_GUITAR) and len(C.SECOND_DRY) == 12
    assert set(C.LOUD) <= set(C.SECOND_DRY) and not set(C.LEFT_OUT) & set(C.SONGS)
    assert all(C.SESSION[t] in C.BAND for t in C.SONGS)
    assert C.RANK_RENDERS == 12 * 21 + 3 * 14 + 15 == 309 <= C.CAPS[C.PHASE_RANK] == 336
    assert sum(C.CAPS.values()) <= C.CAP_ALL or C.CAP_ALL == 9000
    assert C.rank_jobs(C.SECOND_DRY[0])[:3] == [("start", "today"), ("start", "true"), ("start", "sum")]
    assert not any(g == "sum" for t in C.ONE_GUITAR for _, g in C.rank_jobs(t))


# --- the statistics ---------------------------------------------------------------------------------------------------------

def test_t_quantiles_and_the_interval():
    for df, want in ((1, 6.3138), (4, 2.1318), (11, 1.7959), (14, 1.7613)):
        assert C.t90(df) == pytest.approx(want, abs=1e-3)
    r = C.interval([1.0, 2.0, 3.0])
    assert (r["mean"], r["n"], r["below"]) == (2.0, 3, 0)
    assert r["hi90"] - 2 == pytest.approx(2.91999 / math.sqrt(3), abs=1e-4)
    assert C.interval([1.0])["lo90"] is None and C.interval([])["mean"] is None
    assert C.interval([1.0, float("nan")])["mean"] is None


def test_the_power_is_the_reviews():
    assert C.power(15, -0.20, 0.25) == pytest.approx(0.90, abs=0.01)
    assert C.power(15, -0.20, 0.37) == pytest.approx(0.635, abs=0.01)
    assert C.power(15, 0.0, 0.3) == pytest.approx(0.05, abs=0.002)
    assert C.sessions_needed(-0.20, 0.37) == 23
    assert C.sessions_needed(0.1, 0.3) is None and C.sessions_needed(-0.2, None) is None


def test_the_ranking_error():
    same = C.rank_error([1.0, 2.0, 4.0], [3.0, 6.0, 12.0])           # the same order and distances at another level
    assert same["err"] == pytest.approx(0) and same["right"] == same["of"] == 3 and same["lost"] == 0
    turned = C.rank_error([1.0, 2.0], [2.0, 1.0])
    assert turned["err"] == pytest.approx(2 * math.log(2)) and turned["right"] == 0
    assert turned["lost"] == pytest.approx(math.log(2))
    assert C.rank_error([1.0, None, 2.0, math.inf], [1.0, 1.0, 2.0, 1.0])["presets"] == 2
    with pytest.raises(ValueError):
        C.rank_error([1.0, None], [1.0, 1.0])


def test_a_session_counts_once():
    a, b = C.SECOND_DRY[0], next(t for t in C.SECOND_DRY if C.SESSION[t] != C.SESSION[C.SECOND_DRY[0]])
    twins = [t for t in C.SONGS if C.SESSION[t] == C.SESSION[a]]
    vals = dict.fromkeys(twins, 1.0) | {b: 0.0}
    assert C.by_group(vals)["mean"] == 0.5 and C.by_group(vals)["n"] == 2
    assert C.left_out(vals)[C.SESSION[a]] == 0.0


def test_the_sessions():
    """10 sessions, 7 of them with a second guitar; the swapped pairs are of one session each; 4 sessions an R3 arm."""
    count = (lambda tags: len({C.SESSION[t] for t in tags}))
    assert count(ALL) == 10 and count(C.SECOND_DRY) == 7 and len(TWICE) == 10
    assert len(C.SWAPPED) == 4 and all(C.SESSION[a] == C.SESSION[b] for a, b in C.SWAPPED)
    assert count(C.RECORD_ONEG_T) == count(C.RECORD_TWOG) == 4
    assert all(C.SESSION[t] in C.BAND for t in C.RECORD_SONGS)


# --- E11: the session decides, the song never does ---------------------------------------------------------------------------

def pairs_against_singles(tags, pairs, singles):
    return {t: pairs if t in TWICE else singles for t in tags}


def test_by_song_would_be_a_design_by_session_it_is_not_known():
    x = r2(pairs_against_singles(ALL, -0.30, 0.15))
    assert x["all"]["by_song"]["hi90"] < 0 < x["all"]["by_session"]["hi90"]
    assert x["all"]["by_session"]["n"] == x["sessions"] == 10
    assert not x["design"] and C.outcome([], r1(), x) == C.UNKNOWN


def test_by_song_r1_would_end_by_session_r2_runs():
    d = pairs_against_singles(C.SECOND_DRY, 0.10, -0.10)
    read = C.r1_read({t: {"today": 0.4, "true": 0.4, "sum": 0.4 + v} for t, v in d.items()})
    r = read["sum"]["second"]
    assert r["by_song"]["lo90"] > 0 > r["by_session"]["lo90"] and r["by_session"]["n"] == 7
    assert not read["worse"] and C.outcome([], read) is None


def test_the_mean_that_decides_is_the_sessions():
    x = r2(pairs_against_singles(ALL, -0.20, 0.25))
    assert x["all"]["by_song"]["mean"] < 0 < x["all"]["by_session"]["mean"]
    assert C.outcome([], r1(), x) == C.NO


def test_the_flags_go_by_session():
    x = r2(pairs_against_singles(C.SECOND_DRY, 0.10, -0.10) | dict.fromkeys(C.ONE_GUITAR, -1.0))
    assert x["second"]["by_song"]["lo90"] > 0 and C.flags(C.UNKNOWN, x)["hurts"] is False
    two = [t for t in C.RECORD_ONEG_T if C.SESSION[t] == "a-mi-lado"]
    assert len(two) == 2
    on = {t: -0.5 if t in two else -0.02 for t in C.RECORD_ONEG_T}
    got = C.r3_read(on, on, {t: 0.1 for t in C.RECORD_TWOG})
    assert got["oneg_t_record"]["by_session"]["n"] == 4 and got["oneg_t_record"]["by_song"]["n"] == 5


# --- the outcomes -----------------------------------------------------------------------------------------------------------

def test_fault_comes_first():
    assert C.outcome(["a control failed"], r1(0.5), r2(spread(ALL, -0.3))) == C.FAULT


def test_end_only_when_r1_is_decided_worse():
    assert C.outcome([], r1(0.2)) == C.END
    assert C.outcome([], r1(0.01)) is None                           # worse on average, not decided: R2 runs
    better = r1(-0.2)
    assert better["better"] and C.outcome([], better) is None         # R1 never decides for the design


def test_r1_reads_the_second_guitar_songs_only():
    e = errors(-0.1) | {t: {"today": 0.1, "true": 9.0, "sum": 9.0} for t in C.ONE_GUITAR}
    read = C.r1_read(e)
    assert not read["worse"] and read["sum"]["second"]["by_song"]["n"] == 12 and read["sum"]["all"]["by_session"]["mean"] > 0


def test_design():
    assert C.outcome([], r1(), r2(spread(ALL, -0.2))) == C.DESIGN


def test_unknown_when_the_interval_reaches_zero():
    wide = r2(spread(ALL, -0.05, sd=0.5))
    assert wide["all"]["by_session"]["hi90"] > 0 and C.outcome([], r1(), wide) == C.UNKNOWN


def test_an_interval_that_touches_zero_is_not_design():
    x = r2(spread(ALL, -0.2))
    x["all"]["by_song"]["hi90"] = 0.0
    assert C.r2_read(spread(ALL, -0.2))["design"] is True
    vals = spread(ALL, -0.2)
    h = C.by_group(vals)["hi90"]
    moved = r2({t: v - h for t, v in vals.items()})                   # the upper end moved onto 0
    assert abs(moved["all"]["by_session"]["hi90"]) < 1e-12
    assert C.outcome([], r1(), r2({t: v - h + 1e-6 for t, v in vals.items()})) == C.UNKNOWN


def test_one_session_that_carries_it_is_not_design():
    """The mean is below 0 only through one session."""
    read = r2({t: (-1.0 if C.SESSION[t] == "prodigal" else 0.01) for t in ALL})
    assert read["all"]["by_session"]["mean"] < 0 < read["all"]["session_left_out"]["prodigal"]
    assert not read["design"] and C.outcome([], r1(), read) == C.UNKNOWN


def test_every_session_left_out_must_stay_below_zero():
    good = C.one_read(spread(ALL, -0.2))
    assert C.below(good["by_session"]) and set(good["session_left_out"]) == {C.SESSION[t] for t in ALL}
    only = r2({t: -0.2 for t in ALL if C.SESSION[t] == "prodigal"})     # one session: nothing is left without it
    assert not only["design"] and only["all"]["session_left_out"] == {"prodigal": None}


@pytest.mark.parametrize("mean", [0.0, 0.2])
def test_no_at_exactly_zero_and_above(mean):
    vals = dict.fromkeys(ALL, 0.0) if not mean else spread(ALL, mean)
    assert C.outcome([], r1(), r2(vals)) == C.NO


def test_no_song_left_is_a_fault():
    assert C.outcome([], None, r2({})) == C.FAULT


def test_every_outcome_has_a_row_and_a_next_step():
    assert C.CODES == (C.FAULT, C.END, C.DESIGN, C.UNKNOWN, C.NO)
    assert all(o["when"] and o["then"] for o in C.OUTCOMES)


# --- E14: a refused search in R2, read twice ----------------------------------------------------------------------------------

def test_the_outcome_is_the_row_both_readings_give():
    design, unknown, no = r2(spread(ALL, -0.2)), r2(spread(ALL, -0.05, sd=0.5)), r2(spread(ALL, 0.2))
    for x, code in ((design, C.DESIGN), (unknown, C.UNKNOWN), (no, C.NO)):
        assert C.outcome([], r1(), x) == C.outcome([], r1(), x, x) == code
    for a, b in ((design, unknown), (design, no), (no, design), (unknown, no), (no, unknown)):
        assert C.outcome([], r1(), a, b) == C.UNKNOWN
    assert C.outcome(["the control"], r1(), design, design) == C.FAULT
    assert C.outcome([], r1(0.2), design, design) == C.END
    assert C.outcome([], r1(), r2({}), design) == C.FAULT                 # every search refused: nothing was read


def test_one_song_in_place_can_turn_the_row():
    """Without the refused song it is a design; with a far worse preset in its place it is not known."""
    vals = spread(ALL, -0.2)
    gone = "498a84f37e7f"                                                # alone in its session
    without = r2({t: v for t, v in vals.items() if t != gone})
    in_place = r2({**vals, gone: 1.5})
    assert without["design"] and without["sessions"] == 9 and in_place["sessions"] == 10
    assert C.outcome([], r1(), without) == C.DESIGN and C.outcome([], r1(), without, in_place) == C.UNKNOWN


def test_a_blocking_flag_is_up_when_either_reading_raises_it():
    calm, bad = r2(spread(ALL, -0.2)), r2(spread(C.SECOND_DRY, 0.2) | dict.fromkeys(C.ONE_GUITAR, -9.0))
    assert C.flags(C.UNKNOWN, calm)["hurts"] is False
    assert C.flags(C.UNKNOWN, calm, in_place=bad)["hurts"] is C.flags(C.UNKNOWN, bad, in_place=calm)["hurts"] is True
    quiet = r2(dict.fromkeys(C.LOUD, 0.0) | spread([t for t in ALL if t not in C.LOUD], -0.4))
    assert C.flags(C.DESIGN, calm, r3(), quiet)["rests-on-7"] is True
    assert C.flags(C.UNKNOWN, calm, r3(twog=0.1), r2(spread(ALL, 0.1)))["record-differs"] is True


def test_the_refusals_are_the_products_own():
    from learn import product_rebuild as PR

    assert set(C.REFUSALS) < set(PR.FALLBACKS) and set(PR.TAME_FALLBACKS) < set(C.REFUSALS)
    assert set(PR.FALLBACKS) - set(C.REFUSALS) == {"assets", "rebuild", "average", "reference", "start_forms"}
    assert not set(PR.NOT_ROUTED) & set(C.REFUSALS)


# --- E13: R3 can't void R2 ----------------------------------------------------------------------------------------------------

def test_an_unread_arm_of_r3_blocks_training_and_changes_no_outcome():
    x = r2(spread(ALL, -0.2))
    no_twog = C.r3_read(spread(C.RECORD_ONEG_T, -0.1), spread(C.RECORD_ONEG_T, 0.0), {})
    f = C.flags(C.DESIGN, x, no_twog)
    assert f["record-differs"] == C.NOT_READ and f["remover-open"] is False
    assert C.training_blocks(C.DESIGN, f, no_twog) == ["record-differs not read"]
    no_oneg = C.r3_read({}, {}, spread(C.RECORD_TWOG, -0.1))
    f = C.flags(C.DESIGN, x, no_oneg)
    assert f["remover-open"] == C.NOT_READ and C.training_blocks(C.DESIGN, f, no_oneg) == []


# --- the flags --------------------------------------------------------------------------------------------------------------

def r3(oneg=-0.1, twog=-0.1, sd=0.02):
    return C.r3_read(spread(C.RECORD_ONEG_T, oneg, sd), spread(C.RECORD_ONEG_T, 0.0), spread(C.RECORD_TWOG, twog, sd))


def test_flags_not_read_before_their_step():
    assert set(C.flags(C.FAULT).values()) == set(C.flags(C.END).values()) == {C.NOT_READ}
    f = C.flags(C.DESIGN, r2(spread(ALL, -0.2)))
    assert f == {"hurts": False, "rests-on-7": False, "record-differs": C.NOT_READ, "remover-open": C.NOT_READ}
    assert C.training_blocks(C.DESIGN, f) == ["record-differs not read"]


def test_hurts():
    x = r2(spread(C.SECOND_DRY, 0.2) | dict.fromkeys(C.ONE_GUITAR, -9.0))
    f = C.flags(C.UNKNOWN, x, r3())
    assert f["hurts"] is True
    assert "hurts" in C.training_blocks(C.DESIGN, f, r3())


def test_rests_on_7():
    quiet = [t for t in ALL if t not in C.LOUD]
    x = r2(dict.fromkeys(C.LOUD, 0.0) | spread(quiet, -0.4))
    assert C.flags(C.DESIGN, x, r3())["rests-on-7"] is True           # a mean of exactly 0 counts
    assert C.flags(C.UNKNOWN, x, r3())["rests-on-7"] is False         # only with CLE-design
    assert C.training_blocks(C.DESIGN, C.flags(C.DESIGN, x, r3()), r3()) == ["rests-on-7"]


def test_record_differs_blocks_only_when_decided():
    x = r2(spread(ALL, -0.2))
    unsure, sure = r3(twog=0.01, sd=0.3), r3(twog=0.3)
    assert C.flags(C.DESIGN, x, r3())["record-differs"] is False
    assert C.training_blocks(C.DESIGN, C.flags(C.DESIGN, x, r3()), r3()) == []
    f = C.flags(C.DESIGN, x, unsure)
    assert f["record-differs"] is True and C.training_blocks(C.DESIGN, f, unsure) == []
    f = C.flags(C.DESIGN, x, sure)
    assert f["record-differs"] is True and C.training_blocks(C.DESIGN, f, sure) == ["record-differs"]


def test_remover_open():
    x = r2(spread(ALL, 0.1))
    assert C.flags(C.NO, x, r3(oneg=-0.3))["remover-open"] is True
    assert C.flags(C.NO, x, r3(oneg=-0.01, sd=0.3))["remover-open"] is False
    assert C.flags(C.DESIGN, r2(spread(ALL, -0.2)), r3(oneg=-0.3))["remover-open"] is False


def test_only_design_asks_for_training():
    for code in (C.FAULT, C.END, C.UNKNOWN, C.NO):
        assert C.training_blocks(code, C.flags(code)) == [code]


def test_the_arms_after_each_outcome():
    assert C.record_arms(C.FAULT) == C.record_arms(C.END) == C.record_arms(None) == ()
    assert C.record_arms(C.NO) == (C.ONEG_T,)
    assert C.record_arms(C.DESIGN) == C.record_arms(C.UNKNOWN) == (C.ONEG_T, C.TWOG)
    after_no = C.r3_read(spread(C.RECORD_ONEG_T, -0.1), spread(C.RECORD_ONEG_T, 0.0), {})
    assert after_no["twog_record"] is None
    assert C.flags(C.NO, r2(spread(ALL, 0.1)), after_no)["record-differs"] == C.NOT_READ


def test_fewer_songs_are_read_with_their_own_power():
    got = r2(spread(ALL[:9], -0.2))
    assert got["songs"] == 9 and got["power"][0]["power"] < C.power(10, -0.20, 0.25)
    assert got["power"][0]["power"] == C.power(got["sessions"], -0.20, 0.25)
    assert C.outcome([], None, r2({ALL[0]: -1.0})) == C.UNKNOWN        # one song: no interval, so never a design


def test_input_faults():
    good = {"usable": True, "guitars": [{"accepted": True}]}
    bad = {"usable": True, "guitars": [{"accepted": True}, {"accepted": False}]}
    assert C.input_faults({"a": good}, ["a"]) == []
    assert len(C.input_faults({"a": good, "b": bad, "c": {"usable": False}}, ["a", "b", "c"])) == 2
    assert C.input_faults({"b": bad}, []) == []                        # left out, so not a fault


# --- the ledger -------------------------------------------------------------------------------------------------------------

def entry():
    d = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    from learn import board as B

    return B.entry_of(json.dumps(d))


def test_the_ledger_holds_this_codes_declaration():
    e = entry()
    assert C.declared_refusal(e) is None
    assert C.declared_refusal(None) and C.declared_refusal({**e, C.PHASE_TWOG: {**e[C.PHASE_TWOG], "opponent": "x"}})


def test_the_declaration_names_what_it_must():
    one, two, three = (C.declaration(p) for p in C.PHASES)
    assert one["entry"] == "brd-clear" and one["renders"]["cap"] == 336 and set(one["gate"]) == {
        "board_entry", "product_change", "cheapest", "next", "end_to_end"}
    assert [o["code"] for o in two["outcomes"]] == list(C.CODES) and set(two["flags"]) == set(C.FLAGS)
    assert two["renders"]["cap"] == 5500 and three["renders"]["cap"] == 3100
    assert "today's product" not in json.dumps([one, two, three])       # E4: the opponent's own name
    assert any("can't settle" in x for x in two["limits"])              # E10
    assert any("leans slightly towards TWOG" in x for x in two["limits"])     # E12
    assert any("3 songs and its exact timing on 8" in x for x in two["limits"])               # E15
    assert any("5979ba307dfb" in x and "0.01" in x for x in two["limits"])
    assert "outcome stands" in three["a_fault_or_a_refused_search"] and "R3 is not one" in two["outcomes"][0]["when"]   # E13
    assert "settings model" in two["a_refused_search"] and two["counted_as_refused"] == list(C.REFUSALS)              # E14
    assert "session" in one["deciding"] and "session" in two["deciding"] and "session" in three["interval"]     # E11
    assert all("session" in o["when"] for o in two["outcomes"][1:])
    assert len(one["same_recordings_swapped"]) == 4
    assert two["power"]["at_10_sessions"] == [0.75, 0.47]
