"""brd-delay's declaration (`learn/board_delay.py`, unit U0): the names free before it, the tables' guards and their cells
on their edges (DLT, DLS, BRDL), B2's E1e filter, the operating point, the size rows recomputed (B6), the level prior
against the installed factory folder, the declaration's text free of paths and values, and the ledger equal to the code.
Test songs are plainly made up."""

import json
import pathlib
import subprocess
import sys

import pytest

from learn import board as B
from learn import board_delay as D
from learn import board_fx as F

REPO = pathlib.Path(__file__).resolve().parents[1]


def _ledger_entry():
    doc = json.loads((REPO / B.LEDGER_PATH).read_text())
    return next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)


# --- names, keys, guards ------------------------------------------------------------------------------------------------

def test_the_names_were_free_before_the_declaration():
    e = _ledger_entry()
    ks = list(e)
    assert ks.index(D.KEY) > ks.index(F.KEY)
    forward = {("phase_product_anymac", "brd-delay")}                               # #694 named the next entry
    for k in ks[:ks.index(D.KEY)]:
        text = json.dumps(e[k])
        for n in D.NAMES_GREPPED:
            assert n not in text or (k, n) in forward, (k, n)
    assert D.READ == "brdl-1" and D.PAIR == ("brd-delay", "brd-prod") and D.KEY == "phase_board_delay"
    assert len(set(D.KEYS)) == len(D.KEYS) and all(k.startswith("phase_board_") for k in D.KEYS)
    assert D.SEED_TWINS == B.BOARD_SEED + 14 and D.SEED_PAGE == B.BOARD_SEED + 15


def test_the_reads_are_registered_on_the_board():
    assert B.READ_TABLES[B.READ_DELAY] is B.BRDL_TABLE and B.READ_TABLES[B.READ_DELAY_2] is B.BRDL_TABLE
    assert B.READ_DELAY in B.PROD_READS and B.READ_DELAY_2 in B.PROD_READS
    assert B.READ_SLOTS[B.READ_DELAY] == B.READ_SLOTS[B.READ_FX]


def test_every_table_guard_passes_and_fails_on_a_removed_cell():
    assert D.dlt_table_problems() == [] and D.dls_table_problems() == [] and B.brdl_table_problems() == []
    assert D.dlt_table_problems(D.DLT_TABLE[1:]) != []
    assert D.dls_table_problems(D.DLS_TABLE[:-1]) != []
    assert B.brdl_table_problems(B.BRDL_TABLE[:-1]) != []


def test_brdl_cells_on_their_edges():
    codes = {B.table_code(s, B.BRDL_TABLE) for s in B.brdl_states()}
    assert codes == {c["code"] for c in B.BRDL_TABLE}
    above = next(c for c in B.BRDL_TABLE if c["code"] == "BRDL-above")
    assert above["best"] == B.ROW_FIRST
    assert all(c["best"] == B.ROW_SECOND for c in B.BRDL_TABLE if c["code"] != "BRDL-above")


# --- Phase 2 and Phase 3 cells ------------------------------------------------------------------------------------------

def _auc(a, half):
    return {"auc": a, "lo90": a - half, "hi90": a + half}


def test_twin_next_on_its_edges():
    assert D.twin_next(1)[0] == "DLT-round" and D.twin_next(0)[0] == "DLT-round"
    assert D.twin_next(2, {"without": _auc(0.70, 0.04), "with": _auc(0.76, 0.05)})[0] == "DLT-more"
    assert D.twin_next(2, {"without": _auc(0.70, 0.04), "with": _auc(0.75, 0.05)})[0] == "DLT-freeze"   # = half-width
    assert D.twin_next(3, {"without": _auc(0.70, 0.04), "with": _auc(0.69, 0.05)})[0] == "DLT-freeze"


