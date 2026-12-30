"""The board's self-built build (`learn/board_build.py`; docs/board-plan.md U2): sharding, the board records, the draft
board from the draw and real.json, the first check's refusal, the files' record, and (numpy) the stored parts' replay
against `preset_ladder`'s own assembly and mastering, sha256 for sha256. Test keys are plainly made up."""

import hashlib
import json

import pytest

from learn import board as B
from learn import board_build as BB


def _draw(n_kept=12, n_spare=4):
    songs = []
    for i in range(n_kept + n_spare):
        cls = "clean" if i % 2 else "crunch"
        songs.append({"tag": B.tag(f"made-up-unit-{i}"), "role": "kept" if i < n_kept else "spare", "cls": cls,
                      "unit": f"made-up-unit-{i}", "amp": B.AMPS[i % 3], "group": f"g{i}",
                      "seen_by": {"models": ["made-up-model"], "lender_session": "made-up-session",
                                  "label_source": "c2 label made-up", "carrier_recipe": B.CARRIER_TRUE}})
    return {"songs": songs, "limits": {"group_kept": 2, "group_all": 3, "rule": "hybrid"},
            "notes": {"group_rule": B.GROUP_RULE_NOTE}}


def _real(title="Made-Up Song"):
    return {"tag": B.tag(B.real_key("Made-Up Band", title, "solo")), "kind": "real", "title": title,
            "artist": "Made-Up Band", "part": "solo", "leads": 1, "guitar": None, "class": "crunch",
            "span": [12.0, 40.0], "excerpt": [20.0, 30.0], "carrier": None,
            "seen_by": {"models": [], "lender_session": None, "label_source": None, "carrier_recipe": None},
            "added_in": 1, "status": "open"}


def test_shard_and_mine_cover_every_song_once():
    assert BB.shard("1/3") == (1, 3)
    with pytest.raises(Exception):
        BB.shard("3/3")
    items = [{"tag": f"{i:012x}"} for i in range(16)]
    got = [x["tag"] for k in range(3) for x in BB.mine(items, k, 3)]
    assert sorted(got) == sorted(x["tag"] for x in items) and len(set(got)) == 16


def test_built_records_are_valid_and_carry_no_title():
    d = _draw()
    recs = [BB.built_record(s) for s in d["songs"]]
    assert all(B.song_refusal(r) is None for r in recs)
    assert [r["status"] for r in recs].count("open") == 12 and [r["status"] for r in recs].count("spare") == 4
    assert all(r["carrier"] == B.CARRIER_TRUE and "title" not in r for r in recs)


def test_the_draft_holds_the_built_songs_and_leaves_the_real_ones_pending():
    d = _draw()
    tags = {s["tag"] for s in d["songs"]}
    doc = BB.draft_doc(d, None, "f" * 64, tags)
    assert doc["sealed"] is False and B.board_problems(doc) == [] and B.counts(doc)["open_built"] == 12
    assert doc["notes"]["draw_sha256"] == "f" * 64 and "orchestrator" in doc["notes"]["group_rule"]
    doc = BB.draft_doc(d, {"songs": [_real()]}, "f" * 64, tags)
    assert B.counts(doc)["real"] == 0 and doc["notes"]["real_pending"]["songs"] == [_real()["tag"]]   # day one: built only
    assert all(s["kind"] == "built" for s in BB.draft_doc(d, [_real()], "f" * 64, tags)["songs"])
    with pytest.raises(SystemExit, match="not built yet"):
        BB.draft_doc(d, None, "f" * 64, set(list(tags)[1:]))
    with pytest.raises(SystemExit, match="not real songs"):
        BB.draft_doc(d, {"songs": [BB.built_record(d["songs"][0])]}, "f" * 64, tags)
    bad = dict(_real(), title="")
    with pytest.raises(SystemExit, match="not valid"):
        BB.draft_doc(d, [bad], "f" * 64, tags)


def test_the_first_check_and_the_files_record():
    assert BB.replay_refusal("a" * 64, "a" * 64) is None
    assert "lender_mix" in BB.replay_refusal("a" * 64, "b" * 64)
    place = {"files": {"songs/song": "1", "truth/di": "2"}}
    assert BB.files_refusal(place, {"songs/song": "1", "truth/di": "2"}) is None
    assert "truth/di" in BB.files_refusal(place, {"songs/song": "1", "truth/di": "3"})


