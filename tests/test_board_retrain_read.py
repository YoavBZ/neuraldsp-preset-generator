"""brd-rebuild-2's hold, page and read (`learn/board_retrain_read.py` and the n-entry page in `learn/board_page.py`,
unit U4 of the rebuild-retrain plan). The pure page: identical clips share a letter, the letters are balanced within
class, the repeats move every group to another letter, the key re-derives from its seed. Then on the made-up two-root
world of tests/test_board_retrain_run.py (taken through the entry, its clips and scores stubbed, brd-model's and
brd-rebuild's clips and scores beside, brdr-1 and brdr-2 stored): the hold over the searched songs; the page refused
before every seal and the hold; three letters with the fallback off the page; the leak words of both roots; the read
whose deciding row is the first pair alone (the third entry's ranks never change the code); the R8 beside rows; the
void; a held and a stopped cell with no page; the outcome. Test keys are plainly made up; numpy behind importorskip."""

import hashlib
import json
import subprocess
import sys

import pytest

from learn import board as B
from learn import board_page as P
from learn import board_rebuild as RB
from learn import board_rebuild2 as R2
from learn import board_retrain as BT
from learn import board_retrain_read as RD
from learn import board_retrain_run as M
from tests import test_board_retrain_run as TR

REPO = TR.REPO
NAMES = list(BT.ENTRIES)
A, R, MO = BT.REBUILD2, RB.REBUILD, B.MODEL


def test_the_module_imports_no_numpy_or_torch_at_import():
    code = "import sys; import learn.board_retrain_read; print('numpy' in sys.modules, 'torch' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


# --- the n-entry page (pure) -------------------------------------------------------------------------------------------------

def _songs(n):
    return [{"tag": f"made-up-{i:02d}", "class": "clean" if i % 3 else "crunch", "kind": "built"} for i in range(n)]


def _groups(songs, shared=()):
    g = {s["tag"]: [(A,), (R,), (MO,)] for s in songs}
    for t in shared:
        g[t] = [(A,), (R, MO)]
    return g


def test_clip_groups_join_identical_clips_transitively():
    same = {frozenset((A, R)), frozenset((R, MO))}
    assert P.clip_groups(NAMES, lambda a, b: frozenset((a, b)) in same) == [(A, R, MO)]
    assert P.clip_groups(NAMES, lambda a, b: frozenset((a, b)) == frozenset((R, MO))) == [(A,), (R, MO)]
    assert P.clip_groups(NAMES, lambda a, b: False) == [(A,), (R,), (MO,)]


def test_identical_clips_share_a_letter_and_the_key_re_derives_from_its_seed():
    songs = _songs(29)
    shared = ("made-up-03", "made-up-10")
    groups = _groups(songs, shared)
    sit = P.sitting_of(BT.READ)
    items = P.order_items_n(songs, NAMES, groups, B.PAGE_SEED, sit)
    for it in items:
        letters = sorted(tuple(v) for v in it["letters"].values())
        assert letters == sorted(groups[it["tag"]])                             # each group on one letter
        assert len(it["letters"]) == (2 if it["tag"] in shared else 3)
    key = P.key_doc_n(BT.READ, NAMES, BT.REBUILD2_PAIR, items, "made-up", B.PAGE_SEED, sit)
    assert (key["first"], key["second"]) == (A, MO) and key["names"] == NAMES and key["letters"] == 3
    assert P.key_problems_n(key, songs, groups) == []
    assert P.key_problems_n({**key, "seed": B.PAGE_SEED + 1}, songs, groups) != []
    moved = json.loads(json.dumps(key))
    moved["items"][0]["letters"] = dict(reversed(list(moved["items"][0]["letters"].items())))
    a, b = list(moved["items"][0]["letters"])[:2]
    moved["items"][0]["letters"][a], moved["items"][0]["letters"][b] = (moved["items"][0]["letters"][b],
                                                                        moved["items"][0]["letters"][a])
    assert P.key_problems_n(moved, songs, groups) != []
    with pytest.raises(SystemExit):
        P.key_doc_n(BT.READ, NAMES, (A, A), items, "made-up")


