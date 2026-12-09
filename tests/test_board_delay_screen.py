"""brd-delay's screen and fit (`learn/board_delay_screen.py` U2, `learn/board_delay_fit.py` U4) on made-up feature rows:
the classifier and its leave-one-session-out scores, the operating point and the bank's false-on rate, the level test
falling back to the user's prior, the detector's settings (the delay block only), the freeze's refusals, the screen's
report rows, and the held-out read: refused before the freeze and on a second read, its DLS cell from injected
measures, a data fault coded DLS-broken. Sessions and DI files are plainly made up; zero renders."""

import json
import math
import random

import pytest

from learn import board_delay as D
from learn import board_delay_fit as FIT
from learn import board_delay_screen as SC
from learn import echo_asym as EA


def _feats(rng, wet):
    f = {k: rng.gauss(0.0, 1.0) for k in EA.FEATURES}
    if wet:
        f["prominence"] += 3.0
        f["asym"] += 2.0
        f["support"] += 1.5
    return f


def _row(i, source="bank", wet=False, session=None, di=None, seed=0):
    rng = random.Random(f"{seed}|{i}|{source}")
    t = rng.uniform(80, 700) if wet else None
    read = t * rng.uniform(0.97, 1.03) if wet else rng.uniform(60, 800)
    return {"id": f"{source}-{i}", "source": source, "session": session or f"Sess{i % 5}_Full",
            "di": di or f"di{i % 7}@0", "wet": wet, "true_ms": t, "true_mix": rng.uniform(0.05, 0.5) if wet else None,
            "true_fb": rng.uniform(0.0, 0.5) if wet else None, "reverb": False,
            "stem": {"time_ms": read, "features": _feats(rng, wet), "starts": 30},
            "mix": {"time_ms": read, "features": _feats(rng, wet), "starts": 30},
            "rebuilt": None, "exposure_db": rng.uniform(-8, 0)}


def _rows(n=120, seed=0):
    return [_row(i, "twins" if i % 3 else "bank", wet=(i % 3 == 1), seed=seed) for i in range(n)]


@pytest.fixture(scope="module")
def np():
    return pytest.importorskip("numpy")


# --- the fit ------------------------------------------------------------------------------------------------------------

def test_the_inputs_cover_both_signals_and_the_agreement():
    assert len(FIT.INPUTS) == 2 * len(EA.FEATURES) + 2 and FIT.INPUTS[-2:] == ("time_agree", "exposure_db")
    assert FIT.time_agree(100.0, 105.0) == 1.0 and FIT.time_agree(100.0, 150.0) == 0.0
    assert FIT.FROZEN_FILES == ("learn/echo_asym.py", "learn/board_delay_fit.py")


def test_cv_scores_leave_a_session_out_and_separate_the_classes(np):
    rows = _rows()
    sc = FIT.cv_scores(rows, "session")
    assert len(sc) == len(rows) and all(s is not None for s in sc)
    assert FIT.auc_rows(rows, sc) > 0.9
    iv = FIT.auc_interval(rows, sc, "session")
    assert iv["groups"] == 5 and iv["lo90"] <= iv["auc"] <= iv["hi90"]


def test_fit_all_excludes_dev_and_writes_plain_json(np):
    rows = _rows() + [_row(i, "dev", wet=True) for i in range(5)]
    weights, rep = FIT.fit_all(rows)
    assert rep["rows"] == 120 and "dev" not in rep["by_source"]
    assert math.isfinite(weights["threshold"]) and set(rep["auc"]) == set(FIT.SCHEMES)
    assert rep["false_on_bank"] is not None and rep["bank_rows"] == 40
    json.loads(json.dumps(weights))                                                  # weights.json is plain JSON
    for which, lv in weights["levels"].items():                                      # random levels: the prior kept
        assert lv == {"prior": D.LEVEL_PRIOR[FIT.LEVEL_KEYS[which]]}
    with pytest.raises(SystemExit):
        FIT.fit_all([r for r in rows if not r["wet"]])


def test_the_detector_sets_the_delay_block_only(np):
    rows = _rows()
    weights, _ = FIT.fit_all(rows)
    wet = next(r for r in rows if r["wet"])
    det = FIT.detect(wet, weights)
    assert det["on"] and det["time_ms"] == wet["stem"]["time_ms"]
    assert det["mix"] == D.LEVEL_PRIOR["delay/delayMix"] and det["level_from"] == {"mix": "prior", "feedback": "prior"}
    base = {"delay/delayActive": "false", "delay/delayTime": "300", "delay/delayMix": "0.2",
            "delay/delayFeedback": "0.3", "delay/delaySync": "1", "delay/delayPingPong": "true",
            "delay/delayWidth": "50", "amp/gain": "5"}
    out = FIT.delay_settings(det, base)
    assert out["amp/gain"] == "5" and out["delay/delayActive"] == "true" and out["delay/delaySync"] == "0"
    assert FIT.delay_settings({**det, "on": False}, base) == base
    with pytest.raises(SystemExit):
        FIT.delay_settings(det, {"amp/gain": "5"})


