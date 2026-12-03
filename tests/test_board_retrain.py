"""brd-rebuild-2's pure core and declaration (`learn/board_retrain.py`; docs/board-plan.md section "T4d: brd-rebuild-2";
ledger `board` `phase_board_retrain`): names and keys, BRDT_TABLE and its guard over 8 states, the coded outcome with
the stop, the hold and the read (the review's amendment 4), section 7's branch, the beside rows (amendment 8: the
recognition check and the product row), the pool and exclusion rules (R5, R6), the checks' pure rules (R2), the
trainer's stop rules (R7), the power figures (numpy, behind importorskip) and the docs twin. Pure: no numpy at import;
test keys are plainly made up."""

import json
import math
import pathlib

import pytest

from learn import board as B
from learn import board_rebuild as R
from learn import board_retrain as T
from learn import board_search as S

REPO = pathlib.Path(__file__).resolve().parents[1]


# --- names, keys --------------------------------------------------------------------------------------------------------

def test_names_and_keys_are_the_declared_ones():
    assert T.REBUILD2 == B.REBUILD2 == "brd-rebuild-2" and T.READ == "brdt-1" and T.RECIPE == "stemfit-xlance"
    assert T.NETS == ("stemfit-no1", "stemfit-no24") and T.LETTERS == 3
    assert T.ENTRIES == (B.REBUILD2, B.REBUILD, B.MODEL)
    assert T.REBUILD2_PAIR == (B.REBUILD2, B.MODEL) and T.REBUILD2_BESTS == (B.REBUILD2, B.MODEL)
    assert B.ENTRY_RE.match(T.REBUILD2) and B.READ_RE.match(T.READ)
    assert T.RETRAIN_KEYS == ("phase_board_retrain", "phase_board_retrain_pairs", "phase_board_retrain_nets",
                              "phase_board_retrain_preview", "phase_board_retrain_plan", "phase_board_retrain_stop",
                              "phase_board_entry_brd-rebuild-2", "phase_board_read_brdt-1",
                              "phase_board_read_brdt-1_outcome")
    assert T.KEY_ENTRY == B.entry_key(T.REBUILD2)
    assert B.READ_TABLES[T.REBUILD2_PAIR] is T.BRDT_TABLE and B.READ_TABLES[R.REBUILD_PAIR] is R.BRDR_TABLE
    assert T.pairs_root("/made/up") == pathlib.Path("/made/up/learn/stem-pairs")
    assert T.pairs_root("/made/up", smoke=True) == pathlib.Path("/made/up/learn/stem-pairs-smoke")
    assert T.run_root("/made/up/board") == pathlib.Path("/made/up/board/retrain") and T.RUN_DIR not in B.SEALED_PARTS


def test_no_name_clashes_with_earlier_tables_keys_or_taken_names():
    earlier = {c["code"] for t in (B.BRD_TABLE, B.BRDM_TABLE, S.BRDS_TABLE, S.BRDS_SCREEN_TABLE,
                                   S.BRDS_TRANSFER_TABLE, R.BRDR_TABLE) for c in t}
    earlier |= set(B.KEYS + B.MODEL_KEYS + S.SEARCH_KEYS + R.REBUILD_KEYS) | {S.KEY_AMEND, B.KEY_MODEL_AMEND,
                                                                            R.STOP_CODE}
    ours = {c["code"] for c in T.BRDT_TABLE} | {T.STOP_CODE} | set(T.RETRAIN_KEYS)
    assert not ours & earlier
    assert all(c["code"].startswith("BRDT-") for c in T.BRDT_TABLE) and T.STOP_CODE == "BRDT-stopped"
    assert not {T.REBUILD2, T.READ, *T.NETS, T.RECIPE} & {B.NOW, B.CEIL, B.MODEL, S.SEARCH, B.REBUILD, B.READ_MODEL,
                                                         S.READ_SEARCH, R.READ_REBUILD, B.DAY1, R.RECIPE}
    names = {T.READ, T.RECIPE, *T.NETS, "board_retrain", "stem_pairs", "direc_stem", "board_retrain_run",
             "board_retrain_read", "stem-pairs"}
    assert not names & set(T.TAKEN_NAMES)
    e = _ledger_entry()
    ks = list(e)
    first = min(ks.index(k) for k in T.RETRAIN_KEYS if k in e)            # the phases declared before ours (later ones,
    others = json.dumps({k: e[k] for k in ks[:first] if k not in T.RETRAIN_KEYS})   # brdr-3's, may name brdt-1)
    for w in ("brdt-1", "stemfit", "BRDT-", "brd-rebuild-2"):   # no earlier ledger phase uses our names
        assert w not in others, w


