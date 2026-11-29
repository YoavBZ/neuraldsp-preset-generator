"""Route 3's evaluation rows (`learn/scratch_fresh.py`, `docs/scratch-fresh-plan.md`): `XD_TABLE` gives exactly one
code on every reading combination of every figure under both clusterings (fix 1's directional co-deciding, fix 5's
carried worse reading, the audit hold), the labels, the ear table and its sign test, the page's blind letters, the
training side's gate, the forbidden files, the guards, and in a fake world: the rows hand the shared steps exactly what
`scratch_own`'s `fs-own` hands them. Made-up keys. Pure tests run on the light CI runner (no numpy); the fake world
needs numpy (skipped elsewhere)."""
import ast
import itertools
import json
import pathlib

import pytest

from learn import fresh_world as FW
from learn import scratch_fresh as SF
from learn import scratch_search as S

REPO = pathlib.Path(__file__).resolve().parents[1]
SRC = (REPO / "learn" / "scratch_fresh.py").read_text()
TREE = ast.parse(SRC)
LEDGER = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
ENTRY = next(t for t in LEDGER["tests"] if t["test_id"] == "preset-ladder")


def _iv(mean, lo, hi):
    return {"mean": mean, "lo90": lo, "hi90": hi}


BETTER, MATCHES, WORSE = _iv(-0.3, -0.5, -0.15), _iv(0.0, -0.04, 0.04), _iv(0.3, 0.15, 0.5)
UNDECIDED = _iv(-0.02, -0.2, 0.15)
WORDS = {"better": BETTER, "matches": MATCHES, "worse": WORSE, "undecided": UNDECIDED, None: None}
OK = {c: True for c in SF.CHECKS}


_SAME = object()


def _both(a, b=_SAME):
    return {"di_file": a, "band": a if b is _SAME else b}


def _ivs(g=BETTER, d=BETTER, t=BETTER, hold=MATCHES, **kw):
    out = {"G_tuned": _both(g) if not isinstance(g, tuple) else _both(*g),
           "D_rel": _both(d) if not isinstance(d, tuple) else _both(*d),
           "G_true": _both(t) if not isinstance(t, tuple) else _both(*t),
           "tuned_less_true": _both(hold) if not isinstance(hold, tuple) else _both(*hold)}
    out.update(kw)
    return out


def _args(**kw):
    return type("A", (), dict({"shard": (0, 1), "rerun": False, "row": SF.TUNED, "store": "x"}, **kw))()


# --- names and the declaration ----------------------------------------------------------------------------------------

def test_names():
    assert SF.ROWS == ("fr-tuned", "fr-rel", "fr-true") and SF.REF == "xlnoG" and SF.ROUTE_BRANCH == "route3-loudar"
    assert SF.XD_DECLARED == ("XD-anomaly", "XD-no-room", "XD-worse", "XD-wins", "XD-prior-level", "XD-relative",
                              "XD-level", "XD-undecided")
    assert SF.LABELS == ("band-sensitive", "kind-sensitive", "shrunk-sensitive", "refusal-sensitive")
    assert SF.KEYS_TO_COME == ("phase_scratch_fresh_draw", "phase_scratch_fresh_units", "phase_scratch_fresh_dry",
                               "phase_scratch_fresh_answers", "phase_scratch_fresh_outcome",
                               "phase_scratch_fresh_page", "phase_scratch_fresh_ear")
    assert SF.TUNE_GO == "PT-go" and SF.CLUSTERINGS == ("di_file", "band")


def test_the_declaration_is_in_the_ledger():
    d = ENTRY[SF.PHASE]
    assert d["table"]["codes"] == list(SF.XD_DECLARED) and d["keys_to_come"] == list(SF.KEYS_TO_COME)
    assert [r[0] for r in d["table"]["rows"]] == list(SF.XD_CODES) and d["labels"]["codes"] == list(SF.LABELS)
    assert [r[0] for r in d["ear"]["table"]] == [r[0] for r in SF.EAR_TABLE]
    assert d["tune_gate"]["key"] == SF.TUNE_OUTCOME
    ks = list(ENTRY)
    assert {k for k in ks if k.startswith(SF.KEY_PREFIX)} - {SF.PHASE} <= set(SF.KEYS_TO_COME) | set(SF.AMENDMENTS)
    for k in SF.AMENDMENTS:
        assert ks.index(k) > ks.index(SF.PHASE)
    assert set(ENTRY[SF.AMENDMENTS[0]]["items"]) == {"1", "2", "3", "4", "5"}
    assert {"scope", "lender", "crunch"} <= set(ENTRY[SF.AMENDMENTS[1]])
    assert "catalogue-metal" in ENTRY[SF.AMENDMENTS[2]]["lender"]


