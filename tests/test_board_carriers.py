"""brd-search's stock dry guitars and real-label band (`learn/board_carriers.py`, unit U2): the pool's filters counted by
name and its overlap, the class floor, matched-4 and fixed-2, the joined one-process path, the pitch estimator, the
band's rows, leaks, specs and cells. Pure apart from the numpy tests (behind importorskip); test keys are plainly made
up."""

import hashlib
import math
import pathlib

import pytest

from learn import board as B
from learn import board_carriers as BC
from learn import board_search as S

REPO = pathlib.Path(__file__).resolve().parents[1]


def test_the_module_imports_no_numpy_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board_carriers; print('numpy' in sys.modules, 'scipy' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


def test_bad_di_is_loudness_steps_list_and_ids_are_capture_labels_form():
    from learn import loudness_step as LS

    assert set(BC.BAD_DI) == set(LS.EXCLUDE_DI)
    want = "lib-" + hashlib.sha256(b"made-up-set/Made-Up_Session/01_DI.wav@15.0").hexdigest()[:12]
    assert BC.section_id("made-up-set/Made-Up_Session/01_DI.wav", 15.0) == want
    assert BC.session_of("made-up-set/Made-Up_Session/01_DI.wav") == "made-up-set/Made-Up_Session"


def test_paths_sit_under_the_search_root(tmp_path):
    assert BC.pool_path(tmp_path) == S.search_root(tmp_path) / "pool.json"
    assert BC.band_path(tmp_path) == S.search_root(tmp_path) / "band.json"
    assert BC.screen_draw_path(tmp_path) == S.screen_root(tmp_path) / "draw.json"


def _sec(i, di=None, band="Made-Up Band", tag="clean", start=0.0, trusted=True):
    return {"di": di or f"made-up-set/Made-Up_S{i}/0{i}_DI.wav", "start_s": start, "band": band, "gain_class": tag,
            "path": f"/made/up/{i}.wav", "source": "made-up", "onset_rate": 1.0 + i, "trusted": trusted}


SEALED = {"di": {"made-up-set/Made-Up_Sealed/01_DI.wav"}, "bands": {"Made-Up V-real Band"},
          "sessions": {"made-up-set/Made-Up_NS"}}
BOARD = [{"cluster": "made-up-set/Made-Up_Board/01_DI.wav", "group": "made-up-set/Made-Up_Board", "who": "Board Band"},
         {"artist": "Made-Up Real Artist"}]
SCREEN = [{"cluster": "made-up-set/Made-Up_Screen/01_DI.wav", "group": "Made-Up Screen Player", "who": "Screen Band"}]


def _pool_cases():
    bad = "made-up-set/Made-Up_Bad/01_DI.wav"   # BAD_DI's own ids are real sections: tested with a patched list
    return [
        _sec(1),                                                                       # kept, clean
        _sec(2, tag="crunch"),                                                         # kept, crunch
        _sec(3, trusted=False),                                                        # not trusted
        _sec(4, tag="high-gain"),                                                      # tag
        _sec(5, tag=None),                                                             # tag
        _sec(6, di=bad),                                                               # bad DI (patched list)
        _sec(7, di="made-up-set/Made-Up_Sealed/01_DI.wav"),                            # sealed file
        _sec(8, band="Made-Up V-real Band"),                                           # sealed band
        _sec(9, di="made-up-set/Made-Up_NS/02_DI.wav"),                                # sealed session
        _sec(10, di="made-up-set/Made-Up_Board/01_DI.wav"),                            # board DI file
        _sec(11, di="made-up-set/Made-Up_Board/02_DI.wav"),                            # board session
        _sec(12, band="board band"),                                                   # board player (normalised)
        _sec(13, band="Made-Up Real Artist"),                                          # a real song's artist
        _sec(14, di="made-up-set/Made-Up_Screen/01_DI.wav"),                           # screen DI file
        _sec(15, di="made-up-set/Made-Up_Screen/03_DI.wav"),                           # screen session (its folder)
        _sec(16, band="Screen Band"),                                                  # screen player
        _sec(17, band="Drowning"),                                                     # out band
    ]


PER_CLASS = {"clean": ("clean",), "crunch": ("crunch",)}   # each class by its own tag (the plan's first rule)


def test_pool_filter_counts_each_filter_by_name_under_its_first_reason():
    secs = _pool_cases()
    bad_id = BC.section_id("made-up-set/Made-Up_Bad/01_DI.wav", 0.0)
    rows, counts = BC.pool_filter(secs, lambda s: s["trusted"], BOARD, SCREEN, SEALED, bad=(bad_id,),
                                  class_tags=PER_CLASS)
    assert [r["id"] for r in rows] == [BC.section_id(secs[0]["di"], 0.0), BC.section_id(secs[1]["di"], 0.0)]
    assert [r["cls"] for r in rows] == ["clean", "crunch"]
    assert list(counts) == list(BC.POOL_FILTERS)
    assert counts == {BC.POOL_FILTERS[0]: 1, BC.POOL_FILTERS[1]: 2, BC.POOL_FILTERS[2]: 1, BC.POOL_FILTERS[3]: 3,
                      BC.POOL_FILTERS[4]: 1, BC.POOL_FILTERS[5]: 1, BC.POOL_FILTERS[6]: 2, BC.POOL_FILTERS[7]: 1,
                      BC.POOL_FILTERS[8]: 1, BC.POOL_FILTERS[9]: 1, BC.POOL_FILTERS[10]: 1}
    r = rows[0]
    for k in ("id", "di_file", "session", "player", "cls"):            # the declared row keys (descriptors added later)
        assert k in r
    assert r["session"] == "made-up-set/Made-Up_S1" and r["player"] == "Made-Up Band"
    # the default bad list is loudness_step's: a made-up section is never on it
    rows2, counts2 = BC.pool_filter(secs, lambda s: s["trusted"], BOARD, SCREEN, SEALED, class_tags=PER_CLASS)
    assert counts2[BC.POOL_FILTERS[2]] == 0 and len(rows2) == 3
    rows3, counts3 = BC.pool_filter(secs, lambda s: s["trusted"], BOARD, SCREEN, SEALED)   # the default: option (a)
    assert counts3 == counts2 and len(rows3) == 2 * len(rows2)


def test_a_tag_given_to_both_classes_makes_a_row_in_each():
    secs = [_sec(1), _sec(2, tag="crunch"), _sec(3, tag="high-gain")]
    both = {"clean": ("clean", "crunch"), "crunch": ("clean", "crunch")}
    rows, counts = BC.pool_filter(secs, lambda s: True, [], [], {"di": set(), "bands": set(), "sessions": set()},
                                  class_tags=both)
    assert [(r["id"], r["cls"]) for r in rows] == [(BC.section_id(secs[0]["di"], 0.0), "clean"),
                                                   (BC.section_id(secs[0]["di"], 0.0), "crunch"),
                                                   (BC.section_id(secs[1]["di"], 0.0), "clean"),
                                                   (BC.section_id(secs[1]["di"], 0.0), "crunch")]
    assert counts[BC.POOL_FILTERS[1]] == 1 and rows[2]["gain_tag"] == "crunch"
    assert BC.CLASS_TAGS == both                                             # option (a), the orchestrator's call
    assert "option (a)" in BC.CLASS_TAGS_CALL["call"] and BC.CLASS_TAGS_CALL["why"]


def test_overlap_report_counts_every_kind_before_any_filter():
    secs = _pool_cases()
    ov = BC.overlap_report(secs, BOARD, SCREEN)
    assert list(ov) == list(BC.OVERLAP_FILTERS)
    assert ov == {BC.POOL_FILTERS[4]: 1, BC.POOL_FILTERS[5]: 2, BC.POOL_FILTERS[6]: 2, BC.POOL_FILTERS[7]: 1,
                  BC.POOL_FILTERS[8]: 2, BC.POOL_FILTERS[9]: 1}
    assert set(BC.overlap_report([_sec(1)], BOARD, SCREEN).values()) == {0}


def test_the_pool_refuses_under_its_floor_per_class():
    rows = [{"cls": "clean", "di_file": f"f{i % 4}"} for i in range(12)] + \
        [{"cls": "crunch", "di_file": f"g{i % 3}"} for i in range(12)]
    cc = BC.class_counts(rows)
    assert cc == {"clean": {"sections": 12, "files": 4}, "crunch": {"sections": 12, "files": 3}}
    short = BC.pool_short(cc)
    assert len(short) == 1 and short[0].startswith("crunch: 12 sections on 3 DI files")
    assert BC.pool_short({"clean": {"sections": 11, "files": 9}})
    assert not BC.pool_short({"clean": {"sections": 12, "files": 4}})


def test_tag_counts_count_the_trusted_sections_by_tag():
    secs = [_sec(1), _sec(2, tag=None), _sec(3, tag=None, trusted=False), _sec(4, di="made-up-set/Made-Up_S1/01_DI.wav")]
    assert BC.tag_counts(secs, lambda s: s["trusted"]) == {"None": {"sections": 1, "files": 1},
                                                           "clean": {"sections": 2, "files": 1}}


def _pool(n=12, files=6, cls="clean"):
    return {"rows": [{"id": f"made-up-section-{i}", "di_file": f"made-up-file-{i % files}", "session": "made-up-session",
                      "player": "Made-Up Band", "cls": cls, "path": f"/made/up/{i}.wav", "start_s": 5.0 * i,
                      "onset_rate": float(i), "pitch_median": 50.0 + i, "pitch_spread": 3.0}
                     for i in range(n)]}


def test_song_carriers_take_four_on_four_files_nearest_first_and_join_the_rows():
    pool = _pool()
    pool["rows"] += [{**r, "id": r["id"] + "-crunch", "cls": "crunch"} for r in _pool()["rows"]]
    stem = {"onset_rate": 0.2, "pitch_median": 50.0, "pitch_spread": 3.0}
    m = BC.song_carriers(stem, "clean", pool)
    assert m["set"] == S.MATCHED and [c["id"] for c in m["carriers"]] == [f"made-up-section-{i}" for i in range(4)]
    assert len({c["di_file"] for c in m["carriers"]}) == 4 and all(c["cls"] == "clean" for c in m["carriers"])
    assert all("path" in c and "distance" in c for c in m["carriers"])
    assert m["carriers"] == sorted(m["carriers"], key=lambda c: c["distance"])
    assert BC.song_carriers(stem, "clean", pool) == m                       # the same stem, the same carriers
    assert [c["id"] for c in BC.first_k(m, 2)["carriers"]] == [f"made-up-section-{i}" for i in range(2)]
    assert BC.first_k(m, 3)["set"] == "matched-3"
    with pytest.raises(ValueError):
        BC.first_k(m, 5)
    with pytest.raises(SystemExit):
        BC.song_carriers(stem, "clean", _pool(n=12, files=3))              # under 4 DI files


def test_fixed_rows_are_the_a1_pair_as_shipped():
    plan = {"stock": {"clean": [{"unit": "made-up-cap-1", "di": "made-up/S1/01_DI.wav", "di_path": "/made/up/1.wav",
                                 "start_s": 0.25},
                                {"unit": "made-up-cap-2", "di": "made-up/S2/02_DI.wav", "di_path": "/made/up/2.wav",
                                 "start_s": 0.25}],
                      "crunch": [{"unit": "made-up-cap-3", "di": "made-up/S3/03_DI.wav", "di_path": "/made/up/3.wav",
                                  "start_s": 0.25}]}}
    f = BC.fixed_rows("clean", plan)
    assert f["set"] == S.FIXED and [c["id"] for c in f["carriers"]] == ["made-up-cap-1", "made-up-cap-2"]
    assert f["carriers"][0]["path"] == "/made/up/1.wav" and f["carriers"][0]["start_s"] == 0.25
    with pytest.raises(SystemExit):
        BC.fixed_rows("crunch", plan)


def test_join_and_split_round_trip_with_the_stated_silence():
    np = pytest.importorskip("numpy")
    n = int(round((BC.LEAD_S + BC.SEC_S) * BC.SR))
    xs = [np.full(n, float(k + 1), np.float32) for k in range(4)]
    y, layout = BC.join(xs)
    gap = int(round(BC.JOIN_GAP_S * BC.SR))
    assert BC.JOIN_GAP_S == 1.0 and len(y) == 4 * n + 3 * gap
    assert layout == [(k * (n + gap), n) for k in range(4)]
    assert not y[n:n + gap].any()                                           # digital silence between carriers
    segs = BC.split(y, layout, trim=False)
    assert all(np.array_equal(s, x) for s, x in zip(segs, xs))
    trimmed = BC.split(y, layout)
    assert all(len(s) == int(BC.SEC_S * BC.SR) and (s == k + 1).all() for k, s in enumerate(trimmed))
    y1, l1 = BC.join(xs[:1])
    assert l1 == [(0, n)] and len(y1) == n


def test_pitch_estimator_reads_a_note_and_ignores_level():
    np = pytest.importorskip("numpy")
    t = np.arange(2 * BC.SR) / BC.SR
    for f in (110.0, 196.0, 440.0):
        x = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t) + 0.2 * np.sin(6 * np.pi * f * t)
        med, spread = BC.pitch_stats(x)
        assert abs(med - (69 + 12 * math.log2(f / 440))) < 0.15 and spread < 0.2
        assert BC.pitch_stats(0.01 * x) == pytest.approx((med, spread))
    assert all(math.isnan(v) for v in BC.pitch_stats(np.zeros(2 * BC.SR)))
    assert len(BC.pitch_track(np.zeros(100))) == 0


