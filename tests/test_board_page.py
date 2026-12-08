"""The board's pages and read (`learn/board_page.py`): the regular layout, the clip loader, the seeded key, the leaks,
and the read's refusals and code on a made-up board (no audio is encoded: the mp4 writer is stubbed)."""
import json
import math
import pathlib
import re

import pytest

from learn import board as B
from learn import board_page as P
from learn import board_rebuild as RB
from learn import board_search as S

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


# --- T3: the page refusals, the real scope page, page model-1 and its read (BRDM_TABLE) ---------------------------------

def test_page_refusal_day_one_and_model_one():
    assert P.page_refusal(B.DAY1, B.CEIL, B.NOW, 1, None) is None
    assert "version 1 only" in P.page_refusal(B.DAY1, B.CEIL, B.NOW, 2, None)
    assert "day one reads" in P.page_refusal(B.DAY1, B.NOW, B.CEIL, 1, None)
    assert P.page_refusal(B.READ_MODEL, B.MODEL, B.NOW, 2, "BRD-heard") is None
    for code in ("BRD-void", "BRD-not-heard", "BRD-inverted", None):
        assert "not BRD-heard" in P.page_refusal(B.READ_MODEL, B.MODEL, B.NOW, 2, code)
        assert "not BRD-heard" in P.page_refusal("made-up-read", "brd-made-up", B.NOW, 2, code)   # any later read
    assert "version 2" in P.page_refusal(B.READ_MODEL, B.MODEL, B.NOW, 1, "BRD-heard")
    assert "reads brd-model over brd-now" in P.page_refusal(B.READ_MODEL, B.NOW, B.MODEL, 2, "BRD-heard")
    assert P.page_refusal(B.READ_MODEL, B.MODEL, B.MODEL, 2, "BRD-heard") == "a read is two entries"
    assert P.read_table(B.DAY1, B.CEIL, B.NOW) is B.BRD_TABLE
    assert P.read_table(B.READ_MODEL, B.MODEL, B.NOW) is B.BRDM_TABLE and P.read_table("x", "brd-x", B.NOW) is None
    assert P.void_code(B.BRDM_TABLE) == "BRDM-void" and P.void_code(B.BRD_TABLE) == "BRD-void" and P.void_code(None) == "void"


REAL_ITEMS = [{"id": "r1", "n": 1, "tag": "a" * 12, "candidate": "c1", "title": "Made-Up Song", "artist": "Made-Up Band",
               "part": "outro solo 1", "guitar": "Made-Up Player", "cls": "crunch"},
              {"id": "r2", "n": 2, "tag": "b" * 12, "candidate": "c2", "title": "Other Made-Up Song",
               "artist": "Made-Up Band", "part": "solo", "guitar": None, "cls": "clean"}]


def test_the_real_scope_card_names_the_part_and_offers_the_six_answers_in_plain_words():
    html = P.scope_cards_html(REAL_ITEMS, B.REAL_SCOPE_ANSWERS, P.real_heading)
    for v, t in B.REAL_SCOPE_ANSWERS:
        assert html.count(f'data-c="{v}">{t}</button>') == 2
    assert len(B.REAL_SCOPE_ANSWERS) == 6
    assert "<h3>Song 1: Made-Up Song</h3>" in html and "outro solo 1, played by Made-Up Player" in html
    assert "Made-Up Band: solo</p>" in html and 'data-k="A"' not in html          # the Song only
    intro = P.scope_real_intro(2)
    assert "processed" not in (html + intro).lower() and "broken" not in (html + intro).lower()
    for words in ("singing in it", "guitar buried", "another lead guitar", "too heavy or too dense", "Not sure"):
        assert words in intro
    page, _, _ = P.page_html(intro, html, {}, "abcdef012345", REAL_ITEMS, P.scope_js())
    text = P.text_part(page)
    assert B.leaks(text, set(P.LEAK_WORDS) | {"a" * 12, "b" * 12, B.MODEL, B.NOW}) == []   # titles shown, tags not


def test_real_scope_items_skip_a_failing_carrier_and_report_a_song_left_off():
    ex = {"songs": {"a" * 12: {"candidates": [{"id": "c1", "rank": 1, "excerpt": [1.0, 11.0]},
                                              {"id": "c2", "rank": 3, "excerpt": [12.0, 22.0]}]},
                    "b" * 12: {"candidates": [{"id": "c1", "rank": 1, "excerpt": [5.0, 15.0]}]}}}
    songs = {"a" * 12: {"title": "Made-Up Song", "artist": "Made-Up Band", "part": "solo", "guitar": None,
                        "class": "crunch"},
             "b" * 12: {"title": "Other Made-Up Song", "artist": "Made-Up Band", "part": "solo", "guitar": None,
                        "class": "clean"}}
    items, off = P.real_scope_items(ex, songs, {("a" * 12, "c1"): True, ("a" * 12, "c2"): False,
                                                ("b" * 12, "c1"): False})
    assert [(i["tag"][0], i["candidate"]) for i in items] == [("a", "c1")] and list(off) == ["b" * 12]


def real_scope_board(tmp_path, monkeypatch):
    """made_up_board plus two made-up real songs pending in real.json, their excerpts staged with passing carriers
    (song 2's second candidate fails its carrier)."""
    np = pytest.importorskip("numpy")
    from learn import board_real as BR

    root = made_up_board(tmp_path, monkeypatch)
    rng = np.random.default_rng(13)
    recs = []
    for i, (title, cls) in enumerate((("Made-Up Song", "crunch"), ("Other Made-Up Song", "clean"))):
        r = {"tag": B.tag(B.real_key("Made-Up Band", title, "solo")), "kind": "real", "title": title,
             "artist": "Made-Up Band", "part": "solo", "leads": 1, "guitar": None, "class": cls, "span": [10.0, 40.0],
             "excerpt": [20.0, 30.0], "carrier": None, "added_in": 1, "status": "open",
             "seen_by": {"models": [], "lender_session": None, "label_source": None, "carrier_recipe": None}}
        recs.append(r)
    B.real_json(root).write_text(json.dumps({"songs": recs, "sources": {r["tag"]: {"path": "made-up-song", "sha256":
                                                                                   "9" * 64} for r in recs}}))
    ex = {"songs": {}}
    for i, r in enumerate(recs):
        cands = [{"id": "c1", "rank": 1, "excerpt": [12.0, 22.0]}, {"id": "c2", "rank": 2, "excerpt": [25.0, 35.0]}]
        ex["songs"][r["tag"]] = {"span": r["span"], "candidates": cands}
        for c in cands:
            ref = (0.1 * rng.standard_normal(BR.N)).astype(np.float32)
            sha = BR._save_npy(BR.cand_dir(r["tag"], c["id"], root) / "ref.npy", ref)
            BR.stage_recipe(r["tag"], c["id"], B.CARRIER_XLANCE, sha, np.zeros(B.CARRIER_SAMPLES, np.float32) + 0.01,
                            ref, "9" * 64, root)
            why = "half B under 0.8 active" if (i, c["id"]) == (1, "c2") else None
            (BR.recipe_dir(r["tag"], c["id"], B.CARRIER_XLANCE, root) / "place.json").write_text(
                json.dumps({"carrier": {"why": why}, "recipe": B.CARRIER_XLANCE}))
    BR.excerpts_path(root).write_text(json.dumps(ex))
    return root, recs


def test_the_real_scope_page_then_its_verdicts_then_the_final_records(tmp_path, monkeypatch):
    from learn import board_real as BR

    root, recs = real_scope_board(tmp_path, monkeypatch)
    data = str(tmp_path)
    P.cmd_scope(A(data_dir=data, real=True))
    d = P.scope_v2_dir(root)
    key = json.loads((d / "key.json").read_text())
    assert key["kind"] == "real" and len(key["items"]) == 3 and key["left_off"] == {}
    assert key["excerpts_sha256"] == B.file_sha(BR.excerpts_path(root)) and key["answers"] == \
        [v for v, _ in B.REAL_SCOPE_ANSWERS]
    page = (d / "page" / "index.html").read_text()
    assert page.count('<article class="item"') == 3 and "Keep or drop: the real songs" in page
    assert "Made-Up Song" in page and B.leaks(P.text_part(page), {r["tag"] for r in recs}) == []
    assert not (P.scope_dir(root) / "key.json").exists() and B.read_log(root) == []     # day one's scope untouched
    with pytest.raises(SystemExit, match="exists"):
        P.cmd_scope(A(data_dir=data, real=True))
    t0, t1 = recs[0]["tag"], recs[1]["tag"]
    want = {f"{t0}/c1": "singing", f"{t0}/c2": "keep", f"{t1}/c1": "buried"}
    ans = {it["id"]: {"conf": want[f"{it['tag']}/{it['candidate']}"]} for it in key["items"]}
    for it in key["items"]:
        if (it["tag"], it["candidate"]) in ((t0, "c2"), (t1, "c1")):
            ans[it["id"]]["note"] = f"a made-up note on {it['candidate']}"
    p = tmp_path / "real-scope-answers.json"
    p.write_text(json.dumps({"build": key["build"], "answers": {**ans, "device": "headphones"}}))
    P.cmd_scope_answers(A(data_dir=data, answers=str(p), real=True))
    v = json.loads((d / "verdicts.json").read_text())
    assert v["verdicts"] == want and v["keep"] == [f"{t0}/c2"] and v["excerpts_sha256"] == key["excerpts_sha256"]
    with pytest.raises(SystemExit):
        P.cmd_scope_answers(A(data_dir=data, answers=str(p), real=True))
    BR.cmd_final(A(data_dir=data, answers=str(d / "verdicts.json")))
    rv = json.loads(BR.real_v2_json(root).read_text())
    assert rv["chosen"] == {t0: {"candidate": "c2", "recipe": B.CARRIER_XLANCE}} and list(rv["left_out"]) == [t1]
    s = rv["songs"][0]
    assert s["excerpt"] == [25.0, 35.0] and s["span"] == [10.0, 40.0] and s["carrier"] == B.CARRIER_XLANCE
    assert s["seen_by"]["carrier_recipe"] == B.CARRIER_XLANCE and B.song_refusal(s) is None
    assert s["scope_notes"] == {"c2": "a made-up note on c2"}                    # the listener's note, in the record
    assert rv["scope_notes"] == {t0: {"c2": "a made-up note on c2"}, t1: {"c1": "a made-up note on c1"}}
    with pytest.raises(SystemExit, match="written once"):
        BR.cmd_final(A(data_dir=data, answers=str(d / "verdicts.json")))


