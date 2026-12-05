"""cardcheck-1's pure core and declaration (`learn/board_cardcheck.py`; the real-song plan's Phase 1, its review's binding
amendments A1 to A9; ledger `board` `phase_board_cardcheck`): names and keys, the selection rule on made-up sealed
records (A1), the rows (A2), BRDK_TABLE and its guard (A2, A3), the screen's prediction (A6), the printed limits (A8),
the declaration in the ledger and the docs twin. Pure: no numpy; test tags are plainly made up."""

import json
import pathlib
import subprocess
import sys

import pytest

from learn import board as B
from learn import board_cardcheck as K
from learn import board_rebuild as RB
from learn import board_rebuild2 as R2
from learn import board_rebuild3 as R3
from learn import board_search as S

REPO = pathlib.Path(__file__).resolve().parents[1]
A, BL, NK = B.HEARD_ABOVE, B.HEARD_BELOW, B.NOT_KNOWN


def test_names_keys_and_folders():
    assert K.READ == "cardcheck-1" and B.READ_RE.match(K.READ)
    assert K.KEYS == ("phase_board_cardcheck", "phase_board_cardcheck_songs", "phase_board_cardcheck_screen",
                      "phase_board_read_cardcheck-1", "phase_board_read_cardcheck-1_outcome")
    taken = set(R3.KEYS3 + R2.KEYS2 + RB.REBUILD_KEYS + S.SEARCH_KEYS + B.KEYS + B.MODEL_KEYS)
    assert not set(K.KEYS) & taken
    assert K.PAIR == (B.REBUILD, B.MODEL) and K.RECIPE_XLANCE == RB.RECIPE == "cprime-xlance"
    assert K.RECIPE_MOISES == "cprime-moises" and K.RECIPE_MOISES not in B.REAL_CARRIERS
    assert K.cardset_root(K.OWN, "/made/up") == pathlib.Path("/made/up/board/cardsets/cprime-xlance")
    assert K.cardset_root(K.OTHER, "/made/up").name == "cprime-xlance-otherfold"
    assert K.work_root("/made/up") == pathlib.Path("/made/up/board/cardcheck")
    with pytest.raises(SystemExit):
        K.cardset_root("made-up", "/made/up")
    assert K.REAL_FOLD == 2 and K.SOURCE_READS == ("brdr-1", "brdr-2", "brdr-3", "brdt-1")


@pytest.mark.parametrize("mod", ["learn.board_cardcheck", "learn.board_cardcheck_run", "learn.board_cardcheck_page"])
def test_the_modules_import_no_numpy_or_torch(mod):
    code = f"import sys; import {mod}; print('numpy' in sys.modules, 'torch' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


def test_root_labels_follow_each_sealed_page():
    assert K.root_label("brdr-1", {}, "made-up-a") == "board"
    assert K.root_label("brdr-2", {"roots": {"made-up-a": "screen"}}, "made-up-a") == "screen"
    assert K.root_label("brdr-2", {"roots": {"made-up-a": "screen"}}, "made-up-b") == "board"   # a spare: the board's
    assert K.root_label("brdr-3", {"roots": {"made-up-a": "screen"}}, "made-up-a") == "clean3"
    with pytest.raises(SystemExit):
        K.root_label("brdr-3", {"roots": {}}, "made-up-a")                                   # page 3 names every root


# --- A1: the selection ---------------------------------------------------------------------------------------------------------

def _item(i, tag, rebuild_on="A", repeat_of=None, cls="clean", shared=False):
    other = "B" if rebuild_on == "A" else "A"
    letters = ({"A": [B.REBUILD, B.MODEL]} if shared else {rebuild_on: [B.REBUILD], other: [B.MODEL]})
    return {"card": i, "id": f"i{i}", "tag": tag, "kind": "built", "cls": cls, "letters": letters, "repeat_of": repeat_of}


def _ans(item, winner):
    """Ranks for one two-letter item: winner 'rebuild', 'model' or 'tie'."""
    L = {n: k for k, g in item["letters"].items() for n in g}
    r = {L[B.REBUILD]: 1, L[B.MODEL]: 1} if winner == "tie" else {
        L[B.REBUILD]: 1 if winner == "rebuild" else 2, L[B.MODEL]: 2 if winner == "rebuild" else 1}
    return {"rank": r}


