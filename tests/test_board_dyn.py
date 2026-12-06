"""brd-dyn's pure core and declaration (`learn/board_dyn.py`; docs/board-plan.md section "brd-dyn"; ledger `board`
`phase_board_dyn`): names and keys, the four tables and their guards (DYNP, DYNF, DYNS, BRDD per class), each outcome
function on each cell's edge, the brdd reads in `board.current_bests` (A7: the clean slot's best as the second), A2's
lift bins, A10's data-round trigger, the level functions (numpy behind importorskip; A11's planted lag), the power
figures and the ledger and docs twins. Test keys are plainly made up."""

import json
import math
import pathlib

import pytest

from learn import board as B
from learn import board_dyn as D
from learn import board_rebuild as RB
from learn import board_retrain as BT
from learn import board_search as S

REPO = pathlib.Path(__file__).resolve().parents[1]


def _ledger_entry():
    doc = json.loads((REPO / B.LEDGER_PATH).read_text())
    return next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)


# --- names, keys ------------------------------------------------------------------------------------------------------------

def test_names_and_keys_are_the_declared_ones():
    assert D.DYN == B.DYN == "brd-dyn" and (D.READ_CRUNCH, D.READ_CLEAN) == ("brdd-1", "brdd-2")
    assert B.ENTRY_RE.match(D.DYN) and B.READ_RE.match(D.READ_CRUNCH) and B.READ_RE.match(D.READ_CLEAN)
    assert D.NETS == ("dynfit-no1", "dynfit-no24") and D.ROWS == ("dyn-true-di", "dyn-true-level")
    assert D.RECIPE == "cprime-dynfit" and D.KEY == "phase_board_dyn" and D.KEY_PREMISE == "phase_board_dyn_premise"
    assert D.KEY_ENTRY == B.entry_key(D.DYN) and len(set(D.DYN_KEYS)) == len(D.DYN_KEYS)
    assert all(k.startswith(("phase_board_dyn", "phase_board_entry_brd-dyn", "phase_board_read_brdd-"))
               for k in D.DYN_KEYS)
    assert D.DYN_PAIRS == {"crunch": (B.DYN, B.MODEL), "clean": (B.DYN, B.REBUILD)}
    assert D.premise_root("/made/up") == pathlib.Path("/made/up/board-dyn/premise")
    assert D.level_root("/made/up") == pathlib.Path("/made/up/learn/dyn-level")
    assert D.FRAME == 240 and D.FLOOR_DB == 50.0 and D.LEVEL_TOL_DB == 0.5 and D.REFINE == 3
    assert D.FALLBACK_STOP == RB.FALLBACK_STOP and D.LAG_FLAG_SAMPLES == RB.LAG_FLAG_SAMPLES


def test_no_name_clashes_with_earlier_tables_keys_or_names():
    earlier = set()
    for t in (B.BRD_TABLE, B.BRDM_TABLE, S.BRDS_TABLE, B.BRDR_TABLE, B.BRDT_TABLE, B.BRDP_TABLE, B.BRDA_TABLE,
              B.BRDR4_TABLE):
        earlier |= {c["code"] for c in t}
    ours = {c["code"] for t in (D.DYNP_TABLE, D.DYNF_TABLE, D.DYNS_TABLE, D.BRDD1_TABLE) for c in t}
    assert not ours & earlier
    assert all(c.split("-")[0] in ("DYNP", "DYNF", "DYNS", "BRDD") for c in ours)
    assert not {D.DYN, D.READ_CRUNCH, D.READ_CLEAN} & {B.NOW, B.CEIL, B.MODEL, B.REBUILD, B.REBUILD2, B.SPLIT,
                                                       B.READ_REBUILD4, B.READ_SPLIT, B.READ_REALAMP}
    assert D.RECIPE not in (RB.RECIPE, BT.RECIPE) and not set(D.NETS) & set(BT.NETS)
    e = _ledger_entry()
    ks = list(e)
    others = json.dumps({k: e[k] for k in ks[:ks.index(D.KEY)]})     # every phase declared before ours
    for w in D.NAMES_GREPPED:
        assert w not in others, w