def test_the_names_are_new_on_main():
    """The declaration's names have no hit in another module or doc (grep before naming)."""
    route = ("fresh_world.py", "scratch_fresh.py", "prior_tune.py", "tuned_run.py", "tune_devrow.py",
             "route_guard.py")              # route 3's own modules name each other's keys
    others = [p for p in (REPO / "learn").glob("*.py") if p.name not in route]
    text = "".join(p.read_text() for p in others)
    for n in ("XD-", "fr-tuned", "fr-rel", "fr-true", "kind-sensitive", "band-sensitive", "phase_scratch_fresh"):
        assert n not in text, n


@pytest.mark.parametrize("name", ["scratch_fresh.py", "fresh_world.py"])
def test_no_multiline_fstrings(name):
    """Every f-string literal opens and closes on one line (3.12's multi-line f-strings fail on 3.9 and 3.10)."""
    import io
    import tokenize

    toks = list(tokenize.generate_tokens(io.StringIO((REPO / "learn" / name).read_text()).readline))
    start = getattr(tokenize, "FSTRING_START", None)
    open_at = []
    for t in toks:
        if start is not None and t.type == start:
            open_at.append(t.start[0])
        elif start is not None and t.type == tokenize.FSTRING_END:
            assert open_at.pop() == t.end[0], t.start
        elif t.type == tokenize.STRING and t.string[:2].lower() in ('f"', "f'", 'rf', 'fr'):
            assert t.start[0] == t.end[0], t.start


def test_the_module_imports_only_the_standard_library_at_module_level():
    mods = set()
    for node in TREE.body:
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module.split(".")[0])
    assert mods <= {"__future__", "argparse", "hashlib", "json", "math", "pathlib", "random", "time", "learn"}


# --- the table (pure) -------------------------------------------------------------------------------------------------

def test_the_table_guard_holds_and_refuses(monkeypatch):
    SF.table_guard()
    SF.ear_guard()
    monkeypatch.setattr(SF, "XD_CODES", SF.XD_CODES[::-1])
    with pytest.raises(SystemExit, match="eight declared"):
        SF.table_guard()


def test_co_reading_is_directional():
    """Fix 1: a gain (better, matches) only under both clusterings; worse under either fires."""
    assert SF.co_reading(_both(BETTER)) == "better" and SF.co_reading(_both(MATCHES)) == "matches"
    assert SF.co_reading(_both(BETTER, UNDECIDED)) == "undecided"
    assert SF.co_reading(_both(BETTER, MATCHES)) == "undecided"
    assert SF.co_reading(_both(WORSE, UNDECIDED)) == "worse" and SF.co_reading(_both(UNDECIDED, WORSE)) == "worse"
    assert SF.co_reading(_both(BETTER, WORSE)) == "worse"
    assert SF.co_reading(_both(BETTER, None)) is None and SF.co_reading(None) is None


def _oracle(ivs, checks):
    """The table's rows evaluated independently of `xd_code`: every row whose `when` holds, in table order."""
    def co(f):
        return SF.co_reading(ivs[f])
    g, d, t = co("G_tuned"), co("D_rel"), co("G_true")
    mg = SF.co_reading({c: SF.neg(ivs["G_tuned"][c]) for c in SF.CLUSTERINGS})
    t_worse = any(SF.reading(ivs["G_true"][c]) == "worse" for c in SF.CLUSTERINGS)
    holds = {"XD-anomaly": not all(checks.get(c) for c in SF.CHECKS) or None in (g, d, t, mg) or t_worse,
             "XD-no-room": t != "better", "XD-worse": "worse" in (g, d),
             "XD-wins": g == "better" and d == "better", "XD-prior-level": g == "better",
             "XD-relative": d == "better", "XD-level": mg == "matches", "XD-undecided": True}
    return [c for c in SF.XD_CODES if holds[c]]


