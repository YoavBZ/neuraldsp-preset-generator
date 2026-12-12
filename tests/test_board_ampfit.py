"""brd-ampfit, U0 (`learn/board_ampfit.py`, ledger `board` `phase_board_ampfit`): the tables and their guards (AFN with
B1 and B5, AFG with B5's thin cell, BRDN, BRDG for B4's grid page), the pickers on synthetic rows (ties, the band, an
amp with no search, a song with no carrier), B6's freeze rule, the class gate, the forced start against the sealed
picks (real data, skipped where absent), ampfit-n3's read, the outcome, and the declaration in the ledger. Standard
library only, apart from the real-data tests (skipped where the records are absent)."""

import ast
import json
import math
import pathlib

import pytest

from learn import board as B
from learn import board_ampfit as A
from learn import product_stock as S

REPO = pathlib.Path(__file__).resolve().parents[1]
DATA = pathlib.Path("~/ndsp-presets").expanduser()
TQ = {1: 6.314, 2: 2.920, 3: 2.353, 4: 2.132, 5: 2.015, 6: 1.943, 7: 1.895, 9: 1.833, 20: 1.725}.get


def tq(df):
    return TQ(df) or 1.7


OWN = ("board_ampfit.py", "board_ampfit_run.py", "board_ampfit_gridpage.py", "test_board_ampfit.py",
       "test_board_ampfit_run.py", "test_board_ampfit_gridpage.py")


# --- the module ----------------------------------------------------------------------------------------------------------

def test_the_modules_import_only_the_standard_library_at_module_level():
    for f in ("board_ampfit.py", "board_ampfit_run.py", "board_ampfit_gridpage.py"):
        tree = ast.parse((REPO / "learn" / f).read_text())
        mods = set()
        for node in tree.body:
            if isinstance(node, ast.Import):
                mods |= {a.name.split(".")[0] for a in node.names}
            elif isinstance(node, ast.ImportFrom):
                mods.add(node.module.split(".")[0])
        assert mods <= {"__future__", "argparse", "json", "math", "os", "pathlib", "shutil", "sys", "time",
                        "learn"}, f


def test_the_constants_hold_against_the_code_they_mirror():
    from learn import product_path as PPa

    assert A.AMPS == PPa.AMPS == B.AMPS and A.CLASSES == S.CLASSES
    assert (A.OPP_PROD, A.OPP_OPEN) == (S.OPPONENT, S.ENTRY)
    assert (A.WITHIN_LN, A.SONG_LN, A.PASS_LN, A.BAND_LN) == (0.05, 0.10, -0.10, 0.05)
    assert B.ENTRY_RE.match(A.ENTRY) and B.READ_RE.match(A.READ) and B.READ_RE.match(A.READ_GRID)
    assert A.PRIMARY == A.PICKERS[0]["name"] == "own-value" and A.PICKERS[0]["band_ln"] == A.BAND_LN
    assert len(set(A.PICKER_NAMES)) == len(A.PICKER_NAMES) == 6
    assert {p["input"] for p in A.PICKERS} == {"value", "start", "feat", "at50", "at100"}


def test_the_names_are_new():
    """Grepped free before use: no other module, test or script names these (the swap's module names brd-ampfit
    as a later entry, so that name alone is shared)."""
    hits = []
    for d in ("learn", "scripts", "tests"):
        for p in (REPO / d).rglob("*.py"):
            if p.name in OWN:
                continue
            text = p.read_text(errors="ignore")
            if any(w in text for w in ("brdn-1", "brdg-1", "BRDN-", "BRDG-", "AFN-", "AFG-", "phase_board_ampfit",
                                       "own-value", "own-start", "own-feat", "ampfit-n3", "board-ampfit")):
                hits.append(str(p.relative_to(REPO)))
    assert not hits


def test_the_swaps_names_stay_out_of_this_tracks_python():
    """The swap's own guard (tests/test_product_stock.py) refuses its names in any other .py file."""
    for f in OWN:
        p = REPO / ("tests" if f.startswith("test_") else "learn") / f
        text = p.read_text()
        assert not any(w in text for w in (S.ENTRY, S.PAGE, "SDS" + "-", "SDL" + "-", S.PHASE)), f


# --- the tables ------------------------------------------------------------------------------------------------------------

