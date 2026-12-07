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
    f = PP.outcome_doc(plan, _eq(plan), two, near, "rp", TQ, fallbacks=[tags[1]])  # N7: a fallback never passes
    assert f["code"] == "PCR-draw" and f["read"]["within"] and f["fallbacks"] == [tags[1]]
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


def test_the_declaration_pins_its_routes_as_declared(monkeypatch):
    """A1 (the crunch-route plan): the clean declaration's routes are the table as declared, not the stage's live ROUTES,
    so U3's flip of crunch leaves phase_product_clean_route equal."""
    from learn import product_rebuild as PR

    assert PP.DECLARED_ROUTES == {"clean": "rebuild", "crunch": "model"}
    before = PP.declaration()
    monkeypatch.setattr(PR, "ROUTES", {"clean": "rebuild", "crunch": "rebuild"})
    assert PP.declaration() == before and before["routes"] == PP.DECLARED_ROUTES


def test_the_clean_source_is_the_default(tmp_path):
    from learn import board_realamp_run as RAR
    from learn import board_rebuild2_run as P2

    s = PP.CLEAN
    assert PP._src(None) is s and (s.name, s.cls, s.route, s.levelling) == ("clean", "clean", "auto", "rule")
    assert s.tags == PP.PARITY_TAGS and s.first == PP.FIRST and (s.key_plan, s.key_outcome) == (PP.KEY_PLAN,
                                                                                                PP.KEY_OUTCOME)
    assert PP.root(tmp_path) == PP.root(tmp_path, s) == tmp_path / PP.ROOT_DIR
    assert PP.work("t", tmp_path, s) == tmp_path / PP.ROOT_DIR / "work" / "t"
    t = PP.PARITY_TAGS[0]
    assert s.sealed_runs(t, tmp_path) == (P2.start_path(t, tmp_path, RAR.PAGE), P2.search_path(t, tmp_path, RAR.PAGE))

    class Other(PP.Source):
        root_dir = "elsewhere"
    assert PP.plan_path(tmp_path, Other()) == tmp_path / "elsewhere" / "plan.json"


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


def _no_machine(monkeypatch, calls=None):
    """The render steps' slot and disk guard, stubbed (a test never takes a real render slot)."""
    calls = [] if calls is None else calls
    monkeypatch.setattr(PP, "machine_check", lambda: calls.append("slot"))
    monkeypatch.setattr(PP, "disk_guard", lambda: calls.append("disk"))
    return calls


def test_search_runs_only_on_input_equal_songs_and_the_first_two_first(tmp_path, monkeypatch):
    from learn import product_rebuild as PR

    _no_machine(monkeypatch)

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
    assert PP.do_search(plan, data=tmp_path, make="M", log=lambda m: None) == 264      # searched songs not again
    assert tags[3] not in seen and len(seen) == 3


def test_every_render_step_takes_a_slot_and_the_disk_guard_before_its_first_render(tmp_path, monkeypatch):
    from learn import product_rebuild as PR

    calls = _no_machine(monkeypatch)
    plan = _plan(2)
    plan["first"] = plan["order"][:2]

    def search(d, make=None, log=print, **k):
        calls.append("render")
        r = {"route": "rebuild", "line": "x", "renders": 1, "answer_sha256": "a" + pathlib.Path(d).name}
        _write(pathlib.Path(d) / "route.json", r)
        return r
    monkeypatch.setattr(PR, "do_search", search)
    _write(PP.root(tmp_path) / "inputs.json", {"songs": {t: {"equal": {k: True for k in PP.INPUTS}}
                                                         for t in plan["order"]}})
    PP.do_search(plan, first=2, data=tmp_path, make="M", log=lambda m: None)
    assert calls == ["disk", "slot", "render"] * 2


def test_a_render_step_stops_below_the_disk_guard(monkeypatch):
    from learn import board as B
    from learn import pretrain_set as PS

    monkeypatch.setattr(PS, "free_gb", lambda: B.DISK_GUARD_GB - 0.5)
    with pytest.raises(SystemExit, match="DISK GUARD"):
        PP.disk_guard()
    monkeypatch.setattr(PS, "free_gb", lambda: B.DISK_GUARD_GB + 0.5)
    assert PP.disk_guard() is None


