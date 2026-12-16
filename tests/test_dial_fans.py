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
    assert mods <= {"__future__", "argparse", "hashlib", "json", "math", "pathlib", "sys", "time", "learn"}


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