def test_the_real_scope_page_needs_the_excerpts_seal(tmp_path, monkeypatch):
    from learn import board_real as BR

    root, _ = real_scope_board(tmp_path, monkeypatch)
    monkeypatch.setattr(B, "branch_entry", lambda *a, **k: {})
    monkeypatch.setattr(B, "require_seal", lambda key, path, field="sha256", entry=None: (_ for _ in ()).throw(
        SystemExit(B.seal_refusal({}, key, B.file_sha(path), field))))
    with pytest.raises(SystemExit, match=B.KEY_REAL_EXCERPTS):
        P.cmd_scope(A(data_dir=str(tmp_path), real=True))
    assert not (P.scope_v2_dir(root) / "key.json").exists() and BR.excerpts_path(root).exists()


REAL4 = [{"tag": B.tag(B.real_key("Made-Up Band", f"Made-Up Real {i}", "solo")), "kind": "real",
          "title": f"Made-Up Real {i}", "artist": f"Made-Up Band {i % 2}", "part": "solo", "leads": 1, "guitar": None,
          "class": "clean" if i % 2 else "crunch", "span": [10.0, 40.0], "excerpt": [12.0, 22.0],
          "carrier": B.CARRIER_XLANCE if i < 3 else B.CARRIER_MOISES, "added_in": 2, "status": "open",
          "seen_by": {"models": [], "lender_session": None, "label_source": None,
                      "carrier_recipe": B.CARRIER_XLANCE if i < 3 else B.CARRIER_MOISES}} for i in range(4)]
BUILT12 = [dict(song(i, "clean" if i < 6 else "crunch")) for i in range(12)]


def model_board(tmp_path, monkeypatch, day1="BRD-heard", version=2):
    """A made-up sealed board version 2 (12 built, 4 real), brd-model's and brd-now's clips (all different), day one's
    read.json; the mp4 writer and the seals stubbed."""
    np = pytest.importorskip("numpy")
    root = tmp_path / "board"
    songs = BUILT12 + [dict(s, added_in=min(s["added_in"], version)) for s in REAL4]
    root.mkdir()
    B.board_json(root).write_text(json.dumps({"schema": "board-1", "version": version, "sealed": True, "seeds": {
        "draw": B.BOARD_SEED, "pages": B.PAGE_SEED, "sim": B.SIM_SEED}, "songs": songs}))
    rng = np.random.default_rng(17)
    for s in songs:
        d = B.song_dir(s["tag"], root)
        d.mkdir(parents=True)
        np.save(d / "ref.npy", 0.1 * rng.standard_normal(48000 * 2))
    for k, name in enumerate(B.MODEL_PAIR):
        B.clips_dir(name, root).mkdir(parents=True)
        for s in songs:
            np.save(B.clips_dir(name, root) / f"{s['tag']}.npy", 0.1 * rng.standard_normal(48000 * 2))
        B.entry_json(name, root).write_text(json.dumps({"presets": {s["tag"]: "1" * 64 for s in songs}}))
        B.score_json(name, root).write_text(json.dumps({"songs": {s["tag"]: {"j0": 0.8 + 0.2 * k} for s in BUILT12}}))
    if day1:
        B.read_dir(B.DAY1, root).mkdir(parents=True)
        B.read_json(B.DAY1, root).write_text(json.dumps({"code": day1}))

    def fake_mp4(y, out, cache):
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"made-up-clip")
        return B.file_sha(out)
    monkeypatch.setattr(P, "write_mp4", fake_mp4)
    monkeypatch.setattr(B, "verify", lambda root=None: [])
    monkeypatch.setattr(B, "require_seal", lambda *a, **k: None)
    monkeypatch.setattr(B, "require_board_seal", lambda *a, **k: None)
    return root


def model_answers(tmp_path, key, built, real, n=None):
    """built, real: 'above' (brd-model ranked 1), 'below', 'tie', 'cant' (marked can't-judge), or a list cycled per
    song (first hearings and repeats alike); n: answer only the first n items."""
    ans = {"device": "headphones"}
    seen = {"built": 0, "real": 0}
    for it in key["items"][:n]:
        how = built if it["kind"] == "built" else real
        if isinstance(how, list):
            how = how[seen[it["kind"]] % len(how)]
        seen[it["kind"]] += 1
        if how == "cant":
            ans[it["id"]] = {"scope": True}
            continue
        r = {}
        for L, names in it["letters"].items():
            mine = B.MODEL in names
            r[L] = 1 if how == "tie" or (how == "above") == mine else 2
        ans[it["id"]] = {"rank": r}
    p = tmp_path / f"model-answers-{len(list(tmp_path.iterdir()))}.json"
    p.write_text(json.dumps({"build": key["build"], "answers": ans}))
    return p


def test_model_one_plays_built_and_real_songs_with_two_repeats_and_names_nothing(tmp_path, monkeypatch):
    root = model_board(tmp_path, monkeypatch)
    P.cmd_page(A(data_dir=str(tmp_path), read=B.READ_MODEL, first=None, second=None))
    key = json.loads(B.key_path(B.READ_MODEL, root).read_text())
    assert (key["first"], key["second"], key["letters"]) == (B.MODEL, B.NOW, 2)
    assert len(key["items"]) == 18 and P.first_hearings(key["items"]) == 16
    assert {it["kind"] for it in key["items"]} == {"built", "real"}
    assert sorted(it["cls"] for it in key["items"] if it["repeat_of"]) == ["clean", "crunch"]
    assert all(it.get("artist") for it in key["items"] if it["kind"] == "real")
    assert P.key_problems(key, [s for s in BUILT12 + REAL4], {s["tag"]: False for s in BUILT12 + REAL4}) == []
    text = P.text_part((B.page_dir(B.READ_MODEL, root) / "index.html").read_text())
    assert B.leaks(text, {B.MODEL, B.NOW, *[s["tag"] for s in BUILT12 + REAL4],
                          *[s["title"] for s in REAL4]}) == []
    assert B.read_log(root)[-1]["read"] == B.READ_MODEL and B.read_log(root)[-1]["event"] == "page"


@pytest.mark.parametrize("day1,version,match", [("BRD-not-heard", 2, "not BRD-heard"), (None, 2, "not read yet"),
                                                ("BRD-heard", 1, "version 2")])
def test_model_one_is_refused_before_brd_heard_or_on_version_one(tmp_path, monkeypatch, day1, version, match):
    root = model_board(tmp_path, monkeypatch, day1=day1, version=version)
    with pytest.raises(SystemExit, match=match):
        P.cmd_page(A(data_dir=str(tmp_path), read=B.READ_MODEL, first=None, second=None))
    assert not B.key_path(B.READ_MODEL, root).exists()


@pytest.mark.parametrize("built,real,code", [
    ("above", "above", "BRDM-above"), ("above", "below", "BRDM-split"), ("below", "above", "BRDM-split"),
    (["above", "below"], "tie", "BRDM-unknown"), ("below", "below", "BRDM-below")])
