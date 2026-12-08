"""brd-fx's wet twins (`learn/board_fx_build.py`, unit U1): a twin is its source's stored DI through the dry truth plus
the block, rendered fresh with the preroll, placed by the song's own stored parts, the first check replayed from disk,
the board's layout written (board.song_parts reads it back); the repeat of the first twins must be bit-exact; a silent
or non-replaying build stops with nothing written; the out-of-family twins (N3) are zero renders and keep the dry truth;
the dry copies are sha256-checked; the X tail check's rule. Every render is injected; test songs are plainly made up."""

import json

import pytest

from learn import board as B
from learn import board_fx as F
from learn import board_fx_build as FB

np = pytest.importorskip("numpy")

N = 480000                                    # 10 s at 48 kHz: the judge's section (activity reads its halves)


def _dry():
    return {"amp/gain": "5", "reverb/reverbActive": "false", "reverb/reverbMix": "0.2", "reverb/reverbDecay": "1.5",
            "delay/delayActive": "false", "delay/delayTime": "300", "delay/delaySync": "0",
            "delay/delayPingPong": "false", "delay/delayWidth": "0", "delay/delayMix": "0.2",
            "delay/delayFeedback": "0.3", "delay/delaySyncNote": "13", "delay/delayTempo": "120",
            "tremolo/tremoloActive": "false", "tremolo/tremoloDepth": "0.4", "tremolo/tremoloRate": "4",
            "tremolo/tremoloSync": "false", "tremolo/tremoloSyncNote": "5", "fxParameters/sectionActive": "true"}


def _mix(g, place, backing):
    """A made-up deterministic placement (the real one is board_build.place_mix, pinned by its own test)."""
    g = np.asarray(g, np.float64)[: int(place["n"])]
    b = np.asarray(backing, np.float64)
    t = 0.5 * g
    return {"L": t + b[: len(g), 0], "R": t + b[: len(g), 1], "target": t}, g


def _source(root, tag="0123456789ab", cls="clean"):
    rng = np.random.default_rng(5)
    di = (rng.standard_normal(N + 24000) * 0.1).astype(np.float32)
    guitar = rng.standard_normal(N) * 0.1
    backing = (rng.standard_normal((N, 2)) * 0.05).astype(np.float32)
    song_m, _ = _mix(guitar, {"n": N}, backing)
    place = {"n": N, "sr": 48000, "cls": cls, "amp": "made-up-amp", "tag": tag, "mode": "stored"}
    doc = {**B.preset_doc(3, _dry()), "amp": "made-up-amp", "cls": cls}
    FB.write_song(B.song_dir(tag, root), B.truth_dir(tag, root), song_m, backing, place, doc, di, guitar, _mix)
    return tag


class _Render:
    """An injected render: a deterministic function of the DI and the settings; counts its calls and records the
    preroll it was given."""

    def __init__(self, drift=False, silent=False):
        self.calls, self.pre, self.drift, self.silent = 0, [], drift, silent

    def __call__(self, make, di, doc, pre):
        self.calls += 1
        self.pre.append(pre)
        if self.silent:
            return np.zeros(N)
        wet = sum(float(v) for k, v in doc["settings"].items() if k.endswith("Mix") or k.endswith("Depth"))
        y = np.asarray(di, np.float64)[:N] * (1.0 + wet)
        return y + (1e-3 * self.calls if self.drift else 0.0)


def _row(tag, kind="reverb+delay", level="reduced"):
    fac = {**_dry(), "reverb/reverbActive": "true", "reverb/reverbMix": "0.3", "delay/delayActive": "true",
           "delay/delaySync": "1", "delay/delaySyncNote": "13", "delay/delayMix": "0.4",
           "tremolo/tremoloActive": "true"}
    effects = list(F.KINDS[kind])
    s = {"tag": tag, "root": "board", "cls": "clean", "kind": kind, "effects": effects, "level": level,
         "file": "Made-Up Artist/Made-Up Preset.xml", "tempo": 100.0}
    s["block"] = F.block_settings(fac, effects, level, s["tempo"])
    s["wet"] = F.wet_tag(s)
    return s


