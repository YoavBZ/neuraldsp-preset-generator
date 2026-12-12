"""brd-open, the stock-DI swap (`learn/product_stock.py`, ledger `board` `phase_product_stock`): its tables and guards
(SDS with B1's changed-amp cell and B2's wording, SDL with B7's hold), the kinds and B3's checks, the set choice, B4's
stock records and live check, B5's write guard and manifest, B6's file equality and restore line, the pick against
`product_path.cmd_pick`, the outcome, the declaration in the ledger. Standard library only, apart from the tests that
need numpy (skipped without it: CI) and the real-data tests (skipped where the records are absent)."""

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
from learn import product_stock as S

REPO = pathlib.Path(__file__).resolve().parents[1]
DATA = pathlib.Path("~/ndsp-presets").expanduser()
TQ = {1: 6.314, 2: 2.920, 3: 2.353, 4: 2.132, 5: 2.015, 9: 1.833, 25: 1.708}.get


def tq(df):
    return TQ(df) or 1.7


# --- the module ----------------------------------------------------------------------------------------------------------

def test_the_module_imports_only_the_standard_library_at_module_level():
    tree = ast.parse((REPO / "learn" / "product_stock.py").read_text())
    mods = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module.split(".")[0])
    assert mods <= {"__future__", "argparse", "contextlib", "hashlib", "json", "math", "os", "pathlib", "re",
                    "shlex", "statistics", "sys", "time", "learn"}


def test_the_constants_hold_against_the_code_they_mirror():
    from learn import board as B
    from learn import loudness_step as L
    from learn import product_path as PPa
    from learn import pretrain_set as PS

    assert S.AMPS == PPa.AMPS
    assert S.LIVE_FILES == {"stock_dis": B.MODEL_DATA["stock_dis"], "s_table": B.MODEL_DATA["s_table"]}
    assert S.GAIN_STEP_DB == L.STEP_DB
    assert (S.SECTION_S, S.LEAD_S) == (PS.SEC_S, PS.TRIM_S)
    assert S.ANYMAC_SONGS["clean"] in PP.PARITY_TAGS and S.ANYMAC_SONGS["crunch"] in PC.ORDER
    assert S.SEALED_ROOTS == ("product-parity", "product-parity-crunch")
    assert len(S.song_list()) == 26 and len({t for t, _, _ in S.song_list()}) == 26
    assert (S.WITHIN_LN, S.SONG_LN) == (0.05, 0.10)
    assert S.TIE_SET in S.SETS and S.LIVE not in S.SETS


def test_the_names_are_new():
    """Grepped free before use: no other module, test or doc names brd-open, brdo-1, SDS-, SDL-, open-m, open-r."""
    hits = []
    for d in ("learn", "scripts", "tests"):
        for p in (REPO / d).rglob("*.py"):
            if p.name in ("product_stock.py", "test_product_stock.py"):
                continue
            text = p.read_text(errors="ignore")
            if any(w in text for w in ("brd-open", "brdo-1", "SDS-", "SDL-", "phase_product_stock")):
                hits.append(str(p.relative_to(REPO)))
    assert not hits


# --- SDS: the outcome table --------------------------------------------------------------------------------------------------

def P(above=False, inside=False, below=False):
    return {"above": above, "inside": inside, "below": below}


def test_every_sds_state_hits_one_known_cell_and_every_cell_is_hit():
    assert S.sds_table_problems() == []
    assert S.SDS_CODES == ("SDS-stopped", "SDS-unfit", "SDS-same", "SDS-worse", "SDS-level", "SDS-better", "SDS-open")


def test_each_sds_cell_first_match_wins():
    assert S.sds_code(True, True, 0, True, P(above=True), P(above=True)) == "SDS-stopped"
    assert S.sds_code(False, True, 0, True, P(), P()) == "SDS-unfit"
    assert S.sds_code(False, False, 0, True, P(above=True), P(above=True)) == "SDS-same"
    assert S.sds_code(False, False, 3, False, P(above=True), P()) == "SDS-worse"
    assert S.sds_code(False, False, 3, False, P(inside=True), P()) == "SDS-level"
    assert S.sds_code(False, False, 3, False, P(below=True), P()) == "SDS-better"
    assert S.sds_code(False, False, 3, False, P(), P()) == "SDS-open"
    # binding fix 1: no amp changed but a song searched (B3 failed) reads its intervals, never SDS-same
    assert S.sds_code(False, False, 0, False, P(above=True), P()) == "SDS-worse"
    assert S.sds_code(False, False, 0, False, P(inside=True), P()) == "SDS-level"
    assert S.sds_code(False, False, 0, False, P(), P()) == "SDS-open"
    assert all(not (g and c) for _, _, c, g, _, _ in S.sds_states())
    assert any(c == 0 and not g for _, _, c, g, _, _ in S.sds_states())
    # inside and below: level first (an interval inside +-0.05 is not readable by the score)
    assert S.sds_code(False, False, 3, False, P(inside=True, below=True), P()) == "SDS-level"


def test_b1_the_changed_amp_interval_wholly_above_zero_reads_worse_before_level_and_open():
    assert S.sds_code(False, False, 3, False, P(inside=True), P(above=True)) == "SDS-worse"
    assert S.sds_code(False, False, 3, False, P(), P(above=True)) == "SDS-worse"
    assert S.sds_code(False, False, 3, False, P(below=True), P(above=True)) == "SDS-worse"
    assert not S.db_adopt_allowed(P(), P(above=True)) and not S.db_adopt_allowed(P(above=True), P())
    assert S.db_adopt_allowed(P(), P())


def test_b2_level_reads_not_readable_never_equal():
    line = S.sds_line("SDS-level", {"beyond_plus": 1, "beyond_minus": 2, "mean": 0.01}, 9, 26)
    assert line.startswith("not readable by the score on 26 songs") and "not shown worse" in line
    assert "9 changed amp" in line and "equal" not in line
    level = next(c for c in S.SDS_TABLE if c["code"] == "SDS-level")
    assert "not readable by the score" in level["then"] and "never 'equal'" in level["then"]
    assert "passes" in S.sds_line("SDS-better", {"mean": -0.12}, 3, 26)
    assert "does not pass" in S.sds_line("SDS-better", {"mean": -0.06}, 3, 26)


def test_the_interval_and_where_it_lies():
    r = S.interval([0.0, 0.0, 0.0], tq)
    assert r["mean"] == 0 and r["lo90"] == r["hi90"] == 0 and S.place(r) == P(inside=True)
    one = S.interval([0.2], tq)
    assert one["lo90"] == -math.inf and S.place(one) == P()
    assert S.interval([], tq)["mean"] is None and S.place(S.interval([], tq)) == P()
    up = S.interval([0.3, 0.31, 0.29, 0.30], tq)
    assert S.place(up)["above"] and up["beyond_plus"] == 4 and up["beyond_minus"] == 0
    assert S.interval([float("nan")], tq)["mean"] is None
    c = S.cluster_interval({"a": 0.1, "b": 0.3, "c": -0.2}, {"a": "s1", "b": "s1"}, tq)
    assert c["clusters"] == 2 and abs(c["mean"] - (0.2 - 0.2) / 2) < 1e-12


# --- SDL and the next step -----------------------------------------------------------------------------------------------------

def test_every_sdl_cell_is_coded_and_hit():
    assert S.sdl_table_problems() == []
    assert S.SDL_CODES == ("SDL-stopped", "SDL-worse", "SDL-ok")


def test_sdl_reads_the_paired_median_gap_and_its_beside_rows():
    rows = {"a": {"old": -20.0, "new": -21.5, "s_old": -20.0, "s_new": -20.0, "peak_old": -1.0, "peak_new": 0.5,
                  "clamp_old": False, "clamp_new": True},
            "b": {"old": -19.0, "new": -18.0, "s_old": -20.0, "s_new": -20.5, "peak_old": -3.0, "peak_new": -2.0,
                  "clamp_old": False, "clamp_new": False},
            "c": {"old": -20.0, "new": -20.0, "s_old": -20.0, "s_new": -20.0, "peak_old": -3.0, "peak_new": -3.0,
                  "clamp_old": True, "clamp_new": True}}
    r = S.sdl_rows(rows)
    # gaps old 0, 1, 0; new 1.5, 2.5, 0; deltas 1.5, 1.5, 0 -> median 1.5 > 1
    assert r["code"] == "SDL-worse" and r["median_delta_db"] == 1.5
    assert r["beside"]["within_1_db"] == {"old": 3, "new": 1} and r["beside"]["within_2_db"] == {"old": 3, "new": 2}
    assert r["beside"]["clamped"] == {"old": 1, "new": 2} and r["beside"]["over_0_dbfs"] == {"old": 0, "new": 1}
    rows["a"]["new"] = -20.5
    assert S.sdl_rows(rows)["code"] == "SDL-ok"
    rows["b"]["s_new"] = None
    assert S.sdl_rows(rows)["code"] == "SDL-stopped" and S.sdl_rows(rows)["missing"] == ["b"]


