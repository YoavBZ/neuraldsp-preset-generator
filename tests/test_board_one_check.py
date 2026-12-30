"""brd-one's Phase 0 runner (`learn/board_one_check.py`, unit U1): the guards and the write guard; CLP's answers, renders
and pick on a made-up song with a fake answers stage, renderer and features (the pick reads no stored class); OCL's
plan checks, folder, chain and score on a made-up brda-1 song with the stub renderer; the coded stops; the records,
the summary and the outcome, once, after the seal. Tags are made up; numpy behind importorskip (CI has none)."""

import json
import math

import pytest

from learn import board_one as O
from learn import board_one_check as C

DIS = ["di-a", "di-b", "di-c", "di-d"]
OWN = {"clean": ["di-a", "di-b"], "crunch": ["di-c", "di-d"]}
AMPS = ("pr12", "sw50r", "ac20")


# --- the guards ----------------------------------------------------------------------------------------------------------------

def test_the_module_imports_only_the_standard_library_at_module_level():
    import ast
    import pathlib

    tree = ast.parse((pathlib.Path(C.__file__)).read_text())
    mods = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module.split(".")[0])
    assert mods <= {"__future__", "argparse", "hashlib", "json", "pathlib", "shutil", "sys", "time", "learn"}


def test_nothing_runs_before_the_declaration_is_on_main():
    d = O.declaration()
    assert C.declared_refusal({}) and C.declared_refusal({O.KEY: {**d, "cut": {}}})
    assert C.declared_refusal({O.KEY: json.loads(json.dumps(d))}) is None
    with pytest.raises(SystemExit):
        C.guard(entry={}, code=(True, "", "h"))
    with pytest.raises(SystemExit):
        C.guard(entry={O.KEY: d}, code=(False, "", "h"))                          # HEAD not on origin/main
    with pytest.raises(SystemExit):
        C.guard(entry={O.KEY: d}, code=(True, " M learn/x.py", "h"))              # uncommitted code
    assert C.guard(entry={O.KEY: d}, code=(True, "", "h"))[1] == "h"


def test_every_step_after_the_plan_runs_from_the_plans_commit(tmp_path):
    C.save_once(C.plan_path(tmp_path), {"commit": "aaa"}, tmp_path)
    d = O.declaration()
    assert C.run_guard(tmp_path, {O.KEY: d}, (True, "", "aaa"))["commit"] == "aaa"
    with pytest.raises(SystemExit):
        C.run_guard(tmp_path, {O.KEY: d}, (True, "", "bbb"))


def test_writes_stay_under_board_one_check(tmp_path):
    assert C.write_refusal(tmp_path / "board-one" / "check" / "x.json", tmp_path) is None
    for bad in (tmp_path / "board-one" / "x.json", tmp_path / "board-realamp" / "x.json",
                tmp_path / "board-tame" / "trim" / "x.json"):
        assert C.write_refusal(bad, tmp_path)
        with pytest.raises(SystemExit):
            C.save_once(bad, {}, tmp_path)
    p = C.croot(tmp_path) / "a.json"
    C.save_once(p, {"a": 1}, tmp_path)
    with pytest.raises(SystemExit):
        C.save_once(p, {"a": 2}, tmp_path)                                          # written once


def test_a_copy_is_the_planned_file_or_refused(tmp_path):
    src = tmp_path / "src.bin"
    src.write_bytes(b"abc")
    sha = C.file_sha(src)
    dst = C.croot(tmp_path) / "x" / "src.bin"
    C.copy_once(src, dst, sha, tmp_path)
    assert dst.read_bytes() == b"abc" and C.copy_once(src, dst, sha, tmp_path) == dst
    with pytest.raises(SystemExit):
        C.copy_once(src, C.croot(tmp_path) / "y.bin", "0" * 64, tmp_path)


def test_the_outcome_waits_for_the_records_seal():
    assert C.records_refusal({}, "a" * 64)
    assert C.records_refusal({O.KEY_CHECK: {"sha256": "b" * 64}}, "a" * 64)
    assert C.records_refusal({O.KEY_CHECK: {"sha256": "a" * 64}}, "a" * 64) is None


# --- CLP on a made-up song ---------------------------------------------------------------------------------------------------------

SONG = ("brda-1", "made-up-c1")


def _stored(tmp_path, s, t, cls):
    np = pytest.importorskip("numpy")
    d = C.stored_dir(s, t, tmp_path)
    d.mkdir(parents=True, exist_ok=True)
    np.savez(d / "window.npz", stem=np.zeros(10, np.float32), mix=np.zeros(10, np.float32))
    (d / "preset.json").write_text(json.dumps({"cls": cls, "amp": "sw50r", "select": 1, "settings": {}}))
    return d


def _answers(cls, feat=None):
    return {"cls": cls, "stem_feat": feat or [1.0, 0.0, 0.0], "model_lufs": -20.0, "gain_db": 0.0,
            "answers": {a: {"select": i, "settings": {"parameters/outputGain": "0.0", "amp/x": f"{cls}-{a}"}}
                        for i, a in enumerate(AMPS)}}


