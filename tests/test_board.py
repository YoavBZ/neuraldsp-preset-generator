"""The board's core (`learn/board.py`, docs/board-plan.md; ledger `board` `phase_board`): tags, paths, board.json's
schema (one guitar a part), entries, the manifest and the seals, the self-built draw on a synthetic pool, the read's
rows, BRD_TABLE and its guard, leaks, and the power table (numpy, behind importorskip). Pure: no numpy at import; test
keys are plainly made up."""

import copy
import hashlib
import json
import pathlib
import random

import pytest

from learn import board as B

REPO = pathlib.Path(__file__).resolve().parents[1]


# --- helpers ------------------------------------------------------------------------------------------------------------

def _seen(kind="built"):
    if kind == "built":
        return {"models": ["made-up-model"], "lender_session": "made-up-session", "label_source": "c2 label made-up",
                "carrier_recipe": B.CARRIER_TRUE}
    return {"models": [], "lender_session": None, "label_source": None, "carrier_recipe": None}


def _built(i, cls="clean", status="open"):
    return {"tag": B.tag(f"made-up-unit-{i}"), "kind": "built", "class": cls, "span": [0.0, 10.0],
            "excerpt": [0.0, 10.0], "carrier": B.CARRIER_TRUE, "seen_by": _seen(), "added_in": 1, "status": status}


def _real(title="Made-Up Song", artist="Made-Up Band", part="solo", guitar=None, leads=1, cls="crunch"):
    return {"tag": B.tag(B.real_key(artist, title, part, guitar)), "kind": "real", "title": title, "artist": artist,
            "part": part, "leads": leads, "guitar": guitar, "class": cls, "span": [12.0, 40.0],
            "excerpt": [20.0, 30.0], "carrier": None, "seen_by": _seen("real"), "added_in": 1, "status": "open"}


def _board(songs=None, sealed=False):
    if songs is None:
        songs = [_built(i, "clean" if i % 2 else "crunch") for i in range(12)] + [_real()]
    return {"schema": B.SCHEMAS["board"], "version": 1, "sealed": sealed,
            "seeds": {"draw": B.BOARD_SEED, "pages": B.PAGE_SEED, "sim": B.SIM_SEED}, "songs": songs}


def _entry(board, name=B.NOW, scope="all", candidate=True, **kw):
    pre = {t: hashlib.sha256(t.encode()).hexdigest() for t in B.live_tags(board, scope)}
    e = {"schema": B.SCHEMAS["entry"], "name": name, "about": "made up", "commit": "a" * 40, "date": "2026-11-29",
         "scope": scope, "product_candidate": candidate, "rebuilds_di": None, "presets": pre,
         "presets_sha256": B.presets_sha(pre)}
    e.update(kw)
    return e


# --- names, keys, seeds ---------------------------------------------------------------------------------------------------

def test_names_keys_and_seeds_are_the_declared_ones():
    assert (B.NOW, B.CEIL) == ("brd-now", "brd-ceil")
    assert B.DAY1_PAIR == ("brd-ceil", "brd-now") and B.DAY1_LETTERS == 2
    assert B.KEYS == ("phase_board", "phase_board_draw", "phase_board_now", "phase_board_ceil", "phase_board_seal",
                      "phase_board_day1_key", "phase_board_day1_outcome")
    assert (B.BOARD_SEED, B.PAGE_SEED, B.SIM_SEED) == (20262101, 20262102, 20262103)
    assert B.ENTRY_RE.match("brd-model") and B.ENTRY_RE.match("brd-made-up-3")
    assert not B.ENTRY_RE.match("E0") and not B.ENTRY_RE.match("brd-") and not B.ENTRY_RE.match("brd-Now")


def test_amps_are_the_pipelines():
    from learn import pipeline_review as PR

    assert B.AMPS == PR.AMPS


def test_the_seeds_are_used_nowhere_else():
    hits = []
    for d in ("learn", "scripts", "tests", "research"):
        for p in (REPO / d).rglob("*.py"):
            if p.name in ("board.py", "test_board.py"):
                continue
            if "202621" in p.read_text(errors="ignore"):
                hits.append(str(p.relative_to(REPO)))
    assert not hits


