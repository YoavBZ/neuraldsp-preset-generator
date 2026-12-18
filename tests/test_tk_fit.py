"""Tone King X groundwork, unit U3 (`learn/tk_fit.py`): the census on made-up units (no BKS, every leak dropped, a capture in
both classes clean only), the draw (seeded, repeatable, written once), one fit on U1's and U2's stand-ins (resumed, its
held half from the kept renders, its faults as records), the guards, Phase C's order, budget and next steps, and the
report. Units, values and tags are made up. The fits' tests need numpy (CI has none) and render nothing."""

import ast
import json
import math
import pathlib

import pytest

from learn import board_dial as D
from learn import board_tk as T
from learn import tk_fit as F

REPO = pathlib.Path(__file__).resolve().parents[1]


def test_the_module_imports_only_the_standard_library_at_module_level():
    mods = set()
    for node in ast.parse((REPO / "learn" / "tk_fit.py").read_text()).body:
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module.split(".")[0])
    assert mods <= {"__future__", "argparse", "functools", "hashlib", "json", "math", "os", "pathlib", "random", "sys", "learn"}


def test_the_declared_signatures_and_guards():
    assert T.signature_problems(F) == []
    assert T.guard_problems(F) == []


def test_no_rule_of_board_tk_is_copied():
    """No constant of board_tk's is set again here, and its rules are called by name."""
    tree = ast.parse((REPO / "learn" / "tk_fit.py").read_text())
    mine = {t.id for n in tree.body if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Name)}
    mine |= {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
    assert {n for n in mine if hasattr(T, n)} <= {"main", "PLUGIN_ROOT"}
    called = {n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name) and n.value.id == "T"}
    assert {"leak_table", "distinct_units", "sealed_draw", "tkc_class", "tkc_pool", "centre_classes", "ch_state", "fit_budget",
            "set_aside", "start_refusal", "settings_sha", "sounds"} <= called


# --- the census -----------------------------------------------------------------------------------------------------------

def read_unit(unit, cls, set_="cap1", di="goat/item_1", amp="x1", lag=-20, **prt):
    if set_ == "cap1":
        prt = {"creator": "maker " + unit[-4:], "player": "player1", **prt}
    elif set_ == "goat":
        prt = {"band": "GOAT player1", **prt}
    return {"set": set_, "unit": unit, "amp": amp, "lag": lag, "prt": {"di": di, "cls": cls, **prt}}


def counts(units):
    out = {}
    for r in units:
        k = f"{r['amp']}|{r['prt']['cls']}"
        out[k] = out.get(k, 0) + 1
    return out


def rows_of(units):
    return F.rows_of_labels([f"{r['unit']}|{r['amp']}" for r in units], {**counts(units), "x9|clean": 0}, units)


def songs(**at):
    out = [{"tag": f"{w}-{i}", "which": w, "di": None, "session": None, "backing": None, "label": None, "band": None}
           for w, n in T.LEAK_SETS.items() for i in range(n)]
    for i, (k, v) in enumerate(at.items()):
        out[i if k != "band" else -1][k] = v
    return out


def test_a_label_is_matched_to_its_one_unit():
    us = [read_unit("cap/a#x1", "clean"), read_unit("goat/item_2@30.0#amp_1", "crunch", "goat", "goat/item_2"),
          read_unit("cap/b#x1", "clean", "n12", "set9/BandA_SongB_Full/07_GtrDI.wav", creator="m", player="Band A")]
    rows = rows_of(us)
    assert rows[0] == {"unit": "cap/a#x1", "set": "cap1", "cls": "clean", "label": "cap/a#x1|x1", "di": "goat/item_1",
                       "session": "goat/item_1", "band": "goatplayer1", "creator": "maker a#x1", "lag": -20}
    assert rows[1]["creator"] is None and rows[1]["session"] == "goat/item_2"
    assert (rows[2]["di"], rows[2]["session"], rows[2]["band"]) == ("bandasongb/07_gtrdi.wav", "bandasongb", "banda")
    with pytest.raises(SystemExit, match="0 read units"):
        F.rows_of_labels(["cap/z#x1|x1"], {}, us)
    with pytest.raises(SystemExit, match="2 read units"):
        F.rows_of_labels(["cap/a#x1|x1"], {}, us + us[:1])
    with pytest.raises(SystemExit, match="counts"):
        F.rows_of_labels(["cap/a#x1|x1"], {"x1|crunch": 1}, us)
    with pytest.raises(SystemExit, match="no lag"):
        rows_of([read_unit("cap/a#x1", "clean", lag=None)])


@pytest.mark.parametrize("set_", ["bks", "panel"])
def test_no_bks_unit_enters_the_census(set_):
    with pytest.raises(SystemExit, match=set_):
        rows_of([read_unit("cap/a#x1", "clean"), read_unit("s/b#x1", "crunch", set_, band="B")])


