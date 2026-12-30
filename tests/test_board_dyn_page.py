"""brdd-1's page path (`learn/board_dyn_page.py`, `learn/board_dyn_page_run.py`): names and keys, the draw (fresh DI
files first, reused DIs never on their former session, the plan's label rule, amps 2/2/2, at least 3 sessions) and its
refusal, the bank rule (A7), the outcome on BRDD1_TABLE with its beside rows, the gates (the 14-song cell, the go, the
crunch slot's best), the adapter (the carrier's levelling as the one change, through the shared steps' context), and the
ledger and docs twins. Test keys are plainly made up; numpy behind importorskip."""

import json
import pathlib

import pytest

from learn import board as B
from learn import board_dyn as D
from learn import board_dyn_page as PD
from learn import board_dyn_page_run as M
from learn import board_rebuild2_run as P2
from learn import board_rebuild4 as R4

REPO = pathlib.Path(__file__).resolve().parents[1]


def _ledger_entry():
    doc = json.loads((REPO / B.LEDGER_PATH).read_text())
    return next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)


def test_names_keys_and_no_numpy_at_import():
    import subprocess
    import sys

    assert PD.READ == "brdd-1" and PD.ENTRY == D.DYN and PD.PAIR == (D.DYN, B.MODEL)
    assert PD.KEY == "phase_board_dyn_page" and PD.KEY_ENTRY == D.KEY_ENTRY and PD.KEY_READ == D.KEY_READ_CRUNCH
    assert PD.LEVELLING == "lufs" and PD.RECIPE == "cprime-xlance-lufs" and len(set(PD.KEYS)) == len(PD.KEYS)
    assert PD.root("/made/up") == pathlib.Path("/made/up/board-dyn/crunch") and PD.SONGS == 24
    assert set(R4.SCHEMAS4) <= set(PD.SCHEMAS) and PD.DRAW_SEED not in (R4.DRAW_SEED, D.SEED_SPLIT)
    code = ("import sys; import learn.board_dyn_page, learn.board_dyn_page_run; "
            "print('numpy' in sys.modules, 'torch' in sys.modules)")
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr
    src = (REPO / "learn" / "board_dyn_page_run.py").read_text() + (REPO / "learn" / "board_dyn_page.py").read_text()
    assert "board_dyn_check" not in src.replace("`board_dyn_check`", "")          # the entry path reads no truth


def test_the_bank_rule():
    assert PD.bank_refusal("Peter White - Crazy Girl") and PD.bank_refusal("ChrisDurban_Celebrate_Full")
    assert PD.bank_refusal("GoranLevi_QueSeYo_Full") is None and PD.bank_refusal(None) is None


# --- the draw -------------------------------------------------------------------------------------------------------------------

def _lab(i, amp, who="w"):
    return {"unit": f"lab{i}", "amp": amp, "source": "made-up", "key": f"k{i}", "sha": f"s{i}", "cluster": f"lc{i}",
            "who": f"{who}{i}"}


LABS = [_lab(i, B.AMPS[i % 3]) for i in range(60)]


def _rows():
    fresh = [{"unit": f"f{i}", "cluster": f"fc{i}", "set": "goat", "group": "g", "who": "p1", "fit": list(LABS)}
             for i in range(6)]
    reused = [{"unit": f"r{i}", "cluster": f"rc{i}", "set": "goat", "group": "g", "who": f"p{i}", "fit": list(LABS),
               "former": {"session": "sets/OldSession" if i < 10 else "sets/Other", "tag": f"t{i}", "page": "board"}}
              for i in range(18)]
    return fresh, reused


def _sessions(names=("OldSession", "Stored2", "New1", "New2")):
    return [{"id": f"x{i}", "mode": "stored" if i < 2 else "new-session", "session": n, "band": None,
             "slots": [{"section": f"{n}-{j}", "start_s": 20.0 * j} for j in range(6)]} for i, n in enumerate(names)]


def test_the_draw_takes_every_fresh_di_first_and_keeps_reused_dis_off_their_former_session():
    fresh, reused = _rows()
    used = {("rc0", "lab0", B.AMPS[0])}
    d = PD.draw_page(fresh, reused, _sessions(), used)
    assert PD.draw_refusal(d, used) is None and len(d["songs"]) == 24
    assert d["counts"]["fresh"] == 6 and d["counts"]["reused"] == 18
    for s in d["songs"]:
        assert not (s["former_session"] or "").endswith(s["lender"]["session"])    # a new backing for reused DIs
        assert (s["cluster"], s["label"]["unit"], s["label"]["amp"]) not in used
    again = PD.draw_page(fresh, reused, _sessions(), used)
    assert again["songs"] == d["songs"]                                            # seeded
    with pytest.raises(SystemExit, match="DI files for"):
        PD.draw_page(fresh[:2], reused[:2], _sessions(), used)


