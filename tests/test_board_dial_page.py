"""brdi-1's and brdj-1's pages (N4 of the brd-dial next plan): letters, same-sound cards, the beside rows, the seals, the
install's and the read's guards, the read's cells; zero renders."""

import ast
import hashlib
import json
import pathlib

import pytest

from learn import board_dial as D
from learn import board_dial_page as P
from learn import board_multi as M

REPO = pathlib.Path(__file__).resolve().parents[1]


def test_the_module_imports_only_the_standard_library_at_module_level():
    tree = ast.parse((REPO / "learn" / "board_dial_page.py").read_text())
    names = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            names |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            names.add((node.module or "").split(".")[0])
    assert names <= {"__future__", "argparse", "json", "math", "pathlib", "random", "shutil", "sys", "time", "learn"}


def test_the_reads():
    assert P.READS[D.READ]["db"] == "survey6" and P.READS[M.READ_J]["db"] == "survey7"
    assert P.READS[D.READ]["first"] == D.DIAL and P.READS[M.READ_J]["first"] == M.MULTI
    with pytest.raises(SystemExit, match="no read"):
        P.page_root("brdx-1")


def test_the_letters_are_seeded_per_read_and_song():
    g = [(D.DIAL,), (D.PRODUCT,)]
    a = P.letters_of(D.READ, "t1", g)
    assert a == P.letters_of(D.READ, "t1", g) and set(a) == {"A", "B"}
    seen = {json.dumps(P.letters_of(r, t, g)) for r in (D.READ, M.READ_J) for t in ("t1", "t2", "t3", "t4", "t5")}
    assert len(seen) == 2                                                    # both orders occur
    assert P.letters_of(D.READ, "t1", [(D.DIAL, D.PRODUCT)]) == {"A": sorted([D.DIAL, D.PRODUCT])}


def test_same_sound_shares_a_letter():
    from learn import board_tame as T

    ident = lambda x: x                                                                      # noqa: E731
    docs = {D.DIAL: {"select": 0, "amp": "pr12", "settings": {"m/a": "0.5", T.OUTPUT: "1"}},
            D.PRODUCT: {"select": 0, "amp": "pr12", "settings": {"m/a": "0.5", T.OUTPUT: "-2"}}}
    assert len(P.groups_of(docs, ident)) == 1
    docs[D.PRODUCT]["amp"] = "ac20"
    assert len(P.groups_of(docs, ident)) == 2
    docs[D.PRODUCT].update(amp="pr12", settings={"m/a": "0.6", T.OUTPUT: "1"})
    assert len(P.groups_of(docs, ident)) == 2


def test_the_beside_rows_put_the_gate_first():
    a = {"parameters/gateThreshold": "-60", "m/x": "0.5", "m/y": "1", "parameters/gateActive": "true"}
    b = {"parameters/gateThreshold": "-40", "m/x": "0.5", "m/y": "0", "parameters/gateActive": "true"}
    got = P.head_diffs(a, b, ["m/y", "m/x"])
    assert [r["key"] for r in got] == ["parameters/gateThreshold", "m/y"]
    assert P.head_diffs({"m/s": "True"}, {"m/s": "true"}, ["m/s"]) == []


def test_pref_of():
    lt = {"A": [D.PRODUCT], "B": [D.DIAL]}
    assert P.pref_of("B", lt, D.DIAL) == 1.0 and P.pref_of("A", lt, D.DIAL) == 0.0
    assert P.pref_of("tie", lt, D.DIAL) == 0.5 and P.pref_of(None, lt, D.DIAL) is None
    for word in ("C", "a", "Neither", "Neither is close", "none", "0.5"):      # not what the page stores: refused
        with pytest.raises(SystemExit, match="neither a letter nor a tie"):
            P.pref_of(word, lt, D.DIAL)
    for first in (D.DIAL, D.PRODUCT):                                         # "Neither is close" leans to no preset
        assert P.pref_of("neither", lt, first) == P.pref_of("tie", lt, first) == 0.5