def test_descriptors_take_the_stored_onset_rate_when_given():
    np = pytest.importorskip("numpy")
    t = np.arange(2 * BC.SR) / BC.SR
    x = np.sin(2 * np.pi * 220.0 * t)
    d = BC.descriptors(x, onset=3.25)
    assert d["onset_rate"] == 3.25 and set(d) == set(S.CARRIER_DESCRIPTORS)
    assert BC.descriptors(x)["onset_rate"] >= 0.0


def _lab(unit, amp, settings=None, which=False):
    return (unit, amp), {"settings": settings or {"parameters/inputGain": "0"}, "which": which,
                         "output_key": f"{unit}|{amp}"}


LISTS = {"ladder-ear sitting 2": {"made-up-sit2-unit"}, "route-3 fresh draw": {"made-up/Fresh/01_DI.wav"},
         "V-real": {"Made-Up V-real Band"}, "reserve": {"made-up/Reserve/01_DI.wav"},
         "NS": {"bands": {"Made-Up NS Band"}, "sessions": {"made-up/NS_Session"}}}


def test_label_units_come_from_the_records_with_their_sealed_lists_and_scope():
    recs = [{"unit": "made-up-sit2-unit", "set": "bks", "cls": "clean", "cluster": "made-up/S/01_DI.wav",
             "prt": {"di": "made-up/S/01_DI.wav", "band": "Made-Up"}},
            {"unit": "made-up-sit2-unit", "set": "bks", "cls": "clean", "cluster": "made-up/S/01_DI.wav",
             "prt": {"di": "made-up/S/01_DI.wav", "band": "Made-Up"}},                     # a second amp: one unit
            {"unit": "made-up-goat-unit", "set": "goat", "cls": "crunch", "cluster": "made-up-goat/item_1",
             "prt": {"di": "made-up-goat/item_1", "band": "GOAT made-up player"}},
            {"unit": "made-up-fresh-unit", "set": "bks", "cls": "clean", "cluster": "made-up/Fresh/01_DI.wav",
             "prt": {"di": "made-up/Fresh/01_DI.wav", "band": "Made-Up"}},
            {"unit": "made-up-ns-unit", "set": "bks", "cls": "clean", "cluster": "made-up/NS_Session/02_DI.wav",
             "prt": {"di": "made-up/NS_Session/02_DI.wav", "band": "Other"}},
            {"unit": "made-up-dropped-unit", "set": "bks", "cls": "clean", "cluster": "made-up/D/01_DI.wav",
             "prt": {"di": "made-up/D/01_DI.wav", "band": "Made-Up"}}]
    units = BC.label_units(recs)
    assert sorted(units) == sorted({r["unit"] for r in recs})
    assert units["made-up-goat-unit"]["group"] == "GOAT made-up player"
    assert units["made-up-ns-unit"]["group"] == "made-up/NS_Session"
    BC.with_status(units, LISTS, ({"made-up-dropped-unit": "drop"}, set(), {}))
    assert units["made-up-sit2-unit"]["sealed"] == ["ladder-ear sitting 2"]
    assert units["made-up-fresh-unit"]["sealed"] == ["route-3 fresh draw"]
    assert units["made-up-ns-unit"]["sealed"] == ["NS"] and units["made-up-goat-unit"]["sealed"] == []
    assert units["made-up-dropped-unit"]["scope"] == "drop" and units["made-up-goat-unit"]["scope"] is None
    ps = BC.pool_sealed(LISTS, {"made-up/S/01_DI.wav"})
    assert ps["di"] == {"made-up/Fresh/01_DI.wav", "made-up/Reserve/01_DI.wav", "made-up/S/01_DI.wav"}
    assert ps["bands"] == {"Made-Up V-real Band", "Made-Up NS Band"} and ps["sessions"] == {"made-up/NS_Session"}
    assert ps["counts"]["sitting 2 DI files"] == 1