def _repo_copy(tmp_path):
    import shutil

    root = tmp_path / "repo"
    for f in FIT.FROZEN_FILES + FIT.READ_FILES:
        (root / f).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(FIT.PLUGIN_ROOT / f, root / f)
    return root


CENSUS = {"supply": {"held_out": 28, "fresh": 55, "route_3_not_released": 31}, "tiers": {"dev": 16}}


def test_the_freeze_covers_the_read_and_refuses_any_change(tmp_path):
    pytest.importorskip("numpy")
    root = _repo_copy(tmp_path)
    w = tmp_path / "weights.json"
    w.write_text("{}\n")
    r = tmp_path / "report.json"
    r.write_text('{"false_on_bank": 0.05}\n')
    fz = FIT.freeze_doc(w, r, root, census=CENSUS)
    assert set(fz["read_files"]) == set(FIT.READ_FILES) and fz["versions"]["numpy"]
    assert set(fz["functions"]) == {"learn.board.table_code", "learn.board.cells_of", "learn.board.matches"}
    assert FIT.freeze_refusal(fz, w, root) is None
    builder = root / "learn" / "board_delay_screen.py"                                 # an input builder edited
    builder.write_text(builder.read_text() + "\n# changed\n")
    assert "read's code differs" in FIT.freeze_refusal(fz, w, root)
    root = _repo_copy(tmp_path / "again")
    assert "pinned function" in FIT.freeze_refusal(fz, w, root, functions={**fz["functions"],
                                                                              "learn.board.matches": "0" * 64})
    assert "version" in FIT.freeze_refusal(fz, w, root, versions={"numpy": "0.0"})
    r.write_text('{"false_on_bank": 0.5}\n')                                          # the report edited (fix 2)
    assert "frozen report" in FIT.freeze_refusal(fz, w, root)
    r.write_text('{"false_on_bank": 0.05}\n')
    assert FIT.freeze_refusal({**fz, "census": {**fz["census"], "supply": {"fresh": 99}}}, w, root) is not None
    assert "census" in FIT.freeze_refusal({**fz, "census": None}, w, root)
    w.write_text('{"x": 1}\n')
    assert "frozen weights" in FIT.freeze_refusal(fz, w, root)
    bad = {**fz, "files": {**fz["files"], "learn/echo_asym.py": "0" * 64}}
    assert "differs" in FIT.freeze_refusal(bad, w, root)
    assert "name" in FIT.freeze_refusal({}, w, root)


def test_cv_scores_with_extra_rows_leave_their_session_out_too(np):
    rows = _rows(60)
    extra = [_row(i, "twins", wet=(i % 2 == 0), seed=9, session=f"Sess{i % 5}_Full") for i in range(40)]
    a = FIT.cv_scores(rows, "session")
    b = FIT.cv_scores(rows, "session", extra=extra)
    assert len(b) == len(rows) and a != b
    only = FIT.cv_scores(rows, "session", extra=[_row(0, "twins", wet=True, session="Sess0_Full", seed=3)])
    s0 = [i for i, r in enumerate(rows) if r["session"] == "Sess0_Full"]
    assert [only[i] for i in s0] == [a[i] for i in s0]               # an extra row of the left-out session never trains


# --- the screen ---------------------------------------------------------------------------------------------------------

def test_time_rows_count_hits_in_range():
    rows = [{"wet": True, "true_ms": 300.0, "stem": {"time_ms": 310.0}, "mix": {"time_ms": 340.0}},
            {"wet": True, "true_ms": 30.0, "stem": {"time_ms": 30.0}, "mix": {"time_ms": 30.0}},
            {"wet": False, "true_ms": None, "stem": {"time_ms": 200.0}, "mix": None}]
    t = SC.time_rows(rows, ("stem", "mix"))
    assert t["delay_rows"] == 1 and t["out_of_range"] == 1
    assert t["stem"] == {"rows": 1, "within_10": 1, "within_5": 1} and t["mix"]["within_10"] == 0


def test_rule_rows_count_a_wrong_time_apart():
    rows = [{"wet": True, "true_ms": 300.0}, {"wet": True, "true_ms": 300.0}, {"wet": False, "true_ms": None}]
    calls = iter([{"on": True, "time_ms": 305.0}, {"on": True, "time_ms": 500.0}, {"on": True, "time_ms": 100.0}])
    r = SC.rule_rows(rows, lambda _: next(calls))
    assert r == {"wet": 2, "dry": 1, "catch": 2, "true_on": 1, "false_on": 1}


