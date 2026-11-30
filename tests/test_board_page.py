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
    """built, real: 'above' (brd-model ranked 1), 'below', 'tie', or a list cycled per song (first hearings and repeats
    alike); n: answer only the first n items."""
    ans = {"device": "headphones"}
    seen = {"built": 0, "real": 0}
    for it in key["items"][:n]:
        how = built if it["kind"] == "built" else real
        if isinstance(how, list):
            how = how[seen[it["kind"]] % len(how)]
        seen[it["kind"]] += 1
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