def test_band_label_rows_drop_unknown_classless_and_scope_dropped_units():
    lab = dict([_lab("made-up-u1", "pr12"), _lab("made-up-u2", "ac20", which=True), _lab("made-up-u3", "pr12"),
                _lab("made-up-u4", "pr12"), _lab("made-up-u5", "pr12")])
    info = {"made-up-u1": {"cls": "clean", "cluster": "made-up-di-1", "band": "Made-Up", "who": "Made-Up", "set": "goat"},
            "made-up-u2": {"cls": "crunch", "cluster": "made-up-di-2", "band": "Made-Up", "set": "cap1", "mild": False},
            "made-up-u3": {"cls": None, "cluster": "made-up-di-3"},
            "made-up-u4": {"cls": "clean", "cluster": "made-up-di-4", "scope": "drop"}}
    rows, left = BC.band_label_rows(lab, info)
    assert [(r["unit"], r["amp"], r["source"]) for r in rows] == [("made-up-u1", "pr12", "c2"),
                                                                    ("made-up-u2", "ac20", "c2r")]
    assert left == {BC.BAND_ROW_DROPS[0]: 1, BC.BAND_ROW_DROPS[1]: 1, BC.BAND_ROW_DROPS[2]: 1, BC.BAND_ROW_DROPS[3]: 0}
    assert rows[0]["cluster"] == "made-up-di-1" and rows[0]["key"] == "made-up-u1|pr12"