def test_model_one_reaches_each_brdm_cell(tmp_path, monkeypatch, capsys, built, real, code):
    root = model_board(tmp_path, monkeypatch)
    data = str(tmp_path)
    P.cmd_page(A(data_dir=data, read=B.READ_MODEL, first=None, second=None))
    key = json.loads(B.key_path(B.READ_MODEL, root).read_text())
    p = model_answers(tmp_path, key, built, real)
    P.cmd_read(A(data_dir=data, read=B.READ_MODEL, answers=str(p), sim_draws=0))
    r = json.loads(B.read_json(B.READ_MODEL, root).read_text())
    cell = B.coded_cell(B.MODEL, B.NOW, code)
    assert r["code"] == code and r["best"] == cell["best"] and r["then"] == cell["then"]
    assert r["rows"]["real"]["cards"] == 4 and r["rows"]["built"]["cards"] == 12
    assert set(r["rows"]["real_by_recipe"]) == {B.CARRIER_XLANCE, B.CARRIER_MOISES}
    assert r["d5_note"]["changes_no_cell"] and r["real_confounds"] == list(B.REAL_CONFOUNDS) and "page2" in r
    assert r["rows"]["by_lender_session"] and B.read_log(root)[-1]["code"] == code
    assert B.current_best([x for x in B.read_log(root) if x["event"] == "read"], {B.NOW, B.MODEL}) == cell["best"]
    with pytest.raises(SystemExit):
        P.cmd_read(A(data_dir=data, read=B.READ_MODEL, answers=str(p), sim_draws=0))          # read once
    capsys.readouterr()
    P.cmd_outcome(A(data_dir=data, read=B.READ_MODEL))
    out = capsys.readouterr().out
    assert out.startswith(code) and "D5 note" in out and "page-2 trigger" in out and "confounds" in out
    assert f"{B.KEY_READ_MODEL_OUT}: " in out and B.file_sha(B.read_json(B.READ_MODEL, root)) in out
    assert all(f"{i}. " in out for i in range(1, len(B.REAL_CONFOUNDS) + 1))


def test_model_one_under_85_percent_answered_is_brdm_void_and_not_read(tmp_path, monkeypatch):
    root = model_board(tmp_path, monkeypatch)
    data = str(tmp_path)
    P.cmd_page(A(data_dir=data, read=B.READ_MODEL, first=None, second=None))
    key = json.loads(B.key_path(B.READ_MODEL, root).read_text())
    short = model_answers(tmp_path, key, "above", "above", n=8)
    with pytest.raises(SystemExit, match="BRDM-void"):
        P.cmd_read(A(data_dir=data, read=B.READ_MODEL, answers=str(short), sim_draws=0))
    assert B.read_log(root)[-1]["event"] == "void" and not B.read_json(B.READ_MODEL, root).exists()
    full = model_answers(tmp_path, key, "above", "above")
    P.cmd_read(A(data_dir=data, read=B.READ_MODEL, answers=str(full), sim_draws=0))
    assert json.loads(B.read_json(B.READ_MODEL, root).read_text())["code"] == "BRDM-above"


# --- the model-1 audit's corrections through the read (2026-11-30) ---------------------------------------------------------

def test_model_one_with_every_real_card_cant_judge_counts_them_and_fires_page_two(tmp_path, monkeypatch, capsys):
    root = model_board(tmp_path, monkeypatch)
    data = str(tmp_path)
    P.cmd_page(A(data_dir=data, read=B.READ_MODEL, first=None, second=None))
    key = json.loads(B.key_path(B.READ_MODEL, root).read_text())
    P.cmd_read(A(data_dir=data, read=B.READ_MODEL, answers=str(model_answers(tmp_path, key, "above", "cant")),
                 sim_draws=0))
    r = json.loads(B.read_json(B.READ_MODEL, root).read_text())
    assert r["code"] == "BRDM-above" and r["rows"]["real"] is None and r["cant_judge"] == 4
    assert r["real_cards"]["on_page"] == 4 and r["real_cards"]["judged"] == 0
    assert r["state"]["real"] == B.NOT_KNOWN and r["page2"]["trigger"]
    assert r["d5_note"]["real_on_page"] and r["d5_note"]["home_ground"]["n_real"] == 4
    assert r["real_confounds"] == list(B.REAL_CONFOUNDS)                        # real cards were shown
    capsys.readouterr()
    P.cmd_outcome(A(data_dir=data, read=B.READ_MODEL))
    out = capsys.readouterr().out
    assert "real songs on the page: 4 real songs on the page, all can't-judge" in out
    assert "page-2 trigger: YES" in out and "confounds" in out and "no real songs" not in out


MODEL1_ROOT = B.board_root(None)


@pytest.mark.skipif(not (B.read_json(B.READ_MODEL, MODEL1_ROOT).exists() and B.key_path(B.READ_MODEL, MODEL1_ROOT).exists()
                         and B.answers_path(B.READ_MODEL, MODEL1_ROOT).exists()), reason="model-1's read is not here")
def test_model_ones_stored_read_recomputes_apart_from_the_three_corrected_fields():
    """Read only: model-1's sealed read.json recomputed from its key, answers and both entries' scores. Every field
    entry_outcome writes is the sealed one except the three the audit corrected (the real state, the page-2 trigger,
    the D5 note's real case and home-ground chance) and the new real_cards count. The stored file is not rewritten."""
    pytest.importorskip("numpy")
    from learn import ear_eat as EE

    root = MODEL1_ROOT
    key = json.loads(B.key_path(B.READ_MODEL, root).read_text())
    stored = json.loads(B.read_json(B.READ_MODEL, root).read_text())
    ex = EE.stored_answers(B.answers_path(B.READ_MODEL, root).read_text())
    board = json.loads(B.board_json(root).read_text())
    recipes = {s["tag"]: (s.get("seen_by") or {}).get("carrier_recipe") for s in board["songs"] if s["kind"] == "real"}
    cards = P.read_cards(key, ex["answers"], P.j0_of(key, root), recipes)
    out = json.loads(json.dumps(B.entry_outcome(cards, P.first_hearings(key["items"]), key["first"], key["second"],
                                                B.BRDM_TABLE), default=str))
    for k in ("code", "then", "best", "answered", "min_read", "first_hearings", "cant_judge", "unanswered", "report"):
        assert out[k] == stored[k], k
    assert out["rows"] == {k: v for k, v in stored["rows"].items() if k != "by_lender_session"}
    assert {k: v for k, v in out["state"].items() if k != "real"} == {
        k: v for k, v in stored["state"].items() if k != "real"}
    fixed = ("real_on_page", "real_case", "says", "home_ground", "real_cards")
    assert {k: v for k, v in out["d5_note"].items() if k not in fixed} == {
        k: v for k, v in stored["d5_note"].items() if k not in fixed}
    # the corrections (the audit's numbers)
    assert stored["state"]["real"] == B.NO_REAL and out["state"]["real"] == B.NOT_KNOWN
    assert out["real_cards"] == {"on_page": 5, "judged": 0, "cant_judge": 5, "unanswered": 0,
                                 "label": "5 real songs on the page, all can't-judge"}
    assert not stored["page2"]["trigger"] and out["page2"]["trigger"]
    assert out["page2"]["records"] == "real-path check to be re-planned"
    d5 = out["d5_note"]
    assert d5["real_on_page"] and not stored["d5_note"]["real_on_page"]
    assert abs(stored["d5_note"]["home_ground"]["chance"] - 0.858) <= 0.001 and d5["home_ground"]["n_real"] == 5
    assert abs(d5["home_ground"]["chance"] - 0.602) <= 0.001
    assert abs(d5["home_ground"]["chance_by_real_tie"]["0.5"] - 0.728) <= 0.001


# --- T4: page brds-1, the hold, and its read (BRDS_TABLE) ----------------------------------------------------------------

SEARCH_FB = BUILT12[2]["tag"]                     # the made-up song brd-search fell back on (brd-model's preset)


