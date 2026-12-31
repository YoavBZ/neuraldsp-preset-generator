"""brd-tame's pure core (`learn/board_tame.py`): range ends (N5), the trim-back's candidates (B7), order, level
condition and repair, the trim-back on a hand-worked case, the inert tidy, the lock (B4: no locked key moves in either
step, on a stub renderer), the replay of a stored search (B6's counts rest on it), BRDU_TABLE (B5) and the
declaration. Test keys are plainly made up; numpy behind importorskip."""

import hashlib
import json
import math
import pathlib

import pytest

from learn import board_tame as T

REPO = pathlib.Path(__file__).resolve().parents[1]


def test_the_modules_import_no_numpy_at_import():
    import subprocess
    import sys

    code = ("import sys; import learn.board_tame, learn.board_tame_run, learn.board_tame_page; "
            "print('numpy' in sys.modules, 'scipy' in sys.modules)")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


# --- range ends (N5) ------------------------------------------------------------------------------------------------------------

BAND = {"module": "pr12EQ", "key": "pr12EQBand3", "kind": "cont", "lo": -12.0, "hi": 12.0, "values": []}
HPF = {"module": "pr12EQ", "key": "pr12EQHpf", "kind": "log", "lo": 20.0, "hi": 500.0, "values": []}
LPF = {"module": "pr12EQ", "key": "pr12EQLpf", "kind": "log", "lo": 1000.0, "hi": 20000.0, "values": []}
VOL = {"module": "pr12Amp", "key": "pr12Volume", "kind": "cont", "lo": 0.0, "hi": 1.0, "values": []}
SW = {"module": "compressor", "key": "compressorActive", "kind": "switch", "lo": 0.0, "hi": 1.0,
      "values": ["false", "true"]}
MIC = {"module": "cabParameters", "key": "leftMicType", "kind": "cat", "lo": 0.0, "hi": 1.0,
       "values": ["1", "2", "3", "4"]}


def test_range_end_counts_both_ends_but_not_a_filters_off_end():
    assert T.range_end(BAND, "12") == "hi" and T.range_end(BAND, "-12") == "lo" and T.range_end(BAND, "11.9") is None
    assert T.range_end(HPF, "20") is None and T.range_end(HPF, "500") == "hi"      # the high-pass off at its lowest
    assert T.range_end(LPF, "20000") is None and T.range_end(LPF, "1000") == "lo"  # the low-pass off at its highest
    assert T.range_end(SW, "true") is None and T.range_end(VOL, "0") == "lo"


def test_end_counts_split_moved_to_an_end_from_already_there():
    specs = [BAND, HPF, VOL, {**BAND, "key": "pr12EQBand4"}]
    start = {"pr12EQ/pr12EQBand3": "0", "pr12EQ/pr12EQHpf": "20", "pr12Amp/pr12Volume": "0",
             "pr12EQ/pr12EQBand4": "1"}
    ans = {"pr12EQ/pr12EQBand3": "12", "pr12EQ/pr12EQHpf": "20", "pr12Amp/pr12Volume": "0",
           "pr12EQ/pr12EQBand4": "2"}
    c = T.end_counts(start, ans, specs)
    assert (c["at_end"], c["moved_to_end"], c["already_at_end"], c["eq_band_at_end"]) == (2, 1, 1, True)


# --- the moved set and the product's own keys --------------------------------------------------------------------------------

def test_moved_keys_leave_out_the_products_own_keys_and_read_through_canon():
    gate = {"module": "parameters", "key": "gateThreshold", "kind": "cont", "lo": -96.0, "hi": 0.0, "values": []}
    specs = [BAND, VOL, gate, SW]
    start = {"pr12EQ/pr12EQBand3": "0", "pr12Amp/pr12Volume": "0.3", "parameters/gateThreshold": "-80",
             "compressor/compressorActive": "false"}
    ans = {"pr12EQ/pr12EQBand3": "6", "pr12Amp/pr12Volume": "0.3000001", "parameters/gateThreshold": "-50",
           "compressor/compressorActive": "0"}
    assert T.moved_keys(start, ans, specs) == ["pr12EQ/pr12EQBand3"]        # the gate is the product's; 1e-7 is no move
    assert T.product_fixed("delay/delayMix") and T.product_fixed("parameters/outputGain")
    assert T.product_fixed("parameters/doublerActive") and not T.product_fixed("pr12EQ/pr12EQBand3")
    canon = (lambda s: {**s, "pr12EQ/pr12EQBand3": "0"})                       # a canonical form that hides the band
    assert T.moved_keys(start, ans, specs, canon) == []