def test_the_draw_refusal_catches_each_break():
    fresh, reused = _rows()
    d = PD.draw_page(fresh, reused, _sessions(), set())

    def broke(mut):
        dd = json.loads(json.dumps(d))
        mut(dd["songs"])
        return PD.draw_refusal(dd, set())
    assert "DI file twice" in broke(lambda ss: ss[1].update(cluster=ss[0]["cluster"]))
    assert "true preset twice" in broke(lambda ss: ss[1].update(label=ss[0]["label"], amp=ss[0]["amp"]))

    def on_former(ss):
        s = next(x for x in ss if not x["fresh"])
        s["former_session"] = s["lender"]["session"]
    assert "former lender session" in broke(on_former)
    assert "not crunch" in broke(lambda ss: ss[0].update(cls="clean"))
    s0 = d["songs"][0]
    assert "earlier page used" in PD.draw_refusal(d, {(s0["cluster"], s0["label"]["unit"], s0["label"]["amp"])})
    three = PD.draw_page(fresh, reused, _sessions()[:3], set())
    assert PD.draw_refusal(three, set()) is None and len(three["songs"]) == 18
    two = PD.draw_page(fresh, reused, _sessions()[:2], set())
    assert "under 3" in PD.draw_refusal(two, set())


def test_the_crunch_rows_are_fresh_then_reused():
    units = [{"unit": "u1", "cluster": "c1", "cls": "crunch", "fit": []}, {"unit": "u2", "cluster": "c2", "cls": "crunch",
                                                                            "fit": []},
             {"unit": "u3", "cluster": "c3", "cls": "clean", "fit": []}, {"unit": "u4", "cluster": "c1", "cls": "crunch",
                                                                          "fit": []}]
    pages = {"board": [{"tag": "t2", "unit": "u2", "cluster": "c2", "cls": "crunch", "lender": {"session": "S"}},
                       {"tag": "t9", "unit": "gone", "cluster": "c9", "cls": "crunch", "lender": {"session": "S"}}]}
    fresh, reused, left = M.crunch_rows(pages, units)
    assert [r["unit"] for r in fresh] == ["u1"] and [r["unit"] for r in reused] == ["u2"]
    assert reused[0]["former"] == {"session": "S", "tag": "t2", "page": "board"} and left == {"no longer eligible": 1}


# --- the read ---------------------------------------------------------------------------------------------------------------------

def _card(i, fr, sr):
    a, b = PD.PAIR
    item = {"letters": {"A": [a], "B": [b]} if i % 2 else {"A": [b], "B": [a]}}
    return {"tag": B.tag(f"made-up-brdd-{i}"), "kind": "built", "cls": "crunch", "artist": None, "repeat": False,
            "item": item, "heard": {a: {"rank": fr, "close": 2}, b: {"rank": sr, "close": 1}}, "j0": {a: 0.8, b: 1.0}}


def test_the_outcome_codes_brdd1_with_its_beside_rows():
    cards = [_card(i, 1, 2) for i in range(24)]
    tags = [c["tag"] for c in cards]
    out = PD.brdd1_outcome(cards, 24, sessions={t: f"s{i % 4}" for i, t in enumerate(tags)}, fresh=tags[:10],
                           reused_p1=tags[10:], groups={"amp ac20": tags[:8]}, sim_draws=0, tally={"moved": 1})
    assert out["code"] == "BRDD-above" and out["best"] == D.DYN and "home ground" in out["home_ground"]
    bs = out["beside"]
    assert set(bs["sessions_95"]) == {"s0", "s1", "s2", "s3"} and bs["fresh_dis"]["cards"] == 10
    assert bs["reused_earlier_crunch_dis"]["cards"] == 14 and bs["move_tally"] == {"moved": 1} and "groups" in bs
    held = PD.brdd1_outcome([], 0, held=True)
    assert held["code"] == "BRDD-held" and held["best"] == B.MODEL and PD.PAGE_HOME_GROUND in held["home_ground"]
    with pytest.raises(SystemExit, match="flags no song"):
        PD.brdd1_outcome(cards, 24, sim_draws=0, flagged=[tags[0]])              # amendment 3
    full = PD.brdd1_outcome(cards, 24, sim_draws=0, selection=tags[10:22], shared_truths=tags[:7], fresh=tags[:10],
                            reused_p1=tags[10:])
    assert full["beside"]["selection_set_dis"]["cards"] == 12 and full["beside"]["shared_truths"]["cards"] == 7
    lines = M.PAGE.outcome_lines(full)
    assert any("selection set" in x for x in lines) and any("one GOAT player" in x for x in lines)
    assert any("also used" in x for x in lines) and lines[0].startswith("home ground")
    void = PD.brdd1_outcome(cards[:10], 24, sim_draws=0)
    assert void["code"] == "BRDD-void" and void["best"] == B.MODEL