def test_hearings_take_repeats_and_skip_unanswered_cant_judge_and_shared_letters():
    items = [_item(1, "made-up-a"), _item(2, "made-up-b", "B"), _item(3, "made-up-a", "B", repeat_of=1),
             _item(4, "made-up-c"), _item(5, "made-up-d", shared=True), _item(6, "made-up-e")]
    key = {"items": items}
    answers = {"i1": _ans(items[0], "rebuild"), "i2": _ans(items[1], "model"), "i3": _ans(items[2], "rebuild"),
               "i4": {"scope": True}, "i5": {"rank": {"A": 1}}}
    hs, sk = K.hearing_prefs(key, answers)
    assert hs == [("made-up-a", "i1", 1.0), ("made-up-b", "i2", 0.0), ("made-up-a", "i3", 1.0)]
    assert sk == {"no_answer": 2, "same_letter": 1}
    three = {"items": [{**items[0], "letters": {"A": [B.REBUILD], "B": [B.MODEL], "C": ["brd-made-up"]}}]}
    hs3, _ = K.hearing_prefs(three, {"i1": {"rank": {"A": 2, "B": 1, "C": 1}}})
    assert hs3 == [("made-up-a", "i1", 0.0)]                                # a three-letter page's pair, unblinded


def test_truth_needs_every_hearing_alike_with_no_tie_and_the_score_agreeing():
    assert K.truth_of([0.0, 0.0], 0.3) == ("model", None)
    assert K.truth_of([1.0, 1.0, 1.0], -0.2) == ("rebuild", None)
    assert K.truth_of([1.0, 0.0], -0.2) == (None, "the hearings disagree")       # a re-hearing that flipped
    assert K.truth_of([0.5, 0.0], 0.3) == (None, "a tie")
    assert K.truth_of([0.0], -0.1) == (None, "the score disagrees in sign")
    assert K.truth_of([1.0], 0.0) == (None, "the score disagrees in sign")
    assert K.truth_of([], 0.3)[0] is None and K.truth_of([0.0], None)[0] is None


def _songs():
    """Made-up heard songs: 4 truth-model (2 clean, 2 crunch), 6 truth-rebuild (5 clean, 1 crunch), and 3 excluded."""
    s = {}
    for t, cls, ln in (("m-clean-1", "clean", 0.10), ("m-clean-2", "clean", 0.90), ("m-crunch-1", "crunch", 0.30),
                       ("m-crunch-2", "crunch", 0.60)):
        s[t] = {"cls": cls, "prefs": [0.0, 0.0], "ln_b": ln}
    for t, cls, ln in (("r-clean-1", "clean", -0.12), ("r-clean-2", "clean", -2.00), ("r-clean-3", "clean", -0.85),
                       ("r-clean-4", "clean", -0.50), ("r-clean-5", "clean", -0.55), ("r-crunch-1", "crunch", -0.62)):
        s[t] = {"cls": cls, "prefs": [1.0], "ln_b": ln}
    s["x-flip"] = {"cls": "clean", "prefs": [1.0, 0.0], "ln_b": -0.3}           # retest disagreement
    s["x-tie"] = {"cls": "crunch", "prefs": [0.5, 0.0], "ln_b": 0.2}
    s["x-sign"] = {"cls": "clean", "prefs": [0.0], "ln_b": -0.1}
    return s