def test_b7_sdl_holds_every_adopting_path():
    for sds in S.ADOPTING:
        assert "D-e" in S.next_step(sds, "SDL-worse", True)
        assert "D-e" not in S.next_step(sds, "SDL-ok", True) and "adopt at S5" in S.next_step(sds, "SDL-ok", True)
    assert "D-e" in S.next_step("SDS-open", "SDL-worse", True) and "D-b" in S.next_step("SDS-open", "SDL-ok", True)
    assert "not allowed" in S.next_step("SDS-open", "SDL-ok", False)
    assert "D-c" in S.next_step("SDS-worse", "SDL-ok", True)
    assert S.next_step("SDS-stopped", "SDL-ok", True).startswith("fix")
    assert {d["id"] for d in S.USER_DECISIONS} == {"D-a", "D-b", "D-c", "D-d", "D-e"}


# --- the set, the answers, the kinds, B3 -------------------------------------------------------------------------------------

def test_the_choice_rule():
    assert S.choose_set({"open-m": 8, "open-r": 11}) == "open-m"
    assert S.choose_set({"open-m": 9, "open-r": 9}) == "open-r"
    assert S.choose_set({"open-m": 8, "open-r": 11}, unfit=["open-m"]) == "open-r"
    assert S.choose_set({"open-m": 8}, unfit=["open-m"]) is None


def pre(amp, gain, short=0.0):
    return {"amp": amp, "output_gain": {"to": gain, "shortfall": short}}


def test_an_answer_row():
    r = S.answer_row(pre("ac20", 16.8), pre("pr12", 18.0, 1.0), {"route": "rebuild", "reason": None})
    assert r["changed"] and r["delta_db"] == 1.2 and r["clamp_new"] and not r["clamp_old"]
    assert r["route_old"] == "rebuild"


def test_the_kinds():
    def row(changed, route, reason=None):
        return {"changed": changed, "route_old": route, "reason_old": reason}
    assert S.kind_of(row(False, "rebuild"), True, True) == "gain"
    assert S.kind_of(row(False, "rebuild"), False, True) == "search"       # B3 (a) failed: every same-amp song
    assert S.kind_of(row(False, "rebuild"), True, False) == "search"       # B3 (b) failed for the song
    assert S.kind_of(row(True, "rebuild"), True, True) == "search"
    assert S.kind_of(row(False, "model", "carrier"), False, False) == "gain"   # a fallback: no search in it
    assert S.kind_of(row(True, "model", "carrier"), True, True) == "model"
    assert S.kind_of(row(True, "model", "rebuild"), True, True) == "model"
    assert S.kind_of(row(True, "model", "start_score"), True, True) == "search"   # its reason depends on the start
    assert S.kind_of(row(False, "model", "start_forms"), True, True) == "search"


def test_b3a_picks_the_largest_gain_changes_a_class():
    rows = {"a": {"route_old": "rebuild", "changed": False, "delta_db": 0.2},
            "b": {"route_old": "rebuild", "changed": False, "delta_db": -1.5},
            "c": {"route_old": "rebuild", "changed": True, "delta_db": 3.0},
            "d": {"route_old": "model", "changed": False, "delta_db": 4.0},
            "e": {"route_old": "rebuild", "changed": False, "delta_db": 0.2},
            "f": {"route_old": "rebuild", "changed": False, "delta_db": 0.7}}
    cls = {"a": "clean", "b": "clean", "c": "clean", "d": "clean", "e": "clean", "f": "crunch"}
    assert S.b3a_pick(rows, cls) == {"clean": ["b", "a"], "crunch": ["f"]}


def test_b3a_tolerances():
    def r(v1=4.0, a1=3.0, b1=3.0, pc=-2.0, pt=-3.0):
        return {"carrier": {"old": {"value": 4.0, "peak": -3.0}, "new": {"value": v1, "peak": pc}},
                "true": {"old": {"j0": {"A": 3.0, "B": 3.0}, "peak": -4.0}, "new": {"j0": {"A": a1, "B": b1},
                                                                                     "peak": pt}}}
    assert S.b3a_ok_row(r(), 1.0) == []
    assert S.b3a_ok_row(r(v1=4.01), 1.0) == ["carrier J0"]
    assert S.b3a_ok_row(r(b1=3.0 * (1 + 2e-3)), 1.0) == ["true-DI J0 B"]
    assert S.b3a_ok_row(r(pc=-1.8), 1.0) == ["carrier peak"]
    assert S.b3a_ok_row(r(pt=None), 1.0) == ["true peak"]


def search_rec(start_peak, peaks):
    trials = [{"value": 4.0, "peak_dbfs": start_peak}] + [{"value": 3.9, "peak_dbfs": p} for p in peaks]
    from learn import full_controls_c2 as C2

    return {"step1": {"trials": trials, "bound": C2.peak_bound(start_peak)},
            "step2": {"trace": [{"stage": "A", "value": 3.8, "peak_dbfs": peaks[0]}]},
            "final_fresh": {"value": 3.7, "peak_dbfs": peaks[-1]}}


def test_b3b_the_peak_check_over_every_evaluation():
    rec = search_rec(-10.0, [-12.0, -50.0, -8.0])
    assert S.peak_check(rec, 3.0)["ok"]
    got = S.peak_check(rec, -10.0)               # start -20 (bound -57); -50 - 10 = -60 falls under it
    assert not got["ok"] and got["changed"] == [("step1", 2)] and got["bound_old"] == got["bound_new"] == -57.0
    bad = search_rec(-10.0, [-12.0])
    bad["step1"]["bound"] = -40.0
    assert not S.peak_check(bad, 0.0)["ok"]
    assert not S.peak_check({"step1": {"trials": []}}, 0.0)["ok"]


def test_n3_and_the_true_amp_rows_are_beside():
    a = S.ampfit_screen({"x": {"value_old": 3.0, "value_new": 2.5, "j0_old": 4.0, "j0_new": 3.0},
                         "y": {"value_old": 3.0, "value_new": 3.5, "j0_old": 4.0, "j0_new": 3.0},
                         "z": {"value_old": None, "value_new": 3.5, "j0_old": 4.0, "j0_new": 3.0}})
    assert a["n"] == 2 and a["agree"] == 1 and "beside only" in a["note"]
    t = S.true_amp_rows({"a": "ac20", "b": "pr12"}, {"a": "ac20", "b": "ac20"}, {"a": "pr12", "b": "pr12"})
    assert t == {"n": 2, "old": 1, "new": 1}


# --- the candidate cut --------------------------------------------------------------------------------------------------------

def test_the_windows():
    assert S.windows(10.0) == []
    assert S.windows(10.25) == [0.25]
    assert S.windows(11.3) == [0.25, 0.75, 1.25]


def feats(m, v=0.9, o=3.0):
    return {"median": m, "p10": m - 2, "p90": m + 2, "voiced": v, "onset_rate": o}


def test_the_assignment_is_greedy_on_distinct_files():
    targets = {"clean/0": feats(47), "clean/1": feats(70)}
    cands = [{"file": "f1", "start": 0.25, **feats(47.2)}, {"file": "f1", "start": 5.25, **feats(70.1)},
             {"file": "f2", "start": 0.25, **feats(69.0)}]
    got = S.assign(targets, cands)
    assert got["clean/1"]["file"] == "f1" and got["clean/1"]["start"] == 5.25      # 0.1 first
    assert got["clean/0"]["file"] == "f2"                                          # f1 is used
    assert len({g["file"] for g in got.values()}) == 2
    asked = []

    def ok(c):
        asked.append((c["file"], c["start"]))
        return c["start"] != 5.25
    got = S.assign(targets, cands, ok)                     # f1@5.25 refused: clean/1 takes f2, clean/0 f1@0.25
    assert got["clean/1"]["file"] == "f2" and got["clean/0"] == {**cands[0], "distance": got["clean/0"]["distance"]}
    assert len(asked) == len(set(asked))


def stock_entry(cls, j, di=None):
    return {"unit": f"x/{cls}/{j}", "di": di or f"d{cls}{j}", "cls": cls, "di_path": f"/p/{cls}{j}", "start_s": 0.25}


def a_stock():
    return {c: [stock_entry(c, 0), stock_entry(c, 1)] for c in S.CLASSES}