def test_every_table_guard_passes():
    assert A.afn_table_problems() == [] and A.afg_table_problems() == []
    assert A.brdn_table_problems() == [] and A.brdg_table_problems() == []


def test_the_page_guards_fail_on_a_removed_or_doubled_cell():
    for problems, table in ((A.brdn_table_problems, A.BRDN_TABLE), (A.brdg_table_problems, A.BRDG_TABLE)):
        for i in range(len(table)):
            assert problems(table[:i] + table[i + 1:]), i
        assert problems(table + (table[0],))


def P(above=False, inside=False, below=False):
    return {"above": above, "inside": inside, "below": below}


def test_afn_cells_b1_and_b5():
    assert A.afn_code(0, False, P(), None) == "AFN-none"
    assert A.afn_code(2, True, P(above=True), -0.01) == "AFN-none"                     # B5: n < 3
    assert A.afn_code(6, False, P(above=True), -0.3) == "AFN-against"
    assert A.afn_code(3, True, P(above=True), -0.3) == "AFN-against"                   # both classes
    assert A.afn_code(5, False, P(above=True), -0.3) == "AFN-go"                       # B1: one class, n < 6: a lean
    assert A.afn_code(5, False, P(above=True), -0.01) == "AFN-flat"
    assert A.afn_code(4, True, P(), -0.04) == "AFN-flat"
    assert A.afn_code(4, True, P(), -0.05) == "AFN-go"                                 # the bound reaches -0.05
    assert A.afn_code(4, True, P(below=True), None) == "AFN-go"
    flat = A.cell(A.AFN_TABLE, "AFN-flat")["then"]
    assert "never a park" in flat and "grid runs" in flat                              # B1


def test_afg_cells_b5_and_b3():
    assert A.afg_code(True, 5, P(below=True), -0.3) == "AFG-stopped"
    assert A.afg_code(False, 0, P(), None) == "AFG-same"
    assert A.afg_code(False, 1, P(above=True), 0.4) == "AFG-thin"                       # B5: no interval
    assert A.afg_code(False, 2, P(below=True), -0.4) == "AFG-thin"
    assert A.afg_code(False, 3, P(above=True), 0.2) == "AFG-worse"
    assert A.afg_code(False, 3, P(below=True), -0.10) == "AFG-candidate"
    assert A.afg_code(False, 3, P(below=True), -0.07) == "AFG-open"                     # decided, small (N6 not taken)
    assert A.afg_code(False, 9, P(inside=True), 0.01) == "AFG-flat"
    assert A.afg_code(False, 9, P(), -0.12) == "AFG-lean"
    assert A.afg_code(False, 9, P(), -0.06) == "AFG-open"
    for c in ("AFG-open", "AFG-lean"):
        assert "undecided, not failed" in A.cell(A.AFG_TABLE, c)["then"] and A.READ_GRID in A.cell(A.AFG_TABLE, c)["then"]
    assert "closed" not in A.cell(A.AFG_TABLE, "AFG-open")["then"].replace("never 'closed'", "")   # B3
    assert "coin flip for the ear under 0.05" in A.cell(A.AFG_TABLE, "AFG-flat")["then"]               # B3
    assert set(A.AFG_TO_USER) == {"AFG-thin", "AFG-lean", "AFG-open"}                                   # B4, B5


def test_page_codes():
    assert A.page_code(A.BRDN_TABLE, stopped=True) == "BRDN-void"
    assert A.page_code(A.BRDN_TABLE, read=False, reading=B.HEARD_ABOVE) == "BRDN-void"
    assert A.page_code(A.BRDN_TABLE, read=True, reading=B.HEARD_ABOVE) == "BRDN-above"
    assert A.page_code(A.BRDG_TABLE, read=True, reading=B.NOT_KNOWN) == "BRDG-unknown"
    assert A.page_code(A.BRDG_TABLE, read=True, reading=B.HEARD_BELOW) == "BRDG-below"
    assert A.cell(A.BRDG_TABLE, "BRDG-above")["best"] == B.ROW_SECOND           # a lean, never the board's best alone
    assert A.cell(A.BRDN_TABLE, "BRDN-above")["best"] == B.ROW_FIRST
    assert "home ground" in A.cell(A.BRDN_TABLE, "BRDN-above")["then"]          # B7


# --- the pickers -------------------------------------------------------------------------------------------------------------

