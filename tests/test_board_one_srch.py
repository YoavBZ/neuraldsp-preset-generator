"""brd-one's two search checks' runner (`learn/board_one_srch.py`, SRCH_RUNNER): the drive stage on made-up
objectives (the flips, the quarter then the eighth, the peak guard, the incumbent on a tie), the cut's state at
evaluation 100 on a made-up replay, the reads DRV and SCUT, the write guard and the per-check stops, one drive song's
flow with its steps stubbed, the records and the outcome once after the seal. Tags are made up; numpy behind
importorskip (CI has none)."""

import json
import math

import pytest

from learn import board_one as O
from learn import board_one_srch as R

AMP = "sw50r"
LEVEL = "sw50rAmp/sw50rVolume"
GAIN = "parameters/inputGain"
D1, D2 = "drive1/drive1Active", "drive2/drive2Active"
G1, G2 = "drive1/drive1Drive", "drive2/drive2Gain"
ANSWER = {GAIN: "0", LEVEL: "0.5", D1: "false", D2: "true", G1: "0.3", G2: "0.5", "x/y": "1"}


def test_the_module_imports_only_the_standard_library_at_module_level():
    import ast
    import pathlib

    tree = ast.parse(pathlib.Path(R.__file__).read_text())
    mods = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module.split(".")[0])
    assert mods <= {"__future__", "argparse", "hashlib", "json", "math", "os", "pathlib", "sys", "time",
                    "learn"}


# --- the drive stage --------------------------------------------------------------------------------------------------------

def test_the_drive_dims_are_input_gain_the_level_knob_and_the_on_pedals_gain():
    assert [d.name for d in R.drive_dims(AMP, ["drive2"])] == [GAIN, LEVEL, G2]
    assert [d.name for d in R.drive_dims("ac20", [])] == [GAIN, "ac20Amp/ac20Power"]
    assert [d.name for d in R.drive_dims("pr12", ["drive1", "drive2"])] == [GAIN, "pr12Amp/pr12Volume", G1, G2]


def test_the_pedal_states_are_the_incumbent_and_each_drive_pedal_flipped():
    st = dict(R.pedal_states(ANSWER))
    assert list(st) == ["incumbent", "drive1", "drive2"] and st["incumbent"] == ANSWER
    assert st["drive1"][D1] == "true" and st["drive1"][D2] == "true"
    assert st["drive2"][D2] == "false" and st["drive2"][D1] == "false"


def _objective(target, peak=0.0, calls=None):
    """A made-up judge: the distance to `target` in unit space over the keys it names, plus 1."""
    from learn.knob_ceiling import Dim

    dims = {GAIN: Dim("parameters", "inputGain", "cont", -20.0, 12.0)}

    def unit(k, v):
        return dims[k].to_unit(v) if k in dims else (1.0 if v == "true" else 0.0 if v == "false" else float(v))

    def ev(x):
        if calls is not None:
            calls.append(dict(x))
        v = 1.0 + sum((unit(k, x.get(k, "0")) - t) ** 2 for k, t in target.items())
        return {"value": v, "peak_dbfs": peak}
    return ev


def test_retune_steps_a_quarter_then_an_eighth_in_a_fixed_order():
    calls = []
    ev = _objective({LEVEL: 0.875}, calls=calls)
    got, v = R.retune(ev, dict(ANSWER), R.drive_dims(AMP, ["drive2"]), R.STEPS, None, [])
    assert float(got[LEVEL]) == pytest.approx(0.875) and v == pytest.approx(1.0)
    assert len(calls) <= 1 + 2 * 3 * len(R.STEPS)
    assert {round(abs(float(c[LEVEL]) - 0.5), 6) for c in calls if c[LEVEL] != "0.5"} <= {0.25, 0.125, 0.375}


def test_the_stage_flips_a_pedal_when_the_judge_prefers_it():
    ev = _objective({D2: 0.0, D1: 1.0, G1: 0.3})
    st = R.drive_stage(ev, dict(ANSWER), AMP, None)
    assert st["flip"] == "drive1" and st["answer"][D1] == "true"
    assert [s["state"] for s in st["states"]] == ["incumbent", "drive1", "drive2"]
    assert len(st["evals"]) <= 3 * (1 + 2 * 4 * 2) + 1 + 2 * 3        # about 45 renders a song, the cache aside


