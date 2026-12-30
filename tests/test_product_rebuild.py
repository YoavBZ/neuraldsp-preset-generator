"""The clean route's stage (`learn/product_rebuild.py`): the route decided before any stage (A5), every declared
failure giving brd-model's preset with its reason, A8's inert-effect reset, no git or ledger read (A2), and the same
calls as brda-1's `search_song` on the same stub. CI has no numpy, torch or plugin: those tests skip there."""

import ast
import hashlib
import json
import math
import pathlib
import subprocess

import pytest

from learn import product_rebuild as PR

REPO = pathlib.Path(__file__).resolve().parents[1]


# --- pure ---------------------------------------------------------------------------------------------------------------

def test_the_module_imports_only_the_standard_library_at_module_level():
    tree = ast.parse((REPO / "learn" / "product_rebuild.py").read_text())
    mods = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module.split(".")[0])
    assert mods <= {"__future__", "argparse", "hashlib", "json", "math", "os", "pathlib", "sys", "time"}


def test_routes_mirror_the_boards_current_best_per_class():
    assert PR.ROUTES == {"clean": "rebuild", "crunch": "rebuild"}              # crunch-route plan U3: brd-dyn
    assert PR.route_decision("clean", "stem") == ("rebuild", None)
    assert PR.route_decision("crunch", "stem") == ("rebuild", None)


@pytest.mark.parametrize("version", ["stem_L", "stem_R", "stem_S", "stem_C", "xlst_mdxc"])
def test_only_the_heard_version_takes_the_rebuild_route(version):
    assert PR.route_decision("clean", version) == ("model", "version")
    assert PR.reason_text("version") == "version not heard"


def test_the_delay_reader_and_a_forced_model_take_the_model_route():
    assert PR.route_decision("clean", "stem", delay_reader=True) == ("model", "delay_reader")
    assert PR.route_decision("clean", "stem", route="model") == ("model", "forced")
    assert PR.route_decision("crunch", "stem", route="rebuild") == ("rebuild", None)
    assert PR.route_decision("crunch", "stem_C", route="rebuild") == ("model", "version")
    with pytest.raises(ValueError):
        PR.route_decision("heavy", "stem")
    with pytest.raises(ValueError):
        PR.route_decision("clean", "stem", route="both")


def test_the_printed_line_names_the_route_and_any_fallback():
    assert PR.route_line("rebuild", "clean") == "Route: rebuild and search (clean)"
    assert PR.route_line("model", "crunch", "class") == "Route: the model (crunch)"
    assert PR.route_line("model", "clean", "carrier") == "Route: the model (fallback: the carrier failed its checks)"
    assert PR.route_line("model", "clean", "version") == "Route: the model (version not heard)"


def test_fallback_words_match_the_boards_where_they_are_the_same_failure():
    from learn import board_rebuild as RB

    assert PR.FALLBACKS["carrier"] == RB.FALLBACK_REASONS[0]
    assert PR.FALLBACKS["start_forms"] == RB.FALLBACK_REASONS[1]
    assert PR.FALLBACKS["start_miss"] == RB.FALLBACK_REASONS[2]
    assert not set(PR.FALLBACKS) & set(PR.NOT_ROUTED)


def test_inert_effects_take_brd_models_values_and_only_when_off():
    ans = {"delay/delayActive": "false", "delay/delayTime": 350, "reverb/reverbActive": "false",
           "reverb/reverbDecay": 1.8, "tremolo/tremoloActive": "false", "tremolo/tremoloRate": 4,
           "parameters/doublerActive": "false", "parameters/doublerSpread": 6, "parameters/inputGain": 3.0,
           "amp/bass": 0.7}
    model = dict(ans, **{"delay/delayTime": 500, "reverb/reverbDecay": 1, "tremolo/tremoloRate": 3.8,
                         "parameters/doublerSpread": 5, "parameters/inputGain": -2.0, "amp/bass": 0.2})
    out, changed = PR.reset_inert_effects(ans, model)
    assert out["delay/delayTime"] == 500 and out["reverb/reverbDecay"] == 1 and out["tremolo/tremoloRate"] == 3.8
    assert out["parameters/doublerSpread"] == 5
    assert out["parameters/inputGain"] == 3.0 and out["amp/bass"] == 0.7        # searched settings are kept
    assert sorted(changed) == ["delay/delayTime", "parameters/doublerSpread", "reverb/reverbDecay",
                               "tremolo/tremoloRate"]
    on = dict(ans, **{"delay/delayActive": "true"})
    out, changed = PR.reset_inert_effects(on, model)
    assert out["delay/delayTime"] == 350 and "delay/delayTime" not in changed
    # U1-1: the switches are never reset, even where brd-model's preset had the effect on
    every_on = dict(model, **{k: "true" for k in PR.TIME_EFFECT_KEYS})
    out, changed = PR.reset_inert_effects(ans, every_on)
    assert all(out[k] == "false" for k in PR.TIME_EFFECT_KEYS) and not set(changed) & set(PR.TIME_EFFECT_KEYS)
    assert out["reverb/reverbActive"] == "false" and out["delay/delayTime"] == 500       # parameters still reset


def test_learn_product_path_is_byte_unchanged_since_brd_models_recipe():
    from learn import board_rebuild2 as R2

    r = subprocess.run(["git", "-C", str(REPO), "cat-file", "-e", R2.PRODUCT_COMMIT + "^{commit}"],
                       capture_output=True)
    if r.returncode:
        pytest.skip("brd-model's recipe commit is not in this clone")
    d = subprocess.run(["git", "-C", str(REPO), "diff", "--quiet", R2.PRODUCT_COMMIT, "--", "learn/product_path.py"])
    assert d.returncode == 0


# --- the stage on stubs (numpy) -----------------------------------------------------------------------------------------

MODEL_SETTINGS = {"amp/bass": 0.2, "parameters/outputGain": -1.0, "delay/delayActive": "false", "delay/delayTime": 500,
                  "reverb/reverbActive": "false", "reverb/reverbDecay": 1, "tremolo/tremoloActive": "false",
                  "parameters/doublerActive": "false"}
S_TABLE = {"ac20": {"clean": [-14.0, -16.0], "crunch": [-12.0, -14.0]}}   # S's LUFS on the two stock DIs (stub)
LEVEL_LUFS = (-20.0, -22.0)        # the answer on the stock DIs (stub): clean wants +6 dB, -1.0 -> +5.0


def _dir(tmp_path, cls="clean", version="stem", name="aaaaaaaaaaaa"):
    np = pytest.importorskip("numpy")
    d = tmp_path / name
    d.mkdir()
    rng = np.random.default_rng(1)
    stem = (0.1 * rng.standard_normal(480000)).astype(np.float32)          # the model's 10-s window at 48 kHz
    np.savez(d / "window.npz", mix=stem, stem=stem, sep_mix=stem)
    (d / "window.json").write_text(json.dumps({"version": version}))
    (d / "preset.json").write_text(json.dumps({"amp": "ac20", "select": 0, "settings": MODEL_SETTINGS, "cls": cls}))
    return d