def test_silent_waves_and_drowning_leave_by_band_or_di_path_any_case():
    """The panel stores these titles in the DI file's path, not in its band field (the screen implementer's finding)."""
    for rec in ({"band": "Silent Waves"}, {"band": "drowning"},
                {"band": "Made-Up Duo", "cluster": "panel/made-up-duo/Drowning"},
                {"band": None, "unit": "panel/made-up-duo/silent_waves@5.0#amp_1"},
                {"band": "x", "di": "panel/Made-Up/SILENTWAVES/01_DI.wav"},
                {"band": "x", "path": "/made/up/panel/made-up-duo/Silent-Waves/gtr.wav"},
                {"band": "x", "di_file": "panel/made-up/drowning.wav"}):
        assert BC.names_out_band(rec), rec
    for rec in ({"band": "Made-Up Band", "cluster": "panel/made-up-duo/Floating", "unit": "panel/made-up/x@1.0"},
                {"band": "Silent Wavelets Made-Up"}, {}):
        assert not BC.names_out_band(rec), rec
    lab = dict([_lab("panel/made-up-duo/Drowning@5.0#amp_1", "pr12"), _lab("panel/made-up-duo/Other@5.0#amp_1", "pr12")])
    info = {u: {"cls": "clean", "cluster": u.split("@")[0], "band": "Made-Up Duo", "set": "panel"} for u, _ in lab}
    rows, left = BC.band_label_rows(lab, info)
    assert [r["unit"] for r in rows] == ["panel/made-up-duo/Other@5.0#amp_1"] and left[BC.BAND_ROW_DROPS[3]] == 1
    secs = [_sec(1, di="panel/made-up-duo/Drowning/01_DI.wav", band="Made-Up Duo"),
            _sec(2, di="panel/made-up-duo/Other/01_DI.wav", band="Made-Up Duo")]
    rows, counts = BC.pool_filter(secs, lambda s: True, [], [], {"di": set(), "bands": set(), "sessions": set()},
                                  class_tags=PER_CLASS)
    assert [r["di_file"] for r in rows] == ["panel/made-up-duo/Other/01_DI.wav"]
    assert counts[BC.POOL_FILTERS[10]] == 1