def test_screen_a_reports_without_a_cell(np):
    rows = [{**r, "source": "e1e" if r["source"] == "twins" else r["source"]} for r in _rows()]
    rows += [{**_row(i, "dev", wet=bool(i % 2)), "d1": {"on": False}} for i in range(8)]
    rep = SC.screen_a(rows, held_sessions=["set5/Sess0_Full"])
    assert "code" not in rep and rep["schema"] == D.SCHEMAS["screen-a"]
    assert rep["counts"]["dev"]["rows"] == 8 and "in-sample" in rep["time"]["dev"]["note"]
    assert "sess0" in rep["by_session"]["held_out_sessions"] and "sess0" not in rep["by_session"]["other"]
    assert rep["transfer_e1e_to_x"]["at_threshold"]["wet"] == 4
    assert rep["d1_beside"]["e1e"] == SC.D1_NOT_E1E


def test_a_non_finite_rebuild_is_left_out_not_a_fault(np):
    def fake(y):
        return {"time_ms": 100.0, "features": {k: 0.0 for k in EA.FEATURES}, "starts": 1, "curve": []}
    y = np.ones(10)
    r = SC.features_row(y, y, np.array([1.0, np.nan]), measure=fake, exposure=lambda a, b: 0.0)
    assert r["rebuilt"] is None and r["stem"]["time_ms"] == 100.0
    assert SC.features_row(y, y, y, measure=fake, exposure=lambda a, b: 0.0)["rebuilt"] is not None


def test_row_problems_name_a_fault():
    r = _row(1)
    assert SC.row_problems(r) is None
    assert "non-finite" in SC.row_problems({**r, "mix": {**r["mix"], "features": {"excess": math.nan}}})
    assert "no stem" in SC.row_problems({**r, "stem": None})
    assert "exposure" in SC.row_problems({**r, "exposure_db": None})


# --- the held-out read (B1, B5) -----------------------------------------------------------------------------------------

def test_the_held_out_read_refuses_a_second_read(tmp_path):
    p = tmp_path / "held-out-read.json"
    assert SC.held_out_refusal({}, p, "f" * 64) is None
    assert "read once" in SC.held_out_refusal({D.KEY_SCREEN_OUT: {"sha256": "x"}}, p, "f" * 64)
    b0 = tmp_path / "held-out-broken-0.json"
    b0.write_text(json.dumps({"code": "DLS-broken", "freeze_sha256": "f" * 64}))
    assert SC.held_out_refusal({}, p, "f" * 64, [b0]) is None                         # a rerun under the same freeze
    assert "another freeze" in SC.held_out_refusal({}, p, "e" * 64, [b0])
    b1 = tmp_path / "held-out-broken-1.json"
    b1.write_text(json.dumps({"code": "DLS-page", "freeze_sha256": "f" * 64}))
    assert "not DLS-broken" in SC.held_out_refusal({}, p, "f" * 64, [b0, b1])
    p.write_text("{}")
    assert "read once" in SC.held_out_refusal({}, p, "f" * 64)


def test_the_held_out_read_refuses_while_stopped(tmp_path):
    stop = {D.KEY_STOPPED: D.stop_row()}
    for broken in ((), [tmp_path / "held-out-broken-0.json"]):
        assert "stays unread" in SC.held_out_refusal(stop, tmp_path / "held-out-read.json", "f" * 64, broken)
    with pytest.raises(SystemExit, match="stays unread"):                    # before the freeze or any file
        SC.held_out(tmp_path, entry=stop)
    assert SC.stop_refusal({}) is None and "BRDL-stopped" in SC.stop_refusal(stop)


def test_the_held_out_command_refuses_while_stopped(tmp_path, np):
    with pytest.raises(SystemExit, match="stays unread"):
        SC.do_held_out(tmp_path, entry={D.KEY_STOPPED: D.stop_row()})
    assert not list(tmp_path.iterdir())


def test_the_ledger_stops_the_held_out_read(tmp_path):
    import pathlib

    from learn import board as B

    doc = json.loads((pathlib.Path(__file__).resolve().parents[1] / B.LEDGER_PATH).read_text())
    entry = next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)
    with pytest.raises(SystemExit, match="stays unread"):
        SC.held_out(tmp_path, entry=entry)
    assert not list(tmp_path.iterdir())                                       # nothing written


def test_broken_paths_in_order(tmp_path):
    d = tmp_path / D.DATA_DIR / "screen"
    d.mkdir(parents=True)
    for k in (10, 2, 0):
        (d / f"held-out-broken-{k}.json").write_text("{}")
    assert [x.name for x in SC.broken_paths(tmp_path)] == [f"held-out-broken-{k}.json" for k in (0, 2, 10)]