def test_the_incumbent_wins_a_tie_and_the_fine_row_takes_eighths_only():
    ev = _objective({})                                                  # flat: no state is better
    st = R.drive_stage(ev, dict(ANSWER), AMP, None)
    assert st["flip"] is None and st["answer"] == ANSWER and st["fine"] == ANSWER
    calls = []
    ev2 = _objective({LEVEL: 0.625}, calls=calls)
    st2 = R.drive_stage(ev2, dict(ANSWER), AMP, None)
    assert float(st2["fine"][LEVEL]) == pytest.approx(0.625) and st2["fine"][D2] == ANSWER[D2]


def test_an_evaluation_under_the_peak_bound_never_wins():
    ev = _objective({LEVEL: 1.0}, peak=-80.0)                          # every render far below the bound
    st = R.drive_stage(ev, dict(ANSWER), AMP, -57.0)
    assert st["answer"] == ANSWER and st["flip"] is None


# --- the cut's state at evaluation 100 ----------------------------------------------------------------------------------------

def _cut_rec(n=150, best=(30, 90, 120), bound=None):
    """A made-up record and its replay: values fall at the `best` indices; the gate among step 1's dims."""
    vals = [5.0 - 0.1 * sum(1 for b in best if i >= b) if i in best else 6.0 for i in range(n)]
    vals[0] = 5.5
    xs = [{("a", "k"): str(i), ("parameters", "gateActive"): "true"} for i in range(n)]
    acc = [(1, 0)] + [(b + 1, b) for b in best]
    dims = [{"module": "a", "key": "k", "kind": "cont", "lo": 0, "hi": 1, "values": []},
            {"module": "parameters", "key": "gateActive", "kind": "switch", "lo": 0, "hi": 1,
             "values": ["false", "true"]}]
    i100 = max(b for b in best if b < 100)
    rec = {"step1": {"bound": bound}, "checkpoints": {"100": {"index": i100, "value": vals[i100], "settings": {
        "a/k": str(i100), "parameters/gateActive": "true"}}}}
    rp = {"step1": {"x": xs, "values": vals, "peaks": [0.0] * n, "accepted": acc, "dims": dims}}
    return rec, rp


def test_the_cut_takes_step_ones_best_at_100_with_the_path_up_to_it_and_no_gate():
    rec, rp = _cut_rec()
    cs = R.cut_state(rec, rp)
    assert cs["index"] == 90 and cs["settings"]["a/k"] == "90"
    assert [p["a/k"] for p in cs["path"]] == ["0", "30", "90"]
    assert [d["key"] for d in cs["specs"]] == ["k"]


def test_a_checkpoint_that_is_not_the_replays_refuses():
    rec, rp = _cut_rec()
    rec["checkpoints"]["100"]["index"] = 30
    with pytest.raises(ValueError):
        R.cut_state(rec, rp)
    rec, rp = _cut_rec()
    rec["checkpoints"]["100"]["settings"]["a/k"] = "91"
    with pytest.raises(ValueError):
        R.cut_state(rec, rp)


# --- the reads --------------------------------------------------------------------------------------------------------------

def _songs(lns, rows=(O.ROW_DRIVE, O.ROW_STORED_FORM), sets=None, cls="crunch", **flags):
    out = {}
    for i, ln in enumerate(lns):
        j0 = {r: {"A": 2.0, "B": 2.0} for r in R.ROWS_DRV + R.ROWS_SCUT}
        j0[rows[0]] = {"A": 2.0 * math.exp(ln), "B": 2.0 * math.exp(ln)}
        out[f"t{i:02d}"] = {"set": (sets or ["brdd-1"])[i % len(sets or ["brdd-1"])], "cls": cls, "control_ok": True,
                            "reference_miss": False, "flip": None, "j0": j0, **flags}
    return out