def search_board(tmp_path, monkeypatch, factor=0.9, sealed=True, model1="BRDM-above", fallback=True):
    """A made-up sealed board version 2 (12 built, 4 real), brd-search's and brd-model's clips and score.json (brd-search's
    J0 `factor` times brd-model's on both halves), entry.json for both (brd-search's sealed on the made-up origin/board
    when `sealed`, with one fallback song whose clip differs from brd-model's by a sample), day one's and model-1's
    read.json, the screen's read; the mp4 writer and the board's seals stubbed."""
    np = pytest.importorskip("numpy")
    root = tmp_path / "board"
    songs = BUILT12 + REAL4
    root.mkdir()
    B.board_json(root).write_text(json.dumps({"schema": "board-1", "version": 2, "sealed": True, "seeds": {
        "draw": B.BOARD_SEED, "pages": B.PAGE_SEED, "sim": B.SIM_SEED}, "songs": songs}))
    rng = np.random.default_rng(29)
    for s in songs:
        d = B.song_dir(s["tag"], root)
        d.mkdir(parents=True)
        np.save(d / "ref.npy", 0.1 * rng.standard_normal(48000 * 2))
    clips = {}
    for name in S.SEARCH_PAIR:
        B.clips_dir(name, root).mkdir(parents=True)
        for s in songs:
            y = 0.1 * rng.standard_normal(48000 * 2)
            if name == B.MODEL and fallback and s["tag"] == SEARCH_FB:
                y = clips[s["tag"]].copy()
                y[100] += 1e-6                                                     # the same preset, a sample apart
            clips.setdefault(s["tag"], y)
            np.save(B.clips_dir(name, root) / f"{s['tag']}.npy", y)
        presets = {s["tag"]: ("2" if name == S.SEARCH else "1") * 64 for s in songs}
        doc = {"name": name, "presets": presets, "presets_sha256": B.presets_sha(presets)}
        if name == S.SEARCH and fallback:
            doc["fallbacks"] = {SEARCH_FB: S.fallback_record(S.FALLBACK_REASONS[1], "1" * 64)}
        B.entry_json(name, root).write_text(json.dumps(doc))
        f = factor if name == S.SEARCH else 1.0
        B.score_json(name, root).write_text(json.dumps({"songs": {s["tag"]: {
            "j0": f * (1.0 + 0.01 * i), "j0_by_half": {"A": f * (1.0 + 0.01 * i), "B": f * (1.1 + 0.01 * i)}}
            for i, s in enumerate(BUILT12)}}))
    for rid, code in ((B.DAY1, "BRD-heard"), (B.READ_MODEL, model1)):
        B.read_dir(rid, root).mkdir(parents=True)
        B.read_json(rid, root).write_text(json.dumps({"code": code}))
    screen = S.screen_root(str(tmp_path)).joinpath(*P.SCREEN_READ)
    screen.parent.mkdir(parents=True)
    row = {"rho_own": {"mean": 0.21, "lo90": 0.12, "hi90": 0.30, "songs": 20},
           "d": {"mean": 0.08, "lo90": 0.02, "hi90": 0.14, "songs": 20}, "reads_song": True}
    screen.write_text(json.dumps({"code": "BRDS-screen-pass", "rows": {S.PRIMARY: row, S.OOF_ROW: dict(
        row, reads_song=False)}}))

    def fake_mp4(y, out, cache):
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"made-up-clip")
        return B.file_sha(out)
    monkeypatch.setattr(P, "write_mp4", fake_mp4)
    monkeypatch.setattr(B, "verify", lambda root=None: [])
    monkeypatch.setattr(B, "require_seal", lambda *a, **k: None)
    monkeypatch.setattr(B, "require_board_seal", lambda *a, **k: None)

    def ledger(*a, **k):
        if not sealed:
            return {}
        e = json.loads(B.entry_json(S.SEARCH, root).read_text())
        return {B.entry_key(S.SEARCH): {"presets_sha256": e["presets_sha256"],
                                        "sha256": B.file_sha(B.entry_json(S.SEARCH, root))}}
    monkeypatch.setattr(B, "branch_entry", ledger)
    return root


def search_answers(tmp_path, key, how="above", n=None, marks=()):
    """how: 'above' (brd-search ranked 1), 'below', or a list cycled per item; a one-letter card ranks its letter 1;
    marks: item ids marked can't-judge; n: answer only the first n items."""
    ans = {"device": "headphones"}
    for i, it in enumerate(key["items"][:n]):
        if it["id"] in marks:
            ans[it["id"]] = {"scope": True}
            continue
        h = how[i % len(how)] if isinstance(how, list) else how
        ans[it["id"]] = {"rank": {L: 1 if len(it["letters"]) == 1 or (h == "above") == (S.SEARCH in names) else 2
                                  for L, names in it["letters"].items()}}
    p = tmp_path / f"search-answers-{len(list(tmp_path.iterdir()))}.json"
    p.write_text(json.dumps({"build": key["build"], "answers": ans}))
    return p


HOLDING = {"hold": True, "row": {"mean": 0.18, "lo90": 0.11, "hi90": 0.25, "songs": 12}, "half": "B", "user_yes": None}


def test_brds_page_refusal_in_order():
    pr = P.search_page_refusal
    clear = {"hold": False, "row": {"mean": 0.0}, "half": "B", "user_yes": None}
    assert pr(B.SEARCH, B.MODEL, 2, "BRDM-above", None, clear) is None
    assert "reads brd-search over brd-model" in pr(B.MODEL, B.SEARCH, 2, "BRDM-above", None, clear)
    assert "version 2" in pr(B.SEARCH, B.MODEL, 1, "BRDM-above", None, clear)
    for m1 in ("BRDM-unknown", "BRDM-split", "BRDM-below", "BRDM-void", None):         # brd-now still the current best
        assert "current best" in pr(B.SEARCH, B.MODEL, 2, m1, None, clear)
    assert "not sealed" in pr(B.SEARCH, B.MODEL, 2, "BRDM-above", "no presets_sha256", clear)
    assert "not sealed" in pr(B.SEARCH, B.MODEL, 2, "BRDM-above", hold=clear)       # the seal is never assumed
    assert "hold is not checked" in pr(B.SEARCH, B.MODEL, 2, "BRDM-above", None, None)
    held = pr(B.SEARCH, B.MODEL, 2, "BRDM-above", None, HOLDING)
    assert held.startswith("BRDS-held") and "+0.180" in held and "--user-yes" in held
    asked = dict(HOLDING, user_yes={"said": "made-up: play it anyway"})
    assert pr(B.SEARCH, B.MODEL, 2, "BRDM-above", None, asked) is None
    assert "not BRD-heard" in P.page_refusal(S.READ_SEARCH, B.SEARCH, B.MODEL, 2, "BRD-void", "BRDM-above", None, clear)
    assert P.page_refusal(S.READ_SEARCH, B.SEARCH, B.MODEL, 2, "BRD-heard", "BRDM-above", None, clear) is None
    assert P.read_table(S.READ_SEARCH, B.SEARCH, B.MODEL) is B.BRDS_TABLE
    assert P.void_code(B.BRDS_TABLE) == "BRDS-void" == S.void_code_of(B.BRDS_TABLE)


def test_brds_page_refuses_before_the_entrys_seal(tmp_path, monkeypatch):
    root = search_board(tmp_path, monkeypatch, sealed=False)
    with pytest.raises(SystemExit, match="not sealed|presets_sha256"):
        P.cmd_hold(A(data_dir=str(tmp_path), user_yes=None))
    with pytest.raises(SystemExit, match="not sealed"):
        P.cmd_page(A(data_dir=str(tmp_path), read=S.READ_SEARCH, first=None, second=None))
    assert not B.key_path(S.READ_SEARCH, root).exists() and not P.hold_path(root).exists()


def test_brds_page_refuses_until_model_one_made_brd_model_the_current_best(tmp_path, monkeypatch):
    root = search_board(tmp_path, monkeypatch, model1="BRDM-unknown")
    P.cmd_hold(A(data_dir=str(tmp_path), user_yes=None))
    with pytest.raises(SystemExit, match="current best"):
        P.cmd_page(A(data_dir=str(tmp_path), read=S.READ_SEARCH, first=None, second=None))
    assert not B.key_path(S.READ_SEARCH, root).exists()


def test_brds_page_plays_the_built_songs_once_two_repeats_no_real_card_and_names_nothing(tmp_path, monkeypatch, capsys):
    root = search_board(tmp_path, monkeypatch)
    data = str(tmp_path)
    with pytest.raises(SystemExit, match="hold is not checked"):
        P.cmd_page(A(data_dir=data, read=S.READ_SEARCH, first=None, second=None))
    P.cmd_hold(A(data_dir=data, user_yes=None))
    hold = json.loads(P.hold_path(root).read_text())
    assert not hold["hold"] and hold["songs"] == 12 and hold["half"] == "B" and hold["fallbacks"] == [SEARCH_FB]
    assert hold["row"]["mean"] == pytest.approx(math.log(0.9))
    with pytest.raises(SystemExit, match="checked once"):
        P.cmd_hold(A(data_dir=data, user_yes=None))
    capsys.readouterr()
    P.cmd_page(A(data_dir=data, read=S.READ_SEARCH, first=None, second=None))
    printed = capsys.readouterr().out
    kp = B.key_path(S.READ_SEARCH, root)
    assert f"for the ledger's {S.KEY_READ}, before publishing: key.json sha256 {B.file_sha(kp)}" in printed
    key = json.loads(kp.read_text())
    assert (key["first"], key["second"], key["letters"]) == (B.SEARCH, B.MODEL, S.SEARCH_LETTERS)
    assert len(key["items"]) == 14 and P.first_hearings(key["items"]) == 12
    assert {it["kind"] for it in key["items"]} == {"built"}                       # no real card
    assert sorted(it["cls"] for it in key["items"] if it["repeat_of"]) == ["clean", "crunch"]
    assert key["fallbacks"] == [SEARCH_FB] and key["hold_sha256"] == B.file_sha(P.hold_path(root))
    for it in key["items"]:
        if it["tag"] == SEARCH_FB:
            assert it["letters"] == {"A": [B.SEARCH, B.MODEL]}                     # the fallback: one letter
        else:
            assert sorted(n for v in it["letters"].values() for n in v) == sorted(S.SEARCH_PAIR)
    assert P.key_problems(key, BUILT12, {s["tag"]: s["tag"] == SEARCH_FB for s in BUILT12}) == []
    text = P.text_part((B.page_dir(S.READ_SEARCH, root) / "index.html").read_text())
    assert B.leaks(text, {B.SEARCH, B.MODEL, "search", *[s["tag"] for s in BUILT12 + REAL4],
                          *[s["title"] for s in REAL4]}) == []
    assert not re.search(r"/Users/|ndsp-presets|\.npy", text)
    log = B.read_log(root)
    assert [r["event"] for r in log if r["read"] == S.READ_SEARCH] == ["hold", "page"]