def test_the_held_out_loader_refuses_before_the_freeze(tmp_path):
    with pytest.raises(SystemExit, match="no freeze"):
        SC.held_out(tmp_path, entry={})


def test_held_out_kind():
    assert SC.held_out_kind({"form": "dry"}) == "dry"
    assert SC.held_out_kind({"form": "wet", "effects": ["reverb", "delay"]}) == "delay"
    assert SC.held_out_kind({"form": "wet", "effects": ["tremolo"]}) == "reverb-only"


def _forms(n_wet=16, n_dry=12):
    out = []
    for i in range(n_wet + n_dry):
        wet = i < n_wet
        out.append({"id": f"f{i}", "source": "held-out", "session": f"S{i % 3}", "di": f"d{i}", "cls": "clean",
                    "amp": 1, "kind": "delay" if wet else ("dry" if i % 2 else "reverb-only"), "wet": wet,
                    "true_ms": 300.0 if wet else None, "level": "shipped", "tempo": 120.0})
    return out


def _measure_for(on_ids, time_ms=300.0):
    def m(f):
        on = f["id"] in on_ids
        feats = {k: (5.0 if on else 0.0) for k in EA.FEATURES}
        return {"stem": {"time_ms": time_ms, "features": feats, "starts": 30},
                "mix": {"time_ms": time_ms, "features": feats, "starts": 30}, "rebuilt": None, "exposure_db": -3.0}
    return m


def _weights():
    k = len(FIT.INPUTS)
    return {"inputs": list(FIT.INPUTS), "threshold": 0.5,
            "classifier": {"mu": [0.0] * k, "sd": [1.0] * k, "coef": [1.0] + [0.0] * (k - 1), "intercept": -2.5},
            "levels": {"mix": {"prior": 0.17}, "feedback": {"prior": 0.30}}}


def test_the_held_out_read_codes_dls_from_injected_measures(np):
    w = _weights()
    supply = {"supply": 55, "false_on_bank": 0.05, "tiers": {}}
    on8 = {f"f{i}" for i in range(8)}
    out = SC.read_held_out(_forms(), w, _measure_for(on8), supply)
    assert out["code"] == "DLS-page" and out["counts"]["on_calls"] == 8 and out["counts"]["true_on"] == 8
    assert out["wording"] == D.HELD_OUT_WORDING and out["projection"]["supply"] == 55
    on6 = {f"f{i}" for i in range(6)}
    assert SC.read_held_out(_forms(), w, _measure_for(on6), supply)["code"] == "DLS-fresh"
    assert SC.read_held_out(_forms(), w, _measure_for(on6), {**supply, "supply": 5})["code"] == "DLS-stop"
    wrong = SC.read_held_out(_forms(), w, _measure_for(on6, time_ms=450.0), supply)
    assert wrong["code"] == "DLS-stop" and wrong["counts"]["wrong_time"] == 6


def test_a_data_fault_is_dls_broken_and_keeps_the_fault_only(np):
    detected = []

    def bad(f):
        if f["id"] == "f20":
            raise OSError("missing window")
        return _measure_for({f"f{i}" for i in range(28)})(f)

    w = _weights()
    out = SC.read_held_out(_forms(), w, bad, {"supply": 55, "false_on_bank": 0.05, "tiers": {}},
                           d1=lambda f: detected.append(f) or {"on": False})
    assert out == {"code": "DLS-broken", "broken": "f20: OSError: missing window"} and detected == []
    rec = SC.broken_record(out, "f" * 64, 0)
    assert set(rec) == {"schema", "code", "broken", "freeze_sha256", "attempt", "then", "time"}
    assert rec["schema"] == D.SCHEMAS["held-out-broken"] and rec["freeze_sha256"] == "f" * 64
    nan = _measure_for(set())
    out2 = SC.read_held_out(_forms(), w, lambda f: {**nan(f), "exposure_db": math.nan} if f["id"] == "f1" else nan(f),
                            {"supply": 55, "false_on_bank": 0.05, "tiers": {}})
    assert out2["code"] == "DLS-broken" and set(out2) == {"code", "broken"}


def test_the_transfer_row_reads_a_fit_on_unseen_forms(np):
    rows = _rows()
    weights, _ = FIT.fit_all(rows)
    x = [_row(i, "twins", wet=bool(i % 2), seed=7) for i in range(20)]
    t = SC.transfer_row(weights, x, "a note")
    assert t["auc"] > 0.8 and t["at_threshold"]["wet"] == 10 and t["at_threshold"]["dry"] == 10
    assert t["at_threshold"]["true_on"] + t["at_threshold"]["wrong_time"] <= 10 and t["threshold"] == weights["threshold"]