def test_the_census_drops_every_leak_and_counts_what_is_left():
    us = [read_unit("cap/a#x1", "clean", di="goat/item_1"), read_unit("cap/b#x1", "clean", di="goat/item_2"),
          read_unit("cap/c#x1", "crunch", di="goat/item_3"), read_unit("cap/d#x1", "crunch", di="goat/item_4"),
          read_unit("cap/e#x1", "clean", "n12", "s/BandE_S_Full/1.wav", creator="m", player="Band E"),
          read_unit("cap/f#x1", "clean", "n12", "s/BandF_S_Full/1.wav", creator="m", player="Band F"),
          read_unit("cap/g#x1", "clean", "n12", "s/BandG_S_Full/1.wav", creator="m", player="Band G")]
    rec = F.census_body(rows_of(us), songs(di="goat/item_1", session="bandfs", backing="goat/item_3", label="cap/d#x1|x1",
                                           band="bande"))
    assert T.record_problems("census", rec) == [] and rec["leaks"] == []
    assert [u["unit"] for u in rec["units"]] == ["cap/b#x1", "cap/g#x1"]
    assert {d["unit"]: d["why"] for d in rec["dropped"]} == {
        "cap/a#x1": "leak: di_file, label_di", "cap/c#x1": "leak: backing_session", "cap/d#x1": "leak: label",
        "cap/e#x1": "leak: band", "cap/f#x1": "leak: session"}
    assert rec["leak_kinds"] == {"backing_session": 1, "band": 1, "di_file": 1, "label": 1, "label_di": 1, "session": 1}
    assert rec["counts"] == {"clean": {"cap1": 1, "n12": 1}, "crunch": {}}
    with pytest.raises(SystemExit, match="protected songs"):
        F.census_body(rows_of(us), songs()[1:])


def test_a_capture_in_both_classes_is_clean_only_and_creators_are_counted_beside():
    us = [read_unit("cap/a#x1", "crunch", creator="m1"), read_unit("cap/a#x2", "clean", amp="x2", creator="m1"),
          read_unit("cap/b#x2", "clean", amp="x2", creator="m1"), read_unit("cap/b#x1", "clean", creator="m1"),
          read_unit("cap/c#x1", "clean", di="goat/item_9"), read_unit("cap/c#x2", "crunch", amp="x2", creator="m3"),
          read_unit("goat/item_2@3#amp_1", "crunch", "goat", "goat/item_2")]
    rec = F.census_body(rows_of(us), songs(di="goat/item_9"))
    assert [(u["unit"], u["cls"]) for u in rec["units"]] == [
        ("cap/a#x2", "clean"), ("cap/b#x1", "clean"), ("cap/c#x2", "crunch"), ("goat/item_2@3#amp_1", "crunch")]
    assert rec["creators"] == {"clean": {"cap1": 1}, "crunch": {"cap1": 1, "goat": 0}}
    assert len(rec["dropped"]) == 3


def census_of(clean, crunch):
    """A census record from {set: n} a class."""
    return {"schema": T.SCHEMAS["census"][0], "dropped": [], "leaks": [], "counts": {}, "creators": {}, "units": [
        {"unit": f"{s}/{c}{i:02d}#x1", "set": s, "cls": c} for c, by in zip(T.CLASSES, (clean, crunch))
        for s, n in by.items() for i in range(n)]}


def test_the_census_is_written_once_behind_its_guard(monkeypatch, tmp_path):
    us = [read_unit("cap/a#x1", "clean")]
    monkeypatch.setattr(F, "kept_units", lambda data: rows_of(us))
    monkeypatch.setattr(F, "protected_songs", lambda data: songs())
    monkeypatch.setattr(T, "board_entry", lambda: {})
    for f in (F.census, F.write_draw):
        with pytest.raises(SystemExit, match=T.KEY):
            f(tmp_path)
    assert not list(tmp_path.iterdir())
    monkeypatch.setattr(T, "board_entry", lambda: T.stub_entry("C0"))
    rec = F.census(tmp_path)
    path = T.path_of("census", tmp_path)
    text = path.read_text()
    assert json.loads(text) == rec == F.census(tmp_path)
    us.append(read_unit("cap/b#x1", "clean"))
    with pytest.raises(SystemExit, match="written once"):
        F.census(tmp_path)
    assert path.read_text() == text


def test_brd_dials_census_must_be_the_sealed_one(monkeypatch, tmp_path):
    from learn import dial_fans as DF
    from learn import stem_pairs as SP

    p = DF.census_path(tmp_path)
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps({"labels": ["u|x1"], "counts": {"labels": {"by_amp_cls": {"x1|clean": 1}}}}))
    monkeypatch.setattr(SP, "labels_by_key", lambda: {"u|x1": {}})
    monkeypatch.setattr(T, "board_entry", lambda: {D.KEY_CENSUS: {"sha256": F.sha_text(p.read_text())}})
    assert F.dial_labels(tmp_path) == (["u|x1"], {"x1|clean": 1})
    monkeypatch.setattr(SP, "labels_by_key", dict)
    with pytest.raises(SystemExit, match="no longer stored"):
        F.dial_labels(tmp_path)
    monkeypatch.setattr(T, "board_entry", lambda: {D.KEY_CENSUS: {"sha256": "0"}})
    with pytest.raises(SystemExit, match="sealed"):
        F.dial_labels(tmp_path)


