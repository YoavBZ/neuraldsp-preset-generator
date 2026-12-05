"""cardcheck-1's pages and read (`learn/board_cardcheck_page.py`) on the made-up data root of
tests/test_board_cardcheck_run.py (no audio is encoded: the mp4 writer is stubbed): the regular layouts (the real cards
on the scope layout with the Song and the Version, the known-truth check on the read layout), headphones and the device
asked, the letters balanced, nothing leaked, the seals, the read once, BRDK-void under 85%, and a can't-judge mark
counted as answered and never in a row. numpy behind importorskip."""

import json
import re

import pytest

from learn import board as B
from learn import board_cardcheck as K
from learn import board_cardcheck_page as KP
from learn import board_cardcheck_run as KR
from learn import board_page as P
from tests.test_board_cardcheck_run import BUILT, LEAVES, REAL, made_up, run_to_screen  # noqa: F401  (the fixture)


def fake_mp4(y, out, cache):
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(b"made-up-clip")
    return B.file_sha(out)


@pytest.fixture
def built(made_up, monkeypatch):  # noqa: F811
    """The made-up root run through render, then both pages built. -> (ctx, ledger, data, part-2 key, keep key)."""
    pytest.importorskip("numpy")
    ctx, led, data = made_up
    run_to_screen(ctx, led, monkeypatch)
    KR.do_render(ctx)
    monkeypatch.setattr(P, "write_mp4", fake_mp4)
    shas = KP.do_page(ctx)
    led[K.KEY_READ] = shas
    key = json.loads(B.key_path(K.READ, ctx.root).read_text())
    kk = json.loads(KP.keep_key_path(ctx.root).read_text())
    return ctx, led, data, key, kk


def test_the_keep_cards_offer_the_song_the_version_and_the_five_answers():
    items = [{"id": "k1", "n": 1, "title": "Made-Up Song", "artist": "Made-Up Artist", "part": "solo", "guitar": None}]
    html = KP.keep_cards_html(items)
    assert 'data-k="ref"' in html and 'data-k="A"' in html and "Version (A)" in html and 'data-letters="A"' in html
    for v, t in K.KEEP_ANSWERS:
        assert f'data-c="{v}">{t}</button>' in html
    assert 'class="note"' in html and "Made-Up Song" in html
    js = KP.keep_js()
    assert 'A: "the Version"' in js and "const full = !!a.conf;" in js and "ans.device" in js
    intro = KP.keep_intro(7)
    assert "Headphones, please." in intro and "What are you listening on?" in intro
    for w in ("missing or wrong notes", "other instruments changed", "guitar processed or broken", "Not sure"):
        assert w in intro


def test_keep_items_are_seeded_and_carry_not_yet_scoped_in_the_key_only():
    cards = {f"{REAL}/own": {"tag": REAL, "kind": "real", "cardset": K.OWN, "passes": True, "scoped": True},
             f"{LEAVES}/own": {"tag": LEAVES, "kind": "real", "cardset": K.OWN, "passes": True, "scoped": False},
             f"{LEAVES}/moises": {"tag": LEAVES, "kind": "real", "cardset": K.MOISES, "passes": True, "scoped": False},
             "a00000000001/other": {"tag": "a00000000001", "kind": "built", "cardset": K.OTHER, "passes": True},
             "a00000000001/own": {"tag": "a00000000001", "kind": "built", "cardset": K.OWN, "passes": True},
             "made-up-fail/own": {"tag": "made-up-fail", "kind": "real", "cardset": K.OWN, "passes": False}}
    real = {t: {"title": f"Title {t}", "artist": "A", "part": "solo"} for t in (REAL, LEAVES, "made-up-fail")}
    items = KP.keep_items(cards, real)
    assert sorted(it["card"] for it in items) == sorted([f"{REAL}/own", f"{LEAVES}/own", f"{LEAVES}/moises"])
    assert [it["id"] for it in items] == ["k1", "k2", "k3"] and items == KP.keep_items(cards, real)
    assert {it["card"]: it["note"] for it in items}[f"{LEAVES}/moises"] == "not yet scoped"
    with pytest.raises(SystemExit, match="no real.json record"):
        KP.keep_items(cards, {REAL: real[REAL]})


