"""brd-one's core (`learn/board_one.py`, unit U0): the tables and their guards, A1's class pick on common DIs, A2's read
within each class, OCL's read (A3), the parts the two cells fix, A5's carry rule, brdu-2's table, the declaration and
its ledger row, the power, and the chain after the rebuild against the product's own search on the product's stub
world. Tags are made up; numpy behind importorskip (CI has none)."""

import ast
import json
import math
import pathlib
import random

import pytest

from learn import board_one as O

REPO = pathlib.Path(__file__).resolve().parents[1]
TQ = (lambda df: 2.0)                              # a fixed t quantile: the pure reads need no table


def test_the_module_imports_only_the_standard_library_at_module_level():
    tree = ast.parse((REPO / "learn" / "board_one.py").read_text())
    mods = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module.split(".")[0])
    assert mods <= {"__future__", "argparse", "json", "math", "pathlib", "sys"}


# --- the tables --------------------------------------------------------------------------------------------------------------

def test_every_table_passes_its_guard():
    assert O.table_report() == {k: [] for k in ("CLP", "OCL", "PARTS", "CARRY", "BRDU2", "DRV", "SCUT", "SEARCH")}
    assert [c["code"] for c in O.BRDU2_TABLE] == ["BRDU2-void", "BRDU2-above", "BRDU2-not-known", "BRDU2-below"]
    assert {c["best"] for c in O.BRDU2_TABLE} == {O.MODEL, O.ONE}
    assert O.OPPONENT == "brd-model"                                               # A7


def test_a_broken_table_is_caught():
    from learn import board as B

    broken = O.CLP_TABLE[:2]                                                       # CLP-open dropped
    assert B.table_problems(broken, (O.OPPONENT,), O.clp_states())
    twice = O.CLP_TABLE + (dict(O.CLP_TABLE[1], code="CLP-again"),)
    assert B.table_problems(twice, (O.OPPONENT,), O.clp_states())


@pytest.mark.parametrize("read,code", [
    ({"mean": 0.02, "lo90": -0.03, "hi90": 0.07}, O.OCL_NONE),
    ({"mean": 0.05, "lo90": 0.001, "hi90": 0.10}, O.OCL_COST),                     # wholly above 0: decided worse
    ({"mean": -0.2, "lo90": -0.3, "hi90": -0.1}, O.OCL_NONE),
    ({"mean": 0.0, "lo90": 0.0, "hi90": 0.0}, O.OCL_NONE),                         # touching 0 is not a cost
    ({"mean": None, "lo90": None, "hi90": None}, O.OCL_OPEN),
    ({"mean": 0.0, "lo90": -math.inf, "hi90": math.inf}, O.OCL_OPEN),              # one song
    ({}, O.OCL_OPEN),
])
def test_ocl_codes(read, code):
    assert O.B_code(O.ocl_state(read), O.OCL_TABLE) == code
    assert O.B_code(O.ocl_state(read, stopped=True), O.OCL_TABLE) == O.OCL_STOPPED


def test_ocl_words_beside():
    assert O.ocl_beside_words({"lo90": -0.2, "hi90": -0.01}) == O.DECIDED_BETTER
    assert O.ocl_beside_words({"lo90": -0.04, "hi90": 0.04}) == O.NOT_READABLE
    assert O.ocl_beside_words({"lo90": -0.1, "hi90": 0.04}) == O.NOT_SHOWN


# --- the exact interval and A2 -------------------------------------------------------------------------------------------------

def test_the_exact_interval_is_clopper_pearsons():
    lo, hi = O.exact_interval(14, 19)
    assert abs(lo - 0.5242) < 1e-4 and abs(hi - 0.8901) < 1e-4
    assert O.exact_interval(0, 5)[0] == 0.0 and O.exact_interval(5, 5)[1] == 1.0
    assert O.exact_interval(0, 0) == (None, None)
    assert O.fewest_above_half(19) == 14 and O.fewest_above_half(13) == 10
    assert O.exact_interval(13, 19)[0] <= 0.5 < O.exact_interval(14, 19)[0]
    assert O.exact_interval(9, 13)[0] <= 0.5 < O.exact_interval(10, 13)[0]