def test_the_recordings_come_from_one_data_root(monkeypatch, tmp_path):
    from learn import pipeline_fix as P

    with pytest.raises(SystemExit, match="data root"):
        F.read_rows(tmp_path)
    monkeypatch.setattr(P, "DATA", tmp_path)
    monkeypatch.setattr(F, "_all_read_units", lambda: ["x"])
    assert F.read_rows(tmp_path) == ["x"]


# --- the draw ---------------------------------------------------------------------------------------------------------------

def test_the_draw_is_seeded_repeatable_and_balanced_by_set():
    cen = census_of({"p": 25, "q": 1}, {"p": 21, "q": 36, "r": 2})
    d = F.draw(cen)
    assert T.record_problems("draw", {**d, "census_sha256": "0"}) == []
    assert d == F.draw({**cen, "units": cen["units"][::-1]}) and d != F.draw(cen, seed=1)
    assert d["seed"] == T.TK_SEED and len(d["fits"]) == 60 == len({tuple(r.values()) for r in d["fits"]})
    assert {c: (len(d["drawn"][c]), len(d["reserve"][c])) for c in T.CLASSES} == {"clean": (15, 11), "crunch": (15, 44)}
    for c in T.CLASSES:
        assert sorted(d["drawn"][c] + d["reserve"][c]) == sorted(u["unit"] for u in cen["units"] if u["cls"] == c)
    assert [u.split("/")[0] for u in d["drawn"]["crunch"]][:8] == ["p", "q", "r", "p", "q", "r", "p", "q"]
    assert d["a2"] == [{"unit": d["drawn"][c][0], "cls": c, "channel": "rhythm"} for c in T.CLASSES]
    assert all(r in d["fits"][:4] for r in d["a2"])
    first = d["fits"][:T.FIRST_FITS]
    assert {(c, ch): sum((r["cls"], r["channel"]) == (c, ch) for r in first) for c in T.CLASSES for ch in T.CHANNELS} == {
        (c, ch): 6 for c in T.CLASSES for ch in T.CHANNELS}
    with pytest.raises(SystemExit, match="clean: 14"):
        F.draw(census_of({"p": 14}, {"p": 15}))


def test_the_draw_is_written_once(monkeypatch, tmp_path):
    monkeypatch.setattr(T, "board_entry", lambda: T.stub_entry("C0"))
    with pytest.raises(SystemExit, match="no census"):
        F.write_draw(tmp_path)
    F.write_once(T.path_of("census", tmp_path), census_of({"p": 20}, {"p": 20}))
    rec = F.write_draw(tmp_path)
    path = T.path_of("draw", tmp_path)
    text = path.read_text()
    assert T.record_problems("draw", rec) == [] and F.write_draw(tmp_path) == rec == T.sealed_draw(tmp_path, T.stub_entry("A1", tmp_path))
    T.path_of("census", tmp_path).write_text(F.dumps(census_of({"p": 21}, {"p": 20})))
    with pytest.raises(SystemExit, match="written once"):
        F.write_draw(tmp_path)
    assert path.read_text() == text
    T.path_of("census", tmp_path).write_text(F.dumps({**census_of({"p": 21}, {"p": 20}), "leaks": [1]}))
    with pytest.raises(SystemExit, match="leaks"):
        F.write_draw(tmp_path)


# --- one fit ------------------------------------------------------------------------------------------------------------------

@pytest.fixture
def stubs(monkeypatch, tmp_path):
    """U1's and U2's stand-ins, the sealed stub draw and 10 s of made-up audio. -> (phase(name), the opened renderers)."""
    np = pytest.importorskip("numpy")
    from learn import pretrain_set as PS

    T.stub_draw(tmp_path)
    monkeypatch.setattr(PS, "free_gb", lambda: 1000.0)
    di = np.random.default_rng(1).uniform(-1, 1, 480000).astype(np.float32)
    monkeypatch.setattr(F, "unit_inputs", lambda unit, data=None: (di, 0.5 * np.asarray(di, np.float64), -20))
    made = []

    def phase(name, **kw):
        out = T.install_stubs(monkeypatch, "tk_render", "tk_route", phase=name, data=tmp_path, **kw)
        real = out["tk_render"].new_renderer

        def opened():
            made.append(real())
            return made[-1]
        out["tk_render"].new_renderer = opened
        return out
    return phase, made


def quiet(*_):
    pass


A2_ROW = {"unit": "stub/clean00#x1", "cls": "clean", "channel": "rhythm"}


