"""brdr-4's core (`learn/board_rebuild4.py`, unit A2): the draw (sessions of 6, the DI files balanced over their former
session, amps 2/2/2 a session, no (DI, label) pair of an earlier page, no label twice), its refusal, the fold-2 rule,
amendment 10's session line, the outcome's beside rows and the declaration the ledger holds. Made-up keys."""

import json
import pathlib

import pytest

from learn import board as B
from learn import board_rebuild4 as R4

REPO = pathlib.Path(__file__).resolve().parents[1]
K3 = {"fold_of_band": {"Made-Up Band X": 0, "Made-Up Band Y": 2}, "parts": {}}


def test_the_module_imports_no_numpy_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board_rebuild4; print('numpy' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False", out.stderr


def _labels():
    return [{"unit": f"made-up-l{i}", "amp": B.AMPS[i % 3], "source": "made-up", "key": f"k{i}", "sha": "s",
             "cluster": f"made-up/lab-{i}", "who": f"Other {i % 4}", "cls": "clean"} for i in range(60)]


def _dis(n=12):
    labs = _labels()
    return [{"unit": f"made-up-u{i}", "cluster": f"made-up/di-{i}", "set": "goat", "group": f"made-up/di-{i}",
             "who": "Made-Up Player", "models": [], "former": {"session": f"former-{i % 3}", "tag": f"t{i}",
                                                               "page": "board"},
             "fit": [lb for lb in labs if lb["cluster"] != f"made-up/di-{i}"]} for i in range(n)]


def _sessions(k=2):
    return [{"id": f"s{j}", "mode": "stored" if j == 0 else "new-session", "session": f"made-up-session-{j}",
             "band": None, "slots": ([{"section": f"sec-{j}-{i}", "example": i, "donor_unit": f"donor-{i}"}
                                      for i in range(6)] if j == 0 else [{"start_s": 20.0 * i} for i in range(6)])}
            for j in range(k)]


def test_the_draw_takes_six_songs_a_session_balanced_with_amps_two_each():
    used = {("made-up/di-0", "made-up-l1", B.AMPS[1])}
    d = R4.draw4(_dis(), _sessions(), used, {("made-up-l5", B.AMPS[2])})
    assert len(d["songs"]) == 12 and R4.draw4_refusal(d, used) is None
    for sid in ("s0", "s1"):
        ss = [s for s in d["songs"] if s["session_id"] == sid]
        assert sorted(sum(1 for s in ss if s["amp"] == a) for a in B.AMPS) == [2, 2, 2]
        assert sorted({s["former_session"] for s in ss}) == ["former-0", "former-1", "former-2"]   # balanced
    assert not any((s["cluster"], s["label"]["unit"], s["label"]["amp"]) in used for s in d["songs"])
    st = [s for s in d["songs"] if s["mode"] == "stored"]
    assert all(s["donor"] and s["lender"]["section"] for s in st)
    assert d == R4.draw4(_dis(), _sessions(), used, {("made-up-l5", B.AMPS[2])})                   # seeded


def test_the_draws_refusal_names_each_fault():
    used = set()
    d = R4.draw4(_dis(), _sessions(), used)
    s0 = d["songs"][0]
    assert "earlier page" in R4.draw4_refusal(d, {(s0["cluster"], s0["label"]["unit"], s0["label"]["amp"])})
    bad = {**d, "songs": [dict(s0, label={**s0["label"], "cluster": s0["cluster"]})] + d["songs"][1:]}
    assert "own DI file" in R4.draw4_refusal(bad, used)
    assert "songs, not 6" in R4.draw4_refusal({**d, "songs": d["songs"][1:]}, used)
    with pytest.raises(SystemExit, match="DI files for"):
        R4.draw4(_dis(5), _sessions(), used)


def test_fold_2_for_every_song():
    d = R4.draw4(_dis(), _sessions(), set())
    assert R4.fold2_refusal(d["songs"], K3) is None
    s = dict(d["songs"][0], lender={**d["songs"][0]["lender"], "band": "Made-Up Band Y"})
    assert R4.fold2_refusal([s], K3) is None                    # fold 2's own band: fold 2 never saw it
    s = dict(d["songs"][0], lender={**d["songs"][0]["lender"], "band": "Made-Up Band X"})
    assert "not fold-2 clean" in R4.fold2_refusal([s], K3)      # fold 0's band: fold 2 trained on it


def test_amendment_10s_session_line():
    rows = {"s0": {"reading": B.HEARD_ABOVE}, "s1": {"reading": B.NOT_KNOWN}, "s2": None}
    got = R4.session_lines(rows, "BRDR-above")
    assert got["above"] == ["s0"] and got["not_above"] == ["s1", "s2"]
    assert got["line"] == "heard above over 1 of 3 sessions; not above: s1, s2" and got["claim"]
    assert R4.session_lines(rows, "BRDR-unknown")["claim"] is None


def _cards(tags, up=True):
    a, b = B.REBUILD_PAIR
    return [{"tag": t, "cls": "clean", "repeat": False, "heard": {"A": 1, "B": 2} if up else {"A": 2, "B": 1},
             "item": {"letters": {"A": [a], "B": [b]}}} for t in tags]


def test_the_outcome_carries_the_session_rows_and_its_next_text():
    pytest.importorskip("numpy")
    from learn import board_page as P

    tags = [f"made-up-{i}" for i in range(8)]
    items = [{"card": i + 1, "id": f"i{i}", "tag": t, "kind": "built", "cls": "clean",
              "letters": {"A": [B.REBUILD], "B": [B.MODEL]}, "repeat_of": None} for i, t in enumerate(tags)]
    key = {"first": B.REBUILD, "second": B.MODEL, "items": items}
    cards = P.read_cards(key, {f"i{i}": {"rank": {"A": 1, "B": 2}} for i in range(8)}, {})
    out = R4.brdr4_outcome(cards, 8, sim_draws=0, sessions={t: f"s{i % 2}" for i, t in enumerate(tags)},
                           cards1=[], label_overlap=3, tally={"all": {"songs": 8}})
    assert out["code"] == "BRDR-above" and out["next"] == R4.NEXT4["BRDR-above"]
    assert set(out["beside"]["sessions_95"]) == {"s0", "s1"} and out["beside"]["session_line"]["line"]
    assert out["beside"]["true_presets_shared_with_earlier_pages"] == 3 and out["beside"]["move_tally"]
    assert out["beside"]["pooled_clean"]["cards"] == 8


HISTORY = [{"event": "read", "read": B.DAY1, "first": B.CEIL, "second": B.NOW, "code": "BRD-heard"},
           {"event": "read", "read": B.READ_MODEL, "first": B.MODEL, "second": B.NOW, "code": "BRDM-above"},
           {"event": "read", "read": "brdr-3", "first": B.REBUILD, "second": B.MODEL, "code": "BRDR-above",
            "reading": B.HEARD_ABOVE}]
CANDS = {B.MODEL, B.REBUILD, B.SPLIT, B.REBUILD2}


def _brdr4(code):
    return {"event": "read", "read": B.READ_REBUILD4, "first": B.REBUILD, "second": B.MODEL, "code": code}


@pytest.mark.parametrize("code, clean", [("BRDR-held", B.REBUILD), ("BRDR-void", B.REBUILD),
                                         ("BRDR-above", B.REBUILD), ("BRDR-unknown", B.REBUILD),
                                         ("BRDR-below", B.MODEL)])
def test_current_bests_on_each_brdr4_cell(code, clean):
    before = B.current_bests(HISTORY, CANDS)
    assert before[("built", "clean")] == B.REBUILD                      # brdr-3's BRDR-above
    got = B.current_bests(HISTORY + [_brdr4(code)], CANDS)
    assert got[("built", "clean")] == clean
    assert {s: v for s, v in got.items() if s != ("built", "clean")} == {s: v for s, v in before.items()
                                                                         if s != ("built", "clean")}


def test_brdr4s_table_by_its_read_id():
    assert B.brdr4_table_problems() == []
    assert B.brdr4_table_problems(B.BRDR4_TABLE[:-1])                    # a removed cell fails the guard
    assert B.table_of_read(B.READ_REBUILD4, *B.REBUILD_PAIR) is B.BRDR4_TABLE
    assert B.coded_cell(*B.REBUILD_PAIR, "BRDR-unknown", rid=B.READ_REBUILD4)["best"] == B.REBUILD
    assert B.coded_cell(*B.REBUILD_PAIR, "BRDR-unknown")["best"] == B.MODEL     # brdr-1 to brdr-3: by pair, unchanged
    assert B.coded_cell(*B.REBUILD_PAIR, "BRDR-unknown", rid="brdr-3")["best"] == B.MODEL
    assert [c["code"] for c in B.BRDR4_TABLE] == ["BRDR-held", "BRDR-void", "BRDR-above", "BRDR-unknown",
                                                  "BRDR-below"]
    with pytest.raises(SystemExit, match="read id"):
        B.current_best(HISTORY + [_brdr4("BRDR-above")], CANDS)


def test_the_ledger_holds_the_tables_decision():
    led = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    e = next(t for t in led["tests"] if t.get("test_id") == B.LEDGER_ID)
    assert e[R4.KEY4_TABLE] == R4.table_note4()


def test_the_ledger_holds_a2s_declaration():
    led = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    e = next(t for t in led["tests"] if t.get("test_id") == B.LEDGER_ID)
    assert e[R4.KEY4_CODE] == R4.declaration4()
    d = R4.declaration4()
    assert R4.KEY4_GO in d["keys"]["new_in_a2"] and d["songs"]["songs"] == 24
    text = json.dumps(d)
    assert not any(w in text for w in ("Forkupines", "Travelling", "Hazael", "Hirata", "Peter White"))