def test_tag_is_12_hex_seeded_and_two_leads_get_two_tags():
    t = B.tag("made-up-unit-1")
    assert B.HEX12.match(t) and t == hashlib.sha256(b"20262101|made-up-unit-1").hexdigest()[:12]
    assert B.tag("made-up-unit-1", seed=1) != t
    a = B.tag(B.real_key("Made-Up Band", "Made-Up Song", "outro", "player one"))
    b = B.tag(B.real_key("Made-Up Band", "Made-Up Song", "outro", "player two"))
    assert a != b


def test_paths_sit_under_the_board_root(tmp_path):
    r = B.board_root(tmp_path)
    assert r == tmp_path / "board"
    assert B.board_root() == pathlib.Path("~/ndsp-presets/board").expanduser()
    t = B.tag("made-up-unit-1")
    assert B.song_dir(t, r) == r / "songs" / t and B.truth_dir(t, r) == r / "truth" / t
    assert B.preset_path(B.NOW, t, r) == r / "entries" / "brd-now" / "presets" / f"{t}.json"
    assert B.key_path(B.DAY1, r) == r / "reads" / "day1" / "key.json"
    assert B.reads_log(r) == r / "reads.jsonl" and B.manifest_path(r) == r / "manifest.sha256"
    with pytest.raises(ValueError):
        B.entry_dir("../truth", r)
    with pytest.raises(ValueError):
        B.read_dir("../x", r)


# --- board.json -----------------------------------------------------------------------------------------------------------

def test_a_valid_board_has_no_problems():
    assert B.board_problems(_board()) == []
    c = B.counts(_board())
    assert c["built"] == 12 and c["real"] == 1 and c["open_built"] == 12


def test_a_multi_lead_song_without_its_guitar_is_refused():
    hc = _real(title="Hotel California", artist="Eagles", part="outro section", leads=1)   # the user's list holds it
    why = B.song_refusal(hc)
    assert why and "more than one lead guitar" in why
    assert "more than one lead guitar" in B.song_refusal(_real(leads=2))
    assert any("more than one lead guitar" in w for w in B.board_problems(_board([_built(0), hc])))
    assert B.song_refusal(_real(title="Hotel California", artist="Eagles", part="outro section",
                                guitar="made-up player one", leads=2)) is None


def test_two_leads_are_two_parts_never_merged():
    one = _real(title="Hotel California", artist="Eagles", part="outro section", guitar="made-up player one", leads=2)
    two = _real(title="Hotel California", artist="Eagles", part="outro section", guitar="made-up player two", leads=2)
    assert B.board_problems(_board([_built(0), one, two])) == []
    same = copy.deepcopy(one)
    same["tag"] = "0" * 12
    assert any("same part and guitar" in w for w in B.board_problems(_board([_built(0), one, same])))
    for merged in ("player one and player two", "both", "one & two", "one/two", "one, two"):
        assert "one player or lead" in B.song_refusal(
            _real(title="Hotel California", artist="Eagles", part="outro", guitar=merged, leads=2))


def test_song_records_are_checked_field_by_field():
    b = _built(0)
    assert B.song_refusal(b) is None
    for k, v, frag in (("tag", "xyz", "12 hex"), ("class", "heavy", "class"), ("status", "maybe", "status"),
                       ("excerpt", [0.0, 4.5], "10 s"), ("title", "Made-Up Title", "no title"),
                       ("carrier", None, "carrier"), ("added_in", 0, "added_in")):
        bad = dict(b, **{k: v})
        assert frag in B.song_refusal(bad), k
    r = _real()
    assert B.song_refusal(dict(r, leads=None)) and B.song_refusal(dict(r, artist=""))
    assert "12 hex" in B.song_refusal(dict(r, tag="Z" * 12))


def test_seen_by_records_the_models_the_lender_the_label_source_and_the_carrier_recipe():
    b = _built(0)
    for k in ("models", "lender_session", "label_source", "carrier_recipe"):
        s = dict(b["seen_by"])
        del s[k]
        assert k in B.song_refusal(dict(b, seen_by=s))
    assert "label_source" in B.song_refusal(dict(b, seen_by=dict(b["seen_by"], label_source="")))
    assert "carrier recipe" in B.song_refusal(dict(b, seen_by=dict(b["seen_by"], carrier_recipe=None)))
    assert B.song_refusal(_real()) is None          # a real song's carrier waits (amendment 5)


