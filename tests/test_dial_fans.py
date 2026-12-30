"""brd-dial's census (`learn/dial_fans.py`, unit U1) on a made-up bank: the pool in comparable names, the protected songs
from each source's record form, the leak hits dropped and the table on the kept pool empty, the Phase 0 pairs, the counts,
the factory effect files, minor 10's distance and the census written once. Standard library only (CI has no numpy)."""

import ast
import json
import pathlib

import pytest

from learn import board_dial as D
from learn import dial_fans as DF

REPO = pathlib.Path(__file__).resolve().parents[1]


def test_the_module_imports_only_the_standard_library_at_module_level():
    tree = ast.parse((REPO / "learn" / "dial_fans.py").read_text())
    mods = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module.split(".")[0])
    assert mods <= {"__future__", "argparse", "hashlib", "json", "math", "pathlib", "random", "sys", "time", "learn"}


def _pool():
    return {
        "windows": [
            {"id": "w1", "group": "one", "di": "goat/item_1", "session": "goat/item_1", "player": "GOAT player1",
             "band": "GOAT player1", "start_s": 10.0},
            {"id": "w2", "group": "one", "di": "goat/item_2", "session": "goat/item_2", "player": "GOAT player1",
             "band": "GOAT player1", "start_s": 10.0},
            {"id": "w3", "group": "two", "di": "goat/item_3", "session": "goat/item_3", "player": "GOAT player2",
             "band": "GOAT player2", "start_s": 10.0},
            {"id": "w4", "group": "two", "di": "set5/BandQ_SongS_Full/07_GtrDI.wav",
             "session": "set5/BandQ_SongS_Full", "player": None, "band": "Band Q", "start_s": 20.0}],
        "backings": {"one": {"set5/BandU_SongV_Full": {"band": "Band U", "sections": [0.0, 10.0]},
                             "sets-1-2/BandW_SongX_Full": {"band": "Band W", "sections": [0.0]}},
                     "two": {"set5/BandY_SongZ_Full": {"band": "Band Y",
                                                                       "sections": [0.0, 10.0, 20.0]}}},
        "labels": [{"key": "cap/a#pr12|pr12", "unit": "cap/a#pr12", "amp": "pr12", "cls": "clean", "cluster": "goat/item_7"},
                   {"key": "cap/b#ac20|ac20", "unit": "cap/b#ac20", "amp": "ac20", "cls": "crunch",
                    "cluster": "goat/item_3"},
                   {"key": "c2/x|sw50r", "unit": "c2/x", "amp": "sw50r", "cls": "crunch", "cluster": "goat/item_8"}]}


def _pairs():
    def p(i, w, g, sess, key, amp="pr12", cls="clean"):
        return {"id": i, "window": w, "group": g, "backing": {"session": sess, "sid": "s" + i},
                "label": {"key": key, "amp": amp, "cls": cls}}
    return [p("p1", "w1", "one", "set5/BandU_SongV_Full", "cap/a#pr12|pr12"),
            p("p2", "w2", "one", "sets-1-2/BandW_SongX_Full", "c2/x|sw50r", "sw50r", "crunch"),
            p("p3", "w3", "two", "set5/BandY_SongZ_Full", "cap/a#pr12|pr12"),
            p("p4", "w4", "two", "set5/BandY_SongZ_Full", "cap/a#pr12|pr12"),
            p("p5", "w1", "one", "set5/BandU_SongV_Full", "cap/b#ac20|ac20", "ac20", "crunch"),
            p("p6", "w2", "one", "set5/BandU_SongV_Full", "cap/a#pr12|pr12")]


def _songs():
    brda = DF.brda1_song("ra1", {"session_dir": "/data/x/Band Q - Song S/BandQ_SongS_Full",
                                 "files": {"di": "08_GtrDI2.wav"}, "band": "Band Q", "cls": "clean"})
    brdd = DF.brdd1_song({"tag": "dd1", "cluster": "goat/item_2", "who": "GOAT player1", "cls": "crunch", "amp": "ac20",
                          "lender": {"session": "BandT_SongT_Full"},
                          "label": {"key": "goat/item_9@1#amp|ac20"}})
    fx = DF.fx_song({"page_tag": "fx1", "di": "goat/item_5", "session": "sets-1-2/BandW_SongX_Full",
                     "who": "GOAT player2", "cls": "clean"}, 0)
    rel = DF.released_song("r1", "Some Title", DF.band_of_file("/x/Band P - Some Song.wav"))
    return [brda, brdd, fx, rel]


def test_the_protected_songs_from_each_source():
    brda, brdd, fx, rel = _songs()
    assert brda["session"] == brda["backing"] == "bandqsongs" and brda["di"] == "bandqsongs/08_gtrdi2.wav"
    assert brda["band"] == "bandq" and brda["which"] == "brda-1"
    assert brdd["di"] == brdd["session"] == "goat/item_2" and brdd["backing"] == "bandtsongt"
    assert brdd["band"] is None and brdd["player"] == "GOAT player1"
    assert fx["backing"] == "bandwsongx" and fx["label"] is None and fx["tag"] == "fx1"
    assert rel["band"] == "bandp" and rel["which"] == "brdi-1"
    assert DF.band_of_file("/x/no dash here.wav") is None