def _avg(tmp_path, ok=True):
    from learn import board_rebuild as RB

    p = tmp_path / "avg.npy"
    p.write_bytes(b"x")
    return p, (lambda q: RB.AVERAGE_SHA if ok else "0" * 64)


def _carrier_ok(x, gin, **_):
    import numpy as np

    return np.asarray(x, np.float32) * 0.5, {"why": None, "finite": True, "samples": len(x), "activity": {"A": 1.0},
                                             "placement_ms": 0.0}


class _Tok:
    """A stub render: where it was made (the carrier or a stock DI's name) and the settings it was made with."""

    def __init__(self, src, settings):
        self.src, self.settings = src, settings


class _Renderer:
    def render(self, x, select, xs):
        from learn import local_objective as LO

        return _Tok(x if isinstance(x, str) else "carrier", LO.sdict(xs))

    def close(self):
        pass


class _Make(str):
    """The stub renderer factory: equal to "MAKE" (the calls' records) and callable (brd-tame's evaluator opens it)."""

    def __call__(self):
        return _Renderer()


class _Judge(str):
    """The stub J0 judge: equal to "JUDGE" (the calls' records) and callable on a stub render (brd-tame's steps)."""

    def __call__(self, y, xs):
        return self.world.value(y.settings), -10.0, "sha-" + str(len(y.settings))


MAKE = _Make("MAKE")


class _World:
    """What the stub renders read (brd-tame's steps). J0 value: `value(settings)`, 0.4 (the stub record's fresh final)
    unless set. Stock-DI LUFS: brd-model's preset (amp/bass at 0.2) at S's (`S_TABLE`, so its shortfall is 0), any
    other at `level_lufs`, each moved by the output gain from brd-model's -1.0. Carrier LUFS: `carrier(settings)`, -20."""

    def __init__(self, cls_of, level_lufs, value=None, carrier=None, stock=None):
        self.cls_of, self.level_lufs = cls_of, level_lufs
        self.value = value or (lambda st: 0.4)
        self.carrier = carrier or (lambda st: -20.0)
        self.base = stock                    # (settings, DI index) -> LUFS at brd-model's gain, or None to choose here

    def stock(self, st, di):
        i = ("DI1", "DI2").index(di)
        g = float(st[PR.OUTPUT]) + 1.0
        if self.base is not None:
            return self.base(st, i) + g
        if str(st.get("amp/bass")) == "0.2":
            return S_TABLE["ac20"][self.cls_of()][i] + g
        return self.level_lufs[i] + g


class _Stubs:
    """The board's search calls, stubbed: what each was called with, and a record built from its inputs. brd-tame's
    steps run for real on stub renders (`_World`); only the replay (no path) and the canonical form (identity) are
    stubbed. `calls["level"]`: each stock-DI render (make, select, settings, di)."""

    def __init__(self, monkeypatch, stage_records=None, start_value=0.5, forms=True, level_lufs=LEVEL_LUFS,
                 value=None, carrier=None, specs=None, stock=None):
        from learn import audibility_measure as AM
        from learn import board_rebuild_run as R
        from learn import board_search_run as BSR
        from learn import board_tame as T
        from learn import board_tame_run as TR

        self.calls = {"stage": [], "start": [], "judge": [], "choose": [], "level": []}
        self.stage_records = list(stage_records or [])
        self.cls = "clean"
        self.world = _World(lambda: self.cls, level_lufs, value, carrier, stock)
        start = {("amp", "bass"): 0.2}

        def choose(settings, amp):
            self.calls["choose"].append((dict(settings), amp))
            return ("gate_on", start, {}) if forms else (None, None, {"gate_on": ["x"], "gate_as_stored": ["y"]})

        def judge(x32, ref, lag, half):
            self.calls["judge"].append((hashlib.sha256(x32.tobytes()).hexdigest(), lag, half))
            j = _Judge("JUDGE")
            j.world = self.world
            return j

        def start_ref(ctx, t, plan, part, x32, judge, start, stem, path=None):
            self.calls["start"].append((dict(part), judge, dict(start)))
            return start_value, 2, 7

        def stage(p, x32, judge, new_renderer, lists, start, sref, tol, log=print, budget=None, **kw):
            self.calls["stage"].append({"p": dict(p), "x32": hashlib.sha256(x32.tobytes()).hexdigest(),
                                        "judge": judge, "renderer": new_renderer, "lists": lists, "start": dict(start),
                                        "sref": sref, "tol": tol, "budget": budget, "kw": kw})
            if self.stage_records:
                return _searched(self.stage_records.pop(0), specs)
            return _searched({"answer": {"select": 0, "settings": dict(MODEL_SETTINGS, **{"amp/bass": 0.9,
                                                                                         "delay/delayTime": 350})},
                              "renders": 262, "final_fresh": {"value": 0.4}, "fallback": None}, specs)

        def fresh(make, di, select, xp, x):
            from learn import local_objective as LO

            if isinstance(di, str):
                self.calls["level"].append((make, select, LO.sdict(x), di))
            return _Tok(di if isinstance(di, str) else "carrier", LO.sdict(x))

        def lufs(y):
            return self.world.carrier(y.settings) if y.src == "carrier" else self.world.stock(y.settings, y.src)

        def read_cls(make, select, settings, amp, cls, dis=None, table=None, real=TR.loudness):
            self.cls = cls
            return real(make, select, settings, amp, cls, dis, table)

        monkeypatch.setattr(BSR, "choose_start", choose)
        monkeypatch.setattr(BSR, "j0_judge", judge)
        monkeypatch.setattr(R, "start_reference", start_ref)
        monkeypatch.setattr(BSR, "stage", stage)
        monkeypatch.setattr(AM, "fresh_render", fresh)
        monkeypatch.setattr(TR, "trim_lufs", lufs)
        monkeypatch.setattr(TR, "loudness", read_cls)
        monkeypatch.setattr(TR, "stock_dis", lambda cls: ([f"{cls}-di-1", f"{cls}-di-2"], ["DI1", "DI2"]))
        monkeypatch.setattr(TR, "s_table", lambda: S_TABLE)
        monkeypatch.setattr(TR, "canon_of", lambda amp: (lambda st: dict(st)))
        monkeypatch.setattr(T, "replay", lambda rec, lists, **kw: {"path_values": {}, "answer_matches": True,
                                                                    "path": []})


def _searched(rec, specs=None):
    """A stub search record with what brd-tame reads of it: the start (brd-model's settings), the searched dims (none
    unless given), step 1's peak bound (none) and a fresh final of 0.4 when the record holds none (as
    `board_search_run.stage` always writes one)."""
    if "answer" not in rec:
        return rec
    return {"start_settings": dict(MODEL_SETTINGS), "searched_dims": list(specs or []), "step1": {"bound": None},
            "final_fresh": {"value": 0.4}, **rec}