def test_the_board_document_is_checked():
    bd = _board()
    assert "seeds" in " ".join(B.board_problems(dict(bd, seeds={"draw": 1})))
    assert B.board_problems(dict(bd, schema="x"))
    twice = _board([_built(0), _built(0)])
    assert any("tag twice" in w for w in B.board_problems(twice))
    late = _board([dict(_built(0), added_in=2)])
    assert any("later version" in w for w in B.board_problems(late))


# --- what an entry sees ---------------------------------------------------------------------------------------------------

def test_entry_inputs_hold_the_song_and_its_span_and_never_the_truth_or_a_carrier(tmp_path):
    root = B.board_root(tmp_path)
    bd = _board()
    real = bd["songs"][-1]
    d = B.song_dir(real["tag"], root)
    d.mkdir(parents=True)
    (d / "source.json").write_text(json.dumps({"path": str(tmp_path / "made-up-song-file"), "sha256": "b" * 64}))
    for s in bd["songs"]:
        got = B.entry_inputs(bd, s["tag"], root)
        flat = json.dumps(got)
        assert "truth" not in flat and "carrier" not in flat and "seen_by" not in flat
        assert set(got) <= {"tag", "kind", "song", "sha256", "span", "title", "artist", "part", "guitar",
                            "class_answer"}
        if s["kind"] == "built":
            assert got["song"] == str(B.song_dir(s["tag"], root) / "song.wav") and got["class_answer"] == s["class"]
            assert "title" not in got
        else:
            assert got["title"] == "Made-Up Song" and got["song"].endswith("made-up-song-file")
    drop = _board([_built(0, status="dropped")])
    with pytest.raises(SystemExit):
        B.entry_inputs(drop, drop["songs"][0]["tag"], root)


# --- entries --------------------------------------------------------------------------------------------------------------

def test_entries_cover_every_live_song_and_are_never_overwritten():
    bd = _board()
    assert B.entry_refusal(_entry(bd), bd) is None
    assert "never overwritten" in B.entry_refusal(_entry(bd), bd, existing=[B.NOW])
    e = _entry(bd)
    t = next(iter(e["presets"]))
    del e["presets"][t]
    e["presets_sha256"] = B.presets_sha(e["presets"])
    assert "no preset" in B.entry_refusal(e, bd)
    e = _entry(bd)
    e["presets"]["0" * 12] = "c" * 64
    e["presets_sha256"] = B.presets_sha(e["presets"])
    assert "outside the board" in B.entry_refusal(e, bd)
    assert "presets_sha256" in B.entry_refusal(_entry(bd, presets_sha256="d" * 64), bd)
    assert "40-hex" in B.entry_refusal(_entry(bd, commit="abc"), bd)
    assert "entry name" in B.entry_refusal(_entry(bd, name="E0"), bd)


def test_brd_ceil_is_self_built_only_and_never_a_candidate():
    bd = _board()
    assert B.entry_refusal(_entry(bd, B.CEIL, "built", False), bd) is None
    assert "ceiling" in B.entry_refusal(_entry(bd, B.CEIL, "all", False), bd)
    assert "ceiling" in B.entry_refusal(_entry(bd, B.CEIL, "built", True), bd)
    e = _entry(bd, B.CEIL, "built", False)
    real = bd["songs"][-1]["tag"]
    e["presets"][real] = "e" * 64
    e["presets_sha256"] = B.presets_sha(e["presets"])
    assert "scope" in B.entry_refusal(e, bd)


def test_a_dropped_song_needs_no_preset_and_a_spare_does():
    songs = [_built(0, status="dropped"), _built(1, status="spare"), _built(2)]
    bd = _board(songs)
    e = _entry(bd)
    assert songs[0]["tag"] not in e["presets"] and songs[1]["tag"] in e["presets"]
    assert B.entry_refusal(e, bd) is None


def test_a_made_up_third_entry_goes_through_the_same_checks():
    bd = _board()
    e = _entry(bd, "brd-made-up-3")
    assert B.entry_refusal(e, bd, existing=[B.NOW, B.CEIL]) is None


def test_carrier_flags_name_the_songs_an_entry_rebuilds_like_the_carrier():
    bd = _board()
    bd["songs"][-1]["seen_by"]["carrier_recipe"] = "made-up-rebuild"
    assert B.carrier_flags({"rebuilds_di": "made-up-rebuild"}, bd) == [bd["songs"][-1]["tag"]]
    assert B.carrier_flags({"rebuilds_di": None}, bd) == []
    assert len(B.carrier_flags({"rebuilds_di": B.CARRIER_TRUE}, bd)) == 12