def test_finding_4_a_non_goat_effect_di_keeps_its_session_and_band():
    fx = DF.fx_song({"page_tag": "fx2", "di": "set9/BandQ_SongS_Full/09_GtrDI.wav@12.0", "session": "elsewhere",
                     "who": "Band Q", "cls": "clean"}, 1)
    assert fx["session"] == "bandqsongs" and fx["band"] == "bandq" and fx["di"] == "bandqsongs/09_gtrdi.wav"
    kinds = {(h["kind"], h["pool"]) for h in D.leak_hits([fx], DF.pool_side(_pool()))}
    assert ("session", "w4") in kinds and ("band", "w4") in kinds


def test_finding_7_released_bands_come_from_the_table():
    songs = [("r1", "Title One"), ("r2", "Title Two")]
    got = DF.released_bands(songs, {"r1": "Band P", "r2": None}, {"r1": "Band P", "r2": "Band X - wrong"})
    assert [s["band"] for s in got] == ["bandp", None] and got[1]["band_parsed"] == "Band X - wrong"
    with pytest.raises(SystemExit, match="r2"):
        DF.released_bands(songs, {"r1": "Band P"})


def test_the_census_drops_every_hit_and_the_kept_table_is_empty():
    doc = DF.census_doc(_pool(), "sha", _pairs(), ["p1", "p2", "p3", "p4", "p5"], _songs())
    hits = doc["leak"]["hits_dropped"]
    kinds = {(h["song"], h["kind"]) for h in hits}
    assert ("ra1", "session") in kinds and ("ra1", "band") in kinds                  # Band Q's window, its band
    assert ("dd1", "di_file") in kinds and ("fx1", "backing_session") in kinds
    assert doc["leak"]["hits_after"] == [] and doc["leak"]["dropped"]["windows"] == 2
    assert doc["leak"]["dropped"]["backings"] == ["bandwsongx"]
    assert doc["windows"] == ["w1", "w3"] and "sets-1-2/BandW_SongX_Full" not in doc["backings"]
    assert doc["phase0_pairs"] == ["p1", "p3", "p5"]                                  # p6 not usable; p2, p4 dropped
    c = doc["counts"]
    assert c["phase0"]["pairs"] == 3 and c["phase0"]["by_group"] == {"one": 2, "two": 1}
    assert c["windows"]["by_player"] == {"GOAT player1": 1, "GOAT player2": 1} and c["labels"]["all"] == 3
    assert c["backings"]["sessions"] == 2 and c["backings"]["sections"] == 5
    assert doc["home_ground"] == {"GOAT player1": ["dd1"], "GOAT player2": ["fx1"]}
    assert doc["protected"] == {"brda-1": 1, "brdd-1": 1, "effects-28": 1, "brdi-1": 1}
    assert doc["renders"] == 0 and doc["separations"] == 0


def test_a_label_on_a_protected_di_file_is_dropped():
    songs = [DF.brdd1_song({"tag": "dd2", "cluster": "goat/item_3", "who": "GOAT player2", "cls": "crunch",
                            "lender": {"session": "elsewhere"}, "label": {"key": "nope"}})]
    doc = DF.census_doc(_pool(), "sha", _pairs(), ["p1", "p3", "p5"], songs)
    assert "cap/b#ac20|ac20" in doc["leak"]["dropped"]["labels"] and "cap/b#ac20|ac20" not in doc["labels"]
    assert doc["phase0_pairs"] == ["p1"]


def test_the_census_refuses_a_kept_table_that_is_not_empty(monkeypatch):
    calls = {"n": 0}
    real = D.leak_hits

    def leaky(songs, pool):
        calls["n"] += 1
        got = real(songs, pool)
        return got if calls["n"] == 1 else [{"song": "x", "which": "y", "kind": "di_file", "what": "window",
                                              "pool": "w1"}]
    monkeypatch.setattr(D, "leak_hits", leaky)
    with pytest.raises(SystemExit):
        DF.census_doc(_pool(), "sha", _pairs(), ["p1"], _songs())


def test_minor_10_distance_to_the_nearest_centre_of_the_amp():
    t = {"amp": "pr12", "c": [0.5, 0.5, 0.9], "cm": [1, 1, 0]}
    cents = [{"key": "a", "amp": "pr12", "cls": "clean", "c": [0.6, 0.5, 0.0], "cm": [1, 1, 1]},
             {"key": "b", "amp": "pr12", "cls": "crunch", "c": [0.5, 0.9, 0.0], "cm": [1, 1, 1]},
             {"key": "c", "amp": "ac20", "cls": "clean", "c": [0.5, 0.5, 0.9], "cm": [1, 1, 1]}]
    n = DF.nearest(t, cents)
    assert n["key"] == "a" and abs(n["d"] - (0.01 / 2) ** 0.5) < 1e-12
    assert abs(n["d_over_sigma"] - n["d"] / 0.1) < 1e-12
    assert DF.unit_distance([1], [0], [0], [1]) is None
    assert DF.nearest({"amp": "sw50r", "c": [0], "cm": [1]}, cents) is None