def test_the_slot_is_taken_once_a_process_after_the_separation_check(monkeypatch):
    from learn import direct_stems as DS
    from learn import local_objective as LO
    from learn import note_replay as NR

    calls = []
    monkeypatch.setattr(PP, "_SLOT", {"held": False})
    monkeypatch.setattr(NR, "no_separation_beside", lambda: calls.append("no-sep"))
    monkeypatch.setattr(LO, "_wait_cap", lambda cap=LO.CAP: calls.append("slot"))
    monkeypatch.setattr(DS, "wait_render_slot", lambda cap=None: calls.append(("servers", cap)))
    PP.machine_check()
    PP.machine_check()
    assert calls == ["no-sep", "slot", ("servers", 3)] and LO.CAP == 3


def test_the_model_and_card_steps_guard_before_their_renders(tmp_path, monkeypatch):
    calls = _no_machine(monkeypatch)
    plan = dict(_plan(1), render_path="rp")
    t = plan["order"][0]
    (PP.work(t, tmp_path)).mkdir(parents=True)
    (PP.work(t, tmp_path) / "answers.json").write_text("{}")
    monkeypatch.setattr(PP, "stem_hash", lambda d: "s" + t)
    monkeypatch.setattr(PP, "_run", lambda cmd, log, env=None: calls.append(cmd[2]))
    monkeypatch.setattr(PP, "model_check", lambda: calls.append("no-sep"))
    PP.do_model(plan, data=tmp_path, log=lambda m: None)
    assert calls == ["disk", "no-sep", "learn.board_realamp_run", "learn.product_path"]

    from learn import board_realamp_run as RAR

    calls.clear()
    monkeypatch.setattr(PP, "product_doc", lambda d: ({"made": "up"}, "x" * 64))
    monkeypatch.setattr(RAR, "card_parts", lambda t, root: {"di": "D", "amp": "A", "place": {"lag": 0}})
    monkeypatch.setattr(RAR, "render_card", lambda di, doc, gate: (calls.append("render") or "Y", None))
    monkeypatch.setattr(RAR, "judge_amp", lambda amp, y, di, lag: {"A": 0.4, "B": 0.5})
    have = PP.do_cards(plan, data=tmp_path, log=lambda m: None, make="M")
    assert calls == ["disk", "slot", "render"] and have[t]["render_path"] == "rp"


def _outcome_world(tmp_path, monkeypatch, recorded_equal=True, cards=None, cards_path="rp"):
    from learn import product_rebuild as PR

    plan = dict(_plan(2), render_path="rp")
    monkeypatch.setattr(PR, "render_path_id", lambda: "rp")
    got = {t: {"stem": "s" + t, "start": "p" + t, "di": "d" + t, "carrier": "c" + t} for t in plan["order"]}
    monkeypatch.setattr(PP, "file_inputs", lambda t, data=None: got[t])
    monkeypatch.setattr(PP, "finals_of", lambda plan, data=None: {t: "a" + t for t in plan["order"]})
    monkeypatch.setattr(PP, "start_rows", lambda tags, data=None: {t: PP.start_row(None, None, None, None)
                                                                   for t in tags})
    eq = {t: {k: True for k in PP.INPUTS} for t in plan["order"]}
    if not recorded_equal:
        eq[plan["order"][1]]["start"] = False         # an `inputs` run before that song's model step finished
    _write(PP.root(tmp_path) / "inputs.json", {"songs": {t: {"equal": eq[t]} for t in plan["order"]}})
    for t in plan["order"]:
        _write(PP.work(t, tmp_path) / "route.json", {"route": "rebuild", "renders": 1, "hashes": dict(got[t])})
    if cards is not None:
        _write(PP.root(tmp_path) / "cards.json", {"songs": cards, "render_path": cards_path})
    return plan


def test_the_outcome_recomputes_the_inputs_and_refuses_a_stale_inputs_json(tmp_path, monkeypatch):
    plan = _outcome_world(tmp_path, monkeypatch, recorded_equal=False)
    with pytest.raises(SystemExit, match="inputs.json is not the work files"):
        PP.do_outcome(plan, tmp_path)
    plan = _outcome_world(tmp_path / "ok", monkeypatch)
    doc, _ = PP.do_outcome(plan, tmp_path / "ok")
    assert doc["code"] == "PCR-exact" and doc["start_renders"]["summary"]["compared"] == 0