def _clp_plan(tmp_path, songs):
    """A plan over made-up songs [(set, tag, stored class)], their stored folders written."""
    plan = {"commit": "c", "render_path": "stub", "stock": {}, "dis": {"common": DIS, "own": OWN},
            "clp": {"order": [[s, t] for s, t, _ in songs], "songs": {}}, "ocl": {"order": [], "songs": {}}}
    for s, t, cls in songs:
        _stored(tmp_path, s, t, cls)
        plan["clp"]["songs"].setdefault(s, {})[t] = {"files": C.stored_now(s, t, tmp_path)}
    return plan


def _fake_answers(feats=None):
    def run(d, cls):
        (d / "answers.json").write_text(json.dumps(_answers(cls, (feats or {}).get(cls))))
    return run


def test_both_classes_answers_on_a_copy_of_the_stored_window(tmp_path):
    plan = _clp_plan(tmp_path, [(*SONG, "clean")])
    out = C.answers_song(*SONG, plan, tmp_path, _fake_answers())
    assert set(out) == {"clean", "crunch"}
    for c in O.CLASSES:
        w = C.answers_path(*SONG, c, tmp_path).parent / "window.npz"
        assert C.file_sha(w) == plan["clp"]["songs"][SONG[0]][SONG[1]]["files"]["window.npz"]
    n = C.do_answers(plan, tmp_path, log=lambda m: None, run_answers=_fake_answers())
    assert n == 0                                                                      # done: not run again


def test_class_dependent_stem_features_stop_the_pick(tmp_path):
    plan = _clp_plan(tmp_path, [(*SONG, "clean")])
    with pytest.raises(SystemExit, match="STOPPED"):
        C.answers_song(*SONG, plan, tmp_path, _fake_answers({"crunch": [0.0, 1.0, 0.0]}))
    st = json.loads(C.stop_path(tmp_path).read_text())
    assert st["part"] == "clp" and st["reason"] == O.CLP_STOPS[0]


CODES = [(c, a, j) for c in O.CLASSES for a in AMPS for j in range(4)]


def _fake_render(monkeypatch, lufs_of=None):
    np = pytest.importorskip("numpy")
    calls = []

    def render_one(make, di, select, settings, model_lufs):
        calls.append((di, select, settings["amp/x"]))
        cls, amp = settings["amp/x"].split("-")
        code = CODES.index((cls, amp, DIS.index(di)))
        lu = (lufs_of or (lambda c, a, j: -20.0 - j))(cls, amp, DIS.index(di))
        return lu, np.full((2,), code, np.uint8), -21.0
    monkeypatch.setattr(C, "render_one", render_one)
    return calls


def test_the_six_candidates_go_through_the_four_common_dis(tmp_path, monkeypatch):
    plan = _clp_plan(tmp_path, [(*SONG, "clean")])
    C.answers_song(*SONG, plan, tmp_path, _fake_answers())
    calls = _fake_render(monkeypatch)
    body = C.clp_render(*SONG, plan, tmp_path, make="MAKE", log=lambda m: None, dis=(DIS, DIS, OWN))
    assert len(calls) == 24 and body["renders"] == 48
    assert {(c, a) for c in O.CLASSES for a in AMPS} == {tuple(x[2].split("-")) for x in calls}
    for c in O.CLASSES:                                                                # every candidate, every DI
        for a in AMPS:
            assert sorted(d for d, _, x in calls if x == f"{c}-{a}") == sorted(DIS)
    assert C.clp_render(*SONG, plan, tmp_path) == body                                # written once
    with pytest.raises(SystemExit):
        C.clp_render("brdd-1", "other", plan, tmp_path, dis=(DIS[::-1], DIS, OWN))   # not the plan's DIs


def test_a_silent_stock_render_stops(tmp_path, monkeypatch):
    plan = _clp_plan(tmp_path, [(*SONG, "clean")])
    C.answers_song(*SONG, plan, tmp_path, _fake_answers())
    _fake_render(monkeypatch, lambda c, a, j: -80.0 if (c, a, j) == ("crunch", "ac20", 3) else -20.0)
    with pytest.raises(SystemExit, match="STOPPED"):
        C.clp_render(*SONG, plan, tmp_path, make="MAKE", log=lambda m: None, dis=(DIS, DIS, OWN))
    assert json.loads(C.stop_path(tmp_path).read_text())["reason"] == O.CLP_STOPS[1]


S_TABLE = {a: {c: [-14.0, -15.0] for c in O.CLASSES} for a in AMPS}


def _feats_near(cls, amp):
    """Features: the stem is [1, 0, 0]; the candidate (cls, amp) sits nearest on every DI."""
    def f(c, m8, lu):
        cc, a, j = CODES[int(m8[0])]
        return [1.0, 0.05, 0.0] if (cc, a) == (cls, amp) else [0.5, 1.0, 0.2 * j]
    return f