def test_drv_folds_only_on_the_house_pass():
    folds = R.drv_read(_songs([-0.15 + 0.01 * (i % 3) for i in range(9)], sets=list(R.DRV_SETS)))
    assert folds["code"] == O.DRV_FOLDS and set(folds["beside"]["by_set"]) == set(R.DRV_SETS)
    small = R.drv_read(_songs([-0.06 + 0.01 * (i % 3) for i in range(9)]))
    assert small["code"] == O.DRV_DROPS                                 # decided better, mean above -0.10
    assert R.drv_read({})["code"] == O.DRV_OPEN
    assert R.drv_read({}, stopped=True)["code"] == O.DRV_STOPPED


def test_drv_drops_a_failed_control_and_a_reference_miss_from_the_deciding_interval():
    s = _songs([-0.15, -0.14, -0.16, 0.5, 0.6])
    s["t03"]["control_ok"] = False
    s["t04"]["reference_miss"] = True
    r = R.drv_read(s)
    assert set(r["d"]) == {"t00", "t01", "t02"} and r["dropped"] == {"control": ["t03"], "reference": ["t04"]}


def test_scut_folds_on_tmk_keeps_on_both_classes_only():
    keep = {**_songs([0.0, 0.01, -0.01, 0.005], rows=(O.ROW_CUT, R.SHIPPED), cls="clean")}
    keep.update({f"k{t}": v for t, v in _songs([0.0, 0.01, -0.01, 0.002], rows=(O.ROW_CUT, R.SHIPPED)).items()})
    assert R.scut_read(keep)["code"] == O.SCUT_FOLDS
    cost = dict(keep)
    cost.update({f"k{t}": v for t, v in _songs([0.3, 0.31, 0.29, 0.3], rows=(O.ROW_CUT, R.SHIPPED)).items()})
    r = R.scut_read(cost)
    assert r["code"] == O.SCUT_DROPS and r["classes"]["crunch"]["code"] == "TMK-costs"
    assert R.scut_read({}, stopped=True)["code"] == O.SCUT_STOPPED


# --- the write guard and the stops ------------------------------------------------------------------------------------------------

def test_writes_stay_under_board_one_srch(tmp_path):
    assert R.write_refusal(R.sroot(tmp_path) / "x.json", tmp_path) is None
    for bad in (tmp_path / "board-one" / "check" / "x.json", tmp_path / "board-tame" / "trim" / "x.json"):
        with pytest.raises(SystemExit):
            R.save_once(bad, {}, tmp_path)
    R.save_once(R.sroot(tmp_path) / "a.json", {"a": 1}, tmp_path)
    with pytest.raises(SystemExit):
        R.save_once(R.sroot(tmp_path) / "a.json", {"a": 2}, tmp_path)


def test_a_stop_halts_its_own_check_only(tmp_path):
    with pytest.raises(SystemExit, match="STOPPED"):
        R.stop("drv", R.STOPS["drv"][1], "made up", tmp_path)
    with pytest.raises(SystemExit, match="stopped"):
        R.halt_if_stopped("drv", tmp_path)
    R.halt_if_stopped("scut", tmp_path)
    plan = {"drv": {"order": [["brdd-1", "t1"]], "songs": {}}}
    with pytest.raises(SystemExit, match="stopped"):
        R.do_check("drv", plan, (0, 1), tmp_path, checks=lambda: None)


def test_nothing_runs_before_the_declaration_is_on_main():
    with pytest.raises(SystemExit):
        R.guard(entry={}, code=(True, "", "h"))
    assert R.guard(entry={O.KEY: O.declaration()}, code=(True, "", "h"))[1] == "h"


def test_the_first_boards_songs_are_its_pinned_crunch_tags(tmp_path):
    p = R.brdr1_plan_path(tmp_path)
    p.parent.mkdir(parents=True)
    songs = {t: {"cls": "crunch", "carrier": {"sha256": "x"}} for t in O.BRDR1_CRUNCH}
    p.write_text(json.dumps({"songs": songs}))
    for t in O.BRDR1_CRUNCH:
        R.brdr1_record_path(t, tmp_path).parent.mkdir(parents=True)
        R.brdr1_record_path(t, tmp_path).write_text("{}")
    assert R.set_order("brdr-1", tmp_path) == list(O.BRDR1_CRUNCH)
    songs[O.BRDR1_CRUNCH[0]]["cls"] = "clean"
    p.write_text(json.dumps({"songs": songs}))
    with pytest.raises(SystemExit, match="not a searched crunch song"):
        R.set_order("brdr-1", tmp_path)