def _known():
    k = {f"c{i:02d}": "clean" for i in range(19)}
    k.update({f"k{i:02d}": "crunch" for i in range(13)})
    return k


def _picks(clean_right, crunch_right):
    k = _known()
    p = {}
    for i, t in enumerate(sorted(t for t in k if k[t] == "clean")):
        p[t] = "clean" if i < clean_right else "crunch"
    for i, t in enumerate(sorted(t for t in k if k[t] == "crunch")):
        p[t] = "crunch" if i < crunch_right else "clean"
    return p, k


@pytest.mark.parametrize("clean,crunch,code", [
    (14, 10, O.CLP_READS), (19, 13, O.CLP_READS), (13, 13, O.CLP_OPEN), (19, 9, O.CLP_OPEN),
    (19, 3, O.CLP_OPEN),                         # A2: 22 of 32 pooled would pass a pooled coin; per class it does not
    (0, 0, O.CLP_OPEN)])
def test_clp_reads_only_within_each_class(clean, crunch, code):
    p, k = _picks(clean, crunch)
    r = O.clp_read(p, k)
    assert O.B_code(r["state"], O.CLP_TABLE) == code
    assert r["by_cls"]["clean"]["right"] == clean and r["by_cls"]["crunch"]["n"] == 13
    assert len(r["by_cls"]["clean"]["wrong"]) == 19 - clean


def test_a_pick_missing_for_a_known_song_refuses():
    p, k = _picks(19, 13)
    del p["c00"]
    with pytest.raises(SystemExit):
        O.clp_read(p, k)


# --- A1: the class pick on common DIs ------------------------------------------------------------------------------------------

DIS = ("di-a", "di-b", "di-c", "di-d")
OWN = {"clean": ["di-a", "di-b"], "crunch": ["di-c", "di-d"]}
AMPS = ("pr12", "sw50r", "ac20")


def _feats(seed):
    rng = random.Random(seed)
    return {c: {a: {d: [rng.uniform(-1, 1) for _ in range(6)] for d in DIS} for a in AMPS} for c in O.CLASSES}


def test_the_class_is_the_one_whose_best_amp_is_nearest_over_the_common_dis():
    stem = [1.0, 0, 0, 0, 0, 0]
    f = {c: {a: {d: [0.0, 1.0, 0, 0, 0, 0] for d in DIS} for a in AMPS} for c in O.CLASSES}
    f["crunch"]["ac20"] = {d: [1.0, 0.1, 0, 0, 0, 0] for d in DIS}                  # crunch's ac20 is nearest
    p = O.classify(stem, f, DIS, OWN)
    assert p["cls"] == "crunch" and p["by_cls"]["crunch"]["amp"] == "ac20" and p["amp"] == "ac20"
    assert p["margin"] > 0 and not p["tie"] and p["dis"] == list(DIS)


def test_swapping_the_classes_di_pairs_cannot_change_the_class_for_identical_answers():
    """A1's test. Identical answers in both classes render identically through one DI; through each class's own pair
    (today's rule) the class would follow the DI pair; over the common four it cannot."""
    from learn import product_path as PA

    for seed in range(20):
        one = _feats(seed)["clean"]
        f = {"clean": one, "crunch": one}
        stem = [random.Random(seed + 99).uniform(-1, 1) for _ in range(6)]
        swapped = {"clean": OWN["crunch"], "crunch": OWN["clean"]}
        a, b = O.classify(stem, f, DIS, OWN), O.classify(stem, f, DIS, swapped)
        assert a["cls"] == b["cls"] == "clean" and a["tie"] and b["tie"]           # a tie: CLASSES order, marked
        own_rule = {c: min(PA.pick_amp(stem, {x: [f[c][x][d] for d in OWN[c]] for x in AMPS})[1].values())
                    for c in O.CLASSES}
        own_swapped = {c: min(PA.pick_amp(stem, {x: [f[c][x][d] for d in swapped[c]] for x in AMPS})[1].values())
                       for c in O.CLASSES}
        if own_rule["clean"] != own_rule["crunch"]:                                # the old confound, for contrast
            assert (own_rule["clean"] < own_rule["crunch"]) != (own_swapped["clean"] < own_swapped["crunch"])