def test_sigma_is_full_spaces():
    from learn import full_space as F

    assert DF.SIGMA == F.SIGMA


def test_factory_counts_less_the_held_out_files():
    on = {"reverb/reverbActive": "true", "delay/delayActive": "true", "tremolo/tremoloActive": "false"}
    off = {"reverb/reverbActive": "false", "delay/delayActive": "false", "tremolo/tremoloActive": "true"}
    factory = {f"f{i}.xml": (on if i % 2 else off) for i in range(10)}
    r = DF.factory_counts(factory, ["f1.xml", "f2.xml"])
    assert r["by_effect"] == {"reverb": 4, "delay": 4, "tremolo": 4} and r["held_out_files"] == 2
    assert r["delay_split"] == {"twins": 2, "fresh_page": 2}
    assert "f1.xml" not in r["files"]["delay"]


def test_census_writes_once(tmp_path, monkeypatch):
    monkeypatch.setattr(DF, "bank_files", lambda data=None: (_pool(), "poolsha", _pairs(), ["p1", "p3", "p5"]))
    monkeypatch.setattr(DF, "built_songs", lambda data=None: _songs()[:2])
    monkeypatch.setattr(DF, "fx_songs", lambda data=None: _songs()[2:3])
    monkeypatch.setattr(DF, "released", lambda data=None: _songs()[3:])
    monkeypatch.setattr(DF, "truth_distances", lambda songs, keys, data=None: [{"keys": len(keys)}])
    import learn.board_delay_twins as TW
    import learn.board_fx as F

    monkeypatch.setattr(F, "load_factory", lambda: {})
    monkeypatch.setattr(TW, "held_out_files", lambda data=None: [])
    doc, sha = DF.census(tmp_path, log=lambda *_: None)
    p = DF.census_path(tmp_path)
    from learn import board as B

    assert B.file_sha(p) == sha and json.loads(p.read_text())["phase0_pairs"] == doc["phase0_pairs"]
    assert doc["distances"] == [{"keys": 3}] and doc["pool_sha256"] == "poolsha"
    with pytest.raises(SystemExit):
        DF.census(tmp_path, log=lambda *_: None)


# --- U3: the fan builder's pure parts -----------------------------------------------------------------------------------------

def _ctx():
    from learn.knob_ceiling import Dim

    dims = {("ampParameters", "gain"): Dim("ampParameters", "gain", "cont", 0.0, 10.0),
            ("parameters", "gateThreshold"): Dim("parameters", "gateThreshold", "cont", -96.0, 0.0),
            ("drive1", "drive1Active"): Dim("drive1", "drive1Active", "switch", values=("false", "true")),
            ("cabParameters", "leftCabActive"): Dim("cabParameters", "leftCabActive", "switch", values=("false", "true")),
            ("cabParameters", "rightCabActive"): Dim("cabParameters", "rightCabActive", "switch",
                                                     values=("false", "true")),
            ("cabParameters", "leftMicType"): Dim("cabParameters", "leftMicType", "cat", values=("m0", "m1", "m2")),
            ("pr12Amp", "pr12Reverb"): Dim("pr12Amp", "pr12Reverb", "cont", 0.0, 10.0),
            ("delay", "delayFeedback"): Dim("delay", "delayFeedback", "cont", 0.0, 1.0),
            ("delay", "delayTime"): Dim("delay", "delayTime", "cont", 60.0, 800.0),
            ("delay", "delayActive"): Dim("delay", "delayActive", "switch", values=("false", "true")),
            ("reverb", "reverbMix"): Dim("reverb", "reverbMix", "cont", 0.0, 1.0),
            ("tremolo", "tremoloDepth"): Dim("tremolo", "tremoloDepth", "cont", 0.0, 1.0)}
    fac = {"f1": {"delay/delayActive": "true", "delay/delayFeedback": "0.4", "delay/delayTime": "300",
                  "delay/delayMix": "0.3", "delay/delaySync": "0", "delay/delayTempo": "120"}}
    return {"dims": dims, "gate_u": 0.4, "springs": {("pr12Amp", "pr12Reverb")}, "spring_min": 1e-3, "sigma": 0.1,
            "keep_p": 0.7, "mics": ["m0", "m1", "m2"], "free": {("delay", "delaySync"): "0"}, "factory": fac,
            "fx_files": {"delay": ["f1"], "reverb": [], "tremolo": []}, "sections": ["fxParameters"],
            "section_members": {"fxParameters": (("delay", "delayActive"),)}, "neutral": {}}