def R(value=None, start=None, at50=None, at100=None, feat=None, searched=True):
    return {"searched": searched, "value": value, "start": start, "at50": at50, "at100": at100, "feat": feat}


def test_own_value_leaves_only_beyond_the_band():
    rows = {"pr12": R(3.0), "sw50r": R(3.0 * math.exp(-0.04)), "ac20": R(3.5)}
    assert A.pick(rows, "own-value", "pr12") == "pr12"                       # 0.04 inside the band
    assert A.pick(rows, "own-value-0", "pr12") == "sw50r"                    # no band
    rows["sw50r"] = R(3.0 * math.exp(-0.06))
    assert A.pick(rows, "own-value", "pr12") == "sw50r"


def test_ties_keep_the_opponent_then_amps_order():
    rows = {"pr12": R(3.0), "sw50r": R(3.0), "ac20": R(3.0)}
    for name in ("own-value", "own-value-0"):
        assert A.pick(rows, name, "ac20") == "ac20"
    rows = {"pr12": R(2.0), "sw50r": R(2.0), "ac20": R(3.0)}
    assert A.pick(rows, "own-value-0", "ac20") == "pr12"


def test_an_amp_with_no_search_and_a_song_with_no_carrier():
    rows = {"pr12": R(3.0), "sw50r": R(1.0, searched=False), "ac20": R(2.0)}
    assert A.pick(rows, "own-value", "pr12") == "ac20"                      # sw50r refused: not a candidate
    rows = {"pr12": R(3.0), "ac20": R(float("nan"))}
    assert A.pick(rows, "own-value", "pr12") == "pr12"                      # not finite: not a candidate
    assert A.pick({}, "own-value", "sw50r") == "sw50r"                      # no carrier: the opponent's preset
    assert A.pick(None, "own-start", "sw50r") == "sw50r"
    rows = {"pr12": R(3.0, searched=False), "ac20": R(1.0)}
    assert A.pick(rows, "own-value", "pr12") == "pr12"                      # the opponent's own search refused


def test_the_cheap_pickers_read_their_own_inputs():
    rows = {"pr12": R(3.0, start=4.0, feat=0.2, at50=3.6, at100=3.3),
            "sw50r": R(2.0, start=4.5, feat=0.1, at50=3.0, at100=3.25),
            "ac20": R(2.9, start=3.0, feat=0.3, at50=3.9, at100=3.4)}
    assert A.pick(rows, "own-start", "pr12") == "ac20"
    assert A.pick(rows, "own-feat", "pr12") == "sw50r"
    assert A.pick(rows, "own-value-at-50", "pr12") == "sw50r"                # ln(3.6/3.0) > 0.05
    assert A.pick(rows, "own-value-at-100", "pr12") == "pr12"                # ln(3.3/3.25) < 0.05
    rows["ac20"] = R(2.9, start=3.0, searched=False)
    assert A.pick(rows, "own-start", "pr12") == "pr12"                       # a cheap pick needs a searched preset
    with pytest.raises(ValueError):
        A.pick(rows, "own-nothing", "pr12")


def test_d_and_the_best_by_the_truth():
    j0 = {"pr12": {"A": 1, "B": 2.0}, "ac20": {"A": 1, "B": 1.5}}
    assert A.d_of(j0, "pr12", "pr12") == 0.0
    assert A.d_of(j0, "ac20", "pr12") == math.log(1.5 / 2.0)
    assert A.d_of(j0, "sw50r", "pr12") is None
    b = A.best_by_truth({"x": j0}, {"x": "pr12"}, tq=tq)
    assert b["d"] == {"x": math.log(1.5 / 2.0)}


def _reads(own_mean_d, other):
    """Two pickers over 21 songs: own-value with d on its changed songs, `other` the same."""
    out = {}
    for name, ds in (("own-value", own_mean_d), ("own-feat", other)):
        d = {f"s{i}": (ds[i] if i < len(ds) else 0.0) for i in range(21)}
        changed = sorted(f"s{i}" for i in range(len(ds)))
        allr = A.interval(list(d.values()), tq)
        out[name] = {"all_read": allr, "changed": changed, "changed_read": A.interval([d[t] for t in changed], tq)}
    return out