def test_a_wet_twin_is_its_source_plus_the_block_placed_by_the_stored_parts(tmp_path):
    src, out = tmp_path / "src", tmp_path / "out"
    tag = _source(src)
    s = _row(tag)
    r = _Render()
    rec = FB.build_wet(s, out, src, make=None, render=r, place_mix=_mix, pre=6.0)
    assert r.calls == 1 and r.pre == [6.0]                           # one render call (fresh and primed: 2 renders)
    assert rec["renders"] == 2 and rec["mode"] == "fx-wet" and rec["replay"]["equal"]
    assert rec["fx"]["level"] == "reduced" and rec["truth_preroll_s"] == 6.0
    parts = B.song_parts(s["wet"], out)                               # the board reads the twin as any built song
    st = parts["truth_preset"]["settings"]
    assert st["reverb/reverbActive"] == "true" and st["delay/delayActive"] == "true"
    assert st["tremolo/tremoloActive"] == "false"                    # the kind's effects only
    assert st["delay/delayMix"] == "0.2" and st["reverb/reverbMix"] == "0.15"   # Q3: reduced, half the amount
    assert st["delay/delaySync"] == "0" and st["delay/delayPingPong"] == "false" and st["delay/delayWidth"] == "0"
    assert st["delay/delayTime"] == "600"                            # N1: 1/4 at 100 bpm, run free
    assert st["amp/gain"] == "5" and parts["truth_preset"]["select"] == 3
    assert rec["source"]["tag"] == tag and rec["source"]["place_sha256"] == B.file_sha(
        B.song_dir(tag, src) / B.SONG_FILES["place"])
    assert np.array_equal(parts["di"], B.song_parts(tag, src)["di"])  # the source's stored DI, unchanged
    again = FB.build_wet(s, out, src, make=None, render=r, place_mix=_mix, pre=6.0)
    assert again == rec and r.calls == 1                             # place.json is the resume marker


def test_the_first_twins_repeat_bit_exact_else_a_technical_stop(tmp_path):
    src = tmp_path / "src"
    tag = _source(src)
    r = _Render()
    rec = FB.build_wet(_row(tag), tmp_path / "a", src, make=None, render=r, place_mix=_mix, pre=6.0, repeat=True)
    assert r.calls == 2 and rec["renders"] == 4 and rec["repeat"]["equal"]
    with pytest.raises(SystemExit, match="not bit-exact"):
        FB.build_wet(_row(tag), tmp_path / "b", src, make=None, render=_Render(drift=True), place_mix=_mix, pre=6.0,
                     repeat=True)
    assert not (B.song_dir(_row(tag)["wet"], tmp_path / "b") / B.SONG_FILES["place"]).exists()


def test_a_silent_render_or_a_failed_replay_writes_nothing(tmp_path):
    src = tmp_path / "src"
    tag = _source(src)
    s = _row(tag)
    with pytest.raises(SystemExit, match="silent"):
        FB.build_wet(s, tmp_path / "a", src, make=None, render=_Render(silent=True), place_mix=_mix, pre=6.0)
    calls = {"n": 0}

    def drifting(g, place, backing):
        calls["n"] += 1
        m, gg = _mix(g, place, backing)
        return ({**m, "L": m["L"] + 1e-6 * calls["n"]}, gg)

    with pytest.raises(SystemExit, match="FIRST CHECK FAILED"):
        FB.build_wet(s, tmp_path / "b", src, make=None, render=_Render(), place_mix=drifting, pre=6.0)
    assert not (B.song_dir(s["wet"], tmp_path / "b") / B.SONG_FILES["place"]).exists()