# --- one drive song's flow, its steps stubbed --------------------------------------------------------------------------------

def _drive_world(tmp_path, monkeypatch, miss=False, s="brdd-1"):
    from learn import board_one_check as C
    from learn import board_tame as T
    from learn import board_tame_run as TR

    rec = {"amp": AMP, "answer": {"select": 1, "settings": dict(ANSWER)}, "final_fresh": {"value": 3.0},
           "step1": {"bound": None}, "start_settings": dict(ANSWER, **{LEVEL: "0.4"}), "searched_dims": []}
    paths = R.stored(s, "t1", tmp_path)
    for k, p in paths.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rec if k == "search.json" else {"cls": "crunch", "amp": AMP, "select": 1,
                                                                "settings": {GAIN: "1"}}))
    tp = C.tmk_root(tmp_path) / s / "t1" / "presets" / f"{C.SHIPPED_RUNG}.json"
    tp.parent.mkdir(parents=True)
    tp.write_text(json.dumps({"select": 1, "settings": dict(ANSWER, **{LEVEL: "0.45"})}))

    class Ev:
        renders = 0

        def __init__(self, *a, **k):
            pass

        def __call__(self, x):
            Ev.renders += 1
            return {"value": 3.0 - (0.5 if x.get(D1) == "true" else 0.0), "peak_dbfs": 0.0}

        def close(self):
            pass
    monkeypatch.setattr(R, "reference", lambda *a: (None if miss else {}, {"ln": 0.0}, 2))
    monkeypatch.setattr(TR, "Evaluator", Ev)
    monkeypatch.setattr(TR, "ship", lambda a, pre: dict(a))
    monkeypatch.setattr(TR, "canon_of", lambda amp: (lambda x: x))
    monkeypatch.setattr(TR, "loudness", lambda *a: {"renders": 4})
    monkeypatch.setattr(T, "replay", lambda rec, lists: {"path": [rec["start_settings"]], "path_values": {}})
    trims = []

    def trim(mk, x32, sel, judge, canon, prime, cache, answer, pre, *a):
        from learn import board as B

        trims.append(dict(answer))
        return B.preset_doc(sel, dict(answer, **{LEVEL: "0.42"})), {"kept": "trim", "renders": 60}, 60
    monkeypatch.setattr(R, "trim", trim)
    from learn import board_search_run as BSR

    monkeypatch.setattr(BSR, "j0_judge", lambda *a: "J")
    return rec, trims


def test_one_drive_song_writes_its_rows_and_takes_tmks_stored_trim(tmp_path, monkeypatch):
    rec, trims = _drive_world(tmp_path, monkeypatch)
    body = R.drive_song("brdd-1", "t1", {}, tmp_path, make="MK", lists=[], log=lambda m: None,
                        song_inputs=lambda s, t, d: ({}, None, None, {"select": 1, "settings": {}}, None))
    assert body["stage"]["flip"] == "drive1" and not body["reference_miss"]
    assert set(body["presets"]) == set(R.ROWS_DRV) - {R.CONTROL}
    assert len(trims) == 1 and trims[0][D1] == "true"                    # brdd-1: only the drive answer is trimmed
    st = json.loads(R.preset_path("drv", "brdd-1", "t1", O.ROW_STORED_TRIM, tmp_path).read_text())
    assert st["settings"][LEVEL] == "0.45"                                # TMK's sealed trim-0.05 preset
    assert body["renders"] == 2 + body["stage"]["evaluations"] + 4 + 60   # reference, stage, level, one trim
    assert R.drive_song("brdd-1", "t1", {}, tmp_path) == body           # written once