# --- the gates and the adapter ---------------------------------------------------------------------------------------------------

def test_the_gates():
    assert "phase_board_dyn_page_go" in M.go_refusal({}) and M.go_refusal({PD.KEY_GO: {"decision": "made up"}}) is None
    assert M.prior_refusal({D.KEY_CPRIME14_OUT: {"code": "DYNC-candidate"}}) is None
    assert "DYNC-candidate" in M.prior_refusal({D.KEY_CPRIME14_OUT: {"code": "DYNC-none"}})

    def rd(rid, first, second, code, reading=B.NOT_KNOWN):
        return {"event": "read", "read": rid, "first": first, "second": second, "code": code,
                "rows": {"reading": reading}}
    today = [rd(B.READ_MODEL, B.MODEL, B.NOW, "BRDM-above", B.HEARD_ABOVE),
             rd("brdr-3", B.REBUILD, B.MODEL, "BRDR-above", B.HEARD_ABOVE)]
    assert M.slot_refusal(today) is None
    moved = today + [rd(B.READ_SPLIT, B.SPLIT, B.MODEL, "BRDP-above", B.HEARD_ABOVE)]
    assert "brd-split" in M.slot_refusal(moved)
    page = M.PAGE
    assert page.prior_refusal({D.KEY_CPRIME14_OUT: {"code": "DYNC-candidate"}, PD.KEY_GO: {"decision": "x"}}) is None
    assert P2.declaration_refusal({}, page).startswith(B.BOARD_REF)
    assert page.declaration() == PD.declaration() and page.ENTRY_FIELD == "dyn" and page.RECIPE == PD.RECIPE
    from learn import board_rebuild3 as R3
    assert page.stop_record(R3.STOP_REASONS3[0], {}, "s")["code"] == "BRDD-stopped"
    assert {"fresh DI", "amp ac20", "session x1"} <= set(page.extra_groups(None, ["t"], {"t": {
        "amp": "ac20", "session_id": "x1", "fresh": True}}))
    assert page.KEY == PD.KEY_AMEND


def test_the_draw_runs_without_the_go_and_every_render_step_waits_for_it():
    led = {PD.KEY_AMEND: PD.declaration(), D.KEY_CPRIME14_OUT: {"code": "DYNC-candidate"}}
    assert M.draw_gate_refusal(led) is None                                     # amendment 1
    assert "phase_board_dyn_page_go" in M.go_refusal(led)
    assert M.prior_refusal(led) is None and M.PAGE.prior_refusal(led)           # the shared steps wait for the go
    assert "not the code's declaration" in M.draw_gate_refusal({**led, PD.KEY_AMEND: {**PD.declaration(),
                                                                                        "gate": {}}})
    assert "DYNC-candidate" in M.draw_gate_refusal({PD.KEY_AMEND: PD.declaration()})
    assert set(M.GATED) == {"build", "separate", "model", "search", "render", "page"} and "draw" not in M.GATED