def test_a_block_with_no_effect_on_refuses(tmp_path):
    src = tmp_path / "src"
    tag = _source(src)
    s = {**_row(tag), "block": {"reverb/reverbMix": "0.3"}}
    with pytest.raises(SystemExit, match="no time effect"):
        FB.build_wet(s, tmp_path / "out", src, make=None, render=_Render(), place_mix=_mix, pre=6.0)


class _Recorder:
    """A made-up renderer: records every input it is given (the process structure) and echoes it in stereo."""

    made = []

    def __init__(self):
        self.inputs, self.closed = [], False
        _Recorder.made.append(self)

    def render(self, di, sel, ed):
        self.inputs.append(np.array(di, copy=True))
        return np.stack([np.asarray(di, np.float64)] * 2, 1)

    def close(self):
        self.closed = True


def test_render_doc_is_one_silent_prime_then_the_di_at_0_s_trimmed():
    """phase_board_fx_tail_amend: a fresh process, exactly one silent prime of the DI's length, the DI kept at 0 s."""
    from learn import pretrain_set as PS

    _Recorder.made = []
    di = np.arange(N + 30000, dtype=np.float32) + 1
    y = FB.render_doc(_Recorder, di, B.preset_doc(1, {"amp/gain": "5"}))
    r = _Recorder.made[0]
    assert len(_Recorder.made) == 1 and len(r.inputs) == 2 and r.closed           # one fresh process, closed
    assert r.inputs[0].shape == di.shape and not r.inputs[0].any()               # one silent prime, the DI's length
    assert np.array_equal(r.inputs[1], di)                                         # the DI itself: 0 s of preroll
    lo = int(PS.TRIM_S * PS.SR)
    assert y.ndim == 1 and len(y) == int(PS.SEC_S * PS.SR) and y[0] == float(di[lo])   # trimmed as the judge's
    assert FB.preroll() == F.PRE_COMPARE_S == 0.0
    with pytest.raises(ValueError, match="0 s of preroll"):
        FB.render_doc(_Recorder, di, B.preset_doc(1, {"amp/gain": "5"}), 6.0)


def test_the_out_of_family_twin_keeps_the_dry_truth_and_spends_no_render(tmp_path):
    src = tmp_path / "src"
    tag = _source(src)
    s = _row(tag, kind="delay", level="shipped")
    seen = []

    def effect(g, e, block):
        seen.append((e, block["delay/delayTime"]))
        return np.asarray(g) * 0.9

    o = {"tag": tag, "cls": "clean", "effect": "delay"}
    o["oof"] = F.oof_tag(o)
    rec = FB.build_oof(o, s, tmp_path / "out", src, place_mix=_mix, effect_fn=effect)
    assert rec["renders"] == 0 and rec["mode"] == "fx-oof" and seen == [("delay", s["block"]["delay/delayTime"])]
    tp = B.song_parts(o["oof"], tmp_path / "out")["truth_preset"]
    assert F.effects_on(tp["settings"]) == []                        # the plugin cannot make it: the dry truth
    mod = rec["oof"]["morgan_module"]
    assert mod["delay/delayActive"] == "true" and mod["delay/delayTime"] == s["block"]["delay/delayTime"]
    assert mod["delay/delayPingPong"] == "false" and rec["oof"]["pedalboard"]["delay_ms"] == float(
        s["block"]["delay/delayTime"])
    assert FB.oof_morgan("reverb", {})["reverb/reverbActive"] == "true"


def test_the_open_source_effects_keep_the_length_and_change_the_sound():
    pytest.importorskip("pedalboard")
    g = np.random.default_rng(1).standard_normal(48000) * 0.1
    blk = {"delay/delayTime": "250", "delay/delayFeedback": "0.3", "delay/delayMix": "0.3"}
    for e, b in (("delay", blk), ("reverb", None)):
        y = FB.oof_effect(g, e, b)
        assert len(y) == len(g) and np.isfinite(y).all() and not np.allclose(y, g)
        assert np.array_equal(y, FB.oof_effect(g, e, b))              # deterministic
    with pytest.raises(ValueError):
        FB.oof_effect(g, "tremolo")