def _key(n_cards, n_same=0, first=D.DIAL, second=D.PRODUCT):
    songs, cards = {}, []
    for i in range(n_cards):
        t = f"t{i}"
        songs[t] = {"title": f"Song {i}", "letters": {"A": [second], "B": [first]}, "card": True}
        cards.append(t)
    for i in range(n_same):
        songs[f"s{i}"] = {"title": f"Same {i}", "letters": {"A": sorted([first, second])}, "card": False}
    return {"songs": songs, "cards": cards, "no_card": n_same, "diff_cards": n_cards}


def test_the_brdi_read_codes_the_cell_and_the_agreement_beside():
    pytest.importorskip("scipy")
    key = _key(8, 3)
    ans = {f"t{i}": {"closer": "B"} for i in range(7)}
    ans["t7"] = {"closer": "A", "controls_seen": True}
    codes = {"clean": "DKS-level", "crunch": "DKS-level"}
    picks = {f"t{i}": ("dial" if i < 4 else "model") for i in range(8)}
    got = P.page_read(D.READ, key, ans, codes, picks)
    assert got["answered"] == 8 and got["read_ok"] and got["share"]["cards"] == 8 and got["share"]["no_card"] == 3
    assert got["code"] == D.brdi_code(True, got["share"]["reading"], got["share"]["share"], codes, 8)
    assert got["then"] == D.brdi_then(got["code"])
    assert got["controls_seen"] == ["t7"] and got["without_seen"]["cards"] == 7
    assert got["agree"]["cards"] == 8 and got["agree"]["split"] == {"dial": 4, "other": 4}


CODES = {"clean": "DKS-level", "crunch": "DKS-level"}


def _sheet(n, said, left=None):
    """Made-up answers: `said` in turn over n cards, all but `left` of them ticked (None: no tick on any)."""
    return {f"t{i}": {"closer": said[i % len(said)], "controls_seen": left is not None and i >= left} for i in range(n)}


def _read(n, said, left=None, same=0):
    return P.page_read(D.READ, _key(n, same), _sheet(n, said, left), CODES, {f"t{i}": "dial" for i in range(n)})


def test_neither_is_close_reads_as_a_tie_and_is_counted():
    tie, got = _read(11, ("B", "tie", "A", "B")), _read(11, ("B", "neither", "A", "B"))
    assert got.pop("neither") == 3 and "neither" not in tie                   # its number is kept, and only where there is one
    assert got == tie and got["share"]["ties"] == 3 and got["prefs"]["t1"] == 0.5
    ten = _read(11, ("neither",) + ("B",) * 9 + (None,))                      # an answered card: 10 of 11 is enough
    assert ten["answered"] == 10 and ten["read_ok"] and ten["neither"] == 1
    assert not _read(11, ("neither",) + ("B",) * 8 + (None, None))["read_ok"]
    stray = P.page_read(D.READ, _key(6), {**_sheet(6, ("B",)), "s0": {"closer": "neither"}}, CODES)
    assert "neither" not in stray                                             # a song without a card is not counted


@pytest.mark.parametrize("said", [("A",), ("B",), ("tie",), ("neither",), ("B", "neither", "A", "tie", "B"),
                                  ("neither", None, "B", "B", "B", "B", "tie", "B", "A", "B", "B")])