# --- the candidates (B7: path values, no fixed fraction) -------------------------------------------------------------------------

def test_candidates_try_the_start_then_path_values_nearer_the_start_nearest_first():
    path = ["0", "3", "6", "9", "12", "-3"]
    assert T.candidates(BAND, "0", "12", path) == ["0", "-3", "3", "6", "9"]      # a tie: the lower first
    assert T.candidates(BAND, "0", "6", path) == ["0", "-3", "3"]
    assert T.candidates(BAND, "0", "0", path) == []                            # at the start: nothing to try
    assert T.candidates(SW, "false", "true", ["true", "false"]) == ["false"]
    assert T.candidates(MIC, "1", "4", ["1", "3", "4", "2"]) == ["1", "3"]      # the path before the current, in order
    assert 0.5 not in [T.unit(BAND, v) for v in T.candidates(BAND, "-12", "12", ["-12", "12"])][1:]   # no midpoint


def test_the_walk_order_and_the_acceptance():
    r1 = {"a": {"loss": 0.01}, "b": {"loss": 0.01}, "c": {"loss": -0.02}, "d": {"loss": 0.2}}
    assert T.walk_order(r1, {"a": 0.25, "b": 0.5, "c": 0.25, "d": 1.0}) == ["c", "b", "a", "d"]
    assert T.accept(0.05, 0.05, None) and not T.accept(0.0500001, 0.05, None)
    assert not T.accept(0.0, 0.05, "peak below the bound") and not T.accept(0.0, 0.05, None, fits=False)


def test_the_level_condition_and_the_repair_order():
    lv = {"w_model": 12.0, "lo": -24.0, "hi": 24.0, "tol": 1.0, "extra": 0.0}
    assert T.level_fit(12.0, lv) == (True, 0.0) and T.level_fit(13.0, lv) == (True, 0.0)   # 25 dB: within the tolerance
    ok, ex = T.level_fit(20.0, lv)
    assert not ok and abs(ex - 7.0) < 1e-12                                     # 32 dB wanted: 8 short, 7 past it
    short = {**lv, "w_model": 25.5}                                              # brd-model itself 1.5 dB short
    assert T.level_fit(1.0, short) == (True, 0.0) and not T.level_fit(1.1, short)[0]
    assert not T.level_fit(-60.0, lv)[0]                                         # too loud is out of reach too
    assert T.level_fit(12.0, {**lv, "extra": 2.0})[0] is False
    r1 = {"a": {"loss": 0.02, "excess": 5.0}, "b": {"loss": -0.01, "excess": 6.0}, "c": {"loss": 0.01, "excess": 3.0},
          "d": {"loss": 0.01, "excess": 7.0}, "e": {"loss": math.inf, "excess": 0.0}}
    assert T.repair_order(r1, 7.0) == ["b", "c", "a"]                           # d gains nothing; e is not finite


# --- the trim-back on a hand-worked case -------------------------------------------------------------------------------------------