def test_the_score_holds_the_page_until_the_user_asks(tmp_path, monkeypatch):
    root = search_board(tmp_path, monkeypatch, factor=1.25)
    data = str(tmp_path)
    with pytest.raises(SystemExit, match="no hold check"):
        P.cmd_hold(A(data_dir=data, user_yes="made-up: play it"))
    P.cmd_hold(A(data_dir=data, user_yes=None))
    hold = json.loads(P.hold_path(root).read_text())
    assert hold["hold"] and hold["row"]["mean"] >= S.HOLD_MEAN and hold["user_yes"] is None
    with pytest.raises(SystemExit, match="BRDS-held"):
        P.cmd_page(A(data_dir=data, read=S.READ_SEARCH, first=None, second=None))
    assert not B.key_path(S.READ_SEARCH, root).exists()
    P.cmd_hold(A(data_dir=data, user_yes="made-up: the user asks to hear it"))
    assert json.loads(P.hold_path(root).read_text())["user_yes"]["said"] == "made-up: the user asks to hear it"
    with pytest.raises(SystemExit, match="recorded already"):
        P.cmd_hold(A(data_dir=data, user_yes="again"))
    P.cmd_page(A(data_dir=data, read=S.READ_SEARCH, first=None, second=None))
    key = json.loads(B.key_path(S.READ_SEARCH, root).read_text())
    assert key["hold_sha256"] == B.file_sha(P.hold_path(root))
    P.cmd_read(A(data_dir=data, read=S.READ_SEARCH, answers=str(search_answers(tmp_path, key, "below")), screen=None,
                 sim_draws=0))
    r = json.loads(B.read_json(S.READ_SEARCH, root).read_text())
    assert r["code"] == "BRDS-below" and r["state"]["held"] is False and r["hold"]["user_yes"]


def test_a_hold_that_does_not_hold_has_nothing_to_override(tmp_path, monkeypatch):
    search_board(tmp_path, monkeypatch)
    P.cmd_hold(A(data_dir=str(tmp_path), user_yes=None))
    with pytest.raises(SystemExit, match="nothing to override"):
        P.cmd_hold(A(data_dir=str(tmp_path), user_yes="made-up: play it"))


def test_brds_held_is_coded_without_a_page_and_read_once(tmp_path, monkeypatch, capsys):
    root = search_board(tmp_path, monkeypatch, factor=1.25)
    data = str(tmp_path)
    P.cmd_hold(A(data_dir=data, user_yes=None))
    with pytest.raises(SystemExit, match="no answers"):
        P.cmd_read(A(data_dir=data, read=S.READ_SEARCH, answers="made-up.json", screen=None))
    P.cmd_read(A(data_dir=data, read=S.READ_SEARCH, answers=None, screen=None))
    r = json.loads(B.read_json(S.READ_SEARCH, root).read_text())
    assert r["code"] == "BRDS-held" and r["best"] == B.MODEL and r["state"] == {"held": True}
    assert r["home_ground"]["says"] == S.HOME_GROUND_NOTE and r["home_ground"]["ts_embed_oof"]["reads_song"] is False
    assert r["hold"]["hold"] and r["hold_sha256"] == B.file_sha(P.hold_path(root))
    reads = [x for x in B.read_log(root) if x["event"] == "read"]
    assert reads[-1]["code"] == "BRDS-held" and B.current_best(reads, {B.SEARCH, B.MODEL}, start=B.MODEL) == B.MODEL
    with pytest.raises(SystemExit, match="read already"):
        P.cmd_read(A(data_dir=data, read=S.READ_SEARCH, answers=None, screen=None))
    with pytest.raises(SystemExit, match="page or a read already"):
        P.cmd_hold(A(data_dir=data, user_yes="made-up: too late"))
    capsys.readouterr()
    P.cmd_outcome(A(data_dir=data, read=S.READ_SEARCH))
    out = capsys.readouterr().out
    assert out.startswith("BRDS-held") and "home ground (printed with every BRDS cell)" in out
    assert "not an ear result" in out and "holds: yes" in out and f"{S.KEY_READ_OUT}: " in out


def test_brds_read_without_a_hold_and_no_page_refuses(tmp_path, monkeypatch):
    search_board(tmp_path, monkeypatch)
    with pytest.raises(SystemExit, match="no hold check"):
        P.cmd_read(A(data_dir=str(tmp_path), read=S.READ_SEARCH, answers=None, screen=None))
    P.cmd_hold(A(data_dir=str(tmp_path), user_yes=None))
    with pytest.raises(SystemExit, match="build the page first"):
        P.cmd_read(A(data_dir=str(tmp_path), read=S.READ_SEARCH, answers=None, screen=None))


@pytest.mark.parametrize("how,code", [("above", "BRDS-above"), ("below", "BRDS-below"),
                                      (["above", "below"], "BRDS-unknown")])
def test_brds_read_reaches_each_cell_with_the_home_ground_note(tmp_path, monkeypatch, capsys, how, code):
    root = search_board(tmp_path, monkeypatch)
    data = str(tmp_path)
    P.cmd_hold(A(data_dir=data, user_yes=None))
    P.cmd_page(A(data_dir=data, read=S.READ_SEARCH, first=None, second=None))
    key = json.loads(B.key_path(S.READ_SEARCH, root).read_text())
    p = search_answers(tmp_path, key, how)
    P.cmd_read(A(data_dir=data, read=S.READ_SEARCH, answers=str(p), screen=None, sim_draws=0))
    r = json.loads(B.read_json(S.READ_SEARCH, root).read_text())
    cell = B.coded_cell(B.SEARCH, B.MODEL, code)
    assert r["code"] == code and r["best"] == cell["best"] and r["then"] == cell["then"]
    assert r["state"]["held"] is False and r["state"]["real"] == B.NO_REAL and r["real_cards"]["on_page"] == 0
    assert r["rows"]["all"]["cards"] == 11 and r["rows"]["all"]["same_letter"] == 1     # the fallback leaves the read
    assert r["fallbacks"] == [SEARCH_FB] and "d5_note" not in r and not r["page2"]["trigger"]
    assert r["home_ground"]["ts_embed"]["reads_song"] is True and r["home_ground"]["ts_embed_oof"]["reads_song"] is False
    assert r["rows"]["half_A"] and r["rows"]["half_B"] and r["hold"]["hold"] is False
    assert B.read_log(root)[-1]["code"] == code
    with pytest.raises(SystemExit):
        P.cmd_read(A(data_dir=data, read=S.READ_SEARCH, answers=str(p), screen=None, sim_draws=0))    # read once
    capsys.readouterr()
    P.cmd_outcome(A(data_dir=data, read=S.READ_SEARCH))
    out = capsys.readouterr().out
    assert out.startswith(code) and "home ground (printed with every BRDS cell)" in out and "ts-embed-oof" in out
    assert "the hold, by the score" in out and "fallback songs" in out
    assert f"{S.KEY_READ_OUT}: " in out and B.file_sha(B.read_json(S.READ_SEARCH, root)) in out


def test_brds_under_85_percent_answered_is_brds_void_and_the_screen_is_needed(tmp_path, monkeypatch):
    root = search_board(tmp_path, monkeypatch)
    data = str(tmp_path)
    P.cmd_hold(A(data_dir=data, user_yes=None))
    P.cmd_page(A(data_dir=data, read=S.READ_SEARCH, first=None, second=None))
    key = json.loads(B.key_path(S.READ_SEARCH, root).read_text())
    with pytest.raises(SystemExit, match="BRDS-void"):
        P.cmd_read(A(data_dir=data, read=S.READ_SEARCH, answers=str(search_answers(tmp_path, key, n=7)), screen=None,
                     sim_draws=0))
    assert B.read_log(root)[-1]["event"] == "void" and not B.read_json(S.READ_SEARCH, root).exists()
    full = search_answers(tmp_path, key)
    with pytest.raises(SystemExit, match="no screen read"):
        P.cmd_read(A(data_dir=data, read=S.READ_SEARCH, answers=str(full), screen=str(tmp_path / "none.json"),
                     sim_draws=0))
    assert not B.answers_path(S.READ_SEARCH, root).exists()                         # refused before anything is kept
    P.cmd_read(A(data_dir=data, read=S.READ_SEARCH, answers=str(full), screen=None, sim_draws=0))
    assert json.loads(B.read_json(S.READ_SEARCH, root).read_text())["code"] == "BRDS-above"


