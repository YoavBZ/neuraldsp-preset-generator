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


# --- U1: the inventory's pure parts and the orchestrator's group rule -------------------------------------------------------

def _grouped_pool(groups, per=(2, 2), extra=()):
    """A made-up pool by groups: each group `per` (clean, crunch) units, each on its own DI file and lender section;
    `extra`: [(group, cls)] single units added. Labels from every unit on every amp."""
    pool, labels, lends = [], [], {}
    specs = [(g, c) for g in groups for c, k in zip(B.CLASSES, per) for _ in range(k)] + list(extra)
    for i, (g, c) in enumerate(specs):
        u = f"made-up-{g}-{c}-{i}"
        pool.append({"unit": u, "set": "goat", "cls": c, "cluster": f"di-{i}", "group": g, "who": g, "band": g,
                     "mild": True, "activity": {"A": 0.9, "B": 0.9}, "scope": None, "sealed": [], "models": []})
        for a in B.AMPS:
            labels.append({"unit": u, "amp": a, "cls": c, "cluster": f"di-{i}", "who": g, "band": g, "source": "c2",
                           "key": f"{u}|{a}", "sha": "b" * 64})
        lends[u] = {"example": i, "section": f"sec-{i}", "session": f"lsess-{i % 3}", "band": "made-up",
                    "vocals": False, "metal": False}
    return pool, labels, lends


def _groups(songs, role=None):
    out = {}
    for s in songs:
        if role is None or s["role"] == role:
            out[s["group"]] = out.get(s["group"], 0) + 1
    return out


def test_the_hybrid_keeps_two_a_group_among_the_kept_and_three_among_all():
    pool, labels, lends = _grouped_pool([f"g{i}" for i in range(6)])   # capacity at 2 a group: exactly 12
    with pytest.raises(B.DrawShort):                                   # every limit over all 16 at 2: short
        B.board_draw(pool, labels, lends, tries=300, limits={"kept": 2, "all": 2})
    d = B.draw_with_rule(pool, labels, lends, tries=5000)
    assert d["limits"] == {"group_kept": 2, "group_all": 3, "rule": "hybrid"} and "fallback" not in d["notes"]
    assert "decided by the orchestrator, technical" in d["notes"]["group_rule"]
    assert max(_groups(d["songs"], "kept").values()) <= 2 and max(_groups(d["songs"]).values()) <= 3
    assert max(_groups(d["songs"]).values()) == 3                       # the spares need the third place
    assert B.draw_refusal(d["songs"], B.limits_of(d)) is None
    assert B.draw_refusal(d["songs"], {"kept": 2, "all": 2}) is not None


def test_the_fallback_runs_only_when_the_hybrid_cant_fill():
    pool, labels, lends = _grouped_pool([f"g{i}" for i in range(5)], extra=[("g5", "clean")])   # 11 at 2; 16 at 3
    with pytest.raises(B.DrawShort):
        B.board_draw(pool, labels, lends, tries=200)
    d = B.draw_with_rule(pool, labels, lends, tries=20000)
    assert d["limits"]["rule"] == "fallback" and d["notes"]["fallback"].startswith("the hybrid could not fill")
    assert max(_groups(d["songs"], "kept").values()) == 3 and max(_groups(d["songs"]).values()) <= 3
    pool, labels, lends = _grouped_pool([f"g{i}" for i in range(4)])                            # 12 at 3: short
    with pytest.raises(B.DrawShort):
        B.draw_with_rule(pool, labels, lends, tries=100)


def test_kept_refusal_reads_class_amps_and_groups():
    pool, labels, lends = _pool()
    kept = [s for s in B.board_draw(pool, labels, lends)["songs"] if s["role"] == "kept"]
    assert B.kept_refusal(kept) is None
    s = copy.deepcopy(kept)
    for x in s[:3]:
        x["group"] = "one-group"
    assert "group" in B.kept_refusal(s) and B.kept_refusal(s, 3) is None
    assert "kept" in B.kept_refusal(kept[:-1])
    s = copy.deepcopy(kept)
    s[0]["amp"] = next(a for a in B.AMPS if a != s[0]["amp"])
    assert "amps" in B.kept_refusal(s)


def test_models_of_names_every_c3r_run_whose_rows_hold_the_di():
    from learn import full_controls_c3r as R

    ents = [R.entry("goat", f"made-up-unit-{k}", k, f"made-up-di-{k}") for k in range(4)]
    got = B.models_of(ents, "made-up-di-0", {"all": "C3r-all", "ctl": "C3r-ctl"}, R.split)
    assert "C3r-all" in got and "C3r-ctl" in got                       # the all-labels pairs train on every row
    assert "C3r-all-k0" not in got and "C3r-all-k1" in got             # fold 0's model holds its own DI out
    assert "C3r-all-k0-inner" not in got and "C3r-all-k3-inner" not in got   # inner k3 holds folds 3 and 0
    assert B.models_of(ents, "made-up-di-none", {"all": "C3r-all"}, R.split) == []
    assert [n for n, _, _ in B.model_names("X")][:3] == ["X", "X-k0", "X-k0-inner"]


def test_scope_sealed_group_and_lender_flags():
    assert B.scope_of("u", "d", {}, set(), {}) is None
    assert B.scope_of("u", "d", {"u": "keep"}, set(), {}) == "keep"
    assert B.scope_of("u", "d", {"u": "keep"}, set(), {"d": "heavy"}) == "drop"
    assert B.scope_of("u", "d", {}, {"u"}, {}) == "drop"
    assert B.scope_of("u", "d", {}, set(), {"d": "keep"}) == "keep"
    lists = {"ladder-ear sitting 2": {"u1"}, "route-3 fresh draw": {"d2"}, "V-real": {"Made-Up VReal"},
             "reserve": {"d3"}, "NS": {"bands": {"Made-Up NS"}, "sessions": {"s/ns"}}}
    assert B.sealed_of({"unit": "u1", "di": "d", "band": None, "group": "g"}, lists) == ["ladder-ear sitting 2"]
    assert B.sealed_of({"unit": "u", "di": "d2", "band": "Made-Up VReal", "group": "s/ns"}, lists) == \
        ["route-3 fresh draw", "V-real", "NS"]
    assert B.sealed_of({"unit": "u", "di": "d3", "band": "x", "group": "g"}, lists) == ["reserve"]
    assert B.group_who("goat", {"band": "GOAT player9", "di": "goat/item_0"}) == ("GOAT player9", "GOAT player9")
    assert B.group_who("bks", {"band": "BKS", "di": "set/S_Full/f.wav"}) == ("set/S_Full", "BKS")
    x = {"draw": {"vocals_drawn": True}, "stems": {"v": ["a", "voc"], "n": ["a"]}, "band": "Made-Up Metal"}
    f = B.lender_flags({"lend": 7, "section": "set/S_Full/f.wav@10.0", "band": "Made-Up Metal"}, x, ("Made-Up Metal",))
    assert f == {"example": 7, "section": "set/S_Full/f.wav@10.0", "session": "set/S_Full", "band": "Made-Up Metal",
                 "vocals": True, "metal": True}
    x2 = {"draw": {"vocals_drawn": True}, "stems": {"v": ["a"], "n": ["a"]}, "band": "b"}
    assert B.lender_flags({"lend": 1, "section": "s/x@1", "band": "b"}, x2, ())["vocals"] is False
    assert B.lender_flags({"lend": 1, "section": "s/x@1", "band": "b"}, None, ())["vocals"] is None


def test_label_rows_keep_mild_board_set_labels_only():
    info = {"a": {"set": "goat", "cls": "clean", "mild": True, "cluster": "da", "who": "p1", "band": "p1"},
            "b": {"set": "cap1", "cls": "clean", "mild": True, "cluster": "db", "who": "p1", "band": "p1"},
            "c": {"set": "bks", "cls": "crunch", "mild": False, "cluster": "dc", "who": "BKS", "band": "BKS"},
            "d": {"set": "panel", "cls": "crunch", "mild": True, "cluster": "dd", "who": "x", "band": "x",
                  "scope": "drop"},
            "e": {"set": "goat", "cls": "crunch", "mild": True, "cluster": "de", "who": "p2", "band": "p2"}}
    lab = {(u, "pr12"): {"which": u == "e", "output_key": f"{u}|pr12", "sha": "c" * 64} for u in "abcdef"}
    rows, left = B.label_rows(lab, info, {"e"})
    assert [r["unit"] for r in rows] == ["a"] and rows[0]["source"] == "c2" and rows[0]["who"] == "p1"
    assert left == {"a label of a unit not kept on a scope page": 1, "a label of a unit on a sealed list": 1,
                    "a label of crunch over its set's median drive": 1, "a label outside GOAT, BKS and the panel": 2}


def test_drawn_overlap_counts_each_list():
    got = B.drawn_overlap([{"unit": "u1"}, {"unit": "u2"}], [], {"u1": ["V-real"], "u3": ["NS"]})
    assert got["V-real"] == 1 and got["NS"] == 0 and set(got) == set(B.SEALED_LISTS)


# --- U4: presets, entries, renders, scores, the table, the seal -----------------------------------------------------------

def _doc(sel=1, gain="0.5"):
    return B.preset_doc(sel, {"ampParameters/inputGain": gain, "delay/delayActive": "false"})


def test_presets_are_checked_and_time_effects_named():
    assert B.preset_refusal(_doc()) is None
    assert B.preset_refusal({"select": 1, "settings": {}}) is not None
    assert B.preset_refusal({**_doc(), "select": True}) is not None
    assert B.preset_refusal({**_doc(), "settings": {"nokey": 1}}) is not None
    assert B.time_effects_on(_doc()["settings"]) == []
    assert B.time_effects_on({"delay/delayActive": "true", "reverb/reverbActive": 1}) == \
        ["reverb/reverbActive", "delay/delayActive"]


def test_preset_from_reads_json_then_xml(tmp_path):
    (tmp_path / "t1.json").write_text(json.dumps({"select": 2, "settings": {"m/k": "1"}}))
    d, x = B.preset_from(tmp_path, "t1")
    assert d == B.preset_doc(2, {"m/k": "1"}) and x is None
    assert B.preset_from(tmp_path, "none") == (None, None)


