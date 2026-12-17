"""brd-dial's core (`learn/board_dial.py`, unit U0): every table and its guard (each cell hit exactly once below), A1's
ship gate against Cen, the centre written for a head that does not ship, the effect merge, the leak rule, A3's class
gate, A6's effect gate, A7's DKS per class and BRDI under the tie rule, the declaration and its ledger row. Tags are
made up. Standard library only (CI has no numpy)."""

import ast
import json
import pathlib
import random

import pytest

from learn import board_dial as D

REPO = pathlib.Path(__file__).resolve().parents[1]


def test_the_module_imports_only_the_standard_library_at_module_level():
    tree = ast.parse((REPO / "learn" / "board_dial.py").read_text())
    mods = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module.split(".")[0])
    assert mods <= {"__future__", "argparse", "json", "math", "pathlib", "random", "sys"}


# --- the tables: guards, and each cell hit exactly once --------------------------------------------------------------------

def test_every_table_passes_its_guard():
    assert D.table_report() == {k: [] for k in D.TABLES}


def test_a_broken_table_is_caught():
    assert D.guard(D.DBK_TABLE[:2], D.dbk_states(), D.BRDI_BESTS)                     # DBK-none dropped
    twice = D.DHR_TABLE + (dict(D.DHR_TABLE[0], code="DHR-again"),)
    assert D.guard(twice, D.dhr_states(), D.BRDI_BESTS)


def _gate(better):
    return {"decided_better": better}


DBK_CASES = [
    (D.dbk_state(True, True, {D.INPUT_GAIN: _gate(True)}), D.DBK_READS),
    (D.dbk_state(True, True, {h: _gate(False) for h in D.DRIVE_HEADS}), D.DBK_NONE),
    (D.dbk_state(True, False, {D.INPUT_GAIN: _gate(True)}), D.DBK_FAULT),
]


@pytest.mark.parametrize("state,code", DBK_CASES)
def test_dbk_cells(state, code):
    assert D.B_code(state, D.DBK_TABLE) == code


def test_dbk_each_cell_once_and_a2_class_alone_never_reads():
    assert sorted(c for _, c in DBK_CASES) == sorted(c["code"] for c in D.DBK_TABLE)
    s = D.dbk_state(True, True, {"class": _gate(True), "reverb/reverbActive": _gate(True)})   # no drive head reads
    assert D.B_code(s, D.DBK_TABLE) == D.DBK_NONE
    assert D.B_code(D.dbk_state(False, True, {}), D.DBK_TABLE) == D.DBK_FAULT


DHR_CASES = [({"cd": True, "fx": True, "fx_rising": False}, "DHR-wide"),
             ({"cd": True, "fx": False, "fx_rising": True}, "DHR-drive-grow"),
             ({"cd": True, "fx": False, "fx_rising": False}, "DHR-drive-freeze"),
             ({"cd": False, "fx": True, "fx_rising": True}, "DHR-fx"),
             ({"cd": False, "fx": False, "fx_rising": True}, "DHR-none")]
DRT_CASES = [({"applicable": False}, "DRT-na"),
             ({"applicable": True, "transfers": True, "after_2b": False}, "DRT-transfers"),
             ({"applicable": True, "transfers": False, "after_2b": False}, "DRT-plugin-first"),
             ({"applicable": True, "transfers": False, "after_2b": True}, "DRT-plugin-after")]
DFX_CASES = [({"plugin_ships": False}, "DFX-off-plugin"),
             ({"plugin_ships": True, "bar_met": False, "released_most": False}, "DFX-off-bar"),
             ({"plugin_ships": True, "bar_met": True, "released_most": True}, "DFX-held"),
             ({"plugin_ships": True, "bar_met": True, "released_most": False}, "DFX-ships")]


@pytest.mark.parametrize("table,cases", [(D.DHR_TABLE, DHR_CASES), (D.DRT_TABLE, DRT_CASES),
                                         (D.DFX_TABLE, DFX_CASES)])
def test_dhr_drt_dfx_each_cell_once(table, cases):
    assert [D.B_code(s, table) for s, _ in cases] == [c for _, c in cases]
    assert sorted(c for _, c in cases) == sorted(c["code"] for c in table)


# --- A3: DCL on CLP's bar ----------------------------------------------------------------------------------------------------

def _known():
    k = {f"c{i:02d}": "clean" for i in range(19)}
    k.update({f"k{i:02d}": "crunch" for i in range(13)})
    return k


def _calls(clean_right, crunch_right):
    k = _known()
    p = {}
    for i, t in enumerate(sorted(t for t in k if k[t] == "clean")):
        p[t] = "clean" if i < clean_right else "crunch"
    for i, t in enumerate(sorted(t for t in k if k[t] == "crunch")):
        p[t] = "crunch" if i < crunch_right else "clean"
    return p, k


DCL_CASES = [((14, 10), "DCL-ships"), ((13, 13), "DCL-research")]


@pytest.mark.parametrize("right,code", DCL_CASES)
def test_dcl_cells_on_clps_bar(right, code):
    r = D.dcl_read(*_calls(*right))
    assert D.B_code(r["state"], D.DCL_TABLE) == code


def test_dcl_each_cell_once_and_within_each_class():
    assert sorted(c for _, c in DCL_CASES) == sorted(c["code"] for c in D.DCL_TABLE)
    assert D.B_code(D.dcl_read(*_calls(19, 9))["state"], D.DCL_TABLE) == "DCL-research"
    assert (D.fewest_above_half(19), D.fewest_above_half(13)) == (14, 10)


# --- A7: DKS per class --------------------------------------------------------------------------------------------------------

DKS_CASES = [
    ({"mean": None, "lo90": None, "hi90": None}, D.DKS_OPEN),
    ({"mean": 0.02, "lo90": 0.01, "hi90": 0.04}, D.DKS_NR),             # above 0 but inside +-0.05: not readable
    ({"mean": -0.12, "lo90": -0.2, "hi90": -0.04}, D.DKS_GAINS),
    ({"mean": 0.06, "lo90": 0.01, "hi90": 0.11}, D.DKS_COSTS_SMALL),
    ({"mean": 0.12, "lo90": 0.03, "hi90": 0.21}, D.DKS_COSTS_HEARD),
    ({"mean": 0.0, "lo90": -0.08, "hi90": 0.07}, D.DKS_UNDECIDED),
]


