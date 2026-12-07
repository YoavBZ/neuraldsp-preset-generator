"""brd-stemfit-lufs's Phase A runner (`learn/board_stemfit_check.py`, unit U1): on brd-rebuild-2's made-up run world
(its run test's two roots: 4 clean songs, brd-rebuild-2 sealed through its entries), with brd-rebuild's sealed plan,
entry, carriers and start references added on both roots, the truth and the levelling steps injected and a stub judge:
the rows (A1's start_fold0 kind, the rule's bit-exact reproduction of brd-rebuild-2's stored carriers, the preview and
the carrier fallbacks), the plan and its seals, A6's start reference, the searches (the first two, the rerun, a refusal
left after it), the scores (each distinct preset once, on one render path), the cell and the rows beside (A4); the
search path with every truth reader patched to raise; and that no module imports this one. On real data (not skipped
where numpy is): the preview reproduces (17 of 19; the two named songs fail activity), levelling "rule" gives
brd-rebuild-2's stored carriers bit-exact, A1 holds on all 19, and the stored rule row beside is +0.081 / +0.098.
Test keys are plainly made up; numpy behind importorskip."""

import hashlib
import json
import math
import os
import pathlib
import re

import pytest

from learn import board as B
from learn import board_dyn as D
from learn import board_dyn_check as DC
from learn import board_rebuild as RB
from learn import board_rebuild2 as R2
from learn import board_rebuild2_run as P2
from learn import board_retrain as BT
from learn import board_retrain_run as M
from learn import board_search_run as BSR
from learn import board_stemfit as SF
from learn import board_stemfit_check as C

REPO = pathlib.Path(__file__).resolve().parents[1]