def test_keep_verdicts_refuse_an_answer_never_offered():
    items = [{"id": "k1", "card": "x/own", "cardset": K.OWN, "tag": "x"}]
    assert KP.keep_verdicts(items, {})["x/own"]["verdict"] is None
    assert KP.keep_verdicts(items, {"k1": {"conf": "keep", "note": "fine"}})["x/own"]["note"] == "fine"
    with pytest.raises(SystemExit, match="never offered"):
        KP.keep_verdicts(items, {"k1": {"conf": "dense"}})


def test_both_pages_are_regular_balanced_and_name_nothing(built):
    ctx, led, data, key, kk = built
    assert len(kk["items"]) == 3 and {it["cardset"] for it in kk["items"]} == {K.OWN, K.MOISES}
    page1 = (KP.keep_dir(ctx.root) / "page" / "index.html").read_text()
    cards1 = re.findall(r'<article class="item".*?</article>', page1, re.S)
    assert len(cards1) == 3 and all("Version (A)" in c and 'class="note"' in c for c in cards1)
    assert "Headphones, please." in page1 and "What are you listening on?" in page1
    page2 = (B.page_dir(K.READ, ctx.root) / "index.html").read_text()
    cards2 = re.findall(r'<article class="item".*?</article>', page2, re.S)
    assert len(cards2) == len(BUILT) + B.REPEATS and "Headphones, please." in page2
    assert all("Can't judge this one" in c for c in cards2)
    assert key["first"] == B.REBUILD and key["second"] == B.MODEL and key["names"] == list(K.PAIR)
    assert all(len(it["letters"]) == 2 for it in key["items"])
    on_a = sum(B.REBUILD in it["letters"]["A"] for it in key["items"] if not it["repeat_of"])
    assert abs(on_a - len(BUILT) / 2) <= 1                                   # balanced within class and side
    assert key["strata"] == {t: side for t, side, *_ in BUILT} and key["sides"] == key["strata"]
    words = {B.REBUILD, B.MODEL, "moises", "cprime", "rebuild", *[t for t, *_ in BUILT], REAL, LEAVES}
    for text in (P.text_part(page1), P.text_part(page2)):
        assert B.leaks(text, words) == []
    assert "not yet scoped" not in page1                                     # the key only
    with pytest.raises(SystemExit, match="built once"):
        KP.do_page(ctx)


def test_the_pages_refuse_before_the_screens_seal(made_up, monkeypatch):  # noqa: F811
    pytest.importorskip("numpy")
    ctx, led, data = made_up
    run_to_screen(ctx, led, monkeypatch)
    KR.do_render(ctx)
    led.pop(K.KEY_SCREEN)
    with pytest.raises(SystemExit, match=K.KEY_SCREEN):
        KP.do_page(ctx)


def _answers(tmp_path, key, name, pick=None, marks=(), skip=()):
    """Part 2's ranks: pick(tag) -> 'rebuild' | 'model' (default the truth); `marks` can't-judge, `skip` unanswered."""
    truth = {t: side for t, side, *_ in BUILT}
    ans = {"device": "headphones", "_loader": "files"}
    for it in key["items"]:
        if it["id"] in skip:
            continue
        if it["id"] in marks:
            ans[it["id"]] = {"scope": True}
            continue
        w = (pick or (lambda t: truth[t]))(it["tag"])
        ans[it["id"]] = {"rank": {L: (1 if (B.REBUILD in g) == (w == "rebuild") else 2) for L, g in it["letters"].items()}}
    p = tmp_path / name
    p.write_text(json.dumps({"build": key["build"], "answers": ans}))
    return p


def _keep(tmp_path, kk, verdict="keep", n=None):
    ans = {"device": "headphones"}
    for it in kk["items"][:n]:
        ans[it["id"]] = {"conf": verdict, "note": "made-up note"}
    p = tmp_path / f"keep-{verdict}-{n}.json"
    p.write_text(json.dumps({"build": kk["build"], "answers": ans}))
    return p


