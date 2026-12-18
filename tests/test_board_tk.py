"""Tone King X groundwork, unit U0 (`learn/board_tk.py`): the control table against the manifest, the dims a step, the
start and mic rules, every outcome table with each state hitting exactly one cell, what may run and when, the leak rule,
the schemas, the signatures and the ledger row. Values and tags are made up. Standard library only (CI has no numpy)
except where a test asks for it."""

import ast
import json
import math
import pathlib
import re
import types

import pytest

from learn import board_tk as T

REPO = pathlib.Path(__file__).resolve().parents[1]
MANIFEST = json.loads((REPO / "packs" / "toneking_x" / "manifest.json").read_text())["parameters"]
LEFT, RIGHT = T.CAB_ON["left"], T.CAB_ON["right"]


def start(channel="rhythm", left="true", right="true", **more):
    return {T.CHANNEL_KEY: "true" if channel == "lead" else "false", LEFT: left, RIGHT: right,
            T.MIC_KEYS["left"]: "3", T.MIC_KEYS["right"]: "9", **more}


def names(dims):
    return [f"{d['module']}/{d['key']}" for d in dims]


def test_the_module_imports_only_the_standard_library_at_module_level():
    mods = set()
    for node in ast.parse((REPO / "learn" / "board_tk.py").read_text()).body:
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module.split(".")[0])
    assert mods <= {"__future__", "argparse", "ast", "hashlib", "inspect", "itertools", "json", "math", "pathlib", "sys"}


# --- the control table ----------------------------------------------------------------------------------------------------

def test_each_of_the_111_manifest_keys_is_in_exactly_one_place():
    assert len(MANIFEST) == T.N_CONTROLS == 111
    for key in MANIFEST:
        assert sum(key in g[2] for g in T.GROUPS) == 1, key
        assert T.place_of(key) in T.PLACES
    assert T.control_problems(MANIFEST) == []
    assert {p: len(T.keys_of(p)) for p in T.PLACES} == {T.STEP1: 44, T.STEP2: 9, T.HELD: 44, T.NEVER: 14}


def test_a_broken_table_is_caught(monkeypatch):
    assert T.control_problems(list(MANIFEST) + ["x/new"]) == ["x/new is in no place"]
    monkeypatch.setattr(T, "GROUPS", T.GROUPS + (("again", T.HELD, (T.OUTPUT,), "", "", ""),))
    assert T.control_problems(MANIFEST) == [f"{T.OUTPUT} is in two places", "again: no rule"]


def test_every_held_key_has_a_rule_a_route_and_a_blocker():
    assert all(rule and route and blocker for _, _, _, rule, route, blocker in T.GROUPS)


def test_the_unwritable_keys_are_never_set():
    unwritable = {k for k, v in MANIFEST.items() if v.get("writable") is False or v["kind"] in ("string", "path")}
    assert unwritable == set(T.keys_of(T.NEVER))


@pytest.mark.parametrize("key", T.SEARCHED)
def test_each_searched_dim_fits_the_manifest(key):
    d, m = T.spec(key), MANIFEST[key]
    kinds = {"cont": ("rotation", "fraction", "metered"), "log": ("metered",), "switch": ("switch",), "cat": ("enum",)}
    assert m["kind"] in kinds[d["kind"]]
    if m["kind"] == "metered":
        assert m["min"] <= d["lo"] < d["hi"] <= m["max"]
    elif d["kind"] == "cont":
        assert (d["lo"], d["hi"]) == (0.0, 1.0)
    if key == "ampParameters/ampAttenuation":
        assert d["values"] == list(m["members"])


def test_step_1_has_41_dims_on_rhythm_and_40_on_lead():
    for ch, other in (("rhythm", "lead"), ("lead", "rhythm")):
        got = names(T.space("1", start(ch)))
        assert len(got) == len(set(got)) == T.STEP1_DIMS[ch]
        assert set(T.CHANNEL_KNOBS[ch]) <= set(got) and not set(T.CHANNEL_KNOBS[other]) & set(got)
        assert all(T.place_of(k) == T.STEP1 for k in got)
        assert len(T.space("1", start(ch, left="false"))) == T.STEP1_DIMS[ch] - 2
    both = set(names(T.space("1", start("rhythm")))) | set(names(T.space("1", start("lead"))))
    assert both == set(T.keys_of(T.STEP1)) and T.STEP1_DIMS == {"rhythm": 41, "lead": 40}