def test_selection_takes_every_truth_model_song_and_pairs_by_class_and_gap():
    sel = K.select_known_truth(_songs())
    assert sel["excluded"] == {"x-flip": "the hearings disagree", "x-tie": "a tie",
                               "x-sign": "the score disagrees in sign"}
    pr = sel["pairing"]
    got = {p["model"]: p["rebuild"] for p in pr["pairs"]}
    assert got == {"m-clean-1": "r-clean-1", "m-clean-2": "r-clean-3", "m-crunch-2": "r-crunch-1",
                   "m-crunch-1": "r-clean-4"}                                   # crunch ran out: the nearest clean
    assert pr["cross_class"] == 1 and pr["unpaired_model"] == []
    assert pr["imbalance"]["residual"] == {"clean": -1, "crunch": 1} and not pr["imbalance"]["balanced"]
    assert "r-clean-2" not in sel["page"]                                       # no "largest gaps first"
    assert sel["page"] == sorted(list(got) + list(got.values()))
    assert sel["counts"]["page_truth_model"] == {"clean": 2, "crunch": 2}
    assert sel["counts"]["page_truth_rebuild"] == {"clean": 3, "crunch": 1}
    assert sel["counts"]["eligible"] == 10 and sel["hearings"]["m-clean-1"] == 2


def test_pairs_without_replacement_and_more_truth_model_than_rebuild():
    tm = {f"m{i}": {"cls": "clean", "gap": 0.1 * i} for i in range(1, 4)}
    tr = {"r1": {"cls": "clean", "gap": 0.2}}
    pr = K.pair_sides(tm, tr)
    assert [(p["model"], p["rebuild"]) for p in pr["pairs"]] == [("m2", "r1")]
    assert pr["unpaired_model"] == ["m1", "m3"] and pr["imbalance"]["residual"] == {"clean": 2}


# --- A2: the rows ------------------------------------------------------------------------------------------------------------

TRUTH = {f"m{i}": "model" for i in range(6)} | {f"r{i}": "rebuild" for i in range(6)}


def _cards(pick, cant=(), repeat=None):
    """Made-up read cards: pick(tag) -> 'rebuild' | 'model' | 'tie'; `cant`: tags marked can't-judge."""
    cards = []
    for i, t in enumerate(sorted(TRUTH)):
        it = _item(i + 1, t, "A" if i % 2 else "B")
        it = {**it, "letters": {k: tuple(v) for k, v in it["letters"].items()}}
        if t in cant:
            cards.append({"tag": t, "kind": "built", "cls": "clean", "repeat": False, "item": it, "heard": None,
                          "cant_judge": True})
            continue
        w = pick(t)
        heard = {B.REBUILD: {"rank": 1 if w in ("rebuild", "tie") else 2, "close": None},
                 B.MODEL: {"rank": 1 if w in ("model", "tie") else 2, "close": None}}
        cards.append({"tag": t, "kind": "built", "cls": "clean", "repeat": False, "item": it, "heard": heard,
                      "cant_judge": False})
    if repeat:
        cards.append({**cards[0], "repeat": True})
    return cards


def test_a_card_that_always_says_rebuild_agrees_half_and_leans():
    rows = K.card_rows(_cards(lambda t: "rebuild"), TRUTH)
    assert rows["agreement"]["share"] == 0.5 and rows["a_m"]["share"] == 0.0 and rows["a_r"]["share"] == 1.0
    assert rows["lean"]["share"] == 1.0 and rows["a_m"]["reading"] == BL


def test_a_truthful_card_agrees_with_no_lean():
    rows = K.card_rows(_cards(lambda t: "rebuild" if TRUTH[t] == "rebuild" else "model"), TRUTH,
                       classes={t: "clean" for t in TRUTH}, folds={t: 2 if t.endswith(("0", "1")) else 0 for t in TRUTH})
    assert rows["agreement"]["share"] == 1.0 and rows["a_m"]["share"] == 1.0 and rows["lean"]["share"] == 0.5
    assert set(rows["by_fold"]) == {"fold 0", "fold 2"} and rows["by_class"]["clean"]["agreement"]["cards"] == 12


def test_cant_judge_and_repeats_never_enter_a_row():
    rows = K.card_rows(_cards(lambda t: "model", cant=("m0", "r0"), repeat=True), TRUTH)
    assert rows["agreement"]["cards"] == 10 and rows["lean"]["share"] == 0.0


# --- A2, A3: the table -------------------------------------------------------------------------------------------------------

def test_the_guard_passes_over_the_108_states():
    assert len(K.brdk_states()) == 108
    assert K.brdk_table_problems() == []
    assert [c["code"] for c in K.BRDK_TABLE] == ["BRDK-void", "BRDK-bad", "BRDK-inverted", "BRDK-flips",
                                                 "BRDK-follows", "BRDK-unknown"]
    assert all(c["best"] == K.BEST_UNCHANGED for c in K.BRDK_TABLE)