def test_exactly_one_code_on_every_reading_combination():
    seen = set()
    for combo in itertools.product(list(WORDS), repeat=6):
        g, gb, d, db, t, tb = (WORDS[w] for w in combo)
        ivs = _ivs((g, gb), (d, db), (t, tb))
        r = SF.xd_code(ivs, OK)
        hold = _oracle(ivs, OK)
        assert r["code"] in SF.XD_CODES and r["code"] == hold[0], combo
        assert isinstance(r["when"], str) and isinstance(r["then"], str)
        seen.add(r["code"])
    assert seen == set(SF.XD_DECLARED)


def test_each_code_on_a_grid():
    want = [(_ivs(), "XD-wins"), (_ivs(d=UNDECIDED), "XD-prior-level"), (_ivs(g=UNDECIDED), "XD-relative"),
            (_ivs(g=MATCHES, d=UNDECIDED), "XD-level"), (_ivs(g=UNDECIDED, d=UNDECIDED), "XD-undecided"),
            (_ivs(g=WORSE), "XD-worse"), (_ivs(d=WORSE), "XD-worse"), (_ivs(t=UNDECIDED), "XD-no-room"),
            (_ivs(t=WORSE), "XD-anomaly"), (_ivs(g=None), "XD-anomaly")]
    for ivs, code in want:
        assert SF.xd_code(ivs, OK)["code"] == code, code


def test_fix_1_a_worse_reading_under_either_clustering_fires():
    r = SF.xd_code(_ivs(g=(WORSE, UNDECIDED)), OK)                 # a DI-file "worse", the band read undecided
    assert r["code"] == "XD-worse" and r["carried_worse"] == ["G_tuned"]
    assert SF.xd_code(_ivs(d=(UNDECIDED, WORSE)), OK)["code"] == "XD-worse"
    assert SF.xd_code(_ivs(t=(BETTER, WORSE)), OK)["code"] == "XD-anomaly"   # fr-true worse under either
    assert SF.xd_code(_ivs(g=(BETTER, UNDECIDED)), OK)["code"] == "XD-relative"   # a gain needs both
    assert SF.xd_code(_ivs(t=(BETTER, UNDECIDED)), OK)["code"] == "XD-no-room"


def test_fix_5_no_room_carries_and_audits_a_worse_reading():
    r = SF.xd_code(_ivs(g=(WORSE, UNDECIDED), t=UNDECIDED), OK)
    assert r["code"] == "XD-no-room" and r["carried_worse"] == ["G_tuned"] and r["audit"]
    r = SF.xd_code(_ivs(g=UNDECIDED, d=UNDECIDED, t=UNDECIDED), OK)
    assert r["code"] == "XD-no-room" and not r["carried_worse"] and not r["audit"]


def test_the_audit_hold_and_the_checks():
    r = SF.xd_code(_ivs(hold=(BETTER, UNDECIDED)), OK)
    assert r["code"] == "XD-wins" and r["audit_hold"] and r["audit"]
    assert not SF.xd_code(_ivs(), OK)["audit"]
    for c in SF.CHECKS:
        r = SF.xd_code(_ivs(), dict(OK, **{c: False}))
        assert r["code"] == "XD-anomaly" and c in r["anomaly"]


def test_xd_level_is_minus_g_tuned_reading_matches():
    assert SF.neg(_iv(0.02, -0.03, 0.08)) == _iv(-0.02, -0.08, 0.03)
    assert SF.xd_code(_ivs(g=_iv(0.02, -0.03, 0.08), d=UNDECIDED), OK)["code"] == "XD-level"
    assert SF.xd_code(_ivs(g=(_iv(0.02, -0.03, 0.08), UNDECIDED), d=UNDECIDED), OK)["code"] == "XD-undecided"


@pytest.mark.parametrize("bad", [None, {}, {"mean": 0.1}, _iv(None, 0, 1), _iv(float("nan"), 0, 1),
                                 _iv(0.1, 0.3, 0.2), _iv(0.1, float("inf"), 0.5), "x", _iv("a", 0, 1)])
