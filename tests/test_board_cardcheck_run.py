"""cardcheck-1's run (`learn/board_cardcheck_run.py`) on a made-up data root with stub renders and judges: the card
path equals `board.render_real_song`, the Song equals backing plus stem to 1e-6, every card's carrier and stem are the
search's (A9), nothing but the screen reads truth/ or a score (their readers patched to raise), the other fold's leaks
left out (A6 b), the real cards rendered and the page's clips checked; and, read only where the private data is here,
the real selection (zero renders, nothing written). numpy behind importorskip; tags and titles plainly made up."""

import json
import pathlib

import pytest

from learn import board as B
from learn import board_cardcheck as K
from learn import board_cardcheck_run as KR
from learn import board_rebuild as RB

REPO = pathlib.Path(__file__).resolve().parents[1]
N = 96000                                 # 2 s at 48 kHz: the stub clips
BUILT = (  # tag, side, class, root, fold, other fold clean?
    ("a00000000001", "model", "clean", "board", 2, True),
    ("a00000000002", "model", "crunch", "board", 2, True),
    ("a00000000003", "model", "clean", "screen", 0, False),
    ("a00000000004", "rebuild", "clean", "board", 0, True),
    ("a00000000005", "rebuild", "crunch", "screen", 2, True),
    ("a00000000006", "rebuild", "clean", "screen", 2, True),
)
REAL = "b00000000001"
LEAVES = "c00000000001"
PASS = {"why": None, "finite": True, "samples": B.CARRIER_SAMPLES, "activity": {"A": 1.0, "B": 1.0},
        "placement_ms": 0.0}


def _sig(np, seed, amp=0.1):
    rng = np.random.default_rng(seed)
    x = rng.standard_normal(N)
    k = np.ones(9) / 9.0
    return (amp * np.convolve(x, k, mode="same") * (1 + 0.5 * np.sin(np.arange(N) / 900.0))).astype(np.float32)


def _save(np, p, y):
    p.parent.mkdir(parents=True, exist_ok=True)
    np.save(p, np.asarray(y, np.float32))
    return B.file_sha(p)


def _preset(root, name, t, g):
    p = B.preset_path(name, t, root)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(B.preset_bytes(B.preset_doc(0, {"amp/gain": g})).decode())
    return B.file_sha(p)


def stub_render(carrier, doc):
    import numpy as np

    c = np.asarray(carrier, np.float64)[RB.LEAD:RB.LEAD + N]
    g = float(doc["settings"]["amp/gain"])
    return g * c + (g - 0.5) * 0.05 * np.roll(c, 7), 0.0


def stub_judge(ref, y, carrier):
    import numpy as np

    r, x = np.asarray(ref, np.float64), np.asarray(y, np.float64)
    h = len(r) // 2
    return {"A": float(np.mean((r[:h] - x[:h]) ** 2)) + 1e-6, "B": float(np.mean((r[h:] - x[h:]) ** 2)) + 1e-6}


def fake_checks(x, gin):
    import numpy as np

    return np.asarray(x, np.float32), dict(PASS)


