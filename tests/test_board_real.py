"""The board's real-song records (`learn/board_real.py`): pure parts on made-up research and windows; T3's excerpt rule,
Moises check and final records on made-up levels (pure) and on a made-up song file (numpy, behind importorskip)."""
import json

import pytest

from learn import board as B
from learn import board_real as BR

RESEARCH = {"cls": "crunch", "part_s": [2.5, 25.0], "part": "a made-up part"}
WINDOW = {"start_s": 0.0, "song": "made-up-song-1"}


def board_of(songs):
    return {"schema": "board-1", "version": 1, "sealed": False,
            "seeds": {"draw": B.BOARD_SEED, "pages": B.PAGE_SEED, "sim": B.SIM_SEED}, "songs": songs}


def test_records_are_valid_board_songs_and_move_with_the_offset():
    r = BR.record("hotel-california", RESEARCH, WINDOW, offset_s=260.0)
    assert r["span"] == [262.5, 285.0] and r["excerpt"] == [260.0, 270.0]
    assert r["guitar"] == "Don Felder" and r["leads"] == 2 and B.multi_lead(r)
    assert r["carrier"] is None and r["seen_by"]["carrier_recipe"] is None and r["seen_by"]["models"] == []
    assert B.song_refusal(r) is None
    assert r["tag"] == B.tag(B.real_key("Eagles", "Hotel California", "outro solo 1", "Don Felder"))


def test_every_r1_song_is_one_record_and_the_board_takes_them():
    recs = [BR.record(s, {"cls": "clean", "part_s": [10.0, 40.0]}, {"start_s": 12.0}) for s in BR.R1_SONGS]
    assert len({r["tag"] for r in recs}) == 7
    assert B.board_problems(board_of(recs)) == []


def test_the_two_leads_are_two_records_never_one():
    a = BR.record("hotel-california", RESEARCH, WINDOW)
    b = dict(a, guitar="Joe Walsh", part="outro solo 2",
             tag=B.tag(B.real_key("Eagles", "Hotel California", "outro solo 2", "Joe Walsh")))
    assert a["tag"] != b["tag"] and B.board_problems(board_of([a, b])) == []
    assert B.song_refusal(dict(a, guitar="Don Felder and Joe Walsh")) is not None    # one guitar a record
    assert B.song_refusal(dict(a, guitar=None)) is not None                          # the user's two-lead song


def test_a_bad_class_or_unknown_song_is_refused():
    with pytest.raises(SystemExit):
        BR.record("hotel-california", {"cls": "heavier", "part_s": [1.0, 2.0]}, WINDOW)
    with pytest.raises(SystemExit):
        BR.record("made-up-song-1", RESEARCH, WINDOW)


def test_check_rule():
    assert BR.check_passes({"same_file": True, "max_abs": 0.0, "corr": 1.0})
    assert not BR.check_passes({"same_file": True, "max_abs": 1e-3, "corr": 1.0})
    assert BR.check_passes({"same_file": False, "max_abs": 1e-3, "corr": 0.9995})
    assert not BR.check_passes({"same_file": False, "max_abs": 0.0, "corr": 0.998})


def test_overrides_need_a_known_slug():
    assert BR.overrides(["hotel-california=/x/made-up.wav"])["hotel-california"].name == "made-up.wav"
    with pytest.raises(SystemExit):
        BR.overrides(["made-up-song-1=/x"])
    with pytest.raises(SystemExit):
        BR.overrides(["hotel-california"])


def test_the_known_fault_notes_name_r1_songs():
    assert set(BR.NOTES) <= set(BR.R1_SONGS) and "stale" in BR.NOTES["hotel-california"]
    assert "Walsh's section is a distinct part and is not on the board" in BR.NOTES["hotel-california"]


def test_find_offset_and_compare_on_a_made_up_signal():
    np = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    rng = np.random.default_rng(1)
    whole = rng.standard_normal(48000 * 6)
    win = whole[48000 * 2 + 123:48000 * 2 + 123 + 48000]
    off, r = BR.find_offset(win, whole)
    assert abs(off - (2 + 123 / 48000)) < 1e-9 and r > 0.999999
    c = BR.compare(win * 0.5, win)
    assert abs(c["gain"] - 0.5) < 1e-12 and c["corr"] > 0.999999 and c["max_abs"] > 0


