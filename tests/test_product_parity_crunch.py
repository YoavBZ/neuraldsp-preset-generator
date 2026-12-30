"""The crunch route's parity check (`learn/product_parity_crunch.py`, crunch-route plan U1): its tables and guards, the
fallback rows keyed on brdd-1's carriers.json (A2), the gate row (A3), the cards that keep their audio (A7), the
declaration in the ledger, the source adapter, and that nothing reads origin/board or a board runner's ledger (A5).
Standard library only, apart from the steps' tests (numpy) and the real-data tests (skipped where the records are
absent: CI)."""

import ast
import json
import math
import os
import pathlib
import subprocess
import sys

import pytest

from learn import product_parity as PP
from learn import product_parity_crunch as PC

REPO = pathlib.Path(__file__).resolve().parents[1]
TQ = {1: 6.314, 2: 2.920, 3: 2.353, 11: 1.796, 12: 1.782}.get
MODEL_SETTINGS = {"amp/bass": 0.2, "parameters/outputGain": -1.0, "parameters/gateActive": "true",
                  "parameters/gateThreshold": -60.0, "delay/delayActive": "false", "reverb/reverbActive": "false",
                  "tremolo/tremoloActive": "false", "parameters/doublerActive": "false"}


def _no_git(monkeypatch):
    """board.git, board.branch_entry and every git subprocess refused (A5: origin/main is read by the command line
    only, never by a step; origin/board never)."""
    from learn import board as B

    def no(*a, **k):
        raise AssertionError(f"git called: {a}")
    real_run = subprocess.run

    def run(cmd, *a, **k):
        if cmd and str(cmd[0]) == "git":
            raise AssertionError(f"git called: {cmd}")
        return real_run(cmd, *a, **k)
    monkeypatch.setattr(B, "git", no)
    monkeypatch.setattr(B, "branch_entry", no)
    monkeypatch.setattr(subprocess, "run", run)


# --- the module ----------------------------------------------------------------------------------------------------------

def test_the_module_imports_only_the_standard_library_at_module_level():
    tree = ast.parse((REPO / "learn" / "product_parity_crunch.py").read_text())
    mods = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module.split(".")[0])
    assert mods <= {"__future__", "argparse", "contextlib", "hashlib", "json", "math", "pathlib", "sys", "time",
                    "learn"}


def test_no_code_reads_origin_board_or_a_board_runners_ledger():
    """A5: no call to branch_entry, a context's ledger(), require_path or code_check, and no 'origin/board' or
    BOARD_REF outside the docstrings."""
    tree = ast.parse((REPO / "learn" / "product_parity_crunch.py").read_text())
    docs = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.ClassDef)) and node.body \
                and isinstance(node.body[0], ast.Expr) and isinstance(node.body[0].value, ast.Constant):
            docs.add(id(node.body[0].value))
    names, strings = set(), []
    for node in ast.walk(tree):
        if isinstance(node, ast.Attribute):
            names.add(node.attr)
        elif isinstance(node, ast.Name):
            names.add(node.id)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
            strings.append(node.value)
    assert not names & {"branch_entry", "ledger", "require_path", "code_check", "BOARD_REF", "require_plan_seal"}
    assert not any("origin/board" in s for s in strings)


def test_the_tables_guards_every_state_hits_one_cell():
    assert PC.pcr_table_problems() == [] and PC.pcg_table_problems() == []
    assert PC.PCR_CODES == PP.PCR_CODES                                       # the same codes, the crunch rows added
    assert PC.PCG_CODES == ("PCG-stopped", "PCG-inert", "PCG-acts")
    assert len(PC.crunch_states()) == len(PP.PCR_CODES) * 2 * 2 * 4


def test_each_crunch_cell():
    """B2 (the U1 review): PCR-differs first, then PCR-stopped, then the clean cell."""
    for g in (None,) + PC.PCG_CODES:
        for c in (False, True):
            assert PC.crunch_code("PCR-differs", False, c, g) == "PCR-differs"   # a deciding input differs
            for b in PP.PCR_CODES:
                assert PC.crunch_code(b, True, c, g) == "PCR-differs"           # a fallback row differs
    for b in ("PCR-stopped", "PCR-exact", "PCR-within", "PCR-draw"):
        assert PC.crunch_code(b, False, True, None) == "PCR-stopped"             # no gate row
        assert PC.crunch_code(b, False, True, "PCG-stopped") == "PCR-stopped"
        assert PC.crunch_code(b, False, False, "PCG-inert") == "PCR-stopped"     # a fallback row incomplete
    assert PC.crunch_code("PCR-stopped", False, True, "PCG-inert") == "PCR-stopped"
    for b in ("PCR-exact", "PCR-within", "PCR-draw"):
        assert PC.crunch_code(b, False, True, "PCG-inert") == b == PC.crunch_code(b, False, True, "PCG-acts")


