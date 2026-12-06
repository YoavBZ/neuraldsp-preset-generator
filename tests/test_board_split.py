"""brd-split's core (`learn/board_split.py`, unit B1) and the search's space (`board_search_run.stage` and `step1` with
`space`): the two blocks split C1a's step-1 space exactly; with no space the record is the pinned search's on a stub
renderer; a restricted space runs the copy path and says so; V1 holds the gain block and V1' (step 1 only, its best the
answer) holds the linear block, every held key of the answer equal to the start's; the composites; the screen's rule
(amendment 4) and its guard; the declaration U0 sealed. Test keys are plainly made up; numpy behind importorskip."""

import pathlib

import pytest

from learn import board as B
from learn import board_search_run as R
from learn import board_split as SPL
from tests.test_board_search_run import LISTS, _Stub, _stub_cen

REPO = pathlib.Path(__file__).resolve().parents[1]


def test_the_module_imports_no_numpy_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board_split; print('numpy' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False", out.stderr


# --- the blocks ---------------------------------------------------------------------------------------------------------

def test_block_of_names_the_gain_and_the_linear_block():
    g, lin = SPL.GAIN, SPL.LINEAR
    assert SPL.block_of("parameters/inputGain", "ac20") == g
    assert SPL.block_of(("parameters", "gateThreshold"), "ac20") == g
    assert SPL.block_of("ac20Amp/ac20Volume", "ac20") == g and SPL.block_of("compressor/compressorActive", "pr12") == g
    assert SPL.block_of("drive2/drive2Gain", "sw50r") == g
    assert SPL.block_of("ac20EQ/ac20EQBand3", "ac20") == lin and SPL.block_of("cabParameters/rightMicType", "ac20") == lin
    assert SPL.block_of("cabParameters/leftRoomMicLevel", "pr12") == lin
    for k in ("pr12Amp/pr12Volume", "pr12EQ/pr12EQBand1", "parameters/outputGain", "delay/delayMix",
              "reverb/reverbActive", "eqParameters/sectionActive"):
        assert SPL.block_of(k, "ac20") is None, k                 # another amp's modules, the time effects, the output


@pytest.mark.parametrize("amp", ["pr12", "sw50r", "ac20"])
def test_the_two_blocks_split_c1as_space_exactly(amp):
    from learn import full_controls as F

    start = F.c1a_start(_stub_cen(amp), amp)
    assert SPL.space_problems(amp, start) == []
    v1 = [d.name for d in SPL.VARIANTS[SPL.V1]["space"](amp, start)]
    v1p = [d.name for d in SPL.VARIANTS[SPL.V1P]["space"](amp, start)]
    assert f"{amp}EQ/{amp}EQBand1" in v1 and "cabParameters/rightCabActive" in v1 and "parameters/inputGain" not in v1
    assert "parameters/inputGain" in v1p and "parameters/gateActive" in v1p and not any("EQ/" in n for n in v1p)
    assert not any(n.endswith("MicType") for n in v1 + v1p)             # C1a leaves the mic types to step 2


# --- the search's space (B1's accept) -------------------------------------------------------------------------------------

class _Full:
    """C1a's own space as a restricted space: the copy path over the pinned search's dims."""
    name = "made-up: C1a's whole space"

    def __call__(self, amp, start):
        from learn import full_controls as F

        return F.c1a_space(amp, start)


def _stage(monkeypatch, budget=24, **kw):
    np = pytest.importorskip("numpy")
    from learn import full_controls as F
    from learn import local_objective as LO
    from learn import note_replay as NR
    from learn import scratch_search as SS

    monkeypatch.setattr(NR, "half_distance", lambda ref, y, di, lag, half: 1.0 + float(np.mean(np.abs(y))))
    amp, cen = "ac20", _stub_cen()
    x32 = np.ones(48000 * 12, np.float32)
    _Stub.made, _Stub.miss_from = 0, None
    form, start, _ = R.choose_start(cen, amp)
    ref = 1.0 + float(np.mean(np.abs(_Stub().render(x32, "0", LO.tdict(LO.sdict(F.c1a_start(cen, amp)))))))
    _Stub.made, _Stub.miss_from = 0, None
    rec = R.stage({"pkey": "made-up-part", "amp": amp, "select": "0"}, x32, R.j0_judge(x32, np.zeros(len(x32)), 0, "A"),
                  _Stub, LISTS, start, ref, SS.START_TOL, log=lambda *x: None, budget=budget, **kw)
    return rec, LO.sdict(start), amp


def test_with_no_space_the_record_is_the_pinned_searchs(monkeypatch):
    a, _, _ = _stage(monkeypatch)
    b, _, _ = _stage(monkeypatch, space=_Full())
    assert a["step1_search"] == "pinned" and "space" not in a                # no space: unchanged, no new key
    assert b["step1_search"] == "copy" and b["space"] == _Full.name           # a space: the copy path, and it says so
    for f in R.COMPARE_FIELDS:
        assert a.get(f) == b.get(f), f
    assert a["step1"]["curve"] == b["step1"]["curve"]


def test_v1_searches_the_linear_block_and_holds_the_gain_block(monkeypatch):
    v = SPL.VARIANTS[SPL.V1]
    rec, start, amp = _stage(monkeypatch, space=v["space"])
    assert rec["step1_search"] == "copy" and rec["space"] == v["space"].name and rec["step2"]["start_kind"] == "canonical"
    assert all(SPL.block_of(n, amp) == SPL.LINEAR for n in rec["step1"]["searched_keys"])
    assert rec["searched_dims"] and all(SPL.block_of((d["module"], d["key"]), amp) == SPL.LINEAR
                                        for d in rec["searched_dims"])     # step 2's rooms, mics and EQ too
    assert SPL.held_problems(rec["answer"]["settings"], start, amp, SPL.V1) == []
    assert SPL.held_problems(rec["answer"]["settings"], rec["start_settings"], amp, SPL.V1) == []
    moved = {k for k in rec["answer"]["settings"] if str(rec["answer"]["settings"][k]) != str(start.get(k))}
    assert moved and not any(SPL.block_of(k, amp) == SPL.GAIN for k in moved)


def test_v1p_is_step1_only_its_best_the_answer_and_holds_the_linear_block(monkeypatch):
    v = SPL.VARIANTS[SPL.V1P]
    assert v["step1_only"] and v["step1_answer"] and v["budgets"] == {"step1": 200}
    rec, start, amp = _stage(monkeypatch, space=v["space"], step1_only=True, step1_answer=True)
    assert rec["step1_search"] == "copy" and rec["step1_only"] is True
    assert rec["step2"]["start_kind"] == R.STEP1_ONLY_KIND and rec["step2"]["trace"] is None
    assert all(SPL.block_of(n, amp) == SPL.GAIN for n in rec["step1"]["searched_keys"])
    assert rec["renders"] == 1 + rec["step1"]["evaluations"] + 2            # priming, step 1, the fresh final
    assert SPL.held_problems(rec["answer"]["settings"], start, amp, SPL.V1P) == []
    moved = {k for k in rec["answer"]["settings"] if str(rec["answer"]["settings"][k]) != str(start.get(k))}
    assert moved and all(SPL.block_of(k, amp) == SPL.GAIN for k in moved)
    assert rec["fallback"] is None and rec["final_fresh"]["value"] > 0


def test_step1_only_without_an_answer_is_unchanged(monkeypatch):
    rec, _, _ = _stage(monkeypatch, step1_only=True)
    assert rec["step1_only"] is True and "answer" not in rec and rec["step1_search"] == "pinned"


def test_a_held_key_moved_is_named():
    start = {"parameters/inputGain": "0", "ac20EQ/ac20EQBand1": "0"}
    assert SPL.held_problems({**start, "parameters/inputGain": "3"}, start, "ac20", SPL.V1) == ["parameters/inputGain"]
    assert SPL.held_problems({**start, "ac20EQ/ac20EQBand1": "3"}, start, "ac20", SPL.V1) == []
    assert SPL.held_problems({**start, "ac20EQ/ac20EQBand1": "3"}, start, "ac20", SPL.V1P) == ["ac20EQ/ac20EQBand1"]
    with pytest.raises(SystemExit, match="not a brd-split variant"):
        SPL.held_problems(start, start, "ac20", "V2")


# --- the composites ---------------------------------------------------------------------------------------------------------

def test_a_composite_is_brd_model_with_one_block_of_brd_rebuild():
    model = {"parameters/inputGain": "0", "ac20Amp/ac20Volume": "0.5", "ac20EQ/ac20EQBand1": "0",
             "cabParameters/rightCabDistance": "0.2", "delay/delayMix": "0.3", "pr12EQ/pr12EQBand1": "0"}
    reb = {"parameters/inputGain": "-8", "ac20Amp/ac20Volume": "0.7", "ac20EQ/ac20EQBand1": "12",
           "cabParameters/rightCabDistance": "0.9", "delay/delayMix": "0.5", "pr12EQ/pr12EQBand1": "4"}
    lin = SPL.composite(model, reb, SPL.LINEAR, "ac20")
    gain = SPL.composite(model, reb, SPL.GAIN, "ac20")
    assert lin == {**model, "ac20EQ/ac20EQBand1": "12", "cabParameters/rightCabDistance": "0.9"}
    assert gain == {**model, "parameters/inputGain": "-8", "ac20Amp/ac20Volume": "0.7"}
    assert SPL.composite_problems(lin, model, reb, SPL.LINEAR, "ac20") == []
    assert SPL.composite_problems(gain, model, reb, SPL.GAIN, "ac20") == []
    assert SPL.composite_problems({**lin, "delay/delayMix": "0.5"}, model, reb, SPL.LINEAR, "ac20")
    assert SPL.composite_problems(model, model, reb, SPL.GAIN, "ac20")           # the block not transplanted
    with pytest.raises(SystemExit):
        SPL.composite(model, reb, "eq", "ac20")


# --- the screen's rule (amendment 4) ------------------------------------------------------------------------------------------

def test_the_screen_tables_guard_passes_and_fails_on_a_removed_cell():
    assert SPL.screen_table_problems() == []
    assert any("hits no cell" in p for p in SPL.screen_table_problems(SPL.SCREEN_TABLE[:-1]))
    assert SPL.screen_table_problems(SPL.SCREEN_TABLE[1:] + SPL.SCREEN_TABLE[:1])   # out of the rule's order


def _row(mean, lo, hi):
    return {"mean": mean, "lo90": lo, "hi90": hi}


WORSE, BETTER, FLAT = _row(0.2, 0.05, 0.35), _row(-0.2, -0.35, -0.05), _row(0.02, -0.1, 0.14)


@pytest.mark.parametrize("lin, gain, code, var", [
    (WORSE, FLAT, "BRDPS-linear-worse", SPL.V1P), (WORSE, BETTER, "BRDPS-linear-worse", SPL.V1P),
    (FLAT, WORSE, "BRDPS-gain-worse", SPL.V1), (BETTER, WORSE, "BRDPS-gain-worse", SPL.V1),
    (WORSE, WORSE, "BRDPS-both-worse", SPL.DECIDE), (FLAT, BETTER, "BRDPS-gain-better", SPL.V1P),
    (BETTER, BETTER, "BRDPS-default", SPL.V1), (FLAT, FLAT, "BRDPS-default", SPL.V1),
    (BETTER, FLAT, "BRDPS-default", SPL.V1)])
def test_the_screen_rule_in_order(lin, gain, code, var):
    c = SPL.screen_cell(lin, gain)
    assert c["code"] == code and c["variant"] == var


def test_decided_takes_the_hold_rules_form():
    assert SPL.decided(WORSE) == SPL.WORSE and SPL.decided(BETTER) == SPL.BETTER and SPL.decided(FLAT) == SPL.NEITHER
    assert SPL.decided(_row(0.08, 0.01, 0.15)) == SPL.NEITHER                       # above zero, under +0.10
    assert SPL.decided(_row(-0.12, -0.2, 0.01)) == SPL.NEITHER                      # the interval crosses zero
    assert SPL.decided(None) == SPL.NEITHER


def test_screen_outcome_on_made_up_scores_and_the_variant_it_names():
    pytest.importorskip("numpy")
    tags = [f"made-up-{i}" for i in range(6)]
    model = {t: {"A": 1.0, "B": 1.0} for t in tags}
    lin = {t: {"A": 1.0, "B": 1.25 + 0.02 * i} for i, t in enumerate(tags)}      # decided worse
    gain = {t: {"A": 1.0, "B": 0.98 + 0.01 * (i % 3)} for i, t in enumerate(tags)}
    reb = {t: {"A": 0.9, "B": 1.1} for t in tags}
    tl = {t: {"eq_at_limit": i % 2, "compressor_on": i == 0, "input_gain_move_db": 0.0, "input_8db": False,
              "any": bool(i % 2 or i == 0)} for i, t in enumerate(tags)}
    out = SPL.screen_outcome(model, {SPL.LINEAR: lin, SPL.GAIN: gain}, reb, tags, ["made-up-fb"], tl)
    assert out["code"] == "BRDPS-linear-worse" and out["variant"] == SPL.V1P and out["songs"] == 6
    assert out["rows"][SPL.LINEAR]["reading"] == SPL.WORSE and out["fallbacks_excluded"] == ["made-up-fb"]
    assert out["beside"]["joint_brd_rebuild"]["mean"] == pytest.approx(0.0953, abs=1e-3)
    assert out["beside"]["move_tally"]["crunch"]["eq_at_limit"] == 3
    assert SPL.variant_of_screen({"code": out["code"], "variant": out["variant"]}) == SPL.V1P
    with pytest.raises(SystemExit, match="misses"):
        SPL.screen_outcome(model, {SPL.LINEAR: lin, SPL.GAIN: {}}, reb, tags, [])


def test_rule_3_waits_for_the_decision_agents_pick():
    with pytest.raises(SystemExit, match="decision agent"):
        SPL.variant_of_screen({"code": "BRDPS-both-worse", "variant": SPL.DECIDE})
    assert SPL.variant_of_screen({"code": "BRDPS-both-worse", "decided_variant": SPL.V1}) == SPL.V1
    with pytest.raises(SystemExit, match="dropping"):
        SPL.variant_of_screen({"code": "BRDPS-both-worse", "decided_variant": "drop"})
    with pytest.raises(SystemExit, match="seal the screen"):
        SPL.variant_of_screen({})
    with pytest.raises(SystemExit, match="names"):
        SPL.variant_of_screen({"code": "BRDPS-default", "variant": SPL.V1P})


def test_the_core_matches_u0s_declaration():
    d = B.next_tracks_declarations()[B.KEY_SPLIT]
    assert d["screen"]["rule"] == SPL.SCREEN_RULE
    assert d["names"]["entry"] == SPL.SPLIT and d["names"]["rebuilds_di"] == SPL.RECIPE
    assert list(SPL.REJECTED) == list(d["variants"]["rejected"])
    assert not any(c["code"].endswith("-split") for c in SPL.SCREEN_TABLE)
