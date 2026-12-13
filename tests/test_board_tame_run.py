"""brd-tame's Phase 2 runner (`learn/board_tame_run.py`): the guards, the level condition on the stock DIs, the
evaluator's cache, and the whole song path on a made-up data root with a stub renderer: the locked search (B4 held at
run time), the trim-back on the product's record and on the locked record, the reference check, the fallbacks.
Test keys are plainly made up; numpy behind importorskip."""

import json
import math

import pytest

from learn import board_tame as T
from learn import board_tame_run as TR

from tests.test_board_tame import LISTS, _search, _Stub, _stub_cen   # noqa: F401  (the stub world)


def test_the_guards():
    assert TR.declared_refusal({}) and TR.declared_refusal({T.KEY: {"declared": "x"}}) is None
    assert TR.code_refusal(False, "") and TR.code_refusal(True, " M learn/x.py\n") and TR.code_refusal(True, "") is None
    assert TR.plan_commit_refusal({"commit": "a" * 40}, "b" * 40) and TR.plan_commit_refusal({"commit": "a"}, "a") is None


def test_writes_stay_under_board_tame(tmp_path):
    assert TR.write_refusal(tmp_path / "board-tame" / "released" / "x.json", tmp_path) is None
    assert TR.write_refusal(tmp_path / "auditions" / "x.json", tmp_path)
    with pytest.raises(SystemExit):
        TR.save_once(tmp_path / "auditions" / "x.json", {}, tmp_path)


def test_the_stock_di_level_condition():
    model = {"short": 0.9}
    assert TR.level_ok({"short": 1.9}, model) == (True, 0.0)
    ok, extra = TR.level_ok({"short": 5.6}, model)
    assert not ok and abs(extra - 3.7) < 1e-12
    ok, extra = TR.level_ok({"short": -3.0}, {"short": 0.0})                  # too loud: the sign says which way
    assert not ok and abs(extra + 2.0) < 1e-12


def test_the_evaluator_renders_a_canonical_setting_once():
    class R:
        made = 0

        def __init__(self):
            R.made += 1
            self.n = 0

        def render(self, di, sel, x):
            self.n += 1
            return np.full(48000 * 11, 0.1 + 0.1 * float(x.get(("a", "b"), 0)))

        def close(self):
            pass
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyloudnorm")
    ev = TR.Evaluator(R, np.ones(48000 * 11), 0, lambda y, xs: (1.0 + y[0], -10.0, "sha"),
                      lambda s: {**s, "a/c": "0"}, {"a/b": "0"})
    ev({"a/b": "1", "a/c": "5"})
    ev({"a/b": "1", "a/c": "7"})                                                 # canonically the same: cached
    assert ev.renders == 2 and R.made == 1                                       # the priming render and one more


# --- the song path on a stub ------------------------------------------------------------------------------------------------

TAG = "made-up-song"