@pytest.mark.parametrize("read,code", DKS_CASES)
def test_dks_cells(read, code):
    assert D.dks_code(read) == code


def test_dks_each_cell_once_and_its_edges():
    assert sorted(c for _, c in DKS_CASES) == sorted(c["code"] for c in D.DKS_TABLE)
    assert D.dks_code({"mean": -0.02, "lo90": -0.04, "hi90": -0.001}) == D.DKS_NR   # below 0 but inside: not a gain
    assert D.dks_code({"mean": 0.1, "lo90": 0.001, "hi90": 0.2}) == D.DKS_COSTS_HEARD
    assert D.dks_code({"mean": 0.0, "lo90": -float("inf"), "hi90": 0.1}) == D.DKS_OPEN
    assert D.dks_summary({"clean": D.DKS_GAINS, "crunch": D.DKS_COSTS_SMALL}) == "costs"
    assert D.dks_summary({"clean": D.DKS_GAINS, "crunch": D.DKS_UNDECIDED}) == "gains"
    assert D.dks_summary({"clean": D.DKS_NR, "crunch": D.DKS_UNDECIDED}) == "neither"
    assert D.dks_next({"clean": D.DKS_NR, "crunch": D.DKS_COSTS_HEARD}) == "2b"
    assert D.dks_next({"clean": D.DKS_OPEN, "crunch": D.DKS_GAINS}) == "stop"
    assert D.dks_next({"clean": D.DKS_COSTS_SMALL, "crunch": D.DKS_GAINS}) == "page"


# --- A7: BRDI under the tie rule ------------------------------------------------------------------------------------------------

LEVEL = {"clean": D.DKS_NR, "crunch": D.DKS_UNDECIDED}
GAIN = {"clean": D.DKS_GAINS, "crunch": D.DKS_UNDECIDED}
COST = {"clean": D.DKS_NR, "crunch": D.DKS_COSTS_SMALL}
BRDI_CASES = [
    ((False, D.NOT_KNOWN, None, LEVEL, 0), "BRDI-void"),
    ((True, D.HEARD_ABOVE, 0.8, COST, 12), "BRDI-above"),
    ((True, D.NOT_KNOWN, 0.55, LEVEL, 8), "BRDI-level-switch"),
    ((True, D.NOT_KNOWN, 0.5, LEVEL, 0), "BRDI-level-thin"),          # every song a tie: no evidence, no switch
    ((True, D.NOT_KNOWN, 0.6, COST, 10), "BRDI-level-cost"),
    ((True, D.NOT_KNOWN, 0.45, LEVEL, 10), "BRDI-lean-keep"),
    ((True, D.NOT_KNOWN, 0.45, GAIN, 10), "BRDI-lean-gains"),
    ((True, D.HEARD_BELOW, 0.2, GAIN, 10), "BRDI-below"),
]


@pytest.mark.parametrize("args,code", BRDI_CASES)
def test_brdi_cells(args, code):
    assert D.brdi_code(*args) == code


def test_brdi_each_cell_once_and_the_tie_rule():
    assert sorted(c for _, c in BRDI_CASES) == sorted(c["code"] for c in D.BRDI_TABLE)
    best = {c["code"]: c["best"] for c in D.BRDI_TABLE}
    assert best["BRDI-level-switch"] == D.DIAL                                      # tie goes to newer
    for keep in ("BRDI-level-thin", "BRDI-level-cost", "BRDI-lean-keep"):            # every keep has a stated reason
        assert best[keep] == D.PRODUCT and "Stated reason" in next(c for c in D.BRDI_TABLE if c["code"] == keep)["then"]
    assert D.brdi_reason("BRDI-level-cost", COST) == "decided worse by the score on crunch"
    assert D.brdi_code(True, D.NOT_KNOWN, 0.55, GAIN, D.MIN_DIFF_CARDS) == "BRDI-level-switch"
    assert D.brdi_code(True, D.NOT_KNOWN, 0.55, GAIN, D.MIN_DIFF_CARDS - 1) == "BRDI-level-thin"
    assert D.brdi_code(True, D.NOT_KNOWN, 0.55, {"clean": D.DKS_COSTS_HEARD, "crunch": D.DKS_GAINS}, 20) == \
        "BRDI-level-cost"
    assert D.brdi_code(True, D.HEARD_ABOVE, 1.0, GAIN, D.MIN_DIFF_CARDS - 1) == "BRDI-level-thin"   # the ear not read
    assert D.brdi_code(True, D.HEARD_BELOW, 0.0, GAIN, 3) == "BRDI-lean-gains"


def test_finding_1_three_unanimous_cards_among_20_songs_are_not_heard_above():
    r = D.brdi_share([(f"s{i}", 1.0) for i in range(3)], no_card=17)
    assert r["cards"] == 3 and r["share"] == 1.0 and r["reading_interval"] == D.HEARD_ABOVE
    assert r["reading"] == D.NOT_KNOWN and r["all_songs"]["share"] == (3 + 8.5) / 20
    assert D.brdi_code(True, r["reading"], r["share"], LEVEL, r["cards"]) == "BRDI-level-thin"
    six = D.brdi_share([(f"s{i}", 1.0) for i in range(6)], no_card=14)
    assert six["reading"] == D.HEARD_ABOVE and six["sign_p_above"] < 0.05
    assert D.brdi_code(True, six["reading"], six["share"], LEVEL, six["cards"]) == "BRDI-above"
    mixed = D.brdi_share([(f"s{i}", v) for i, v in enumerate((1, 1, 0.5, 0, 1, 1, 0.5, 1))], no_card=12)
    assert mixed["cards"] == 8 and mixed["ties"] == 2 and abs(mixed["share"] - 0.75) < 1e-12
    assert mixed["no_card"] == 12 and mixed["reading"] == D.NOT_KNOWN