def test_hold_refuses_without_both_scores(tmp_path, monkeypatch):
    root = search_board(tmp_path, monkeypatch)
    B.score_json(S.SEARCH, root).write_text(json.dumps({"songs": {}}))
    with pytest.raises(SystemExit, match="no half-B score"):
        P.cmd_hold(A(data_dir=str(tmp_path), user_yes=None))
    B.score_json(S.SEARCH, root).unlink()
    with pytest.raises(SystemExit, match="no score.json"):
        P.cmd_hold(A(data_dir=str(tmp_path), user_yes=None))
    assert not P.hold_path(root).exists()


# --- T4b: page brdr-1, its hold and its read (BRDR_TABLE) ----------------------------------------------------------------


REBUILD_FB = BUILT12[3]["tag"]                    # the made-up song brd-rebuild fell back on (brd-model's preset)
REBUILD_FLAG = BUILT12[0]["tag"]                  # the made-up flagged song (amendment 1): on the page, read beside
REBUILD_SPARE = dict(song(20, "crunch"), status="spare")


def rebuild_board(tmp_path, monkeypatch, factor=0.9, sealed=True, model1="BRDM-above"):
    """A made-up sealed board version 2 (12 open built, 1 spare built, 4 real), brd-rebuild's and brd-model's clips and
    score.json (brd-rebuild's J0 `factor` times brd-model's on both halves), entry.json for both (brd-rebuild's scope
    built, sealed on the made-up origin/board when `sealed`, with one fallback whose clip differs from brd-model's by a
    sample, one flagged song, the folds and the lag estimates), day one's and model-1's read.json; no screen read; the
    mp4 writer and the board's seals stubbed."""
    np = pytest.importorskip("numpy")
    root = tmp_path / "board"
    built = BUILT12 + [REBUILD_SPARE]
    songs = built + REAL4
    root.mkdir()
    B.board_json(root).write_text(json.dumps({"schema": "board-1", "version": 2, "sealed": True, "seeds": {
        "draw": B.BOARD_SEED, "pages": B.PAGE_SEED, "sim": B.SIM_SEED}, "songs": songs}))
    rng = np.random.default_rng(31)
    for s in songs:
        d = B.song_dir(s["tag"], root)
        d.mkdir(parents=True)
        np.save(d / "ref.npy", 0.1 * rng.standard_normal(48000 * 2))
    clips = {}
    for name in RB.REBUILD_PAIR:
        B.clips_dir(name, root).mkdir(parents=True)
        for s in songs:
            y = 0.1 * rng.standard_normal(48000 * 2)
            if name == B.MODEL and s["tag"] == REBUILD_FB:
                y = clips[s["tag"]].copy()
                y[100] += 1e-6                                                     # the same preset, a sample apart
            clips.setdefault(s["tag"], y)
            np.save(B.clips_dir(name, root) / f"{s['tag']}.npy", y)
        mine = built if name == RB.REBUILD else songs
        presets = {s["tag"]: ("3" if name == RB.REBUILD else "1") * 64 for s in mine}
        doc = {"name": name, "presets": presets, "presets_sha256": B.presets_sha(presets)}
        if name == RB.REBUILD:
            doc.update({"scope": "built", "rebuilds_di": RB.RECIPE,
                        "fallbacks": {REBUILD_FB: RB.fallback_record(RB.FALLBACK_REASONS[2], "1" * 64)},
                        "flagged": {REBUILD_FLAG: RB.FOLD_FLAG_WHY},
                        "folds": {s["tag"]: 0 if s["tag"] in (BUILT12[1]["tag"], BUILT12[7]["tag"]) else 2
                                  for s in built},
                        "lag_samples": {s["tag"]: 5 for s in built}})
        B.entry_json(name, root).write_text(json.dumps(doc))
        f = factor if name == RB.REBUILD else 1.0
        B.score_json(name, root).write_text(json.dumps({"songs": {s["tag"]: {
            "j0": f * (1.0 + 0.01 * i), "j0_by_half": {"A": f * (1.0 + 0.01 * i), "B": f * (1.1 + 0.01 * i)}}
            for i, s in enumerate(built)}}))
    for rid, code in ((B.DAY1, "BRD-heard"), (B.READ_MODEL, model1)):
        B.read_dir(rid, root).mkdir(parents=True)
        B.read_json(rid, root).write_text(json.dumps({"code": code}))

    def fake_mp4(y, out, cache):
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"made-up-clip")
        return B.file_sha(out)
    monkeypatch.setattr(P, "write_mp4", fake_mp4)
    monkeypatch.setattr(B, "verify", lambda root=None: [])
    monkeypatch.setattr(B, "require_seal", lambda *a, **k: None)
    monkeypatch.setattr(B, "require_board_seal", lambda *a, **k: None)

    def ledger(*a, **k):
        if not sealed:
            return {}
        e = json.loads(B.entry_json(RB.REBUILD, root).read_text())
        return {B.entry_key(RB.REBUILD): {"presets_sha256": e["presets_sha256"],
                                          "sha256": B.file_sha(B.entry_json(RB.REBUILD, root))}}
    monkeypatch.setattr(B, "branch_entry", ledger)
    return root


def rebuild_answers(tmp_path, key, how="above", n=None):
    """how: 'above' (brd-rebuild ranked 1), 'below', or a list cycled per item; a one-letter card ranks its letter 1;
    n: answer only the first n items."""
    ans = {"device": "headphones"}
    for i, it in enumerate(key["items"][:n]):
        h = how[i % len(how)] if isinstance(how, list) else how
        ans[it["id"]] = {"rank": {L: 1 if len(it["letters"]) == 1 or (h == "above") == (RB.REBUILD in names) else 2
                                  for L, names in it["letters"].items()}}
    p = tmp_path / f"rebuild-answers-{len(list(tmp_path.iterdir()))}.json"
    p.write_text(json.dumps({"build": key["build"], "answers": ans}))
    return p


def test_brdr_page_refusal_in_order():
    pr, rid = P.search_page_refusal, RB.READ_REBUILD
    clear = {"hold": False, "row": {"mean": 0.0}, "half": "B", "user_yes": None}
    assert pr(B.REBUILD, B.MODEL, 2, "BRDM-above", None, clear, rid) is None
    assert "reads brd-rebuild over brd-model" in pr(B.SEARCH, B.MODEL, 2, "BRDM-above", None, clear, rid)
    assert "version 2" in pr(B.REBUILD, B.MODEL, 1, "BRDM-above", None, clear, rid)
    assert "current best" in pr(B.REBUILD, B.MODEL, 2, "BRDM-unknown", None, clear, rid)
    assert "not sealed" in pr(B.REBUILD, B.MODEL, 2, "BRDM-above", hold=clear, rid=rid)    # the seal never assumed
    assert "--read brdr-1" in pr(B.REBUILD, B.MODEL, 2, "BRDM-above", None, None, rid)       # the hold first
    held = pr(B.REBUILD, B.MODEL, 2, "BRDM-above", None, HOLDING, rid)
    assert held.startswith("BRDR-held") and "+0.180" in held and "--read brdr-1 --user-yes" in held
    assert "brd-rebuild / J0 brd-model" in held
    assert pr(B.REBUILD, B.MODEL, 2, "BRDM-above", None, dict(HOLDING, user_yes={"said": "made-up"}), rid) is None
    assert P.page_refusal(rid, B.REBUILD, B.MODEL, 2, "BRD-heard", "BRDM-above", None, clear) is None
    assert "not BRD-heard" in P.page_refusal(rid, B.REBUILD, B.MODEL, 2, "BRD-void", "BRDM-above", None, clear)
    assert P.read_table(rid, B.REBUILD, B.MODEL) is B.BRDR_TABLE and P.void_code(B.BRDR_TABLE) == "BRDR-void"
    assert P.held_rid_of(B.REBUILD, B.MODEL) == rid and P.held_rid_of(B.SEARCH, B.MODEL) == S.READ_SEARCH
    assert P.held_rid_of(B.MODEL, B.NOW) is None
    with pytest.raises(SystemExit):
        P.held_read(B.READ_MODEL)


def test_brdr_page_refuses_before_the_entrys_seal(tmp_path, monkeypatch):
    root = rebuild_board(tmp_path, monkeypatch, sealed=False)
    with pytest.raises(SystemExit, match="not sealed|presets_sha256"):
        P.cmd_hold(A(data_dir=str(tmp_path), read=RB.READ_REBUILD, user_yes=None))
    with pytest.raises(SystemExit, match="not sealed"):
        P.cmd_page(A(data_dir=str(tmp_path), read=RB.READ_REBUILD, first=None, second=None))
    assert not B.key_path(RB.READ_REBUILD, root).exists() and not P.hold_path(root, RB.READ_REBUILD).exists()


