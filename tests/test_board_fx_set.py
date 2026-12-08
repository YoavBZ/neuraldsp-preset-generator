"""brd-fx's setter (`learn/board_fx_set.py`, unit U3): on synthetic signals an echo at a known lag and an AM at a known
rate are found and a dry signal stays off; every evaluation is a fresh, primed, prerolled render (asserted through the
injected renderer); the judge reads half A only; thresholds are data (true-ons minus false-ons, ties to the higher);
the output keeps the product preset's keys exactly; and N7: the setter starts from the product's written preset and
never trips the stage's time-effects fallback (the real `product_rebuild.do_search` on a stub folder). Test songs are
plainly made up."""

import json
import math

import pytest

from learn import board as B
from learn import board_fx as F
from learn import board_fx_set as FS

SR = 48000
N = int(10.5 * SR)


def _settings():
    return {"amp/gain": "4", "reverb/reverbActive": "false", "reverb/reverbMix": "0.1", "reverb/reverbDecay": "1",
            "delay/delayActive": "false", "delay/delayTime": "500", "delay/delayMix": "0.1",
            "delay/delayFeedback": "0.1", "delay/delaySync": "1", "delay/delayPingPong": "true",
            "delay/delayWidth": "50", "tremolo/tremoloActive": "false", "tremolo/tremoloDepth": "0.1",
            "tremolo/tremoloRate": "2", "tremolo/tremoloSync": "true", F.SECTION_KEY: "false",
            "parameters/gateActive": "true", "parameters/gateThreshold": "-60"}


def _plucks(seed=3):
    np = pytest.importorskip("numpy")
    rng = np.random.default_rng(seed)
    x = np.zeros(N)
    t = 0
    while t < N - SR:
        n = int(0.25 * SR)
        x[t:t + n] += rng.standard_normal(n) * np.exp(-np.arange(n) / (0.04 * SR))
        t += int(rng.uniform(0.6, 1.1) * SR)
    return x * 0.2


def _echo(x, ms, mix):
    np = pytest.importorskip("numpy")
    k = int(ms * SR / 1000)
    y = np.array(x, np.float64)
    y[k:] += mix * np.asarray(x, np.float64)[:-k]
    return y


def _am(x, hz, depth):
    np = pytest.importorskip("numpy")
    t = np.arange(len(x)) / SR
    return np.asarray(x, np.float64) * (1 - depth / 2 + depth / 2 * np.sin(2 * np.pi * hz * t))


class _Plugin:
    """A made-up renderer: the delay is an echo at its time and mix, the tremolo an AM at its rate and depth; it
    records every process opened and the length of every input (the preroll before the carrier)."""

    made = []

    def __init__(self):
        self.lengths = []
        _Plugin.made.append(self)

    def render(self, di, sel, ed):
        self.lengths.append((len(di), bool(pytest.importorskip("numpy").any(di))))
        y = di
        if str(ed.get(("delay", "delayActive"))) == "true":
            y = _echo(y, float(ed[("delay", "delayTime")]), float(ed[("delay", "delayMix")]))
        if str(ed.get(("tremolo", "tremoloActive"))) == "true":
            y = _am(y, float(ed[("tremolo", "tremoloRate")]), float(ed[("tremolo", "tremoloDepth")]))
        return y

    def close(self):
        pass


def _judge(stem):
    """J0's stand-in on half A: the mean absolute difference to the stem on the judge's half A."""
    np = pytest.importorskip("numpy")
    ref = FS.half_a(stem)

    def judge(y):
        return float(np.mean(np.abs(FS.half_a(y) - ref))) + 1e-6, None, "sha"
    return judge


def _measure(stem, carrier, modes):
    _Plugin.made = []
    p = B.preset_doc(1, _settings())
    return FS.measure_form(p, carrier.astype("float32"), stem, modes, _Plugin, 0.0, _judge(stem))