@pytest.fixture
def made_up(tmp_path, monkeypatch):
    """A made-up data root: six known-truth built songs on two roots, one real song of version 2 and one not-yet-scoped
    song with X-LANCE and Moises files; brd-rebuild's carriers, plans and entries; a sealed songs.json; stubs for the
    nets, D0's files, the leak rows and the other fold's rebuilds. -> (ctx, ledger, data)."""
    np = pytest.importorskip("numpy")
    from learn import board_real as BR
    from learn import scratch_search as SS

    data = tmp_path / "data"
    broot = data / "board"
    songs, leaks, led = {}, {}, {}
    board = {"schema": "board-1", "version": 2, "songs": [
        {"tag": REAL, "kind": "real", "status": "open", "title": "Made-Up Real", "artist": "Made-Up Artist",
         "part": "solo", "guitar": None, "class": "clean"}]}
    presets = {lab: {n: {} for n in K.PAIR} for lab in K.ROOTS}
    for i, (t, side, cls, lab, fold, clean_other) in enumerate(BUILT):
        root = data / K.ROOTS[lab]
        stem, back = _sig(np, 10 + i), _sig(np, 50 + i, 0.05)
        ref = (stem + back).astype(np.float32)
        ref_sha = _save(np, B.song_dir(t, root) / "ref.npy", ref)
        g_sha = _save(np, B.truth_dir(t, root) / "guitar.npy", stem * (0.9 if side == "model" else 1.1))
        (B.song_dir(t, root) / "place.json").write_text(json.dumps({"files": {"songs/ref": ref_sha,
                                                                              "truth/guitar": g_sha}}))
        wp = KR.window_path(lab, t, data)
        wp.parent.mkdir(parents=True, exist_ok=True)
        np.savez(wp, stem=stem, mix=ref)
        car = np.concatenate([np.zeros(RB.LEAD, np.float32), 0.9 * stem]).astype(np.float32)
        _save(np, KR.rebuild_dir(lab, data) / "carriers" / f"{t}.npy", car)
        cd = KR.rebuild_dir(lab, data) / "carriers.json"
        cdoc = json.loads(cd.read_text()) if cd.exists() else {"songs": {}}
        cdoc["songs"][t] = {"fold": fold, "check": dict(PASS), "carrier_sha256": SS.npy_sha(car)}
        cd.write_text(json.dumps(cdoc))
        pp = KR.rebuild_dir(lab, data) / "plan.json"
        pdoc = json.loads(pp.read_text()) if pp.exists() else {"songs": {}}
        files = {"window.npz": B.file_sha(wp), **({"ref.npy": ref_sha} if lab != "board" else {})}
        pdoc["songs"][t] = {"files": files, "stem_sha256": SS.npy_sha(stem), "carrier": {"sha256": SS.npy_sha(car)}}
        pp.write_text(json.dumps(pdoc))
        presets[lab][B.REBUILD][t] = _preset(root, B.REBUILD, t, 0.55 if side == "rebuild" else 0.75)
        presets[lab][B.MODEL][t] = _preset(root, B.MODEL, t, 0.7 if side == "model" else 0.6)
        leaks[(lab, t)] = [0, 1, 2, 3] if clean_other else [fold]
        songs[t] = {"side": side, "cls": cls, "root": lab, "fold": fold, "ln_b": 0.3 if side == "model" else -0.3,
                    "hearings": [["brdr-1", f"i{i}", 0.0 if side == "model" else 1.0]], "page": True, "flagged": False}
    # the real song of version 2 (sealed song files) and the not-yet-scoped one (staged files)
    stem, back = _sig(np, 90), _sig(np, 91, 0.05)
    ref = (stem + back).astype(np.float32)
    d = B.song_dir(REAL, broot)
    files = {"ref": _save(np, d / "ref.npy", ref), "stem": _save(np, d / "stem.npy", stem),
             "backing": _save(np, d / "backing.npy", (ref - stem).astype(np.float32))}
    (d / "place.json").write_text(json.dumps({"files": files, "candidate": "c1", "recipe": B.CARRIER_XLANCE}))
    cd = BR.cand_dir(LEAVES, "c1", broot)
    lstem, lback = _sig(np, 92), _sig(np, 93, 0.05)
    lref = (lstem + lback).astype(np.float32)
    ref_sha = _save(np, cd / "ref.npy", lref)
    for recipe, s in ((B.CARRIER_XLANCE, lstem), (B.CARRIER_MOISES, (0.95 * lstem).astype(np.float32))):
        f = {"ref": ref_sha, "stem": _save(np, cd / recipe / "stem.npy", s),
             "backing": _save(np, cd / recipe / "backing.npy", (lref - s).astype(np.float32))}
        (cd / recipe / "source.json").write_text(json.dumps({"files": f}))
    for t in (REAL, LEAVES):
        presets["board"][B.MODEL][t] = _preset(broot, B.MODEL, t, 0.65)
    for lab in ("board", "screen"):
        for n in K.PAIR:
            p = B.entry_json(n, data / K.ROOTS[lab])
            p.write_text(json.dumps({"presets": presets[lab][n]}))
    monkeypatch.setattr(K, "NOT_YET_SCOPED", {LEAVES: {"title": "Made-Up Leaves", "candidate": "c1"}})
    monkeypatch.setattr(BR, "real_records", lambda root: {"songs": [
        {"tag": REAL, "title": "Made-Up Real", "artist": "Made-Up Artist", "part": "solo", "guitar": None},
        {"tag": LEAVES, "title": "Made-Up Leaves", "artist": "Made-Up Player", "part": "solo", "guitar": None}]})
    monkeypatch.setattr(KR, "leak_rows", lambda data=None: leaks)
    monkeypatch.setattr(KR, "other_rebuild", lambda ctx, t, lab, fold, wsha: (
        0.8 * np.load(KR.window_path(lab, t, data))["stem"], "e" * 64))
    monkeypatch.setattr(KR, "d0_real_file", lambda ctx, t: (0.8 * np.load(B.song_dir(t, broot) / "stem.npy"), "d" * 64))
    monkeypatch.setattr(KR.R, "net_checked", lambda f, data=None: None)
    monkeypatch.setattr(KR.R, "average_checked", lambda data=None: None)
    sel = {"eligible": {t: s["side"] for t, s in songs.items()}, "cls": {t: s["cls"] for t, s in songs.items()},
           "hearings": {t: 1 for t in songs}, "page": sorted(songs)}
    doc = {"schema": K.SCHEMAS["songs"], "songs": songs, "page": sorted(songs), "excluded": {},
           "limits": K.limits(sel), "counts": {}}
    sp = KR.songs_path(data)
    sp.parent.mkdir(parents=True, exist_ok=True)
    sp.write_text(json.dumps(doc))
    led[K.KEY_SONGS] = {"sha256": B.file_sha(sp)}
    ctx = KR.Ctx(str(data), ledger=led, guard=False, commit="0" * 40, recipe=lambda f, stem: 0.8 * np.asarray(stem),
                 carrier_checks=fake_checks, render=stub_render, judge=stub_judge, load_board=lambda: board,
                 log=lambda *a: None)
    return ctx, led, data