def test_the_outcome_refuses_a_route_searched_on_other_inputs(tmp_path, monkeypatch):
    plan = _outcome_world(tmp_path, monkeypatch)
    t = plan["order"][0]
    _write(PP.work(t, tmp_path) / "route.json", {"route": "rebuild", "hashes": {"carrier": "other"}})
    with pytest.raises(SystemExit, match="route.json's"):
        PP.do_outcome(plan, tmp_path)


def test_the_outcome_refuses_a_card_of_another_preset_or_path(tmp_path, monkeypatch):
    t = "000000000000"
    plan = _outcome_world(tmp_path / "a", monkeypatch, cards={t: {"j0_B": 0.5, "preset_sha256": "x"}})
    with pytest.raises(SystemExit, match="not the song's final"):
        PP.do_outcome(plan, tmp_path / "a")
    plan = _outcome_world(tmp_path / "b", monkeypatch, cards={t: {"j0_B": 0.5, "preset_sha256": "a" + t}},
                          cards_path="other")
    with pytest.raises(SystemExit, match="cards.json renders on other"):
        PP.do_outcome(plan, tmp_path / "b")
    plan = _outcome_world(tmp_path / "c", monkeypatch, cards={t: {"j0_B": 0.5, "preset_sha256": "a" + t,
                                                                 "render_path": "other"}})
    with pytest.raises(SystemExit, match="the card renders on other"):
        PP.do_outcome(plan, tmp_path / "c")


def test_the_repeat_table_is_total_and_each_cell():
    assert PP.repeat_table_problems() == []
    assert PP.REPEAT_CODES == ("PCRR-stopped", "PCRR-fault", "PCRR-renderer", "PCRR-varies")
    assert PP.repeat_code("f", "s", ["f", None]) == "PCRR-stopped"
    assert PP.repeat_code("f", "s", ["s", "s"], cause="a named render fault") == "PCRR-fault"
    assert PP.repeat_code("f", "s", ["f", "f"]) == "PCRR-renderer"
    assert PP.repeat_code("f", "s", ["x", "x"]) == "PCRR-varies"
    assert PP.repeat_code("f", "s", ["f", "s"]) == "PCRR-varies"
    assert "REPEAT_TABLE" in next(c["then"] for c in PP.PCR_TABLE if c["code"] == "PCR-draw")


def test_the_start_rows_compare_both_records_and_say_what_is_not_held():
    b = {"render_sha256": "r1", "value": 5.0}
    bq = {"step1": {"start": {"render_sha256": "r1"}}}
    same = PP.start_row(dict(b), b, {"step1": {"start": {"render_sha256": "r1"}}}, bq)
    assert same["start_render"] and same["start_value"] and same["step1_start_render"]
    other = PP.start_row({"render_sha256": "r2", "value": 5.0}, b, None, bq)
    assert other["start_render"] is False and other["start_value"] and other["step1_start_render"] is None
    none = PP.start_row(None, b, None, bq)
    assert none["held"] == {"product": False, "brda1": True}
    s = PP.starts_summary({"t1": same, "t2": other, "t3": none})
    assert s == {"compared": 2, "equal": 1, "differ": ["t2"], "not_held": ["t3"]}


def test_the_starts_step_reads_both_sides_and_writes_nothing_without_a_parity_folder(tmp_path):
    from learn import board_realamp_run as RAR
    from learn import board_rebuild2_run as P2

    t = PP.PARITY_TAGS[0]
    _write(P2.start_path(t, tmp_path, RAR.PAGE), {"render_sha256": "r1", "value": 5.0})
    doc = PP.do_starts(tmp_path, log=lambda m: None)
    assert doc["summary"]["compared"] == 0 and len(doc["summary"]["not_held"]) == 8
    assert doc["rows"][t]["held"] == {"product": False, "brda1": True} and not PP.root(tmp_path).exists()
    _write(PP.work(t, tmp_path) / "start.json", {"render_sha256": "r1", "value": 5.0})
    doc = PP.do_starts(tmp_path, log=lambda m: None)
    assert doc["summary"]["equal"] == 1 and (PP.root(tmp_path) / "starts.json").exists()