def test_entry_inputs_on_a_built_song_hold_nothing_of_the_truth(tmp_path):
    d = _draw()
    doc = BB.draft_doc(d, None, "f" * 64, {s["tag"] for s in d["songs"]})
    t = d["songs"][0]["tag"]
    got = B.entry_inputs(doc, t, tmp_path)
    assert set(got) == {"tag", "kind", "song", "span", "class_answer"}
    assert "truth" not in got["song"] and got["song"].endswith(B.SONG_FILES["song"])
    assert not any("carrier" in str(v) for v in got.values())


def test_song_files_refusal_names_a_changed_file(tmp_path):
    t = "0123456789ab"
    sd, td = B.song_dir(t, tmp_path), B.truth_dir(t, tmp_path)
    sd.mkdir(parents=True)
    td.mkdir(parents=True)
    files = {}
    for k in ("song", "ref", "backing"):
        (sd / B.SONG_FILES[k]).write_bytes(k.encode())
        files[f"songs/{k}"] = hashlib.sha256(k.encode()).hexdigest()
    for k in ("preset", "di", "guitar"):
        (td / B.TRUTH_FILES[k]).write_bytes(k.encode())
        files[f"truth/{k}"] = hashlib.sha256(k.encode()).hexdigest()
    (sd / B.SONG_FILES["place"]).write_text(json.dumps({"files": files}))
    assert BB.song_files_refusal(t, tmp_path) is None
    (td / B.TRUTH_FILES["guitar"]).write_bytes(b"changed")
    assert "truth/guitar" in BB.song_files_refusal(t, tmp_path)
    assert "not built" in BB.song_files_refusal("ba9876543210", tmp_path)


def _lender_like(seed=3, n=96000):
    """A synthetic lender mix built the way `preset_ladder.lender_mix` builds one: the guitar levelled, `assemble` with
    a stereo and a mono backing track and another guitar, the gains, `mixdown` without the other guitars, `master`."""
    np = pytest.importorskip("numpy")
    from learn import direct_stems as DS
    from learn import pipeline_fix as P
    from learn import preset_ladder as L
    from learn import song_aug as SA

    rng = np.random.default_rng(seed)
    y = rng.standard_normal(n) * 0.05
    oth = rng.standard_normal(n) * 0.03
    tracks = [("01_MadeUpDrums.wav", rng.standard_normal((n, 2)) * 0.1, 2),
              ("02_MadeUpBass.wav", rng.standard_normal((n, 1)) * 0.1, 1)]
    layout = {"target": [0.07], "others": -0.8}
    gtr, _ = P.dfix_level(y, -21.5, SA.lufs)
    parts = L.assemble(gtr, oth, tracks, set(), layout, L.backing_rng("made-up-unit"), n)
    gb, ga = -2.0, -4.5
    m = L.master(L.mixdown(parts, gb, ga, with_others=False), True, DS.master_draw(12345)[1], 48000)
    place = {"n": n, "sr": 48000, "layout": layout, "gains_db": {"gb": gb, "ga": ga}, "target_lufs": -21.5,
             "mastered": True, "master_example": 12345, "mode": "stored"}
    return y, m, place, np.stack([parts["s"][0], parts["s"][1]], 1)


def test_the_stored_parts_replay_lender_mix_sha256_for_sha256():
    y, m, place, backing = _lender_like()
    got, gtr = BB.place_mix(y, place, backing)
    assert BB.mid_sha(got) == BB.mid_sha(m)
    assert BB.replay_refusal(BB.mid_sha(m), BB.mid_sha(got)) is None
    mid, g2 = BB.mix_candidate(y, place, backing)
    np = pytest.importorskip("numpy")
    assert np.array_equal(mid, (m["L"] + m["R"]) / 2) and np.array_equal(g2, gtr)