# --- the manifest and the seals -------------------------------------------------------------------------------------------

def _write_board(tmp_path, bd):
    root = B.board_root(tmp_path)
    root.mkdir(parents=True)
    B.board_json(root).write_text(json.dumps(bd))
    B.draw_json(root).write_text("{}")
    for s in bd["songs"]:
        d = B.song_dir(s["tag"], root)
        d.mkdir(parents=True)
        (d / "song.wav").write_bytes(s["tag"].encode())
        if s["kind"] == "built":
            t = B.truth_dir(s["tag"], root)
            t.mkdir(parents=True)
            (t / "preset.json").write_text("{}")
    return root


def test_verify_passes_on_a_sealed_board_and_names_every_change(tmp_path):
    bd = _board([_built(i, "clean" if i % 2 else "crunch") for i in range(12)], sealed=True)
    root = _write_board(tmp_path, bd)
    sha = B.write_manifest(root)
    assert sha == B.file_sha(B.manifest_path(root)) and B.verify(root) == []
    with pytest.raises(SystemExit):
        B.write_manifest(root)
    m = B.parse_manifest(B.manifest_path(root).read_text())
    assert "board.json" in m and "draw.json" in m and any(k.startswith("truth/") for k in m)
    assert not any(k.startswith(("entries/", "reads")) for k in m)
    t = bd["songs"][0]["tag"]
    (B.song_dir(t, root) / "song.wav").write_bytes(b"changed")
    (B.song_dir(t, root) / "extra.npy").write_bytes(b"x")
    bad = B.verify(root)
    assert any("song.wav" in w and "is not the manifest's" in w for w in bad)
    assert any("extra.npy" in w and "not in the manifest" in w for w in bad)


def test_verify_wants_a_seal_and_at_least_12_open_self_built_songs(tmp_path):
    bd = _board([_built(i) for i in range(11)] + [_built(11, status="spare")], sealed=False)
    root = _write_board(tmp_path, bd)
    B.write_manifest(root)
    bad = B.verify(root)
    assert "board.json is not sealed" in bad and any("11 open self-built songs" in w for w in bad)


def test_seal_refusal_wants_the_branch_seal():
    sha = "f" * 64
    assert "no phase_board_draw" in B.seal_refusal({}, B.KEY_DRAW, sha)
    assert "is not phase_board_draw" in B.seal_refusal({B.KEY_DRAW: {"sha256": "0" * 64}}, B.KEY_DRAW, sha)
    assert B.seal_refusal({B.KEY_DRAW: {"sha256": sha}}, B.KEY_DRAW, sha) is None
    assert B.seal_refusal({B.KEY_NOW: {"presets_sha256": sha}}, B.KEY_NOW, sha, "presets_sha256") is None
    led = json.dumps({"tests": [{"test_id": "board", B.KEY: {"x": 1}}]})
    assert B.entry_of(led)[B.KEY] == {"x": 1} and B.entry_of("not json") is None


# --- the draw -------------------------------------------------------------------------------------------------------------

def _pool(n_per_class=14, seed=7):
    """A made-up pool: n units a class over sessions and DI files; labels from every unit on every amp; one lender a
    unit with its own section over four lender sessions."""
    rng = random.Random(seed)
    pool, labels, lends = [], [], {}
    for c in B.CLASSES:
        for i in range(n_per_class):
            u = f"made-up-{c}-{i}"
            grp = f"session-{c}-{i // 2}"
            pool.append({"unit": u, "set": rng.choice(B.SETS), "cls": c, "cluster": f"di-{c}-{i}", "group": grp,
                         "who": f"band-{c}-{i // 2}", "band": f"band-{c}-{i // 2}", "mild": True,
                         "activity": {"A": 0.9, "B": 0.95}, "scope": None, "sealed": [], "models": ["made-up-model"]})
            for a in B.AMPS:
                labels.append({"unit": u, "amp": a, "cls": c, "cluster": f"di-{c}-{i}", "who": f"band-{c}-{i // 2}",
                               "band": f"band-{c}-{i // 2}", "source": "c2", "key": f"{u}|{a}", "sha": "a" * 64})
            lends[u] = {"example": i, "section": f"sec-{c}-{i}", "session": f"lsess-{i % 4}", "band": "made-up",
                        "vocals": False, "metal": False}
    return pool, labels, lends