def test_each_gate_cell():
    assert PC.pcg_code(False, True, True) == "PCG-stopped" == PC.pcg_code(True, False, True)
    assert PC.pcg_code(True, True, True) == "PCG-inert" and PC.pcg_code(True, True, False) == "PCG-acts"


def test_the_coded_songs():
    from learn import board_rebuild2 as R2

    sys.path.insert(0, str(REPO / "scripts"))
    import model_preset as M

    assert len(PC.ORDER) == 18 and list(PC.ORDER) == sorted(set(PC.ORDER))
    assert len(PC.DECIDING) == 13 and set(PC.DECIDING) | set(PC.FALLBACK_EXPECTED) == set(PC.ORDER)
    assert set(PC.FIRST) <= set(PC.DECIDING) and set(PC.PCG_ANCHORS) <= set(PC.DECIDING)
    assert sorted(c for c, _ in PC.FALLBACK_EXPECTED.values()) == ["carrier"] * 4 + ["rebuild"]
    assert all(abs(p) > 2 for c, p in PC.FALLBACK_EXPECTED.values() if c == "carrier")
    assert tuple(PC.GATE_KEYS) == tuple(M.GATE_KEYS)
    assert R2.NO_REBUILD
    assert PC.KEY_PLAN == PC.KEY_ROUTE + "_parity_plan" and PC.KEY_OUTCOME == PC.KEY_ROUTE + "_parity_outcome"


# --- the pure parts -------------------------------------------------------------------------------------------------------

def test_the_fallbacks_are_read_from_carriers_json():
    from learn import board_rebuild2 as R2

    cj = {"songs": {"a": {"carrier_sha256": "x", "check": {"why": None}},
                    "b": {"carrier_sha256": None, "check": {"why": "placed", "placement_ms": -3.0}},
                    "c": {"carrier_sha256": None, "check": {"why": R2.NO_REBUILD, "placement_ms": None}}},
          "fallbacks": ["text that is never read"]}
    assert PC.expected_fallbacks(cj) == {"b": ("carrier", -3.0), "c": ("rebuild", None)}


def _sealed(code="carrier", place=-3.0):
    return {"stem_sha256": "s", "di_sha256": None if code == "rebuild" else "d", "start_sha256": "st",
            "answer_sha256": "m", "fallback": {"code": code, "placement_ms": place}}


def test_a_fallback_row_as_sealed_and_each_way_it_differs():
    got = {"stem": "s", "di": "d", "start": "st"}
    car = {"fallback": "carrier", "carrier_sha256": None, "check": {"placement_ms": -3.0}}
    route = {"route": "model", "reason": "carrier"}
    ok = PC.fallback_row("t", _sealed(), got, route, car, "m")
    assert ok["problems"] == [] and ok["complete"] and ok["got"]["placement_ms"] == -3.0
    # A2: the right reason at another placement differs
    r = PC.fallback_row("t", _sealed(), got, route, {**car, "check": {"placement_ms": -2.5}}, "m")
    assert r["problems"] == ["placed -2.5 ms, sealed -3.0 ms"]
    assert PC.fallback_row("t", _sealed(), got, route, {**car, "carrier_sha256": "c"}, "m")["problems"]
    assert PC.fallback_row("t", _sealed(), got, route, {**car, "fallback": "rebuild"}, "m")["problems"]
    assert PC.fallback_row("t", _sealed(), got, {"route": "rebuild", "reason": None}, car, "m")["problems"]
    assert PC.fallback_row("t", _sealed(), got, route, car, "other")["problems"]          # not brd-model's preset
    assert PC.fallback_row("t", _sealed(), {**got, "start": "x"}, route, car, "m")["problems"]
    assert PC.fallback_row("t", _sealed(), {**got, "stem": "x"}, route, car, "m")["problems"]
    assert PC.fallback_row("t", _sealed(), {**got, "di": "x"}, route, car, "m")["problems"]
    open_ = PC.fallback_row("t", _sealed(), got, None, car, None)
    assert open_["problems"] == [] and not open_["complete"]
    reb = PC.fallback_row("t", _sealed("rebuild", None), {"stem": "s", "start": "st"},
                          {"route": "model", "reason": "rebuild"}, {"fallback": "rebuild", "carrier_sha256": None}, "m")
    assert reb["problems"] == [] and reb["complete"]


def test_the_search_waits_for_every_fallback_row_as_sealed():
    row = {"problems": [], "complete": True}
    assert "no fallbacks.json" in PC.search_refusal(None)
    assert PC.search_refusal({"songs": {"a": row}}) is None
    assert "PCR-differs" in PC.search_refusal({"songs": {"a": row, "b": {"problems": ["x"], "complete": True}}})
    assert "not complete" in PC.search_refusal({"songs": {"a": {"problems": [], "complete": False}}})