def test_a_malformed_interval_is_an_anomaly(bad):
    assert SF.xd_code(_ivs(g=(bad, BETTER)), OK)["code"] == "XD-anomaly"
    assert SF.xd_code(_ivs(d=(BETTER, bad)), OK)["code"] == "XD-anomaly"
    assert SF.xd_code(_ivs(t=bad), OK)["code"] == "XD-anomaly"


def test_the_labels():
    ivs = _ivs(g=(BETTER, UNDECIDED))                             # DI file alone: wins; co-decided: relative
    lab = SF.labels(SF.xd_code(ivs, OK)["code"], ivs, OK)
    assert lab["labels"] == ["band-sensitive"] and lab["beside"]["di_file_only"] == "XD-wins"
    base = _ivs()
    lab = SF.labels("XD-wins", base, OK, shrunk_ivs=_ivs(d=UNDECIDED), kind_ivs={"real": None, "cap": _ivs()},
                    passing_ivs=_ivs(g=UNDECIDED))
    assert lab["labels"] == ["shrunk-sensitive", "refusal-sensitive"]
    lab = SF.labels("XD-wins", base, OK, kind_ivs={"real": _ivs(t=UNDECIDED)})
    assert lab["labels"] == ["kind-sensitive"] and lab["beside"]["kind_left_out"] == {"real": "XD-no-room"}


def test_the_class_sensitive_read_is_beside():
    """phase_scratch_fresh_cap_class: the code on the parts whose measured class is their drawn one, beside only."""
    parts, it = [], {r: {} for r in SF.ROWS}
    for i in range(16):
        k = f"k{i}"
        parts.append({"pkey": k, "di": f"d{i}", "band": f"b{i % 8}", "cls": "clean" if i % 4 else "crunch",
                      "measured_class": ("crunch" if i < 4 else "clean") if i % 4 else "crunch", "kind": "cap",
                      "capture": f"c{i // 2}"})
        g = -0.6 if i >= 4 else 0.3                    # the agreeing parts read better; the others pull it back
        it[SF.TUNED][k] = {f: g + 0.01 * (i % 3) for f in ARMS_FIELDS}
        it[SF.REL][k] = {f: 0.0 for f in ARMS_FIELDS}
        it[SF.TRUE][k] = {f: -0.8 - 0.01 * (i % 3) for f in ARMS_FIELDS}
    assert SF.class_agreeing(parts) == {p["pkey"] for p in parts if p["measured_class"] == p["cls"]}
    assert SF.class_agreeing([{"pkey": "x", "cls": "clean"}]) == {"x"}           # no measured class: agreeing
    b = SF.beside_reads(it, parts, OK)
    ca = b["class_agreeing_only"]
    assert ca["parts"] == len(SF.class_agreeing(parts)) and ca["of"] == 16 and "never decides" in ca["label"]
    full = SF.xd_code(SF.figure_ivs(it, "G", parts), OK)["code"]
    sub = SF.xd_code(SF.figure_ivs(it, "G", parts, SF.class_agreeing(parts)), OK)["code"]
    assert ca["code"] == sub and ca["class_sensitive"] == (sub != full)
    assert "class-sensitive" not in SF.LABELS                                     # never a deciding label


ARMS_FIELDS = ("G", "G_cp50", "G_cp100", "G_cp200", "G_shrunk")


def test_left_out_keys_needs_enough_files():
    parts = [{"pkey": f"k{i}", "di": f"d{i}", "kind": "real" if i < 2 else "cap"} for i in range(9)]
    assert SF.left_out_keys(parts, "kind", "real") == {f"k{i}" for i in range(2, 9)}
    assert SF.left_out_keys(parts, "kind", "cap") is None


# --- the ear table (pure) ---------------------------------------------------------------------------------------------

def test_the_sign_test():
    assert SF.sign_p(0, 0) == 1.0 and SF.sign_p(5, 5) == pytest.approx(1 / 32)
    assert SF.sign_p(12, 16) == pytest.approx(sum(__import__("math").comb(16, i) for i in range(12, 17)) / 2 ** 16)
    assert SF.ear_reading(12, 2)["reading"] == SF.HEARD_BETTER
    assert SF.ear_reading(2, 12)["reading"] == SF.HEARD_WORSE
    assert SF.ear_reading(7, 5)["reading"] == SF.NOT_DECIDED


