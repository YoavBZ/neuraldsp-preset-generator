"""brd-search's objectives (`learn/tone_stats.py`, `learn/tone_embed_server.py`; U1 of the brd-search plan): the
distances, the contract (amendment 3: a gain on the song, mix and stem together, or on any render changes nothing; a
non-finite render is the worst), ts-hand's fixed-length features and its weight fit, the joined carriers, the feature
process's framing and client (a made-up stub server, no torch), and the primary check: ts-embed reproduces a stored
non-board model-path run's three amp distances to 1e-6 (skipped where the model, torch or the run are absent). Test
data are plainly made up."""

import json
import math
import os
import pathlib
import sys

import pytest

from learn import board_search as S
from learn import product_path as PP
from learn import tone_stats as T

# Stored non-board model-path run folders for the primary check, from the environment (no song path in the repo):
# BRDS_REPRO_DIRS=dir1:dir2 (os.pathsep-separated); the check skips without it.
REPRO_RUNS = [pathlib.Path(p).expanduser() for p in os.environ.get("BRDS_REPRO_DIRS", "").split(os.pathsep) if p]


# --- the distances (pure) ----------------------------------------------------------------------------------------------------

def test_ts_embed_is_the_amp_picks_cosine_averaged_over_the_carriers():
    t = [1.0, 0.0, 2.0]
    cs = [[1.0, 0.1, 2.0], [0.5, 1.0, 0.0]]
    want = PP.pick_amp(t, {"x": cs})[1]["x"]
    assert T.ts_embed(t, cs) == pytest.approx(want, abs=0)
    assert T.ts_embed(t, [t, t]) == pytest.approx(0.0, abs=1e-12)


def test_a_non_finite_render_is_the_worst():
    t = [1.0, 2.0]
    assert T.ts_embed(t, [[1.0, 2.0], None]) == math.inf
    assert T.ts_embed(t, [[1.0, math.nan]]) == math.inf
    assert T.ts_embed(t, []) == math.inf
    w = {"names": list(T.HAND_NAMES), "sd": [1.0] * len(T.HAND_NAMES), "weight": [1.0] * len(T.HAND_NAMES)}
    v = [0.0] * len(T.HAND_NAMES)
    assert T.ts_hand(v, [v, None], w) == math.inf
    assert T.objective_value(S.TS_EMBED, {"embed": t}, [{"embed": t}, None]) == math.inf
    sc = {S.TS_EMBED: 1.0, S.TS_HAND: 1.0}
    assert T.objective_value(S.TS_BOTH, {"embed": t, "hand": v}, [None], w, sc) == math.inf
    assert S.ranks([0.3, T.ts_embed(t, [None]), 0.1]) == [2.0, 3.0, 1.0]


def test_ts_hand_is_a_weighted_euclidean_on_the_carriers_mean():
    n = len(T.HAND_NAMES)
    w = {"names": list(T.HAND_NAMES), "sd": [2.0] * n, "weight": [0.0] * n}
    w["weight"][0], w["weight"][1] = 1.0, 0.25
    tgt = [0.0] * n
    a, b = [0.0] * n, [0.0] * n
    a[0], b[0] = 2.0, 6.0          # mean 4 -> (4 / 2)^2 = 4
    a[1], b[1] = 4.0, 4.0          # 4 -> 0.25 * (4 / 2)^2 = 1
    a[2] = 100.0                   # weight 0: ignored
    assert T.ts_hand(tgt, [a, b], w) == pytest.approx(math.sqrt(5.0))
    with pytest.raises(SystemExit):
        T.ts_hand(tgt, [a], {**w, "names": ["other"] * n})


def test_ts_both_sums_the_scaled_objectives_and_its_scales_are_median_iqrs():
    sc = T.both_scales({S.TS_EMBED: [[0.0, 0.1, 0.2, 0.3, 0.4], [0.0, 0.2, 0.4, 0.6, 0.8], [1.0] * 5],
                        S.TS_HAND: [[0, 1, 2, 3, 4], [0, 2, 4, 6, 8], [0, 3, 6, 9, 12]]})
    assert sc[S.TS_EMBED] == pytest.approx(0.3)            # iqrs 0.2, 0.4 (the constant song has none): median 0.3
    assert sc[S.TS_HAND] == pytest.approx(4.0)             # iqrs 2, 4, 6
    assert T.ts_both(0.6, 8.0, sc) == pytest.approx(2.0 + 2.0)
    with pytest.raises(SystemExit):
        T.both_scales({S.TS_EMBED: [[1.0] * 5], S.TS_HAND: [[0, 1, 2]]})