def _run(d, tmp_path, carrier=_carrier_ok, avg_ok=True, recipe=None, **kw):
    import numpy as np

    from learn import product_rebuild as P

    p, sha = _avg(tmp_path, avg_ok)
    PR.do_rebuild(d, recipe=recipe or (lambda f, s: np.asarray(s, np.float64) * 2.0))
    real = P.file_sha

    def fsha(q):
        return sha(q) if pathlib.Path(q) == p else real(q)
    P.file_sha = fsha
    try:
        return PR.do_search(d, make=MAKE, lists="LISTS", log=lambda m: None, carrier_checks=carrier,
                            average_path=p, **kw)
    finally:
        P.file_sha = real


def _is_model_fallback(r, code):
    assert r["route"] == "model" and r["reason"] == code and r["fallback"] == PR.FALLBACKS[code]
    assert r["settings"] == MODEL_SETTINGS and r["select"] == 0 and r["amp"] == "ac20"
    assert r["line"] == f"Route: the model (fallback: {PR.FALLBACKS[code]})"
    assert "output_gain" not in r                                 # brd-model's preset keeps its own level (B1)


def test_the_rebuild_route_writes_the_searched_answer_with_the_inert_reset(tmp_path, monkeypatch):
    d = _dir(tmp_path)
    s = _Stubs(monkeypatch)
    r = _run(d, tmp_path)
    assert r["route"] == "rebuild" and r["fallback"] is None and r["line"] == "Route: rebuild and search (clean)"
    assert r["settings"]["amp/bass"] == 0.9 and r["settings"]["delay/delayTime"] == 500
    assert r["settings"]["parameters/outputGain"] == "5.0" and r["output_gain"]["shortfall"] == 0   # B1: +6 dB
    assert r["inert_reset"] == ["delay/delayTime"]
    ans = PR.board_doc(0, dict(MODEL_SETTINGS, **{"amp/bass": 0.9, "delay/delayTime": 350}))
    assert r["answer_sha256"] == PR.preset_sha(ans) == r["hashes"]["answer"]
    assert r["renders"] == 262 + 2 and r["lag_estimate"] == 7
    st = s.calls["stage"][0]
    from learn import scratch_search as SS

    assert st["tol"] == SS.START_TOL and st["budget"] == SS.BUDGET and st["kw"] == {}
    assert st["renderer"] == "MAKE" and st["lists"] == "LISTS" and st["sref"] == 0.5
    assert set(json.loads((d / "route.json").read_text())) >= {"schema", "route", "cls", "fallback", "amp", "select",
                                                               "settings", "renders", "lag_estimate", "hashes"}
    assert PR.do_search(d) == r                                              # written once; a rerun reads it


def test_a_model_class_and_unheard_versions_never_rebuild(tmp_path, monkeypatch):
    _Stubs(monkeypatch)
    monkeypatch.setattr(PR, "ROUTES", {"clean": "rebuild", "crunch": "model"})     # the table before 0.7.133
    r = PR.do_search(_dir(tmp_path, cls="crunch"))
    assert r["route"] == "model" and r["reason"] == "class" and r["fallback"] is None
    assert r["line"] == "Route: the model (crunch)" and r["settings"] == MODEL_SETTINGS
    monkeypatch.undo()
    _Stubs(monkeypatch)
    r = PR.do_search(_dir(tmp_path, version="stem_C", name="bbbbbbbbbbbb"))
    assert r["route"] == "model" and r["reason"] == "version" and r["fallback"] is None
    r = PR.do_search(_dir(tmp_path, name="cccccccccccc"), delay_reader=True)
    assert r["reason"] == "delay_reader"


def test_missing_assets_fall_back(tmp_path, monkeypatch):
    d = _dir(tmp_path)
    _Stubs(monkeypatch)
    monkeypatch.setenv("OMP_NUM_THREADS", "2")
    rb = PR.do_rebuild(d, data=tmp_path / "no-data")
    assert rb["fallback"] == "assets" and not (d / "rebuilt.npy").exists()
    _is_model_fallback(PR.do_search(d), "assets")