def test_the_ear_table_gives_one_line_on_every_combination():
    for code in SF.XD_DECLARED:
        for tuned in (SF.HEARD_BETTER, SF.HEARD_WORSE, SF.NOT_DECIDED):
            for true in (SF.HEARD_BETTER, SF.HEARD_WORSE, SF.NOT_DECIDED):
                r = SF.ear_line(code, tuned, true)
                if true != SF.HEARD_BETTER:
                    assert r["ear"] == "invalid" and "no product change" in r["then"]
                elif tuned == SF.HEARD_BETTER and code in ("XD-wins", "XD-prior-level"):
                    assert r["line"] == "confirmed" and "product step" in r["then"]
                elif tuned == SF.HEARD_BETTER:
                    assert r["line"] == "a lead" and "no product change" in r["then"]
                elif tuned == SF.HEARD_WORSE:
                    assert "judge audit" in r["then"] and "no product change" in r["then"]
                else:
                    assert r["then"] == "no product change"


def test_ties_are_dropped():
    cards = [{"cen": 2, SF.TUNED: 1}, {"cen": 1, SF.TUNED: 1}, {"cen": 1, SF.TUNED: 2}, None, {"cen": 1}]
    assert SF.ear_counts(cards, SF.TUNED, "cen") == (1, 1)


def test_the_page_letters():
    g = SF.preset_groups({"cen": "a", SF.TUNED: "b", SF.REL: "b", SF.TRUE: "c"})
    assert sorted(map(sorted, g)) == [["cen"], ["fr-rel", "fr-tuned"], ["fr-true"]]
    let = SF.card_letters("k1", g)
    assert sorted(let) == ["A", "B", "C"] and sorted(c for v in let.values() for c in v) == sorted(SF.PAGE_CANDS)
    assert SF.card_letters("k1", g) == let
    assert any(SF.card_letters(f"k{i}", g) != let for i in range(2, 12))     # seeded per card


# --- the guards (pure) ------------------------------------------------------------------------------------------------

def test_the_tune_gate():
    go, model = {SF.TUNE_OUTCOME: {"code": "PT-go"}}, {SF.TUNE_MODEL: {"sha256": "m"}}
    assert SF.tune_gate({})[1] and SF.tune_gate(dict(model, **{SF.TUNE_OUTCOME: {"code": "PT-flat"}}))[1]
    assert SF.tune_gate(go)[1] and SF.tune_gate(model)[1]
    assert SF.tune_gate(dict(go, **model)) == ("m", None)


def test_the_tune_gate_reads_the_training_sides_keys():
    """The key names are `learn/prior_tune.py`'s (on the route branch); skipped where it is not merged in."""
    PT = pytest.importorskip("learn.prior_tune")
    assert (SF.TUNE_OUTCOME, SF.TUNE_MODEL) == (PT.KEY_OUTCOME, PT.KEY_MODEL) and SF.TUNE_GO in PT.PT_CODES
    assert PT.FRESH_DRAW_SUB == "fs/fresh/draw.json" and FW.draw_path().parts[-3:] == ("fs", "fresh", "draw.json")
    assert set(PT.FRESH_DRAW_FIELDS) <= {"bands", "scope", "di_files", "sessions"}


def test_prior_refusal():
    from learn import loudar_run as LR

    rel = {"checkpoint": {"sha256": LR.CHECKPOINT_SHA256}, "seed_slot": 0}
    assert SF.prior_refusal(SF.REL, rel, "m") is None
    assert SF.prior_refusal(SF.TUNED, rel, "m")
    assert SF.prior_refusal(SF.TUNED, {"checkpoint": {"sha256": "m"}, "seed_slot": 0}, "m") is None
    assert SF.prior_refusal(SF.TUNED, {"checkpoint": {"sha256": "m"}, "seed_slot": 1}, "m")


FD = pathlib.PurePath("/x/PF/fs/fresh")


@pytest.mark.parametrize("p", [FD / "answers-fr-tuned.json", FD / "score" / "fr-tuned" / "k.json",
                               FD / "score-rerun" / "fr-rel" / "k.json", FD / "rows.json", FD / "report.json",
                               FD / "cen-judge.json", FD / "page" / "key.json", FD / "ear.json"])