def _centres():
    out = []
    for i, amp in enumerate(D.AMPS * 4):
        out.append({"key": f"cap/{i // 3:02d}#{amp}|{amp}", "amp": amp, "cls": D.CLASSES[i % 2], "cluster": f"goat/i{i}",
                    "select": D.AMPS.index(amp), "settings": {"ampParameters/gain": "5", "drive1/drive1Active": "true",
                                                              "cabParameters/leftCabActive": "true",
                                                              "cabParameters/rightCabActive": "false",
                                                              "pr12Amp/pr12Reverb": "0"}})
    return out


def _windows(n=12):
    return [{"id": f"w{i:02d}", "group": D.GROUPS[i % 2], "di": f"goat/d{i}", "key": f"{D.GROUPS[i % 2]}|goat/d{i}@5.0",
             "session": f"goat/d{i}", "band": f"band{i % 2}"} for i in range(n)]


def _sections():
    return {g: [{"sid": f"s{g}{j}", "session": f"sess{g}{j}", "band": "other" if j else "band0", "start_s": 10.0 * j}
                for j in range(3)] for g in D.GROUPS}


def test_pick_windows_half_a_group_unused_first_and_seeded():
    w = _windows(40)
    a = DF.pick_windows(w, 10, {}, 1, "pilot")
    assert len(a) == 10 and sum(x.endswith(("0", "2", "4", "6", "8")) for x in a) == 5 and a == DF.pick_windows(w, 10, {}, 1, "pilot")
    b = DF.pick_windows(w, 10, {i: 1 for i in a}, 1, "batch1")
    assert not set(a) & set(b)                                                              # new windows first
    with pytest.raises(SystemExit):
        DF.pick_windows(w[:4], 10, {}, 1, "pilot")


def test_unit_draw_jitter_wide_springs_and_the_gate_cap():
    import random as rnd

    c = _ctx()
    centre = {("ampParameters", "gain"): "5", ("drive1", "drive1Active"): "true", ("pr12Amp", "pr12Reverb"): "2"}
    js = [DF.unit_draw(rnd.Random(i), "jitter", centre, c["dims"], 0.4, c["springs"], 1e-3, 0.1, 0.7, c["mics"])
          for i in range(300)]
    gains = [float(x[("ampParameters", "gain")]) for x in js]
    assert abs(sum(gains) / len(gains) - 5.0) < 0.3 and max(abs(g - 5) for g in gains) < 5
    assert 0.75 < sum(x[("drive1", "drive1Active")] == "true" for x in js) / 300 < 0.95       # kept 0.7 + coin 0.15
    assert all(float(x[("pr12Amp", "pr12Reverb")]) > 0 for x in js)                           # an on spring stays on
    ws = [DF.unit_draw(rnd.Random(i), "wide", centre, c["dims"], 0.4, c["springs"], 1e-3, 0.1, 0.7, c["mics"])
          for i in range(300)]
    thr = [c["dims"][("parameters", "gateThreshold")].to_unit(float(x[("parameters", "gateThreshold")])) for x in ws]
    assert max(thr) <= 0.4 + 1e-9                                                             # under the factory cap
    assert 0.3 < sum(x[("pr12Amp", "pr12Reverb")] == "0" for x in ws) / 300 < 0.7
    assert {x[("cabParameters", "leftMicType")] for x in ws} == {"m0", "m1", "m2"}


def test_a_factory_blocks_feedback_is_capped_and_the_file_kept():
    blk, capped = DF.cap_feedback({D.FEEDBACK_KEY: "0.85", "delay/delayTime": "420"})
    assert capped and float(blk[D.FEEDBACK_KEY]) == D.FEEDBACK_MAX and blk["delay/delayTime"] == "420"
    assert DF.cap_feedback({D.FEEDBACK_KEY: "0.5"}) == ({D.FEEDBACK_KEY: "0.5"}, False)
    assert DF.cap_feedback({"reverb/reverbMix": "0.5"})[1] is False
    assert DF.feedback_ok(blk)


def test_uniform_blocks_keep_the_feedback_under_the_cap():
    import random as rnd

    c = _ctx()
    for i in range(200):
        b = DF.uniform_block(rnd.Random(i), "delay", c["dims"])
        assert float(b[D.FEEDBACK_KEY]) <= D.FEEDBACK_MAX + 1e-9 and b["delay/delayActive"] == "true"
        assert b["delay/delaySync"] == "0" and b["delay/delayPingPong"] == "false"


def test_preset_draw_and_the_example():
    import random as rnd

    c = _ctx()
    cents = _centres()
    ps = [DF.preset_draw(rnd.Random(i), "pr12", [x for x in cents if x["amp"] == "pr12"], c) for i in range(300)]
    assert all(p["settings"]["parameters/doublerActive"] == "false" for p in ps)
    assert all("true" in (p["settings"]["cabParameters/leftCabActive"], p["settings"]["cabParameters/rightCabActive"])
               for p in ps)
    assert all((p["mode"] == "wide") == (p["cls"] is None) for p in ps)
    assert 0.7 < sum(p["mode"] == "jitter" for p in ps) / 300 < 0.9
    for e in D.EFFECTS:
        on = sum(p["fx"][e]["on"] for p in ps) / 300
        assert 0.2 < on < 0.47, (e, on)
    assert any(p["fx"]["delay"].get("kind") == "factory" for p in ps)
    assert all(p["fx"]["reverb"].get("kind") != "factory" for p in ps)                         # no eligible file
    w = _windows(2)[0]
    ex = DF.example_draw("pilot", w, 0, cents, _sections()[w["group"]], c)
    assert ex == DF.example_draw("pilot", w, 0, cents, _sections()[w["group"]], c)
    assert len(ex["alternates"]) == D.ALTERNATES and ex["backing"]["band"] != w["band"]
    assert ex["backing"]["session"] != w["session"]
    pool = [x for x in cents if x["cluster"] != w["di"]]
    assert ex["centre"] in {x["key"] for x in pool}