def raisers(m):
    """Patch every truth, score and sealed-clip reader to raise: only the screen may read truth/."""
    def boom(*a, **k):
        raise AssertionError("a truth or score reader ran outside the screen")
    for name in ("truth_dir", "score_json", "song_parts", "judge_truth", "truth_control"):
        m.setattr(B, name, boom)
    m.setattr(KR, "truth_guitar", boom)


def run_to_screen(ctx, led, monkeypatch):
    with monkeypatch.context() as m:
        raisers(m)
        KR.do_rebuild_real(ctx)
        KR.do_cardsets(ctx)
    doc, sha = KR.do_screen(ctx)
    led[K.KEY_SCREEN] = {"sha256": sha}
    return doc


# --- the card --------------------------------------------------------------------------------------------------------------------

def test_the_card_path_equals_render_real_song_on_a_stub_renderer(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    stem, back = _sig(np, 1), _sig(np, 2, 0.05)
    ref = (stem + back).astype(np.float32)
    car = np.concatenate([np.zeros(RB.LEAD, np.float32), 0.9 * stem]).astype(np.float32)
    from learn import song_aug as SA

    lufs = float(SA.lufs(stem.astype(np.float64)))
    board_root = tmp_path / "board"
    d = B.song_dir("made-up-real", board_root)
    files = {n: _save(np, d / f"{n}.npy", y) for n, y in (("ref", ref), ("stem", stem),
                                                            ("backing", (ref - stem).astype(np.float32)),
                                                            ("carrier", car))}
    (d / "place.json").write_text(json.dumps({"kind": "real", "recipe": B.CARRIER_XLANCE, "guitar_lufs": lufs,
                                              "carrier": dict(PASS), "files": files, "candidate": "c1"}))
    croot = tmp_path / "cardset"
    KR.stage_card(croot, "made-up-real", {"kind": "real", "cardset": K.OWN, "recipe": K.RECIPE_XLANCE, "fold": 2,
                                          "guitar_lufs": lufs, "carrier": dict(PASS)},
                  {"ref": ref, "stem": stem, "backing": (ref - stem).astype(np.float32), "carrier": car})
    monkeypatch.setattr(B, "render_preset", stub_render)
    doc = B.preset_doc(0, {"amp/gain": 0.6})
    rec_board = B.render_real_song(B.MODEL, "made-up-real", doc, board_root)
    rec_card = KR.render_card(B.MODEL, "made-up-real", doc, croot)[0]
    for k in (0, 1):
        a = np.load(B.clip_paths(B.MODEL, "made-up-real", board_root)[k])
        b = np.load(B.clip_paths(B.MODEL, "made-up-real", croot)[k])
        assert np.array_equal(a, b)
    for k in ("render_sha256", "gain_db", "levels_lufs", "alone_levels_lufs", "carrier_sha256", "clip_sha256",
              "alone_sha256", "preset_sha256", "guitar_lufs"):
        assert rec_board[k] == rec_card[k], k
    with pytest.raises(SystemExit, match="written once"):
        KR.render_card(B.MODEL, "made-up-real", doc, croot)


def test_the_song_equals_backing_plus_stem_to_1e_6(tmp_path):
    np = pytest.importorskip("numpy")
    stem, back = _sig(np, 3), _sig(np, 4, 0.05)
    ref = (stem + back).astype(np.float32)
    arrays = {"ref": ref, "stem": stem, "backing": (ref - stem).astype(np.float32), "carrier": stem}
    body = KR.stage_card(tmp_path / "set", "made-up-1", {"kind": "built"}, arrays)
    assert body["song_equals_backing_plus_stem_max_abs"] <= 1e-6
    with pytest.raises(SystemExit, match="off the Song"):
        KR.stage_card(tmp_path / "set", "made-up-2", {"kind": "built"}, {**arrays, "backing": back * 1.01})
    with pytest.raises(SystemExit, match="never overwritten"):
        KR.stage_card(tmp_path / "set", "made-up-1", {"kind": "built"}, arrays)


# --- the run ---------------------------------------------------------------------------------------------------------------------

def test_the_run_reads_no_truth_or_score_outside_the_screen_and_stages_every_card(made_up, monkeypatch):
    np = pytest.importorskip("numpy")
    ctx, led, data = made_up
    with monkeypatch.context() as m:
        raisers(m)
        rr, _ = KR.do_rebuild_real(ctx)
        cs, _ = KR.do_cardsets(ctx)
    assert sorted(rr["cards"]) == sorted([f"{LEAVES}/moises", f"{LEAVES}/own", f"{REAL}/own"])
    assert rr["cards"][f"{REAL}/own"]["max_abs_diff_d0"] is not None and rr["cards"][f"{LEAVES}/own"]["d0_file_sha256"] \
        is None
    own = [c for c in cs["cards"] if c.endswith("/own")]
    assert len(own) == 8 and sum(c.endswith("/other") for c in cs["cards"]) == 5
    assert cs["left_out"] == {"a00000000003/other": "fold 2 saw the song's DI or its backing session (A6 b)"}
    for cid, r in cs["cards"].items():
        if not r["passes"]:
            continue
        croot = K.cardset_root(r["cardset"], data)
        parts = KR.card_parts(r["tag"], croot)
        assert float(np.max(np.abs(parts["backing"].astype(np.float64) + parts["stem"] - parts["ref"]))) <= 1e-6
    with pytest.raises(SystemExit, match="written once"):
        KR.do_cardsets(ctx)


def test_a9_every_cards_carrier_and_stem_are_the_ones_the_search_used(made_up, monkeypatch):
    np = pytest.importorskip("numpy")
    from learn import scratch_search as SS

    ctx, led, data = made_up
    KR.do_rebuild_real(ctx)
    KR.do_cardsets(ctx)
    for t, side, cls, lab, fold, _ in BUILT:
        parts = KR.card_parts(t, K.cardset_root(K.OWN, data))
        cars = json.loads((KR.rebuild_dir(lab, data) / "carriers.json").read_text())["songs"][t]
        plan = json.loads((KR.rebuild_dir(lab, data) / "plan.json").read_text())["songs"][t]
        assert SS.npy_sha(parts["carrier"]) == cars["carrier_sha256"] == plan["carrier"]["sha256"]
        assert SS.npy_sha(parts["stem"]) == plan["stem_sha256"] == parts["place"]["a9"]["stem_sha256"]
        assert parts["place"]["fold"] == fold


def test_a9_refuses_a_carrier_or_stem_that_is_not_the_searchs(made_up):
    np = pytest.importorskip("numpy")
    ctx, led, data = made_up
    t, lab = BUILT[0][0], BUILT[0][3]
    p = KR.rebuild_dir(lab, data) / "carriers" / f"{t}.npy"
    np.save(p, np.load(p) * 1.001)
    with pytest.raises(SystemExit, match="A9"):
        KR.built_parts(ctx, t, lab)
    plan = KR.rebuild_dir(lab, data) / "plan.json"
    doc = json.loads(plan.read_text())
    doc["songs"][t]["stem_sha256"] = "0" * 64
    plan.write_text(json.dumps(doc))
    with pytest.raises(SystemExit, match="A9"):
        KR.built_parts(ctx, t, lab)


def test_the_steps_refuse_without_the_selections_seal(made_up):
    pytest.importorskip("numpy")
    ctx, led, data = made_up
    led.pop(K.KEY_SONGS)
    with pytest.raises(SystemExit, match=K.KEY_SONGS):
        KR.do_rebuild_real(ctx)


def test_the_screen_predicts_both_folds_and_render_makes_the_real_cards(made_up, monkeypatch):
    pytest.importorskip("numpy")
    ctx, led, data = made_up
    sc = run_to_screen(ctx, led, monkeypatch)
    assert sc["renders"] == 4 * 6 + 4 * 5 and sc["carrier_pick"]["page"] == K.OWN
    pr = sc["prediction"]
    assert pr["page"]["songs"] == 6 and pr["other_fold"]["songs"] == 5 and pr["other_fold"]["left_out"] == 1
    for k in ("agreement", "a_m", "a_r", "lean"):
        assert pr["page"]["card"][k]["cards"] in (3, 6)
    t = BUILT[0][0]
    assert set(sc["per_song"][t]) == {K.OWN, K.OTHER}
    assert set(sc["per_song"][t][K.OWN]["ln"]) == {"card", "alone_vs_stem", "vs_truth"}
    with monkeypatch.context() as m:
        raisers(m)
        rd, _ = KR.do_render(ctx)
    assert sorted(rd["real"]) == sorted([f"{LEAVES}/moises", f"{LEAVES}/own", f"{REAL}/own"]) and rd["renders"] == 6
    assert len(rd["page_clips_checked"]) == 12
    with pytest.raises(SystemExit, match="written once"):
        KR.do_render(ctx)


def test_render_stops_when_a_page_clip_is_not_the_screens(made_up, monkeypatch):
    np = pytest.importorskip("numpy")
    ctx, led, data = made_up
    run_to_screen(ctx, led, monkeypatch)
    t = BUILT[1][0]
    cp = B.clip_paths(B.MODEL, t, K.cardset_root(K.OWN, data))[0]
    np.save(cp, np.load(cp) * 0.5)
    with pytest.raises(SystemExit, match="not the screen's"):
        KR.do_render(ctx)


def test_render_refuses_before_the_screens_seal(made_up, monkeypatch):
    pytest.importorskip("numpy")
    ctx, led, data = made_up
    run_to_screen(ctx, led, monkeypatch)
    led.pop(K.KEY_SCREEN)
    with pytest.raises(SystemExit, match=K.KEY_SCREEN):
        KR.do_render(ctx)


# --- select ------------------------------------------------------------------------------------------------------------------------

def test_heard_songs_join_the_pages_and_refuse_two_scores():
    item = {"card": 1, "id": "i1", "tag": "made-up-1", "kind": "built", "cls": "clean",
            "letters": {"A": [B.REBUILD], "B": [B.MODEL]}, "repeat_of": None}
    ans = {"i1": {"rank": {"A": 2, "B": 1}}}
    hold = {"beside": {"per_song": {"made-up-1": {"ln_B": 0.4}}}}
    docs = {rid: {"key": {"items": [item]}, "answers": ans, "hold": hold} for rid in K.SOURCE_READS}
    docs["brdr-3"]["key"] = {"items": [], "roots": {}}
    songs, skipped = KR.heard_songs(docs)
    assert songs["made-up-1"]["prefs"] == [0.0, 0.0, 0.0] and songs["made-up-1"]["ln_b"] == 0.4
    assert songs["made-up-1"]["root"] == "board" and [h[0] for h in songs["made-up-1"]["hearings"]] == [
        "brdr-1", "brdr-2", "brdt-1"]
    docs["brdr-2"]["hold"] = {"beside": {"per_song": {"made-up-1": {"ln_B": 0.5}}}}
    with pytest.raises(SystemExit, match="two half-B scores"):
        KR.heard_songs(docs)


def test_the_estimate_counts_the_other_fold_only_where_clean():
    e = KR.estimate(["t1", "t2"], {"t1": 2, "t2": 0}, {"t1": "board", "t2": "screen"},
                    {("board", "t1"): [0, 1, 2, 3], ("screen", "t2"): [0]})
    assert e == {"screen": 12, "screen_own": 8, "screen_other": 4, "other_fold_clean": 1, "other_fold_left_out": 1,
                 "render_real": 14, "total": 26}


def _local_ledger():
    doc = json.loads((REPO / B.LEDGER_PATH).read_text())
    return next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)


