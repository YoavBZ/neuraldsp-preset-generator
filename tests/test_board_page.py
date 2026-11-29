"""The board's pages and read (`learn/board_page.py`): the regular layout, the clip loader, the seeded key, the leaks,
and the read's refusals and code on a made-up board (no audio is encoded: the mp4 writer is stubbed)."""
import json
import pathlib
import re

import pytest

from learn import board as B
from learn import board_page as P

ITEMS = [{"card": 1, "n": 1, "id": "i1", "letters": {"A": ["one"], "B": ["two"]}, "repeat_of": None},
         {"card": 2, "n": 2, "id": "i2", "letters": {"A": ["one", "two"]}, "repeat_of": None}]


def read_page():
    return P.page_html(P.intro("read", 2), P.cards_html(ITEMS, 2), {"i1-ref": {"u": "clips/i1-ref.mp4"}}, "abcdef012345",
                       ITEMS, P.read_js())


def test_every_card_has_its_own_plays_answers_cant_judge_and_note():
    page, css, js = read_page()
    cards = re.findall(r'<article class="item".*?</article>', page, re.S)
    assert len(cards) == 2
    for c in cards:
        assert 'data-k="ref"' in c and "Song (R)" in c and 'class="stop"' in c
        assert 'data-r="1"' in c and "Can't judge this one" in c and 'class="note"' in c
    assert "<h3>Song 1</h3>" in page and "Record" not in P.cards_html(ITEMS, 2)
    assert "Headphones, please." in page and "What are you listening on?" in page
    assert all(f'data-dev="{v}"' in page for v, _ in P.DEVICES)
    assert "Export" in page


def test_the_player_fetches_clips_with_the_inline_fallback_and_ties_stay():
    js = P.read_js()
    assert "await fetch(c.u)" in js and "b64(c.b)" in js and "decodeAudioData(a, ok, no)" in js
    assert "atob(CLIPS[k])" not in js and "delete r[o]" not in js          # no single-letter-a-rank rule: ties allowed
    assert 'const STORE = "board:"' in js and "ans.device" in js and "a.scope" in js
    sj = P.scope_js()
    assert "await fetch(c.u)" in sj and "const full = !!a.conf;" in sj and "ans.device" in sj


def test_the_artifact_pages_keep_answers_in_the_db():
    pytest.importorskip("numpy")                       # c1a_ear's wrapper imports a numpy module (ear_eat)
    page, css, js = read_page()
    art = P.artifact_html(page, css, js, "Song Tone Check")
    assert 'window.claude.use("db")' in art and "answers/" in art and "<title>Song Tone Check</title>" in art
    assert "finally { stampReady = true; }" in art
    sp, scss, sjs = P.page_html(P.scope_intro(1), P.scope_cards_html([{"id": "s1", "n": 1, "tag": "t", "cls": "clean"}]),
                                {}, "abcdef012345", [{"id": "s1", "n": 1}], P.scope_js())
    sart = P.artifact_html(sp, scss, sjs, "Keep Or Drop", ladder=False)
    assert 'window.claude.use("db")' in sart


def test_the_scope_card_offers_the_five_answers():
    html = P.scope_cards_html([{"id": "s1", "n": 1, "tag": "t", "cls": "clean"}])
    for v, t in P.SCOPE_VERDICTS:
        assert f'data-c="{v}">{t}</button>' in html
    assert "Drop: too heavy or too dense" in html and "Drop: guitar buried" in html and "Drop: processed or broken" in html
    assert "Song (R)" in html and 'class="note"' in html
    assert 'data-k="A"' not in html and "Another tone" not in html and 'data-letters=""' in html   # the Song only