def test_the_draw_doc_its_checks_and_the_smoke_examples():
    c = _ctx()
    cents = _centres()
    wins = _windows(12)
    cen = {"windows": [w["id"] for w in wins], "labels": [x["key"] for x in cents],
           "backings": [s["session"] for ss in _sections().values() for s in ss]}
    d = DF.draw_doc("pilot", wins, cen, cents, _sections(), c, n_windows=8, k=3)
    assert d["counts"]["examples"] == 24 and d["counts"]["by_group"] == {"one": 12, "two": 12}
    assert DF.draw_problems(d, cen, wins) == []
    bad = json.loads(json.dumps(d))
    bad["examples"][0]["centre"] = "made-up"
    bad["examples"][1]["settings"][D.FEEDBACK_KEY] = "0.9"
    bad["examples"][1]["settings"]["delay/delayActive"] = "true"                              # checked where it is heard
    probs = DF.draw_problems(bad, cen, wins)
    assert any("made-up" in p for p in probs) and any("feedback" in p for p in probs)
    d2 = DF.draw_doc("pilot", wins, cen, cents, _sections(), c, n_windows=8, k=3)
    sm = DF.smoke_examples(dict(d2, examples=d2["examples"]))
    assert len({e["window"] for e in sm}) <= D.SMOKE_WINDOWS and all(e["j"] < D.SMOKE_K for e in sm)


def test_render_and_stem_checks_and_the_kept_renders():
    ex = [{"id": f"e{i}", "amp": "pr12", "cls": "clean", "alternates": [{"amp": "ac20", "cls": "crunch"}] * 3}
          for i in range(5)]
    tried = [{"alt": 0, "refused": None}]
    rows = {"e0": {"tried": tried, "repeat": {"equal": True}}, "e1": {"tried": tried},
            "e2": {"tried": [{"alt": 0, "refused": "quiet"}, {"alt": 1, "refused": None}], "alt": 1, "lufs": -55.0},
            "e3": {"tried": [{"alt": a, "refused": "x"} for a in range(4)], "refused_all": True}}
    faults, n = DF.render_check(ex, rows)
    assert faults[0] == "1 examples neither rendered nor refused" and "2%" in faults[1]          # S1: 1 of 5 refused
    assert n["refused_stop"] == faults[1]
    assert n["refused_all"] == 1 and n["alternates_taken"] == 1 and n["refusals"] == 5 and n["quiet"] == 1
    assert n["render_calls"] == 1 + 1 + 2 + 4 + 1 and n["renders"] == 2 * n["render_calls"]
    cc = n["class_counts"]                                                       # the audit's call: drawn and rendered
    assert cc["as_drawn"]["by_cls"] == {"clean": 5} and cc["as_rendered"]["by_cls"] == {"clean": 2, "crunch": 1}
    assert cc["as_rendered"]["by_amp"] == {"ac20": 1, "pr12": 2}
    rows["e4"] = {"tried": tried, "repeat": {"equal": False}}
    assert any("bit-exact" in f for f in DF.render_check(ex, rows)[0])
    assert DF.stem_check(["a", "b"], {"a": {"problems": []}}) == ["1 rendered examples not separated"]
    assert DF.stem_check(["a"], {"a": {"problems": ["silent"]}})
    ids = [f"e{i}" for i in range(100)]
    k = DF.kept_render_ids(ids)
    assert len(k) <= D.KEEP_RENDERS + D.REPEAT_FIRST and {"e0", "e1"} <= k and DF.kept_render_ids(ids, True) == set(ids)


def test_the_throughput_choice():
    rec = {"1": {"s_a_stem": 3.0}, "2": {"s_a_stem": 2.0, "worst_db": -80.0}, "4": {"s_a_stem": 1.5, "worst_db": -40.0}}
    assert DF.throughput_choice(rec) == 2                                                      # 4 is faster, not equal
    rec["2"]["error"] = "shape"
    assert DF.throughput_choice(rec) == 1


def test_flac_round_trip_scales_a_peak_over_full_scale(tmp_path):
    np = pytest.importorskip("numpy")
    pytest.importorskip("soundfile")
    y = np.sin(np.linspace(0, 100, 48000)) * 1.7
    dec, scale = DF.flac_write(tmp_path / "x.flac", y)
    assert scale > 1.7 and np.max(np.abs(dec - y)) < 1e-5 * scale
    assert np.array_equal(DF.flac_read(tmp_path / "x.flac", scale), dec)
    dec1, s1 = DF.flac_write(tmp_path / "y.flac", y / 4)
    assert s1 == 1.0