def test_fit_weights_splits_preset_from_carrier_on_a_made_up_case():
    names = ("preset_only", "carrier_only", "both")
    groups = []
    for p in range(6):
        groups.append([[float(p), float(c), float(p + 0.2 * c)] for c in (0, 5)])
    w = T.fit_weights(groups, names)
    assert w["share"][0] == pytest.approx(1.0) and w["weight"][0] == pytest.approx(1.0)
    assert w["share"][1] == pytest.approx(0.0) and w["weight"][1] == 0.0
    assert 0.0 < w["share"][2] < 1.0
    assert w["presets"] == 6 and w["carriers"] == 2
    with pytest.raises(SystemExit):
        T.fit_weights(groups[:2], names)
    with pytest.raises(SystemExit):
        T.fit_weights(groups + [[[0.0, 0.0, 0.0]] * 3], names)


# --- ts-hand's features (numpy) -------------------------------------------------------------------------------------------------

def test_hand_features_are_fixed_length_and_finite_on_silence_padded_input():
    np = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    from learn import pretrain_set as PS

    rng = np.random.default_rng(1)
    frames = 446
    loud = rng.integers(120, 200, size=(96, frames)).astype(np.uint8)
    padded = loud.copy()
    padded[:, frames // 2:] = 0                 # the second half silence (u8 0 = -112 dB, floored to -90)
    for m in (loud, padded, np.zeros((96, frames), np.uint8), np.full((96, frames), 255, np.uint8)):
        v = T.hand_features(m)
        assert len(v) == len(T.HAND_NAMES) and all(math.isfinite(x) for x in v)
        vb = T.hand_features(m, "B")
        assert len(vb) == len(T.HAND_NAMES) and all(math.isfinite(x) for x in vb)
    assert T.hand_features(np.zeros((96, frames), np.uint8))[:len(T.HAND_NAMES) - 3] == [0.0] * (len(T.HAND_NAMES) - 3)
    # a level shift of the whole mel moves nothing but nothing: the features are level-free
    shifted = np.clip(loud.astype(int) + 10, 0, 255).astype(np.uint8)
    assert T.hand_features(shifted) == pytest.approx(T.hand_features(loud), abs=1e-9)
    assert PS.MASK_A_FRAMES == 100


def test_hand_features_read_a_decay():
    np = pytest.importorskip("numpy")
    frames = 446
    m = np.full((96, frames), 60, np.uint8)       # -82 dB floor-ish
    for t0 in (150, 300):                         # two struck notes after the masked second, each falling 30 dB in 1 s
        for k in range(120):
            if t0 + k < frames:
                m[:, t0 + k] = max(60, 200 - int(round(0.6 * k)))
    v = dict(zip(T.HAND_NAMES, T.hand_features(m)))
    assert v["decay"] == pytest.approx(30.0, abs=1.5)


# --- the contract: gains (amendment 3) --------------------------------------------------------------------------------------

def _song(np, seed=3):
    rng = np.random.default_rng(seed)
    n = 480000
    t = np.arange(n) / 48000.0
    env = 0.5 + 0.5 * np.sin(2 * np.pi * 1.7 * t) ** 2
    stem = 0.1 * env * (np.sin(2 * np.pi * 196 * t) + 0.3 * np.sin(2 * np.pi * 588 * t)) + 0.01 * rng.standard_normal(n)
    mix = stem + 0.05 * rng.standard_normal(n)
    return mix, stem


def test_a_gain_on_the_song_or_on_a_render_changes_no_objective():
    np = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    pytest.importorskip("pyloudnorm")
    mix, stem = _song(np)
    k = 10 ** (4.3 / 20)
    s8, ls = T.stem_mel(mix, stem)
    s8g, lsg = T.stem_mel(mix * k, stem * k)                 # mix and stem together
    assert np.array_equal(s8, s8g) and ls == pytest.approx(lsg, abs=1e-9)
    s8s, _ = T.stem_mel(mix, stem * k)                       # the stem alone: the mix's gain does not cancel it
    assert not np.array_equal(s8, s8s)
    r = T.render_mel(stem, -18.0)
    rg = T.render_mel(stem * 0.3, -18.0)                     # any render: its own gain cancels it
    assert np.array_equal(r[0], rg[0]) and r[1] == rg[1]
    assert T.render_mel(stem * np.nan, -18.0) is None and T.render_mel(np.zeros(480000), -18.0) is None

    def obj(target, rends):
        tgt = {"embed": [float(x) for x in target.mean(1)], "hand": T.hand_features(target)}
        cs = [{"embed": [float(x) for x in m.mean(1)], "hand": T.hand_features(m)} for m in rends]
        w = {"names": list(T.HAND_NAMES), "sd": [1.0] * len(T.HAND_NAMES), "weight": [1.0] * len(T.HAND_NAMES)}
        e = T.objective_value(S.TS_EMBED, tgt, cs)
        h = T.objective_value(S.TS_HAND, tgt, cs, w)
        return e, h
    base = obj(s8, [r[0], T.render_mel(mix, -18.0)[0]])
    moved = obj(s8g, [rg[0], T.render_mel(mix * 2.5, -18.0)[0]])
    assert base == pytest.approx(moved, abs=1e-6)


# --- the joined carriers (amendment 4) ----------------------------------------------------------------------------------------

class _EchoRenderer:
    """A made-up renderer: returns its input as a stereo render (no plugin)."""

    def __init__(self, log):
        self.log = log

    def render(self, di, sel, settings):
        import numpy as np

        self.log.append((sel, dict(settings)))
        x = np.asarray(di, np.float64)
        return np.stack([x, x], 1)

    def close(self):
        self.log.append("closed")


def test_the_joined_path_renders_once_primed_and_cuts_each_carriers_trimmed_segment():
    np = pytest.importorskip("numpy")
    from learn import board_carriers as BC
    from learn import pretrain_set as PS

    n = int(round((PS.TRIM_S + PS.SEC_S) * PS.SR))
    dis = [np.full(n, float(i + 1), np.float32) + np.linspace(0, 1, n, dtype=np.float32) for i in range(4)]
    x, layout = BC.join(dis)                                          # U2's joined path, as the search uses it
    log = []
    segs = T.render_joined(1, {"amp/gain": "0.5", "delay/delayActive": "false"}, x, layout,
                           make=lambda: _EchoRenderer(log))
    assert [e[0] for e in log[:2]] == [1, 1] and log[2] == "closed"   # one process: primed, then the kept render
    a, b = int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR)
    for d, s in zip(dis, segs):
        assert len(s) == b - a and np.array_equal(np.asarray(s).mean(1), np.asarray(d, np.float64)[a:b])
    with pytest.raises(SystemExit):
        T.split_joined(x[:-1], layout)