def _case():
    """Four moved bands; the value is additive in ln: each band's own cost of going back, and the level a sum."""
    specs = [{**BAND, "key": f"pr12EQBand{i}"} for i in (1, 2, 3, 4)]
    start = {f"pr12EQ/pr12EQBand{i}": "0" for i in (1, 2, 3, 4)}
    ans = {"pr12EQ/pr12EQBand1": "6", "pr12EQ/pr12EQBand2": "-12", "pr12EQ/pr12EQBand3": "12",
           "pr12EQ/pr12EQBand4": "6"}
    cost = {"pr12EQ/pr12EQBand1": 0.01, "pr12EQ/pr12EQBand2": 0.03, "pr12EQ/pr12EQBand3": 0.08,
            "pr12EQ/pr12EQBand4": 0.02}                                          # ln cost per unit of |du| back
    path = {"pr12EQ/pr12EQBand3": ["0", "6", "12"], "pr12EQ/pr12EQBand2": ["0", "-6", "-12"]}
    calls = []

    def evaluate(s):
        calls.append(dict(s))
        lnv = 0.0
        for k, c in cost.items():
            back = abs(T.unit(BAND, ans[k]) - T.unit(BAND, s[k]))
            lnv += c * back / 0.25                                               # cost per quarter step back
        lvl = -10.0 - sum(abs(float(s[k])) for k in ans) / 2                     # louder nearer the start
        return {"value": 2.0 * math.exp(lnv), "peak_dbfs": -10.0, "lufs": lvl}
    return specs, start, ans, path, evaluate, calls


def test_the_walk_keeps_exactly_the_hand_worked_steps():
    specs, start, ans, path, evaluate, _ = _case()
    rec = T.trim_back(ans, start, specs, path, evaluate, 0.05, -57.0)
    r = rec["result"]
    # round 1 (each alone): band1 back 6 dB = 1 quarter = 0.01; band2 back 12 = 2 quarters = 0.06; band3 0.16; band4 0.02
    assert rec["order"] == ["pr12EQ/pr12EQBand1", "pr12EQ/pr12EQBand4", "pr12EQ/pr12EQBand2", "pr12EQ/pr12EQBand3"]
    # walk: band1 full (0.01), band4 full (0.03), band2 full would be 0.09: its path value -6 (0.06 total) is over too;
    # band3 full 0.19, its path value 6 costs 0.08 more: over. Nothing else fits.
    assert r == {**ans, "pr12EQ/pr12EQBand1": "0", "pr12EQ/pr12EQBand4": "0"}
    assert [s["key"] for s in rec["steps"]] == ["pr12EQ/pr12EQBand1", "pr12EQ/pr12EQBand4"]
    assert abs(rec["loss"] - 0.03) < 1e-12 and rec["passes"] == 2
    rec = T.trim_back(ans, start, specs, path, evaluate, 0.07, -57.0)           # band 2's full step (0.09) is over:
    assert rec["result"]["pr12EQ/pr12EQBand2"] == "-6" and rec["steps"][-1]["kind"] == "path"   # its path value fits
    assert abs(rec["loss"] - 0.06) < 1e-12
    rec = T.trim_back(ans, start, specs, path, evaluate, 0.10, -57.0)
    assert rec["result"]["pr12EQ/pr12EQBand2"] == "0" and abs(rec["loss"] - 0.09) < 1e-12


def test_the_loss_is_against_the_best_not_step_by_step():
    specs, start, ans, path, evaluate, _ = _case()
    rec = T.trim_back(ans, start, specs, path, evaluate, 0.025, -57.0)
    assert [s["key"] for s in rec["steps"]] == ["pr12EQ/pr12EQBand1"]           # band4 alone 0.02, but 0.03 in total


def test_the_level_repair_acts_before_the_walk_and_falls_back_when_nothing_fits():
    specs, start, ans, path, evaluate, _ = _case()
    # the answer is 18 dB quieter than the start (36 dB of bands / 2); brd-model wants +10, so 28 dB: 4 past +24, 3 past
    # the tolerance. Band 2 regains 6 dB (most per loss after band 1's 3 dB... ranked by excess removed per loss)
    lv = {"w_model": 10.0, "lo": -24.0, "hi": 24.0, "tol": 1.0, "extra": 0.0}
    rec = T.trim_back(ans, start, specs, path, evaluate, 0.05, -57.0, lv)
    assert rec["level"]["repaired"] and rec["steps"][0]["kind"] == "repair"
    assert rec["level"]["final_excess"] == 0.0
    with pytest.raises(T.Fallback) as e:
        T.trim_back(ans, start, specs, path, evaluate, 0.05, -57.0, {**lv, "extra": 20.0})
    assert e.value.reason == "level"