def test_a_brdr1_song_trims_both_answers(tmp_path, monkeypatch):
    rec, trims = _drive_world(tmp_path, monkeypatch, s="brdr-1")
    R.drive_song("brdr-1", "t1", {}, tmp_path, make="MK", lists=[], log=lambda m: None,
                 song_inputs=lambda s, t, d: ({}, None, None, {"select": 1, "settings": {GAIN: "1"}}, None))
    assert len(trims) == 2 and trims[0] == ANSWER and trims[1][D1] == "true"     # the stored trim, then the drive


def test_a_reference_miss_keeps_the_stored_answer_in_every_drive_row(tmp_path, monkeypatch):
    _drive_world(tmp_path, monkeypatch, miss=True)
    body = R.drive_song("brdd-1", "t1", {}, tmp_path, make="MK", lists=[], log=lambda m: None,
                        song_inputs=lambda s, t, d: ({}, None, None, {"select": 1, "settings": {}}, None))
    assert body["reference_miss"] and body["stage"] is None
    assert len(set(body["presets"].values())) == 1


# --- the records and the outcome --------------------------------------------------------------------------------------------------

def _done(tmp_path, drv_lns, cut_lns):
    plan = {"drv": {"order": [], "songs": {}}, "scut": {"order": [], "songs": {}}}
    for check, lns, base, row in (("drv", drv_lns, O.ROW_STORED_FORM, O.ROW_DRIVE),
                                  ("scut", cut_lns, R.SHIPPED, O.ROW_CUT)):
        for i, ln in enumerate(lns):
            s = ("brdd-1" if i % 2 else "brda-1") if check == "scut" else "brdd-1"
            t = f"{check}{i:02d}"
            plan[check]["order"].append([s, t])
            rows = {r: {"j0": {"A": 2.0, "B": 2.0}} for r in (R.ROWS_DRV if check == "drv" else R.ROWS_SCUT)}
            rows[row] = {"j0": {"A": 2.0, "B": 2.0 * math.exp(ln)}}
            run = {"reference_miss": False, "renders": 100, "cls": "crunch" if s == "brdd-1" else "clean",
                   "stage": {"flip": None}}
            R.save_once(R.control_path(check, s, t, tmp_path), {"ok": True, "renders": 2}, tmp_path)
            R.save_once(R.run_path(check, s, t, tmp_path), run, tmp_path)
            R.save_once(R.score_path(check, s, t, tmp_path), {"rows": rows, "control": {"ok": True}, "renders": 6},
                        tmp_path)
    R.save_once(R.plan_path(tmp_path), plan, tmp_path)
    return plan


def test_records_and_the_outcome_once_after_the_seal(tmp_path):
    _done(tmp_path, [-0.2 + 0.01 * (i % 3) for i in range(8)], [0.001 * (i % 3 - 1) for i in range(8)])
    doc, sha = R.do_records(tmp_path)
    assert doc["renders"]["drv"] == 8 * 108 and doc["renders"]["scut"] == 8 * 108     # control, run, score
    with pytest.raises(SystemExit):
        R.do_outcome(tmp_path, entry={})
    out, _ = R.do_outcome(tmp_path, entry={O.KEY_SRCH: {"sha256": sha}})
    assert out["drv"]["code"] == O.DRV_FOLDS and out["scut"]["code"] == O.SCUT_FOLDS
    assert out["search_if_sealed_before_phase1"] == "cut+drive"
    with pytest.raises(SystemExit):
        R.do_outcome(tmp_path, entry={O.KEY_SRCH: {"sha256": sha}})


def test_a_stopped_check_reads_stopped_and_the_other_is_read(tmp_path):
    _done(tmp_path, [], [0.001 * (i % 3 - 1) for i in range(8)])
    with pytest.raises(SystemExit):
        R.stop("drv", R.STOPS["drv"][2], "made up", tmp_path)
    doc, sha = R.do_records(tmp_path)
    out, _ = R.do_outcome(tmp_path, entry={O.KEY_SRCH: {"sha256": sha}})
    assert out["drv"]["code"] == O.DRV_STOPPED and out["scut"]["code"] == O.SCUT_FOLDS
    assert out["search_if_sealed_before_phase1"] == "cut"