def test_brdr_hold_reads_the_12_open_built_songs_and_prints_the_beside_groups(tmp_path, monkeypatch, capsys):
    root = rebuild_board(tmp_path, monkeypatch)
    data = str(tmp_path)
    with pytest.raises(SystemExit, match="hold is not checked"):
        P.cmd_page(A(data_dir=data, read=RB.READ_REBUILD, first=None, second=None))
    P.cmd_hold(A(data_dir=data, read=RB.READ_REBUILD, user_yes=None))
    hold = json.loads(P.hold_path(root, RB.READ_REBUILD).read_text())
    assert hold["read"] == RB.READ_REBUILD and hold["first"] == B.REBUILD and hold["schema"] == RB.SCHEMAS["hold"]
    assert not hold["hold"] and hold["songs"] == 12 and hold["half"] == "B" and hold["fallbacks"] == [REBUILD_FB]
    assert REBUILD_SPARE["tag"] not in hold["tags"] and REBUILD_FLAG in hold["tags"]      # the flagged one stays in
    g = hold["beside"]["groups"]
    assert {"clean", "crunch", "fold 0", "fold 2", "flagged", "deciding", "fallbacks"} <= set(g)
    assert g["fold 0"]["songs"] == 2 and g["fold 2"]["songs"] == 10 and g["deciding"]["songs"] == 11
    assert g["flagged"]["songs"] == 1 and hold["beside"]["spares"]["songs"] == 1
    per = hold["beside"]["per_song"]
    assert per[REBUILD_SPARE["tag"]]["status"] == "spare" and per[REBUILD_FLAG]["flagged"]
    assert per[REBUILD_FB]["fallback"] == RB.FALLBACK_REASONS[2] and per[REBUILD_FB]["lag_samples"] == 5
    assert per[REBUILD_FLAG]["true_di_offset_db"] is None                                 # no truth file here
    assert not P.hold_path(root).exists()                                                 # brds-1's hold untouched
    out = capsys.readouterr().out
    assert "beside, by the score" in out and RB.REAL_LINE in out and "page --read brdr-1" in out


def test_brdr_page_plays_the_open_built_songs_once_the_flagged_on_two_letters_and_names_nothing(tmp_path, monkeypatch,
                                                                                               capsys):
    root = rebuild_board(tmp_path, monkeypatch)
    data = str(tmp_path)
    P.cmd_hold(A(data_dir=data, read=RB.READ_REBUILD, user_yes=None))
    capsys.readouterr()
    P.cmd_page(A(data_dir=data, read=RB.READ_REBUILD, first=None, second=None))
    kp = B.key_path(RB.READ_REBUILD, root)
    assert f"for the ledger's {RB.KEY_READ}, before publishing: key.json sha256 {B.file_sha(kp)}" in \
        capsys.readouterr().out
    key = json.loads(kp.read_text())
    assert (key["first"], key["second"], key["letters"]) == (B.REBUILD, B.MODEL, RB.REBUILD_LETTERS)
    assert len(key["items"]) == 14 and P.first_hearings(key["items"]) == 12
    assert {it["kind"] for it in key["items"]} == {"built"} and REBUILD_SPARE["tag"] not in {it["tag"] for it in
                                                                                             key["items"]}
    assert key["fallbacks"] == [REBUILD_FB] and key["flagged"] == [REBUILD_FLAG]
    assert key["hold_sha256"] == B.file_sha(P.hold_path(root, RB.READ_REBUILD))
    for it in key["items"]:
        if it["tag"] == REBUILD_FB:
            assert it["letters"] == {"A": [B.REBUILD, B.MODEL]}                     # the fallback: one letter
        else:
            assert sorted(n for v in it["letters"].values() for n in v) == sorted(RB.REBUILD_PAIR)
    text = P.text_part((B.page_dir(RB.READ_REBUILD, root) / "index.html").read_text())
    assert B.leaks(text, {B.REBUILD, B.MODEL, "rebuild", *[s["tag"] for s in BUILT12 + REAL4],
                          *[s["title"] for s in REAL4]}) == []


def test_brdr_held_is_coded_without_a_page_and_its_outcome_prints_the_note_the_hold_and_the_groups(tmp_path, monkeypatch,
                                                                                                  capsys):
    root = rebuild_board(tmp_path, monkeypatch, factor=1.25)
    data = str(tmp_path)
    P.cmd_hold(A(data_dir=data, read=RB.READ_REBUILD, user_yes=None))
    hold = json.loads(P.hold_path(root, RB.READ_REBUILD).read_text())
    assert hold["hold"] and hold["row"]["mean"] >= RB.HOLD_MEAN
    with pytest.raises(SystemExit, match="BRDR-held"):
        P.cmd_page(A(data_dir=data, read=RB.READ_REBUILD, first=None, second=None))
    with pytest.raises(SystemExit, match="no answers"):
        P.cmd_read(A(data_dir=data, read=RB.READ_REBUILD, answers="made-up.json", screen=None))
    P.cmd_read(A(data_dir=data, read=RB.READ_REBUILD, answers=None, screen=None))           # no screen read needed
    r = json.loads(B.read_json(RB.READ_REBUILD, root).read_text())
    assert r["code"] == "BRDR-held" and r["best"] == B.MODEL and r["state"] == {"held": True}
    assert r["home_ground"]["says"] == RB.HOME_GROUND_NOTE and r["real_line"] == RB.REAL_LINE
    assert set(r["home_ground"]["offsets"]) == {s["tag"] for s in BUILT12} | {REBUILD_SPARE["tag"]}
    reads = [x for x in B.read_log(root) if x["event"] == "read"]
    assert reads[-1]["code"] == "BRDR-held" and B.current_best(reads, {B.REBUILD, B.MODEL}, start=B.MODEL) == B.MODEL
    with pytest.raises(SystemExit, match="read already"):
        P.cmd_read(A(data_dir=data, read=RB.READ_REBUILD, answers=None, screen=None))
    with pytest.raises(SystemExit, match="page or a read already"):
        P.cmd_hold(A(data_dir=data, read=RB.READ_REBUILD, user_yes="made-up: too late"))
    capsys.readouterr()
    P.cmd_outcome(A(data_dir=data, read=RB.READ_REBUILD))
    out = capsys.readouterr().out
    assert out.startswith("BRDR-held") and "home ground (printed with every BRDR cell)" in out
    assert "the hold, by the score (half B, ln(J0 brd-rebuild / J0 brd-model))" in out and "holds: yes" in out
    assert "beside, by the score" in out and RB.REAL_LINE in out and "not an ear result" in out
    assert f"{RB.KEY_READ_OUT}: " in out


def test_brdr_hold_overridden_by_the_users_ask_builds_the_page(tmp_path, monkeypatch):
    root = rebuild_board(tmp_path, monkeypatch, factor=1.25)
    data = str(tmp_path)
    with pytest.raises(SystemExit, match="--read brdr-1"):
        P.cmd_hold(A(data_dir=data, read=RB.READ_REBUILD, user_yes="made-up: play it"))
    P.cmd_hold(A(data_dir=data, read=RB.READ_REBUILD, user_yes=None))
    P.cmd_hold(A(data_dir=data, read=RB.READ_REBUILD, user_yes="made-up: the user asks to hear it"))
    P.cmd_page(A(data_dir=data, read=RB.READ_REBUILD, first=None, second=None))
    key = json.loads(B.key_path(RB.READ_REBUILD, root).read_text())
    P.cmd_read(A(data_dir=data, read=RB.READ_REBUILD, answers=str(rebuild_answers(tmp_path, key, "below")),
                 screen=None, sim_draws=0))
    r = json.loads(B.read_json(RB.READ_REBUILD, root).read_text())
    assert r["code"] == "BRDR-below" and r["state"]["held"] is False and r["hold"]["user_yes"]


@pytest.mark.parametrize("how,code", [("above", "BRDR-above"), ("below", "BRDR-below"),
                                      (["above", "below"], "BRDR-unknown")])
def test_brdr_read_reaches_each_cell_with_the_flagged_song_beside(tmp_path, monkeypatch, capsys, how, code):
    root = rebuild_board(tmp_path, monkeypatch)
    data = str(tmp_path)
    P.cmd_hold(A(data_dir=data, read=RB.READ_REBUILD, user_yes=None))
    P.cmd_page(A(data_dir=data, read=RB.READ_REBUILD, first=None, second=None))
    key = json.loads(B.key_path(RB.READ_REBUILD, root).read_text())
    p = rebuild_answers(tmp_path, key, how)
    P.cmd_read(A(data_dir=data, read=RB.READ_REBUILD, answers=str(p), sim_draws=0))
    r = json.loads(B.read_json(RB.READ_REBUILD, root).read_text())
    cell = B.coded_cell(B.REBUILD, B.MODEL, code)
    assert r["code"] == code and r["best"] == cell["best"] and r["then"] == cell["then"]
    assert r["state"]["held"] is False and r["state"]["real"] == B.NO_REAL and r["real_cards"]["on_page"] == 0
    assert r["rows"]["all"]["cards"] == 10 and r["rows"]["all"]["same_letter"] == 1   # the flagged and the fallback out
    assert r["beside"]["flagged_tags"] == [REBUILD_FLAG] and r["beside"]["flagged"]["cards"] == 1
    assert r["beside"]["with_flagged"]["cards"] == 11 and r["beside"]["deciding_songs"] == 11
    assert {"clean", "crunch", "fold 0", "fold 2", "fallbacks"} <= set(r["beside"]["groups"])
    assert r["fallbacks"] == [REBUILD_FB] and r["flagged"] == [REBUILD_FLAG] and "d5_note" not in r
    assert r["home_ground"]["table"] == "BRDR" and r["real_line"] == RB.REAL_LINE and r["hold"]["hold"] is False
    assert B.read_log(root)[-1]["code"] == code
    with pytest.raises(SystemExit):
        P.cmd_read(A(data_dir=data, read=RB.READ_REBUILD, answers=str(p), sim_draws=0))   # read once
    capsys.readouterr()
    P.cmd_outcome(A(data_dir=data, read=RB.READ_REBUILD))
    out = capsys.readouterr().out
    assert out.startswith(code) and "home ground (printed with every BRDR cell)" in out
    assert "the hold, by the score" in out and "beside, by the score" in out and "beside, by ear" in out
    assert "the flagged song" in out and RB.REAL_LINE in out and "fallback songs" in out
    assert f"{RB.KEY_READ_OUT}: " in out and B.file_sha(B.read_json(RB.READ_REBUILD, root)) in out