def test_a_non_finite_rebuild_falls_back(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    d = _dir(tmp_path)
    _Stubs(monkeypatch)
    _is_model_fallback(_run(d, tmp_path, recipe=lambda f, s: np.full(len(s), np.nan)), "rebuild")


def test_a_wrong_average_falls_back(tmp_path, monkeypatch):
    d = _dir(tmp_path)
    _Stubs(monkeypatch)
    _is_model_fallback(_run(d, tmp_path, avg_ok=False), "average")


def test_a_failed_carrier_falls_back(tmp_path, monkeypatch):
    d = _dir(tmp_path)
    s = _Stubs(monkeypatch)
    r = _run(d, tmp_path, carrier=lambda x, g: (None, {"why": "placed 3 ms off", "finite": True}))
    _is_model_fallback(r, "carrier")
    assert not s.calls["stage"] and not s.calls["start"]                    # no render before the carrier passes


def test_a_blank_search_half_falls_back(tmp_path, monkeypatch):
    from learn import board_ceil as BCE

    d = _dir(tmp_path)
    _Stubs(monkeypatch)
    monkeypatch.setattr(BCE, "blank_refusal", lambda ref: "half A is silent")
    _is_model_fallback(_run(d, tmp_path), "reference")


def test_both_start_forms_sounding_different_falls_back(tmp_path, monkeypatch):
    d = _dir(tmp_path)
    s = _Stubs(monkeypatch, forms=False)
    _is_model_fallback(_run(d, tmp_path), "start_forms")
    assert not s.calls["start"]


def test_a_non_finite_start_score_falls_back(tmp_path, monkeypatch):
    d = _dir(tmp_path)
    s = _Stubs(monkeypatch, start_value=math.inf)
    _is_model_fallback(_run(d, tmp_path), "start_score")
    assert not s.calls["stage"]


def test_a_start_miss_is_rerun_once_then_falls_back(tmp_path, monkeypatch):
    d = _dir(tmp_path)
    miss = {"refused": {"start": {"value": 0.9}}, "renders": 3}
    s = _Stubs(monkeypatch, stage_records=[dict(miss), dict(miss)])
    r = _run(d, tmp_path)
    _is_model_fallback(r, "start_miss")
    assert len(s.calls["stage"]) == 2 and (d / "search.json").exists() and (d / "search-rerun.json").exists()


def test_a_start_miss_that_passes_on_its_rerun_searches(tmp_path, monkeypatch):
    d = _dir(tmp_path)
    ok = {"answer": {"select": 0, "settings": dict(MODEL_SETTINGS, **{"amp/bass": 0.4})}, "renders": 250}
    _Stubs(monkeypatch, stage_records=[{"refused": {"start": {"value": 0.9}}, "renders": 3}, ok])
    r = _run(d, tmp_path)
    assert r["route"] == "rebuild" and r["settings"]["amp/bass"] == 0.4 and r["renders"] == 3 + 2 + 250


def test_time_effects_on_in_the_answer_fall_back(tmp_path, monkeypatch):
    d = _dir(tmp_path)
    wet = {"answer": {"select": 0, "settings": dict(MODEL_SETTINGS, **{"reverb/reverbActive": "true"})},
           "renders": 250}
    _Stubs(monkeypatch, stage_records=[wet])
    _is_model_fallback(_run(d, tmp_path), "time_effects")


def test_the_route_calls_no_git_and_reads_no_ledger(tmp_path, monkeypatch):
    """A2: the stage and the route run with board.git and every git subprocess refused."""
    from learn import board as B

    d = _dir(tmp_path)
    _Stubs(monkeypatch)

    def no(*a, **k):
        raise AssertionError(f"git called: {a}")
    real_run = subprocess.run

    def run(cmd, *a, **k):
        if cmd and str(cmd[0]) == "git":
            raise AssertionError(f"git called: {cmd}")
        return real_run(cmd, *a, **k)
    monkeypatch.setattr(B, "git", no)
    monkeypatch.setattr(B, "branch_entry", no)
    monkeypatch.setattr(subprocess, "run", run)
    ledger = REPO / B.LEDGER_PATH
    real_read = pathlib.Path.read_text

    def read_text(self, *a, **k):
        if self.resolve() == ledger.resolve():
            raise AssertionError("the ledger was read")
        return real_read(self, *a, **k)
    monkeypatch.setattr(pathlib.Path, "read_text", read_text)
    assert _run(d, tmp_path)["route"] == "rebuild"


def test_the_stage_makes_brda1s_calls_on_the_same_stub(tmp_path, monkeypatch):
    """The stage and `board_realamp_run.search_song` on the same inputs: the same start choice, judge, start reference
    and staging arguments, and the same record from the same stub."""
    np = pytest.importorskip("numpy")
    from learn import board_realamp_run as RAR
    from learn import board_rebuild2_run as P2
    from learn import board_rebuild_run as R

    t = "aaaaaaaaaaaa"
    d = _dir(tmp_path, name=t)
    s = _Stubs(monkeypatch)
    route = _run(d, tmp_path)
    mine = json.loads((d / "search.json").read_text())
    part, x32, ref, doc, stem, _ = PR.search_inputs(d)
    monkeypatch.setattr(P2, "song_inputs", lambda ctx, tt, plan: (part, x32, ref, doc, stem))
    monkeypatch.setattr(P2, "start_reference", lambda ctx, tt, plan, p, x, judge, start, st: R.start_reference(
        ctx, tt, plan, p, x, judge, start, st))

    class Ctx:
        log = staticmethod(lambda m: None)

        def renderer(self):
            return "MAKE"

        def lists(self):
            return "LISTS"
    plan = {"sha256": "p", "render_path_decided": "x", "songs": {t: {"cls": "clean", "fold": 2, "entry": "brd-rebuild"}}}
    board = RAR.search_song(Ctx(), t, plan, tmp_path / "board-search.json")
    a, b = s.calls["stage"]
    assert a == b
    assert s.calls["judge"][0] == s.calls["judge"][1] and s.calls["choose"][0] == s.calls["choose"][1]
    assert s.calls["start"][0] == s.calls["start"][1]
    for k in ("answer", "renders", "final_fresh", "fallback", "start_renders", "lag_estimate", "carrier_sha256"):
        assert mine[k] == board[k], k
    assert route["answer_sha256"] == PR.preset_sha(PR.board_doc(board["answer"]["select"], board["answer"]["settings"]))
    assert np.array_equal(np.load(d / "carrier.npy"), x32)


# --- the crunch route's stage (crunch-route plan U1; ledger phase_product_crunch_route) ---------------------------------

def test_the_levelling_and_entry_tables_and_routes_unchanged_until_u3():
    from learn import board_dyn as D

    assert PR.ROUTES == {"clean": "rebuild", "crunch": "rebuild"}               # U3 flipped crunch (A1)
    assert set(PR.LEVELLING) == set(PR.ROUTES) == set(PR.ENTRIES)
    assert PR.LEVELLING == {"clean": "rule", "crunch": "lufs"} and set(PR.LEVELLING.values()) <= set(D.LEVELLINGS)
    assert PR.ENTRIES == {"clean": "brd-rebuild", "crunch": "brd-dyn"} and PR.MODEL_ENTRY == "brd-model"


def test_the_near_silent_warning_only_under_minus_50_db():
    from learn import board_rebuild2 as R2

    assert R2.NO_REBUILD_STEM_DB == -50.0
    assert PR.near_silent_warning(-50.1) and "almost no guitar" in PR.near_silent_warning(-66.8)
    assert PR.near_silent_warning(-float("inf"))
    assert PR.near_silent_warning(-50.0) is None and PR.near_silent_warning(-12.0) is None
    assert PR.near_silent_warning(float("nan")) is None and PR.near_silent_warning(None) is None


def test_a_carrier_of_another_levelling_is_refused():
    assert PR.levelling_refusal({"levelling": "lufs"}, "lufs") is None
    assert PR.levelling_refusal({}, "rule") is None                              # 0.7.132's clean carrier.json
    assert "another route" in PR.levelling_refusal({}, "lufs")
    assert "another route" in PR.levelling_refusal({"levelling": "lufs"}, "rule")


def _crunch_run(d, tmp_path, monkeypatch, carrier=_carrier_ok, **kw):
    """The crunch stage through --route rebuild, its default (lufs) carrier check stubbed by `carrier`."""
    monkeypatch.setattr(PR, "lufs_carrier_checks", carrier)
    return _run(d, tmp_path, carrier=None, route="rebuild", **kw)


def test_crunch_takes_brd_dyns_levelling_and_no_average_pin(tmp_path, monkeypatch):
    from learn import board_build as BB

    d = _dir(tmp_path, cls="crunch")
    _Stubs(monkeypatch)
    seen = []

    def lufs(x, g, **_):
        seen.append(len(x))
        return _carrier_ok(x, g)

    def rule(x, g, **_):
        raise AssertionError("crunch used the clean carrier rule")
    monkeypatch.setattr(BB, "carrier_checks", rule)
    r = _crunch_run(d, tmp_path, monkeypatch, carrier=lufs, avg_ok=False)      # a wrong average: never read
    assert r["route"] == "rebuild" and r["line"] == "Route: rebuild and search (crunch)" and seen
    assert r["entry"] == "brd-dyn" and r["levelling"] == "lufs" and r["warning"] is None
    assert json.loads((d / "carrier.json").read_text())["levelling"] == "lufs"
    assert isinstance(r["stem_rms_db"], float) and r["stem_rms_db"] > -50
    assert PR.do_search(d) == r                                              # written once; a rerun reads it
    with pytest.raises(SystemExit, match="another route"):
        PR.do_carrier(d, levelling="rule")


def test_crunch_takes_the_rebuild_route_by_default(tmp_path, monkeypatch):
    """The crunch-route plan's U3 (0.7.133): auto takes brd-dyn's chain on crunch; a forced model takes none."""
    pytest.importorskip("numpy")
    d = _dir(tmp_path, cls="crunch")
    _Stubs(monkeypatch)
    monkeypatch.setattr(PR, "lufs_carrier_checks", _carrier_ok)
    r = _run(d, tmp_path, carrier=None)                                          # route="auto"
    assert r["route"] == "rebuild" and r["entry"] == "brd-dyn" and r["levelling"] == "lufs"
    r = PR.do_search(_dir(tmp_path, cls="crunch", name="bbbbbbbbbbbb"), route="model")
    assert r["route"] == "model" and r["reason"] == "forced" and r["entry"] == "brd-model" and r["levelling"] is None


@pytest.mark.parametrize("code", ["assets", "rebuild", "carrier", "reference", "start_forms", "start_score",
                                  "start_miss", "time_effects"])
def test_every_crunch_fallback_gives_brd_models_preset(code, tmp_path, monkeypatch):
    """Each declared failure of the crunch route: brd-model's preset with its reason; nothing raises."""
    np = pytest.importorskip("numpy")
    from learn import board_ceil as BCE

    d = _dir(tmp_path, cls="crunch")
    carrier = _carrier_ok
    stubs = {}
    if code == "carrier":
        def carrier(x, g, **_):
            return None, {"why": "placed -3.0 ms off", "finite": True, "placement_ms": -3.0}
    if code == "start_forms":
        stubs["forms"] = False
    if code == "start_score":
        stubs["start_value"] = math.inf
    if code == "start_miss":
        miss = {"refused": {"start": {"value": 0.9}}, "renders": 3}
        stubs["stage_records"] = [dict(miss), dict(miss)]
    if code == "time_effects":
        stubs["stage_records"] = [{"answer": {"select": 0, "settings": dict(MODEL_SETTINGS, **{
            "reverb/reverbActive": "true"})}, "renders": 250}]
    _Stubs(monkeypatch, **stubs)
    if code == "reference":
        monkeypatch.setattr(BCE, "blank_refusal", lambda ref: "half A is silent")
    if code == "assets":
        monkeypatch.setenv("OMP_NUM_THREADS", "2")
        PR.do_rebuild(d, data=tmp_path / "no-data")
        monkeypatch.setattr(PR, "lufs_carrier_checks", carrier)
        r = PR.do_search(d, route="rebuild")
    else:
        recipe = (lambda f, s: np.full(len(s), np.nan)) if code == "rebuild" else None
        r = _crunch_run(d, tmp_path, monkeypatch, carrier=carrier, recipe=recipe)
    _is_model_fallback(r, code)
    assert r["entry"] == "brd-model" and r["levelling"] == "lufs" and r["cls"] == "crunch"
    if code == "carrier":
        assert r["placement_ms"] == -3.0


def test_a_near_silent_stem_warns_and_the_preset_is_unchanged(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    d = _dir(tmp_path, cls="crunch")
    w = dict(np.load(d / "window.npz"))
    quiet = (w["stem"] * 1e-3).astype(np.float32)                                # about -80 dB rms
    np.savez(d / "window.npz", mix=w["mix"], stem=quiet, sep_mix=w["sep_mix"])
    _Stubs(monkeypatch)
    r = _crunch_run(d, tmp_path, monkeypatch, carrier=lambda x, g, **_: (None, {"why": "silent", "finite": True}))
    assert r["stem_rms_db"] < -50 and "almost no guitar" in r["warning"]
    _is_model_fallback(r, "carrier")
    loud = PR.do_search(_dir(tmp_path, cls="crunch", name="bbbbbbbbbbbb"), route="model")
    assert loud["warning"] is None and loud["stem_rms_db"] > -50


def test_the_crunch_carrier_record_equals_brdd1s_on_the_same_arrays(tmp_path):
    """The product's crunch carrier check (no stub) with the reading brdd-1 was sealed under, against brdd-1's
    `PageDyn.carrier_checks` on the same `silence_plus` arrays: the same carrier and the same check. (The product's own
    reading of the place: tests/test_carrier_placement.py.)"""
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyloudnorm")
    from learn import board_dyn_page_run as BDR
    from learn import board_rebuild_run as R
    from learn import carrier_placement as CP
    from learn import scratch_search as SS

    d = _dir(tmp_path, cls="crunch")
    PR.do_rebuild(d, recipe=lambda f, s: np.asarray(s, np.float64) * 0.5)
    cj = PR.do_carrier(d, levelling="lufs", placement=CP.ENVELOPE)
    car, chk = BDR.PAGE.carrier_checks(R.silence_plus(np.load(d / "rebuilt.npy")), R.silence_plus(PR.stem_of(d)))
    assert cj["levelling"] == "lufs"
    assert cj["check"] == {k: chk.get(k) for k in ("why", "finite", "samples", "activity", "placement_ms")}
    assert cj["carrier_sha256"] == (None if car is None else SS.npy_sha(np.asarray(car, np.float32)))


def test_the_clean_route_json_equals_0_7_132s_on_the_same_stub(tmp_path, monkeypatch):
    """The clean route unchanged: 0.7.132's product_rebuild (main at fcbdcd45) and this one, on copies of the same stub
    folder, write the same route.json and carrier.json but for the added fields."""
    import importlib.util
    import shutil

    np = pytest.importorskip("numpy")
    r = subprocess.run(["git", "-C", str(REPO), "show", "fcbdcd45:learn/product_rebuild.py"], capture_output=True,
                       text=True)
    if r.returncode:
        pytest.skip("0.7.132's product_rebuild is not in this clone")
    src = tmp_path / "product_rebuild_0_7_132.py"
    src.write_text(r.stdout)
    spec = importlib.util.spec_from_file_location("product_rebuild_0_7_132", src)
    old = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(old)
    d = _dir(tmp_path)
    PR.do_rebuild(d, recipe=lambda f, s: np.asarray(s, np.float64) * 2.0)
    d_old = tmp_path / "old" / d.name
    shutil.copytree(d, d_old)
    p, sha = _avg(tmp_path)
    outs = []
    for mod, folder in ((PR, d), (old, d_old)):
        _Stubs(monkeypatch)
        real = mod.file_sha
        monkeypatch.setattr(mod, "file_sha", lambda q, real=real: sha(q) if pathlib.Path(q) == p else real(q))
        outs.append(mod.do_search(folder, make=MAKE, lists="LISTS", log=lambda m: None, carrier_checks=_carrier_ok,
                                  average_path=p))
    new, was = outs
    added = {"entry", "levelling", "stem_rms_db", "warning", "output_gain", "tame"}  # output_gain: B1 (0.7.139);
    #                                                                                  tame: brd-tame (0.7.140)
    assert new["route"] == "rebuild" and new["entry"] == "brd-rebuild" and new["levelling"] == "rule"
    assert set(new) == set(was) | added
    out = "parameters/outputGain"
    assert new["settings"][out] == "5.0" and was["settings"][out] == -1.0                  # the level step alone
    assert {k: v for k, v in new["settings"].items() if k != out} == {k: v for k, v in was["settings"].items()
                                                                      if k != out}
    assert {k: v for k, v in new.items() if k not in added | {"time", "settings"}} == \
        {k: v for k, v in was.items() if k not in ("time", "settings")}
    cn, co = (json.loads((f / "carrier.json").read_text()) for f in (d, d_old))
    assert cn.pop("levelling") == "rule" and cn == co


def test_the_crunch_stage_makes_brdd1s_calls_on_the_same_stub(tmp_path, monkeypatch):
    """The crunch stage (--route rebuild) and brdd-1's `board_rebuild2_run.search_song` under `PageDyn` on the same
    inputs: the same start choice, judge, start reference and staging arguments, and the same record."""
    np = pytest.importorskip("numpy")
    from learn import board_dyn_page_run as BDR
    from learn import board_rebuild2_run as P2
    from learn import board_rebuild_run as R

    t = "aaaaaaaaaaaa"
    d = _dir(tmp_path, cls="crunch", name=t)
    s = _Stubs(monkeypatch)
    route = _crunch_run(d, tmp_path, monkeypatch)
    mine = json.loads((d / "search.json").read_text())
    part, x32, ref, doc, stem, _ = PR.search_inputs(d)
    monkeypatch.setattr(P2, "song_inputs", lambda ctx, tt, plan: (part, x32, ref, doc, stem))
    monkeypatch.setattr(P2, "start_reference", lambda ctx, tt, plan, p, x, judge, start, st: R.start_reference(
        ctx, tt, plan, p, x, judge, start, st))

    class Ctx:
        log = staticmethod(lambda m: None)
        pg = BDR.PAGE

        def renderer(self):
            return "MAKE"

        def lists(self):
            return "LISTS"
    plan = {"sha256": "p", "songs": {t: {"cls": "crunch", "fold": 2, "flag": False}}}
    board = P2.search_song(Ctx(), t, plan, tmp_path / "board-search.json")
    a, b = s.calls["stage"]
    assert a == b and BDR.PAGE.search_kw(Ctx()) == {}
    assert s.calls["judge"][0] == s.calls["judge"][1] and s.calls["choose"][0] == s.calls["choose"][1]
    assert s.calls["start"][0] == s.calls["start"][1]
    for k in ("answer", "renders", "final_fresh", "fallback", "start_renders", "lag_estimate", "carrier_sha256"):
        assert mine[k] == board[k], k
    assert route["entry"] == "brd-dyn"
    assert route["answer_sha256"] == PR.preset_sha(PR.board_doc(board["answer"]["select"], board["answer"]["settings"]))
    assert np.array_equal(np.load(d / "carrier.npy"), x32)


def test_the_crunch_route_calls_no_git_and_reads_no_ledger(tmp_path, monkeypatch):
    """A2 for crunch: the stage through --route rebuild with board.git and every git subprocess refused."""
    from learn import board as B

    d = _dir(tmp_path, cls="crunch")
    _Stubs(monkeypatch)

    def no(*a, **k):
        raise AssertionError(f"git called: {a}")
    real_run = subprocess.run

    def run(cmd, *a, **k):
        if cmd and str(cmd[0]) == "git":
            raise AssertionError(f"git called: {cmd}")
        return real_run(cmd, *a, **k)
    monkeypatch.setattr(B, "git", no)
    monkeypatch.setattr(B, "branch_entry", no)
    monkeypatch.setattr(subprocess, "run", run)
    ledger = REPO / B.LEDGER_PATH
    real_read = pathlib.Path.read_text

    def read_text(self, *a, **k):
        if self.resolve() == ledger.resolve():
            raise AssertionError("the ledger was read")
        return real_read(self, *a, **k)
    monkeypatch.setattr(pathlib.Path, "read_text", read_text)
    r = _crunch_run(d, tmp_path, monkeypatch)
    assert r["route"] == "rebuild" and r["entry"] == "brd-dyn"


# --- the output level (B1, 0.7.139): F84's rule on the rebuild route's preset; outputGain only ---------------------------

def test_the_level_record_is_loudness_steps_rule_with_the_clamp_and_its_shortfall():
    from learn import loudness_step as L

    assert PR.OUTPUT == L.OUTPUT and L.RANGE == (-24.0, 24.0)
    r = PR.level_record("5.0", [-10.0, -12.0], [-14.0, -15.0])                   # wants +3.5: inside the range
    assert (r["from"], r["to"], r["shortfall"]) == (5.0, 8.5, 0.0) and r["wanted"] == pytest.approx(3.5)
    assert r["range"] == [-24.0, 24.0] and r["s_lufs"] == [-10.0, -12.0] and r["lufs"] == [-14.0, -15.0]
    hi = PR.level_record(11.8, [-10.0, -10.0], [-55.0, -55.0])                   # wants +45: clamped at +24
    assert hi["to"] == 24.0 and hi["shortfall"] == pytest.approx(32.8) and hi["wanted"] == pytest.approx(45.0)
    lo = PR.level_record(5.0, [-40.0, -40.0], [-5.0, -5.0])                      # wants -35: clamped at -24
    assert lo["to"] == -24.0 and lo["shortfall"] == pytest.approx(-6.0)
    assert PR.level_record(3.0, [-9.0], [-9.04])["to"] == 3.0                     # on the plugin's 0.1 dB grid
    assert (r["to"], r["wanted"], r["shortfall"]) == L.matched_gain(5.0, [-10.0, -12.0], [-14.0, -15.0])


def test_the_output_record_is_the_rule_on_the_trims_last_measurement():
    own = {"from": -1.0, "to": 5.0, "wanted": 6.0, "short": 0.0, "lufs": [-20.0, -22.0], "stock": ["a", "b"],
           "renders": 4}
    r = PR.output_record(own, [-14.0, -16.0])
    assert r == {**PR.level_record(-1.0, [-14.0, -16.0], [-20.0, -22.0]), "stock": ["a", "b"], "renders": 4}
    with pytest.raises(SystemExit, match="not the trim's"):
        PR.output_record({**own, "to": 4.0}, [-14.0, -16.0])


def test_the_shipped_form_is_board_tame_runs_and_brd_tames_rung_is_0_05():
    from learn import board_tame as T
    from learn import board_tame_run as TR

    model = dict(MODEL_SETTINGS, **{"parameters/gateActive": "true", "parameters/gateThreshold": "-62.5"})
    ans = dict(MODEL_SETTINGS, **{"amp/bass": 0.9, "delay/delayTime": 350, "parameters/gateActive": "false",
                                  "parameters/gateThreshold": "-80"})
    for cls in ("clean", "crunch"):
        pre = {"cls": cls, "settings": model}
        got, changed = PR.shipped(ans, pre)
        assert got == TR.ship(ans, pre) and changed == ["delay/delayTime"]
        assert got["parameters/gateActive"] == "true" and got["amp/bass"] == 0.9 and got["delay/delayTime"] == 500
    assert T.EPS == 0.05 and T.LEVEL_TOL_DB == 1.0 and TR.REFERENCE_RERUNS == 1


def test_the_route_line_names_a_clamped_shortfall_only():
    assert PR.level_note(None) == "" and PR.level_note({"to": 8.5, "shortfall": 0.0}) == ""
    assert PR.route_line("rebuild", "clean", level={"to": 8.5, "shortfall": 0.0}) == "Route: rebuild and search (clean)"
    assert PR.route_line("rebuild", "crunch", level={"to": 24.0, "shortfall": 21.34}) == \
        "Route: rebuild and search (crunch); output gain clamped at +24.0 dB, +21.3 dB short"
    assert PR.route_line("model", "clean", "carrier", level={"to": 24.0, "shortfall": 3.0}) == \
        "Route: the model (fallback: the carrier failed its checks)"


def test_the_level_is_measured_on_the_preset_as_written():
    model = {"parameters/gateActive": "true", "parameters/gateThreshold": "-62.5", "amp/bass": 0.2}
    ans = {"parameters/gateActive": "false", "parameters/gateThreshold": "-80", "amp/bass": 0.9}
    got = PR.shipped_settings(ans, model, "clean")
    assert got == {"parameters/gateActive": "true", "parameters/gateThreshold": "-62.5", "amp/bass": 0.9}
    assert PR.shipped_settings(ans, model, "crunch") == got and ans["amp/bass"] == 0.9
    assert PR.GATE_FROM == {"clean": "model", "crunch": "model"}


BASS = {"module": "amp", "key": "bass", "kind": "cont", "lo": 0.0, "hi": 1.0}
MID = {"module": "amp", "key": "mid", "kind": "cont", "lo": 0.0, "hi": 1.0}


def _two_keys(d):
    """brd-model's preset with amp/mid at 0.5; the search's answer moves bass to 0.9 and mid to 0.7."""
    pre = json.loads((d / "preset.json").read_text())
    model = dict(MODEL_SETTINGS, **{"amp/mid": 0.5})
    (d / "preset.json").write_text(json.dumps(dict(pre, settings=model)))
    return {"answer": {"select": 0, "settings": dict(model, **{"amp/bass": 0.9, "amp/mid": 0.7})}, "renders": 262,
            "final_fresh": {"value": 0.4}, "fallback": None, "start_settings": model}


def _cheap_mid(st):
    """J0: mid back at 0.5 costs ln 1.03 (inside 0.05: trimmed); bass back at 0.2 costs ln 1.5 (kept)."""
    return 0.4 * (1.03 if str(st.get("amp/mid")) == "0.5" else 1.0) * (1.5 if str(st.get("amp/bass")) == "0.2" else 1.0)


@pytest.mark.parametrize("cls", ["clean", "crunch"])
def test_both_rebuild_routes_trim_back_then_set_the_output_level_last(cls, tmp_path, monkeypatch):
    """brd-tame (0.7.140) on both routes: the trim-back puts mid back (inside 0.05) and keeps bass; the output level
    is measured on the trimmed preset, after the trim, and is the shipped gain; search.json is the search's."""
    pytest.importorskip("numpy")
    d = _dir(tmp_path, cls=cls)
    rec = _two_keys(d)
    s = _Stubs(monkeypatch, stage_records=[dict(rec)], specs=[BASS, MID], value=_cheap_mid)
    monkeypatch.setattr(PR, "lufs_carrier_checks", _carrier_ok)
    r = _run(d, tmp_path, carrier=None if cls == "crunch" else _carrier_ok)
    want = {"clean": 6.0, "crunch": 8.0}[cls]                                    # S_TABLE less LEVEL_LUFS
    assert r["route"] == "rebuild" and r["entry"] == PR.ENTRIES[cls] and r["fallback"] is None
    assert r["settings"]["amp/mid"] == 0.5 and r["settings"]["amp/bass"] == 0.9          # mid trimmed, bass kept
    tm = r["tame"]
    assert tm["eps"] == 0.05 and tm["kept"] == "trim" and len(tm["passes"]) == 1
    assert [st["key"] for st in tm["passes"][0]["trim"]["steps"]] == ["amp/mid"]
    assert tm["reference"]["ln"] == 0.0 and tm["model_level"]["short"] == 0.0
    model_renders, *rest = [s.calls["level"][i:i + 2] for i in range(0, len(s.calls["level"]), 2)]
    assert [c[2] for c in model_renders] == [json.loads((d / "preset.json").read_text())["settings"]] * 2
    last = rest[-1]                                                               # the output level: the last renders
    assert [c[3] for c in last] == ["DI1", "DI2"] and all(c[0] == "MAKE" and c[1] == 0 for c in last)
    assert [c[2] for c in last] == [dict(r["settings"], **{PR.OUTPUT: -1.0})] * 2          # the trimmed preset
    lv = r["output_gain"]
    assert lv["from"] == -1.0 and lv["to"] == -1.0 + want and lv["shortfall"] == 0.0 and lv["renders"] == 4
    assert lv["stock"] == [f"{cls}-di-1", f"{cls}-di-2"] and lv["s_lufs"] == S_TABLE["ac20"][cls]
    own = tm["passes"][-1]["level"]                                              # the trim's last measurement
    assert lv["lufs"] == own["lufs"] == list(LEVEL_LUFS) and lv["to"] == own["to"] and own["short"] == 0.0
    assert r["settings"][PR.OUTPUT] == f"{-1.0 + want:.1f}" and r["renders"] == 262 + 2     # the search's renders
    assert tm["preset_sha256"] == PR.preset_sha(PR.board_doc(0, r["settings"]))
    assert json.loads((d / "search.json").read_text())["answer"] == rec["answer"]       # the search's record as made
    assert r["answer_sha256"] == PR.preset_sha(PR.board_doc(0, rec["answer"]["settings"]))
    assert json.loads((d / "route.json").read_text())["output_gain"] == lv


def test_a_preset_far_below_level_is_repaired_by_the_output_gain(tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    d = _dir(tmp_path)
    _Stubs(monkeypatch, level_lufs=(-35.0, -37.0))                               # wants +21: inside the range
    r = _run(d, tmp_path)
    assert r["route"] == "rebuild" and r["settings"][PR.OUTPUT] == "20.0" and r["output_gain"]["shortfall"] == 0.0


def test_a_preset_the_carrier_hears_far_below_level_is_repaired_by_the_trim_back(tmp_path, monkeypatch):
    """The audit's case (a clean answer -49.6 LUFS on the carrier, 38 dB under brd-model): bass at 0.9 plays 30 dB
    quieter on the carrier and 40 dB on the stock DIs. Putting it back costs ln 1.5, past 0.05, so the walk alone would
    keep it; the level repair puts it back whatever the rung, and the output level then plays it at S's loudness."""
    pytest.importorskip("numpy")
    d = _dir(tmp_path)

    def quiet(st):
        return str(st.get("amp/bass")) == "0.9"
    s = _Stubs(monkeypatch, specs=[BASS], value=_cheap_mid, carrier=lambda st: -50.0 if quiet(st) else -20.0,
               stock=lambda st, i: (-60.0, -62.0)[i] if quiet(st) else (-14.0, -16.0)[i])
    r = _run(d, tmp_path)
    tm = r["tame"]
    assert r["route"] == "rebuild" and r["settings"]["amp/bass"] == 0.2
    assert tm["passes"][0]["trim"]["level"]["repaired"] is True
    assert [st["kind"] for st in tm["passes"][0]["trim"]["steps"]] == ["repair"]
    assert r["output_gain"]["shortfall"] == 0.0 and r["output_gain"]["lufs"] == [-14.0, -16.0]
    assert len(s.calls["level"]) == 4                                             # brd-model's, then the preset's


def test_a_clamp_within_brd_models_shortfall_plus_1_db_ships_and_is_printed(tmp_path, monkeypatch, capsys):
    pytest.importorskip("numpy")
    d = _dir(tmp_path)
    _Stubs(monkeypatch, level_lufs=(-39.5, -41.5))                               # wants +25.5: +24, 0.5 dB short
    r = _run(d, tmp_path)
    lv = r["output_gain"]
    assert r["route"] == "rebuild" and r["fallback"] is None and r["settings"][PR.OUTPUT] == "24.0"
    assert lv["to"] == 24.0 and lv["shortfall"] == pytest.approx(0.5) and r["tame"]["passes"][-1]["level_ok"]
    assert r["line"] == "Route: rebuild and search (clean); output gain clamped at +24.0 dB, +0.5 dB short"
    monkeypatch.setattr(PR, "do_search", lambda *a, **k: r)
    PR.cmd_search(type("A", (), {"dir": d, "route": "auto", "delay_reader": False, "data_dir": None})())
    assert "+0.5 dB short" in capsys.readouterr().out


def test_a_preset_left_far_below_level_is_refused_never_shipped(tmp_path, monkeypatch):
    """The stock DIs hear the answer 45 dB under S and nothing searched can be put back: the output gain stops at +24
    dB, 22 dB short (brd-model's own is 0), so the level condition fails twice and the preset is brd-model's."""
    pytest.importorskip("numpy")
    d = _dir(tmp_path)
    s = _Stubs(monkeypatch, level_lufs=(-60.0, -62.0))
    r = _run(d, tmp_path)
    _is_model_fallback(r, "tame_level")
    tm = r["tame"]
    assert tm["kept"] == "fallback" and len(tm["passes"]) == 2
    assert all(not p["level_ok"] for p in tm["passes"]) and tm["passes"][-1]["level"]["to"] == 24.0
    assert len(s.calls["level"]) == 6 and r["renders"] == 262 + 2


def test_a_reference_miss_is_rerun_once_then_gives_brd_models_preset(tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    d = _dir(tmp_path)
    s = _Stubs(monkeypatch, value=lambda st: 0.5)                                # the fresh final was 0.4
    r = _run(d, tmp_path)
    _is_model_fallback(r, "tame_reference")
    assert r["tame"]["reference"]["attempt"] == 1 and r["tame"]["reference"]["ln"] == pytest.approx(math.log(1.25))
    assert len(s.calls["level"]) == 2                                             # brd-model's level only


def test_a_search_record_that_does_not_replay_gives_brd_models_preset(tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    from learn import board_tame as T

    d = _dir(tmp_path)
    s = _Stubs(monkeypatch)

    def no(rec, lists, **kw):
        raise T.ReplayMismatch("trial 3 differs")
    monkeypatch.setattr(T, "replay", no)
    r = _run(d, tmp_path)
    _is_model_fallback(r, "tame_replay")
    assert r["tame"]["replay_error"] == "trial 3 differs" and not s.calls["level"]


def test_every_tame_fallback_has_words_and_none_is_a_route_reason():
    assert PR.TAME_FALLBACKS == ("tame_replay", "tame_reference", "tame_level")
    for code in PR.TAME_FALLBACKS:
        assert PR.FALLBACKS[code] and PR.route_line("model", "clean", code) == \
            f"Route: the model (fallback: {PR.FALLBACKS[code]})"
    assert not set(PR.FALLBACKS) & set(PR.NOT_ROUTED)


def test_no_fallback_renders_a_level(tmp_path, monkeypatch):
    d = _dir(tmp_path)
    s = _Stubs(monkeypatch)
    _is_model_fallback(_run(d, tmp_path, carrier=lambda x, g: (None, {"why": "off", "finite": True})), "carrier")
    r = PR.do_search(_dir(tmp_path, name="bbbbbbbbbbbb"), route="model")
    assert r["route"] == "model" and "output_gain" not in r and not s.calls["level"]


def test_a_bottom_clamp_says_too_loud_not_short():
    assert PR.level_note({"to": -24.0, "shortfall": -6.04}) == "; output gain clamped at -24.0 dB, 6.0 dB too loud"
    assert PR.level_note({"to": 24.0, "shortfall": 6.04}) == "; output gain clamped at +24.0 dB, +6.0 dB short"
    lo = PR.level_record(5.0, [-40.0, -40.0], [-5.0, -5.0])
    assert PR.route_line("rebuild", "clean", level=lo) == \
        "Route: rebuild and search (clean); output gain clamped at -24.0 dB, 6.0 dB too loud"


def test_a_silent_stock_render_is_refused():
    assert PR.silent_refusal([-15.0, -12.3]) is None and PR.silent_refusal([-69.9, -60.0]) is None
    for bad in ([-70.0, -12.0], [-12.0, float("-inf")], [float("nan"), -12.0], [-12.0, None]):
        assert "silent or failed" in PR.silent_refusal(bad)


@pytest.mark.parametrize("lufs", [(-70.0, -20.0), (-20.0, -75.0)])
def test_a_silent_level_render_stops_before_route_json(lufs, tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    d = _dir(tmp_path)
    s = _Stubs(monkeypatch, level_lufs=lufs)
    with pytest.raises(SystemExit, match="silent or failed"):
        _run(d, tmp_path)
    assert (d / "search.json").exists() and not (d / "route.json").exists()
    assert len(s.calls["level"]) == 6                                             # brd-model's, then two passes
    s2 = _Stubs(monkeypatch)                                                     # the rerun: brd-tame's steps only
    r = _run(d, tmp_path)
    assert r["route"] == "rebuild" and r["output_gain"]["to"] == 5.0 and not s2.calls["stage"]


def test_a_silent_brd_model_level_stops_before_route_json(tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    d = _dir(tmp_path)
    s = _Stubs(monkeypatch, stock=lambda st, i: -80.0)
    with pytest.raises(SystemExit, match="brd-model's level: .*silent or failed"):
        _run(d, tmp_path)
    assert not (d / "route.json").exists() and len(s.calls["level"]) == 2