def test_one_fit_reads_its_held_half_from_the_searchs_own_renders(stubs, tmp_path):
    phase, made = stubs
    m = phase("A2")
    rec = F.fit_one(A2_ROW, tmp_path, log=quiet)
    assert T.record_problems("fit", rec) == [] and rec["usable"] and rec["why"] is None
    assert rec["renders"] == 4 == sum(r.renders for r in made) and rec["rendered_again"] == []    # none but the search's own
    di, ref, lag = F.unit_inputs("u")
    half = m["tk_route"].half_judge(di, ref, lag, T.MORGAN_LATENCY)
    start_, final = made[0].calls[-1], made[1].calls[-1]
    want = [half(di.astype(float) * T.StubRenderer.hashed(x), "B") for x in (start_, final)]
    assert [rec["held"]["start"], rec["held"]["final"]] == pytest.approx(want)
    assert rec["held"]["d"] == pytest.approx(math.log(want[1] / want[0]))
    assert set(rec["checkpoints"]) == {"50", "100", "200"}
    n = len(made)
    assert F.fit_one(A2_ROW, tmp_path, log=quiet) == json.loads(T.path_of("fit", tmp_path, **A2_ROW).read_text())
    assert len(made) == n                                                        # written once: nothing is rendered again


def test_the_search_gets_half_a_only(stubs, tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    from learn import board_ceil as BC

    m, seen = stubs[0]("A2", latency=60), {}
    real = m["tk_route"].j0_judge

    def j0_judge(x32, ref_blank, lag, search, latency):
        seen.update(ref=ref_blank, lag=lag, search=search, latency=latency)
        return real(x32, ref_blank, lag, search, latency)
    m["tk_route"].j0_judge = j0_judge
    F.fit_one(A2_ROW, tmp_path, log=quiet)
    assert BC.blank_refusal(seen["ref"]) is None and np.any(F.unit_inputs("u")[1] != seen["ref"])
    assert (seen["lag"], seen["search"], seen["latency"]) == (-20, "A", 60)


def test_a_fit_resumes_from_its_stored_search(stubs, tmp_path):
    """The record lost: the kept renders give the same held half with no render. One kept render lost or swapped: that one is
    rendered again, fresh, and counted."""
    np = pytest.importorskip("numpy")
    phase, made = stubs
    phase("A2")
    rec = F.fit_one(A2_ROW, tmp_path, log=quiet)
    path, folder = T.path_of("fit", tmp_path, **A2_ROW), T.path_of("fit_run", tmp_path, **A2_ROW)
    path.unlink()
    n = len(made)
    assert F.fit_one(A2_ROW, tmp_path, log=quiet) == rec and len(made) == n
    for which, spoil in (("start", lambda p: p.unlink()), ("final", lambda p: np.save(p, np.ones(480000)))):
        path.unlink()
        spoil(folder / F.KEPT.format(which=which))
        again = F.fit_one(A2_ROW, tmp_path, log=quiet)
        assert again["held"] == rec["held"] and again["rendered_again"] == [which] and again["renders"] == rec["renders"] + 2


def test_a_render_that_does_not_come_back_is_a_fault(stubs, tmp_path):
    phase, _ = stubs
    phase("A2")
    F.fit_one(A2_ROW, tmp_path, log=quiet)
    T.path_of("fit", tmp_path, **A2_ROW).unlink()
    (T.path_of("fit_run", tmp_path, **A2_ROW) / F.KEPT.format(which="final")).unlink()
    phase("A2", gain=lambda x: 0.3)
    rec = F.fit_one(A2_ROW, tmp_path, log=quiet)
    assert not rec["usable"] and "final did not render back" in rec["why"] and rec["held"]["d"] is None


def test_a_fault_is_a_record_and_a_refusal_is_not(stubs, tmp_path):
    phase, _ = stubs
    phase("A2", gain=lambda x: 0.0)                                              # a silent first render: Silent
    rec = F.fit_one(A2_ROW, tmp_path, log=quiet)
    assert T.record_problems("fit", rec) == [] and not rec["usable"] and "silence" in rec["why"]
    assert rec["held"] == {"start": None, "final": None, "d": None} and rec["renders"] == 1
    other = {**A2_ROW, "unit": "stub/crunch00#x1", "cls": "crunch"}
    m = phase("A2")
    search = m["tk_route"].search
    m["tk_route"].search = lambda *a, **k: {**search(*a, **k), "refused": {"start": [1, 2]}}
    rec = F.fit_one(other, tmp_path, log=quiet)
    assert not rec["usable"] and rec["why"] == "the search refused: start" and rec["renders"] == 4
    T.path_of("fit", tmp_path, **other).unlink()
    m["tk_route"].search = lambda *a, **k: (_ for _ in ()).throw(SystemExit("another given preset"))
    with pytest.raises(SystemExit, match="another given"):
        F.fit_one(other, tmp_path, log=quiet)
    assert not T.path_of("fit", tmp_path, **other).exists()


def test_an_unusable_final_is_a_fault_though_the_search_fell_back(stubs, tmp_path):
    m = stubs[0]("A2")
    search = m["tk_route"].search

    def unusable(*a, **k):
        rec = search(*a, **k)
        return {**rec, "fallback": "step1", "final_fresh": {**rec["final_fresh"], "unusable": "peak"}}
    m["tk_route"].search = unusable
    rec = F.fit_one(A2_ROW, tmp_path, log=quiet)
    assert not rec["usable"] and rec["why"] == "the final render is unusable: peak" and rec["search"]["fallback"] == "step1"


def test_a_start_the_rules_refuse_is_a_fault_before_any_render(stubs, tmp_path):
    phase, made = stubs
    m = phase("A2")
    m["tk_render"].factory_start = lambda cls, ch, root=None: ("s", T.stub_settings(ch, **{"ampParameters/sectionActive": "false"}))
    rec = F.fit_one(A2_ROW, tmp_path, log=quiet)
    assert rec["why"] == T.FALLBACKS["start_forms"] and rec["renders"] == 0 and made == []
    m["tk_render"].factory_start = lambda cls, ch, root=None: ("s", T.stub_settings("lead"))
    with pytest.raises(SystemExit, match="other channel"):
        F.fit_one({**A2_ROW, "unit": "stub/crunch00#x1", "cls": "crunch"}, tmp_path, log=quiet)


# --- the guards: nothing runs without its seals ----------------------------------------------------------------------------

def test_the_58_held_fits_need_both_brdi_1_and_the_users_go(stubs, monkeypatch, tmp_path):
    phase, made = stubs
    phase("C")
    d = json.loads(T.path_of("draw", tmp_path).read_text())
    held = [r for r in d["fits"] if r not in d["a2"]]
    full = T.stub_entry("C", tmp_path)
    assert len(held) == 58 and full[T.KEY_C_GO]["go"] is True and full[T.KEY_BRDI_OUT]
    for gone, why in (((T.KEY_BRDI_OUT,), "until brdi-1 is read"), ((T.KEY_C_GO,), "no user's yes"),
                      ((T.KEY_BRDI_OUT, T.KEY_C_GO), "until brdi-1 is read"), ((T.KEY_CHECK,), "TKR-ok")):
        monkeypatch.setattr(T, "board_entry", lambda: {k: v for k, v in full.items() if k not in gone})
        for r in held:
            with pytest.raises(SystemExit, match=why):
                F.fit_one(r, tmp_path, log=quiet)
        for f in (F.fit, F.report):
            with pytest.raises(SystemExit, match=why):
                f(tmp_path)
    assert made == [] and not (T.root(tmp_path) / "fit" / "fits").exists()
    monkeypatch.setattr(T, "board_entry", lambda: full)
    assert F.fit_one(held[0], tmp_path, log=quiet)["usable"]


def test_the_checks_two_fits_need_the_sealed_draw_and_recipe(stubs, monkeypatch, tmp_path):
    phase, made = stubs
    phase("A2")
    full = T.stub_entry("A2", tmp_path)
    for bad in ({}, {k: v for k, v in full.items() if k != T.KEY_RECIPE}, {k: v for k, v in full.items() if k != T.KEY_FIT_DRAW},
                {**full, T.KEY_FIT_DRAW: {"sha256": "0"}}):
        monkeypatch.setattr(T, "board_entry", lambda: bad)
        with pytest.raises(SystemExit):
            F.fit_one(A2_ROW, tmp_path, log=quiet)
    monkeypatch.setattr(T, "board_entry", lambda: full)
    with pytest.raises(SystemExit, match="not in the draw"):
        F.fit_one({**A2_ROW, "unit": "stub/clean99#x1"}, tmp_path, log=quiet)
    assert made == []


def test_the_disk_guard_stops_a_fit(stubs, monkeypatch, tmp_path):
    from learn import pretrain_set as PS

    phase, made = stubs
    phase("A2")
    monkeypatch.setattr(PS, "free_gb", lambda: 14.0)
    with pytest.raises(SystemExit):
        F.fit_one(A2_ROW, tmp_path, log=quiet)
    assert made == [] and not T.path_of("fit", tmp_path, **A2_ROW).exists()


# --- Phase C's fits and the report, on made-up fit records -----------------------------------------------------------------------

def fit_rec(row, d=-0.3, usable=True, a=0.5, final=None, budget=200, gains=(0.2, 0.5, 0.5), **settings):
    base = T.stub_settings(row["channel"])
    marks = dict(zip(("50", "100", "200"), (math.exp(-g) for g in gains)))
    ok = {"start": 1.0, "final": math.exp(d) if final is None else final, "d": d}
    return {"schema": T.SCHEMAS["fit"][0], **row, "start": "stub", "usable": usable, "why": None if usable else "stub",
            "held": ok if usable else {"start": None, "final": None, "d": None}, "checkpoints": marks, "renders": 270,
            "search": {"budget": budget, "start_settings": base, "answer": {"settings": {**base, **settings}},
                       "step1": {"start": {"value": 1.0}}, "final_fresh": {"value": a}}}


def put(data, row, rec):
    F.write_once(T.path_of("fit", data, **row), rec)


@pytest.fixture
def phase_c(monkeypatch, tmp_path):
    d = T.stub_draw(tmp_path)
    d["reserve"] = {c: [f"stub/{c}{i}#x1" for i in range(15, 20)] for c in T.CLASSES}
    d["fits"] = F.fit_rows(d["drawn"])
    T.path_of("draw", tmp_path).write_text(json.dumps(d))
    monkeypatch.setattr(T, "board_entry", lambda: T.stub_entry("C", tmp_path))
    return d


def wobble(i, mean, size):
    return mean + (size if i % 2 else -size)


def fill(data, d, clean=(-0.3, 0.05), crunch=(-0.3, 0.05), **kw):
    for i, r in enumerate(d["fits"]):
        m, s = clean if r["cls"] == "clean" else crunch
        put(data, r, fit_rec(r, wobble(i // 4, m, s), **kw))


def test_labels_write_both_classes_centres_once(phase_c, tmp_path):
    fill(tmp_path, phase_c)
    rec = F.report(tmp_path)
    assert T.record_problems("fit_report", rec) == []
    assert rec["tkc"] == "TKC-labels" and rec["to_run"] is None and rec["renders"] == 60 * 270 and rec["budget"] == 200
    assert rec["classes"]["clean"]["cells"] == {"rhythm": 15, "lead": 15} and rec["classes"]["clean"]["hi90"] < 0
    cen = json.loads(T.path_of("centres", tmp_path).read_text())
    assert T.record_problems("centres", cen) == [] and len(cen["fits_sha256"]) == 60
    assert sorted(cen["cells"]) == ["clean|lead", "clean|rhythm", "crunch|lead", "crunch|rhythm"]
    assert rec["centres_sha256"] == F.sha_text(T.path_of("centres", tmp_path).read_text())
    text = T.path_of("fit_report", tmp_path).read_text()
    assert F.report(tmp_path) == rec and T.path_of("fit_report", tmp_path).read_text() == text


@pytest.mark.parametrize("crunch, code", [((0.3, 0.05), "TKC-none"), ((0.0, 0.01), "TKC-none"), ((-0.02, 0.6), "TKC-open")])
def test_a_class_without_labels_gets_no_centres(phase_c, tmp_path, crunch, code):
    fill(tmp_path, phase_c, crunch=crunch)
    phase_c["reserve"]["crunch"] = []                                            # the supply has ended: the read is the last
    T.path_of("draw", tmp_path).write_text(json.dumps(phase_c))
    rec = F.report(tmp_path)
    assert rec["tkc"] == code and rec["tkc_by_class"] == {"clean": "TKC-labels", "crunch": code}
    assert sorted(json.loads(T.path_of("centres", tmp_path).read_text())["cells"]) == ["clean|lead", "clean|rhythm"]
    assert all(n.startswith("clean") for n in json.loads(T.path_of("centres", tmp_path).read_text())["fits_sha256"])


def test_no_class_with_labels_writes_no_centres(phase_c, tmp_path):
    fill(tmp_path, phase_c, clean=(0.3, 0.05), crunch=(0.3, 0.05))
    rec = F.report(tmp_path)
    assert rec["tkc"] == "TKC-none" and rec["centres_sha256"] is None and not T.path_of("centres", tmp_path).exists()


def test_undecided_is_never_read_as_failed(phase_c, tmp_path):
    """An interval across 0 is TKC-open with its next step, not written; the channel cell stays open too."""
    fill(tmp_path, phase_c, clean=(-0.02, 0.6))
    rec = F.report(tmp_path)
    assert rec["classes"]["clean"]["lo90"] < 0 < rec["classes"]["clean"]["hi90"]
    assert rec["tkc"] == rec["tkc_by_class"]["clean"] == "TKC-open" and rec["to_run"].endswith("clean 5")
    assert "failed" not in json.dumps({k: rec[k] for k in ("when", "then", "to_run")})
    assert not T.path_of("fit_report", tmp_path).exists() and not T.path_of("centres", tmp_path).exists()


def test_under_15_a_cell_is_open_and_gives_no_centre(phase_c, tmp_path):
    fill(tmp_path, phase_c)
    r = phase_c["fits"][1]
    path = T.path_of("fit", tmp_path, **r)
    path.unlink()
    put(tmp_path, r, fit_rec(r, usable=False))
    rec = F.report(tmp_path)
    assert rec["classes"]["clean"]["cells"] == {"rhythm": 15, "lead": 14} and rec["classes"]["clean"]["hi90"] < 0
    assert rec["tkc_by_class"] == {"clean": "TKC-open", "crunch": "TKC-labels"} and rec["centres_sha256"] is None
    fits = [F.stored_fit(x, tmp_path) for x in phase_c["fits"]]
    assert "clean|lead" not in F.centres(fits) and "clean|rhythm" in F.centres(fits)


def test_a_missing_fit_stops_the_report(phase_c, tmp_path):
    fill(tmp_path, phase_c)
    T.path_of("fit", tmp_path, **phase_c["fits"][7]).unlink()
    with pytest.raises(SystemExit, match="1 of 60"):
        F.report(tmp_path)
    put(tmp_path, phase_c["fits"][7], fit_rec(phase_c["fits"][8]))               # another fit's record under this name
    with pytest.raises(SystemExit, match="another"):
        F.report(tmp_path)


def test_the_centres_are_brd_dials_medians_and_modes():
    rows = [{"unit": f"u{i}", "cls": "clean", "channel": "rhythm"} for i in range(15)]
    key, mic, drive, hpf = "parameters/inputGain", T.MIC_KEYS["right"], T.DRIVES, T.EQ_KEYS[9]
    fits = [fit_rec(r, **{key: str(i - 7), mic: "5" if i < 9 else "3", drive[0]: "true" if i < 5 else "false",
                          drive[1]: "0.9" if i < 5 else "0.1", hpf: "20" if i < 7 else "100" if i == 7 else "500"})
            for i, r in enumerate(rows)]
    cell = F.centres(fits)["clean|rhythm"]
    s = cell["settings"]
    assert cell["n"] == 15 and set(s) == set(T.stub_settings())
    assert float(s[key]) == pytest.approx(0, abs=1e-6) and s[mic] == "5" and s[drive[0]] == "false"
    assert float(s[drive[1]]) == pytest.approx(0.9)                              # the median where it can sound
    assert float(s[hpf]) == pytest.approx(100, rel=1e-4)
    assert s["ampParameters/leadVolume"] == T.stub_settings()["ampParameters/leadVolume"]     # the other channel: the start's
    assert F.centres(fits[:14]) == {} and F.centres(fits[:14] + [fit_rec(rows[14], usable=False)]) == {}
    fits[3]["search"]["start_settings"] = {}
    with pytest.raises(SystemExit, match="one start"):
        F.centres(fits)


def test_the_channel_cell():
    def two(u, rhythm, lead):
        """(half A, half B) of each channel."""
        return [fit_rec({"unit": u, "cls": "clean", "channel": ch}, a=a, final=b)
                for ch, (a, b) in zip(T.CHANNELS, (rhythm, lead))]
    pays = sum((two(f"u{i}", (0.2, 0.2), (0.4, 0.4 + i / 100)) for i in range(8)), [])
    row = F.channel_row(pays)
    assert row["code"] == "CH-pays" and row["units"] == 8 and row["note"] == T.LEAD_START_RULE
    assert F.channel_row(two("u", (0.2, 0.4), (0.3, 0.1)))["mean"] == pytest.approx(math.log(0.4 / 0.2))   # picked on A, read on B
    assert F.channel_row(sum((two(f"u{i}", (0.2, 0.3), (0.4, 0.3)) for i in range(8)), []))["code"] == "CH-small"
    noisy = sum((two(f"u{i}", (0.2, 0.2 if i % 2 else 0.5), (0.4, 0.4)) for i in range(8)), [])
    assert F.channel_row(noisy)["code"] == "CH-open" and F.channel_row([])["code"] == "CH-open"
    assert F.channel_row(pays[:1] + pays[2:])["units"] == 7                      # a unit with one channel is left out


def test_the_budget_waits_for_the_first_24_and_then_stands():
    rows = [{"unit": f"u{i}", "cls": "clean", "channel": "rhythm"} for i in range(24)]
    first = [fit_rec(r, gains=(0.2, 0.46, 0.5)) for r in rows]
    assert F.budget_after(first) == 100 and F.budget_after(first[:23] + [None]) is None
    assert F.budget_after([fit_rec(r, gains=(0.2, 0.4, 0.5)) for r in rows]) == 200
    assert F.budget_after(first[:23] + [fit_rec(rows[23], usable=False, gains=(9, 9, 9))]) == 100
    assert F.budget_after([fit_rec(r) for r in rows], [None, fit_rec(rows[0], budget=50)]) == 50
    with pytest.raises(SystemExit, match="usable"):
        F.budget_after([fit_rec(r, usable=False) for r in rows])
    with pytest.raises(SystemExit, match="2 budgets"):
        F.budget_after(first, [fit_rec(rows[0], budget=b) for b in (50, 100)])


@pytest.fixture
def runs(phase_c, monkeypatch, tmp_path):
    """`fit` with `fit_one` standing in: it writes a record and notes its budget."""
    calls = []
    T.install_stubs(monkeypatch, "tk_render", "tk_route")

    def fit_one(row, data=None, make=None, factory=None, config=None, budget=None, log=print):
        calls.append((row, budget))
        rec = fit_rec(row, budget=budget or 200, gains=(0.2, 0.46, 0.5))
        put(data, row, rec)
        return rec
    monkeypatch.setattr(F, "fit_one", fit_one)
    return phase_c, calls


def go(data, shard=(0, 1), **kw):
    said = []
    F.fit(data, shard, make=object, log=said.append, **kw)
    return said[-1]


def test_the_fits_run_in_draw_order_resume_and_take_the_budget(runs, tmp_path):
    d, calls = runs
    put(tmp_path, d["fits"][2], fit_rec(d["fits"][2], gains=(0.2, 0.46, 0.5)))   # A2's, already there
    assert go(tmp_path, (0, 2)).startswith("FIT WAITS")                          # its half of the first 24, then it stops
    assert [c for c in calls] == [(r, None) for r in d["fits"][:24:2] if r != d["fits"][2]]
    calls.clear()
    assert go(tmp_path, (1, 2)).startswith("FIT DONE")
    assert calls == [(r, None if i < 12 else 100) for i, r in enumerate(d["fits"][1::2])]
    calls.clear()
    assert go(tmp_path, (0, 2)).startswith("FIT DONE") and calls == [(r, 100) for r in d["fits"][24::2]]
    calls.clear()
    assert go(tmp_path).startswith("FIT DONE") and calls == []


def test_a_thin_class_is_rerun_once(runs, tmp_path):
    d, calls = runs
    bad = [r for r in d["fits"] if r["cls"] == "clean"][:8] + [r for r in d["fits"] if r["cls"] == "crunch"][:1]
    for i, r in enumerate(d["fits"]):
        put(tmp_path, r, fit_rec(r, wobble(i // 4, -0.3, 0.05), usable=r not in bad))
    rec = F.report(tmp_path)
    assert rec["tkc"] == "TKC-thin" and rec["to_run"] == "rerun 8 refused fits, once" and not T.path_of("fit_report", tmp_path).exists()
    T.path_of("fit_run", tmp_path, **bad[0]).mkdir(parents=True)
    go(tmp_path, (0, 2), rerun=True)
    go(tmp_path, (1, 2), rerun=True)                                             # the second shard still sees clean as thin
    assert sorted(r["unit"] + r["channel"] for r, _ in calls) == sorted(r["unit"] + r["channel"] for r in bad[:8])
    assert T.aside_path(T.path_of("fit_run", tmp_path, **bad[0])).is_dir()
    calls.clear()
    go(tmp_path, rerun=True)
    assert calls == []                                                           # once
    rec = F.report(tmp_path)
    assert rec["tkc_by_class"] == {"clean": "TKC-labels", "crunch": "TKC-open"} and rec["renders"] == 68 * 270


def test_still_thin_after_its_rerun_is_the_last_read(phase_c, tmp_path):
    bad = [r for r in phase_c["fits"] if r["cls"] == "clean"][:8]
    for i, r in enumerate(phase_c["fits"]):
        put(tmp_path, r, fit_rec(r, wobble(i // 4, -0.3, 0.05), usable=r not in bad))
    for r in bad:
        T.set_aside(T.path_of("fit", tmp_path, **r))
        put(tmp_path, r, fit_rec(r, usable=False))
    rec = F.report(tmp_path)
    assert rec["tkc"] == "TKC-thin" and rec["to_run"] is None and T.path_of("fit_report", tmp_path).exists()
    assert sorted(json.loads(T.path_of("centres", tmp_path).read_text())["cells"]) == ["crunch|lead", "crunch|rhythm"]


def test_more_units_come_from_the_reserve_of_an_open_class_only(runs, tmp_path):
    d, calls = runs
    with pytest.raises(SystemExit, match="own fits"):
        go(tmp_path, more={"clean": 1})
    fill(tmp_path, d, clean=(-0.1, 0.4), budget=100)
    with pytest.raises(SystemExit, match="TKC-labels"):
        go(tmp_path, more={"crunch": 1})
    with pytest.raises(SystemExit, match="holds 5"):
        go(tmp_path, more={"clean": 6})
    with pytest.raises(SystemExit, match="two steps"):
        go(tmp_path, more={"clean": 1}, rerun=True)
    go(tmp_path, (0, 2), more={"clean": 2})
    with pytest.raises(SystemExit, match="2 of 64"):                             # a reserve unit begun is read on both channels
        F.report(tmp_path)
    go(tmp_path, (1, 2), more={"clean": 2})
    assert [b for _, b in calls] == [100] * 4 and {r["unit"] for r, _ in calls} == set(d["reserve"]["clean"][:2])
    rec = F.report(tmp_path)
    assert rec["classes"]["clean"]["drawn"] == 34
    T.path_of("fit_report", tmp_path).write_text("{}")
    with pytest.raises(SystemExit, match="report is written"):
        go(tmp_path, more={"clean": 3})


def test_the_command_line_prints_counts_only(monkeypatch, capsys, tmp_path, phase_c):
    cen = {**census_of({"p": 20}, {"p": 20}), "counts": {"clean": {"p": 20}}, "leak_kinds": {}}
    monkeypatch.setattr(F, "kept_units", lambda data: [])
    monkeypatch.setattr(F, "protected_songs", lambda data: [])
    monkeypatch.setattr(F, "census_body", lambda rows, songs: cen)
    F.main(["census", "--data-dir", str(tmp_path)])
    T.path_of("draw", tmp_path).unlink()
    F.main(["draw", "--data-dir", str(tmp_path)])
    d = json.loads(T.path_of("draw", tmp_path).read_text())
    fill(tmp_path, d)
    F.main(["report", "--data-dir", str(tmp_path)])
    said = capsys.readouterr().out
    assert "60 fits" in said and F.sha_text(T.path_of("draw", tmp_path).read_text()) in said and "TKC-labels" in said
    assert "#x1" not in said and "Parameters/" not in said
    for bad in (["fit", "--shard", "3/3"], ["fit", "--more", "loud=1"]):
        with pytest.raises(SystemExit):
            F.main(bad)