def test_write_entry_once_with_hashes_and_the_render_seal(tmp_path):
    board = _board([_built(i, "clean" if i % 2 else "crunch") for i in range(12)])
    docs = {t: _doc(gain=str(i / 100)) for i, t in enumerate(B.live_tags(board))}
    e, sha = B.write_entry("brd-made-up", docs, "made up", "a" * 40, "all", True, board, tmp_path, date="2026-11-29")
    assert B.entry_refusal(e, board) is None and sha == B.file_sha(B.entry_json("brd-made-up", tmp_path))
    assert e["presets"] == {t: B.file_sha(B.preset_path("brd-made-up", t, tmp_path)) for t in docs}
    with pytest.raises(SystemExit, match="on the board already"):
        B.write_entry("brd-made-up", docs, "made up", "a" * 40, "all", True, board, tmp_path)
    with pytest.raises(SystemExit, match="no preset"):
        B.write_entry("brd-other", dict(list(docs.items())[:3]), "made up", "a" * 40, "all", True, board, tmp_path)
    _, sha2, got = B.load_entry("brd-made-up", tmp_path)
    assert got == docs and sha2 == sha
    assert B.entry_key(B.NOW) == B.KEY_NOW and B.entry_key(B.CEIL) == B.KEY_CEIL
    assert B.entry_key("brd-model") == "phase_board_entry_brd-model"
    led = {"phase_board_entry_brd-made-up": {"presets_sha256": e["presets_sha256"], "sha256": sha}}
    assert B.entry_seal_refusal(led, e, sha) is None
    assert "no phase_board_entry_brd-made-up" in B.entry_seal_refusal({}, e, sha)
    assert B.entry_seal_refusal(led, e, "0" * 64) is not None
    assert B.entry_seal_refusal({"phase_board_entry_brd-made-up": {"presets_sha256": "1" * 64, "sha256": sha}}, e, sha)
    assert B.existing_entries(tmp_path) == ["brd-made-up"]
    B.preset_path("brd-made-up", next(iter(docs)), tmp_path).write_text("{}")
    with pytest.raises(SystemExit, match="not the one entry.json hashed"):
        B.load_entry("brd-made-up", tmp_path)


def test_render_plan_renders_built_songs_and_skips_real_ones():
    board = _board()
    e = _entry(board)
    plan = [B.render_plan(board, e, k, 3) for k in range(3)]
    tags = [t for p in plan for t in p[0]]
    assert sorted(tags) == sorted(t for t in B.live_tags(board) if B.song_of(board, t)["kind"] == "built")
    assert len(set(tags)) == len(tags)
    assert list(plan[0][1]) == [_real()["tag"]] and "deferred" in plan[0][1][_real()["tag"]]


def test_render_plan_renders_a_real_song_with_a_stored_carrier():
    board = _board()
    e = _entry(board)
    t = _real()["tag"]
    plan = [B.render_plan(board, e, k, 3, carriers={t}) for k in range(3)]
    tags = [x for p in plan for x in p[0]]
    assert sorted(tags) == sorted(B.live_tags(board)) and len(set(tags)) == len(tags)
    assert all(p[1] == {} for p in plan)
    assert B.render_plan(board, e, 0, 1, carriers=())[0] == B.render_plan(board, e, 0, 1)[0]


def _real_card(tmp_path, carrier_check=None):
    """A made-up real song's stored card in songs/<tag>/ (as build-real copies it). -> (tag, the folder)."""
    np = pytest.importorskip("numpy")
    rng = np.random.default_rng(11)
    t = _real()["tag"]
    d = B.song_dir(t, tmp_path)
    d.mkdir(parents=True)
    tt = np.arange(B.CARRIER_SAMPLES) / 48000
    car = (0.1 * np.sin(2 * np.pi * 196 * tt) * (1 + 0.5 * np.sin(2 * np.pi * 2 * tt))).astype(np.float32)
    stem = (0.5 * car[12000:]).astype(np.float32)
    backing = (0.03 * rng.standard_normal(480000)).astype(np.float32)
    ref = (backing + stem).astype(np.float32)
    files = {}
    for name, y in (("ref", ref), ("stem", stem), ("backing", backing), ("carrier", car)):
        np.save(d / B.SONG_FILES[name], y)
        files[name] = B.file_sha(d / B.SONG_FILES[name])
    from learn import song_aug as SA

    place = {"schema": B.MODEL_SCHEMAS["real_place"], "tag": t, "kind": "real", "candidate": "c1",
             "excerpt": [20.0, 30.0], "recipe": B.CARRIER_XLANCE, "guitar_lufs": SA.lufs(stem.astype(np.float64)),
             "carrier": carrier_check or {"finite": True, "samples": B.CARRIER_SAMPLES, "activity": {"A": 1.0, "B": 1.0},
                                          "placement_ms": 0.0, "why": None},
             "files": files}
    (d / B.SONG_FILES["place"]).write_text(json.dumps(place))
    return t, d


def test_a_real_song_renders_through_its_carrier_into_its_backing(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyloudnorm")
    t, d = _real_card(tmp_path)
    seen = {}

    def fake_render(di32, doc):                              # stubbed: the carrier's 10 s, a little brighter
        seen["n"] = len(di32)
        y = np.asarray(di32, np.float64)[12000:]
        return 3.0 * y + 0.2 * np.diff(y, prepend=0.0), 0.0
    monkeypatch.setattr(B, "render_preset", fake_render)
    rec = B.render_real_song("brd-made-up", t, _doc(), tmp_path)
    assert seen["n"] == B.CARRIER_SAMPLES and rec["renders"] == 2 and rec["j0"] is None and rec["kind"] == "real"
    assert rec["recipe"] == B.CARRIER_XLANCE and "latency" in rec and rec["carrier_sha256"] == B.file_sha(d / "carrier.npy")
    cp, ap, rp = B.clip_paths("brd-made-up", t, tmp_path)
    mix, gtr = np.load(cp), np.load(ap)
    assert len(mix) == len(gtr) == 480000 and json.loads(rp.read_text())["clip_sha256"] == B.file_sha(cp)
    lv = rec["levels_lufs"]
    assert abs(lv["cand"] - lv["ref"]) <= 0.5 and abs(rec["alone_levels_lufs"]["cand"] - rec["alone_levels_lufs"]["ref"]) <= 0.5
    from learn import song_aug as SA

    assert abs(SA.lufs(gtr.astype(np.float64)) - rec["guitar_lufs"]) < 0.01          # at the separated guitar's level
    assert np.allclose(mix - gtr, np.load(d / "backing.npy"), atol=1e-6)               # added to the stored backing


def _entry_file(name, root, **kw):
    p = B.entry_json(name, root)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"name": name, **kw}))


def test_a_new_entrys_cards_measure_a_nearly_silent_guitar_again_and_a_sealed_ones_do_not(tmp_path, monkeypatch):
    """The flow audit's J-5: new entries name the rule "again"; an entry that names none was made with one reading."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyloudnorm")
    from learn import board_build as BB
    from learn import song_aug as SA

    t, _ = _real_card(tmp_path)
    quiet = np.random.default_rng(1).standard_normal(480000) * 0.1
    quiet[240000:] *= 10 ** (-8 / 20)
    quiet *= 10 ** ((-67.0 - SA.lufs(quiet)) / 20)
    monkeypatch.setattr(B, "render_preset", lambda di32, doc: (quiet, 0.0))

    # a real song's card
    _entry_file("brd-sealed", tmp_path)
    _entry_file("brd-new", tmp_path, card_level=B.CARD_AGAIN)
    old, new = (B.render_real_song(n, t, _doc(), tmp_path) for n in ("brd-sealed", "brd-new"))
    got = {n: SA.lufs(np.load(B.clip_paths(n, t, tmp_path)[1]).astype(np.float64)) for n in ("brd-sealed", "brd-new")}
    assert old["card_level"] == B.CARD_ONCE and new["card_level"] == B.CARD_AGAIN
    assert got["brd-sealed"] < old["guitar_lufs"] - 1.0 and abs(got["brd-new"] - new["guitar_lufs"]) < 0.01
    assert new["gain_db"] > old["gain_db"] + 1.0

    # a built song's card: the render reaches mix_candidate as it is, or already at its level
    n = 480000
    parts = {"di": quiet, "truth": quiet, "ref": quiet, "backing": quiet, "truth_preset": {},
             "place": {"mode": "m", "target_lufs": -23.0}}
    seen = []
    monkeypatch.setattr(B, "song_parts", lambda t, root=None: parts)
    monkeypatch.setattr(B, "truth_control", lambda t, p, root=None: {"passed": True, "cen": {"A": 1.0, "B": 1.0}})
    monkeypatch.setattr(B, "judge_truth", lambda truth, y, di: {"A": 0.4, "B": 0.3})
    monkeypatch.setattr(B, "level_check", lambda ref, x: ({}, []))
    monkeypatch.setattr(B, "knob_record", lambda doc, truth: {})
    monkeypatch.setattr(BB, "mix_candidate", lambda y, place, backing: seen.append(y) or (np.zeros(n), np.zeros(n)))
    recs = [B.render_song(name, "made-up", _doc(), tmp_path) for name in ("brd-sealed", "brd-new", "brd-no-entry-file")]
    assert [r["card_level"] for r in recs] == [B.CARD_ONCE, B.CARD_AGAIN, B.CARD_ONCE]
    assert seen[0] is quiet and seen[2] is quiet and abs(SA.lufs(seen[1]) + 23.0) < 0.01


def test_an_entry_names_its_card_level_and_one_with_none_is_a_sealed_one():
    board = _board()
    e = B.entry_doc(B.NOW, "made up", "a" * 40, "2026-12-30", "all", True, None, _entry(board)["presets"])
    assert e["card_level"] == B.CARD_AGAIN and B.entry_refusal(e, board) is None
    assert B.card_level_of(e) == B.CARD_AGAIN and B.card_level_of(_entry(board)) == B.CARD_ONCE
    assert "card level" in B.entry_refusal({**e, "card_level": "twice"}, board)
    with pytest.raises(SystemExit, match="card level"):
        B.card_level_of({"card_level": "twice"})


def test_a_real_card_with_a_changed_file_or_a_failing_carrier_is_refused(tmp_path):
    np = pytest.importorskip("numpy")
    t, d = _real_card(tmp_path)
    np.save(d / "carrier.npy", np.zeros(B.CARRIER_SAMPLES, np.float32))
    with pytest.raises(SystemExit, match="carrier.npy is not the file"):
        B.real_parts(t, tmp_path)
    t2, d2 = _real_card(tmp_path / "other", {"finite": True, "samples": B.CARRIER_SAMPLES,
                                             "activity": {"A": 1.0, "B": 0.3}, "placement_ms": 0.0})
    with pytest.raises(SystemExit, match="fails its checks"):
        B.real_parts(t2, tmp_path / "other")
    with pytest.raises(SystemExit, match="not built"):
        B.real_parts(B.tag("made-up-unbuilt"), tmp_path)


def test_control_refusal_wants_under_one_percent_of_cen_on_both_halves():
    ok = {"truth": {"A": 0.001, "B": 0.002}, "cen": {"A": 0.5, "B": 0.4}}
    assert B.control_refusal(ok) is None
    assert "half B" in B.control_refusal({**ok, "truth": {"A": 0.001, "B": 0.004}})
    assert "finite" in B.control_refusal({**ok, "truth": {"A": float("inf"), "B": 0.0}})
    assert "finite" in B.control_refusal({**ok, "cen": {"A": 0.0, "B": 0.4}})


def test_score_doc_reads_halves_apart_and_wants_every_built_song():
    board = _board()
    e = _entry(board)
    built = [t for t in B.live_tags(board) if B.song_of(board, t)["kind"] == "built"]
    rec = {"j0": {"A": 0.4, "B": 0.5}, "cen_j0": {"A": 0.8, "B": 0.5}, "ln_vs_cen": {"A": -0.69, "B": 0.0},
           "knobs": {}, "preset_sha256": "d" * 64, "levels_lufs": {}}
    doc = B.score_doc(e, {t: rec for t in built}, board)
    assert doc["halves"]["A"]["songs"] == 12 and abs(doc["halves"]["A"]["mean_ln_vs_cen"] + 0.69) < 1e-12
    assert doc["held"] == "B" and doc["searched"] == "A" and set(doc["songs"]) == set(built)
    one = doc["songs"][built[0]]
    assert one["j0"] == 0.5 and one["j0_by_half"] == {"A": 0.4, "B": 0.5}     # board_page.j0_of's layout
    with pytest.raises(SystemExit, match="not rendered"):
        B.score_doc(e, {t: rec for t in built[1:]}, board)


@pytest.mark.parametrize("half", ["A", "B"])
@pytest.mark.parametrize("bad", [float("inf"), float("nan"), 0.0, None])
def test_score_doc_refuses_a_score_that_is_not_a_finite_number_above_zero(bad, half):
    """The flow audit's J-4: such a half used to leave the mean without a word (its ln_vs_cen is None)."""
    board = _board()
    e = _entry(board)
    built = [t for t in B.live_tags(board) if B.song_of(board, t)["kind"] == "built"]
    rec = {"j0": {"A": 0.4, "B": 0.5}, "cen_j0": {"A": 0.8, "B": 0.5}, "ln_vs_cen": {"A": -0.69, "B": 0.0},
           "knobs": {}, "preset_sha256": "d" * 64, "levels_lufs": {}}
    recs = {t: rec for t in built}
    recs[built[3]] = {**rec, "j0": {**rec["j0"], half: bad}, "ln_vs_cen": {**rec["ln_vs_cen"], half: None}}
    with pytest.raises(SystemExit, match=f"{built[3]} half {half}"):
        B.score_doc(e, recs, board)