def test_the_draw_meets_every_limit_and_is_seed_stable():
    pool, labels, lends = _pool()
    d = B.board_draw(pool, labels, lends)
    assert B.draw_refusal(d["songs"]) is None
    kept = [s for s in d["songs"] if s["role"] == "kept"]
    assert len(kept) == 12 and len(d["songs"]) == 16
    assert {c: sum(s["cls"] == c for s in kept) for c in B.CLASSES} == {"clean": 6, "crunch": 6}
    assert sorted({a: sum(s["amp"] == a for s in kept) for a in B.AMPS}.values()) == [4, 4, 4]
    assert len({s["cluster"] for s in d["songs"]}) == 16
    assert max(d["spread"]["groups"].values()) <= 2
    assert len({s["lender"]["section"] for s in d["songs"]}) == 16
    assert max(d["spread"]["lender_sessions"].values()) - min(d["spread"]["lender_sessions"].values()) <= 1
    for s in d["songs"]:
        assert s["label"]["cluster"] != s["cluster"] and s["label"]["who"] != s["who"]
        assert s["tag"] == B.tag(s["unit"]) and B.seen_by_refusal(s["seen_by"], "built") is None
        assert s["seen_by"]["label_source"].startswith("c2 label ")
    assert B.board_draw(pool, labels, lends) == d
    assert B.board_draw(pool, labels, lends, seed=B.BOARD_SEED + 99)["songs"] != d["songs"]
    json.dumps(d)


def test_the_draw_counts_every_filter_by_name():
    pool, labels, lends = _pool(24)
    bad = [("set", "cap1"), ("cls", "heavy"), ("band", "Silent Waves"), ("mild", False), ("activity", {"A": 0.5, "B": 1}),
           ("scope", "drop"), ("sealed", ["V-real"]), ("sealed", ["route-3 fresh draw"])]
    for i, (k, v) in enumerate(bad):
        pool[i] = dict(pool[i], cls="crunch" if k != "cls" else v, **({k: v} if k != "cls" else {}))
    lends[pool[10]["unit"]] = dict(lends[pool[10]["unit"]], vocals=None)
    lends[pool[11]["unit"]] = dict(lends[pool[11]["unit"]], metal=True)
    del lends[pool[12]["unit"]]
    d = B.board_draw(pool, labels, lends)
    left = d["left_out"]
    for why in ("not GOAT, BKS or the panel", "not clean or crunch", "Silent Waves or Drowning",
                "crunch over its set's median drive", "a half under 0.8 active", "not Keep on a scope page",
                "sealed: V-real", "sealed: route-3 fresh draw", "lender has drawn vocals (or unknown)",
                "lender is a catalogue-metal band (or unknown)", "no stored lender"):
        assert left.get(why) == 1, why
    assert d["sealed_overlap"]["V-real"] == 1 and d["sealed_overlap"]["NS"] == 0
    drawn = {s["unit"] for s in d["songs"]}
    assert not drawn & {pool[i]["unit"] for i in (*range(len(bad)), 10, 11, 12)}


def test_a_short_pool_refuses_and_prints_the_shortfall():
    pool, labels, lends = _pool(7)              # 7 a class: 8 needed
    with pytest.raises(B.DrawShort, match="short.*7 eligible units for 8 songs"):
        B.board_draw(pool, labels, lends)


def test_the_draw_never_relaxes_a_limit():
    pool, labels, lends = _pool(14)
    for u in pool:                               # every unit in one of two sessions: at most 4 songs can be drawn
        u["group"] = f"one-of-two-{u['cls']}-{int(u['unit'].rsplit('-', 1)[1]) % 2}"
    with pytest.raises(B.DrawShort, match="no draw met the limits in 50 attempts"):
        B.board_draw(pool, labels, lends, tries=50)
    pool, labels, lends = _pool(14)              # every label from the unit's own band: no true preset fits
    labels = [dict(lb, who="one-band") for lb in labels]
    for u in pool:
        u["who"] = "one-band"
    with pytest.raises(B.DrawShort, match="0 eligible"):
        B.board_draw(pool, labels, lends)
    pool, labels, lends = _pool(14)              # crunch labels on one amp only: 4/4/4 can't be met
    labels = [lb for lb in labels if lb["cls"] == "clean" or lb["amp"] == "pr12"]
    with pytest.raises(B.DrawShort):
        B.board_draw(pool, labels, lends, tries=50)


