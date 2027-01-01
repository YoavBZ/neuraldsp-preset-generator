"""Tone King X groundwork, unit U0 (`learn/board_tk.py`): the control table against the manifest, the dims a step, the
start and mic rules, every outcome table with each state hitting exactly one cell, what may run and when, the leak rule,
the schemas, the signatures and the ledger row. Values and tags are made up. Standard library only (CI has no numpy)
except where a test asks for it."""

import ast
import importlib.util
import itertools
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
    assert mods <= {"__future__", "argparse", "ast", "hashlib", "importlib", "inspect", "itertools", "json", "math", "pathlib", "sys",
                    "textwrap", "types"}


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
        off = names(T.space("1", start(ch, left="false")))                       # the left pair, and the switch that would end all sound
        assert len(off) == T.STEP1_DIMS[ch] - 3 and set(got) - set(off) == {*T.CAB_PLACE["left"], RIGHT}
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


def test_step_2a_is_in_morgans_order():
    pytest.importorskip("numpy")
    from learn import full_controls_c1b as C

    for right in ("true", "false"):
        s = start(right=right)
        morgan = [d.name for d in C.rooms_dims(T.to_x(s))]
        assert names(T.space("2A", s)) == morgan and len(morgan) == (7 if right == "true" else 2)


def test_step_2a_is_in_its_declared_order():                                     # the same, where numpy is missing
    assert names(T.space("2A", start())) == [
        f"cabParameters/{k}" for k in ("leftCabActive", "leftCabMicLevel", "leftRoomActive", "leftRoomMicLevel",
                                       "rightRoomActive", "rightRoomMicLevel", "rightCabPhase")]


def test_the_ranges_no_manifest_row_holds():
    assert T.SPEC["parameters/inputGain"][:3] == ("cont", -24.0, 12.0)
    assert T.SPEC[T.GATE[1]][:3] == ("cont", -96.0, 0.0)


def test_the_metered_ranges_are_every_controls():
    from learn import every_control as E

    for key in ("parameters/inputGain", T.GATE[1]):
        assert T.SPEC[key][:3] == E.TK_DIMS[key.split("/")[1]]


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


@pytest.mark.parametrize("left,right", itertools.product(("true", "false"), repeat=2))
def test_no_step_can_reach_both_cabs_off(left, right):
    """BOTH_OFF_RULE: from each start that is not refused, over every setting of the cab switches a step can move."""
    def reach(s, step):
        moved = [k for k in names(T.space(step, s, {"left": [], "right": []})) if k in (LEFT, RIGHT)]
        return [{**s, **dict(zip(moved, v))} for v in itertools.product(("true", "false"), repeat=len(moved))]
    s = start(left=left, right=right, **{T.MIC_KEYS["left"]: "3"})
    assert T.both_cabs_off(s) == (left == right == "false")
    assert (T.start_refusal(T.stub_settings(**{LEFT: left, RIGHT: right})) == "both_cabs_off") == T.both_cabs_off(s)
    if T.both_cabs_off(s):
        return
    one = reach(s, "1")
    two = [y for x in one for y in reach(x, "2A")]
    # step 1 may turn the right cab off only with the left on; step 2A may turn the left off only with the right on
    assert one and two and not any(T.both_cabs_off(x) for x in one + two + [y for x in two for y in reach(x, "2B")])


def test_the_trim_back_can_ask_for_both_cabs_off_and_lives_with_the_worst_value():
    """Why the guard stands before every render: start left on, right off; answer left off, right on. `trim_back`, as it is, asks for
    both off; given the worst value and no level there, it finishes and never returns it."""
    pytest.importorskip("numpy")
    from learn import board_tame as BT

    s = T.sound_form(T.dry(T.stub_settings(**{RIGHT: "false"}))[0], N)
    answer, asked = {**s, LEFT: "false", RIGHT: "true", T.EQ_BANDS[0]: "6"}, []

    def evaluate(x):
        asked.append(T.both_cabs_off(x))
        if asked[-1]:
            return {"value": math.inf, "peak_dbfs": None, "lufs": -math.inf}
        return {"value": 1.0 + 0.001 * T.is_on(x, LEFT), "peak_dbfs": -3.0, "lufs": -20.0}
    specs = T.space("1", s) + T.space("2A", {**s, RIGHT: "true"})
    for level in (None, {"w_model": 0.0, "lo": -24.0, "hi": 24.0, "tol": 1.0}):
        asked.clear()
        got = BT.trim_back(answer, s, specs, {}, evaluate, T.TRIM_EPS, None, level, lambda x: T.canon(x, N))
        assert any(asked) and not T.both_cabs_off(got["result"]) and math.isfinite(got["loss"])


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


SWITCH_OF = {                                                                    # written out again by hand
    **{f"compressor/compressor{k}": ("compressor/compressorActive",) for k in ("Compression", "Volume", "Blend", "Speed")},
    **{f"drive{n}/drive{n}{k}": (f"drive{n}/drive{n}Active",) for n in (1, 2) for k in ("Drive", "Level", "Bass", "Treble")},
    "parameters/gateThreshold": ("parameters/gateActive",),
    **{f"cabParameters/{s}{k}": (f"cabParameters/{s}CabActive",) for s in ("left", "right")
       for k in ("CabPosition", "CabDistance", "CabMicLevel", "MicType", "RoomActive")},
    **{f"cabParameters/{s}RoomMicLevel": (f"cabParameters/{s}CabActive", f"cabParameters/{s}RoomActive")
       for s in ("left", "right")},
    "cabParameters/rightCabPhase": ("cabParameters/leftCabActive", "cabParameters/rightCabActive"),
}


@pytest.mark.parametrize("key", T.SEARCHED)
def test_each_control_sounds_exactly_with_its_own_switches(key):
    channel = next((c for c in T.CHANNELS if key in T.CHANNEL_KNOBS[c]), "rhythm")
    switches = {k for k in T.SEARCHED if T.SPEC[k][0] == "switch"} - {key}
    on = {**T.stub_settings(channel), **{k: "true" for k in switches}}
    assert T.sounds(key, on)
    assert {k for k in switches if not T.sounds(key, {**on, k: "false"})} == set(SWITCH_OF.get(key, ()))
    other = {**on, T.CHANNEL_KEY: "false" if channel == "lead" else "true"}
    assert T.sounds(key, other) == (key not in T.CHANNEL_KNOBS["lead"] + T.CHANNEL_KNOBS["rhythm"] + (T.BYPASS,))


def test_the_dry_form_and_research_block():
    assert all(T.place_of(k) == T.HELD for k in list(T.DRY_OFF) + list(T.BLOCK_KEYS))
    assert len(T.BLOCK_KEYS) == len(set(T.BLOCK_KEYS)) == 34 and set(T.group_keys("wah")) <= set(T.BLOCK_KEYS)
    assert set(T.DRY_OFF) - set(T.BLOCK_KEYS) == {"parameters/transpose"}
    assert set(T.DRY_OFF) == {
        "chorus/chorusActive", "delay/delayActive", "reverb/reverbActive", "parameters/doublerActive",
        "wahParameters/sectionActive", "ampParameters/reverb", "ampParameters/tremoloDepth", "parameters/transpose"}
    assert set(T.SECTION_MEMBERS) == set(T.group_keys("sections"))
    assert set(T.SECTION_MEMBERS["preFXParameters/sectionActive"]) == {
        "compressor/compressorActive", "drive1/drive1Active", "drive2/drive2Active"}


WET = {"delay/delayActive": "true", "wahParameters/sectionActive": "true", "wah/wahPosition": "0.4", "ampParameters/reverb": "0.3"}


def test_dry_takes_every_effect_off_and_the_block_brings_it_back():
    given = T.stub_settings(**WET)
    dry, block = T.dry(given)
    assert all(dry[k] == v for k, v in T.DRY_OFF.items()) and set(block) == set(T.BLOCK_KEYS)
    assert T.merge_block(dry, block) == given and T.wah_on(given) and not T.wah_on(dry)
    assert dry["wah/wahPosition"] == "0.4"                                       # the knobs stay at the start's
    with pytest.raises(ValueError):
        T.merge_block(dry, {T.OUTPUT: "1"})


# --- the preset rules -----------------------------------------------------------------------------------------------------------

N = T.neutral_of(T.stub_settings(**{T.COMP[1]: "0.11", T.EQ_KEYS[0]: "0"}))


def test_the_canonical_form():
    s = T.stub_settings(**{T.COMP[1]: "0.9", T.CHANNEL_KNOBS["lead"][0]: "0.9", T.CAB_ON["left"]: "false",
                           T.MIC_KEYS["left"]: T.CUSTOM_IR, T.ROOMS["left"][0]: "true"})
    c = T.canon(s, N)
    assert c[T.COMP[1]] == "0.11" and c[T.CHANNEL_KNOBS["lead"][0]] == "0.9"     # the other channel's knobs stay
    assert c[T.MIC_KEYS["left"]] == N[T.MIC_KEYS["left"]] and c[T.ROOMS["left"][0]] == "false"
    assert T.canon(c, N) == c
    on = {**s, T.COMP[0]: "true"}
    assert T.canon(on, N)[T.COMP[1]] == "0.9"


def test_the_sound_form_switches_sections_on_with_their_members_off():
    s = T.stub_settings(**{"preFXParameters/sectionActive": "false", T.DRIVES[0]: "true", T.EQ_SWITCH: "false",
                           T.EQ_KEYS[0]: "6"})
    f = T.sound_form(s, N)
    assert f["preFXParameters/sectionActive"] == f[T.EQ_SWITCH] == "true"
    assert f[T.DRIVES[0]] == "false" and f[T.EQ_KEYS[0]] == "0" and f[T.EQ_KEYS[10]] == "20000"
    assert T.sound_form(f, N) == f
    for section in ("ampParameters/sectionActive", "cabParameters/sectionActive"):
        with pytest.raises(ValueError):
            T.sound_form(T.stub_settings(**{section: "false"}), N)


@pytest.mark.parametrize("over,form", [
    ({T.GATE[0]: "true"}, "gate on"), ({T.GATE[0]: "1"}, "gate on"), ({}, "gate as stored"),
    ({T.EQ_SWITCH: "false", T.EQ_KEYS[3]: "9", "preFXParameters/sectionActive": "false", T.GATE[0]: "true"}, "gate on"),
    (WET, "gate as stored"), ({"cabParameters/sectionActive": "false"}, None)])
def test_the_start_form(over, form):
    given = T.stub_settings(**over)
    got, s, changes = T.choose_start(given, N)
    assert got == form and (s is None) == (form is None)
    if form:
        assert s == T.sound_form(T.dry(given)[0], N) and all(s[k] == v for k, v in T.DRY_OFF.items())
        assert bool(changes) == (form == "gate as stored")
    else:
        assert set(changes) == set(T.START_FORMS)


def test_an_audible_change_is_a_sounding_key_that_differs():
    a = T.sound_form(T.stub_settings(), N)
    assert T.audible_changes(a, {**a, T.COMP[1]: "1"}) == []                     # the compressor is off
    assert T.audible_changes(a, {**a, T.COMP[0]: "true", T.EQ_KEYS[0]: "3"}) == [T.COMP[0], T.EQ_KEYS[0]]


def test_what_a_given_preset_is_refused_by():
    ir = {T.MIC_KEYS["left"]: T.CUSTOM_IR}
    assert T.start_refusal(T.stub_settings()) is None
    assert T.start_refusal(T.stub_settings(**ir)) == "custom_ir"
    assert T.start_refusal(T.stub_settings(**ir, **{T.CAB_ON["left"]: "false"})) is None      # an IR that is not heard
    assert T.start_refusal(T.stub_settings(**{"parameters/transpose": "-2"})) == "transpose"
    assert T.start_refusal(T.stub_settings(**{"parameters/transpose": "0.0"})) is None
    assert T.start_refusal(T.stub_settings(**{"ampParameters/sectionActive": "false"})) == "start_forms"
    assert T.start_refusal(T.stub_settings(**{LEFT: "false", RIGHT: "false"})) == "both_cabs_off"
    assert {"custom_ir", "transpose", "start_forms", "both_cabs_off"} <= set(T.FALLBACKS)


def test_the_same_sound_rule():
    off = T.stub_settings(**{T.EQ_SWITCH: "false", T.EQ_KEYS[2]: "7", "preFXParameters/sectionActive": "false"})
    assert T.same_sound(off, T.sound_form(off, N), N) and T.same_sound(off, {**off, T.OUTPUT: "-3"}, N)
    assert T.same_sound(off, {**off, T.COMP[1]: "1"}, N)                         # a knob nobody can hear
    assert not T.same_sound(off, {**T.eq_start(off), T.EQ_KEYS[2]: "7"}, N)
    assert not T.same_sound(off, {**off, "delay/delayMix": "0.9"}, N)            # effects as stored
    dead = T.stub_settings(**{"cabParameters/sectionActive": "false"})
    assert T.same_sound(dead, {**dead, T.OUTPUT: "1"}, N) and not T.same_sound(dead, off, N)


def test_the_settings_forms_are_the_shared_ones():
    pytest.importorskip("numpy")
    from learn import local_objective as LO

    s = T.stub_settings()
    assert T.to_x(s) == LO.tdict(s) and T.to_s(T.to_x(s)) == LO.sdict(LO.tdict(s)) == s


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
    assert set(T.TABLES) == {"TKR", "TKS", "TKP", "BRDTK", "TKC", "CH"}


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
                      else "TKS-more" if s["more"] else "TKS-open"),
    "TKP": lambda s: "TKP-fault" if s["fault"] else "TKP-hold" if s["hold"] else "TKP-ok" if s["ok"] else "TKP-open",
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
    assert {"TKS-open", "TKP-open", "BRDTK-level-newer", "BRDTK-level-keep", "TKC-open", "CH-open"} <= codes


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
    for rows in (carry[:2], carry[:2] + [{"state": "another", "ln": 0.0}], carry + carry[:1]):
        with pytest.raises(SystemExit):
            tkr(a1(reuse=rows))
    with pytest.raises(SystemExit):
        tkr(a1(keys=a1()["keys"] + a1()["keys"][:1]))


def test_a_silent_moved_key_has_moved_and_stays():
    k = T.KEY_STOP_KEYS[1]
    rec = a1(keys=[{"key": q, "moved": True, "ln": None if q == k else 0.1} for q in T.SEARCHED])
    assert tkr(rec) == "TKR-ok" and T.render_config(rec)["dropped"] == []


def test_a_dropped_stop_key_is_reported_before_a2():
    k, other = T.KEY_STOP_KEYS[0], "ampParameters/ampAttenuation"
    config = T.render_config(a1(keys=[{"key": q, "moved": True, "ln": 0.0 if q in (k, other) else 0.1, "apart": 0.0}
                                    for q in T.SEARCHED]))
    assert config["dropped"] == sorted([k, other])
    assert k in T.a2_refusal(config) and other not in T.a2_refusal(config) and T.a2_refusal(config, {"keys": []})
    assert T.a2_refusal(config, {"keys": [k]}) is None and T.a2_refusal({"dropped": [other]}) is None