def test_the_class_pick_does_not_read_the_own_di_mapping():
    for seed in range(20):
        f = _feats(seed)
        stem = [random.Random(seed + 7).uniform(-1, 1) for _ in range(6)]
        swapped = {"clean": OWN["crunch"], "crunch": OWN["clean"]}
        assert O.classify(stem, f, DIS, OWN)["cls"] == O.classify(stem, f, DIS, swapped)["cls"]


def test_the_amp_within_the_class_is_todays_pick_on_its_own_dis():
    from learn import product_path as PA

    for seed in range(20):
        f = _feats(seed)
        stem = [random.Random(seed + 3).uniform(-1, 1) for _ in range(6)]
        p = O.classify(stem, f, DIS, OWN)
        c = p["cls"]
        want = PA.pick_amp(stem, {a: [f[c][a][d] for d in OWN[c]] for a in AMPS})
        assert (p["amp"], p["own_dist"]) == want


def test_the_class_pick_refuses_a_bad_set_or_a_non_finite_distance():
    f = _feats(1)
    with pytest.raises(SystemExit):
        O.pick_amp_class([1.0] * 6, f, ["di-a", "di-a"])
    with pytest.raises(SystemExit):
        O.pick_amp_class([1.0] * 6, {"clean": f["clean"]}, DIS)
    f["crunch"]["ac20"]["di-a"] = [math.nan] * 6
    with pytest.raises(SystemExit):
        O.pick_amp_class([1.0] * 6, f, DIS)


# --- OCL's read (A3) ---------------------------------------------------------------------------------------------------------

def _song(ln, ok=True, fb=None, base=2.0, model_ln=0.1, ctl_ln=0.0):
    j = {O.SHIPPED_ROW: {"A": base, "B": base}, O.ROW_OCL: {"A": base, "B": base * math.exp(ln)},
         O.CONTROL_ROW: {"A": base, "B": base * math.exp(ctl_ln)},
         O.MODEL_ROW: {"A": base, "B": base * math.exp(model_ln)}}
    return {"control_ok": ok, "fallback": fb, "j0": j}


def test_ocl_reads_no_cost_and_drops_a_failed_control_and_a_reference_miss():
    songs = {f"s{i}": _song(0.01 * (i % 3 - 1)) for i in range(8)}
    songs["s-ctl"] = _song(1.0, ok=False)
    songs["s-ref"] = _song(1.0, fb="tame_reference")
    songs["s-car"] = _song(0.02, fb="carrier")                                       # stays in, as brd-model's preset
    r = O.ocl_read(songs, {"s0": "x", "s1": "x"}, TQ)
    assert r["code"] == O.OCL_NONE and r["words"] in (O.NOT_READABLE, O.NOT_SHOWN)
    assert r["dropped"] == {"control": ["s-ctl"], "reference": ["s-ref"]}
    assert "s-car" in r["d"] and "s-ref" not in r["d"] and "s-ctl" not in r["d"]
    assert "s-ref" in r["beside"]["with_reference_misses"]["d"]
    assert "s-car" not in r["beside"]["both_searched"]["d"]
    assert r["beside"]["by_session"]["clusters"] == len(r["d"]) - 1
    assert r["beside"]["fallbacks"] == {"s-car": "carrier", "s-ref": "tame_reference"}
    assert r["beside"]["jackknife"]["same"]


def test_ocl_reads_a_cost_and_a_jackknife_one_song_flips():
    songs = {f"s{i}": _song(0.2 + 0.01 * (i % 2)) for i in range(8)}
    r = O.ocl_read(songs, None, TQ)
    assert r["code"] == O.OCL_COST and r["words"] is None and r["beside"]["by_session"] is None
    songs = {f"s{i}": _song(0.1 + 0.01 * (i % 2)) for i in range(5)}
    songs["s-out"] = _song(-0.5)                                                     # one song hides the cost
    r = O.ocl_read(songs, None, TQ)
    assert r["code"] == O.OCL_NONE and not r["beside"]["jackknife"]["same"]
    assert r["beside"]["jackknife"]["codes"]["s-out"] == O.OCL_COST