def test_the_draw_wants_the_seen_by_models_and_known_sealed_names():
    pool, labels, lends = _pool()
    p = [dict(u) for u in pool]
    del p[0]["models"]
    with pytest.raises(SystemExit, match="seen_by models"):
        B.board_draw(p, labels, lends)
    p = [dict(u) for u in pool]
    p[0]["sealed"] = ["made-up list"]
    with pytest.raises(SystemExit, match="is not one of"):
        B.board_draw(p, labels, lends)


def test_draw_refusal_names_each_broken_limit():
    pool, labels, lends = _pool()
    songs = B.board_draw(pool, labels, lends)["songs"]
    s = copy.deepcopy(songs)
    s[0]["role"] = "spare"
    assert "kept" in B.draw_refusal(s)
    s = copy.deepcopy(songs)
    s[1]["cluster"] = s[0]["cluster"]
    assert "cluster" in B.draw_refusal(s)
    s = copy.deepcopy(songs)
    s[1]["lender"]["section"] = s[0]["lender"]["section"]
    assert "lender section" in B.draw_refusal(s)
    s = copy.deepcopy(songs)
    s[0]["label"]["who"] = s[0]["who"]
    assert "own DI file" in B.draw_refusal(s)


# --- the read and BRD_TABLE -------------------------------------------------------------------------------------------------

def _card(i, first_rank, second_rank, kind="built", cls="clean", repeat=False, j0=(0.8, 1.0), artist=None):
    a, b = B.DAY1_PAIR
    item = {"letters": {"A": [a], "B": [b]} if i % 2 else {"A": [b], "B": [a]}}
    heard = None if first_rank is None else {a: {"rank": first_rank, "close": 2}, b: {"rank": second_rank, "close": 1}}
    return {"tag": B.tag(f"made-up-unit-{i}"), "kind": kind, "cls": cls, "artist": artist, "repeat": repeat,
            "item": item, "heard": heard, "j0": {a: j0[0], b: j0[1]} if kind == "built" else None}


def test_the_guard_passes_and_every_reachable_pair_hits_one_cell():
    assert B.table_problems() == []
    assert [c["code"] for c in B.BRD_TABLE] == ["BRD-void", "BRD-inverted", "BRD-not-heard", "BRD-heard"]
    assert all(c["best"] == B.NOW for c in B.BRD_TABLE)
    assert B.brd_code(False, B.HEARD_ABOVE) == "BRD-void"
    assert B.brd_code(True, B.HEARD_ABOVE) == "BRD-heard"
    assert B.brd_code(True, B.HEARD_BELOW) == "BRD-inverted"
    assert B.brd_code(True, B.NOT_KNOWN) == "BRD-not-heard"
    assert "Never 'failed'" in next(c for c in B.BRD_TABLE if c["code"] == "BRD-not-heard")["then"]


@pytest.mark.parametrize("drop", range(4))
def test_the_guard_fails_on_a_removed_cell(drop):
    t = tuple(c for i, c in enumerate(B.BRD_TABLE) if i != drop)
    assert any("no cell" in w for w in B.table_problems(t))
    with pytest.raises(SystemExit):
        for s in B.reachable():
            B.brd_code(s["read"], s["reading"], t)


def test_the_guard_fails_on_an_overlap_a_dead_cell_or_another_best():
    over = B.BRD_TABLE + ({"code": "BRD-extra", "match": {"read": True}, "best": B.NOW},)
    assert any("hits" in w for w in B.table_problems(over))
    dead = B.BRD_TABLE + ({"code": "BRD-dead", "match": {"read": "never"}, "best": B.NOW},)
    assert "BRD-dead is never reached" in B.table_problems(dead)
    other = tuple(dict(c, best=B.CEIL) if c["code"] == "BRD-heard" else c for c in B.BRD_TABLE)
    assert any("current best" in w for w in B.table_problems(other))


def test_min_read_is_r1s_rule():
    assert B.min_read(14) == 12 and B.min_read(12) == 11 and B.min_read(20) == 17