def test_the_board_table_has_the_north_stars_columns_and_moves_the_best_only_on_heard_above():
    assert "(none yet)" in B.board_table([], [])
    now = {"name": B.NOW, "about": "today's product output", "date": "2026-11-29", "product_candidate": True}
    ceil = {"name": B.CEIL, "about": "the true-DI search preset", "date": "2026-11-29", "product_candidate": False}
    model = {"name": "brd-model", "about": "the model", "date": "2026-11-30", "product_candidate": True}
    read = {"event": "read", "first": B.CEIL, "second": B.NOW, "code": "BRD-heard",
            "rows": {"reading": B.HEARD_ABOVE, "share": 0.9, "lo90": 0.7, "hi90": 1.0, "cards": 12}}
    lines = B.board_table([now, ceil], [read]).splitlines()
    assert lines[0] == "| Entry | What it is | Result against the current best |"
    assert lines[2].startswith("| brd-now |") and "the current best" in lines[2]
    assert "BRD-heard over brd-now: heard above; share 0.9 (90% 0.7 to 1.0) on 12 songs" in lines[3]
    assert "never a product candidate" in lines[3]
    assert B.current_best([read], {B.NOW, "brd-model"}) == B.NOW          # a ceiling never becomes the best
    up = {**read, "first": "brd-model"}
    assert B.current_best([up], {B.NOW, "brd-model"}) == "brd-model"
    assert B.current_best([{**up, "rows": {"reading": B.NOT_KNOWN}}], {B.NOW, "brd-model"}) == B.NOW
    assert "not read yet" in B.board_table([now, model], [])


def test_scope_verdicts_take_the_pages_forms():
    assert B.scope_verdicts({"answers": {"t1": "Keep", "t2": {"verdict": "Drop: too heavy or too dense"}}}) == \
        {"t1": "keep", "t2": "drop: too heavy or too dense"}
    assert B.scope_verdicts({"t1": {"choice": "Not sure"}}) == {"t1": "not sure"}
    with pytest.raises(SystemExit):
        B.scope_verdicts(["t1"])


def _sealable():
    from learn import board_build as BB

    pool, labels, lends = _grouped_pool([f"g{i}" for i in range(6)])
    draw = B.draw_with_rule(pool, labels, lends, tries=5000)
    board =BB.draft_doc(draw, None, "e" * 64, {s["tag"] for s in draw["songs"]})
    return draw, board


def test_the_seal_keeps_keep_songs_and_fills_a_drop_under_the_rule():
    draw, board = _sealable()
    keep = {s["tag"]: "keep" for s in draw["songs"]}
    sealed, rep = B.seal_board(board, draw, keep)
    assert sealed["sealed"] and rep["promoted"] == [] and rep["open_built"] == 12
    assert B.board_problems(sealed) == [] and B.counts(sealed)["spare"] == 4
    kept = [s for s in draw["songs"] if s["role"] == "kept"]
    victim = next(s for s in kept if s["cls"] == "clean")
    sealed, rep = B.seal_board(board, draw, dict(keep, **{victim["tag"]: "drop: guitar buried"}))
    st = {s["tag"]: s["status"] for s in sealed["songs"]}
    assert st[victim["tag"]] == "dropped" and len(rep["promoted"]) == 1 and rep["open_built"] == 12
    assert B.kept_refusal([s for s in draw["songs"] if st[s["tag"]] == "open"], B.GROUP_MAX_ALL) is None
    assert sealed["notes"]["seal"]["promoted"] == rep["promoted"] and "orchestrator" in sealed["notes"]["seal"]["rule"]
    assert board["sealed"] is False                                    # the draft is not changed in place


def test_the_seal_refuses_an_unanswered_song_and_drops_it_cant_fill():
    draw, board = _sealable()
    keep = {s["tag"]: "keep" for s in draw["songs"]}
    with pytest.raises(SystemExit, match="no scope answer"):
        B.seal_board(board, draw, dict(list(keep.items())[1:]))
    clean_kept = [s["tag"] for s in draw["songs"] if s["role"] == "kept" and s["cls"] == "clean"]
    with pytest.raises(SystemExit, match="THE SEAL CAN'T FILL"):          # 3 drops, 2 clean spares
        B.seal_board(board, draw, dict(keep, **{t: "drop: too heavy or too dense" for t in clean_kept[:3]}))
    spares = [s["tag"] for s in draw["songs"] if s["role"] == "spare"]
    with pytest.raises(SystemExit, match="THE SEAL CAN'T FILL"):
        B.seal_board(board, draw, dict(keep, **{clean_kept[0]: "not sure"},
                                       **{t: "drop: processed or broken" for t in spares}))


def test_seal_promote_fills_one_drop_leaving_only_the_amp_split_out():
    draw, board = _sealable()
    keep = {s["tag"]: "keep" for s in draw["songs"]}
    kept = [s for s in draw["songs"] if s["role"] == "kept"]
    victim = next(s for s in kept if s["cls"] == "clean")
    clean_spares = sorted((s for s in draw["songs"] if s["role"] == "spare" and s["cls"] == "clean"),
                          key=lambda s: (s["amp"] == victim["amp"], s["tag"]))
    crunch_spare = next(s for s in draw["songs"] if s["role"] == "spare" and s["cls"] == "crunch")
    pick = clean_spares[0]
    answers = dict(keep, **{victim["tag"]: "buried"})
    sealed, rep = B.seal_board(board, draw, answers, promote=pick["tag"], reason="a made-up reason")
    st = {s["tag"]: s["status"] for s in sealed["songs"]}
    assert st[victim["tag"]] == "dropped" and st[pick["tag"]] == "open" and rep["open_built"] == 12
    ov = sealed["notes"]["seal"]["override"]
    assert ov["promote"] == pick["tag"] and ov["fills"] == [victim["tag"]] and ov["reason"] == "a made-up reason"
    assert ov["class_split"] == {"clean": 6, "crunch": 6} and sum(ov["amp_split"].values()) == 12
    assert "orchestrator" in ov["call"] and ov["rule_left_out"] == "kept amps 4/4/4"
    with pytest.raises(SystemExit, match="--reason"):
        B.seal_board(board, draw, answers, promote=pick["tag"], reason=" ")
    with pytest.raises(SystemExit, match="kept clean"):                    # a crunch spare breaks 6/6
        B.seal_board(board, draw, answers, promote=crunch_spare["tag"], reason="r")
    with pytest.raises(SystemExit, match="not a Keep spare"):
        B.seal_board(board, draw, dict(answers, **{pick["tag"]: "not sure"}), promote=pick["tag"], reason="r")
    with pytest.raises(SystemExit, match="not a Keep spare"):
        B.seal_board(board, draw, answers, promote=victim["tag"], reason="r")
    two = dict(answers, **{next(s for s in kept if s["cls"] == "crunch")["tag"]: "dense"})
    with pytest.raises(SystemExit, match="one dropped kept song"):
        B.seal_board(board, draw, two, promote=pick["tag"], reason="r")
    with pytest.raises(SystemExit, match="one dropped kept song"):
        B.seal_board(board, draw, keep, promote=pick["tag"], reason="r")
    assert B.kept_refusal([dict(s, amp="pr12") for s in kept], B.GROUP_MAX_ALL, amps_free=True) is None
    assert "amps" in B.kept_refusal([dict(s, amp="pr12") for s in kept], B.GROUP_MAX_ALL)


# --- the review's fixes (2026-11-29): the seal on origin/board, can't-judge, day one's built-only seal and versions ---

def test_a_cant_judge_mark_counts_as_answered_and_stays_out_of_the_share():
    marked = [_card(i, 1, 2) for i in range(10)] + [dict(_card(i, None, None), cant_judge=True) for i in range(10, 12)]
    o = B.day1_outcome(marked, 12)
    assert o["answered"] == 12 and o["cant_judge"] == 2 and o["unanswered"] == 0 and o["code"] == "BRD-heard"
    assert o["rows"]["all"]["cards"] == 10
    blank = [_card(i, 1, 2) for i in range(10)] + [_card(i, None, None) for i in range(10, 12)]
    o = B.day1_outcome(blank, 12)
    assert o["code"] == "BRD-void" and o["answered"] == 10 and o["unanswered"] == 2 and o["cant_judge"] == 0


def _sealed_root(tmp_path, songs=None):
    bd = _board(songs or [_built(i, "clean" if i % 2 else "crunch") for i in range(12)], sealed=True)
    root = _write_board(tmp_path, bd)
    B.write_manifest(root)
    return root, bd


def test_day_one_seals_the_built_songs_and_a_pending_real_song_never_breaks_it(tmp_path):
    root, bd = _sealed_root(tmp_path)
    assert not any(k.startswith("songs/") and k.split("/")[1] not in {s["tag"] for s in bd["songs"]}
                   for k in B.parse_manifest(B.manifest_path(root).read_text()))
    r = _real()
    d = B.song_dir(r["tag"], root)
    d.mkdir(parents=True)
    (d / "source.json").write_text(json.dumps({"path": "made-up/path", "sha256": "a" * 64}))
    B.real_json(root).write_text(json.dumps({"schema": "board-real-1", "songs": [r]}))
    assert B.verify(root) == []                                        # the pending song's folder is outside it
    assert [s["tag"] for s in B.pending_songs(bd, root)] == [r["tag"]]
    view = B.with_pending(bd, root)
    assert len(view["songs"]) == 13 and B.board_problems(view) == [] and len(bd["songs"]) == 12
    assert B.entry_refusal(_entry(view), view) is None                 # brd-now covers the pending song too