def test_a1s_ln_is_read_against_the_recording():
    assert T.a1_ln(0.5, 0.5) == 0.0 and T.a1_ln(0.5, 0.25) == pytest.approx(math.log(2))
    assert T.a1_ln(math.inf, 0.5) is None                                        # silent: moved, or a fault on a state
    for j, twin in ((0.5, 0.0), (0.5, math.inf), (0.5, math.nan), (math.nan, 0.5), (0.0, 0.5)):
        with pytest.raises(ValueError):
            T.a1_ln(j, twin)


def test_a_render_against_itself_cannot_be_the_reading():
    """The review's R1: J0 of a render against itself is 0; against a recording a bit-exact renderer reads ln 0."""
    np = pytest.importorskip("numpy")
    from learn import note_replay as NR

    r = np.random.default_rng(0)
    di = r.normal(size=12 * 48000) * np.repeat(r.uniform(0.02, 0.3, 120), 4800)
    twin, recording = np.convolve(di, [0.6, 0.2], "same"), np.convolve(di, [0.5, 0.3, 0.1], "same")
    assert NR.half_distance(twin, twin, di, 0, "A") == 0.0
    with pytest.raises(ValueError):
        T.a1_ln(0.0, NR.half_distance(twin, twin, di, 0, "A"))
    j = NR.half_distance(recording, twin, di, 0, "A")
    assert T.a1_ln(j, j) == 0.0 and T.a1_ln(NR.half_distance(recording, np.zeros_like(twin), di, 0, "A"), j) is None


def test_a1_reads_on_the_draws_first_units(tmp_path):
    d = T.stub_draw(tmp_path)
    got = T.a1_units(d)
    assert list(got) == list(T.TKR_STATES)
    assert list(got.values()) == [d["drawn"]["clean"][0], d["drawn"]["crunch"][0], d["drawn"]["crunch"][0]]
    assert {r["unit"] for r in d["a2"]} == set(got.values())
    assert {"units", "draw_sha256"} <= set(T.SCHEMAS["a1"][1])


def test_u1s_check_can_be_coded_on_the_stand_ins(monkeypatch, tmp_path):
    """A1 as U1 would write it: every state and move read against its unit's recording."""
    np = pytest.importorskip("numpy")
    T.stub_draw(tmp_path)
    quiet = T.EQ_BANDS[0]
    T.install_stubs(monkeypatch, "tk_render", "tk_route", "tk_fit", phase="A1", data=tmp_path, gain=lambda x: (
        0.0 if x[tuple(T.GATE[1].rsplit("/", 1))] != at_gate else 0.4 if x[tuple(quiet.rsplit("/", 1))] == "0" else 0.5))
    from learn import tk_fit, tk_render, tk_route

    T.require_phase("A1")
    factory, starts = tk_render.load_factory(), {}
    for state, ch in zip(T.TKR_STATES, ("rhythm", "rhythm", "lead")):
        starts[state] = T.to_s(tk_render.choose_start(tk_render.factory_start("clean", ch)[1], factory)[1])
    at_gate = starts[T.TKR_STATES[0]][T.GATE[1]]
    of = T.a1_units(T.sealed_draw(tmp_path))

    def j0(state, s):
        di, ref, lag = tk_fit.unit_inputs(of[state], tmp_path)
        assert di.dtype == np.float32 and ref.dtype == np.float64 and len(di) == len(ref)
        x = T.to_x(s)
        session = tk_render.open_session(tk_render.new_renderer, di, x, "fresh")
        y = np.zeros(len(di))
        try:
            y = session.render(x)
        except T.Silent:
            pass
        return tk_route.half_judge(di, ref, lag, 60)(y, "A")
    keys = []
    for m in T.move_plan(starts, factory["lists"]):
        ln = T.a1_ln(j0(m["state"], {**m["twin"], m["key"]: m["to"]}), j0(m["state"], m["twin"]))
        keys.append({"key": m["key"], "moved": ln is None or ln != 0, "ln": ln})
    same = [{"state": s, "ln": T.a1_ln(j0(s, x), j0(s, x))} for s, x in starts.items()]
    rec = a1(keys=keys, fresh=same, reuse=same)
    by = {k["key"]: k for k in keys}
    assert all(r["ln"] == 0.0 for r in same) and by[T.GATE[1]] == {"key": T.GATE[1], "moved": True, "ln": None}
    assert T.tkr_state(rec) == {"fault": False, "key_stop": True, "carry": False}      # the stand-in hears two keys only
    assert {k for k, r in by.items() if not r["moved"]} == set(T.SEARCHED) - {T.GATE[1], quiet}


STATES = dict(zip(T.TKR_STATES, (T.choose_start(T.stub_settings(c), N)[1] for c in ("rhythm", "rhythm", "lead"))))


def test_a1s_moves():
    lists = T.stub_factory()["lists"]
    plan = T.move_plan(STATES, lists)
    assert sorted(m["key"] for m in plan) == sorted(T.SEARCHED) and len(plan) == 53
    for m in plan:
        moved = {**m["twin"], m["key"]: m["to"]}
        assert moved != m["twin"] and T.sounds(m["key"], m["twin"]) and T.sounds(m["key"], moved)
        assert (m["state"] == T.TKR_STATES[2]) == (m["key"] in T.CHANNEL_KNOBS["lead"])
        assert m["to"] != T.CUSTOM_IR
        own = {k for k, v in m["twin"].items() if v != STATES[m["state"]][k]}
        assert own <= set(SWITCH_OF.get(m["key"], ()))                           # only the switches it needs were turned on
    to = {m["key"]: m["to"] for m in plan}
    assert to[T.COMP[0]] == "true" and to[T.CAB_ON["left"]] == "false" and to[T.ATTENUATION] == "5"
    with pytest.raises(SystemExit):
        T.move_plan({"x": {}}, lists)


def test_the_rhythm_bypass_moves_with_the_attenuation_on():
    for stored, want in (("5", T.ATT_ON), ("1", "1")):
        states = {**STATES, T.TKR_STATES[0]: {**STATES[T.TKR_STATES[0]], T.ATTENUATION: stored}}
        m = next(m for m in T.move_plan(states, T.stub_factory()["lists"]) if m["key"] == T.BYPASS)
        assert m["twin"][T.ATTENUATION] == want != T.ATT_OFF
    members = MANIFEST[T.ATTENUATION]["members"]
    assert members[T.ATT_OFF] == "0 dB" and members[T.ATT_ON] == "-9 dB"


def test_the_far_end():
    k, f = T.CHANNEL_KNOBS["rhythm"][0], "toneKingEQ/toneKingEQHpf"
    assert (T.far_end(k, "0.5", None), T.far_end(k, "0.49", None)) == ("0", "1")
    assert (T.far_end(f, "20", None), T.far_end(f, "101", None)) == ("500", "20")                 # the log scale's middle
    assert (T.far_end(T.ATTENUATION, "2", None), T.far_end(T.ATTENUATION, "3", None)) == ("5", "0")
    assert T.far_end(T.MIC_KEYS["left"], "4", {"left": ["4", "1"]}) == "1"


def test_the_render_counts():
    plan = T.move_plan(STATES, T.stub_factory()["lists"])
    distinct = {T.settings_sha(m["twin"]) for m in plan} - {T.settings_sha(s) for s in STATES.values()}
    assert T.A1_COUNT["moves"] == 2 * len(T.SEARCHED) and sum(T.A1_COUNT.values()) == 129
    assert T.a1_renders(plan, STATES) == 129 + 2 * len(distinct)
    assert abs(T.a1_renders(plan, STATES) - T.PHASES["A1"]["renders"]) <= 10
    assert (T.fit_renders(), T.fit_renders("fresh")) == (270, 532)
    assert abs(2 * T.fit_renders() + T.V1[T.KEY_AMEND_5]["rates.renders_per_song"] - T.PHASES["A2"]["renders"]) <= 5
    assert T.RATES["renders_per_song"] == T.SONG_RENDERS == 269 + 77 and T.PHASES["B"]["renders"] == 11 * 346 + 7 * 2 * 4 + 1 == 3863
    assert T.RATES["renders_per_fit"] == T.fit_renders()


def test_the_key_stop_keys_are_input_gain_the_channel_knobs_and_the_drives():
    assert len(T.KEY_STOP_KEYS) == len(set(T.KEY_STOP_KEYS)) == 17 and set(T.KEY_STOP_KEYS) <= set(T.SEARCHED)


COMP_ON, HF, GATE_ON, DEAD = T.COMP[0], "ampParameters/hfComp", T.GATE[0], T.EQ_BANDS[8]


def readings(**over):
    """A1's rows and the late check's record with four keys quiet in A1 (made-up values): one far from its twin there, two that
    act only in the late check, one dead in both."""
    quiet = {COMP_ON: (0.001, 0.27), HF: (0.0, 0.0), GATE_ON: (0.0, 0.0001), DEAD: (0.0005, 0.0009), **over.pop("a1", {})}
    keys = [{"key": k, "moved": True, "ln": quiet.get(k, (0.1, 0.1))[0], "apart": quiet.get(k, (0.1, 0.1))[1]} for k in T.SEARCHED]
    late = {"verdict": "PASS", "key_put_back": {"hfComp": {"ln": 0.036, "apart": 0.066}, "gateActive": {"ln": -0.0006, "apart": 0.023}},
            "rows": [{"state": "S0", "previous": None, "to_previous": None},
                     {"state": "S1", "previous": "S0", "to_previous": {"ln": 0.7, "apart": 1.4}},
                     {"state": "S3", "previous": "S0", "to_previous": {"ln": 0.3, "apart": 0.5}},
                     {"state": "V0", "previous": "S0", "to_previous": {"ln": 0.5, "apart": 0.8}}]}
    return a1(keys=keys), {**late, **over}


def test_a_key_leaves_only_when_every_reading_of_it_is_inside_both_limits():
    """KEY_AMEND_4's rule: no list of exceptions."""
    rec, late = readings()
    assert T.dropped_keys(rec) == sorted([HF, GATE_ON, DEAD])                    # a small ln with a large apart stays
    assert T.dropped_keys(rec, late) == T.render_config(rec, late)["dropped"] == [DEAD]    # one that acts only in the late check too
    dead = {"hfComp": {"ln": 0.0, "apart": 0.005}, "gateActive": {"ln": -0.0006, "apart": 0.023}}
    assert T.dropped_keys(rec, {**late, "key_put_back": dead}) == sorted([HF, DEAD])       # dead in both: it goes
    for ln, apart, goes in ((0.005, 0.005, True), (-0.005, 0.0, True), (0.0051, 0.0, False), (-0.0051, 0.0, False), (0.0, 0.0051, False),
                            (None, None, False), (0.0, None, False), (0.0, float("nan"), False)):
        assert (DEAD in T.dropped_keys(readings(a1={DEAD: (ln, apart)})[0], late)) is goes, (ln, apart)


def test_the_late_checks_readings_are_of_one_key_alone():
    got = {r["key"]: (r["ln"], r["apart"]) for r in T.late_readings(readings()[1])}
    assert got == {HF: (0.036, 0.066), GATE_ON: (-0.0006, 0.023), T.PHASE: (0.3, 0.5), "ampParameters/rhythmVolume": (0.5, 0.8)}
    with pytest.raises(ValueError):                                              # a name that is no searched key, never skipped
        T.late_readings({"key_put_back": {"another": {"ln": 0.0, "apart": 0.0}}, "rows": []})


@pytest.fixture
def sealed_readings(monkeypatch, tmp_path):
    """The two records on disk and the entry that seals them. -> (data, entry, write(name, record), asked)."""
    import hashlib
    import sys

    import learn

    asked = []
    module = types.SimpleNamespace(load_config=lambda data=None, entry=None: asked.append((data, entry)))
    monkeypatch.setitem(sys.modules, "learn.tk_render", module)
    monkeypatch.setattr(learn, "tk_render", module, raising=False)
    entry = {T.KEY_READINGS: {}}

    def write(name, rec, seal=True):
        path = T.path_of(name, tmp_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(rec))
        if seal:
            field = T.SEAL_FIELDS[T.KEY_READINGS][name == "late_check"]
            entry[T.KEY_READINGS][field] = hashlib.sha256(path.read_bytes()).hexdigest()
    rec, late = readings()
    write("a1", a1(failures=["silence"]), seal=False)                            # the first run: the rerun is the one that counts
    write("a1_rerun", rec)
    write("late_check", late)
    return types.SimpleNamespace(data=tmp_path, entry=entry, write=write, asked=asked)


def test_the_searchs_configuration_reads_the_two_sealed_records(sealed_readings, monkeypatch):
    s = sealed_readings
    want = {"code": "TKR-ok", "mode": "reuse", "latency": 60, "dropped": [DEAD]}
    assert T.search_config(s.data, s.entry) == want and s.asked == [(s.data, s.entry)]     # KEY_CHECK's refusal is asked too
    monkeypatch.setattr(T, "board_entry", lambda: s.entry)
    assert T.search_config(s.data) == want
    for entry in ({}, {T.KEY_READINGS: {**s.entry[T.KEY_READINGS], "a1_sha256": "0"}}, {T.KEY_READINGS: {
            "a1_sha256": s.entry[T.KEY_READINGS]["a1_sha256"]}}):
        with pytest.raises(SystemExit, match=T.KEY_READINGS):
            T.search_config(s.data, entry)
    s.write("late_check", {**readings()[1], "key_put_back": {}}, seal=False)     # another file than the sealed one
    with pytest.raises(SystemExit, match="late_check_sha256"):
        T.search_config(s.data, s.entry)
    T.path_of("late_check", s.data).unlink()
    with pytest.raises(SystemExit, match="no record"):
        T.search_config(s.data, s.entry)


def test_a_late_check_that_failed_opens_no_reused_process(sealed_readings):
    s = sealed_readings
    s.write("late_check", readings(verdict="FAIL")[1])
    with pytest.raises(SystemExit, match="did not pass"):
        T.search_config(s.data, s.entry)
    rec, _ = readings()
    s.write("a1_rerun", {**rec, "reuse": [{"state": q, "ln": 0.006} for q in T.TKR_STATES]})
    assert T.search_config(s.data, s.entry)["mode"] == "fresh"


def test_no_search_takes_a1s_own_dropped_keys():
    """tk_render.load_config knows A1's readings only, and its file is hashed by the recipe: one caller, `search_config`."""
    for name in ("tk_route", "tk_fit"):
        src = (REPO / "learn" / f"{name}.py").read_text()
        assert ".load_config(" not in src and ".render_config(" not in src and src.count("T.search_config(data)") == 2, name