def _world(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyloudnorm")
    from learn import local_objective as LO
    from learn import product_rebuild as PR

    rec = _search(monkeypatch, lock=False, budget=50)
    pre = {"amp": "ac20", "select": 0, "cls": "clean", "settings": dict(rec["start_settings"])}
    pre["settings"]["parameters/outputGain"] = "10.0"
    settings, _ = PR.reset_inert_effects(rec["answer"]["settings"], pre["settings"])
    d = tmp_path / T.RELEASED_DIR / TAG
    d.mkdir(parents=True)
    (d / "preset.json").write_text(json.dumps(pre))
    (d / "search.json").write_text(json.dumps({**rec, "carrier_sha256": "x"}))
    (d / "route.json").write_text(json.dumps({"schema": "product-route-1", "route": "rebuild", "select": 0,
                                              "settings": settings, "cls": "clean"}))
    lv = {"model": {"from": 10.0, "to": 10.0, "wanted": 0.0, "short": 0.0, "w": 10.0},
          "product": {"short": 0.0, "fits": True}}
    TR.save_once(TR.levels_path(TAG, tmp_path), lv, tmp_path)

    def fake_loudness(make, select, settings, amp, cls, dis=None, table=None):
        return {"from": float(settings.get("parameters/outputGain", 10.0)), "to": 12.3, "wanted": 2.3, "short": 0.0,
                "w": 12.3, "lufs": [-20.0, -21.0], "stock": ["a", "b"], "renders": 4}
    monkeypatch.setattr(TR, "loudness", fake_loudness)
    x32 = np.ones(48000 * 12, np.float32)
    start = LO.tdict(rec["start_settings"])
    inputs = ({"pkey": TAG, "amp": "ac20", "select": 0}, x32, np.zeros(len(x32)),
              {"amp": "ac20", "select": 0, "settings": pre["settings"]}, np.zeros(len(x32)), None)
    plan = {"songs": {TAG: {"start_form": "gate-on", "route": "rebuild"}}, "render_path": "stub"}
    return rec, pre, inputs, plan, start


def test_the_trim_on_the_products_record(tmp_path, monkeypatch):
    rec, pre, inputs, plan, _ = _world(tmp_path, monkeypatch)
    body = TR.trim_song(TAG, "tame", plan, tmp_path, make=_Stub, lists=LISTS, inputs=inputs, log=lambda *a: None)
    assert body["kept"] in ("trim", "search_answer") and body["fallback"] is None
    assert body["reference"]["ln"] <= 0.005 and body["renders"] > 0
    p = json.loads(TR.preset_path(TAG, T.TAME, tmp_path).read_text())
    assert p["settings"]["parameters/outputGain"] == "12.3"                     # the loudness step's gain
    tb = body["passes"][-1]["trim"]
    assert tb["loss"] <= T.EPS + 1e-12 and set(tb["left"]) <= set(tb["moved"])
    shipped = TR.ship(rec["answer"]["settings"], pre)
    changed = {k for k in p["settings"] if p["settings"][k] != shipped.get(k)} - {"parameters/outputGain"}
    assert changed <= set(tb["moved"]) | set(body["passes"][-1]["tidied"])     # only moved keys went back
    assert TR.trim_song(TAG, "tame", plan, tmp_path) == body                    # written once


def test_a_reference_miss_falls_back_to_brd_models_preset(tmp_path, monkeypatch):
    rec, pre, inputs, plan, _ = _world(tmp_path, monkeypatch)
    d = TR.product_dir(TAG, tmp_path)
    bad = json.loads((d / "search.json").read_text())
    bad["final_fresh"]["value"] *= math.exp(0.02)
    (d / "search.json").write_text(json.dumps(bad))
    body = TR.trim_song(TAG, "tame", plan, tmp_path, make=_Stub, lists=LISTS, inputs=inputs, log=lambda *a: None)
    assert body["fallback"] == "reference" and body["reference"]["attempt"] == 1
    p = json.loads(TR.preset_path(TAG, T.TAME, tmp_path).read_text())
    assert p["settings"] == pre["settings"] and p["fallback"] == "reference"


def test_a_stock_di_level_miss_goes_back_once_then_falls_back(tmp_path, monkeypatch):
    rec, pre, inputs, plan, _ = _world(tmp_path, monkeypatch)
    calls = []

    def short_loudness(make, select, settings, amp, cls, dis=None, table=None):
        calls.append(1)
        return {"from": 10.0, "to": 24.0, "wanted": 30.0, "short": 16.0, "w": 40.0, "lufs": [-40.0, -41.0],
                "stock": ["a", "b"], "renders": 4}
    monkeypatch.setattr(TR, "loudness", short_loudness)
    body = TR.trim_song(TAG, "tame", plan, tmp_path, make=_Stub, lists=LISTS, inputs=inputs, log=lambda *a: None)
    assert body["fallback"] == "level" and len(calls) <= 2
    assert len(body["passes"]) == 2 or body["passes"][-1].get("fallback") == "level"


def test_the_locked_search_and_its_trim(tmp_path, monkeypatch):
    rec, pre, inputs, plan, start = _world(tmp_path, monkeypatch)
    from learn import board_search_run as BSR

    form, st, _ = BSR.choose_start(pre["settings"], "ac20")
    plan["songs"][TAG]["start_form"] = form
    lock = TR.lock_song(TAG, plan, tmp_path, make=_Stub, lists=LISTS, inputs=inputs, log=lambda *a: None)
    assert "answer" in lock and TR.lock_problems(lock, "ac20") == []
    assert TR.lock_done(TAG, tmp_path)
    s, a = lock["start_settings"], lock["answer"]["settings"]
    assert all(a.get(k) == s.get(k) for k in T.locked_keys("ac20"))
    body = TR.trim_song(TAG, "lock", plan, tmp_path, make=_Stub, lists=LISTS, inputs=inputs, log=lambda *a: None)
    assert body["fallback"] is None and body["entry"] == T.TAME_LOCK
    p = json.loads(TR.preset_path(TAG, T.TAME_LOCK, tmp_path).read_text())
    assert all(p["settings"].get(k) == s.get(k) for k in T.locked_keys("ac20"))   # still locked after the trim


def test_a_changed_product_folder_or_stock_stops_the_song(tmp_path):
    plan = {"songs": {TAG: {"files": {"search.json": "a"}}}, "stock": {"model_data": {"x": "1"}, "stock_audio": {}}}
    assert TR.song_refusal(TAG, plan, {"search.json": "b"}, plan["stock"])
    assert TR.song_refusal(TAG, plan, {"search.json": "a"}, {"model_data": {"x": "2"}, "stock_audio": {}})
    assert TR.song_refusal(TAG, plan, {"search.json": "a"}, plan["stock"]) is None