def test_the_joined_path_is_dry_only():
    assert T.dry_refusal({"amp/x": "1", "delay/delayActive": "false"}) is None
    assert "delay" in T.dry_refusal({"delay/delayActive": "true"})
    with pytest.raises(SystemExit):
        T.render_joined(0, {"reverb/reverbActive": "true"}, None, [0])


class _StubClient:
    def __init__(self):
        self.calls = 0

    def feats(self, items):
        self.calls += 1
        return [[float(m.mean()), float(m.std()), 1.0] for _, _, _, m in items]


def test_the_evaluator_adds_the_bands_weighted_penalty_and_a_bad_segment_is_inf():
    np = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    pytest.importorskip("pyloudnorm")
    _, stem = _song(np)
    seg = stem[:480000]
    c = _StubClient()
    tgt8, _ = T.stem_mel(stem, stem)
    target = {"embed": [float(tgt8.mean()), float(tgt8.std()), 1.0], "hand": T.hand_features(tgt8)}
    band = {"controls": {"amp/gain": {"median": 0.5, "half": 0.1, "n": 30, "kind": "cont", "lo": 0.0, "hi": 1.0}}}
    ev = T.Evaluator(S.TS_EMBED, target, "clean", c, -18.0, band=band, weight=2.0)
    v_in, pk, sha, det = ev.value([seg, seg * 0.5], {"amp/gain": "0.55"})
    assert det["penalty"] == 0.0 and v_in == pytest.approx(det["objective"]) and math.isfinite(pk) and len(sha) == 64
    v_out, _, _, det2 = ev.value([seg, seg * 0.5], {"amp/gain": "0.8"})       # 3 half-widths out: (3 - 1)^2 = 4
    assert det2["penalty"] == pytest.approx(4.0) and v_out == pytest.approx(det2["objective"] + 8.0)
    bad = seg.copy()
    bad[10] = np.nan
    assert ev.value([seg, bad], {"amp/gain": "0.5"})[0] == math.inf
    with pytest.raises(SystemExit):
        T.Evaluator(S.TS_HAND, target, "clean", c, -18.0)
    with pytest.raises(SystemExit):
        T.Evaluator("ts-made-up", target, "clean", c, -18.0)


def test_the_song_objective_u4_calls_is_the_evaluator_without_the_band():
    np = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    pytest.importorskip("pyloudnorm")
    mix, stem = _song(np)
    c = _StubClient()
    c.model_lufs = -18.0
    obj = T.song_objective(S.TS_EMBED, stem, mix, client=c)
    tgt8, ls = T.stem_mel(mix, stem)
    want = T.Evaluator(S.TS_EMBED, {"embed": c.feats([("adopted", "clean", ls, tgt8)])[0]}, "clean", c, -18.0)
    segs = [stem[:480000], mix[:480000]]
    assert obj.value(segs) == pytest.approx(want.value(segs, {})[0], abs=0)
    bad = stem[:480000].copy()
    bad[0] = np.inf
    assert obj.value([bad]) == math.inf
    with pytest.raises(SystemExit):
        T.song_objective(S.TS_BOTH, stem, mix, client=c, weights={"names": list(T.HAND_NAMES)})
    with pytest.raises(SystemExit):
        T.song_objective("ts-made-up", stem, mix, client=c)