def test_changed_records_refuse_the_outcome(tmp_path):
    _done(tmp_path, [-0.2, -0.21, -0.19], [0.0, 0.001, -0.001, 0.0])
    doc, sha = R.do_records(tmp_path)
    p = R.score_path("drv", "brdd-1", "drv00", tmp_path)
    p.write_text(p.read_text().replace("true", "false"))
    with pytest.raises(SystemExit, match="changed"):
        R.do_outcome(tmp_path, entry={O.KEY_SRCH: {"sha256": sha}})


# --- the stored records (local data; skipped on CI) ---------------------------------------------------------------------------

def test_the_cut_state_reproduces_a_stored_checkpoint():
    pytest.importorskip("numpy")
    from learn import board_tame as T
    from learn import board_tame_built as TB
    from learn import product_rebuild as PR

    try:
        tags = TB.set_songs("brdd-1")
        lists = PR.default_lists()
    except (SystemExit, OSError, FileNotFoundError):
        pytest.skip("the stored runs are local data (absent on CI)")
    rec = json.loads(TB.record_path("brdd-1", tags[0]).read_text())
    cs = R.cut_state(rec, T.replay(rec, lists))
    assert cs["index"] == rec["checkpoints"]["100"]["index"] and cs["settings"] == rec["checkpoints"]["100"]["settings"]


# --- the PR #731 review's fixes ------------------------------------------------------------------------------------------------

def test_f5_a_tie_between_plus_and_minus_takes_plus_step():
    got, _ = R.retune(lambda x: {"value": 1.0 if x[LEVEL] == "0.5" else 0.5, "peak_dbfs": 0.0}, dict(ANSWER),
                      R.drive_dims(AMP, [])[1:], (0.25,), None, [])
    assert got[LEVEL] == "0.75"                                         # +step first on equal values


def _world_scut(tmp_path, monkeypatch, s="brdd-1", miss=False):
    from learn import board_one_check as C
    from learn import board_tame as T
    from learn import board_tame_run as TR

    rec, rp = _cut_rec()
    rec.update(amp=AMP, answer={"select": 1, "settings": dict(ANSWER)}, start_settings=dict(ANSWER))
    paths = R.stored(s, "t1", tmp_path)
    for k, p in paths.items():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rec if k == "search.json" else {"cls": "crunch", "amp": AMP, "select": 1,
                                                                "settings": {GAIN: "1"}}))
    tp = C.tmk_root(tmp_path) / s / "t1" / "presets" / f"{C.SHIPPED_RUNG}.json"
    tp.parent.mkdir(parents=True)
    tp.write_text(json.dumps({"select": 1, "settings": dict(ANSWER, **{LEVEL: "0.45"})}))
    monkeypatch.setattr(T, "replay", lambda rec, lists: rp)
    monkeypatch.setattr(R, "reference", lambda *a: (None if miss else {}, {"ln": 0.0}, 2))
    monkeypatch.setattr(TR, "canon_of", lambda amp: (lambda x: x))
    monkeypatch.setattr(TR, "loudness", lambda *a: {"renders": 4})
    trims = []

    def trim(mk, x32, sel, judge, canon, prime, cache, answer, pre, *a):
        from learn import board as B

        trims.append(dict(answer))
        return B.preset_doc(sel, dict(answer)), {"kept": "trim", "renders": 55}, 55
    monkeypatch.setattr(R, "trim", trim)
    from learn import board_search_run as BSR

    monkeypatch.setattr(BSR, "j0_judge", lambda *a: "J")
    plan = {"scut": {"songs": {s: {"t1": {"cut": {"index": 90}}}}}}
    return plan, trims


def _no_truth(monkeypatch):
    from learn import board as B
    from learn import board_tame_built as TB

    def boom(*a, **k):
        raise AssertionError("the true DI was read inside the search")
    monkeypatch.setattr(R, "scorer", boom)
    monkeypatch.setattr(TB, "scorer", boom)
    monkeypatch.setattr(B, "song_parts", boom)


def test_f6_the_search_reads_no_truth(tmp_path, monkeypatch):
    _drive_world(tmp_path, monkeypatch)
    _no_truth(monkeypatch)
    inp = (lambda s, t, d: ({}, None, None, {"select": 1, "settings": {}}, None))
    assert R.drive_song("brdd-1", "t1", {}, tmp_path, make="MK", lists=[], log=lambda m: None, song_inputs=inp)
    plan, _ = _world_scut(tmp_path / "c", monkeypatch)
    assert R.cut_song("brdd-1", "t1", plan, tmp_path / "c", make="MK", lists=[], log=lambda m: None, song_inputs=inp)