def test_the_pick_takes_the_class_and_amp_and_matches_the_output_gain(tmp_path, monkeypatch):
    plan = _clp_plan(tmp_path, [(*SONG, "clean")])
    C.answers_song(*SONG, plan, tmp_path, _fake_answers())
    _fake_render(monkeypatch)
    C.clp_render(*SONG, plan, tmp_path, make="MAKE", log=lambda m: None, dis=(DIS, DIS, OWN))
    import shutil

    shutil.move(str(C.stored_dir(*SONG, tmp_path)), str(tmp_path / "aside"))       # the pick reads no stored class
    p = C.clp_pick(*SONG, plan, tmp_path, feats=_feats_near("crunch", "pr12"), s_table=S_TABLE)
    assert p["cls"] == "crunch" and p["amp"] == "pr12" and p["margin"] > 0 and not p["tie"]
    assert p["preset"]["cls"] == "crunch" and p["preset"]["settings"]["amp/x"] == "crunch-pr12"
    from learn import loudness_step as L

    want = L.matched_gain(0.0, S_TABLE["pr12"]["crunch"], [-22.0, -23.0])[0]        # crunch's own DIs: c and d
    assert p["preset"]["settings"][L.OUTPUT] == L.with_output({L.OUTPUT: "0.0"}, want)[L.OUTPUT]
    assert p["own_picks"]["crunch"]["amp"] == "pr12" and set(p["dist_common"]) == set(O.CLASSES)
    assert C.clp_pick(*SONG, plan, tmp_path) == p                                     # written once


def test_changed_answers_after_the_renders_refuse_the_pick(tmp_path, monkeypatch):
    plan = _clp_plan(tmp_path, [(*SONG, "clean")])
    C.answers_song(*SONG, plan, tmp_path, _fake_answers())
    _fake_render(monkeypatch)
    C.clp_render(*SONG, plan, tmp_path, make="MAKE", log=lambda m: None, dis=(DIS, DIS, OWN))
    p = C.answers_path(*SONG, "clean", tmp_path)
    p.write_text(p.read_text().replace("-20.0", "-19.0"))
    with pytest.raises(SystemExit, match="answers changed"):
        C.clp_pick(*SONG, plan, tmp_path, feats=_feats_near("clean", "ac20"), s_table=S_TABLE)


# --- OCL on a made-up brda-1 song ----------------------------------------------------------------------------------------------

TAG = "made-up-o1"
MODEL = {"parameters/outputGain": "10.0", "ac20Amp/ac20Bass": "0.5"}


def _brda_world(tmp_path):
    """A made-up brda-1 song's stored files: the model folder, the stored DI, brda-1's plan, entry and score, and
    brd-tame Phase 1's shipped preset."""
    np = pytest.importorskip("numpy")
    from learn import board as B
    from learn import board_tame_built as TB

    md = TB.model_preset_path("brda-1", TAG, tmp_path).parent
    md.mkdir(parents=True)
    stem = np.full(480000, 0.1, np.float32)
    np.savez(md / "window.npz", stem=stem, mix=stem, sep_mix=stem)
    (md / "window.json").write_text(json.dumps({"version": "stem"}))
    (md / "preset.json").write_text(json.dumps({"cls": "clean", "amp": "ac20", "select": 0, "settings": MODEL}))
    di = C.ocl_inputs(TAG, tmp_path)["rebuilt.npy"]
    di.parent.mkdir(parents=True)
    np.save(di, np.full(480000, 0.2))
    control = B.preset_doc(0, {**MODEL, "ac20Amp/ac20Bass": "0.9"})
    ep = TB.entry_preset_path("brda-1", TAG, tmp_path)
    ep.parent.mkdir(parents=True)
    ep.write_text(json.dumps(control))
    sp = C.tmk_root(tmp_path) / "brda-1" / TAG / "presets" / "trim-0.05.json"
    sp.parent.mkdir(parents=True)
    sp.write_text(json.dumps({**B.preset_doc(0, {**MODEL, "ac20Amp/ac20Bass": "0.7"}), "amp": "ac20"}))
    return control


def _judge():
    np = pytest.importorskip("numpy")

    def judge(y):
        v = 1.0 + float(np.mean(np.abs(y)))
        return {"A": v, "B": v}
    return judge


def _ocl_plan(tmp_path, shift=0.0):
    np = pytest.importorskip("numpy")
    from learn import board_realamp_run as RAR

    from tests.test_board_tame import _Stub

    control = _brda_world(tmp_path)
    di = np.ones(48000 * 12, np.float32)
    y, _ = RAR.render_card(di, control, _Stub)
    stored = {h: v * math.exp(shift) for h, v in _judge()(y).items()}
    files = {k: C.file_sha(p) for k, p in C.ocl_inputs(TAG, tmp_path).items() if p.exists()}
    plan = {"commit": "c", "render_path": "stub", "stock": {}, "dis": {"common": DIS, "own": OWN},
            "clp": {"order": [], "songs": {}},
            "ocl": {"order": [TAG], "songs": {TAG: {"files": files, "fold": 2, "carrier_sha256": "x",
                                                    "control_stored": stored,
                                                    "control_sha256": C.preset_sha(control), "session": None}}}}
    return plan, (di, _judge())