def test_a_later_version_adds_songs_never_changes_them(tmp_path):
    root, bd = _sealed_root(tmp_path)
    r = _real()
    new = B.add_songs(bd, [r])
    assert new["version"] == 2 and new["songs"][-1]["added_in"] == 2 and new["songs"][:12] == bd["songs"]
    with pytest.raises(SystemExit):
        B.add_songs(new, [r])                                           # never twice
    with pytest.raises(SystemExit):
        B.add_songs(dict(bd, sealed=False), [r])
    d = B.song_dir(r["tag"], root)
    d.mkdir(parents=True)
    (d / "source.json").write_text("{}")
    B.board_json(root).write_text(json.dumps(new))
    assert B.board_version(root) == 2 and any("manifest-v2" in w for w in B.verify(root))
    B.write_manifest(root)
    assert B.manifest_path(root, 2).exists() and B.verify(root) == []
    assert B.seal_key_of(1) == B.KEY_SEAL and B.seal_key_of(2) == "phase_board_seal_v2"
    t = bd["songs"][0]["tag"]
    (B.song_dir(t, root) / "song.wav").write_bytes(b"changed")
    assert any(w.startswith("version 1:") and "song.wav" in w for w in B.verify(root))


def test_require_board_seal_wants_both_hashes_on_the_branch(tmp_path):
    root, _ = _sealed_root(tmp_path)
    good = {B.KEY_SEAL: {"board_json_sha256": B.file_sha(B.board_json(root)),
                         "manifest_sha256": B.file_sha(B.manifest_path(root))}}
    assert B.require_board_seal(root, entry=good) == good
    for bad in ({}, {B.KEY_SEAL: dict(good[B.KEY_SEAL], manifest_sha256="0" * 64)},
                {B.KEY_SEAL: dict(good[B.KEY_SEAL], board_json_sha256="0" * 64)}):
        with pytest.raises(SystemExit, match=B.KEY_SEAL):
            B.require_board_seal(root, entry=bad)
    B.manifest_path(root).unlink()
    with pytest.raises(SystemExit, match="not sealed"):
        B.require_board_seal(root, entry=good)


# --- T3: brd-model, BRDM_TABLE, the read's outcome, the D5 note and the real half's rules (phase_board_model) -------------

def _mcard(i, first_rank, second_rank, kind="built", cls="clean", recipe=None, repeat=False):
    """A made-up card of brd-model over brd-now (letters alternate)."""
    a, b = B.MODEL_PAIR
    item = {"letters": {"A": [a], "B": [b]} if i % 2 else {"A": [b], "B": [a]}}
    heard = None if first_rank is None else {a: {"rank": first_rank, "close": 2}, b: {"rank": second_rank, "close": 1}}
    c = {"tag": B.tag(f"made-up-model-song-{i}"), "kind": kind, "cls": cls, "repeat": repeat, "item": item,
         "heard": heard, "j0": {a: 0.8, b: 1.0} if kind == "built" else None}
    if kind == "real":
        c.update(artist=f"made-up-artist-{i % 3}", recipe=recipe or B.CARRIER_XLANCE)
    return c


def _mcards(built=(), real=()):
    """built, real: sequences of 'above', 'below', 'tie' (or None: unanswered), one card each."""
    ranks = {"above": (1, 2), "below": (2, 1), "tie": (1, 1), None: (None, None)}
    out = [_mcard(i, *ranks[x], kind="built", cls="clean" if i % 2 else "crunch") for i, x in enumerate(built)]
    out += [_mcard(100 + i, *ranks[x], kind="real", cls="crunch") for i, x in enumerate(real)]
    return out


def _mout(built, real, draws=0):
    return B.entry_outcome(_mcards(built, real), len(built) + len(real), *B.MODEL_PAIR, B.BRDM_TABLE, sim_draws=draws)


def test_t3_names_keys_and_carriers_are_the_declared_ones():
    assert (B.MODEL, B.READ_MODEL, B.MODEL_PAIR, B.MODEL_LETTERS) == ("brd-model", "model-1", ("brd-model", "brd-now"), 2)
    assert B.MODEL_KEYS == ("phase_board_model", "phase_board_entry_brd-model", "phase_board_real_excerpts",
                            "phase_board_seal_v2", "phase_board_read_model-1", "phase_board_read_model-1_outcome")
    assert B.KEY_ENTRY_MODEL == B.entry_key(B.MODEL) and B.KEY_SEAL_V2 == B.seal_key_of(2)
    assert not set(B.MODEL_KEYS) & set(B.KEYS)
    assert B.REAL_CARRIERS == ("loudar-xlance", "loudar-moises") and B.CARRIER_TRUE not in B.REAL_CARRIERS
    assert B.SONG_FILES["stem"] == "stem.npy" and B.MODEL_BESTS == (B.MODEL, B.NOW)
    assert B.ENTRY_RE.match(B.MODEL) and B.READ_RE.match(B.READ_MODEL)


def test_brdm_guard_passes_and_each_state_hits_its_cell():
    assert B.model_table_problems() == []
    assert [c["code"] for c in B.BRDM_TABLE] == ["BRDM-void", "BRDM-above", "BRDM-split", "BRDM-unknown", "BRDM-below"]
    assert {c["code"]: c["best"] for c in B.BRDM_TABLE} == {
        "BRDM-void": B.NOW, "BRDM-above": B.MODEL, "BRDM-split": B.NOW, "BRDM-unknown": B.NOW, "BRDM-below": B.NOW}
    A, D, N, Z = B.HEARD_ABOVE, B.HEARD_BELOW, B.NOT_KNOWN, B.NO_REAL
    want = {(A, A): "BRDM-above", (A, N): "BRDM-above", (A, Z): "BRDM-above", (A, D): "BRDM-split",
            (D, A): "BRDM-split", (D, D): "BRDM-below", (D, N): "BRDM-below", (D, Z): "BRDM-below",
            (N, A): "BRDM-unknown", (N, D): "BRDM-unknown", (N, N): "BRDM-unknown", (N, Z): "BRDM-unknown"}
    assert len(B.model_states()) == 24
    for s in B.model_states():
        got = B.table_code(s, B.BRDM_TABLE)
        assert got == ("BRDM-void" if not s["read"] else want[(s["reading"], s["real"])]), s
    assert "Never 'failed'" in next(c for c in B.BRDM_TABLE if c["code"] == "BRDM-unknown")["then"]
    split = next(c for c in B.BRDM_TABLE if c["code"] == "BRDM-split")["then"]
    assert "neither offered nor closed" in split and "the user" in split


@pytest.mark.parametrize("drop", range(5))
def test_brdm_guard_fails_on_a_removed_cell(drop):
    t = tuple(c for i, c in enumerate(B.BRDM_TABLE) if i != drop)
    assert any("no cell" in w for w in B.model_table_problems(t))


def test_brdm_guard_fails_on_a_doubled_code_an_overlap_or_another_best():
    twice = B.BRDM_TABLE[:4] + (dict(B.BRDM_TABLE[4], code="BRDM-unknown"),)
    assert "a code twice" in B.model_table_problems(twice)
    over = B.BRDM_TABLE + ({"code": "BRDM-extra", "match": {"read": True, "real": B.NO_REAL}, "best": B.NOW},)
    assert any("hits" in w for w in B.model_table_problems(over))
    other = tuple(dict(c, best=B.CEIL) if c["code"] == "BRDM-above" else c for c in B.BRDM_TABLE)
    assert any("current best" in w for w in B.model_table_problems(other))
    assert any("brd-model" in w and "not brd-now" in w for w in B.table_problems(B.BRDM_TABLE, states=B.model_states()))
    assert B.table_problems() == [] and B.table_problems(B.BRD_TABLE) == []          # day one's default unchanged


def test_matches_takes_alternatives_and_any_of_and_day_ones_plain_cells():
    assert B.matches({"read": True, "reading": "x"}, {"read": True})
    assert not B.matches({"read": True}, {"read": True, "reading": "x"})
    assert B.matches({"a": 2}, {"a": (1, 2)}) and not B.matches({"a": 3}, {"a": (1, 2)})
    assert B.matches({"a": 1, "b": 2}, ({"a": 0}, {"b": 2})) and not B.matches({"a": 1}, ({"a": 0}, {"b": 2}))


def test_current_best_follows_each_brdm_cells_best():
    for c in B.BRDM_TABLE:
        rows = {"reading": B.HEARD_ABOVE if c["code"] in ("BRDM-above", "BRDM-split") else B.NOT_KNOWN}
        r = {"event": "read", "read": B.READ_MODEL, "first": B.MODEL, "second": B.NOW, "code": c["code"], "rows": rows}
        assert B.current_best([r], {B.NOW, B.MODEL}) == c["best"], c["code"]
        assert B.coded_cell(B.MODEL, B.NOW, c["code"]) == c
    assert B.coded_cell(B.MODEL, B.NOW, "BRD-heard") is None and B.coded_cell("brd-made-up", B.NOW, "BRDM-above") is None
    split = {"event": "read", "first": B.MODEL, "second": B.NOW, "code": "BRDM-split",
             "rows": {"reading": B.HEARD_ABOVE, "share": 0.7, "lo90": 0.55, "hi90": 0.85, "cards": 16}}
    ents = [{"name": B.NOW, "about": "today's product output", "date": "2026-11-29", "product_candidate": True},
            {"name": B.MODEL, "about": "the model", "date": "2026-11-30", "product_candidate": True}]
    lines = B.board_table(ents, [split]).splitlines()
    assert lines[2].startswith("| brd-now |") and "the current best" in lines[2] and "BRDM-split" in lines[3]


def test_entry_outcome_on_brd_table_reads_as_day_one():
    sets = [[_card(i, 1, 2) for i in range(12)], [_card(i, 2, 1) for i in range(12)],
            [_card(i, 1, 2) for i in range(10)] + [_card(i, None, None) for i in range(10, 12)],
            [dict(_card(i, None, None), cant_judge=True) if i > 9 else _card(i, 1, 2) for i in range(12)]]
    for cards in sets:
        d = B.day1_outcome(cards, 12)
        e = B.entry_outcome(cards, 12, *B.DAY1_PAIR, B.BRD_TABLE)
        for k in ("code", "then", "best", "answered", "min_read", "first_hearings", "cant_judge", "unanswered", "report"):
            assert e[k] == d[k], k
        assert {k: v for k, v in e["rows"].items() if k != "real_by_recipe"} == d["rows"]
        assert "d5_note" not in e and e["page2"]["trigger"] is False