def test_an_echo_at_a_known_lag_is_found_and_a_dry_song_stays_off():
    dry = _plucks()
    wet = _echo(dry, 300, 0.3)
    rec = _measure(wet, dry, {"delay": "loop"})
    assert abs(float(rec["candidates"]["delay/delayTime"]) - 300) < 15
    assert rec["effects"]["delay"]["score"] > 0.05 and rec["effects"]["delay"]["point"]["delay/delayMix"] == 0.29
    assert rec["renders"] == 2 * (1 + 8) and len(_Plugin.made) == 9                    # fresh: one process each
    assert all(n == [(N, False), (N, True)] for n in (p.lengths for p in _Plugin.made))   # one silent prime, 0 s
    off = _measure(dry, dry, {"delay": "loop"})
    assert off["effects"]["delay"]["score"] < 0
    assert FS.decide(rec, {"delay": 0.0}) == {"delay": rec["effects"]["delay"]["point"]}
    assert FS.decide(off, {"delay": 0.0}) == {}


def test_an_am_at_a_known_rate_is_found_by_the_direct_read():
    dry = _plucks(5) + 0.02 * pytest.importorskip("numpy").random.default_rng(9).standard_normal(N)
    wet = _am(dry, 5.0, 0.52)
    rec = _measure(wet, dry, {"tremolo": "direct"})
    assert abs(float(rec["candidates"]["tremolo/tremoloRate"]) - 5.0) < 0.5
    off = _measure(dry, dry, {"tremolo": "direct"})
    assert rec["effects"]["tremolo"]["score"] > off["effects"]["tremolo"]["score"]
    t = (rec["effects"]["tremolo"]["score"] + off["effects"]["tremolo"]["score"]) / 2
    assert "tremolo" in FS.decide(rec, {"tremolo": t}) and FS.decide(off, {"tremolo": t}) == {}
    assert rec["renders"] == 2 * (1 + 4)


def test_the_grid_and_the_render_ceiling():
    assert [len(FS.grid_points(e)) for e in F.EFFECTS] == [12, 8, 4]
    assert 2 * (1 + 12 + 8 + 4 + 1) == 52                                 # SET_RULE renders: at most 52 a form
    assert "52 renders a form" in F.SET_RULE["renders"] and "1,664" in F.RENDERS["dev setter"]


def test_the_output_keeps_the_products_keys_exactly():
    st = _settings()
    cand = {"delay/delayTime": "300", "tremolo/tremoloRate": "5"}
    out = FS.apply(st, {"delay": FS.grid_points("delay")[0]}, cand)
    assert set(out) == set(st) and out["delay/delayActive"] == "true" and out["delay/delayTime"] == "300"
    assert out["delay/delaySync"] == "0" and out["delay/delayPingPong"] == "false" and out["delay/delayWidth"] == "0"
    assert out[F.SECTION_KEY] == "true" and out["tremolo/tremoloActive"] == "false" and out["amp/gain"] == "4"
    assert FS.apply(st, {}, cand) == st
    with pytest.raises(SystemExit, match="lacks"):
        FS.apply({k: v for k, v in st.items() if k != "delay/delayWidth"}, {"delay": FS.grid_points("delay")[0]}, cand)


def test_two_loop_effects_keep_the_better_one_when_together_they_are_worse():
    rec = {"effects": {"reverb": {"mode": "loop", "score": 0.2, "point": {"r": 1}},
                       "delay": {"mode": "loop", "score": 0.1, "point": {"d": 1}}},
           "combined": {"ln": -0.15}}
    assert FS.decide(rec, {"reverb": 0.0, "delay": 0.0}) == {"reverb": {"r": 1}}
    rec["combined"]["ln"] = -0.3
    assert set(FS.decide(rec, {"reverb": 0.0, "delay": 0.0})) == {"reverb", "delay"}
    assert FS.decide(rec, {"reverb": 0.0}) == {"reverb": {"r": 1}}        # no threshold: never on