# --- T3: the excerpt rule, the Moises check, the final records (board version 2) -----------------------------------------

def _row(start, exp, steady=True, act=(1.0, 1.0)):
    return {"start": start, "steady": steady, "steady_low_db": -3.0 if steady else -20.0, "exposure_db": exp,
            "activity": {"A": act[0], "B": act[1]}}


def _rows(span, exps, steady=None, acts=None):
    return [_row(s, exps.get(s, -30.0), True if steady is None else s in steady,
                 (1.0, 1.0) if acts is None else acts.get(s, (1.0, 1.0))) for s in BR.window_starts(span)]


def test_windows_lie_wholly_inside_the_span_on_a_half_second_hop():
    hc = BR.window_starts([262.5, 285.0])
    assert hc[0] == 262.5 and hc[-1] == 275.0 and len(hc) == 26
    assert all(BR.inside_span([s, s + 10.0], [262.5, 285.0]) for s in hc)
    assert BR.window_starts([3.5, 13.5]) == [3.5] and BR.window_starts([3.5, 13.4]) == []
    assert BR.window_starts([157.7, 181.0])[-1] == 170.7
    assert not BR.inside_span([260.0, 270.0], [262.5, 285.0])             # the stored Hotel California excerpt


def test_the_rule_ranks_steady_active_windows_by_exposure_the_earliest_on_a_tie():
    span = [262.5, 285.0]
    rows = _rows(span, {264.0: -2.0, 266.0: -2.0, 270.0: -1.0}, steady={264.0, 266.0, 267.0, 275.0})
    ch = BR.excerpt_choice(span, rows)                                     # 270 is not steady: out
    c1, c2 = ch["candidates"]
    assert c1["id"] == "c1" and c1["excerpt"] == [264.0, 274.0] and c1["rank"] == 1      # the tie: the earliest
    assert c2["id"] == "c2" and c2["excerpt"][0] == 275.0 and c2["excerpt"][0] - c1["excerpt"][0] >= BR.PREFER_GAP_S
    assert ch["second_gap_s"] == 10.0 and ch["fallback"] == {"steady": False, "active": False}
    assert (ch["windows"], ch["steady"], ch["active"]) == (26, 4, 4)
    assert all(BR.inside_span(c["excerpt"], span) for c in ch["candidates"])


def test_the_second_candidate_prefers_no_overlap_then_five_seconds_then_none():
    span = [100.0, 120.0]                                    # windows 100 .. 110: none 10 s from 104
    ch = BR.excerpt_choice(span, _rows(span, {104.0: 0.0, 100.0: -0.2, 105.0: -0.5, 110.0: -1.0}))
    assert [c["excerpt"][0] for c in ch["candidates"]] == [104.0, 110.0] and ch["second_gap_s"] == 5.0
    short = [3.5, 15.0]                                      # windows 3.5 .. 5.0: none 5 s away
    one = BR.excerpt_choice(short, _rows(short, {4.0: 0.0}))
    assert len(one["candidates"]) == 1 and one["second_gap_s"] is None
    wide = [0.0, 40.0]
    two = BR.excerpt_choice(wide, _rows(wide, {10.0: 0.0, 14.0: -0.5, 21.0: -1.0}))
    assert [c["excerpt"][0] for c in two["candidates"]] == [10.0, 21.0]          # 14 overlaps: 21 is 11 s away
    assert two["candidates"][1]["rank"] == 3 and two["second_gap_s"] == 10.0
    assert BR.SECOND_GAPS == (10.0, B.EXCERPT_GAP_S) and B.EXCERPT_GAP_S == 5.0
    assert "no second candidate" in BR.SECOND_CALL["rule"] and BR.SECOND_CALL["gaps_s"] == [10.0, 5.0]