def test_step_1_is_in_morgans_order():
    pytest.importorskip("numpy")
    from learn import full_controls as F

    def family(k):
        for fam, word in (("gain", "inputGain"), ("cab", "cabParameters"), ("eq", "EQ"), ("gate", "gate"),
                          ("speed", "compressorRelease"), ("speed", "compressorSpeed"), ("comp", "compressor"),
                          ("drive1", "drive1"), ("drive2", "drive2")):
            if word in k:
                return fam
        return "amp"
    mine = [family(k) for k in names(T.space("1", start()))]
    morgan = [family(d.name) for d in F.c1a_space("ac20", {})]

    def runs(xs):
        return [x for i, x in enumerate(xs) if i == 0 or xs[i - 1] != x]
    assert runs(mine) == runs(morgan)
    assert [k.replace("toneKing", "") for k in names(T.space("1", start())) if "EQ" in k] == [
        d.name.replace("ac20", "") for d in F.c1a_space("ac20", {}) if "EQ" in d.name]


def test_step_2_follows_the_cabs():
    two = names(T.space("2A", start()))
    assert len(two) == 7 and set(two) == set(T.group_keys("left cab and rooms")) | {T.PHASE}
    assert names(T.space("2A", start(right="false"))) == list(T.ROOMS["left"])
    lists = {"left": ["0", "1"], "right": ["2"]}
    b = T.space("2B", start(), lists)
    assert [d["values"] for d in b[:2]] == [["0", "1", "3"], ["2", "9"]] and names(b[2:]) == list(T.EQ_KEYS)
    assert names(T.space("2B", start(left="false"), lists))[0] == T.MIC_KEYS["right"]
    with pytest.raises(ValueError):
        T.space("3", start())


def test_the_eq_is_the_only_family_searched_twice():
    lists = {"left": ["0"], "right": ["2"]}
    one, two = names(T.space("1", start())), names(T.space("2A", start())) + names(T.space("2B", start(), lists))
    assert set(one) & set(two) == set(T.EQ_KEYS)


def test_a_dropped_key_leaves_every_step():
    k = T.EQ_KEYS[0]
    for step in ("1", "2B"):
        assert k not in names(T.space(step, start(), {"left": [], "right": []}, dropped=[k]))


def test_a_spec_is_the_searches_own_dim():
    pytest.importorskip("numpy")
    from learn import scratch_search as SS

    for d in T.space("1", start()):
        assert SS.dim_spec(SS.dim_of(d)) == d


def test_the_trim_back_reads_the_same_fixed_keys_and_filter_ends():
    from learn import board_tame as BT

    fixed = {k for k in T.SEARCHED if BT.product_fixed(k)}
    assert fixed == set(T.GATE)
    hpf, lpf = (T.spec(k) for k in T.EQ_KEYS[9:])
    assert BT.range_end(hpf, "20") is None and BT.range_end(lpf, "20000") is None and BT.range_end(hpf, "500") == "hi"


def test_what_can_sound():
    s = start(**{T.COMP[0]: "false", T.ROOMS["left"][0]: "true"})
    assert not T.sounds(T.COMP[1], s) and T.sounds(T.COMP[0], s) and T.sounds(T.ROOMS["left"][1], s)
    assert T.sounds(T.BYPASS, s) and not T.sounds(T.CHANNEL_KNOBS["lead"][0], s)
    assert T.sounds(T.PHASE, s) and not T.sounds(T.PHASE, start(left="false"))
    assert set(T.SOUNDS_WHEN) <= set(T.SEARCHED)