def test_thresholds_maximise_true_minus_false_ons_ties_to_the_higher():
    t, curve = FS.choose_threshold([0.5, 0.4, 0.3, 0.2, 0.1], [True, True, False, True, False])
    assert t == 0.4 and max(c["net"] for c in curve) == 2
    assert {c["t"]: c["net"] for c in curve}[0.2] == 2                     # tied at 0.2: the higher wins
    t, _ = FS.choose_threshold([0.3, 0.2], [False, False])
    assert t == FS.NEVER
    t, _ = FS.choose_threshold([0.3, None, math.inf], [True, True, False])
    assert t == 0.3


def _pre(cls="clean"):
    return {"amp": "ac20", "cls": cls, "select": 0, "settings": dict(_settings())}


def _route(pre, **over):
    st = {**pre["settings"], "amp/gain": "6", "parameters/gateActive": "false"}
    r = {"schema": "product-route-1", "route": "rebuild", "cls": pre["cls"], "amp": pre["amp"], "select": 0,
         "settings": st, "levelling": "rule" if pre["cls"] == "clean" else "lufs"}
    r.update(over)
    return r


def test_p_is_the_products_written_preset_with_the_canonical_gate():
    pre = _pre()
    doc = FS.prod_doc(_route(pre), pre)
    assert doc["settings"]["amp/gain"] == "6" and doc["settings"]["parameters/gateActive"] == "true"
    assert FS.prod_doc({**_route(pre), "route": "model"}, pre)["settings"] == pre["settings"]
    with pytest.raises(SystemExit, match="time effects on"):
        FS.prod_doc(_route(pre, settings={**_route(pre)["settings"], "reverb/reverbActive": "true"}), pre)
    with pytest.raises(SystemExit, match="route.json"):
        FS.prod_doc(_route(pre, levelling="lufs"), pre)
    with pytest.raises(SystemExit, match="not run"):
        FS.prod_doc(None, pre)


def test_n7_the_setter_never_trips_the_products_time_effects_fallback(tmp_path, monkeypatch):
    """The real stage on a stub folder takes the rebuild route; the setter reads its route.json and writes nothing
    there; the same effects handed to the stage as its search answer would have been refused (time_effects)."""
    pytest.importorskip("numpy")
    from learn import product_rebuild as PR
    from tests import test_product_rebuild as T

    d = T._dir(tmp_path)
    T._Stubs(monkeypatch)
    r = T._run(d, tmp_path)
    assert r["route"] == "rebuild"
    before = (d / "route.json").read_bytes()
    pre = json.loads((d / "preset.json").read_text())
    pre["settings"] = {**pre["settings"], F.SECTION_KEY: "true", "delay/delayMix": 0.1, "delay/delayFeedback": 0.1,
                       "delay/delaySync": "0", "delay/delayPingPong": "false", "delay/delayWidth": "0"}
    route = {**r, "settings": {**r["settings"], F.SECTION_KEY: "true", "delay/delayMix": 0.1,
                               "delay/delayFeedback": 0.1, "delay/delaySync": "0", "delay/delayPingPong": "false",
                               "delay/delayWidth": "0"}}
    p = FS.prod_doc(route, pre)
    fx = FS.apply(p["settings"], {"delay": FS.grid_points("delay")[-1]}, {"delay/delayTime": "300"})
    assert (d / "route.json").read_bytes() == before and set(fx) == set(p["settings"])
    assert FS.model_preset_module().route_refusal({**route, "settings": fx}, pre) is None   # the shape holds
    d2 = T._dir(tmp_path, name="bbbbbbbbbbbb")
    T._Stubs(monkeypatch, stage_records=[{"answer": {"select": 0, "settings": dict(T.MODEL_SETTINGS, **{
        "delay/delayActive": "true", "delay/delayTime": "300"})}, "renders": 250}])
    r2 = T._run(d2, tmp_path)
    assert r2["route"] == "model" and r2["reason"] == "time_effects"
    assert PR.FALLBACKS["time_effects"] == r2["fallback"]


