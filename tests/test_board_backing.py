"""The backing builder (`learn/board_backing.py`, unit A1): the backing's tracks (no vocal, guitar or click name enters a
backing), one timeline, the window rule and the windows taken, the session rule, a made-up session's record, the new
session's parts on a made-up donor, the song built on them with the first check (`place_mix` replays the song's mid
exactly) and the guitar-to-rest ratio, the scope cards. Zero renders (the truth render is stubbed); made-up sessions
and keys; numpy behind importorskip. The recipe check (the mix code rebuilds a stored unit's build sha256 for sha256)
needs the stored builds and session files: it runs on the machine (`learn.board_rebuild4_run backing-check`)."""

import json
import pathlib

import pytest

from learn import board as B
from learn import board_backing as BK

REPO = pathlib.Path(__file__).resolve().parents[1]
K3 = {"fold_of_band": {"Made-Up Band X": 0, "Made-Up Band Y": 2},
      "parts": {"p1": {"band": "Made-Up Band X", "source": "made-up", "song": "Song X"}}}


def test_the_module_imports_no_numpy_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board_backing; print('numpy' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False", out.stderr


def test_no_vocal_guitar_or_click_name_enters_a_backing():
    names = ["01_Kick.wav", "02_Snare.wav", "06_Bass.wav", "07_ElecGtr01.wav", "22_ElecGtr12DI.wav", "29_LeadVox1.wav",
             "30_BackingVox.wav", "31_Keys.wav", "32_Click.wav", "33_AcousticGtr.wav", "34_Organ.wav"]
    kept, dropped = BK.backing_names(names)
    assert kept == ["01_Kick.wav", "02_Snare.wav", "06_Bass.wav", "31_Keys.wav", "34_Organ.wav"]
    assert dropped["guitar"] == ["07_ElecGtr01.wav", "22_ElecGtr12DI.wav", "33_AcousticGtr.wav"]
    assert dropped["vocal"] == ["29_LeadVox1.wav", "30_BackingVox.wav"] and dropped["click"] == ["32_Click.wav"]
    assert BK.backing_name_problems(kept) == [] and BK.backing_name_problems(names) != []


def test_one_timeline():
    ok = [{"name": "a", "sr": 44100, "frames": 100}, {"name": "b", "sr": 44100, "frames": 100}]
    assert BK.timeline_refusal(ok) is None
    assert "sample rate" in BK.timeline_refusal(ok + [{"name": "c", "sr": 48000, "frames": 100}])
    assert "length" in BK.timeline_refusal(ok + [{"name": "c", "sr": 44100, "frames": 99}])
    assert BK.timeline_refusal([]) == "no audio track"


def _signal(np, sr, seconds, silent=()):
    t = np.arange(int(seconds * sr)) / sr
    y = 0.3 * np.sin(2 * np.pi * 110 * t) * (1 + 0.1 * np.sin(2 * np.pi * 3 * t))
    for a, b in silent:
        y[int(a * sr):int(b * sr)] = 0.0
    return y


def test_the_window_rule_and_the_windows_taken():
    np = pytest.importorskip("numpy")
    sr = 8000
    y = _signal(np, sr, 200, silent=[(50, 70)])
    starts = BK.active_starts(BK.frame_db(y, sr))
    assert 0.0 in starts and not any(41 < s < 68 for s in starts)      # no judged half in the silence
    picked = BK.pick_windows(starts)
    assert len(picked) == BK.WINDOWS_NEED and all(b - a >= BK.WINDOW_GAP_S for a, b in zip(picked, picked[1:]))
    assert picked[:2] == [0.0, 20.0] and not any(41 < s < 68 for s in picked)
    assert BK.pick_windows([0.0, 5.0, 19.5, 20.0, 41.0], need=6) == [0.0, 20.0, 41.0]


def _meta(**k):
    m = {"session": "made-up/Elsewhere_Full", "band": "Made-Up Band Z", "sealed": False, "metal": False,
         "timeline": None, "windows": [0, 20, 40, 60, 80, 100], "backing": ["01_Kick.wav", "06_Bass.wav"]}
    return {**m, **k}


def test_the_session_rule():
    assert BK.session_refusal(_meta(), K3) is None
    assert "K3" in BK.session_refusal(_meta(band="Made-Up Band X"), K3)
    assert "K3" in BK.session_refusal(_meta(band="Other", session="made-up/Made-Up Band X_Song X_Full"), K3)
    assert BK.session_refusal(_meta(band="Hazael"), K3) == "S5's or S7's band"
    assert BK.session_refusal(_meta(sealed=True), K3) == "on a sealed list"
    assert "metal" in BK.session_refusal(_meta(metal=None), K3)
    assert BK.session_refusal(_meta(band="Drowning"), K3) == "Silent Waves or Drowning"
    assert "timeline" in BK.session_refusal(_meta(timeline="the tracks differ in length"), K3)
    assert "guitar" in BK.session_refusal(_meta(backing=["01_Kick.wav", "07_ElecGtr01.wav"]), K3)
    assert "under 6" in BK.session_refusal(_meta(windows=[0, 20]), K3)


def _session(np, d, seconds=130, sr=8000, silent=()):
    import soundfile as sf

    d.mkdir(parents=True)
    rng = np.random.default_rng(5)
    for name in ("01_Kick.wav", "06_Bass.wav", "07_ElecGtr01.wav", "29_LeadVox1.wav"):
        y = _signal(np, sr, seconds, silent) + 0.01 * rng.standard_normal(int(seconds * sr))
        sf.write(str(d / name), y.astype(np.float32), sr)
    return d


def test_a_made_up_sessions_record(tmp_path):
    np = pytest.importorskip("numpy")
    m = BK.session_meta(_session(np, tmp_path / "Elsewhere_Full"), "Made-Up Band Z", False, False, K3)
    assert m["backing"] == ["01_Kick.wav", "06_Bass.wav"] and m["dropped"]["guitar"] == ["07_ElecGtr01.wav"]
    assert m["timeline"] is None and len(m["windows"]) == 6 and m["refusal"] is None
    m2 = BK.session_meta(_session(np, tmp_path / "Short_Full", seconds=60), "Made-Up Band Z", False, False, K3)
    assert "windows, under 6" in m2["refusal"]


def _donor(np, master_example):
    rng = np.random.default_rng(9)
    amp = 0.2 * rng.standard_normal(480000)
    return {"unit": "made-up-unit@1.0#amp", "amp": amp, "master_example": master_example,
            "draw": {"ratio_db": -7.0, "leak_db": 5.0, "target_lufs": -10.0, "vocals_drawn": False, "mastered": False},
            "layout": {"target": [0.05], "others": 0.8}, "target_lufs": -20.0}


def _unmastered_example():
    from learn import direct_stems as DS

    return next(i for i in range(100) if not DS.master_draw(i)[0])


def test_new_session_parts_and_the_song_on_them(tmp_path):
    np = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    sd = _session(np, tmp_path / "sess" / "Elsewhere_Full", seconds=60, sr=48000)
    ex = _unmastered_example()
    s = {"tag": B.tag("made-up-song"), "unit": "made-up-unit@1.0#amp", "amp": "ac20", "cls": "clean",
         "label": {"unit": "made-up-l", "amp": "ac20", "source": "made-up", "key": "k", "sha": "s"}}
    with pytest.raises(SystemExit, match="vocal or guitar"):
        BK.new_session_parts(s, _donor(np, ex), sd, ["01_Kick.wav", "29_LeadVox1.wav"], 10.0)
    place, backing, mid = BK.new_session_parts(s, _donor(np, ex), sd, ["01_Kick.wav", "06_Bass.wav"], 10.0)
    assert place["mode"] == "new-session" and place["exposure"] == B.LADDER_EXPOSURE and place["n"] == 480000
    assert place["lender"]["donor_unit"] == s["unit"] and place["names"] == ["01_Kick.wav", "06_Bass.wav"]
    assert backing.shape == (480000, 2) and not place["mastered"] and set(place["pans"]) == {"01_Kick.wav", "06_Bass.wav"}
    lab = {"select": 0, "settings": {"made-up/knob": "0.5"}}
    rng = np.random.default_rng(3)
    g = 0.1 * rng.standard_normal(480000 + 12000)

    def render(di, doc):
        return g, 0.25
    root = tmp_path / "root"
    out = BK.build_song(s, place, backing, lab, np.zeros(480000, np.float32), root, render=render)
    assert out["replay"]["equal"] and out["renders"] == 2 and out["render_path"] == B.RENDER_PATH
    assert abs(out["target_to_rest_db"] - (-3.0)) < 0.5                     # exposure -3, unmastered
    rec = json.loads((B.song_dir(s["tag"], root) / B.SONG_FILES["place"]).read_text())
    assert rec["files"]["songs/backing"] == B.file_sha(B.song_dir(s["tag"], root) / B.SONG_FILES["backing"])
    from learn import board_build as BB

    assert BB.song_files_refusal(s["tag"], root) is None


def test_the_scope_cards(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    from learn import board_page as P

    monkeypatch.setattr(P, "write_mp4", lambda y, out, cache: (out.parent.mkdir(parents=True, exist_ok=True),
                                                               out.write_bytes(b"x"), B.file_sha(out))[2])
    clips = {"Made-Up Session A": _signal(np, 48000, 10), "Made-Up Session B": _signal(np, 48000, 10)}
    key = BK.write_scope(tmp_path / "page", clips, 7)
    assert [it["id"] for it in key["items"]] == ["k1", "k2"] and key["answers"] == ["keep", "heard", "broken"]
    text = P.text_part((tmp_path / "page" / "index.html").read_text())
    assert "Made-Up Session" not in text
    ans = {it["id"]: {"conf": "keep" if it["n"] == 1 else "heard"} for it in key["items"]}
    v = BK.scope_verdicts(key, ans)
    assert len(v["keep"]) == 1 and len(v["drop"]) == 1
    with pytest.raises(SystemExit, match="no answer"):
        BK.scope_verdicts(key, {"k1": {"conf": "keep"}})
    short = BK.write_scope(tmp_path / "page2", {"n3": _signal(np, 48000, 10), "n4": _signal(np, 48000, 10)}, 7)
    assert [it["tag"] for it in short["items"]] and short["build"]    # 2-letter ids are not leak words (leak_words' rule)


def test_a_lend_with_rendered_other_guitars_is_not_checkable():
    pytest.importorskip("numpy")      # BK.checkable reads numpy (CI's light runner has none)
    class R:
        kept = {1: {"draw": {"vocals_drawn": False}, "stems": {"v": [], "n": []}, "others": ["x"]},
                2: {"draw": {"vocals_drawn": True}, "stems": {"v": ["v"], "n": []}, "others": []},
                3: {"draw": {"vocals_drawn": False}, "stems": {"v": [], "n": []}, "others": []}}
    assert [BK.checkable({"lend": i}, R) for i in (1, 2, 3)] == [False, False, True]
    with pytest.raises(SystemExit, match="not checkable"):
        BK.recipe_check({"tag": "t", "unit": "u"}, {}, {"lend": 1}, R)
