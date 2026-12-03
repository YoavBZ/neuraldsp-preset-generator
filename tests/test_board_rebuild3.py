"""brdr-3's pure core and declaration (`learn/board_rebuild3.py`; docs/board-plan.md section "T4b: brdr-3"; ledger `board`
`phase_board_rebuild_page3`): names and keys, D0's leak rule extended (`leak_row`: a made-up K3 here; read only, D0's own
leak rows reproduced from the board's and the screen's draws where the private data is present), the preview's gate
form, no count stop (the user's standing rule), the outcome (brdr-3 alone at 90% on BRDR_TABLE; the pooled clean row of
the four pages at 95% beside), the 12-song power (numpy), the draw on the real pool (read only, where present), the
declaration in the ledger and the docs twin. Pure: no numpy at import; test keys are plainly made up."""

import json
import pathlib

import pytest

from learn import board as B
from learn import board_rebuild as RB
from learn import board_rebuild2 as R2
from learn import board_rebuild3 as R3
from learn import board_search as S

REPO = pathlib.Path(__file__).resolve().parents[1]


def test_names_keys_and_seed():
    assert R3.READ3 == "brdr-3" and B.READ_RE.match(R3.READ3)
    assert R3.KEYS3 == ("phase_board_rebuild_page3", "phase_board_rebuild_page3_draw", "phase_board_rebuild_page3_models",
                        "phase_board_rebuild_page3_preview", "phase_board_rebuild_page3_plan",
                        "phase_board_rebuild_page3_stop", "phase_board_rebuild_page3_entry", "phase_board_read_brdr-3",
                        "phase_board_read_brdr-3_outcome")
    assert not set(R3.KEYS3) & set(R2.KEYS2 + RB.REBUILD_KEYS + S.SEARCH_KEYS + B.KEYS + B.MODEL_KEYS)
    assert R3.DRAW_SEED - B.BOARD_SEED == 5 and R3.DRAW_SEED not in (S.SCREEN_SEED, S.CARRIER_SEED, B.PAGE_SEED,
                                                                     B.SIM_SEED)
    assert R3.root3("/made/up") == pathlib.Path("/made/up") / "board-clean3"
    assert R3.work_root("/made/up") == pathlib.Path("/made/up") / "board-clean3" / "rebuild"
    assert R3.NEED == {"clean": 12, "crunch": 0} and R3.SESSION_COUNTS == (7, 5) and R3.SONGS3 == 12