def test_entry_outcome_reaches_every_brdm_cell():
    assert _mout(["above"] * 12, ["above"] * 4)["code"] == "BRDM-above"
    up = _mout(["above"] * 12, [])
    assert up["code"] == "BRDM-above" and up["state"]["real"] == B.NO_REAL and up["best"] == B.MODEL
    sp = _mout(["above"] * 12, ["below"] * 4)
    assert sp["code"] == "BRDM-split" and sp["rows"]["all"]["reading"] == B.HEARD_ABOVE and sp["best"] == B.NOW
    assert _mout(["below"] * 12, ["above"] * 4)["code"] == "BRDM-split"
    assert _mout(["below"] * 12, ["below"] * 7)["code"] == "BRDM-below"
    un = _mout(["above", "below"] * 6, ["tie"] * 7)
    assert un["code"] == "BRDM-unknown" and un["report"]["power_at_hi90"] is None
    assert "not simulated" in un["report"]["power_note"]
    void = _mout(["above"] * 10 + [None] * 2, [None] * 7)
    assert void["code"] == "BRDM-void" and void["page2"]["why"] == "the page is not read"
    assert all("d5_note" in x for x in (up, sp, un, void))


def test_brdm_unknown_reports_the_power_at_the_upper_end():
    pytest.importorskip("numpy")
    un = _mout(["above", "below"] * 6, ["tie"] * 7, draws=20000)
    assert un["code"] == "BRDM-unknown" and 0.0 <= un["report"]["power_at_hi90"] <= 1.0 and un["report"]["power_n"] == 19
    assert 0.0 <= un["d5_note"]["home_ground"]["chance"] <= 1.0


def test_the_page2_trigger_is_row_based_in_every_read_cell():
    a = _mout(["above"] * 12, ["above", "above", "below", "below"])
    assert a["code"] == "BRDM-above" and a["rows"]["real"]["reading"] == B.NOT_KNOWN
    assert a["page2"]["trigger"] and a["page2"]["records"] == "real-path check to be re-planned"
    u = _mout(["above"] * 4, ["above"] * 3 + ["below"] * 5)
    assert u["code"] == "BRDM-unknown" and u["rows"]["built"]["reading"] == B.HEARD_ABOVE and u["page2"]["trigger"]
    assert not _mout(["above"] * 12, ["above"] * 4)["page2"]["trigger"]              # the real row heard too
    none = _mout(["above"] * 12, [])
    assert not none["page2"]["trigger"] and "no real song" in none["page2"]["why"]
    assert not B.page2_trigger(a["rows"], False)["trigger"]


def test_the_d5_note_covers_each_real_case_with_numbers():
    def n(built, real):
        return B.d5_note(_mout(built, real)["rows"], sim_draws=0)

    none = n(["above"] * 12, [])
    assert none["real_case"] == B.NO_REAL and not none["real_on_page"] and none["real"] is None
    assert "No real song" in none["says"] and "at home" in none["says"]
    unk = n(["above"] * 12, ["above", "above", "below", "below"])
    assert unk["real_case"] == B.NOT_KNOWN and "at home" in unk["says"] and unk["real"]["share"] == 0.5
    up = n(["above"] * 12, ["above"] * 4)
    assert up["real_case"] == B.HEARD_ABOVE and "heard above" in up["says"] and up["xlance_only"]
    assert "confound 6" in up["says"] and set(up["real_by_recipe"]) == {B.CARRIER_XLANCE}
    down = n(["above"] * 12, ["below"] * 4)
    assert down["real_case"] == B.HEARD_BELOW and "heard below" in down["says"] and not down["xlance_only"]
    for d in (none, unk, up, down):
        assert d["contamination"] == B.MODEL_CONTAMINATION and "home ground" in d["contamination"]
        ear = d["exam_ear_prior"]
        assert (ear["share"], ear["lo90"], ear["hi90"]) == (0.679, 0.464, 0.893)
        assert d["changes_no_cell"] is True and d["built"]["share"] == 1.0 and d["built"]["cards"] == 12
        assert d["home_ground"]["chance"] is None and d["home_ground"]["real_share"] == 0.5
    cards = _mcards(["above"] * 12, []) + [_mcard(200 + i, 1, 2, kind="real", recipe=B.CARRIER_MOISES) for i in range(4)]
    rows = B.entry_outcome(cards, 16, *B.MODEL_PAIR, B.BRDM_TABLE, sim_draws=0)["rows"]
    assert rows["real_by_recipe"][B.CARRIER_MOISES]["reading"] == B.HEARD_ABOVE
    assert not B.d5_note(rows, sim_draws=0)["xlance_only"]


def test_the_home_ground_chance_is_the_reviews_simulation():
    pytest.importorskip("numpy")
    assert abs(B.two_group_power(12, 0.8, 0.0, 7, 0.5, 0.0, 20000) - 0.43) <= 0.02     # the review: 43%
    assert B.two_group_power(12, 0.8, 0.0, 0, 0.5, 0.0, 20000) == B.power(12, 0.8, 0.0, 20000)
    h = B.home_ground_chance({"cards": 12, "share": 0.75, "ties": 2}, {"cards": 7, "share": 0.5, "ties": 1}, 20000)
    assert h["n_built"] == 12 and h["n_real"] == 7 and h["built_tie"] == pytest.approx(2 / 12)
    assert h["real_tie"] == pytest.approx(1 / 7) and h["seed"] == B.SIM_SEED and 0.0 < h["chance"] < 1.0


# --- the model-1 audit's three corrections (2026-11-30): real cards shown are counted, can't-judge included ------------

def _cant(i, kind="real"):
    """A made-up first hearing marked "Can't judge this one" (heard None)."""
    return dict(_mcard(100 + i, None, None, kind=kind, cls="crunch"), cant_judge=True)


def _model1_like(real_marks=5, draws=0):
    """model-1's shape: 12 built songs heard 8 above, 3 tied, 1 below, and `real_marks` real cards all can't-judge."""
    built = _mcards(["above"] * 8 + ["tie"] * 3 + ["below"])
    cards = built + [_cant(i) for i in range(real_marks)]
    return B.entry_outcome(cards, len(cards), *B.MODEL_PAIR, B.BRDM_TABLE, sim_draws=draws)


def test_real_cards_count_the_cant_judge_apart_and_never_claim_no_real_songs():
    out = _model1_like()
    assert out["rows"]["real"] is None                                         # no real card judged: no real row
    assert out["real_cards"] == {"on_page": 5, "judged": 0, "cant_judge": 5, "unanswered": 0,
                                 "label": "5 real songs on the page, all can't-judge"}
    assert out["state"]["real"] == B.NOT_KNOWN and out["state"]["real"] != B.NO_REAL
    assert out["code"] == "BRDM-above" and out["cant_judge"] == 5               # the cell is unchanged (the audit)
    mixed = _mcards(["above"] * 12, ["above", None]) + [_cant(7)]
    rc = B.real_cards(mixed)
    assert (rc["on_page"], rc["judged"], rc["cant_judge"], rc["unanswered"]) == (3, 1, 1, 1)
    assert "3 real songs on the page" in rc["label"]
    reps = _mcards([], ["above"]) + [dict(_mcard(300, 1, 2, kind="real"), repeat=True)]
    assert B.real_cards(reps)["on_page"] == 1                                  # a repeat is not a song
    none = B.entry_outcome(_mcards(["above"] * 12), 12, *B.MODEL_PAIR, B.BRDM_TABLE, sim_draws=0)
    assert none["real_cards"]["on_page"] == 0 and none["real_cards"]["label"] == B.NO_REAL
    assert none["state"]["real"] == B.NO_REAL and not none["d5_note"]["real_on_page"]
    assert B.real_state({"real": None}) == B.NO_REAL                           # an older caller: the rows alone


def test_no_real_songs_and_not_known_code_the_same_cell_in_every_table():
    """Correction 1 moves a page whose real cards were all can't-judge from NO_REAL to NOT_KNOWN: no table codes them
    apart, so no cell moves."""
    views = [(B.BRDM_TABLE, {}), (B.BRDS_TABLE, {"held": False})]
    for table, extra in views:
        for read in (False, True):
            for reading in B.READINGS:
                got = {B.table_code({**extra, "read": read, "reading": reading, "real": r}, table)
                       for r in (B.NO_REAL, B.NOT_KNOWN)}
                assert len(got) == 1, (reading, got)


def test_page2_fires_when_every_real_card_on_the_page_is_cant_judge():
    out = _model1_like()
    p2 = out["page2"]
    assert p2["trigger"] and p2["records"] == "real-path check to be re-planned" == B.PAGE2["records"]
    assert "5 real songs on the page, all can't-judge" in p2["why"] and "no real song" not in p2["why"]
    assert not _model1_like(real_marks=0)["page2"]["trigger"]                  # truly no real song: no trigger
    assert "no real song" in _model1_like(real_marks=0)["page2"]["why"]
    rows = out["rows"]
    assert not B.page2_trigger(rows, True)["trigger"]                         # the rows alone cannot see them
    assert B.page2_trigger(rows, True, out["real_cards"])["trigger"]
    assert not B.page2_trigger(rows, False, out["real_cards"])["trigger"]      # a page not read
    un = B.entry_outcome(_mcards(["above"] * 12, [None] * 2), 14, *B.MODEL_PAIR, B.BRDM_TABLE, sim_draws=0)
    assert un["real_cards"]["unanswered"] == 2 and un["page2"]["trigger"]       # unanswered real cards are shown too


def test_the_d5_note_counts_the_real_songs_on_the_page():
    d5 = _model1_like()["d5_note"]
    assert d5["real_on_page"] is True and d5["real_case"] == B.NOT_KNOWN and d5["real"] is None
    assert d5["says"].startswith("5 real songs were on the page and none was judged (5 can't-judge")
    assert "no real-song evidence either way" in d5["says"] and "at home" in d5["says"]
    assert d5["real_cards"]["on_page"] == 5 and d5["home_ground"]["n_real"] == 5 and d5["home_ground"]["real_tie"] == 0
    judged = B.entry_outcome(_mcards(["above"] * 12, ["above", "below"]) + [_cant(9)], 15, *B.MODEL_PAIR,
                             B.BRDM_TABLE, sim_draws=0)["d5_note"]
    assert judged["home_ground"]["n_real"] == 3 and judged["real"]["cards"] == 2   # the real songs on the page
    assert judged["says"] == B.D5_SAYS[B.NOT_KNOWN] and "chance_by_real_tie" not in judged["home_ground"]


def test_the_d5_home_ground_chance_simulates_the_declared_case():
    """Correction 3: built at its observed share and tie rate, real at 0.5 with n the real songs on the page. On
    model-1's counts (12 built: 8 above, 3 tied, 1 below; 5 real, all can't-judge) the audit's figure is 0.60, and 0.60
    to 0.73 across real tie rates 0 to 0.5."""
    pytest.importorskip("numpy")
    hg = _model1_like(draws=B.POWER_DRAWS)["d5_note"]["home_ground"]
    assert hg["n_built"] == 12 and hg["n_real"] == 5 and hg["built_tie"] == 0.25
    assert hg["chance"] == B.two_group_power(12, 19 / 24, 0.25, 5, 0.5, 0.0, B.POWER_DRAWS, B.SIM_SEED)
    assert abs(hg["chance"] - 0.602) <= 0.002                                  # the audit: 0.60193
    ties = hg["chance_by_real_tie"]
    assert set(ties) == {"0.0", "0.25", "0.5"} and ties["0.0"] == hg["chance"]
    assert abs(ties["0.25"] - 0.662) <= 0.002 and abs(ties["0.5"] - 0.728) <= 0.002
    old = B.home_ground_chance(_model1_like()["rows"]["built"], None, B.POWER_DRAWS)
    assert old["n_real"] == 0 and abs(old["chance"] - 0.858) <= 0.002           # what model-1's note ran

def test_t3_after_day_one_and_the_page_refusal():
    assert set(B.T3_BY_DAY1) == {c["code"] for c in B.BRD_TABLE}
    assert B.model_page_refusal("BRD-heard") is None
    for code in ("BRD-void", "BRD-not-heard", "BRD-inverted", None):
        assert "not BRD-heard" in B.model_page_refusal(code)


def test_spec_effects_name_every_effect_a_research_spec_holds():
    spec = {"parameters": [{"module": "sw50rAmp", "key": "sw50rMid", "value": 55},
                           {"module": "drive2", "key": "drive2Gain", "value": 45},
                           {"module": "sw50rEQ", "key": "sw50rEQBand4", "value": 1.5}]}
    assert B.spec_effects(spec) == [] and B.spec_effects(None) == [] and B.spec_effects({}) == []
    fx = {"parameters": [{"module": "reverb", "key": "reverbMix", "value": 0.2},
                         {"module": "delay", "key": "delayActive", "value": False},
                         {"module": "tremolo", "key": "tremoloRate", "value": 1},
                         {"module": "parameters", "key": "doublerActive", "value": True},
                         {"module": "pr12Amp", "key": "pr12Reverb", "value": 3},
                         {"module": "pr12Amp", "key": "pr12Dwell", "value": 3}]}
    assert B.spec_effects(fx) == ["reverb/reverbMix", "delay/delayActive", "tremolo/tremoloRate",
                                  "parameters/doublerActive", "pr12Amp/pr12Reverb", "pr12Amp/pr12Dwell"]


def test_model_data_refusal_wants_every_file_and_no_change():
    seeds = (1, 2)
    keys = B.model_data_keys(seeds)
    assert keys == ["adopted", "input_lufs", "s_table", "stock_dis", "hold_state", "net_1", "net_2"]   # the amendment's
    plan = {k: hashlib.sha256(k.encode()).hexdigest() for k in keys}
    assert B.model_data_refusal(plan, dict(plan), seeds) is None
    assert "changed" in B.model_data_refusal(plan, dict(plan, net_2="0" * 64), seeds)
    assert "is not" in B.model_data_refusal(plan, {k: v for k, v in plan.items() if k != "s_table"}, seeds)
    assert "no sha256" in B.model_data_refusal(dict(plan, adopted="x"), plan, seeds)


def _moises(stem="made-up-stem.wav", back="made-up-backtrack.wav"):
    out = {}
    if stem:
        out["stem"] = {"path": stem, "sha256": "a" * 64}
    if back:
        out["backtrack"] = {"path": back, "sha256": "b" * 64}
    return out


def test_the_moises_rule_is_exact_and_has_no_stem_only_pass():
    assert B.moises_files_refusal(_moises()) is None
    assert "no Moises backtrack" in B.moises_files_refusal(_moises(back=None))
    assert "no Moises stem" in B.moises_files_refusal(_moises(stem=None))
    assert "not WAV" in B.moises_files_refusal(_moises(stem="made-up-stem.mp3"))
    assert "sha256" in B.moises_files_refusal({**_moises(), "stem": {"path": "x.wav", "sha256": ""}})
    ok = {"lag_ms": -100.0, "gain_db": 1.0, "corr": 0.999}
    assert B.moises_numbers_refusal(ok) is None
    assert "lag" in B.moises_numbers_refusal(dict(ok, lag_ms=100.5))
    assert "gain" in B.moises_numbers_refusal(dict(ok, gain_db=-6.01))          # the amended bound: +-6 dB
    assert "correlation" in B.moises_numbers_refusal(dict(ok, corr=0.99899))
    assert "finite" in B.moises_numbers_refusal(dict(ok, corr=float("nan")))
    assert "finite" in B.moises_numbers_refusal({"lag_ms": 0.0, "gain_db": 0.0})
    assert "X-LANCE" in B.moises_files_refusal(_moises(back=None))
    assert "X-LANCE" in B.moises_numbers_refusal(dict(ok, corr=0.5))
    assert B.MOISES_RULE["stem_only_pass"] is False and B.MOISES_PARTS == ("stem", "backtrack")


def test_the_moises_gain_amendment_passes_the_export_offset_and_keeps_the_other_rules():
    auto = {"lag_ms": 46.4375, "gain_db": 2.52, "corr": 0.99991}                 # Autumn Leaves' c1, as measured
    assert B.moises_numbers_refusal(auto) is None
    assert "gain" in B.moises_numbers_refusal(dict(auto, gain_db=6.5))
    assert "gain" in B.moises_numbers_refusal(dict(auto, gain_db=-6.5))
    assert "correlation" in B.moises_numbers_refusal(dict(auto, corr=0.998))
    assert "lag" in B.moises_numbers_refusal(dict(auto, lag_ms=101.0))
    assert (B.MOISES_GAIN_DB_V1, B.MOISES_GAIN_DB) == (1.0, 6.0)
    assert B.MOISES_RULE_V1["gain_db"] == 1.0 and B.MOISES_RULE["gain_db"] == 6.0
    assert {k for k in B.MOISES_RULE if B.MOISES_RULE.get(k) != B.MOISES_RULE_V1.get(k)} == {"gain", "gain_db",
                                                                                            "amended_by"}
    assert B.model_declaration()["moises"] == B.MOISES_RULE_V1                   # the base declaration stands


def test_the_moises_amendment_is_in_the_ledger_and_matches_the_code():
    e = _ledger_entry()
    d = e[B.KEY_MOISES_AMEND]
    for k, v in B.moises_amendment().items():
        assert d[k] == v, k
    assert B.KEY_MOISES_AMEND == "phase_board_moises_amendment"
    assert B.KEY_MOISES_AMEND not in B.MODEL_KEYS + B.KEYS + (B.KEY_MODEL_AMEND,)
    ks = list(e)
    assert ks.index(B.KEY_MOISES_AMEND) > ks.index(B.KEY_MODEL) and ks.index(B.KEY_MOISES_AMEND) > \
        ks.index(B.KEY_REAL_EXCERPTS)
    assert e[B.KEY_MODEL]["moises"] == B.MOISES_RULE_V1 and d["gain_db"] == {"old": 1.0, "new": 6.0}


def test_a_failing_carrier_is_named_and_never_stops_the_night():
    ok = {"finite": True, "samples": 492000, "activity": {"A": 0.8, "B": 0.95}, "placement_ms": -2.0}
    assert B.CARRIER_SAMPLES == 492000 and B.carrier_refusal(ok) is None
    assert "finite" in B.carrier_refusal(dict(ok, finite=False))
    assert "samples" in B.carrier_refusal(dict(ok, samples=491999))
    assert "half A" in B.carrier_refusal(dict(ok, activity={"A": 0.79, "B": 0.9}))
    assert "placed" in B.carrier_refusal(dict(ok, placement_ms=2.5))
    assert "drops that candidate" in B.CARRIER_RULE["on_fail"] and "only a code error" in B.CARRIER_RULE["on_fail"]
    assert "amendment 7" in B.EXCERPT_RULE["activity"] and B.EXCERPT_RULE["active"] == B.ACTIVE


def test_the_t3_constants_equal_their_sources():
    from learn import board_real as BR
    from learn import loudar_run as LR
    from learn import pretrain_set as PS
    from learn import product_path as PP
    from learn import scratch_loudar as SL

    assert B.MOISES_MATCH_R == BR.MATCH_R and B.MODEL_SCHEMAS["real_v2"] == BR.SCHEMA
    assert (B.EXCERPT_STEADY["db"], B.EXCERPT_STEADY["block_s"]) == (PP.STEADY_DB, PP.BLOCK_S)
    assert B.MODEL_VERSION == PP.VERSIONS[0] and B.LEAD_IN_S == PS.TRIM_S and B.SONG_SECONDS == PS.SEC_S
    assert B.CARRIER_SR == PS.SR and B.CARRIER_SAMPLES == int((PS.TRIM_S + PS.SEC_S) * PS.SR)
    assert B.LOUDAR_CHECKPOINT == LR.CHECKPOINT and B.LOUDAR_THREADS == LR.THREADS and B.LOUDAR_SETTING in LR.SETTINGS
    assert B.PLACEMENT_MS == SL.PLACEMENT_MS
    script = (REPO / "scripts" / "model_preset.py").read_text()
    assert '"--part-from"' in script and '"--start"' in script and B.MODEL_PART_FROM == "the user"
    now = _ledger_entry()[B.KEY_NOW]["entry"]
    # brd-now ran at the base declaration's main (0.7.129); the amendment moves brd-model to 0.7.130 (the note says why)
    assert now["commit"] == B.MODEL_MAIN_COMMIT_V1 and now["plugin_version"] == B.MODEL_PLUGIN_VERSION_V1
    assert "0.7.129" in B.MODEL_AMEND_NOTE and "brd-now" in B.MODEL_AMEND_NOTE


def test_the_t3_amendment_is_in_the_ledger_matches_the_code_and_is_the_latest():
    e = _ledger_entry()
    d = e[B.KEY_MODEL_AMEND]
    for k, v in B.model_amendment().items():
        assert d[k] == v, k
    assert B.KEY_MODEL_AMEND == "phase_board_model_amendment" and B.KEY_MODEL_AMEND not in B.MODEL_KEYS + B.KEYS
    ks = list(e)
    assert ks.index(B.KEY_MODEL_AMEND) > ks.index(B.KEY_MODEL)
    assert B.latest_model_declaration(e) == (B.KEY_MODEL_AMEND, d)
    assert B.latest_model_declaration({B.KEY_MODEL: {"x": 1}}) == (B.KEY_MODEL, {"x": 1})
    assert B.latest_model_declaration({}) == (None, None)
    assert e[B.KEY_MODEL]["entry"] == B.MODEL_RECIPE_V1                       # the base declaration stands as declared
    assert d["entry"]["plugin_version"] == "0.7.130" and B.MODEL_MAIN_COMMIT in d["entry"]["script"]
    diff = sorted(k for k in B.MODEL_RECIPE if B.MODEL_RECIPE[k] != B.MODEL_RECIPE_V1[k])
    assert diff == ["plugin_version", "script"]                               # only the commit and the version move
    assert B.MODEL_DATA == {**B.MODEL_DATA_V1, "input_lufs": "model-input-lufs.json"}
    assert B.SHA.match(B.MODEL_INPUT_LUFS["sha256"]) and B.MODEL_INPUT_LUFS["lufs"] == -13.73368497202804
    assert d["model_data"]["hold_state"]["key"] == B.MODEL_HOLD_KEY and "skipped" in d


def test_the_hold_state_is_one_sha256_over_its_files_in_path_order():
    a = {"x/b.json": "2" * 64, "x/a.json": "1" * 64}
    assert B.hold_state_sha(a) == B.hold_state_sha(dict(reversed(list(a.items()))))
    lines = "1" * 64 + "  x/a.json\n" + "2" * 64 + "  x/b.json\n"
    assert B.hold_state_sha(a) == hashlib.sha256(lines.encode()).hexdigest()
    assert B.hold_state_sha(dict(a, **{"x/a.json": "3" * 64})) != B.hold_state_sha(a)


def test_a_real_songs_carrier_is_a_known_recipe_and_its_seen_by():
    r = _real()
    assert B.song_refusal(r) is None                                    # not built yet
    built = dict(r, carrier=B.CARRIER_MOISES, seen_by=dict(r["seen_by"], carrier_recipe=B.CARRIER_MOISES))
    assert B.song_refusal(built) is None
    assert "carrier_recipe" in B.song_refusal(dict(built, seen_by=dict(r["seen_by"], carrier_recipe=B.CARRIER_XLANCE)))
    assert "one of" in B.song_refusal(dict(r, carrier=B.CARRIER_TRUE))


def test_the_t3_counts_add_up():
    c = B.MODEL_COUNTS
    assert c["built_songs"] + c["real_songs"] == c["model_path_runs"] == 22
    assert c["renders"]["model_path"] == c["model_path_runs"] * c["renders_per_run"]
    assert c["renders"]["built_clips"] == 2 * c["built_songs"] and c["renders"]["real_clips"] == 2 * 2 * c["real_songs"]
    assert sum(v for k, v in c["renders"].items() if k != "total") == c["renders"]["total"] == 322
    assert c["mps_separations"]["model_path"] == c["built_songs"] + 2 * c["real_songs"]
    assert c["mps_separations"]["model_path"] + c["mps_separations"]["excerpt_rule"] == c["mps_separations"]["total"]
    assert c["loudar_runs"]["tonight"] == len(B.EXCERPT_IDS) * c["real_songs"]
    assert c["cards"]["scope_up_to"] == len(B.EXCERPT_IDS) * c["real_songs"]