def test_the_module_imports_no_numpy_or_torch_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board_retrain; print('numpy' in sys.modules, 'torch' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


# --- the table and its guard ----------------------------------------------------------------------------------------------

def test_the_guard_passes_six_cells_over_eight_states():
    assert T.brdt_table_problems() == [] and len(T.brdt_states()) == 8
    assert [c["code"] for c in T.BRDT_TABLE] == ["BRDT-stopped", "BRDT-held", "BRDT-void", "BRDT-above",
                                                  "BRDT-unknown", "BRDT-below"]
    assert R.brdr_table_problems() == [] and S.brds_table_problems() == [] and B.model_table_problems() == []
    by = {c["code"]: c for c in T.BRDT_TABLE}
    assert by["BRDT-above"]["best"] == B.REBUILD2 and all(c["best"] == B.MODEL for c in T.BRDT_TABLE
                                                          if c["code"] != "BRDT-above")
    assert "provisional" in by["BRDT-above"]["then"] and "brd-model is restored" in by["BRDT-above"]["then"]
    assert "Never 'failed'" in by["BRDT-unknown"]["then"] and "kept step 0" in by["BRDT-stopped"]["when"]


def test_the_guard_fails_on_a_removed_cell_and_a_doubled_code():
    t = T.BRDT_TABLE
    for drop in range(len(t)):
        assert any("no cell" in w for w in T.brdt_table_problems(tuple(c for i, c in enumerate(t) if i != drop))), drop
    assert "a code twice" in T.brdt_table_problems(t[:-1] + (dict(t[-1], code=t[0]["code"]),))
    other = tuple(dict(c, best=B.NOW) if c["code"] == "BRDT-above" else c for c in t)
    assert any("current best" in w for w in T.brdt_table_problems(other))


def test_current_best_follows_each_brdt_cells_best():
    for c in T.BRDT_TABLE:
        r = {"event": "read", "read": T.READ, "first": B.REBUILD2, "second": B.MODEL, "code": c["code"],
             "rows": {"reading": B.HEARD_ABOVE}}
        assert B.current_best([r], {B.NOW, B.MODEL, B.REBUILD2}, start=B.MODEL) == c["best"], c["code"]
        assert B.coded_cell(B.REBUILD2, B.MODEL, c["code"]) == c


# --- the outcome ----------------------------------------------------------------------------------------------------------

def _card(i, ranks, cls="clean", repeat=False, letters=None):
    """A three-letter card: ranks {entry: rank} over brd-rebuild-2, brd-rebuild, brd-model (None: unanswered)."""
    e = T.ENTRIES
    item = {"letters": letters or ({"A": [e[0]], "B": [e[1]], "C": [e[2]]} if i % 2 else
                                   {"A": [e[2]], "B": [e[0]], "C": [e[1]]})}
    heard = None if ranks is None else {k: {"rank": v, "close": 3 - v} for k, v in ranks.items()}
    return {"tag": B.tag(f"made-up-unit-{i}"), "kind": "built", "cls": cls, "artist": None, "repeat": repeat,
            "item": item, "heard": heard, "j0": {k: 1.0 for k in e}}


ABOVE = {B.REBUILD2: 1, B.REBUILD: 2, B.MODEL: 3}
BELOW = {B.REBUILD2: 3, B.REBUILD: 2, B.MODEL: 1}
MIXED_OVER = {B.REBUILD2: 2, B.REBUILD: 3, B.MODEL: 1}      # below brd-model, above brd-rebuild


def test_brdt_outcome_codes_each_read_cell_and_the_deciding_row_is_the_first_pair():
    n = 24
    above = T.brdt_outcome([_card(i, ABOVE) for i in range(n)], n, sim_draws=0)
    below = T.brdt_outcome([_card(i, BELOW) for i in range(n)], n, sim_draws=0)
    mixed = T.brdt_outcome([_card(i, ABOVE if i % 2 else BELOW) for i in range(n)], n, sim_draws=0)
    void = T.brdt_outcome([_card(i, ABOVE) for i in range(18)] + [_card(i, None) for i in range(18, n)], n,
                          sim_draws=0)
    assert [o["code"] for o in (above, below, mixed, void)] == ["BRDT-above", "BRDT-below", "BRDT-unknown",
                                                               "BRDT-void"]
    assert above["rows"]["all"]["pair"] == f"{B.REBUILD2} over {B.MODEL}" and above["best"] == B.REBUILD2
    assert above["state"]["stopped"] is False and above["home_ground"]["says"] == T.HOME_GROUND_NOTE
    assert above["beside"]["over_rebuild"]["pair"] == f"{B.REBUILD2} over {B.REBUILD}"
    # the deciding code equals board_search.held_outcome on the unstopped view: the beside rows never change it
    view = tuple({**c, "match": T._unstopped(c["match"])} for c in T.BRDT_TABLE if c["match"] != {"stopped": True})
    for cards in ([_card(i, ABOVE) for i in range(n)], [_card(i, MIXED_OVER) for i in range(n)]):
        assert T.brdt_outcome(cards, n, sim_draws=0)["code"] == S.held_outcome(view, T.REBUILD2_PAIR, cards, n,
                                                                              sim_draws=0)["code"]


def test_brdt_outcome_stop_and_hold_read_no_card():
    s = T.brdt_outcome([_card(0, ABOVE)], 1, stopped={"reason": "made up"})
    assert s["code"] == "BRDT-stopped" and s["state"] == {"stopped": True} and s["section7"]["item"] == 1
    h = T.brdt_outcome([_card(0, ABOVE)], 1, held=True, hold={"hold": True})
    assert h["code"] == "BRDT-held" and h["state"] == {"stopped": False, "held": True} and "beside" not in h
    assert h["section7"]["item"] == 1


def test_a_real_card_refuses():
    c = dict(_card(0, ABOVE), kind="real")
    with pytest.raises(SystemExit, match="built songs only"):
        T.brdt_outcome([c], 1, sim_draws=0)


def test_section7_branches_on_the_cell_and_the_beside_row_only():
    assert T.section7("BRDT-stopped")["item"] == 1 and T.section7("BRDT-held")["item"] == 1
    for code in ("BRDT-unknown", "BRDT-below"):
        assert T.section7(code, B.HEARD_ABOVE)["item"] == 3
        assert T.section7(code, B.NOT_KNOWN)["item"] == 1 and T.section7(code, B.HEARD_BELOW)["item"] == 1
        assert T.section7(code, None)["item"] == 1
    assert T.section7("BRDT-above", B.HEARD_ABOVE)["item"] is None and T.section7("BRDT-void")["item"] is None
    with pytest.raises(SystemExit):
        T.section7("BRDR-above")
    n = 24
    out = T.brdt_outcome([_card(i, MIXED_OVER) for i in range(n)], n, sim_draws=0)
    assert out["code"] == "BRDT-below" and out["beside"]["over_rebuild"]["reading"] == B.HEARD_ABOVE
    assert out["section7"]["item"] == 3


def test_the_product_row_counts_fallbacks_as_ties():
    cards = [_card(i, ABOVE) for i in range(10)]
    r = T.product_row(cards, ["made-up-fallback-1", "made-up-fallback-2"])
    assert r["cards"] == 12 and r["above"] == 10 and r["ties"] == 2 and r["fallback_ties"] == 2
    assert r["share"] == pytest.approx(11 / 12)
    out = T.brdt_outcome(cards, 10, fallbacks=["made-up-fallback-1"], sim_draws=0)
    assert out["rows"]["all"]["cards"] == 10 and out["beside"]["product"]["cards"] == 11


def test_the_recognition_check_flags_flips_and_a_high_share():
    cards = [_card(i, ABOVE) for i in range(9)]            # brd-rebuild over brd-model on every card
    earlier = {c["tag"]: 1.0 for c in cards}
    r = T.recognition_check(cards, earlier)
    assert r["songs"] == 9 and r["flips"] == [] and r["row"]["share"] == 1.0 and r["flag"]   # 1.0 > 0.843
    earlier = {c["tag"]: (0.0 if i < 3 else 1.0) for i, c in enumerate(cards)}
    r = T.recognition_check(cards, earlier)
    assert len(r["flips"]) == 3 and r["untied"] == 9 and r["flag"] and r["earlier_share"] == pytest.approx(6 / 9)
    mild = [_card(i, ABOVE if i % 3 else {B.REBUILD2: 1, B.REBUILD: 3, B.MODEL: 2}) for i in range(9)]
    r = T.recognition_check(mild, {c["tag"]: (1.0 if i % 3 else 0.0) for i, c in enumerate(mild)})
    assert r["flips"] == [] and r["row"]["share"] == pytest.approx(6 / 9) and not r["flag"]
    out = T.brdt_outcome(cards, 9, earlier=earlier, sim_draws=0)
    assert out["beside"]["recognition"]["flips"]


# --- the pool and the exclusions (plan 3.3; R5, R6) -----------------------------------------------------------------------

EXCL = {"eligible": {"made-up/di-eligible"}, "sealed_dis": {"made-up/di-sealed"}, "sealed_units": {"made-up-unit"},
        "sealed_bands": {"Made Up Sealed Band"}, "sealed_sessions": {"made-up/sealed-session"},
        "lender_sessions": {"made-up/lender-session"}}


def test_every_exclusion_is_a_rule():
    ok = ("made-up/di-ok", "Made Up Band", "made-up/session")
    assert T.di_out(*ok, EXCL) is None
    assert T.di_out("made-up/di-eligible", "Made Up Band", "made-up/session", EXCL) == "eligible pool"
    for band in T.BOARD_WHOLE:
        assert T.di_out("made-up/di-ok", band, "made-up/session", EXCL) == "board band"
    for band in T.LENDER_BANDS:
        assert T.di_out("made-up/di-ok", band, "made-up/session", EXCL) == "lender"
    assert T.di_out("made-up/di-ok", "Made Up Band", "made-up/lender-session", EXCL) == "lender"
    assert T.di_out("made-up/di-sealed", "Made Up Band", "made-up/session", EXCL) == "sealed"
    assert T.di_out("made-up/di-ok", "Made Up Sealed Band", "made-up/session", EXCL) == "sealed"
    assert T.di_out("made-up/di-ok", "Made Up Band", "made-up/sealed-session", EXCL) == "sealed"
    assert T.di_out("made-up/di-ok", "Made Up Band", "made-up/session", EXCL, unit="made-up-unit") == "sealed"
    for band in B.OUT_BANDS:
        assert T.di_out("made-up/di-ok", band, "made-up/session", EXCL) == "out band"
    assert T.di_out("made-up/SilentWaves_x/di", "Made Up Band", "made-up/session", EXCL) == "out band"
    for band in T.HEAVY_BANDS:
        assert T.di_out("made-up/di-ok", band, "made-up/session", EXCL) == "heavy band"
    assert {n for n, _ in T.EXCLUSIONS} >= {"eligible pool", "board band", "lender", "sealed", "out band",
                                            "heavy band", "own player"}


def test_goat_item_rules_and_the_window_filter():
    track = {"near_fs": False}
    assert T.goat_item_out({"tuning_class": "standard", "player": "player2"}, track, "made-up/item", EXCL) is None
    assert "tuning" in T.goat_item_out({"tuning_class": "downtuned", "player": "player2"}, track, "x", EXCL)
    assert T.goat_item_out({"tuning_class": "standard", "player": "player2"}, {"near_fs": True}, "x", EXCL) == \
        "near full scale"
    assert T.goat_item_out({"tuning_class": "standard", "player": "player2"}, track, "made-up/di-eligible", EXCL) == \
        "eligible pool"
    rows = [{"start_s": 0.0, "passes_activity": True}, {"start_s": 5.0, "passes_activity": True},
            {"start_s": 10.0, "passes_activity": False}, {"start_s": 15.0, "passes_activity": True, "clip_runs": 1},
            {"start_s": 20.0, "passes_activity": True, "dropouts": 1}, {"start_s": 25.0, "passes_activity": True,
                                                                         "hard_cuts": 1},
            {"start_s": 30.0, "passes_activity": True, "flag": True}, {"start_s": 35.0, "passes_activity": True}]
    flags = lambda r, t: (["hum"] if r.get("flag") else [], [])       # noqa: E731
    assert T.passing_windows(rows, track, flags) == [5.0, 35.0]       # 0.0 is before 1 s
    assert T.GOAT_GROUPS == {"one": ("player1",), "two": ("player2", "player4")}
    assert T.GROUP_OF_NET["stemfit-no1"]["trains_on"] == "two" and T.GROUP_OF_NET["stemfit-no24"]["trains_on"] == "one"


def test_group_one_cap_is_seeded_and_bounded():
    by = {f"made-up-item-{i}": [5.0 * k for k in range(1 + i)] for i in range(30)}
    a = T.cap_windows(by, 8, 100, seed=1)
    assert a == T.cap_windows(by, 8, 100, seed=1) and a != T.cap_windows(by, 8, 100, seed=2)
    assert all(len(v) <= 8 for v in a.values()) and sum(map(len, a.values())) == 100
    small = T.cap_windows({"made-up-item": [1.0, 6.0]}, 8, 400)
    assert small == {"made-up-item": [1.0, 6.0]}


def test_the_label_rule_refuses_board_labels_classes_amps_and_time_effects():
    lb = {"unit": "made-up-unit", "amp": "pr12", "settings": {}, "cls": "crunch"}
    assert T.label_out(lb, None, set()) is None
    assert "truth" in T.label_out(lb, None, {("made-up-unit", "pr12")})
    assert "class" in T.label_out(dict(lb, cls="high-gain"), None, set())
    assert "amp" in T.label_out(dict(lb, amp="made-up-amp"), None, set())
    assert T.label_out(dict(lb, cls=None), {"cls": "clean"}, set()) is None
    on = {k: {"Enabled": True} for k in ("Delay", "Reverb")}
    if B.time_effects_on(on):
        assert "time effect" in T.label_out(dict(lb, settings=on), None, set())
    assert "Silent Waves" in T.label_out(lb, {"cls": "crunch", "band": "Silent Waves"}, set())


def test_no_window_goes_into_its_own_sessions_backing():
    w = {"session": "made-up/session-a", "band": "Made Up Band"}
    assert T.backing_out(w, {"session": "made-up/session-b", "band": "Other Band"}) is None
    assert "amendment 6" in T.backing_out(w, {"session": "made-up/session-a", "band": "Other Band"})
    assert "amendment 6" in T.backing_out(w, {"session": "made-up/session-c", "band": "Made Up Band"})


def _row(**k):
    base = {"net": "stemfit-no24", "di": "made-up/train-di", "session": "made-up/train-session", "player": None,
            "band": "Train Band", "label": "made-up-label|pr12", "backing_session": "made-up/backing",
            "backing_band": "Backing Band", "pair": "made-up-pair"}
    return {**base, **k}


def test_the_leak_table_flags_a_planted_leak_of_each_kind():
    song = {"tag": "made-up-tag", "net": "stemfit-no24", "di": "made-up/song-di", "session": "made-up/song-session",
            "player": "GOAT player2", "lender_session": "made-up/lender", "label": "made-up-truth|ac20"}
    assert T.leak_hits([song], [_row()]) == []
    plants = {"di_file": _row(di="made-up/song-di"), "session": _row(session="made-up/song-session"),
              "player": _row(player="GOAT player2"), "lender_session": _row(backing_session="made-up/lender"),
              "label": _row(label="made-up-truth|ac20"),
              "own_session": _row(backing_session="made-up/train-session")}
    for kind, r in plants.items():
        kinds = {h["kind"] for h in T.leak_hits([song], [r])}
        assert kind in kinds, (kind, kinds)
    assert {h["kind"] for h in T.leak_hits([song], [_row(backing_band="Train Band")])} == {"own_session"}
    # another net's rows never count against the song
    assert T.leak_hits([song], [_row(net="stemfit-no1", di="made-up/song-di")]) == []
    sel = T.selection_rows()
    assert [r["net"] for r in sel] == list(T.NETS) and all(r["kind"] == "selection" and not r["stops"] for r in sel)
    assert set(T.LEAK_KINDS) == {"di_file", "session", "player", "lender_session", "label", "own_session", "selection"}


def test_assign_by_player():
    assert T.net_for("GOAT player1") == "stemfit-no1"
    for p in ("GOAT player2", "GOAT player4", "BKS", None):
        assert T.net_for(p) == "stemfit-no24"
    assert T.ASSIGN_RULE["expected"] == {"stemfit-no1": 19, "stemfit-no24": 16}


# --- the checks (R2) ------------------------------------------------------------------------------------------------------

def test_p3_lag_rule_is_a_median_and_27_of_30():
    assert T.lag_check([52] * 30)[0]
    assert T.lag_check([52] * 27 + [80, 90, 10])[0]
    assert not T.lag_check([52] * 26 + [80, 90, 10, 0])[0]
    assert not T.lag_check([55] * 30)[0]                  # median 3 off
    assert T.lag_check([54] * 30)[0] and T.lag_check([50] * 30)[0]
    assert not T.lag_check([52] * 29)[0]                  # 30 pairs needed


def test_p4_lag_band_refusals_db_and_p5_gradient():
    assert T.stem_lag_ok(40) and T.stem_lag_ok(80) and not T.stem_lag_ok(39) and not T.stem_lag_ok(81)
    assert not T.stem_lag_ok(None) and not T.stem_lag_ok(True) and not T.stem_lag_ok(52.0)
    assert T.refused_ok(90, 10) and not T.refused_ok(89, 11) and not T.refused_ok(0, 0)
    assert T.db_diff(1.0, 0.001) == pytest.approx(-60.0) and T.db_diff(1.0, 0.0) == -math.inf
    assert T.grad_check(0.01, 0.999) and not T.grad_check(0.0101, 0.999) and not T.grad_check(0.001, 0.9989)
    assert not T.grad_check(float("nan"), 1.0) and not T.grad_check(None, 1.0)


# --- the trainer's rules (R4, R7) ------------------------------------------------------------------------------------------

def test_the_trainer_refuses_protected_outputs(tmp_path):
    for sub in ("learn/direc-sep", "learn/direc-sep/models-ctl-f0/x.pt", "learn/rebuild-gap/y"):
        assert "amendment 7" in T.output_refusal(tmp_path / sub, tmp_path)
    assert T.output_refusal(tmp_path / "learn/stem-pairs/train/stemfit-no1/last.pt", tmp_path) is None
    assert T.output_refusal(tmp_path / "learn/direc-sep-other/x", tmp_path) is None
    assert T.START_SHA == R.NETS[0] and T.START_NET == "learn/direc-sep/models-ctl-f0/fold0.pt"


def test_keep_early_stop_divergence_and_nonfinite_rules():
    assert T.keeps(None, 1.0) and T.keeps(1.0, 0.997) and not T.keeps(1.0, 0.999) and not T.keeps(1.0, float("nan"))
    vals = [(0, 1.0), (250, 0.99), (500, 0.9989), (750, 0.95)]
    assert T.kept_step(vals) == 750 and T.kept_step([(0, 1.0), (250, 0.999)]) == 0
    flat = [(0, 1.0)] + [(s, 1.0) for s in range(250, 1501, 250)]     # no gain since step 0
    assert T.early_stop(flat) and not T.early_stop(flat[:-1])          # fires at step 1,500, not at 1,250
    late = [(0, 1.0), (250, 0.9)] + [(s, 1.0) for s in range(500, 1751, 250)]   # the last gain at 250
    assert T.early_stop(late) and not T.early_stop(late[:-1])          # fires at 1,750 (1,500 after it)
    assert T.diverged([(0, 1.0), (500, 1.2), (750, 1.2), (1000, 1.2)])
    assert not T.diverged([(0, 1.0), (500, 1.2), (750, 1.2)])          # step 500 is not after 500
    assert not T.diverged([(0, 1.0), (750, 1.2), (1000, 1.1)])
    assert T.nonfinite_action([True] * 25, 0) == "reload" and T.nonfinite_action([True] * 24, 0) == "ok"
    assert T.nonfinite_action([True] * 25, 5) == "stop"
    spread = ([True] + [False] * 3) * 50                               # 25% of the last 200, never 25 in a row
    assert T.nonfinite_action(spread, 0) == "reload"
    assert T.nonfinite_action(([True] + [False] * 5) * 40, 0) == "ok"  # under 20%


def test_a_kept_step_0_is_brdt_stopped_and_the_carrier_stop_is_at_11():
    s = T.kept_step_stop({"stemfit-no1": 0, "stemfit-no24": 1500})
    assert s["code"] == "BRDT-stopped" and s["numbers"]["step_0"] == ["stemfit-no1"] and "amendment 4" in s["reason"]
    assert T.kept_step_stop({"stemfit-no1": 250, "stemfit-no24": 1500}) is None
    assert T.carrier_stop({f"made-up-{i}": "why" for i in range(10)}) is None
    assert T.carrier_stop({f"made-up-{i}": "why" for i in range(11)})["reason"] == T.STOP_REASONS[3]
    with pytest.raises(SystemExit):
        T.stop_record("made up", {}, "x")


# --- the power figures (numpy) ---------------------------------------------------------------------------------------------

def test_the_power_figures_recompute():
    pytest.importorskip("numpy")
    for (n, share), v in T.POWER.items():
        assert B.power(n, share, T.TIE_RATE) == pytest.approx(v, abs=T.POWER_TOL), (n, share)


# --- the declaration and the docs ------------------------------------------------------------------------------------------

def _ledger_entry():
    doc = json.loads((REPO / B.LEDGER_PATH).read_text())
    return next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)