def test_read_rows_read_songs_as_clusters_first_hearings_only():
    cards = [_card(i, 1, 2, cls="clean" if i % 2 else "crunch") for i in range(12)]
    cards += [_card(0, 2, 1, repeat=True), _card(1, 2, 1, repeat=True)]       # repeats: never counted
    rows = B.read_rows(cards, *B.DAY1_PAIR)
    r = rows["all"]
    assert r["cards"] == 12 and r["above"] == 12 and r["reading"] == B.HEARD_ABOVE and r["clustered_by"] == "song"
    assert r["clusters"] == 12 and r["j0_mean"] == pytest.approx(__import__("math").log(0.8))
    assert rows["clean"]["cards"] == 6 and rows["crunch"]["cards"] == 6 and rows["real"] is None
    assert rows["all"]["gap_agreement"]["0.15 and over"] == {"cards": 12, "untied": 12, "agree": 12, "agreement": 1.0}


def test_real_cards_carry_no_score_and_cluster_by_artist_beside():
    cards = [_card(i, 1, 2, kind="real", artist=f"made-up-artist-{i % 3}") for i in range(6)]
    rows = B.read_rows(cards, *B.DAY1_PAIR)
    assert all(rows["all"][k] is None for k in B.SCORE_FIELDS)
    assert rows["real_by_artist"]["clusters"] == 3 and rows["real_by_artist"]["clustered_by"] == "artist"
    assert rows["built"] is None


def test_read_rows_split_the_score_by_half():
    cards = [dict(_card(i, 1, 2), j0_by_half={"A": {B.CEIL: 0.5, B.NOW: 1.0}, "B": {B.CEIL: 0.9, B.NOW: 1.0}})
             for i in range(6)]
    rows = B.read_rows(cards, *B.DAY1_PAIR)
    assert rows["half_A"]["j0_mean"] < rows["half_B"]["j0_mean"] < 0


def test_day1_outcome_codes_each_reading():
    heard = [_card(i, 1, 2) for i in range(12)]
    o = B.day1_outcome(heard, 12)
    assert o["code"] == "BRD-heard" and o["best"] == B.NOW and o["answered"] == 12 and o["min_read"] == 11
    below = [_card(i, 2, 1) for i in range(12)]
    assert B.day1_outcome(below, 12)["code"] == "BRD-inverted"
    void = [_card(i, 1, 2) for i in range(10)] + [_card(i, None, None) for i in range(10, 12)]
    o = B.day1_outcome(void, 12)
    assert o["code"] == "BRD-void" and o["answered"] == 10


def test_day1_not_heard_reports_the_power_at_the_upper_end():
    pytest.importorskip("numpy")
    mixed = [_card(i, 1, 2) if i % 2 else _card(i, 2, 1) for i in range(12)]
    mixed[0] = _card(0, 1, 1)                           # a tie
    o = B.day1_outcome(mixed, 12, sim_draws=20000)
    assert o["code"] == "BRD-not-heard"
    rep = o["report"]
    assert rep["lo90"] < 0.5 < rep["hi90"] and rep["power_n"] == 12 and rep["power_tie"] == pytest.approx(1 / 12)
    assert 0.0 <= rep["power_at_hi90"] <= 1.0 and rep["power_share"] == pytest.approx(rep["hi90"])


# --- the power table ------------------------------------------------------------------------------------------------------

def test_the_power_table_reproduces_section_1():
    pytest.importorskip("numpy")
    got = B.power_table()
    for k, want in B.POWER_FIGURES.items():
        assert abs(got[k] - want) <= B.POWER_TOL, (k, got[k], want)


# --- leaks and the reads log ----------------------------------------------------------------------------------------------

def test_leaks_find_paths_data_files_part_keys_hashes_and_given_words():
    text = ("Demo 07 by unsigned, see ~/x and /Users/y, a .wav, PF/r1, set5/BKS_Made_Full/22_ElecGtr2aDI.wav@290.0#2, "
            "sha " + "a" * 64 + ", tag " + "b" * 12)
    hits = B.leaks(text, words=("demo 07", B.NOW))
    assert "demo 07" in hits and "~/" in hits and "/Users/" in hits and ".wav" in hits and "a" * 64 in hits
    assert "brd-now" not in hits and not any(h == "b" * 12 for h in hits)