def test_the_fallbacks_are_said():
    span = [0.0, 12.0]
    none_steady = BR.excerpt_choice(span, _rows(span, {1.0: 0.0}, steady=set()))
    assert none_steady["fallback"]["steady"] and none_steady["candidates"][0]["excerpt"][0] == 1.0
    acts = {s: (0.5, 1.0) for s in BR.window_starts(span)}
    acts[2.0] = (0.9, 0.85)
    act = BR.excerpt_choice(span, _rows(span, {1.0: 0.0, 2.0: -5.0}, acts=acts))
    assert not act["fallback"]["active"] and act["active"] == 1 and act["candidates"][0]["excerpt"][0] == 2.0
    quiet = BR.excerpt_choice(span, _rows(span, {1.0: 0.0}, acts={s: (0.2, 0.2) for s in BR.window_starts(span)}))
    assert quiet["fallback"]["active"] and quiet["candidates"][0]["excerpt"][0] == 1.0 and quiet["active"] == 0
    with pytest.raises(SystemExit):
        BR.excerpt_choice(span, _rows(span, {})[:-1])                       # not the span's windows
    with pytest.raises(SystemExit):
        BR.excerpt_choice([0.0, 9.0], [])


def test_a_changed_span_is_refused():
    assert BR.span_refusal([262.5, 285.0], [262.5, 285.0]) is None
    assert "changed span" in BR.span_refusal([262.5, 285.0], [260.0, 285.0])


def test_hotel_californias_record_is_felders_solo_one_and_stays_one_lead():
    r = BR.record("hotel-california", RESEARCH, WINDOW, offset_s=260.0)
    assert r["guitar"] == "Don Felder" and r["part"] == "outro solo 1" and r["span"] == [262.5, 285.0]
    ch = BR.excerpt_choice(r["span"], _rows(r["span"], {263.0: 0.0}))
    for c in ch["candidates"]:
        out = BR.final_record(r, c, B.CARRIER_XLANCE)
        assert out["guitar"] == "Don Felder" and out["tag"] == r["tag"] and B.song_refusal(out) is None
        assert BR.inside_span(out["excerpt"], [262.5, 285.0])


def _cands():
    return [{"id": "c1", "rank": 1, "excerpt": [20.0, 30.0]}, {"id": "c2", "rank": 4, "excerpt": [31.0, 41.0]}]


def test_final_takes_the_first_keep_in_rank_order_with_moises_where_it_passes():
    ok = {"c1": [B.CARRIER_XLANCE], "c2": [B.CARRIER_XLANCE, B.CARRIER_MOISES]}
    assert BR.final_choice(_cands(), {"c1": "keep", "c2": "keep"}, ok, {}) == (
        {"candidate": "c1", "recipe": B.CARRIER_XLANCE}, None)
    assert BR.final_choice(_cands(), {"c1": "singing", "c2": "keep"}, ok, {"c2": True})[0] == \
        {"candidate": "c2", "recipe": B.CARRIER_MOISES}
    pick, why = BR.final_choice(_cands(), {"c1": "buried", "c2": "unsure"}, ok, {})
    assert pick is None and "no Keep" in why
    pick, why = BR.final_choice(_cands(), {}, {}, {})
    assert pick is None and "every carrier failed" in why
    with pytest.raises(SystemExit, match="never a silent fallback"):
        BR.final_choice(_cands(), {"c1": "keep"}, ok, {"c1": True})       # Moises passed, its carrier not staged
    assert BR.final_choice(_cands(), {"c1": "keep", "c2": "keep"}, {"c1": [], "c2": [B.CARRIER_XLANCE]}, {})[0] == \
        {"candidate": "c2", "recipe": B.CARRIER_XLANCE}


def test_final_record_sets_the_excerpt_and_the_recipe_and_passing_recipes():
    r = BR.record("autumn-leaves", {"cls": "clean", "part_s": [220.0, 316.0]}, {"start_s": 263.0})
    out = BR.final_record(r, {"excerpt": [230.5, 240.5]}, B.CARRIER_MOISES)
    assert out["excerpt"] == [230.5, 240.5] and out["span"] == r["span"]
    assert out["carrier"] == out["seen_by"]["carrier_recipe"] == B.CARRIER_MOISES and r["carrier"] is None
    ok = {"carrier": {"why": None}}
    assert BR.passing_recipes({B.CARRIER_XLANCE: ok, B.CARRIER_MOISES: {"carrier": {"why": "not finite"}}}) == \
        [B.CARRIER_XLANCE]
    assert BR.passing_recipes({B.CARRIER_XLANCE: None}) == []