def _fake_chain(route="rebuild", reason=None, bass="0.6"):
    def chain(d, levelling, make=None, lists=None, log=print, search=None, placement=None):
        assert placement == "envelope"                                               # this check's reading, as sealed
        from learn import product_rebuild as PR

        assert levelling == "lufs" and search is O.product_search
        pre = PR.model_preset(d)
        assert pre["cls"] == "clean" and (d / "rebuilt.npy").exists() and (d / "rebuild.json").exists()
        if route == "model":
            doc = PR.route_doc("model", "clean", pre, reason, extra={"renders": 5, "levelling": levelling})
        else:
            doc = PR.route_doc("rebuild", "clean", pre, answer={
                "select": 0, "settings": {**MODEL, "ac20Amp/ac20Bass": bass}, "renders": 300}, extra={
                "levelling": levelling, "tame": {"renders": 60}})
        (d / "route.json").write_text(json.dumps(doc))
        for n in ("carrier.json", "search.json"):
            (d / n).write_text("{}")
        return doc
    return chain


def test_one_song_folder_chain_and_score(tmp_path):
    from tests.test_board_tame import _Stub

    plan, parts = _ocl_plan(tmp_path)
    n = C.ocl_song(TAG, plan, tmp_path, make=_Stub, log=lambda m: None, chain=_fake_chain(), score_parts=parts)
    d = C.ocl_dir(TAG, tmp_path)
    rb = json.loads((d / "rebuild.json").read_text())
    assert rb["fold"] == 2 and rb["di_sha256"] == plan["ocl"]["songs"][TAG]["files"]["rebuilt.npy"]
    sc = json.loads(C.score_path(TAG, tmp_path).read_text())
    assert set(sc["rows"]) == set(O.OCL_ROWS) and sc["control"]["ok"] and abs(sc["control"]["ln"]["B"]) < 1e-12
    assert sc["renders"] == 2 * len({r["preset_sha256"] for r in sc["rows"].values()}) == 8
    assert n == 300 + 60 + 8
    for row in O.OCL_ROWS:
        assert C.preset_path(TAG, row, tmp_path).exists()
    assert json.loads(C.preset_path(TAG, O.ROW_OCL, tmp_path).read_text())["settings"]["ac20Amp/ac20Bass"] == "0.6"
    assert C.ocl_score(TAG, plan, {}, tmp_path) == sc                                 # written once


def test_a_control_off_its_stored_score_is_dropped(tmp_path):
    from tests.test_board_tame import _Stub

    plan, parts = _ocl_plan(tmp_path, shift=0.02)
    C.ocl_song(TAG, plan, tmp_path, make=_Stub, log=lambda m: None, chain=_fake_chain(), score_parts=parts)
    sc = json.loads(C.score_path(TAG, tmp_path).read_text())
    assert not sc["control"]["ok"]
    assert C.ocl_songs(plan, tmp_path)[TAG]["control_ok"] is False


def test_a_fallback_is_scored_as_brd_models_preset(tmp_path):
    from tests.test_board_tame import _Stub

    plan, parts = _ocl_plan(tmp_path)
    C.ocl_song(TAG, plan, tmp_path, make=_Stub, log=lambda m: None, chain=_fake_chain("model", "carrier"),
               score_parts=parts)
    sc = json.loads(C.score_path(TAG, tmp_path).read_text())
    assert sc["rows"][O.ROW_OCL]["preset_sha256"] == sc["rows"][O.MODEL_ROW]["preset_sha256"]
    assert C.ocl_songs(plan, tmp_path)[TAG]["fallback"] == "carrier"


def test_a_non_finite_score_stops(tmp_path):
    from tests.test_board_tame import _Stub

    plan, (di, judge) = _ocl_plan(tmp_path)
    with pytest.raises(SystemExit, match="STOPPED"):
        C.ocl_song(TAG, plan, tmp_path, make=_Stub, log=lambda m: None, chain=_fake_chain(),
                   score_parts=(di, lambda y: {"A": math.inf, "B": 1.0}))
    assert json.loads(C.stop_path(tmp_path).read_text())["reason"] == O.OCL_STOPS[1]


def test_a_changed_stored_file_refuses_the_folder(tmp_path):
    plan, _ = _ocl_plan(tmp_path)
    p = C.ocl_inputs(TAG, tmp_path)["preset.json"]
    p.write_text(p.read_text().replace("10.0", "11.0"))
    with pytest.raises(SystemExit, match="planned"):
        C.ocl_prepare(TAG, plan, tmp_path)