# --- A1: the ship gate -----------------------------------------------------------------------------------------------------------

def test_a_head_that_beats_the_class_blind_constant_but_not_cen_does_not_ship():
    rng = random.Random(1)
    rows_cen, rows_blind = [], []
    for i in range(120):
        y = rng.uniform(0.3, 0.7)
        model = y + rng.choice((-1, 1)) * 0.10                                       # error 0.10
        cen = y + rng.choice((-1, 1)) * 0.05                                         # Cen is closer: error 0.05
        blind = y + rng.choice((-1, 1)) * 0.30                                       # the class-blind constant: 0.30
        rows_cen.append({"cluster": f"di{i % 12}", "y": y, "model": model, "base": cen})
        rows_blind.append({"cluster": f"di{i % 12}", "y": y, "model": model, "base": blind})
    assert D.ship_gate(D.INPUT_GAIN, rows_blind, n=200)["ships"]
    g = D.ship_gate(D.INPUT_GAIN, rows_cen, n=200)
    assert not g["ships"] and g["mean"] > 0


def test_a_switch_ships_on_its_call_never_on_its_auc():
    rows = []
    for i in range(80):
        y = i % 2
        rows.append({"cluster": f"di{i % 10}", "y": y, "p": 0.3 + 0.1 * y, "base_call": 0})   # ranks perfectly, calls off
    g = D.ship_gate("drive1/drive1Active", rows, n=200)
    assert g["ba_model"] == 0.5 and g["ba_base"] == 0.5 and not g["ships"]
    assert D.auc([r["p"] for r in rows], [r["y"] for r in rows]) == 1.0
    good = [dict(r, p=0.4 + 0.2 * r["y"]) for r in rows]                                   # now the call is right
    assert D.ship_gate("drive1/drive1Active", good, n=200)["ships"]


def test_finding_3_the_wider_of_the_di_file_and_label_intervals_decides():
    rng = random.Random(5)
    rows = []
    for lab, m in enumerate((0.0, 0.0, 0.0, 0.16)):      # one label's error, shared by every DI file it meets
        for di in range(12):
            y = rng.uniform(0.3, 0.7)
            rows.append({"cluster": f"di{di}", "label": f"L{lab}", "y": y, "model": y + m + rng.uniform(0, 0.004),
                         "base": y + 0.06})
    g = D.ship_gate(D.INPUT_GAIN, rows, n=300)
    lo_d, hi_d = g["by_di_file"]
    lo_l, hi_l = g["by_label"]
    assert hi_l - lo_l > hi_d - lo_d and g["interval_by"] == "label" and (g["lo90"], g["hi90"]) == (lo_l, hi_l)
    assert hi_d < 0 and not g["decided_better"]          # decided by DI file alone, not with the labels' clustering
    no_label = D.ship_gate(D.INPUT_GAIN, [{k: v for k, v in r.items() if k != "label"} for r in rows], n=300)
    assert no_label["interval_by"] == "di_file" and no_label["by_label"] is None and no_label["decided_better"]


def test_finding_2_the_control_needs_a_drive_head_too():
    assert D.control_passes({"reads": True}, {D.INPUT_GAIN: {"decided_better": True}})
    assert not D.control_passes({"reads": True}, {D.INPUT_GAIN: {"decided_better": False}})
    assert not D.control_passes({"reads": True}, {"reverb/reverbActive": {"decided_better": True}})
    assert not D.control_passes({"reads": False}, {D.INPUT_GAIN: {"decided_better": True}})
    assert not D.control_passes(None, {D.INPUT_GAIN: {"decided_better": True}})
    assert abs(D.expected_by_chance(len(D.DRIVE_HEADS)) - 0.35) < 1e-12


def test_the_class_head_reads_by_its_auc_interval():
    rng = random.Random(2)
    rows = [{"cluster": f"d{i % 15}", "y": i % 2, "p": rng.random() * 0.5 + 0.5 * (i % 2)} for i in range(150)]
    assert D.ship_gate(D.CLASS_HEAD, rows, n=200)["ships"]
    flat = [dict(r, p=rng.random()) for r in rows]
    assert not D.ship_gate(D.CLASS_HEAD, flat, n=200)["ships"]


def test_the_rank_auc_equals_pipeline_fix_auc():
    from learn import pipeline_fix as P

    rng = random.Random(3)
    s = [rng.choice((0.1, 0.2, 0.3, 0.5, 0.9)) for _ in range(60)]                  # many ties
    y = [rng.random() < 0.4 for _ in range(60)]
    assert abs(D.auc(s, y) - P.auc(s, y)) < 1e-12
    assert D.auc([1, 2], [1, 1]) is None


# --- Cen and the written answer ---------------------------------------------------------------------------------------------------

def test_centre_of_and_the_fallback_cell():
    rows = [{"amp": "pr12", "cls": "clean", "cont": {"a": 0.2, "b": None}, "sw": {"s": 1}},
            {"amp": "pr12", "cls": "clean", "cont": {"a": 0.4, "b": 0.9}, "sw": {"s": 0}},
            {"amp": "pr12", "cls": "clean", "cont": {"a": 0.9}, "sw": {"s": 1}},
            {"amp": "ac20", "cls": "crunch", "cont": {"a": 0.5}, "sw": {"s": 0}}]
    c = D.centres(rows)
    assert c["cells"]["pr12|clean"]["cont"] == {"a": 0.4, "b": 0.9} and c["cells"]["pr12|clean"]["sw"] == {"s": 1}
    assert "pr12|crunch" in c["fallback"] and c["cells"]["pr12|crunch"]["n"] == 3
    assert D.centre_of([{"sw": {"s": 1}}, {"sw": {"s": 0}}])["sw"] == {"s": 0}       # a tie is off
    many = [{"amp": "ac20", "cls": "clean", "label": "A", "cont": {"a": 0.9}, "sw": {}}] * 5 + \
        [{"amp": "ac20", "cls": "clean", "label": k, "cont": {"a": 0.1}, "sw": {}} for k in ("B", "C")]
    assert D.centres(many)["cells"]["ac20|clean"]["cont"]["a"] == 0.1                 # finding 8: a label counts once
    assert D.centres(many)["cells"]["ac20|clean"]["n"] == 3


