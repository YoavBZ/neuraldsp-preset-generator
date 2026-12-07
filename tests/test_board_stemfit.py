"""brd-stemfit-lufs's pure core and declaration (`learn/board_stemfit.py`; docs/board-plan.md section
"brd-stemfit-lufs"; ledger `board` `phase_board_stemfit_lufs`): names and keys, SFL_TABLE and its guard over every
state, the cell on each edge (the mean-only gate, the words beside SFL-none, A4's first line), A1's start_fold0 kind,
the preview's problems, the pairs and the shape distance (numpy behind importorskip), the ledger and the docs twins.
Test keys are plainly made up."""

import json
import math
import pathlib

import pytest

from learn import board as B
from learn import board_dyn as D
from learn import board_retrain as BT
from learn import board_stemfit as SF

REPO = pathlib.Path(__file__).resolve().parents[1]


def _ledger_entry():
    doc = json.loads((REPO / B.LEDGER_PATH).read_text())
    return next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)


# --- names, keys ---------------------------------------------------------------------------------------------------------------

def test_names_and_keys_are_the_declared_ones():
    assert SF.ENTRY == "brd-stemfit-lufs" and SF.READ == "brdf-1" and SF.ROWS == ("sfl-clean", "sfl-october")
    assert B.ENTRY_RE.match(SF.ENTRY) and B.READ_RE.match(SF.READ)
    assert SF.OPPONENT == B.REBUILD and SF.NETS == BT.NETS == ("stemfit-no1", "stemfit-no24")
    assert SF.KEY == "phase_board_stemfit_lufs" and SF.KEYS == (
        SF.KEY, SF.KEY + "_plan", SF.KEY + "_stop", SF.KEY + "_outcome", SF.KEY + "_october_plan")
    assert SF.cell_root("/made/up") == pathlib.Path("/made/up/board-stemfit/cell")
    assert SF.LEVELLING == "lufs" and SF.LEVELLING in D.LEVELLINGS
    assert SF.BAR == D.PREMISE_BAR == -0.10 and SF.FALLBACK_STOP == D.FALLBACK_STOP == 3
    assert SF.X_FLOOR == D.X_FLOOR and SF.LAG_FLAG_SAMPLES == D.LAG_FLAG_SAMPLES == 96
    assert SF.SONG_COUNTS == {"songs": 19, "by_root": {"board": 7, "screen": 12},
                              "by_net": {"stemfit-no1": 10, "stemfit-no24": 9}}
    assert SF.PREVIEW["passes"] == 17 and SF.PREVIEW["fails"] == ("0dbfb3c087b9", "38a3d1c749bd")
    assert len(SF.STOP_REASONS) == 8 and len(set(SF.STOP_REASONS)) == 8


def test_a6_cut_the_page_from_this_unit():
    # no page table, no board.py hooks, no page or entry ledger keys in U0 (A6)
    assert not hasattr(SF, "BRDF_TABLE") and SF.READ not in B.READ_TABLES and SF.READ not in B.READ_SLOTS
    assert not any(k.startswith(("phase_board_read_", "phase_board_entry_")) for k in SF.KEYS)
    assert not hasattr(B, "BRDF_TABLE")


def test_no_name_clashes_with_earlier_tables_keys_or_names():
    earlier = set()
    for t in (B.BRD_TABLE, B.BRDM_TABLE, B.BRDR_TABLE, B.BRDT_TABLE, B.BRDP_TABLE, B.BRDA_TABLE, B.BRDR4_TABLE,
              D.DYNP_TABLE, D.DYNF_TABLE, D.DYNS_TABLE, D.DYNC_TABLE, D.DYNR_TABLE, D.BRDD1_TABLE):
        earlier |= {c["code"] for c in t}
    ours = {c["code"] for c in SF.SFL_TABLE}
    assert not ours & earlier and all(c.startswith("SFL-") for c in ours)
    assert SF.ENTRY not in (B.NOW, B.CEIL, B.MODEL, B.REBUILD, B.REBUILD2, B.SPLIT, B.DYN)
    e = _ledger_entry()
    ks = list(e)
    others = json.dumps({k: e[k] for k in ks[:ks.index(SF.KEY)]}, ensure_ascii=False)   # every phase before ours
    for w in SF.NAMES_GREPPED:
        assert w not in others, w