@pytest.mark.parametrize("drop", range(6))
def test_the_guard_fails_on_a_removed_cell(drop):
    t = tuple(c for i, c in enumerate(K.BRDK_TABLE) if i != drop)
    assert K.brdk_table_problems(t)


def test_the_guard_fails_on_a_doubled_code_a_changed_best_and_follows_without_a_m():
    assert "a code twice" in K.brdk_table_problems(K.BRDK_TABLE + (K.BRDK_TABLE[0],))
    bad = tuple({**c, "best": B.REBUILD} if c["code"] == "BRDK-follows" else c for c in K.BRDK_TABLE)
    assert any("current best" in p for p in K.brdk_table_problems(bad))
    loose = tuple({**c, "match": {k: v for k, v in c["match"].items() if k != "a_m"}} if c["code"] == "BRDK-follows"
                  else c for c in K.BRDK_TABLE)
    assert any("hits" in p for p in K.brdk_table_problems(loose))           # A2: a_m is part of follows


def _state(**k):
    return {"read": True, "keep": True, "agreement": A, "a_m": A, "lean": NK, **k}


def test_each_cell_in_precedence():
    assert K.brdk_code(_state(read=False, keep=False, agreement=BL)) == "BRDK-void"
    assert K.brdk_code(_state(keep=False, agreement=BL, lean=A)) == "BRDK-bad"
    assert K.brdk_code(_state(agreement=BL, lean=A)) == "BRDK-inverted"
    assert K.brdk_code(_state(lean=A)) == "BRDK-flips"
    assert K.brdk_code(_state(agreement=NK, lean=A)) == "BRDK-flips"
    assert K.brdk_code(_state()) == "BRDK-follows"
    assert K.brdk_code(_state(lean=BL)) == "BRDK-follows"                     # a lean toward brd-model: conservative
    assert K.brdk_code(_state(a_m=NK)) == "BRDK-unknown"                      # A2: pooled above, a_m not: unknown
    assert K.brdk_code(_state(a_m=BL)) == "BRDK-unknown"
    assert K.brdk_code(_state(agreement=NK)) == "BRDK-unknown"


def test_the_next_steps_carry_the_amendments():
    cell = {c["code"]: c for c in K.BRDK_TABLE}
    assert "if no fault is found" in cell["BRDK-inverted"]["then"] and "BRDK-flips" in cell["BRDK-inverted"]["then"]
    assert "Moises" in cell["BRDK-bad"]["then"] and "brdr-4" in cell["BRDK-bad"]["then"]
    assert "brdr-4" in cell["BRDK-flips"]["then"] and "DI-free" in cell["BRDK-flips"]["then"]
    assert "never changes the current best" in cell["BRDK-unknown"]["then"]
    assert "Phase 2" in cell["BRDK-follows"]["then"] and "Keep" in cell["BRDK-follows"]["then"]


def _verdicts(keep_xl=True, keep_mo=False, answered=7):
    v = {f"made-up-{i}/own": {"cardset": K.OWN, "verdict": None} for i in range(6)}
    v["made-up-al/moises"] = {"cardset": K.MOISES, "verdict": "keep" if keep_mo else "notes"}
    for i, k in enumerate(sorted(x for x in v if x.endswith("/own"))):
        v[k]["verdict"] = ("keep" if keep_xl and i == 0 else "others") if i < answered - 1 else None
    return v


