"""The board's real-song records (`learn/board_real.py`): pure parts on made-up research and windows."""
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