def test_the_dry_form_and_research_block():
    assert all(T.place_of(k) == T.HELD for k in list(T.DRY_OFF) + list(T.BLOCK_KEYS))
    assert len(T.BLOCK_KEYS) == len(set(T.BLOCK_KEYS)) == 28
    assert set(T.DRY_OFF) - set(T.BLOCK_KEYS) == {"wahParameters/sectionActive", "parameters/transpose"}
    assert set(T.SECTION_MEMBERS) == set(T.group_keys("sections"))
    assert set(T.SECTION_MEMBERS["preFXParameters/sectionActive"]) == {
        "compressor/compressorActive", "drive1/drive1Active", "drive2/drive2Active"}


# --- the start rules ----------------------------------------------------------------------------------------------------------

def test_the_mic_short_list():
    def p(mic, on="true"):
        return {T.CAB_ON["left"]: on, T.MIC_KEYS["left"]: mic}
    files = [p("5")] * 3 + [p("11")] * 2 + [p("2")] * 2 + [p("7"), p("6"), p(T.CUSTOM_IR)] + [p("9", "false")] * 9
    assert T.mic_short_list(files, "left") == ["5", "2", "11", "6"]          # ties to the lower index; off cabs out
    assert T.mic_values(["5", "2", "11", "6"], "14") == ("2", "5", "6", "11", "14")
    assert T.mic_values(["5", T.CUSTOM_IR], "5") == ("5",)
    with pytest.raises(ValueError):
        T.mic_values(["5"], T.CUSTOM_IR)


def test_the_eq_start_rule():
    bent = {k: "3" for k in T.EQ_KEYS}
    off = T.eq_start({**bent, T.EQ_SWITCH: "false", "a/b": "1"})
    assert {k: off[k] for k in T.EQ_KEYS} == T.EQ_NEUTRAL and off[T.EQ_SWITCH] == "true" and off["a/b"] == "1"
    assert T.eq_start({**bent, T.EQ_SWITCH: "true"}) == {**bent, T.EQ_SWITCH: "true"}


def test_the_eq_start_is_morgans():
    pytest.importorskip("numpy")
    from learn import knob_ceiling as K

    assert set(T.EQ_NEUTRAL.values()) == set(K.EQ_NEUTRAL.values())


def test_the_lead_start_is_the_measured_pick():
    choice = json.loads((REPO / T.CHOICE_FILE).read_text())
    for cls in T.CLASSES:
        assert T.start_name(cls, "rhythm") == choice["presets"][cls]
        assert T.start_name(cls, "lead") == choice["per_channel"][f"{cls}|Lead Channel"] != T.start_name(cls, "rhythm")
    bad = {"presets": {"clean": "a"}, "per_channel": {"clean|Rhythm Channel": "b"}}
    with pytest.raises(SystemExit):
        T.start_name("clean", "rhythm", bad)


# --- the tables: ordered, complete, one cell a state ------------------------------------------------------------------------------

def test_every_table_passes_its_guard():
    assert T.table_report() == {k: [] for k in T.TABLES}
    assert set(T.TABLES) == {"TKR", "TKS", "BRDTK", "TKC", "CH"}


def test_the_guard_catches_a_gap_a_dead_cell_and_a_switch():
    assert T.guard(T.TKR_TABLE[:3], T.tkr_states())                               # no catch-all
    assert "TKR-carry is never reached" in T.guard(T.TKR_TABLE, [{"fault": True, "key_stop": False, "carry": True}])
    moved = T.TKR_TABLE[:-1] + (dict(T.TKR_TABLE[-1], product="switched"),)
    assert T.guard(moved, T.tkr_states()) == ["TKR-ok changes the product"]
    assert "a code twice" in T.guard(T.CH_TABLE[:1] + T.CH_TABLE, T.ch_states())


def test_no_cell_switches_the_product():
    cells = [c for t, _ in T.TABLES.values() for c in t]
    assert all(c["product"] == T.UNCHANGED for c in cells)
    assert not [c["code"] for c in cells if re.search(r"product (switches|changes)", c["then"])]
    assert {c["best"] for c in T.BRDTK_TABLE} == {T.NOW, T.TAME}