def test_the_stock_block_and_the_check_rows():
    assert S.stock_problems(a_stock()) == []
    bad = a_stock()
    bad["crunch"][1]["di"] = "dclean0"
    assert S.stock_problems(bad)
    assert S.stock_problems({"clean": []})
    ok = {"licence_ok": True, "held_ok": True, "hum_ok": True, "dropped": False, "active": 0.9, "clip_flagged": False,
          "length_ok": True, "measure_balance_off_db": {"mean": 3.3, "max": 11.2}, "b8_ref_db": 3.5,
          "measure_clip_share": 0.4, "measure_clip_ref": 0.31, "dual_mono": None, "channel": None}
    assert S.checks_problems(ok) == []
    for k, v, want in (("licence_ok", False, "licence"), ("hum_ok", False, "hum list"), ("held_ok", False, "held out"),
                       ("dropped", True, "the user's drop"), ("active", 0.7, "activity"),
                       ("clip_flagged", True, "clipping"), ("length_ok", False, "length"),
                       ("measure_balance_off_db", {"mean": 3.6, "max": 5.0}, "B8 measured balance"),
                       ("b8_ref_db", None, "B8 measured balance")):
        assert S.checks_problems({**ok, k: v}) == [want]
    # binding fix 2: the bin share is beside only (0.4 over the 0.31 reference passes)
    assert S.checks_problems({**ok, "measure_clip_share": 0.9}) == []
    assert S.checks_problems({**ok, "dual_mono": False}) == ["B8 stereo: not dual-mono and no channel declared"]
    assert S.checks_problems({**ok, "dual_mono": False, "channel": 0}) == []
    assert S.checks_problems({**ok, "dual_mono": True, "channel": 0}) == ["B8 stereo: dual-mono but cut from one channel"]


def test_dual_mono():
    np = pytest.importorskip("numpy")
    x = np.sin(np.arange(4800) / 7.0)
    assert S.dual_mono(np.stack([x, x])) and S.dual_mono(x[None, :])
    assert not S.dual_mono(np.stack([x, 0.5 * x]))
    assert not S.dual_mono(np.stack([x, np.cos(np.arange(4800) / 3.0)]))


# --- B4, B5, B6 -------------------------------------------------------------------------------------------------------------

def test_b4_stock_records_refuse_a_change_and_mixed_stock():
    a = {"model_data": {"s_table": "1", "stock_dis": "2"}, "stock_audio": {"clean": ["x", "y"]}}
    assert S.stock_refusal(a, json.loads(json.dumps(a))) is None
    b = json.loads(json.dumps(a))
    b["model_data"]["stock_dis"] = "3"
    assert "model_data.stock_dis" in S.stock_refusal(a, b)
    c = json.loads(json.dumps(a))
    c["stock_audio"]["clean"][0] = "z"
    assert "stock_audio.clean" in S.stock_refusal(a, c)
    assert S.stock_refusal(None, a)
    assert S.mixed_stock_refusal({"s1": a, "s2": json.loads(json.dumps(a))}) is None
    assert "2 stocks" in S.mixed_stock_refusal({"s1": a, "s2": b})
    assert "without a stock record" in S.mixed_stock_refusal({"s1": a, "s2": None})
    # a declared base: every record must equal it
    assert S.mixed_stock_refusal({"s1": a, "s2": json.loads(json.dumps(a))}, declared=a) is None
    assert "declared base" in S.mixed_stock_refusal({"s1": b}, declared=a)


def test_b4_the_old_stock_record_for_reused_sealed_presets(tmp_path):
    """The delay page's 28 reused 0.7.133 presets: product-stock plan.json's `stock` as each song's record and as the
    declared base, which `mixed_stock_refusal` accepts; a song on another stock is refused. The record is read only
    from the sealed plan.json (KEY_SETS' plan_sha256: the S0 re-check's carry-forward)."""
    with pytest.raises(SystemExit):
        S.old_stock_record(tmp_path, {})
    rec = {"model_data": {"s_table": "1", "stock_dis": "2"}, "stock_audio": {"clean": ["x", "y"]}}
    S.save_once(S.plan_path(tmp_path), {"stock": rec, "order": []}, tmp_path)
    with pytest.raises(SystemExit, match="no phase_product_stock_sets plan_sha256"):
        S.old_stock_record(tmp_path, {})
    with pytest.raises(SystemExit, match="is not phase_product_stock_sets'"):
        S.old_stock_record(tmp_path, {S.KEY_SETS: {"plan_sha256": "0" * 64}})
    entry = {S.KEY_SETS: {"plan_sha256": S.file_sha(S.plan_path(tmp_path))}}
    assert S.old_stock_record(tmp_path, entry) == rec
    recs = S.reused_records([f"t{i}" for i in range(28)], tmp_path, entry)
    assert len(recs) == 28 and S.mixed_stock_refusal(recs, declared=S.old_stock_record(tmp_path, entry)) is None
    other = json.loads(json.dumps(rec))
    other["model_data"]["stock_dis"] = "open-m"
    assert S.mixed_stock_refusal({**recs, "fresh": other}, declared=rec)


def test_b4_the_live_check_reads_the_process_table_and_the_markers():
    ps = [(10, "/v/bin/python -m learn.product_path render /w/x"), (11, "/v/bin/python scripts/model_preset.py --song"),
          (12, "/v/bin/python -m learn.board_fx_run page"), (13, "/v/bin/python -m learn.product_stock outcome"),
          (14, "vim notes"), (15, "/v/bin/python -m learn.product_trace_run u3"), (16, "zsh"),
          (17, "/v/bin/python -m learn.product_stock search --shard 0/3")]
    got = S.live_from_ps(ps, own={13})
    assert [p for p, _ in got] == [10, 11, 12, 15, 17]
    mk = [{"pid": 16, "name": "delay page", "ended": None}, {"pid": 14, "name": "old", "ended": "2026-12-09"},
          {"pid": 99, "name": "gone", "ended": None}]
    assert [p for p, _ in S.live_from_ps([(16, "zsh"), (14, "vim")], markers=mk)] == [16]
    assert S.live_refusal([(16, "zsh")]) is None and "S5 waits" in S.live_refusal(ps)


def test_b4_the_live_check_catches_any_mac_u3_and_every_product_runner():
    ps = [(20, "/v/bin/python -m learn.product_parity_anymac run --song x"),
          (21, "/v/bin/python -m learn.product_parity_crunch cards"), (22, "/v/bin/python -m learn.product_trace hook"),
          (23, "/v/bin/python -m learn.product_whatever_next go"), (24, "/v/bin/python -m learn.board_delay_run page"),
          (25, "/v/bin/python -m learn.product_stock live-check"), (26, "/v/bin/python -m learn.product_stock tables")]
    assert [p for p, _ in S.live_from_ps(ps)] == [20, 21, 22, 23, 24]


def test_b4_a_run_marker_is_rewritten_never_deleted(tmp_path):
    with S.run_marker("test run", tmp_path) as p:
        m = json.loads(p.read_text())
        assert m["pid"] == os.getpid() and m["ended"] is None
        assert S.live_from_ps([(os.getpid(), "pytest")], markers=S.markers(tmp_path))
    assert p.exists() and json.loads(p.read_text())["ended"]
    assert S.live_from_ps([(os.getpid(), "pytest")], markers=S.markers(tmp_path)) == []


def test_b5_writes_go_only_under_product_stock(tmp_path):
    assert S.write_refusal(tmp_path / "product-stock" / "x.json", tmp_path) is None
    assert S.write_refusal(tmp_path / "learn" / "trusted-data" / "pipeline-fix" / "a1" / "plan.json", tmp_path)
    assert S.write_refusal(tmp_path / "product-parity" / "work" / "t" / "route.json", tmp_path)
    with pytest.raises(SystemExit):
        S.save_once(tmp_path / "product-parity-crunch" / "work" / "t" / "x.json", {}, tmp_path)
    S.save_once(tmp_path / "product-stock" / "a.json", {"a": 1}, tmp_path)
    with pytest.raises(SystemExit):
        S.save_once(tmp_path / "product-stock" / "a.json", {"a": 2}, tmp_path)


def test_b5_the_manifest_of_the_sealed_folders(tmp_path):
    for r in S.SEALED_ROOTS:
        (tmp_path / r / "work" / "t").mkdir(parents=True)
        (tmp_path / r / "work" / "t" / "route.json").write_text("{}")
    before = S.manifest_now(tmp_path)
    assert len(before["files"]) == 2 and S.manifest_refusal(before, S.manifest_now(tmp_path)) is None
    (tmp_path / "product-parity" / "work" / "t" / "route.json").write_text("{\"x\": 1}")
    assert "B5" in S.manifest_refusal(before, S.manifest_now(tmp_path))
    assert S.manifest_refusal(None, before)


def test_b6_the_new_plan_equals_the_old_but_its_stock():
    old = {"phase": "phase_a1", "stock": a_stock(), "units": [{"u": 1}], "time": "t"}
    new_stock = {c: [stock_entry(c, j, f"open-m/{c}{j}") for j in (0, 1)] for c in S.CLASSES}
    new = S.adopted_plan(old, new_stock)
    assert S.plan_equality_problems(old, new) == [] and new["units"] == old["units"] and new["stock"] == new_stock
    assert S.plan_equality_problems(old, {**new, "units": []}) == ["units changed"]
    assert S.plan_equality_problems(old, {k: v for k, v in new.items() if k != "time"})
    tab = {"table": {a: {c: [-10.0, -11.0] for c in S.CLASSES} for a in S.AMPS},
           "stock": {c: [s["di"] for s in new_stock[c]] for c in S.CLASSES}}
    assert S.table_names_problems(tab, new) == []
    tab["stock"]["crunch"] = tab["stock"]["crunch"][::-1]
    assert S.table_names_problems(tab, new)