def test_the_read_is_sealed_once_follows_on_a_truthful_card_and_counts_cant_judge(built, tmp_path):
    ctx, led, data, key, kk = built
    good = _answers(tmp_path, key, "a.json")
    seal = dict(led[K.KEY_READ])
    led[K.KEY_READ] = {"sha256": seal["sha256"]}
    with pytest.raises(SystemExit, match="keep_sha256"):
        KP.do_read(ctx, _keep(tmp_path, kk), good)
    led[K.KEY_READ] = seal
    first = [it["id"] for it in key["items"] if not it["repeat_of"]]
    void = _answers(tmp_path, key, "void.json", skip=first[:2])
    with pytest.raises(SystemExit, match="BRDK-void"):
        KP.do_read(ctx, _keep(tmp_path, kk), void)
    assert B.read_log(ctx.root)[-1]["event"] == "void"
    with pytest.raises(SystemExit, match="BRDK-void"):
        KP.do_read(ctx, _keep(tmp_path, kk, n=1), good)                       # part 1 under 85% answered
    marked = _answers(tmp_path, key, "marked.json", marks=first[:1])
    r = KP.do_read(ctx, _keep(tmp_path, kk), marked)
    assert r["answered"]["cant_judge"] == 1 and r["answered"]["answered"] == len(BUILT)
    assert r["rows"]["agreement"]["cards"] == len(BUILT) - 1 and r["rows"]["agreement"]["share"] == 1.0
    assert r["code"] == "BRDK-follows" and r["best"] == K.BEST_UNCHANGED
    assert r["keep"]["keep"] is True and r["limits"]["clean_truth_model"]["says"]
    assert r["prediction"]["page"]["agreement"] is not None
    assert json.loads(B.read_json(K.READ, ctx.root).read_text())["code"] == "BRDK-follows"
    with pytest.raises(SystemExit, match="read once"):
        KP.do_read(ctx, _keep(tmp_path, kk), marked)
    lines = KP.outcome_lines(r)
    assert lines[0].startswith("BRDK-follows") and any("limit:" in ln for ln in lines)


def test_a_card_that_keeps_nothing_reads_bad(built, tmp_path):
    ctx, led, data, key, kk = built
    r = KP.do_read(ctx, _keep(tmp_path, kk, verdict="notes"), _answers(tmp_path, key, "a.json"))
    assert r["code"] == "BRDK-bad" and r["keep"]["moises_keep"] is False


def test_a_card_that_always_says_rebuild_never_follows(built, tmp_path):
    ctx, led, data, key, kk = built
    r = KP.do_read(ctx, _keep(tmp_path, kk), _answers(tmp_path, key, "a.json", pick=lambda t: "rebuild"))
    assert r["rows"]["lean"]["share"] == 1.0 and r["rows"]["a_m"]["share"] == 0.0
    assert r["code"] == "BRDK-flips"


def test_a_stale_answers_file_is_refused(built, tmp_path):
    ctx, led, data, key, kk = built
    p = tmp_path / "stale.json"
    p.write_text(json.dumps({"build": "0" * 12, "answers": {}}))
    with pytest.raises(SystemExit, match="this page's is"):
        KP.do_read(ctx, _keep(tmp_path, kk), p)


def test_fix2_the_outcome_lines_print_the_rows_by_class_and_fold_and_the_balanced_lean(built, tmp_path):
    ctx, led, data, key, kk = built
    r = KP.do_read(ctx, _keep(tmp_path, kk), _answers(tmp_path, key, "a.json"))
    lines = KP.outcome_lines(r)
    for name in ("clean", "crunch", "fold 0", "fold 2"):
        for k in ("agreement", "a_m", "a_r", "lean"):
            assert any(ln.startswith(f"  beside, {name}, {k}:") for ln in lines), (name, k)
    assert any("lean, side-balanced (sides 3/3)" in ln for ln in lines)
    assert any("[centred (sides 3/3)]" in ln for ln in lines)


def test_fix3_with_every_real_carrier_failing_the_page_writes_nothing(made_up, monkeypatch):  # noqa: F811
    pytest.importorskip("numpy")
    ctx, led, data = made_up
    ctx._carrier_checks = lambda x, gin: (None, {"why": "made-up failure", "finite": True, "samples": 0,
                                                 "activity": None, "placement_ms": None})
    run_to_screen(ctx, led, monkeypatch)
    rd, _ = KR.do_render(ctx)
    assert rd["real"] == {}
    monkeypatch.setattr(P, "write_mp4", fake_mp4)
    with pytest.raises(SystemExit, match="nothing written"):
        KP.do_page(ctx)
    d = B.read_dir(K.READ, ctx.root)
    assert not d.exists() or not any(d.rglob("*"))
    assert not any(r.get("read") == K.READ for r in B.read_log(ctx.root))