def test_the_module_imports_no_numpy_or_torch_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board_rebuild3; print('numpy' in sys.modules, 'torch' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


# --- the leak rule ---------------------------------------------------------------------------------------------------------------

K3 = {"fold_of_band": {"Made-Up Band X": 0, "Made-Up Band Y": 2},
      "parts": {"p1": {"band": "Made-Up Band X", "source": "made-up", "song": "Song X"},
                "p2": {"band": "Made-Up Band Y", "source": "made-up", "song": "Song Y"}}}


def _song(tag, session, cluster="goat/made_up_1", who="Made-Up Player", set_="goat", group="Made-Up Player"):
    return {"tag": tag, "set": set_, "cluster": cluster, "who": who, "group": group,
            "lender": {"session": session, "band": None}}


def test_leak_row_takes_the_folds_that_saw_neither_the_di_nor_the_session():
    free = R3.leak_row(_song("made-up-a", "made-up/Elsewhere_Full"), K3)
    assert free["folds_clean_di_and_session"] == [0, 1, 2, 3] and not free["flag"]
    on_x = R3.leak_row(_song("made-up-b", "made-up/Made-Up Band X_Song X_Full"), K3)
    assert on_x["folds_clean_di_and_session"] == [0] and on_x["folds_clean_di"] == [0, 1, 2, 3]
    assert RB.preferred_fold(on_x["folds_clean_di_and_session"]) == 0
    di_y = R3.leak_row(_song("made-up-c", "made-up/Elsewhere_Full", group="Made-Up Band Y"), K3)
    assert di_y["folds_clean_di"] == [2] and di_y["folds_clean_di_and_session"] == [2]
    p1 = R3.leak_row(_song("made-up-d", "made-up/Elsewhere_Full", who="Guitar-TECHS P1"), K3)
    assert p1["flag"] and p1["folds_clean_di"] == []


D0 = B.DATA / RB.D0_DIR


@pytest.mark.skipif(not ((D0 / "leak.json").exists() and (D0 / "k3.json").exists()),
                    reason="D0's records are not here")
def test_leak_row_reproduces_d0s_own_leak_table():
    """Read only: D0's leak rows for the board's and the screen's songs, recomputed from their draws by `leak_row`."""
    k3 = json.loads((D0 / "k3.json").read_text())
    assert B.file_sha(D0 / "k3.json") == R3.K3_SHA
    rows = {r["tag"]: r for r in json.loads((D0 / "leak.json").read_text())}
    n = 0
    for p in (B.draw_json(B.board_root(None)), R2.screen_root(None) / "draw.json"):
        for s in json.loads(p.read_text())["songs"]:
            got = R3.leak_row(s, k3)
            assert got["folds_clean_di_and_session"] == rows[s["tag"]]["folds_clean_di_and_session"], s["tag"]
            assert got["folds_clean_di"] == rows[s["tag"]]["folds_clean_di"], s["tag"]
            n += 1
    assert n == 36


# --- the gate, the stops, the outcome ---------------------------------------------------------------------------------------------

def test_the_preview_tuple_and_no_count_stop():
    assert R3.preview_tuple({"why": None, "placement_ms": -1.6, "activity": {"A": 1.0, "B": 0.9}}) == (-2, 1.0, 0.9, True)
    assert R3.preview_tuple({"why": "made up", "placement_ms": -47.0, "activity": {"A": 1.0, "B": 1.0}})[3] is False
    fb = {f"made-up-{i}": RB.fallback_record(RB.FALLBACK_REASONS[2], "a" * 64) for i in range(6)}
    assert R3.entry_stop3(fb, ()) is None                                    # counted, never a stop
    r = R3.stop_record3(R3.STOP_REASONS3[1], {"made-up": 120}, "search --first 2")
    assert r["page"] == "brdr-3" and r["reason"] == R3.STOP_REASONS3[1] and r["lag_note"]
    with pytest.raises(SystemExit):
        R3.stop_record3("made up", {}, "x")
    assert len(R3.FAULT_STOPS) == 4 and "misaligned" in R3.FAULT_STOPS[1]


def _card(i, rf, rm, cls="clean"):
    a, b = RB.REBUILD_PAIR
    letters = {"A": [a], "B": [b]} if i % 2 else {"A": [b], "B": [a]}
    heard = None if rf is None else {a: {"rank": rf, "close": 2}, b: {"rank": rm, "close": 1}}
    return {"tag": B.tag(f"made-up-unit-{i}"), "kind": "built", "cls": cls, "artist": None, "repeat": False,
            "item": {"letters": letters}, "heard": heard, "j0": {a: 0.8, b: 1.0}}


def test_brdr3_decides_alone_and_pools_the_clean_rows_beside():
    cards = [_card(i, 1, 2) for i in range(12)]
    out = R3.brdr3_outcome(cards, 12, sim_draws=0)
    assert out["code"] == "BRDR-above" and out["rows"]["all"]["cards"] == 12 and out["beside"] == {}
    assert out["power_12"]["0.7"] == 0.45 and out["next"] == R3.NEXT
    assert out["confounds"] == {**R3.CONFOUNDS, "true_presets": R3.true_presets_line(None)}
    earlier = [_card(100 + i, 1 + i % 2, 2 - i % 2) for i in range(10)] + [_card(100, 1, 2)]   # one song heard twice
    split = [_card(i, 1 + i % 2, 2 - i % 2) for i in range(12)]
    o = R3.brdr3_outcome(split, 12, cards1=earlier, sim_draws=0)
    p = o["beside"]["pooled_clean"]
    assert o["code"] == "BRDR-unknown" and p["label"].endswith("brdt-1 + brdr-3") and p["deciding"] is False
    assert p["cards"] == 23 and p["interval"] == "95%"
    assert R3.brdr3_outcome([], 12, held=True, hold={"hold": True})["code"] == "BRDR-held"


def test_the_amendment_flagged_songs_leave_the_deciding_row_and_the_pool():
    """Binding 1: an amendment-1 song is read beside, never deciding, and is out of brdr-3's part of the pooled row;
    binding 2: the session and fold rows at 95%; binding 3: the true-preset count in the confounds and beside."""
    cards = [_card(i, 1, 2) for i in range(10)] + [_card(10, 2, 1), _card(11, 2, 1)]
    fl = [cards[10]["tag"], cards[11]["tag"]]
    groups = {"session made-up-a | clean": [c["tag"] for c in cards[:6]],
              "session made-up-b | clean": [c["tag"] for c in cards[6:]], "fold 0": [c["tag"] for c in cards[:5]],
              "fold 2": [c["tag"] for c in cards[5:]], "clean": [c["tag"] for c in cards]}
    o = R3.brdr3_outcome(cards, 12, cards1=[], groups=groups, flagged=fl, label_overlap=9, sim_draws=0)
    assert o["rows"]["all"]["cards"] == 10 and o["rows"]["all"]["above"] == 10 and o["code"] == "BRDR-above"
    bs = o["beside"]
    assert bs["flagged"]["cards"] == 2 and bs["flagged"]["below"] == 2 and bs["with_flagged"]["cards"] == 12
    assert bs["pooled_clean"]["cards"] == 10 and bs["pooled_clean"]["below"] == 0                   # flagged out
    assert set(bs["groups_95"]) == {"session made-up-a | clean", "session made-up-b | clean", "fold 0", "fold 2"}
    assert bs["groups_95"]["fold 2"]["cards"] == 5 and bs["groups_95"]["fold 2"]["interval"] == "95%"
    assert bs["groups"]["fold 2"]["cards"] == 7                                                     # 90%, all cards
    assert bs["true_presets_shared_with_screen"] == 9 and "9 of 12" in o["confounds"]["true_presets"]
    plain = R3.brdr3_outcome(cards, 12, sim_draws=0)
    assert plain["rows"]["all"]["cards"] == 12 and plain["beside"] == {}
    void = R3.brdr3_outcome([dict(c, heard=None) for c in cards], 12, flagged=fl, sim_draws=0)
    assert void["code"] == "BRDR-void"                                                              # the whole page's


def test_the_amendment_is_in_the_ledger_before_the_draw():
    e = _ledger_entry()
    a = e[R3.KEY3_AMEND]
    for k, v in R3.amendment3().items():
        assert a[k] == v, k
    ks = list(e)
    assert ks.index(R3.KEY3_AMEND) > ks.index(R3.KEY3)
    assert R3.KEY3_DRAW not in e or ks.index(R3.KEY3_DRAW) > ks.index(R3.KEY3_AMEND)
    assert a["stop_reasons"]["text"] == R3.STOP_REASONS3[2] and "never used" in a["stop_reasons"]["why"]
    assert R3.KEY3_AMEND not in R3.KEYS3 and R3.declaration3() == {k: e[R3.KEY3][k] for k in R3.declaration3()}
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(a), _private_words(), patterns=hexless) == []