def test_b6_the_restore_line_brings_the_old_files_back_and_keeps_the_new(tmp_path):
    pf = tmp_path / "pf"
    for rel, body in (("a1/plan.json", "old plan"), ("ls/s-table.json", "old table")):
        (pf / rel).parent.mkdir(parents=True, exist_ok=True)
        (pf / rel).write_text(body)
    for live, aside in S.adoption_moves("open-m"):             # S5's moves, simulated
        os.rename(pf / live, pf / aside)
        (pf / live).write_text("new " + live)
    line = S.restore_line("open-m")
    assert "/Users/" not in line and "ndsp-presets" not in line and "rm " not in line
    subprocess.run(["sh", "-c", line], env={**os.environ, "PF": str(pf)}, check=True)
    assert (pf / "a1/plan.json").read_text() == "old plan" and (pf / "ls/s-table.json").read_text() == "old table"
    assert (pf / "a1/plan.open-m.json").read_text() == "new a1/plan.json"
    assert not (pf / "a1/plan.cambridge.json").exists()


def test_b6_the_restore_line_stops_before_overwriting(tmp_path):
    """A target that already exists (`mv -n` alone would skip it with exit 0) stops the chain non-zero, with every
    file where it was."""
    pf = tmp_path / "pf"
    for rel, body in (("a1/plan.json", "old plan"), ("ls/s-table.json", "old table")):
        (pf / rel).parent.mkdir(parents=True, exist_ok=True)
        (pf / rel).write_text(body)
    for live, aside in S.adoption_moves("open-m"):
        os.rename(pf / live, pf / aside)
        (pf / live).write_text("new " + live)
    (pf / "a1/plan.open-m.json").write_text("an earlier set file")
    before = {q.relative_to(pf).as_posix(): q.read_text() for q in pf.rglob("*.json")}
    r = subprocess.run(["sh", "-c", S.restore_line("open-m")], env={**os.environ, "PF": str(pf)})
    assert r.returncode != 0
    assert {q.relative_to(pf).as_posix(): q.read_text() for q in pf.rglob("*.json")} == before
    (pf / "a1/plan.open-m.json").unlink()                       # a test file in tmp_path
    for gone in ("a1/plan.cambridge.json", "ls/s-table.cambridge.json"):    # either Cambridge copy missing
        os.rename(pf / gone, pf / (gone + ".elsewhere"))
        before = {q.relative_to(pf).as_posix(): q.read_text() for q in pf.rglob("*.json*")}
        r = subprocess.run(["sh", "-c", S.restore_line("open-m")], env={**os.environ, "PF": str(pf)})
        assert r.returncode != 0
        after = {q.relative_to(pf).as_posix(): q.read_text() for q in pf.rglob("*.json*")}
        assert after == before                                  # every check runs first: nothing moved, no half-restore
        os.rename(pf / (gone + ".elsewhere"), pf / gone)


def test_b6_the_restore_checks_run_before_every_move():
    """The S0 re-check's carry-forward: the four sources must exist and the two `.<set>` targets must not, all checked
    before the first move; the live targets are freed by the move just before them, so they are checked as that
    move's source."""
    moves = S.restore_moves("open-r")
    assert moves == [("a1/plan.json", "a1/plan.open-r.json"), ("a1/plan.cambridge.json", "a1/plan.json"),
                     ("ls/s-table.json", "ls/s-table.open-r.json"), ("ls/s-table.cambridge.json", "ls/s-table.json")]
    checks = S.restore_checks(moves)
    assert sorted(checks) == sorted([("a1/plan.json", True), ("a1/plan.open-r.json", False),
                                     ("a1/plan.cambridge.json", True), ("ls/s-table.json", True),
                                     ("ls/s-table.open-r.json", False), ("ls/s-table.cambridge.json", True)])
    line = S.restore_line("open-r")
    first_mv = line.index("mv -n")
    assert all(line.index(("[ -e " if must else "[ ! -e ") + p + " ]") < first_mv for p, must in checks)


# --- the pick, the controls, the answers -------------------------------------------------------------------------------------

def test_the_pick_equals_product_path_cmd_pick(tmp_path, monkeypatch):
    """`pick_body` on stubbed features is `product_path.cmd_pick`'s preset.json, every field but the time."""
    np = pytest.importorskip("numpy")
    from learn import direct_stems as DS
    from learn import pipeline_fix as P
    from learn import product_path as PPa

    d = tmp_path / "w"
    d.mkdir()
    st = {"parameters/outputGain": "3.0", "amp/x": "0.5"}
    ans = {"cls": "crunch", "stem_feat": [1.0, 0.0, 0.5], "answers": {a: {"select": i, "settings": dict(st)}
                                                                     for i, a in enumerate(PPa.AMPS)}}
    rec = {"stock": ["d0", "d1"], "lufs": {a: [-12.0 - i, -13.0 + i] for i, a in enumerate(PPa.AMPS)}}
    z = {}
    for i, a in enumerate(PPa.AMPS):
        for j in range(2):
            z[f"{a}_{j}"] = np.full((4, 4), 50 + 10 * i + j, np.float32)
            z[f"{a}_{j}_lufs"] = np.array([-14.0], np.float32)
    np.savez(d / "renders.npz", **z)
    (d / "answers.json").write_text(json.dumps(ans))
    (d / "renders.json").write_text(json.dumps(rec))
    table = {a: {"crunch": [-9.0, -9.5], "clean": [-10.0, -10.5]} for a in PPa.AMPS}
    (tmp_path / "ls").mkdir()
    (tmp_path / "ls" / "s-table.json").write_text(json.dumps({"table": table}))
    monkeypatch.setattr(P, "out_dir", lambda root=None: tmp_path)
    monkeypatch.setattr(PPa, "_adopted", lambda: (["net"], None, None))
    monkeypatch.setattr(DS, "model_input", lambda a, b, la, lb, half, amp, cls, kind: [float(np.mean(a))])
    monkeypatch.setattr(PPa, "_feats", lambda nets, x: [x / 100.0, 1.0 - x / 100.0, 0.3])
    PPa.cmd_pick(type("A", (), {"dir": str(d)}))
    sealed = json.loads((d / "preset.json").read_text())
    got = S.pick_folder(d, table, ["net"])
    assert S.preset_diff(got, sealed) == []
    assert S.preset_diff({**got, "amp": "x"}, sealed) == ["amp"]


def test_the_controls():
    plan = {"order": [f"t{i}" for i in range(26)]}
    live = {"table": {a: {c: [-10.0, -11.0] for c in S.CLASSES} for a in S.AMPS}, "stock": {"clean": ["a", "b"]}}
    run = json.loads(json.dumps(live))
    run["table"]["pr12"]["clean"][0] += 0.04
    picks = {t: (pre("ac20", 16.8), pre("ac20", 16.9)) for t in S.ANYMAC_SONGS.values()}
    rp = {"equal": 26, "of": 26}
    assert S.control_doc(plan, live, run, picks, rp)["ok"]
    run["table"]["pr12"]["clean"][0] += 0.02
    assert not S.control_doc(plan, live, run, picks, rp)["ok"]
    run["table"]["pr12"]["clean"][0] -= 0.02
    assert not S.control_doc(plan, live, run, {**picks, "x": (pre("ac20", 16.8), pre("pr12", 16.8))}, rp)["ok"]
    assert not S.control_doc(plan, live, run, {t: (pre("ac20", 16.8), pre("ac20", 17.0)) for t in picks}, rp)["ok"]
    assert not S.control_doc(plan, live, run, picks, {"equal": 25, "of": 26})["ok"]
    assert not S.control_doc(plan, live, None, picks, rp)["ok"]
    assert S.control_doc(plan, live, run, picks, None)["code"] == "SDS-stopped"


def test_the_answers_choose_the_set():
    plan = {"order": ["a", "b"]}
    route = {"route": "rebuild", "reason": None}
    per = {"open-m": {"a": (pre("ac20", 10.0), pre("pr12", 11.0), route), "b": (pre("ac20", 10.0), pre("ac20", 9.0),
                                                                                 route)},
           "open-r": {"a": (pre("ac20", 10.0), pre("ac20", 10.0), route), "b": (pre("ac20", 10.0), pre("sw50r", 10.0),
                                                                                 route)}}
    doc = S.answers_doc(plan, {"sets": {"open-m": {}, "open-r": {}}}, per)
    assert doc["changes"] == {"open-m": 1, "open-r": 1} and doc["chosen"] == "open-r"
    doc = S.answers_doc(plan, {"sets": {"open-m": {}, "open-r": {"unfit": True}}}, per)
    assert doc["chosen"] == "open-m" and doc["unfit"] == ["open-r"]
    assert doc["gain_moves"]["open-m"] == {"median_abs_db": 1.0, "over_1_db": 0}


