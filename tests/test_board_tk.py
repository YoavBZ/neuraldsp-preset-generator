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
    assert mods <= {"__future__", "argparse", "ast", "hashlib", "inspect", "itertools", "json", "math", "pathlib", "sys",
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
    assert {"custom_ir", "transpose", "start_forms"} <= set(T.FALLBACKS)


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
                      else "TKS-more" if s["more"] else "TKS-open"),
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
    config = T.render_config(a1(keys=[{"key": q, "moved": True, "ln": 0.0 if q in (k, other) else 0.1} for q in T.SEARCHED]))
    assert config["dropped"] == sorted([k, other])
    assert k in T.a2_refusal(config) and other not in T.a2_refusal(config) and T.a2_refusal(config, {"keys": []})
    assert T.a2_refusal(config, {"keys": [k]}) is None and T.a2_refusal({"dropped": [other]}) is None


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
    assert abs(2 * T.fit_renders() + T.RATES["renders_per_song"] - T.PHASES["A2"]["renders"]) <= 5
    assert T.RATES["renders_per_fit"] == T.fit_renders()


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
    ([("clean", -0.2), ("crunch", 0.0)], "TKS-more"),
    ([("clean", 0.05), ("crunch", -0.2)], "TKS-more"),
    ([("clean", -0.2), ("crunch", 0.06)], "TKS-open"),                                        # straight to the user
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


def test_tks_a_route_fault_and_the_class_that_did_not_gain():
    assert T.code_of(T.tks_state(units(("clean", -0.2), ("crunch", -0.2)), fault=True), T.TKS_TABLE) == "TKS-fault"
    assert T.tks_more(units(("clean", -0.2), ("crunch", 0.0))) == "crunch"
    assert T.tks_more(units(("clean", -0.05), ("crunch", -0.2))) == "clean"
    for ds in ([("clean", -0.2), ("crunch", 0.06)], [("clean", 0.0), ("crunch", 0.0)], [("clean", -0.2), ("crunch", -0.2)],
               [("clean", -0.2), ("crunch", 0.0), ("crunch", 0.0)]):
        assert T.tks_more(units(*ds)) is None
    with pytest.raises(SystemExit):
        T.tks_state(units(("clean", -0.2), ("clean", -0.2)))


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


def test_a_faulted_run_is_moved_aside_once_never_deleted(tmp_path):
    run, rec = tmp_path / "t", tmp_path / "f.json"
    assert T.set_aside(run) is None
    for path in (run, rec):
        path.mkdir() if path is run else path.write_text("{}")
        assert T.set_aside(path) == tmp_path / f"{path.name}.fault" and not path.exists()
    assert run.with_name("t.fault").is_dir() and rec.with_name("f.json.fault").read_text() == "{}"
    run.mkdir()
    with pytest.raises(SystemExit):
        T.set_aside(run)
    assert run.exists()


def test_a2s_song_is_named_by_rule():
    tags = [f"t{i}" for i in range(11)]
    assert T.a2_song(reversed(tags)) == T.a2_song(tags) == "t0"
    with pytest.raises(SystemExit):
        T.a2_song(tags[1:])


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


@pytest.mark.parametrize("phase,go", [("B", T.KEY_B_GO), ("C", T.KEY_C_GO)])
@pytest.mark.parametrize("cell", ["TKS-flat", "TKS-open"])
def test_phases_b_and_c_take_the_users_choice_after_flat_or_open_with_their_own_go(phase, go, cell):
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
def test_phase_c_stays_shut_without_brdi_1_or_its_own_go(tks):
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


def test_survey6s_flag_is_read_from_its_file(tmp_path):
    e, flag = T.stub_entry("B"), T.path_of("survey6_flag", tmp_path)
    flag.parent.mkdir(parents=True)
    for text in (None, "", "[]", "{}", '{"answered": false}', '{"answered": "true"}'):
        if text is not None:
            flag.write_text(text)
        assert T.survey6_done(tmp_path) is False
        with pytest.raises(SystemExit, match="survey6"):
            T.require_page(tmp_path, e)
    flag.write_text('{"answered": true}')
    assert T.survey6_done(tmp_path) is True and T.require_page(tmp_path, e) is None


def test_the_guards_read_origin_mains_ledger(monkeypatch):
    for phase in T.PHASES:
        monkeypatch.setattr(T, "board_entry", lambda: None)
        with pytest.raises(SystemExit):
            T.require_phase(phase)
        monkeypatch.setattr(T, "board_entry", lambda: T.stub_entry(phase))
        T.require_phase(phase)


