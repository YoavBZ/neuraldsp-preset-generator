"""brd-ceil (`learn/board_ceil.py`; docs/board-plan.md U5): the search's part record (half A searched, lag 0, Cen on the
truth's amp), the amp check, the `--first` gate, the answers' report (a refused song named with its reason, never
dropped), section 2's beside check, and (numpy) the blank: half A alone handed to the search. Test keys are made up."""

import pytest

from learn import board as B
from learn import board_ceil as C


def _truth(cls="crunch", select=1):
    return {"amp": "pr12", "cls": cls, "select": select, "settings": {"m/k": "0.3"}}


def _cen(select=1):
    return B.preset_doc(select, {"m/k": "0.5"})


def test_the_part_searches_half_a_at_lag_0_from_cen_on_the_truths_amp():
    p = C.part_of("made-up-tag1", _truth(), _cen())
    assert p == {"pkey": "made-up-tag1", "amp": "pr12", "cls": "crunch", "search": "A", "held": "B", "lag": 0,
                 "cen": {"select": 1, "settings": {"m/k": "0.5"}}}
    assert (B.SEARCH_HALF, B.HELD_HALF) == ("A", "B")
    assert C.select_refusal(_truth(), _cen()) is None
    assert "not the truth's amp" in C.select_refusal(_truth(select=2), _cen())
    assert (C.DRY, C.REF) == ("true", "truth")


def test_the_rest_waits_for_the_first_two():
    first = ["t1", "t2"]
    assert "not searched" in C.first_refusal(first, {"t1": {}, "t2": None})
    assert "start check" in C.first_refusal(first, {"t1": {"refused": {"start": {"value": 1}}}, "t2": {}})
    assert C.first_refusal(first, {"t1": {"answer": {}}, "t2": {"refused": {"search": "x"}}}) is None
    assert C.FIRST == 2


def test_a_refused_song_is_named_with_its_reason_never_dropped():
    recs = {"t1": {"answer": {}, "renders": 263}, "t2": {"refused": {"start": {"value": 0.9}}, "renders": 3},
            "t3": {"answer": {}, "fallback": "step1", "renders": 250}}
    rep, why = C.answers_report(recs, {"t2": "rerun refused"}, ["t1", "t2", "t3"])
    assert rep["refused"] == {"t2": {"start": {"value": 0.9}}} and rep["fallbacks"] == {"t3": "step1"}
    assert rep["renders"] == 516 and "t2" in why and "orchestrator" in why
    rep, why = C.answers_report({k: v for k, v in recs.items() if k != "t2"}, {}, ["t1", "t3"])
    assert why is None and rep["songs"] == 2


def test_brd_now_equals_the_start_only_where_section_2_expects_it():
    cen = _cen()
    assert C.now_equals_start(cen, cen, _truth()) is True
    assert C.now_equals_start(B.preset_doc(1, {"m/k": "0.9"}), cen, _truth()) is False
    assert C.now_equals_start(cen, cen, _truth(cls="clean")) is None          # a clean song: the dry clean start
    assert C.now_equals_start(B.preset_doc(2, {"m/k": "0.5"}), cen, _truth()) is None   # another amp
    assert C.now_equals_start(None, cen, _truth()) is None


def test_the_search_is_handed_half_a_alone():
    np = pytest.importorskip("numpy")
    from analysis.aligned import SAMPLE_RATE

    from learn import knob_ceiling as K
    from learn import scratch_search as S

    truth = np.random.default_rng(5).standard_normal(int(10.0 * SAMPLE_RATE)) * 0.1
    ref = C.blank_truth(truth)
    lo, hi = S.search_window("A", K.R.HALVES, SAMPLE_RATE)
    assert not np.any(ref[:lo]) and not np.any(ref[hi:]) and np.array_equal(ref[lo:hi], truth[lo:hi])
    assert C.blank_refusal(ref) is None
    assert "outside half A" in C.blank_refusal(truth)
    assert "silent" in C.blank_refusal(np.zeros_like(truth))
    assert truth[0] != 0.0                                                  # the stored truth is not changed in place


def test_paths_sit_under_the_board_root(tmp_path):
    assert C.start_path("t1", tmp_path) == tmp_path / "ceil" / "start" / "t1.json"
    assert C.search_path("t1", tmp_path) == tmp_path / "ceil" / "search" / "t1.json"
    assert C.answers_path(tmp_path) == tmp_path / "ceil" / "answers.json"
    assert C._mine(["b", "a", "c"], (0, 2)) == ["a", "c"]