def test_entry_inputs_returns_no_carrier_stem_or_excerpt(tmp_path):
    r = BR.final_record(BR.record("how-long", {"cls": "clean", "part_s": [3.5, 37.5]}, {"start_s": 0.0}),
                        {"excerpt": [10.0, 20.0]}, B.CARRIER_XLANCE)
    board = board_of([r])
    d = B.song_dir(r["tag"], tmp_path)
    d.mkdir(parents=True)
    (d / "source.json").write_text(json.dumps({"path": "made-up-song-1", "sha256": "1" * 64}))
    for f in ("carrier.npy", "stem.npy", "ref.npy", "backing.npy", "place.json"):
        (d / f).write_text("made up")
    got = B.entry_inputs(board, r["tag"], tmp_path)
    assert set(got) == {"tag", "kind", "song", "sha256", "span", "title", "artist", "part", "guitar"}
    assert got["span"] == [3.5, 37.5] and got["song"] == "made-up-song-1"


def test_moises_numbers_find_the_lag_and_gain_and_the_refusal_reads_them():
    np = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    rng = np.random.default_rng(2)
    m = 4800
    whole = rng.standard_normal(48000 + 4 * m)
    lag = 96                                                  # 2 ms late
    ref = whole[2 * m:2 * m + 48000]
    ext = 0.9 * whole[m - lag:m - lag + 48000 + 2 * m]        # ext[m + lag + i] = 0.9 ref[i]
    nums, d, g = BR.moises_numbers(ref, ext, m)
    assert d == lag and abs(nums["lag_ms"] - 2.0) < 1e-9 and abs(g - 1 / 0.9) < 1e-9
    assert abs(nums["gain_db"] - 20 * np.log10(1 / 0.9)) < 1e-9 and nums["corr"] > 0.999999
    assert B.moises_numbers_refusal(nums) is None
    half, _, _ = BR.moises_numbers(ref, 0.5 * ext / 0.9, m)
    assert "gain" in B.moises_numbers_refusal(half)                    # 6 dB off unity
    noisy, _, _ = BR.moises_numbers(ref, ext + 0.2 * rng.standard_normal(len(ext)), m)
    assert "correlation" in B.moises_numbers_refusal(noisy)
    assert "lag" in B.moises_numbers_refusal(dict(nums, lag_ms=150.0))
    with pytest.raises(SystemExit):
        BR.moises_numbers(ref, ext[:-1], m)


def test_the_moises_files_rule_has_no_stem_only_pass():
    ok = {"stem": {"path": "made-up-stem.wav", "sha256": "1" * 64},
          "backtrack": {"path": "made-up-back.wav", "sha256": "2" * 64}}
    assert B.moises_files_refusal(ok) is None
    assert "no stem-only pass" in B.moises_files_refusal({"stem": ok["stem"]})
    assert "not WAV" in B.moises_files_refusal(dict(ok, stem={"path": "made-up-stem.mp3", "sha256": "1" * 64}))