def test_the_reads_log_is_append_only_and_a_read_is_made_once(tmp_path):
    root = B.board_root(tmp_path)
    assert "no page" in B.read_once_refusal(B.read_log(root), B.DAY1)
    B.append_read({"read": B.DAY1, "event": "page", "first": B.CEIL, "second": B.NOW}, root)
    assert B.read_once_refusal(B.read_log(root), B.DAY1) is None
    B.append_read({"read": B.DAY1, "event": "read", "code": "BRD-heard"}, root)
    rows = B.read_log(root)
    assert [r["event"] for r in rows] == ["page", "read"] and all("time" in r for r in rows)
    assert "read already" in B.read_once_refusal(rows, B.DAY1)


# --- the public twin and the declaration ----------------------------------------------------------------------------------

def test_the_plan_doc_is_public_safe_and_names_the_board():
    doc = (REPO / B.PLAN).read_text()
    assert B.leaks(doc) == []
    for w in ("brd-now", "brd-ceil", "BRD-void", "BRD-inverted", "BRD-not-heard", "BRD-heard", "phase_board",
              "Hotel California", "learn/board.py"):
        assert w in doc, w
    for gone in ("E-ceil", "eceil", "half-way preset is a letter", "BRD-heard-both", "BRD-real-inverted"):
        assert gone not in doc, gone


def test_the_index_and_the_roadmap_point_to_the_board():
    assert "board-plan.md" in (REPO / "docs" / "DOCS-INDEX.md").read_text()
    top = (REPO / "docs" / "ROADMAP.md").read_text()[:4000]
    assert "board-plan.md" in top and "brd-now" in top and "PT-flat" in top


def _ledger_entry():
    doc = json.loads((REPO / B.LEDGER_PATH).read_text())
    return next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)


def test_the_declaration_is_in_the_ledger_and_matches_the_code():
    e = _ledger_entry()
    assert e["plan"] == B.PLAN and (REPO / B.PLAN).exists()
    d = e[B.KEY]
    assert d["seeds"] == {"draw": B.BOARD_SEED, "pages": B.PAGE_SEED, "sim": B.SIM_SEED}
    assert d["keys"]["this"] == B.KEY and d["keys"]["declared_for_later"] == list(B.KEYS[1:])
    assert d["table"]["order"] == [c["code"] for c in B.BRD_TABLE]
    assert d["table"]["cells"] == {c["code"]: {"when": c["when"], "then": c["then"], "best": c["best"]}
                                   for c in B.BRD_TABLE}
    dr = d["draw"]
    assert dr["kept"] == B.KEPT and dr["spares"] == B.SPARES and dr["amp_kept"] == B.AMP_KEPT
    assert dr["group_max"] == B.GROUP_MAX and dr["active"] == B.ACTIVE and dr["sets"] == list(B.SETS)
    assert dr["sealed_lists"] == list(B.SEALED_LISTS) and dr["out_bands"] == list(B.OUT_BANDS)
    assert dr["min_built"] == B.MIN_BUILT == 12 and dr["tries"] == B.TRIES
    assert d["read"]["pair_day1"] == list(B.DAY1_PAIR) and d["read"]["letters_day1"] == 2
    assert d["read"]["min_share"] == B.MIN_SHARE and d["read"]["repeats"] == B.REPEATS
    assert {(f["share"], f["ties"], f["songs"]): f["heard_above"] for f in d["power"]["figures"]} == B.POWER_FIGURES
    assert d["power"]["seed"] == B.SIM_SEED and d["schemas"] == B.SCHEMAS
    assert set(d["amendments"]) == {str(i) for i in range(1, 8)}
    assert set(d["entries"]) == {B.NOW, B.CEIL}
    ks = list(e)
    assert all(ks.index(k) > ks.index(B.KEY) for k in ks if k.startswith(B.KEY + "_"))


def test_no_board_key_is_reused_elsewhere_in_the_ledger():
    doc = json.loads((REPO / B.LEDGER_PATH).read_text())
    for t in doc["tests"]:
        if t["test_id"] != B.LEDGER_ID:
            assert not any(k.startswith("phase_board") for k in t), t["test_id"]
    assert sum(t["test_id"] == B.LEDGER_ID for t in doc["tests"]) == 1


def test_the_module_imports_no_numpy_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board; print('numpy' in sys.modules, 'scipy' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr
