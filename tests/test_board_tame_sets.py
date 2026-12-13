"""brd-tame's song sets (2026-12-13, `board_tame.SONG_SETS`): the 5 sealed released songs stay on every path and
record as before (the default), and `released-2` (6 more released songs, cards 6-11, brd-tame only, sealed in
`phase_board_tame_released_2`) moves every path, the plan, the status, the cards and the seal together. Titles and
tags only; no files, spans or settings. Standard library only."""

import json
import pathlib

import pytest

from learn import board_tame as T
from learn import board_tame_page as P
from learn import board_tame_run as TR


@pytest.fixture(autouse=True)
def _default_set():
    TR.use_set(T.DEFAULT_SET)
    yield
    TR.use_set(T.DEFAULT_SET)


def test_the_sets_are_declared_and_disjoint_in_cards():
    a, b = T.SONG_SETS["released"], T.SONG_SETS["released-2"]
    assert T.DEFAULT_SET == "released" and a["songs"] is T.RELEASED and a["dir"] == T.RELEASED_DIR
    assert a["key"] == T.KEY_RELEASED == "phase_board_tame_released" and a["first_card"] == 1 and a["lock"]
    assert b["key"] == T.KEY_RELEASED_2 == "phase_board_tame_released_2" and not b["lock"]
    assert b["first_card"] == 6 and b["first_card"] + len(b["songs"]) - 1 == 11
    assert not set(a["songs"]) & set(b["songs"]) and set(b["parts"]) == set(b["songs"])
    assert all(len(P.file_name(t, "B")) <= P.NAME_MAX for t in b["songs"].values())
    assert b["dir"] != a["dir"] and "164f3095d02f" in b["notes"] and "edit" in b["notes"]["164f3095d02f"]
    for t in ("51ec2f53205c", "cfc165f7b89d"):                     # the two re-runs: first span, fallback, why
        assert b["parts"][t] == "solo" and "none steady" in b["notes"][t]
        assert "so that the card can differ" in b["notes"][t]
    assert not {"91a5b623c17e", "bd72bde8fbfb"} & set(b["songs"])  # the first runs are kept, not on the cards


def test_the_default_paths_are_the_sealed_ones(tmp_path):
    assert TR.set_name() == "released"
    assert TR.released_root(tmp_path) == tmp_path / "board-tame" / "released"
    assert TR.product_dir("t1", tmp_path) == tmp_path / "auditions" / "product-2026-12-08" / "t1"
    assert TR.plan_path(tmp_path) == tmp_path / "board-tame" / "released" / "plan.json"
    assert P.page_root(tmp_path) == tmp_path / "board-tame" / "released" / "page"
    assert TR.lock_refusal() is None


def test_released_2_moves_every_path_together(tmp_path):
    TR.use_set("released-2")
    root = tmp_path / "board-tame" / "released-2"
    assert TR.released_root(tmp_path) == root and TR.plan_path(tmp_path) == root / "plan.json"
    assert TR.product_dir("t1", tmp_path) == tmp_path / "auditions" / "product-2026-12-13" / "t1"
    assert TR.preset_path("t1", T.TAME, tmp_path) == root / "t1" / "presets" / f"{T.TAME}.json"
    assert P.key_path(tmp_path) == root / "page" / "key.json" and P.cards_path(tmp_path) == root / "page" / "cards.json"
    assert TR.write_refusal(root / "x.json", tmp_path) is None
    st = TR.status(tmp_path)
    assert sorted(st["files"]) == sorted(T.RELEASED_2) and st["plan_sha256"] is None


def test_unknown_sets_and_the_lock_are_refused():
    with pytest.raises(SystemExit):
        TR.use_set("released-3")
    TR.use_set("released-2")
    assert "not made" in TR.lock_refusal()
    with pytest.raises(SystemExit):
        TR.do_lock({}, [])
    with pytest.raises(SystemExit):
        TR.do_trim({}, [], "lock")


def _product(tmp_path, songs, d, route="rebuild"):
    for t in songs:
        p = tmp_path / d / t
        p.mkdir(parents=True)
        (p / "route.json").write_text(json.dumps({"route": route, "render_path": "X|1", "start_form": "on"}))
        (p / "preset.json").write_text(json.dumps({"cls": "clean", "amp": "pr12"}))


def test_the_plan_doc_keeps_the_first_sets_form(tmp_path):
    _product(tmp_path, T.RELEASED, T.RELEASED_DIR)
    _product(tmp_path, T.RELEASED_2, T.RELEASED_2_DIR)
    a = TR.plan_doc(tmp_path, entry={}, head="h", stock={"s": 1}, path_id="X|1")
    assert list(a["songs"]) == list(T.RELEASED) == a["order"] and "song_set" not in a and "product_dir" not in a
    TR.use_set("released-2")
    b = TR.plan_doc(tmp_path, entry={}, head="h", stock={"s": 1}, path_id="X|1")
    assert list(b["songs"]) == list(T.RELEASED_2) == b["order"]
    assert b["song_set"] == "released-2" and b["product_dir"] == T.RELEASED_2_DIR and b["lock"] is False
    assert {k for k in a if k != "time"} | {"song_set", "product_dir", "lock"} == {k for k in b if k != "time"}


def _key_and_match(songs):
    key = {"order": list(songs), "songs": {t: {"title": title, "letters": {"A": [T.TAME], "B": [T.MODEL]},
                                                "shared": {}, "left_off": {T.PRODUCT: "x", T.TAME_LOCK: "y"}}
                                            for t, title in songs.items()}}
    match = {"renders": 4 * len(songs), "songs": {t: {"target_lufs": -8.53, "why": "w", "spread_db": 0.01,
                                                       "letters": {"A": {"null_db": -120.0}, "B": {"null_db": -130.0}}}
                                                   for t in songs}}
    return key, match


def test_the_cards_of_released_2_are_6_to_11_with_their_parts(tmp_path, monkeypatch):
    TR.use_set("released-2")
    key, match = _key_and_match(T.RELEASED_2)
    P.key_path(tmp_path).parent.mkdir(parents=True)
    P.key_path(tmp_path).write_text(json.dumps(key))
    P.match_path(tmp_path).write_text(json.dumps(match))
    doc = P.do_cards(tmp_path)
    assert [c["card"] for c in doc["cards"]] == list(range(6, 12))
    assert [c["song_id"] for c in doc["cards"]] == list(T.RELEASED_2)
    assert all(c["part"] == T.RELEASED_2_PARTS[c["song_id"]] and c["db"] == f"survey4/{c['song_id']}"
               for c in doc["cards"])
    assert doc["cards"][-1]["files"] == ["How Long - A.xml", "How Long - B.xml"]


def test_the_first_sets_cards_are_unchanged(tmp_path):
    key, match = _key_and_match(T.RELEASED)
    P.key_path(tmp_path).parent.mkdir(parents=True)
    P.key_path(tmp_path).write_text(json.dumps(key))
    P.match_path(tmp_path).write_text(json.dumps(match))
    doc = P.do_cards(tmp_path)
    assert [c["card"] for c in doc["cards"]] == [1, 2, 3, 4, 5] and all("part" not in c for c in doc["cards"])
    assert sorted(doc["cards"][0]) == sorted(["card", "song_id", "title", "letters", "files", "left_off", "db", "note",
                                              "checkbox", "monitor"])


def test_the_first_sets_seal_is_unchanged_by_the_set_arguments():
    key, match = _key_and_match(T.RELEASED)
    st = {"renders": 1852, "plan_sha256": "p", "files": {}}
    a = P.seal_doc(key, "k" * 64, match, "m" * 64, st)
    b = P.seal_doc(key, "k" * 64, match, "m" * 64, st, spec=T.SONG_SETS["released"], name="released")
    assert a == b and "song_set" not in a and "notes" not in a


def test_the_released_2_seal_names_its_cards_parts_and_notes_but_not_the_key():
    key, match = _key_and_match(T.RELEASED_2)
    d = P.seal_doc(key, "k" * 64, match, "m" * 64, {"renders": 1700, "plan_sha256": "p", "files": {}},
                   spec=T.SONG_SETS["released-2"], name="released-2")
    assert d["song_set"] == "released-2" and d["cards"] == [6, 11] and d["survey3"] == P.SURVEY3_RETIRED
    assert [d["songs"][t]["card"] for t in T.RELEASED_2] == list(range(6, 12))
    assert d["songs"]["2f61d289fe40"]["part"] == "solo" and "edit" in d["notes"]["164f3095d02f"]
    assert '"A"' not in json.dumps(d["songs"]) and d["members"] == [T.MODEL, T.TAME]
    assert d["renders"] == {"match": 24, "phase2": 1700}


def test_the_install_waits_for_its_own_sets_seal(tmp_path):
    seal = {"key_sha256": "k", "match_sha256": "m", "survey3": P.SURVEY3_RETIRED}
    TR.use_set("released-2")
    assert "phase_board_tame_released_2" in P.install_refusal({T.KEY_RELEASED: seal}, "k", "m", tmp_path)
    assert P.install_refusal({T.KEY_RELEASED_2: seal}, "k", "m", tmp_path) is None
    TR.use_set("released")
    assert P.install_refusal({T.KEY_RELEASED: seal}, "k", "m", tmp_path) is None
    assert P.install_refusal({T.KEY_RELEASED_2: seal}, "k", "m", tmp_path)


def test_the_command_lines_take_the_set():
    for mod in ("learn/board_tame_run.py", "learn/board_tame_page.py"):
        text = (pathlib.Path(__file__).resolve().parents[1] / mod).read_text()
        assert '"--set"' in text and "use_set(a.set)" in text


def test_the_released_2_install_moves_aside_only_its_own_titles(tmp_path):
    """The review's F2: set 2's install leaves set 1's files and the user's own presets alone, moves aside only an
    earlier file of a set-2 title, installs its letters and writes install.json under released-2/page."""
    TR.use_set("released-2")
    user = tmp_path / "User"
    user.mkdir()
    keep = {"Cut It Out - A.xml": "set1-a", "Cut It Out - Model.xml": "set1-model", "Gravity Live.xml": "own-1",
            "My Gravity - A.xml": "own-2", "How Long - Lead.xml": "own-3"}
    for n, body in keep.items():
        (user / n).write_text(body)
    (user / "Gravity - A.xml").write_text("earlier")
    key, match = _key_and_match(T.RELEASED_2)
    P.final_dir(tmp_path).mkdir(parents=True)
    for t, s in key["songs"].items():
        for L in s["letters"]:
            f = P.final_dir(tmp_path) / f"{P.file_name(s['title'], L)}.xml"
            f.write_text(f"{t}-{L}")
            match["songs"][t]["letters"][L]["file_sha256"] = T.file_sha(f)
    P.key_path(tmp_path).write_text(json.dumps(key))
    P.match_path(tmp_path).write_text(json.dumps(match))
    seal = {"key_sha256": T.file_sha(P.key_path(tmp_path)), "match_sha256": T.file_sha(P.match_path(tmp_path)),
            "survey3": P.SURVEY3_RETIRED}
    doc = P.do_install(tmp_path, entry={T.KEY_RELEASED_2: seal}, user_dir=user, date="test")
    assert [pathlib.Path(m["from"]).name for m in doc["moved_aside"]] == ["Gravity - A.xml"]
    assert (tmp_path / "board-realread" / "replaced-test" / "Gravity - A.xml").read_text() == "earlier"
    assert all((user / n).read_text() == body for n, body in keep.items())
    assert len(doc["installed"]) == 2 * len(T.RELEASED_2)
    assert (user / "Gravity - A.xml").read_text() == "cfc165f7b89d-A"
    assert (tmp_path / "board-tame" / "released-2" / "page" / "install.json").is_file()
    assert not (tmp_path / "board-tame" / "released").exists()
    with pytest.raises(SystemExit):                                  # set 1's seal alone does not open set 2's install
        P.do_install(tmp_path, entry={T.KEY_RELEASED: seal}, user_dir=user, date="test2")