@pytest.mark.skipif(not all(B.key_path(r, B.board_root(None)).exists() for r in K.SOURCE_READS),
                    reason="the sealed reads are not here")
def test_the_real_selection_read_only():
    """Read only (zero renders, nothing written): the sealed reads give the review's tally and the declared counts."""
    ctx = KR.Ctx(None, ledger=_local_ledger(), guard=False, log=lambda *a: None)
    before = KR.songs_path(None).exists()
    doc = KR.do_select(ctx, dry=True)
    assert KR.songs_path(None).exists() == before
    c = doc["counts"]
    assert c["truth_model"] == {"clean": 4, "crunch": 6} and c["truth_rebuild"] == {"clean": 16, "crunch": 3}
    assert c["page"] == 20 and KR.count_differences(doc) == []
    for t in ("9ceb85c7c945", "cdd66ea39847", "cfab7fed5df1"):                    # flipped when re-heard on brdt-1
        assert doc["excluded"][t] == "the hearings disagree"
    assert doc["limits"]["clean_truth_model"]["count"] == 4 and doc["limits"]["clean_truth_model"]["flagged"] == 2


def test_source_docs_refuse_a_key_that_is_not_the_seal(tmp_path):
    ctx = KR.Ctx(str(tmp_path), ledger={}, guard=False)
    for rid in K.SOURCE_READS:
        d = B.read_dir(rid, ctx.root)
        d.mkdir(parents=True)
        for f in ("key.json", "read.json", "answers.json", "hold.json"):
            (d / f).write_text("{}")
    with pytest.raises(SystemExit, match="commit and push the seal first"):
        KR.source_docs(ctx)