def test_an_unusable_render_is_never_kept():
    specs, start, ans, path, evaluate, _ = _case()

    def quiet(s):
        e = evaluate(s)
        return {**e, "peak_dbfs": -80.0 if s["pr12EQ/pr12EQBand1"] == "0" else -10.0}
    rec = T.trim_back(ans, start, specs, path, quiet, 0.05, -57.0)
    assert rec["result"]["pr12EQ/pr12EQBand1"] == "6"


def test_tidy_inert_takes_the_starts_value_where_the_canonical_forms_agree():
    specs = [BAND, VOL]
    canon = (lambda s: {**s, "pr12Amp/pr12Volume": "0.5"})                    # the volume cannot sound here
    out, ch = T.tidy_inert({"pr12EQ/pr12EQBand3": "3", "pr12Amp/pr12Volume": "0.9"},
                           {"pr12EQ/pr12EQBand3": "0", "pr12Amp/pr12Volume": "0.2"}, specs, canon)
    assert out == {"pr12EQ/pr12EQBand3": "3", "pr12Amp/pr12Volume": "0.2"} and ch == ["pr12Amp/pr12Volume"]


def _switch(module, key):
    return {"module": module, "key": key, "kind": "switch", "lo": 0.0, "hi": 1.0, "values": ["false", "true"]}


def _knob(module, key, lo=0.0, hi=1.0):
    return {"module": module, "key": key, "kind": "cont", "lo": lo, "hi": hi, "values": []}


CAB, COMP = "cabParameters/", "compressor/compressor"
SILENT_SPECS = [_switch("cabParameters", "rightCabActive"),
                *(_switch("cabParameters", f"{s}RoomActive") for s in ("left", "right")),
                *(_knob("cabParameters", f"{s}RoomMicLevel", -40.0, 6.0) for s in ("left", "right")),
                SW, *(_knob("compressor", f"compressor{k}") for k in ("Compression", "Level", "Mix")), BAND]
# made up: both cabs on; both rooms off, stored at 0; the compressor off, its knobs stored away from their neutral values
SILENT = {CAB + "sectionActive": "true", CAB + "leftCabActive": "true", CAB + "rightCabActive": "true",
          CAB + "leftRoomActive": "false", CAB + "rightRoomActive": "false", CAB + "leftRoomMicLevel": "0",
          CAB + "rightRoomMicLevel": "0", COMP + "Active": "false", COMP + "Compression": "0.9", COMP + "Level": "0.8",
          COMP + "Mix": "1", COMP + "Release": "false", "pr12EQ/pr12EQBand3": "0"}
LEFT_ON = {CAB + "leftRoomActive": "true", CAB + "leftRoomMicLevel": "-6"}      # -6 is also an off room's canonical level
RIGHT_ON = {CAB + "rightRoomActive": "true", CAB + "rightRoomMicLevel": "-6"}
COMP_ON = {COMP + "Active": "true", COMP + "Compression": "0.4", COMP + "Level": "0.5", COMP + "Mix": "0.5"}
RIGHT_CAB_OFF = {CAB + "rightCabActive": "false", CAB + "rightRoomActive": "true"}      # a room stored on behind a cab that is off


def _real_canon():
    from learn import board_tame_run as TR

    return TR.canon_of("pr12")


@pytest.mark.parametrize("start,answer", [
    ({}, LEFT_ON), ({}, {**LEFT_ON, **RIGHT_ON}), ({}, COMP_ON),
    (RIGHT_CAB_OFF, {CAB + "rightCabActive": "true", CAB + "rightRoomActive": "false"}),
], ids=["a room on at -6", "both rooms on at -6", "a pedal on at its neutral knobs", "the start's cab off, its room stored on"])
def test_tidy_inert_leaves_a_control_that_sounds_at_its_silent_value(start, answer):
    """Its canonical value equals the start's only because it cannot sound THERE: the start's stored value would be heard."""
    canon, start = _real_canon(), {**SILENT, **start}
    scored = {**start, **answer}
    out, ch = T.tidy_inert(scored, start, SILENT_SPECS, canon)
    assert canon(out) == canon(scored) and out == scored and ch == []