def test_the_outcome_codes_flips_follows_bad_and_void():
    lean = K.brdk_outcome(_verdicts(), _cards(lambda t: "rebuild"), TRUTH, 7, 12)
    assert lean["code"] == "BRDK-flips" and lean["rows"]["lean"]["share"] == 1.0 and lean["state"]["lean"] == A
    assert lean["state"]["agreement"] == NK and lean["rows"]["agreement"]["share"] == 0.5
    fair = K.brdk_outcome(_verdicts(), _cards(lambda t: "rebuild" if TRUTH[t] == "rebuild" else "model"), TRUTH, 7, 12)
    assert fair["code"] == "BRDK-follows" and fair["best"] == K.BEST_UNCHANGED
    bad = K.brdk_outcome(_verdicts(keep_xl=False, keep_mo=True), _cards(lambda t: "model"), TRUTH, 7, 12)
    assert bad["code"] == "BRDK-bad" and bad["keep"]["moises_keep"] is True and bad["keep"]["keep"] is False
    void = K.brdk_outcome(_verdicts(answered=4), _cards(lambda t: "model"), TRUTH, 7, 12)
    assert void["code"] == "BRDK-void" and void["answered"]["keep"] == 4 and void["answered"]["keep_min"] == 6
    cant = K.brdk_outcome(_verdicts(), _cards(lambda t: "model", cant=("m0", "m1")), TRUTH, 7, 12)
    assert cant["answered"]["answered"] == 12 and cant["answered"]["cant_judge"] == 2      # answered, never in a row
    assert cant["rows"]["agreement"]["cards"] == 10


def test_a_lean_heard_above_is_flips():
    truth = {f"m{i}": "model" for i in range(10)} | {f"r{i}": "rebuild" for i in range(10)}
    cards = []
    for i, t in enumerate(sorted(truth)):
        w = "rebuild" if (truth[t] == "rebuild" or i % 5) else "model"
        heard = {B.REBUILD: {"rank": 1 if w == "rebuild" else 2, "close": None},
                 B.MODEL: {"rank": 2 if w == "rebuild" else 1, "close": None}}
        cards.append({"tag": t, "kind": "built", "cls": "clean", "repeat": False, "heard": heard, "cant_judge": False,
                      "item": {"letters": {"A": (B.REBUILD,), "B": (B.MODEL,)}}})
    out = K.brdk_outcome(_verdicts(), cards, truth, 7, 20)
    assert out["state"]["lean"] == A and out["code"] == "BRDK-flips"


# --- A6, A8 -----------------------------------------------------------------------------------------------------------------------

def test_the_screen_predicts_from_the_cards_own_order():
    assert K.predicted_pref({"A": -0.2, "B": 0.1}) == 1.0 and K.predicted_pref({"A": 0.2, "B": -0.1}) == 0.0
    assert K.predicted_pref({"A": 0.0, "B": 0.0}) == 0.5 and K.predicted_pref({"A": None, "B": -1.0}) == 0.5
    lns = {t: {"A": -0.3, "B": -0.2} for t in TRUTH}                          # the card always prefers brd-rebuild
    p = K.screen_prediction(lns, TRUTH)
    assert p["lean"]["share"] == 1.0 and p["a_m"]["share"] == 0.0 and p["agreement"]["share"] == 0.5
    pb = K.screen_prediction({t: {"A": -0.3, "B": 0.2} for t in TRUTH}, TRUTH, half="B")
    assert pb["lean"]["share"] == 0.0


def test_the_limits_print_the_clean_truth_model_count_familiarity_and_separation():
    sel = K.select_known_truth(_songs())
    lim = K.limits(sel, flagged=("m-clean-2", "r-clean-1"))
    assert lim["clean_truth_model"]["count"] == 2 and lim["clean_truth_model"]["flagged"] == 1
    assert "only 2 clean truth-model songs exist (1 of them flagged)" in lim["clean_truth_model"]["says"]
    assert lim["familiarity"]["heard_before"] == [1, 2] and "heard every known-truth song before" in \
        lim["familiarity"]["says"]
    assert "separate more easily" in lim["separation"]["says"]


# --- the declaration -----------------------------------------------------------------------------------------------------------

def _ledger_entry():
    doc = json.loads((REPO / B.LEDGER_PATH).read_text())
    return next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)