def test_the_module_imports_no_numpy_or_torch_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board_stemfit_check; print('numpy' in sys.modules, 'torch' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


def test_no_module_imports_this_truth_reader():
    pat = re.compile(r"import\s+board_stemfit_check|from\s+learn\.board_stemfit_check|"
                     r"learn\.board_stemfit_check\s+import|board_stemfit_check\s+as\s")
    hits = [p.name for p in (REPO / "learn").glob("*.py")
            if p.name != "board_stemfit_check.py" and pat.search(p.read_text())]
    assert hits == []


# --- the made-up world ---------------------------------------------------------------------------------------------------------

class _SFL:
    """brd-rebuild-2's run-test world (tests/test_board_retrain_run.World) through its entries, plus what the cell
    reads: D0's leak table with folds, both roots' draws, brd-rebuild's sealed plan, entry (one fallback to brd-model's
    preset, one flagged song), October carriers and start references, the stored scores (J0 2.0), the truth controls,
    the truth. The clean songs: board b0 (searched), b2 (searched), screen s0 (brd-rebuild's fallback), s2 (flagged
    by brd-rebuild; its sfl-clean carrier fails activity: the preview's one failure)."""

    def __init__(self, tmp, monkeypatch, row_j0=0.5):
        np = pytest.importorskip("numpy")
        import analysis.aligned as AL

        from learn import note_replay as NR
        from tests.test_board_retrain_run import World, small_budgets

        monkeypatch.setattr(NR, "half_distance", lambda ref, y, di, lag, half: 1.0 + float(np.mean(np.abs(y))))
        monkeypatch.setattr(AL, "estimate_lag", lambda rec, renders, **k: 7)
        small_budgets(monkeypatch)
        self.np, self.mp, self.data = np, monkeypatch, tmp
        self.w = w = World(tmp, monkeypatch)
        d0 = tmp / RB.D0_DIR / "leak.json"
        self.leak = json.loads(d0.read_text())
        for r in self.leak:
            r["folds_clean_di_and_session"] = [0, 1, 2, 3]
        self.write_leak()
        b0, b1, b2 = w.btags
        s0, s1, s2 = w.stags
        self.clean = [b0, b2, s0, s2]
        self.fail = {s2}                       # the preview's failure (the levelling steps zero its half A)
        tt = np.arange(480000) / 48000          # s2's stem is b2's in the World (both 190 Hz): give it its own
        stem = (0.3 * np.sin(2 * np.pi * 230 * tt)).astype(np.float32)
        np.savez(P2.window_path(s2, w.sroot), mix=stem * 1.5, stem=stem, sep_mix=stem)
        w.stems[s2] = np.asarray(stem, np.float64)
        w.fail = {s2}                          # brd-rebuild-2's carrier failed there too (its rule is the same)
        w.through_answers(w.ctx())
        from learn import scratch_codec as SC

        monkeypatch.setattr(SC, "envelope_lag_ms", lambda a, b: 0.0)   # placement: the made-up sines are periodic
        self.extra = set()                     # songs failing the LUFS step only (beyond the preview)
        self.scale = 1.0                       # the rule's levelling factor (1.0 reproduces brd-rebuild-2's carriers)
        monkeypatch.setattr(SF, "SONG_COUNTS", {"songs": 4, "by_root": {"board": 2, "screen": 2},
                                                "by_net": {BT.NET_NO1: 2, BT.NET_NO24: 2}})
        monkeypatch.setattr(SF, "PREVIEW", {"passes": 3, "fails": (s2,), "kind": "activity", "source": "made up"})
        led = w.ledger
        roots = {"board": w.root, "screen": w.sroot}
        (w.root / "draw.json").write_text(json.dumps({"songs": [
            {"tag": t, "cls": c["class"], "lender": {"session": f"made/up/Session{i}"}}
            for i, (t, c) in enumerate((s["tag"], s) for s in w.board["songs"])]}))
        model = {wh: B.load_entry(B.MODEL, r)[2] for wh, r in roots.items()}
        self.rebuild_docs = {}
        status = {b0: "searched", b2: "searched", s0: "fallback", s2: "flagged", b1: "searched", s1: "searched"}
        for wh, r in roots.items():
            tags = w.btags if wh == "board" else w.stags
            docs = {t: (model[wh][t] if status[t] == "fallback" else
                        B.preset_doc(2, {"made-up/knob": str(0.1 + 0.1 * i), "made-up/root": wh}))
                    for i, t in enumerate(tags)}
            self.rebuild_docs.update(docs)
            ed = B.entry_dir(B.REBUILD, r)
            if ed.exists():                    # the World wrote the screen's: set it aside (renamed), write this one
                ed.rename(ed.with_name(ed.name + "-made-up-aside"))
            e, _ = B.write_entry(RB.REBUILD, docs, "made-up", w.commit, "built", True,
                                 w.board if wh == "board" else self._sboard(), r, rebuilds_di=RB.RECIPE)
            e["fallbacks"] = {t: {"fallback": "start"} for t in tags if status[t] == "fallback"}
            e["flagged"] = {t: "made up" for t in tags if status[t] == "flagged"}
            e["folds"] = {t: (0 if i == 0 else 2) for i, t in enumerate(tags)}
            B.entry_json(B.REBUILD, r).write_text(json.dumps(e, indent=1) + "\n")
            esha = B.file_sha(B.entry_json(B.REBUILD, r))
            if wh == "board":
                led[RB.KEY_ENTRY] = {"sha256": esha}
            else:
                led[R2.KEY2_ENTRY] = {**led[R2.KEY2_ENTRY], "rebuild": {"presets_sha256": e["presets_sha256"],
                                                                        "sha256": esha}}
            rplan = json.loads((BT.run_root(w.root) / "plan.json").read_text())
            songs = {}
            for t in tags:
                pr = rplan["songs"][t]
                car = None
                if status[t] != "fallback":
                    x = (0.4 * np.asarray(w.stems[t], np.float64)).astype(np.float32)
                    x32 = np.concatenate([np.zeros(D.LEAD, np.float32), x])
                    p = r / RB.REBUILD_DIR / "carriers" / f"{t}.npy"
                    p.parent.mkdir(parents=True, exist_ok=True)
                    np.save(p, x32)
                    car = {"sha256": DC.npy_sha(x32)}
                songs[t] = {"cls": pr["cls"], "amp": pr["amp"], "select": pr["select"],
                            "start_sha256": pr["start_sha256"], "stem_sha256": pr["stem_sha256"], "carrier": car}
            pp = r / RB.REBUILD_DIR / "plan.json"
            pp.write_text(json.dumps({"songs": songs}))
            led[RB.KEY_PLAN if wh == "board" else R2.KEY2_PLAN] = {"sha256": B.file_sha(pp)}
            for name in (B.MODEL, B.REBUILD, B.REBUILD2):
                B.score_json(name, r).write_text(json.dumps({"songs": {t: {"j0_by_half": {"A": 2.0, "B": 2.0}}
                                                                       for t in tags}}))
            for t in tags:
                B.control_path(t, r).parent.mkdir(parents=True, exist_ok=True)
                B.control_path(t, r).write_text(json.dumps({"passed": True}))
        self.status, self.roots = status, roots
        self.stored_starts()
        rng = np.random.default_rng(5)
        self.truth = {t: {"di": np.concatenate([0.01 * rng.standard_normal(D.LEAD),
                                                w.stems[t] * np.linspace(0.2, 1.0, len(w.stems[t]))]).astype(np.float32),
                          "truth": w.stems[t], "truth_preset": {"amp": "ac20"}} for t in w.tags}
        self.row_j0 = row_j0
        self.known = {hashlib.sha256(B.preset_bytes(d)).hexdigest() for d in self.rebuild_docs.values()}
        self.known |= {hashlib.sha256(B.preset_bytes(d)).hexdigest() for m in model.values() for d in m.values()}
        self.rendered = []

        def render_preset(di, doc):
            s = hashlib.sha256(B.preset_bytes(doc)).hexdigest()
            self.rendered.append(s)
            return np.array([1.0 if s in self.known else 0.0]), 0.0

        monkeypatch.setattr(B, "render_preset", render_preset)
        monkeypatch.setattr(B, "judge_truth", lambda truth, y, di: {h: (1.0 if y[0] else self.row_j0) for h in "AB"})
        monkeypatch.setattr(B, "knob_record", lambda doc, tp: {"same_amp": True})

    def _sboard(self):
        draw = json.loads((self.w.sroot / "draw.json").read_text())
        return P2.screen_board({s["tag"]: s for s in draw["songs"]})

    def write_leak(self):
        p = self.data / RB.D0_DIR / "leak.json"
        p.write_text(json.dumps(self.leak))
        self.mp.setattr(RB, "D0_HASHES", {**RB.D0_HASHES, "leak.json": B.file_sha(p)})

    def stored_starts(self):
        """brd-rebuild's stored start references (its runs/<tag>/start.json), made by the same function A6 reruns."""
        np = self.np
        ctx = self.ctx()
        for wh, r in self.roots.items():
            pp = r / RB.REBUILD_DIR / "plan.json"
            psha, songs = B.file_sha(pp), json.loads(pp.read_text())["songs"]
            for t, sr in songs.items():
                if sr["carrier"] is None:
                    continue
                plan = {"sha256": psha, "songs": {t: {**sr, "root": wh}}}
                part, ref, sdoc, stem = DC.song_inputs(ctx, t, plan)
                form, start, _ = BSR.choose_start(sdoc["settings"], part["amp"])
                x32 = np.load(r / RB.REBUILD_DIR / "carriers" / f"{t}.npy")
                judge = BSR.j0_judge(x32, ref, RB.LAG, B.SEARCH_HALF)
                DC.start_reference(ctx, t, plan, part, x32, judge, start, stem, r / RB.REBUILD_DIR / "runs" / t /
                                   "start.json")

    def tag_of(self, body):
        """The song whose stored stemfit DI (float32 on disk) the body is, at any level."""
        np, w = self.np, self.w
        body = np.asarray(body, np.float64)
        for t in w.tags:
            for o in w.offset.values():
                ref = np.asarray((0.5 * w.stems[t] + o).astype(np.float32), np.float64)
                k = float(np.dot(body, ref) / np.dot(ref, ref))
                if k and np.allclose(body, k * ref, atol=1e-6):
                    return t
        return None

    def _zero_a(self, v, fail):
        np = self.np
        v = np.asarray(v, np.float64)
        if self.tag_of(v[D.LEAD:]) in fail:
            v = v.copy()
            v[D.LEAD:D.LEAD + 240000] = 0.0
        return v

    def ctx(self, logs=None):
        w = self.w
        return C.Ctx(data=self.data, ledger=w.ledger, new_renderer=w.ctx().new_renderer, lists=w.ctx()._lists,
                     commit=w.commit, load_board=lambda: w.board,
                     log=(logs.append if logs is not None else lambda m: None), guard=False,
                     measure=lambda x: self.scale * self._zero_a(x, self.fail),
                     lufs=lambda x: 0.5 * self._zero_a(x, self.fail | self.extra),
                     parts=lambda t, which: self.truth[t])

    def declare(self):
        self.w.ledger[SF.KEY] = SF.declaration()

    def seal(self):
        self.w.ledger[SF.KEY_PLAN] = {"sha256": B.file_sha(C.plan_path(self.data)),
                                      "rows_sha256": B.file_sha(C.rows_path(self.data))}

    def through_plan(self):
        ctx = self.ctx()
        C.do_rows(ctx)
        self.declare()
        plan, _ = C.do_plan(ctx)
        self.seal()
        return ctx, C.require_plan_seal(ctx)


@pytest.fixture
def sfl(tmp_path, monkeypatch):
    return _SFL(tmp_path, monkeypatch)


# --- the whole path ----------------------------------------------------------------------------------------------------------------

def test_the_whole_cell_to_sfl_candidate(sfl):
    np = sfl.np
    b0, b2, s0, s2 = sfl.clean
    logs = []
    ctx = sfl.ctx(logs)
    rows, rsha = C.do_rows(ctx)
    assert rows["order"] == sfl.clean and rows["fails"] == [s2] and rows["extra_fails"] == []
    assert rows["preview"]["reproduced"] and rows["counts"]["passes"] == 3
    assert any("leak table" in m for m in logs)
    for t in (b0, b2, s0):
        x = np.load(C.carrier_path(t, sfl.data))
        stored = np.load(M.di_path(t, sfl.roots[rows["songs"][t]["root"]]))
        assert x.dtype == np.float32 and len(x) == 492000 and not np.any(x[:D.LEAD])
        assert np.allclose(x[D.LEAD:], 0.5 * stored) and rows["songs"][t]["checks"]["lufs"]["why"] is None
        assert rows["songs"][t]["start_fold0"] and rows["songs"][t]["fallback"] is None
        assert set(rows["songs"][t]["beside"]["distance"]) >= {SF.ROW, "stemfit_rule"}
    assert not C.carrier_path(s2, sfl.data).exists() and rows["songs"][s2]["checks"]["lufs"]["kind"] == "activity"
    assert rows["songs"][s2]["fallback"].startswith("the carrier failed")
    assert rows["songs"][s0]["rebuild"]["status"] == "fallback" and rows["songs"][s2]["rebuild"]["status"] == "flagged"
    assert rows["songs"][b0]["net"] == BT.NET_NO1 and rows["songs"][b2]["net"] == BT.NET_NO24
    with pytest.raises(SystemExit, match="written once"):
        C.do_rows(ctx)
    with pytest.raises(SystemExit, match=SF.KEY):
        C.do_plan(ctx)                                                     # the declaration not on origin/board
    sfl.declare()
    plan, psha = C.do_plan(ctx)
    assert plan["order"] == sfl.clean and plan["searched"] == [b0, b2, s0] and plan["first"] == [b0, b2]
    assert plan["deciding"] == [b0, b2, s0] and plan["both_searched"] == [b0, b2]
    assert plan["songs"][s0]["rebuild_preset_sha256"] == plan["songs"][s0]["start_sha256"]   # its fallback
    assert plan["budgets"] == {"step1": 200, "rooms": 16, "mics_eq": 48} and plan["lag"] == 0
    assert plan["render_path"] == B.RENDER_PATH and plan["rows_sha256"] == rsha
    for step in (lambda: C.do_repro(ctx), lambda: C.do_search(ctx, first=2), lambda: C.do_score(ctx),
                 lambda: C.do_outcome(ctx)):
        with pytest.raises(SystemExit, match=SF.KEY_PLAN):
            step()                                                         # the plan's seal first
    sfl.seal()
    with pytest.raises(SystemExit, match="reproduction"):
        C.do_search(ctx, first=2)                                          # A6 first
    rep = C.do_repro(ctx)
    assert rep["passed"] and set(rep["songs"]) == {b0, b2} and all(s["abs_ln"] == 0.0 for s in rep["songs"].values())
    with pytest.raises(SystemExit, match="first"):
        C.do_search(ctx)                                                   # the rest waits for --first 2
    n, refused = C.do_search(ctx, first=2)
    assert n > 0 and refused == []
    for k in range(3):
        C.do_search(ctx, shard=(k, 3))
    assert C.do_search(ctx, rerun=True) == (0, [])                         # nothing refused, nothing reruns
    rec = json.loads(C.search_path(s0, sfl.data).read_text())
    assert rec["row"] == SF.ROW and rec["lag"] == 0 and rec["render_path"] == B.RENDER_PATH
    assert rec["carrier_sha256"] == plan["songs"][s0]["carriers"][SF.ROW] and rec["net"] == BT.NET_NO1
    assert not C.search_path(s2, sfl.data).exists()                       # a carrier fallback is not searched
    total = sum(C.do_score(ctx, shard=(k, 3)) for k in range(3))
    assert total == 6 + 6 + 4 + 4                                          # each distinct preset once, 2 renders
    sc = {t: json.loads(C.score_path(t, sfl.data).read_text()) for t in sfl.clean}
    assert sc[b0]["ln_B"] == pytest.approx(math.log(0.5)) and sc[s0]["ln_B"] == pytest.approx(math.log(0.5))
    assert sc[s2]["ln_B"] == 0.0 and sc[s2]["searched"] is False and sc[s2]["renders"] == 4
    assert sc[s0]["renders"] == 4 and sc[b0]["ln_B_rebuild_x_vs_stored"] == pytest.approx(math.log(0.5))
    assert all(r["render_path"] == B.RENDER_PATH for r in sc.values())
    out, osha = C.do_outcome(ctx, carry={})
    c = out["cell"]
    assert c["code"] == "SFL-candidate" and not c["rests_on_fallbacks"] and c["first_line"] is None
    assert out["deciding"]["songs"] == 3 and out["deciding"]["mean"] == pytest.approx(math.log(0.5))
    side = out["beside"]
    assert side["a_both_searched"]["songs"] == [b0, b2] and side["c_stored_rule"]["deciding"]["mean"] == 0.0
    assert side["d_opponent_fold"][s0] == {"fold": 0, "status": "fallback"} and set(side["flagged"]) == {s2}
    assert side["fallbacks"] == {"carrier": [s2], "brd-rebuild": [s0]} and side["search_view"] is not None
    assert set(side["by_root"]["rows"]) == {"board", "screen"} and side["model"]["mean"] == pytest.approx(math.log(.5))
    with pytest.raises(SystemExit, match="written once"):
        C.do_outcome(ctx, carry={})


def test_a_row_at_brd_rebuilds_size_is_sfl_none_and_reads_not_readable(tmp_path, monkeypatch):
    sfl = _SFL(tmp_path, monkeypatch, row_j0=1.0)
    ctx, _ = sfl.through_plan()
    C.do_repro(ctx)
    C.do_search(ctx, first=2)
    C.do_search(ctx)
    C.do_score(ctx)
    out, _ = C.do_outcome(ctx, carry={})
    assert out["cell"]["code"] == "SFL-none" and out["cell"]["read_beside"] == SF.NOT_READABLE
    assert SF.A3_LIMIT in out["cell"]["then"]


def test_the_search_path_reads_no_truth(sfl, monkeypatch):
    from tests.test_board_retrain_run import TRUTH_READERS, _raise

    ctx, plan = sfl.through_plan()
    for name in TRUTH_READERS:
        monkeypatch.setattr(B, name, _raise)
    from learn import board_ceil as BCE

    for name in ("inputs", "start_reference"):
        monkeypatch.setattr(BCE, name, _raise)
    ctx._parts = _raise                                                   # the cell's own truth reader too
    C.do_repro(ctx)
    n, refused = C.do_search(ctx, first=2)
    C.do_search(ctx)
    assert n > 0 and refused == [] and all(C.search_path(t, sfl.data).exists() for t in plan["searched"])
    with pytest.raises(AssertionError, match="truth"):
        C.do_score(ctx)                                                    # the score reads the truth: it must


# --- the rows' stops ----------------------------------------------------------------------------------------------------------------

def _stopped(sfl, step, reason):
    with pytest.raises(SystemExit, match="SFL-stopped"):
        step()
    s = json.loads(C.stop_path(sfl.data).read_text())
    assert s["code"] == "SFL-stopped" and s["reason"] == reason
    with pytest.raises(SystemExit, match=SF.KEY_STOP):
        C.do_rows(sfl.ctx())                                               # a stop stops every step
    return s


def test_a_rule_that_does_not_reproduce_brd_rebuild_2s_carriers_stops(sfl):
    sfl.scale = 0.9
    s = _stopped(sfl, lambda: C.do_rows(sfl.ctx()), SF.STOP_REASONS[6])
    assert set(s["numbers"]) == set(sfl.clean) - {sfl.clean[3]}           # the failing song fails both ways
    assert not C.rows_path(sfl.data).exists() and not (C.croot(sfl.data) / "carriers").exists()


def test_a1_a_song_fold_0_saw_stops(sfl):
    b2 = sfl.clean[1]
    next(r for r in sfl.leak if r["tag"] == b2)["folds_clean_di_and_session"] = [1, 2, 3]
    sfl.write_leak()
    s = _stopped(sfl, lambda: C.do_rows(sfl.ctx()), SF.STOP_REASONS[7])
    assert s["numbers"] == {"songs": [b2]}


def test_three_failures_beyond_the_preview_stop(sfl):
    sfl.extra = set(sfl.clean[:3])
    s = _stopped(sfl, lambda: C.do_rows(sfl.ctx()), SF.STOP_REASONS[2])
    assert s["numbers"]["extra"] == sorted(sfl.clean[:3])


def test_a_preview_that_does_not_reproduce_stops(sfl):
    sfl.extra = {sfl.clean[0]}
    s = _stopped(sfl, lambda: C.do_rows(sfl.ctx()), SF.STOP_REASONS[5])
    assert any("failing" in p for p in s["numbers"]["problems"])


def test_a_changed_stemfit_di_refuses(sfl):
    np = sfl.np
    t = sfl.clean[0]
    p = M.di_path(t, sfl.w.root)
    np.save(p, np.load(p) * 1.0001)
    with pytest.raises(SystemExit, match="not the one brd-rebuild-2's sealed plan names"):
        C.do_rows(sfl.ctx())


def test_the_plan_compares_start_stem_amp_and_select_with_brd_rebuilds_plan():
    pr = {"start_sha256": "s", "stem_sha256": "t", "amp": "ac20", "select": 2}
    assert C.plans_differ(pr, dict(pr)) is None and C.plans_differ(pr, {}) is None
    assert C.plans_differ(pr, {**pr, "select": 3}) == "select"
    assert C.plans_differ(pr, {**pr, "amp": "pr12", "stem_sha256": "u"}) == "stem_sha256, amp"


def test_the_counts_are_the_declared_ones(sfl, monkeypatch):
    monkeypatch.setattr(SF, "SONG_COUNTS", {**SF.SONG_COUNTS, "songs": 19})
    with pytest.raises(SystemExit, match="not the declared"):
        C.do_rows(sfl.ctx())


# --- repro, search, score stops ------------------------------------------------------------------------------------------------------

def test_a_start_reference_that_does_not_reproduce_stops(sfl):
    ctx, plan = sfl.through_plan()
    t = plan["first"][0]
    p = sfl.roots["board"] / RB.REBUILD_DIR / "runs" / t / "start.json"
    rec = json.loads(p.read_text())
    p.write_text(json.dumps({**rec, "value": rec["value"] * 1.05}))
    s = _stopped(sfl, lambda: C.do_repro(ctx), SF.STOP_REASONS[0])
    assert t in s["numbers"]["bad"]


def test_a_first_two_lag_beyond_96_samples_stops(sfl, monkeypatch):
    import analysis.aligned as AL

    ctx, _ = sfl.through_plan()
    C.do_repro(ctx)
    monkeypatch.setattr(AL, "estimate_lag", lambda rec, renders, **k: 200)
    _stopped(sfl, lambda: C.do_search(ctx, first=2), SF.STOP_REASONS[1])


def test_a_refusal_reruns_once_then_a_refusal_left_stops(sfl, monkeypatch):
    ctx, plan = sfl.through_plan()
    C.do_repro(ctx)
    C.do_search(ctx, first=2)
    t = plan["searched"][2]
    monkeypatch.setattr(BSR, "choose_start", lambda s, amp: (None, None, ["made-up"]))
    C.do_search(ctx)
    assert json.loads(C.search_path(t, sfl.data).read_text())["refused"]
    with pytest.raises(SystemExit, match="rerun once"):
        C.do_score(ctx)                                                    # the rerun first
    C.do_search(ctx, rerun=True)
    assert C.rerun_path(t, sfl.data).exists()
    _stopped(sfl, lambda: C.do_score(ctx), SF.STOP_REASONS[3])


def test_a_score_with_no_finite_j0_stops(sfl):
    ctx, _ = sfl.through_plan()
    C.do_repro(ctx)
    C.do_search(ctx, first=2)
    C.do_search(ctx)
    sfl.row_j0 = math.nan
    s = _stopped(sfl, lambda: C.do_score(ctx), SF.STOP_REASONS[4])
    assert s["step"] == "score"


def test_a_render_path_other_than_the_plans_refuses_and_a_mixed_read_refuses(sfl, monkeypatch):
    ctx, _ = sfl.through_plan()
    C.do_repro(ctx)
    C.do_search(ctx, first=2)
    C.do_search(ctx)
    C.do_score(ctx)
    monkeypatch.setattr(B, "RENDER_PATH", "made-up-path")
    with pytest.raises(SystemExit, match="render path"):
        C.do_search(ctx, rerun=True)
    monkeypatch.undo()
    p = C.score_path(sfl.clean[0], sfl.data)
    p.write_text(json.dumps({**json.loads(p.read_text()), "render_path": None}))
    with pytest.raises(SystemExit, match="mixes render paths"):
        C.do_outcome(sfl.ctx(), carry={})


def test_an_outcome_after_a_stop_codes_sfl_stopped(sfl):
    sfl.scale = 0.9
    with pytest.raises(SystemExit):
        C.do_rows(sfl.ctx())
    # the stop stands before any plan: the orchestrator seals it; the cell needs no plan to say so
    assert json.loads(C.stop_path(sfl.data).read_text())["code"] == "SFL-stopped"
    assert SF.sfl_outcome(None, stopped=json.loads(C.stop_path(sfl.data).read_text()))["code"] == "SFL-stopped"


# --- the real data (read only, zero renders) ---------------------------------------------------------------------------------------

def _need_data(*paths):
    """Real-data checks run on this Mac wherever numpy is (a skip counts as a failure there). CI's runners (`CI` set,
    as GitHub Actions does) have numpy on the analysis jobs but never the local data, so there, and only there, missing
    data is a skip (tests/test_board_retrain_run.py's rule)."""
    missing = [str(p) for p in paths if not pathlib.Path(p).exists()]
    if missing and os.environ.get("CI"):
        pytest.skip(f"CI holds no local data: {len(missing)} real-data file(s) absent")
    assert not missing, f"the real-data check needs {missing}"


def test_on_the_stored_files_the_preview_the_rule_and_a1_hold():
    """Read only, zero renders: the 19 stored clean songs' carriers by this cell's own step functions. The preview
    reproduces (17 of 19; 0dbfb3c087b9 and 38a3d1c749bd fail activity), levelling "rule" gives brd-rebuild-2's stored
    carriers bit-exact (and fails where its preview failed), A1's start_fold0 holds on all 19, the counts are the
    declared ones, and the stored rule row beside (A4 (c)) is +0.081 on 18 and +0.098 on 15."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyloudnorm")
    data = B.DATA
    rp = BT.run_root(B.board_root(data)) / "plan.json"
    _need_data(rp, M.assign_path(data), data / RB.D0_DIR / "leak.json")
    ctx = C.Ctx(data=data, guard=False, ledger={})
    rplan = json.loads(rp.read_text())
    assert B.file_sha(M.assign_path(data)) == rplan["inputs"]["assign"]
    leak = {r["tag"]: r for r in R_d0(ctx)}
    roots = {"board": B.board_root(data), "screen": R2.screen_root(data)}
    songs = [{"tag": t, "root": r["root"], "net": r["net"]} for t in rplan["order"]
             for r in [rplan["songs"][t]] if r["cls"] == "clean"]
    assert C.song_counts(songs) == SF.SONG_COUNTS
    checks, rule_bad = {}, []
    for s in songs:
        t, pr = s["tag"], rplan["songs"][s["tag"]]
        assert SF.start_fold0_clean(leak[t]), t
        dp = M.di_path(t, roots[s["root"]])
        assert B.file_sha(dp) == pr["di_sha256"], t
        stem = DC.stem_of(ctx, s, pr["stem_sha256"])
        x = np.asarray(np.load(dp), np.float64)
        rcar, _ = DC.checked_carrier(ctx, C.silence_plus(x), C.silence_plus(stem), "rule")
        want = (pr.get("carrier") or {}).get("sha256")
        if (None if rcar is None else C.npy_sha(np.asarray(rcar, np.float32))) != want:
            rule_bad.append(t)
        _, chk = DC.checked_carrier(ctx, C.silence_plus(x), C.silence_plus(stem), SF.LEVELLING)
        checks[t] = chk
    assert rule_bad == []
    assert SF.preview_problems(checks) == []
    assert sorted(t for t, c in checks.items() if c["why"]) == sorted(SF.PREVIEW["fails"])
    stored = {}
    for wh, r in roots.items():
        e = json.loads(B.entry_json(B.REBUILD, r).read_text())
        sc = {n: json.loads(B.score_json(n, r).read_text())["songs"] for n in (B.REBUILD, B.REBUILD2)}
        for s in songs:
            if s["root"] == wh:
                stored[s["tag"]] = {"status": C.rebuild_status(e, s["tag"]),
                                    "ln": math.log(sc[B.REBUILD2][s["tag"]]["j0_by_half"]["B"] /
                                                   sc[B.REBUILD][s["tag"]]["j0_by_half"]["B"])}
    dec = [t for t in stored if stored[t]["status"] != "flagged"]
    both = [t for t in dec if stored[t]["status"] == "searched" and not checks[t]["why"]]
    assert len(dec) == 18 and len(both) == 15
    assert sum(stored[t]["ln"] for t in dec) / 18 == pytest.approx(0.0813, abs=5e-4)
    assert sum(stored[t]["ln"] for t in both) / 15 == pytest.approx(0.0982, abs=5e-4)


def R_d0(ctx):
    from learn import board_rebuild_run as R

    return R.d0_checked(ctx, "leak.json")