def test_every_count_of_cards_and_ticks_reads(said, monkeypatch):
    from learn import ladder_ear as L, pretrain_set as PS, score_ear as SE

    monkeypatch.setattr(L, "mean_interval", lambda pairs: SE.interval(pairs, PS.t90, boot=20))    # the draws make pct_lo only
    for n in range(12):
        for left in (None, *range(n + 1)):
            for same in {0, 1, 2, 11 - n}:
                got = _read(n, said, left, same)
                row, rest = got["without_seen"], [t for t in got["prefs"] if t not in got["controls_seen"]]
                assert got["code"] in {c["code"] for c in D.BRDI_TABLE} and got["read_ok"] == (got["code"] != "BRDI-void")
                assert json.loads(json.dumps(P.printed(got, "x"), allow_nan=False))["neither"] == got.get("neither", 0)
                assert (row is not None) == (got["read_ok"] and bool(got["controls_seen"]) and len(rest) > 1)
                for r in filter(None, (got["read_ok"] and got["share"], row)):
                    assert (r["lo90"] is None) == (r["hi90"] is None) == (r["cards"] < 3)
                    assert r["cards"] >= D.MIN_DIFF_CARDS or r["reading"] == D.NOT_KNOWN
                assert (P.no_interval(got) is None) == (row is not None and row["cards"] >= 3)
                assert ("no_interval" in (row or {})) == (row is not None and row["cards"] < 3)


def test_the_row_of_the_cards_not_ticked_says_when_it_has_no_interval():
    two = _read(11, ("B",), 2)
    why = "not ticked: 2 of 11 cards. Under 3 there is no interval, so this is no reading"
    assert two["without_seen"]["no_interval"] == why == P.printed(two, "s")["without_seen"]
    assert two["without_seen"]["lo90"] is two["without_seen"]["hi90"] is None and two["code"] == "BRDI-above"
    for k in (0, 1):
        assert _read(11, ("B",), k)["without_seen"] is None and f": {k} of 11" in P.no_interval(_read(11, ("B",), k))
    assert P.printed(_read(11, ("B",), 3), "s") == {
        "code": "BRDI-above", "neither": 0, "sha256": "s",
        "without_seen": {"cards": 3, "share": 1.0, "lo90": 1.0, "hi90": 1.0, "reading": D.NOT_KNOWN}}
    blank = _read(11, ("B", "B", None) + ("B",) * 8, 3)                       # a card left blank is in neither number
    assert P.no_interval(blank) == why.replace("of 11", "of 10") and blank["without_seen"]["cards"] == 2
    assert P.no_interval(_read(11, ("B",))) == "no card is ticked"
    assert P.no_interval(_read(11, ("B", None), 2)) == "the sheet is not read"


def _desk(tmp_path, monkeypatch, capsys):
    """The real `read` command on a made-up page of 11 cards. -> (run(answers file's content, sealed) -> what it prints,
    read.json's path, the files there are)."""
    from learn import product_parity as PP

    def put(p, obj):
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(obj))
        return hashlib.sha256(p.read_bytes()).hexdigest()

    pp, key, file = P.paths(D.READ, tmp_path), _key(11), tmp_path / "answers.json"
    put(pp["key"], key)
    picks = put(M.picks2_path(tmp_path), {"songs": {t: {"pick": "dial"} for t in key["cards"]}})

    def run(doc, sealed=True):
        sha = put(file, doc)
        entry = {D.KEY_RELEASED: {"picks2_sha256": picks}, D.KEY_BUILT_OUT: {"codes": CODES},
                 **({D.KEY_READ: {"sha256": sha}} if sealed else {})}
        monkeypatch.setattr(PP, "main_entry", lambda: entry)
        assert P.main(["read", "--read", D.READ, "--answers", str(file), "--data-dir", str(tmp_path)]) is None
        return json.loads(capsys.readouterr().out)

    return run, pp["read"], lambda: {f for f in tmp_path.rglob("*") if f.is_file() and f != file}


def test_the_read_from_made_up_files(tmp_path, capsys, monkeypatch):
    run, out, _ = _desk(tmp_path, monkeypatch, capsys)
    said = run({"answers": _sheet(11, ("B", "neither"), 2), "di": {"t0": {"di": "good"}}, "browser_had": {}})     # the Copy form
    doc = json.loads(out.read_text())
    assert said["neither"] == doc["neither"] == doc["share"]["ties"] == 5 and said["code"] == doc["code"]
    assert said["without_seen"] == doc["without_seen"]["no_interval"]
    assert doc["answers_sha256"] == hashlib.sha256((tmp_path / "answers.json").read_bytes()).hexdigest()