def test_the_12_song_power_recomputes():
    pytest.importorskip("numpy")
    for s, v in R3.POWER_12.items():
        assert B.power(12, s, R3.POWER_TIE) == pytest.approx(v, abs=R3.POWER_TOL), s
    assert R3.POWER_12[0.7] == pytest.approx(0.45, abs=0.01)


@pytest.mark.skipif(not (B.draw_json(B.board_root(None)).exists() and (R2.screen_root(None) / "draw.json").exists()),
                    reason="the board's and the screen's draws are not here")
def test_the_draw_on_the_real_pool_gives_12_clean_songs_on_two_sessions():
    """Read only (zero renders, nothing written): page 3's draw on today's inventory."""
    pytest.importorskip("numpy")
    from learn import board_rebuild3_run as P3

    board_songs = json.loads(B.draw_json(B.board_root(None)).read_text())["songs"]
    screen_songs = json.loads((R2.screen_root(None) / "draw.json").read_text())["songs"]
    pool, labels, lends, _ = B.inventory()
    units, _, _ = B.draw_pool(pool, labels, lends)
    d = P3.draw3(units, board_songs, screen_songs, labels, {u["unit"] for u in pool if u["sealed"]})
    assert P3.draw3_refusal(d, board_songs, screen_songs) is None
    assert len(d["songs"]) == 12 and d["session_counts"] == list(R3.SESSION_COUNTS)
    assert d["screen_overlap"] == {"di_files": [], "units": []} and d["shared_sections"] == R3.SHARED_SECTIONS
    assert d["screen_label_overlap"] == 9                                      # confound 3 (the review's count)


# --- the declaration and the docs ----------------------------------------------------------------------------------------------

def _private_words():
    from tests.test_board_rebuild2 import _private_words as words

    return words()


def _ledger_entry():
    doc = json.loads((REPO / B.LEDGER_PATH).read_text())
    return next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)


def test_the_declaration_is_in_the_ledger_after_brdt1s_outcome():
    e = _ledger_entry()
    d = e[R3.KEY3]
    for k, v in R3.declaration3().items():
        assert d[k] == v, k
    assert set(d["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    ks = list(e)
    assert ks.index(R3.KEY3) > ks.index(B.READ_KEY_PREFIX + "brdt-1_outcome") > ks.index(R2.KEY2_READ_OUT)
    assert all(ks.index(k) > ks.index(R3.KEY3) for k in R3.KEYS3[1:] if k in e)
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(d), _private_words(), patterns=hexless) == []


def test_the_twin_declares_brdr3_and_stays_public_safe():
    doc = (REPO / B.PLAN).read_text()
    assert B.leaks(doc, _private_words()) == []
    sec = doc[doc.index("## T4b: brdr-3"):]
    for w in ("brdr-3", "phase_board_rebuild_page3", "phase_board_rebuild_page3_preview", "confound", "7 / 5", "fold 0",
              "0.45", "95%", "BRDR_TABLE", "balanced", "real faults"):
        assert w in sec, w
    assert "brdr-3" in (REPO / "docs" / "DOCS-INDEX.md").read_text()
    assert "brdr-3" in (REPO / "docs" / "ROADMAP.md").read_text()[:12000]