def test_ocl_reads_open_without_an_interval():
    assert O.ocl_read({"s0": _song(0.1)}, None, TQ)["code"] == O.OCL_OPEN
    s = {f"s{i}": _song(0.0) for i in range(4)}
    s["s0"]["j0"][O.ROW_OCL]["B"] = math.inf
    assert O.ocl_read(s, None, TQ)["code"] == O.OCL_OPEN


# --- the parts, A5, brdu-2 ---------------------------------------------------------------------------------------------------

def test_the_parts_each_cell_fixes():
    p = O.parts_of(O.CLP_READS, O.OCL_NONE)
    assert p["code"] == "PARTS-picked-lufs" and p["class_step"] == "picked" and p["go"]
    assert p["levelling"] == {"clean": "lufs", "crunch": "lufs"} and p["net"] == O.NET and p["stem"] == O.STEM
    p = O.parts_of(O.CLP_OPEN, O.OCL_NONE)
    assert p["code"] == "PARTS-research-lufs" and p["class_step"] == "research" and p["go"]
    with pytest.raises(SystemExit):
        O.parts_of(O.CLP_READS, O.OCL_COST)                                          # the decision agent first
    with pytest.raises(SystemExit):
        O.parts_of(O.CLP_READS, O.OCL_NONE, "one")                                   # no decision here
    p = O.parts_of(O.CLP_READS, O.OCL_COST, "switch")
    assert p["levelling"] == {"clean": "rule", "crunch": "lufs"} and p["go"] and p["class_step"] == "picked"
    assert O.parts_of(O.CLP_READS, O.OCL_COST, "one")["levelling"] == O.LEVEL_ONE
    p = O.parts_of(O.CLP_OPEN, O.OCL_COST, "switch")                                 # brd-tame itself: no new entry
    assert p["code"] == "PARTS-research-decide" and not p["go"] and "stop and report" in p["then"]
    assert O.parts_of(O.CLP_OPEN, O.OCL_COST, "one")["go"]
    for c in (O.CLP_READS, O.CLP_OPEN, O.CLP_STOPPED):
        assert not O.parts_of(c, O.OCL_STOPPED)["go"]
        assert not O.parts_of(O.CLP_STOPPED, O.OCL_NONE)["go"]
    assert O.parts_of(O.CLP_READS, O.OCL_OPEN)["code"] == "PARTS-open"


def test_the_carry_rule():
    assert O.carry_code(False, True) == O.CARRIED
    assert O.carry_code(False, False) == O.REHEARD
    assert O.carry_code(True, False) == O.LEFT_OFF == O.carry_code(True, True)       # one preset twice: never heard


def test_brdu2_codes():
    assert O.brdu2_code(False, O.HEARD_ABOVE) == "BRDU2-void"
    assert O.brdu2_code(True, O.HEARD_ABOVE) == "BRDU2-above"
    assert O.brdu2_code(True, O.NOT_KNOWN) == "BRDU2-not-known"
    assert O.brdu2_code(True, O.HEARD_BELOW) == "BRDU2-below"
    above = next(c for c in O.BRDU2_TABLE if c["code"] == "BRDU2-above")
    assert above["best"] == O.ONE and "Phase 4" in above["then"]


# --- the declaration and its ledger row -------------------------------------------------------------------------------------