FULL = _sheet(11, ("B",))
NO_ANSWERS = "does not hold the songs in one 'answers'"


@pytest.mark.parametrize("sealed", [False, True])                              # the same words with or without the seal
@pytest.mark.parametrize("doc, why", [
    (FULL, NO_ANSWERS), ({}, NO_ANSWERS), (None, NO_ANSWERS), ([], NO_ANSWERS), ({"answers": None}, NO_ANSWERS),
    ({"answers": [FULL]}, NO_ANSWERS), ({"answers": {"answers": FULL}}, NO_ANSWERS),
    ({"answers": {"answers": FULL, "di": {}}, "di": {}}, NO_ANSWERS),
    ({"answers": {("t-3" if t == "t3" else t): a for t, a in FULL.items()}}, "not on the page: t-3$"),      # one id misspelt
    ({"answers": {**FULL, "z": {"closer": "?"}, "x": None}}, "not on the page: x, z$"),
    ({"answers": {t: {"data": a} for t, a in FULL.items()}}, "no song has a 'closer' .* 0 of 11 songs are answered"),
    ({"answers": {t: {"closer": None, "note": "x"} for t in FULL}}, "no song has a 'closer'"),
    ({"answers": {}}, "no song has a 'closer'"),
    ({"answers": {**FULL, "t3": {"closer": "Neither"}}}, "neither a letter nor a tie"),
])
def test_a_file_that_is_no_sheet_of_the_page_is_refused_and_nothing_is_written(doc, why, sealed, tmp_path, capsys, monkeypatch):
    run, out, files = _desk(tmp_path, monkeypatch, capsys)
    before = files()
    with pytest.raises(SystemExit, match=why):
        run(doc, sealed)
    assert not out.exists() and files() == before


def test_the_missing_seal_says_how_many_songs_are_answered_and_nothing_is_written(tmp_path, capsys, monkeypatch):
    run, out, files = _desk(tmp_path, monkeypatch, capsys)
    before = files()
    every = _sheet(11, ("A", "B", "tie", "neither"))                          # each of the page's four words is an answer
    for sheet, says in ((every, "11 of 11 songs are answered$"), ({**every, "t0": None}, "10 of 11 songs are answered$"),
                        ({t: a for t, a in every.items() if t not in ("t1", "t2")},
                         "9 of 11 songs are answered: too few for a read, so ask for the rest before sealing$")):
        with pytest.raises(SystemExit, match="seal the answers first. " + says):
            run({"answers": sheet}, sealed=False)
        assert not out.exists() and files() == before


@pytest.mark.parametrize("answered", [1, 9])
def test_a_sealed_sheet_with_songs_unanswered_keeps_its_declared_outcome(answered, tmp_path, capsys, monkeypatch):
    run, out, _ = _desk(tmp_path, monkeypatch, capsys)
    said = run({"answers": {t: a for t, a in FULL.items() if int(t[1:]) < answered}})
    assert said["code"] == json.loads(out.read_text())["code"] == "BRDI-void"


def test_the_ledger_holds_the_reads_rules_as_the_coordinators():
    doc = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    board = next(t for t in doc["tests"] if t.get("test_id") == "board")
    assert board[P.KEY_READ_RULES] == P.READ_RULES and P.KEY_READ_RULES == "phase_board_read_brdi-1_rules"
    assert P.READ_RULES["by"] == "the coordinator's decision, 2026-12-30, before any answer was read"
    keys = list(board)
    assert D.KEY_READ not in board or keys.index(P.KEY_READ_RULES) < keys.index(D.KEY_READ)