# --- the code review's fixes (2026-12-08): the freeze (binding 1 and 2), non-finite J0 (binding 3) ----------------------------

def _plan():
    return {"forms": [{"form": "w1", "of": "wet", "effects": ["delay"]}, {"form": "d1", "of": "dry", "effects": []},
                      {"form": "w2", "of": "wet", "effects": ["delay"]}, {"form": "d2", "of": "dry", "effects": []}]}


def _recs():
    def r(score):
        return {"effects": {"delay": {"mode": "loop", "score": score, "point": {"delay/delayMix": 0.17}}}}
    return {"w1": r(0.3), "d1": r(0.05), "w2": r(0.2), "d2": r(-0.1)}


def _set_dev(th, th_sha, code="SET-lean", rows=None):
    return {"code": code, "thresholds": th, "thresholds_sha256": th_sha,
            "effect_rows": {"delay": {"mean": -0.1}} if rows is None else rows}


def test_the_freeze_refuses_unsealed_set_none_or_other_thresholds(tmp_path):
    th_doc = {"thresholds": {"delay": {"threshold": 0.2}, "reverb": {"threshold": "never"}}}
    th = {"delay": 0.2, "reverb": "never"}
    entry = {F.KEY_DEV_OUT: {"sha256": "a" * 64}}
    with pytest.raises(SystemExit, match="phase_board_fx_dev_outcome"):
        FS.freeze_doc(_set_dev(th, "t" * 64), "b" * 64, th_doc, "t" * 64, entry)
    with pytest.raises(SystemExit, match="phase_board_fx_dev_outcome"):
        FS.freeze_doc(_set_dev(th, "t" * 64), "a" * 64, th_doc, "t" * 64, {})
    with pytest.raises(SystemExit, match="SET-none stops here"):
        FS.freeze_doc(_set_dev(th, "t" * 64, code="SET-none"), "a" * 64, th_doc, "t" * 64, entry)
    with pytest.raises(SystemExit, match="other thresholds"):
        FS.freeze_doc(_set_dev(th, "u" * 64), "a" * 64, th_doc, "t" * 64, entry)
    with pytest.raises(SystemExit, match="not thresholds.json's"):
        FS.freeze_doc(_set_dev({**th, "delay": 0.1}, "t" * 64), "a" * 64, th_doc, "t" * 64, entry)
    doc = FS.freeze_doc(_set_dev(th, "t" * 64), "a" * 64, th_doc, "t" * 64, entry)
    assert doc["thresholds"] == {"delay": 0.2, "reverb": "never"} and set(doc["files"]) == set(FS.FROZEN_FILES)
    assert doc["frozen_off"] == {"reverb": "no dev row: never set on dev"}
    assert FS.freeze_refusal(doc) is None


def test_an_effect_leaning_worse_on_dev_is_frozen_off():
    got, off = FS.freeze_thresholds({"delay": 0.2, "reverb": 0.1, "tremolo": 0.3},
                                    {"delay": {"mean": -0.05}, "reverb": {"mean": 0.0}, "tremolo": None})
    assert got == {"delay": 0.2, "reverb": FS.NEVER, "tremolo": FS.NEVER}
    assert "leans worse" in off["reverb"] and "no dev row" in off["tremolo"] and "delay" not in off