def _rows(on_wet_ok, on_wet_wrong, off_wet, on_dry, off_dry):
    rows = []
    for k, (wet, on, ok, kind) in enumerate([(True, True, True, "delay")] * on_wet_ok +
                                            [(True, True, False, "delay")] * on_wet_wrong +
                                            [(True, False, False, "delay")] * off_wet +
                                            [(False, True, False, "dry")] * on_dry +
                                            [(False, False, False, "reverb-only")] * off_dry):
        rows.append({"form": f"f{k}", "wet": wet, "on": on, "time_ok": ok, "kind": kind, "session": f"s{k % 3}",
                     "on_beat": (k % 2 == 0) if wet else None})
    return rows


def test_held_out_counts_and_the_dls_cells():
    c = D.held_out_counts(_rows(6, 1, 9, 1, 11))
    assert (c["songs"], c["on_calls"], c["true_on"], c["wrong_time"], c["false_on"]) == (28, 8, 6, 1, 2)
    assert c["catch"] == 7 / 16 and c["dry_false_on_rate"] == 1 / 12
    assert sum(v["forms"] for v in c["by_session"].values()) == 28
    assert D.dls_outcome(c, 0.0)["code"] == "DLS-page"                               # 8 on-calls: the held-out page
    c7 = D.held_out_counts(_rows(5, 1, 10, 1, 11))
    assert D.dls_outcome(c7, 8.0)["code"] == "DLS-fresh"                             # 7 on-calls, merit, supply
    assert D.dls_outcome(c7, 7.9)["code"] == "DLS-stop"
    c_nm = D.held_out_counts(_rows(2, 2, 12, 1, 11))
    assert D.dls_outcome(c_nm, 50.0)["code"] == "DLS-stop"                           # true-ons equal false-ons
    assert D.dls_outcome(c, 50.0, broken="f1: non-finite")["code"] == "DLS-broken"


def test_on_beat():
    assert D.on_beat(500.0, 120) and D.on_beat(250.0, 120) and D.on_beat(1000.0, 120) and D.on_beat(545.0, 120)
    assert D.on_beat(375.0, 120)                                                     # 3/4 of a beat (N7)
    assert not D.on_beat(300.0, 120) and D.on_beat(500.0, None) is None


def test_the_stock_base_is_declared_and_checked():
    assert D.PAGE_RULE["stock"] is D.STOCK_RULE and "0.7.133" in D.STOCK_HELD_OUT
    assert "model_data_now" in D.STOCK_RULE["fresh"] and "stock" in D.STOCK_RULE["phase_5"]
    assert "STOCK_RULE" in next(c for c in B.BRDL_TABLE if c["code"] == "BRDL-above")["then"]
    md = {"stock_dis": "a" * 64, "s_table": "b" * 64}
    assert D.stock_refusal(md, dict(md)) is None
    assert "stock_dis" in D.stock_refusal(md, {**md, "stock_dis": "c" * 64})
    assert "s_table" in D.stock_refusal(md, {"stock_dis": "a" * 64})
    assert "no model data" in D.stock_refusal({}, md)


def test_the_code_review_is_recorded():
    assert set(D.CODE_REVIEW) >= {f"fix_{i}" for i in range(1, 6)}
    assert D.ledger_row()["code_review_sha256"] == D.CODE_REVIEW_SHA256 and len(D.CODE_REVIEW_SHA256) == 64


# --- the operating point and the page size ------------------------------------------------------------------------------

def test_the_operating_point_counts_a_wrong_time_against():
    rows = [{"score": 0.9, "wet": True, "time_ok": True}, {"score": 0.8, "wet": True, "time_ok": False},
            {"score": 0.7, "wet": False, "time_ok": False}, {"score": 0.1, "wet": False, "time_ok": False}]
    th, best, curve = D.operating_point(rows, 0.5)
    assert th == 0.9 and best["tp"] == 0.5 and best["wrong"] == 0.0 and best["fp"] == 0.0
    th2, best2, _ = D.operating_point([{"score": 0.5, "wet": True, "time_ok": False},
                                       {"score": 0.4, "wet": False, "time_ok": False}], 0.5)
    assert th2 == float("inf") and best2["objective"] == 0.0                          # never on beats a loss