def test_the_brdj_read_and_a_thin_page():
    pytest.importorskip("scipy")
    key = _key(5, 6, first=M.MULTI, second=D.PRODUCT)
    got = P.page_read(M.READ_J, key, {f"t{i}": {"closer": "B"} for i in range(5)})
    assert got["code"] == "BRDJ-thin"
    got = P.page_read(M.READ_J, _key(8, first=M.MULTI), {"t0": {"closer": "B"}})
    assert got["code"] == "BRDJ-void"


def test_the_opponent_is_brdis_best():
    assert P.opponent_of({D.KEY_READ_OUT: {"code": "BRDI-above"}}) == D.DIAL
    assert P.opponent_of({D.KEY_READ_OUT: {"code": "BRDI-level-switch"}}) == D.DIAL
    assert P.opponent_of({D.KEY_READ_OUT: {"code": "BRDI-lean-keep"}}) == D.PRODUCT
    with pytest.raises(SystemExit, match="brdi-1 first"):
        P.opponent_of({})


def test_the_install_waits_for_the_seal_and_dks():
    e = {D.KEY_RELEASED: {"key_sha256": "k", "match_sha256": "m"},
         D.KEY_BUILT_OUT: {"codes": {"clean": "DKS-level", "crunch": "DKS-level"}}}
    assert P.install_refusal(D.READ, e, "k", "m") is None
    assert "does not hold" in P.install_refusal(D.READ, e, "k", "x")
    assert "seal the key first" in P.install_refusal(D.READ, {}, "k", "m")
    assert "does not lead to the page" in P.install_refusal(D.READ, {**e, D.KEY_BUILT_OUT: {"codes": {
        "clean": D.DKS_OPEN, "crunch": "DKS-level"}}}, "k", "m")
    ej = {M.KEY_RELEASED: {"key_sha256": "k", "match_sha256": "m"}, M.KEY_BUILT_OUT: {"code": "MSB-level"}}
    assert "no released" in P.install_refusal(M.READ_J, ej, "k", "m")
    assert P.install_refusal(M.READ_J, {**ej, M.KEY_BUILT_OUT: {"code": "MSB-gains"}}, "k", "m") is None


def test_the_read_waits_for_the_answers_seal():
    assert "seal the answers first" in P.answers_refusal(D.READ, {}, "a", 11, 11)
    assert P.answers_refusal(D.READ, {D.KEY_READ: {"sha256": "a"}}, "a", 11, 11) is None
    assert "not" in P.answers_refusal(M.READ_J, {M.KEY_READ: {"sha256": "b"}}, "a", 11, 11)


def test_the_seal_body_holds_hashes_only():
    key = _key(1, 1)
    match = {"songs": {"t0": {"target_lufs": -20.12345, "spread_db": 0.01234,
                              "letters": {"A": {"null_db": -90.0}, "B": {"null_db": -80.0}}}}}
    presets = {"t0": {D.DIAL: "d", D.PRODUCT: "p"}, "s0": {D.DIAL: "d", D.PRODUCT: "d"}}
    body = P.seal_doc(D.READ, key, "k", match, "m", presets, "picks")
    assert body["key_sha256"] == "k" and body["picks2_sha256"] == "picks" and body["letters_dry"] is True
    assert body["songs"]["t0"]["worst_null_db"] == -80.0 and body["songs"]["s0"]["card"] is False
    assert "settings" not in json.dumps(body) and body["page_db"] == "survey6"
    assert "picks2_sha256" not in P.seal_doc(M.READ_J, key, "k", match, "m", presets)