def test_a_song_runs_under_a2_only_in_the_checks_own_folder(tmp_path):
    own, check = T.path_of("song", tmp_path, tag="t"), T.path_of("check_song", tmp_path, tag="t")
    assert T.song_phase("t", None, tmp_path) == T.song_phase("t", own, tmp_path) == "B"
    assert T.song_phase("t", check, tmp_path) == "A2" and own != check
    for other in (T.path_of("check_song", tmp_path, tag="u"), tmp_path):
        with pytest.raises(SystemExit):
            T.song_phase("t", other, tmp_path)
    a2 = T.stub_entry("A2")                                                      # before the user's yes
    T.require_song("t", check, tmp_path, a2)
    with pytest.raises(SystemExit):
        T.require_song("t", None, tmp_path, a2)
    T.require_song("t", None, tmp_path, T.stub_entry("B"))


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
    more = a2(("clean", -0.2), ("crunch", 0.0))
    assert T.fit_phase(row("clean0"), d) == "A2" and T.fit_phase(row("clean0", "lead"), d) == "C"
    assert T.fit_phase(row("crunch1"), d) == "C" and T.fit_phase(row("crunch1"), d, more) == "A2"
    assert T.fit_phase(row("clean1"), d, more) == T.fit_phase(row("crunch1", "lead"), d, more) == "C"
    assert T.fit_phase(row("crunch1"), d, a2(("clean", -0.2), ("crunch", 0.06))) == "C"           # TKS-open: no more renders
    assert T.fit_phase(row("crunch1"), d, a2(("clean", -0.2), ("crunch", 0.0), faults=["x"])) == "C"
    assert T.fit_phase(row("clean15"), d) == "C"
    with pytest.raises(SystemExit):
        T.fit_phase(row("crunch99"), d)
    T.require_fit(row("clean0"), d, entry=T.stub_entry("A2"))
    with pytest.raises(SystemExit):
        T.require_fit(row("clean1"), d, entry=T.stub_entry("B"))                 # held until brdi-1 and the user's go


def test_every_guarded_function_is_declared_and_says_its_phase():
    for unit, funcs in T.GUARDS.items():
        sigs = {s.split("(")[0]: w for s, w in T.SIGNATURES[unit].items()}
        for f, (guard, phase) in funcs.items():
            assert callable(getattr(T, guard))
            assert f"Refuses by {phase or ''}" in sigs[f], f"{unit}.{f}"
        assert {f for f, w in sigs.items() if "Refuses by" in w} == set(funcs)
    assert {"stage_files", "cards", "install"} == {
        f for f, (g, _) in T.GUARDS["board_tk_page"].items() if g == "require_page"}


def test_a_module_is_held_to_its_guards(tmp_path, monkeypatch):
    import importlib.util

    def module(text):
        p = tmp_path / "fake_guarded.py"
        p.write_text(text)
        spec = importlib.util.spec_from_file_location("learn.fake_guarded", p)
        m = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(m)
        return m
    monkeypatch.setitem(T.GUARDS, "fake_guarded", {"check": ("require_phase", "A1"), "cards": ("require_page", None)})
    good = "def check():\n    T.require_phase('A1')\n\n\ndef cards(data=None):\n    require_page(data)\n"
    import linecache
    assert T.guard_problems(module(good)) == []
    linecache.clearcache()
    assert T.guard_problems(module(good.replace("'A1'", "'A22'"))) == ["check does not ask for phase A1"]
    linecache.clearcache()
    assert T.guard_problems(module("def check():\n    # require_phase('A1')\n    return 1\n")) == [
        "check does not call require_phase", "no cards"]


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


@pytest.mark.parametrize("unit", ["tk_render", "tk_route", "tk_fit"])
def test_the_stand_ins_have_the_declared_parameters(unit):
    m = T.stub_unit(unit)
    assert all(p.startswith("no ") for p in T.signature_problems(m))
    assert {k for k, v in vars(m).items() if callable(v)} <= {s.split("(")[0].split(".")[0] for s in T.SIGNATURES[unit]}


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
    assert T.code_of(T.tks_state(rows), T.TKS_TABLE) == "TKS-more"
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
    assert len(d["orchestrator_calls"]) == 8 and d["keys"]["user_answers"] == list(T.USER_KEYS)


def test_what_a_unit_could_change_unseen_is_sealed():
    d = T.declaration()
    assert d["dry_off"] == T.DRY_OFF and d["block_keys"] == list(T.BLOCK_KEYS) and d["key_stop_keys"] == list(T.KEY_STOP_KEYS)
    assert set(d["sounds_when"]) == set(T.SOUNDS_WHEN) and d["sounds_when"][T.GATE[1]] == f"{T.GATE[0]} on"
    assert d["section_members"] == {k: list(v) for k, v in T.SECTION_MEMBERS.items()}
    assert d["tkr_states"] == list(T.TKR_STATES) and d["prompt_changes"] == [list(c) for c in T.PROMPT_CHANGES]
    assert d["guards"]["board_tk_page"]["install"] == "require_page" and d["guards"]["tk_route"]["check"] == "require_phase A2"


def test_nothing_private_is_declared():
    text = json.dumps(T.declaration()) + (REPO / "learn" / "board_tk.py").read_text() + "\n".join(T.lines())
    assert not re.search(r"/Users/|Downloads|\.(wav|flac|mp3|m4a)\b", text)


def test_the_ledger_holds_the_declaration():
    doc = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    board = next(t for t in doc["tests"] if t.get("test_id") == "board")
    assert board[T.KEY] == T.declaration()
    assert {k for k in board if k.startswith(T.KEY)} <= set(T.KEYS) | set(T.USER_KEYS)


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