def test_the_freeze_hashes_every_file_the_setter_runs_through_and_refuses_a_change(tmp_path):
    for p in FS.FROZEN_FILES:
        (tmp_path / p).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / p).write_text(p)
    assert {"learn/board_fx_set.py", "learn/board_fx.py", "learn/board_fx_run.py", "learn/fx_t0.py",
            "analysis/aligned.py", "learn/knob_ceiling.py"} <= set(FS.FROZEN_FILES)   # J0 and its halves' judge
    assert all((FS.PLUGIN_ROOT / p).is_file() for p in FS.FROZEN_FILES)
    freeze = {"files": FS.frozen_files(tmp_path)}
    assert FS.freeze_refusal(freeze, tmp_path) is None
    (tmp_path / "learn/fx_t0.py").write_text("changed")
    assert "learn/fx_t0.py" in FS.freeze_refusal(freeze, tmp_path)
    (tmp_path / "learn/fx_t0.py").write_text("learn/fx_t0.py")
    assert FS.freeze_refusal(freeze, tmp_path) is None
    (tmp_path / "analysis/aligned.py").write_text("changed")
    assert "analysis/aligned.py" in FS.freeze_refusal(freeze, tmp_path)
    assert "does not name" in FS.freeze_refusal({"files": {}}, tmp_path)


def test_thresholds_are_written_once_and_the_score_cmd_needs_them(tmp_path, monkeypatch):
    from learn import board_fx_run as RUN

    monkeypatch.setattr(RUN, "load_plan", lambda data=None: _plan())
    m = FS.set_root(tmp_path) / "measure"
    m.mkdir(parents=True)
    for k, r in _recs().items():
        (m / f"{k}.json").write_text(json.dumps(r))
    (m / "x9.json").write_text(json.dumps({"dropped": F.NON_FINITE}))

    class A:
        cmd, data_dir, shard = "thresholds", str(tmp_path), None

    FS.cmd(A)
    doc = json.loads((FS.set_root(tmp_path) / "thresholds.json").read_text())
    assert doc["thresholds"]["delay"]["threshold"] == 0.2 and doc["forms"] == ["d1", "d2", "w1", "w2"]
    assert doc["dropped"] == {"x9": F.NON_FINITE}
    with pytest.raises(SystemExit, match="written once"):
        FS.cmd(A)
    A.cmd = "freeze"
    with pytest.raises(SystemExit, match="needs thresholds.json and set-dev.json"):
        FS.cmd(A, entry={})


def test_a_non_finite_p_drops_the_form_before_any_grid_point():
    np = pytest.importorskip("numpy")
    dry = _plucks()
    _Plugin.made = []
    rec = FS.measure_form(B.preset_doc(1, _settings()), dry.astype("float32"), dry, {"delay": "loop"}, _Plugin, 0.0,
                          lambda y: (math.inf, None, "sha"))
    assert rec["dropped"] == F.NON_FINITE and rec["renders"] == 2 and rec["effects"] == {}
    calls = iter([1.0] + [math.inf] * 8)
    rec = FS.measure_form(B.preset_doc(1, _settings()), dry.astype("float32"), dry, {"delay": "loop"}, _Plugin, 0.0,
                          lambda y: (next(calls), None, "sha"))
    assert rec["effects"]["delay"]["score"] is None and rec["effects"]["delay"]["non_finite_points"] == 8
    assert FS.decide(rec, {"delay": -1.0}) == {}
    assert np.isfinite(rec["base"])


def test_the_dev_score_leaves_a_non_finite_pair_out_and_counts_it():
    rows = [{"form": "a", "set": ["delay"], "fx": 0.9, "prod": 1.0},
            {"form": "b", "set": ["delay"], "fx": math.inf, "prod": 1.0},
            {"form": "c", "set": ["delay"], "fx": 0.5, "prod": 0.0},
            {"form": "d", "set": [], "fx": None, "prod": None}]
    pairs, bad = FS.score_pairs(rows)
    assert [f for f, _ in pairs["delay"]] == ["a"] and bad == ["b", "c"]
    assert FS.th_in(FS.th_out(FS.NEVER)) == FS.NEVER and FS.th_out(0.25) == 0.25