def test_freeze_b6_on_the_all_songs_mean_with_three_changed():
    reads = _reads([-0.05, 0.02, -0.01, 0.0], [-0.9, -0.8])              # 2 changed songs: never frozen (B6)
    assert A.freeze(reads)["picker"] == "own-value"
    reads = _reads([-0.05, 0.02, -0.01, 0.0], [-0.9, -0.8, -0.7])        # 3 changed, far below: frozen, in sample
    f = A.freeze(reads)
    assert f["picker"] == "own-feat" and f["in_sample"]
    assert A.freeze(reads, allowed={"own-value"})["picker"] == "own-value"   # D1 rules it out
    reads = _reads([-0.3, -0.3, -0.2, -0.3], [-0.31, -0.32, -0.3])       # not beyond the half-width
    assert A.freeze(reads)["picker"] == "own-value"


def test_the_class_gate():
    bc = {"clean": {"all": {"mean": 0.02}}, "crunch": {"all": {"mean": -0.2}}}
    assert A.class_gate("AFG-candidate", bc) == ["crunch"]
    assert A.class_gate("AFG-lean", bc) == ["crunch"]
    assert A.class_gate("AFG-open", bc) == ["clean", "crunch"]
    bc["crunch"]["all"]["mean"] = 0.1
    assert A.class_gate("AFG-candidate", bc) == ["clean", "crunch"]            # both above: no single class to drop


def test_level_gap_rows_n4():
    r = A.level_gap_rows({"a": -20.0, "b": -18.0, "c": -25.0}, {"a": -21.5, "b": None, "c": -22.0})
    assert r["n"] == 2 and r["songs"] == {"a": 1.5, "c": 3.0} and r["median_db"] == 2.25
    assert (r["within_1_db"], r["within_2_db"]) == (0, 1)


# --- the start ---------------------------------------------------------------------------------------------------------------

def _ans():
    st = {"parameters/outputGain": "0.0", "x/y": "0.5"}
    return {"cls": "clean", "answers": {a: {"select": i, "settings": dict(st)} for i, a in enumerate(A.AMPS)}}


def test_forced_preset_takes_each_amps_matched_gain():
    table = {a: {"clean": [-20.0, -20.0]} for a in A.AMPS}
    rec = {"lufs": {"pr12": [-23.0, -23.0], "sw50r": [-18.0, -18.0], "ac20": [-20.0, -20.0]}}
    got = {a: A.forced_preset(_ans(), rec, table, a, {"pr12": 0.1}) for a in A.AMPS}
    assert got["pr12"]["output_gain"]["to"] == 3.0 and got["sw50r"]["output_gain"]["to"] == -2.0
    assert got["ac20"]["settings"]["parameters/outputGain"] == "0.0"
    assert [got[a]["select"] for a in A.AMPS] == [0, 1, 2] and got["sw50r"]["distances"] == {"pr12": 0.1}
    with pytest.raises(ValueError):
        A.forced_preset(_ans(), rec, table, "jcm800")


def _have_parity():
    return all((DATA / r / "work").is_dir() for r in S.SEALED_ROOTS) and (S.pf_dir() / "ls" / "s-table.json").exists()


@pytest.mark.skipif(not _have_parity(), reason="the sealed parity records are not on this machine")
def test_real_the_forced_start_reproduces_every_sealed_pick_and_start():
    """Zero renders: on all 26 sealed folders the forced start for the sealed amp is the sealed preset.json body, and
    on the 21 routed songs its board doc hashes to the sealed start_sha256."""
    from learn import board_ampfit_run as RUN
    from learn import product_rebuild as PR

    led = json.loads((REPO / B.LEDGER_PATH).read_text())
    entry = next(t for t in led["tests"] if t["test_id"] == B.LEDGER_ID)
    tab = json.loads(RUN.table_file(entry).read_text())["table"]    # the Cambridge copy once the swap adopted
    routed = 0
    for t, cls, _ in S.song_list():
        d = S.sealed_work(t, cls)
        ans, rec, pre, route = (json.loads((d / f).read_text()) for f in ("answers.json", "renders.json",
                                                                           "preset.json", "route.json"))
        body = A.forced_preset(ans, rec, tab, pre["amp"], pre["distances"])
        assert S.preset_diff(body, pre) == [], t
        if route["route"] == "rebuild":
            routed += 1
            assert PR.preset_sha(PR.model_doc(body)) == route["start_sha256"], t
    assert routed == 21


# --- ampfit-n3 ---------------------------------------------------------------------------------------------------------------