def test_scope_verdicts_refuse_partial_or_unknown_answers():
    items = [{"id": "s1", "tag": "a" * 12}, {"id": "s2", "tag": "b" * 12}]
    got = P.scope_verdicts({"s1": {"conf": "keep"}, "s2": {"conf": "buried", "note": "x"}, "device": "headphones"},
                           items)
    assert got == {"a" * 12: "keep", "b" * 12: "buried"}
    with pytest.raises(SystemExit):
        P.scope_verdicts({"s1": {"conf": "keep"}}, items)
    with pytest.raises(SystemExit):
        P.scope_verdicts({"s1": {"conf": "keep"}, "s2": {"conf": "heavy"}}, items)


def test_the_page_text_leaks_nothing_and_a_leak_is_caught():
    page, _, _ = read_page()
    text = P.text_part(page)
    assert "clips/i1-ref.mp4" not in text and B.leaks(text, set(P.LEAK_WORDS) | {"brd-now", "Demo 07"}) == []
    with pytest.raises(SystemExit):
        P.refuse_leaks(text + " Demo 07", {"Demo 07"})


def song(i, cls, kind="built"):
    return {"tag": B.tag(f"made-up-song-{i}"), "kind": kind, "class": cls, "span": [0.0, 10.0], "excerpt": [0.0, 10.0],
            "carrier": "true-di", "added_in": 1, "status": "open",
            "seen_by": {"models": [], "lender_session": f"made-up-session-{i % 3}", "label_source": "c2 label made-up",
                        "carrier_recipe": "true-di"}}


SONGS = [song(i, "clean" if i < 6 else "crunch") for i in range(12)]


def test_the_key_re_derives_from_the_seed_and_holds_the_repeats_apart():
    pytest.importorskip("numpy")
    same = {SONGS[0]["tag"]: True}
    items = P.order_items(SONGS, B.CEIL, B.NOW, same)
    key = P.key_doc(B.DAY1, B.CEIL, B.NOW, items, "abcdef012345")
    assert P.key_problems(key, SONGS, same) == []
    assert P.key_problems(dict(key, sitting=1), SONGS, same) != []
    assert len(items) == 14 and P.first_hearings(items) == 12
    reps = [it for it in items if it["repeat_of"]]
    assert sorted(it["cls"] for it in reps) == ["clean", "crunch"]
    for it in reps:
        assert it["card"] - it["repeat_of"] >= 4
    one = next(it for it in items if it["tag"] == SONGS[0]["tag"] and not it["repeat_of"])
    assert one["letters"] == {"A": [B.CEIL, B.NOW]}                     # identical clips share a letter
    for it in items:
        if it["tag"] != SONGS[0]["tag"]:
            assert sorted(n for v in it["letters"].values() for n in v) == sorted([B.CEIL, B.NOW])


def made_up_board(tmp_path, monkeypatch, real_seal=False):
    np = pytest.importorskip("numpy")
    root = tmp_path / "board"
    board = {"schema": "board-1", "version": 1, "sealed": True,
             "seeds": {"draw": B.BOARD_SEED, "pages": B.PAGE_SEED, "sim": B.SIM_SEED}, "songs": SONGS}
    root.mkdir()
    B.board_json(root).write_text(json.dumps(board))
    rng = np.random.default_rng(3)
    for s in SONGS:
        d = B.song_dir(s["tag"], root)
        d.mkdir(parents=True)
        np.save(d / "ref.npy", 0.1 * rng.standard_normal(48000 * 2))
    for k, name in enumerate((B.CEIL, B.NOW)):
        B.clips_dir(name, root).mkdir(parents=True)
        for s in SONGS:
            y = 0.1 * rng.standard_normal(48000 * 2) if s is not SONGS[0] else np.zeros(48000 * 2) + 0.05 * np.sin(
                np.arange(48000 * 2) / 7.0)
            np.save(B.clips_dir(name, root) / f"{s['tag']}.npy", y)
        B.entry_json(name, root).write_text(json.dumps({"presets": {s["tag"]: "1" * 64 for s in SONGS}}))
        B.score_json(name, root).write_text(json.dumps({"songs": {s["tag"]: {"j0": 0.5 + k} for s in SONGS}}))

    def fake_mp4(y, out, cache):
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"made-up-clip")
        return B.file_sha(out)
    monkeypatch.setattr(P, "write_mp4", fake_mp4)
    monkeypatch.setattr(B, "verify", lambda root=None: [])
    if not real_seal:
        monkeypatch.setattr(B, "require_seal", lambda *a, **k: None)
        monkeypatch.setattr(B, "require_board_seal", lambda *a, **k: None)
    return root