def test_the_search_is_refused_before_it_starts_on_a_differing_fallback(tmp_path, monkeypatch):
    def started(*a, **k):
        raise AssertionError("the search started")
    monkeypatch.setattr(PP, "do_search", started)
    plan = {"deciding": ["a"], "first": [], "order": ["a"]}
    with pytest.raises(SystemExit, match="no fallbacks.json"):
        PC.do_search(plan, data=tmp_path)
    PC.root(tmp_path).mkdir(parents=True)
    (PC.root(tmp_path) / "fallbacks.json").write_text(json.dumps({"songs": {"b": {"problems": ["placed"],
                                                                                   "complete": True}}}))
    with pytest.raises(SystemExit, match="PCR-differs"):
        PC.do_search(plan, data=tmp_path)
    seen = []
    monkeypatch.setattr(PP, "do_search", lambda view, *a, src=None: seen.append((view["order"], src)) or 0)
    (PC.root(tmp_path) / "fallbacks.json").write_text(json.dumps({"songs": {"b": {"problems": [], "complete": True}}}))
    assert PC.do_search({**plan, "order": ["a", "b"]}, data=tmp_path) == 0 and seen == [(["a"], PC.CRUNCH)]


def test_residual_same_sound_and_the_anchor():
    np = pytest.importorskip("numpy")
    a = np.ones(100)
    assert PC.residual_db(a, a) == -math.inf
    assert PC.residual_db(a * 1.01, a) == pytest.approx(-40.0)
    assert PC.residual_db(a[:50], a) == math.inf and PC.residual_db(a, a * 0) == math.inf
    assert PC.ln_pair({"A": 1.0, "B": 2.0}, {"A": 1.0, "B": 1.0}) == {"A": 0.0, "B": math.log(2)}
    assert PC.ln_pair({"A": math.nan, "B": 1.0}, {"A": 1.0, "B": 1.0})["A"] is None
    assert PC.same_sound(-40.0, {"A": 0.01, "B": -0.01}) and not PC.same_sound(-39.9, {"A": 0.0, "B": 0.0})
    assert not PC.same_sound(-60.0, {"A": 0.011, "B": 0.0}) and not PC.same_sound(-60.0, {"A": None, "B": 0.0})
    assert not PC.same_sound(-60.0, {"A": 0.0})
    j = {"A": 0.5, "B": 0.25}
    assert PC.anchor_holds(-100.0, j, j) and PC.anchor_holds(-math.inf, j, j)
    assert not PC.anchor_holds(-99.9, j, j)
    assert not PC.anchor_holds(-120.0, {"A": 0.5, "B": 0.25 * (1 + 2e-6)}, j)
    assert not PC.anchor_holds(-120.0, {"A": 0.5, "B": math.nan}, j)


def test_the_gate_swap_sets_only_the_gate_keys_to_brd_models():
    doc = {"select": 0, "settings": {"amp/bass": 0.5, "parameters/gateActive": "false",
                                     "parameters/gateThreshold": -60.0}}
    model = {"select": 0, "settings": MODEL_SETTINGS}
    new, changed = PC.with_model_gate(doc, model)
    assert changed == ["parameters/gateActive"] and new["settings"]["amp/bass"] == 0.5
    assert new["settings"]["parameters/gateActive"] == "true" and doc["settings"]["parameters/gateActive"] == "false"
    assert PC.with_model_gate(new, model)[1] == []


def _gate_rows(acts=(), anchor_off=()):
    j = {"A": 0.5, "B": 0.25}
    rows = {}
    for t in PC.DECIDING:
        res = -math.inf if t in PC.PCG_ANCHORS else -60.0
        if t in acts:
            res = -20.0
        if t in anchor_off:
            res = -80.0
        rows[t] = {"residual_db": res, "j0": dict(j), "sealed_j0": dict(j)}
    return rows


def test_the_gate_read_on_every_path():
    assert PC.gate_doc_rows(_gate_rows())["code"] == "PCG-inert"
    r = PC.gate_doc_rows(_gate_rows(acts=[PC.DECIDING[0]]))
    assert PC.DECIDING[0] not in PC.PCG_ANCHORS
    assert r["code"] == "PCG-acts" and r["acts_on"] == [PC.DECIDING[0]]
    assert PC.gate_doc_rows(_gate_rows(anchor_off=[PC.PCG_ANCHORS[0]]))["code"] == "PCG-stopped"
    rows = _gate_rows()
    rows.pop(PC.DECIDING[-1])
    assert PC.gate_doc_rows(rows)["code"] == "PCG-stopped"


def test_the_model_gap_beside():
    g = PC.model_gap({"a": 1.0, "b": 1.0, "c": 1.0}, {"a": 1.2, "b": 1.1, "c": 1.3}, TQ)
    assert g["n"] == 3 and g["mean"] < 0 and g["lo90"] < g["mean"] < g["hi90"] and g["sealed"] == -0.179
    assert PC.model_gap({"a": 1.0}, {"a": 1.0})["lo90"] is None