def _swap(rows):
    """A swap outcome, cards and routes from {tag: (cls, value_old, value_new, j0_old, j0_new)}."""
    out = {"changed": list(rows), "kinds": {t: "search" for t in rows}}
    cards = {t: {"old": {"j0": {"B": r[3]}}, "new": {"j0": {"B": r[4]}}} for t, r in rows.items()}
    routes = {t: {"old": {"route": "rebuild", "cls": r[0], "amp": "ac20", "final_value": r[1]},
                  "new": {"route": "rebuild", "cls": r[0], "amp": "pr12", "final_value": r[2]}}
              for t, r in rows.items()}
    return out, cards, routes


def test_n3_rows_keep_only_changed_songs_searched_on_both_amps():
    out, cards, routes = _swap({"a": ("clean", 3.0, 2.8, 2.0, 1.8), "b": ("crunch", 3.0, 3.2, 2.0, 2.2)})
    out["changed"].append("c")
    out["kinds"]["c"] = "model"
    routes["b"]["new"]["route"] = "model"
    rows = A.n3_rows(out, cards, routes)
    assert sorted(rows) == ["a"] and rows["a"]["amp_new"] == "pr12" and rows["a"]["j0_new"] == 1.8


def test_n3_read_the_numbers_and_the_cells():
    out, cards, routes = _swap({"a": ("clean", 3.0, 2.8, 2.0, 1.8), "b": ("crunch", 3.0, 3.2, 2.0, 2.2),
                                "c": ("crunch", 3.0, 2.5, 2.0, 2.4)})
    r = A.n3_read(A.n3_rows(out, cards, routes), tq)
    assert r["n"] == 3 and r["direction"]["agree"] == 2
    assert r["direction"]["lower_d"] == {"a": math.log(0.9), "b": 0.0, "c": math.log(1.2)}
    assert r["bound"]["d"] == {"a": math.log(0.9), "b": 0.0, "c": 0.0}
    assert r["code"] in A.AFN_CODES and "lean at most" in r["limits"]
    out, cards, routes = _swap({"a": ("clean", 3.0, 2.8, 2.0, 1.8)})
    assert A.n3_read(A.n3_rows(out, cards, routes), tq)["code"] == "AFN-none"


def test_n3_against_needs_six_songs_or_both_classes():
    worse = {f"s{i}": ("crunch", 3.0, 2.5, 2.0, 2.4 + 0.01 * i) for i in range(5)}
    r = A.n3_read(A.n3_rows(*_swap(worse)), tq)
    assert r["code"] != "AFN-against" and r["against_lean"]
    worse["s5"] = ("crunch", 3.0, 2.5, 2.0, 2.5)
    assert A.n3_read(A.n3_rows(*_swap(worse)), tq)["code"] == "AFN-against"


# --- the outcome (pure) ---------------------------------------------------------------------------------------------------------

def _plan(n=5):
    songs = {}
    for i in range(n):
        songs[f"t{i}"] = {"cls": "clean" if i < 2 else "crunch", "routed": True, "amp_old": "ac20",
                          "amp_open": None, "session": f"x{i % 2}", "truth_amp": None if i < 2 else "pr12"}
    songs["fb"] = {"cls": "crunch", "routed": False, "amp_old": "sw50r", "session": "x0", "truth_amp": "sw50r"}
    return {"order": list(songs), "songs": songs}


def test_afg_outcome_reads_own_value_against_the_live_opponent():
    plan = _plan()
    rows, j0s = {}, {}
    for i in range(5):
        t = f"t{i}"
        better = i in (0, 2, 3, 4)
        rows[t] = {"ac20": R(3.0, start=3.5), "pr12": R(2.5 if better else 2.99, start=3.6), "sw50r": R(3.1, start=3.0)}
        j0s[t] = {"ac20": {"A": 1, "B": 2.0, "lufs": -20.0}, "pr12": {"A": 1, "B": 2.0 * math.exp(-0.1 - 0.02 * i),
                                                                         "lufs": -21.0},
                  "sw50r": {"A": 1, "B": 2.5}}
    body = A.afg_outcome(plan, rows, j0s, [], A.OPP_PROD, tq)
    assert body["changed"] == ["t0", "t2", "t3", "t4"]
    want = [-0.1, -0.14, -0.16, -0.18]
    assert body["deciding"]["n"] == 4 and body["deciding"]["df"] == 3
    assert body["deciding"]["mean"] == pytest.approx(sum(want) / 4, abs=1e-12)
    assert body["code"] == "AFG-candidate" and body["freeze_preview"]["picker"] in A.PICKER_NAMES
    assert body["fallbacks"] == ["fb"] and body["live"] == A.OPP_PROD
    assert body["pickers"][A.OPP_OPEN]["own-value"]["changed"] == []                    # no new amps known
    assert body["home_ground"]["leak_free_clean_realamp"]["n"] == 2
    assert body["true_amp_crunch"]["own-value"] == {"n": 3, "true": 3}
    assert body["true_amp_crunch"]["stock"] == {"n": 3, "true": 0}
    assert body["pickers"][A.OPP_PROD]["own-start"]["changed"] == ["t0", "t1", "t2", "t3", "t4"]  # sw50r, start 3.0
    body2 = A.afg_outcome(plan, rows, j0s, ["a stop"], A.OPP_PROD, tq)
    assert body2["code"] == "AFG-stopped"


