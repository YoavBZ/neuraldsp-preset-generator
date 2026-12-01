"""brd-search's run (`learn/board_search_run.py`, unit U4): the staging copy proven equal to `scratch_search.run_part`
with one carrier and the J0 judge on a stub renderer; step 1's copy equal to the pinned one at START_TOL; the
tolerance a parameter (amendment 4); the start forms; the evaluator; the plan's configuration and refusals; the
fallbacks and entry.json's "fallbacks" (amendment 6); and the whole board path (plan, start, search --first 2, the
rest, level, answers) on a made-up data root with a stub renderer and objective, every truth and carrier reader patched
to raise. The joined-carrier real-render check (amendment 4) runs only with BRDS_RENDER_TEST=1 (it renders).
Test keys are plainly made up; numpy behind importorskip."""

import hashlib
import json
import math
import os
import pathlib

import pytest

from learn import board as B
from learn import board_carriers as BC
from learn import board_search as S
from learn import board_search_run as R

REPO = pathlib.Path(__file__).resolve().parents[1]


def test_the_module_imports_no_numpy_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board_search_run; print('numpy' in sys.modules, 'scipy' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


# --- the stub renderer (scratch_search's test stub, scaled: the output keeps the input's shape) -----------------------------

class _Stub:
    """Output = input x a level set by what sounds to the stub (the searched families); from the `miss_from`-th renderer
    on, every process renders 0.5 louder (step 2's first evaluation then misses)."""
    made = 0
    miss_from = None
    calls = 0

    def __init__(self):
        import numpy as np
        self.np = np
        _Stub.made += 1
        self.off = 0.5 if _Stub.miss_from is not None and _Stub.made >= _Stub.miss_from else 0.0

    def level(self, x):
        aud = sorted(("/".join(k), v) for k, v in x.items()
                     if k[0] in ("ac20Amp", "ac20EQ", "drive1", "drive2", "compressor") or k[1].endswith("MicType")
                     or k == ("parameters", "inputGain"))
        h = int(hashlib.sha1(json.dumps(aud).encode()).hexdigest()[:6], 16)
        return 0.1 + 0.2 * h / 0xffffff + self.off

    def render(self, di, sel, x):
        _Stub.calls += 1
        return self.np.full(len(di), self.level(x))

    def close(self):
        pass


class _Scaled(_Stub):
    def render(self, di, sel, x):
        _Stub.calls += 1
        return self.np.asarray(di, self.np.float64) * self.level(x)


def _stub_cen(amp="ac20"):
    """scratch_search's test Cen: C1a's start from nothing, with the keys C1b's start would otherwise change."""
    from learn import full_controls as F
    from learn import full_controls_c1b as C
    from learn import local_objective as LO

    cen = LO.sdict(F.c1a_start({}, amp))
    x0 = LO.sdict(C.plugin(C.c1b_start(cen, amp), amp))
    return {**cen, **{k: x0[k] for k in C.audible_change(C.c1b_start(cen, amp), cen, amp)}}


LISTS = {"ac20": {"leftMicType": ["1", "2"], "rightMicType": ["3", "4"]}}


# --- the staging copy equals run_part (one carrier, the J0 judge, a stub renderer) -----------------------------------------

def _both(monkeypatch, miss_from=None, silent_final=False, budget=30, start_ref=None):
    np = pytest.importorskip("numpy")
    from learn import audibility_measure as AM
    from learn import full_controls as F
    from learn import local_objective as LO
    from learn import note_replay as NR
    from learn import scratch_search as SS

    monkeypatch.setattr(NR, "half_distance", lambda ref, y, di, lag, half: 1.0 + float(np.mean(np.abs(y))))
    if silent_final:
        monkeypatch.setattr(AM, "fresh_render", lambda make, di, sel, xp, x: np.zeros(len(di)))
    amp, cen = "ac20", _stub_cen()
    x32 = np.ones(48000 * 12, np.float32)
    _Stub.made, _Stub.miss_from = 0, None
    y0 = _Stub().render(x32, "0", LO.tdict(LO.sdict(F.c1a_start(cen, amp))))
    ref = 1.0 + float(np.mean(np.abs(y0))) if start_ref is None else start_ref
    p = {"pkey": "made-up-part", "amp": amp, "search": "A", "lag": 0, "cen": {"select": "0", "settings": cen},
         "start_ref": {"true": {"xlnoG": ref}}}
    blank = np.zeros(len(x32))
    _Stub.made, _Stub.miss_from = 0, miss_from
    a = SS.run_part(p, "true", "xlnoG", x32, blank, _Stub, LISTS, log=lambda *x: None, budget=budget)
    _Stub.made, _Stub.miss_from = 0, miss_from
    form, start, _ = R.choose_start(cen, amp)
    assert form == "gate-on" and start == F.c1a_start(cen, amp)          # run_part's start
    b = R.stage({"pkey": "made-up-part", "amp": amp, "select": "0"}, x32, R.j0_judge(x32, blank, 0, "A"), _Stub,
                LISTS, start, ref, SS.START_TOL, log=lambda *x: None, budget=budget)
    return a, b


def _same(a, b, fields=R.COMPARE_FIELDS):
    for f in fields:
        if f in a or f in b:
            assert a.get(f) == b.get(f), f


def test_the_staging_copy_returns_run_parts_record(monkeypatch):
    a, b = _both(monkeypatch)
    assert "refused" not in a and a["step2"]["start_kind"] == "canonical" and a["fallback"] is None
    _same(a, b)
    assert b["step1_search"] == "pinned" and b["tolerance"] == 0.005
    assert set(b["checkpoints"]) == {"50", "100"}                            # the 50- and 100-evaluation incumbents


def test_the_staging_copy_matches_run_part_on_a_step2_miss(monkeypatch):
    a, b = _both(monkeypatch, miss_from=2)
    assert a["step2"]["start_kind"] == "refused" and set(a["step2"]["first_start_miss"]) == {"canonical",
                                                                                              "raw_after_miss"}
    _same(a, b)


def test_the_staging_copy_matches_run_parts_fallbacks(monkeypatch):
    a, b = _both(monkeypatch, silent_final=True)
    assert a["fallback"] == "step1"
    _same(a, b)
    a, b = _both(monkeypatch, miss_from=2, silent_final=True)
    assert a["fallback"] == "start" and a["searched_dims"] == []
    _same(a, b)


def test_the_staging_copy_refuses_a_start_as_run_part_does(monkeypatch):
    a, b = _both(monkeypatch, start_ref=9.0, budget=10)
    assert "start" in a["refused"] and "start" in b["refused"]
    assert a["refused"] == b["refused"] and a["renders"] == b["renders"]


def test_step1s_copy_equals_the_pinned_search_and_takes_its_tolerance():
    np = pytest.importorskip("numpy")
    from learn import full_controls as F
    from learn import scratch_search as SS

    amp, cen = "ac20", _stub_cen()
    start = F.c1a_start(cen, amp)
    stub = _Stub()

    def ev(x):
        return 1.0 + stub.level(x), -20.0, None
    ref = ev(start)[0]
    pinned = SS.step1_search(amp, start, ev, ref, budget=20)
    copy = R.step1(amp, start, ev, ref, 20, 0.0049999)                      # not START_TOL: the copy runs
    assert copy[3] == "copy" and [e["value"] for e in copy[0]] == [e["value"] for e in pinned[0]]
    assert [e["t"] for e in copy[0]] == [e["t"] for e in pinned[0]] and copy[1] == pinned[1]
    assert R.step1(amp, start, ev, ref, 20, SS.START_TOL)[3] == "pinned"
    off = ref * math.exp(0.02)                                               # a reference 0.02 in ln off the start
    with pytest.raises(SS.StartRefused):
        SS.step1_search(amp, start, ev, off, budget=5)
    assert len(R.step1(amp, start, ev, off, 5, 0.03)[0]) == 5               # the plan's wider tolerance accepts it
    assert np is not None


def test_step2s_tolerance_is_a_parameter(monkeypatch):
    np = pytest.importorskip("numpy")
    from learn import note_replay as NR
    from learn import full_controls as F
    from learn import local_objective as LO

    monkeypatch.setattr(NR, "half_distance", lambda ref, y, di, lag, half: 1.0 + float(np.mean(np.abs(y))))
    amp, cen = "ac20", _stub_cen()
    x32 = np.ones(48000 * 12, np.float32)
    start = F.c1a_start(cen, amp)
    _Stub.made, _Stub.miss_from = 0, None
    ref = 1.0 + float(np.mean(np.abs(_Stub().render(x32, "0", LO.tdict(LO.sdict(start))))))
    out = {}
    for tol in (0.005, 1.0):
        _Stub.made, _Stub.miss_from = 0, 2
        out[tol] = R.stage({"pkey": "made-up", "amp": amp, "select": "0"}, x32, R.j0_judge(x32, np.zeros(len(x32)),
                           0, "A"), _Stub, LISTS, start, ref, tol, log=lambda *x: None, budget=20)
    assert out[0.005]["step2"]["start_kind"] == "refused"                    # 0.5 louder misses at START_TOL
    assert out[1.0]["step2"]["start_kind"] == "canonical"                    # inside a wide tolerance


# --- the start forms --------------------------------------------------------------------------------------------------------

def test_choose_start_takes_the_gate_on_form_then_the_stored_gate_then_refuses(monkeypatch):
    from learn import full_controls as F

    cen = _stub_cen()
    assert R.choose_start(cen, "ac20")[0] == "gate-on"
    calls = []

    def first_sounds(start, label, amp, declared=()):
        calls.append(start.get(("parameters", "gateActive")))
        return ["parameters/gateActive"] if len(calls) == 1 else []
    monkeypatch.setattr(F, "audible_change", first_sounds)
    form, start, bad = R.choose_start(cen, "ac20")
    assert form == "gate-as-stored" and bad == {"gate-on": ["parameters/gateActive"]}
    monkeypatch.setattr(F, "audible_change", lambda start, label, amp, declared=(): ["made-up/sounds"])
    form, start, bad = R.choose_start(cen, "ac20")
    assert form is None and start is None and set(bad) == set(R.START_FORMS)


# --- the evaluator -------------------------------------------------------------------------------------------------------------

class _Obj:
    def __init__(self, fail=False):
        self.fail, self.calls = fail, 0

    def value(self, segs):
        import numpy as np
        self.calls += 1
        if self.fail:
            raise RuntimeError("made-up feature process failure")
        return 1.0 + float(np.mean([np.mean(np.abs(s)) for s in segs]))


BAND = {"controls": {"parameters/inputGain": {"median": 0.5, "half": 0.1, "n": 20, "kind": "cont", "lo": -20.0,
                                              "hi": 12.0}}, "labels": 20, "rule": "p5-p95", "missing": []}


def test_board_judge_splits_values_and_adds_the_band_penalty():
    np = pytest.importorskip("numpy")
    n = int(round((BC.LEAD_S + BC.SEC_S) * BC.SR))
    y, layout = BC.join([np.full(n, 0.5), np.full(n, 0.25)])
    obj = _Obj()
    j = R.board_judge(obj, BAND, 2.0, layout)
    inside = {("parameters", "inputGain"): "-4"}                              # unit 0.5: inside the band
    v, pk, sha = j(y, inside)
    assert v == pytest.approx(1.375) and pk == pytest.approx(20 * math.log10(0.5)) and j.last["penalty"] == 0.0
    out = {("parameters", "inputGain"): "12"}                                 # unit 1.0: 4 half-widths out
    v2, _, _ = j(y, out)
    assert j.last["penalty"] == pytest.approx(16.0) and v2 == pytest.approx(1.375 + 2.0 * 16.0)
    bad = np.array(y)
    bad[5] = np.nan
    assert j(bad, inside)[0] == math.inf and obj.calls == 2                  # non-finite: the worst, no feature call
    with pytest.raises(R.FeatureFailed):
        R.board_judge(_Obj(fail=True), BAND, 1.0, layout)(y, inside)


# --- the plan's configuration ----------------------------------------------------------------------------------------------

def _ledger_ok(row=S.PRIMARY, code="BRDS-screen-pass", transfer=R.TRANSFER_GO, weight=0.03, tols=None):
    return {S.KEY_SEARCH: {"made-up": True},
            S.KEY_SCREEN_OUT: {"code": code, "carrying_row": row, "band_weight": weight,
                               "start_tols": tols or {o: 0.005 for o in S.OBJECTIVES}},
            S.KEY_TRANSFER_OUT: {"code": transfer}}


def test_the_plan_runs_only_on_a_screen_that_proceeds_and_a_transfer_go():
    assert R.config_refusal(_ledger_ok()) is None
    assert R.config_of(_ledger_ok())["objective"] == S.TS_EMBED
    assert R.config_of(_ledger_ok(row="ts-hand|fixed-2|stem", code="BRDS-screen-other"))["carriers"] == S.FIXED
    assert "no board run" in R.config_refusal(_ledger_ok(code="BRDS-screen-chance"))
    assert "transfer" in R.config_refusal(_ledger_ok(transfer="BRDS-transfer-fooled"))
    assert "weight" in R.config_refusal(_ledger_ok(weight=float("nan")))
    assert "start tolerances" in R.config_refusal(_ledger_ok(tols={"ts-hand": 0.01}))
    led = _ledger_ok()
    del led[S.KEY_SCREEN_OUT]["band_weight"]
    assert "lacks" in R.config_refusal(led)
    assert "screen" in R.config_refusal({})
    with pytest.raises(SystemExit):
        R.parse_row("ts-embed|matched-4|guitar")                              # the board has no true guitar
    assert R.SCREEN_PROCEEDS == ("BRDS-screen-pass", "BRDS-screen-other")


def test_folder_refusal_ties_the_run_folder_to_the_sealed_preset():
    plan = {"commit": "a" * 40}
    doc = {"xml_sha256": "b" * 64}
    assert R.folder_refusal("t", doc, {"exit": 0, "commit": "a" * 40}, plan, "b" * 64) is None
    assert "model.xml" in R.folder_refusal("t", doc, {"exit": 0, "commit": "a" * 40}, plan, "c" * 64)
    assert "exit" in R.folder_refusal("t", doc, {"exit": 1, "commit": "a" * 40}, plan, "b" * 64)
    assert "commit" in R.folder_refusal("t", doc, {"exit": 0, "commit": "d" * 40}, plan, "b" * 64)


# --- records, fallbacks, the entry -------------------------------------------------------------------------------------------

def test_refusals_map_to_the_declared_fallback_reasons():
    assert R.refusal_reason({"answer": {}}) is None
    assert R.refusal_reason({"refused": {"start_changes_what_sounds": {}}}) == S.FALLBACK_REASONS[0]
    assert R.refusal_reason({"refused": {"start": {}}}) == S.FALLBACK_REASONS[1]
    assert R.refusal_reason({"refused": {"feature": "x"}}) == S.FALLBACK_REASONS[2]
    with pytest.raises(SystemExit):
        R.refusal_reason({"refused": {"made-up": 1}})
    fb = R.fallback_of({"refused": {"start": {}}}, "e" * 64)
    assert fb == {"fallback": "start", "reason": S.FALLBACK_REASONS[1], "preset_sha256": "e" * 64}
    assert R.fallback_of({"answer": {}}, "e" * 64) is None


def test_the_rest_waits_for_the_first_two():
    assert "not searched" in R.first_refusal(["a", "b"], {"a": {"answer": 1}})
    assert "first check" in R.first_refusal(["a"], {"a": {"refused": {"start": {}}}})
    assert "first check" in R.first_refusal(["a"], {"a": {"refused": {"feature": "x"}}})
    assert R.first_refusal(["a"], {"a": {"refused": {"start_changes_what_sounds": {}}}}) is None
    assert R.first_refusal(["a", "b"], {"a": {}, "b": {}}) is None
    assert R.chosen_record({"refused": {"start": {}}}, {"answer": 1}) == ({"answer": 1}, "rerun")
    assert R.chosen_record({"answer": 2}, None) == ({"answer": 2}, "first")
    with pytest.raises(SystemExit):
        R.chosen_record({"answer": 2}, {"answer": 1})
    board = {"songs": [{"tag": "c", "kind": "real"}, {"tag": "a", "kind": "built"}, {"tag": "b", "kind": "real"},
                       {"tag": "d", "kind": "built"}]}
    assert R.first_two(board, ["a", "b", "c", "d"]) == ["a", "b"]
    assert R.first_two({"songs": [{"tag": "a", "kind": "built"}, {"tag": "b", "kind": "built"}]}, ["b", "a"]) == ["a",
                                                                                                                 "b"]
    assert R.mine(["c", "a", "b", "d"], (1, 3)) == ["b"]


def test_entry_json_carries_its_fallbacks_and_still_passes_the_board():
    board = {"songs": [{"tag": "made-up-a", "kind": "built", "status": "open"},
                       {"tag": "made-up-b", "kind": "real", "status": "open"}]}
    pre = {"made-up-a": "a" * 64, "made-up-b": "b" * 64}
    e = B.entry_doc(S.SEARCH, "made-up", "c" * 40, "2026-12-01", "all", True, None, pre)
    full = R.entry_with_fallbacks(e, {"made-up-b": S.fallback_record(S.FALLBACK_REASONS[0], "d" * 64)})
    assert B.entry_refusal(full, board) is None and full["presets_sha256"] == e["presets_sha256"]
    assert list(full["fallbacks"]) == ["made-up-b"] and R.entry_with_fallbacks(e, {})["fallbacks"] == {}


def test_song_preset_is_the_leveled_answer_or_brd_models_preset():
    start = {"select": 2, "settings": {"parameters/outputGain": "1.0", "made-up/knob": "0.5"}}
    rec = {"part": "t", "answer": {"select": 2, "settings": {"parameters/outputGain": "1.0", "made-up/knob": "0.7"}}}
    doc, how = R.song_preset(rec, {"tag": "t", "to": -2.34}, start)
    assert how == "search" and doc["settings"]["parameters/outputGain"] == "-2.3" and doc["select"] == 2
    doc, how = R.song_preset({"part": "t", "refused": {"start": {}}}, None, start)
    assert how == "fallback" and doc == B.preset_doc(2, start["settings"])
    with pytest.raises(SystemExit):
        R.song_preset(rec, None, start)


# --- the whole board path on a made-up data root (the leak test) --------------------------------------------------------------

TRUTH_READERS = ("truth_dir", "song_parts", "judge_truth", "truth_control", "control_path", "real_parts", "draw_json",
                 "score_json", "clips_dir", "render_song", "render_real_song")


def _raise(*a, **k):
    raise AssertionError("a truth, carrier, draw or score reader was called on the board path")


class _World:
    """A made-up data root: a board of 3 songs (2 built, 1 real), brd-model's sealed entry and run folders, the pool and
    the band; the ledger as origin/board would hold it."""

    def __init__(self, tmp):
        np = pytest.importorskip("numpy")
        self.np, self.data = np, tmp
        self.root = B.board_root(tmp)
        self.tags = sorted(B.tag(f"made-up-search-song-{i}") for i in range(3))
        kinds = ["built", "built", "real"]
        cls = ["clean", "crunch", "clean"]
        self.board = {"songs": []}
        for t, k, c in zip(self.tags, kinds, cls):
            d = B.song_dir(t, self.root)
            d.mkdir(parents=True)
            if k == "built":
                self.board["songs"].append({"tag": t, "kind": k, "status": "open", "class": c, "span": [0.0, 10.0]})
            else:
                (d / "source.json").write_text(json.dumps({"path": "/made/up/song.wav", "sha256": "f" * 64}))
                self.board["songs"].append({"tag": t, "kind": k, "status": "open", "span": [5.0, 15.0],
                                            "title": "Made-Up", "artist": "Made-Up Artist", "part": "solo",
                                            "guitar": None})
        sr, tt = 48000, np.arange(480000) / 48000
        self.commit = "a" * 40
        mplan = {"commit": self.commit, "songs": {t: {"cls": c} for t, c in zip(self.tags, cls)}}
        mr = self.root / "model"
        mr.mkdir(parents=True)
        (mr / "plan.json").write_text(json.dumps(mplan))
        docs = {}
        for i, t in enumerate(self.tags):
            f = mr / t / "work"
            f.mkdir(parents=True)
            stem = 0.3 * np.sin(2 * np.pi * (110 + 40 * i) * tt)
            np.savez(f / "window.npz", mix=(stem * 1.5).astype(np.float32), stem=stem.astype(np.float32),
                     sep_mix=stem.astype(np.float32))
            (mr / t / "model.xml").write_text(f"<made-up {t}/>")
            (mr / t / "run.json").write_text(json.dumps({"exit": 0, "commit": self.commit}))
            docs[t] = {**B.preset_doc(2, {**_stub_cen(), "parameters/outputGain": "0.0"}), "entry": B.MODEL, "tag": t,
                       "xml": f"{t}.xml", "xml_sha256": B.file_sha(mr / t / "model.xml"), "amp": "ac20"}
        e, sha = B.write_entry(B.MODEL, docs, "made-up", self.commit, "all", True, self.board, self.root)
        self.ledger = _ledger_ok()
        self.ledger[S.KEY_SEARCH] = {"made-up": True}
        self.ledger[B.entry_key(B.MODEL)] = {"presets_sha256": e["presets_sha256"], "sha256": sha}
        rows = []
        for c in B.CLASSES:
            for j in range(6):
                rows.append({"id": f"made-up-{c}-section-{j}", "di_file": f"made-up/{c}/{j % 5}_DI.wav",
                             "session": f"made-up/{c}", "player": "Made-Up", "cls": c, "path": f"/made/up/{c}{j}.wav",
                             "start_s": 5.0 * j, "onset_rate": 1.0 + j, "pitch_median": 45.0 + 2 * j,
                             "pitch_spread": 2.0})
        BC.save_once(BC.pool_path(tmp), {"schema": BC.POOL_SCHEMA, "rows": rows})
        BC.save_once(BC.band_path(tmp), {"schema": BC.BAND_SCHEMA,
                                         "cells": {f"{c}|{a}": BAND for c in B.CLASSES for a in B.AMPS}})
        self.stock = {"stock": {c: [{"unit": f"made-up-cap-{c}-{k}", "di": f"made-up/stock/{c}{k}_DI.wav",
                                     "di_path": f"/made/up/stock-{c}{k}.wav", "start_s": 0.25} for k in range(2)]
                                for c in B.CLASSES}}

    def carrier_audio(self, row):
        np = self.np
        f = 100 + int(hashlib.sha256(row["path"].encode()).hexdigest()[:4], 16) % 400
        t = np.arange(int(round((BC.LEAD_S + BC.SEC_S) * BC.SR))) / BC.SR
        return (0.2 * np.sin(2 * np.pi * f * t)).astype(np.float32)

    def ctx(self, objective=None, logs=None):
        return R.Ctx(data=self.data, ledger=self.ledger, new_renderer=_Scaled,
                     objective_for=objective or (lambda name, stem, mix: _Obj()), carrier_audio=self.carrier_audio,
                     lists=LISTS, stock=self.stock, s_table={"ac20": {c: [-20.0, -21.0] for c in B.CLASSES}},
                     model_data={"made-up": "data"}, commit=self.commit, load_board=lambda: self.board,
                     log=(logs.append if logs is not None else (lambda m: None)), guard=False)


@pytest.fixture
def world(tmp_path, monkeypatch):
    from learn import full_controls_c1b as C
    from learn import scratch_search as SS

    w = _World(tmp_path)
    for name in TRUTH_READERS:
        monkeypatch.setattr(B, name, _raise)
    monkeypatch.setattr(BC, "board_songs", _raise)
    monkeypatch.setattr(BC, "screen_songs", _raise)
    monkeypatch.setattr(SS, "BUDGET", 12)
    monkeypatch.setattr(C, "BUDGET_ROOMS", 4)
    monkeypatch.setattr(C, "BUDGET_MICS_EQ", 6)
    _Stub.made, _Stub.miss_from, _Stub.calls = 0, None, 0
    return w


def test_the_board_path_end_to_end_with_every_truth_reader_raising(world, monkeypatch):
    ctx = world.ctx()
    with pytest.raises(SystemExit, match="no run plan"):
        R.do_search(ctx)
    plan, sha = R.do_plan(ctx)
    assert sorted(plan["songs"]) == world.tags and plan["config"]["row"] == S.PRIMARY
    assert plan["first"] == R.first_two(world.board, world.tags) and plan["join_gap_s"] == BC.JOIN_GAP_S
    for t, r in plan["songs"].items():
        assert len(r["carriers"]) == 4 and len({c["di_file"] for c in r["carriers"]}) == 4
        assert all(c["cls"] == r["cls"] for c in r["carriers"])
        e, _, _ = B.load_entry(B.MODEL, world.root)
        assert r["start_sha256"] == e["presets"][t]                          # the start is brd-model's sealed preset
    with pytest.raises(SystemExit, match="written once"):
        R.do_plan(ctx)
    with pytest.raises(SystemExit, match=S.KEY_PLAN):
        R.do_search(ctx)                                                     # the plan's seal is not on origin/board
    world.ledger[S.KEY_PLAN] = {"sha256": sha}
    with pytest.raises(SystemExit, match="first"):
        R.do_search(ctx)                                                     # the rest waits for --first 2
    fallback_tag = [t for t in world.tags if t not in plan["first"]][0]
    n, refused = R.do_search(ctx, first=2)
    assert refused == [] and n > 0 and all(R.search_path(t, world.data).exists() for t in plan["first"])
    monkeypatch.setattr(R, "choose_start",                                  # the third song's start forms both sound
                        lambda settings, amp: (None, None, {f: ["made-up"] for f in R.START_FORMS}))
    n2, refused = R.do_search(ctx)
    assert refused == [fallback_tag]
    for t in plan["first"]:
        rec = json.loads(R.search_path(t, world.data).read_text())
        assert rec["step1"]["start"]["value"] == pytest.approx(rec["step1"]["start"]["ref_value"], rel=1e-12)
        assert rec["carrier_renders"] == rec["renders"] * 4 and rec["start_form"] == "gate-on"
        assert set(rec) >= set(S.STAGING_FIELDS)
        assert not any(isinstance(v, list) and len(v) > 1000 for v in rec.values())   # no audio in a record
        assert json.loads(R.start_path(t, world.data).read_text())["renders"] == 2
    assert R.do_level(ctx) == 4 * len(plan["first"])
    lev = json.loads(R.level_path(plan["first"][0], world.data).read_text())
    assert lev["renders"] == 4 and len(lev["lufs"]) == 2
    full, esha, rep = R.do_answers(ctx)
    assert sorted(full["presets"]) == world.tags and list(full["fallbacks"]) == [fallback_tag]
    assert full["fallbacks"][fallback_tag]["reason"] == S.FALLBACK_REASONS[0]
    assert full["fallbacks"][fallback_tag]["preset_sha256"] == plan["songs"][fallback_tag]["start_sha256"]
    e, sha2, docs = B.load_entry(S.SEARCH, world.root)
    assert sha2 == esha and e["fallbacks"] == full["fallbacks"] and B.entry_refusal(e, world.board) is None
    _, _, mdocs = B.load_entry(B.MODEL, world.root)
    assert docs[fallback_tag]["settings"] == mdocs[fallback_tag]["settings"]
    for t in plan["first"]:
        assert docs[t]["settings"]["parameters/outputGain"] == f"{json.loads(R.level_path(t, world.data).read_text())['to']:.1f}"
    assert rep["fallbacks"] == 1 and rep["searched"] == 2 and rep["renders"] > 0
    with pytest.raises(SystemExit, match="written once"):
        R.do_answers(ctx)


def test_a_changed_start_or_input_refuses_the_search(world):
    ctx = world.ctx()
    plan, sha = R.do_plan(ctx)
    world.ledger[S.KEY_PLAN] = {"sha256": sha}
    t = plan["first"][0]
    p = B.preset_path(B.MODEL, t, world.root)
    p.write_text(p.read_text().replace('"select": 2', '"select": 1'))
    with pytest.raises(SystemExit, match="not the one entry.json hashed"):
        R.do_search(ctx, first=2)


def test_a_feature_failure_refuses_the_song_and_stops_the_shard(world):
    ctx = world.ctx(objective=lambda name, stem, mix: _Obj(fail=True))
    plan, sha = R.do_plan(ctx)
    world.ledger[S.KEY_PLAN] = {"sha256": sha}
    with pytest.raises(SystemExit, match="feature process failed"):
        R.do_search(ctx, first=2)
    rec = json.loads(R.search_path(plan["first"][0], world.data).read_text())
    assert R.refusal_reason(rec) == S.FALLBACK_REASONS[2]
    with pytest.raises(SystemExit, match="first check"):
        R.do_search(ctx)
    ok = world.ctx()
    n, refused = R.do_search(ok, first=2, rerun=True)
    assert refused == [] and R.rerun_path(plan["first"][0], world.data).exists()
    assert R.record_of(ok, plan["first"][0])[1] == "rerun"


# --- the joined carriers against separate primed renders (amendment 4; renders: opt-in) -----------------------------------

@pytest.mark.skipif(not os.environ.get("BRDS_RENDER_TEST"), reason="renders: set BRDS_RENDER_TEST=1 to run (amendment 4)")
def test_joined_segments_equal_separate_primed_renders():
    """Three presets (two of brd-model's, clean and crunch, and one high-gain with the gate and the compressor on), the
    class's four stock DIs as carriers, JOIN_GAP_S of silence between them: each joined segment against a fresh primed
    render of its carrier alone, on the audio and (when U1's objectives are importable) on each objective."""
    np = pytest.importorskip("numpy")
    from learn import audibility_measure as AM
    from learn import cc_build as CB
    from learn import local_objective as LO

    a1 = BC.a1_plan()
    rows = [r for c in B.CLASSES for r in BC.fixed_rows(c, a1)["carriers"]]
    xs = [BC.carrier_audio(r) for r in rows]
    x32, layout = BC.join(xs)
    _, _, docs = B.load_entry(B.MODEL)
    clean = next(d for d in docs.values() if d["amp"] == "pr12")
    crunch = next(d for d in docs.values() if d["amp"] == "sw50r")
    hot = dict(crunch["settings"])
    hot.update({"parameters/gateActive": "true", "parameters/gateThreshold": "-50", "compressor/compressorActive": "true",
                "compressor/compressorCompression": "0.8", "drive1/drive1Active": "true", "drive1/drive1Drive": "0.9",
                "parameters/inputGain": "10"})
    out = []
    for name, sel, st in (("clean", clean["select"], clean["settings"]), ("crunch", crunch["select"], crunch["settings"]),
                          ("high-gain", crunch["select"], hot)):
        xs_t = LO.tdict(st)
        y = AM.fresh_render(CB.new_renderer, x32, sel, xs_t, xs_t)
        segs = BC.split(y, layout)
        for k, x in enumerate(xs):
            alone = BC.split(AM.fresh_render(CB.new_renderer, x, sel, xs_t, xs_t), [(0, len(x))])[0]
            err = float(np.max(np.abs(segs[k] - alone)))
            rms = float(np.sqrt(np.mean(alone ** 2)))
            out.append((name, k, err, rms, bool(np.array_equal(segs[k], alone))))
    print(json.dumps({"join_gap_s": BC.JOIN_GAP_S, "segments": out}))
    for name, k, err, rms, exact in out:
        assert exact or err <= 1e-3 * max(rms, 1e-9), (name, k, err, rms)