def test_written_keeps_shipped_heads_takes_cen_and_effects_default_off():
    model = {"cont": {D.INPUT_GAIN: 0.7, "x": 0.1}, "sw": {"drive1/drive1Active": 1, "delay/delayActive": 1}}
    cen = {"cont": {D.INPUT_GAIN: 0.5, "x": 0.3}, "sw": {"drive1/drive1Active": 0, "delay/delayActive": 1}}
    w = D.written(model, cen, {D.INPUT_GAIN})
    assert w["cont"] == {D.INPUT_GAIN: 0.7, "x": 0.3}
    assert w["sw"] == {"drive1/drive1Active": 0, "delay/delayActive": 0}
    assert w["from"]["delay/delayActive"] == "off"
    assert D.written(model, cen, {"delay/delayActive"})["sw"]["delay/delayActive"] == 1


# --- the effect merge -----------------------------------------------------------------------------------------------------------

def test_merge_effects_after_the_trim():
    dry = {"amp/gain": "0.4", "reverb/reverbActive": "false", "delay/delayActive": "false", "delay/delayTime": "300",
           "tremolo/tremoloActive": "true"}
    block = {"delay": {"delay/delayActive": "true", "delay/delayTime": "420", "delay/delayFeedback": "0.9",
                       "delay/delaySync": "1"}}
    out, changed = D.merge_effects(dry, block, {"delay": True, "reverb": False, "tremolo": False})
    assert out["amp/gain"] == "0.4" and out["delay/delayTime"] == "420" and out["delay/delaySync"] == "0"
    assert float(out["delay/delayFeedback"]) == D.FEEDBACK_MAX and out["tremolo/tremoloActive"] == "false"
    assert "amp/gain" not in changed and "tremolo/tremoloActive" in changed
    with pytest.raises(SystemExit):
        D.merge_effects(dry, {"reverb": {"reverb/reverbMix": "0.2"}}, {"reverb": True})


# --- the leak rule ---------------------------------------------------------------------------------------------------------------

def test_names_compare_across_the_sources():
    assert D.norm_session("set4/BandM_SongN_Full") == D.norm_session("bandmsongnfull")
    assert D.norm_di("set5/BandQ_SongR_Full/07_GtrDI.wav") == \
        D.norm_di("07_GtrDI.wav", session="BandQ_SongR_Full")
    assert D.norm_di("goat/item_140@45.0#amp_5") == "goat/item_140"
    assert D.norm_band("Band Q") == "bandq"


def test_leak_hits_every_kind_and_home_ground():
    pool = {"windows": [{"id": "w1", "di": "goat/item_1", "session": "goat/item_1", "band": "goatplayer2"},
                        {"id": "w2", "di": "x/31_di.wav", "session": "x", "band": "bandq"},
                        {"id": "w3", "di": "y/2_di.wav", "session": "lender", "band": "other"}],
            "backings": [{"session": "lender", "band": "lenderband"}, {"session": "z", "band": "eagles"}],
            "labels": [{"key": "L1", "cluster": "goat/item_9"}, {"key": "L2", "cluster": "goat/item_1"}]}
    songs = [{"tag": "s1", "which": "brdd-1", "di": "goat/item_1", "session": "goat/item_1", "backing": "lender",
              "label": "L1", "band": None, "player": "GOAT player2"},
             {"tag": "s2", "which": "brda-1", "di": "x/32_other.wav", "session": "x", "backing": "x", "band": None},
             {"tag": "s3", "which": "brdi-1", "band": "eagles"}]
    kinds = {(h["song"], h["kind"], h["what"]) for h in D.leak_hits(songs, pool)}
    assert ("s1", "di_file", "window") in kinds and ("s1", "session", "window") in kinds
    assert ("s1", "backing_session", "window") in kinds and ("s1", "backing_session", "backing") in kinds
    assert ("s1", "label", "label") in kinds and ("s1", "label_di", "label") in kinds
    assert ("s2", "session", "window") in kinds and ("s3", "band", "backing") in kinds
    assert not any(k[0] == "s2" and k[1] == "di_file" for k in kinds)               # another DI of the session
    assert D.leak_hits(songs, {"windows": [], "backings": [], "labels": []}) == []
    assert D.home_ground(songs, {"GOAT player2", "GOAT player1"}) == {"GOAT player2": ["s1"]}


# --- A6: the effect bar --------------------------------------------------------------------------------------------------------

def test_fx_bar_and_released_most():
    truth = {f"s{i}": i < 16 for i in range(28)}                                     # 16 on, 12 off
    calls = {t: (int(t[1:]) < 5) or t in ("s20", "s21") for t in truth}              # 5 true on, 2 false on of 12
    r = D.fx_bar(calls, truth)
    assert (r["true_on"], r["false_on"], r["truth_off"]) == (5, 2, 12) and r["bar_met"]
    calls["s22"] = True                                                               # 3 of 12 false on: 0.25
    assert not D.fx_bar(calls, truth)["bar_met"]
    assert not D.fx_bar({t: int(t[1:]) < 2 for t in truth}, truth)["bar_met"]        # 2 true on-calls: under 3
    few_off = {f"s{i}": i < 24 for i in range(28)}                                    # 4 off: not readable on the 28
    r = D.fx_bar({t: int(t[1:]) < 10 for t in few_off}, few_off)
    assert r["false_on"] == 0 and not r["readable"] and not r["bar_met"]
    few_on = {f"s{i}": i < 2 for i in range(28)}                                      # 2 on: not readable
    assert not D.fx_bar(dict(few_on), few_on)["readable"]
    edge = {f"s{i}": i < 3 for i in range(8)}                                         # 3 on, 5 off: readable
    assert D.fx_bar(dict(edge), edge)["bar_met"]
    with pytest.raises(SystemExit):
        D.fx_bar({}, truth)
    assert D.released_most({"a": True, "b": True, "c": False})
    assert not D.released_most({"a": True, "b": False})


