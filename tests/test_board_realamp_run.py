"""brda-1's C2 (`learn/board_realamp_run.py`, the rules in `learn/board_realamp.py`; ledger `phase_board_realamp_c2`):
the tiers, the fold, the lag, the backing's tracks, the Song (backing plus the placed amp track to 1e-6, replayed by the
unchanged `place_mix`), the card at the measured lag on a stub renderer, the rows by class with no hold, the move
tally, the crunch call, the manifest, the render path, and that no title or path leaves the data folder. Pure tests
run without numpy; the audio tests need numpy (behind importorskip). Names, bands and titles are plainly made up."""

import hashlib
import json

import pytest

from learn import board as B
from learn import board_realamp as RA
from learn import board_realamp_run as R

MADE_UP = {"Made Up Song", "Made Up Band", "madeupsessionfull", "made-up-part-1"}


def _cpart(i, **kw):
    p = {"id": f"made-up-part-{i}", "tier": "label", "set": 12, "band": "Made Up Band", "session": f"madeupsession{i}",
         "title": "Made Up Song", "source": "cambridge", "no_mix": False, "same_take": True, "cls": "clean",
         "sealed": [], "released": None, "band_out": False, "metal": False, "left_out": None, "report_only": False,
         "folds": [0, 1, 2, 3], "brd_model_take": False, "files_ok": True,
         "windows": {"di_active": 5, "silent": 3, "picked_s": 12.0}, "lag": {"judge_lag_samples": -30}}
    p.update(kw)
    return p


# --- pure -----------------------------------------------------------------------------------------------------------

def test_the_default_tiers_leave_sets_4_5_and_the_released_bands_to_their_flags():
    parts = [_cpart(0), _cpart(1, tier="held13", cls="crunch"), _cpart(2, tier="set45"),
             _cpart(3, tier="held13", released="released into training"),
             _cpart(4, session="madeupsession0"), _cpart(5, session="madeupsession0")]
    got, dropped = RA.select_parts(parts)
    assert [p["id"] for p in got] == ["made-up-part-0", "made-up-part-1", "made-up-part-4"]
    assert dropped == {"madeupsession0": ["made-up-part-5"]}                   # at most GROUP_MAX a session
    ids = {p["id"] for p in RA.select_parts(parts, ("label", "held13", "set45"), allow_released=True)[0]}
    assert {"made-up-part-2", "made-up-part-3"} <= ids
    with pytest.raises(SystemExit, match="tiers"):
        RA.select_parts(parts, ("set45",))
    with pytest.raises(SystemExit, match="tiers"):
        RA.select_parts(parts, ("label", "held13", "made-up"))


def test_the_fold_is_2_where_leak_free_else_the_songs_own_and_the_lag_is_the_judge_lag():
    assert RA.chosen_fold([0, 1, 2, 3]) == 2 and RA.chosen_fold([1]) == 1 and RA.chosen_fold([3]) == 3
    with pytest.raises(SystemExit):
        RA.chosen_fold([])
    assert RA.measured_lag({"judge_lag_samples": -66}) == -66
    assert RA.measured_lag({"lag_samples": 92}) == 40                         # 92 less the render latency, 52
    assert RA.measured_lag({"lag_samples": 23, "judge_lag_samples": -29}) == -29
    with pytest.raises(SystemExit, match="lag"):
        RA.measured_lag({})


def test_the_backing_keeps_the_other_guitars_and_no_vocal_track():
    files = {"di": "05_MadeUpGtr1DI.wav", "amps": ["03_MadeUpGtr1Mic.wav"],
             "vocals": ["09_LeadVox.wav"],
             "mix": ["01_Kick.wav", "02_Bass.wav", "03_MadeUpGtr1Mic.wav", "04_MadeUpGtr2Mic.wav", "09_LeadVox.wav",
                     "10_BackingVocal.wav"]}
    names, named = RA.backing_names(files)
    assert names == ["01_Kick.wav", "02_Bass.wav", "04_MadeUpGtr2Mic.wav"]   # the other guitar stays, as recorded
    assert named == ["10_BackingVocal.wav"]                                    # named as a voice: out, and counted
    assert not any(RA.is_vocal_name(n) for n in names)


def test_the_move_tally_counts_amendment_11s_moves():
    start = {"sw50rEQ/sw50rEQBand1": 0, "sw50rEQ/sw50rEQBand2": 12, "pr12EQ/pr12EQBand1": 0,
             "compressor/compressorActive": "false", "parameters/inputGain": -4.0}
    ans = {**start, "sw50rEQ/sw50rEQBand1": -12, "pr12EQ/pr12EQBand1": 12, "compressor/compressorActive": "true",
           "parameters/inputGain": -13.5}
    t = RA.move_tally(ans, start, "sw50r")
    assert t == {"eq_at_limit": 1, "compressor_on": True, "input_gain_move_db": -9.5, "input_8db": True, "any": True}
    assert RA.move_tally(start, start, "sw50r")["any"] is False               # a band left at the limit is no move
    assert RA.tally_rows({"a": t, "b": RA.move_tally(start, start, "sw50r")}) == {
        "songs": 2, "eq_at_limit": 1, "compressor_on": 1, "input_8db": 1, "any": 1}


