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
        self.lengths.append(len(di))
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
    return FS.measure_form(p, carrier.astype("float32"), stem, modes, _Plugin, 1.0, _judge(stem))


def test_an_echo_at_a_known_lag_is_found_and_a_dry_song_stays_off():
    dry = _plucks()
    wet = _echo(dry, 300, 0.3)
    rec = _measure(wet, dry, {"delay": "loop"})
    assert abs(float(rec["candidates"]["delay/delayTime"]) - 300) < 15
    assert rec["effects"]["delay"]["score"] > 0.05 and rec["effects"]["delay"]["point"]["delay/delayMix"] == 0.29
    assert rec["renders"] == 2 * (1 + 6) and len(_Plugin.made) == 7                    # fresh: one process each
    assert all(n == [N + SR] * 2 for n in (p.lengths for p in _Plugin.made))           # primed, 1 s of preroll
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
    assert rec["renders"] == 2 * (1 + 3)


def test_the_grid_and_the_render_ceiling():
    assert [len(FS.grid_points(e)) for e in F.EFFECTS] == [9, 6, 3]
    assert 2 * (1 + 9 + 6 + 3 + 1) == 40                                  # SET_RULE renders: at most 40 a form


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