# --- the outcome ------------------------------------------------------------------------------------------------------------

def outcome_case(ln_changed=0.01, control_off=False, gain=True):
    order = ["a", "b", "c", "d"]
    plan = {"order": order, "songs": {t: {"cls": "clean" if t in "ab" else "crunch", "session": f"s{t}"}
                                      for t in order},
            "known_j0": {"clean": {"sha-a": 3.0}, "crunch": {}}}
    rows = {t: {"changed": t in "cd", "route_old": "rebuild", "reason_old": None, "gain_old": 10.0,
                "gain_new": 10.5, "clamp_old": False, "clamp_new": False, "amp_old": "ac20",
                "amp_new": "pr12" if t in "cd" else "ac20"} for t in order}
    kinds = {t: ("search" if t in "cd" else ("gain" if gain else "search")) for t in order}

    def c(j0b, lufs, sha="x"):
        return {"j0": {"A": j0b, "B": j0b}, "lufs": lufs, "peak": -3.0, "renders": 2, "preset_sha256": sha}
    cards = {t: {"old": c(3.0, -20.0, "sha-a" if t == "a" else "x"), "s_old": c(1.0, -20.0)} for t in order}
    if control_off:
        cards["a"]["old"]["j0"]["B"] = 3.1
    for t in "cd":
        cards[t]["new"] = c(3.0 * math.exp(ln_changed - (0.018 if t == "d" else 0)), -20.5)
        cards[t]["s_new"] = c(1.0, -20.0)
    if not gain:
        for t in "ab":
            cards[t]["new"] = c(3.0, -19.5)
    return plan, {"rows": {"open-m": rows}}, kinds, cards


def body(plan, answers, kinds, cards, **kw):
    a = dict(b3a={"ok": True, "picked": {}}, b3b={"failed": []}, ampfit={}, truth_amp={}, manifest_why=None,
             stock_why=None, searched={"c", "d"} if all(k == "gain" for t, k in kinds.items() if t in "ab") else
             set(kinds))
    a.update(kw)
    return S.outcome_body(plan, answers, "open-m", kinds, cards, a["b3a"], a["b3b"], a["ampfit"], a["truth_amp"],
                          a["manifest_why"], a["stock_why"], a["searched"], tq)


def test_the_outcome_reads_level_with_gain_songs_at_zero():
    out = body(*outcome_case(0.01))
    assert out["code"] == "SDS-level" and out["ln_B"]["a"] == 0.0 and out["changed"] == ["c", "d"]
    assert out["control"]["songs"] == 1 and out["control"]["off"] == []
    assert out["loudness"]["a"]["new"] == -19.5 and out["loudness"]["a"]["peak_new"] == -2.5   # old + the gain change
    assert out["loudness"]["c"]["s_new"] == -20.0 and out["sdl"] in S.SDL_CODES
    assert out["by_class"]["clean"]["pooled"]["n"] == 2 and out["by_session"]["clusters"] == 4
    assert "not readable by the score" in out["line"]


def test_the_outcome_reads_worse_on_the_changed_songs_alone():
    out = body(*outcome_case(0.2))
    assert out["changed_read"]["lo90"] > 0 and out["code"] == "SDS-worse" and not out["db_adopt_allowed"]


def test_the_outcome_stops_on_the_card_path_control_the_manifest_and_the_stock():
    assert body(*outcome_case(0.01, control_off=True))["code"] == "SDS-stopped"
    assert body(*outcome_case(0.01), manifest_why="changed")["code"] == "SDS-stopped"
    assert body(*outcome_case(0.01), stock_why="changed")["code"] == "SDS-stopped"
    plan, ans, kinds, cards = outcome_case(0.01)
    del cards["c"]["new"]
    assert body(plan, ans, kinds, cards)["code"] == "SDS-stopped"
    plan, ans, kinds, cards = outcome_case(0.01)
    assert body(plan, ans, kinds, cards, searched={"c"})["code"] == "SDS-stopped"     # d not searched


def test_the_outcome_stops_without_the_control_card(monkeypatch):
    plan, ans, kinds, cards = outcome_case(0.01)
    monkeypatch.setattr(S, "CONTROL_SONGS", ("c",))
    assert body(plan, ans, kinds, cards)["code"] == "SDS-stopped"
    cards["c"]["ctl"] = {**cards["a"]["old"], "preset_sha256": "sha-c"}
    plan["known_j0"]["crunch"] = {"sha-c": 3.0}
    out = body(plan, ans, kinds, cards)
    assert out["code"] == "SDS-level" and out["control"]["songs"] == 2


def test_the_outcome_reads_same_only_when_nothing_was_searched():
    """Binding fix 1: no amp changed, but B3 failed so two songs were searched: their intervals are read."""
    plan, ans, kinds, cards = outcome_case(0.2)
    for r in ans["rows"]["open-m"].values():
        r["changed"], r["amp_new"] = False, r["amp_old"]
    out = body(plan, ans, kinds, cards, searched={"c", "d"})
    assert out["changed"] == [] and out["code"] != "SDS-same" and out["code"] == "SDS-open"
    assert body(plan, ans, kinds, cards, searched={"c", "d"})["pooled"]["mean"] > 0
    gain = {t: "gain" for t in kinds}
    for t in "cd":
        del cards[t]["new"]
    assert body(plan, ans, gain, cards, searched=set())["code"] == "SDS-same"


def test_the_outcome_with_every_song_searched():
    out = body(*outcome_case(0.01, gain=False))
    assert out["ln_B"]["a"] == 0.0 and out["loudness"]["a"]["new"] == -19.5


# --- the render plumbing ---------------------------------------------------------------------------------------------------

def test_a1_dir_is_pointed_at_the_set_in_process_and_restored(tmp_path):
    from learn import amp_di_compare as A1

    real = A1.a1_dir
    with S.a1_at("open-m", tmp_path):
        assert A1.a1_dir() == tmp_path / "product-stock" / "sets" / "open-m"
    assert A1.a1_dir is real
    with S.a1_at(S.LIVE, tmp_path):
        assert A1.a1_dir is real


def test_the_set_doc_feeds_cmd_render_and_cmd_table():
    doc = S.set_doc("open-m", a_stock())
    assert doc["stock"] == a_stock() and doc["phase"] == S.KEY_SETS
    assert S.adoption_moves("open-m") == [("a1/plan.json", "a1/plan.cambridge.json"),
                                          ("ls/s-table.json", "ls/s-table.cambridge.json")]


# --- the declaration -------------------------------------------------------------------------------------------------------