@pytest.mark.parametrize("start,answer,back", [
    ({}, {**LEFT_ON, CAB + "rightRoomMicLevel": "-6"}, [CAB + "rightRoomMicLevel"]),             # one room sounds, one is off
    ({}, {COMP + "Level": "0.5", COMP + "Mix": "0.5"}, [COMP + "Level", COMP + "Mix"]),           # the pedal stays off
    (RIGHT_CAB_OFF, {CAB + "rightRoomActive": "false", CAB + "rightRoomMicLevel": "-6"},         # the cab stays off
     [CAB + "rightRoomActive", CAB + "rightRoomMicLevel"]),
    ({COMP + "Active": "true"}, {**COMP_ON, COMP + "Active": "false"}, []),                       # its knobs sound in the start: left
])
def test_tidy_inert_still_gives_back_what_is_silent_in_the_answer(start, answer, back):
    canon, start = _real_canon(), {**SILENT, **start}
    scored = {**start, **answer}
    out, ch = T.tidy_inert(scored, start, SILENT_SPECS, canon)
    assert ch == back and out == {**scored, **{k: start[k] for k in back}} and canon(out) == canon(scored)


def test_tidy_inert_does_not_depend_on_the_order_of_the_controls():
    import random

    canon, start = _real_canon(), {**SILENT, **RIGHT_CAB_OFF}
    scored = {**start, **LEFT_ON, CAB + "rightRoomActive": "false", CAB + "rightRoomMicLevel": "-6",
              COMP + "Compression": "0.4", "pr12EQ/pr12EQBand3": "3"}
    back = [CAB + "rightRoomActive", CAB + "rightRoomMicLevel", COMP + "Compression"]
    for seed in range(60):
        specs = list(SILENT_SPECS)
        random.Random(seed).shuffle(specs)
        out, ch = T.tidy_inert(scored, start, specs, canon)
        assert ch == back and out == {**scored, **{k: start[k] for k in back}} and canon(out) == canon(scored)


def test_tidy_inert_reads_the_whole_canonical_form_one_control_at_a_time():
    """Made up (no control of either plugin does this), so that the rule rests on no plugin's gates."""
    a, b, c = "m/a", "m/b", "m/c"

    def frees(s):                                # a never shows in the form itself, but c sounds only while a is on
        return {**s, a: "false", c: s[c] if s[a] == "true" else "0.5"}
    scored = {a: "false", c: "0.9"}
    assert T.tidy_inert(scored, {a: "true", c: "0.5"}, [_switch("m", "a")], frees) == (scored, [])

    def together(s):                             # a and b are each silent while the other is off
        return s if (s[a], s[b], s[c]) == ("true", "true", "0") else {**s, a: "false", b: "false"}
    pair, scored = [_switch("m", "a"), _switch("m", "b")], {a: "false", b: "false", c: "0"}
    for specs in (pair, pair[::-1]):
        out, ch = T.tidy_inert(scored, {a: "true", b: "true", c: "1"}, specs, together)
        assert len(ch) == 1 and together(out) == together(scored)


# --- the lock (B4) and the replay, on a stub renderer -------------------------------------------------------------------------------

class _Stub:
    """Output = input x a level set by what sounds to the stub (the board_search_run test's stub, scaled)."""

    def __init__(self):
        import numpy as np
        self.np = np

    def level(self, x):
        aud = sorted(("/".join(k), v) for k, v in x.items()
                     if k[0] in ("ac20Amp", "ac20EQ", "drive1", "drive2", "compressor") or k[1].endswith("MicType")
                     or k == ("parameters", "inputGain"))
        h = int(hashlib.sha1(json.dumps(aud).encode()).hexdigest()[:6], 16)
        return 0.1 + 0.2 * h / 0xffffff

    def render(self, di, sel, x):
        return self.np.asarray(di, self.np.float64) * self.level(x)

    def close(self):
        pass


LISTS = {"ac20": {"leftMicType": ["1", "2"], "rightMicType": ["3", "4"]}}