@pytest.mark.parametrize("n", [11, 24, 29, 35])
def test_letters_are_balanced_within_class_and_repeats_move_every_group(n):
    songs = _songs(n)
    groups = _groups(songs, ("made-up-01", "made-up-04", "made-up-05")[: n // 10])
    items = P.order_items_n(songs, NAMES, groups, B.PAGE_SEED, P.sitting_of(BT.READ))
    firsts = [it for it in items if not it["repeat_of"]]
    assert len(firsts) == n and len(items) == n + B.REPEATS
    for cls in ("clean", "crunch"):
        for shape in {tuple(sorted(tuple(v) for v in it["letters"].values())) for it in firsts if it["cls"] == cls}:
            mine = [it for it in firsts if it["cls"] == cls and tuple(sorted(tuple(v) for v in it["letters"].values()))
                    == shape]
            for g in shape:
                counts = [sum(it["letters"].get(L) == list(g) for it in mine) for L in sorted(firsts[0]["letters"])
                          if L < chr(ord("A") + len(shape))]
                assert max(counts) - min(counts) <= 1, (cls, g, counts)
    by = {it["card"]: it for it in items}
    reps = [it for it in items if it["repeat_of"]]
    assert sorted(it["cls"] for it in reps) == ["clean", "crunch"]
    for it in reps:
        orig = by[it["repeat_of"]]
        assert it["tag"] == orig["tag"] and it["card"] - orig["card"] >= 4
        for L, g in it["letters"].items():
            assert orig["letters"][L] != g                                       # every group on another letter
    bal = P.letter_balance(items, NAMES)
    assert set(bal) <= {"clean/3 letters", "crunch/3 letters", "clean/2 letters", "crunch/2 letters"}


def test_the_strata_order_keeps_the_balance_and_re_derives():
    songs = _songs(24)
    groups = _groups(songs)
    strata = {s["tag"]: f"made-up-session-{i % 3}" for i, s in enumerate(songs)}
    items = P.order_items_n(songs, NAMES, groups, B.PAGE_SEED, 7, strata)
    key = P.key_doc_n(BT.READ, NAMES, BT.REBUILD2_PAIR, items, "x", B.PAGE_SEED, 7)
    assert P.key_problems_n(key, songs, groups, strata) == []
    for cls in ("clean", "crunch"):
        mine = [it for it in items if not it["repeat_of"] and it["cls"] == cls]
        for n in NAMES:
            counts = [sum(it["letters"][L] == [n] for it in mine) for L in "ABC"]
            assert max(counts) - min(counts) <= 1


def test_shared_presets_play_on_one_letter():
    ents = {"board": {A: {"presets": {"t1": "a" * 64}}, R: {"presets": {"t1": "b" * 64}},
                      MO: {"presets": {"t1": "b" * 64}}},
            "screen": {A: {"presets": {"t2": "c" * 64}}, R: {"presets": {"t2": "d" * 64}},
                       MO: {"presets": {"t2": "e" * 64}}}}
    got = RD.shared_presets(ents, [{"tag": "t1", "root": "board"}, {"tag": "t2", "root": "screen"}])
    assert got == {"t1": [[R, MO]]}


# --- the world: the run's entry, then every clip and score the page plays --------------------------------------------------------

class ReadWorld:
    def __init__(self, tmp, monkeypatch, fail_screen0=False, hold_b=0.95):
        np = pytest.importorskip("numpy")
        self.np = np
        w = self.w = TR.World(tmp, monkeypatch)
        TR.readers_raise(monkeypatch)
        TR.small_budgets(monkeypatch)
        w.fail = {w.stags[0]} if fail_screen0 else set()
        ctx = self.ctx = w.ctx()
        w.through_answers(ctx)
        monkeypatch.undo()                                                       # the page side reads clips and scores
        monkeypatch.setattr(RB, "D0_HASHES", {**RB.D0_HASHES, "leak.json": B.file_sha(w.data / RB.D0_DIR / "leak.json")})
        monkeypatch.setattr(M, "ASSIGN_COUNTS", {BT.NET_NO1: 3, BT.NET_NO24: 3})
        rng = np.random.default_rng(5)
        # brd-rebuild's board entry (the screen one exists), sealed
        rdocs = {t: B.preset_doc(2, {"made-up/knob": str(0.2 + 0.1 * i)}) for i, t in enumerate(w.btags)}
        er, ersha = B.write_entry(R, rdocs, "made-up", w.commit, "built", True, w.board, w.root, rebuilds_di=RB.RECIPE)
        w.ledger[B.entry_key(R)] = {"presets_sha256": er["presets_sha256"], "sha256": ersha}
        # the Songs, every entry's clip and score on both roots
        self.clip = {}
        for t in w.tags:
            root = w.rootp(t)
            sd = B.song_dir(t, root)
            sd.mkdir(parents=True, exist_ok=True)
            np.save(sd / "ref.npy", 0.1 * rng.standard_normal(96000))
            if root == w.sroot:
                (sd / "place.json").write_text(json.dumps({"files": {"songs/ref": B.file_sha(sd / "ref.npy")}}))
            for n in NAMES:
                cp, ap, rp = B.clip_paths(n, t, root)
                cp.parent.mkdir(parents=True, exist_ok=True)
                y = (0.1 * rng.standard_normal(96000)).astype(np.float32)
                np.save(cp, y)
                np.save(ap, y)
                rp.write_text(json.dumps({"entry": n, "tag": t, "j0": {"A": 1.0, "B": 1.0}, "renders": 2}))
        for root, tags in ((w.root, w.btags), (w.sroot, w.stags)):
            for n, b in ((A, hold_b), (R, 1.05), (MO, 1.0)):
                B.score_json(n, root).write_text(json.dumps({"songs": {t: {"j0": b, "j0_by_half": {"A": b, "B": b}}
                                                                       for t in tags}}))
        for rid, code in ((B.DAY1, "BRD-heard"), (B.READ_MODEL, "BRDM-above")):
            B.read_dir(rid, w.root).mkdir(parents=True, exist_ok=True)
            B.read_json(rid, w.root).write_text(json.dumps({"code": code}))
        # brdr-1 (two open board songs) and brdr-2 (two screen songs): brd-rebuild over brd-model heard above on each
        for rid, tags in ((RB.READ_REBUILD, w.btags[:2]), (R2.READ2, w.stags[1:])):
            items = [{"card": i + 1, "id": f"i{i + 1}", "tag": t, "kind": "built", "cls": "clean",
                      "letters": {"A": [R], "B": [MO]}, "repeat_of": None} for i, t in enumerate(tags)]
            B.read_dir(rid, w.root).mkdir(parents=True, exist_ok=True)
            B.key_path(rid, w.root).write_text(json.dumps({"build": "b", "first": R, "second": MO, "items": items}))
            B.answers_path(rid, w.root).write_text(json.dumps({"build": "b", "answers": {
                it["id"]: {"rank": {"A": 1, "B": 2}} for it in items}}))
        for name, v in (("verify", lambda root=None: []), ("require_board_seal", lambda *a, **k: None),
                        ("require_seal", lambda *a, **k: None)):
            monkeypatch.setattr(B, name, v)

        def fake_mp4(y, out, cache):
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(b"made-up-clip " + hashlib.sha256(np.asarray(y).tobytes()).hexdigest().encode())
            return B.file_sha(out)
        monkeypatch.setattr(P, "write_mp4", fake_mp4)

    def same_clip(self, t, a, b):
        """Make entry b's clip of song t entry a's (identical clips)."""
        root = self.w.rootp(t)
        B.clip_paths(b, t, root)[0].write_bytes(B.clip_paths(a, t, root)[0].read_bytes())

    def answers(self, key, rank, path):
        """Answers ranking each card's letters by `rank` ({name: rank}; a shared letter takes its first name's)."""
        ans = {"device": "headphones"}
        for it in key["items"]:
            raw = {L: min(rank[n] for n in g) for L, g in it["letters"].items()}
            dense = {v: i + 1 for i, v in enumerate(sorted(set(raw.values())))}   # ranks 1..k on a k-letter card
            ans[it["id"]] = {"rank": {L: dense[v] for L, v in raw.items()}}
        path.write_text(json.dumps({"build": key["build"], "answers": ans}))
        return path


def _page(rw):
    RD.do_hold(rw.ctx)
    return RD.do_page(rw.ctx)


def test_hold_page_read_outcome_over_two_roots(tmp_path, monkeypatch, capsys):
    rw = ReadWorld(tmp_path, monkeypatch)
    w, ctx = rw.w, rw.ctx
    rw.same_clip(w.btags[1], MO, R)                                              # brd-rebuild's clip = brd-model's
    with pytest.raises(SystemExit, match="hold is not checked"):
        RD.do_page(ctx)
    hold = RD.do_hold(ctx)
    assert hold["songs"] == 6 and not hold["hold"] and hold["tags"] == sorted(w.tags)
    assert set(hold["beside"]["groups"]) >= {"board root", "screen root", "clean", "crunch", f"net {BT.NET_NO1}"}
    assert hold["beside"]["vs_rebuild"]["all"]["mean"] < 0
    with pytest.raises(SystemExit, match="checked once"):
        RD.do_hold(ctx)
    key = RD.do_page(ctx)
    out = capsys.readouterr().out
    assert "heard before" in out                                                 # R8 d, printed before the sitting
    assert key["names"] == NAMES and (key["first"], key["second"]) == (A, MO) and key["letters"] == 3
    assert P.first_hearings(key["items"]) == 6 and len(key["items"]) == 8
    assert key["roots"] == {**{t: "board" for t in w.btags}, **{t: "screen" for t in w.stags}}
    for it in key["items"]:
        n_letters = 2 if it["tag"] == w.btags[1] else 3
        assert len(it["letters"]) == n_letters
        if it["tag"] == w.btags[1]:
            assert sorted(map(sorted, it["letters"].values())) == sorted([[A], sorted([R, MO])])
    songs = [{"tag": t, "kind": "built", "class": c, "status": "x"} for t, c in
             [(s["tag"], s["cls"]) for s in M.songs(ctx)]]
    groups = {t: [tuple(g) for g in v] for t, v in key["groups"].items()}
    assert P.key_problems_n(key, songs, groups, key["strata"]) == []           # the key re-derives from its seed
    text = P.text_part((B.page_dir(BT.READ, w.root) / "index.html").read_text())
    words = {*w.tags, A, R, MO, "rebuild", "retrain", "stemfit", "made-up-session-0", "made-up-session-s1",
             "made-up-unit-0", "made-up-label-1"}
    assert B.leaks(text, words) == []                                            # the leak words of both roots
    with pytest.raises(SystemExit, match="built once"):
        RD.do_page(ctx)
    af = rw.answers(key, {A: 1, R: 3, MO: 2}, tmp_path / "answers.json")
    r = RD.do_read(ctx, af, sim_draws=0)
    assert r["code"] == "BRDT-above" and r["rows"]["all"]["cards"] == 6 and r["provisional"]
    assert r["state"] == {"stopped": False, "held": False, "read": True, "reading": B.HEARD_ABOVE, "real": B.NO_REAL}
    bs = r["beside"]
    assert bs["over_rebuild"]["above"] == 6 and bs["product"]["fallback_ties"] == 0
    rec = bs["recognition"]
    assert rec["songs"] == 3 and rec["earlier_share"] == 1.0 and rec["row"]["below"] == 3 and len(rec["flips"]) == 3
    assert rec["flag"]                                                            # every song flipped
    assert set(bs["groups"]) >= {"board root", "screen root"} and bs["by_session"] and bs["per_song"]
    assert r["section7"]["item"] is None and r["home_ground"]["table"] == "BRDT"
    assert B.read_log(w.root)[-1]["code"] == "BRDT-above"
    with pytest.raises(SystemExit, match="read once|read.json exists"):
        RD.do_read(ctx, af, sim_draws=0)
    text = RD.do_outcome(ctx)
    assert text.startswith("BRDT-above") and "provisional" in text and "recognition check" in text
    assert "product row" in text and "home ground (printed with every BRDT cell)" in text
    assert f"{BT.KEY_READ_OUT}: " in text and "FLAGGED" in text
    assert RD.HOLD_SCOPE in text                                                 # the hold's scope, unlike BRDR's


def test_the_deciding_row_is_the_first_pair_alone(tmp_path, monkeypatch):
    """Two sittings that rank brd-rebuild-2 over brd-model alike and brd-rebuild opposite: the same code and all row;
    only the beside row brd-rebuild-2 over brd-rebuild changes."""
    out = []
    for name, rank in (("a", {A: 1, MO: 2, R: 3}), ("b", {A: 2, MO: 3, R: 1})):
        rw = ReadWorld(tmp_path / name, monkeypatch)
        key = _page(rw)
        out.append(RD.do_read(rw.ctx, rw.answers(key, rank, tmp_path / f"{name}.json"), sim_draws=0))
        monkeypatch.undo()
    a, b = out
    assert a["code"] == b["code"] == "BRDT-above"
    assert a["rows"]["all"] == b["rows"]["all"]
    assert a["beside"]["over_rebuild"]["reading"] == B.HEARD_ABOVE
    assert b["beside"]["over_rebuild"]["reading"] == B.HEARD_BELOW


def test_a_fallback_is_off_the_page_out_of_the_hold_and_a_tie_in_the_product_row(tmp_path, monkeypatch):
    rw = ReadWorld(tmp_path, monkeypatch, fail_screen0=True)
    w, ctx = rw.w, rw.ctx
    fb = w.stags[0]
    hold = RD.do_hold(ctx)
    assert hold["fallbacks"] == [fb] and fb not in hold["tags"] and hold["songs"] == 5
    assert hold["beside"]["per_song"][fb]["fallback"] == M.FALLBACK_REASONS[0]
    key = RD.do_page(ctx)
    assert key["fallbacks"] == [fb] and fb not in {it["tag"] for it in key["items"]}
    assert P.first_hearings(key["items"]) == 5
    r = RD.do_read(ctx, rw.answers(key, {A: 1, R: 2, MO: 3}, tmp_path / "a.json"), sim_draws=0)
    assert r["rows"]["all"]["cards"] == 5 and r["fallbacks"] == [fb]
    p = r["beside"]["product"]
    assert p["fallback_ties"] == 1 and p["same_preset_ties"] == 0 and p["cards"] == 6 and p["ties"] == 1
    assert p["above"] == 5
    assert "fallbacks (brd-model's preset, off the page, O4): 1" in RD.do_outcome(ctx)


def test_a_searched_song_with_brd_models_preset_is_a_tie_in_the_product_row(tmp_path, monkeypatch):
    """Review C's note: a searched song whose brd-rebuild-2 clip is brd-model's shares their letter, leaves the deciding
    row, and counts as a tie in the product row beside the O4 fallbacks."""
    rw = ReadWorld(tmp_path, monkeypatch, fail_screen0=True)
    w, ctx = rw.w, rw.ctx
    same = w.btags[0]
    rw.same_clip(same, MO, A)
    RD.do_hold(ctx)
    key = RD.do_page(ctx)
    r = RD.do_read(ctx, rw.answers(key, {A: 1, R: 2, MO: 3}, tmp_path / "a.json"), sim_draws=0)
    assert r["rows"]["all"]["cards"] == 4 and r["rows"]["all"]["same_letter"] == 1
    p = r["beside"]["product"]
    assert p["fallback_ties"] == 1 and p["same_preset_ties"] == 1 and p["same_preset_tags"] == [same]
    assert p["cards"] == 6 and p["ties"] == 2 and p["above"] == 4
    assert "the 1 searched songs whose preset equals brd-model's" in RD.do_outcome(ctx)
    assert RD.product_row([], ()) is None


def test_page_refuses_before_every_seal(tmp_path, monkeypatch):
    rw = ReadWorld(tmp_path, monkeypatch)
    w, ctx = rw.w, rw.ctx
    sealed = w.ledger.pop(BT.KEY_ENTRY)
    with pytest.raises(SystemExit, match=BT.KEY_ENTRY):
        RD.do_hold(ctx)
    w.ledger[BT.KEY_ENTRY] = sealed
    r_seal = w.ledger.pop(B.entry_key(R))
    with pytest.raises(SystemExit, match=B.entry_key(R)):
        RD.do_hold(ctx)
    w.ledger[B.entry_key(R)] = r_seal
    RD.do_hold(ctx)
    decl = w.ledger.pop(BT.KEY)
    with pytest.raises(SystemExit, match="the declaration first"):
        RD.do_page(ctx)
    w.ledger[BT.KEY] = decl
    w.ledger[R2.KEY2_ENTRY] = {**w.ledger[R2.KEY2_ENTRY], "model": {"presets_sha256": "f" * 64, "sha256": "f" * 64}}
    with pytest.raises(SystemExit, match="not the one"):
        RD.do_page(ctx)
    assert not B.key_path(BT.READ, w.root).exists()


def test_a_hold_is_coded_brdt_held_without_a_page_until_the_user_asks(tmp_path, monkeypatch):
    rw = ReadWorld(tmp_path, monkeypatch, hold_b=1.4)
    w, ctx = rw.w, rw.ctx
    hold = RD.do_hold(ctx)
    assert hold["hold"] and hold["row"]["mean"] > 0.1
    with pytest.raises(SystemExit, match="BRDT-held"):
        RD.do_page(ctx)
    with pytest.raises(SystemExit, match="no answers"):
        RD.do_read(ctx, tmp_path / "x.json")
    r = RD.do_read(ctx)
    assert r["code"] == "BRDT-held" and r["state"] == {"stopped": False, "held": True}
    assert r["section7"]["item"] == 1
    text = RD.do_outcome(ctx)
    assert text.startswith("BRDT-held") and "not an ear result" in text and "section 7: item 1" in text
    with pytest.raises(SystemExit, match="read once|read.json exists"):
        RD.do_read(ctx)


def test_the_users_ask_overrides_the_hold(tmp_path, monkeypatch):
    rw = ReadWorld(tmp_path, monkeypatch, hold_b=1.4)
    ctx = rw.ctx
    RD.do_hold(ctx)
    doc = RD.do_hold(ctx, user_yes="made-up: play it anyway")
    assert doc["user_yes"]["said"]
    key = RD.do_page(ctx)
    assert key["hold_sha256"] == B.file_sha(RD.hold_path(rw.w.root))


def test_a_coded_stop_is_brdt_stopped_with_no_page(tmp_path, monkeypatch):
    rw = ReadWorld(tmp_path, monkeypatch)
    w, ctx = rw.w, rw.ctx
    rec = BT.stop_record(BT.STOP_REASONS[1], {"kept_step": {BT.NET_NO1: 0}}, "nets")
    BT.pairs_root(w.data).mkdir(parents=True, exist_ok=True)
    (BT.pairs_root(w.data) / "STOPPED.json").write_text(json.dumps(rec))
    r = RD.do_read(ctx)
    assert r["code"] == "BRDT-stopped" and r["stop"]["reason"] == BT.STOP_REASONS[1] and r["section7"]["item"] == 1
    assert "the stop:" in RD.do_outcome(ctx)


def test_under_85_percent_answered_is_void(tmp_path, monkeypatch):
    rw = ReadWorld(tmp_path, monkeypatch)
    key = _page(rw)
    af = tmp_path / "short.json"
    af.write_text(json.dumps({"build": key["build"], "answers": {key["items"][0]["id"]: {"rank": {"A": 1}}}}))
    with pytest.raises(SystemExit, match="BRDT-void"):
        RD.do_read(rw.ctx, af, sim_draws=0)
    assert B.read_log(rw.w.root)[-1]["event"] == "void" and not B.read_json(BT.READ, rw.w.root).exists()