def test_the_search_never_opens_anything_scored(p):
    assert SF.is_forbidden(p)
    with pytest.raises(SystemExit, match="never opens it"):
        SF.search_open(p)


@pytest.mark.parametrize("p", [FD / "units.json", FD / "stems.json", FD / "build.json",
                               FD / "dry" / "fr-tuned" / "k.npy", FD / "search" / "fr-tuned" / "k.json",
                               FD / "start-ref" / "fr-tuned" / "k.json"])
def test_the_search_opens_its_own_inputs(p):
    assert not SF.is_forbidden(p)


def test_the_shard_rule_and_the_cli():
    assert SF.shard_refusal((0, 3)) is None and SF.shard_refusal((3, 3)) and SF.shard_refusal((0, 4))
    for argv in (["search"], ["read", "--row", "fr-tuned"], ["answers", "--row", "fr-tuned", "--shard", "0/3"],
                 ["ear"], ["search", "--row", "fr-x"], ["floors"]):
        with pytest.raises(SystemExit):
            SF.main(argv)


@pytest.mark.parametrize("cmd", sorted(SF.COMMANDS))
def test_every_command_refuses_off_the_route_branch(monkeypatch, cmd):
    monkeypatch.setattr(FW, "on_route", lambda *a, **k: (None, "this checkout's ['x'] differ from route3-loudar's"))
    with pytest.raises(SystemExit, match="differ from route3-loudar's"):
        SF.COMMANDS[cmd](_args())


@pytest.mark.parametrize("cmd", sorted(SF.COMMANDS))
def test_every_command_refuses_without_its_keys_or_the_tune_gate(monkeypatch, cmd):
    main = {}
    monkeypatch.setattr(FW, "on_route", lambda *a, **k: (main, None))
    needed = {"prep": (), "guitars": (), "search": (SF.PHASE_DRY,), "answers": (SF.PHASE_DRY,),
              "score": (SF.PHASE_DRY, SF.PHASE_ANSWERS), "read": (SF.PHASE_DRY, SF.PHASE_ANSWERS),
              "page": (SF.PHASE_DRY, SF.PHASE_ANSWERS),
              "ear": (SF.PHASE_DRY, SF.PHASE_ANSWERS, SF.PHASE_OUTCOME, SF.PHASE_PAGE)}[cmd]
    for k in (SF.PHASE, FW.PHASE_DRAW, FW.PHASE_UNITS) + needed:
        with pytest.raises(SystemExit, match=f"has no {k}:"):
            SF.COMMANDS[cmd](_args())
        main[k] = {}
    with pytest.raises(SystemExit, match="PT-go"):
        SF.COMMANDS[cmd](_args())


# --- the fake world: the rows mirror fs-own exactly (numpy) ----------------------------------------------------------

def _fresh_world(monkeypatch, tmp_path):
    """scratch_own's fake world, and the fresh row on the same parts: units.json's parts are the draw's, the stem's
    blank the same stand-in, fr-tuned's guitar fs-own's (X / 4) stored in this module's build."""
    np = pytest.importorskip("numpy")
    from learn import pipeline_fix as P
    from tests import test_scratch_own as TO

    w = TO._world(monkeypatch, tmp_path)
    parts = {p["pkey"]: p for p in w["draw"]["parts"]}
    b = {"rows": {SF.TUNED: {}}}
    for k, x in w["own"].items():
        f = SF.dry_path(SF.TUNED, k)
        f.parent.mkdir(parents=True, exist_ok=True)
        np.save(f, x)
        b["rows"][SF.TUNED][k] = {"file_sha256": S.file_sha(f), "audio_sha256": S.npy_sha(x)}
    P.save(SF.build_path(), b)
    m = {SF.PHASE_DRY: {"sha256": S.file_sha(SF.build_path())}}
    look = type("Look", (), {"units": w["sd"].units})()
    monkeypatch.setattr(SF, "require_fresh", lambda *ph, **kw: m)
    monkeypatch.setattr(FW, "checks_passed", lambda: None)
    monkeypatch.setattr(FW, "require_units", lambda mm, with_cen=False: ({"units": parts}, {}, look))
    monkeypatch.setattr(FW, "load_ref_blank", lambda p, stems: np.full(8, 0.5))
    monkeypatch.setattr(FW, "units_path", lambda: SF.build_path())
    w.update(fresh_m=m, look=look, parts=parts)
    return w