def test_the_hold_refusal_by_read_id_then_by_pair(monkeypatch, tmp_path):
    from learn import board_page as P
    from learn import board_rebuild3_run as P3
    from learn import board_rebuild4_run as P4

    monkeypatch.setattr(B, "model_page_refusal", lambda code: None)
    monkeypatch.setattr(P, "day1_code", lambda broot: "BRD-heard")
    monkeypatch.setattr(P, "model1_code", lambda broot: "BRDM-above")
    hold = {"hold": True, "half": "B", "row": {"mean": 0.2, "lo90": 0.1, "hi90": 0.3, "songs": 20}}
    got = {}
    for name, pg in (("dyn", M.PAGE), ("p2", P2.PAGE2), ("p3", P3.PAGE3), ("p4", P4.PAGE4)):
        monkeypatch.setattr(type(pg), "prior_refusal", lambda self, led: None)
        ctx = P2.Ctx(data=str(tmp_path), guard=False, pg=pg, ledger={})
        got[name] = P2.page_refusal(ctx, hold)
    assert got["dyn"].startswith("BRDD-held (brdd-1)")                           # amendment 2: no KeyError
    assert got["p2"].startswith("BRDR-held (brdr-2)") and got["p3"].startswith("BRDR-held (brdr-3)")
    assert got["p4"].startswith("BRDR-held (brdr-4)")


def test_no_other_adapter_supplies_a_carrier_check():
    from learn import board_realamp_run as RA
    from learn import board_rebuild3_run as P3
    from learn import board_rebuild4_run as P4

    for pg in (P2.PAGE2, P3.PAGE3, P4.PAGE4, RA.PAGE):                          # amendment 6: the hook preserves them
        assert not hasattr(pg, "carrier_checks"), type(pg).__name__
    assert hasattr(M.PAGE, "carrier_checks")


def test_the_levelling_is_the_pages_one_change(monkeypatch):
    np = pytest.importorskip("numpy")
    import learn.direc_check as DC

    from learn import board_build as BB

    monkeypatch.setattr(DC, "to_lufs", lambda x: 3.0 * np.asarray(x, np.float64))
    rng = np.random.default_rng(4)
    body = rng.standard_normal(480000) * np.repeat(rng.uniform(0.3, 1.0, 1000), 480)
    x = np.concatenate([np.zeros(D.LEAD), body])
    car, rec = M.PAGE.carrier_checks(x, x)
    assert np.allclose(car, 3.0 * x) and rec["levelling"] == "lufs" and rec["why"] is None
    ctx = P2.Ctx(data="/made/up", guard=False, pg=M.PAGE)
    car2, _ = ctx.carrier_checks(x, x)
    assert np.array_equal(car, car2)                                       # the shared steps' context uses the page's
    monkeypatch.setattr(BB, "carrier_checks", lambda a, b, placement: ("board", None))
    assert P2.Ctx(data="/made/up", guard=False).carrier_checks(x, x) == ("board", None)   # earlier pages: unchanged
    stub = P2.Ctx(data="/made/up", guard=False, pg=M.PAGE, carrier_checks=lambda a, b: ("stub", None))
    assert stub.carrier_checks(x, x) == ("stub", None)                     # an injected check first (the tests)


# --- the ledger and the docs -----------------------------------------------------------------------------------------------------

def test_the_declaration_is_in_the_ledger_and_the_docs_name_it():
    e = _ledger_entry()
    for k, v in PD.declaration(v1=True).items():
        assert e[PD.KEY][k] == v, k
    d = e[PD.KEY_AMEND]
    for k, v in PD.declaration().items():
        assert d[k] == v, k
    assert set(d["review"]) == {"verdict", "1", "2", "3", "4", "5", "6", "deciding_row"}
    ks = list(e)
    assert ks.index(PD.KEY) > ks.index(D.KEY_CPRIME14_OUT) and PD.KEY_GO not in ks[:ks.index(PD.KEY_AMEND)]
    assert ks.index(PD.KEY_AMEND) > ks.index(PD.KEY)
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(d), patterns=hexless) == []
    doc = (REPO / B.PLAN).read_text()
    assert B.leaks(doc) == []
    sec = doc[doc.index("### The crunch page brdd-1"):]
    for w in ("brdd-1", "phase_board_dyn_page", "phase_board_dyn_page_go", "cprime-xlance-lufs", "fresh", "former",
              "BRDD1_TABLE", "the stem-pairs bank", "13 songs", "phase_board_dyn_page_amend", "selection set",
              "10 fresh DI files and 14 reused"):
        assert w in sec, w


# --- the trim amendment (phase_board_dyn_page_trim) ----------------------------------------------------------------------

def _session(d, lengths_s, sr=8000):
    np = pytest.importorskip("numpy")
    sf = pytest.importorskip("soundfile")
    rng = np.random.default_rng(2)
    d.mkdir(parents=True)
    for name, sec in lengths_s.items():
        n = int(sec * sr)
        x = 0.1 * rng.standard_normal(n) * (1 + 0.5 * np.sin(np.arange(n) / sr * 2 * np.pi * 2))
        sf.write(str(d / name), x, sr)
    return d