def test_the_declaration_is_stable_and_names_what_the_user_cut():
    d = O.declaration()
    assert json.loads(json.dumps(d)) == d and d == O.declaration()
    assert d["keys"]["this"] == "phase_board_one" and O.KEY_CHECK in d["keys"]["declared_for_later"]
    assert set(d["amendments"]) == {f"A{i}" for i in range(1, 8)}
    assert "LVL" in d["cut"] and "RPC" in d["cut"] and "drive table" in d["cut"]
    assert d["user"]["Q2"].startswith("no level recording") and "released-3" in d["user"]["Q4"]
    assert d["phase0"]["clp"]["needs"] == {"clean": {"n": 19, "fewest": 14}, "crunch": {"n": 13, "fewest": 10}}
    assert d["entry"]["sets"]["released-3"]["songs"] == {}
    assert set(d["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    assert "level" not in d["phase0"]["order"][0]


def test_the_ledger_holds_the_declaration():
    doc = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    board = next(t for t in doc["tests"] if t.get("test_id") == "board")
    assert board[O.KEY] == O.declaration()
    later = set(O.KEYS[1:]) | {O.KEY_CHECK + "_amend"}                              # sealed later, each by its own PR
    assert {k for k in board if k.startswith(O.KEY)} - {O.KEY} <= later
    for k in (O.KEY_CHECK, O.KEY_SRCH):                                              # a records seal holds a sha256
        assert k not in board or len(board[k]["sha256"]) == 64
    assert O.KEY_DECISION not in board or board[O.KEY_DECISION]["option"] in O.OPTIONS


def test_the_released_sets_and_the_empty_slot():
    s = O.released_songs()
    assert set(s) == {"released", "released-2", "released-3"} and s["released-3"] == {}
    assert sum(len(v) for v in s.values()) == 11


# --- the power (numpy) --------------------------------------------------------------------------------------------------------

def test_the_power_reproduces_the_audits_figures():
    pytest.importorskip("numpy")
    for n, want in O.POWER_EXPECT.items():
        got = {r["share"]: r["power"] for r in O.power_rows(n, ties=(0.0,))}
        for s, p in want.items():
            assert abs(got[s] - p) < 0.01, (n, s, got[s], p)


# --- the chain after the rebuild, against the product's search (numpy; the product's stub world) -------------------------------

def _chain(d, tmp_path, levelling, carrier, **kw):
    from learn import product_rebuild as PR
    from tests.test_product_rebuild import MAKE, _avg

    p, sha = _avg(tmp_path)
    real = PR.file_sha

    def fsha(q):
        return sha(q) if pathlib.Path(q) == p else real(q)
    PR.file_sha = fsha
    try:
        return O.chain(d, levelling, make=MAKE, lists="LISTS", log=lambda m: None, carrier_checks=carrier,
                       average_path=p, **kw)
    finally:
        PR.file_sha = real


def _same(a, b):
    drop = ("time", "entry")
    return {k: v for k, v in a.items() if k not in drop} == {k: v for k, v in b.items() if k not in drop}


@pytest.mark.parametrize("cls", ["clean", "crunch"])
def test_the_chain_equals_the_products_search_at_the_products_levelling(cls, tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    from learn import product_rebuild as PR
    from tests.test_product_rebuild import _carrier_ok, _dir, _run, _Stubs

    _Stubs(monkeypatch)
    monkeypatch.setattr(PR, "lufs_carrier_checks", _carrier_ok)
    a, b = _dir(tmp_path, cls=cls, name="a" * 12), _dir(tmp_path, cls=cls, name="b" * 12)
    r1 = _run(a, tmp_path, carrier=_carrier_ok if cls == "clean" else None)
    PR.do_rebuild(b, recipe=lambda f, s: np.asarray(s, np.float64) * 2.0)
    r2 = _chain(b, tmp_path, PR.LEVELLING[cls], _carrier_ok if cls == "clean" else None)
    assert r1["route"] == r2["route"] == "rebuild" and _same(r1, r2)
    assert r2["entry"] == O.ONE and r1["entry"] == PR.ENTRIES[cls]
    assert (a / "search.json").read_bytes() == (b / "search.json").read_bytes()
    ca, cb = (json.loads((x / "carrier.json").read_text()) for x in (a, b))
    ca.pop("rebuild_sha256"), cb.pop("rebuild_sha256")                               # rebuild.json holds its own time
    assert ca == cb and ca["levelling"] == PR.LEVELLING[cls]
    assert O.chain(b, PR.LEVELLING[cls]) == r2                                      # written once; a rerun reads it


@pytest.mark.parametrize("cls", ["clean", "crunch"])
@pytest.mark.parametrize("mode", ["carrier", "start_forms", "start_score"])
def test_the_chain_equals_the_products_search_on_its_fallbacks(mode, cls, tmp_path, monkeypatch):
    """The failing paths too (the PR #730 review, finding 8): a failed carrier check, both start forms different, a
    non-finite start score give the same route.json (but its entry and time) and the same reason on both sides."""
    np = pytest.importorskip("numpy")
    import math as _m

    from learn import product_rebuild as PR
    from tests.test_product_rebuild import _carrier_ok, _dir, _run, _Stubs

    _Stubs(monkeypatch, forms=(mode != "start_forms"), start_value=(_m.inf if mode == "start_score" else 0.5))
    bad = (lambda x, g, **_: (None, {"why": "half B under 0.8 active"}))
    carrier = bad if mode == "carrier" else _carrier_ok
    monkeypatch.setattr(PR, "lufs_carrier_checks", carrier)
    rule = carrier if cls == "clean" else None
    a, b = _dir(tmp_path, cls=cls, name="a" * 12), _dir(tmp_path, cls=cls, name="b" * 12)
    r1 = _run(a, tmp_path, carrier=rule)
    PR.do_rebuild(b, recipe=lambda f, s: np.asarray(s, np.float64) * 2.0)
    r2 = _chain(b, tmp_path, PR.LEVELLING[cls], rule)
    assert r1["route"] == r2["route"] == "model" and r1["reason"] == r2["reason"] == mode
    assert _same(r1, r2) and r2["levelling"] == PR.LEVELLING[cls]


def test_the_chain_levels_a_clean_song_by_the_lufs_step(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    from learn import board_build as BB
    from learn import product_rebuild as PR
    from tests.test_product_rebuild import _carrier_ok, _dir, _Stubs

    _Stubs(monkeypatch)
    seen = []

    def lufs(x, g, **_):
        seen.append(len(x))
        return _carrier_ok(x, g)

    def rule(x, g, **_):
        raise AssertionError("brd-one used the clean carrier rule")
    monkeypatch.setattr(PR, "lufs_carrier_checks", lufs)
    monkeypatch.setattr(BB, "carrier_checks", rule)
    d = _dir(tmp_path, cls="clean")
    PR.do_rebuild(d, recipe=lambda f, s: np.asarray(s, np.float64) * 2.0)
    r = _chain(d, tmp_path, "lufs", None)
    assert seen and r["route"] == "rebuild" and r["levelling"] == "lufs" and r["cls"] == "clean"
    assert json.loads((d / "carrier.json").read_text())["levelling"] == "lufs"
    assert r["tame"]["model_level"] is not None                                     # brd-tame's steps ran (0.7.140)


def test_a_failed_lufs_carrier_gives_brd_models_preset_with_its_reason(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    from learn import product_rebuild as PR
    from tests.test_product_rebuild import MODEL_SETTINGS, _dir, _Stubs

    _Stubs(monkeypatch)
    monkeypatch.setattr(PR, "lufs_carrier_checks", lambda x, g, **_: (None, {"why": "half B under 0.8 active"}))
    d = _dir(tmp_path, cls="clean")
    PR.do_rebuild(d, recipe=lambda f, s: np.asarray(s, np.float64) * 2.0)
    r = _chain(d, tmp_path, "lufs", None)
    assert r["route"] == "model" and r["reason"] == "carrier" and r["settings"] == MODEL_SETTINGS
    assert r["levelling"] == "lufs" and r["entry"] == "brd-model"


@pytest.mark.parametrize("levelling", ["rule", "lufs"])
@pytest.mark.parametrize("kw,want", [({"placement": "envelope"}, "envelope"), ({}, None)])
def test_the_chain_hands_its_reading_of_the_place_to_the_carrier(kw, want, levelling, tmp_path, monkeypatch):
    """A run sealed under the boards' earlier reading (`board_one_check`) names it to `chain`; None is the product's own
    (`carrier_placement`)."""
    np = pytest.importorskip("numpy")
    from learn import product_rebuild as PR
    from tests.test_product_rebuild import _dir, _Stubs

    _Stubs(monkeypatch)
    real, got = PR.do_carrier, []

    def do_carrier(d, carrier_checks=None, average_path=None, levelling="rule", placement=None):
        got.append((levelling, placement))
        return real(d, carrier_checks=lambda x, g: (None, {"why": "stub"}), average_path=average_path,
                    levelling=levelling, placement=placement)
    monkeypatch.setattr(PR, "do_carrier", do_carrier)
    d = _dir(tmp_path, cls="clean")
    PR.do_rebuild(d, recipe=lambda f, s: np.asarray(s, np.float64) * 2.0)
    assert _chain(d, tmp_path, levelling, None, **kw)["reason"] == "carrier"
    assert got == [(levelling, want)]


def test_the_search_is_one_seam(tmp_path, monkeypatch):
    """Another search goes in through `chain(search=...)`, with the product's inputs; the steps after it are the
    product's."""
    np = pytest.importorskip("numpy")
    from learn import product_rebuild as PR
    from tests.test_product_rebuild import MODEL_SETTINGS, _carrier_ok, _dir, _searched, _Stubs

    s = _Stubs(monkeypatch)
    monkeypatch.setattr(PR, "lufs_carrier_checks", _carrier_ok)
    d = _dir(tmp_path, cls="crunch")
    PR.do_rebuild(d, recipe=lambda f, s: np.asarray(s, np.float64) * 2.0)
    got = []

    def other(dd, part, x32, ref, start, stem, make, lists, log):
        got.append((pathlib.Path(dd), part["amp"], dict(start), make, lists))
        return _searched({"answer": {"select": 0, "settings": dict(MODEL_SETTINGS, **{"amp/bass": 0.7})},
                          "renders": 10, "fallback": None}), 10, None
    r = _chain(d, tmp_path, "lufs", None, search=other)
    assert got and got[0][0] == d and got[0][1] == "ac20" and got[0][3] == "MAKE" and got[0][4] == "LISTS"
    assert not s.calls["stage"]                                                     # the product's search not called
    assert r["route"] == "rebuild" and r["settings"]["amp/bass"] == 0.7 and r["renders"] == 10


# --- the two search checks ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("read,code", [
    ({"mean": -0.12, "lo90": -0.2, "hi90": -0.04}, O.DRV_FOLDS),
    ({"mean": -0.03, "lo90": -0.04, "hi90": -0.01}, O.DRV_DROPS),                 # decided better, not readable
    ({"mean": -0.06, "lo90": -0.10, "hi90": -0.02}, O.DRV_DROPS),                 # decided better, mean above -0.10
    ({"mean": -0.03, "lo90": -0.055, "hi90": -0.005}, O.DRV_DROPS),               # the review's example
    ({"mean": -0.10, "lo90": -0.15, "hi90": -0.05}, O.DRV_FOLDS),                 # the mean at -0.10 passes
    ({"mean": -0.2, "lo90": -0.45, "hi90": 0.01}, O.DRV_DROPS),                   # not wholly under 0
    ({"mean": -0.1, "lo90": -0.3, "hi90": 0.1}, O.DRV_DROPS),
    ({"mean": 0.1, "lo90": 0.05, "hi90": 0.15}, O.DRV_DROPS),
    ({"mean": None, "lo90": None, "hi90": None}, O.DRV_OPEN),
])
def test_drv_codes(read, code):
    assert O.B_code(O.drv_state(read), O.DRV_TABLE) == code
    assert O.B_code(O.drv_state(read, stopped=True), O.DRV_TABLE) == O.DRV_STOPPED


def _r(m, lo, hi):
    return {"mean": m, "lo90": lo, "hi90": hi}


def test_scut_folds_only_on_no_cost_by_tmks_rule_on_both_classes():
    keep, cost, opn = _r(0.0, -0.05, 0.05), _r(0.2, 0.1, 0.3), _r(0.08, -0.01, 0.17)
    assert O.B_code(O.scut_state({"clean": keep, "crunch": keep}), O.SCUT_TABLE) == O.SCUT_FOLDS
    assert O.B_code(O.scut_state({"clean": keep, "crunch": cost}), O.SCUT_TABLE) == O.SCUT_DROPS
    assert O.B_code(O.scut_state({"clean": opn, "crunch": keep}), O.SCUT_TABLE) == O.SCUT_DROPS
    assert O.B_code(O.scut_state({"clean": keep}), O.SCUT_TABLE) == O.SCUT_DROPS     # no crunch read: open
    assert O.B_code(O.scut_state({}, stopped=True), O.SCUT_TABLE) == O.SCUT_STOPPED


def test_the_search_table_names_the_seams_candidate():
    assert O.search_of(None, None) == "product"                                     # both unread
    assert O.search_of(O.DRV_FOLDS, O.SCUT_FOLDS, {"drv": False, "scut": False}) == "product"   # both late
    assert O.search_of(O.DRV_FOLDS, None) == "drive" and O.search_of(None, O.SCUT_FOLDS) == "cut"
    assert O.search_of(O.DRV_DROPS, O.SCUT_DROPS) == "product"
    assert O.search_of(O.DRV_FOLDS, O.SCUT_STOPPED) == "drive"
    assert O.search_of(O.DRV_OPEN, O.SCUT_FOLDS) == "cut"
    assert O.search_of(O.DRV_FOLDS, O.SCUT_FOLDS) == "cut+drive"
    assert set(O.SEARCHES) == {c["search"] for c in O.SEARCH_TABLE}
    s = O.declaration()["search_checks"]
    assert s["never_gates_the_sitting"] and s["keys"] == {"records": O.KEY_SRCH, "outcome": O.KEY_SRCH_OUT}
    assert sum(v["songs"] for v in s["drive"]["songs"].values()) == 21 and sum(s["cut"]["songs"].values()) == 32


def test_the_cut_space_is_c1as_without_the_gate():
    pytest.importorskip("numpy")
    from learn import full_controls as F

    from tests.test_board_tame import _stub_cen

    start = F.c1a_start(_stub_cen(), "ac20")
    full = {d.name for d in F.c1a_space("ac20", start)}
    cut = {d.name for d in O.NoGateSpace()("ac20", start)}
    gate = {"/".join(k) for k in F.GATE_KEYS}
    assert gate & full and not gate & cut and full - cut == gate & full


def test_cut_search_runs_step_one_only_at_100_without_the_gate(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    from learn import board_rebuild_run as R
    from learn import board_search_run as BSR

    seen = {}
    monkeypatch.setattr(BSR, "j0_judge", lambda *a: "JUDGE")
    monkeypatch.setattr(R, "start_reference", lambda *a, **k: (0.5, 2, 0))

    def stage(p, x32, judge, make, lists, start, sref, tol, log=print, budget=None, **kw):
        seen.update(budget=budget, **kw)
        return {"answer": {"select": 0, "settings": {"a/b": 1}}, "renders": 101, "fallback": None}
    monkeypatch.setattr(BSR, "stage", stage)
    rec, renders, code = O.cut_search(tmp_path, {"pkey": "x", "amp": "ac20", "select": 0},
                                      np.zeros(10, np.float32), None, {("a", "b"): 0}, None, "MAKE", "LISTS", None)
    assert seen["budget"] == 100 and seen["step1_only"] and seen["step1_answer"]
    assert isinstance(seen["space"], O.NoGateSpace) and code is None and renders == 103 and rec["search"] == "cut"
    assert O.cut_search(tmp_path, {}, None, None, None, None, None, None, None)[0] == rec     # written once


def test_a_late_drv_fold_gives_the_products_search():
    """Ruling (a), coded (the PR #730 review, finding 4): DRV-folds sealed after Phase 1 started is DRV-unread."""
    assert O.search_input(O.DRV_FOLDS, False, O.DRV_UNREAD) == O.DRV_UNREAD
    assert O.search_of(O.DRV_FOLDS, O.SCUT_DROPS, {"drv": False, "scut": True}) == "product"
    assert O.search_of(O.DRV_FOLDS, O.SCUT_FOLDS, {"drv": False, "scut": True}) == "cut"
    assert O.B_code({"drv": O.DRV_UNREAD, "scut": O.SCUT_UNREAD}, O.SEARCH_TABLE) == "ONESRCH-product"
    assert all(c["code"].startswith("ONESRCH-") for c in O.SEARCH_TABLE) and "SEARCH-" in O.NAMES_TAKEN


def test_the_drive_check_pins_its_songs_and_names_its_rows():
    s = O.declaration()["search_checks"]["drive"]
    assert s["songs"]["brdr-1"]["tags"] == list(O.BRDR1_CRUNCH) and len(set(O.BRDR1_CRUNCH)) == 8
    assert s["deciding_rows"] == [O.ROW_DRIVE, "stored-form"] and O.ROW_DRIVE_TRIM in s["beside_rows"]
    assert s["pass_mean"] == -0.10 and "rule" in s["songs"]["brdr-1"]["carrier"] and "lufs" in s["songs"]["brdd-1"][
        "carrier"]
    assert "U2-route-decision" in O.declaration()["notes"]