def test_the_size_rows_recompute():
    for r in D.SIZE_ROWS:
        assert F.page_size(r["catch"], r["false_on"], cap=10 ** 6, base=0)[0] == r["n13"]
        assert F.page_size(r["catch"], r["false_on"], cap=10 ** 6, base=0, target=8)[0] == r["n8"]


def test_the_projection_and_its_lower_bound():
    p = D.projection(0.5, 0.05, 55, catch_k=8, catch_n=16)
    assert p["dry_share"] == F.dry_share(0.05) and p["cards"] == pytest.approx(55 * p["r"])
    assert p["cards_after_cj"] == p["cards"]                                         # brdd-1: 0 of 13 can't-judge
    assert p["catch_lo90"] < 0.5 and p["cards_lo"] < p["cards"]
    assert D.wilson_lo(0, 0) is None and D.wilson_lo(0, 10) == 0.0
    assert D.wilson_lo(8, 16) == pytest.approx(0.3099, abs=1e-3)                       # by hand at z 1.645


# --- B2's filter --------------------------------------------------------------------------------------------------------

def test_e1e_keep_drops_pool_sessions_and_di_files():
    clips = [{"i": 0, "di": "DiA@3.0", "session": "x/SongOne_Full"}, {"i": 1, "di": "DiB@1.0", "session": "SongTwo"},
             {"i": 2, "di": "dib", "session": "SongThree_Full"}, {"i": 3, "di": "DiC@0", "session": "SongFour"}]
    kept, out = D.e1e_keep(clips, ["dib@9"], ["songone", "set5/SongTwo_Full"])
    assert [c["i"] for c in kept] == [3] and out == {"session": 2, "di": 1}


# --- the level prior against the installed factory folder ----------------------------------------------------------------