def test_the_declaration_is_in_the_ledger_after_brdr3s_outcome():
    from tests.test_board_rebuild2 import _private_words

    e = _ledger_entry()
    d = e[K.KEY]
    for k, v in K.declaration().items():
        assert d[k] == v, k
    assert set(d["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    ks = list(e)
    assert ks.index(K.KEY) > ks.index(R3.KEY3_READ_OUT)
    assert all(ks.index(k) > ks.index(K.KEY) for k in K.KEYS[1:] if k in e)
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(d, ensure_ascii=False), _private_words(), patterns=hexless) == []
    assert d["counts"]["selection"]["eligible"] == 29 and d["counts"]["selection"]["page"] == 20


def test_the_declaration_holds_every_amendment():
    d = K.declaration()
    assert "every eligible truth-model song" in d["selection"]["take"]                        # A1
    assert "No 'largest gaps first'" in d["selection"]["pair"]
    assert "a_m" in d["rows"] and "a_r" in d["rows"]                                          # A2
    assert "a_m" in json.dumps(d["table"]["cells"]["BRDK-follows"]["match"])
    assert "BRDK-flips" in d["table"]["cells"]["BRDK-inverted"]["then"]                       # A3
    assert "never routes the product" in d["table"]["cells"]["BRDK-unknown"]["then"]          # A4
    assert "A6 b" in d["screen"]["other_fold"] or "leaves out" in d["screen"]["other_fold"]   # A6
    assert "A9" in d["screen"]["carrier_pick"] and "A9" in d["cards"]["built"]                # A9
    assert "familiarity" in d["limits"] and "separate more easily" in d["limits"]             # A8


def test_the_twin_declares_cardcheck_and_stays_public_safe():
    from tests.test_board_rebuild2 import _private_words

    doc = (REPO / B.PLAN).read_text()
    assert B.leaks(doc, _private_words()) == []
    sec = doc[doc.index("## Real-song step: cardcheck-1"):]
    for w in ("cardcheck-1", "phase_board_cardcheck", "BRDK_TABLE", "a_m", "a_r", "lean", "A9", "BRDK-follows",
              "BRDK-flips", "Autumn Leaves", "cprime-moises", "known truth"):
        assert w in sec, w
    assert "cardcheck-1" in (REPO / "docs" / "DOCS-INDEX.md").read_text()
    assert "cardcheck-1" in (REPO / "docs" / "ROADMAP.md").read_text()[:15000]


# --- the code review's amendments (phase_board_cardcheck_amend) -----------------------------------------------------------------

def test_fix1_a_truthful_card_on_unbalanced_sides_has_a_balanced_lean_of_half():
    truth = {f"m{i}": "model" for i in range(4)} | {f"r{i}": "rebuild" for i in range(9)}
    lns = {t: ({"A": -0.2, "B": -0.1} if s == "rebuild" else {"A": 0.2, "B": 0.1}) for t, s in truth.items()}
    p = K.screen_prediction(lns, truth)
    assert p["agreement"]["share"] == 1.0 and abs(p["lean"]["share"] - 9 / 13) < 1e-12
    assert p["lean"]["note"] == "not centred (sides 4/9)"
    assert p["lean_balanced"]["share"] == 0.5 and p["lean_balanced"]["sides"] == [4, 9]
    lean = K.screen_prediction({t: {"A": -0.2, "B": -0.1} for t in truth}, truth)       # always brd-rebuild
    assert lean["lean_balanced"]["share"] == 1.0
    even = K.card_rows(_cards(lambda t: "rebuild" if TRUTH[t] == "rebuild" else "model"), TRUTH)
    assert even["lean"]["note"] == "centred (sides 6/6)" and even["lean_balanced"]["share"] == even["lean"]["share"]
    assert K.balanced_lean([("m0", 0.0, 1.0)], {"m0": "model"}) is None                # one side only


def test_the_amendment_is_in_the_ledger_after_the_declaration_and_before_any_run():
    from tests.test_board_rebuild2 import _private_words

    e = _ledger_entry()
    a = e[K.KEY_AMEND]
    for k, v in K.amendment().items():
        assert a[k] == v, k
    ks = list(e)
    assert ks.index(K.KEY_AMEND) > ks.index(K.KEY) and K.KEY_AMEND not in K.KEYS
    assert all(ks.index(k) > ks.index(K.KEY_AMEND) for k in K.KEYS[1:] if k in e)
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(a, ensure_ascii=False), _private_words(), patterns=hexless) == []