# Each table's order written out again by hand: the code must agree with it on every state.
EXPECTED = {
    "TKR": lambda s: ("TKR-fault" if s["fault"] else "TKR-key-stop" if s["key_stop"] else "TKR-carry" if s["carry"]
                      else "TKR-ok"),
    "TKS": lambda s: ("TKS-fault" if s["fault"] else "TKS-works" if s["works"] else "TKS-flat" if s["flat"]
                      else "TKS-open"),
    "BRDTK": lambda s: ("BRDTK-thin" if s["thin"] else "BRDTK-void" if not s["read"] else
                        {"heard above": "BRDTK-above", "heard below": "BRDTK-below"}.get(
                            s["reading"], "BRDTK-level-newer" if s["share_ge_half"] else "BRDTK-level-keep")),
    "TKC": lambda s: ("TKC-thin" if s["thin"] else "TKC-none" if s["none"] else "TKC-open" if s["open"]
                      else "TKC-labels"),
    "CH": lambda s: "CH-pays" if s["below"] else "CH-small" if s["small"] else "CH-open",
}


@pytest.mark.parametrize("name", sorted(T.TABLES))
def test_every_state_hits_exactly_one_cell(name):
    table, states = T.TABLES[name]
    got = [T.code_of(s, table) for s in states()]
    assert got == [EXPECTED[name](s) for s in states()]
    assert set(got) == {c["code"] for c in table}


def test_undecided_has_its_own_cell():
    codes = {c["code"] for t, _ in T.TABLES.values() for c in t}
    assert {"TKS-open", "BRDTK-level-newer", "BRDTK-level-keep", "TKC-open", "CH-open"} <= codes


def a1(**over):
    rec = {"failures": [], "latency": 60, "fresh": [{"state": s, "ln": 0.0} for s in T.TKR_STATES],
           "reuse": [{"state": s, "ln": 0.004} for s in T.TKR_STATES],
           "keys": [{"key": k, "moved": True, "ln": 0.1} for k in T.SEARCHED]}
    return {**rec, **over}


def tkr(rec):
    return T.code_of(T.tkr_state(rec), T.TKR_TABLE)


def test_tkr_from_a_record():
    assert tkr(a1()) == "TKR-ok"
    assert tkr(a1(failures=["silence"])) == "TKR-fault" == tkr(a1(failures=["a crash"], fresh=[], reuse=[], keys=[]))
    fresh = a1()["fresh"]
    assert tkr(a1(fresh=fresh[:2] + [{"state": T.TKR_STATES[2], "ln": -0.0051}])) == "TKR-fault"
    assert tkr(a1(fresh=fresh[:2] + [{"state": T.TKR_STATES[2], "ln": 0.005}])) == "TKR-ok"      # not bit-exact, inside
    carry = [{"state": s, "ln": 0.006} for s in T.TKR_STATES]
    assert tkr(a1(reuse=carry)) == "TKR-carry"
    stuck = [{"key": k, "moved": k != T.KEY_STOP_KEYS[0], "ln": 0.1} for k in T.SEARCHED]
    assert tkr(a1(reuse=carry, keys=stuck)) == "TKR-key-stop"                                     # the order decides
    with pytest.raises(SystemExit):
        tkr(a1(keys=a1()["keys"][1:]))
    with pytest.raises(SystemExit):
        tkr(a1(reuse=carry[:2]))


def test_the_key_stop_keys_are_input_gain_the_channel_knobs_and_the_drives():
    assert len(T.KEY_STOP_KEYS) == len(set(T.KEY_STOP_KEYS)) == 17 and set(T.KEY_STOP_KEYS) <= set(T.SEARCHED)


def test_the_render_configuration():
    keys = [{"key": k, "moved": True, "ln": 0.005 if k == "ampParameters/ampAttenuation" else 0.1} for k in T.SEARCHED]
    assert T.render_config(a1(keys=keys)) == {"code": "TKR-ok", "mode": "reuse", "latency": 60,
                                              "dropped": ["ampParameters/ampAttenuation"]}
    assert T.render_config(a1(reuse=[{"state": s, "ln": float("nan")} for s in T.TKR_STATES]))["mode"] == "fresh"
    with pytest.raises(SystemExit):
        T.render_config(a1(failures=["crash"]))