def answers_file(tmp_path, key, n=None, ceil_first=True, marks=(), skip=()):
    """Ranks for the first n items; `marks`: item ids marked can't-judge; `skip`: item ids left unanswered."""
    ans = {"device": "headphones", "_loader": "files"}
    for it in key["items"][:n]:
        if it["id"] in skip:
            continue
        if it["id"] in marks:
            ans[it["id"]] = {"scope": True}
            continue
        r = {}
        for L, names in it["letters"].items():
            r[L] = 1 if (B.CEIL in names) == ceil_first or len(it["letters"]) == 1 else 2
        ans[it["id"]] = {"rank": r}
    p = tmp_path / f"answers-{n}-{len(marks)}-{len(skip)}.json"
    p.write_text(json.dumps({"build": key["build"], "answers": ans}))
    return p


class A:
    def __init__(self, **k):
        self.__dict__.update(k)


def test_page_then_read_once_refusing_an_unfinished_page(tmp_path, monkeypatch):
    root = made_up_board(tmp_path, monkeypatch)
    data = str(tmp_path)
    P.cmd_page(A(data_dir=data, read=B.DAY1, first=None, second=None))
    key = json.loads(B.key_path(B.DAY1, root).read_text())
    pdir = B.page_dir(B.DAY1, root)
    fmap = json.loads((pdir / "files.json").read_text())
    assert len(fmap["files"]) == sum(len(it["letters"]) + 1 for it in key["items"])
    assert all(rel.startswith("clips/") and rel.endswith(".mp4") for rel in fmap["files"])
    assert "made-up-clip" not in (pdir / "artifact.html").read_text()
    assert '"b": "' in (pdir / "artifact-inline.html").read_text()
    assert B.leaks(P.text_part((pdir / "index.html").read_text()), {B.CEIL, B.NOW, *[s["tag"] for s in SONGS]}) == []
    with pytest.raises(SystemExit):
        P.cmd_page(A(data_dir=data, read=B.DAY1, first=None, second=None))     # built once
    short = answers_file(tmp_path, key, n=6)
    with pytest.raises(SystemExit, match="BRD-void"):
        P.cmd_read(A(data_dir=data, read=B.DAY1, answers=str(short)))
    assert [r["event"] for r in B.read_log(root)] == ["page", "void"]
    full = answers_file(tmp_path, key)
    P.cmd_read(A(data_dir=data, read=B.DAY1, answers=str(full)))
    r = json.loads(B.read_json(B.DAY1, root).read_text())
    assert r["code"] == "BRD-heard" and r["best"] == B.NOW and r["device"] == "headphones" and r["loader"] == "files"
    assert r["rows"]["all"]["cards"] == 11 and r["rows"]["all"]["same_letter"] == 1      # the shared letter is left out
    assert r["rows"]["all"]["j0_mean"] is not None and all(x["same"] for x in r["repeats"] if x["same"] is not None)
    with pytest.raises(SystemExit):
        P.cmd_read(A(data_dir=data, read=B.DAY1, answers=str(full)))     # read once
    assert P.seal_key(B.DAY1) == B.KEY_DAY1_KEY and P.seal_key("made-up-read") == "phase_board_read_made-up-read"