def _nearly_silent(np, n, seed=1, quiet_db=8.0):
    """A nearly silent guitar in two loudness steps: the quieter half reads under the meter's -70 LUFS gate, so a first
    reading leaves it out and comes out too high (the flow audit's J-5)."""
    from learn import song_aug as SA

    y = np.random.default_rng(seed).standard_normal(n) * 0.1
    y[n // 2:] *= 10 ** (-quiet_db / 20)
    return y * 10 ** ((-67.0 - SA.lufs(y)) / 20)


def test_a_nearly_silent_guitar_reaches_its_level_when_the_card_measures_it_again():
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyloudnorm")
    from learn import song_aug as SA

    _, _, place, backing = _lender_like()
    y = _nearly_silent(np, place["n"])
    _, old = BB.mix_candidate(y, place, backing)
    assert SA.lufs(old) < place["target_lufs"] - 1.0                                # one gain: over 1 dB too quiet
    same, g0 = BB.settle(y, place["target_lufs"], B.CARD_ONCE)
    assert same is y and g0 == 0.0                                                   # a sealed page's clip: untouched
    held, g1 = BB.settle(y, place["target_lufs"], B.CARD_AGAIN)
    _, new = BB.mix_candidate(held, place, backing)
    assert abs(SA.lufs(new) - place["target_lufs"]) < 0.01
    assert np.allclose(held, y * 10 ** (g1 / 20), rtol=1e-9, atol=0)                 # one gain in all, no other change
    with pytest.raises(SystemExit, match="silent"):
        BB.settle(np.zeros(place["n"]), place["target_lufs"], B.CARD_AGAIN)
    with pytest.raises(SystemExit, match="card level"):
        BB.settle(y, place["target_lufs"], "twice")


def test_settle_refuses_a_guitar_that_stays_off_its_level(monkeypatch):
    """`level_check` levels both clips before it compares them, so it can't see this: the levels as they are."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyloudnorm")
    from learn import pipeline_fix as P

    monkeypatch.setattr(P, "dfix_level", lambda y, target, lufs: (y, 0.0))
    y = np.random.default_rng(2).standard_normal(96000) * 0.1
    with pytest.raises(SystemExit, match="off its level"):
        BB.settle(y, -40.0, B.CARD_AGAIN)


PLACE_MIX_SHA = "cddcdce150189b603c4e5204c05df4bfbbae91796240fbce14156f392607e4ab"   # its source at origin/board 8c6a374f


def test_place_mix_is_unchanged():
    """brda-1 (C2) places every card and its Song through `place_mix` as it is: its source is pinned (the next-tracks
    review's amendment 9 c; a real-amp Song's other guitars ride in the backing passed in, never in place_mix)."""
    import inspect

    src = inspect.getsource(BB.place_mix).rstrip("\n")
    assert hashlib.sha256(src.encode()).hexdigest() == PLACE_MIX_SHA


def test_a_different_guitar_changes_the_mix_but_not_the_backing():
    np = pytest.importorskip("numpy")
    y, m, place, backing = _lender_like()
    other = y[::-1].copy()
    got, _ = BB.place_mix(other, place, backing)
    assert BB.mid_sha(got) != BB.mid_sha(m)
    with pytest.raises(SystemExit, match="samples"):
        BB.place_mix(y[:100], place, backing)
    assert np.isfinite(got["L"]).all()


def test_ladder_mix_is_lender_mixs_nog_steps_and_its_check_reads_every_field():
    np = pytest.importorskip("numpy")
    from learn import direct_stems as DS
    from learn import preset_ladder as L

    rng = np.random.default_rng(9)
    n = 48000
    y = rng.standard_normal(n) * 0.05
    tracks = [("01_MadeUpDrums.wav", rng.standard_normal((n, 2)) * 0.1, 2),
              ("02_MadeUpBass.wav", rng.standard_normal((n, 1)) * 0.1, 1)]
    lend = {"lend": 4321, "layout": {"target": [0.1], "others": 0.9}}
    gains = {"gb": 1.5, "ga": -3.0}
    mastered = DS.master_draw(4321)[0]
    m, parts = BB.ladder_mix(y, lend, "made-up-unit", n, tracks, set(), gains, mastered)
    ref = L.assemble(y, np.zeros(n), tracks, set(), lend["layout"], L.backing_rng("made-up-unit"), n)
    want = L.master(L.mixdown(ref, 1.5, -3.0, with_others=False), mastered, DS.master_draw(4321)[1], 48000)
    assert BB.mid_sha(m) == BB.mid_sha(want) and parts["pans"] == ref["pans"]
    build = {"lend": 4321, "exposure": "-3", "pans": parts["pans"], "mastered": mastered, "vocals": False,
             "noG": {"mid_sha256": BB.mid_sha(m)}}
    assert BB.ladder_refusal(build, lend, parts["pans"], mastered, BB.mid_sha(m), False) is None
    assert "lender" in BB.ladder_refusal({**build, "lend": 1}, lend, parts["pans"], mastered, BB.mid_sha(m), False)
    assert "pans" in BB.ladder_refusal(build, lend, {"x": 0.1}, mastered, BB.mid_sha(m), False)
    assert "vocal" in BB.ladder_refusal(build, lend, parts["pans"], mastered, BB.mid_sha(m), True)
    assert "noG mid" in BB.ladder_refusal(build, lend, parts["pans"], mastered, "0" * 64, False)


def test_real_songs_sources_are_written_once_from_real_json():
    r = _real()
    real = {"schema": "board-real-1", "songs": [r], "sources": {r["tag"]: {"path": "made-up/path", "sha256": "a" * 64,
                                                                           "extra": 1}}}
    writes, why = BB.source_writes(real, {})
    assert why is None and writes == {r["tag"]: {"path": "made-up/path", "sha256": "a" * 64}}
    assert BB.source_writes(real, {r["tag"]: {"path": "made-up/path", "sha256": "a" * 64}}) == ({}, None)
    assert "written once" in BB.source_writes(real, {r["tag"]: {"path": "other", "sha256": "a" * 64}})[1]
    assert "no source" in BB.source_writes({"songs": [r], "sources": {}}, {})[1]
    assert BB.source_writes(None, {}) == ({}, None)


def test_the_module_imports_no_numpy_at_import():
    import pathlib
    import subprocess
    import sys

    code = ("import sys; import learn.board_build, learn.board_ceil, learn.board_real, learn.board_loudar, "
            "learn.board_page; print('numpy' in sys.modules)")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True,
                         cwd=pathlib.Path(__file__).resolve().parents[1])
    assert out.stdout.strip() == "False", out.stderr


# --- T3: stage-real (the carrier's checks, place.json) and build-real (the kept cards into songs/) -----------------------

def _identity_measure(monkeypatch):
    from learn import song_bank as SB

    monkeypatch.setattr(SB, "measure", lambda x: x)        # the average-guitar balance is not under test here


def _guitar(np, seed=7):
    rng = np.random.default_rng(seed)
    t = np.arange(B.CARRIER_SAMPLES) / 48000
    return (0.1 * rng.standard_normal(B.CARRIER_SAMPLES) * (1 + 0.8 * np.sin(2 * np.pi * 3 * t))).astype(np.float32)


def test_carrier_checks_pass_a_good_carrier_and_drop_each_failure(monkeypatch):
    np = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    _identity_measure(monkeypatch)

    def checks(car, gin):                              # the real half's form: LOUDAR's guitar sits on its input's time
        return BB.carrier_checks(car, gin, placement="envelope")
    g = _guitar(np)
    car, chk = checks(g, g)
    assert chk["why"] is None and car is not None and len(car) == B.CARRIER_SAMPLES and chk["placement_ms"] == 0.0
    assert min(chk["activity"].values()) >= B.ACTIVE
    bad = g.copy()
    bad[100] = np.nan
    c, k = checks(bad, g)
    assert c is None and k["why"] == "not finite" and k["finite"] is False
    assert checks(np.zeros_like(g), g)[1]["why"] == "silent"
    assert "samples" in checks(g[:-48], g[:-48])[1]["why"]
    quiet = g.copy()
    quiet[12000 + 5 * 48000:] = 0.0
    assert "half B" in checks(quiet, g)[1]["why"]
    late = np.concatenate([np.zeros(480, np.float32), g[:-480]])             # 10 ms late
    c, k = checks(late, g)
    assert c is None and "placed" in k["why"] and abs(k["placement_ms"] - 10.0) <= 1.0


def _staged(tmp_path, monkeypatch, loudar=None):
    """A made-up excerpts.json with one candidate staged and LOUDAR's made-up output beside it."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyloudnorm")
    pytest.importorskip("scipy")
    from learn import board_real as BR

    _identity_measure(monkeypatch)
    monkeypatch.setattr(BB, "disk_guard", lambda: None)    # the machine's free disk is not under test here
    root = tmp_path / "board"
    t = B.tag("made-up-real-song")
    g = _guitar(np)
    ref = (g[BR.LEAD_N:] + 0.02 * np.random.default_rng(9).standard_normal(BR.N)).astype(np.float32)
    ref_sha = BR._save_npy(BR.cand_dir(t, "c1", root) / "ref.npy", ref)
    BR.stage_recipe(t, "c1", B.CARRIER_XLANCE, ref_sha, g, ref, "9" * 64, root)
    d = BR.recipe_dir(t, "c1", B.CARRIER_XLANCE, root)
    y = g if loudar is None else loudar(g)
    np.save(d / "loudar.npy", y.astype(np.float32))
    (d / "loudar.json").write_text(json.dumps({
        "input_sha256": B.file_sha(d / "guitar_in.npy"), "output_sha256": B.file_sha(d / "loudar.npy"),
        "setting": "released", "seed_slot": 0, "seeds": {"run": 1}, "seconds": 1.0, "threads": 4, "device": "cpu",
        "finite": True, "checkpoint": {"name": B.LOUDAR_CHECKPOINT, "sha256": "e" * 64}}))
    ex = {"songs": {t: {"title": "Made-Up Song", "span": [10.0, 40.0], "candidates": [
        {"id": "c1", "rank": 1, "excerpt": [20.0, 30.0], "mono_fold_loss_db": -0.2}]}}}
    BR.excerpts_path(root).write_text(json.dumps(ex))
    return root, t, d


def test_stage_real_writes_the_carrier_and_place_json_once(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    root, t, d = _staged(tmp_path, monkeypatch)
    BB.cmd_stage_real(argparse_ns(data_dir=str(tmp_path)))
    place = json.loads((d / "place.json").read_text())
    assert place["schema"] == B.MODEL_SCHEMAS["real_place"] and place["kind"] == "real" and place["recipe"] == \
        B.CARRIER_XLANCE
    assert place["carrier"]["why"] is None and place["files"]["carrier"] == B.file_sha(d / "carrier.npy")
    assert place["excerpt"] == [20.0, 30.0] and place["mono_fold_loss_db"] == -0.2 and place["lead_in_s"] == 0.25
    assert abs(place["guitar_lufs"] - __import__("learn.song_aug", fromlist=["x"]).lufs(
        np.load(d / "stem.npy").astype(np.float64))) < 1e-9
    assert len(np.load(d / "carrier.npy")) == B.CARRIER_SAMPLES
    sha = B.file_sha(d / "place.json")
    BB.cmd_stage_real(argparse_ns(data_dir=str(tmp_path)))                   # done: kept, never rewritten
    assert B.file_sha(d / "place.json") == sha


def test_a_failing_carrier_drops_only_its_candidate_with_its_numbers(tmp_path, monkeypatch, capsys):
    np = pytest.importorskip("numpy")
    root, t, d = _staged(tmp_path, monkeypatch, loudar=lambda g: np.concatenate([g[:12000 + 5 * 48000],
                                                                                 np.zeros(len(g) - 12000 - 5 * 48000)]))
    BB.cmd_stage_real(argparse_ns(data_dir=str(tmp_path)))                   # no SystemExit: the night goes on
    place = json.loads((d / "place.json").read_text())
    assert "half B" in place["carrier"]["why"] and place["carrier"]["activity"]["B"] < B.ACTIVE
    assert not (d / "carrier.npy").exists() and "carrier" not in place["files"]
    out = capsys.readouterr().out
    assert "DROPPED" in out and "left off the real scope page" in out


def test_stage_real_refuses_a_changed_staged_file(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    root, t, d = _staged(tmp_path, monkeypatch)
    np.save(d / "backing.npy", np.zeros(48000 * 10, np.float32))
    with pytest.raises(SystemExit, match="differ from source.json"):
        BB.cmd_stage_real(argparse_ns(data_dir=str(tmp_path)))


def test_build_real_copies_the_kept_card_new_files_only(tmp_path, monkeypatch):
    pytest.importorskip("numpy")
    from learn import board_real as BR

    root, t, d = _staged(tmp_path, monkeypatch)
    BB.cmd_stage_real(argparse_ns(data_dir=str(tmp_path)))
    sd = B.song_dir(t, root)
    sd.mkdir(parents=True)
    (sd / "source.json").write_text(json.dumps({"path": "made-up-song-1", "sha256": "9" * 64}))
    rv = {"songs": [{"tag": t, "carrier": B.CARRIER_XLANCE, "excerpt": [20.0, 30.0]}],
          "chosen": {t: {"candidate": "c1", "recipe": B.CARRIER_XLANCE}}}
    BR.real_v2_json(root).write_text(json.dumps(rv))
    BB.cmd_build_real(argparse_ns(data_dir=str(tmp_path)))
    for name in BB.REAL_COPY:
        src = (d.parent if name == "ref" else d) / B.SONG_FILES[name]
        assert B.file_sha(sd / B.SONG_FILES[name]) == B.file_sha(src)
    with pytest.raises(SystemExit, match="new files only"):
        BB.cmd_build_real(argparse_ns(data_dir=str(tmp_path)))
    rv["songs"][0]["excerpt"] = [21.0, 31.0]
    with pytest.raises(SystemExit, match="not a passing"):
        BB.build_real_plan(rv, root)


def argparse_ns(**k):
    import argparse

    return argparse.Namespace(**k)