def _plan_world(tmp_path, monkeypatch, carrier_sha):
    """brda-1's stored plan, entry score and run for the made-up song; brd-tame's records with their sha256 pinned."""
    from learn import board_tame_built as TB

    _brda_world(tmp_path)
    di_sha = C.file_sha(C.ocl_inputs(TAG, tmp_path)["rebuilt.npy"])
    sp = TB.stored_plan_path("brda-1", tmp_path)
    sp.parent.mkdir(parents=True, exist_ok=True)
    sp.write_text(json.dumps({"order": [TAG], "songs": {TAG: {"carrier": {"sha256": carrier_sha},
                                                             "di_sha256": di_sha, "fold": 1}}}))
    rp = TB.record_path("brda-1", TAG, tmp_path)
    rp.parent.mkdir(parents=True)
    rp.write_text("{}")
    sc = TB.entry_score_path("brda-1", tmp_path)
    sc.write_text(json.dumps({"held": "B", "render_path": "stub", "songs": {TAG: {
        "j0_by_half": {"A": 1.0, "B": 1.0}, "preset_sha256": "p"}}}))
    rec = C.tmk_root(tmp_path) / "records.json"
    rec.write_text(json.dumps({"files": {f"brda-1/{TAG}/presets/trim-0.05.json": C.file_sha(
        C.ocl_inputs(TAG, tmp_path)["shipped_preset"])}}))
    monkeypatch.setattr(C, "TMK_RECORDS_SHA", C.file_sha(rec))
    monkeypatch.setattr(C, "clp_songs", lambda data=None: [])


def test_the_plan_pins_the_stored_files_and_reproduces_the_rule_carrier(tmp_path, monkeypatch):
    _plan_world(tmp_path, monkeypatch, "car")
    doc = C.plan_doc(tmp_path, entry={}, head="h", stock={"s": 1}, path_id="stub", repro=lambda t: (True, "car"),
                     dis=(DIS, None, OWN))
    s = doc["ocl"]["songs"][TAG]
    assert doc["ocl"]["order"] == [TAG] and s["fold"] == 1 and s["rule_repro"] and s["carrier_sha256"] == "car"
    assert set(s["files"]) == {"window.npz", "window.json", "preset.json", "rebuilt.npy", "entry_preset",
                               "shipped_preset"}
    assert doc["dis"] == {"common": DIS, "own": OWN} and doc["commit"] == "h" and doc["render_path"] == "stub"
    assert not C.stop_path(tmp_path).exists()


def test_a_rule_carrier_that_is_not_brda1s_stops_the_plan(tmp_path, monkeypatch):
    _plan_world(tmp_path, monkeypatch, "car")
    with pytest.raises(SystemExit, match="STOPPED"):
        C.plan_doc(tmp_path, entry={}, head="h", stock={}, path_id="stub", repro=lambda t: (False, "other"),
                   dis=(DIS, None, OWN))
    st = json.loads(C.stop_path(tmp_path).read_text())
    assert st["part"] == "ocl" and st["reason"] == O.OCL_STOPS[0]