def _outcome_plan():
    songs = {t: {"answer_sha256": f"ans-{t}", "sealed_j0_B": 0.5, "model_j0": {"A": 0.6, "B": 0.6}}
             for t in PC.DECIDING}
    return {"order": list(PC.ORDER), "deciding": list(PC.DECIDING), "first": list(PC.FIRST),
            "fallbacks": sorted(PC.FALLBACK_EXPECTED), "songs": songs}


def test_the_outcome_on_every_path():
    plan = _outcome_plan()
    eq = {t: {k: True for k in PP.INPUTS} for t in PC.DECIDING}
    finals = {t: f"ans-{t}" for t in PC.DECIDING}
    fb = {t: {"expected": {}, "got": {}, "problems": [], "complete": True} for t in PC.FALLBACK_EXPECTED}
    inert = {"code": "PCG-inert"}
    doc = PC.outcome_body(plan, eq, finals, {}, fb, inert, "rp", [], TQ)
    assert doc["code"] == "PCR-exact" and doc["exact"] == 13 and doc["songs"] == 13 and doc["fallbacks_as_sealed"]
    assert doc["same_sound"]["n"] == 13 and doc["model_gap_B"]["n"] == 13 and doc["pcg"] == "PCG-inert"
    bad = dict(fb, **{PC.FALLBACK_EXPECTED and sorted(PC.FALLBACK_EXPECTED)[0]: {
        "expected": {}, "got": {}, "problems": ["placed"], "complete": True}})
    assert PC.outcome_body(plan, eq, finals, {}, bad, inert, "rp", [], TQ)["code"] == "PCR-differs"
    short = dict(fb)
    short.pop(sorted(short)[0])
    assert PC.outcome_body(plan, eq, finals, {}, short, inert, "rp", [], TQ)["code"] == "PCR-differs"
    assert PC.outcome_body(plan, eq, finals, {}, fb, None, "rp", [], TQ)["code"] == "PCR-stopped"
    assert PC.outcome_body(plan, eq, finals, {}, fb, {"code": "PCG-stopped"}, "rp", [], TQ)["code"] == "PCR-stopped"
    t = PC.DECIDING[0]
    off = dict(finals, **{t: "other"})
    cards = {t: {"j0_B": 0.5 * math.exp(0.01), "same_sound": True}}
    w = PC.outcome_body(plan, eq, off, cards, fb, {"code": "PCG-acts"}, "rp", [], TQ)
    assert w["code"] == "PCR-within" and w["exact"] == 12 and w["same_sound"]["n"] == 13
    far = {t: {"j0_B": 0.5 * math.exp(0.3), "same_sound": False}}
    assert PC.outcome_body(plan, eq, off, far, fb, inert, "rp", [], TQ)["code"] == "PCR-draw"
    assert PC.outcome_body(plan, eq, off, {}, fb, inert, "rp", [], TQ)["code"] == "PCR-stopped"   # a card missing
    neq = dict(eq, **{t: dict(eq[t], carrier=False)})
    assert PC.outcome_body(plan, neq, finals, {}, fb, inert, "rp", [], TQ)["code"] == "PCR-differs"
    assert PC.outcome_body(plan, eq, off, cards, fb, inert, "rp", [t], TQ)["code"] == "PCR-draw"   # a search fell back
    # B2: a differing fallback set refuses the search, so it is read with no finals and no gate row: PCR-differs
    r = PC.outcome_body(plan, eq, {}, {}, bad, None, "rp", [], TQ)
    assert r["code"] == "PCR-differs" and r["base_code"] == "PCR-stopped" and r["fallbacks_differ"]
    assert PC.outcome_body(plan, eq, {}, {}, bad, {"code": "PCG-acts"}, "rp", [], TQ)["code"] == "PCR-differs"
    assert PC.outcome_body(plan, neq, {}, {}, fb, None, "rp", [], TQ)["code"] == "PCR-differs"
    inc = dict(fb, **{sorted(fb)[0]: {"expected": {}, "got": {}, "problems": [], "complete": False}})
    r = PC.outcome_body(plan, eq, finals, {}, inc, inert, "rp", [], TQ)
    assert r["code"] == "PCR-stopped" and not r["fallbacks_complete"] and not r["fallbacks_differ"]


def test_the_gate_rows_must_be_on_the_plans_path():
    """N5 (the U1 review): as the cards, every gate row on the plan's render path."""
    assert PC.gate_path_refusal(None, "rp") is None
    assert PC.gate_path_refusal({"render_path": "rp", "songs": {"a": {"render_path": "rp"}}}, "rp") is None
    assert "PCR-stopped" in PC.gate_path_refusal({"render_path": "rp", "songs": {"a": {"render_path": "x"}}}, "rp")
    assert "PCR-stopped" in PC.gate_path_refusal({"render_path": "x", "songs": {}}, "rp")