def test_afg_outcome_stops_when_the_live_open_entry_lacks_its_amps():
    plan = _plan(3)
    rows = {f"t{i}": {"ac20": R(3.0)} for i in range(3)}
    j0s = {f"t{i}": {"ac20": {"A": 1, "B": 2.0}} for i in range(3)}
    body = A.afg_outcome(plan, rows, j0s, [], A.OPP_OPEN, tq)
    assert body["code"] == "AFG-stopped" and body["live"] == A.OPP_OPEN


def test_afg_outcome_thin_reports_each_song():
    plan = _plan(4)
    rows = {f"t{i}": {"ac20": R(3.0), "pr12": R(2.0 if i == 1 else 3.0)} for i in range(4)}
    j0s = {f"t{i}": {"ac20": {"A": 1, "B": 2.0}, "pr12": {"A": 1, "B": 1.6}} for i in range(4)}
    body = A.afg_outcome(plan, rows, j0s, [], A.OPP_PROD, tq)
    assert body["code"] == "AFG-thin" and body["thin_songs"] == {"t1": math.log(0.8)}


# --- the declaration ------------------------------------------------------------------------------------------------------------

def test_the_declaration_is_in_the_ledger():
    led = json.loads((REPO / B.LEDGER_PATH).read_text())
    e = next(t for t in led["tests"] if t["test_id"] == B.LEDGER_ID)
    assert e[A.PHASE] == A.declaration()
    assert set(e[A.PHASE]["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    ks = list(e)
    assert ks.index(A.PHASE) > ks.index(S.PHASE)
    assert all(ks.index(k) > ks.index(A.PHASE) for k in (A.KEY_N3, A.KEY_PLAN, A.KEY_OUTCOME) if k in e)


def test_the_declaration_is_public_safe_and_complete():
    d = A.declaration()
    assert B.leaks(json.dumps(d, ensure_ascii=False), set()) == []
    assert [c["code"] for c in d["grid"]["table"]] == list(A.AFG_CODES)
    assert [c["code"] for c in d["ampfit_n3"]["table"]] == list(A.AFN_CODES)
    assert [c["code"] for c in d["grid_page"]["table"]] == list(A.BRDG_CODES)
    assert [c["code"] for c in d["fresh_page"]["table"]] == list(A.BRDN_CODES)
    assert {"learn/product_path.py", "learn/product_rebuild.py", "scripts/model_preset.py",
            "learn/product_stock.py"} <= set(d["unchanged"])
    for k in ("freeze_rule", "class_gate", "tier_rule", "home_ground", "gain_note", "stock_rule"):
        assert d[k], k
    assert "B6" in d["freeze_rule"] and "B7" in d["home_ground"] and "N4" in d["gain_note"]


def test_the_plan_doc_names_the_track_and_stays_public_safe():
    doc = (REPO / B.PLAN).read_text()
    assert B.leaks(doc) == []
    sec = doc[doc.index("## brd-ampfit"):]
    for w in ("brd-ampfit", "brdn-1", "brdg-1", "AFN-none", "AFG-thin", "BRDN-above", "BRDG-above", "own-value",
              "phase_board_ampfit", "home ground", "learn/board_ampfit.py"):
        assert w in sec, w
    for f in ("DOCS-INDEX.md", "ROADMAP.md"):
        assert "brd-ampfit" in (REPO / "docs" / f).read_text(), f