def units(*ds):
    return [{"unit": f"u{i}", "cls": c, "d": d} for i, (c, d) in enumerate(ds)]


@pytest.mark.parametrize("ds,code", [
    ([("clean", -0.2), ("crunch", -0.051)], "TKS-works"),
    ([("clean", 0.05), ("crunch", -0.05)], "TKS-flat"),
    ([("clean", -0.2), ("crunch", 0.0)], "TKS-open"),
    ([("clean", -0.2), ("crunch", 0.06)], "TKS-open"),
    ([("clean", 0.06), ("crunch", 0.0)], "TKS-open"),
    ([("clean", -0.2), ("crunch", float("inf"))], "TKS-fault"),
    ([("clean", -0.2), ("crunch", None)], "TKS-fault"),
    ([("clean", -0.2), ("crunch", 0.0), ("crunch", -0.3)], "TKS-works"),                      # the re-read
    ([("clean", -0.2), ("crunch", 0.0), ("crunch", 0.0)], "TKS-open"),
    ([("clean", 0.0), ("crunch", 0.0), ("crunch", 0.0)], "TKS-open"),                         # flat is not read twice
    ([("clean", -0.2), ("crunch", 0.06), ("crunch", -0.3)], "TKS-open"),
])
def test_tks_from_the_units(ds, code):
    assert T.code_of(T.tks_state(units(*ds)), T.TKS_TABLE) == code


def test_tks_a_route_fault_and_the_lagging_class():
    assert T.code_of(T.tks_state(units(("clean", -0.2), ("crunch", -0.2)), fault=True), T.TKS_TABLE) == "TKS-fault"
    assert T.tks_lagging(units(("clean", -0.2), ("crunch", 0.0))) == "crunch"
    assert T.tks_lagging(units(("clean", 0.1), ("crunch", 0.0))) == "clean"
    with pytest.raises(SystemExit):
        T.tks_state(units(("clean", -0.2), ("clean", -0.2)))


def brdtk(n_cards, answered, reading="not known by ear", share=0.5):
    return T.code_of(T.brdtk_state(n_cards, answered, {"reading": reading, "share": share}), T.BRDTK_TABLE)


def test_brdtk_from_a_page():
    assert brdtk(5, 5, "heard above", 1.0) == "BRDTK-thin" and brdtk(0, 0) == "BRDTK-thin"
    assert brdtk(11, 9) == "BRDTK-void" and brdtk(11, 10) == "BRDTK-level-newer"
    assert brdtk(11, 11, "heard above", 0.82) == "BRDTK-above" and brdtk(11, 11, "heard below", 0.18) == "BRDTK-below"
    assert brdtk(11, 11, share=0.49) == "BRDTK-level-keep"


def test_a_read_page_always_has_six_answered_cards():
    from learn import board as B

    assert all(B.min_read(n) >= T.MIN_CARDS for n in range(T.MIN_CARDS, T.N_SONGS + 1))


def test_the_reading_rule_is_brdis_and_nine_of_eleven_is_heard_above():
    from learn import board_dial as D

    assert T.MIN_CARDS == D.MIN_DIFF_CARDS and T.N_SONGS == D.RELEASED_N

    def code(wins):
        row = T.brdtk_share([(f"s{i}", 1.0 if i < wins else 0.0) for i in range(11)])
        return T.code_of(T.brdtk_state(11, 11, row), T.BRDTK_TABLE)
    assert [code(w) for w in (2, 3, 5, 6, 8, 9)] == ["BRDTK-below", "BRDTK-level-keep", "BRDTK-level-keep",
                                                     "BRDTK-level-newer", "BRDTK-level-newer", "BRDTK-above"]
    assert T.POWER["wins_needed"] == 9