def test_stage_recipe_writes_backing_plus_stem_equal_to_the_song(tmp_path):
    np = pytest.importorskip("numpy")
    rng = np.random.default_rng(4)
    t = "c" * 12
    ref = (0.1 * rng.standard_normal(BR.N)).astype(np.float32)
    gin = (0.05 * rng.standard_normal(B.CARRIER_SAMPLES)).astype(np.float32)
    ref_sha = BR._save_npy(BR.cand_dir(t, "c1", tmp_path) / "ref.npy", ref)
    body = BR.stage_recipe(t, "c1", B.CARRIER_XLANCE, ref_sha, gin, ref, "9" * 64, tmp_path)
    d = BR.recipe_dir(t, "c1", B.CARRIER_XLANCE, tmp_path)
    stem, back = np.load(d / "stem.npy"), np.load(d / "backing.npy")
    assert len(np.load(d / "guitar_in.npy")) == B.CARRIER_SAMPLES and len(stem) == BR.N
    assert np.max(np.abs(back.astype(np.float64) + stem - ref)) <= BR.SAME_TOL
    assert body["files"]["ref"] == ref_sha and BR.staged_refusal(d, body) is None
    np.save(d / "stem.npy", stem * 2)
    assert "stem" in BR.staged_refusal(d, body)
    with pytest.raises(SystemExit, match="never overwritten"):
        BR.stage_recipe(t, "c1", B.CARRIER_XLANCE, ref_sha, gin, ref, "9" * 64, tmp_path)
    with pytest.raises(SystemExit, match="samples"):
        BR.stage_recipe(t, "c2", B.CARRIER_XLANCE, ref_sha, gin[:-1], ref, "9" * 64, tmp_path)


def _song_file(tmp_path, seconds=24.0, sr=24000):
    """A made-up stereo song (a centred tone over a noise bed) and its made-up Moises stem and backtracks."""
    np = pytest.importorskip("numpy")
    sf = pytest.importorskip("soundfile")
    rng = np.random.default_rng(5)
    n = int(seconds * sr)
    tt = np.arange(n) / sr
    gtr = 0.2 * np.sin(2 * np.pi * 220 * tt) * (1 + 0.3 * np.sin(2 * np.pi * 0.5 * tt))
    bed = 0.05 * rng.standard_normal((n, 2))
    p = tmp_path / "made-up-song-1.wav"
    sf.write(str(p), (bed + gtr[:, None]).astype(np.float32), sr, subtype="FLOAT")
    sf.write(str(tmp_path / "made-up-stem.wav"), np.repeat(gtr[:, None], 2, 1).astype(np.float32), sr, subtype="FLOAT")
    sf.write(str(tmp_path / "made-up-back.wav"), bed.astype(np.float32), sr, subtype="FLOAT")
    sf.write(str(tmp_path / "made-up-back-half.wav"), (0.5 * bed).astype(np.float32), sr, subtype="FLOAT")
    return p


def made_up_real(tmp_path):
    """A made-up real song on a made-up board folder: real.json, its source.json and the song file."""
    pytest.importorskip("pyloudnorm")
    pytest.importorskip("scipy")
    p = _song_file(tmp_path)
    root = tmp_path / "board"
    rec = BR.record("cut-it-out", {"cls": "crunch", "part_s": [1.0, 23.0]}, {"start_s": 2.0})
    root.mkdir()
    B.real_json(root).write_text(json.dumps({"schema": "board-real-1", "songs": [rec],
                                             "sources": {rec["tag"]: {"path": str(p), "sha256": B.file_sha(p)}}}))
    d = B.song_dir(rec["tag"], root)
    d.mkdir(parents=True)
    (d / "source.json").write_text(json.dumps({"path": str(p), "sha256": B.file_sha(p)}))
    return root, rec, p


RAMP_PER_S = 1e-7          # the made-up separator's gain falls by this fraction a second


def made_up_separator(m):
    """Half the mix, times a gain falling by RAMP_PER_S a second. With a flat half every window's exposure is -6.0206 dB
    and the rank fell to the last bits of the LUFS arithmetic (windows 3.6e-15 dB apart), which differ between macOS and
    Linux numerics: on one CI runner c1 landed at 5.5 s, where no window lies 10 s away. The ramp makes the earlier
    window the more exposed by about 4e-7 dB a 0.5-s hop, far above that noise and far below the 1e-6 sample tolerance
    the staging checks use, so the rule's order is defined everywhere."""
    import numpy as np

    m = np.asarray(m, np.float64)
    return 0.5 * m * (1.0 - RAMP_PER_S * np.arange(len(m)) / BR.SR)