def test_the_rule_reproduction_on_arrays():
    """The real check on one made-up DI: the rule carrier's sha256 is reproduced from the same arrays."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyloudnorm")
    from learn import board_dyn as D
    from learn import board_rebuild_run as R
    from learn import confirm_run as CR
    from learn import scratch_search as SS

    if not CR.AVERAGE.exists():
        pytest.skip("the rule's fold-2 average is local data (absent on CI)")

    rng = np.random.default_rng(3)
    stem = 0.1 * rng.standard_normal(480000)
    di = 0.5 * stem + 0.01 * rng.standard_normal(480000)                            # placed on the stem
    car, chk = D.carrier_check(R.silence_plus(di), R.silence_plus(stem), "rule", placement="envelope")
    assert car is not None, chk
    sha = SS.npy_sha(np.asarray(car, np.float32))
    assert C.rule_repro(di, stem, sha) == (True, sha)
    assert C.rule_repro(di + 0.01 * rng.standard_normal(480000), stem, sha)[0] is False


# --- the records, the summary and the outcome ----------------------------------------------------------------------------------

def _done_world(tmp_path, monkeypatch, picks, lns):
    """Made-up records: CLP songs with their picks, OCL songs with their J0s (no renders)."""
    np = pytest.importorskip("numpy")
    songs = [("brda-1", f"c{i:02d}", "clean") for i in range(len(picks["clean"]))]
    songs += [("brdd-1", f"k{i:02d}", "crunch") for i in range(len(picks["crunch"]))]
    plan = _clp_plan(tmp_path, songs)
    for s, t, known in songs:
        i = int(t[1:])
        cls = picks[known][i]
        d = C.clp_dir(s, t, tmp_path)
        for c in O.CLASSES:
            C.save_once(C.answers_path(s, t, c, tmp_path), _answers(c), tmp_path)
        np.savez(d / "renders.npz", x=np.zeros(1))
        C.save_once(d / "renders.json", {"renders": 48}, tmp_path)
        C.save_once(d / "pick.json", {"cls": cls, "amp": "sw50r", "margin": 0.01, "tie": False,
                                      "own_picks": {c: {"amp": "sw50r"} for c in O.CLASSES}}, tmp_path)
    plan["ocl"] = {"order": [f"o{i}" for i in range(len(lns))], "songs": {}}
    for i, ln in enumerate(lns):
        t = f"o{i}"
        d = C.ocl_dir(t, tmp_path)
        rows = {r: {"j0": {"A": 2.0, "B": 2.0}} for r in O.OCL_ROWS}
        rows[O.ROW_OCL] = {"j0": {"A": 2.0, "B": 2.0 * math.exp(ln)}}
        for n in ("rebuild.json", "carrier.json"):
            C.save_once(d / n, {}, tmp_path)
        C.save_once(d / "route.json", {"route": "rebuild", "reason": None, "renders": 300, "tame": {"renders": 50}},
                    tmp_path)
        C.save_once(C.score_path(t, tmp_path), {"rows": rows, "control": {"ok": True}, "renders": 8}, tmp_path)
    C.save_once(C.plan_path(tmp_path), plan, tmp_path)
    return plan


def test_records_summary_and_the_outcome_once_after_the_seal(tmp_path, monkeypatch):
    picks = {"clean": ["clean"] * 14 + ["crunch"] * 5, "crunch": ["crunch"] * 10 + ["clean"] * 3}
    _done_world(tmp_path, monkeypatch, picks, [0.01 * (i % 3 - 1) for i in range(6)])
    with pytest.raises(SystemExit):
        C.do_summary(tmp_path)                                                         # no records yet
    doc, sha = C.do_records(tmp_path)
    assert doc["renders"] == {"clp": 48 * 32, "ocl": 6 * 358, "all": 48 * 32 + 6 * 358} and not doc["stopped"]
    s = C.do_summary(tmp_path)
    assert s["clp"]["built"] == {"clean": {"n": 19, "right": 14}, "crunch": {"n": 13, "right": 10}}
    assert len(s["ocl"]) == 6
    with pytest.raises(SystemExit):
        C.do_outcome(tmp_path, entry={})                                               # not sealed
    out, osha = C.do_outcome(tmp_path, entry={O.KEY_CHECK: {"sha256": sha}}, sessions={}, tq=lambda df: 2.0)
    assert out["clp"]["code"] == O.CLP_READS and out["ocl"]["code"] == O.OCL_NONE
    assert out["parts"]["code"] == "PARTS-picked-lufs" and out["parts"]["options"] is None
    with pytest.raises(SystemExit):
        C.do_outcome(tmp_path, entry={O.KEY_CHECK: {"sha256": sha}})                   # read once


def test_a_cost_and_an_open_pick_go_to_the_decision(tmp_path, monkeypatch):
    picks = {"clean": ["clean"] * 19, "crunch": ["crunch"] * 3 + ["clean"] * 10}     # A2: crunch misread
    _done_world(tmp_path, monkeypatch, picks, [0.2 + 0.01 * (i % 2) for i in range(6)])
    doc, sha = C.do_records(tmp_path)
    out, _ = C.do_outcome(tmp_path, entry={O.KEY_CHECK: {"sha256": sha}}, sessions={}, tq=lambda df: 2.0)
    assert out["clp"]["code"] == O.CLP_OPEN and out["ocl"]["code"] == O.OCL_COST
    assert out["parts"]["code"] == "PARTS-research-decide" and out["parts"]["options"] == O.OPTIONS
    assert out["parts"]["decision_key"] == O.KEY_DECISION


def test_changed_records_refuse_the_outcome(tmp_path, monkeypatch):
    picks = {"clean": ["clean"] * 3, "crunch": ["crunch"] * 3}
    _done_world(tmp_path, monkeypatch, picks, [0.0, 0.01, -0.01])
    doc, sha = C.do_records(tmp_path)
    p = C.clp_dir("brda-1", "c00", tmp_path) / "pick.json"
    p.write_text(p.read_text().replace("clean", "crunch"))
    with pytest.raises(SystemExit, match="changed"):
        C.do_outcome(tmp_path, entry={O.KEY_CHECK: {"sha256": sha}}, sessions={})


def test_a_stop_reads_the_stopped_cells(tmp_path, monkeypatch):
    picks = {"clean": ["clean"] * 3, "crunch": ["crunch"] * 3}
    _done_world(tmp_path, monkeypatch, picks, [0.0, 0.01, -0.01])
    with pytest.raises(SystemExit):
        C.stop("ocl", O.OCL_STOPS[1], "made up", tmp_path)
    doc, sha = C.do_records(tmp_path)
    assert doc["stopped"] and "stop.json" in doc["files"]
    out, _ = C.do_outcome(tmp_path, entry={O.KEY_CHECK: {"sha256": sha}}, sessions={})
    assert out["ocl"]["code"] == O.OCL_STOPPED and out["parts"]["code"] == "PARTS-stopped"
    assert out["clp"]["code"] == O.CLP_READS or out["clp"]["code"] == O.CLP_OPEN


def test_render_one_is_cmd_renders_processing_of_one_di(tmp_path, monkeypatch):
    """Through the own class's two DIs, `render_one` gives `product_path.cmd_render`'s LUFS and mels exactly (today's
    pick reproduced where the class does not flip): the same stub renders, both paths."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyloudnorm")
    from learn import amp_di_compare as A1
    from learn import audibility_measure as AM
    from learn import local_objective as LO
    from learn import pretrain_set as PS
    from learn import product_path as PA
    from learn import song_bank as SB

    n = int((PS.TRIM_S + PS.SEC_S + 0.5) * PS.SR)
    t = np.arange(n) / PS.SR
    dis = {"di-a": 0.3 * np.sin(2 * np.pi * 220 * t), "di-b": 0.2 * np.sin(2 * np.pi * 330 * t) * (1 + 0.5 * np.sin(t))}

    class R:
        def render(self, di, sel, x):
            lv = 0.5 + 0.1 * len(str(sorted(LO.sdict(x).items()))) % 7 + 0.05 * int(sel)
            return np.asarray(di, np.float64) * lv

        def close(self):
            pass
    a1 = tmp_path / "a1"
    a1.mkdir()
    (a1 / "plan.json").write_text(json.dumps({"stock": {"clean": [{"di": k, "di_path": k, "start_s": 0.0}
                                                                   for k in dis]}}))
    monkeypatch.setattr(A1, "a1_dir", lambda: a1)
    monkeypatch.setattr(PS, "section_audio", lambda p, s: dis[p])
    monkeypatch.setattr(SB, "measure", lambda x: np.asarray(x, np.float64))
    monkeypatch.setattr(LO, "_wait_cap", lambda: None)
    real = AM.fresh_render
    monkeypatch.setattr(AM, "fresh_render", lambda make, di, sel, xp, x: real(R, di, sel, xp, x))
    ans = _answers("clean")
    for a in AMPS:
        ans["answers"][a]["settings"] = {"parameters/outputGain": "0.0", "ac20Amp/ac20Bass": str(0.1 * len(a))}
    d = tmp_path / "song"
    d.mkdir()
    (d / "answers.json").write_text(json.dumps(ans))
    PA.cmd_render(argparse_ns(dir=str(d)))
    z, rec = np.load(d / "renders.npz"), json.loads((d / "renders.json").read_text())
    for a in AMPS:
        x = ans["answers"][a]
        for j, k in enumerate(dis):
            lu_, m8, lu = C.render_one(R, SB.measure(dis[k]).astype(np.float32), x["select"], x["settings"],
                                       ans["model_lufs"])
            assert lu_ == rec["lufs"][a][j] and np.array_equal(m8, z[f"{a}_{j}"])
            assert np.float32(lu) == z[f"{a}_{j}_lufs"][0]