def test_d1_is_read_beside_the_setter_on_delay():
    plan, recs = _plan(), _recs()
    got = FS.d1_beside(plan, recs, {"delay": 0.2}, {"w1": True, "w2": False, "d1": True, "d2": None})
    assert got["setter"] == {"catch": 1.0, "false_on": 0.0, "true": 2, "false": 2, "read": 4}
    assert got["d1"] == {"catch": 0.5, "false_on": 1.0, "true": 2, "false": 1, "read": 3}


def test_the_dev_score_renders_both_letters_at_one_preroll(tmp_path, monkeypatch):
    """phase_board_fx_tail_amend: X's output depends on the preroll, so brd-prod and brd-fx render at one (0 s)."""
    from learn import board_fx_build as FB
    from learn import board_fx_run as RUN
    from learn import product_parity as PP
    from learn import product_rebuild as PR

    plan = {"forms": [{"form": "w1", "tag": "t1", "of": "wet", "effects": ["delay"], "root": "board"},
                      {"form": "d1", "tag": "t1", "of": "dry", "effects": [], "root": "board"}]}
    recs = {"w1": {**_recs()["w1"], "candidates": {"delay/delayTime": "300"}},
            "d1": {**_recs()["d2"], "candidates": {"delay/delayTime": "300"}}}
    th = tmp_path / "thresholds.json"
    th.write_text(json.dumps({"thresholds": {"delay": {"threshold": 0.2}}}))
    pre = _pre()
    route = _route(pre)
    seen = []
    monkeypatch.setattr(RUN, "require_pin", lambda git=None: None)
    monkeypatch.setattr(RUN, "sealed", lambda *a, **k: {})
    monkeypatch.setattr(RUN, "read", lambda p: route if str(p).endswith("route.json") else None)
    monkeypatch.setattr(PR, "model_preset", lambda d: pre)
    monkeypatch.setattr(B, "song_parts", lambda t, root=None: {"di": [0.0], "truth": [0.0]})
    monkeypatch.setattr(B, "judge_truth", lambda truth, y, di: {"A": 1.0, "B": 0.9 if y == "fx" else 1.0})
    monkeypatch.setattr(PP, "disk_guard", lambda: None)
    monkeypatch.setattr(PP, "machine_check", lambda: None)
    monkeypatch.setattr(FB, "preroll", lambda: 0.0)

    def render_doc(make, di, doc, p):
        seen.append((doc["settings"]["delay/delayActive"], p))
        return "fx" if doc["settings"]["delay/delayActive"] == "true" else "prod"

    monkeypatch.setattr(FB, "render_doc", render_doc)
    doc = FS.do_score(plan, recs, th, data=tmp_path, make="MAKE", entry={})
    assert seen == [("true", 0.0), ("false", 0.0)]                           # one preroll, both letters
    assert doc["rows"][1]["preroll_s"] == 0.0 and doc["thresholds_sha256"] == B.file_sha(th)
    assert set(doc["beside_rows"]) == {"rule", "all", f"without_{F.ONE_SONG}", "blocks_known"}


def _beside_case():
    one = F.ONE_SONG
    plan = {"forms": [{"form": "w1", "tag": one, "of": "wet", "effects": ["delay"], "cls": "clean", "level": "shipped"},
                      {"form": "d1", "tag": one, "of": "dry", "effects": [], "cls": "clean", "level": "shipped"},
                      {"form": "w2", "tag": "t2", "of": "wet", "effects": ["delay"], "cls": "crunch", "level": "reduced"},
                      {"form": "d2", "tag": "t2", "of": "dry", "effects": [], "cls": "crunch", "level": "reduced"}]}
    low = {"delay/delayFeedback": 0.19, "delay/delayMix": 0.09}
    mid = {"delay/delayFeedback": 0.32, "delay/delayMix": 0.17}

    def r(score, point):
        return {"effects": {"delay": {"mode": "loop", "score": score, "point": point,
                                      "points": [{"point": point, "ln": -score}, {"point": {}, "ln": 1.0}]}}}
    recs = {"w1": r(0.10, low), "d1": r(-0.05, low), "w2": r(-0.01, mid), "d2": r(-0.03, low)}
    rows = [{"form": "w1", "set": ["delay"], "fx": 0.9, "prod": 1.0}, {"form": "d1", "set": [], "fx": None, "prod": None},
            {"form": "w2", "set": ["delay"], "fx": 1.1, "prod": 1.0}, {"form": "d2", "set": [], "fx": None, "prod": None}]
    blocks = {one: {"reverb/reverbMix": "0.333", "reverb/reverbDecay": "13.2", "delay/delayMix": "0.30",
                    "delay/delayFeedback": "0.52"},
              "t2": {"delay/delayMix": "0.15", "delay/delayFeedback": "0.30"}}
    return plan, recs, rows, blocks