def test_the_letters_step_writes_the_key_and_the_beside_rows_once(tmp_path, monkeypatch):
    from learn import board_dial_run as DR
    from learn import board_tame as T

    docs = {}
    for i in range(7):
        a = {"select": 0, "amp": "pr12", "cls": "clean", "settings": {"m/a": "0.5", T.OUTPUT: "0",
                                                                      "parameters/gateThreshold": "-60"}}
        b = {**a, "settings": {**a["settings"], "m/a": "0.5" if i == 0 else f"0.{i + 5}", T.OUTPUT: "1"}}
        docs[f"t{i}"] = {D.DIAL: a, D.PRODUCT: b}
    monkeypatch.setattr(P, "sources", lambda rid, data=None, entry=None: docs)
    monkeypatch.setattr(P, "titles", lambda: {t: ("released", f"Song {t}", None) for t in docs})
    fz = tmp_path / "freeze.json"
    fz.write_text(json.dumps({"ship_list": ["m/a"]}))
    monkeypatch.setattr(DR, "freeze_paths", lambda data=None: (fz, tmp_path))
    key, sha = P.do_letters(D.READ, tmp_path, canon=lambda x: x)
    assert key["diff_cards"] == 6 and key["no_card"] == 1 and key["page"] and key["cards"] == [f"t{i}" for i in
                                                                                               range(1, 7)]
    beside = json.loads(P.paths(D.READ, tmp_path)["beside"].read_text())
    assert beside["key_sha256"] == sha and beside["songs"]["t1"]["heads"][0]["key"] == "m/a"
    for t in docs:                                                     # finding 6: the gate beside every card, always
        assert set(beside["songs"][t]["gate"]) == {D.DIAL, D.PRODUCT}
        assert set(beside["songs"][t]["gate"][D.DIAL]) == set(P.BESIDE_FIRST)
    assert "brd-" not in json.dumps({t: s["letters"] for t, s in key["songs"].items()}).replace(D.DIAL, "").replace(
        D.PRODUCT, "")
    with pytest.raises(SystemExit, match="written once"):
        P.do_letters(D.READ, tmp_path, canon=lambda x: x)


def test_the_letters_refuse_a_wet_letter(tmp_path, monkeypatch):
    """Finding 4: the page says both letters are dry, so a time effect or an effect switch on refuses."""
    from learn import board_dial_run as DR

    dry = {"select": 0, "amp": "pr12", "cls": "clean", "settings": {"m/a": "0.5"}}
    wet = {**dry, "settings": {"m/a": "0.5", "delay/delayActive": "true"}}
    monkeypatch.setattr(P, "sources", lambda rid, data=None, entry=None: {"t0": {D.DIAL: dry, D.PRODUCT: wet}})
    monkeypatch.setattr(P, "titles", lambda: {"t0": ("released", "Song", None)})
    fz = tmp_path / "freeze.json"
    fz.write_text("{}")
    monkeypatch.setattr(DR, "freeze_paths", lambda data=None: (fz, tmp_path))
    with pytest.raises(SystemExit, match="dry"):
        P.do_letters(D.READ, tmp_path, canon=lambda x: x)
    assert not P.paths(D.READ, tmp_path)["key"].exists()


def test_no_stage_under_six_cards(tmp_path):
    p = P.paths(D.READ, tmp_path)["key"]
    P.save_once(p, _key(5, 6), D.READ, tmp_path)
    with pytest.raises(SystemExit, match="no page"):
        P.do_stage(D.READ, tmp_path)


def test_the_cards_show_no_entry_name(tmp_path):
    pp = P.paths(D.READ, tmp_path)
    key = _key(6)
    P.save_once(pp["key"], key, D.READ, tmp_path)
    P.save_once(pp["match"], {"songs": {}}, D.READ, tmp_path)
    doc, _ = P.do_cards(D.READ, tmp_path)
    text = json.dumps(doc["cards"])
    assert len(doc["cards"]) == 6 and D.DIAL not in text and D.PRODUCT not in text and M.MULTI not in text
    assert doc["cards"][0]["db"] == "survey6/t0" and doc["cards"][0]["checkbox"]["id"] == "controls_seen"


def test_writes_stay_under_the_reads_page_folder(tmp_path):
    with pytest.raises(SystemExit, match="outside"):
        P.save_once(tmp_path / "x.json", {}, D.READ, tmp_path)