def test_the_crunch_row_runs_only_when_brdp_1_calls_it():
    k = B.READ_KEY_PREFIX + B.READ_SPLIT + "_outcome"
    assert RA.crunch_called({})[0] is False
    assert RA.crunch_called({k: {"code": "BRDP-above"}})[0] is True
    assert RA.crunch_called({k: {"code": "BRDP-unknown", "rows": {"share": 0.61}}})[0] is True
    assert RA.crunch_called({k: {"code": "BRDP-unknown", "rows": {"share": 0.5}}})[0] is False
    assert RA.crunch_called({k: {"code": "BRDP-below"}})[0] is False
    assert R.split_search_wired() is False                                     # B1's search is not wired yet
    with pytest.raises(SystemExit, match="B1"):
        R.split_search_song(None, "abc", {}, None)


def test_the_manifest_verifies_every_file():
    one = {"downloaded": "2026-12-05, through the user's browser (user-approved)",
           "archive": {"name": "MadeUp_Song_Full.zip", "sha256": "a" * 64, "bytes": 1},
           "files": {"x.wav": {"sha256": "b" * 64, "sr": 44100}}}
    assert RA.manifest_problems(None, None) == [] and RA.manifest_entries(one) == [one]
    assert RA.archive_folder(one) == "MadeUp_Song_Full"
    assert RA.manifest_problems(one, lambda e, f: "b" * 64) == []
    assert RA.manifest_problems({"archives": [one, one]}, lambda e, f: "b" * 64) == []
    assert "missing" in RA.manifest_problems(one, lambda e, f: None)[0]
    bad = {"archive": {"name": "MadeUp_Song_Full.zip"}, "files": {"x.wav": {"sha256": "b" * 64}}}
    got = RA.manifest_problems(bad, lambda e, f: "c" * 64)
    assert any("approval" in w for w in got) and any("archive sha256" in w for w in got)
    assert any("not its recorded" in w for w in got)


def test_intake_refuses_a_part_whose_files_moved():
    p = _cpart(1, file_sha256={"di": "a" * 64, "03_MadeUpGtr1Mic.wav": "b" * 64}, part="MadeUpGtr1", seen_by={},
               record_sha256="c" * 64, bleed_db=-50.0)
    live = {"files_ok": True, "file_sha256": dict(p["file_sha256"]), "session_dir": "/made/up",
            "files": {"di": "05_MadeUpGtr1DI.wav", "amps": ["03_MadeUpGtr1Mic.wav"], "vocals": [], "mix": [
                "01_Kick.wav", "03_MadeUpGtr1Mic.wav"]}}
    row = R.intake_song(p, live)
    assert row["tag"] == RA.song_tag("made-up-part-1") and row["fold"] == 2 and row["lag"] == -30
    assert row["entry"] == B.REBUILD and row["backing_tracks"] == ["01_Kick.wav"] and row["start_s"] == 12.0
    with pytest.raises(SystemExit, match="census"):
        R.intake_song(p, {**live, "file_sha256": {"di": "f" * 64}})


def test_a_fallback_or_identical_clips_play_on_one_letter():
    plan = {"order": ["a", "b", "c"], "songs": {"a": {"entry": B.REBUILD}, "b": {"entry": B.REBUILD},
                                               "c": {"entry": B.SPLIT}}}
    g = R.page_groups(plan, {"a"}, {"c": True})
    assert g == {"a": [(B.REBUILD, B.MODEL)], "b": [(B.REBUILD,), (B.MODEL,)], "c": [(B.SPLIT, B.MODEL)]}


def test_brda1_has_no_hold():
    import inspect

    assert all("held" not in c["match"] for c in B.BRDA_TABLE)
    for fn in (R.do_page, R.do_read, RA.brda1_outcome):
        src = inspect.getsource(fn)
        assert not any(w in src for w in ("hold_path", "hold.json", "held_state", "hold_rule", "held=")), fn


def test_the_score_refuses_a_second_render_path():
    e = {"name": B.REBUILD, "presets": {"a": "f" * 64}, "presets_sha256": "e" * 64}
    rec = {"j0": {"A": 0.5, "B": 0.6}, "preset_sha256": "f" * 64}
    assert R.score_body(e, {"a": rec})["songs"]["a"]["j0"] == 0.6
    with pytest.raises(SystemExit, match="render path"):
        R.score_body(e, {"a": {**rec, "render_path": "x"}})
    with pytest.raises(SystemExit, match="not rendered"):
        R.score_body(e, {})
    for bad in (float("inf"), float("nan"), None):                              # the flow audit's J-4
        for half in ("A", "B"):
            with pytest.raises(SystemExit, match=f"a half {half}"):
                R.score_body(e, {"a": {**rec, "j0": {**rec["j0"], half: bad}}})
    assert R.render_path_now() == B.render_path_id(B.RENDER_PATH) or R.render_path_now() in ("x", "original")

    class X:
        render_path = "x"
    assert R.render_path_now(X()) == "x"