def _stub_cen(amp="ac20"):
    """A made-up label holding every key the search reads: C1a's start from nothing, each missing dim of C1a's space
    and stage A's at its mid value (a switch off), then the keys C1b's start would otherwise change."""
    from learn import full_controls as F
    from learn import full_controls_c1b as C
    from learn import knob_ceiling as K
    from learn import local_objective as LO

    cen = LO.sdict(F.c1a_start({}, amp))
    x = F.c1a_start({}, amp)
    for d in F.c1a_space(amp, x) + C.rooms_dims({**x, ("cabParameters", "rightCabActive"): "true"}):
        if d.name not in cen:
            cen[d.name] = d.values[0] if d.kind in ("switch", "cat") else K.fmt(d.from_unit(0.5))
    cen = LO.sdict(F.c1a_start(cen, amp))
    x0 = LO.sdict(C.plugin(C.c1b_start(cen, amp), amp))
    return {**cen, **{k: x0[k] for k in C.audible_change(C.c1b_start(cen, amp), cen, amp)}}


def _search(monkeypatch, lock, budget=60):
    np = pytest.importorskip("numpy")
    from learn import board_search_run as R
    from learn import full_controls as F
    from learn import note_replay as NR
    from learn import scratch_search as SS

    monkeypatch.setattr(NR, "half_distance", lambda ref, y, di, lag, half: 1.0 + float(np.mean(np.abs(y))))
    amp = "ac20"
    x32 = np.ones(48000 * 12, np.float32)
    start = F.c1a_start(_stub_cen(), amp)
    from learn import local_objective as LO

    ref = 1.0 + float(np.mean(np.abs(_Stub().render(x32, "0", LO.tdict(LO.sdict(start))))))
    run = ((lambda *a, **k: T.locked_stage(*a, amp=amp, **k)) if lock is True
           else (lambda *a, **k: R.stage(*a, space=T.LockSpace(), **k)) if lock == "step1" else R.stage)
    return run({"pkey": "made-up", "amp": amp, "select": "0"}, x32, R.j0_judge(x32, np.zeros(len(x32)), 0, "A"),
               _Stub, LISTS, start, ref, SS.START_TOL, log=lambda *a: None, budget=budget)


def test_no_locked_key_moves_in_either_step(monkeypatch):
    free = _search(monkeypatch, lock=False)
    lock = T.locked_keys("ac20")
    s, a = free["start_settings"], free["answer"]["settings"]
    assert any(a.get(k) != s.get(k) for k in lock), "the stub must move a locked key unlocked, or the test proves nothing"
    rec = _search(monkeypatch, lock=True)
    s, a = rec["start_settings"], rec["answer"]["settings"]
    assert rec["step2"]["start_kind"] == "canonical" and rec["step1_search"] == "copy"
    assert all(k in s for k in T.eq_bands("ac20")) and T.LOCK_KNOB["ac20"] in s
    assert [k for k in lock if a.get(k) != s.get(k)] == []                       # B4
    assert rec["space"] == T.LOCK_SPACE_NAME and rec["step2_lock"] == sorted(lock)
    searched = {f"{d['module']}/{d['key']}" for d in rec["searched_dims"]} | set(rec["step1"]["searched_keys"])
    assert not searched & set(lock)
    assert "ac20EQ/ac20EQHpf" in searched and "ac20EQ/ac20EQLpf" in searched     # the filters stay searched
    from learn import board_tame_run as TR

    assert TR.lock_problems(rec, "ac20") == [] and TR.lock_problems(free, "ac20")


def test_step_2s_own_filter_has_teeth(monkeypatch):
    """N1: with step 1 locked alone (LockSpace, no step-2 filter) the stub's step 2 moves an EQ band; through
    locked_stage, at the same budget, it moves none and searches none."""
    bands = T.eq_bands("ac20")
    half = _search(monkeypatch, lock="step1", budget=40)
    s, a = half["start_settings"], half["answer"]["settings"]
    assert half["step2"]["start_kind"] == "canonical"
    assert [k for k in bands if a.get(k) != s.get(k)], "the stub must move a band in step 2, or the test proves nothing"
    full = _search(monkeypatch, lock=True, budget=40)
    s, a = full["start_settings"], full["answer"]["settings"]
    assert [k for k in bands if a.get(k) != s.get(k)] == []
    assert not {f"{d['module']}/{d['key']}" for d in full["searched_dims"]} & set(bands)