def test_the_t3_declaration_is_in_the_ledger_and_matches_the_code():
    e = _ledger_entry()
    d = e[B.KEY_MODEL]
    for k, v in B.model_declaration().items():
        assert d[k] == v, k
    assert d["table"]["order"] == [c["code"] for c in B.BRDM_TABLE]
    assert d["table"]["cells"]["BRDM-split"]["match"] == [
        {"read": True, "reading": B.HEARD_ABOVE, "real": B.HEARD_BELOW},
        {"read": True, "reading": B.HEARD_BELOW, "real": B.HEARD_ABOVE}]
    assert set(d["amendments"]) == {str(i) for i in range(1, 9)}
    assert set(d["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    assert "1e18d407fea83fed27845b4a1ee10ec5d58c34e655205dba58856fcb6a5a5cf6" in d["plan"]
    ks = list(e)
    assert ks.index(B.KEY_MODEL) > ks.index(B.KEY) and ks.index(B.KEY_MODEL) > ks.index(B.KEY_DAY1_KEY)


def test_the_twin_declares_t3_and_stays_public_safe():
    doc = (REPO / B.PLAN).read_text()
    assert B.leaks(doc) == []
    t3 = doc[doc.index("## T3: brd-model"):]
    for w in ("brd-model", "model-1", "phase_board_model", "BRDM-void", "BRDM-above", "BRDM-split", "BRDM-unknown",
              "BRDM-below", "loudar-xlance", "loudar-moises", "the user", "D5", "0.679", "home ground"):
        assert w in t3, w
    assert "brd-model" in (REPO / "docs" / "DOCS-INDEX.md").read_text()
    assert "T3" in (REPO / "docs" / "ROADMAP.md").read_text()[:5000]


# --- the next tracks (U0, 2026-12-05; the next-tracks plan, its review's amendments 1 and 7) ---------------------------

def _all_codes():
    from learn import board_cardcheck as K
    from learn import board_search as S

    old = [c["code"] for t in (B.BRD_TABLE, B.BRDM_TABLE, B.BRDS_TABLE, B.BRDR_TABLE, B.BRDT_TABLE, K.BRDK_TABLE,
                               S.BRDS_SCREEN_TABLE, S.BRDS_TRANSFER_TABLE) for c in t]
    new = [c["code"] for t in (B.BRDP_TABLE, B.BRDA_TABLE) for c in t]
    return old, new


def test_the_next_tracks_names_are_new_and_well_formed():
    old, new = _all_codes()
    assert not set(old) & set(new) and len(set(new)) == len(new)
    assert not [c for c in B.BRDP_TABLE if c["code"].endswith("-split")]            # -split is a cell suffix already
    assert B.ENTRY_RE.match(B.SPLIT) and B.SPLIT == "brd-split" and B.SPLIT_PAIR == (B.SPLIT, B.MODEL)
    for rid in (B.READ_REBUILD4, B.READ_SPLIT, B.READ_REALAMP, B.READ_SCORECHECK):
        assert B.READ_RE.match(rid)
    assert {B.READ_REBUILD4, B.READ_SPLIT, B.READ_REALAMP, B.READ_SCORECHECK} == {"brdr-4", "brdp-1", "brda-1",
                                                                                  "brdq-1"}
    assert B.REALAMP_ROWS == {"clean": B.REBUILD_PAIR, "crunch": B.SPLIT_PAIR}


def test_brdp_and_brda_guards_pass_and_fail_on_a_removed_or_doubled_cell():
    assert B.brdp_table_problems() == [] and B.brda_table_problems() == []
    for problems, table in ((B.brdp_table_problems, B.BRDP_TABLE), (B.brda_table_problems, B.BRDA_TABLE)):
        for i in range(len(table)):
            assert problems(table[:i] + table[i + 1:]), i
        assert problems(table + (table[0],))
    assert B.brdp_table_problems(tuple({**c, "best": B.NOW} if c["code"] == "BRDP-above" else c
                                       for c in B.BRDP_TABLE))
    assert [c["best"] for c in B.BRDA_TABLE if c["best"] == B.ROW_FIRST] and len(B.brdp_states()) == 7
    assert {c["code"]: c["best"] for c in B.BRDP_TABLE}["BRDP-above"] == B.SPLIT


def test_read_tables_key_brda1_by_its_read_id_and_never_through_brdr():
    from learn import board_page as P

    assert B.READ_TABLES[B.SPLIT_PAIR] is B.BRDP_TABLE and B.READ_TABLES[B.READ_REALAMP] is B.BRDA_TABLE
    assert B.READ_TABLES[B.REBUILD_PAIR] is B.BRDR_TABLE and B.READ_ID_TABLES == (B.READ_REALAMP, B.READ_REBUILD4,
                                                                                  B.READ_DYN_CRUNCH, B.READ_DYN_CLEAN,
                                                                                  B.READ_FX, B.READ_DELAY,
                                                                                  B.READ_DELAY_2)
    for first, second in B.REALAMP_ROWS.values():
        assert B.table_of_read(B.READ_REALAMP, first, second) is B.BRDA_TABLE
        assert P.read_table(B.READ_REALAMP, first, second) is B.BRDA_TABLE
    assert B.table_of_read(B.READ_REBUILD4, *B.REBUILD_PAIR) is B.BRDR4_TABLE      # its own (phase_board_rebuild_page4_table)
    assert B.table_of_read(B.READ_SPLIT, *B.SPLIT_PAIR) is B.BRDP_TABLE
    assert B.table_of_read(B.DAY1, *B.DAY1_PAIR) is B.BRD_TABLE
    for c in B.BRDA_TABLE:
        assert B.coded_cell(*B.REBUILD_PAIR, c["code"]) is None                # a brda-1 code never resolves by pair
        assert B.coded_cell(*B.REBUILD_PAIR, c["code"], rid=B.READ_REALAMP) == c
    for c in B.BRDR_TABLE:
        assert B.coded_cell(*B.REBUILD_PAIR, c["code"], rid=B.READ_REALAMP) is None
    assert B.brda_row_best("clean", "BRDA-above") == B.REBUILD and B.brda_row_best("crunch", "BRDA-above") == B.SPLIT
    assert B.brda_row_best("clean", "BRDA-below") == B.MODEL and B.brda_row_best("clean", "BRDR-above") is None


def _rd(rid, first, second, code, reading=B.NOT_KNOWN):
    return {"event": "read", "read": rid, "first": first, "second": second, "code": code, "rows": {"reading": reading}}


HISTORY = [_rd(B.DAY1, B.CEIL, B.NOW, "BRD-heard", B.HEARD_ABOVE),
           _rd(B.READ_MODEL, B.MODEL, B.NOW, "BRDM-above", B.HEARD_ABOVE),
           _rd("brdr-1", B.REBUILD, B.MODEL, "BRDR-unknown"), _rd("brdr-2", B.REBUILD, B.MODEL, "BRDR-unknown"),
           _rd("brdt-1", B.REBUILD2, B.MODEL, "BRDT-unknown"),
           _rd("brdr-3", B.REBUILD, B.MODEL, "BRDR-above", B.HEARD_ABOVE)]
CANDS = {B.NOW, B.MODEL, B.REBUILD, B.REBUILD2, B.SPLIT}


def test_current_bests_are_per_class_and_match_the_north_stars_board():
    got = B.current_bests(HISTORY, CANDS)
    assert got == {("built", "clean"): B.REBUILD, ("built", "crunch"): B.MODEL, ("real", "clean"): B.MODEL,
                   ("real", "crunch"): B.MODEL}
    for c in B.BRDM_TABLE:                                     # a whole-board read: every slot takes its cell's best
        assert set(B.current_bests([_rd(B.READ_MODEL, B.MODEL, B.NOW, c["code"])], CANDS).values()) == {c["best"]}


def test_a_brdp1_above_moves_the_crunch_best():
    got = B.current_bests(HISTORY + [_rd(B.READ_SPLIT, B.SPLIT, B.MODEL, "BRDP-above", B.HEARD_ABOVE)], CANDS)
    assert got[("built", "crunch")] == B.SPLIT and got[("built", "clean")] == B.REBUILD
    assert got[("real", "crunch")] == B.MODEL
    for code in ("BRDP-held", "BRDP-void", "BRDP-unknown", "BRDP-below"):
        assert B.current_bests(HISTORY + [_rd(B.READ_SPLIT, B.SPLIT, B.MODEL, code)], CANDS)[
            ("built", "crunch")] == B.MODEL


def test_a_brdr4_below_returns_the_clean_best_to_brd_model():
    got = B.current_bests(HISTORY + [_rd(B.READ_REBUILD4, B.REBUILD, B.MODEL, "BRDR-below")], CANDS)
    assert got[("built", "clean")] == B.MODEL and got[("built", "crunch")] == B.MODEL
    up = B.current_bests(HISTORY + [_rd(B.READ_REBUILD4, B.REBUILD, B.MODEL, "BRDR-above", B.HEARD_ABOVE)], CANDS)
    assert up[("built", "clean")] == B.REBUILD


def test_brde_guard_passes_and_fails_on_a_removed_or_doubled_cell():
    assert B.brde_table_problems() == []
    for i in range(len(B.BRDE_TABLE)):
        assert B.brde_table_problems(B.BRDE_TABLE[:i] + B.BRDE_TABLE[i + 1:]), i
    assert B.brde_table_problems(B.BRDE_TABLE + (B.BRDE_TABLE[0],))
    assert {c["code"]: c["best"] for c in B.BRDE_TABLE}["BRDE-above"] == B.ROW_FIRST
    assert all(c["best"] == B.ROW_SECOND for c in B.BRDE_TABLE if c["code"] != "BRDE-above")
    assert B.READ_RE.match(B.READ_FX) and B.ENTRY_RE.match(B.FX) and B.ENTRY_RE.match(B.PROD)
    assert B.READ_TABLES[B.READ_FX] is B.BRDE_TABLE and B.table_of_read(B.READ_FX, B.FX, B.PROD) is B.BRDE_TABLE
    assert B.READ_SLOTS[B.READ_FX] == (("built", "clean"), ("built", "crunch")) and B.BRDE_THIN == 8


BRDD_UP = _rd(B.READ_DYN_CRUNCH, B.DYN, B.MODEL, "BRDD-above", B.HEARD_ABOVE)


def test_brd_prod_stands_for_each_built_slots_product_entry():
    assert B.prod_second(B.READ_FX, B.PROD, ("built", "clean"), B.REBUILD) == B.REBUILD
    assert B.prod_second(B.READ_FX, B.PROD, ("built", "crunch"), B.DYN) == B.DYN
    assert B.prod_second(B.READ_FX, B.PROD, ("built", "crunch"), B.MODEL) == B.PROD     # not the product's entry
    assert B.prod_second("brdz-9", B.PROD, ("built", "clean"), B.REBUILD) == B.PROD      # another read: no alias
    assert B.prod_second(B.READ_FX, B.MODEL, ("built", "clean"), B.REBUILD) == B.MODEL


def test_a_brde1_above_moves_both_built_slots_to_brd_fx_and_no_other_cell_moves_any():
    cands = CANDS | {B.DYN, B.FX}
    base = B.current_bests(HISTORY + [BRDD_UP], cands)
    assert base[("built", "clean")] == B.REBUILD and base[("built", "crunch")] == B.DYN
    up = B.current_bests(HISTORY + [BRDD_UP, _rd(B.READ_FX, B.FX, B.PROD, "BRDE-above", B.HEARD_ABOVE)], cands)
    assert up[("built", "clean")] == B.FX and up[("built", "crunch")] == B.FX
    assert up[("real", "clean")] == base[("real", "clean")] and up[("real", "crunch")] == base[("real", "crunch")]
    for c in B.BRDE_TABLE:
        if c["code"] != "BRDE-above":
            assert B.current_bests(HISTORY + [BRDD_UP, _rd(B.READ_FX, B.FX, B.PROD, c["code"])], cands) == base
    no_dyn = B.current_bests(HISTORY + [_rd(B.READ_FX, B.FX, B.PROD, "BRDE-above", B.HEARD_ABOVE)], cands)
    assert no_dyn[("built", "crunch")] == B.MODEL         # brd-prod is not brd-model's stand-in: that slot stays


def test_brda1_moves_the_real_slots_by_its_class_rows_only():
    row = {"event": "read", "read": B.READ_REALAMP, "codes": {"clean": "BRDA-above", "crunch": "BRDA-none"}}
    got = B.current_bests(HISTORY + [row], CANDS)
    assert got[("real", "clean")] == B.REBUILD and got[("real", "crunch")] == B.MODEL
    assert got[("built", "crunch")] == B.MODEL
    crunch = {"event": "read", "read": B.READ_REALAMP, "codes": {"clean": "BRDA-below", "crunch": "BRDA-above"}}
    assert B.current_bests(HISTORY + [crunch], CANDS)[("real", "crunch")] == B.SPLIT
    with pytest.raises(SystemExit, match="not a brda-1 cell"):
        B.current_bests([{"event": "read", "read": B.READ_REALAMP, "codes": {"clean": "BRDR-above"}}], CANDS)
    with pytest.raises(SystemExit, match="per class"):
        B.current_best([{**row, "first": B.REBUILD, "second": B.MODEL, "code": "BRDA-above"}], CANDS)


def test_the_board_table_prints_a_best_per_class():
    ents = [{"name": n, "about": n, "date": "2026-11-30", "product_candidate": True} for n in (B.NOW, B.MODEL,
                                                                                            B.REBUILD)]
    lines = B.board_table(ents, HISTORY).splitlines()
    model = next(ln for ln in lines if ln.startswith(f"| {B.MODEL} |"))
    rebuild = next(ln for ln in lines if ln.startswith(f"| {B.REBUILD} |"))
    assert "the current best for built crunch, real clean and real crunch songs" in model
    assert "the current best for built clean songs; last read BRDR-above over brd-model" in rebuild
    assert B.slot_words([("built", "clean")]) == "built clean songs"


def test_the_render_path_is_recorded_and_a_mixed_read_refuses(tmp_path):
    x = {"bundle": "made-up.vst3", "version": "9.9", "server_sha256": "f" * 64}
    assert B.render_path_id(None) == B.RENDER_PATH_ORIGINAL == "original"
    from learn import morgan_edition as ME

    assert B.RENDER_PATH == ME.render_path()          # this code's path: X's record by default since 2026-12-05
    assert B.render_path_id(x) == "made-up.vst3|9.9|" + "f" * 64
    with pytest.raises(SystemExit):
        B.render_path_id({"bundle": "x"})
    assert B.render_path_refusal({"a": {}, "b": {"render_path": "original"}}, carry={}) is None
    assert "mixes render paths" in B.render_path_refusal({"a": {}, "b": {"render_path": x}}, carry={})
    # the ledger's carry-over (the X check) maps sealed "original" records onto the path they carried to, and no other
    carry = {"original": B.render_path_id(x)}
    assert B.render_path_refusal({"a": {}, "b": {"render_path": x}}, carry=carry) is None
    y = {**x, "version": "9.10"}
    assert "mixes render paths" in B.render_path_refusal({"a": {}, "b": {"render_path": y}}, carry=carry)
    assert B.path_carry({}) == {} and B.path_carry({B.X_CARRY_KEY: {"from": "original", "to": x}}) == carry
    e = B.entry_doc(B.MODEL, "made up", "c" * 40, "2026-12-05", "all", True, None, {"t": "1" * 64})
    assert e["render_path"] == B.RENDER_PATH and B.entry_doc(B.MODEL, "m", "c" * 40, "2026-12-05", "all", True, None,
                                                          {}, render_path=x)["render_path"] == x
    from learn import board_page as P

    key = P.key_doc("made-up-1", B.MODEL, B.NOW, [{"tag": "a" * 12, "kind": "built"}], "b" * 12)
    assert key["render_path"] == B.RENDER_PATH and P.key_doc_n("made-up-2", [B.MODEL, B.NOW], (B.MODEL, B.NOW), [],
                                                               "b")["render_path"] == B.RENDER_PATH
    assert B.read_path_refusal(key, [tmp_path]) is None                       # nothing written: the key alone
    B.entry_json(B.MODEL, tmp_path).parent.mkdir(parents=True)
    B.entry_json(B.MODEL, tmp_path).write_text(json.dumps({**e, "render_path": x}))
    assert "mixes render paths" in B.read_path_refusal(key, [tmp_path])
    rp = B.clip_paths(B.NOW, "a" * 12, tmp_path)[2]
    rp.parent.mkdir(parents=True, exist_ok=True)
    rp.write_text(json.dumps({"render_path": x}))
    assert f"{B.NOW}/{'a' * 12}@0" in B.read_path_docs(key, [tmp_path])


def test_census_power_reproduces_the_reviews_figures_and_notes_underpower():
    pytest.importorskip("numpy")
    got = B.census_power({"clean": 12, "small": 6, "none": 0}, draws=50000)
    assert abs(got["clean"]["power"]["0.70"] - 0.453) < 0.02 and abs(got["clean"]["power"]["0.75"] - 0.621) < 0.02
    assert abs(got["clean"]["power"]["0.80"] - 0.783) < 0.02 and got["clean"]["note"] is None
    assert got["small"]["note"] == "underpowered at 6" and got["none"]["power"]["0.75"] == 0.0


def test_the_next_tracks_declarations_are_in_the_ledger_after_the_real_presets():
    from tests.test_board_rebuild2 import _private_words

    e = _ledger_entry()
    d = B.next_tracks_declarations()
    for k in B.NEXT_KEYS:
        assert e[k] == d[k], k
        assert set(e[k]["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}, k
    ks = list(e)
    assert all(ks.index(k) > ks.index(B.NEXT_AFTER) for k in B.NEXT_KEYS)
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(d, ensure_ascii=False), _private_words(), patterns=hexless) == []
    sp, ra = d[B.KEY_SPLIT], d[B.KEY_REALAMP]
    assert sp["table"]["order"] == [c["code"] for c in B.BRDP_TABLE] and ra["table"]["order"] == [
        c["code"] for c in B.BRDA_TABLE]
    assert "V1'" in sp["screen"]["rule"][0] and len(sp["screen"]["rule"]) == 5                      # amendment 4
    assert "no song bar" in ra["census"]["no_bar"] and "unspent" in ra["census"]["tiers"]["set45"]  # amendment 2
    assert "folds 1 and 3" in ra["census"]["folds"] and "fold-2-only" in ra["census"]["folds"]     # amendment 6
    assert "user's yes" in d[B.KEY_SCORECHECK]["declared"] or "user answers" in d[B.KEY_SCORECHECK]["declared"]
    assert "ts-embed" in d[B.KEY_SCORECHECK]["primary_row"]["why"]
    assert "amendment 8" in d[B.KEY_REBUILD4]["gate"]["cheapest"] and "session" in d[B.KEY_REBUILD4]["brdr_above_text"]
    assert all("x_check" in d[k]["render_path"] for k in (B.KEY_REBUILD4, B.KEY_SPLIT))           # amendment 1
    assert B.KEY_REALAMP_CENSUS in ra["keys"]["declared_for_later"]


def test_the_twin_declares_the_next_tracks_and_stays_public_safe():
    doc = (REPO / B.PLAN).read_text()
    assert B.leaks(doc) == []
    sec = doc[doc.index("## Next tracks (2026-12-05)"):]
    for w in ("brdr-4", "brdp-1", "brda-1", "brd-split", "BRDP_TABLE", "BRDA_TABLE", "BRDA-none", "current_bests",
              "render_path", "phase_board_realamp_census", "brdq-1", "no song bar"):
        assert w in sec, w
    for f in ("DOCS-INDEX.md", "ROADMAP.md"):
        text = (REPO / "docs" / f).read_text()
        assert "brda-1" in text and "brd-split" in text, f


def test_the_checkouts_ledger_carries_the_sealed_records_to_learns_x_path():
    """phase_board_x_carry: sealed 'original' records read as X's path, so a new page on X may play them."""
    from learn import morgan_edition as ME

    carry = B.path_carry()
    assert carry == {"original": B.render_path_id(ME.render_path("x"))}
    assert B.render_path_refusal({"sealed": {}, "new": {"render_path": ME.render_path("x")}}) is None
