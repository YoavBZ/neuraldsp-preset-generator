"""brd-clear's stop test, the runner (`learn/clear_settle.py`): the guards, the booking and the caps, the true guitars'
wiring, and a rehearsal of every step on a made-up data root (`tests/clear_rehearsal.py`: made-up guitars, a stand-in
renderer, a cheap score; no plugin; with CLEAR_REAL_SCORE=1 the real score and the full search). numpy behind
importorskip."""

import json
import math
import os
import pathlib
import re
import shutil
import subprocess
import sys

import pytest

from learn import board_clear as C
from learn import clear_settle as S

REPO = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tests"))

A, B_, ONE = "14561c71fa72", "535de94945fc", "8e2aa53f8d9f"            # two songs with a second guitar, one without
MADE = "0640d7622402"


def test_no_numpy_at_import():
    code = "import sys; import learn.clear_settle; print('numpy' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False", out.stderr


def test_the_lead_in_is_the_products():
    pytest.importorskip("numpy")
    from learn import board_dyn as D

    assert S.LEAD == D.LEAD


# --- the guards (pure) ------------------------------------------------------------------------------------------------------

def test_launch_refusals():
    ok = dict(free_gb=20.0, need_gb=1.0, ports=50_000, servers=0)
    assert S.launch_refusal(**ok) is None
    assert "DISK" in S.launch_refusal(**{**ok, "free_gb": 15.9})
    assert "DISK" in S.launch_refusal(**{**ok, "free_gb": 16.1, "need_gb": 1.2})       # would end under 15
    assert "could not be read" in S.launch_refusal(**{**ok, "ports": None})
    assert S.launch_refusal(**{**ok, "ports": 200_000}) is None
    assert "tell the user" in S.launch_refusal(**{**ok, "ports": 200_001})
    assert S.launch_refusal(**{**ok, "servers": 2}) is None
    assert "render processes" in S.launch_refusal(**{**ok, "servers": 3})


def test_no_step_runs_on_other_code_or_another_declaration():
    entry = {p: C.declaration(p) for p in C.PHASES}
    assert S.guard((entry, True, "", "abc")) == (entry, "abc")
    for state in ((entry, False, "", "abc"), (entry, True, " M learn/x.py", "abc"), (None, True, "", "abc"),
                  ({**entry, C.PHASE_RECORD: {}}, True, "", "abc")):
        with pytest.raises(SystemExit):
            S.guard(state)


def test_the_caps():
    assert S.cap_refusal(0, 0, 336, 336) is None
    assert "paused" in S.cap_refusal(1, 1, 336, 336)
    assert "paused" in S.cap_refusal(0, 8700, 360, 3100)
    live, dead = (lambda pid: True), (lambda pid: False)
    a = {"renders": 100, "need": 360, "done": False, "pid": 1}
    assert S.booked([a], live) == 360 and S.booked([a], dead) == 100
    assert S.booked([{**a, "renders": 500}], live) == 500 and S.booked([{**a, "done": True}], live) == 100


def test_the_book_reserves_before_a_search(tmp_path):
    book = S.Book(tmp_path)
    one = book.open(C.PHASE_RECORD, "record", "x", 3000)
    with pytest.raises(SystemExit, match="CAP REFUSED.*not CLE-fault"):
        book.open(C.PHASE_RECORD, "record", "y", 200)
    one.tick()
    one.close()
    assert book.used(C.PHASE_RECORD) == book.used() == 1
    book.open(C.PHASE_RECORD, "record", "y", 200).close()


def test_nothing_is_written_under_the_inputs(tmp_path):
    with pytest.raises(SystemExit, match="read only"):
        S.path(tmp_path, "inputs", "x.json")


def test_more_than_two_chains_are_refused(tmp_path):
    s, other = S.Settle(tmp_path), S.Settle(tmp_path)
    for k in ((0, 3), (2, 2), (1, 1)):
        with pytest.raises(SystemExit, match="at most 2"), s.chain(k):
            pass
    with s.chain((0, 2)):
        with pytest.raises(SystemExit, match="runs already"), other.chain((0, 1)):
            pass
        with other.chain((1, 2)):
            pass
    with s.chain((0, 1)):                                                # a whole run holds both chains
        with pytest.raises(SystemExit, match="runs already"), other.chain((1, 2)):
            pass


# --- the guitars ------------------------------------------------------------------------------------------------------------