def test_the_declaration_is_in_the_ledger():
    from learn import board as B

    led = json.loads((REPO / B.LEDGER_PATH).read_text())
    e = next(t for t in led["tests"] if t["test_id"] == B.LEDGER_ID)
    assert json.loads(json.dumps(e[S.PHASE])) == json.loads(json.dumps(S.declaration()))
    assert set(e[S.PHASE]["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    ks = list(e)
    assert ks.index(S.PHASE) > ks.index(PC.KEY_OUTCOME)
    assert all(ks.index(k) > ks.index(S.PHASE) for k in (S.KEY_SETS, S.KEY_ANSWERS, S.KEY_OUTCOME, S.KEY_ADOPTED)
               if k in e)


def test_the_declaration_is_public_safe():
    from learn import board as B

    text = json.dumps(S.declaration(), ensure_ascii=False)
    assert B.leaks(text, set()) == []
    d = S.declaration()
    assert [c["code"] for c in d["sds_table"]] == list(S.SDS_CODES)
    assert [c["code"] for c in d["sdl"]["table"]] == list(S.SDL_CODES)
    assert {"learn/product_path.py", "learn/product_rebuild.py", "scripts/model_preset.py"} <= set(
        d["data_only"]["unchanged"])


def test_the_cli_prints_the_tables_without_problems(capsys):
    S.main(["tables"])
    out = json.loads(capsys.readouterr().out)
    assert out["sds_problems"] == [] and out["sdl_problems"] == []


# --- real data (skipped where absent) ----------------------------------------------------------------------------------------

def _have_parity():
    return all((DATA / r / "work").is_dir() for r in S.SEALED_ROOTS) and (DATA / "learn" / "trusted-data" /
                                                                         "pipeline-fix" / "a1" / "plan.json").exists()


@pytest.mark.skipif(not _have_parity(), reason="the sealed parity records are not on this machine")
def test_real_the_known_j0_and_the_sessions_cover_the_songs():
    k = {c: S.known_j0(c) for c in S.CLASSES}
    assert len(k["clean"]) >= 8 and len(k["crunch"]) >= 13
    sess = S.sessions_of()
    assert all(t in sess for t, _, _ in S.song_list())


@pytest.mark.skipif(not _have_parity(), reason="the sealed parity records are not on this machine")
def test_real_the_live_plan_and_table_pass_b6_with_their_own_stock():
    pf = S.pf_dir()
    plan = json.loads((pf / "a1" / "plan.json").read_text())
    tab = json.loads((pf / "ls" / "s-table.json").read_text())
    assert S.stock_problems(plan["stock"]) == []
    assert S.plan_equality_problems(plan, S.adopted_plan(plan, plan["stock"])) == []
    assert S.table_names_problems(tab, plan) == []


@pytest.mark.skipif(not _have_parity(), reason="the sealed parity records are not on this machine")
def test_real_the_sealed_folders_hold_what_the_plan_reads():
    for t, cls, _ in S.song_list():
        d = S.sealed_work(t, cls)
        for f in ("answers.json", "renders.json", "renders.npz", "preset.json", "route.json", "window.json"):
            assert (d / f).exists(), (t, f)
        r = json.loads((d / "route.json").read_text())
        p = json.loads((d / "preset.json").read_text())
        if r["route"] == "rebuild":
            assert float(r["settings"]["parameters/outputGain"]) == float(p["output_gain"]["to"])   # finding 3
        else:
            assert r["reason"] in S.START_FREE_FALLBACKS


@pytest.mark.skipif(not _have_parity(), reason="the sealed parity records are not on this machine")
def test_real_b8_the_reference_is_the_worst_section_in_use():
    """B8 decides on the measured balance: the worst stock section in use at S1 (the Cambridge stock; its copy beside
    the live file once S5 adopted) reads about 3.5 dB mean off the average (the others 0.4-1.2); the bin share,
    beside, about 0.314."""
    pytest.importorskip("numpy")
    aside = S.pf_dir() / dict(S.adoption_moves(""))[S.LIVE_FILES["stock_dis"]]
    if aside.exists():
        mp = pytest.MonkeyPatch()
        mp.setattr(S, "live_stock", lambda: json.loads(aside.read_text())["stock"])
        try:
            ref = S.b8_ref()
        finally:
            mp.undo()
    else:
        ref = S.b8_ref()
    assert 3.3 < ref["balance_off_db"] < 3.7 and 0.30 < ref["share"] < 0.33


@pytest.mark.skipif(not _have_parity(), reason="the sealed parity records are not on this machine")
def test_real_the_control_songs_have_a_sealed_j0_and_brd_prod_does_not():
    """brd-prod's presets (after the gate step) have no sealed J0; the parity's own presets on the control songs do."""
    for t in S.CONTROL_SONGS:
        cls = "clean" if t in PP.PARITY_TAGS else "crunch"
        known = S.known_j0(cls)
        assert S.doc_sha(S.ctl_doc(t, cls)) in known
        assert S.doc_sha(S.old_doc(t, cls)) not in known


# --- the cards across shards -------------------------------------------------------------------------------------------------

def _cards_case(monkeypatch):
    order = ["a", "b", "c", "d"]
    plan = {"order": order, "songs": {t: {"cls": "clean"} for t in order}, "stock": {}, "render_path": "p"}
    answers = {"rows": {"open-m": {t: {"amp_old": "ac20", "amp_new": "pr12" if t in "bd" else "ac20",
                                       "changed": t in "bd"} for t in order}}}
    monkeypatch.setattr(S, "kinds_for", lambda name, plan, answers, data=None: {t: "search" for t in order})
    monkeypatch.setattr(S, "check_stock", lambda planned, data=None: None)
    monkeypatch.setattr(S, "CONTROL_SONGS", ("a",))
    for f in ("old_doc", "ctl_doc"):
        monkeypatch.setattr(S, f, lambda t, cls, data=None: {"t": t})
    monkeypatch.setattr(S, "s_doc", lambda amp, cls: {"amp": amp})
    monkeypatch.setattr(S, "new_doc", lambda name, t, cls, kind, r, data=None: {"t": t, "new": True})
    return plan, answers


def test_two_interleaved_shards_keep_each_others_cards(monkeypatch, tmp_path):
    """Shard 1 runs whole while shard 0 is inside its first card (the race of one shared cards.json): every song's
    cards survive, and the outcome's merge holds all four."""
    plan, answers = _cards_case(monkeypatch)
    shards = [PP.mine(plan["order"], (k, 2)) for k in (0, 1)]
    assert sorted(shards[0] + shards[1]) == plan["order"] and not set(shards[0]) & set(shards[1])
    nested = []

    def card(t, cls, doc, want, data=None):
        if not nested:
            nested.append(t)
            S.do_cards("open-m", plan, answers, shards[1], tmp_path, log=lambda m: None)
        return {"j0": {"A": 1.0, "B": 1.0}, "renders": 2, "doc": doc}
    monkeypatch.setattr(S, "card", card)
    S.do_cards("open-m", plan, answers, shards[0], tmp_path, log=lambda m: None)
    got = S.load_cards("open-m", tmp_path)
    assert sorted(got) == plan["order"]
    want = {t: {"old", "s_old", "new"} | ({"s_new"} if t in "bd" else set()) | ({"ctl"} if t == "a" else set())
            for t in plan["order"]}
    assert {t: set(c) for t, c in got.items()} == want


def test_the_cards_resume_from_their_own_file_and_refuse_a_misfiled_one(monkeypatch, tmp_path):
    plan, answers = _cards_case(monkeypatch)
    calls = []
    monkeypatch.setattr(S, "card", lambda t, cls, doc, want, data=None: calls.append((t, doc)) or {"j0": {"B": 1.0}})
    S.do_cards("open-m", plan, answers, ["b"], tmp_path, log=lambda m: None)
    n = len(calls)
    S.do_cards("open-m", plan, answers, ["b"], tmp_path, log=lambda m: None)
    assert n == 4 and len(calls) == n                                       # resumed: nothing rendered twice
    doc = json.loads(S.card_path("open-m", "b", tmp_path).read_text())
    S.save(S.card_path("open-m", "c", tmp_path), doc, tmp_path)            # b's cards filed under c
    with pytest.raises(SystemExit):
        S.load_cards("open-m", tmp_path)


# --- S5: the adoption ------------------------------------------------------------------------------------------------------

def test_s5_the_adopted_stock_and_its_targets():
    stock = {c: [{**stock_entry(c, j), "di": f"riffs/{c}-{j}.flac"} for j in (0, 1)] for c in S.CLASSES}
    new = S.adopted_stock(stock, "/pf")
    assert new["clean"][1] == {**stock["clean"][1], "di_path": "/pf/stock-open/clean-1.flac"}
    assert S.stock_problems(new) == []
    tg = S.adoption_targets(stock)
    assert tg["new"] == [f"stock-open/{c}-{j}.flac" for c in S.CLASSES for j in (0, 1)]
    assert tg["live"] == ["a1/plan.json", "ls/s-table.json"]
    assert tg["aside"] == ["a1/plan.cambridge.json", "ls/s-table.cambridge.json"]


def test_s5_refuses_unless_the_sealed_outcome_adopts_and_every_target_is_as_expected():
    ok = {"set": "open-r", "code": "SDS-level", "sdl": "SDL-ok"}
    ex = {"a1/plan.json": True, "ls/s-table.json": True, "a1/plan.cambridge.json": False,
          "ls/s-table.cambridge.json": False, "stock-open/x.flac": False}
    assert S.adoption_refusal(ok, "open-r", ex) == []
    assert S.adoption_refusal({**ok, "code": "SDS-open"}, "open-r", ex)              # D-b first
    assert S.adoption_refusal({**ok, "code": "SDS-worse"}, "open-r", ex)
    assert "D-e" in S.adoption_refusal({**ok, "sdl": "SDL-worse"}, "open-r", ex)[0]
    assert S.adoption_refusal(ok, "open-m", ex)
    assert S.adoption_refusal(ok, "open-r", {**ex, "a1/plan.cambridge.json": True})    # never replace an aside copy
    assert S.adoption_refusal(ok, "open-r", {**ex, "stock-open/x.flac": True})
    assert S.adoption_refusal(ok, "open-r", {**ex, "ls/s-table.json": False})
    assert S.adoption_refusal(ok, "open-r", ex, "runs live: [(1, 'x')]: S5 waits (B4)")
    assert S.adoption_refusal(ok, "open-r", ex, None, ["units changed"]) == ["units changed"]


def test_s5_the_real_runs_agree_with_the_runner_or_say_why():
    row = {"amp_new": "sw50r", "gain_new": -3.0}
    pre = {"amp": "sw50r", "output_gain": {"to": -3.1}}
    assert S.runs_agree(row, pre, 0.05) == []
    assert S.runs_agree(row, pre, -0.10) == []
    assert S.runs_agree(row, {**pre, "amp": "ac20"}, 0.0)
    assert S.runs_agree(row, {**pre, "output_gain": {"to": -3.2}}, 0.0)              # two steps
    assert S.runs_agree(row, pre, 0.11)
    assert S.runs_agree(row, pre, math.nan)


@pytest.fixture
def s5_world(tmp_path, monkeypatch):
    """A data root with the set's sealed files and a pipeline-fix/ with the live Cambridge files (all made up), the
    seals as an entry."""
    data, pf = tmp_path / "data", tmp_path / "pf"
    sd = S.set_dir("open-r", data)
    sd.mkdir(parents=True)
    stock = {}
    for c in S.CLASSES:
        stock[c] = []
        for j in (0, 1):
            f = sd / f"{c}-{j}.flac"
            f.write_bytes(f"riff {c} {j}".encode())
            stock[c].append({"unit": f"open-r/{c}/{j}", "di": f"riffs/{c}{j}.flac", "cls": c, "di_path": str(f),
                             "start_s": 0.0})
    (sd / "plan.json").write_text(json.dumps(S.set_doc("open-r", stock)))
    w = S.work_root("open-r", data)
    w.mkdir(parents=True)
    table = {"phase": "phase_ls", "table": {a: {c: [-9.0, -10.0] for c in S.CLASSES} for a in S.AMPS},
             "stock": {c: [s["di"] for s in stock[c]] for c in S.CLASSES}}
    (w / "s-table.json").write_text(json.dumps(table))
    (w / "outcome.json").write_text(json.dumps({"set": "open-r", "code": "SDS-level"}))
    (S.root(data) / "answers.json").write_text(json.dumps({"chosen": "open-r", "rows": {}}))
    old = {c: [{"unit": f"cap/{c}{j}", "di": f"cambridge/{c}{j}.wav", "cls": c,
                "di_path": str(pf / f"captures2/sections/{c}{j}.wav"), "start_s": 0.25} for j in (0, 1)]
           for c in S.CLASSES}
    for c in S.CLASSES:
        for s_ in old[c]:
            pathlib.Path(s_["di_path"]).parent.mkdir(parents=True, exist_ok=True)
            pathlib.Path(s_["di_path"]).write_bytes(b"cambridge " + s_["di"].encode())
    (pf / "a1").mkdir(parents=True)
    (pf / "ls").mkdir(parents=True)
    (pf / "a1/plan.json").write_text(json.dumps({"phase": "phase_a1", "stock": old, "units": [{"u": 1}], "time": "t"}))
    (pf / "ls/s-table.json").write_text(json.dumps({"phase": "phase_ls", "stock": {}, "table": {}}))
    sealed = data / PP.ROOT_DIR / "work" / "t1"
    sealed.mkdir(parents=True)
    (sealed / "preset.json").write_text("{}")
    S.save_once(S.manifest_path(data), S.manifest_now(data), data)          # B5's manifest of the sealed folders
    entry = {S.KEY_SETS: {"sets": {"open-r": {"plan_sha256": S.file_sha(sd / "plan.json"),
                                              "sections_sha256": sorted(S.file_sha(s_["di_path"]) for c in S.CLASSES
                                                                        for s_ in stock[c])}}},
             S.KEY_ANSWERS: {"sha256": S.file_sha(S.root(data) / "answers.json"),
                             "s_tables_sha256": {"open-r": S.file_sha(w / "s-table.json")}},
             S.KEY_OUTCOME: {"set": "open-r", "code": "SDS-level", "sdl": "SDL-ok",
                             "sha256": S.file_sha(w / "outcome.json")}}
    return {"data": data, "pf": pf, "entry": entry, "stock": stock, "old": old}


def test_s5_the_check_writes_nothing_under_pipeline_fix(s5_world):
    w = s5_world
    before = sorted(p.relative_to(w["pf"]).as_posix() for p in w["pf"].rglob("*"))
    doc = S.adopt_check(w["data"], w["entry"], w["pf"], ps=[])
    assert doc["refusal"] == [] and doc["restore_line"] == S.restore_line("open-r")
    assert sorted(p.relative_to(w["pf"]).as_posix() for p in w["pf"].rglob("*")) == before
    live = S.adopt_check(w["data"], w["entry"], w["pf"], ps=[(4242, "python -m learn.product_path render /w")])
    assert any("S5 waits" in r for r in live["refusal"])
    bad = json.loads(json.dumps(w["entry"]))
    bad[S.KEY_OUTCOME]["code"] = "SDS-open"
    assert S.adopt_check(w["data"], bad, w["pf"], ps=[])["refusal"]
    bad = json.loads(json.dumps(w["entry"]))
    bad[S.KEY_ANSWERS]["s_tables_sha256"]["open-r"] = "0" * 64
    assert any("s-table" in r for r in S.adopt_check(w["data"], bad, w["pf"], ps=[])["refusal"])


def test_s5_refuses_a_changed_sealed_folder_b5(s5_world):
    w = s5_world
    (w["data"] / PP.ROOT_DIR / "work" / "t1" / "preset.json").write_text('{"changed": 1}')
    assert any("B5" in r for r in S.adopt_check(w["data"], w["entry"], w["pf"], ps=[])["refusal"])
    with pytest.raises(SystemExit, match="B5"):
        S.do_adopt(w["data"], w["entry"], w["pf"], ps=[], xmls=lambda *a: {"t": "x"})
    assert not (w["pf"] / "a1/plan.cambridge.json").exists()


def test_s5_two_riffs_sharing_a_file_name_are_refused(s5_world):
    w = s5_world
    stock = w["stock"]
    assert len({S.stock_rel(x) for c in S.CLASSES for x in stock[c]}) == 4
    sd = S.set_dir("open-r", w["data"])
    doc = json.loads((sd / "plan.json").read_text())
    doc["stock"]["crunch"][1]["di"] = "other/" + pathlib.PurePosixPath(doc["stock"]["clean"][0]["di"]).name
    (sd / "plan.json").write_text(json.dumps(doc))
    e = json.loads(json.dumps(w["entry"]))
    e[S.KEY_SETS]["sets"]["open-r"]["plan_sha256"] = S.file_sha(sd / "plan.json")
    assert any("share a file name" in r for r in S.adopt_check(w["data"], e, w["pf"], ps=[])["refusal"])


@pytest.mark.parametrize("fail_at", [1, 4, 5, 6])
def test_s5_a_failure_inside_the_switch_is_undone_and_the_recovery_said(s5_world, monkeypatch, fail_at):
    """A write that fails part-way (the fail_at-th placed file: a stock file, the new plan, the new s-table) leaves
    the live files as they were, the set's files and xml-before moved aside (nothing deleted), the recovery commands
    in the message and adopt/stopped-*.json; a rerun is then ready again."""
    w, pf = s5_world, s5_world["pf"]
    old_plan, old_table = (pf / "a1/plan.json").read_bytes(), (pf / "ls/s-table.json").read_bytes()
    real, n = S._place_new, {"k": 0}

    def flaky(p, b, done=None):
        n["k"] += 1
        if n["k"] == fail_at:
            tmp = pathlib.Path(p).with_name(f".{pathlib.Path(p).name}.{os.getpid()}.tmp")
            tmp.parent.mkdir(parents=True, exist_ok=True)
            if done is not None:
                done.append(("tmp", str(tmp)))
            tmp.write_bytes(b[: len(b) // 2])                   # a half-written temp, then the disk fails
            raise OSError(28, "No space left on device")
        return real(p, b, done)

    monkeypatch.setattr(S, "_place_new", flaky)

    def xmls(data, tag_dir, log=print):
        (S.adopt_root(data) / tag_dir).mkdir(parents=True)
        return {"t": "x"}

    with pytest.raises(SystemExit, match="S5 stopped") as e:
        S.do_adopt(w["data"], w["entry"], pf, ps=[], log=lambda *a: None, xmls=xmls)
    msg = str(e.value)
    assert "undone" in msg and "No space left" in msg
    assert (pf / "a1/plan.json").read_bytes() == old_plan and (pf / "ls/s-table.json").read_bytes() == old_table
    assert not (pf / "a1/plan.cambridge.json").exists() and not (pf / "ls/s-table.cambridge.json").exists()
    assert not (pf / S.STOCK_DIR).exists() or not any((pf / S.STOCK_DIR).iterdir())
    kept = list(pf.glob(f"{S.STOCK_DIR}.failed-*/*"))
    assert kept and all(q.stat().st_size > 0 for q in kept)                 # moved aside, never deleted
    stopped = list(S.adopt_root(w["data"]).glob("stopped-*.json"))
    assert len(stopped) == 1 and json.loads(stopped[0].read_text())["recovery"]
    assert not (S.adopt_root(w["data"]) / "xml-before").exists()
    if fail_at >= 5:                                                         # a live file was moved: its command
        assert 'mv -n a1/plan.cambridge.json a1/plan.json' in msg
    monkeypatch.setattr(S, "_place_new", real)
    assert S.adopt_check(w["data"], w["entry"], pf, ps=[])["refusal"] == []
    S.do_adopt(w["data"], w["entry"], pf, ps=[], log=lambda *a: None, xmls=xmls)
    assert json.loads((pf / "a1/plan.json").read_text())["stock"] == S.adopted_stock(w["stock"], pf)


def test_s5_a_run_started_after_the_check_stops_the_switch_before_any_move(s5_world, monkeypatch):
    w, pf = s5_world, s5_world["pf"]
    seen = {"k": 0}

    def ps_now():
        seen["k"] += 1
        return [] if seen["k"] == 1 else [(4242, "python scripts/model_preset.py --song x")]

    monkeypatch.setattr(S, "ps_now", ps_now)
    with pytest.raises(SystemExit, match="S5 waits"):
        S.do_adopt(w["data"], w["entry"], pf, log=lambda *a: None, xmls=lambda *a: {"t": "x"})
    assert not (pf / "a1/plan.cambridge.json").exists() and not (pf / S.STOCK_DIR).exists()


def test_s5_the_recovery_commands_bring_a_half_switch_back():
    """The undo's fallback: from a state with the plan moved aside and a partial new plan in its place, the printed
    commands (run by sh) put the Cambridge plan back and keep the partial file aside."""
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        pf, ps_ = pathlib.Path(d) / "pf", pathlib.Path(d) / "ps"
        (pf / "a1").mkdir(parents=True)
        (pf / S.STOCK_DIR).mkdir()
        (ps_ / S.ADOPT_DIR / "xml-before").mkdir(parents=True)
        (pf / "a1/plan.cambridge.json").write_text("old")
        (pf / "a1/plan.json").write_text("half")
        (pf / S.STOCK_DIR / "x.flac").write_text("riff")
        done = [("xml", "xml-before"), ("stock", f"{S.STOCK_DIR}/x.flac"), ("aside", "a1/plan.json",
                                                                             "a1/plan.cambridge.json"),
                ("new", "a1/plan.json")]
        for c in S.recovery_commands(done, "T"):
            subprocess.run(["sh", "-c", c], env={**os.environ, "PF": str(pf), "PS": str(ps_)}, check=True)
        assert (pf / "a1/plan.json").read_text() == "old" and (pf / "a1/plan.json.failed-T").read_text() == "half"
        assert (pf / f"{S.STOCK_DIR}.failed-T/x.flac").read_text() == "riff"
        assert (ps_ / S.ADOPT_DIR / "xml-before.failed-T").is_dir()


def test_s5_the_switch_then_the_restore_line_gives_the_old_files_back(s5_world):
    w, pf = s5_world, s5_world["pf"]
    old_plan, old_table = (pf / "a1/plan.json").read_bytes(), (pf / "ls/s-table.json").read_bytes()
    with pytest.raises(SystemExit, match="S5 refuses"):
        S.do_adopt(w["data"], w["entry"], pf, ps=[(4242, "python scripts/model_preset.py --song x")],
                   xmls=lambda *a: {"t": "x"})
    assert not (pf / "a1/plan.cambridge.json").exists() and not (pf / "stock-open").exists()
    doc = S.do_adopt(w["data"], w["entry"], pf, ps=[], log=lambda *a: None, xmls=lambda *a: {"t": "x"})
    assert (pf / "a1/plan.cambridge.json").read_bytes() == old_plan
    assert (pf / "ls/s-table.cambridge.json").read_bytes() == old_table
    assert (pf / "ls/s-table.json").read_bytes() == (S.work_root("open-r", w["data"]) / "s-table.json").read_bytes()
    new = json.loads((pf / "a1/plan.json").read_text())
    assert S.plan_equality_problems(json.loads(old_plan), new) == []
    assert new["stock"] == S.adopted_stock(w["stock"], pf)
    assert S.stock_audio(new["stock"]) == S.stock_audio(w["stock"])
    assert doc["old"]["stock_audio"] == S.stock_audio(w["old"]) and doc["xml_before"] == {"t": "x"}
    assert doc["restore_line"] == S.restore_line("open-r")
    with pytest.raises(SystemExit):                                      # once: the targets exist now
        S.do_adopt(w["data"], w["entry"], pf, ps=[], xmls=lambda *a: {"t": "x"})
    subprocess.run(["sh", "-c", doc["restore_line"]], env={**os.environ, "PF": str(pf)}, check=True)
    assert (pf / "a1/plan.json").read_bytes() == old_plan and (pf / "ls/s-table.json").read_bytes() == old_table
    assert json.loads((pf / "a1/plan.open-r.json").read_text()) == new


def test_s5_the_real_runs_are_read_against_the_runner(s5_world, monkeypatch):
    """Two real runs (stubbed: a made-up preset.json and route.json each), a card each (stubbed), the runner's J0 from
    S3's card files, the XMLs again: runs.json agrees, then refuses a second time; a run on another amp is named."""
    from learn import board_fx_set as FS
    from learn import product_parity_anymac as PA
    from learn import product_rebuild as PR

    w, data = s5_world, s5_world["data"]
    S.save_once(S.adopt_root(data) / "adoption.json", {"set": "open-r", "new": {"stock_audio": {"a": 1}},
                                                       "xml_before": {"t": "x"}}, data)
    monkeypatch.setattr(S, "stock_now", lambda data=None: {"model_data": {}, "stock_audio": {"a": 1}})
    monkeypatch.setattr(S, "the_plan", lambda data=None, entry=None: {"render_path": "rp"})
    rows = {t: {"amp_new": "sw50r", "gain_new": -3.0} for t in S.ANYMAC_SONGS.values()}
    monkeypatch.setattr(S, "the_answers", lambda data=None, entry=None: {"chosen": "open-r", "rows": {"open-r": rows}})
    monkeypatch.setattr(S, "kinds_for", lambda *a, **k: {t: "gain" for t in S.ANYMAC_SONGS.values()})
    for t in S.ANYMAC_SONGS.values():
        S.save(S.card_path("open-r", t, data), {"set": "open-r", "tag": t, "cards": {"old": {"j0": {"B": 2.0}}}}, data)
    amp = {"x": "sw50r"}

    def run(cmd, cwd=None):
        d = pathlib.Path(cmd[cmd.index("--work") + 1])
        (d / "preset.json").write_text(json.dumps({"amp": amp["x"], "output_gain": {"to": -3.0}}))
        (d / "route.json").write_text(json.dumps({"route": "rebuild"}))
        pathlib.Path(cmd[cmd.index("--out") + 1]).write_text("<xml/>")
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(PA, "song_file", lambda cls, data=None: w["pf"] / "a1/plan.json")
    monkeypatch.setattr(PA, "sealed_hashes", lambda d: {"stem": "s"})
    monkeypatch.setattr(PA, "route_summary", lambda d: {"route": "rebuild"})
    monkeypatch.setattr(PR, "model_preset", lambda d: json.loads((pathlib.Path(d) / "preset.json").read_text()))
    monkeypatch.setattr(FS, "prod_doc", lambda route, pre: {"select": 1, "settings": {}, "amp": pre["amp"]})
    monkeypatch.setattr(S, "doc_sha", lambda doc: "p")
    card = lambda t, cls, doc, want, data=None: {"j0": {"B": 2.1}, "renders": 2}   # noqa: E731
    doc = S.do_adopt_runs(data, w["entry"], log=lambda *a: None, run=run, cards=card, xmls=lambda *a: {"t": "x"})
    assert doc["ok"] and doc["renders"] == 4 and set(doc["songs"]) == set(S.ANYMAC_SONGS.values())
    assert all(abs(s_["ln_B"] - math.log(2.1 / 2.0)) < 1e-12 and s_["xml_sha256"] for s_ in doc["songs"].values())
    with pytest.raises(SystemExit, match="written once"):
        S.do_adopt_runs(data, w["entry"], log=lambda *a: None, run=run, cards=card, xmls=lambda *a: {"t": "x"})
    for f in ("runs.json",):
        (S.adopt_root(data) / f).rename(S.adopt_root(data) / (f + ".first"))
    for t in S.ANYMAC_SONGS.values():
        (S.adopt_root(data) / S.ADOPT_RUNS / t / "route.json").unlink()
    amp["x"] = "ac20"
    doc = S.do_adopt_runs(data, w["entry"], log=lambda *a: None, run=run, cards=card, xmls=lambda *a: {"t": "y"})
    assert not doc["ok"] and any("amp ac20" in r for r in doc["why"]) and any("--write-only" in r for r in doc["why"])
    assert doc["b5"] == "the sealed parity folders unchanged"
    (S.adopt_root(data) / "runs.json").rename(S.adopt_root(data) / "runs.json.second")
    amp["x"] = "sw50r"
    (data / PP.ROOT_DIR / "work" / "t1" / "preset.json").write_text('{"changed": 1}')     # B5 after S5
    doc = S.do_adopt_runs(data, w["entry"], log=lambda *a: None, run=run, cards=card, xmls=lambda *a: {"t": "x"})
    assert not doc["ok"] and "B5" in doc["b5"] and any("B5" in r for r in doc["why"])