def test_the_outcome_refuses_another_render_path(tmp_path, monkeypatch):
    from learn import product_rebuild as PR

    plan = dict(_plan(1), render_path="X|1.0.0|" + "a" * 64)
    monkeypatch.setattr(PR, "render_path_id", lambda: "X|1.0.0|" + "b" * 64)
    with pytest.raises(SystemExit, match="PCR-stopped"):
        PP.do_outcome(plan, tmp_path)


def test_repeat_runs_only_after_a_sealed_draw(tmp_path):
    with pytest.raises(SystemExit, match="PCR-draw"):
        PP.do_repeat(_plan(1), "000000000000", tmp_path)


def test_r1_repeats_that_match_without_a_named_cause_read_varies_never_fault():
    assert PP.repeat_code("f", "s", ["s", "s"]) == "PCRR-varies"
    assert PP.repeat_code("f", "s", ["s", "s"], cause="") == "PCRR-varies"
    then = next(c["then"] for c in PP.REPEAT_TABLE if c["code"] == "PCRR-fault")
    assert "no ship" in then and "until it matches" in then


def test_r1_an_exact_song_is_never_repeated(tmp_path, monkeypatch):
    with pytest.raises(ValueError, match="never repeated"):
        PP.repeat_code("s", "s", ["s", "s"])
    plan = _plan(1)
    t = plan["order"][0]
    _write(PP.root(tmp_path) / "outcome.json", {"code": "PCR-draw"})
    _write(PP.work(t, tmp_path) / "route.json", {"route": "rebuild"})
    calls = _no_machine(monkeypatch)
    monkeypatch.setattr(PP, "finals_of", lambda plan, data=None: {t: "a" + t})      # the sealed answer
    with pytest.raises(SystemExit, match="never repeated"):
        PP.do_repeat(plan, t, tmp_path)
    monkeypatch.setattr(PP, "finals_of", lambda plan, data=None: {t: "other"})
    _write(PP.work(t, tmp_path) / "route.json", {"route": "model"})
    with pytest.raises(SystemExit, match="did not search"):
        PP.do_repeat(plan, t, tmp_path)
    assert calls == []                                                              # refused before any render


def test_the_model_stage_parent_takes_no_render_slot_its_child_does(tmp_path, monkeypatch):
    """The 2026-12-07 deadlock: 3 model shards each took a slot, then each `model-render` child waited for a fourth.
    The parent takes none (only the separation check); `product_path render`, which the child runs, takes its own."""
    import ast

    from learn import direct_stems as DS
    from learn import local_objective as LO
    from learn import note_replay as NR

    took = []
    monkeypatch.setattr(PP, "_SLOT", {"held": False})
    monkeypatch.setattr(NR, "no_separation_beside", lambda: took.append("no-sep"))
    monkeypatch.setattr(LO, "_wait_cap", lambda cap=LO.CAP: took.append("slot"))
    monkeypatch.setattr(DS, "acquire_render_slot", lambda cap=None: took.append("slot"))
    monkeypatch.setattr(DS, "wait_render_slot", lambda cap=None: took.append("slot"))
    monkeypatch.setattr(PP, "disk_guard", lambda: None)
    plan = dict(_plan(1), render_path="rp")
    t = plan["order"][0]
    PP.work(t, tmp_path).mkdir(parents=True)
    (PP.work(t, tmp_path) / "answers.json").write_text("{}")
    monkeypatch.setattr(PP, "stem_hash", lambda d: "s" + t)
    monkeypatch.setattr(PP, "_run", lambda cmd, log, env=None: took.append(cmd[2]))
    PP.do_model(plan, data=tmp_path, log=lambda m: None)
    assert "slot" not in took and took[:2] == ["no-sep", "learn.board_realamp_run"]
    src = (REPO / "learn" / "product_path.py").read_text()          # the child's renders take their own slot
    fn = next(n for n in ast.walk(ast.parse(src)) if isinstance(n, ast.FunctionDef)
              and "LO._wait_cap()" in ast.get_source_segment(src, n) and "fresh_render" in ast.get_source_segment(src, n))
    assert fn is not None