def test_the_level_prior_is_the_factory_median():
    if not pathlib.Path(F.FACTORY).exists():
        pytest.skip("no X factory folder on this machine")
    factory = F.load_factory()
    on = [s for s in factory.values() if "delay" in F.effects_on(s)]
    fb = sorted(float(s["delay/delayFeedback"]) for s in on)
    med = fb[len(fb) // 2] if len(fb) % 2 else (fb[len(fb) // 2 - 1] + fb[len(fb) // 2]) / 2
    assert round(med, 2) == D.LEVEL_PRIOR["delay/delayFeedback"]
    mixes = []
    for s in on:
        for lv in F.LEVELS:
            mixes.append(float(F.block_settings(s, ("delay",), lv, 120.0)["delay/delayMix"]))
    mixes.sort()
    m = mixes[len(mixes) // 2] if len(mixes) % 2 else (mixes[len(mixes) // 2 - 1] + mixes[len(mixes) // 2]) / 2
    assert round(m, 2) == D.LEVEL_PRIOR["delay/delayMix"]


# --- the declaration and the ledger -------------------------------------------------------------------------------------

def test_the_declaration_text_has_no_paths_or_values():
    text = json.dumps(D.ledger_row())
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(text, patterns=hexless) == []
    hexes = set(B.leaks(text)) - {D.PLAN_SHA256, D.REVIEW_SHA256, D.CODE_REVIEW_SHA256}
    assert all(h.isdigit() for h in hexes), hexes                                     # long floats' digits only


def test_the_ledger_holds_the_declaration():
    e = _ledger_entry()
    assert e[D.KEY] == json.loads(json.dumps(D.ledger_row()))
    ks = list(e)
    own = [k for k in ks if k in D.KEYS or k.startswith(D.KEY + "_") or k == D.KEY_ENTRY
           or k.startswith(B.READ_KEY_PREFIX + "brdl-")]
    assert all(ks.index(k) > ks.index(D.KEY) for k in own if k != D.KEY)            # its own keys after it; others may follow


def test_no_numpy_at_import():
    code = ("import sys; import learn.board_delay, learn.echo_asym, learn.board_delay_fit, learn.board_delay_screen, "
            "learn.board_delay_twins, learn.board_delay_page; print('numpy' in sys.modules)")
    out = subprocess.run([sys.executable, "-c", code], cwd=REPO, capture_output=True, text=True, check=True)
    assert out.stdout.strip() == "False"


def test_the_plan_names_the_codes():
    doc = (REPO / "docs" / "board-plan.md").read_text()
    for code in [c["code"] for c in D.DLS_TABLE + D.DLT_TABLE + B.BRDL_TABLE] + [D.READ, D.KEY]:
        assert code in doc, code


# --- amendment 1 (2026-12-09): the stop before the held-out read ---------------------------------------------------------------

def test_the_stop_is_brdl_stopped_and_the_ledger_holds_it():
    code, then, best = D.stop_cell()
    assert code == D.STOP_CODE == "BRDL-stopped" and best == B.ROW_SECOND and "no board read" in then
    assert D.STOP["decided"]["by"] == "the user" and D.STOP["decided"]["date"] == "2026-12-09"
    assert "DLS-stop is not used" in D.STOP["why_this_code"]
    assert D.REOPEN_TIME_SHARE == 0.60 and D.TIME_TOL == 0.10 and len(D.REOPEN["any_of"]) == 2
    first, second = D.REOPEN["any_of"]
    assert "60%" in first and "factory-kind" in first and "held out" in first and "ear check" in second
    e = _ledger_entry()
    assert e[D.KEY_STOPPED] == D.stop_row() and D.stopped(e) == e[D.KEY_STOPPED] and D.stopped({}) is None
    ks = list(e)
    assert ks.index(D.KEY) < ks.index(D.KEY_TWINS) < ks.index(D.KEY_SCREEN_A) < ks.index(D.KEY_TWIN_REPORT) \
        < ks.index(D.KEY_STOPPED)
    assert not set(D.AMENDMENT_KEYS[1:]) & set(D.KEYS) and D.KEY_SCREEN_A in D.KEYS     # the declaration stays as sealed
    assert all(k not in e for k in (D.KEY_FREEZE, D.KEY_SCREEN_OUT, D.KEY_PAGE_DRAW, D.KEY_ENTRY, D.KEY_READ))


def test_the_sealed_reports_and_the_audit():
    e = _ledger_entry()
    sa, tr = e[D.KEY_SCREEN_A], e[D.KEY_TWIN_REPORT]
    assert sa["sha256"].startswith("2a51276b") and tr["sha256"].startswith("2ca058f9")
    assert tr["time_beside"]["sha256"].startswith("8a8fa549") and "in no cell" in tr["time_beside"]["note"]
    for row in (sa, tr):
        assert row["audit"]["sha256"] == D.AUDIT_SHA256 and row["audit"]["verdict"] == "CONFIRMED WITH CORRECTIONS"
        assert row["renders"] == 0
    assert [c.split(".")[0] for c in tr["audit"]["corrections"]] == [str(i) for i in range(1, 7)]
    chk = tr["dlt"]["check"]
    assert D.twin_next(D.FIRST_ROUND, chk) == (tr["dlt"]["code"], tr["dlt"]["state"]) == \
        ("DLT-freeze", {"first_round": False, "improves": False})
    assert tr["run"]["renders"] == 4 * 400 + 4 and tr["features"]["rows"] == 800
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    shas = {D.AUDIT_SHA256, sa["sha256"], tr["sha256"], tr["time_beside"]["sha256"],
            tr["time_beside"]["summary_sha256"], *tr["features"]["sha256"].values()}
    for k in D.AMENDMENT_KEYS:
        text = json.dumps(e[k])
        assert B.leaks(text, patterns=hexless) == [], k
        assert all(h.isdigit() or h in shas for h in B.leaks(text)), k


def test_the_plan_and_roadmap_name_the_stop():
    for doc in ("board-plan.md", "ROADMAP.md"):
        text = (REPO / "docs" / doc).read_text()
        assert D.KEY_STOPPED in text and "BRDL-stopped" in text, doc