def test_the_c2_declaration_is_public_safe_and_in_the_ledger():
    from tests.test_board_rebuild2 import _private_words

    d = RA.c2_declaration()
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(d, ensure_ascii=False), _private_words() | MADE_UP, patterns=hexless) == []
    assert set(d["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    assert d["tiers"]["default"] == ["label", "held13"] and "--tier set45" in d["tiers"]["flags"]
    doc = json.loads((B.REPO / B.LEDGER_PATH).read_text())
    e = next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)
    assert e[RA.KEY_C2] == d
    ks = list(e)
    assert ks.index(RA.KEY_C2) > ks.index(B.KEY_REALAMP_CENSUS)
    amend = RA.c2_amend_declaration()
    assert e[RA.KEY_C2_AMEND] == amend and ks.index(RA.KEY_C2_AMEND) > ks.index(RA.KEY_C2)
    assert B.leaks(json.dumps(amend, ensure_ascii=False), _private_words() | MADE_UP, patterns=hexless) == []
    assert RA.KEY_RENDER_PATH in json.dumps(amend) and "band" in amend["band_report"]
    assert R.declaration_refusal(e) is None and "no " in R.declaration_refusal({})
    assert RA.KEY_C2_AMEND in R.declaration_refusal({RA.KEY_C2: d})
    assert "not the code's" in R.declaration_refusal({RA.KEY_C2: {**d, "seed": 1}})


def test_no_title_or_path_leaves_the_data_folder():
    """The seal rows the ledger gets (intake, build, scope, the outcome) carry hashes and counts only."""
    song = {"tag": "0123456789ab", "id": "made-up-part-1", "title": "Made Up Song", "band": "Made Up Band",
            "session": "madeupsessionfull", "session_dir": "/Users/made/up/Made_Up_Full", "cls": "clean", "fold": 2,
            "files": {"di": "05_MadeUpGtr1DI.wav"}}
    intake = {"census_sha256": "a" * 64, "commit": "c" * 40, "tiers": ["label", "held13"], "allow_released": False,
              "counts": {"clean": 1, "crunch": 0}, "by_fold": {"clean": {"2": 1}}, "songs": {song["tag"]: song},
              "power": {"clean": {"power": {"0.75": 0.0}, "note": "underpowered at 1"}},
              "dropped_by_session_cap": {"madeupsessionfull": ["made-up-part-9"]}, "downloads": {"downloads": 0}}
    build = {"intake_sha256": "a" * 64, "commit": "c" * 40, "songs": {song["tag"]: {
        "sum_max_abs": 1e-9, "mastered": True, "files": {"songs/song": "b" * 64}}}}
    scope = {"build": "abcdef012345", "verdicts": {song["tag"]: "keep"}, "keep": [song["tag"]]}
    read = {"codes": {"clean": "BRDA-unknown", "crunch": "BRDA-none"}, "bests": {"clean": B.MODEL},
            "rows": {"clean": {"cards": 1, "share": 1.0}, "crunch": None}, "power": {"clean": None, "crunch": None},
            "notes": {}, "deciding_songs": {"clean": 1}, "render_path": "original"}
    rows = [R.intake_seal(intake, "d" * 64), R.build_seal(build, "d" * 64), R.outcome_seal(read, "d" * 64)]
    pytest.importorskip("numpy")                                               # census_power in the scope row
    rows.append(R.scope_seal(scope, "d" * 64, intake))
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    for row in rows:
        assert B.leaks(json.dumps(row), MADE_UP, patterns=hexless) == [], row


def test_the_module_imports_no_numpy_at_import():
    import pathlib
    import subprocess
    import sys

    code = "import sys; import learn.board_realamp, learn.board_realamp_run; print('numpy' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         cwd=pathlib.Path(__file__).resolve().parents[1])
    assert out.stdout.strip() == "False", out.stderr


def test_net_checked_pinned_takes_folds_1_and_3_by_their_pins(tmp_path, monkeypatch):
    from learn import board_rebuild as RB
    from learn import board_rebuild_run as RR

    for f in (1, 3):
        p = RR.net_path(f, tmp_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(f"made-up net {f}".encode())
    monkeypatch.setattr(RB, "NETS_REAL", {1: B.file_sha(RR.net_path(1, tmp_path)), 3: "f" * 64})
    assert RR.net_checked_pinned(1, tmp_path) == RR.net_path(1, tmp_path)
    with pytest.raises(SystemExit, match="not the pinned one"):
        RR.net_checked_pinned(3, tmp_path)
    with pytest.raises(SystemExit, match="no pinned net"):
        RR.net_checked_pinned(5, tmp_path)
    with pytest.raises(SystemExit, match="fold 1 has no pinned net"):
        RR.net_checked(1, tmp_path)                                            # the built pages' check is unchanged


# --- the rows by class (numpy: the power simulation) ---------------------------------------------------------------

def _card(t, cls, first, a_rank, b_rank, repeat=False):
    letters = {"A": (first,), "B": (B.MODEL,)}
    return {"tag": t, "kind": "real", "cls": cls, "repeat": repeat, "item": {"letters": letters},
            "heard": {first: {"rank": a_rank, "close": None}, B.MODEL: {"rank": b_rank, "close": None}},
            "cant_judge": False}


def test_the_rows_are_by_class_with_each_rows_own_pair():
    pytest.importorskip("numpy")
    clean = [_card(f"c{i:02d}", "clean", B.REBUILD, 1, 2) for i in range(10)]
    crunch = [_card(f"k{i}", "crunch", B.SPLIT, 2, 1) for i in range(4)]
    cards = clean + crunch
    out = RA.brda1_outcome(cards, len(cards), {"clean": True, "crunch": False}, sim_draws=2000)
    assert out["codes"] == {"clean": "BRDA-above", "crunch": "BRDA-none"}
    assert out["rows"]["clean"]["pair"] == f"{B.REBUILD} over {B.MODEL}" and out["rows"]["crunch"] is None
    assert out["power"]["clean"]["n"] == 10 and out["power"]["crunch"] is None
    both = RA.brda1_outcome(cards, len(cards), {"clean": True, "crunch": True},
                            groups={"fold 2": ["c00", "c01", "c02", "k0"]},
                            clusters={"band": {c["tag"]: c["tag"][:2] for c in cards}}, sim_draws=2000)
    assert both["codes"] == {"clean": "BRDA-above", "crunch": "BRDA-below"}
    assert both["rows"]["crunch"]["pair"] == f"{B.SPLIT} over {B.MODEL}"
    assert both["notes"]["crunch"] == "underpowered at 4"
    assert both["beside"]["clean"]["fold 2"]["cards"] == 3 and both["beside"]["crunch"]["fold 2"]["cards"] == 1
    assert "clustered by band" in both["beside"]["clean"]
    void = RA.brda1_outcome(clean[:2], len(cards), {"clean": True, "crunch": True}, sim_draws=2000)
    assert void["codes"] == {"clean": "BRDA-void", "crunch": "BRDA-none"}
    for cls, code in both["codes"].items():
        assert B.brda_row_best(cls, code) in B.REALAMP_ROWS[cls]


# --- the Song and the card (numpy) -----------------------------------------------------------------------------------

def _tracks(np, n, rng, other_guitar):
    return [("01_MadeUpDrums.wav", rng.standard_normal((n, 2)) * 0.05, 2),
            ("02_MadeUpBass.wav", rng.standard_normal((n, 1)) * 0.05, 1),
            ("04_MadeUpGtr2Mic.wav", other_guitar[:, None], 1)]


def test_the_song_is_backing_plus_the_placed_amp_track_and_place_mix_replays_it():
    np = pytest.importorskip("numpy")
    from learn import board_build as BB
    from learn import direct_stems as DS
    from learn import preset_ladder as L

    rng = np.random.default_rng(5)
    n = 48000
    amp = (rng.standard_normal(n) * 0.1).astype(np.float32)
    other = rng.standard_normal(n) * 0.08
    for tag in ("0123456789ab", "ba9876543210"):                    # one draw mastered, the other not (p 0.5)
        got = R.realamp_song(amp, _tracks(np, n, rng, other), tag)
        assert got["sum_err"] <= 1e-6
        place, backing = got["place"], got["backing"]
        rm, gtr = BB.place_mix(amp, place, backing)                 # place_mix, unchanged, replays the Song
        assert BB.mid_sha(rm) == BB.mid_sha(got["song"])
        np.testing.assert_allclose(gtr, got["gtr"])
        bm = backing.mean(axis=1)                                   # the other guitar sits in the backing
        assert abs(np.corrcoef(bm, other)[0, 1]) > 0.3
        card = rng.standard_normal(n) * 0.1                         # a card passes the same gains and master
        cm, cg = BB.place_mix(card, place, backing)
        tl, tr = L.place(cg, 0.0)
        z = (np.zeros(n), np.zeros(n))
        pre = L.mixdown({"t": (tl, tr), "o": z, "a": z, "s": (backing[:, 0], backing[:, 1])},
                        place["gains_db"]["gb"], place["gains_db"]["ga"], with_others=False)
        want = L.master(pre, place["mastered"], DS.master_draw(place["master_example"])[1], place["sr"])
        assert BB.mid_sha(cm) == BB.mid_sha(want)
    assert RA.master_example("0123456789ab") == int("0123456789ab", 16)


def test_shift_moves_a_render_by_the_measured_lag():
    np = pytest.importorskip("numpy")
    y = np.arange(1.0, 11.0)
    np.testing.assert_array_equal(R.shift(y, 3), [0, 0, 0, 1, 2, 3, 4, 5, 6, 7])
    np.testing.assert_array_equal(R.shift(y, -2), [3, 4, 5, 6, 7, 8, 9, 10, 0, 0])
    np.testing.assert_array_equal(R.shift(y, 0), y)


def _session(np, sf, d, rng, lag):
    """A made-up session at 48 kHz: a DI, its amp track (the DI delayed by the measured lag plus the render latency),
    another guitar, drums, a vocal."""
    sr, secs = 48000, 14
    di = np.zeros(sr * secs)
    for k in range(0, len(di) - 4000, 6000):                       # plucked notes, so the lag is unambiguous
        di[k:k + 4000] += np.sin(2 * np.pi * (110 + k % 7 * 30) * np.arange(4000) / sr) * np.exp(
            -np.arange(4000) / 1200)
    di += rng.standard_normal(len(di)) * 1e-3
    d.mkdir(parents=True)
    amp = np.zeros_like(di)
    amp[lag + 52:] = 0.5 * di[:len(di) - lag - 52]
    files = {"05_MadeUpGtr1DI.wav": di * 0.3, "03_MadeUpGtr1Mic.wav": amp, "04_MadeUpGtr2Mic.wav":
             rng.standard_normal(len(di)) * 0.05, "01_MadeUpDrums.wav": rng.standard_normal(len(di)) * 0.1,
             "09_LeadVox.wav": rng.standard_normal(len(di)) * 0.1}
    for name, x in files.items():
        sf.write(str(d / name), x.astype(np.float32), sr, subtype="FLOAT")
    return {name: B.file_sha(d / name) for name in files}


def test_the_card_sits_at_the_measured_lag_on_a_stub_renderer(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    sf = pytest.importorskip("soundfile")
    from learn import pretrain_set as PS
    from learn import song_bank as SB

    monkeypatch.setattr(SB, "measure", lambda x: x)               # the average-guitar balance is not under test here
    rng = np.random.default_rng(11)
    lag = 37
    sess = tmp_path / "session" / "Made_Up_Full"
    shas = _session(np, sf, sess, rng, lag)
    files = {"di": "05_MadeUpGtr1DI.wav", "amps": ["03_MadeUpGtr1Mic.wav"], "vocals": ["09_LeadVox.wav"],
             "mix": ["01_MadeUpDrums.wav", "03_MadeUpGtr1Mic.wav", "04_MadeUpGtr2Mic.wav", "09_LeadVox.wav"]}
    names, _ = RA.backing_names(files)
    t = RA.song_tag("made-up-part-1")
    s = {"tag": t, "cls": "clean", "fold": 2, "lag": lag, "start_s": 2.0, "session_dir": str(sess), "files": files,
         "file_sha256": {"di": shas["05_MadeUpGtr1DI.wav"], "03_MadeUpGtr1Mic.wav": shas["03_MadeUpGtr1Mic.wav"]},
         "backing_tracks": names, "vocal_named_dropped": [], "census_bleed_db": None}
    rroot = tmp_path / "board-realamp"
    place = R.build_song(s, rroot)
    assert place["checks"]["sum_max_abs"] <= 1e-6 and place["checks"]["replay_equal"]
    assert abs(place["target_to_rest_db"] - RA.EXPOSURE_DB) < 0.05      # the board's exposure, on the mid
    assert R.song_files_refusal(t, rroot) is None
    with pytest.raises(SystemExit, match="not the intake's file"):
        R.build_song({**s, "file_sha256": {**s["file_sha256"], "di": "0" * 64}}, tmp_path / "other")

    doc = B.preset_doc(2, {"parameters/inputGain": 0})
    judge = lambda *a: {"A": 0.1, "B": 0.2}                        # noqa: E731
    with pytest.raises(SystemExit, match="gate"):
        R.card_song(B.REBUILD, t, doc, rroot, lambda: _Plug(np), judge=judge)
    with pytest.raises(SystemExit, match="renders on 'x'"):           # a renderer on another path than the decision
        R.card_song(B.REBUILD, t, doc, rroot, R.PathGate(lambda: _Plug(np, "x"), "original"), judge=judge)
    assert not B.clip_paths(B.REBUILD, t, rroot)[2].exists()
    rec = R.card_song(B.REBUILD, t, doc, rroot, R.PathGate(lambda: _Plug(np, "x"), "x"), judge=judge)
    assert rec["lag"] == lag and rec["render_path"] == "x" and rec["renders"] == 2   # the renderer's path
    assert rec["lag_estimate"] == lag and rec["lag_flagged"] is False
    cp, ap, rp = B.clip_paths(B.REBUILD, t, rroot)
    gtr, amp = np.load(ap).astype(np.float64), np.load(B.truth_dir(t, rroot) / B.TRUTH_FILES["guitar"])
    inner = slice(2000, len(amp) - 2000)
    np.testing.assert_allclose(gtr[inner], amp[inner], rtol=0, atol=1e-4 * np.max(np.abs(amp)))
    ref = np.load(B.song_dir(t, rroot) / B.SONG_FILES["ref"])
    np.testing.assert_allclose(np.load(cp)[inner], ref[inner], rtol=0, atol=1e-3 * np.max(np.abs(ref)))
    assert json.loads(rp.read_text())["j0"] == {"A": 0.1, "B": 0.2}

    # the flow audit's J-5: an entry that names the rule "again" measures a nearly silent card a second time
    from learn import song_aug as SA

    n = len(amp)
    quiet = rng.standard_normal(n + 12000) * 0.1
    quiet[12000 + n // 2:] *= 10 ** (-8 / 20)
    quiet *= 10 ** ((-67.0 - SA.lufs(quiet[12000:])) / 20)

    class Quiet(_Plug):
        def render(self, di, sel, x):
            return quiet
    want = SA.lufs(amp.astype(np.float64))
    off = {}
    for name, field in (("brd-made-up-sealed", {}), ("brd-made-up-new", {"card_level": B.CARD_AGAIN})):
        p = B.entry_json(name, rroot)
        p.parent.mkdir(parents=True)
        p.write_text(json.dumps({"name": name, **field}))
        rec = R.card_song(name, t, doc, rroot, R.PathGate(lambda: Quiet(np, "x"), "x"), judge=judge)
        assert rec["card_level"] == field.get("card_level", B.CARD_ONCE)
        off[name] = SA.lufs(np.load(B.clip_paths(name, t, rroot)[1]).astype(np.float64)) - want
    assert off["brd-made-up-sealed"] < -1.0 and abs(off["brd-made-up-new"]) < 0.01


class _Plug:
    """A stub plugin renderer: the DI 52 samples late, scaled; a preset's own small comb (by its edits); `render_path`
    only when given (a renderer with none is the original plugin's)."""

    def __init__(self, np, path=None, comb=False):
        self.np, self.comb = np, comb
        if path:
            self.render_path = path

    def render(self, di, sel, x):
        np = self.np
        d = np.asarray(di, np.float64)
        y = np.concatenate([np.zeros(52), d])[:len(d)] * 1.7
        if self.comb:
            k = 1 + int(hashlib.sha256(json.dumps(sorted(map(str, x.items()))).encode()).hexdigest()[:2], 16) % 7
            y = y + 0.3 * np.concatenate([np.zeros(k), y[:-k]])
        return y

    def close(self):
        pass


def test_the_render_path_decision_and_the_gate():
    assert RA.decided_path({})[0] is None and "no render step" in RA.decided_path({})[1]
    assert RA.decided_path({RA.KEY_RENDER_PATH: {"path": "x"}})[0] is None          # no source named
    assert RA.decided_path({RA.KEY_RENDER_PATH: {"path": "x", "from": "phase_board_x_parity"}}) == ("x", None)
    assert RA.renderer_path(object()) == "original" and RA.renderer_path(_Plug(None, "x")) == "x"
    closed = []

    class Other(_Plug):
        def close(self):
            closed.append(1)
    g = R.PathGate(lambda: Other(None, "x"), "original")
    with pytest.raises(SystemExit, match="renders on 'x'"):
        g()
    assert closed == [1] and g.opened == 0
    g = R.PathGate(lambda: _Plug(None), "original")
    g()
    assert g.path() == "original" and g.opened == 1

    class Ctx:
        def ledger(self):
            return {}
    with pytest.raises(SystemExit, match="no render step"):
        R.require_path(Ctx())


def test_the_band_report_qualifies_a_win_one_band_carries():
    pytest.importorskip("numpy")
    a = [_card(f"a{i}", "clean", B.REBUILD, 1, 2) for i in range(6)]                 # one band: 6 songs, all above
    o = [_card("b0", "clean", B.REBUILD, 1, 2), _card("c0", "clean", B.REBUILD, 1, 2),
         _card("d0", "clean", B.REBUILD, 2, 1), _card("e0", "clean", B.REBUILD, 2, 1)]
    cards = a + o
    bands = {c["tag"]: ("Made Up Band" if c["tag"][0] == "a" else f"Band {c['tag'][0]}") for c in cards}
    out = RA.brda1_outcome(cards, len(cards), {"clean": True}, sim_draws=2000, bands=bands)
    assert out["codes"]["clean"] == "BRDA-above"                               # decided by song, as before
    bd = out["bands"]["clean"]
    assert bd["largest"] == "Made Up Band" and bd["largest_songs"] == 6 and bd["bands"] == 5
    assert bd["note"] == "heard above by song; by band not known (Made Up Band 6 of 10)"
    assert bd["note_public"] == "heard above by song; by band not known (the largest band 6 of 10)"
    assert bd["agrees"] is False and bd["without_largest"]["cards"] == 4
    assert bd["by_band"]["Made Up Band"] == {"songs": 6, "share": 1.0}
    assert bd["power_at_band_count"]["n"] == 5
    assert R.board_line(out, "clean") == "BRDA-above; heard above by song; by band not known (the largest band 6 of 10)"
    lines = "\n".join(R.outcome_lines({**out, "cells": {}, "tally": {}}))
    assert "band agreement (amendment 2)" in lines and "without the largest band (Made Up Band, 6 of 10)" in lines
    assert "power at the band count" in lines
    seal = R.outcome_seal(out, "d" * 64)
    assert "Made Up Band" not in json.dumps(seal) and seal["bands"]["clean"]["agrees"] is False


def test_a_double_take_in_the_backing_is_found_both_ways():
    names = ["01_Kick.wav", "14_ElecGtr3.wav", "16_ElecGtr3DT.wav", "18_ElecGtr31.wav"]
    assert RA.double_takes("ElecGtr3", names) == ["16_ElecGtr3DT.wav"]
    assert RA.double_takes("ElecGtr3DT", names) == ["14_ElecGtr3.wav"]
    assert RA.double_takes("ElecGtr1", names) == [] and RA.double_takes("GTR", ["GTR M80.wav"]) == []


# --- the whole path on a made-up data root (numpy; the plugin, the separator and the nets stubbed) --------------------

def _seal(led, key, path, field="sha256"):
    led[key] = {field: B.file_sha(path)}


def test_intake_to_the_read_on_a_made_up_root(tmp_path, monkeypatch):
    """intake, build, scope, models, rebuild-di, carriers, plan, search, answers, render, score, page and read: the
    clean row only (brdp-1 has no outcome: crunch is BRDA-none), one carrier failing (a fallback on one letter), one song
    on fold 1 (its pinned net), the read coded per class row with no hold."""
    np = pytest.importorskip("numpy")
    sf = pytest.importorskip("soundfile")
    import analysis.aligned as AL

    from learn import board_page as P
    from learn import board_rebuild as RB
    from learn import board_rebuild_run as RR
    from learn import full_controls_c1b as C
    from learn import note_replay as NR
    from learn import pretrain_set as PS
    from learn import scratch_search as SS
    from learn import song_bank as SB
    from tests.test_board_rebuild2_run import LISTS, _Scaled, _stub_cen

    monkeypatch.setattr(SB, "measure", lambda x: x)
    monkeypatch.setattr(NR, "half_distance", lambda ref, y, di, lag, half: 1.0 + float(np.mean(np.abs(y))))
    monkeypatch.setattr(AL, "estimate_lag", lambda rec, renders, **k: 3)
    monkeypatch.setattr(SS, "BUDGET", 12)
    monkeypatch.setattr(C, "BUDGET_ROOMS", 4)
    monkeypatch.setattr(C, "BUDGET_MICS_EQ", 6)
    rng = np.random.default_rng(23)
    data = tmp_path
    rroot = R.root(data)
    rroot.mkdir(parents=True)
    led = {RA.KEY_C2: RA.c2_declaration(), RA.KEY_C2_AMEND: RA.c2_amend_declaration(),
           RA.KEY_RENDER_PATH: {"path": "original", "from": "made-up: the stub renderers report no path"}}
    parts, lives = [], []
    files = {"di": "05_MadeUpGtr1DI.wav", "amps": ["03_MadeUpGtr1Mic.wav"], "vocals": ["09_LeadVox.wav"],
             "mix": ["01_MadeUpDrums.wav", "03_MadeUpGtr1Mic.wav", "04_MadeUpGtr2Mic.wav", "09_LeadVox.wav"]}
    for i in range(7):
        sess = data / "made-up-sessions" / f"Made_Up_{i}_Full"
        shas = _session(np, sf, sess, rng, 20 + 3 * i)
        fsha = {"di": shas[files["di"]], files["amps"][0]: shas[files["amps"][0]]}
        parts.append(_cpart(i, session=f"madeupsession{i}", band=f"Made Up Band {i}", part="MadeUpGtr1",
                            cls="crunch" if i == 6 else "clean", folds=[1] if i == 1 else [0, 1, 2, 3],
                            lag={"judge_lag_samples": 20 + 3 * i}, file_sha256=fsha, record_sha256="c" * 64,
                            seen_by={"brd_model": None}, bleed_db=-55.0,
                            windows={"di_active": 9, "silent": 4, "picked_s": 2.0}))
        lives.append({"tier": "label", "id": f"made-up-part-{i}", "files": dict(files), "dir": str(sess), "shas": fsha})
    (rroot / R.CENSUS).write_text(json.dumps({"parts": parts}))
    _seal(led, B.KEY_REALAMP_CENSUS, rroot / R.CENSUS)
    monkeypatch.setattr(R, "gather", lambda d: [dict(x) for x in lives])
    monkeypatch.setattr(R, "wav_index", lambda d: {})

    def resolve(p, idx, hashes):
        p.update({"session_dir": p["dir"], "files_ok": True, "file_sha256": dict(p["shas"])})
    monkeypatch.setattr(R, "resolve", resolve)

    def recipe(fold, stem):
        return 0.5 * np.asarray(stem, np.float64) + 1e-3 * fold

    tags = sorted(RA.song_tag(p["id"]) for p in parts)
    fail = RA.song_tag("made-up-part-4")

    checked = []

    def carrier_checks(x, gin):                            # the carriers are checked in tag order: one fails
        t = sorted(t for t in tags if t not in checked and t in clean)[0]
        checked.append(t)
        x = np.asarray(x, np.float64)
        bad = t == fail
        rec = {"why": "half A under 0.8 active" if bad else None, "finite": True, "samples": len(x),
               "activity": {"A": 0.5 if bad else 1.0, "B": 1.0}, "placement_ms": -1.0}
        return (None if bad else x.astype(np.float32)), rec
    clean = []
    ctx = R.make_ctx(data, ledger=led, new_renderer=_Scaled, lists=LISTS, commit="a" * 40, log=lambda m: None,
                     guard=False, recipe=recipe, carrier_checks=carrier_checks)

    doc, sha = R.do_intake(ctx)
    assert doc["counts"] == {"clean": 6, "crunch": 1} and doc["tiers"] == ["label", "held13"]
    assert doc["songs"][RA.song_tag("made-up-part-1")]["fold"] == 1
    led[RA.KEY_INTAKE] = {"sha256": sha}
    bdoc, bsha = R.do_build(ctx)
    assert all(s["sum_max_abs"] <= 1e-6 for s in bdoc["songs"].values())
    led[RA.KEY_BUILD] = {"sha256": bsha}

    def fake_mp4(y, out, cache):
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"made-up-clip")
        return B.file_sha(out)
    monkeypatch.setattr(P, "write_mp4", fake_mp4)
    skey = R.do_scope(ctx)
    assert len(skey["items"]) == 7 and skey["answers"] == ["keep", "singing", "buried", "processed"]
    page = (R.scope_root(data) / "page" / "index.html").read_text()
    assert "Drop: singing" in page and "Drop: processed or broken" in page
    af = data / "scope-answers.json"
    drop = RA.song_tag("made-up-part-5")
    af.write_text(json.dumps({"build": skey["build"], "answers": {
        it["id"]: {"conf": "buried" if it["tag"] == drop else "keep"} for it in skey["items"]}}))
    vdoc, vsha = R.do_scope_answers(ctx, af)
    assert drop in vdoc["drop"] and len(vdoc["keep"]) == 6
    led[RA.KEY_SCOPE] = {"sha256": vsha}
    clean += sorted(t for t in vdoc["keep"] if doc["songs"][t]["cls"] == "clean")
    assert len(clean) == 5

    for t in clean:                                        # separate and model, stubbed: the stem and brd-model's preset
        md = R.model_dir(t, data)
        md.mkdir(parents=True)
        stem = np.load(B.song_dir(t, rroot) / "ref.npy").astype(np.float32)
        np.savez(md / "window.npz", mix=stem, stem=stem, sep_mix=stem)
        (md / "window.json").write_text("{}")
        (md / "answers.json").write_text("{}")
        (md / "renders.json").write_text("{}")
        (md / "render_path.json").write_text(json.dumps({"render_path": "original", "renders_json_sha256":
                                                         B.file_sha(md / "renders.json")}))
        (md / "preset.json").write_text(json.dumps({"amp": "ac20", "cls": "clean", "select": 2, "settings": {
            **_stub_cen(), "parameters/outputGain": "0.0"}}))
    mdoc, msha = R.do_models(ctx)
    assert sorted(mdoc["songs"]) == clean and mdoc["rows"]["crunch"]["runs"] is False
    led[RA.KEY_MODELS] = {"sha256": msha}
    nets = {}
    for f in (1, 2):
        p = RR.net_path(f, data)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(f"made-up net {f}".encode())
        nets[f] = B.file_sha(p)
    monkeypatch.setattr(RB, "NETS", {2: nets[2]})
    monkeypatch.setattr(RB, "NETS_REAL", {1: nets[1]})
    RR.average_path(data).parent.mkdir(parents=True)
    np.save(RR.average_path(data), np.zeros(2049))
    monkeypatch.setattr(RB, "AVERAGE_SHA", B.file_sha(RR.average_path(data)))
    rb, _ = R.do_rebuild_di(ctx)
    assert rb["songs"][RA.song_tag("made-up-part-1")]["fold"] == 1

    cj, _ = R.do_carriers(ctx)
    assert cj["fallbacks"] == [fail]
    plan, psha = R.do_plan(ctx)
    led[RA.KEY_PLAN] = {"sha256": psha}
    assert plan["rows"]["crunch"]["runs"] is False and plan["songs"][fail]["fallback"] == RB.FALLBACK_REASONS[0]
    R.do_search(ctx, first=2)
    R.do_search(ctx)
    assert not R._p2().search_path(fail, data, R.PAGE).exists()
    rep = R.do_answers(ctx)
    assert rep["fallbacks"] == [fail] and set(rep["entries"]) == {B.MODEL, B.REBUILD}
    assert set(rep["tally"]) == {"clean", "crunch"} and rep["tally"]["clean"]["songs"] == 4
    led[RA.KEY_ENTRY] = {"entries": rep["entries"]}
    er = json.loads(B.entry_json(B.REBUILD, rroot).read_text())
    assert er["render_path"] == "original" and er["folds"][RA.song_tag("made-up-part-1")] == 1

    monkeypatch.setattr(R, "judge_amp", lambda amp, y, di, lag: {"A": 1.0, "B": 1.0 + float(np.mean(np.abs(y)))})
    with pytest.raises(SystemExit, match="renders on 'x'"):       # the decision is "original": an X renderer refuses
        R.do_render(ctx, make=lambda: _Plug(np, "x", comb=True))
    assert R.do_render(ctx, make=lambda: _Plug(np, comb=True)) == 2 * 2 * len(clean)
    recs = [json.loads(B.clip_paths(n, t, rroot)[2].read_text()) for t in clean for n in (B.MODEL, B.REBUILD)]
    assert {r["render_path"] for r in recs} == {"original"}
    scores = R.do_score(ctx)
    assert set(scores) == {B.MODEL, B.REBUILD}
    key = R.do_page(ctx)
    assert key["read"] == B.READ_REALAMP and key["names"] == [B.MODEL, B.REBUILD] and key["fallbacks"] == [fail]
    assert P.first_hearings(key["items"]) == len(clean) and len(key["items"]) == len(clean) + 2
    for it in key["items"]:
        if it["tag"] == fail:
            assert len(it["letters"]) == 1
    text = P.text_part((B.page_dir(B.READ_REALAMP, B.board_root(data)) / "index.html").read_text())
    assert B.leaks(text, {*tags, "Made Up Song", "Made Up Band 0", B.REBUILD, B.MODEL, "madeupsession0"}) == []
    led[RA.KEY_READ] = {"sha256": B.file_sha(B.key_path(B.READ_REALAMP, B.board_root(data)))}
    ans = {"device": "headphones"}
    for it in key["items"]:
        ans[it["id"]] = {"rank": {L: 1 if (len(it["letters"]) == 1 or B.REBUILD in names) else 2
                                  for L, names in it["letters"].items()}}
    af = data / "read-answers.json"
    af.write_text(json.dumps({"build": key["build"], "answers": ans}))
    rp = B.clip_paths(B.MODEL, clean[0], rroot)[2]                # a card on another render path: the read refuses
    keep = rp.read_text()
    rp.write_text(json.dumps({**json.loads(keep), "render_path": "made-up-x"}))
    with pytest.raises(SystemExit, match="mixes render paths"):
        R.do_read(ctx, af, sim_draws=2000)
    rp.write_text(keep)
    out = R.do_read(ctx, af, sim_draws=2000)
    assert out["codes"] == {"clean": "BRDA-above", "crunch": "BRDA-none"}
    assert out["rows"]["clean"]["cards"] == len(clean) - 1 and out["rows"]["crunch"] is None
    assert out["bests"] == {"clean": B.REBUILD, "crunch": B.MODEL}
    assert "fold-2-only row" in out["beside"]["clean"] and "clustered by band" in out["beside"]["clean"]
    assert "by the score, half B" in out["beside"]["clean"] and out["power"]["clean"]["n"] == len(clean) - 1
    row = B.read_log(B.board_root(data))[-1]
    assert row["event"] == "read" and row["codes"] == out["codes"]
    assert B.current_bests([row], {B.REBUILD, B.MODEL}, start=B.MODEL)[("real", "clean")] == B.REBUILD
    with pytest.raises(SystemExit, match="read once|read.json exists"):
        R.do_read(ctx, af, sim_draws=2000)
    text = R.do_outcome(ctx)
    assert "clean row (brd-rebuild over brd-model): BRDA-above" in text and RA.KEY_READ_OUT in text
