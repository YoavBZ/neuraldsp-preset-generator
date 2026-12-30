"""brd-dyn's premise check P1 (`learn/board_dyn_check.py`, unit U1): on brd-rebuild's made-up world (its run test's
board of 3 built songs, stub renderer, brd-rebuild searched and its entry sealed), with the truth reader, the carrier
rule's levelling and the judge's distance injected: the rows (the zero-render carrier reproduction, Q2's placement
exemption, Q1's level oracle and its check, the drops), the plan and its seals, A6's start-reference reproduction, the
searches (the first two and the lag stop, the level row only on DYNP's call), the scores, need-level and the coded
cell; the equivalence with brd-rebuild's own search on COMPARE_FIELDS when handed brd-rebuild's carrier; and that no
module on the entry's path imports this one. Test keys are plainly made up; numpy behind importorskip."""

import json
import math
import pathlib
import re

import pytest

from learn import board as B
from learn import board_dyn as D
from learn import board_dyn_check as C
from learn import board_rebuild as RB
from learn import board_rebuild_run as R

REPO = pathlib.Path(__file__).resolve().parents[1]


def test_the_module_imports_no_numpy_or_torch_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board_dyn_check; print('numpy' in sys.modules, 'torch' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


def test_no_module_imports_the_truth_reader():
    pat = re.compile(r"import\s+board_dyn_check|from\s+learn\.board_dyn_check|learn\.board_dyn_check\s+import|"
                     r"board_dyn_check\s+as\s")
    # brd-stemfit-lufs's runner reuses this module's steps; it is itself a truth reader that no entry path imports
    # (tests/test_board_stemfit_check.py holds that)
    allowed = {"board_dyn_check.py", "board_stemfit_check.py"}
    hits = [p.name for p in (REPO / "learn").glob("*.py") if p.name not in allowed and pat.search(p.read_text())]
    assert hits == []


# --- the made-up world ---------------------------------------------------------------------------------------------------------

class _Dyn:
    """brd-rebuild's run-test world, searched and sealed, plus what P1 reads: the draw (every song crunch; the flagged
    one out by the stored rule), brd-model's and brd-rebuild's stored scores (half-B J0 2.0), the truth controls, and
    the truth (made-up true DIs: the stem under a rising envelope with a lead-in)."""

    def __init__(self, tmp, monkeypatch, judge=1.0):
        from tests.test_board_rebuild_run import _World

        np = pytest.importorskip("numpy")
        import analysis.aligned as AL

        from learn import full_controls_c1b as FC
        from learn import note_replay as NR
        from learn import scratch_search as SS

        monkeypatch.setattr(NR, "half_distance", lambda ref, y, di, lag, half: 1.0 + float(np.mean(np.abs(y))))
        monkeypatch.setattr(AL, "estimate_lag", lambda rec, renders, **k: 7)
        monkeypatch.setattr(SS, "BUDGET", 12)
        monkeypatch.setattr(FC, "BUDGET_ROOMS", 4)
        monkeypatch.setattr(FC, "BUDGET_MICS_EQ", 6)
        self.np, self.data = np, tmp
        self.w = w = _World(tmp, monkeypatch)
        rctx = w.ctx()
        w.through_plan(rctx)
        R.do_search(rctx, first=2)
        R.do_search(rctx)
        _, esha, _ = R.do_answers(rctx)
        w.ledger[RB.KEY_ENTRY] = {"sha256": esha}
        self.tags, root = w.tags, w.root
        (root / "draw.json").write_text(json.dumps({"songs": [
            {"tag": t, "cls": "crunch", "lender": {"session": f"made/up/Session{i % 2}"}} for i, t in enumerate(w.tags)]}))
        for name in (B.MODEL, B.REBUILD):
            B.score_json(name, root).write_text(json.dumps({"songs": {t: {"j0_by_half": {"A": 2.0, "B": 2.0}}
                                                                      for t in w.tags}}))
        for t in w.tags:
            B.control_path(t, root).parent.mkdir(parents=True, exist_ok=True)
            B.control_path(t, root).write_text(json.dumps({"passed": True}))
        rng = np.random.default_rng(5)
        self.truth = {}
        for i, t in enumerate(w.tags):
            body = w.stems[t] * np.linspace(0.2, 1.0, len(w.stems[t]))
            self.truth[t] = {"di": np.concatenate([0.01 * rng.standard_normal(D.LEAD), body]).astype(np.float32),
                             "truth": w.stems[t], "truth_preset": {"amp": "ac20" if i == 0 else "pr12"}}
        self.used = [w.tags[0], w.tags[2]]                     # tags[1] is flagged: out by the stored rule
        self.judge = judge
        monkeypatch.setattr(B, "render_preset", lambda di, doc: (np.asarray(di, np.float64)[D.LEAD:] * 0.3, 0.0))
        monkeypatch.setattr(B, "judge_truth", lambda truth, y, di: {"A": self.judge, "B": self.judge})
        monkeypatch.setattr(B, "knob_record", lambda doc, tp: {"same_amp": True})
        self.checks = w.carrier_checks

    def ctx(self, logs=None, carrier_checks=None):
        w, np = self.w, self.np
        return C.Ctx(data=self.data, ledger=w.ledger, new_renderer=w.ctx().new_renderer, lists=w.ctx()._lists,
                     commit=w.commit, load_board=lambda: w.board, log=(logs.append if logs is not None else lambda m: None),
                     guard=False, roots=("board",), carrier_checks=carrier_checks or self.checks,
                     measure=lambda x: x, parts=lambda t, which: self.truth[t],
                     lufs=lambda x: 0.5 * np.asarray(x))

    def declare(self):
        self.w.ledger[D.KEY] = D.declaration(v1=True)
        self.w.ledger[D.KEY_AMEND] = D.declaration()

    def seal(self, ctx):
        self.w.ledger[D.KEY_PREMISE] = {"sha256": B.file_sha(C.plan_path(self.data)),
                                        "rows_sha256": B.file_sha(C.rows_path(self.data))}
        return C.require_plan_seal(ctx)


@pytest.fixture
def dyn(tmp_path, monkeypatch):
    return _Dyn(tmp_path, monkeypatch)


# --- the whole premise path ---------------------------------------------------------------------------------------------------

def test_the_whole_premise_path_to_dynp_level(dyn):
    np = dyn.np
    ctx = dyn.ctx()
    rows, rsha = C.do_rows(ctx)
    assert rows["order"] == dyn.used and rows["dropped"] == [] and rows["counts"]["right_amp"] == 1
    for t in dyn.used:
        r = rows["songs"][t]
        assert r["level_check"]["median"] <= D.LEVEL_TOL_DB and len(r["level_check"]["refinements"]) == D.REFINE + 1
        assert r["checks"][D.ROW_TRUE_DI]["why"] is None and not r["checks"][D.ROW_TRUE_DI]["placement_exempt"]
        for w in D.ROWS:
            x = np.load(C.carrier_path(w, t, dyn.data))
            assert len(x) == 492000 and x.dtype == np.float32 and C.npy_sha(x) == r["carriers"][w]
        assert np.array_equal(np.load(C.carrier_path(D.ROW_TRUE_DI, t, dyn.data)), dyn.truth[t]["di"])
        lv = np.load(C.carrier_path(D.ROW_TRUE_LEVEL, t, dyn.data))
        assert not np.any(lv[:D.LEAD]) and "level" in r["beside"] and "long_term_db" in r["beside"]
    with pytest.raises(SystemExit, match="written once"):
        C.do_rows(ctx)
    with pytest.raises(SystemExit, match=D.KEY):
        C.do_plan(ctx)                                                      # the declaration not on origin/board
    dyn.declare()
    plan, psha = C.do_plan(ctx)
    assert plan["order"] == dyn.used and plan["first"] == dyn.used and plan["rows_sha256"] == rsha
    assert plan["songs"][dyn.used[0]]["model_j0"] == {"A": 2.0, "B": 2.0} and plan["budgets"]["step1"] == 200
    for step in (lambda: C.do_repro(ctx), lambda: C.do_search(ctx, D.ROW_TRUE_DI, first=2)):
        with pytest.raises(SystemExit, match=D.KEY_PREMISE):
            step()                                                          # the premise seal not on origin/board
    dyn.seal(ctx)
    with pytest.raises(SystemExit, match="reproduction"):
        C.do_search(ctx, D.ROW_TRUE_DI, first=2)                           # A6 first
    rep = C.do_repro(ctx)
    assert rep["passed"] and all(s["abs_ln"] == 0.0 for s in rep["songs"].values())
    with pytest.raises(SystemExit, match="first"):
        C.do_search(ctx, D.ROW_TRUE_DI)                                     # the rest waits for --first 2
    with pytest.raises(SystemExit, match="not scored"):
        C.do_search(ctx, D.ROW_TRUE_LEVEL, first=2)                         # the level row waits for DYNP's call
    n, refused = C.do_search(ctx, D.ROW_TRUE_DI, first=2)
    assert n > 0 and refused == []
    assert C.do_search(ctx, D.ROW_TRUE_DI) == (0, [])                       # both songs were the first two
    rec = json.loads(C.search_path(D.ROW_TRUE_DI, dyn.used[0], dyn.data).read_text())
    assert rec["row"] == D.ROW_TRUE_DI and rec["lag"] == 0 and rec["carrier_sha256"] == plan["songs"][dyn.used[0]][
        "carriers"][D.ROW_TRUE_DI]
    assert C.do_score(ctx, D.ROW_TRUE_DI) == 4
    sc = json.loads(C.score_path(D.ROW_TRUE_DI, dyn.used[0], dyn.data).read_text())
    assert sc["ln_B"] == pytest.approx(math.log(0.5)) and sc["renders"] == 2 and sc["render_path"] == B.RENDER_PATH
    runs, row = C.do_need_level(ctx)
    assert runs and row["mean"] == pytest.approx(math.log(0.5))
    with pytest.raises(SystemExit, match="dyn-true-level is not scored"):
        C.do_outcome(ctx, "premise")
    C.do_search(ctx, D.ROW_TRUE_LEVEL, first=2)
    C.do_score(ctx, D.ROW_TRUE_LEVEL)
    out, osha = C.do_outcome(ctx, "premise")
    assert out["cell"]["code"] == "DYNP-level" and set(out["rows"]) == set(D.ROWS)
    v = out["rows"][D.ROW_TRUE_DI]
    assert v["by_amp"]["right"]["songs"] == 1 and set(v["by_session"]) == {"Session0"}
    assert v["rebuild_stored"]["mean"] == 0.0 and v["fallbacks"] == [] and v["search_view"] is not None
    with pytest.raises(SystemExit, match="written once"):
        C.do_outcome(ctx, "premise")
    with pytest.raises(SystemExit, match="U3"):
        C.do_outcome(ctx, "stored")


def test_a_true_di_row_above_the_bar_ends_without_the_level_row(tmp_path, monkeypatch):
    dyn = _Dyn(tmp_path, monkeypatch, judge=2.0)                            # ln 0: brd-model's size
    ctx = dyn.ctx()
    C.do_rows(ctx)
    dyn.declare()
    C.do_plan(ctx)
    dyn.seal(ctx)
    C.do_repro(ctx)
    C.do_search(ctx, D.ROW_TRUE_DI, first=2)
    C.do_score(ctx, D.ROW_TRUE_DI)
    runs, _ = C.do_need_level(ctx)
    assert not runs
    with pytest.raises(SystemExit, match="does not call"):
        C.do_search(ctx, D.ROW_TRUE_LEVEL, first=2)
    out, _ = C.do_outcome(ctx, "premise")
    assert out["cell"]["code"] == "DYNP-no-carrier" and out["cell"]["state"]["true_level"] == D.NOT_RUN


# --- the equivalence ------------------------------------------------------------------------------------------------------------

def test_a_row_search_equals_brd_rebuilds_when_handed_its_own_carrier(dyn, tmp_path):
    np = dyn.np
    ctx = dyn.ctx()
    C.do_rows(ctx)
    dyn.declare()
    C.do_plan(ctx)
    plan = dyn.seal(ctx)
    t = dyn.used[0]
    x32 = np.load(R.carrier_path(t, dyn.data)).astype(np.float32)          # brd-rebuild's own carrier
    rec = C.run_song(ctx, t, plan, x32, tmp_path / "eq" / "search.json", tmp_path / "eq" / "start.json", {})
    want = json.loads(R.search_path(t, dyn.data).read_text())
    for f in C.COMPARE_FIELDS:
        assert rec.get(f) == want.get(f), f
    st = json.loads((tmp_path / "eq" / "start.json").read_text())
    assert st["value"] == json.loads(R.start_path(t, dyn.data).read_text())["value"]


# --- the stops ------------------------------------------------------------------------------------------------------------------

def test_a_level_check_miss_stops_before_any_carrier_is_kept(dyn, monkeypatch):
    monkeypatch.setattr(D, "LEVEL_TOL_DB", -1.0)
    ctx = dyn.ctx()
    with pytest.raises(SystemExit, match="DYNP-stopped"):
        C.do_rows(ctx)
    stop = json.loads(C.stop_path(dyn.data).read_text())
    assert stop["reason"] == D.STOP_REASONS[2] and set(stop["numbers"]) == set(dyn.used)
    assert not C.rows_path(dyn.data).exists() and not (C.proot(dyn.data) / "carriers").exists()
    with pytest.raises(SystemExit, match=D.KEY_PREMISE_STOP):
        C.do_rows(ctx)


def test_a_carrier_that_does_not_reproduce_stops(dyn):
    np = dyn.np

    def checks(x, gin):
        car, rec = dyn.checks(x, gin)
        return (None if car is None else np.asarray(car, np.float32) * np.float32(1.0001)), rec
    with pytest.raises(SystemExit, match="DYNP-stopped"):
        C.do_rows(dyn.ctx(carrier_checks=checks))
    assert json.loads(C.stop_path(dyn.data).read_text())["reason"] == D.STOP_REASONS[0]


def _level_fails(dyn):
    """A carrier check that fails every level carrier (silence in front, not brd-rebuild's own rebuild) on activity."""
    np = dyn.np
    rebuilt = [0.5 * dyn.w.stems[t] + 2e-3 for t in dyn.tags]

    def checks(x, gin):
        x = np.asarray(x)
        if not np.any(x[:D.LEAD]) and not any(np.array_equal(np.asarray(x, np.float64)[D.LEAD:], r) for r in rebuilt):
            return None, {"why": "half B under 0.8 active", "finite": True, "samples": len(x),
                          "activity": {"A": 0.9, "B": 0.7}, "placement_ms": -1.0}
        return dyn.checks(x, gin)
    return checks


def test_dropped_songs_are_counted_and_dropped_from_both_rows(dyn, monkeypatch):
    monkeypatch.setattr(D, "FALLBACK_STOP", 3)
    rows, _ = C.do_rows(dyn.ctx(carrier_checks=_level_fails(dyn)))
    assert rows["dropped"] == dyn.used and rows["counts"]["used"] == 0
    assert all(rows["songs"][t]["dropped"] == [D.ROW_TRUE_LEVEL] for t in dyn.used)
    assert not any(C.carrier_path(w, t, dyn.data).exists() for w in D.ROWS for t in dyn.used)


def test_dropped_songs_stop_at_the_fallback_stop(dyn, monkeypatch):
    monkeypatch.setattr(D, "FALLBACK_STOP", 2)
    with pytest.raises(SystemExit, match="DYNP-stopped"):
        C.do_rows(dyn.ctx(carrier_checks=_level_fails(dyn)))
    assert json.loads(C.stop_path(dyn.data).read_text())["reason"] == D.STOP_REASONS[1]


def test_the_true_di_is_exempt_from_placement_only():
    np = pytest.importorskip("numpy")
    di = np.ones(492000, np.float32)

    def placed(x, gin):
        return None, {"why": "placed -4.0 ms off, outside +-2 ms", "finite": True, "samples": 492000,
                      "activity": {"A": 1.0, "B": 1.0}, "placement_ms": -4.0}

    def quiet(x, gin):
        return None, {"why": "half A under 0.8 active", "finite": True, "samples": 492000,
                      "activity": {"A": 0.5, "B": 1.0}, "placement_ms": -4.0}
    ctx = C.Ctx(data="/made/up", guard=False, carrier_checks=placed, measure=lambda x: 2 * np.asarray(x))
    car, chk, ex = C.true_di_carrier(ctx, di, di)
    assert ex and car is not None and float(car[0]) == 2.0 and chk["placement_ms"] == -4.0
    ctx = C.Ctx(data="/made/up", guard=False, carrier_checks=quiet, measure=lambda x: x)
    car, chk, ex = C.true_di_carrier(ctx, di, di)
    assert car is None and not ex


def test_a_start_reference_that_does_not_reproduce_stops(dyn):
    ctx = dyn.ctx()
    C.do_rows(ctx)
    dyn.declare()
    C.do_plan(ctx)
    dyn.seal(ctx)
    p = R.start_path(dyn.used[0], dyn.data)
    rec = json.loads(p.read_text())
    p.write_text(json.dumps({**rec, "value": rec["value"] * 1.05}))       # beyond the 0.0194 floor
    with pytest.raises(SystemExit, match="DYNP-stopped"):
        C.do_repro(ctx)
    stop = json.loads(C.stop_path(dyn.data).read_text())
    assert stop["reason"] == D.STOP_REASONS[3] and dyn.used[0] in stop["numbers"]["bad"]
    with pytest.raises(SystemExit, match=D.KEY_PREMISE_STOP):
        C.do_search(ctx, D.ROW_TRUE_DI, first=2)
    out, _ = C.do_outcome(ctx, "premise")
    assert out["cell"]["code"] == "DYNP-stopped"


def test_a_missing_stored_start_is_a_failed_reproduction(dyn):
    ctx = dyn.ctx()
    C.do_rows(ctx)
    dyn.declare()
    C.do_plan(ctx)
    dyn.seal(ctx)
    p = R.start_path(dyn.used[1], dyn.data)
    p.rename(p.with_suffix(".aside"))
    with pytest.raises(SystemExit, match="DYNP-stopped"):
        C.do_repro(ctx)
    assert "skipped" in json.loads(C.stop_path(dyn.data).read_text())["numbers"]["bad"][dyn.used[1]]


def test_a_first_two_lag_beyond_96_samples_stops(dyn, monkeypatch):
    import analysis.aligned as AL

    ctx = dyn.ctx()
    C.do_rows(ctx)
    dyn.declare()
    C.do_plan(ctx)
    dyn.seal(ctx)
    C.do_repro(ctx)
    monkeypatch.setattr(AL, "estimate_lag", lambda rec, renders, **k: 120)
    with pytest.raises(SystemExit, match="DYNP-stopped"):
        C.do_search(ctx, D.ROW_TRUE_DI, first=2)
    assert json.loads(C.stop_path(dyn.data).read_text())["reason"] == D.STOP_REASONS[4]


def test_a_refused_song_scores_ln_zero_with_no_render(dyn, monkeypatch):
    ctx = dyn.ctx()
    C.do_rows(ctx)
    dyn.declare()
    C.do_plan(ctx)
    plan = dyn.seal(ctx)
    C.do_repro(ctx)
    from learn import board_search_run as BSR

    monkeypatch.setattr(BSR, "choose_start", lambda settings, amp: (None, None, ["made-up change"]))
    C.do_search(ctx, D.ROW_TRUE_DI, first=2)
    assert C.do_score(ctx, D.ROW_TRUE_DI) == 0
    sc = json.loads(C.score_path(D.ROW_TRUE_DI, plan["first"][0], dyn.data).read_text())
    assert sc["ln_B"] == 0.0 and sc["fallback"] == RB.FALLBACK_REASONS[1] and sc["renders"] == 0


# --- the code review's amendments ----------------------------------------------------------------------------------------------

def _through_repro(dyn):
    ctx = dyn.ctx()
    C.do_rows(ctx)
    dyn.declare()
    C.do_plan(ctx)
    plan = dyn.seal(ctx)
    C.do_repro(ctx)
    return ctx, plan


def test_the_plan_needs_the_amendment_too(dyn):
    ctx = dyn.ctx()
    C.do_rows(ctx)
    dyn.w.ledger[D.KEY] = D.declaration(v1=True)
    with pytest.raises(SystemExit, match=D.KEY_AMEND):
        C.do_plan(ctx)
    dyn.w.ledger[D.KEY_AMEND] = {**D.declaration(), "premise": {}}
    with pytest.raises(SystemExit, match="not the code's declaration"):
        C.do_plan(ctx)


def test_rows_hold_the_raw_di_carrier_and_the_figures_beside(dyn):
    np = dyn.np
    rows, _ = C.do_rows(dyn.ctx())
    for t in dyn.used:
        r = rows["songs"][t]
        raw = np.load(C.carrier_path(D.ROW_RAW_DI, t, dyn.data))
        assert np.allclose(raw, 0.5 * dyn.truth[t]["di"]) and r["checks"][D.ROW_RAW_DI]["placement_exempt"]
        assert r["carriers"][D.ROW_RAW_DI] == C.npy_sha(raw) and r["checks"][D.ROW_RAW_DI]["why"] is None
        b = r["beside"]
        assert set(b["oracle_gain"]) == {"min_db", "max_db", "largest_step_db"}
        assert b["oracle_gain"]["min_db"] <= b["oracle_gain"]["max_db"]
        for k in ("raw_cprime_vs_stored_carrier", "true_di_carrier_vs_raw_di"):
            assert {"quiet_db", "loud_db", "crest_db", "correlation", "bands_db"} <= set(b[k]), k
        assert b["true_di_carrier_vs_raw_di"]["correlation"] == pytest.approx(1.0)   # the stub levels nothing
    dyn.declare()
    plan, _ = C.do_plan(dyn.ctx())
    assert plan["rows_order"] == {D.ROW_TRUE_DI: dyn.used, D.ROW_TRUE_LEVEL: dyn.used, D.ROW_RAW_DI: dyn.used}
    assert all(plan["songs"][t]["model_j0_x"] is None for t in dyn.used)     # no x-parity.json in the made-up world


def test_the_raw_di_row_runs_only_on_the_users_yes(dyn):
    ctx, plan = _through_repro(dyn)
    for step in (lambda: C.do_search(ctx, D.ROW_RAW_DI, first=2), lambda: C.do_score(ctx, D.ROW_RAW_DI),
                 lambda: C.do_outcome(ctx, "raw")):
        with pytest.raises(SystemExit, match=D.KEY_RAW_DI):
            step()
    dyn.w.ledger[D.KEY_RAW_DI] = {"yes": "made up"}
    C.do_search(ctx, D.ROW_RAW_DI, first=2)
    assert C.do_score(ctx, D.ROW_RAW_DI) == 4
    out, _ = C.do_outcome(ctx, "raw")
    assert out["row"]["all"]["songs"] == 2 and out["phase"] == "raw"


def test_records_carry_the_render_path_and_a_mismatch_refuses(dyn, monkeypatch):
    ctx, plan = _through_repro(dyn)
    C.do_search(ctx, D.ROW_TRUE_DI, first=2)
    t = dyn.used[0]
    for p in (C.start_path(D.ROW_TRUE_DI, t, dyn.data), C.search_path(D.ROW_TRUE_DI, t, dyn.data),
              C.repro_start_path(t, dyn.data)):
        assert json.loads(p.read_text())["render_path"] == B.RENDER_PATH
    monkeypatch.setattr(B, "RENDER_PATH", "made-up-path")
    for step in (lambda: C.do_search(ctx, D.ROW_TRUE_DI), lambda: C.do_score(ctx, D.ROW_TRUE_DI)):
        with pytest.raises(SystemExit, match="render path"):
            step()


def test_the_outcome_refuses_a_planted_mixed_render_path(dyn):
    ctx, plan = _through_repro(dyn)
    C.do_search(ctx, D.ROW_TRUE_DI, first=2)
    C.do_score(ctx, D.ROW_TRUE_DI)
    p = C.score_path(D.ROW_TRUE_DI, dyn.used[1], dyn.data)
    p.write_text(json.dumps({**json.loads(p.read_text()), "render_path": "made-up-path"}))
    with pytest.raises(SystemExit, match="mixes render paths"):
        C.do_outcome(ctx, "premise")
    assert not C.outcome_path(dyn.data).exists()


def test_a_score_with_no_finite_j0_stops(dyn):
    ctx, plan = _through_repro(dyn)
    C.do_search(ctx, D.ROW_TRUE_DI, first=2)
    dyn.judge = math.inf
    with pytest.raises(SystemExit, match="DYNP-stopped"):
        C.do_score(ctx, D.ROW_TRUE_DI)
    stop = json.loads(C.stop_path(dyn.data).read_text())
    assert stop["reason"] == D.STOP_REASONS[5] and stop["numbers"]["tag"] == dyn.used[0]


def test_the_ruleflip_check_renders_twelve_a_song_after_its_seals(dyn, monkeypatch):
    np = dyn.np
    ctx, plan = _through_repro(dyn)
    C.do_search(ctx, D.ROW_TRUE_DI, first=2)
    seen = []
    real = B.render_preset

    def spy(di, doc):
        seen.append((C.npy_sha(np.asarray(di, np.float32)), doc["select"]))
        return real(di, doc)
    monkeypatch.setattr(B, "render_preset", spy)
    with pytest.raises(SystemExit, match=D.KEY_PREMISE_OUT):
        C.do_ruleflip(ctx)
    dyn.w.ledger[D.KEY_PREMISE_OUT] = {"code": "DYNP-carrier-only"}
    with pytest.raises(SystemExit, match=D.KEY_RULEFLIP):
        C.do_ruleflip(ctx)
    dyn.w.ledger[D.KEY_RULEFLIP] = D.ruleflip_declaration()
    with pytest.raises(SystemExit, match="written once|missing"):
        C.do_ruleflip_outcome(ctx)
    assert C.do_ruleflip(ctx) == 12 * len(dyn.used) and len(seen) == 6 * len(dyn.used)
    want = {plan["songs"][t]["carriers"][w] for t in dyn.used for w in (D.ROW_TRUE_DI, D.ROW_RAW_DI)}
    assert {s for s, _ in seen} == want                                   # only the two declared carriers
    rec = json.loads(C.ruleflip_path(dyn.used[0], dyn.data).read_text())
    assert set(rec["j0_stem"]) == set(D.RF_PRESETS) and rec["render_path"] == B.RENDER_PATH and rec["renders"] == 12
    assert C.do_ruleflip(ctx) == 0                                        # written once, resumable
    out, _ = C.do_ruleflip_outcome(ctx)
    assert out["cell"]["code"] == "DYNR-none" and out["renders"] == 12 * len(dyn.used)   # the stub judge: d = 0
    assert out["deciding"] == [dyn.used[0]]                               # the right-amp song on the main session
    with pytest.raises(SystemExit, match="written once"):
        C.do_ruleflip_outcome(ctx)


def test_the_ruleflip_outcome_refuses_a_planted_mixed_render_path(dyn):
    ctx, plan = _through_repro(dyn)
    C.do_search(ctx, D.ROW_TRUE_DI, first=2)
    dyn.w.ledger[D.KEY_PREMISE_OUT] = {"code": "DYNP-carrier-only"}
    dyn.w.ledger[D.KEY_RULEFLIP] = D.ruleflip_declaration()
    C.do_ruleflip(ctx)
    p = C.ruleflip_path(dyn.used[1], dyn.data)
    p.write_text(json.dumps({**json.loads(p.read_text()), "render_path": "made-up-path"}))
    with pytest.raises(SystemExit, match="mixes render paths"):
        C.do_ruleflip_outcome(ctx)


def test_a_row_view_never_leaves_a_song_out_unseen(dyn):
    ctx, plan = _through_repro(dyn)
    C.do_search(ctx, D.ROW_TRUE_DI, first=2)
    C.do_score(ctx, D.ROW_TRUE_DI)
    p = C.score_path(D.ROW_TRUE_DI, dyn.used[1], dyn.data)
    p.write_text(json.dumps({**json.loads(p.read_text()), "ln_B": None}))
    with pytest.raises(SystemExit, match="no finite ln"):
        C.row_view(ctx, D.ROW_TRUE_DI, plan)


# --- the deployable row dyn-cprime-lufs (phase_board_dyn_cprime_lufs) --------------------------------------------------------------

def test_the_levelling_is_a_parameter_and_rule_equals_the_boards_carrier_check(monkeypatch):
    np = pytest.importorskip("numpy")
    from learn import board_build as BB
    from learn import song_bank as SB

    monkeypatch.setattr(SB, "measure", lambda x: 0.25 * np.asarray(x, np.float64))     # stands in for the levelling
    rng = np.random.default_rng(11)
    body = rng.standard_normal(480000) * np.repeat(rng.uniform(0.3, 1.0, 1000), 480)
    x, gin = np.concatenate([np.zeros(D.LEAD), body]), np.concatenate([np.zeros(D.LEAD), body])
    ctx = C.Ctx(data="/made/up", guard=False, lufs=lambda v: 2.0 * np.asarray(v))
    car, rec = C.checked_carrier(ctx, x, gin, "rule")
    want, wrec = BB.carrier_checks(x, gin, placement="envelope")          # this check's reading, as sealed
    assert np.array_equal(car, want) and {k: rec[k] for k in wrec} == wrec and rec["levelling"] == "rule"
    car, rec = C.checked_carrier(ctx, x, gin, "lufs")
    assert np.allclose(car, 2.0 * x) and rec["why"] is None and rec["placement_ms"] == 0.0
    lag = np.concatenate([np.zeros(D.LEAD + 480), body[:-480]])          # 10 ms late: the placement check still holds
    car, rec = C.checked_carrier(ctx, lag, gin, "lufs")
    assert car is None and "placed" in rec["why"]
    with pytest.raises(SystemExit, match="no levelling"):
        C.checked_carrier(ctx, x, gin, "made-up")
    assert set(D.LEVELLINGS) == set(C.LEVEL_STEPS) and D.CPRIME_LEVELLING == "lufs"


def test_the_deployable_row_on_its_own_sealed_plan(dyn):
    np = dyn.np
    ctx, base = _through_repro(dyn)
    rows, rsha = C.do_cprime_rows(ctx)
    assert rows["dropped"] == [] and rows["parent_plan_sha256"] == base["sha256"]
    for t in dyn.used:
        car = np.load(C.carrier_path(D.ROW_CPRIME_LUFS, t, dyn.data))
        stored = np.load(R.di_path(t, dyn.data))
        assert np.allclose(car[D.LEAD:], 0.5 * stored) and not np.any(car[:D.LEAD])   # C′'s stored DI, LUFS only
        assert rows["songs"][t]["check"]["levelling"] == "lufs" and rows["songs"][t]["check"]["why"] is None
    with pytest.raises(SystemExit, match=D.KEY_CPRIME):
        C.do_cprime_plan(ctx)
    dyn.w.ledger[D.KEY_CPRIME] = D.cprime_declaration()
    plan, psha = C.do_cprime_plan(ctx)
    assert plan["order"] == dyn.used and plan["rows_order"] == {D.ROW_CPRIME_LUFS: dyn.used}
    assert plan["parent_plan_sha256"] == base["sha256"] and plan["songs"][dyn.used[0]]["model_j0"] == {"A": 2.0, "B": 2.0}
    with pytest.raises(SystemExit, match=D.KEY_CPRIME_PLAN):
        C.do_search(ctx, D.ROW_CPRIME_LUFS, first=2)
    dyn.w.ledger[D.KEY_CPRIME_PLAN] = {"sha256": psha, "rows_sha256": rsha}
    assert "runs only on its own plan" in C.row_refusal(ctx, D.ROW_CPRIME_LUFS, base)
    assert "not dyn-true-di" in C.row_refusal(ctx, D.ROW_TRUE_DI, C.require_plan_seal(ctx, D.ROW_CPRIME_LUFS))
    n, refused = C.do_search(ctx, D.ROW_CPRIME_LUFS, first=2)
    assert n > 0 and refused == []
    rec = json.loads(C.search_path(D.ROW_CPRIME_LUFS, dyn.used[0], dyn.data).read_text())
    assert rec["plan_sha256"] == psha and rec["row"] == D.ROW_CPRIME_LUFS
    assert C.do_score(ctx, D.ROW_CPRIME_LUFS) == 4
    out, _ = C.do_outcome(ctx, "cprime")
    assert out["cell"]["code"] == "DYNC-candidate" and out["row"]["all"]["mean"] == pytest.approx(math.log(0.5))
    assert out["row"]["rebuild_stored"] is not None and out["plan_sha256"] == psha
    with pytest.raises(SystemExit, match="written once"):
        C.do_outcome(ctx, "cprime")


def test_a_deployable_row_stop_leaves_p1_alone(dyn, monkeypatch):
    import analysis.aligned as AL

    ctx, base = _through_repro(dyn)
    _, rsha = C.do_cprime_rows(ctx)
    dyn.w.ledger[D.KEY_CPRIME] = D.cprime_declaration()
    _, psha = C.do_cprime_plan(ctx)
    dyn.w.ledger[D.KEY_CPRIME_PLAN] = {"sha256": psha, "rows_sha256": rsha}
    monkeypatch.setattr(AL, "estimate_lag", lambda rec, renders, **k: 120)
    with pytest.raises(SystemExit, match="DYNC-stopped"):
        C.do_search(ctx, D.ROW_CPRIME_LUFS, first=2)
    assert C.cprime_stop_path(dyn.data).exists() and not C.stop_path(dyn.data).exists()
    with pytest.raises(SystemExit, match=D.KEY_CPRIME):
        C.do_search(ctx, D.ROW_CPRIME_LUFS)
    monkeypatch.setattr(AL, "estimate_lag", lambda rec, renders, **k: 7)
    n, _ = C.do_search(ctx, D.ROW_TRUE_DI, first=2)                     # P1's rows are untouched by that stop
    assert n > 0


def test_the_amendment_adds_a_song_p1_dropped_and_reads_the_cell_on_every_song(dyn):
    np = dyn.np
    t0, t2 = dyn.used
    rebuilt = {t: 0.5 * dyn.w.stems[t] + 2e-3 for t in dyn.tags}

    def checks(x, gin):                                    # P1's level carrier fails for t2 only (as 3655ef's did)
        x = np.asarray(x)
        body = np.asarray(x, np.float64)[D.LEAD:]
        if not np.any(x[:D.LEAD]) and not any(np.array_equal(body, r) for r in rebuilt.values()):
            near = max(dyn.tags, key=lambda t: abs(np.corrcoef(body, dyn.w.stems[t])[0, 1]))
            if near == t2:
                return None, {"why": "half B under 0.8 active", "finite": True, "samples": len(x),
                              "activity": {"A": 0.9, "B": 0.7}, "placement_ms": -1.0}
        return dyn.checks(x, gin)
    ctx = dyn.ctx(carrier_checks=checks)
    rows, _ = C.do_rows(ctx)
    assert rows["dropped"] == [t2]
    dyn.declare()
    C.do_plan(ctx)
    dyn.seal(ctx)
    C.do_repro(ctx)
    _, rsha = C.do_cprime_rows(ctx)
    dyn.w.ledger[D.KEY_CPRIME] = D.cprime_declaration()
    _, psha = C.do_cprime_plan(ctx)
    dyn.w.ledger[D.KEY_CPRIME_PLAN] = {"sha256": psha, "rows_sha256": rsha}
    C.do_search(ctx, D.ROW_CPRIME_LUFS, first=2)
    C.do_score(ctx, D.ROW_CPRIME_LUFS)
    with pytest.raises(SystemExit, match=D.KEY_CPRIME_AMEND):
        C.do_cprime_add_rows(ctx)
    dyn.w.ledger[D.KEY_CPRIME_AMEND] = D.cprime_amend_declaration()
    add, asha = C.do_cprime_add_rows(ctx)
    assert add["added"] == [t2] and add["fallbacks"] == [] and add["order"] == [t0, t2]
    car = np.load(C.carrier_path(D.ROW_CPRIME_LUFS, t2, dyn.data))
    assert np.allclose(car[D.LEAD:], 0.5 * np.load(R.di_path(t2, dyn.data)))
    ap, apsha = C.do_cprime_add_plan(ctx)
    assert ap["order"] == [t2] and ap["seal_key"] == D.KEY_CPRIME_ADD_PLAN and ap["parent_plan_sha256"]
    with pytest.raises(SystemExit, match=D.KEY_CPRIME_ADD_PLAN):
        C.do_search(ctx, D.ROW_CPRIME_LUFS, first=2, ext="cprime-add")
    dyn.w.ledger[D.KEY_CPRIME_ADD_PLAN] = {"sha256": apsha, "rows_sha256": asha}
    n, refused = C.do_search(ctx, D.ROW_CPRIME_LUFS, first=2, ext="cprime-add")
    assert n > 0 and refused == []
    assert C.do_search(ctx, D.ROW_CPRIME_LUFS, ext="cprime-add") == (0, [])
    assert C.do_score(ctx, D.ROW_CPRIME_LUFS, ext="cprime-add") == 2
    rec = json.loads(C.score_path(D.ROW_CPRIME_LUFS, t2, dyn.data).read_text())
    assert rec["plan_sha256"] == apsha
    out, _ = C.do_cprime14_outcome(ctx)
    assert out["cell"]["code"] == "DYNC-candidate" and out["rows"]["all14"]["songs"] == 2
    assert out["rows"]["without_added_13"]["songs"] == 1 and out["added"] == [t2]
    assert out["songs"][t2]["plan"] == "cprime-add" and out["songs"][t0]["plan"] == "cprime"
    with pytest.raises(SystemExit, match="written once"):
        C.do_cprime14_outcome(ctx)