def argparse_ns(**kw):
    import argparse

    return argparse.Namespace(**kw)


def test_a_coded_stop_halts_every_shard_and_later_step(tmp_path, monkeypatch):
    """The PR #730 review, finding 1: after a stop no step starts and no shard takes another song."""
    plan = _clp_plan(tmp_path, [(*SONG, "clean"), ("brdd-1", "made-up-k1", "crunch")])
    C.answers_song(*SONG, plan, tmp_path, _fake_answers())
    calls = _fake_render(monkeypatch)
    with pytest.raises(SystemExit):
        C.stop("clp", O.CLP_STOPS[1], "made up", tmp_path)
    assert C.stop_refusal(tmp_path)
    with pytest.raises(SystemExit, match="stopped"):
        C.do_render(plan, (0, 1), tmp_path, make="MAKE", log=lambda m: None, checks=lambda: None,
                    dis=(DIS, DIS, OWN))
    plan["ocl"] = {"order": ["o1"], "songs": {"o1": {"files": {}}}}
    with pytest.raises(SystemExit, match="stopped"):
        C.do_search(plan, (0, 1), tmp_path, checks=lambda: None)
    with pytest.raises(SystemExit, match="stopped"):
        C.do_answers(plan, tmp_path, run_answers=_fake_answers())
    with pytest.raises(SystemExit, match="stopped"):
        C.do_pick(plan, tmp_path, feats=lambda *a: [1.0])
    with pytest.raises(SystemExit, match="stopped"):
        C.run_guard(tmp_path, {O.KEY: O.declaration()}, (True, "", "c"))
    assert not calls


def test_an_ocl_stop_with_picks_incomplete_reads_stopped(tmp_path, monkeypatch):
    """The PR #730 review, finding 2: an OCL stop while picks were running gives a stopped outcome, not a crash."""
    picks = {"clean": ["clean"] * 3, "crunch": ["crunch"] * 3}
    plan = _done_world(tmp_path, monkeypatch, picks, [0.0, 0.01, -0.01])
    import os

    os.remove(C.clp_dir("brda-1", "c01", tmp_path) / "pick.json")
    with pytest.raises(SystemExit):
        C.stop("ocl", O.OCL_STOPS[1], "made up", tmp_path)
    out = C.outcome_doc(plan, tmp_path, sessions={})
    assert out["clp"] == {"code": None, "why": "picks incomplete"} and out["ocl"]["code"] == O.OCL_STOPPED
    assert out["parts"]["code"] == "PARTS-stopped"