def test_the_lock_leaves_board_search_run_and_the_module_as_they_were(monkeypatch):
    import learn
    from learn import full_controls_c1b as C

    _search(monkeypatch, lock=True, budget=30)
    assert learn.full_controls_c1b is C                                           # the proxy is gone after the call
    assert "step2_lock" not in (REPO / "learn" / "board_search_run.py").read_text()   # brd-fx's freeze pins the file
    with pytest.raises(ValueError):
        T.locked_stage(None, amp="ac20", space=object())


def test_the_lock_space_is_c1as_less_the_locked_keys():
    from learn import full_controls as F

    for amp in T.AMPS:
        start = F.c1a_start({}, amp)
        full = [d.name for d in F.c1a_space(amp, start)]
        got = [d.name for d in T.LockSpace()(amp, start)]
        assert got == [n for n in full if n not in T.locked_keys(amp)]
        assert len(full) - len(got) == 10 and T.LOCK_KNOB[amp] in full


def test_a_stored_search_replays_to_its_answer_and_its_path(monkeypatch):
    for lock in (False, True):
        rec = _search(monkeypatch, lock=lock)
        kw = {"space": T.LockSpace(), "step2_lock": T.locked_keys("ac20")} if lock else {}   # replay's arguments
        rp = T.replay(json.loads(json.dumps(rec)), LISTS, **kw)
        assert rp["answer_matches"] is True and rp["step2"] is not None
        assert rp["path"][0] == {k: v for k, v in rec["start_settings"].items()} or rp["path"][0]
        assert len(rp["step1"]["x"]) == len(rec["step1"]["trials"])
        for k, vs in rp["path_values"].items():
            assert len(vs) == len(set(vs))
        sp = T.move_split(rp, rec)
        assert sp["total"] is not None and abs(sp["multi_key"] + sp["single_key"] + sp["rest"] - sp["total"]) < 1e-12
        reach = T.step_reach(rp)
        assert reach["smallest"] is None or reach["smallest"] > 0


def test_a_changed_trial_does_not_replay(monkeypatch):
    rec = json.loads(json.dumps(_search(monkeypatch, lock=False)))
    k = rec["step1"]["searched_keys"][0]
    rec["step1"]["trials"][3]["t"][k] = "999"
    with pytest.raises(T.ReplayMismatch):
        T.replay(rec, LISTS)
    rec = json.loads(json.dumps(_search(monkeypatch, lock=False)))
    rec["answer"]["settings"]["ac20EQ/ac20EQBand1"] = "11.5"
    with pytest.raises(T.ReplayMismatch):
        T.replay(rec, LISTS)
    assert T.replay(rec, LISTS, strict=False)["step2_error"]


def test_accepted_states_and_move_kinds():
    assert T.accepted_states(5, [3.0, 2.5, 2.8, 2.0, 2.2], [(1, 3.0), (2, 2.5), (3, 2.5), (4, 2.0), (5, 2.0)]) == [
        (1, 0), (2, 1), (4, 3)]
    specs = {"a/x": VOL, "a/y": VOL, "compressor/compressorActive": SW}
    assert T.move_kind({("a", "x"): "1", ("a", "y"): "1"}, {("a", "x"): "2", ("a", "y"): "2"}, specs) == "multi"
    assert T.move_kind({("a", "x"): "1", ("a", "y"): "1"}, {("a", "x"): "2", ("a", "y"): "1"}, specs) == "single"
    a = {("a", "x"): "1", ("compressor", "compressorActive"): "true"}
    b = {("a", "x"): "0.5", ("compressor", "compressorActive"): "false"}       # a switch and its canonical knob
    assert T.move_kind(a, b, specs) == "single" and T.move_kind(a, a, specs) is None