def _song(i, unit, di):
    return {"unit": f"made-up-song-unit-{i}", "cluster": f"made-up-song-di-{i}",
            "label": {"unit": unit, "amp": "ac20", "cluster": di}}


def test_band_leaks_find_every_kind_and_pass_the_exclusions_output():
    drawn = [_song(i, f"made-up-truth-unit-{i}", f"made-up-truth-di-{i}") for i in range(16)]
    screen = [_song(100, "made-up-screen-truth", "made-up-screen-truth-di")]

    def lb(unit, cluster, amp="ac20"):
        return {"unit": unit, "amp": amp, "cls": "clean", "cluster": cluster, "band": "Made-Up", "key": f"{unit}|{amp}"}

    labels = [lb("made-up-keep", "made-up-keep-di"), lb("made-up-truth-unit-2", "made-up-truth-di-2"),
              lb("made-up-o", "made-up-truth-di-4", "pr12"), lb("made-up-song-unit-9", "made-up-x"),
              lb("made-up-p", "made-up-song-di-11"), lb("made-up-q", "made-up-screen-truth-di")]
    assert BC.band_leaks(labels, drawn, screen) == sorted(x["key"] for x in labels[1:])
    kept, _ = S.label_exclusions(labels, drawn, (), screen)
    assert BC.band_leaks(kept, drawn, screen) == [] and [k["unit"] for k in kept] == ["made-up-keep"]


