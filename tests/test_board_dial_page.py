"""brdi-1's and brdj-1's pages (N4 of the brd-dial next plan): letters, same-sound cards, the beside rows, the seals, the
install's and the read's guards, the read's cells; zero renders."""

import ast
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
    with pytest.raises(SystemExit, match="neither"):
        P.pref_of("C", lt, D.DIAL)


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
    assert "seal the answers first" in P.answers_refusal(D.READ, {}, "a")
    assert P.answers_refusal(D.READ, {D.KEY_READ: {"sha256": "a"}}, "a") is None
    assert "not" in P.answers_refusal(M.READ_J, {M.KEY_READ: {"sha256": "b"}}, "a")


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