def test_f1_a_failed_control_spends_nothing_on_the_stage(tmp_path, monkeypatch):
    _, trims = _drive_world(tmp_path, monkeypatch)
    monkeypatch.setattr(R, "reference", lambda *a: pytest.fail("no reference after a failed control"))
    body = R.drive_song("brdd-1", "t1", {}, tmp_path, make="MK", lists=[], log=lambda m: None, control_ok=False,
                        song_inputs=lambda s, t, d: ({}, None, None, {"select": 1, "settings": {}}, None))
    assert body["renders"] == 0 and body["control_drop"] and not body["reference_miss"] and not trims
    assert len(set(body["presets"].values())) == 1
    plan, ctrims = _world_scut(tmp_path / "c", monkeypatch)
    monkeypatch.setattr(R, "reference", lambda *a: pytest.fail("no reference after a failed control"))
    cb = R.cut_song("brdd-1", "t1", plan, tmp_path / "c", make="MK", lists=[], log=lambda m: None, control_ok=False,
                    song_inputs=lambda s, t, d: ({}, None, None, {"select": 1, "settings": {}}, None))
    assert cb["renders"] == 0 and cb["control_drop"] and not ctrims


def test_f1_the_control_runs_first_and_the_score_reuses_it(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    from learn import board as B
    from learn import board_realamp_run as RAR

    order = []
    monkeypatch.setattr(R, "song_checks", lambda *a: None)
    monkeypatch.setattr(RAR, "render_card", lambda di, d, mk: (order.append(("render", d["settings"].get(LEVEL)))
                                                              or np.ones(8), 0.0))

    def judge(y):
        return {"A": 2.0, "B": 2.0}
    ep = {"select": 1, "settings": dict(ANSWER)}
    paths = R.stored("brdd-1", "t1", tmp_path)
    paths["entry_preset"].parent.mkdir(parents=True)
    paths["entry_preset"].write_text(json.dumps(ep))
    plan = {"drv": {"order": [["brdd-1", "t1"]], "songs": {"brdd-1": {"t1": {
        "control_sha256": R.preset_sha(B.preset_doc(1, ANSWER)), "control_stored": {"A": 2.5, "B": 2.5}}}}}}

    def run(s, t, plan, data, make=None, log=None, control_ok=True):
        order.append(("run", control_ok))
        for row in R.ROWS_DRV[1:]:
            R.save_same(R.preset_path("drv", s, t, row, data), {"select": 1, "settings": dict(ANSWER)}, data)
        R.save_once(R.run_path("drv", s, t, data), {"renders": 0, "reference_miss": False}, data)
        return {"renders": 0}
    monkeypatch.setattr(R, "drive_song", run)
    n = R.do_check("drv", plan, (0, 1), tmp_path, make="MK", log=lambda m: None, score_parts=("DI", judge),
                   alive=lambda p: False)
    assert order == [("render", "0.5"), ("run", False)] and n == 2      # control first; failed; the rows reuse it
    sc = json.loads(R.score_path("drv", "brdd-1", "t1", tmp_path).read_text())
    assert not sc["control"]["ok"] and sc["renders"] == 0


def test_f3_a_kept_answer_takes_the_stored_trim_with_no_renders(tmp_path, monkeypatch):
    _, trims = _drive_world(tmp_path, monkeypatch, s="brdr-1")
    from learn import board_tame_run as TR

    class Flat(TR.Evaluator):
        def __call__(self, x):
            return {"value": 3.0, "peak_dbfs": 0.0}
    monkeypatch.setattr(TR, "Evaluator", Flat)
    body = R.drive_song("brdr-1", "t1", {}, tmp_path, make="MK", lists=[], log=lambda m: None,
                        song_inputs=lambda s, t, d: ({}, None, None, {"select": 1, "settings": {GAIN: "1"}}, None))
    assert body["stage"]["flip"] is None and len(trims) == 1 and trims[0] == ANSWER
    assert body["trims"][O.ROW_DRIVE_TRIM]["renders"] == 0
    assert body["presets"][O.ROW_DRIVE_TRIM] == body["presets"][O.ROW_STORED_TRIM]


def test_f4_and_f2_the_plan_declares_its_rules_and_checks_brdr1s_seals(tmp_path, monkeypatch):
    from learn import board as B

    monkeypatch.setattr(R, "set_order", lambda s, data=None: [])
    doc = R.plan_doc(tmp_path, {}, "h", stock={}, path_id="P", lists=[], tmk={})
    assert "reference_miss" in doc["rules"] and "control_first" in doc["rules"]
    assert doc["drv"]["stopped"]["reason"] == R.STOPS["drv"][0] and "phase_board_rebuild_plan" in doc["drv"][
        "stopped"]["detail"]
    p = R.brdr1_plan_path(tmp_path)
    p.parent.mkdir(parents=True)
    p.write_text("{}")
    entry = {"phase_board_rebuild_plan": {"sha256": R.file_sha(p)}}
    monkeypatch.setattr(B, "load_entry", lambda name, root=None: ({"name": name, "presets_sha256": "x"}, "y", {}))
    with pytest.raises(R.PlanProblem, match="brd-rebuild's entry"):
        R.brdr1_seals(entry, tmp_path)
    monkeypatch.setattr(B, "entry_seal_refusal", lambda led, e, sha: None)
    (R.brdr1_entry_dir(tmp_path)).mkdir(parents=True)
    (R.brdr1_entry_dir(tmp_path) / "score.json").write_text("{}")
    got = R.brdr1_seals(entry, tmp_path)
    assert got["plan_sha256"] == R.file_sha(p) and got["score_seal"] is None


def test_f7_the_other_check_goes_on(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "check_doc", lambda check, *a: (_ for _ in ()).throw(R.PlanProblem("r", "d"))
                        if check == "drv" else {"order": [["brda-1", "x"]], "songs": {"brda-1": {"x": {}}}})
    monkeypatch.setattr(R, "guard", lambda entry=None, code=None: ({}, "h"))
    real = R.plan_doc
    monkeypatch.setattr(R, "plan_doc", lambda data, entry, head: real(data, entry, head, stock={}, path_id="P",
                                                                      lists=[], tmk={}))
    doc, _ = R.do_plan(tmp_path)
    assert doc["drv"]["stopped"] and not doc["scut"].get("stopped")
    assert R.stop_path("drv", tmp_path).exists() and not R.stop_path("scut", tmp_path).exists()
    R.halt_if_stopped("scut", tmp_path)
    with pytest.raises(SystemExit):
        R.halt_if_stopped("drv", tmp_path)


def test_f8_drive_and_cut_refuse_while_a_phase0_pid_is_alive(tmp_path):
    p = R.phase0_pids_path(tmp_path)
    p.parent.mkdir(parents=True)
    p.write_text("111 render-0/3 log\n222 answers: exited\nnot a pid line\n")
    live = {111}
    assert "111" in R.phase0_refusal(tmp_path, alive=lambda q: q in live)
    with pytest.raises(SystemExit, match="Phase 0 is running"):
        R.do_check("drv", {"drv": {"order": [["brdd-1", "t1"]]}}, (0, 1), tmp_path, alive=lambda q: q in live)
    live.clear()
    assert R.phase0_refusal(tmp_path, alive=lambda q: q in live) is None
    import os

    p.write_text(f"{os.getpid()} this test\n")
    assert R.phase0_refusal(tmp_path) is not None                       # the real liveness check


def test_drops_are_reported_by_cause_and_by_set():
    s = _songs([-0.15, -0.14, -0.16, 0.5], sets=["brdd-1", "brdr-1"])
    s["t01"]["control_ok"] = False
    s["t03"]["reference_miss"] = True
    r = R.drv_read(s)
    assert r["dropped_by_set"] == {"brdd-1": {"control": [], "reference": []},
                                   "brdr-1": {"control": ["t01"], "reference": ["t03"]}}