def test_the_true_guitars_wiring():
    """Out of place: taken, exempt, with the reason kept. Silent for half the song: still refused."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    from learn import board_rebuild_run as R

    import clear_rehearsal as X

    stem = R.silence_plus(X.parts(A)[1])
    late = np.roll(R.silence_plus(S.ten(X.parts(A)[0])), 480)            # 10 ms late
    late[:S.LEAD] = 0
    car, rec = S.arm_checks(late, stem)
    assert car.dtype == np.float32 and rec["placement_exempt"] and rec["refused_place"] and rec["why"] is None
    half = late.copy()
    half[len(half) // 2:] = 0
    car, rec = S.arm_checks(half, stem)
    assert car is None and rec["why"] and not rec["placement_exempt"]


def test_the_draw():
    pytest.importorskip("numpy")
    from learn import full_controls as F
    from learn import local_objective as LO

    import clear_rehearsal as X

    st = X.start_settings()
    specs = [dict(module=d.module, key=d.key, kind=d.kind, lo=d.lo, hi=d.hi, values=list(d.values))
             for d in F.c1a_space(X.AMP, LO.tdict(st))]
    drawn = [S.draw(A, k, st, specs) for k in range(1, 7)]
    assert drawn[0] == S.draw(A, 1, st, specs) and len({json.dumps(d) for d in drawn}) == 6
    for d in drawn:
        assert set(d) == set(st)
        assert all(d[k] == st[k] for k in st if "gate" in k)
        assert "true" in (d["cabParameters/leftCabActive"], d["cabParameters/rightCabActive"])


# --- the rehearsal ----------------------------------------------------------------------------------------------------------

class Crash(RuntimeError):
    pass


@pytest.fixture(scope="module")
def built(tmp_path_factory):
    """(The made-up root on a few songs, the module's patches.)"""
    pytest.importorskip("numpy")
    pytest.importorskip("scipy")
    import clear_rehearsal as X

    mp = pytest.MonkeyPatch()
    for k, v in dict(SONGS=(A, B_, ONE), SECOND_DRY=(A, B_), ONE_GUITAR=(ONE,), LOUD=(A,), RECORD_SONGS=(MADE, ONE, A),
                     RECORD_ONEG_T=(MADE, ONE), RECORD_TWOG=(ONE, A)).items():
        mp.setattr(C, k, v)
    X.stand_ins(mp, quick=not os.environ.get("CLEAR_REAL_SCORE"))       # set: the real score and the full search budget
    root = X.build(tmp_path_factory.mktemp("clear") / "root")
    yield root, X
    mp.undo()


@pytest.fixture
def root(built, tmp_path):
    shutil.copytree(built[0], tmp_path / "root")
    return tmp_path / "root"


def tree(d):
    return {str(p): S.file_sha(p) for p in sorted(pathlib.Path(d).rglob("*")) if p.is_file()}


def refuses(f, *a, match=""):
    with pytest.raises(SystemExit, match=match):
        f(*a)


def change(p, f):
    d = json.loads(p.read_text())
    f(d)
    p.write_text(json.dumps(d))


def test_the_rehearsal_end_to_end(built, root):
    _, X = built
    said = []
    s = X.settle(root, log=said.append)
    before = tree(C.inputs_dir(root))
    refuses(s.rank_read, match="not complete")
    refuses(s.control, match="not read yet")
    refuses(s.twog, match="not read yet")
    refuses(s.record, match="not read yet")
    refuses(s.read, match="not read yet")

    s.rank()
    assert s.book.used(C.PHASE_RANK) == 2 * 22 + 15
    r1 = s.rank_read()
    assert r1["code"] is None and r1["r1"]["songs"] == 3 and r1["start_control"]["bit_exact"] == 3
    assert r1["r1"]["sum"]["second"]["by_session"]["n"] == 2
    s.rank()                                                             # done: no render again
    assert s.book.used(C.PHASE_RANK) == 59

    refuses(s.twog, match="control is not run")
    c = s.control()
    assert c["ok"] and c["ln"] == {"search": 0.0, "trim": 0.0}
    refuses(s.twog_read, match="not complete")
    s.twog((0, 2))
    refuses(s.twog_read, match="1 of 3")
    s.twog((1, 2))
    r2 = s.twog_read()
    assert r2["code"] in C.CODES[2:] and r2["r2"]["songs"] == r2["r2"]["sessions"] == 3
    assert r2["flags"]["record-differs"] == C.NOT_READ
    for t in C.SONGS:
        rec = S.read_json(C.root(root) / "twog" / f"{t}.json")
        assert set(rec["rows"]) == {"trim", "untrimmed", "cp100", "raw"} and rec["search_differs"] == []

        # its guitar is the dry sum, its stem and start the stored search's, its carrier the one R1 ranked with
        ranked = S.read_json(C.root(root) / "rank" / f"{t}.json")
        stored = S.read_json(C.folder(t, root) / "rebuild.json")
        assert rec["inputs"]["guitar_file_sha256"] == S.file_sha(C.sum_path(t, root))
        assert rec["inputs"]["stem_sha256"] == stored["stem_sha256"] == ranked["stem_sha256"]
        assert rec["inputs"]["carrier_sha256"] == ranked["carriers"].get("sum", ranked["carriers"]["true"])
        assert rec["inputs"]["window_sha256"] == rec["inputs"]["folder_window_sha256"]
        work = C.root(root) / "twog" / t
        assert S.read_json(work / "preset.json") == S.read_json(C.folder(t, root) / "preset.json")
    # the deciding number is the trimmed finals' on the unseen half, by session
    j = {t: S.read_json(C.root(root) / "twog" / f"{t}.json")["rows"]["trim"]["j0"]["B"] for t in C.SONGS}
    o = {t: S.read_json(root / "board-tame/trim/brda-1" / t / "score.json")["rows"][S.OPPONENT_ROW]["j0"]["B"] for t in C.SONGS}
    assert r2["r2"]["all"] == C.one_read({t: math.log(j[t] / o[t]) for t in C.SONGS})

    refuses(s.read, match="not complete")
    s.record((0, 2))
    s.record((1, 2))
    end = s.read()
    assert end["code"] == r2["code"]
    assert end["r3"]["oneg_t_record"]["by_session"]["n"] == end["r3"]["twog_record"]["by_session"]["n"] == 2
    assert C.NOT_READ not in end["flags"].values()
    rows = S.read_json(C.root(root) / "record" / C.ONEG_T / f"{MADE}.json")["rows"]
    assert set(rows) == {"trim", "untrimmed", "cp100", *C.OFF_HOME}
    for arm, tags, which in ((C.ONEG_T, C.RECORD_ONEG_T, C.true_path), (C.TWOG, C.RECORD_TWOG, C.sum_path)):
        for t in tags:
            got = S.read_json(C.root(root) / "record" / arm / f"{t}.json")["inputs"]
            assert got["guitar_file_sha256"] == S.file_sha(which(t, root, True))
            assert got["window_sha256"] == S.file_sha(C.record_folder(arm, t, root) / "window.npz")
    assert end["renders"] == s.book.used() <= C.CAP_ALL
    assert tree(C.inputs_dir(root)) == before

    said.clear()
    assert X.settle(root, log=said.append).read() == json.loads(json.dumps(end))     # read once, then only shown again
    text = "\n".join(said)
    assert not re.search("|".join(C.SONGS + C.RECORD_SONGS), text)                   # no song is named with a number
    assert not re.search(r"\bclass|clean|crunch|diagnostic", text) and "diagnostic" in end
    assert "OUTCOME" in text and "(E10)" in text and "(E11)" in text and "(E12)" in text and "(E15)" in text


def test_the_halves_of_the_ranking_error():
    """The number is read on the searched half, the truth on the unseen one; a silent preset is left out for all."""
    two = C.SECOND_DRY[0]
    rows = [{"preset": p, "guitar": g, "sounds": not (p == "h6" and g == "sum"),
             "stem": {"A": 2.0 ** i, "B": 1.0}, **({"truth": {"A": 1.0, "B": 2.0 ** i}} if g == "true" else {})}
            for i, p in enumerate(C.PRESETS) for g in C.GUITARS]
    got = S.Settle("/nowhere").rank_errors({"tag": two, "rows": rows})
    assert all(got[g]["A"]["err"] == pytest.approx(0) and got[g]["B"]["err"] > 0.5 for g in C.GUITARS)
    assert {got[g]["A"]["presets"] for g in C.GUITARS} == {6}
    one = [x for x in rows if x["guitar"] != "sum"]
    assert S.Settle("/nowhere").rank_errors({"tag": C.ONE_GUITAR[0], "rows": one})["sum"]["A"]["presets"] == 7
    with pytest.raises(SystemExit, match="no renders through the dry sum"):
        S.Settle("/nowhere").rank_errors({"tag": two, "rows": one})


def test_r1_can_end_it(built, root):
    _, X = built
    s = X.settle(root, log=lambda m: None)
    s.rank()

    def worthless(rec):
        for i, r in enumerate(x for x in rec["rows"] if x["guitar"] == "sum"):
            r["stem"] = dict.fromkeys("AB", 1e4 ** (i % 2))
    for t in (A, B_):
        change(C.root(root) / "rank" / f"{t}.json", worthless)
    assert s.rank_read()["code"] == C.END
    refuses(s.control, match="R2 does not run")
    refuses(s.twog, match="R2 does not run")
    refuses(s.twog_read, match="no R2")
    end = s.read()
    assert end["code"] == C.END and set(end["flags"].values()) == {C.NOT_READ}
    assert end["training_question"]["blocked_by"] == [C.END]


def test_a_changed_input_is_refused(built, root):
    import numpy as np

    _, X = built
    p = C.true_path(B_, root)
    np.save(p, np.load(p) * 0.5)
    refuses(X.settle(root, log=lambda m: None).rank, match="not the file check.json names")
    X.seal(root)                                                         # even sealed, it is not the stored true DI
    refuses(X.settle(root, log=lambda m: None).rank, match="not the true DI")


def test_unchecked_inputs_are_refused(built, root):
    _, X = built
    change(C.check_path(root), lambda c: c.update(ok=False))
    refuses(X.settle(root).rank, match="not checked and ok")


def test_a_song_out_of_time_is_left_out_and_said(built, root):
    _, X = built
    X.write(C.guitars_path(B_, root), {"usable": False, "why": "made up", "guitars": [{"accepted": False}]})
    X.seal(root)
    s = X.settle(root, log=lambda m: None)
    s.rank()
    r = s.rank_read()
    assert r["left_out"] == [B_] and r["faults"] == [] and r["r1"]["songs"] == 2


def test_a_start_that_misses_is_a_fault(built, root):
    _, X = built
    s = X.settle(root, log=lambda m: None)
    s.rank()
    change(C.root(root) / "rank" / f"{A}.json", lambda d: d["start_control"].update(ln=0.002))
    r = s.rank_read()
    assert r["code"] == C.FAULT and "r1" not in r                        # the fault, no numbers
    refuses(s.control, match="R2 does not run")
    assert s.read()["code"] == C.FAULT


def through_r1(X, root, **k):
    s = X.settle(root, log=lambda m: None, **k)
    s.rank()
    assert s.rank_read()["code"] is None
    return s


def test_a_control_that_misses_stops_r2(built, root):
    _, X = built
    s = through_r1(X, root)

    def moved(t):
        t["rungs"][S.OPPONENT_ROW]["passes"][-1]["final_fresh"]["value"] *= 1.01
    change(root / "board-tame/trim/brda-1" / C.CONTROL_SONG / "trim.json", moved)
    assert s.control()["ok"] is False
    refuses(s.twog, match="control failed")
    assert s.read()["code"] == C.FAULT


def test_a_crash_keeps_its_count_and_the_step_goes_on(built, root):
    _, X = built
    s = through_r1(X, root)
    s.control()
    used = s.book.used()

    class Breaks(X.Rig):
        n = 0

        def render(self, *a):
            Breaks.n += 1
            if Breaks.n > 40:
                raise Crash()
            return super().render(*a)

    class BadRoom(X.Room):
        def renderer(self, want):
            return Breaks
    with pytest.raises(Crash):
        X.settle(root, log=lambda m: None, machine=BadRoom()).twog()
    assert s.book.used() == used + 41                                    # the one that broke counts as well
    s.twog()
    assert s.twog_read()["code"] in C.CODES[2:]


def test_a_crash_while_scoring_renders_only_the_rows_left(built, root):
    _, X = built
    s = through_r1(X, root)
    s.control()
    s.twog()
    p = C.root(root) / "twog" / f"{A}.json"
    before = json.loads(p.read_text())

    def two_rows_left(d):
        d["complete"] = False
        del d["rows"]["cp100"], d["rows"]["raw"]
    change(p, two_rows_left)
    used = s.book.used()
    s.twog()
    after = json.loads(p.read_text())
    assert s.book.used() == used + 2 * C.SCORE_RENDERS and after["complete"]
    assert {k: v["j0"] for k, v in after["rows"].items()} == {k: v["j0"] for k, v in before["rows"].items()}


def test_which_presets_are_scored(built, tmp_path):
    """The trimmed final, the search's own answer, and the best within the first 100 trials: three different records."""
    _, X = built
    start = X.start_settings()

    def at(v):
        return {**start, "ac20Amp/ac20Volume": v}
    X.write(tmp_path / "preset.json", {"cls": "clean", "amp": X.AMP, "select": X.SELECT, "settings": start})
    X.write(tmp_path / "route.json", {"select": X.SELECT, "settings": at("0.11")})
    X.write(tmp_path / "search.json", {"answer": {"select": X.SELECT, "settings": at("0.22")}, "step1": {"checkpoints": {
        "50": {"settings": at("0.33")}, C.CHECKPOINT: {"settings": at("0.44")}, "200": {"settings": at("0.55")}}}})
    docs = S.Settle(tmp_path).docs(tmp_path)
    assert {k: d["settings"]["ac20Amp/ac20Volume"] for k, d in docs.items()} == {
        "trim": "0.11", "untrimmed": "0.22", "cp100": "0.44"}


def test_only_step_1s_controls_must_equal_the_stored_searchs(built):
    """F1: step 2's controls follow from what step 1 found (which cabs are on), so they may differ."""
    root, _ = built
    old = S.read_json(C.folder(A, root) / "search.json")
    same, n = S.Settle(root).same_search, len(old["step1"]["searched_keys"])
    assert len(old["searched_dims"]) > n and same(json.loads(json.dumps(old)), old) == []
    rec = json.loads(json.dumps(old))
    rec["searched_dims"] = rec["searched_dims"][:n] + [{"module": "cabParameters", "key": "made up"}]
    assert same(rec, old) == []
    rec["searched_dims"][0]["hi"] = 99.0
    assert same(rec, old) == ["step 1's controls"]
    rec = json.loads(json.dumps(old))
    rec["step1"]["searched_keys"].pop()
    rec["budget"] = 0
    assert same(rec, old) == ["budget", "step 1's controls"]


def refusing(monkeypatch, tags, reason="tame_level"):
    """The product refuses the searches of these songs, with its own record of it."""
    from learn import product_rebuild as PR

    real = S.Settle.product_search

    def search(self, work, make):
        r = real(self, work, make)
        if work.name not in tags:
            return r
        return PR.route_doc("model", "clean", PR.model_preset(work), reason, extra={"renders": r["renders"]})
    monkeypatch.setattr(S.Settle, "product_search", search)


def test_a_refused_search_is_read_twice_and_is_no_fault(built, root, monkeypatch):
    _, X = built
    said = []
    s = through_r1(X, root)
    s.control()
    refusing(monkeypatch, {B_})
    s.log = said.append
    s.twog()
    r = s.twog_read()
    assert r["faults"] == [] and list(r["refused"]) == [B_] and "level" in r["refused"][B_]
    assert r["r2"]["songs"] == 2 and r["r2_in_place"]["songs"] == 3
    j = {t: S.read_json(C.root(root) / "twog" / f"{t}.json")["rows"]["trim"]["j0"]["B"] for t in (A, ONE)}
    o = {t: S.read_json(root / "board-tame/trim/brda-1" / t / "score.json")["rows"][S.OPPONENT_ROW]["j0"]["B"] for t in C.SONGS}
    d = {t: math.log(j[t] / o[t]) for t in j}
    model = S.read_json(root.joinpath(*S.MODEL_ENTRY) / "score.json")["songs"][B_]["j0_by_half"]["B"]
    assert r["r2"]["all"] == C.one_read(d) and r["r2_in_place"]["all"] == C.one_read(d | {B_: math.log(model / o[B_])})
    assert r["code"] == C.outcome([], None, r["r2"], r["r2_in_place"]) != C.FAULT
    text = "\n".join(said)
    assert "refused 1 search" in text and "without the refused" in text and "in place of the refused" in text
    assert s.record_jobs()                                               # R3 runs after it
    s.record()
    end = s.read()
    assert end["code"] == r["code"] and list(end["refused"]) == [B_] and end["r2_in_place"] == r["r2_in_place"]


def test_a_refusal_for_a_wrong_input_stays_a_fault(built, root, monkeypatch):
    _, X = built
    s = through_r1(X, root)
    s.control()
    refusing(monkeypatch, {B_}, "average")
    s.twog()
    r = s.twog_read()
    assert r["code"] == C.FAULT and "r2" not in r and r["refused"] == {} and "average" in " ".join(r["faults"])
    refuses(s.record, match="R3 does not run")
    assert s.read()["code"] == C.FAULT


@pytest.mark.parametrize("spoil,match", [
    (lambda d: d["songs"].pop(B_), "not stored on both halves"),
    (lambda d: d["songs"][B_].update(preset_sha256="0"), "another preset"),
    (lambda d: d.update(render_path="another"), "two render paths")])
def test_the_settings_models_score_must_be_the_right_one(built, root, spoil, match):
    _, X = built
    s = X.settle(root, log=lambda m: None)
    assert set(s.model_score(B_, prove=True)) == {"A", "B"}
    change(root.joinpath(*S.MODEL_ENTRY) / "score.json", spoil)
    refuses(s.model_score, B_, match=match)


def test_a_stored_clip_that_gives_another_score_is_refused(built, root):
    import numpy as np

    _, X = built
    p = root.joinpath(*S.MODEL_ENTRY) / "clips" / f"{B_}-alone.npy"
    np.save(p, X.notes(3)[S.LEAD:S.LEAD + C.SAMPLES])
    refuses(X.settle(root).model_score, B_, True, match="does not give its stored score")


def test_a_refused_search_in_r3_leaves_r2s_outcome(built, root, monkeypatch):
    """E13: R3's TWOG refused: that arm is not read, ONEG-T is, R2 stands and the training question waits."""
    _, X = built
    said = []
    s = through_r1(X, root)
    s.control()
    s.twog()
    r2 = s.twog_read()
    s.log = said.append
    s.record()
    change(s.record_path(C.TWOG, A), lambda d: d.update(void="made up: too quiet", reason="tame_level", rows={}))
    end = s.read()
    assert end["code"] == r2["code"] != C.FAULT and end["faults"] == [] and list(end["r3_faults"]) == [C.TWOG]
    assert end["r3"]["twog_record"] is None and end["r3"]["oneg_t_record"]["by_song"]["n"] == 2
    assert end["flags"]["record-differs"] == C.NOT_READ and end["flags"]["remover-open"] != C.NOT_READ
    assert not end["training_question"]["may_be_asked_after_U4_and_U5"]
    assert not [k for k in end["record_songs"] if k.startswith(C.TWOG + "|")]
    assert not [k for k in end["r3"]["beside"] if k.startswith("TWOG")]
    text = "\n".join(said)
    assert f"R3 FAULT, TWOG is not read; R2's outcome stands (E13): TWOG {A}: made up: too quiet" in text


def test_a_fault_in_both_arms_of_r3(built, root):
    _, X = built
    s = through_r1(X, root)
    s.control()
    s.twog()
    code = s.twog_read()["code"]
    s.record()
    change(s.record_path(C.ONEG_T, MADE), lambda d: d.update(search_differs=["budget"]))
    change(s.record_path(C.TWOG, ONE), lambda d: d.update(void="made up", rows={}))
    end = s.read()
    assert end["code"] == code and set(end["r3_faults"]) == {C.ONEG_T, C.TWOG} and end["record_songs"] == {}
    assert end["flags"]["record-differs"] == end["flags"]["remover-open"] == C.NOT_READ


def test_after_a_no_only_the_perfect_removal_runs(built, root):
    _, X = built
    s = through_r1(X, root)
    s.control()
    s.twog()
    for t in C.SONGS:
        change(root / "board-tame/trim/brda-1" / t / "score.json",
               lambda d: d["rows"][S.OPPONENT_ROW].update(j0={"A": 1e-6, "B": 1e-6}))
    assert s.twog_read()["code"] == C.NO
    s.record()
    assert not (C.root(root) / "record" / C.TWOG).exists()
    end = s.read()
    assert end["code"] == C.NO and end["r3"]["twog_record"] is None and end["r3"]["oneg_t_record"]["by_song"]["n"] == 2
    assert end["flags"]["record-differs"] == C.NOT_READ and end["flags"]["remover-open"] in (True, False)


def test_a_cap_pauses_and_is_no_fault(built, root, monkeypatch):
    _, X = built
    s = through_r1(X, root)
    s.control()
    monkeypatch.setitem(C.CAPS, C.PHASE_TWOG, s.book.used(C.PHASE_TWOG) + C.NEED["search"])
    refuses(X.settle(root, log=lambda m: None).twog, match="CAP REFUSED")
    monkeypatch.setitem(C.CAPS, C.PHASE_TWOG, 5500)
    s.twog()
    assert s.twog_read()["code"] in C.CODES[2:]


def test_rank_waits_for_the_proof(built, root):
    _, X = built
    os.remove(C.root(root) / "port.json")
    refuses(X.settle(root).rank, match="not proved")