def test_the_rows_mirror_fs_own_exactly(monkeypatch, tmp_path):
    """search, answers and score hand the shared steps the same arguments as `scratch_own`'s for fs-own; only the
    guitar, its sha256, the row's name, the paths, the deciding set's name and the look-alike differ. Both call the
    separation check, the wait cap, the disk guard and the rerun paths alike."""
    from learn import scratch_own as O
    from tests import test_scratch_own as TO

    w = _fresh_world(monkeypatch, tmp_path)
    w["refuse_first"] = {TO.K2}

    def delta(fn):
        c0 = TO._counts(w)
        fn()
        return {k: v - c0[k] for k, v in TO._counts(w).items()}
    d_own = delta(lambda: O.cmd_search(TO._args()))
    theirs = TO._take(w, "start", "search")
    d_fr = delta(lambda: SF.cmd_search(_args()))
    mine = TO._take(w, "start", "search")
    assert d_fr == d_own and (d_fr["nosep"], d_fr["wait"], d_fr["disk"]) == (1, 1, 2)
    name_path = ("x", "dry_sha256", "dry", "ledger", "out")
    assert len(mine["search"]) == len(theirs["search"]) == 2
    for a, b in zip(mine["search"], theirs["search"]):
        assert TO._strip(a, *name_path) == TO._strip(b, *name_path)
        assert a["x"] == a["dry_sha256"] == b["x"]                            # the same guitar, from this build
        assert (a["dry"], a["ledger"], a["out"]) == (SF.TUNED, "preset-ladder phase_scratch_fresh",
                                                     SF.search_path(SF.TUNED, a["p"]["pkey"]))
    for a, b in zip(mine["start"], theirs["start"]):
        assert TO._strip(a, "x", "dry_sha", "path") == TO._strip(b, "x", "dry_sha", "path")
        assert a["path"] == SF.start_path(SF.TUNED, a["p"]["pkey"])

    d_own = delta(lambda: O.cmd_search(TO._args(rerun=True)))
    theirs = TO._take(w, "start", "search")
    d_fr = delta(lambda: SF.cmd_search(_args(rerun=True)))
    mine = TO._take(w, "start", "search")
    assert d_fr == d_own and [x["p"]["pkey"] for x in mine["search"]] == [TO.K2]
    assert mine["search"][0]["out"] == S.rerun_path(SF.search_path(SF.TUNED, TO.K2))
    assert TO._strip(mine["search"][0], *name_path) == TO._strip(theirs["search"][0], *name_path)
    assert not [p for p in w["opened"] if SF.is_forbidden(p) and "fresh" in str(p)]

    O.answers_path().unlink()
    d_own = delta(lambda: O.cmd_answers(TO._args()))
    theirs = TO._take(w, "answer_parts", "deciding_stop")
    d_fr = delta(lambda: SF.cmd_answers(_args()))
    mine = TO._take(w, "answer_parts", "deciding_stop")
    assert d_fr == d_own and d_fr["rerun_refusal"] == 1
    a, b = mine["answer_parts"][0], theirs["answer_parts"][0]
    assert a["draw"]["parts"] == list(w["parts"].values()) == b["draw"]["parts"]
    for k in a["recs"]:
        assert TO._strip(a["recs"][k], "dry", "dry_sha256") == TO._strip(b["recs"][k], "dry", "dry_sha256")
    assert a["shas"][TO.K2] == S.file_sha(S.rerun_path(SF.search_path(SF.TUNED, TO.K2)))
    ma, mb = mine["deciding_stop"][0], theirs["deciding_stop"][0]
    assert (ma["refused"], ma["sets_of"]) == (mb["refused"], mb["sets_of"]) and ma["deciding"] == (FW.SET,)
    ans = json.loads(SF.answers_path(SF.TUNED).read_text())
    assert ans["row"] == SF.TUNED and ans["ref"] == "xlnoG@-3" and ans["reruns"] == {TO.K2: "rerun passed"}

    w["m"][O.PHASE_ANSWERS] = {"sha256": S.file_sha(O.answers_path())}
    w["fresh_m"][SF.PHASE_ANSWERS] = {SF.TUNED: S.file_sha(SF.answers_path(SF.TUNED))}
    d_own = delta(lambda: O.cmd_score(TO._args()))
    theirs = TO._take(w, "score")
    d_fr = delta(lambda: SF.cmd_score(_args()))
    mine = TO._take(w, "score")
    assert d_fr == d_own and len(mine["score"]) == len(theirs["score"]) == 2
    for a, b in zip(mine["score"], theirs["score"]):
        assert TO._strip(a, "row", "answers_sha", "sd") == TO._strip(b, "row", "answers_sha", "sd")
        assert (a["row"], a["answers_sha"]) == (SF.TUNED, S.file_sha(SF.answers_path(SF.TUNED)))