def test_brdr_under_85_percent_answered_is_brdr_void(tmp_path, monkeypatch):
    root = rebuild_board(tmp_path, monkeypatch)
    data = str(tmp_path)
    P.cmd_hold(A(data_dir=data, read=RB.READ_REBUILD, user_yes=None))
    P.cmd_page(A(data_dir=data, read=RB.READ_REBUILD, first=None, second=None))
    key = json.loads(B.key_path(RB.READ_REBUILD, root).read_text())
    with pytest.raises(SystemExit, match="BRDR-void"):
        P.cmd_read(A(data_dir=data, read=RB.READ_REBUILD, answers=str(rebuild_answers(tmp_path, key, n=7)),
                     sim_draws=0))
    assert B.read_log(root)[-1]["event"] == "void" and not B.read_json(RB.READ_REBUILD, root).exists()
    P.cmd_read(A(data_dir=data, read=RB.READ_REBUILD, answers=str(rebuild_answers(tmp_path, key)), sim_draws=0))
    assert json.loads(B.read_json(RB.READ_REBUILD, root).read_text())["code"] == "BRDR-above"


# --- brde-1 (brd-fx over brd-prod): the alone aid (B6), the one-letter cap (N8), the tremolo flag ----------------------

def test_the_alone_aid_adds_alone_keys_and_stamps_their_first_use():
    js = P.alone_aid_js(P.read_js())
    assert 'k.concat(k.map(x => x + "_al"))' in js and "a0.alone_used = Date.now()" in js and "stampReady" in js
    assert js.rstrip().endswith("paint();") and js.count("const pickInSong = pick;") == 1
    html = P.alone_aid_cards(ITEMS, 2)
    cards = re.findall(r'<article class="item".*?</article>', html, re.S)
    assert len(cards) == 2 and all('data-alone="1"' in c for c in cards)
    assert 'data-k="ref_al"' in cards[0] and 'data-k="A_al"' in cards[0] and 'data-k="B_al"' in cards[0]
    assert 'data-k="B_al"' not in cards[1]                                # one-letter card: its own letters only
    assert all("Can't judge this one" in c and 'data-r="1"' in c for c in cards)   # the regular card, one rank
    assert P.alone_used({"i1": {"alone_used": 1}, "i2": {"rank": {}}}) == {"i1": True}


def test_the_brde_key_caps_one_letter_cards_and_flags_tremolo():
    from learn import board_fx as F

    ex = P.brde_key_extra(["b", "a"], ["c"])
    assert ex["one_letter"] == ["a", "b"] and ex["phase_sensitive"] == ["c"]
    with pytest.raises(SystemExit, match="N8"):
        P.brde_key_extra([str(i) for i in range(F.ONE_LETTER_MAX + 1)], [])


def _clip_record(name, tag, root, pre):
    """A clip's record (board.clip_paths' <tag>.json) with its preroll (phase_board_fx_tail_amend's one-preroll rule)."""
    B.clip_paths(name, tag, root)[2].write_text(json.dumps({"entry": name, "tag": tag, "preroll_s": pre}))


def test_the_brde_page_plays_each_card_in_the_song_and_alone_and_names_nothing(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    from learn import board_fx as F

    root = made_up_board(tmp_path, monkeypatch)
    board = json.loads(B.board_json(root).read_text())
    rng = np.random.default_rng(4)
    for s in SONGS:
        td = B.truth_dir(s["tag"], root)
        td.mkdir(parents=True)
        np.save(td / "guitar.npy", 0.1 * rng.standard_normal(48000 * 2))
    for name in (F.FX, F.PROD):
        B.clips_dir(name, root).mkdir(parents=True)
        for s in SONGS:
            for suf in ("", P.ALONE_SUFFIX):
                np.save(B.clips_dir(name, root) / f"{s['tag']}{suf}.npy", 0.1 * rng.standard_normal(48000 * 2))
            _clip_record(name, s["tag"], root, 0.0)
    one, trem = SONGS[0]["tag"], SONGS[1]["tag"]
    _clip_record(F.FX, SONGS[5]["tag"], root, 6.0)                      # brd-fx at board.render_preset's 6 s
    with pytest.raises(SystemExit, match="different or unrecorded prerolls"):
        P.build_brde_page(None, SONGS, board, root, None, one_letter=[one], tremolo=[trem])
    assert not B.key_path(F.READ, root).exists()
    B.clip_paths(F.FX, SONGS[5]["tag"], root)[2].unlink()
    with pytest.raises(SystemExit, match="different or unrecorded prerolls"):
        P.build_brde_page(None, SONGS, board, root, None, one_letter=[one], tremolo=[trem])
    _clip_record(F.FX, SONGS[5]["tag"], root, 0.0)
    assert set(P.brde_prerolls(SONGS, root).values()) == {(0.0, 0.0)}
    P.build_brde_page(None, SONGS, board, root, None, one_letter=[one], tremolo=[trem])
    key = json.loads(B.key_path(F.READ, root).read_text())
    assert key["first"] == F.FX and key["second"] == F.PROD and key["alone_aid"] is True and key["alone"] is False
    assert key["one_letter"] == [one] and key["phase_sensitive"] == [trem]
    assert all(len(it["letters"]) == 1 for it in key["items"] if it["tag"] == one)
    pdir = B.page_dir(F.READ, root)
    fmap = json.loads((pdir / "files.json").read_text())
    assert len(fmap["files"]) == sum(2 * (len(it["letters"]) + 1) for it in key["items"])
    assert all("alone" in v for v in key["levels"].values())
    page = (pdir / "index.html").read_text()
    assert page.count('data-alone="1"') == len(key["items"]) and "Headphones, please." in page
    assert B.leaks(P.text_part(page), {F.FX, F.PROD, *[s["tag"] for s in SONGS]}) == []


def test_the_brde_page_counts_one_letter_songs_where_they_are_made(tmp_path, monkeypatch):
    """The code review's non-binding 5: identical clips play on one letter too; the page is refused, before anything
    is written, when more songs than ONE_LETTER_MAX play on one letter, even if the caller's list is within the cap."""
    np = pytest.importorskip("numpy")
    from learn import board_fx as F

    root = made_up_board(tmp_path, monkeypatch)
    board = json.loads(B.board_json(root).read_text())
    rng = np.random.default_rng(5)
    for s in SONGS:
        td = B.truth_dir(s["tag"], root)
        td.mkdir(parents=True)
        np.save(td / "guitar.npy", 0.1 * rng.standard_normal(48000 * 2))
    clips = {s["tag"]: 0.1 * rng.standard_normal(48000 * 2) for s in SONGS}
    for name in (F.FX, F.PROD):
        B.clips_dir(name, root).mkdir(parents=True)
        for i, s in enumerate(SONGS):
            for suf in ("", P.ALONE_SUFFIX):
                y = clips[s["tag"]] if i < 4 else 0.1 * rng.standard_normal(48000 * 2)   # 4 songs: identical
                np.save(B.clips_dir(name, root) / f"{s['tag']}{suf}.npy", y)
            _clip_record(name, s["tag"], root, 0.0)
    assert F.ONE_LETTER_MAX == 3
    with pytest.raises(SystemExit, match="4 songs play on one letter, the cap is 3"):
        P.build_brde_page(None, SONGS, board, root, None, one_letter=[SONGS[0]["tag"]], tremolo=[])
    assert not B.key_path(F.READ, root).exists() and not B.page_dir(F.READ, root).exists()
    P.build_read_page(None, F.READ, F.FX, F.PROD, SONGS, board, root, alone_aid=True, max_same=4)
    key = json.loads(B.key_path(F.READ, root).read_text())
    assert sum(1 for it in key["items"] if len(it["letters"]) == 1 and not it.get("repeat_of")) == 4