def staged_real(tmp_path):
    """made_up_real with its excerpts staged by a made-up separator (about half the mix) and excerpts.json written."""
    pytest.importorskip("numpy")
    root, rec, p = made_up_real(tmp_path)
    out = BR.excerpt_song(rec, root, made_up_separator, log=lambda m: None)
    ex = {"schema": B.MODEL_SCHEMAS["excerpts"], "rule": {**B.EXCERPT_RULE, "second_call": BR.SECOND_CALL},
          "songs": {rec["tag"]: {k: v for k, v in out.items() if k != "rows"}}}
    BR.excerpts_path(root).write_text(json.dumps(ex))
    return root, rec, p, out


def test_excerpt_song_stages_its_candidates_inside_the_span(tmp_path):
    np = pytest.importorskip("numpy")
    root, rec, _, out = staged_real(tmp_path)
    assert out["windows"] == len(BR.window_starts(rec["span"])) == 25 and out["read"]["lead_in_s"] == B.LEAD_IN_S
    assert [c["id"] for c in out["candidates"]] == ["c1", "c2"]
    a, b = (c["excerpt"][0] for c in out["candidates"])
    assert (a, b) == (1.0, 11.0) and out["second_gap_s"] == 10.0      # the earliest, then the first 10 s on
    assert abs(a - b) >= 10.0 and all(BR.inside_span(c["excerpt"], rec["span"]) for c in out["candidates"])
    for c in out["candidates"]:
        cd = BR.cand_dir(rec["tag"], c["id"], root)
        d = cd / B.CARRIER_XLANCE
        ref, stem, back, gin = (np.load(x) for x in (cd / "ref.npy", d / "stem.npy", d / "backing.npy",
                                                     d / "guitar_in.npy"))
        assert len(ref) == BR.N and len(gin) == B.CARRIER_SAMPLES and np.array_equal(gin[BR.LEAD_N:], stem)
        assert np.max(np.abs(back.astype(np.float64) + stem - ref)) <= BR.SAME_TOL
        assert np.allclose(stem, 0.5 * ref, atol=1e-6)                      # the made-up separator's stem
        assert BR.staged_refusal(d, json.loads((d / "source.json").read_text())) is None
        assert -1.0 < c["mono_fold_loss_db"] <= 0.01 and c["files"]["ref"] == B.file_sha(cd / "ref.npy")
    assert (BR.real_v2_dir(root) / rec["tag"] / BR.EXCERPT_JSON).exists()
    with pytest.raises(SystemExit, match="never overwritten"):
        BR.excerpt_song(rec, root, made_up_separator, log=lambda m: None)


def test_the_moises_check_passes_the_true_parts_and_reports_a_miss(tmp_path):
    root, rec, p, out = staged_real(tmp_path)

    def files(back):
        f = {"stem": tmp_path / "made-up-stem.wav", "backtrack": tmp_path / back}
        return {k: {"path": str(v), "sha256": B.file_sha(v)} for k, v in f.items()}
    good = BR.moises_candidate(rec["tag"], out["candidates"][0], files("made-up-back.wav"), root)
    assert good["why"] is None and good["staged"] and abs(good["numbers"]["lag_ms"]) < 0.1
    assert abs(good["numbers"]["gain_db"]) < 0.05 and good["numbers"]["corr"] >= B.MOISES_MATCH_R
    d = BR.recipe_dir(rec["tag"], "c1", B.CARRIER_MOISES, root)
    src = json.loads((d / "source.json").read_text())
    assert BR.staged_refusal(d, src) is None
    assert src["moises"]["files"]["stem"] == files("made-up-back.wav")["stem"]["sha256"]
    bad = BR.moises_candidate(rec["tag"], out["candidates"][1], files("made-up-back-half.wav"), root)
    assert bad["why"] is not None and "X-LANCE" in bad["why"] and not bad["staged"]
    assert not BR.recipe_dir(rec["tag"], "c2", B.CARRIER_MOISES, root).exists()
    assert BR.moises_song_refusal(files("made-up-back.wav"), B.file_sha(p)) is None
    assert "made from another file" in BR.moises_song_refusal(dict(files("made-up-back.wav"), made_from="8" * 64),
                                                              B.file_sha(p))
    mp3 = dict(files("made-up-back.wav"), stem={"path": "made-up-stem.mp3", "sha256": "1" * 64})
    assert "not WAV" in BR.moises_song_refusal(mp3, B.file_sha(p))