def test_the_render_configuration():
    keys = [{"key": k, "moved": True, "ln": 0.005 if k == "ampParameters/ampAttenuation" else 0.1, "apart": -0.005} for k in T.SEARCHED]
    assert T.render_config(a1(keys=keys)) == {"code": "TKR-ok", "mode": "reuse", "latency": 60,
                                              "dropped": ["ampParameters/ampAttenuation"]}
    assert T.render_config(a1(reuse=[{"state": s, "ln": float("nan")} for s in T.TKR_STATES]))["mode"] == "fresh"
    with pytest.raises(SystemExit):
        T.render_config(a1(failures=["crash"]))


def test_a1s_hold_is_lifted_only_for_the_record_that_was_seen():
    held = {"hold_a2": True, "before_a2": ["orchestrator: hold A2. The output gain"]}
    assert T.hold_refusal({"hold_a2": False}, "sha") is None
    assert "The output gain" in T.hold_refusal(held, "sha") and T.hold_refusal(held, "sha", {"keys": []})
    assert T.hold_refusal(held, "sha", {"keys": [], "hold_a2_seen": "sha"}) is None
    assert T.hold_refusal(held, "sha", {"keys": [], "hold_a2_seen": "an earlier record"})
    for unsaid in ({}, {"hold_a2": None}, {"hold_a2": 0}):
        assert "does not say why" in T.hold_refusal(unsaid, "sha")


def units(*ds):
    return [{"unit": f"u{i}", "cls": c, "d": d} for i, (c, d) in enumerate(ds)]


@pytest.mark.parametrize("ds,code", [
    ((-0.2, -0.051), "TKS-works"),
    ((-0.2, 0.0), "TKS-works"),                                                  # one of them flat: the mean decides
    ((-0.2, 0.06), "TKS-works"),                                                 # one of them worse: the mean decides
    ((0.06, -0.2), "TKS-works"),
    ((0.05, -0.05), "TKS-flat"),
    ((-0.05, -0.05), "TKS-flat"),
    ((-0.07, 0.0), "TKS-more"),                                                  # the mean inside +-0.05, a unit outside
    ((0.3, -0.3), "TKS-more"),
    ((0.09, 0.0), "TKS-more"),
    ((0.2, 0.0), "TKS-open"),                                                    # the mean above +0.05: straight to the user
    ((-0.2, float("inf")), "TKS-fault"),
    ((-0.2, None), "TKS-fault"),
    ((-0.2, 0.15, -0.3), "TKS-works"),                                           # the re-read: the mean of all three
    ((-0.2, 0.15, 0.0), "TKS-open"),
    ((-0.07, 0.0, 0.0), "TKS-open"),
    ((0.0, 0.0, 0.0), "TKS-open"),                                               # flat is not read twice (R3)
    ((-0.05, 0.05, 0.02), "TKS-open"),
    ((0.3, -0.3, 0.3), "TKS-open"),
])
def test_tks_reads_the_mean_whatever_the_classes(ds, code):
    """C1: the same d give the same cell under every labelling of the units, one class alone included."""
    for classes in itertools.product(T.CLASSES, repeat=len(ds)):
        assert T.code_of(T.tks_state(units(*zip(classes, ds))), T.TKS_TABLE) == code
    assert T.code_of(T.tks_state([{"unit": "u", "d": d} for d in ds]), T.TKS_TABLE) == code      # the class is not read at all


def test_tks_a_route_fault_and_when_a_third_unit_is_asked_for():
    assert T.code_of(T.tks_state(units(("clean", -0.2), ("crunch", -0.2)), fault=True), T.TKS_TABLE) == "TKS-fault"
    assert T.tks_more(units(("clean", -0.07), ("crunch", 0.0))) and T.tks_more(units(("clean", 0.0), ("crunch", -0.07)))
    for ds in ((-0.2, 0.0), (0.0, 0.0), (-0.2, -0.2), (0.2, 0.2), (-0.07, 0.0, 0.0)):
        assert not T.tks_more(units(*(("clean", d) for d in ds)))
    for n in (0, 1, 4):
        with pytest.raises(SystemExit):
            T.tks_state(units(*[("clean", -0.2)] * n))


def test_the_third_unit_is_the_draws_next_whatever_its_class():
    d = draw()
    assert T.next_row(d) == {"unit": "clean1", "cls": "clean", "channel": "rhythm"}
    turned = {**d, "fits": [r for r in d["fits"] if r["cls"] == "crunch"] + [r for r in d["fits"] if r["cls"] == "clean"]}
    assert T.next_row(turned) == {"unit": "crunch1", "cls": "crunch", "channel": "rhythm"}
    lead = {**d, "fits": [r for r in d["fits"] if (r["unit"], r["channel"]) != ("clean1", "rhythm")]}
    assert T.next_row(lead)["channel"] == "rhythm" and T.next_row(lead)["unit"] == "clean1"
    from learn import tk_fit

    real = {**d, "fits": tk_fit.fit_rows(d["drawn"])}                            # the draw's own order: the classes in turn
    assert T.next_row(real)["unit"] == "clean1" and real["fits"][2]["unit"] == "crunch0"


def test_the_classes_are_printed_beside_and_only_there():
    notes = T.tks_notes(units(("clean", -0.2), ("crunch", None)))
    assert notes == ["mean d over 2 units: none", "beside, clean u0: d -0.200", "beside, crunch u1: d none"]
    assert T.tks_notes(units(("clean", -0.2), ("crunch", 0.1)))[0] == "mean d over 2 units: -0.050"
    assert T.tks_mean([]) is None and T.tks_mean(units(("clean", True), ("clean", 0.1))) is None
    said = [c[f] for c in T.TKS_TABLE for f in ("when", "then")] + [T.ORCHESTRATOR_CALLS[0]]
    assert not [x for x in said if re.search(r"each class|one class|class that|a class", x)]
    assert "not known" in T.TKS_TABLE[-1]["then"] and T.TKS_TABLE[-1]["code"] == "TKS-open"


def test_a_gain_that_one_unit_carries_is_called_mixed():
    """R1: beside the cell, whatever the classes; None when every unit gained, and in every other cell."""
    for ds, said in (((-0.2, 0.06), ("1 of 2", "1 got worse", "0 not readable", "rests on the 1")),
                     ((-0.5, 0.39), ("1 of 2", "1 got worse", "0 not readable", "rests on the 1")),
                     ((-0.2, 0.0), ("1 of 2", "0 got worse", "1 not readable", "rests on the 1")),
                     ((-0.2, -0.05), ("1 of 2", "0 got worse", "1 not readable")),         # -0.05 itself is not a gain
                     ((-0.2, 0.05), ("1 of 2", "0 got worse", "1 not readable")),          # and +0.05 itself no loss
                     ((-0.2, 0.15, -0.3), ("2 of 3", "1 got worse", "0 not readable", "rests on the 2"))):
        for classes in itertools.product(T.CLASSES, repeat=len(ds)):
            line = T.tks_mixed(units(*zip(classes, ds)))
            assert line.startswith("mixed: ") and all(x in line for x in said) and "Phase B" in line
        assert T.code_of(T.tks_state(units(*zip(classes, ds))), T.TKS_TABLE) == "TKS-works"
    for ds in ((-0.2, -0.051), (0.0, 0.0), (0.3, -0.3), (0.2, 0.0), (-0.2, None), (-0.2, 0.15, 0.0), (-0.1, -0.2, -0.3)):
        assert T.tks_mixed(units(*(("clean", d) for d in ds))) is None


def test_only_tks_more_asks_for_renders():
    then = {c["code"]: c["then"] for c in T.TKS_TABLE}
    assert "270 renders" in then["TKS-more"] and "no more renders" in then["TKS-open"] and "undecided" in then["TKS-open"]


def test_the_attempts():
    assert T.attempt_refusal("a1", {}) is None and T.attempt_refusal("a1", {"a1": "TKR-ok"})
    assert T.attempt_refusal("a1_rerun", {"a1": "TKR-fault"}) is None and T.attempt_refusal("a1_rerun", {"a1": "TKR-ok"})
    assert T.attempt_refusal("a1_rerun", {}) and T.attempt_refusal("a1_rerun", {"a1": "TKR-fault", "a1_rerun": "TKR-fault"})
    assert T.attempt_refusal("a2_rerun", {"a2": "TKS-fault"}) is None and T.attempt_refusal("a2_rerun", {"a2": "TKS-more"})
    assert T.attempt_refusal("a2_reread", {"a2": "TKS-more"}) is None and T.attempt_refusal("a2_reread", {"a2": "TKS-open"})
    assert T.attempt_refusal("a2_reread", {"a2": "TKS-fault", "a2_rerun": "TKS-more"}) is None
    assert T.attempt_refusal("a2_reread", {"a2": "TKS-fault", "a2_rerun": "TKS-works"})