# --- the feature process ---------------------------------------------------------------------------------------------------------

def test_the_wire_format_round_trips():
    np = pytest.importorskip("numpy")
    from learn import tone_embed_server as TS

    a = np.arange(96 * 5, dtype=np.uint8).reshape(96, 5)
    raw = TS.encode_request([("adopted", "clean", -20.5, a), ("C3r-all-k1", "crunch", -19.0, a[:, :3])])
    line, rest = raw.split(b"\n", 1)
    head = TS.decode_header(line)
    assert [it["shape"] for it in head["items"]] == [[96, 5], [96, 3]]
    assert len(rest) == TS.item_bytes(head["items"][0]) + TS.item_bytes(head["items"][1])
    ans = TS.encode_answer([[1.5, -2.0], [0.25, 3.0]])
    h, p = ans.split(b"\n", 1)
    assert TS.decode_answer(TS.decode_header(h), p) == [[1.5, -2.0], [0.25, 3.0]]
    with pytest.raises(ValueError):
        TS.decode_answer({"n": 2, "dim": 2}, p[:-1])
    with pytest.raises(ValueError):
        TS.decode_header(b"[1, 2]")


def test_the_client_talks_to_a_stub_feature_process():
    np = pytest.importorskip("numpy")
    from learn import tone_embed_server as TS

    a = np.full((96, 446), 150, np.uint8)
    with T.EmbedClient(python=sys.executable, stub=True, threads=1) as c:
        assert c.model_lufs == TS.STUB_LUFS and c.hello["stub"] is True
        out = c.feats([("adopted", "clean", -21.0, a), ("adopted", "crunch", -20.0, a)])
        assert len(out) == 2 and len(out[0]) == 96 * 2 + 1 and out[0][-1] == -21.0
        assert c.timing()["items"] == 2 and c.timing()["calls"] == 1
        with pytest.raises(T.FeatureFailure):
            c.feats([("not-loaded", "clean", -20.0, a)])
    with pytest.raises(SystemExit):
        T.EmbedClient(python=sys.executable, stub=True, threads=3)


def test_a2_groups_leave_board_units_and_files_out(tmp_path):
    np = pytest.importorskip("numpy")
    for unit in ("made-up-set/file1.wav@1.0#x", "made-up-set/file2.wav@1.0#x", "made-up-set/file3.wav@2.0#y"):
        stem = "made__" + unit.replace("/", "__")
        (tmp_path / "shapes").mkdir(exist_ok=True)
        (tmp_path / "mels").mkdir(exist_ok=True)
        (tmp_path / "shapes" / f"{stem}.json").write_text(json.dumps({"set": "made", "unit": unit, "cls": "clean"}))
        z = {}
        for sh in ("A", "B"):
            for a in PP.AMPS:
                for j in range(2):
                    z[f"{sh}_{a}_{j}_A"] = np.full((96, 446), 100 + j, np.uint8)
        np.savez(tmp_path / "mels" / f"{stem}.npz", **z)
    groups, counts = T.a2_groups(tmp_path, leave_out_units={"made-up-set/file1.wav@1.0#x"},
                                 leave_out_files={"made-up-set/file2.wav"})
    assert counts == {"units_used": 1, "units_left_out": 2, "presets": 6}
    assert all(len(g) == 2 and len(g[0]) == len(T.HAND_NAMES) for g in groups)


# --- the primary check: ts-embed reproduces the shipped pick's distances -----------------------------------------------------------

@pytest.mark.parametrize("run", REPRO_RUNS or [None], ids=lambda p: "stored-run")
def test_ts_embed_reproduces_a_stored_model_path_run_to_1e_6(run):
    pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    pytest.importorskip("pyloudnorm")
    if run is None:
        pytest.skip("BRDS_REPRO_DIRS names no stored non-board model-path run")
    if not (T.TORCH_PY.exists() and (run / "renders.npz").exists() and (run / "preset.json").exists()):
        pytest.skip("the model's environment or the stored run is not on this machine")
    with T.EmbedClient(threads=1) as c:
        r = T.reproduce(run, c)
    assert r["max_abs_diff"] <= T.REPRO_TOL
    assert r["picked_now"] == r["picked_stored"]