def test_the_power_figures():
    pytest.importorskip("numpy")
    from learn import board as B

    for share, p in T.POWER["by_true_share"].items():
        assert abs(B.power(T.POWER["cards"], float(share), T.POWER["ties"]) - p) <= B.POWER_TOL


def fits(lo, hi, usable=30, rhythm=15, lead=15):
    return {"drawn": 30, "usable": usable, "cells": {"rhythm": rhythm, "lead": lead}, "lo90": lo, "hi90": hi}


@pytest.mark.parametrize("row,code", [
    (fits(-0.3, -0.1), "TKC-labels"), (fits(-0.3, -0.1, usable=23), "TKC-thin"), (fits(0.01, 0.2), "TKC-none"),
    (fits(-0.04, 0.05), "TKC-none"), (fits(-0.04, -0.01), "TKC-none"), (fits(-0.3, 0.1), "TKC-open"),
    (fits(None, None), "TKC-open"), (fits(-0.3, -0.1, usable=29, lead=14), "TKC-open"),
    (fits(-0.3, -0.1, usable=24), "TKC-labels"),
])
def test_tkc_takes_the_first_cell_any_class_hits(row, code):
    good = fits(-0.3, -0.1)
    assert T.code_of(T.tkc_class(row), T.TKC_TABLE) == code
    for rows in ({"clean": row, "crunch": good}, {"clean": good, "crunch": row}):
        assert T.code_of(T.tkc_pool(rows), T.TKC_TABLE) == code


def test_the_channel_cell():
    def code(lo, hi):
        return T.code_of(T.ch_state(lo, hi), T.CH_TABLE)
    assert code(-0.2, -0.01) == "CH-pays" and code(-0.04, -0.01) == "CH-pays"
    assert code(-0.05, 0.05) == "CH-small" and code(0.01, 0.2) == "CH-small"
    assert code(-0.2, 0.1) == "CH-open" and code(None, None) == "CH-open" and code(-math.inf, -0.1) == "CH-open"


def test_the_fit_budget():
    assert T.fit_budget({50: 0.05, 100: 0.09, 200: 0.1}) == 100
    assert T.fit_budget({50: 0.05, 100: 0.08, 200: 0.1}) == 200 and T.fit_budget({50: 0, 100: 0, 200: 0}) == 200


# --- what may run -----------------------------------------------------------------------------------------------------------------

def test_phase_b_waits_for_the_users_yes_and_phase_c_for_brdi_1_and_the_user():
    e = {T.KEY: T.declaration()}
    assert "does not hold this" in T.phase_refusal("C0", {}) and "does not hold this" in T.phase_refusal(
        "C0", {T.KEY: {**T.declaration(), "renders": 1}})
    assert T.phase_refusal("C0", e) is None and T.KEY_RECIPE in T.phase_refusal("A1", e)
    e[T.KEY_RECIPE] = {"sha256": "r"}
    assert T.phase_refusal("A1", e) is None and T.KEY_FIT_DRAW in T.phase_refusal("A2", e)
    e[T.KEY_FIT_DRAW] = {"sha256": "d"}
    assert T.phase_refusal("A2", e) is None and "TKS-works" in T.phase_refusal("B", e)
    e[T.KEY_CHECK] = {"tkr": "TKR-ok", "tks": "TKS-works"}
    assert "proposed" in T.phase_refusal("B", e) and "brdi-1" in T.phase_refusal("C", e)
    e[T.KEY_B_GO] = {"go": False}
    assert "proposed" in T.phase_refusal("B", e)
    e[T.KEY_B_GO] = {"go": True}
    assert T.phase_refusal("B", e) is None and "brdi-1" in T.phase_refusal("C", e)
    e[T.KEY_BRDI_OUT] = {"code": "x"}
    assert "held" in T.phase_refusal("C", e)
    e[T.KEY_C_GO] = {"go": True}
    assert T.phase_refusal("C", e) is None
    e[T.KEY_CHECK]["tkr"] = "TKR-carry"                                          # back to the user with the rate first
    assert "measured rate" in T.phase_refusal("B", e) and "measured rate" in T.phase_refusal("C", e)
    e[T.KEY_B_GO]["rate_seen"] = True
    assert T.phase_refusal("B", e) is None


