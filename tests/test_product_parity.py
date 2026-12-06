"""The clean route's parity check (`learn/product_parity.py`): PCR_TABLE and its guard, the read, the outcome on every
path, the ledger's declaration, the plan from sealed records, and the step order. Standard library only, apart from the
steps' tests, which stub the stage."""

import ast
import json
import math
import pathlib

import pytest

from learn import product_parity as PP

REPO = pathlib.Path(__file__).resolve().parents[1]
TQ = {7: 1.895}.get


def test_the_module_imports_only_the_standard_library_at_module_level():
    tree = ast.parse((REPO / "learn" / "product_parity.py").read_text())
    mods = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module.split(".")[0])
    assert mods <= {"__future__", "argparse", "hashlib", "json", "math", "os", "pathlib", "sys", "time"}


def test_the_table_guard_every_state_hits_one_cell():
    assert PP.pcr_table_problems() == []
    assert PP.PCR_CODES == ("PCR-stopped", "PCR-differs", "PCR-exact", "PCR-within", "PCR-draw")
    assert len(PP.pcr_states()) == 16


def test_each_cell():
    assert PP.pcr_code(True, True, True, True) == "PCR-stopped"
    assert PP.pcr_code(False, False, True, True) == "PCR-differs"
    assert PP.pcr_code(False, True, True, False) == "PCR-exact"
    assert PP.pcr_code(False, True, False, True) == "PCR-within"
    assert PP.pcr_code(False, True, False, False) == "PCR-draw"


def test_the_parity_songs_are_the_plans_eight_fold_two_songs():
    assert len(PP.PARITY_TAGS) == 8 == len(set(PP.PARITY_TAGS)) and PP.FIRST == 2
    assert all(len(t) == 12 and int(t, 16) >= 0 for t in PP.PARITY_TAGS)


def test_the_read_needs_the_interval_inside_the_band_and_no_song_beyond_it():
    r = PP.within_read([0.0] * 6 + [0.01, -0.01], TQ)
    assert r["within"] and r["n"] == 8 and abs(r["mean"]) < 1e-12
    assert not PP.within_read([0.0] * 7 + [0.11], TQ)["within"]                   # one song beyond 0.10
    assert not PP.within_read([0.04] * 4 + [0.06] * 4, TQ)["within"]              # the interval leaves +-0.05
    assert not PP.within_read([math.inf] + [0.0] * 7, TQ)["within"]
    assert not PP.within_read([], TQ)["within"]


def _plan(n=8):
    tags = [f"{i:012x}" for i in range(n)]
    return {"order": tags, "songs": {t: {"stem_sha256": "s" + t, "start_sha256": "p" + t, "di_sha256": "d" + t,
                                         "carrier_sha256": "c" + t, "answer_sha256": "a" + t, "sealed_j0_B": 0.5}
                                     for t in tags}}


def _eq(plan, bad=()):
    return {t: {k: t not in bad for k in PP.INPUTS} for t in plan["order"]}


def test_the_outcome_on_every_path():
    plan = _plan()
    tags = plan["order"]
    exact = {t: "a" + t for t in tags}
    assert PP.outcome_doc(plan, _eq(plan), exact, {}, "rp", TQ)["code"] == "PCR-exact"
    d = PP.outcome_doc(plan, _eq(plan, bad=(tags[3],)), exact, {}, "rp", TQ)
    assert d["code"] == "PCR-differs" and d["differing_inputs"] == {tags[3]: list(PP.INPUTS)}
    two = dict(exact, **{tags[0]: "x", tags[1]: "y"})
    near = {tags[0]: {"j0_B": 0.5 * math.exp(0.01)}, tags[1]: {"j0_B": 0.5 * math.exp(-0.01)}}
    w = PP.outcome_doc(plan, _eq(plan), two, near, "rp", TQ)
    assert w["code"] == "PCR-within" and w["exact"] == 6 and w["read"]["within"]
    far = {tags[0]: {"j0_B": 0.5 * math.exp(0.2)}, tags[1]: {"j0_B": 0.5}}
    assert PP.outcome_doc(plan, _eq(plan), two, far, "rp", TQ)["code"] == "PCR-draw"
    s = PP.outcome_doc(plan, _eq(plan), two, {tags[0]: near[tags[0]]}, "rp", TQ)     # a card not rendered
    assert s["code"] == "PCR-stopped" and s["needs"] == [tags[1]]
    m = PP.outcome_doc(plan, {t: v for t, v in _eq(plan).items() if t != tags[5]}, exact, {}, "rp", TQ)
    assert m["code"] == "PCR-stopped" and m["missing"] == [tags[5]]
    u = PP.outcome_doc(plan, _eq(plan), dict(exact, **{tags[2]: None}), {}, "rp", TQ)  # unsearched
    assert u["code"] == "PCR-stopped"