def test_band_specs_are_continuous_unique_and_hold_the_searched_knobs():
    for amp in B.AMPS:
        sp = BC.band_specs(amp)
        names = [f"{d['module']}/{d['key']}" for d in sp]
        assert len(names) == len(set(names)) and all(d["kind"] in ("cont", "log") for d in sp)
        assert "parameters/inputGain" in names and f"{amp}EQ/{amp}EQBand1" in names
        assert "parameters/gateThreshold" in names and "cabParameters/leftRoomMicLevel" in names
        assert not any(n.endswith("MicType") or n.endswith("Active") for n in names)


def test_band_cells_cover_every_class_and_amp():
    specs = {a: [{"module": "parameters", "key": "inputGain", "kind": "cont", "lo": -20.0, "hi": 12.0, "values": []}]
             for a in B.AMPS}
    kept = [{"cls": "clean", "amp": "pr12", "settings": {"parameters/inputGain": str(v)}} for v in range(-10, 10)]
    cells = BC.band_cells(kept, specs)
    assert set(cells) == {f"{c}|{a}" for c in B.CLASSES for a in B.AMPS}
    assert cells["clean|pr12"]["labels"] == 20 and cells["clean|pr12"]["rule"] == "p5-p95"
    assert cells["crunch|ac20"]["labels"] == 0 and cells["crunch|ac20"]["missing"] == ["parameters/inputGain"]
    assert BC.band_of_song({"cells": cells}, "clean", "pr12") is cells["clean|pr12"]