def test_the_last_record_counts(tmp_path):
    assert T.last_record("a1", tmp_path) is None
    for name in ("a2", "a2_rerun", "a2_reread"):
        p = T.path_of(name, tmp_path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text("{}")
        assert T.last_record("a2", tmp_path) == p


def test_a_faulted_run_is_moved_aside_never_deleted(tmp_path):
    run, rec, done = tmp_path / "t", tmp_path / "f.json", tmp_path / "a2-rerun.json"
    run.mkdir(), (run / "search.json").write_text("old"), rec.write_text("old")
    assert T.set_aside(run, done) == tmp_path / "t.fault" and T.set_aside(rec, done) == tmp_path / "f.json.fault"
    assert not run.exists() and not rec.exists()
    assert (tmp_path / "t.fault" / "search.json").read_text() == (tmp_path / "f.json.fault").read_text() == "old"
    done.write_text("{}")
    for path in (run, rec, tmp_path / "another"):                                # the rerun is over
        with pytest.raises(SystemExit):
            T.set_aside(path, done)


def test_a_rerun_interrupted_between_two_moves_resumes(tmp_path):
    items, done = [tmp_path / n for n in ("a", "b", "c")], tmp_path / "a2-rerun.json"
    for p in items[:2]:
        p.write_text("old")                                                      # c faulted before it wrote anything

    def rerun(stop):
        """Moves every faulted item, then runs each that has no record; raises at step `stop`."""
        steps = iter(range(99))

        def step():
            if next(steps) == stop:
                raise KeyboardInterrupt
        for p in items:
            T.set_aside(p, done)
            step()
        for p in items:
            if not p.exists():
                p.write_text(f"new {stop}")
            step()
        done.write_text("{}")
    for stop in (0, 1, 4, 5):                                                    # between two moves, then between two runs
        with pytest.raises(KeyboardInterrupt):
            rerun(stop)
    assert items[0].read_text() == "new 4"                                       # its own work was not moved or redone
    rerun(None)
    assert [p.read_text() for p in items] == ["new 4", "new 4", "new 5"]
    assert [T.aside_path(p).read_text() for p in items] == ["old", "old", ""]
    with pytest.raises(SystemExit):
        rerun(None)


def test_the_third_unit_is_fitted_once_more_after_a_fault(tmp_path):
    good, bad = {"usable": True}, {"usable": False}
    assert T.reread_step(None, False) == T.reread_step(None, True) == "fit"
    assert T.reread_step(good, False) == T.reread_step(good, True) == T.reread_step(bad, True) == "write"
    assert T.reread_step(bad, False) == "again"

    def reread(answers, stop=None):
        """tk_route.check(reread=True)'s loop over a fit that answers in turn; stop: interrupted after that move."""
        rec, run, done = tmp_path / "fit.json", tmp_path / "run", tmp_path / "a2-reread.json"
        for _ in range(9):
            fit = json.loads(rec.read_text()) if rec.exists() else None
            step = T.reread_step(fit, T.aside_path(rec).exists())
            if step == "write":
                done.write_text("{}")
                return fit
            if step == "again":
                for i, p in enumerate((run, rec)):
                    T.set_aside(p, done)
                    if stop == i:
                        raise KeyboardInterrupt
            else:
                run.mkdir(exist_ok=True)
                rec.write_text(json.dumps(answers.pop(0)))
    answers = [bad, bad, good]
    with pytest.raises(KeyboardInterrupt):
        reread(answers, stop=0)
    assert reread(answers) == bad and answers == [good]                          # two fits, never a third
    assert T.aside_path(tmp_path / "run").is_dir() and (tmp_path / "run").is_dir()


def test_a_second_fault_of_the_third_unit_is_open_and_named():
    two = units(("clean", -0.2), ("crunch", 0.15))
    three = [*two, {"unit": "u2", "cls": "clean", "d": None}]
    named = ["u2: a start miss, twice"]
    assert T.a2_code({"units": two, "faults": []}) == "TKS-more"
    assert T.a2_code({"units": three, "faults": named}) == "TKS-open"
    assert T.a2_code({"units": [*two, dict(three[2], d=-0.3)], "faults": []}) == "TKS-works"
    assert T.a2_code({"units": [two[0], dict(two[1], d=None)], "faults": ["u1: x"]}) == "TKS-fault"
    assert T.a2_code({"units": units(("clean", -0.2), ("crunch", -0.2)), "faults": ["the song: x"]}) == "TKS-fault"
    for units_ in (three, [two[0], dict(two[1], d=None)]):
        with pytest.raises(SystemExit, match="names no fault"):
            T.a2_code({"units": units_, "faults": []})
    with pytest.raises(SystemExit):                                              # the first two keep their d
        T.tks_state([two[0], dict(two[1], d=None), dict(three[2], d=-0.3)], True)
    e = T.stub_entry("B")                                                        # so the user's choice can go on from it
    e.update({T.KEY_CHECK: {"tkr": "TKR-ok", "tks": "TKS-open", "hold_b": None}, T.KEY_TKS_GO: {"go": True, "code": "TKS-open"}})
    assert T.phase_refusal("B", e) is None


def test_a2s_song_is_named_by_rule():
    tags = [f"t{i}" for i in range(11)]
    assert T.a2_song(reversed(tags)) == T.a2_song(tags) == "t0"
    with pytest.raises(SystemExit):
        T.a2_song(tags[1:])


def pre(**over):
    rec = T.stub_pre("t")
    return T.tkp_code({**rec, **over})


def test_tkp_from_a_record():
    for code in ("TKP-ok", "TKP-fault", "TKP-hold", "TKP-open"):
        rec = T.stub_pre("t", code=code)
        assert T.tkp_code(rec) == code and T.record_problems("pre", rec) == []
    assert pre(fault="x") == pre(route=None) == pre(route="other") == pre(route="search", code="tame_level") == "TKP-fault"
    assert pre(route="fallback", code=None) == pre(route="fallback", code="no such code") == "TKP-fault"     # not a named fallback
    for code in T.FALLBACKS:
        assert pre(route="fallback", code=code) == ("TKP-fault" if code in ("start_miss", "start_score") else "TKP-hold")
    whole = {"trials": 9, "both": 9, "blank": []}
    for halves in (None, {}, {**whole, "both": 8}, {**whole, "blank": ["B"]}, {**whole, "trials": 0, "both": 0}, {"trials": 9, "both": 9},
                   {**whole, "trials": True, "both": True}):
        assert pre(halves=halves) == "TKP-open", halves
    for kept in (None, [], ["start", "trimmed"], ["start", "untrimmed", "trimmed", "more"]):
        assert pre(kept=kept) == "TKP-open"
    for ln, code in ((0.005, "TKP-ok"), (-0.005, "TKP-ok"), (0.0051, "TKP-open"), (None, "TKP-open"), (math.nan, "TKP-open"), (math.inf, "TKP-open")):
        assert pre(final_ln=ln) == code
    assert T.tkp_code({}) == "TKP-fault"


def test_the_songs_run_in_the_declared_order():
    tags = list(T.STUB_TAGS)
    assert T.check_tags(tags) == {"first": tags[0], "lead": None} and T.run_order(tags) == tags
    assert T.check_tags(tags, [tags[7], tags[4]]) == {"first": tags[0], "lead": tags[4]}
    assert T.run_order(reversed(tags), [tags[7], tags[4]]) == [tags[0], tags[4]] + [t for t in tags if t not in (tags[0], tags[4])]
    assert T.check_tags(tags, [tags[4], tags[0]]) == {"first": tags[0], "lead": None}                      # the first song is both
    with pytest.raises(SystemExit):
        T.check_tags(tags, ["another"])


OK, SHA = "TKP-ok", "f" * 64


def test_the_other_songs_wait_for_the_first_ones_check():
    tags, first, other = T.STUB_TAGS, T.STUB_TAGS[0], T.STUB_TAGS[3]

    def why(tag, entry=None, passes=None, lead=(), pass2=False):
        return T.song_refusal(tag, tags, lead, entry, passes or {}, pass2)
    assert why(first) is None and "is not one of" in why("another")
    good, seal = {("first", 1): (OK, SHA)}, {T.KEY_PRE: {"tkp": OK, "sha256": SHA}}
    assert why(other, seal, good) is None
    for entry in (None, {}, {T.KEY_PRE: OK}, {T.KEY_PRE: {"tkp": "TKP-open", "sha256": SHA}}, {T.KEY_PRE: {"tkp": "TKP-hold", "sha256": SHA}}):
        assert "does not hold TKP-ok" in why(other, entry, good), entry
    for passes in ({}, {("first", 1): (OK, "0")}, {("first", 1): ("TKP-open", SHA)}, {**good, ("first", 2): ("TKP-hold", SHA)}):
        assert "is not the one" in why(other, seal, passes), passes
    assert "is not the one" in why(other, {T.KEY_PRE: {"tkp": OK}}, {("first", 1): (OK, None)})
    again = {("first", 1): ("TKP-fault", "0"), ("first", 2): (OK, SHA)}                                    # the last pass counts
    assert why(other, seal, again) is None


def test_the_first_lead_song_is_a_second_check():
    tags, lead = T.STUB_TAGS, (T.STUB_TAGS[6], T.STUB_TAGS[2])
    passes = {("first", 1): (OK, SHA)}
    seal = {T.KEY_PRE: {"tkp": OK, "sha256": SHA}}
    assert "first check" in T.song_refusal(tags[2], tags, lead, {}, {})
    assert T.song_refusal(tags[2], tags, lead, seal, passes) is None
    for tag in (tags[1], tags[6]):                                               # Rhythm or Lead: the rest wait
        assert T.KEY_PRE_LEAD in T.song_refusal(tag, tags, lead, seal, passes)
        both = {**seal, T.KEY_PRE_LEAD: {"tkp": OK, "sha256": "1"}}
        assert T.song_refusal(tag, tags, lead, both, {**passes, ("lead", 1): (OK, "1")}) is None
        assert T.song_refusal(tag, tags, (), seal, passes) is None


@pytest.mark.parametrize("check", T.CHECKS)
def test_a_check_song_has_one_more_pass_only_after_a_fault_or_a_recorded_hold(check):
    tags, lead = T.STUB_TAGS, (T.STUB_TAGS[2],)
    tag = tags[0] if check == "first" else tags[2]
    seal, base = ({}, {}) if check == "first" else ({T.KEY_PRE: {"tkp": OK, "sha256": SHA}}, {("first", 1): (OK, SHA)})

    def why(cell, entry=None, tag=tag):
        return T.song_refusal(tag, tags, lead, {**seal, **(entry or {})}, {**base, **({(check, 1): (cell, "0")} if cell else {})}, True)
    fixed = {T.KEY_PRE_FIX[check]: {"cause": "x", "fix": "y"}}
    assert why("TKP-fault") is None and why("TKP-hold", fixed) is None
    assert T.KEY_PRE_FIX[check] in why("TKP-hold") and T.KEY_PRE_FIX[check] in why("TKP-hold", {T.KEY_PRE_FIX[check]: {"cause": "x", "fix": " "}})
    for cell in (OK, "TKP-open", None):
        assert "follows TKP-fault or TKP-hold only" in why(cell, fixed)
    for cell in ("TKP-fault", "TKP-hold", "TKP-open", OK):                       # one that is ok is only read again
        got = T.song_refusal(tag, tags, lead, {**seal, **fixed}, {**base, (check, 1): ("TKP-fault", "0"), (check, 2): (cell, "1")}, True)
        assert (got is None) if cell == OK else "no third" in got
    other = {T.KEY_PRE: {"tkp": OK, "sha256": SHA}, T.KEY_PRE_LEAD: {"tkp": OK, "sha256": "1"}}
    assert "not a check's song" in T.song_refusal(tags[5], tags, lead, other, {("first", 1): (OK, SHA), ("lead", 1): (OK, "1")}, True)


def brdtk(n_cards, answered, reading="not known by ear", share=0.5):
    return T.code_of(T.brdtk_state(n_cards, answered, {"reading": reading, "share": share}), T.BRDTK_TABLE)


def test_brdtk_from_a_page():
    assert brdtk(5, 5, "heard above", 1.0) == "BRDTK-thin" and brdtk(0, 0) == "BRDTK-thin"
    assert brdtk(11, 9) == "BRDTK-void" and brdtk(11, 10) == "BRDTK-level-newer"
    assert brdtk(11, 11, "heard above", 0.82) == "BRDTK-above" and brdtk(11, 11, "heard below", 0.18) == "BRDTK-below"
    assert brdtk(11, 11, share=0.49) == "BRDTK-level-keep"


@pytest.mark.parametrize("share", [None, {}, {"reading": "heard above", "share": None}, {
    "reading": "not known by ear", "share": float("nan")}, {"reading": "not known by ear", "share": 1.2}, {
    "reading": "another", "share": 0.6}, {"share": 0.6}])
def test_a_missing_share_is_refused_never_read_as_keep(share):
    with pytest.raises(SystemExit):
        T.brdtk_state(11, 11, share)


def test_more_answers_than_cards_are_refused():
    with pytest.raises(SystemExit):
        T.brdtk_state(5, 6)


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
    assert T.POWER["with_the_4_more"]["wins_needed"] == 9

    def page(wins, n=T.PAGE_CARDS):
        row = T.brdtk_share([(f"s{i}", 1.0 if i < wins else 0.0) for i in range(n)])
        return T.code_of(T.brdtk_state(n, n, row), T.BRDTK_TABLE)
    assert [page(w) for w in (1, 2, 3, 4, 5, 6, 7)] == ["BRDTK-below"] + 2 * ["BRDTK-level-keep"] + 2 * ["BRDTK-level-newer"] + 2 * ["BRDTK-above"]
    assert T.POWER["wins_needed"] == 6 and [page(w, 6) for w in (5, 6)] == ["BRDTK-level-newer", "BRDTK-above"]      # 6: a clean sweep


def test_the_power_figures():
    """Computed exactly, not simulated: a card is a tie at rate `tie`, else brd-tk-tame's with chance `share`."""
    above = {}

    def reads(w, l, n):
        if (w, l, n) not in above:
            above[w, l, n] = T.brdtk_share([(i, 1.0) for i in range(w)] + [(w + i, 0.0) for i in range(l)]
                                           + [(w + l + i, 0.5) for i in range(n - w - l)])["reading"]
        return above[w, l, n]

    def cells(n, share, tie):
        for w in range(n + 1):
            for l in range(n + 1 - w):
                t = n - w - l
                yield w, l, math.comb(n, w) * math.comb(n - w, l) * ((1 - tie) * share) ** w * ((1 - tie) * (1 - share)) ** l * tie ** t

    def one(n, share, tie):
        return sum(p for w, l, p in cells(n, share, tie) if p and reads(w, l, n) == "heard above")

    def more(share, tie):
        n, m, out = T.PAGE_CARDS, T.MORE_CARDS, one(T.PAGE_CARDS, share, tie)
        for w, l, p in cells(n, share, tie):
            if p and reads(w, l, n) == "not known by ear":
                out += p * sum(q for w2, l2, q in cells(m, share, tie) if q and reads(w + w2, l + l2, n + m) == "heard above")
        return out
    pooled = T.POWER["with_the_4_more"]
    for row, power in ((T.POWER, lambda s, t: one(T.PAGE_CARDS, s, t)), (pooled, more)):
        assert abs(power(0.5, 0) - row["above_when_equal"]) < 0.006
        for tie, field in ((0, "by_true_share"), (0.2, "tie_one_in_five")):
            for share, p in row[field].items():
                assert abs(power(float(share), tie) - p) < 0.006, (field, share)
    assert (T.POWER["cards"], pooled["cards"]) == (7, 11) and "6 times in 100" in T.POWER_NOTE


def test_the_pages_songs_are_drawn_from_the_tags_alone():
    tags = [f"t{i:02d}" for i in range(11)]
    order = T.song_order(tags)
    assert sorted(order) == tags != order and order == T.song_order(reversed(tags))
    assert T.page_songs(tags, tags) == order[:7] and T.page_songs(tags, tags, more=True) == order[7:]
    gone = set(order[1:3])
    has = [t for t in order if t not in gone]
    assert T.page_songs(tags, has) == has[:7] and T.page_songs(tags, has, more=True) == has[7:] and len(has) == 9
    assert T.page_songs(tags, order[:6]) == order[:6] and T.page_songs(tags, order[:6], more=True) == []
    with pytest.raises(SystemExit, match="BRDTK-thin"):
        T.page_songs(tags, order[:5])
    with pytest.raises(SystemExit):
        T.song_order(tags[1:])


def test_the_more_cards_wait_for_a_sealed_not_known_read_and_the_users_own_yes():
    for code in T.NOT_KNOWN_CELLS:
        e = {T.KEY_READ_OUT: {"code": code}, T.KEY_MORE_GO: {"go": True}}
        assert T.more_refusal(e, {"code": code}) is None
        assert T.KEY_MORE_GO in T.more_refusal({**e, T.KEY_MORE_GO: {"go": False}}, {"code": code})
        assert T.KEY_MORE_GO in T.more_refusal({T.KEY_READ_OUT: {"code": code}, T.KEY_B_GO: {"go": True}}, {"code": code})
        assert "once" in T.more_refusal({**e, T.KEY_READ_MORE: {"sha256": "0"}}, {"code": code})
        assert T.KEY_READ_OUT in T.more_refusal({T.KEY_MORE_GO: {"go": True}}, {"code": code})
        for read in (None, {}, {"code": "BRDTK-above"}, {"code": "BRDTK-void"}):
            assert "not known" in T.more_refusal(e, read)
    assert set(T.NOT_KNOWN_CELLS) == {c["code"] for c in T.BRDTK_TABLE if c["when"].startswith("not known")}


def test_the_boxes_leave_the_beside_share_only():
    a = {"a": {"closer": "A"}, "b": {"closer": "B", "controls_seen": True}, "c": {"closer": "tie", "preset_recognised": True},
         "d": {"closer": None}, "e": {"closer": "tie", "controls_seen": False}}
    assert T.unticked(a) == ["a", "e"]
    assert set(T.PAGE_ANSWER_V7) == {"closer", "close", "enough", "controls_seen", "preset_recognised", "note"}
    assert set(T.PAGE_ANSWER) - set(T.PAGE_ANSWER_V7) == {"di", "preset_heard_before_pick"} and "never decides" in T.PAGE_ANSWER["di"]


def test_the_rating_is_the_earlier_pages():
    pytest.importorskip("numpy")
    from learn import ear_vreal

    assert T.CLOSE_VALUES == ear_vreal.CLOSE_VALUE


def test_the_distinct_dry_presets():
    a = T.stub_settings()
    same = [a, {**a, T.OUTPUT: "3"}, {**a, "delay/delayActive": "true", "delay/delayMix": "0.4"}, {**a, T.COMP[1]: "0.9"}]     # an off knob
    assert T.distinct_dry(same, N) == 1 and T.distinct_dry([*same, {**a, T.EQ_BANDS[0]: "3"}], N) == 2
    odd = {**a, "cabParameters/sectionActive": "false"}                           # no such form: compared dry, as it is
    assert T.distinct_dry([odd, a], N) == 2 and T.distinct_dry([odd, {**odd, "delay/delayActive": "true"}], N) == 1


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


def test_centres_are_decided_a_class_at_a_time():
    good = fits(-0.3, -0.1)
    for bad in (fits(0.01, 0.2), fits(-0.3, 0.1), fits(-0.3, -0.1, usable=23)):
        assert T.centre_classes({"clean": bad, "crunch": good}) == ["crunch"]
        assert T.centre_classes({"clean": good, "crunch": bad}) == ["clean"]
    assert T.centre_classes({"clean": good, "crunch": good}) == ["clean", "crunch"]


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

OWED = T.C_FIXES_OWED


@pytest.fixture
def c_fixed(monkeypatch):
    """As if C2 and C3 were fixed: what else holds Phase C."""
    monkeypatch.setattr(T, "C_FIXES_OWED", ())


@pytest.mark.parametrize("rate", ["TKR-ok", "TKR-carry"])
def test_phase_c_is_shut_until_its_two_class_reads_are_fixed(tmp_path, rate):
    """C2 and C3, whatever the ledger says; A2's own fits and Phase B are not held by it."""
    assert [x[:2] for x in OWED] == ["C2", "C3"] and T.C_FIXES_OWED is OWED
    d = T.stub_draw(tmp_path)
    e = T.stub_entry("C", tmp_path)
    e[T.KEY_CHECK]["tkr"] = e[T.KEY_RECHECK]["tkr"] = rate
    e[T.KEY_B_GO]["rate_seen"] = e[T.KEY_C_GO]["rate_seen"] = True
    why = T.phase_refusal("C", e)
    assert "shut until these are fixed" in why and all(x in why for x in OWED)
    with pytest.raises(SystemExit, match="shut until"):
        T.require_phase("C", e)
    with pytest.raises(SystemExit, match="shut until"):
        T.require_fit(d["fits"][5], tmp_path, e)
    T.require_fit(d["a2"][0], tmp_path, e)
    assert [T.phase_refusal(p, e) for p in ("C0", "A1", "A2", "B")] == [None] * 4


def test_every_phase_needs_the_amendment_as_it_is():
    for phase in T.PHASES:
        e = T.stub_entry("C")
        for key in T.AMENDED:
            for wrong in ({k: v for k, v in e.items() if k != key}, {**e, key: {**e[key], "renders": 1}}, {**e, key: e[T.KEY]}):
                assert T.phase_refusal(phase, wrong) == f"origin/main's ledger does not hold this {key}"
        assert T.KEY in T.phase_refusal(phase, {**e, T.KEY: T.declaration()})    # the sealed row stays as it was


WHY = "orchestrator: do not ask for Phase B. The song's route did not finish"
FIXED = {"cause": "made up", "fix": "made up too"}
AGAIN = {"sha256": "0" * 64, "route": "search", "hold_b": None}


@pytest.mark.parametrize("tks", ["TKS-works", "TKS-flat", "TKS-open"])
def test_phase_b_is_held_by_a2s_song_until_its_fix_and_its_one_more_run_are_recorded(tks):
    """R2: whatever the user said, and whatever the cell. Only Phase B: A1, A2 and the census do not ask."""
    e = {**T.stub_entry("B"), T.KEY_TKS_GO: {"go": True, "code": tks}}

    def check(**hold):
        return {**e, T.KEY_CHECK: {"tkr": "TKR-ok", "tks": tks, "a1_sha256": "0", **hold}}
    assert T.phase_refusal("B", check(hold_b=None)) is None
    assert "does not say whether" in T.phase_refusal("B", check())
    for held in (WHY, "", False, 0):                                             # only null says that nothing holds it
        e2 = check(hold_b=held)
        assert T.KEY_HOLD_B in T.phase_refusal("B", e2)
        lifted = {**e2, T.KEY_HOLD_B: FIXED, T.KEY_SONG_AGAIN: AGAIN}
        assert T.phase_refusal("B", lifted) is None and "proposed" in T.phase_refusal("B", {**lifted, T.KEY_B_GO: {"go": False}})
        assert T.KEY_HOLD_B in T.phase_refusal("B", {**e2, T.KEY_SONG_AGAIN: AGAIN})                  # the run without the fix
        for no in (None, "fixed", True, {}, {"cause": "x"}, {"fix": "x"}, {"cause": "x", "fix": " "}, {"cause": True, "fix": True}):
            assert T.KEY_HOLD_B in T.phase_refusal("B", {**lifted, T.KEY_HOLD_B: no}), no
        assert "until it has run once more" in T.phase_refusal("B", {**e2, T.KEY_HOLD_B: FIXED})      # the fix without the run
        assert "until it has run once more" in T.phase_refusal("B", {**lifted, T.KEY_SONG_AGAIN: None})
        for no in ("ok", True, {}, {**AGAIN, "sha256": ""}, {**AGAIN, "sha256": None}, *({k: v for k, v in AGAIN.items() if k != gone}
                                                                                          for gone in AGAIN)):
            assert "does not hold sha256, route, hold_b" in T.phase_refusal("B", {**lifted, T.KEY_SONG_AGAIN: no}), no
        for no in ({"route": "fallback"}, {"route": None}, {"hold_b": WHY}, {"hold_b": ""}, {"route": "fallback", "hold_b": WHY}):
            assert "second run holds Phase B" in T.phase_refusal("B", {**lifted, T.KEY_SONG_AGAIN: {**AGAIN, **no}}), no
        assert T.phase_refusal("A2", e2) is None and T.page_refusal(e2, True)
    assert WHY in T.phase_refusal("B", check(hold_b=WHY))


def test_the_hold_is_said_before_the_users_yes_is_asked_for():
    e = T.stub_entry("B")
    e[T.KEY_CHECK]["hold_b"] = WHY
    assert WHY in T.phase_refusal("B", {k: v for k, v in e.items() if k != T.KEY_B_GO})


def test_the_song_runs_once_more_only_after_a_recorded_fix_and_a2s_own_steps():
    def rec(*ds, faults=(), hold_b=WHY):
        return {"units": units(*(("clean", d) for d in ds)), "faults": list(faults), "hold_b": hold_b}
    e = {T.KEY_HOLD_B: FIXED}
    for ds in ((-0.2, -0.2), (0.0, 0.0), (0.2, 0.0), (-0.07, 0.0, 0.0)):
        assert T.song_again_refusal(rec(*ds), e) is None
    assert "already" in T.song_again_refusal(rec(-0.2, -0.2), e, done=True)
    for none in (None, rec(-0.2, -0.2, hold_b=None), {**rec(-0.2, -0.2), "hold_b": None}):
        assert "only after A2 held" in T.song_again_refusal(none, e)
    assert "TKS-more" in T.song_again_refusal(rec(-0.07, 0.0), e)
    assert "TKS-fault" in T.song_again_refusal(rec(-0.07, None, faults=["x"]), e)
    for no in ({}, None, {T.KEY_HOLD_B: {"cause": "x", "fix": ""}}):
        assert T.KEY_HOLD_B in T.song_again_refusal(rec(-0.2, -0.2), no)


def test_phase_b_waits_for_the_users_yes_and_phase_c_for_brdi_1_and_the_user(c_fixed):
    e = {T.KEY: T.declaration(v1=True), T.KEY_AMEND: T.amendment(), T.KEY_AMEND_2: T.amendment(T.KEY_AMEND_2),
         T.KEY_AMEND_3: T.amendment(T.KEY_AMEND_3), T.KEY_AMEND_4: T.amendment(T.KEY_AMEND_4), T.KEY_AMEND_5: T.amendment(T.KEY_AMEND_5),
         T.KEY_AMEND_6: T.amendment(T.KEY_AMEND_6), T.KEY_AMEND_7: T.amendment(T.KEY_AMEND_7), T.KEY_PAGE_RULES: T.amendment(T.KEY_PAGE_RULES)}
    assert "does not hold this" in T.phase_refusal("C0", {}) and "does not hold this" in T.phase_refusal(
        "C0", {**e, T.KEY: {**e[T.KEY], "renders": 1}})
    assert T.phase_refusal("C0", e) is None and T.KEY_RECIPE in T.phase_refusal("A1", e)
    e[T.KEY_RECIPE] = {"recipe_sha256": "r", "factory_sha256": "f"}
    assert T.phase_refusal("A1", e) == f"{T.KEY_RECIPE_2} is not sealed" == T.phase_refusal("A2", e)
    e[T.KEY_RECIPE_2] = {"recipe_sha256": "r2"}
    assert T.phase_refusal("A1", e) == f"{T.KEY_RECIPE_3} is not sealed" == T.phase_refusal("A2", e)
    e[T.KEY_RECIPE_3] = {"recipe_sha256": "r3"}
    assert T.KEY_FIT_DRAW in T.phase_refusal("A1", e) and T.KEY_FIT_DRAW in T.phase_refusal("A2", e)
    e[T.KEY_FIT_DRAW] = {"sha256": "d"}                                          # A1 reads on the draw's units
    assert T.phase_refusal("A1", e) is None and T.phase_refusal("A2", e) == f"{T.KEY_READINGS} is not sealed" == T.phase_refusal("B", e)
    e[T.KEY_READINGS] = {"a1_sha256": "a", "late_check_sha256": "l"}
    assert T.phase_refusal("A1", e) is None and T.phase_refusal("A2", e) is None and "TKR-ok" in T.phase_refusal("B", e)
    e[T.KEY_CHECK] = {"tkr": "TKR-ok", "tks": "TKS-works", "hold_b": None}
    good = {"tkr": "TKR-ok", "same_config": True, "a1_sha256": "v"}
    for no in (None, {}, {**good, "a1_sha256": ""}, {**good, "tkr": "TKR-carry"}, {**good, "tkr": "TKR-fault"}, {**good, "same_config": False},
               {k: v for k, v in good.items() if k != "same_config"}):
        for phase in ("B", "C"):
            assert "recheck" in T.phase_refusal(phase, {**e, T.KEY_RECHECK: no}), no
        assert T.phase_refusal("A1", {**e, T.KEY_RECHECK: no}) is None            # the recheck itself runs under A1's guard
    e[T.KEY_RECHECK] = good
    assert "proposed" in T.phase_refusal("B", e) and "brdi-1" in T.phase_refusal("C", e)
    e[T.KEY_B_GO] = {"go": False}
    assert "proposed" in T.phase_refusal("B", e)
    e[T.KEY_B_GO] = {"go": True}
    assert T.phase_refusal("B", e) is None and "brdi-1" in T.phase_refusal("C", e)
    e[T.KEY_BRDI_OUT] = {"code": "x"}
    assert "held" in T.phase_refusal("C", e)
    e[T.KEY_C_GO] = {"go": True}
    assert T.phase_refusal("C", e) is None
    e[T.KEY_CHECK]["tkr"] = "TKR-carry"
    assert "The sealed one is TKR-carry" in T.phase_refusal("B", e)              # the recheck must read the same cell
    e[T.KEY_RECHECK] = {**good, "tkr": "TKR-carry"}                              # back to the user with the rate first
    assert "measured rate" in T.phase_refusal("B", e) and "measured rate" in T.phase_refusal("C", e)
    e[T.KEY_B_GO]["rate_seen"] = True
    assert T.phase_refusal("B", e) is None


@pytest.mark.parametrize("phase,go", [("B", T.KEY_B_GO), ("C", T.KEY_C_GO)])
@pytest.mark.parametrize("cell", ["TKS-flat", "TKS-open"])
def test_phases_b_and_c_take_the_users_choice_after_flat_or_open_with_their_own_go(c_fixed, phase, go, cell):
    e = T.stub_entry("C")
    assert T.phase_refusal(phase, e) is None                                     # TKS-works
    e[T.KEY_CHECK]["tks"] = cell
    assert T.KEY_TKS_GO in T.phase_refusal(phase, e)
    for no in (True, "yes", {"go": False, "code": cell}, {"go": True}, {"go": True, "code": "TKS-works"}):
        e[T.KEY_TKS_GO] = no
        assert T.KEY_TKS_GO in T.phase_refusal(phase, e)
    e[T.KEY_TKS_GO] = {"go": True, "code": cell}
    assert T.phase_refusal(phase, e) is None
    assert go in T.phase_refusal(phase, {k: v for k, v in e.items() if k != go})  # the choice is not the go
    for other in ("TKS-more", "TKS-fault", None):
        assert T.phase_refusal(phase, {**e, T.KEY_CHECK: {"tks": other}, T.KEY_TKS_GO: {"go": True, "code": other}})


@pytest.mark.parametrize("tks", ["TKS-works", "TKS-flat", "TKS-open"])
def test_phase_c_stays_shut_without_brdi_1_or_its_own_go(c_fixed, tks):
    e = {**T.stub_entry("C"), T.KEY_CHECK: {"tkr": "TKR-ok", "tks": tks}, T.KEY_TKS_GO: {"go": True, "code": tks}}
    assert T.phase_refusal("C", e) is None
    assert "brdi-1" in T.phase_refusal("C", {k: v for k, v in e.items() if k != T.KEY_BRDI_OUT})
    assert T.KEY_C_GO in T.phase_refusal("C", {k: v for k, v in e.items() if k != T.KEY_C_GO})    # phase B's go is there
    assert T.KEY_C_GO in T.phase_refusal("C", {**e, T.KEY_C_GO: {"go": False}})
    alone = {k: v for k, v in e.items() if k not in (T.KEY_BRDI_OUT, T.KEY_B_GO, T.KEY_C_GO)}
    assert T.phase_refusal("C", alone) and T.phase_refusal("B", alone)


# --- the guards --------------------------------------------------------------------------------------------------------------------

def test_survey6_blocks_the_page():
    e = T.stub_entry("B")
    assert T.page_refusal(e, True) is None
    for no in (False, None, "yes", 1):
        assert "survey6" in T.page_refusal(e, no)
    assert "proposed" in T.page_refusal({**e, T.KEY_B_GO: {"go": False}}, True)
    assert "does not hold this" in T.page_refusal({}, True)


def test_survey6s_flag_follows_its_sealed_answers(tmp_path):
    sealed = {**T.stub_entry("B"), T.KEY_BRDI_ANSWERS: {"sha256": SHA}}
    flag = T.path_of("survey6_flag", tmp_path)
    flag.parent.mkdir(parents=True)
    good = {"answered": True, "answers_sha256": SHA}
    for text in (None, "", "[]", "{}", '{"answered": true}', json.dumps({**good, "answered": False}), json.dumps({**good, "answered": "true"}),
                 json.dumps({**good, "answers_sha256": "0"})):
        if text is not None:
            flag.write_text(text)
        assert T.survey6_done(tmp_path, sealed) is False
        with pytest.raises(SystemExit, match="survey6"):
            T.require_page(tmp_path, sealed)
    flag.write_text(json.dumps(good))
    assert T.survey6_done(tmp_path, sealed) is True and T.require_page(tmp_path, sealed) is None
    for no in (None, {}, {"sha256": None}, {"sha256": "0"}, SHA):                # his word that he is done is not enough
        assert T.survey6_done(tmp_path, {**sealed, T.KEY_BRDI_ANSWERS: no}) is False
    flag.write_text('{"answered": true, "answers_sha256": null}')
    assert T.survey6_done(tmp_path, {**sealed, T.KEY_BRDI_ANSWERS: {"sha256": None}}) is False


def test_no_render_starts_while_the_user_is_at_the_plugin(tmp_path):
    assert T.quiet_refusal(tmp_path) is None
    T.stub_songs(tmp_path)
    e, path = T.stub_entry("B", tmp_path), T.path_of("quiet", tmp_path)
    T.require_song(T.STUB_TAGS[3], None, tmp_path, e)
    for text in ('{"quiet": true}', "", "[]", "{}", '{"quiet": "false"}', '{"quiet": null}'):
        path.write_text(text)
        with pytest.raises(SystemExit, match="quiet.json"):
            T.require_song(T.STUB_TAGS[3], None, tmp_path, e)
        with pytest.raises(SystemExit, match="quiet.json"):
            T.require_quiet(tmp_path)
    path.write_text('{"quiet": false}')
    T.require_song(T.STUB_TAGS[3], None, tmp_path, e)


def test_a_song_that_is_no_check_has_one_more_run_only_after_a_stop_with_its_cause():
    tags, other = T.STUB_TAGS, T.STUB_TAGS[3]
    seal, passes = {T.KEY_PRE: {"tkp": OK, "sha256": SHA}}, {("first", 1): (OK, SHA)}

    def why(stop, pass2=True, entry=seal):
        return T.song_refusal(other, tags, (), entry, passes, pass2, stop)
    stop = {"fault_sha256": "0", "cause": True, "again": False, "second": False}
    assert why(stop) is None and why({**stop, "again": True}) is None            # a run that resumes reads it
    assert "did not stop" in why(None) and "is not recorded" in why({**stop, "cause": False}) and "stopped twice" in why({**stop, "second": True})
    assert "does not hold TKP-ok" in why(stop, entry={})                         # the check comes first, whatever stopped
    assert "one more pass follows" in T.song_refusal(tags[0], tags, (), seal, passes, True, stop)    # a check's is TKP's


def test_a_stop_and_its_cause_are_read_from_the_files(tmp_path):
    tag = T.STUB_TAGS[3]
    one, two = (T.path_of(n, tmp_path, tag=tag) for n in ("song", "song_pass2"))

    def put(folder, name, text="{}"):
        folder.mkdir(parents=True, exist_ok=True)
        (folder / T.RUN_FILES[name]).write_text(text)

    def reads():
        return T.run_state(tag, tmp_path), T.counted_folder(tag, tmp_path)
    assert T.stored_stop(tag, tmp_path) is None and reads() == ("open", one)
    put(one, "fault")
    assert reads() == ("stopped", one)
    cause = T.path_of("cause", tmp_path, tag=tag)
    cause.parent.mkdir(parents=True)
    good = T.cause_doc(tag, tmp_path, "made up")
    assert T.record_problems("cause", good) == []
    for doc in ("", "[]", json.dumps({**good, "cause": " "}), json.dumps({**good, "cause": None}), json.dumps({**good, "tag": "x"}),
                json.dumps({**good, "fault_sha256": "0"}), json.dumps(T.cause_doc(tag, tmp_path))):
        cause.write_text(doc)
        assert T.stored_stop(tag, tmp_path)["cause"] is False, doc
    cause.write_text(json.dumps(good))
    assert T.stored_stop(tag, tmp_path) == {"fault_sha256": good["fault_sha256"], "cause": True, "again": False, "second": False}
    put(two, "route")
    assert reads() == ("done", two)
    (two / T.RUN_FILES["route"]).unlink()
    put(two, "fault")
    assert reads() == ("no_card", two)
    for f in (one, two):
        (f / T.RUN_FILES["fault"]).unlink()
    put(one, "route")
    assert reads() == ("done", one)


def test_the_song_guard_reads_the_sealed_files(tmp_path):
    first, lead, other = T.STUB_TAGS[0], T.STUB_TAGS[4], T.STUB_TAGS[2]

    def ask(tag, **kw):
        T.require_song(tag, data=tmp_path, entry=T.stub_entry("B", tmp_path), **kw)
    with pytest.raises(SystemExit, match="now_entry"):
        ask(first)
    T.stub_songs(tmp_path, [lead], None, None)
    ask(first)
    with pytest.raises(SystemExit, match="the first check"):
        ask(lead)
    T.stub_songs(tmp_path, [lead], "TKP-hold", None)
    with pytest.raises(SystemExit, match=T.KEY_PRE_FIX["first"]):
        ask(first, folder=T.path_of("song_pass2", tmp_path, tag=first))
    T.stub_songs(tmp_path, [lead], "TKP-fault", None)
    assert T.counted_folder(first, tmp_path) == T.path_of("song", tmp_path, tag=first)
    ask(first, folder=T.path_of("song_pass2", tmp_path, tag=first))
    two = T.path_of("pre_pass2", tmp_path, tag=first)
    two.write_text(json.dumps(T.stub_pre(first, "first", OK, 2)))
    assert T.counted_folder(first, tmp_path) == T.path_of("song_pass2", tmp_path, tag=first)
    ask(lead)
    with pytest.raises(SystemExit, match="the lead check"):
        ask(other)
    T.stub_songs(tmp_path, [lead], None, OK)
    ask(other)
    e = T.stub_entry("B", tmp_path)
    two.write_text(json.dumps({**T.stub_pre(first, "first", OK, 2), "renders": 10}))                       # changed after the seal
    with pytest.raises(SystemExit, match="is not the one"):
        T.require_song(other, None, tmp_path, e)
    for wrong in ((first, "first", OK, 1), (first, "lead", OK, 2), (other, "first", OK, 2)):               # another pass, check or song
        two.write_text(json.dumps(T.stub_pre(*wrong)))
        with pytest.raises(SystemExit, match=r"json: its (pass|check|tag) is"):
            ask(other)
    two.unlink()
    now = T.path_of("now_entry", tmp_path)
    now.write_text(now.read_text() + " ")
    with pytest.raises(SystemExit, match=f"not the one {T.KEY_NOW} sealed"):
        T.require_song(first, None, tmp_path, e)
    now.write_text("{}")
    with pytest.raises(SystemExit, match="on Lead"):
        T.sealed_now(tmp_path, {T.KEY_NOW: {"entry_sha256": __import__("hashlib").sha256(b"{}").hexdigest()}})


def test_the_guards_read_origin_mains_ledger(monkeypatch, c_fixed):
    for phase in T.PHASES:
        monkeypatch.setattr(T, "board_entry", lambda: None)
        with pytest.raises(SystemExit):
            T.require_phase(phase)
        monkeypatch.setattr(T, "board_entry", lambda: T.stub_entry(phase))
        T.require_phase(phase)


def test_only_a2s_song_runs_under_a2_and_only_in_the_checks_folder(tmp_path):
    mine, other = T.a2_song(T.STUB_TAGS), T.STUB_TAGS[5]

    def folder(name, tag):
        return T.path_of(name, tmp_path, tag=tag)
    assert T.song_phase(mine, None, tmp_path, mine) == T.song_phase(mine, folder("song", mine), tmp_path) == "B"
    assert T.song_phase(mine, folder("check_song", mine), tmp_path, mine) == "A2"
    assert T.song_phase(mine, folder("check_song_again", mine), tmp_path, mine) == "A2"
    for tag, named in ((other, mine), (mine, None)):
        with pytest.raises(SystemExit, match="not A2's song"):
            T.song_phase(tag, folder("check_song_again", tag), tmp_path, named)
    for tag, where, named in ((other, folder("check_song", other), mine), (mine, folder("check_song", mine), None),
                              (mine, folder("check_song", other), mine), (mine, tmp_path, mine)):
        with pytest.raises(SystemExit):
            T.song_phase(tag, where, tmp_path, named)
    for phase in ("A2", "B"):                                                    # before and after the user's yes
        e = T.stub_entry(phase)
        T.require_song(mine, folder("check_song", mine), tmp_path, e)
        for tag in T.STUB_TAGS[1:]:
            with pytest.raises(SystemExit, match="not A2's song"):
                T.require_song(tag, folder("check_song", tag), tmp_path, e)
    with pytest.raises(SystemExit, match="proposed|TKR-ok"):
        T.require_song(mine, None, tmp_path, T.stub_entry("A2"))
    T.stub_songs(tmp_path)
    T.require_song(other, None, tmp_path, T.stub_entry("B", tmp_path))
    assert T.song_phase(other, folder("song_pass2", other), tmp_path) == "B"
    with pytest.raises(SystemExit, match="not a check's song"):
        T.require_song(other, folder("song_pass2", other), tmp_path, T.stub_entry("B", tmp_path))


def draw():
    ids = {c: [f"{c}{i}" for i in range(15)] for c in T.CLASSES}
    return {"drawn": ids, "reserve": {"clean": ["clean15"], "crunch": []},
            "fits": [{"unit": u, "cls": c, "channel": ch} for c in T.CLASSES for u in ids[c] for ch in T.CHANNELS],
            "a2": [{"unit": ids[c][0], "cls": c, "channel": "rhythm"} for c in T.CLASSES]}


def test_a_fit_runs_under_a2_only_for_the_checks_units():
    d = draw()

    def row(unit, channel="rhythm"):
        return {"unit": unit, "cls": unit.rstrip("0123456789"), "channel": channel}

    def a2(*ds, faults=()):
        return {"units": units(*ds), "faults": list(faults)}
    more = a2(("clean", -0.07), ("crunch", 0.0))
    assert T.fit_phase(row("clean0"), d) == "A2" and T.fit_phase(row("clean0", "lead"), d) == "C"
    assert T.fit_phase(row("clean1"), d) == "C" and T.fit_phase(row("clean1"), d, more) == "A2"
    assert T.fit_phase(row("crunch1"), d, more) == T.fit_phase(row("clean1", "lead"), d, more) == "C"
    assert T.fit_phase(row("clean1"), d, a2(("clean", 0.2), ("crunch", 0.06))) == "C"             # TKS-open: no more renders
    assert T.fit_phase(row("clean1"), d, a2(("clean", -0.07), ("crunch", 0.0), faults=["x"])) == "C"
    assert T.fit_phase(row("clean15"), d) == "C"
    with pytest.raises(SystemExit):
        T.fit_phase(row("crunch99"), d)


def test_the_fits_guard_reads_the_sealed_draw_and_a2s_last_record(c_fixed, tmp_path):
    with pytest.raises(SystemExit, match="no draw"):
        T.sealed_draw(tmp_path, T.stub_entry("A2"))
    d = T.stub_draw(tmp_path)
    e, third = T.stub_entry("A2", tmp_path), T.next_row(d)
    assert T.sealed_draw(tmp_path, e) == d
    T.require_fit(d["a2"][0], tmp_path, e)
    with pytest.raises(SystemExit):
        T.require_fit(third, tmp_path, e)                                        # held until brdi-1 and the user's go
    a2 = T.path_of("a2", tmp_path)
    a2.parent.mkdir(parents=True)
    a2.write_text(json.dumps({"units": units(("clean", -0.07), ("crunch", 0.0)), "faults": []}))
    T.require_fit(third, tmp_path, e)                                            # TKS-more
    T.require_fit(d["fits"][5], tmp_path, T.stub_entry("C", tmp_path))
    with pytest.raises(SystemExit, match="sealed"):
        T.require_fit(d["a2"][0], tmp_path, T.stub_entry("A2"))                  # another draw.json than the sealed one


def test_every_guarded_function_is_declared_and_says_its_phase():
    for unit, funcs in T.GUARDS.items():
        sigs = {s.split("(")[0]: w for s, w in T.SIGNATURES[unit].items()}
        for f, (guard, phase) in funcs.items():
            assert callable(getattr(T, guard))
            assert f"Refuses by {phase or ''}" in sigs[f], f"{unit}.{f}"
        assert {f for f, w in sigs.items() if "Refuses by" in w} == set(funcs)
    assert {"write_key", "stage_files", "match", "cards", "seal_doc", "install"} == {
        f for f, (g, _) in T.GUARDS["board_tk_page"].items() if g == "require_page"}


GOOD = """
from learn import board_tk as T
from learn.board_tk import require_page


def check(data=None, rerun=False):
    '''Phase A1.'''
    from learn import board_tk as B
    from learn import not_merged_yet
    import json
    B.require_phase("A1")
    return 1


def cards(data=None):
    require_page(data)
    return 1


def song(tag, data=None, folder=None):
    T.require_song(tag, folder=folder, data=data)
    return 1
"""


def guarded(tmp_path, monkeypatch, text, n=itertools.count()):
    monkeypatch.setitem(T.GUARDS, "fake_guarded", {
        "check": ("require_phase", "A1"), "cards": ("require_page", None), "song": ("require_song", None)})
    p = tmp_path / f"fake_{next(n)}.py"                                          # a new file each, for inspect's cache
    p.write_text(text)
    spec = importlib.util.spec_from_file_location("learn.fake_guarded", p)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return T.guard_problems(m)


def test_a_module_that_calls_its_guards_first_passes(tmp_path, monkeypatch):
    assert guarded(tmp_path, monkeypatch, GOOD) == []


A1_CALL = '    B.require_phase("A1")\n'


@pytest.mark.parametrize("old,new,why", [
    (A1_CALL, '    x = 1\n' + A1_CALL, "first"),                                 # work before it
    (A1_CALL + "    return 1\n", "    json.dumps(1)\n" + A1_CALL, "first"),      # after the work
    (A1_CALL, '    if rerun:\n        B.require_phase("A1")\n', "first"),        # only on one branch
    (A1_CALL, '    try:\n        B.require_phase("A1")\n    except SystemExit:\n        pass\n', "first"),
    (A1_CALL, '    rerun and B.require_phase("A1")\n', "first"),
    (A1_CALL, '    # B.require_phase("A1")\n', "first"),
    (A1_CALL, '    B.phase_refusal("A1", None)\n', "first"),
    (A1_CALL, '    B.require_phase("A1", B.stub_entry("A1"))\n', "entry"),       # a made-up entry
    (A1_CALL, '    B.require_phase("A1", entry=data)\n', "entry"),
    (A1_CALL, '    B.require_phase(*["A1"])\n', "unpacks"),
    (A1_CALL, '    B.require_phase()\n', "wrongly"),
    (A1_CALL, '    B.require_phase("A2")\n', "phase A1"),
    (A1_CALL, '    B.require_phase(data)\n', "phase A1"),
    ("    require_page(data)\n", "    require_page()\n", "its own data"),
    ("folder=folder, ", "", "its own folder"),
    ("from learn.board_tk import require_page\n", "def require_page(data): pass\n", "first"),        # not the real guard
    ("def cards(", "@(lambda f: f)\ndef cards(", "plain function"),
    ("def cards(data=None):\n    require_page(data)\n    return 1\n", "cards = lambda data=None: require_page(data)\n",
     "plain function"),
    ("def cards(", "def other(", "no cards"),
])
def test_a_guard_that_does_not_come_first_is_caught(tmp_path, monkeypatch, old, new, why):
    assert GOOD.count(old) == 1
    got = guarded(tmp_path, monkeypatch, GOOD.replace(old, new))
    assert len(got) == 1 and why in got[0], got


def test_a_function_that_passes_refuses_before_it_writes(tmp_path, monkeypatch):
    """GUARD_FORM by behaviour: with a refusing ledger nothing after the guard runs."""
    text = GOOD.replace("    return 1\n", "    open(data, 'w').close()\n")
    assert guarded(tmp_path, monkeypatch, text) == []
    ns = {}
    exec(text.replace("    from learn import not_merged_yet\n", ""), ns)
    monkeypatch.setattr(T, "board_entry", lambda: {})
    out = tmp_path / "written"
    for f, args in (("check", (out,)), ("cards", (out,)), ("song", ("t", out))):
        with pytest.raises(SystemExit):
            ns[f](*args)
    assert not out.exists()


@pytest.mark.parametrize("phase,go", [("B", T.KEY_B_GO), ("C", T.KEY_C_GO)])
def test_only_a_true_go_opens_a_phase(c_fixed, phase, go):
    e = T.stub_entry("C")
    for no in ("yes", 1, "true", None, [True]):
        assert go in T.phase_refusal(phase, {**e, go: {"go": no}}), no
        assert T.KEY_TKS_GO in T.phase_refusal(phase, {
            **e, T.KEY_CHECK: {"tkr": "TKR-ok", "tks": "TKS-open"}, T.KEY_TKS_GO: {"go": no, "code": "TKS-open"}})
    assert T.phase_refusal(phase, {**e, go: {"go": True}}) is None


@pytest.mark.parametrize("phase,go", [("B", T.KEY_B_GO), ("C", T.KEY_C_GO)])
def test_b_and_c_need_a_renderer_that_passed(c_fixed, phase, go):
    e = T.stub_entry("C")
    for tkr_ in ("TKR-fault", "TKR-key-stop", None, "x"):
        for tks in ("TKS-works", "TKS-open"):
            assert "TKR-ok" in T.phase_refusal(phase, {
                **e, T.KEY_CHECK: {"tkr": tkr_, "tks": tks}, T.KEY_TKS_GO: {"go": True, "code": tks}})
    assert "TKR-ok" in T.phase_refusal(phase, {**e, T.KEY_CHECK: {"tks": "TKS-works"}})
    carry = {**e, T.KEY_CHECK: {"tkr": "TKR-carry", "tks": "TKS-works", "hold_b": None}, go: {"go": True, "rate_seen": True},
             T.KEY_RECHECK: {**e[T.KEY_RECHECK], "tkr": "TKR-carry"}}
    assert T.phase_refusal(phase, carry) is None


def test_brdi_1s_outcome_key_is_its_own():
    from learn import board_dial as D

    assert T.KEY_BRDI_OUT == D.KEY_READ_OUT and T.KEY_DIAL_RELEASED == D.KEY_RELEASED and T.KEY_BRDI_ANSWERS == D.KEY_READ


def test_the_released_tags_are_the_ledgers():
    doc = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    tags = T.released_tags(next(t for t in doc["tests"] if t.get("test_id") == "board"))
    assert len(tags) == 11 and T.a2_song(tags) == tags[0]
    for e in (None, {}, {T.KEY_DIAL_RELEASED: {"songs": {"t": {}}}}):
        with pytest.raises(SystemExit):
            T.released_tags(e)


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


def test_a_distinct_unit_is_a_capture():
    rows = [{"unit": u, "cls": c} for u, c in (
        ("s/a#x2", "crunch"), ("s/a#x1", "crunch"), ("s/b#x1", "crunch"), ("s/b#x2", "clean"), ("s/c#x1", "clean"),
        ("s/d", "crunch"))]
    kept, dropped = T.distinct_units(rows)
    assert [(r["unit"], r["cls"]) for r in kept] == [
        ("s/b#x2", "clean"), ("s/c#x1", "clean"), ("s/a#x1", "crunch"), ("s/d", "crunch")]
    assert {d["unit"] for d in dropped} == {"s/a#x2", "s/b#x1"}
    assert [d["unit"] for d in dropped if "clean" in d["why"]] == ["s/b#x1"]
    assert T.distinct_units(rows[::-1]) == (kept, dropped)
    caps = [T.capture_of(r["unit"]) for r in kept]
    assert len(caps) == len(set(caps))


def test_a_capture_is_brd_dials():
    from learn import board_dial as D

    assert all(T.capture_of(u) == D.capture_base(u) for u in ("s/a#x1", "s/a", "s/a#x#y"))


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
        p = T.path_of(name, tmp_path, tag="t", unit="set/u#x1", channel="lead", cls="clean")
        assert tmp_path / "board-tk" in p.parents
    assert len(set(T.FILES.values())) == len(T.FILES)
    assert T.path_of("fit", tmp_path, unit="set/u#x1", channel="lead", cls="clean").name == "clean__set__u#x1__lead.json"
    assert {"a1_rerun", "a2_rerun", "a2_reread"} <= set(T.FILES)


def test_a_record_from_another_start_is_not_taken_up():
    rec = {"given_sha256": "g", "input_sha256": "i"}
    assert T.resume_refusal(rec, "g") is None and T.resume_refusal(rec, "g", "i") is None
    assert "given" in T.resume_refusal(rec, "h", "i") and "input" in T.resume_refusal(rec, "g", "j")
    assert "given" in T.resume_refusal({}, "g")
    assert all("given_sha256" in T.SCHEMAS[n][1] for n in ("start", "search", "route"))


def test_the_seals_fields_are_named_once():
    assert T.SEAL_FIELDS[T.KEY_RECIPE] == ("recipe_sha256", "factory_sha256")
    assert T.SEAL_FIELDS[T.KEY_CHECK] == ("tkr", "tks", "hold_b", "a1_sha256")
    from learn import tk_render

    assert tk_render.SEAL_A1 == "a1_sha256"                                      # tk_render reads the last field, and is hashed
    assert set(T.SEAL_FIELDS) <= set(T.KEYS) | set(T.USER_KEYS) | set(T.LATER_KEYS)
    e = T.stub_entry("C")                                                        # the made-up entry has what the units read
    assert all(f in e[k] for k, fields in T.SEAL_FIELDS.items() if k in e for f in fields)
    assert "a1_sha256" not in json.dumps(T.declaration())                        # an interface: main's sealed row stays valid
    sigs = T.SIGNATURES["tk_render"]
    for name, field in (("check_recipe", "recipe_sha256"), ("load_factory", "factory_sha256"), ("load_config", "a1_sha256")):
        assert field in next(w for s, w in sigs.items() if s.startswith(name + "("))


def test_a_render_sends_every_writable_control():
    text = T.SIGNATURES["tk_render"]["TkRenderer.render(self, di32, select, x)"]
    assert "explicitly on every render, the priming one included" in text and "differences" not in text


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


def test_the_stub_is_silent_like_the_plugin():
    np = pytest.importorskip("numpy")
    di, loud, quiet = np.ones(8, np.float32), {("a", "b"): "1"}, {("a", "b"): "0"}

    def gain(x):
        return float(x[("a", "b")])
    r = T.StubRenderer(gain)
    with pytest.raises(T.Silent):
        r.render(di, 0, quiet)
    r = T.StubRenderer(gain)
    r.render(di, 0, loud)
    assert not r.render(di, 0, quiet).any()                                      # later: returned, the judge says inf
    assert T.stub_judge()(np.zeros(8))[0] == math.inf
    assert not T.StubRenderer(gain).render(np.zeros(8), 0, loud).any()           # a silent input is not a fault


def test_a_session():
    np = pytest.importorskip("numpy")
    di, loud, quiet = np.ones(8, np.float32), {("a", "b"): "1"}, {("a", "b"): "0"}
    made = []

    def make():
        made.append(T.StubRenderer(lambda x: float(x[("a", "b")])))
        return made[-1]
    s = T.Session(make, di, loud)
    assert s.render(loud).all() and not s.render(quiet).any() and s.render(loud).all()
    s.close()
    assert s.renders == 4 and len(made) == 1 and made[0].closed and [r.renders for r in made] == [4]
    made.clear()
    s = T.Session(make, di, loud, "fresh")
    assert s.renders == 0 and s.render(loud).all() and not s.render(quiet).any() and s.render(loud).all()
    s.close()
    assert s.renders == sum(r.renders for r in made) == 5 and len(made) == 3 and all(r.closed for r in made)
    made.clear()
    for mode in ("reuse", "fresh"):                                              # the plugin did not start
        with pytest.raises(T.Silent):
            T.Session(make, di, quiet, mode).render(quiet)
    assert all(r.closed for r in made)
    with pytest.raises(ValueError):
        T.Session(make, di, loud, "warm")


def test_the_stub_preset_is_whole():
    s = T.stub_settings("lead", **{T.OUTPUT: "-1"})
    assert set(s) == set(MANIFEST) - set(T.keys_of(T.NEVER)) and s[T.OUTPUT] == "-1" and T.channel_of(s) == "lead"
    assert all(isinstance(v, str) for v in s.values()) and T.start_refusal(s) is None
    f = T.stub_factory()
    assert T.record_problems("factory", f) == [] and set(f["neutral"]) == set(T.SEARCHED)


@pytest.mark.parametrize("unit", ["tk_render", "tk_route", "tk_fit", "board_tk_now"])
def test_the_stand_ins_have_the_declared_parameters(unit):
    m, tables = T.stub_unit(unit), [t for t in (T.SIGNATURES, T.SIGNATURES_B) if unit in t]
    assert all(p.startswith("no ") for t in tables for p in T.signature_problems(m, t))
    assert {k for k, v in vars(m).items() if callable(v)} <= {s.split("(")[0].split(".")[0] for t in tables for s in t[unit]}


def test_ub1s_interface_is_kept_apart_until_it_is_in():
    assert set(T.SIGNATURES_B) == {"tk_route"}
    for s, what in T.SIGNATURES_B["tk_route"].items():
        ast.parse(f"def {s}: pass")
        assert what and "Refuses by" not in what
    changed = {s.split("(")[0]: s for s in T.SIGNATURES_B["tk_route"]}
    for s in T.SIGNATURES["tk_route"]:                                           # a changed function only gains parameters with a default
        if s.split("(")[0] in changed:
            was, now = T._params("(" + s.split("(", 1)[1]), T._params("(" + changed[s.split("(")[0]].split("(", 1)[1])
            assert now[:len(was)] == was


def test_ub3_can_be_coded_on_the_stand_ins(monkeypatch, tmp_path):
    """UB3's runner and page, written as they would be, on the stand-ins alone: the first song, its check, the Lead check, the rest."""
    lead = T.STUB_TAGS[6]
    does = {T.STUB_TAGS[2]: "tame_level", T.STUB_TAGS[3]: "same", T.STUB_TAGS[0]: "fault", T.STUB_TAGS[8]: "fault"}
    T.install_stubs(monkeypatch, "tk_route", "board_tk_now", phase="B", data=tmp_path, songs=does)
    from learn import board_tk_now, tk_route

    checks = T.stub_songs(tmp_path, [lead], None, None)
    entry = board_tk_now.load_entry(tmp_path, T.board_entry())
    assert set(entry) == set(T.STUB_TAGS) and [t for t in entry if entry[t]["channel"] == "lead"] == [lead]
    assert all(T.record_problems("preset", r) == [] for r in entry.values())

    def check(name, pass2=False):
        tag = checks[name]
        rec = tk_route.checked_route(tag, entry[tag]["settings"], entry[tag]["cls"], data=tmp_path, pass2=pass2)
        doc = tk_route.pre_doc(tag, name, tmp_path, pass2)
        assert T.record_problems("pre", doc) == []
        T._stub_write(T.path_of("pre_pass2" if pass2 else "pre", tmp_path, tag=tag), doc)
        return rec, T.tkp_code(doc)
    with pytest.raises(SystemExit):
        check("lead")
    assert check("first") == (None, "TKP-fault") == check("first")               # never tried again in that folder
    with pytest.raises(SystemExit):
        check("lead")
    T.install_stubs(monkeypatch, "tk_route", phase="B", data=tmp_path, songs={**does, T.STUB_TAGS[0]: None})
    from learn import tk_route

    assert check("first", True)[1] == "TKP-ok" and check("lead")[1] == "TKP-ok"
    def one(t, pass2=False):
        return tk_route.checked_route(t, entry[t]["settings"], entry[t]["cls"], data=tmp_path, pass2=pass2)
    rest = [t for t in T.run_order(T.STUB_TAGS, [lead]) if t not in checks.values()]
    for t in rest:                                                               # STOPPED_RULE: a stop, its cause, one more run, and on
        if one(t) is None:
            assert T.run_state(t, tmp_path) == "stopped" and t == T.STUB_TAGS[8]
            with pytest.raises(SystemExit, match="the cause of its stop"):
                one(t, True)
            T._stub_write(T.path_of("cause", tmp_path, tag=t), T.cause_doc(t, tmp_path, "made up"))
            assert one(t, True) is None
    assert [t for t in rest if T.run_state(t, tmp_path) == "no_card"] == [T.STUB_TAGS[8]]
    recs = {t: json.loads((T.counted_folder(t, tmp_path) / T.RUN_FILES["route"]).read_text()) for t in T.STUB_TAGS if t != T.STUB_TAGS[8]}
    assert all(T.record_problems("route", r) == [] for r in recs.values()) and recs[T.STUB_TAGS[2]]["code"] == "tame_level"
    differ = [t for t, r in recs.items() if not T.same_sound(r["settings"], entry[t]["settings"], T.stub_factory()["neutral"])]
    assert set(T.STUB_TAGS) - set(differ) == {T.STUB_TAGS[i] for i in (2, 3, 8)}
    assert len(T.page_songs(T.STUB_TAGS, differ)) == 7 and len(T.page_songs(T.STUB_TAGS, differ, more=True)) == 1


def test_u2_and_u3_can_be_coded_on_the_stand_ins(monkeypatch, tmp_path):
    """U3's fit and U2's check, written as they would be, on the stand-ins alone."""
    np = pytest.importorskip("numpy")
    T.install_stubs(monkeypatch, "tk_render", "tk_route", "tk_fit", phase="A2", ds={"u2": 0.0})
    from learn import tk_fit, tk_render, tk_route

    T.require_phase("A2")
    with pytest.raises(SystemExit):
        T.require_phase("B")
    factory, config = tk_render.load_factory(), tk_render.load_config()
    _, given = tk_render.factory_start("clean", "rhythm")
    form, start_, _ = tk_render.choose_start(given, factory)
    assert form == "gate as stored" and tk_render.make_canon(factory)(start_) == start_
    assert len(tk_render.step_dims("1", start_, factory)) == 41
    di, kept = np.ones(64, np.float32), {}
    p = {"pkey": "u", "channel": "rhythm", "given_sha256": T.settings_sha(given)}
    judge = tk_route.j0_judge(di, di, 0, "A", config["latency"])
    args = (p, di, judge, tk_render.new_renderer, factory, start_, config, tmp_path / "run", 0)
    rec = tk_route.search(*args, keep=kept.__setitem__)
    assert T.record_problems("search", rec) == [] and set(kept) == {"start", "final"} and rec["renders"] == 4
    assert T.record_problems("start", json.loads((tmp_path / "run" / "start.json").read_text())) == []
    held = tk_route.half_judge(di, di, 0, config["latency"])
    assert held(kept["start"], "B") != held(kept["final"], "B")                  # a judge that hears level
    kept.clear()
    assert tk_route.search(*args, keep=kept.__setitem__) == rec and kept == {}   # taken up: nothing rendered, nothing kept
    with pytest.raises(SystemExit):
        tk_route.search({**p, "given_sha256": "another"}, *args[1:])
    fits_ = [tk_fit.fit_one({"unit": u, "cls": c, "channel": "rhythm"}, data=tmp_path) for u, c in (("u1", "clean"), ("u2", "crunch"))]
    assert all(T.record_problems("fit", f) == [] for f in fits_)
    rows = [{"unit": f["unit"], "cls": f["cls"], "d": f["held"]["d"]} for f in fits_]
    assert T.code_of(T.tks_state(rows), T.TKS_TABLE) == "TKS-works" and T.tks_mean(rows) == pytest.approx(-0.1)
    with pytest.raises(SystemExit):
        tk_fit.fit_one({"unit": "u1", "cls": "clean", "channel": "rhythm"})      # never outside a test's root


def test_the_real_judge_does_not_hear_the_stubs_level():
    assert "stub_judge" in T.STUB_RULE and "stub_judge" in T.StubRenderer.__doc__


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
    assert d["fits"]["fits"] == 60 and "orchestrator" in (REPO / "learn" / "board_tk.py").read_text()
    assert len(d["orchestrator_calls"]) == 12 and d["keys"]["user_answers"] == list(T.USER_KEYS)


def test_what_a_unit_could_change_unseen_is_sealed():
    d = T.declaration()
    assert d["dry_off"] == T.DRY_OFF and d["block_keys"] == list(T.BLOCK_KEYS) and d["key_stop_keys"] == list(T.KEY_STOP_KEYS)
    assert set(d["sounds_when"]) == set(T.SOUNDS_WHEN) and d["sounds_when"][T.GATE[1]] == f"{T.GATE[0]} on"
    assert d["section_members"] == {k: list(v) for k, v in T.SECTION_MEMBERS.items()}
    assert d["tkr_states"] == list(T.TKR_STATES) and d["prompt_changes"] == [list(c) for c in T.PROMPT_CHANGES]
    assert d["guards"]["board_tk_page"]["install"] == "require_page" and d["guards"]["tk_route"]["check"] == "require_phase A2"


def test_the_amendments_change_only_their_places_and_leave_the_sealed_row():
    was, now = T.declaration(v1=True), T.declaration()
    places = {T.KEY_AMEND: {"rules.TKS", "tables.TKS", "orchestrator_calls.0"}, T.KEY_AMEND_2: {"rules.attempts", "phases.B.when"},
              T.KEY_AMEND_3: {"rules.silence"}, T.KEY_AMEND_4: {"rules.invisible"},
              T.KEY_AMEND_5: {"read.power", "read.power_note", "read.route_cost", "read.page_answer", "tables.BRDTK", "tables.TKP",
                              "rates.renders_per_song", "phases.B.renders", "phases.B.order", "controls.groups.5.rule",
                              "guards.board_tk_page", "schemas.pre", "schemas.folder_hashes", *(f"rules.{k}" for k in (
                                  "route", "fallbacks.reference", "fallbacks.both_cabs_off", "now", "page", "both_cabs_off", "window",
                                  "first_song", "cards", "more", "install", "survey6", "beside_read", "CH_stock_row"))},
              T.KEY_AMEND_6: {"rules.now", "rules.stopped_song", "schemas.cause"},
              T.KEY_AMEND_7: {"rules.silence", "rules.first_song", "rules.recheck", "rules.start_again", "rules.record_recipe", "tables.TKP", "phases.B.renders",
                              "phases.B.order"}, T.KEY_PAGE_RULES: {"rules.page", "rules.beside_read", "read.page_answer"}}
    assert {k: set(v) for k, v in T.AMENDED.items()} == places
    assert list(T.AMENDED) == list(places)                                       # in order: rules.now and rules.silence are changed twice
    for key, paths in places.items():
        amend = T.amendment(key)
        assert amend == json.loads(json.dumps(amend)) and set(amend["now"]) == paths
        for path, text in amend["now"].items():
            a, k = T._place(was, path)
            assert k not in a if T.V1[key][path] is T.ABSENT else text != a[k]
            a[k] = text                                                          # all put in, in order, the sealed row is the code's
        assert amend["amends"] == T.KEY
        if key in (T.KEY_AMEND, T.KEY_AMEND_2):
            assert amend["declared"].startswith("2026-12-23") and "nothing had been rendered" in amend["state"] and amend["renders"] == 0
    assert was == now
    assert "2026-12-19" in T.amendment()["reason"] and "how close the sound is" in T.amendment()["reason"]
    third = T.amendment(T.KEY_AMEND_3)
    assert third["declared"].startswith("2026-12-24") and third["renders"] == {"a1": 11, "diagnostic": 54}
    assert "11 A1 renders" in third["state"] and "54 diagnostic" in third["state"] and "No search and no fit" in third["state"]
    assert "the first two were wrong" in third["first_explanations"] and "relaxed it to 0.005" in third["relaxed_after_the_data"]
    fifth = T.amendment(T.KEY_AMEND_5)
    assert fifth["renders"] == {"before": 224, "a2": 870} and "1,094 renders so far: 224" in fifth["state"] and 224 + 870 == 1094
    assert set(fifth["new_places"]) == {p for p in places[T.KEY_AMEND_5] if T.V1[T.KEY_AMEND_5][p] is T.ABSENT} and "tables.TKP" in fifth["new_places"]
    assert now["controls"]["groups"][5]["group"] == "right cab" and T.KEY_PRE in fifth["now"]["rules.first_song"]
    sixth = T.amendment(T.KEY_AMEND_6)
    assert sixth["renders"] == 0 and set(sixth["new_places"]) == {"rules.stopped_song", "schemas.cause"}
    assert sixth["now"]["rules.now"][:-1] == fifth["now"]["rules.now"] and "held back" in sixth["now"]["rules.now"][-1]
    assert "slightly farther than Morgan" in sixth["check_text"][T.KEY_CHECK] and "too few" in sixth["check_text"][T.KEY_CHECK]
    fourth = T.amendment(T.KEY_AMEND_4)
    assert fourth["renders"] == {"a1": 11, "a1_rerun": 139, "diagnostic": 54, "late_check": 20}
    assert f"{sum(fourth['renders'].values())} in all" in fourth["state"] and "No search and no fit had run" in fourth["state"]
    assert "changed after A1's readings" in fourth["changed_after_the_data"] and f"{len(T.SEARCHED) - 1} of the {len(T.SEARCHED)}" in fourth["result"]
    assert fourth["fields"] == {T.KEY_READINGS: list(T.SEAL_FIELDS[T.KEY_READINGS])}
    seventh = T.amendment(T.KEY_AMEND_7)
    assert seventh["renders"] == {"a1_recheck": 139, "first_song": 347, "phase_b": 3863} and "347" in seventh["now"]["phases.B.order"]
    assert "renders offline" in seventh["reason"] and T.KEY_AMEND_3 in seventh["supersedes"] and "root cause" in seventh["declared"]
    assert "NotReady" in seventh["now"]["rules.silence"] and "instance of its own" in seventh["now"]["rules.recheck"]
    assert set(seventh["new_places"]) == {"rules.recheck", "rules.start_again", "rules.record_recipe"} and T.KEY_RECIPE_3 in seventh["recipe"]
    assert "self-check" in seventh["not_taken"] and "20 of 20" in seventh["evidence"]["contrast"] and "own start" in seventh["evidence"]["corrected"]
    scores = {(r["part"], r["state"], r["half"]): (r["stored"], r["new"]) for r in seventh["a2"]["scores"]}
    assert len(scores) == 8 and {k[0] for k in scores} == {"clean unit", "crunch unit"} and all(abs(math.log(b / a)) < T.SEARCH_TOL / 100 for a, b in scores.values())
    for i, when in enumerate(("stored", "new")):
        d = [math.log(scores[u, "final", "held"][i] / scores[u, "start", "held"][i]) for u in ("clean unit", "crunch unit")]
        assert round(sum(d) / 2, 4) == seventh["a2"]["mean_d"][when]
    rules = T.amendment(T.KEY_PAGE_RULES)
    assert rules["declared"].startswith("2026-12-30") and rules["renders"] == 0 and rules["page_renders"] == {"cards": 56, "more": 32}
    assert rules["now"]["rules.page"][:-4] == fifth["now"]["rules.page"] and rules["now"]["rules.beside_read"].startswith(fifth["now"]["rules.beside_read"])
    assert set(fifth["now"]["read.page_answer"]) == set(T.PAGE_ANSWER_V7) and set(rules["now"]["read.page_answer"]) == set(T.PAGE_ANSWER)
    assert all(any(x in r for r in rules["now"]["rules.page"]) for x in ("compare the presets", "five looped clips", "good, usable or bad", "no list of tone words"))
    assert "10 s brd-tk-tame was fitted on" in rules["window"] and "longer part" in rules["window"] and "off the page" in rules["window"]
    assert not any("made for" in r for r in rules["now"]["rules.page"]) and "the share without them" in rules["now"]["rules.beside_read"]
    second = T.amendment(T.KEY_AMEND_2)
    assert second["fields"] == {k: list(T.SEAL_FIELDS[k]) for k in (T.KEY_CHECK, T.KEY_HOLD_B, T.KEY_SONG_AGAIN)}
    assert "--song-again" in second["now"]["rules.attempts"] and all(
        k in second["now"][place] for k in (T.KEY_HOLD_B, T.KEY_SONG_AGAIN) for place in second["now"])


def test_a_record_names_the_sealed_recipe_or_is_refused():
    """RECORD_RECIPE_RULE."""
    e = T.stub_entry("B")
    e[T.KEY_RECIPE_3] = {"recipe_sha256": "three"}
    sha = T.recipe_sha(e)
    assert sha == "three" and T.recipe_refusal({"recipe_sha256": "three"}, sha) is None
    assert "names no recipe" in T.recipe_refusal({}, sha) and "names no recipe" in T.recipe_refusal({"recipe_sha256": None}, sha)
    assert "another recipe" in T.recipe_refusal({"recipe_sha256": "two"}, sha) and "another recipe" in T.recipe_refusal({"recipe_sha256": ""}, sha)
    assert [T.record_recipe(r, sha) for r in ({"recipe_sha256": "three"}, {}, {"recipe_sha256": "two"})] == [T.KEY_RECIPE_3, T.KEY_RECIPE_2, None]
    for no in ({}, {T.KEY_RECIPE_3: {}}, {T.KEY_RECIPE_2: {"recipe_sha256": "two"}}):
        with pytest.raises(SystemExit, match=f"{T.KEY_RECIPE_3} is not sealed"):
            T.recipe_sha(no)


def test_nothing_private_is_declared():
    text = json.dumps(T.declaration()) + json.dumps([T.amendment(k) for k in T.AMENDED]) + (REPO / "learn" / "board_tk.py").read_text() + "\n".join(T.lines())
    assert not re.search(r"/Users/|Downloads|\.(wav|flac|mp3|m4a)\b", text)


def test_the_ledger_holds_the_declaration():
    doc = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    board = next(t for t in doc["tests"] if t.get("test_id") == "board")
    assert board[T.KEY] == T.declaration(v1=True) and {k: board[k] for k in T.AMENDED} == {k: T.amendment(k) for k in T.AMENDED}
    at = list(board).index(T.KEY)
    assert list(board)[at + 1:at + 9] == list(T.AMENDED) and len(T.AMENDED) == 8
    assert {k for k in board if k.startswith(T.KEY)} <= set(T.LATER_KEYS) | set(T.KEYS) | set(T.USER_KEYS)


def test_the_seals_before_a1_hold_hashes_only():
    doc = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    board = next(t for t in doc["tests"] if t.get("test_id") == "board")
    for key in (T.KEY_RECIPE, T.KEY_RECIPE_2, T.KEY_FIT_DRAW, T.KEY_READINGS):
        assert set(board[key]) == set(T.SEAL_FIELDS[key]) and all(re.fullmatch("[0-9a-f]{64}", v) for v in board[key].values())
    whole = {T.KEY_RECIPE_3: {"recipe_sha256": "0"}, **board}
    assert T.phase_refusal("A1", whole) is T.phase_refusal("A2", whole) is None


def test_nothing_renders_until_the_new_recipe_and_no_song_until_the_recheck():
    """The ledger as it is: recipe 2 opens nothing any more, and Phase B waits for A1's recheck."""
    doc = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    board = next(t for t in doc["tests"] if t.get("test_id") == "board")
    old = {k: v for k, v in board.items() if k not in (T.KEY_RECIPE_3, T.KEY_RECHECK)}
    assert {T.phase_refusal(p, old) for p in ("A1", "A2", "B")} == {f"{T.KEY_RECIPE_3} is not sealed"}
    recipe = {**old, T.KEY_RECIPE_3: {"recipe_sha256": "0"}}
    assert T.phase_refusal("A1", recipe) is None and T.KEY_RECHECK in T.phase_refusal("B", recipe)
    for key in (T.KEY_RECIPE_3, T.KEY_RECHECK):
        assert key not in board or set(T.SEAL_FIELDS[key]) <= set(board[key])


def test_the_users_yes_and_its_limits_are_sealed(tmp_path):
    doc = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    board = next(t for t in doc["tests"] if t.get("test_id") == "board")
    go, check = board[T.KEY_B_GO], board[T.KEY_CHECK]
    assert go["go"] is True and go["answer"] == "Yes" and go["date"] == "2026-12-24" and re.fullmatch("[0-9a-f]{64}", go["plan_sha256"])
    assert "about 3,900 renders" in go["question"] and len(go["does_not_cover"]) == 4
    assert (check["tkr"], check["tks"], check["hold_b"]) == ("TKR-ok", "TKS-works", None)
    assert check["a1_sha256"] == board[T.KEY_READINGS]["a1_sha256"]
    whole = {T.KEY_RECIPE_3: {"recipe_sha256": "0"}, T.KEY_RECHECK: {"tkr": "TKR-ok", "same_config": True, "a1_sha256": "0"}, **board}
    assert T.phase_refusal("B", whole) is None
    unread = {k: v for k, v in whole.items() if k != T.KEY_BRDI_OUT}
    assert "brdi-1" in T.phase_refusal("C", unread)                              # held while brdi-1 is unread, and
    assert T.KEY_C_GO in T.phase_refusal("C", {**unread, T.KEY_BRDI_OUT: {"code": "BRDI-lean-keep"}})   # after it, with no yes
    if T.KEY_NOW not in board:                                                   # brd-tk-now is sealed before any search on a song
        with pytest.raises(SystemExit, match="now_entry"):
            T.require_song(T.a2_song(T.released_tags(board)), None, tmp_path, whole)


def test_the_coverage_rows_are_in_the_docs():
    doc = (REPO / "docs" / "full-controls-plan.md").read_text()
    rows = T.coverage_rows()
    assert len(rows) == 2 + T.N_CONTROLS and "\n".join(rows) in doc


def test_the_table_command_prints_everything(capsys):
    T.main(["table"])
    out = capsys.readouterr().out
    for k in list(MANIFEST) + [c["code"] for t, _ in T.TABLES.values() for c in t] + list(T.KEYS) + list(T.SCHEMAS):
        assert k in out, k
    assert all(s in out for t in (T.SIGNATURES, T.SIGNATURES_B) for sigs in t.values() for s in sigs) and "passes its guard" in out
    T.main(["declare"])
    assert json.loads(capsys.readouterr().out) == {T.KEY: T.declaration(v1=True), **{k: T.amendment(k) for k in T.AMENDED}}