def test_the_trim_reads_a_session_to_its_shortest_kept_track(tmp_path):
    from learn import board_backing as BK

    d = _session(tmp_path / "a", {"01_Kick.wav": 150.0, "02_Bass.wav": 140.0, "03_ElecGtr.wav": 30.0})
    plain = BK.session_meta(d, "Made Up", False, False)
    assert plain["timeline"].startswith("the tracks differ in length") and plain["windows"] == []   # brdr-4: unchanged
    m = BK.session_meta(d, "Made Up", False, False, trim=True)
    assert m["timeline"] is None and m["trim"]["to_frames"] == 140 * 8000 and "03_ElecGtr.wav" not in m["backing"]
    assert len(m["windows"]) == BK.WINDOWS_NEED and all(w + BK.WINDOW_S <= 140.0 for w in m["windows"])
    assert set(m["trim"]["lengths"]) == {"01_Kick.wav", "02_Bass.wav"}
    short = _session(tmp_path / "b", {"01_Kick.wav": 150.0, "02_FX.wav": 10.0})
    ms = BK.session_meta(short, "Made Up", False, False, trim=True)
    assert ms["trim"]["to_frames"] == 10 * 8000 and len(ms["windows"]) < BK.WINDOWS_NEED   # no one-shot exclusion


def test_the_trim_declaration_is_in_the_ledger():
    from learn import board_backing as BK

    e = _ledger_entry()
    for k, v in PD.trim_declaration().items():
        assert e[PD.KEY_TRIM][k] == v, k
    ks = list(e)
    assert ks.index(PD.KEY_TRIM) > ks.index(PD.KEY_AMEND) and "no envelope alignment check" in BK.TRIM_RULE["check"]
    assert PD.declaration()["keys"]["this"] == PD.KEY_AMEND                            # the page's declaration unchanged


def test_the_preview_amendment_gates_the_steps_from_the_preview_on():
    from learn import board_rebuild2 as R2

    assert M.PAGE.NO_REBUILD_FALLBACK is True
    assert PD.KEY_PREVIEW_AMEND in M.preview_amend_refusal({})
    good = {PD.KEY_PREVIEW_AMEND: PD.preview_amend_declaration()}
    assert M.preview_amend_refusal(good) is None
    bad = {PD.KEY_PREVIEW_AMEND: {**PD.preview_amend_declaration(), "deciding": 18}}
    assert "deciding" in M.preview_amend_refusal(bad)
    d = PD.preview_amend_declaration()
    assert d["song"]["tag"] == PD.NO_REBUILD_SONG and d["deciding"] == 17
    assert d["rule"]["why"] == R2.NO_REBUILD and d["rule"]["stem_rms_db_under"] == R2.NO_REBUILD_STEM_DB
    assert {"preview", "preview-gate", "folds", "rebuild-di", "carriers", "plan"} <= set(M.AFTER_PREVIEW_AMEND)
    assert not {"build", "separate", "model", "models", "draw"} & set(M.AFTER_PREVIEW_AMEND)


def test_the_preview_amendment_is_in_the_ledger():
    e = _ledger_entry()
    assert M.preview_amend_refusal(e) is None
    ks = list(e)
    assert ks.index(PD.KEY_PREVIEW_AMEND) > ks.index(PD.KEY_MODELS)


def test_the_outcome_text_prints_brdd1s_plain_home_ground_note():
    from learn import board_page as P

    assert P.home_ground_lines(" " + PD.PAGE_HOME_GROUND) == [f"home ground: {PD.PAGE_HOME_GROUND}"]
    # the second milestone: a note carrying its own prefix (D.HOME_GROUND_NOTE's, as brdd-1's outcome holds it) prints
    # "home ground:" once
    both = D.HOME_GROUND_NOTE + " " + PD.PAGE_HOME_GROUND
    assert P.home_ground_lines(both) == [f"home ground: {' '.join(D.HOME_GROUND)} {PD.PAGE_HOME_GROUND}"]
    assert P.home_ground_lines(both)[0].count("home ground:") == 1
    lines = P.home_ground_lines({"table": "BRDR", "says": "x", "offsets": {"t": {"true_di_db": 1.0, "carrier_db": 2.0}}})
    assert lines[0] == "home ground (printed with every BRDR cell): x" and "carrier 2.00" in lines[1]   # unchanged