def test_the_dev_beside_rows_report_sign_margin_reward_amount_splits_and_one_song():
    """The FXK audit's dev-stage rows (a) to (e): reporting beside the cell, never a rule."""
    plan, recs, rows, blocks = _beside_case()
    th = {"delay": -0.01}
    doc = FS.beside_doc(plan, recs, th, rows, blocks)
    a = doc["all"]
    t = a["thresholds"]["delay"]
    assert t["sign"] == "negative" and t["true_on"] == 2 and t["false_on"] == 0 and t["units"] == "ln J0 (-gain)"
    assert t["last_true_on"] == -0.01 and t["first_false"] == -0.03 and t["margin"] == pytest.approx(0.02)
    assert t["gap_below"] == pytest.approx(0.02)
    c = {x["form"]: x for x in a["on_calls"]}
    assert set(c) == {"w1", "w2"}                                               # the setter's decisions
    assert c["w1"]["j0"] == "rewards" and c["w2"]["j0"] == "smaller penalty"
    assert c["w1"]["at_lowest_amount"] and not c["w2"]["at_lowest_amount"]
    assert c["w1"]["truth"] == {"delay/delayFeedback": 0.52, "delay/delayMix": 0.30}
    assert c["w1"]["nearest_grid"] == {"delay/delayFeedback": 0.32, "delay/delayMix": 0.29}
    assert not c["w1"]["chosen_is_nearest"] and c["w2"]["chosen_is_nearest"]
    assert a["counts"]["delay"] == {"on": 2, "true_on": 2, "false_on": 0, "rewards": 1, "smaller_penalty": 1,
                                    "at_lowest_amount": 1, "chosen_is_nearest": 1}
    sp = a["splits"]
    assert set(sp["block"]) == {"lush", "modest"} and sp["block"]["lush"]["forms"] == 2       # a dry form: its song's
    assert set(sp["level"]) == {"shipped", "reduced"} and set(sp["class"]) == {"clean", "crunch"}
    assert sp["class"]["crunch"]["effects"]["delay"]["rates"]["catch"] == 1.0
    assert sp["class"]["clean"]["effects"]["delay"]["score"]["mean"] == pytest.approx(math.log(0.9))
    assert a["set"]["code"] == "SET-lean"
    w = doc[f"without_{F.ONE_SONG}"]
    assert w["forms"] == 2 and w["excluded"] == [F.ONE_SONG] and {x["form"] for x in w["on_calls"]} == {"w2"}
    assert w["set"]["code"] == "SET-none"                     # beside: the cell without the one song
    assert FS.decide(recs["w1"], th) == {"delay": recs["w1"]["effects"]["delay"]["point"]}   # decide is untouched


def test_lush_is_the_audits_split():
    assert FS.lush({"reverb/reverbMix": "0.30", "reverb/reverbDecay": "1"})
    assert FS.lush({"reverb/reverbMix": "0.2", "reverb/reverbDecay": "5"})
    assert not FS.lush({"reverb/reverbMix": "0.21", "reverb/reverbDecay": "4.93"})
    assert not FS.lush({"delay/delayMix": "0.4"}) and FS.lush({}) is None