def test_a_dry_copy_is_its_source_file_for_file(tmp_path):
    src, dst = tmp_path / "src", tmp_path / "dst"
    tag = _source(src)
    got = FB.copy_song(tag, src, dst)
    assert len(got) == 7 and B.song_parts(tag, dst)["truth_preset"] == B.song_parts(tag, src)["truth_preset"]
    assert FB.copy_song(tag, src, dst) == []                         # nothing new
    (B.truth_dir(tag, dst) / B.TRUTH_FILES["guitar"]).write_bytes(b"changed")
    with pytest.raises(SystemExit, match="differs"):
        FB.copy_song(tag, src, dst)


def test_the_tail_rule_on_x():
    """As amended: the silent-primed repeat bit-exact, and the silent and DI primes give the same kept render."""
    rng = np.random.default_rng(2)
    y = rng.standard_normal(N) * 0.1
    on, off = {"silent": y, "again": y.copy(), "di": y.copy()}, {"silent": y * 0.5, "di": y * 0.5}
    ok = FB.tail_record(on, off)
    assert ok["passes"] and ok["why"] is None and ok["rule"] == F.KEY_TAIL_AMEND and ok["pre_s"] == 0.0
    tail = {**on, "di": y + rng.standard_normal(N) * 0.01}                 # the DI prime leaves a tail
    bad = FB.tail_record(tail, off)
    assert not bad["passes"] and "effects on" in bad["why"] and bad["db_of_out_where_not"]["on"] < -15
    assert not FB.tail_record(on, {**off, "di": off["di"] + 1e-9})["passes"]
    rep = FB.tail_record({**on, "again": y + 1e-9}, off)
    assert not rep["passes"] and "repeat" in rep["why"]


def test_the_tail_check_renders_the_probe_silent_and_di_primed(tmp_path, monkeypatch):
    from learn import amp_di_compare as A1
    from learn import song_bank as SB

    calls = []

    def silent(make, x, sel, ed):
        calls.append(("silent", ed[("delay", "delayActive")]))
        return np.asarray(x, np.float64)

    def di_primed(make, x, sel, ed):
        calls.append(("di", ed[("delay", "delayActive")]))
        return np.asarray(x, np.float64)

    plan = tmp_path / "a1"
    plan.mkdir()
    (plan / "plan.json").write_text(json.dumps({"stock": {"clean": [{"di_path": "x", "start_s": 0, "di": "d"}]}}))
    monkeypatch.setattr(A1, "a1_dir", lambda: plan)
    import packs.loader as PL

    from learn import r1_ear as R1

    monkeypatch.setattr(PL, "load_pack", lambda name: None)            # no local factory preset or pack read (CI)
    monkeypatch.setattr(R1, "parse_preset", lambda path, pack: (0, {("amp", "gain"): "5"}))
    from learn import pretrain_set as PS

    monkeypatch.setattr(PS, "section_audio", lambda p, s: np.ones(1000))
    monkeypatch.setattr(SB, "measure", lambda x: np.asarray(x, np.float32))
    rec = FB.tail_check("MAKE", tmp_path / "tail.json", silent=silent, di_primed=di_primed)
    assert rec["passes"] and rec["renders"] == FB.TAIL_RENDERS == 10
    assert calls == [("silent", "true"), ("silent", "true"), ("di", "true"), ("silent", "false"), ("di", "false")]


def test_the_tail_check_runs_once(tmp_path):
    p = tmp_path / "tail.json"
    p.write_text(json.dumps({"passes": True}))

    def no_render(*a):
        raise AssertionError("rendered")

    assert FB.tail_check(None, p, silent=no_render, di_primed=no_render) == {"passes": True}