def test_the_module_imports_no_numpy_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board_stemfit; print('numpy' in sys.modules, 'torch' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


# --- SFL_TABLE and its guard -------------------------------------------------------------------------------------------------

def test_the_guard_passes_on_every_state():
    assert SF.sfl_table_problems() == []
    assert [c["code"] for c in SF.SFL_TABLE] == ["SFL-stopped", "SFL-candidate", "SFL-none"]
    assert all(c["best"] == SF.UNCHANGED for c in SF.SFL_TABLE)
    assert len(SF.sfl_states()) == 4
    for s in SF.sfl_states():
        assert len(B.cells_of(s, SF.SFL_TABLE)) == 1, s


def test_the_guard_fails_on_a_removed_cell_a_doubled_code_or_another_best():
    for drop in range(len(SF.SFL_TABLE)):
        assert SF.sfl_table_problems(tuple(c for i, c in enumerate(SF.SFL_TABLE) if i != drop)), drop
    assert SF.sfl_table_problems(SF.SFL_TABLE + (SF.SFL_TABLE[0],))
    moved = tuple({**c, "best": SF.ENTRY} if c["code"] == "SFL-candidate" else c for c in SF.SFL_TABLE)
    assert SF.sfl_table_problems(moved)


def _row(mean, lo=None, hi=None):
    return {"mean": mean, "lo90": lo, "hi90": hi, "songs": 18}


@pytest.mark.parametrize("mean,code", [(-0.10, "SFL-candidate"), (-0.25, "SFL-candidate"), (-0.0999, "SFL-none"),
                                       (0.0, "SFL-none"), (0.30, "SFL-none")])
def test_the_cell_on_its_edges(mean, code):
    out = SF.sfl_outcome(_row(mean, mean - 0.1, mean + 0.1), both=_row(mean))
    assert out["code"] == code and out["state"]["stopped"] is False
    if code == "SFL-candidate":
        assert out["read_beside"] is None
    else:
        assert out["read_beside"] in (SF.DECIDED_WORSE, SF.NOT_READABLE, SF.NOT_SHOWN)


def test_the_candidate_is_a_mean_only_gate_never_passes():
    out = SF.sfl_outcome(_row(-0.12, -0.25, 0.01), both=_row(-0.11))
    assert out["code"] == "SFL-candidate" and out["decided_better"] is False and out["first_line"] is None
    assert SF.sfl_outcome(_row(-0.12, -0.25, -0.01), both=_row(-0.11))["decided_better"] is True
    when = next(c for c in SF.SFL_TABLE if c["code"] == "SFL-candidate")["when"]
    assert "mean-only" in when and "not 'passes'" in when                                 # A5
    then = next(c for c in SF.SFL_TABLE if c["code"] == "SFL-candidate")["then"]
    assert "sfl-october" in then and "amendment" in then and "power" in then              # R1, A2, A6


def test_a4_first_line_when_the_candidate_rests_on_the_opponent_fallbacks():
    out = SF.sfl_outcome(_row(-0.11, -0.3, 0.05), both=_row(-0.05))
    assert out["code"] == "SFL-candidate" and out["rests_on_fallbacks"] and out["first_line"] == SF.RESTS_NOTE
    assert SF.sfl_outcome(_row(-0.11), both=None)["rests_on_fallbacks"]                  # no both-searched row
    assert not SF.sfl_outcome(_row(0.05), both=_row(0.2))["rests_on_fallbacks"]          # only a candidate rests


def test_sfl_none_carries_the_a3_limit_and_the_words_beside():
    then = next(c for c in SF.SFL_TABLE if c["code"] == "SFL-none")["then"]
    assert SF.A3_LIMIT in then and SF.LOSS_WORDING in then and "never 'failed'" in then and "brdd-1" in then
    assert "measure(DI)" in SF.A3_LIMIT and "player's own guitar" in SF.A3_LIMIT
    assert SF.none_read(_row(0.10, 0.01, 0.2)) == SF.DECIDED_WORSE
    assert SF.none_read(_row(0.0999, 0.01, 0.2)) == SF.NOT_SHOWN                         # the mean under +0.10
    assert SF.none_read(_row(0.2, -0.01, 0.4)) == SF.NOT_SHOWN                           # not decided
    assert SF.none_read(_row(0.0, -0.05, 0.05)) == SF.NOT_READABLE
    assert SF.none_read(_row(0.0, -0.051, 0.04)) == SF.NOT_SHOWN
    assert SF.none_read(None) == SF.NOT_SHOWN
    assert "failed" not in (SF.DECIDED_WORSE, SF.NOT_READABLE, SF.NOT_SHOWN)


def test_a_stop_codes_sfl_stopped():
    out = SF.sfl_outcome(None, stopped={"reason": "made up"})
    assert out["code"] == "SFL-stopped" and out["state"] == {"stopped": True} and "decided_better" not in out
    assert SF.sfl_outcome(None)["code"] == "SFL-none"                                    # no row: no mean, not a candidate


# --- A1, the preview, the pairs --------------------------------------------------------------------------------------------------

def test_a1_start_fold0_kind():
    assert SF.start_fold0_clean({"folds_clean_di_and_session": [0, 1, 2, 3]})
    assert SF.start_fold0_clean({"folds_clean_di_and_session": [0]})
    assert not SF.start_fold0_clean({"folds_clean_di_and_session": [1, 2, 3]})
    assert not SF.start_fold0_clean({"folds_clean_di": [0]}) and not SF.start_fold0_clean(None)
    assert SF.LEAK_KIND == "start_fold0" and "October fold 0" in SF.LEAK_RULE


def _chk(why=None, finite=True, samples=None, act=(1.0, 1.0), pl=0.0):
    return {"why": why, "finite": finite, "samples": B.CARRIER_SAMPLES if samples is None else samples,
            "activity": {"A": act[0], "B": act[1]}, "placement_ms": pl}


def test_the_fail_kind_follows_the_carrier_rules_order():
    assert SF.fail_kind(_chk()) is None
    assert SF.fail_kind(_chk("x", finite=False)) == "finite"
    assert SF.fail_kind(_chk("x", samples=10)) == "length"
    assert SF.fail_kind(_chk("x", act=(0.7, 1.0))) == "activity"
    assert SF.fail_kind(_chk("x", pl=3.0)) == "placement"


def test_the_preview_problems_and_the_extra_fails():
    pv = {"passes": 2, "fails": ("bbbbbbbbbbbb",), "kind": "activity"}
    good = {"aaaaaaaaaaaa": _chk(), "cccccccccccc": _chk(), "bbbbbbbbbbbb": _chk("low", act=(0.5, 1.0))}
    assert SF.preview_problems(good, pv) == []
    placed = {**good, "bbbbbbbbbbbb": _chk("off", pl=3.0)}
    assert any("another check" in p for p in SF.preview_problems(placed, pv))
    more = {**good, "cccccccccccc": _chk("low", act=(0.5, 1.0))}
    assert len(SF.preview_problems(more, pv)) == 2
    assert SF.extra_fails(["cccccccccccc", "bbbbbbbbbbbb", "aaaaaaaaaaaa"], pv) == ["aaaaaaaaaaaa", "cccccccccccc"]
    assert SF.extra_fails(list(SF.PREVIEW["fails"])) == []


def test_the_deciding_and_both_searched_songs_and_the_pairs():
    songs = {"a": {"flagged": True, "searched": False, "rebuild_status": "flagged"},
             "b": {"flagged": False, "searched": True, "rebuild_status": "searched"},
             "c": {"flagged": False, "searched": True, "rebuild_status": "fallback"},
             "d": {"flagged": False, "searched": False, "rebuild_status": "fallback"}}
    assert SF.deciding_songs(songs, ["a", "b", "c", "d"]) == ["b", "c", "d"]
    assert SF.both_searched(songs, ["a", "b", "c", "d"]) == ["b"]
    assert SF.cell_pairs({"b": -0.2, "c": 0.1, "d": 0.0}, ["b", "c", "d"]) == [("b", -0.2), ("c", 0.1), ("d", 0.0)]
    for bad in (None, math.nan, math.inf):
        with pytest.raises(SystemExit, match="no finite number"):
            SF.cell_pairs({"b": bad}, ["b"])


def test_the_shape_distance():
    np = pytest.importorskip("numpy")
    rng = np.random.default_rng(3)
    x = rng.standard_normal(48000)
    assert SF.shape_distance(x, x) == {"rms_db": 0.0, "hi_db": 0.0}
    assert SF.shape_distance(3.0 * x, x)["rms_db"] == pytest.approx(0.0, abs=1e-9)     # a level is not a shape
    dark = np.convolve(x, np.ones(8) / 8, mode="same")
    d = SF.shape_distance(dark, x)
    assert d["hi_db"] < -3.0 and d["rms_db"] > 1.0


# --- the declaration, the ledger, the docs -----------------------------------------------------------------------------------------

def test_the_declaration_carries_every_amendment_and_the_gate():
    d = SF.declaration()
    assert set(d["amendments"]) == {f"A{i}" for i in range(1, 10)}
    assert set(d["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    assert d["keys"]["this"] == SF.KEY and d["keys"]["declared_for_later"] == list(SF.KEYS[1:])
    assert d["cell"]["table"]["order"] == [c["code"] for c in SF.SFL_TABLE] and d["cell"]["bar"] == -0.10
    assert set(d["cell"]["beside"]) >= {"a_both_searched", "b_opponent_x_shift", "c_stored_rule", "d_opponent_fold"}
    assert "1 in 8" in d["prediction"] and "2026-12-07" in d["prediction"]               # A9
    s = json.dumps(d)
    assert "NaN" not in s and "Infinity" not in s


def test_the_declaration_is_in_the_ledger_and_matches_the_code():
    e = _ledger_entry()
    d = e[SF.KEY]
    for k, v in SF.declaration().items():
        assert d[k] == v, k
    ks = list(e)
    assert ks.index(SF.KEY) > ks.index("phase_board_read_brdd-1")
    assert not any(k in ks[:ks.index(SF.KEY)] for k in SF.KEYS[1:])
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(d, ensure_ascii=False), patterns=hexless) == []
    for h in ("plan_sha256", "review_sha256"):
        assert B.SHA.match(d[h]), h
    assert d["plan_sha256"].startswith("a44571b6") and d["review_sha256"].startswith("638afdc2")


def test_the_twin_declares_the_cell_and_stays_public_safe():
    doc = (REPO / B.PLAN).read_text()
    assert B.leaks(doc) == []
    sec = doc[doc.index("## brd-stemfit-lufs"):]
    for w in ("brd-stemfit-lufs", "sfl-clean", "sfl-october", "brdf-1", "phase_board_stemfit_lufs",
              "phase_board_stemfit_lufs_plan", "SFL-stopped", "SFL-candidate", "SFL-none", "mean-only",
              "start_fold0", "measure(DI)", "1 in 8", "A4", "both-searched", "0.0194", "render path", "STOPPED.json",
              "pgrep"):
        assert w.lower() in sec.lower(), w
    assert "brd-stemfit-lufs" in (REPO / "docs" / "DOCS-INDEX.md").read_text()
    assert "brd-stemfit-lufs" in (REPO / "docs" / "ROADMAP.md").read_text()[:16000]