# --- the small rules ---------------------------------------------------------------------------------------------------------------

def test_growth_disk_and_seed_rules():
    before = {"h1": {"mean": 0.01}, "h2": {"mean": 0.05}}
    after = {"h1": {"mean": 0.05, "lo90": 0.03, "hi90": 0.07}, "h2": {"mean": 0.06, "lo90": 0.0, "hi90": 0.12}}
    assert D.batch_improves(before, after) == ["h1"]
    assert D.next_batch_fits(61.0, 5.0, 3000) and not D.next_batch_fits(38.0, 5.0, 3000)
    assert D.PILOT_FITS_PER_SEED == 64 and abs(D.projected_hours(4.5) - 24.0) < 1e-9
    # C1 (the orchestrator, audit corrections 2026-12-17): like for like, minutes an example-fit x example-fits a seed
    assert D.curve_units() == 2 + 0.25 + 0.5 + 0.5
    assert D.pilot_example_fits([1000] * 8) == 1000 * 0.9 * 8 * 3.25
    ef = D.pilot_example_fits([1000] * 8)
    assert D.seeds_for(0.00179, ef) == 5 and D.like_hours(0.00179, ef) < 5                  # the audit's rate
    assert D.seeds_for(0.05, ef) == 3 and D.seeds_for(None, ef) == 5 and D.seeds_for(0.00179, None) == 5   # never 2
    assert abs(D.projected_hours_as_coded(1.4276, 3000 / 796.5) - 28.68) < 0.01           # the old projection, recorded
    assert D.tertile_edges([1, 2, 3, 4, 5, 6]) == (3, 5) and D.tertile_of(4, (3, 5)) == 1
    assert len(D.PHASE0_CELLS) == 8


def test_the_named_heads_are_full_spaces():
    from learn import full_space as F
    from learn import render_pairs as RP

    assert set(D.DRIVE_KNOBS) <= set(F.CONT) and set(D.DRIVE_SWITCHES + D.EFFECT_SWITCHES) <= set(F.SW)
    assert D.GAIN_KNOB == RP.GAIN_KNOB and D.AMPS == F.AMPS
    assert D.FREE_SYNC == {"/".join(k): v for k, v in F.FREE.items()}


# --- the declaration and its ledger row ---------------------------------------------------------------------------------------