@pytest.mark.parametrize("mastered", [False, True])
def test_a_kept_render_is_stored_as_hashed_and_its_mix_rebuilds(tmp_path, mastered):
    """The smoke stop of 2026-12-17: kept renders stored as float32 while render_sha256 and mix_float_sha256 hash the
    float64 render, so verify's mix rebuild failed on 11 of 12. The stored render's sha256 is render_sha256, and the
    mix rebuilt from it is mix_float_sha256; a float32 copy would fail both."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("soundfile")
    pytest.importorskip("pyloudnorm")
    from learn import audibility_measure as AM
    from learn import stem_pairs as SP

    rng = np.random.default_rng(7)
    t = np.arange(SP.N_SEC) / SP.SR
    y = 0.3 * np.sin(2 * np.pi * 196.0 * t) * (1 + 0.5 * np.sin(2 * np.pi * 1.3 * t))
    y = y + 0.01 * rng.standard_normal(SP.N_SEC)
    pth = {k: tmp_path / k for k in ("bank", "mix", "renders")}
    pth["bank"].mkdir()
    np.save(pth["bank"] / "b1.npy", (0.1 * rng.standard_normal((SP.N_SEC, 2))).astype(np.float32))
    e = {"id": "e1", "backing": {"sid": "b1"}, "g2r_db": 3.0, "mid_lufs": -16.0, "mastered": mastered, "pan": -0.14}
    row = DF.mix_and_keep(pth, e, y, keep=True)
    got = DF.load_render(pth, "e1")
    assert np.load(pth["renders"] / "e1.npy").dtype == np.float64
    assert AM.audio_sha(got) == row["render_sha256"] == AM.audio_sha(y)
    assert DF.rebuilt_mix_sha(pth, e, got) == row["mix_float_sha256"]
    assert SP.mid_sha(DF.flac_read(pth["mix"] / "e1.flac", row["mix_scale"])) == row["mix_sha256"]   # separate's read
    y32 = y.astype(np.float32).astype(np.float64)                                       # the old storage
    assert AM.audio_sha(y32) != row["render_sha256"]
    assert DF.rebuilt_mix_sha(pth, e, y32) != row["mix_float_sha256"]
    e2 = dict(e, id="e2")
    DF.mix_and_keep(pth, e2, y, keep=False)
    assert not (pth["renders"] / "e2.npy").exists() and (pth["mix"] / "e2.flac").exists()


@pytest.mark.parametrize("named, silent, act, problem", [
    (True, "all", {"A": 0.0, "B": 0.0}, True),
    (False, "all", {"A": 1.0, "B": 1.0}, False),
    (True, "half A", {"A": 0.0, "B": 1.0}, True),
    (False, "half A", {"A": 0.0, "B": 1.0}, True)])               # a stored draw's problem is recorded, never a stop
def test_the_bank_stops_on_a_problem_only_when_the_draw_names_its_check(tmp_path, monkeypatch, named, silent, act,
                                                                        problem):
    """The flow audit's D2: the row's problems were written and nothing read them. A stored draw names no check."""
    np = pytest.importorskip("numpy")
    from learn import stem_pairs as SP

    draw = {"sections": {"s0": {"stems": ["01_Kick.wav"]}}, **({"bank_check": SP.BANK_CHECK} if named else {})}
    pth = {k: tmp_path / k for k in ("bank", "rows")} | {"stop": tmp_path / "STOPPED.json"}
    pth["bank"].mkdir()
    monkeypatch.setattr(DF, "examples_of", lambda part, data, smoke: (draw, [{"backing": {"sid": "s0"}}]))
    monkeypatch.setattr(DF, "fan_paths", lambda part, data, smoke: pth)
    monkeypatch.setattr(DF, "disk_guard", lambda: None)
    arr = np.zeros((SP.N_SEC, 2))
    if silent == "half A":
        arr[int(5.5 * SP.SR):] = 0.1
    monkeypatch.setattr(SP, "bank_section", lambda sec: (arr, {}))
    a = type("A", (), {"part": "made-up", "data_dir": tmp_path, "smoke": False})()
    if named:
        with pytest.raises(SystemExit):
            DF.cmd_bank(a)
        assert "s0" in json.loads(pth["stop"].read_text())["reason"]
    else:
        DF.cmd_bank(a)
        assert not pth["stop"].exists()
    row = DF.rows_by_id(pth["rows"], "bank")["s0"]
    assert (row["activity"], bool(row["problems"])) == (act, problem)


def test_a_new_draw_names_the_new_bank_check(tmp_path, monkeypatch):
    from learn import board_delay_twins as TW
    from learn import board_fx as BF
    from learn import stem_pairs as SP

    cp = tmp_path / "census.json"
    cp.write_text("{}")
    for obj, name, fn in ((DF, "guard_amend", lambda data: ({}, {"labels": []})), (DF, "batch_guard", lambda p, d: None),
                          (DF, "bank_files", lambda data: ({"backings": {}, "windows": []}, None, None, None)),
                          (DF, "draw_context", lambda *a: {}), (BF, "load_factory", dict),
                          (TW, "held_out_files", lambda data: []), (SP, "section_list", lambda b: {}),
                          (DF, "centre_labels", lambda pool, lb: []), (DF, "used_windows", lambda *a, **k: {}),
                          (DF, "draw_doc", lambda *a, **k: {"examples": [], "counts": {}}),
                          (DF, "draw_problems", lambda *a: []), (DF, "census_path", lambda data: cp)):
        monkeypatch.setattr(obj, name, fn)
    DF.cmd_draw(type("A", (), {"part": "pilot", "data_dir": tmp_path})())
    doc = json.loads((DF.part_root("pilot", tmp_path) / "draw.json").read_text())
    assert doc["bank_check"] == SP.BANK_CHECK == SP.BANK_SOUNDING


def test_encode_named_masks_what_does_not_sound():
    from learn import full_space as F

    n = DF.encode_named([0.5] * len(F.CONT), [1] + [0] * (len(F.CONT) - 1), [1] * len(F.SW), [0] * len(F.SW),
                        [2] * len(F.CAT), [1] * len(F.CAT))
    assert n["cont"][F.CONT[0]] == 0.5 and n["cont"][F.CONT[1]] is None
    assert set(n["sw"].values()) == {None} and set(n["cat"].values()) == {2}


def test_separate_batch_one_is_the_products_call():
    np = pytest.importorskip("numpy")
    got = DF.separate_batch(lambda x: x * 0.5, [np.ones(10)])
    assert len(got) == 1 and float(got[0][0]) == 0.5


def _bank_outcome(tmp_path, code="DBK-reads"):
    from learn import board as B
    from learn import dial_read as R

    p = R.paths(tmp_path)["outcome"]
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"code": code}) + "\n")
    return {D.KEY_BANK_OUT: {"sha256": B.file_sha(p), "code": code}}


def test_the_fan_steps_refuse_without_the_amendment_on_main(tmp_path, monkeypatch):
    from learn import dial_read as R

    monkeypatch.setattr(R, "guard", lambda data=None, entry=None: {"census": True})
    e = {D.KEY: D.declaration()}
    with pytest.raises(SystemExit, match="no phase_board_dial_pilot_amend"):
        DF.guard_amend(tmp_path, e)
    with pytest.raises(SystemExit, match="the code moved"):
        DF.guard_amend(tmp_path, dict(e, **{D.KEY_PILOT_AMEND: {"other": 1}}))
    e = dict(e, **{D.KEY_PILOT_AMEND: D.pilot_amend()})
    with pytest.raises(SystemExit, match="no phase_board_dial_bank_outcome"):                  # F3
        DF.guard_amend(tmp_path, e)
    seal = _bank_outcome(tmp_path)
    assert DF.guard_amend(tmp_path, dict(e, **seal))[1] == {"census": True}
    with pytest.raises(SystemExit, match="not DBK-reads"):
        DF.guard_amend(tmp_path, dict(e, **{D.KEY_BANK_OUT: dict(seal[D.KEY_BANK_OUT], code="DBK-none")}))
    with pytest.raises(SystemExit, match="sha256 differs"):
        DF.guard_amend(tmp_path, dict(e, **{D.KEY_BANK_OUT: dict(seal[D.KEY_BANK_OUT], sha256="0" * 64)}))
    none = _bank_outcome(tmp_path, "DBK-none")
    with pytest.raises(SystemExit, match="not DBK-reads"):
        DF.guard_amend(tmp_path, dict(e, **none))
    e = dict(e, **_bank_outcome(tmp_path))
    with pytest.raises(SystemExit, match="no draw"):
        DF.sealed_draw("pilot", tmp_path, e)
    d = DF.part_root("pilot", tmp_path) / "draw.json"
    d.parent.mkdir(parents=True)
    d.write_text("{}\n")
    with pytest.raises(SystemExit, match="merge the seal first"):
        DF.sealed_draw("pilot", tmp_path, e)
    from learn import board as B

    ok = dict(e, **{D.KEY_PILOT_DRAW: {"sha256": B.file_sha(d)}})
    assert DF.sealed_draw("pilot", tmp_path, ok) == {}


def test_a_factory_file_above_the_cap_is_drawn_capped():
    import random as rnd

    c = _ctx()
    c["factory"]["f2"] = dict(c["factory"]["f1"], **{"delay/delayFeedback": "0.9"})
    c["fx_files"]["delay"] = ["f1", "f2"]
    cents = [x for x in _centres() if x["amp"] == "pr12"]
    ps = [DF.preset_draw(rnd.Random(i), "pr12", cents, c) for i in range(400)]
    assert all(DF.feedback_ok(p["settings"]) for p in ps)
    capped = [p for p in ps if p["fx"]["delay"].get("feedback_capped")]
    assert capped and all(p["fx"]["delay"]["file"] == "f2" for p in capped)
    assert DF.draw_counts([dict(p, group="one", window="w", tries=1) for p in ps])["feedback_capped"] == len(capped)


def test_a_delay_that_is_off_is_not_redrawn_for_its_feedback(monkeypatch):
    import random as rnd

    assert DF.feedback_ok({D.FEEDBACK_KEY: "0.9", "delay/delayActive": "false"})
    assert DF.feedback_ok({D.FEEDBACK_KEY: "0.9"})                                               # no switch: off
    assert not DF.feedback_ok({D.FEEDBACK_KEY: "0.9", "delay/delayActive": "true"})
    assert DF.feedback_ok({D.FEEDBACK_KEY: "0.6", "delay/delayActive": "true"})
    monkeypatch.setattr(D, "JITTER_SHARE", 0.0)                                                  # wide draws only
    c = _ctx()
    cents = [x for x in _centres() if x["amp"] == "pr12"]
    ps = [DF.preset_draw(rnd.Random(i), "pr12", cents, c) for i in range(3000)]
    assert all(p["mode"] == "wide" for p in ps)
    share = sum(p["fx"]["delay"]["on"] for p in ps) / len(ps)
    assert abs(share - 1 / 3) < 0.03, share                                                     # was about 0.47 (draw 763b67d4)
    assert any(float(p["settings"][D.FEEDBACK_KEY]) > 0.6 for p in ps if not p["fx"]["delay"]["on"])


def test_the_lag_rule_reads_only_renders_with_no_time_effect_and_no_room_mic():
    dry = {"delay/delayActive": "false", "reverb/reverbActive": "false", "tremolo/tremoloActive": "false",
           "cabParameters/leftCabActive": "true", "cabParameters/rightCabActive": "true",
           "cabParameters/leftRoomActive": "false", "cabParameters/rightRoomActive": "false"}
    assert D.lag_eligible(dry)
    assert not D.lag_eligible(dict(dry, **{"delay/delayActive": "true"}))
    assert not D.lag_eligible(dict(dry, **{"tremolo/tremoloActive": "true"}))
    assert not D.lag_eligible(dict(dry, **{"cabParameters/rightRoomActive": "true"}))          # the smoke stop's case
    assert D.lag_eligible(dict(dry, **{"cabParameters/rightRoomActive": "true",
                                      "cabParameters/rightCabActive": "false"}))              # a room on a cab that is off
    lags = {"a": 61, "b": 915, "c": 60}
    rule, beside = DF.lag_split(lags, {"a": dry, "b": dict(dry, **{"cabParameters/rightRoomActive": "true"}), "c": dry})
    assert rule == {"a": 61, "c": 60} and beside == {"b": 915}
    from learn import board_retrain as T

    assert T.render_lag_check(list(rule.values()))[0]
    ids = [f"e{i}" for i in range(200)]
    elig = {f"e{i}" for i in range(0, 200, 5)}
    k = DF.kept_render_ids(ids, eligible=elig)
    assert k - {"e0", "e1"} <= elig and len(k - {"e0", "e1"}) >= D.KEEP_RENDERS - 2
    assert DF.kept_render_ids(ids, eligible=elig) == k and DF.kept_render_ids(ids, True, eligible=elig) == set(ids)
    assert DF.kept_render_ids(ids) != k                                                        # the old draw, unchanged


def test_a_batchs_spend_waits_on_the_pilot_result_and_drt(tmp_path, monkeypatch):
    """The PR #745 review's F2: a batch's draw, renders and separations refuse unless pilot_result('batch') passes (the
    pilot's sealed cell and DRT's sealed outcome); the pilot itself is not gated by it."""
    from learn import dial_read as R

    calls = []

    def refuse(step, data=None, entry=None):
        calls.append(step)
        raise SystemExit("needs DRT first: no sealed phase_board_dial_realamp_outcome")
    monkeypatch.setattr(R, "pilot_result", refuse)
    assert DF.batch_guard("pilot", tmp_path) is None and calls == []
    with pytest.raises(SystemExit, match="realamp_outcome"):
        DF.batch_guard("batch1", tmp_path)
    monkeypatch.setattr(DF, "sealed_draw", lambda part, data=None, entry=None: {"examples": []})
    with pytest.raises(SystemExit, match="realamp_outcome"):
        DF.examples_of("batch1", tmp_path)                                  # bank, renders, separations, features
    assert DF.examples_of("pilot", tmp_path) == ({"examples": []}, [])
    monkeypatch.setattr(DF, "guard_amend", lambda data=None, entry=None: ({}, {}))
    with pytest.raises(SystemExit, match="realamp_outcome"):
        DF.cmd_draw(type("A", (), {"part": "batch1", "data_dir": tmp_path})())
    assert calls == ["batch"] * 3
    monkeypatch.setattr(R, "pilot_result", lambda step, data=None, entry=None: {"ok": step})
    assert DF.batch_guard("batch1", tmp_path) == {"ok": "batch"}