# --- the declaration --------------------------------------------------------------------------------------------------------

def test_the_declaration_is_in_the_ledger():
    from learn import board as B

    led = json.loads((REPO / B.LEDGER_PATH).read_text())
    e = next(t for t in led["tests"] if t["test_id"] == B.LEDGER_ID)
    assert json.loads(json.dumps(e[PC.KEY_ROUTE])) == json.loads(json.dumps(PC.declaration()))
    assert set(e[PC.KEY_ROUTE]["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    ks = list(e)
    assert ks.index(PC.KEY_ROUTE) > ks.index(PP.KEY_ROUTE)
    assert all(ks.index(k) > ks.index(PC.KEY_ROUTE) for k in (PC.KEY_PLAN, PC.KEY_OUTCOME) if k in e)
    assert json.loads(json.dumps(e[PP.KEY_ROUTE])) == json.loads(json.dumps(PP.declaration()))


def test_the_declaration_is_public_safe():
    from learn import board as B

    text = json.dumps(PC.declaration(), ensure_ascii=False)
    assert not any(p in text for p in ("/Users/", "~/", "ndsp-presets", ".wav", ".npy", "PF/"))
    assert B.leaks(text, set()) == []


def test_the_declaration_pins_the_routes_and_u3_flipped_crunch(monkeypatch):
    from learn import product_parity as PP
    from learn import product_rebuild as PR

    d = PC.declaration()
    assert d["routes_now"] == PP.DECLARED_ROUTES == {"clean": "rebuild", "crunch": "model"}   # as declared (A1)
    assert d["routes_after_u3"] == PR.ROUTES == {"clean": "rebuild", "crunch": "rebuild"}     # U3's flip, live
    assert d["levelling"] == PR.LEVELLING and d["entries"] == PR.ENTRIES
    assert d["parity"]["fallbacks"] == {t: {"code": c, "placement_ms": p} for t, (c, p) in
                                        PC.FALLBACK_EXPECTED.items()}
    monkeypatch.setattr(PR, "ROUTES", {"clean": "rebuild", "crunch": "model"})          # the table before U3
    assert PC.declaration() == d


# --- the source -----------------------------------------------------------------------------------------------------------

def test_the_crunch_source_is_brdd1s(tmp_path):
    from learn import board as B
    from learn import board_dyn_page as PD
    from learn import board_dyn_page_run as BDR
    from learn import board_rebuild2_run as P2

    s = PC.CRUNCH
    assert (s.name, s.cls, s.route, s.levelling) == ("crunch", "crunch", "rebuild", "lufs")
    assert s.tags == PC.ORDER and s.first == PC.FIRST and (s.key_plan, s.key_outcome) == (PC.KEY_PLAN, PC.KEY_OUTCOME)
    t = PC.ORDER[0]
    assert s.sealed_runs(t, tmp_path) == (P2.start_path(t, tmp_path, BDR.PAGE), P2.search_path(t, tmp_path, BDR.PAGE))
    assert s.song_path(t, tmp_path) == B.song_dir(t, PD.root(tmp_path)) / B.SONG_FILES["song"]
    assert PC.root(tmp_path) == tmp_path / "product-parity-crunch" != PP.root(tmp_path)
    assert PC.work(t, tmp_path) == tmp_path / "product-parity-crunch" / "work" / t
    assert PP.plan_path(tmp_path, s) == tmp_path / "product-parity-crunch" / "plan.json"
    assert PC.deciding_view({"order": list(PC.ORDER), "deciding": list(PC.DECIDING), "first": list(PC.FIRST)})[
        "order"] == list(PC.DECIDING)


def test_the_model_stage_runs_the_crunch_class(tmp_path, monkeypatch):
    """The model step passes `--cls crunch` from the source (the stage's search then reaches --route rebuild)."""
    import inspect

    src = inspect.getsource(PP.do_model)
    assert "_src(src).cls" in src
    src = inspect.getsource(PP.do_search)
    assert "_src(src).route" in src


# --- the steps on stubs (numpy) ----------------------------------------------------------------------------------------------

def _work(tmp_path, t, recipe):
    np = pytest.importorskip("numpy")
    from learn import product_rebuild as PR

    d = PC.work(t, tmp_path)
    d.mkdir(parents=True)
    rng = np.random.default_rng(2)
    stem = (0.1 * rng.standard_normal(480000)).astype(np.float32)
    np.savez(d / "window.npz", mix=stem, stem=stem, sep_mix=stem)
    (d / "window.json").write_text(json.dumps({"version": "stem"}))
    (d / "preset.json").write_text(json.dumps({"amp": "ac20", "select": 0, "settings": MODEL_SETTINGS,
                                               "cls": "crunch"}))
    PR.do_rebuild(d, recipe=recipe)
    return d


def _fallback_plan(tmp_path, place=-3.0, passed=False):
    """Two fallback songs' work folders as the real steps leave them before `inputs` (rebuilt, no carrier made): a
    carrier fallback and a rebuild fallback (a non-finite rebuild), with the plan's sealed rows, and the carrier check
    `inputs` runs on the first. -> (plan, dir a, dir b, check)."""
    np = pytest.importorskip("numpy")
    from learn import product_rebuild as PR

    a, b = "aaaaaaaaaaaa", "bbbbbbbbbbbb"
    da = _work(tmp_path, a, lambda f, s: np.asarray(s, np.float64) * 0.5)
    db = _work(tmp_path, b, lambda f, s: np.full(len(s), np.nan))
    assert json.loads((db / "rebuild.json").read_text())["fallback"] == "rebuild"

    def fail(x, g):
        return None, {"why": "placed -3.0 ms off", "finite": True, "placement_ms": -3.0}

    def ok(x, g):
        return np.asarray(x, np.float32), {"why": None, "finite": True, "placement_ms": 0.0}
    ans = PR.preset_sha(PR.board_doc(0, MODEL_SETTINGS))
    songs = {}
    for t, d, code, p in ((a, da, "carrier", place), (b, db, "rebuild", None)):
        songs[t] = {"stem_sha256": PP.stem_hash(d), "start_sha256": PP.start_hash(d), "answer_sha256": ans,
                    "di_sha256": PP.file_sha(d / "rebuilt.npy") if (d / "rebuilt.npy").exists() else None,
                    "fallback": {"code": code, "placement_ms": p}}
    plan = {"fallbacks": [a, b], "deciding": [], "first": [], "order": [a, b], "songs": songs}
    return plan, da, db, (ok if passed else fail)


def test_the_fallback_rows_on_stubs_with_no_render_and_no_git(tmp_path, monkeypatch):
    """B1 (the U1 review): `inputs` on the real flow (no carrier made by hand) completes both rows, the rebuild
    fallback's included (its carrier.json and route.json written by the stage), with no render and no git."""
    plan, da, db, chk = _fallback_plan(tmp_path)
    assert not (db / "carrier.json").exists()
    _no_git(monkeypatch)
    doc = PC.do_inputs(plan, tmp_path, log=lambda m: None, carrier_checks=chk)
    assert {t: r["problems"] for t, r in doc["songs"].items()} == {t: [] for t in plan["fallbacks"]}
    assert all(r["complete"] for r in doc["songs"].values())
    assert doc["songs"]["bbbbbbbbbbbb"]["got"]["reason"] == "rebuild"
    assert doc["songs"]["bbbbbbbbbbbb"]["got"]["carrier_fallback"] == "rebuild"
    ra, rb = (json.loads((d / "route.json").read_text()) for d in (da, db))
    assert (ra["route"], ra["reason"], ra["placement_ms"], ra["entry"]) == ("model", "carrier", -3.0, "brd-model")
    assert (rb["route"], rb["reason"], rb["levelling"]) == ("model", "rebuild", "lufs")
    assert json.loads((db / "carrier.json").read_text())["fallback"] == "rebuild"
    assert PC.search_refusal(json.loads((PC.root(tmp_path) / "fallbacks.json").read_text())) is None
    assert PC.do_fallbacks(plan, tmp_path, log=lambda m: None)["songs"] == doc["songs"]      # a rerun reads them


def test_a_fallback_at_another_placement_refuses_the_search(tmp_path, monkeypatch):
    plan, _, _, chk = _fallback_plan(tmp_path, place=-4.0)
    doc = PC.do_inputs(plan, tmp_path, log=lambda m: None, carrier_checks=chk)
    assert doc["songs"]["aaaaaaaaaaaa"]["problems"] == ["placed -3.0 ms, sealed -4.0 ms"]
    monkeypatch.setattr(PP, "do_search", lambda *a, **k: pytest.fail("the search started"))
    with pytest.raises(SystemExit, match="PCR-differs"):
        PC.do_search({**plan, "deciding": []}, data=tmp_path)


def test_a_fallback_whose_carrier_passes_is_never_searched_from_the_fallback_step(tmp_path):
    plan, da, _, chk = _fallback_plan(tmp_path, passed=True)
    doc = PC.do_inputs(plan, tmp_path, log=lambda m: None, carrier_checks=chk)
    assert "the carrier passed: brdd-1's failed" in doc["songs"]["aaaaaaaaaaaa"]["problems"]
    assert not (da / "route.json").exists() and not doc["songs"]["aaaaaaaaaaaa"]["complete"]


def test_the_card_path_is_render_songs_on_the_same_stubs(tmp_path, monkeypatch):
    """card_core makes board.render_song's calls (render_preset, judge_truth, mix_candidate, the level checks) and its
    -alone audio is the clip render_song saves."""
    np = pytest.importorskip("numpy")
    from learn import audibility_measure as AM
    from learn import board as B
    from learn import board_build as BB

    rng = np.random.default_rng(3)
    parts = {k: rng.standard_normal(1000) for k in ("di", "truth", "ref", "backing")}
    parts.update({"place": {"mode": "m"}, "truth_preset": {}})
    calls = []
    monkeypatch.setattr(B, "song_parts", lambda t, root=None: parts)
    monkeypatch.setattr(B, "truth_control", lambda t, p, root=None: {"passed": True, "cen": {"A": 1.0, "B": 1.0}})
    monkeypatch.setattr(B, "render_preset", lambda di, doc: (calls.append("render") or di * 0.5, 0.25))
    monkeypatch.setattr(B, "judge_truth", lambda truth, y, di: {"A": 0.4, "B": 0.3})
    monkeypatch.setattr(BB, "mix_candidate", lambda y, place, backing: (y + backing, y * 2.0))
    monkeypatch.setattr(B, "level_check", lambda ref, x: (-20.0, None))
    monkeypatch.setattr(B, "knob_record", lambda doc, truth: {})
    monkeypatch.setattr(AM, "audio_sha", lambda y: "r")
    doc = {"select": 0, "settings": MODEL_SETTINGS}
    c = PC.card_core("t", doc, tmp_path)
    rec = B.render_song(PC.ENTRY, "t", doc, tmp_path)
    alone = np.load(B.clip_paths(PC.ENTRY, "t", tmp_path)[1])
    assert np.array_equal(c["alone"], alone) and c["j0"] == rec["j0"] and c["preroll_s"] == rec["preroll_s"]
    assert calls == ["render", "render"]
    monkeypatch.setattr(B, "level_check", lambda ref, x: (-30.0, "off"))
    with pytest.raises(SystemExit, match="PCR-stopped"):
        PC.card_core("t", doc, tmp_path)


def _card_stubs(monkeypatch, alone):
    from learn import board_realamp_run as RAR
    from learn import cc_build as CB

    seen = {"guards": [], "gates": []}
    real = CB.new_renderer
    monkeypatch.setattr(PP, "disk_guard", lambda *a, **k: seen["guards"].append("disk"))
    monkeypatch.setattr(PP, "machine_check", lambda *a, **k: seen["guards"].append("machine"))

    def core(t, doc, sroot, render=None):
        assert isinstance(CB.new_renderer, RAR.PathGate) and CB.new_renderer.want == "RP"
        seen["gates"].append((t, json.dumps(doc, sort_keys=True)))
        return {"j0": {"A": 0.5, "B": 0.25}, "alone": alone, "preroll_s": 0.0, "levels_lufs": -20.0,
                "alone_levels_lufs": -22.0}
    monkeypatch.setattr(PC, "card_core", core)
    monkeypatch.setattr(PC, "heard_alone", lambda t, data=None: alone)
    return seen, real


def test_the_cards_keep_their_audio_and_its_sha_on_the_plans_path(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    from learn import cc_build as CB
    from learn import product_rebuild as PR

    alone = np.linspace(-0.1, 0.1, 500).astype(np.float32)
    seen, real = _card_stubs(monkeypatch, alone)
    _no_git(monkeypatch)
    a, b = "aaaaaaaaaaaa", "bbbbbbbbbbbb"
    same = PR.preset_sha(PR.board_doc(0, MODEL_SETTINGS))
    for t in (a, b):
        PC.work(t, tmp_path).mkdir(parents=True)
        (PC.work(t, tmp_path) / "route.json").write_text(json.dumps({"route": "model", "select": 0,
                                                                     "settings": MODEL_SETTINGS}))
    plan = {"deciding": [a, b], "render_path": "RP",
            "songs": {a: {"answer_sha256": "differs", "sealed_j0": {"A": 0.5, "B": 0.25}, "sealed_j0_B": 0.25},
                      b: {"answer_sha256": same, "sealed_j0": {"A": 0.5, "B": 0.25}, "sealed_j0_B": 0.25}}}
    have = PC.do_cards(plan, tmp_path, log=lambda m: None)
    assert list(have) == [a] and seen["guards"] == ["disk", "machine"] and CB.new_renderer is real
    ap = PC.root(tmp_path) / "cards" / f"{a}-alone.npy"
    assert np.array_equal(np.load(ap), alone) and have[a]["alone_sha256"] == PP.file_sha(ap)
    assert have[a]["residual_db"] == -math.inf and have[a]["same_sound"] and have[a]["render_path"] == "RP"
    assert json.loads((PC.root(tmp_path) / "cards.json").read_text())["songs"][a]["alone_sha256"] == PP.file_sha(ap)
    assert PC.do_cards(plan, tmp_path, log=lambda m: None) == have and seen["guards"] == ["disk", "machine"]


def test_the_gate_row_swaps_only_the_gate_and_checks_the_anchors(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    from learn import board as B

    alone = np.linspace(-0.1, 0.1, 500).astype(np.float32)
    seen, _ = _card_stubs(monkeypatch, alone)
    a, b = "aaaaaaaaaaaa", "bbbbbbbbbbbb"
    model = {"select": 0, "settings": MODEL_SETTINGS}
    dyn = {a: {"select": 0, "settings": dict(MODEL_SETTINGS, **{"amp/bass": 0.7})},
           b: {"select": 0, "settings": dict(MODEL_SETTINGS, **{"parameters/gateActive": "false"})}}
    monkeypatch.setattr(B, "load_entry", lambda name, root=None: (
        {}, "sha", dyn if name == PC.ENTRY else {a: model, b: model}))
    _no_git(monkeypatch)
    j = {"A": 0.5, "B": 0.25}
    plan = {"deciding": [a, b], "anchors": [a], "render_path": "RP",
            "songs": {a: {"sealed_j0": j}, b: {"sealed_j0": j}}}
    doc = PC.do_gate(plan, tmp_path, log=lambda m: None)
    assert doc["songs"][a]["anchor"] and doc["songs"][a]["gate_changed"] == []
    assert doc["songs"][b]["gate_changed"] == ["parameters/gateActive"] and not doc["songs"][b]["anchor"]
    assert json.loads(seen["gates"][1][1])["settings"]["parameters/gateActive"] == "true"
    import hashlib

    assert doc["songs"][a]["preset_sha256"] == hashlib.sha256(B.preset_bytes(dyn[a])).hexdigest()
    assert doc["read"]["code"] == "PCG-stopped"                     # 2 of 13 deciding songs: not complete
    bad = {**plan, "anchors": [b]}
    (PC.root(tmp_path) / "gate.json").unlink()
    with pytest.raises(SystemExit, match="PCG-stopped"):
        PC.do_gate(bad, tmp_path, log=lambda m: None)


# --- real data (brdd-1's records on disk; skipped where they are absent, as on CI) ------------------------------------------

def _need_dyn():
    from learn import board_dyn_page as PD

    w = PD.work_root(None)
    if not (w / "plan.json").exists() or not (w / "carriers.json").exists():
        pytest.skip("brdd-1's records are not on this machine")
    if os.environ.get("CI"):
        pytest.skip("CI")
    return w


def test_the_plan_from_brdd1s_records_under_refused_git(monkeypatch):
    """The plan step on the stored records, seals from this tree's ledger (main's at the declaration), git refused."""
    from learn import board as B

    _need_dyn()
    entry = B.entry_of((REPO / B.LEDGER_PATH).read_text())
    _no_git(monkeypatch)
    plan = PC.plan_doc(None, entry)
    assert plan["order"] == list(PC.ORDER) and plan["deciding"] == list(PC.DECIDING)
    assert plan["anchors"] == list(PC.PCG_ANCHORS) and plan["fallbacks"] == sorted(PC.FALLBACK_EXPECTED)
    assert plan["render_path"] == PP.wanted_path(entry)
    for t in PC.FALLBACK_EXPECTED:
        assert plan["songs"][t]["answer_sha256"] == plan["songs"][t]["model_sha256"] or plan["songs"][t]["fallback"]


def test_the_products_lufs_carrier_is_brdd1s_on_its_stored_files():
    """The product's crunch carrier check (`lufs_carrier_checks` on `silence_plus` of the DI and the stem) with brdd-1's
    reading of the place reproduces its carriers.json on every song: the carrier's sha256, the check's reason and the
    placement (zero renders). With the product's own reading the four songs brdd-1 refused for their place pass, and
    every other carrier is the same one."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("pyloudnorm")
    from learn import board_dyn_page as PD
    from learn import board_rebuild2 as R2
    from learn import board_rebuild2_run as P2
    from learn import board_rebuild_run as R
    from learn import product_rebuild as PR
    from learn import scratch_search as SS

    w = _need_dyn()
    cj = json.loads((w / "carriers.json").read_text())
    n = 0
    for t, row in sorted(cj["songs"].items()):
        if (row.get("check") or {}).get("why") == R2.NO_REBUILD:
            continue
        di = np.load(P2.di_path(t, None, PC._DynWork))
        stem = np.asarray(np.load(P2.window_path(t, PD.root(None)))["stem"], np.float64)
        x, gin = R.silence_plus(di), R.silence_plus(stem)
        car, chk = PR.lufs_carrier_checks(x, gin, placement="envelope")
        assert (None if car is None else SS.npy_sha(car)) == row["carrier_sha256"], t
        assert chk.get("why") == row["check"]["why"] and chk.get("placement_ms") == row["check"]["placement_ms"], t
        own, _ = PR.lufs_carrier_checks(x, gin)
        assert own is not None and (car is None or np.array_equal(own, car)), t
        assert (car is None) == (PC.FALLBACK_EXPECTED.get(t, ("",))[0] == "carrier"), t
        n += 1
    assert n == len(PC.ORDER) - 1