def test_the_declaration_is_stable_and_complete():
    d = D.declaration()
    assert json.loads(json.dumps(d)) == d and d == D.declaration()
    assert set(d["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    assert set(d["amendments"]) == {f"A{i}" for i in range(1, 9)} and set(d["minor"]) == {str(i) for i in range(9, 15)}
    assert set(d["tables"]) == set(D.TABLES) and d["keys"]["this"] == D.KEY
    assert d["phase0"]["renders"] == 0 and d["phase0"]["separations"] == 0 and len(d["phase0"]["cells"]) == 8
    assert set(d["settled"]["choices"]) == {"FX_BAR", "MIN_DIFF_CARDS", "seeds_for", "DRT ship list", "label drive",
                                            "control input", "within class", "fallback"}
    assert "proposed" not in json.dumps(d).lower() and "pr-737-review" in d["settled"]["by"]
    assert d["names"]["page_db"] == "survey6" and d["names"]["read"] == "brdi-1"


def test_the_ledger_holds_the_declaration():
    doc = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    board = next(t for t in doc["tests"] if t.get("test_id") == "board")
    assert board[D.KEY] == D.declaration()
    assert {k for k in board if k.startswith(D.KEY)} - {D.KEY} <= set(D.KEYS[1:]) | {D.KEY_PILOT_AMEND, D.KEY_FREEZE_AMEND}


def test_the_ledger_holds_the_pilots_amendment_with_the_audit_corrections():
    doc = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    board = next(t for t in doc["tests"] if t.get("test_id") == "board")
    assert board[D.KEY_PILOT_AMEND] == D.pilot_amend()
    a = D.pilot_amend()
    assert a["corrections"]["by"] == "orchestrator, audit corrections 2026-12-17"
    assert set(a["corrections"]) == {"by", "C1", "C2", "C3", "C4"} and set(a["wording"]) == {f"W{i}" for i in range(1, 8)}
    assert set(a["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    assert a["fit"]["epochs"] == 100 and a["keys"]["draw"] == D.KEY_PILOT_DRAW
    assert a["read"]["cap_refit"] == 200 and a["freeze"]["holm_boot"] == 20000 and "116" in a["freeze"]["holm"]
    assert set(a["guards"]) == {"bank_outcome", "pilot_result", "freeze_waits", "refused"} and "R1" in a["review"]
    assert a["keys"]["freeze_amend"] == D.KEY_FREEZE_AMEND
    assert list(a)[0] == "amended" and "915" in a["amended"]["2026-12-17"]["lag_rule"]
    assert board[D.KEY_BANK]["sha256"] == "4ab1638bbb1ee0548b426dbfd23f7bd179417575bafcc5ea8d5f3086579d0942"


def test_the_command_line(capsys):
    D.main(["table"])
    out = capsys.readouterr().out
    assert all(f"{n}_TABLE: passes its guard" in out for n in D.TABLES)
    D.main(["declare"])
    assert json.loads(capsys.readouterr().out)[D.KEY] == D.declaration()
    D.main(["amend"])
    assert json.loads(capsys.readouterr().out)[D.KEY_PILOT_AMEND] == D.pilot_amend()


def test_the_docs_name_the_entry_and_its_tables():
    for f in ("DOCS-INDEX.md", "ROADMAP.md", "board-plan.md"):
        text = (REPO / "docs" / f).read_text()
        assert D.DIAL in text and D.KEY in text, f
    plan = (REPO / "docs" / "board-plan.md").read_text()
    for table, *_ in D.TABLES.values():
        for c in table:
            assert c["code"] in plan, c["code"]


# --- the pilot's amendment (C1-C4) and U4's pure rules -----------------------------------------------------------------------

def test_c4_folds_by_capture_keep_every_amp_version_together():
    labels = [(f"cap/{c:02d}#{a}|{a}", a, "crunch" if c % 3 else "clean") for c in range(20) for a in D.AMPS[:1 + c % 3]]
    f = D.capture_folds(labels)
    assert f == D.capture_folds(list(reversed(labels))) and set(f.values()) == {0, 1, 2, 3}
    for c in range(20):
        assert len({v for k, v in f.items() if D.capture_base(k) == f"cap/{c:02d}"}) == 1
    caps = {D.capture_base(k): v for k, v in f.items()}
    sizes = [sum(v == k for v in caps.values()) for k in range(4)]
    assert max(sizes) - min(sizes) <= 1
    assert D.capture_base("goat/item_3@5.0#amp_2|pr12") == "goat/item_3@5.0"
    assert D.wide_fold("x") == D.wide_fold("x") and 0 <= D.wide_fold("y") < 4
    assert D.example_fold({"id": "w", "centre": None}, f) == D.wide_fold("w")


def test_the_crossed_split_and_the_curve_points():
    rows = [{"id": f"e{i}", "group": D.GROUPS[i % 2], "fold": (i // 2) % 4, "window": f"w{i // 4}"} for i in range(80)]
    seen = {}
    for g, f in D.PHASE0_CELLS:
        tr, te = D.pilot_split(rows, g, f)
        by = {r["id"]: r for r in rows}
        assert all(by[i]["group"] == g and by[i]["fold"] != f for i in tr)
        assert all(by[i]["group"] != g and by[i]["fold"] == f for i in te)
        for i in te:
            seen[i] = seen.get(i, 0) + 1
    assert set(seen.values()) == {1} and len(seen) == 80
    by = {r["id"]: r for r in rows}
    ids = [r["id"] for r in rows]
    assert D.curve_subset(by, ids, "p100") == sorted(ids)
    assert len(D.curve_subset(by, ids, "p25")) == 20 and len(D.curve_subset(by, ids, "p50")) == 40
    half = D.curve_subset(by, ids, "half_windows")
    wins = {by[i]["window"] for i in half}
    assert len(wins) == 10 and all(i in half for i in ids if by[i]["window"] in wins)          # whole windows at full K
    assert D.curve_subset(by, ids, "p25", tag="a") != D.curve_subset(by, ids, "p25", tag="b")


def test_c2_capped_fits_and_c3_loudness():
    assert D.PILOT_EPOCHS == 100
    assert D.capped({"epochs": 100}) and not D.capped({"epochs": 99})
    assert D.cut_by_cap({"epochs": 100, "best_epoch": 97}) and not D.cut_by_cap({"epochs": 100, "best_epoch": 80})
    assert D.lufs_refusal(-30.0, [-31.0, -29.0]) is None
    assert D.lufs_refusal(-70.0, [-31.0, -29.0]) and D.lufs_refusal(-30.0, [-70.0, -29.0])      # at the floor
    assert D.lufs_refusal(-30.0, [-72.5, -29.0]) and D.lufs_refusal(float("nan"), [-1.0, -1.0])
    assert D.lufs_refusal(-69.9, [-69.9, -69.9]) is None
    assert D.quiet(-50.1) and not D.quiet(-50.0) and not D.quiet(None)


def _g(kind, mean, lo, hi, ships):
    g = {"kind": kind, "mean": mean, "lo90": lo, "hi90": hi, "ships": ships}
    if kind == "class":
        g["auc"] = mean
    return g


def test_dhr_read_and_the_c2_check_stop():
    off = {h: _g("switch", 0.0, -0.1, 0.1, False) for h in D.DRIVE_SWITCHES + D.EFFECT_SWITCHES}
    off.update({h: _g("cont", 0.0, -0.1, 0.1, False) for h in D.DRIVE_KNOBS})
    off[D.CLASS_HEAD] = _g("class", 0.55, 0.45, 0.6, False)
    assert D.dhr_read(off, {}, set())["code"] == "DHR-none"
    got = D.dhr_read(off, {}, {D.INPUT_GAIN})
    assert got["code"] == D.DHR_CAPPED and "cap" in got["why"] and "200" in got["then"]       # never read as none
    on = dict(off, **{D.INPUT_GAIN: _g("cont", -0.02, -0.04, -0.01, True)})
    assert D.dhr_read(on, {}, {D.INPUT_GAIN})["code"] == "DHR-drive-freeze"                   # the capped head ships
    assert D.dhr_read(on, {}, set())["then"].startswith("DRT")
    assert D.dhr_read(on, {"delay/delayActive": True}, set())["code"] == "DHR-drive-grow"
    fx = dict(on, **{"delay/delayActive": _g("switch", 0.1, 0.05, 0.2, True)})
    assert D.dhr_read(fx, {}, set())["code"] == "DHR-wide"
    assert D.dhr_read(dict(off, **{"delay/delayActive": fx["delay/delayActive"]}), {}, set())["code"] == "DHR-fx"
    # F2: a capped head that does not ship stops every state, not only 'none'
    assert D.dhr_read(on, {}, {"delay/delayActive"})["code"] == D.DHR_CAPPED                  # not drive-freeze
    fx_only = dict(off, **{"delay/delayActive": fx["delay/delayActive"]})
    assert D.dhr_read(fx_only, {}, {D.INPUT_GAIN})["code"] == D.DHR_CAPPED                    # not DHR-fx
    every = {h: dict(g, ships=True) for h, g in fx.items()}
    assert D.dhr_read(every, {}, set(every))["code"] == "DHR-wide"                            # every head ships
    assert D.capped({"epochs": 200, "cap": 200}) and not D.capped({"epochs": 150, "cap": 200})
    assert D.capped({"epochs": 100}) and D.cap_of({}) == 100


def test_the_curve_and_the_growth_step():
    up = {"p25": _g("switch", 0.01, 0, 0, False), "p50": _g("switch", 0.02, 0, 0, False),
          "p100": _g("switch", 0.03, 0, 0, False)}
    assert D.curve_rising(up) and not D.curve_rising({**up, "p100": _g("switch", 0.015, 0, 0, False)})
    assert not D.curve_rising({"p25": None, **{k: up[k] for k in ("p50", "p100")}})
    cont = {"p25": _g("cont", -0.01, 0, 0, False), "p50": _g("cont", -0.02, 0, 0, False),
            "p100": _g("cont", -0.03, 0, 0, False)}
    assert D.curve_rising(cont)                                                               # an error falling
    before = {"h": _g("cont", -0.01, -0.02, 0.0, False)}
    after = {"h": _g("cont", -0.05, -0.06, -0.04, True)}
    g = D.grow_step(before, after, free_gb=80.0, mb_per_example=2.0)
    assert g["improved"] == ["h"] and g["grow"] and g["disk_ok"]
    assert not D.grow_step(before, after, free_gb=30.0, mb_per_example=2.0)["grow"]             # the disk rule
    assert not D.grow_step(after, after, free_gb=80.0, mb_per_example=2.0)["grow"]


def test_the_net_pick():
    assert D.net_pick(["delay/delayActive"], {"one": [], "two": []})[0] == "dial-t"
    assert D.net_pick(["delay/delayActive"], {"one": [D.INPUT_GAIN], "two": []})[0] == "dial-p"
    assert D.net_pick(["parameters/inputGain"], {"one": [], "two": []})[0] == "dial-p"      # not a time-effect head
    assert D.net_pick([], {"one": [], "two": []})[0] == "dial-p"


def test_one_sided_p_agrees_with_the_interval_and_holm():
    import random as rnd

    r = rnd.Random(1)
    rows = [{"cluster": f"d{i % 20}", "label": f"L{i % 30}", "y": r.random(), "model": 0.0, "base": 0.0}
            for i in range(300)]
    for x in rows:
        x["model"] = x["y"] + r.gauss(0, 0.05)
        x["base"] = x["y"] + r.gauss(0, 0.2)
    g = D.ship_gate(D.INPUT_GAIN, rows)
    p = D.one_sided_p(rows, g, n=2000)
    assert g["ships"] and p is not None and p == 1 / 2001                                      # (k + 1) / (n + 1), never 0
    flat = [dict(x, model=x["base"]) for x in rows]
    assert D.one_sided_p(flat, D.ship_gate(D.INPUT_GAIN, flat), n=500) == 1.0               # no gain: every resample >= 0
    assert D.HOLM_BOOT == 20000 and 1 / (D.HOLM_BOOT + 1) < 0.05 / 116


def test_one_sided_p_by_cluster_sums_equals_resampling_the_rows():
    import random as rnd

    r = rnd.Random(3)
    cont = [{"cluster": f"d{i % 9}", "label": f"L{i % 13}", "y": r.random(), "model": r.random(), "base": r.random()}
            for i in range(120)]
    sw = [{"cluster": f"d{i % 9}", "label": f"L{i % 13}", "y": int(r.random() < 0.4), "p": r.random(),
           "base_call": int(r.random() < 0.5)} for i in range(120)]
    cat = [{"cluster": f"d{i % 9}", "label": f"L{i % 13}", "y": i % 3, "k": r.randrange(3), "base": 1} for i in range(120)]
    for kind, rows, stat, wrong in (
            ("cont", cont, lambda rs: D.mean(abs(x["model"] - x["y"]) - abs(x["base"] - x["y"]) for x in rs),
             lambda v: v >= 0),
            ("switch", sw, lambda rs: (lambda a, b: None if a is None or b is None else a - b)(
                D.balanced_accuracy(rs, lambda x: x["p"] > 0.5), D.balanced_accuracy(rs, lambda x: bool(x["base_call"]))),
             lambda v: v <= 0),
            ("cat", cat, lambda rs: D.mean(int(x["k"] == x["y"]) - int(x["base"] == x["y"]) for x in rs),
             lambda v: v <= 0)):
        for by in ("cluster", "label"):
            vals = D.boot_values(rows, stat, [x[by] for x in rows], 300)
            want = (sum(1 for v in vals if wrong(v)) + 1) / (len(vals) + 1)
            gate = {"kind": kind, "interval_by": by}
            assert abs(D.one_sided_p(rows, gate, n=300) - want) < 1e-12, (kind, by)


def test_holm_over_the_family_of_every_head_read():
    gates = {f"h{i}": {"ships": False} for i in range(113)}
    gates.update({"a": {"ships": True}, "b": {"ships": True}, "d": {"ships": True}, "none": None})
    h = D.holm_ship(gates, {"a": 1 / 20001, "b": 0.0005, "d": 0.04})
    assert h["family"] == 116                                                                  # the None gate is not read
    assert h["ships"] == ["a"] and h["dropped"] == ["b", "d"]                                  # 0.0005 x 115 > 0.05
    assert abs(h["adjusted"]["a"] - 116 / 20001) < 1e-15
    assert D.holm_ship({"a": {"ships": True}}, {"a": 0.04})["ships"] == ["a"]                   # a family of one
    assert D.holm_family({"x": 0.01, "y": 0.001}, 3) == {"y": 0.003, "x": 0.02}
    with pytest.raises(ValueError):
        D.holm_family({"x": 0.01, "y": 0.02}, 1)


def test_the_mic_gate_and_cen():
    rows = [{"cluster": f"d{i % 10}", "label": f"L{i}", "y": i % 3, "k": i % 3, "base": 0} for i in range(90)]
    g = D.gate_cat(rows)
    assert g["decided_better"] and abs(g["mean"] - 2 / 3) < 1e-9
    assert D.centre_cat([{"cat": {"m": 2}}, {"cat": {"m": 1}}, {"cat": {"m": 2}}, {"cat": {"m": None}}]) == {"m": 2}
    assert D.centre_cat([{"cat": {"m": 2}}, {"cat": {"m": 1}}]) == {"m": 1}                    # a tie: the smaller index
    w = D.written({"cont": {}, "sw": {}, "cat": {"m": 3}}, {"cont": {}, "sw": {}, "cat": {"m": 1}}, {"m"})
    assert w["cat"] == {"m": 3} and w["from"]["m"] == "model"
    assert "cat" not in D.written({"cont": {"x": 0.1}, "sw": {}}, {"cont": {"x": 0.2}, "sw": {}}, set())


def test_the_freeze_record():
    gates = {D.CLASS_HEAD: {"ships": True}, D.INPUT_GAIN: {"ships": True}, "delay/delayActive": {"ships": True},
             "reverb/reverbActive": {"ships": True}, "drive1/drive1Active": {"ships": False}}
    ps = {D.CLASS_HEAD: 0.0, D.INPUT_GAIN: 0.001, "delay/delayActive": 0.001, "reverb/reverbActive": 0.001,
          "drive1/drive1Active": 0.3}
    dfx = {"delay/delayActive": "DFX-ships", "reverb/reverbActive": "DFX-held", "tremolo/tremoloActive": "DFX-off-plugin"}
    drt = {"code": "DRT-transfers", "removed": [D.INPUT_GAIN], "sha256": "x"}
    rec = D.freeze_record("dial-p", [{"seed": 1, "sha256": "b"}, {"seed": 0, "sha256": "a"}], gates, ps, {"cells": {}},
                          drt=drt, dcl={"code": "DCL-research"}, dfx=dfx)
    assert rec["ship_list"] == ["delay/delayActive"] and rec["key"] == D.KEY_FREEZE and rec["drt"] == drt
    assert [s["seed"] for s in rec["states"]] == [0, 1]
    rec = D.freeze_record("dial-p", [], gates, ps, {}, dcl={"code": "DCL-ships"}, dfx=dfx)
    assert rec["ship_list"] == sorted([D.CLASS_HEAD, D.INPUT_GAIN, "delay/delayActive"])


def test_the_draw_keys_and_parts():
    assert D.part_name(0) == "pilot" and D.part_name(2) == "batch2"
    assert D.draw_key("pilot") == D.KEY_PILOT_DRAW and D.draw_key("batch1") == "phase_board_dial_batch1_draw"
    assert D.PILOT_WINDOWS * D.PILOT_K == D.PILOT_EXAMPLES and D.SMOKE_WINDOWS * D.SMOKE_K == 12


def test_the_f4_pilot_gate():
    assert D.pilot_gate("batch", "DHR-fx") is None                                             # DRT does not apply
    assert "needs DRT" in D.pilot_gate("batch", "DHR-wide")
    assert D.pilot_gate("batch", "DHR-wide", "DRT-transfers") is None
    assert D.pilot_gate("batch", "DHR-drive-grow", "DRT-plugin-first") is None
    assert "does not lead" in D.pilot_gate("batch", "DHR-drive-freeze", "DRT-transfers")
    assert "does not lead" in D.pilot_gate("batch", "DHR-none")
    assert D.pilot_gate("freeze", "DHR-drive-freeze", "DRT-na") is None
    assert "Phase 2b" in D.pilot_gate("freeze", "DHR-drive-freeze", "DRT-plugin-first")
    assert "no DRT cell" in D.pilot_gate("freeze", "DHR-wide", "made-up")
    for code in (D.DHR_CAPPED, "DHR-fault", "DHR-none"):
        assert D.pilot_gate("freeze", code, "DRT-na")


def test_the_refused_stop():
    ex = [{"id": f"e{i}", "amp": D.AMPS[i % 3], "cls": D.CLASSES[i % 2] if i % 5 else None} for i in range(300)]
    rows = {e["id"]: {"tried": []} for e in ex}
    assert D.refused_stop(ex, rows) is None
    for i in (0, 1, 2, 3, 4, 5, 6):
        rows[f"e{i}"]["refused_all"] = True                                                    # 7 of 300: 2.3%
    assert "2%" in D.refused_stop(ex, rows)
    for i in (1, 2, 3, 4, 5, 6):
        del rows[f"e{i}"]["refused_all"]
    for i in (6, 36, 66):                                                                      # 4: one cell has 3
        rows[f"e{i}"]["refused_all"] = True
    assert "one cell" in D.refused_stop(ex, rows)
    for i in (36, 66):
        del rows[f"e{i}"]["refused_all"]
    rows["e1"]["refused_all"] = rows["e2"]["refused_all"] = True                               # 4 spread out
    assert D.refused_stop(ex, rows) is None


def test_dfx_per_amp_needs_every_amp():
    songs = [f"s{i}" for i in range(12)]
    truth = {t: i < 5 for i, t in enumerate(songs)}
    e = "delay/delayActive"

    def calls(f):
        return {t: {"by_amp": {a: {"sw": {e: f(a, i)}} for a in D.AMPS}} for i, t in enumerate(songs)}
    good = calls(lambda a, i: 0.9 if i < 5 else 0.1)
    rel = {f"r{i}": {"by_amp": {a: {"sw": {e: 0.1}} for a in D.AMPS}} for i in range(4)}
    assert D.dfx_per_amp(e, good, truth, rel, {e})["code"] == "DFX-ships"
    one_bad = calls(lambda a, i: 0.9 if i < 5 or a == "pr12" else 0.1)
    got = D.dfx_per_amp(e, one_bad, truth, rel, {e})
    assert got["code"] == "DFX-off-bar" and got["disagree"]["dfx_songs"] == 7
    rel_on = {f"r{i}": {"by_amp": {a: {"sw": {e: 0.9 if a == "ac20" else 0.1}} for a in D.AMPS}} for i in range(4)}
    got = D.dfx_per_amp(e, good, truth, rel_on, {e})
    assert got["code"] == "DFX-held" and got["released_rates"]["ac20"] == 1.0
    assert D.dfx_per_amp(e, good, truth, rel, set())["code"] == "DFX-off-plugin"