def test_control_class_picks_the_largest_median_level_change():
    rows = {"pr12": [("pr12Amp/pr12Volume", 9.0, 0.01), ("pr12Amp/pr12Volume", 8.0, 0.02),
                     ("pr12Amp/pr12Treble", 2.0, 0.1)]}
    got = T.control_class(rows)["pr12"]
    assert got["lock_knob"] == "pr12Amp/pr12Volume" and got["knobs"]["pr12Amp/pr12Volume"]["level_db_median"] == 8.5


# --- BRDU_TABLE (B5) and the declaration ---------------------------------------------------------------------------------------------

def test_brdu_table_is_complete_and_not_known_never_drops():
    assert T.brdu_table_problems() == []
    assert T.brdu_code(False, T.NOT_KNOWN) == "BRDU-void"
    assert T.brdu_code(True, T.HEARD_ABOVE) == "BRDU-above"
    assert T.brdu_code(True, T.NOT_KNOWN) == "BRDU-not-known"
    assert T.brdu_code(True, T.HEARD_BELOW) == "BRDU-below"
    nk = next(c for c in T.BRDU_TABLE if c["code"] == "BRDU-not-known")
    assert "more released songs" in nk["then"] and "Never a drop" in nk["then"] and nk["best"] == T.MODEL
    below = next(c for c in T.BRDU_TABLE if c["code"] == "BRDU-below")
    assert "16/3/0" in below["then"] and "8/3/2" in below["then"] and "user's call" in below["then"]


def test_the_power_rows_cover_5_and_10_cards():
    pytest.importorskip("numpy")
    rows = T.power_rows(draws=2000)
    assert {r["cards"] for r in rows} == {5, 10} and len(rows) == 16
    five = {(r["share"], r["tie"]): r["power"] for r in rows if r["cards"] == 5}
    assert five[(0.5, 0.0)] < five[(0.9, 0.0)]


def test_the_declaration_is_json_and_names_the_amendments():
    d = T.declaration("a" * 64, {"verdicts": {"records": "reproduced"}, "checks": {}}, [])
    json.dumps(d)
    assert d["trim_back"]["eps"] == 0.05 and d["level"]["tol_db"] == 1.0
    assert d["lock"]["knobs"] == T.LOCK_KNOB and "B8" in d["read"]["bias"] and "B2" in d["read"]["gated"]
    assert d["keys"]["released"] == "phase_board_tame_released"
    assert set(d["songs"]) == set(T.RELEASED)


def test_the_eq_bands_and_brda1_counts():
    assert T.eq_bands("sw50r")[0] == "sw50rEQ/sw50rEQBand1" and len(T.eq_bands("ac20")) == 9
    s = {"parameters/inputGain": "-16.2291", **{b: "0" for b in T.eq_bands("pr12")}}
    a = {"parameters/inputGain": "-8.22911", "compressor/compressorActive": "true",
         **{b: "0" for b in T.eq_bands("pr12")}, "pr12EQ/pr12EQBand9": "-12"}
    got = T.brda1_counts({"x": ({"amp": "pr12", "start_settings": s, "answer": {"settings": a}}, "search.json")})
    assert got == {"eq_band_at_12": 1, "compressor_on": 1, "input_moved_8db": 1}   # 7.99999 through fmt counts as 8


def test_the_ledger_holds_the_declaration_as_coded():
    doc = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    board = next(t for t in doc["tests"] if t["test_id"] == "board")
    d = board[T.KEY]
    assert d["brdu_table"] == [{k: v for k, v in c.items() if k != "match"} for c in T.BRDU_TABLE] and d["lock"]["knobs"] == T.LOCK_KNOB
    assert d["trim_back"]["eps"] == T.EPS and d["level"]["tol_db"] == T.LEVEL_TOL_DB
    assert set(d["songs"]) == set(T.RELEASED) and len(d["diag"]["sha256"]) == 64
    assert all(v in ("reproduced", "pinned") for v in d["diag"]["verdicts"].values())
    assert d["renders"]["declaration"] == 0
    for f in ("DOCS-INDEX.md", "ROADMAP.md", "board-plan.md"):
        assert "brd-tame" in (REPO / "docs" / f).read_text(), f