def test_the_module_imports_no_numpy_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board_dyn; print('numpy' in sys.modules, 'torch' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


# --- the tables and their guards --------------------------------------------------------------------------------------------------

def test_every_guard_passes():
    assert D.dynp_table_problems() == [] and D.dynf_table_problems() == [] and D.dyns_table_problems() == []
    assert B.brdd_table_problems(D.BRDD1_TABLE) == [] and B.brdd_table_problems(D.BRDD2_TABLE) == []
    assert [c["code"] for c in D.DYNP_TABLE] == ["DYNP-stopped", "DYNP-no-carrier", "DYNP-no-carrier-amp",
                                                  "DYNP-carrier-only", "DYNP-carrier-only-amp", "DYNP-level"]
    assert [c["code"] for c in D.DYNF_TABLE] == ["DYNF-learned", "DYNF-flat"]
    assert [c["code"] for c in D.BRDD1_TABLE] == [c["code"] for c in D.BRDD2_TABLE] == [
        "BRDD-stopped", "BRDD-held", "BRDD-void", "BRDD-above", "BRDD-unknown", "BRDD-below"]
    assert all(c["best"] == B.ROW_SECOND for t in (D.BRDD1_TABLE, D.BRDD2_TABLE) for c in t
               if c["code"] != "BRDD-above")
    # the other boards' guards still pass after the append
    assert B.brdr4_table_problems() == [] and B.brda_table_problems() == [] and B.brdp_table_problems() == []


@pytest.mark.parametrize("table,guard", [(D.DYNP_TABLE, D.dynp_table_problems), (D.DYNF_TABLE, D.dynf_table_problems),
                                         (D.DYNS_TABLE, D.dyns_table_problems),
                                         (D.BRDD1_TABLE, B.brdd_table_problems)])
def test_each_guard_fails_on_a_removed_cell_or_a_doubled_code(table, guard):
    for drop in range(len(table)):
        assert guard(tuple(c for i, c in enumerate(table) if i != drop)), drop
    assert guard(table + (table[0],))


# --- DYNP (P1) ----------------------------------------------------------------------------------------------------------------

def _row(mean, lo=None, hi=None, right=None):
    r = {"mean": mean, "lo90": lo, "hi90": hi, "songs": 14}
    if right is not None:
        r["by_amp"] = {"right": None if right == "none" else {"mean": right}, "wrong": {"mean": mean}}
    return r


@pytest.mark.parametrize("di,dia,lv,lva,code", [
    (-0.0999, -0.0999, None, None, "DYNP-no-carrier"),
    (-0.0999, "none", None, None, "DYNP-no-carrier"),
    (0.20, -0.10, None, None, "DYNP-no-carrier-amp"),
    (-0.10, 0.0, -0.0999, 0.5, "DYNP-carrier-only"),
    (-0.10, 0.0, -0.0999, "none", "DYNP-carrier-only"),
    (-0.30, 0.0, 0.0, -0.25, "DYNP-carrier-only-amp"),
    (-0.10, 0.3, -0.10, 0.3, "DYNP-level"),
    (-0.50, -0.6, -0.20, "none", "DYNP-level"),
])
def test_dynp_cells_on_their_edges(di, dia, lv, lva, code):
    rows = {D.ROW_TRUE_DI: _row(di, right=dia)}
    if lv is not None:
        rows[D.ROW_TRUE_LEVEL] = _row(lv, right=lva)
    out = D.dynp_outcome(rows)
    assert out["code"] == code
    assert D.level_runs(rows[D.ROW_TRUE_DI]) == (lv is not None)


def test_dynp_needs_the_level_row_when_called_and_codes_a_stop():
    with pytest.raises(SystemExit, match="dyn-true-level runs"):
        D.dynp_outcome({D.ROW_TRUE_DI: _row(-0.2, right=-0.2)})
    with pytest.raises(SystemExit, match="score it first"):
        D.dynp_outcome({D.ROW_TRUE_DI: {"mean": None}})
    assert D.dynp_outcome({}, stopped={"reason": "made up"})["code"] == "DYNP-stopped"
    out = D.dynp_outcome({D.ROW_TRUE_DI: _row(-0.4, -0.6, -0.2, right=-0.4),
                          D.ROW_TRUE_LEVEL: _row(-0.2, -0.5, 0.1, right=-0.1)})
    assert out["code"] == "DYNP-level" and out["decided_better"] == {D.ROW_TRUE_DI: True, D.ROW_TRUE_LEVEL: False}
    assert out["level_share_of_true_di"] == pytest.approx(0.5)
    assert D.premise_mark({"mean": -0.1}) == D.AT and D.premise_mark({"mean": -0.09999}) == D.ABOVE
    assert D.premise_mark(None) == D.NONE and not D.level_runs(None)


# --- DYNF (P2), DYNS (P3) --------------------------------------------------------------------------------------------------------

def test_dynf_cells():
    lower, flat = {"hi90": -1e-9, "mean": -0.5}, {"hi90": 0.0, "mean": -0.5}
    n = {D.NET_NO1: {"crunch_row": lower, "kept_step": 250}, D.NET_NO24: {"crunch_row": lower, "kept_step": 500}}
    assert D.dynf_outcome(n)["code"] == "DYNF-learned"
    assert D.dynf_outcome({**n, D.NET_NO24: {"crunch_row": flat, "kept_step": 500}})["code"] == "DYNF-flat"
    assert D.dynf_outcome({**n, D.NET_NO1: {"crunch_row": lower, "kept_step": 0}})["code"] == "DYNF-flat"
    with pytest.raises(SystemExit, match="both nets"):
        D.dynf_outcome({D.NET_NO1: n[D.NET_NO1]})


@pytest.mark.parametrize("row,rule", [
    ({"mean": -0.10, "lo90": -0.2, "hi90": -1e-9}, D.PASSES), ({"mean": -0.10, "lo90": -0.2, "hi90": 0.0}, D.LEAN),
    ({"mean": -0.0999, "lo90": -0.2, "hi90": -0.01}, D.OTHER), ({"mean": 0.02, "lo90": 1e-9, "hi90": 0.04}, D.WORSE),
    ({"mean": 0.02, "lo90": 0.0, "hi90": 0.04}, D.OTHER), (None, D.OTHER)])
def test_the_three_way_rule_on_its_edges(row, rule):
    assert D.rule_of(row) == rule


def test_dyns_cells():
    passes, lean, worse, other = ({"mean": -0.2, "lo90": -0.3, "hi90": -0.1}, {"mean": -0.2, "lo90": -0.4, "hi90": 0.1},
                                  {"mean": 0.1, "lo90": 0.05, "hi90": 0.2}, {"mean": 0.0, "lo90": -0.1, "hi90": 0.1})
    assert D.dyns_outcome("crunch", passes)["code"] == "DYNS-crunch-page"
    assert D.dyns_outcome("crunch", lean)["code"] == "DYNS-crunch-lean"
    assert D.dyns_outcome("crunch", other, top_bin_worse=True)["code"] == "DYNS-crunch-round"
    assert D.dyns_outcome("crunch", worse, top_bin_worse=True)["code"] == "DYNS-crunch-round"
    assert D.dyns_outcome("crunch", other, top_bin_worse=True, round_done=True)["code"] == "DYNS-crunch-none"
    assert D.dyns_outcome("crunch", other)["code"] == "DYNS-crunch-none"
    assert [D.dyns_outcome("clean", r)["code"] for r in (passes, lean, worse, other)] == [
        "DYNS-clean-page", "DYNS-clean-lean", "DYNS-clean-worse", "DYNS-clean-none"]


# --- the brdd reads on the board ----------------------------------------------------------------------------------------------

def _rd(rid, first, second, code, reading=B.NOT_KNOWN):
    return {"event": "read", "read": rid, "first": first, "second": second, "code": code, "rows": {"reading": reading}}


CANDS = {B.NOW, B.MODEL, B.REBUILD, B.REBUILD2, B.SPLIT, B.DYN}
TODAY = [_rd(B.READ_MODEL, B.MODEL, B.NOW, "BRDM-above", B.HEARD_ABOVE),
         _rd("brdr-3", B.REBUILD, B.MODEL, "BRDR-above", B.HEARD_ABOVE)]


def test_brdd_reads_move_only_their_slot_by_their_own_pair():
    base = B.current_bests(TODAY, CANDS)
    assert base[("built", "crunch")] == B.MODEL and base[("built", "clean")] == B.REBUILD
    up = B.current_bests(TODAY + [_rd(D.READ_CRUNCH, B.DYN, B.MODEL, "BRDD-above", B.HEARD_ABOVE)], CANDS)
    assert up == {**base, ("built", "crunch"): B.DYN}
    for code in ("BRDD-stopped", "BRDD-held", "BRDD-void", "BRDD-unknown", "BRDD-below"):
        assert B.current_bests(TODAY + [_rd(D.READ_CRUNCH, B.DYN, B.MODEL, code)], CANDS) == base
    clean = B.current_bests(TODAY + [_rd(D.READ_CLEAN, B.DYN, B.REBUILD, "BRDD-above", B.HEARD_ABOVE)], CANDS)
    assert clean == {**base, ("built", "clean"): B.DYN}
    # A7: brdr-4 below returns built clean to brd-model; brdd-2 then plays brd-model as its second
    after = TODAY + [_rd(B.READ_REBUILD4, B.REBUILD, B.MODEL, "BRDR-below", B.HEARD_BELOW)]
    assert B.current_bests(after, CANDS)[("built", "clean")] == B.MODEL
    assert B.current_bests(after + [_rd(D.READ_CLEAN, B.DYN, B.MODEL, "BRDD-above", B.HEARD_ABOVE)],
                           CANDS)[("built", "clean")] == B.DYN
    # a brdd-2 read whose second is not the slot's best leaves it
    assert B.current_bests(after + [_rd(D.READ_CLEAN, B.DYN, B.REBUILD, "BRDD-above", B.HEARD_ABOVE)],
                           CANDS)[("built", "clean")] == B.MODEL
    assert B.READ_SLOTS[D.READ_CRUNCH] == (("built", "crunch"),) and B.READ_SLOTS[D.READ_CLEAN] == (("built", "clean"),)
    assert B.table_of_read(D.READ_CRUNCH) is D.BRDD1_TABLE and B.table_of_read(D.READ_CLEAN) is D.BRDD2_TABLE
    assert B.row_best(B.ROW_FIRST, "a", "b") == "a" and B.row_best(B.ROW_SECOND, "a", "b") == "b"
    assert B.row_best(B.MODEL, "a", "b") == B.MODEL
    with pytest.raises(SystemExit, match="per class"):
        B.current_best([_rd(D.READ_CRUNCH, B.DYN, B.MODEL, "BRDD-above")], CANDS, start=B.MODEL)


def _card(i, first_rank, second_rank, first, second):
    item = {"letters": {"A": [first], "B": [second]} if i % 2 else {"A": [second], "B": [first]}}
    heard = {first: {"rank": first_rank, "close": 2}, second: {"rank": second_rank, "close": 1}}
    return {"tag": B.tag(f"made-up-dyn-unit-{i}"), "kind": "built", "cls": "crunch", "artist": None, "repeat": False,
            "item": item, "heard": heard, "j0": {first: 0.8, second: 1.0}}


def test_brdd_outcome_codes_the_read_the_hold_and_the_stop():
    first, second = D.DYN_PAIRS["crunch"]
    cards = [_card(i, 1, 2, first, second) for i in range(14)]
    out = D.brdd_outcome(D.READ_CRUNCH, cards, 14, first, second, sim_draws=0)
    assert out["code"] == "BRDD-above" and out["best"] == B.DYN and "home ground" in out["home_ground"]
    out = D.brdd_outcome(D.READ_CRUNCH, cards[:10], 14, first, second, sim_draws=0)
    assert out["code"] == "BRDD-void" and out["best"] == B.MODEL
    assert D.brdd_outcome(D.READ_CLEAN, [], 0, B.DYN, B.MODEL, held=True)["best"] == B.MODEL
    assert D.brdd_outcome(D.READ_CLEAN, [], 0, B.DYN, B.REBUILD, stopped=True)["code"] == "BRDD-stopped"
    with pytest.raises(SystemExit, match="declared pair"):
        D.brdd_outcome(D.READ_CLEAN, [], 0, B.DYN, B.NOW, held=True)


# --- the stored songs, A2's bins, A10's trigger ---------------------------------------------------------------------------------

def test_the_stored_rule():
    songs = [{"tag": t, "cls": c} for t, c in (("a", "crunch"), ("b", "crunch"), ("c", "crunch"), ("d", "clean"),
                                               ("e", "crunch"))]
    entry = {"presets": {"a": 1, "b": 1, "c": 1, "d": 1}, "fallbacks": {"b": {}}, "flagged": {"c": "why"}}
    assert D.stored_songs(songs, entry, "crunch") == ["a"] and D.stored_songs(songs, entry, "clean") == ["d"]


def test_lift_bins_are_equal_width_and_merge_thin_bins():
    lifts = [1.0] * 10 + [3.0] * 10 + [6.0] * 10 + [9.0] * 10
    assert D.lift_bins(lifts) == [1.0, 3.0, 5.0, 7.0, 9.0]
    thin = [0.0] * 30 + [2.6] * 30 + [5.1] * 30 + [10.0] * 1             # the top bin holds 1 of 91 (under 5%)
    e = D.lift_bins(thin)
    assert e == [0.0, 2.5, 5.0, 10.0] and D.bin_of(10.0, e) == 2 and D.bin_of(0.0, e) == 0
    inner = [0.0] * 30 + [3.0] * 1 + [6.0] * 30 + [9.0] * 30              # an inner thin bin into its smaller neighbour
    assert D.lift_bins(inner) == [0.0, 2.25, 6.75, 9.0]
    lop = [0.0] * 20 + [3.0] * 1 + [6.0] * 30 + [9.0] * 30                 # ... the smaller one is the lower bin here
    assert D.lift_bins(lop) == [0.0, 4.5, 6.75, 9.0]
    assert D.lift_bins([3.0, 3.0]) == [3.0, 3.0]


def test_the_cluster_difference_and_the_data_round_trigger():
    rows = [(f"di{i}", i % 2 == 0, (3.0 if i % 2 == 0 else 1.0) + 0.1 * i) for i in range(10)]
    r = D.cluster_diff(rows, t90=lambda df: 2.0)
    assert r["diff"] == pytest.approx(sum(3.0 + 0.1 * i for i in range(0, 10, 2)) / 5
                                      - sum(1.0 + 0.1 * i for i in range(1, 10, 2)) / 5)
    assert r["lo90"] < r["diff"] < r["hi90"] and r["clusters"] == 10
    edges = [0.0, 5.0, 10.0]
    top = [(f"f{i}", 9.0, 4.0 + 0.01 * i) for i in range(6)] + [(f"g{i}", 1.0, 1.0 + 0.01 * i) for i in range(6)]
    worse, row = D.data_round_trigger(top, edges)
    assert worse and row["lo90"] > 0
    same = [(f"f{i}", 9.0 if i % 2 else 1.0, 1.0 + 0.3 * ((i * 7) % 5)) for i in range(12)]
    assert not D.data_round_trigger(same, edges)[0]
    assert D.cluster_diff([("a", True, 1.0), ("b", False, 0.0)])["lo90"] is None


# --- the level functions (numpy) --------------------------------------------------------------------------------------------------

def test_frame_levels_and_the_gain_curve():
    np = pytest.importorskip("numpy")
    x = np.concatenate([np.ones(240), 0.1 * np.ones(240)])
    assert D.frame_db(x) == pytest.approx([0.0, -20.0], abs=1e-9)
    g = D.gain_curve([0.0, 20.0], 480)
    assert g[0] == pytest.approx(1.0) and g[-1] == pytest.approx(10.0) and g[239] < g[240]
    assert D.unit_rms(np.array([3.0, -3.0])) == pytest.approx([1.0, -1.0])
    with pytest.raises(ValueError):
        D.unit_rms(np.zeros(4))


def test_a_planted_lag_is_found_and_aligned():
    np = pytest.importorskip("numpy")
    from learn import rank_margin as RM

    rng = np.random.default_rng(7)
    n, lead, lag = 48000, D.LEAD, 37
    di = rng.standard_normal(lead + n) * np.repeat(rng.uniform(0.05, 1.0, (lead + n) // 480 + 1), 480)[:lead + n]
    c = np.concatenate([np.zeros(lag), di[lead:lead + n - lag]])         # the rebuild lags the DI's 10 s by 37 samples
    got = RM.gcc_lag(c, di[lead:], below_hz=D.LAG_BELOW_HZ, maxlag=D.LAG_MAX)
    assert got == lag
    da = D.aligned_section(di, got, n)
    assert np.array_equal(da[lag:], c[lag:]) and np.array_equal(da[:lag], di[lead - lag:lead])
    assert np.array_equal(D.aligned_section(di, -5, n)[:10], di[lead + 5:lead + 15])


def test_the_oracle_gain_carries_the_target_level():
    np = pytest.importorskip("numpy")
    rng = np.random.default_rng(3)
    n = 48000
    env = np.repeat(10 ** (rng.uniform(-40, 0, n // 240) / 20), 240)
    d = rng.standard_normal(n) * env
    c = rng.standard_normal(n) * np.repeat(10 ** (rng.uniform(-10, 0, n // 240) / 20), 240)   # a squashed envelope
    g, tgt, act, hist = D.oracle_gain(c, d)
    assert len(hist) == D.REFINE + 1 and hist[-1] < hist[0] and hist[-1] <= D.LEVEL_TOL_DB
    y = c * D.gain_curve(g, n)
    err = D.level_error(y, tgt, act)
    assert err["median"] == pytest.approx(hist[-1]) and act.all()
    st = D.level_stats(y, d)
    assert abs(st["loud_db"]) < 1.0 and set(st) == {"quiet_db", "loud_db", "crest_db", "spread_1ms_db"}
    t2, a2 = D.level_target(np.concatenate([d, 1e-9 * np.ones(2400)]))
    assert not a2[-1] and t2[-1] == pytest.approx(t2.max() - D.FLOOR_DB)          # the floor below 50 dB


# --- the power figures, the ledger, the docs ----------------------------------------------------------------------------------------

def test_the_power_figures_are_the_boards():
    for (s, t), v in D.POWER_24.items():
        assert B.POWER_FIGURES[(s, t, 24)] == v
    for (s, t), v in D.POWER_12.items():
        assert B.POWER_FIGURES[(s, t, 12)] == v


def test_the_amendment_is_in_the_ledger_after_the_declaration_and_matches_the_code():
    e = _ledger_entry()
    a = e[D.KEY_AMEND]
    for k, v in D.declaration().items():
        assert a[k] == v, k
    ks = list(e)
    assert ks.index(D.KEY_AMEND) > ks.index(D.KEY) and D.KEY_PREMISE not in ks[:ks.index(D.KEY_AMEND)]
    assert a["keys"]["this"] == D.KEY_AMEND and D.KEY_RAW_DI in a["keys"]["declared_for_later"]
    assert set(a["premise"]["code_review"]) == {"verdict", "1", "2", "3", "4", "not_binding_taken"}
    assert B.SHA.match(a["review_sha256"])
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(a), patterns=hexless) == []
    # amendment 1 changes the drop cells' words only: codes, matches and every other cell as declared
    assert [(c["code"], c["match"], c["when"]) for c in D.DYNP_TABLE] == [(c["code"], c["match"], c["when"])
                                                                           for c in D.DYNP_TABLE_V1]
    changed = [c["code"] for c, o in zip(D.DYNP_TABLE, D.DYNP_TABLE_V1) if c["then"] != o["then"]]
    assert changed == ["DYNP-no-carrier", "DYNP-no-carrier-amp"]
    for c in D.DYNP_TABLE:
        if c["code"] in changed:
            assert "re-EQs it toward the average guitar" in c["then"] and D.ROW_RAW_DI in c["then"]
            assert "3.45k renders" in c["then"] and "never run automatically" in c["then"]
    assert D.STOP_REASONS[:5] == D.STOP_REASONS_V1 and len(D.STOP_REASONS) == 6


def test_the_declaration_is_in_the_ledger_and_matches_the_code():
    e = _ledger_entry()
    d = e[D.KEY]
    for k, v in D.declaration(v1=True).items():
        assert d[k] == v, k
    assert set(d["amendments"]) == {f"A{i}" for i in range(1, 14)}
    assert set(d["orchestrator"]) == {"O1", "O2", "O3", "O4", "Q1", "Q2", "small"}
    assert set(d["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    assert d["premise"]["table"]["order"] == [c["code"] for c in D.DYNP_TABLE]
    ks = list(e)
    assert ks.index(D.KEY) > ks.index("phase_board_realamp_entry")
    assert all(ks.index(k) > ks.index(D.KEY) for k in D.DYN_KEYS[1:] if k in e)
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(d), patterns=hexless) == []
    for h in ("plan_sha256", "review_sha256"):
        assert B.SHA.match(d[h]), h
    assert d["plan_sha256"].startswith("f4ca91e8")


def test_the_twin_declares_brd_dyn_and_stays_public_safe():
    doc = (REPO / B.PLAN).read_text()
    assert B.leaks(doc) == []
    sec = doc[doc.index("## brd-dyn: crunch dynamics"):]
    for w in ("brd-dyn", "brdd-1", "brdd-2", "phase_board_dyn", "phase_board_dyn_premise", "dyn-true-di",
              "dyn-true-level", "cprime-dynfit", "dynfit-no1", "dynfit-no24", *[c["code"] for c in D.DYNP_TABLE],
              "DYNF-learned", "DYNF-flat", "DYNS-crunch-lean", "DYNS-crunch-round", "DYNS-clean-worse", "BRDD1_TABLE",
              "BRDD2_TABLE", "0.0194", "Q2", "Q1", "home ground", "oracle", "dyn-raw-di", "phase_board_dyn_amend",
              "phase_board_dyn_raw_di", "re-EQ", "render path", "STOPPED.json", "no finite J0"):
        assert w.lower() in sec.lower(), w
    assert "brd-dyn" in (REPO / "docs" / "DOCS-INDEX.md").read_text()
    assert "brd-dyn" in (REPO / "docs" / "ROADMAP.md").read_text()[:12000]


def test_math_is_finite_in_the_declaration():
    d = D.declaration()
    s = json.dumps(d)
    assert "NaN" not in s and "Infinity" not in s and math.isfinite(d["premise"]["constants"]["x_floor"])


# --- the rule-flip check (phase_board_dyn_ruleflip) -------------------------------------------------------------------------

def _d(meas, raw):
    return {"measured": meas, "raw": raw}


def test_the_ruleflip_table_and_its_rule_on_its_edges():
    assert D.dynr_table_problems() == [] and [c["code"] for c in D.DYNR_TABLE] == ["DYNR-flip", "DYNR-none"]
    assert D.dynr_table_problems(D.DYNR_TABLE[:1]) and D.dynr_table_problems(D.DYNR_TABLE + D.DYNR_TABLE[:1])
    reb = _d(0.1, 0.1)
    per = {f"s{i}": {"brd-rebuild": reb, D.ROW_TRUE_DI: _d(-0.2, 0.2)} for i in range(3)}
    per["s3"] = {"brd-rebuild": reb, D.ROW_TRUE_DI: _d(0.05, -0.05)}         # 3 of 4 flip, means -0.1375 / +0.1375
    dec = ["s0", "s1", "s2", "s3"]
    out = D.ruleflip_outcome(per, dec)
    assert out["code"] == "DYNR-flip" and out["deciding"]["flipped"] == 3 and out["deciding"]["flipped_tags"] == dec[:3]
    per["s2"] = {"brd-rebuild": reb, D.ROW_TRUE_DI: _d(-0.2, -0.01)}       # 2 of 4
    assert D.ruleflip_outcome(per, dec)["code"] == "DYNR-none"
    four = {t: {"brd-rebuild": reb, D.ROW_TRUE_DI: _d(-0.1, 0.05)} for t in dec}
    four["s3"] = {"brd-rebuild": reb, D.ROW_TRUE_DI: _d(0.5, -0.5)}        # 3 flip, but the means' signs fail
    assert D.ruleflip_outcome(four, dec)["code"] == "DYNR-none"
    assert D.ruleflip_outcome({}, [])["code"] == "DYNR-none"
    assert D.flips(_d(-1e-9, 1e-9)) and not D.flips(_d(0.0, 0.1)) and not D.flips(_d(-0.1, 0.0))
    assert D.ruleflip_outcome(per, dec)["beside"]["brd-rebuild_deciding"]["flipped"] == 0


def test_the_deciding_songs_and_d():
    songs = {"a": {"right_amp": True, "session": "F"}, "b": {"right_amp": True, "session": "T"},
             "c": {"right_amp": False, "session": "F"}, "d": {"right_amp": True, "session": "F"}}
    assert D.deciding_songs(songs) == ["a", "d"] and D.deciding_songs({}) == []
    j0 = {"brd-model": {"measured": 2.0, "raw": 1.0}, "brd-rebuild": {"measured": 1.0, "raw": 2.0},
          D.ROW_TRUE_DI: {"measured": 4.0, "raw": 1.0}}
    d = D.ruleflip_d(j0)
    assert d["brd-rebuild"] == {"measured": pytest.approx(math.log(0.5)), "raw": pytest.approx(math.log(2.0))}
    assert d[D.ROW_TRUE_DI] == {"measured": pytest.approx(math.log(2.0)), "raw": pytest.approx(0.0)}
    assert D.RF_RENDERS == 12 and D.ruleflip_declaration()["renders"] == 156


def test_the_ruleflip_declaration_is_in_the_ledger_before_any_render():
    e = _ledger_entry()
    d = e[D.KEY_RULEFLIP]
    for k, v in D.ruleflip_declaration().items():
        assert d[k] == v, k
    ks = list(e)
    assert ks.index(D.KEY_RULEFLIP) > ks.index(D.KEY_PREMISE_OUT)
    assert D.KEY_RULEFLIP_OUT not in ks[:ks.index(D.KEY_RULEFLIP)]
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(d), patterns=hexless) == []
    assert e[D.KEY_PREMISE_OUT]["code"] == "DYNP-carrier-only"
    assert set(e[D.KEY_PREMISE_OUT]["note_audit_corrections"]) == {"C1", "C2", "C3", "C4"}


# --- the deployable row dyn-cprime-lufs ---------------------------------------------------------------------------------------

def test_the_deployable_rows_table_on_its_edges():
    assert D.dync_table_problems() == [] and [c["code"] for c in D.DYNC_TABLE] == ["DYNC-candidate", "DYNC-none"]
    assert D.dync_table_problems(D.DYNC_TABLE[:1])
    assert D.dync_outcome({"mean": -0.10, "hi90": 0.05})["code"] == "DYNC-candidate"
    assert not D.dync_outcome({"mean": -0.10, "hi90": 0.05})["decided_better"]
    assert D.dync_outcome({"mean": -0.2, "hi90": -0.01})["decided_better"]
    assert D.dync_outcome({"mean": -0.0999, "hi90": -0.01})["code"] == "DYNC-none"
    assert D.dync_outcome(None)["code"] == "DYNC-none"
    assert D.ROW_CPRIME_LUFS not in D.ROWS and D.CPRIME_BAR == -0.10 and "mean-only" in D.DYNC_TABLE[0]["when"]


def test_the_deployable_rows_declaration_is_in_the_ledger():
    e = _ledger_entry()
    d = e[D.KEY_CPRIME]
    for k, v in D.cprime_declaration().items():
        assert d[k] == v, k
    ks = list(e)
    assert ks.index(D.KEY_CPRIME) > ks.index(D.KEY_RAW_DI)
    assert D.KEY_CPRIME_PLAN not in ks[:ks.index(D.KEY_CPRIME)]
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(d), patterns=hexless) == []
    assert "NOT the user's yes" in e[D.KEY_RAW_DI]["decision"] and "not the user's yes" in d["decision"]


# --- the amendment: the deployable row's own song set -------------------------------------------------------------------------

def test_the_14_song_values_and_cell():
    pairs = D.cprime14_pairs({"a": -0.2, "b": 0.1}, ["c"])
    assert pairs == [("a", -0.2), ("b", 0.1), ("c", 0.0)]
    with pytest.raises(SystemExit, match="both searched and fallen back"):
        D.cprime14_pairs({"a": -0.2}, ["a"])
    hold = D.cprime14_outcome({"mean": -0.10, "hi90": 0.01})
    assert hold["code"] == "DYNC-candidate" and "page brdd-1" in hold["then"] and "more than one backing" in hold["then"]
    flip = D.cprime14_outcome({"mean": -0.0999, "hi90": 0.2})
    assert flip["code"] == "DYNC-none" and "crunch stays brd-model" in flip["then"]
    assert set(D.CPRIME14_NEXT) == {c["code"] for c in D.DYNC_TABLE} and D.CPRIME14_SONGS == 14


def test_the_amendment_is_in_the_ledger_before_its_renders():
    e = _ledger_entry()
    d = e[D.KEY_CPRIME_AMEND]
    for k, v in D.cprime_amend_declaration().items():
        assert d[k] == v, k
    ks = list(e)
    assert ks.index(D.KEY_CPRIME_AMEND) > ks.index(D.KEY_CPRIME_OUT)
    assert D.KEY_CPRIME_ADD_PLAN not in ks[:ks.index(D.KEY_CPRIME_AMEND)]
    assert set(e[D.KEY_CPRIME_OUT]["note_audit_corrections"]) == {"C1", "C2", "C3", "C4", "C5"}
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(d), patterns=hexless) == []