def test_the_search_refuses_a_guitar_that_is_not_build_jsons(monkeypatch, tmp_path):
    np = pytest.importorskip("numpy")
    from tests import test_scratch_own as TO

    w = _fresh_world(monkeypatch, tmp_path)
    np.save(SF.dry_path(SF.TUNED, TO.K1), np.zeros(10, np.float32))
    with pytest.raises(SystemExit, match="fr-tuned's file is not the one build.json declares"):
        SF.cmd_search(_args())
    assert not w["calls"]["search"]
    w["fresh_m"][SF.PHASE_DRY] = {"sha256": "1" * 64}
    with pytest.raises(SystemExit, match="phase_scratch_fresh_dry"):
        SF.cmd_search(_args())


def test_the_search_waits_for_the_adapter_proofs(monkeypatch, tmp_path):
    w = _fresh_world(monkeypatch, tmp_path)
    monkeypatch.setattr(FW, "checks_passed", lambda: "the stored-mode adapter proof has not run")
    with pytest.raises(SystemExit, match="adapter proof"):
        SF.cmd_search(_args())
    assert not w["calls"]["search"]


def test_the_score_refuses_answers_off_the_route_branch(monkeypatch, tmp_path):
    from tests import test_scratch_own as TO

    w = _fresh_world(monkeypatch, tmp_path)
    SF.cmd_search(_args())
    TO._take(w, "start", "search")
    SF.cmd_answers(_args())
    w["fresh_m"][SF.PHASE_ANSWERS] = {SF.TUNED: "0" * 64}
    with pytest.raises(SystemExit, match="phase_scratch_fresh_answers fr-tuned"):
        SF.cmd_score(_args())


# --- the read's per-part numbers (pure, files in tmp) -----------------------------------------------------------------

def test_read_parts_mirrors_read_row_parts(tmp_path):
    parts = [{"pkey": "k1", "cen": {"settings": {"amp/x": 0.5}}}, {"pkey": "k2", "cen": {"settings": {"amp/x": 0.5}}},
             {"pkey": "k3", "cen": {"settings": {"amp/x": 0.5}}}]
    ans = {"refused": {"k3": {"search": "x"}}, "parts": {"k1": {"answer": {"amp/x": 0.6}}, "k2": {"answer": {}}}}
    f = {}
    for k, held, ok in (("k1", {"cen": 1.0, "answer": 0.8, "q": 0.9}, True), ("k2", {"cen": 1.0, "answer": 0.5}, False)):
        p = tmp_path / f"{k}.json"
        p.write_text(json.dumps({"scoring_control_ok": ok, "held": held, "borrowed": ["q"] if k == "k1" else [],
                                 "answers_sha256": "a", "cen_stored": 1.0}))
        f[k] = p
    with pytest.raises(SystemExit, match="not yet rerun"):
        SF.read_parts({"parts": parts}, ans, "a", lambda k: f[k])
    rr = S.rerun_path(f["k2"])
    rr.parent.mkdir(parents=True, exist_ok=True)
    rr.write_text(f["k2"].read_text())
    per, refused, _rep, miss = SF.read_parts({"parts": parts}, ans, "a", lambda k: f[k])
    import math
    assert per["k1"]["G"] == pytest.approx(math.log(0.8)) and per["k3"] is None and per["k2"] is None
    assert miss == ["k2"] and set(refused) == {"k2", "k3"}
    with pytest.raises(SystemExit, match="other answers"):
        SF.read_parts({"parts": parts}, ans, "b", lambda k: f[k])