def test_cmd_band_writes_band_json_at_its_path(tmp_path, monkeypatch):
    """Regression (2026-12-01, found running the screen): cmd_band's out-band list shadowed band.json's path, so
    save_once got a list. Every input is made up and patched; band.json must be written once at band_path."""
    import argparse
    import json
    import sys
    import types

    lab = {("made-up/u1@1#x", "pr12"): {"select": 1, "settings": {}}}
    CELL = {"labels": 1, "rule": "range", "controls": {}, "missing": []}
    rows = [{"unit": "made-up/u1@1#x", "amp": "pr12", "cls": "clean", "cluster": "made-up/u1", "band": "Made-Up",
             "key": "made-up-key-1", "settings": {}}]
    monkeypatch.setattr(BC, "require_declared", lambda: {})
    monkeypatch.setattr(BC, "board_songs", lambda d=None: ([], None, "0" * 64))
    monkeypatch.setattr(BC, "screen_songs", lambda d=None: ([], "1" * 64))
    monkeypatch.setattr(BC, "c3r_units", lambda: ({"sha256": "2" * 64}, {}))
    monkeypatch.setattr(BC, "with_status", lambda u, lists, scope: u)
    monkeypatch.setattr(BC, "sealed_lists", lambda: {})
    monkeypatch.setattr(BC, "scope_verdicts", lambda: ({}, [], {}))
    monkeypatch.setattr(BC, "band_label_rows", lambda lab_, units: (rows, {}))
    monkeypatch.setattr(S, "label_exclusions", lambda r, drawn, sealed, screen: (r, {}))
    monkeypatch.setattr(BC, "band_leaks", lambda kept, drawn, screen: [])
    monkeypatch.setattr(BC, "band_specs", lambda amp: [])
    monkeypatch.setattr(BC, "band_cells", lambda kept, specs: {"clean|pr12": CELL})
    monkeypatch.setattr(BC, "band_path", lambda d=None: tmp_path / "band.json")
    monkeypatch.setitem(sys.modules, "learn.ladder_ear", types.SimpleNamespace(labels=lambda st: lab))
    import learn

    monkeypatch.setattr(learn, "ladder_ear", sys.modules["learn.ladder_ear"], raising=False)
    BC.cmd_band(argparse.Namespace(data_dir=str(tmp_path)))
    doc = json.loads((tmp_path / "band.json").read_text())
    assert doc["kept"] == 1 and doc["cells"] == {"clean|pr12": CELL}
    with pytest.raises(SystemExit):
        BC.cmd_band(argparse.Namespace(data_dir=str(tmp_path)))     # written once


def test_the_screens_draw_is_required_and_files_are_written_once(tmp_path):
    with pytest.raises(SystemExit, match="board_screen draw"):
        BC.screen_songs(tmp_path)
    p = tmp_path / "x" / "once.json"
    BC.save_once(p, {"a": 1})
    with pytest.raises(SystemExit, match="written once"):
        BC.save_once(p, {"a": 2})