def test_the_screen_resumes_after_a_crash_with_the_songs_it_finished(made_up, monkeypatch):
    pytest.importorskip("numpy")
    ctx, led, data = made_up
    KR.do_rebuild_real(ctx)
    KR.do_cardsets(ctx)
    real_song = KR.screen_song
    calls = []

    def crash_on_the_third(ctx_, t, which, tg, place_sha=None):
        calls.append(t)
        if t == BUILT[2][0]:
            raise RuntimeError("a made-up crash")
        return real_song(ctx_, t, which, tg, place_sha)
    monkeypatch.setattr(KR, "screen_song", crash_on_the_third)
    with pytest.raises(RuntimeError):
        KR.do_screen(ctx)
    monkeypatch.setattr(KR, "screen_song", real_song)
    doc, _ = KR.do_screen(ctx)
    assert doc["resumed"] == [BUILT[0][0], BUILT[1][0]] and doc["renders"] == 4 * 4 + 4 * 3
    assert KR.screen_song_path(BUILT[0][0], data).exists()


def test_the_screen_refuses_a_place_json_cardsets_did_not_pin(made_up, monkeypatch):
    pytest.importorskip("numpy")
    ctx, led, data = made_up
    KR.do_rebuild_real(ctx)
    KR.do_cardsets(ctx)
    pp = B.song_dir(BUILT[0][0], K.cardset_root(K.OWN, data)) / "place.json"
    pp.write_text(pp.read_text() + " ")
    with pytest.raises(SystemExit, match="cardsets.json pinned"):
        KR.do_screen(ctx)


def test_the_prediction_lines_are_aggregate_with_the_balanced_lean(made_up, monkeypatch):
    pytest.importorskip("numpy")
    ctx, led, data = made_up
    sc = run_to_screen(ctx, led, monkeypatch)
    lines = KR.prediction_lines(sc["prediction"])
    assert lines[0].startswith("page (6 songs)") and any("side-balanced" in ln for ln in lines)
    assert not any(t in ln for ln in lines for t, *_ in BUILT)                     # never per song