# --- the fold fix (2026-12-16: brda-1's held-out folds 1 and 3 are in NETS_REAL) --------------------------------------------

@pytest.mark.parametrize("fold", [0, 1, 2, 3])
def test_the_rebuild_record_names_the_folds_pinned_net(tmp_path, fold):
    from learn import board_rebuild as RB

    plan, _ = _ocl_plan(tmp_path)                                         # the made-up brda-1 world, planned
    plan["ocl"]["songs"][TAG]["fold"] = fold
    d = C.ocl_prepare(TAG, plan, tmp_path)
    rb = json.loads((d / "rebuild.json").read_text())
    assert rb["fold"] == fold and rb["net_sha256"] == RB.pinned_net(fold) is not None
    assert ("re_eq_folds_0_1_3" in rb) == (fold in (1, 3))                 # brda-1's record's wording for 1 and 3


def test_a_fold_with_no_pinned_net_stops(tmp_path):
    plan, _ = _ocl_plan(tmp_path)                                         # the made-up brda-1 world, planned
    plan["ocl"]["songs"][TAG]["fold"] = 7
    with pytest.raises(SystemExit, match="STOPPED"):
        C.ocl_prepare(TAG, plan, tmp_path)
    assert json.loads(C.stop_path(tmp_path).read_text())["reason"] == O.OCL_STOPS[2]


def test_an_amendment_on_main_lets_the_fixed_commit_run_the_plan(tmp_path):
    C.save_once(C.plan_path(tmp_path), {"commit": "aaa"}, tmp_path)
    d = O.declaration()
    with pytest.raises(SystemExit):
        C.run_guard(tmp_path, {O.KEY: d}, (True, "", "bbb"))
    amend = [{"from": "aaa", "to": "bbb", "fix": "made up"}]
    assert C.run_guard(tmp_path, {O.KEY: d, C.KEY_AMEND: amend}, (True, "", "bbb"))["commit"] == "aaa"
    with pytest.raises(SystemExit):                                       # only the named commit
        C.run_guard(tmp_path, {O.KEY: d, C.KEY_AMEND: amend}, (True, "", "ccc"))


def test_a1_once_amended_the_plans_own_commit_runs_nothing(tmp_path):
    C.save_once(C.plan_path(tmp_path), {"commit": "aaa"}, tmp_path)
    d = O.declaration()
    assert C.run_guard(tmp_path, {O.KEY: d}, (True, "", "aaa"))["commit"] == "aaa"          # before any amendment
    amend = [{"from": "aaa", "to": "bbb", "written_before": {"x": "y"}}]
    with pytest.raises(SystemExit, match="amended: run from"):
        C.run_guard(tmp_path, {O.KEY: d, C.KEY_AMEND: amend}, (True, "", "aaa"))
    assert C.commit_refusal({C.KEY_AMEND: amend}, {"commit": "aaa"}, "bbb") is None


def test_a2_records_take_the_ledger_through_the_guard(tmp_path):
    C.save_once(C.plan_path(tmp_path), {"commit": "aaa"}, tmp_path)
    d = O.declaration()
    with pytest.raises(SystemExit):
        C.records_guard(tmp_path, {}, (True, "", "aaa"))                       # no declaration: refused
    amend = [{"from": "aaa", "to": "bbb", "written_before": {"x": "y"}}]
    with pytest.raises(SystemExit):
        C.records_guard(tmp_path, {O.KEY: d, C.KEY_AMEND: amend}, (True, "", "ccc"))   # neither plan nor amended
    with pytest.raises(SystemExit):
        C.records_guard(tmp_path, {O.KEY: d, C.KEY_AMEND: amend}, (True, "", "aaa"))   # amended: not the plan's
    assert C.records_guard(tmp_path, {O.KEY: d, C.KEY_AMEND: amend}, (True, "", "bbb"))[C.KEY_AMEND] == amend


def test_records_list_the_amendments_and_verify_written_before(tmp_path, monkeypatch):
    picks = {"clean": ["clean"] * 3, "crunch": ["crunch"] * 3}
    _done_world(tmp_path, monkeypatch, picks, [0.0, 0.01, -0.01])
    plan = C.the_plan(tmp_path)
    f = "ocl/o0/score.json"
    good = [{"from": plan.get("commit"), "to": "bbb", "fix": "pinned_net",
             "written_before": {f: C.file_sha(C.croot(tmp_path) / f)}}]
    bad = [{**good[0], "written_before": {f: "0" * 64}}]
    with pytest.raises(SystemExit, match="written_before differs"):
        C.do_records(tmp_path, {C.KEY_AMEND: bad})
    with pytest.raises(SystemExit, match="no written_before"):
        C.do_records(tmp_path, {C.KEY_AMEND: [{"from": plan.get("commit"), "to": "bbb"}]})
    doc, _ = C.do_records(tmp_path, {C.KEY_AMEND: good + [{"from": "other", "to": "x"}]})
    assert doc["commits"] == {"plan": plan.get("commit"), "amendments": good}