def test_brdi_1s_outcome_key_is_its_own():
    from learn import board_dial as D

    assert T.KEY_BRDI_OUT == D.KEY_READ_OUT


def song(which, i, **more):
    return {"tag": f"{which}-{i}", "which": which, "di": None, "session": None, "backing": None, "label": None,
            "band": None, **more}


def test_the_leak_rule():
    songs = [song(w, i) for w, n in T.LEAK_SETS.items() for i in range(n)] + [song("effects-28", 0, di="x/1.wav")]
    units_ = [{"unit": "u1", "label": "L1", "di": "x/1.wav", "session": "x", "band": "b"},
              {"unit": "u2", "label": "L2", "di": "y/1.wav", "session": "y", "band": "c"}]
    assert T.leak_table(songs, units_) == []                                     # the 28 effect songs are not protected here
    songs[0].update(di="x/1.wav"), songs[20].update(label="L2"), songs[40].update(band="c")
    assert {(h["kind"], h["pool"]) for h in T.leak_table(songs, units_)} == {
        ("di_file", "u1"), ("label_di", "L1"), ("label", "L2"), ("band", "u2")}
    with pytest.raises(SystemExit):
        T.leak_table(songs[1:], units_)


def test_the_prompt_changes_exactly_four_places():
    src = (REPO / "learn" / "real_song_exam.py").read_text()
    exam = next(ast.literal_eval(n.value) for n in ast.parse(src).body if isinstance(n, ast.Assign)
                and getattr(n.targets[0], "id", None) == "PROMPT")
    got = T.prompt_template(exam)
    changed = [(a, b) for a, b in zip(exam.splitlines(), got.splitlines()) if a != b]
    assert len(changed) == len(T.PROMPT_CHANGES) == 4 and len(exam.splitlines()) == len(got.splitlines())
    assert not re.search(r"morgan|\bamp\b|pr12|sw50r|ac20", got, re.I)
    with pytest.raises(SystemExit):
        T.prompt_template(got)


# --- paths, schemas, signatures ------------------------------------------------------------------------------------------------------

def test_every_file_is_under_board_tk(tmp_path):
    for name in T.FILES:
        p = T.path_of(name, tmp_path, tag="t", unit="set/u", channel="lead")
        assert tmp_path / "board-tk" in p.parents
    assert T.path_of("fit", tmp_path, unit="set/u", channel="lead").name == "set__u__lead.json"


def test_the_schemas():
    assert len({sid for sid, _ in T.SCHEMAS.values()}) == len(T.SCHEMAS)
    assert {"tkr", "a1", "a2"} & set(T.SCHEMAS) == {"a1", "a2"}
    rec = {"schema": "tk-centres-1", "cells": {}, "fits_sha256": {}, "more": 1}
    assert T.record_problems("centres", rec) == []
    assert T.record_problems("centres", {"schema": "x", "cells": {}}) == ["schema 'x', not 'tk-centres-1'", "no fits_sha256"]


def test_a_presets_identity_ignores_order():
    assert T.settings_sha({"a/b": "1", "c/d": "2"}) == T.settings_sha({"c/d": "2", "a/b": "1"}) != T.settings_sha({"a/b": "1"})


def test_every_signature_parses_and_every_unit_has_one_module():
    assert set(T.UNITS) == {"U1", "U2", "U3", "U4", "U5"} and set(T.UNITS.values()) == set(T.SIGNATURES)
    for sigs in T.SIGNATURES.values():
        for s, what in sigs.items():
            ast.parse("def " + s.replace(".", "_", 1) + ": pass" if s.split("(")[0].count(".") else f"def {s}: pass")
            assert what
        assert "main(argv=None)" in sigs