def test_a_page_whose_clip_is_off_the_songs_loudness_stops(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    root = made_up_board(tmp_path, monkeypatch)
    t = SONGS[3]["tag"]
    np.save(B.clips_dir(B.NOW, root) / f"{t}.npy", np.zeros(48000 * 2))        # silent: no loudness to level to
    with pytest.raises(SystemExit):
        P.cmd_page(A(data_dir=str(tmp_path), read=B.DAY1, first=None, second=None))


def test_day_one_is_brd_ceil_over_brd_now_only(tmp_path, monkeypatch):
    made_up_board(tmp_path, monkeypatch)
    with pytest.raises(SystemExit):
        P.cmd_page(A(data_dir=str(tmp_path), read=B.DAY1, first=B.NOW, second=B.CEIL))


def test_day_one_reads_the_boards_first_version_only(tmp_path, monkeypatch):
    root = made_up_board(tmp_path, monkeypatch)
    bd = json.loads(B.board_json(root).read_text())
    B.board_json(root).write_text(json.dumps(dict(bd, version=2)))
    with pytest.raises(SystemExit, match="version 1 only"):
        P.cmd_page(A(data_dir=str(tmp_path), read=B.DAY1, first=None, second=None))
    assert not B.key_path(B.DAY1, root).exists()


def test_scope_page_then_its_verdicts(tmp_path, monkeypatch):
    root = made_up_board(tmp_path, monkeypatch)
    data = str(tmp_path)
    import shutil
    for name in (B.NOW, B.CEIL):
        shutil.rmtree(B.entry_dir(name, root))                  # the Song only: no entry's render is needed
    P.cmd_scope(A(data_dir=data))
    key = json.loads((P.scope_dir(root) / "key.json").read_text())
    assert len(key["items"]) == 12 and "entry" not in key
    page = (P.scope_dir(root) / "page" / "index.html").read_text()
    assert page.count('<article class="item"') == 12 and "Headphones, please." in page
    files = json.loads((P.scope_dir(root) / "page" / "files.json").read_text())["files"]
    assert len(files) == 12 and all(f.endswith("-ref.mp4") for f in files)
    assert [r["read"] for r in B.read_log(root)] == ["scope"]
    ans = {it["id"]: {"conf": "keep" if i % 3 else "buried"} for i, it in enumerate(key["items"])}
    p = tmp_path / "scope-answers.json"
    p.write_text(json.dumps({"build": key["build"], "answers": {**ans, "device": "headphones"}}))
    P.cmd_scope_answers(A(data_dir=data, answers=str(p)))
    v = json.loads((P.scope_dir(root) / "verdicts.json").read_text())
    assert len(v["keep"]) == 8 and len(v["drop"]) == 4 and v["device"] == "headphones"
    with pytest.raises(SystemExit):
        P.cmd_scope_answers(A(data_dir=data, answers=str(p)))


def test_a_cant_judge_mark_is_an_answer_but_never_in_the_share(tmp_path, monkeypatch):
    root = made_up_board(tmp_path, monkeypatch)
    data = str(tmp_path)
    P.cmd_page(A(data_dir=data, read=B.DAY1, first=None, second=None))
    key = json.loads(B.key_path(B.DAY1, root).read_text())
    two = [it["id"] for it in key["items"] if not it["repeat_of"] and it["tag"] != SONGS[0]["tag"]][:2]
    skipped = answers_file(tmp_path, key, skip=two)
    with pytest.raises(SystemExit, match="BRD-void"):                      # 2 unanswered of 12: void
        P.cmd_read(A(data_dir=data, read=B.DAY1, answers=str(skipped)))
    void = B.read_log(root)[-1]
    assert void["event"] == "void" and void["unanswered"] == 2 and void["cant_judge"] == 0 and void["answered"] == 10
    marked = answers_file(tmp_path, key, marks=two)
    P.cmd_read(A(data_dir=data, read=B.DAY1, answers=str(marked)))          # 2 can't-judge of 12: read
    r = json.loads(B.read_json(B.DAY1, root).read_text())
    assert r["answered"] == 12 and r["cant_judge"] == 2 and r["unanswered"] == 0 and r["code"] == "BRD-heard"
    assert r["rows"]["all"]["cards"] == 9                                   # 12 - 2 marks - 1 shared letter
    rows = r["rows"]["by_lender_session"]
    assert sorted(rows) == [f"made-up-session-{k}" for k in range(3)]
    assert sum(x["cards"] + x["same_letter"] for x in rows.values() if x) == 10


def test_lender_rows_split_the_built_songs_by_session():
    pytest.importorskip("numpy")
    board = {"songs": SONGS}
    cards = [{"tag": s["tag"], "kind": "built", "cls": s["class"], "repeat": False, "cant_judge": False,
              "item": {"letters": {"A": (B.CEIL,), "B": (B.NOW,)}},
              "heard": {B.CEIL: {"rank": 1, "close": None}, B.NOW: {"rank": 2, "close": None}}, "j0": None}
             for s in SONGS]
    rows = P.lender_rows(cards, board, B.CEIL, B.NOW)
    assert {k: v["cards"] for k, v in rows.items()} == {f"made-up-session-{k}": 4 for k in range(3)}


def test_the_leak_check_runs_before_anything_is_written(tmp_path):
    pdir = tmp_path / "page"
    with pytest.raises(SystemExit, match="names"):
        P.write_pages(pdir, P.intro("read", 2), P.cards_html(ITEMS, 2), ITEMS, {"i1-ref": None}, P.read_js(), "T",
                      {"Headphones"})
    assert not pdir.exists()


def sealed_made_up_board(tmp_path, monkeypatch, ledger_of):
    """A sealed made-up board with its manifest; origin/board's ledger entry is `ledger_of(root)` (no git)."""
    root = made_up_board(tmp_path, monkeypatch, real_seal=True)
    B.write_manifest(root)
    monkeypatch.setattr(B, "branch_entry", lambda *a, **k: ledger_of(root))
    return root


def board_seal(root, bad=False):
    return {B.KEY_SEAL: {"board_json_sha256": "0" * 64 if bad else B.file_sha(B.board_json(root)),
                         "manifest_sha256": B.file_sha(B.manifest_path(root))}}


@pytest.mark.parametrize("ledger", ["none", "mismatched"])
def test_page_and_alone_refuse_without_the_ledgers_seal(tmp_path, monkeypatch, ledger):
    pick = (lambda root: {}) if ledger == "none" else (lambda root: board_seal(root, bad=True))
    root = sealed_made_up_board(tmp_path, monkeypatch, pick)
    with pytest.raises(SystemExit, match=B.KEY_SEAL):
        P.cmd_page(A(data_dir=str(tmp_path), read=B.DAY1, first=None, second=None))
    assert not B.key_path(B.DAY1, root).exists()
    with pytest.raises(SystemExit, match=B.KEY_SEAL):
        P.cmd_alone(A(data_dir=str(tmp_path), read=B.DAY1))


def test_page_builds_with_the_ledgers_seal(tmp_path, monkeypatch):
    root = sealed_made_up_board(tmp_path, monkeypatch, lambda root: board_seal(root))
    P.cmd_page(A(data_dir=str(tmp_path), read=B.DAY1, first=None, second=None))
    assert B.key_path(B.DAY1, root).exists()


@pytest.mark.parametrize("ledger", ["none", "mismatched"])
def test_a_sealed_boards_render_refuses_without_the_ledgers_seal(tmp_path, monkeypatch, ledger):
    root = made_up_board(tmp_path, monkeypatch, real_seal=True)
    docs = {s["tag"]: B.preset_doc(1, {"made-up/knob": 0.5}) for s in SONGS}
    e, sha = B.write_entry("brd-made-up", docs, "a made-up entry", "f" * 40, "built", True,
                           json.loads(B.board_json(root).read_text()), root)
    B.write_manifest(root)
    seal = {} if ledger == "none" else board_seal(root, bad=True)
    monkeypatch.setattr(B, "branch_entry", lambda *a, **k: {
        **seal, B.entry_key("brd-made-up"): {"presets_sha256": e["presets_sha256"], "sha256": sha}})
    with pytest.raises(SystemExit, match=B.KEY_SEAL):
        B.cmd_render(A(name="brd-made-up", data_dir=str(tmp_path), shard=(0, 1)))