def test_input_equality_is_by_each_hash():
    row = _plan()["songs"]["000000000000"]
    got = {"stem": "s000000000000", "start": "p000000000000", "di": "d000000000000", "carrier": "c000000000000"}
    assert all(PP.input_equal(row, got).values())
    assert PP.input_equal(row, dict(got, carrier=None)) == {"stem": True, "start": True, "di": True, "carrier": False}
    assert not any(PP.input_equal(dict(row, stem_sha256=None), {}).values())


def test_the_declaration_is_in_the_ledger():
    from learn import board as B

    led = json.loads((REPO / B.LEDGER_PATH).read_text())
    e = next(t for t in led["tests"] if t["test_id"] == B.LEDGER_ID)
    assert json.loads(json.dumps(e[PP.KEY_ROUTE])) == json.loads(json.dumps(PP.declaration()))
    assert set(e[PP.KEY_ROUTE]["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    assert e[PP.KEY_RENDER_PATH]["path"]["server_sha256"].startswith("a4bff511")
    ks = list(e)
    assert all(ks.index(k) > ks.index(PP.KEY_ROUTE) for k in (PP.KEY_PLAN, PP.KEY_OUTCOME) if k in e)


def test_the_declaration_is_public_safe():
    from learn import board as B

    text = json.dumps(PP.declaration())
    assert not any(p in text for p in ("/Users/", "~/", "ndsp-presets", ".wav", ".npy", "PF/"))
    assert B.leaks(text, set()) == []


def test_seals_come_from_main_and_must_match():
    e = {PP.KEY_PLAN: {"sha256": "a" * 64}}
    assert PP.seal_refusal(e, PP.KEY_PLAN, "a" * 64) is None
    assert "is not" in PP.seal_refusal(e, PP.KEY_PLAN, "b" * 64)
    assert "origin/main" in PP.seal_refusal({}, PP.KEY_PLAN, "a" * 64)
    assert PP.MAIN_REF == "origin/main"


def test_shards_split_the_songs():
    tags = list(PP.PARITY_TAGS)
    got = PP.mine(tags, (0, 3)) + PP.mine(tags, (1, 3)) + PP.mine(tags, (2, 3))
    assert sorted(got) == sorted(tags)


# --- the steps on stubs -------------------------------------------------------------------------------------------------

def _write(p, obj):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj))


def test_search_runs_only_on_input_equal_songs_and_the_first_two_first(tmp_path, monkeypatch):
    from learn import product_rebuild as PR

    plan = _plan(4)
    plan["first"] = plan["order"][:2]
    tags = plan["order"]
    seen = []

    def search(d, make=None, log=print, **k):
        seen.append(pathlib.Path(d).name)
        r = {"route": "rebuild", "line": "Route: rebuild and search (clean)", "renders": 264,
             "answer_sha256": "a" + pathlib.Path(d).name}
        _write(pathlib.Path(d) / "route.json", r)
        return r
    monkeypatch.setattr(PR, "do_search", search)
    _write(PP.root(tmp_path) / "inputs.json", {"songs": {t: {"equal": {k: t != tags[3] for k in PP.INPUTS}}
                                                         for t in tags}})
    with pytest.raises(SystemExit, match="--first 2"):
        PP.do_search(plan, data=tmp_path, make="M", log=lambda m: None)
    assert PP.do_search(plan, first=2, data=tmp_path, make="M", log=lambda m: None) == 528
    assert PP.do_search(plan, data=tmp_path, make="M", log=lambda m: None) == 264 * 3
    assert tags[3] not in seen


def test_the_outcome_refuses_another_render_path(tmp_path, monkeypatch):
    from learn import product_rebuild as PR

    plan = dict(_plan(1), render_path="X|1.0.0|" + "a" * 64)
    monkeypatch.setattr(PR, "render_path_id", lambda: "X|1.0.0|" + "b" * 64)
    with pytest.raises(SystemExit, match="PCR-stopped"):
        PP.do_outcome(plan, tmp_path)


def test_repeat_runs_only_after_a_sealed_draw(tmp_path):
    with pytest.raises(SystemExit, match="PCR-draw"):
        PP.do_repeat(_plan(1), "000000000000", tmp_path)