def test_a_module_is_held_to_its_signatures(monkeypatch):
    monkeypatch.setitem(T.SIGNATURES, "fake_unit", {
        "run(data=None, shard=(0, 1), log=print)": "x", "Box.render(self, di32)": "x"})
    src = "class Box:\n def render(self, di32): pass\ndef run(data=None, shard=(0, 1), log=print, extra=1): pass\n"

    def module(text):
        m = types.ModuleType("learn.fake_unit")
        exec(text, m.__dict__)
        return m
    assert T.signature_problems(module(src)) == []
    assert T.signature_problems(module(src.replace("shard=(0, 1)", "shard=(0, 2)")))
    assert T.signature_problems(module(src.replace("extra=1", "*, extra")))
    assert T.signature_problems(module("class Box: pass\ndef run(data=None, shard=(0, 1), log=print): pass\n")) == [
        "no Box.render"]


def test_the_stub_renderer():
    np = pytest.importorskip("numpy")
    r = T.StubRenderer()
    x, y = {("a", "b"): "1"}, {("a", "b"): "2"}
    di = np.ones(8, np.float32)
    assert (r.render(di, T.SELECT, x) == r.render(di, T.SELECT, x)).all() and r.render(di, 0, y)[0] != r.render(di, 0, x)[0]
    assert r.renders == 4 and r.calls[0] == x
    r.close()
    with pytest.raises(RuntimeError):
        r.render(di, 0, x)


# --- the shared constants, the declaration, the ledger, the docs ---------------------------------------------------------------------------

def test_the_constants_are_the_shared_codes():
    pytest.importorskip("numpy")
    from learn import board_tame as BT
    from learn import full_controls_c1b as C
    from learn import phase2_set3 as P
    from learn import product_rebuild as PR
    from learn import scratch_search as SS

    assert T.BUDGETS == {"step1": SS.BUDGET, "rooms": C.BUDGET_ROOMS, "mics_eq": C.BUDGET_MICS_EQ}
    assert (T.TRIM_EPS, T.SEARCH_TOL, T.MORGAN_LATENCY) == (BT.EPS, SS.START_TOL, P.LATENCY)
    assert T.LEVELLING == PR.LEVELLING and T.OUTPUT == PR.OUTPUT


def test_the_declaration():
    d = T.declaration()
    assert d == T.declaration() == json.loads(json.dumps(d)) and d["renders"] == 0
    assert set(d["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    assert "PROPOSED" in d["entries"][T.TAME] and "PROPOSED" in d["phases"]["B"]["when"]
    assert "HELD" in d["phases"]["C"]["when"] and T.KEY_BRDI_OUT in d["phases"]["C"]["when"]
    assert set(d["tables"]) == set(T.TABLES) and d["keys"]["in_order"] == list(T.KEYS[1:])
    assert d["fits"]["fits"] == 60


def test_nothing_private_is_declared():
    text = json.dumps(T.declaration()) + (REPO / "learn" / "board_tk.py").read_text() + "\n".join(T.lines())
    assert not re.search(r"/Users/|Downloads|\.(wav|flac|mp3|m4a)\b", text)


def test_the_ledger_holds_the_declaration():
    doc = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    board = next(t for t in doc["tests"] if t.get("test_id") == "board")
    assert board[T.KEY] == T.declaration()
    assert {k for k in board if k.startswith(T.KEY)} <= set(T.KEYS) | {T.KEY_B_GO, T.KEY_C_GO}


def test_the_coverage_rows_are_in_the_docs():
    doc = (REPO / "docs" / "full-controls-plan.md").read_text()
    rows = T.coverage_rows()
    assert len(rows) == 2 + T.N_CONTROLS and "\n".join(rows) in doc


def test_the_table_command_prints_everything(capsys):
    T.main(["table"])
    out = capsys.readouterr().out
    for k in list(MANIFEST) + [c["code"] for t, _ in T.TABLES.values() for c in t] + list(T.KEYS) + list(T.SCHEMAS):
        assert k in out, k
    assert all(s in out for sigs in T.SIGNATURES.values() for s in sigs) and "passes its guard" in out
    T.main(["declare"])
    assert json.loads(capsys.readouterr().out) == {T.KEY: T.declaration()}