def test_the_declaration_is_in_the_ledger_and_matches_the_code():
    e = _ledger_entry()
    d = e[T.KEY]
    for k, v in T.retrain_declaration().items():
        assert d[k] == v, k
    assert set(d["amendments"]) == {"R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "N2", "N3"}
    assert set(d["orchestrator"]) == {"O1", "O2", "O3", "O4"}
    assert set(d["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    assert d["read"]["table"]["order"] == [c["code"] for c in T.BRDT_TABLE]
    assert d["training"]["recipe"]["start_sha256"] == R.NETS[0]
    ks = list(e)
    assert ks.index(T.KEY) > ks.index("phase_board_read_brdr-2_outcome")
    assert all(ks.index(k) > ks.index(T.KEY) for k in T.RETRAIN_KEYS[1:] if k in e)
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(d), patterns=hexless) == []
    for h in ("plan_sha256", "review_sha256"):
        assert B.SHA.match(d[h]), h


def test_the_twin_declares_t4d_and_stays_public_safe():
    doc = (REPO / B.PLAN).read_text()
    assert B.leaks(doc) == []
    t4d = doc[doc.index("## T4d: brd-rebuild-2"):]
    for w in ("brd-rebuild-2", "brdt-1", "phase_board_retrain", "phase_board_retrain_stop", "stemfit-xlance",
              "stemfit-no1", "stemfit-no24", "BRDT-stopped", "BRDT-held", "BRDT-void", "BRDT-above", "BRDT-unknown",
              "BRDT-below", "home-ground", "selection", "recognition", "product row", "provisional", "section 7",
              "kept step 0", "0.677", "30 GB"):
        assert w in t4d, w
    assert "brd-rebuild-2" in (REPO / "docs" / "DOCS-INDEX.md").read_text()
    assert "T4d" in (REPO / "docs" / "ROADMAP.md").read_text()[:9000]


# --- the smoke run's calibration (phase_board_retrain_calibration) -----------------------------------------------------

def test_the_calibrated_lag_rules_are_review_as():
    assert not T.lag_check(T.SMOKE["render_lags_xcorr"], n=12, need=11)[0]   # the declared rule tripped on the smoke
    assert T.CALIBRATED["render_lag_band"] == [40, 120] and "gcc_lag" in T.CALIBRATED["render_lag_estimator"]
    lags = [46 + i for i in range(30)]                                       # GCC-PHAT on the board truths: 46-86
    assert T.render_lag_check(lags)[0] and T.render_lag_check(lags[:29] + [None])[0]   # one ValueError allowed
    assert not T.render_lag_check(lags[:28] + [None, 121])[0] and not T.render_lag_check([])[0]
    assert T.render_lag_check([40] * 29 + [500])[0] and not T.render_lag_check([39] * 2 + [60] * 28)[0]
    assert T.stem_lag_ok2(0) and T.stem_lag_ok2(4) and T.stem_lag_ok2(-4) and not T.stem_lag_ok2(5)
    assert not T.stem_lag_ok2(None) and not T.stem_lag_ok2(True) and not T.stem_lag_ok2(0.0)
    assert T.SMOKE["stem_minus_render"] == [0] * 12 and T.CALIBRATED["stem_lag_min_share"] == 0.95


def test_the_trainer_cpu_amendment_is_in_the_ledger_and_matches_the_code():
    e = _ledger_entry()
    d = e[T.KEY_TRAINER_CPU]
    for k, v in T.trainer_cpu_declaration().items():
        assert d[k] == v, k
    ks = list(e)
    assert ks.index(T.KEY_TRAINER_CPU) > ks.index(T.KEY_CALIBRATION) > ks.index(T.KEY)
    assert T.KEY_TRAINER_CPU == "phase_board_retrain_trainer_cpu" and "orchestrator" in d["decided_by"]
    assert d["rules"]["device"] == "cpu" and d["rules"]["was"] == T.TRAINER["device"] == "mps"
    assert 6 <= d["rules"]["threads"] <= 8
    assert T.TRAINER_CPU_SMOKE["mps_run"]["grad_rel_l2"] > T.P5["grad_rel_l2"]     # why: the declared limit tripped
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(d), patterns=hexless) == []
    assert T.retrain_declaration() == {k: e[T.KEY][k] for k in T.retrain_declaration()}   # the declaration unchanged


def test_the_calibration_is_in_the_ledger_after_the_declaration_and_matches_the_code():
    e = _ledger_entry()
    d = e[T.KEY_CALIBRATION]
    for k, v in T.calibration_declaration().items():
        assert d[k] == v, k
    ks = list(e)
    assert ks.index(T.KEY_CALIBRATION) > ks.index(T.KEY)
    assert d["status"].startswith("decided at review A")
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(d), patterns=hexless) == []
    assert T.retrain_declaration() == {k: e[T.KEY][k] for k in T.retrain_declaration()}   # the declaration unchanged


def test_the_soft_cap_amendment_is_in_the_ledger_and_matches_the_code():
    e = _ledger_entry()
    d = e[T.KEY_SOFT_CAP]
    for k, v in T.soft_cap_declaration().items():
        assert d[k] == v, k
    ks = list(e)
    assert ks.index(T.KEY_SOFT_CAP) > ks.index(T.KEY_TRAINER_CPU) > ks.index(T.KEY)
    assert T.KEY_SOFT_CAP == "phase_board_retrain_soft_cap" and "user" in d["decided_by"]
    assert T.SOFT_CAP["steps"] == T.TRAIN["max_steps"] == T.STOPS["cap"]["steps"]
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(d), patterns=hexless) == []
    assert T.retrain_declaration() == {k: e[T.KEY][k] for k in T.retrain_declaration()}   # the declaration unchanged
