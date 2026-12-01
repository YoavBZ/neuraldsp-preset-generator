"""brd-rebuild's pure core and declaration (`learn/board_rebuild.py`; docs/board-plan.md section "T4b: brd-rebuild";
ledger `board` `phase_board_rebuild`): names and keys, BRDR_TABLE and its guard over BRDS's 25 states (the review's
amendment 3), the read's outcome with the flagged song beside (amendment 1), the fold rule and folds.json's refusal,
the carrier gate against the review's preview (amendment 2), the stops (amendment 4), the 11-song power (numpy, behind
importorskip) and the docs twin. Pure: no numpy at import; test keys are plainly made up."""

import json
import pathlib

import pytest

from learn import board as B
from learn import board_rebuild as R
from learn import board_search as S

REPO = pathlib.Path(__file__).resolve().parents[1]


# --- names, keys --------------------------------------------------------------------------------------------------------------

def test_names_and_keys_are_the_declared_ones():
    assert R.REBUILD == B.REBUILD == "brd-rebuild" and R.READ_REBUILD == "brdr-1" and R.RECIPE == "cprime-xlance"
    assert R.REBUILD_PAIR == (B.REBUILD, B.MODEL) and R.REBUILD_BESTS == (B.REBUILD, B.MODEL)
    assert B.ENTRY_RE.match(R.REBUILD) and B.READ_RE.match(R.READ_REBUILD) and R.SCOPE == "built"
    assert R.REBUILD_KEYS == ("phase_board_rebuild", "phase_board_rebuild_plan", "phase_board_rebuild_stop",
                              "phase_board_entry_brd-rebuild", "phase_board_read_brdr-1",
                              "phase_board_read_brdr-1_outcome")
    assert R.KEY_ENTRY == B.entry_key(R.REBUILD)
    assert B.READ_TABLES[R.REBUILD_PAIR] is R.BRDR_TABLE and B.READ_TABLES[S.SEARCH_PAIR] is S.BRDS_TABLE
    assert R.rebuild_root("/made/up") == pathlib.Path("/made/up") / "board" / "rebuild"
    assert R.REBUILD_DIR not in B.SEALED_PARTS
    assert R.LEAD == 12000 and R.LAG == 0 and R.LAG_FLAG_SAMPLES == 96 and R.EVALS == 264


def test_no_brdr_code_or_key_equals_a_name_in_brd_brdm_or_brds():
    earlier = {c["code"] for t in (B.BRD_TABLE, B.BRDM_TABLE, S.BRDS_TABLE, S.BRDS_SCREEN_TABLE,
                                   S.BRDS_TRANSFER_TABLE) for c in t}
    earlier |= set(B.KEYS + B.MODEL_KEYS + S.SEARCH_KEYS) | {S.KEY_AMEND, B.KEY_MODEL_AMEND}
    ours = {c["code"] for c in R.BRDR_TABLE} | {R.STOP_CODE} | set(R.REBUILD_KEYS)
    assert not ours & earlier
    assert all(c["code"].startswith("BRDR-") for c in R.BRDR_TABLE) and R.STOP_CODE == "BRDR-stopped"
    assert R.STOP_CODE not in {c["code"] for c in R.BRDR_TABLE}         # a run stop, never a read cell
    assert not {R.REBUILD, R.READ_REBUILD} & {B.NOW, B.CEIL, B.MODEL, S.SEARCH, B.READ_MODEL, S.READ_SEARCH, B.DAY1}


def test_the_module_imports_no_numpy_or_torch_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board_rebuild; print('numpy' in sys.modules, 'torch' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


# --- the table and its guard ----------------------------------------------------------------------------------------------------

def test_the_guard_passes_six_cells_over_the_25_states():
    assert R.brdr_table_problems() == [] and len(R.brdr_states()) == 25 and R.brdr_states() == S.brds_states()
    assert [c["code"] for c in R.BRDR_TABLE] == ["BRDR-held", "BRDR-void", "BRDR-above", "BRDR-split",
                                                  "BRDR-unknown", "BRDR-below"]
    assert S.brds_table_problems() == [] and B.model_table_problems() == []   # the earlier tables unchanged


def test_the_guard_fails_on_a_removed_cell_and_a_doubled_code():
    t = R.BRDR_TABLE
    for drop in range(len(t)):
        assert any("no cell" in w for w in R.brdr_table_problems(tuple(c for i, c in enumerate(t) if i != drop))), drop
    assert "a code twice" in R.brdr_table_problems(t[:-1] + (dict(t[-1], code=t[0]["code"]),))
    other = tuple(dict(c, best=B.NOW) if c["code"] == "BRDR-above" else c for c in t)
    assert any("current best" in w for w in R.brdr_table_problems(other))


def test_brdr_mirrors_brds_cell_by_cell():
    for a, b in zip(R.BRDR_TABLE, S.BRDS_TABLE):
        assert a["code"].replace("BRDR-", "") == b["code"].replace("BRDS-", "")
        assert a["match"] == b["match"]
        assert (a["best"] == B.REBUILD) == (b["best"] == B.SEARCH) and a["best"] in R.REBUILD_BESTS
    for s in R.brdr_states():
        assert S.table_code(s, R.BRDR_TABLE).replace("BRDR-", "") == S.table_code(s, S.BRDS_TABLE).replace("BRDS-", "")
    by = {c["code"]: c for c in R.BRDR_TABLE}
    assert "Never 'failed'" in by["BRDR-unknown"]["then"] and "real-song judging method" in by["BRDR-above"]["then"]
    assert "option 2" in by["BRDR-held"]["then"] and "parked" in by["BRDR-below"]["then"]
    assert "unreachable on brdr-1" in by["BRDR-split"]["when"]
    assert S.void_code_of(R.BRDR_TABLE) == "BRDR-void"


def test_current_best_follows_each_brdr_cells_best():
    for c in R.BRDR_TABLE:
        r = {"event": "read", "read": R.READ_REBUILD, "first": B.REBUILD, "second": B.MODEL, "code": c["code"],
             "rows": {"reading": B.HEARD_ABOVE}}
        assert B.current_best([r], {B.NOW, B.MODEL, B.REBUILD}, start=B.MODEL) == c["best"], c["code"]
        assert B.coded_cell(B.REBUILD, B.MODEL, c["code"]) == c


# --- the read's outcome -------------------------------------------------------------------------------------------------------

def _card(i, rank_first, rank_second, cls="clean", repeat=False):
    a, b = R.REBUILD_PAIR
    item = {"letters": {"A": [a], "B": [b]} if i % 2 else {"A": [b], "B": [a]}}
    heard = None if rank_first is None else {a: {"rank": rank_first, "close": 2}, b: {"rank": rank_second, "close": 1}}
    return {"tag": B.tag(f"made-up-unit-{i}"), "kind": "built", "cls": cls, "artist": None, "repeat": repeat,
            "item": item, "heard": heard, "j0": {a: 0.8, b: 1.0}}


def _strip(out):
    return {k: v for k, v in out.items() if k not in ("home_ground", "beside")}


def test_brdr_outcome_with_no_flagged_song_equals_held_outcome():
    for cards in ([_card(i, 1, 2) for i in range(12)], [_card(i, 2, 1) for i in range(12)],
                  [_card(i, 1 + i % 2, 2 - i % 2) for i in range(12)],
                  [_card(i, 1, 2) for i in range(9)] + [_card(i, None, None) for i in range(9, 12)]):
        got = R.brdr_outcome(cards, 12, sim_draws=0)
        want = S.held_outcome(R.BRDR_TABLE, R.REBUILD_PAIR, cards, 12, sim_draws=0)
        assert _strip(got) == want and "beside" not in got and got["home_ground"]["says"] == R.HOME_GROUND_NOTE
    codes = [R.brdr_outcome(c, 12, sim_draws=0)["code"] for c in (
        [_card(i, 1, 2) for i in range(12)], [_card(i, 2, 1) for i in range(12)],
        [_card(i, 1 + i % 2, 2 - i % 2) for i in range(12)],
        [_card(i, 1, 2) for i in range(9)] + [_card(i, None, None) for i in range(9, 12)])]
    assert codes == ["BRDR-above", "BRDR-below", "BRDR-unknown", "BRDR-void"]
    h = R.brdr_outcome([], 12, held=True, hold={"hold": True})
    assert h["code"] == "BRDR-held" and h["best"] == B.MODEL and h["state"] == {"held": True} and h["home_ground"]


def test_brds_outcome_is_held_outcome_on_brds_table():
    cards = [_card(i, 1, 2) for i in range(12)]
    a, b = S.SEARCH_PAIR
    swapped = [dict(c, item={"letters": {L: [{R.REBUILD: a, B.MODEL: b}[n] for n in v]
                                         for L, v in c["item"]["letters"].items()}},
                    heard={a: c["heard"][R.REBUILD], b: c["heard"][B.MODEL]}, j0={a: 0.8, b: 1.0}) for c in cards]
    got = S.brds_outcome(swapped, 12, sim_draws=0)
    assert {k: v for k, v in got.items() if k != "home_ground"} == S.held_outcome(S.BRDS_TABLE, S.SEARCH_PAIR, swapped,
                                                                                   12, sim_draws=0)
    assert got["code"] == "BRDS-above"


def test_the_flagged_song_is_read_beside_and_never_decides():
    flagged = B.tag("made-up-unit-0")
    cards = [_card(0, 2, 1)] + [_card(i, 1, 2) for i in range(1, 12)]     # the flagged song heard the other way
    out = R.brdr_outcome(cards, 12, flagged=[flagged], groups={"fold 0": [B.tag(f"made-up-unit-{i}") for i in (1, 2)]},
                         sim_draws=0)
    assert out["code"] == "BRDR-above" and out["rows"]["all"]["cards"] == 11
    assert out["beside"]["flagged"]["cards"] == 1 and out["beside"]["flagged"]["below"] == 1
    assert out["beside"]["with_flagged"]["cards"] == 12 and out["beside"]["deciding_songs"] == 11
    assert out["beside"]["groups"]["fold 0"]["cards"] == 2 and out["beside"]["flagged_tags"] == [flagged]
    same = R.brdr_outcome(cards[1:], 11, sim_draws=0)
    assert _strip(out) == _strip(same)                                      # the deciding read is the other 11's
    # the void is the whole page's: the flagged card and one other unanswered leave 10 of 12 (under 11), though the
    # other 11 alone would hold 10 of 11 (enough): BRDR-void
    part = [_card(0, None, None)] + [_card(i, 1, 2) for i in range(1, 11)] + [_card(11, None, None)]
    assert R.brdr_outcome(part, 12, flagged=[flagged], sim_draws=0)["code"] == "BRDR-void"
    assert R.brdr_outcome(part[1:], 11, sim_draws=0)["code"] == "BRDR-above"
    short = [_card(0, 2, 1)] + [_card(i, 1, 2) for i in range(1, 8)] + [_card(i, None, None) for i in range(8, 12)]
    assert R.brdr_outcome(short, 12, flagged=[flagged], sim_draws=0)["code"] == "BRDR-void"


def test_the_hold_groups_read_the_score_per_group():
    tags = [B.tag(f"made-up-unit-{i}") for i in range(12)]
    model = {t: {"j0_by_half": {"A": 1.0, "B": 1.0}} for t in tags}
    first = {t: {"j0_by_half": {"A": 0.5, "B": 1.2 * (1 + 0.01 * (i % 3))}} for i, t in enumerate(tags)}
    g = R.hold_groups(first, model, {"clean": tags[:6], "crunch": tags[6:], "none": []})
    assert g["clean"]["songs"] == 6 and g["clean"]["mean"] > 0.18 and g["none"] is None
    assert R.HOLD_HALF == "B" and R.HOLD_MEAN == 0.10


# --- the fold -------------------------------------------------------------------------------------------------------------------

def test_the_fold_rule_prefers_fold_2_then_fold_0_and_takes_amendment_1():
    assert R.fold_choice([0, 1, 2, 3], [0, 1, 2, 3]) == {"fold": 2, "flag": False, "why": None, "prefer": 2}
    assert R.fold_choice([0], [0, 1, 2, 3], None, None)["fold"] == 0
    assert R.fold_choice([0], [0, 1, 2, 3], "half A under 0.8 active", "half A under 0.8 active")["fold"] == 0
    row = R.fold_choice([0], [0, 1, 2, 3], "half A under 0.8 active", None)
    assert row["fold"] == 2 and row["flag"] and row["why"] == R.FOLD_FLAG_WHY and row["prefer"] == 0
    with pytest.raises(SystemExit, match="saw the song's DI"):
        R.fold_choice([0], [0, 1], "half A under 0.8 active", None)
    with pytest.raises(SystemExit):
        R.fold_choice([1, 3], [1, 3])
    assert "own DI and player were never seen" in R.FOLD_FLAG_WHY


def test_folds_refusal_refuses_a_missing_song_a_bad_fold_and_a_flag_with_no_reason():
    live = ["made-up-a", "made-up-b"]
    ok = {"songs": {"made-up-a": {"fold": 2, "flag": False}, "made-up-b": {"fold": 0, "flag": False}}}
    assert R.folds_refusal(ok, live) is None
    assert R.fold_counts(ok) == {"fold_0": 1, "fold_2": 1, "flagged": 0, "songs": 2}
    assert "no fold for live songs" in R.folds_refusal({"songs": {"made-up-a": {"fold": 2}}}, live)
    assert "not live" in R.folds_refusal({"songs": {**ok["songs"], "made-up-c": {"fold": 2}}}, live)
    for bad in (4, -1, "2", None, True):
        assert "outside 0-3" in R.folds_refusal({"songs": {**ok["songs"], "made-up-a": {"fold": bad}}}, live), bad
    assert "no pinned net" in R.folds_refusal({"songs": {**ok["songs"], "made-up-a": {"fold": 1}}}, live)
    for why in (None, "", "  "):
        assert "no reason" in R.folds_refusal({"songs": {**ok["songs"], "made-up-a": {"fold": 2, "flag": True,
                                                                                      "why": why}}}, live)
    assert R.folds_refusal({"songs": {**ok["songs"], "made-up-a": {"fold": 2, "flag": True, "why": "x"}}}, live) is None
    assert "no songs" in R.folds_refusal({}, live)


# --- the carrier gate and the stops ---------------------------------------------------------------------------------------------

def _rec(pl, a, b, why=None):
    return {"why": why, "placement_ms": pl, "activity": {"A": a, "B": b}, "finite": True, "samples": 492000}


def test_the_preview_is_the_reviews_and_every_song_passes():
    assert len(R.PREVIEW) == 15 and all(len(t) == 12 for t in R.PREVIEW)
    assert all(abs(v[0]) <= B.PLACEMENT_MS and v[1] >= B.ACTIVE and v[2] >= B.ACTIVE for v in R.PREVIEW.values())
    assert R.PREVIEW_FOLD0_FAIL == {"0dbfb3c087b9": 0.64} and "0dbfb3c087b9" in R.PREVIEW
    t = "0dbfb3c087b9"
    assert R.preview_problems(t, _rec(-2.0, 0.84, 0.89)) == []
    assert R.preview_problems(t, _rec(-1.6, 0.845, 0.885)) == []            # whole ms; within 0.01
    assert R.preview_problems(t, _rec(-1.4, 0.84, 0.89))                     # rounds to -1
    assert R.preview_problems(t, _rec(-2.0, 0.825, 0.89))                    # 0.015 off
    assert R.preview_problems(t, _rec(-2.0, 0.84, 0.89, why="made up"))
    assert R.preview_problems("made-up-tag1", _rec(0, 1.0, 1.0))


def test_the_carrier_stop_on_a_difference_or_three_open_failures():
    good = {t: _rec(v[0], v[1], v[2]) for t, v in R.PREVIEW.items()}
    status = {t: "open" for t in R.PREVIEW}
    assert R.carrier_stop(good, status) is None
    off = dict(good, **{"0efcece68e89": _rec(-1, 0.9, 1.0)})
    st = R.carrier_stop(off, status)
    assert st["reason"] == R.STOP_REASONS[0] and st["numbers"]["differences"]
    assert R.carrier_stop({k: v for k, v in good.items() if k != "0efcece68e89"}, status)["numbers"]["not_checked"] == [
        "0efcece68e89"]
    fails = {"made-up-1": _rec(-1, 0.5, 1.0, "half A"), "made-up-2": _rec(-1, 0.5, 1.0, "half A"),
             "made-up-3": _rec(-1, 0.5, 1.0, "half A")}
    st = R.carrier_stop(fails, {t: "open" for t in fails}, preview={})
    assert st["reason"] == R.STOP_REASONS[1] and sorted(st["numbers"]["open_failed"]) == sorted(fails)
    assert R.carrier_stop(fails, {"made-up-1": "open", "made-up-2": "open", "made-up-3": "spare"},
                          preview={})["reason"] == R.STOP_REASONS[0]       # two open failures: the preview stops it
    two = dict(good, **{t: _rec(R.PREVIEW[t][0], 0.5, 1.0, "half A") for t in ("0efcece68e89", "1c2732ed5ed9")})
    st = R.carrier_stop(two, status)
    assert st["reason"] == R.STOP_REASONS[0] and len(st["numbers"]["open_failed"]) == 2
    three = dict(two, **{"729e143f973d": _rec(-2, 0.5, 1.0, "half A")})
    assert R.carrier_stop(three, status)["reason"] == R.STOP_REASONS[1]


def test_the_stop_records_and_the_entry_stop():
    rec = R.stop_record(R.STOP_REASONS[2], {"made-up": 120}, "search --first 2")
    assert rec["code"] == R.STOP_CODE and rec["lag_note"] and "technical cause" in rec["next"]
    assert R.stop_record(R.STOP_REASONS[0], {}, "carriers")["lag_note"] is None
    with pytest.raises(SystemExit):
        R.stop_record("made up", {}, "x")
    fb = {f"made-up-{i}": R.fallback_record(R.FALLBACK_REASONS[i % 3], "a" * 64) for i in range(3)}
    assert R.entry_stop(fb, {t: "open" for t in fb})["reason"] == R.STOP_REASONS[3]
    assert R.entry_stop(fb, {**{t: "open" for t in fb}, "made-up-0": "spare"}) is None
    assert not R.lag_flag(0) and not R.lag_flag(-96) and R.lag_flag(97) and R.lag_flag(None) and R.lag_flag(2.0)


def test_the_fallback_record_takes_this_entrys_reasons():
    assert R.fallback_record(R.FALLBACK_REASONS[0], "a" * 64) == {
        "fallback": "start", "reason": "the carrier failed its checks", "preset_sha256": "a" * 64}
    with pytest.raises(SystemExit):
        R.fallback_record(S.FALLBACK_REASONS[2], "a" * 64)                  # brd-search's feature failure: not ours
    assert S.fallback_record(S.FALLBACK_REASONS[2], "a" * 64)["reason"] == S.FALLBACK_REASONS[2]   # default kept
    with pytest.raises(SystemExit):
        S.fallback_record(R.FALLBACK_REASONS[0], "a" * 64)


# --- the 11-song power (numpy) ---------------------------------------------------------------------------------------------------

def test_the_11_song_power_recomputes():
    pytest.importorskip("numpy")
    for (share, tie), v in R.POWER_11.items():
        assert B.power(11, share, tie) == pytest.approx(v, abs=R.POWER_TOL), (share, tie)


# --- the declaration and the docs ------------------------------------------------------------------------------------------------

def _ledger_entry():
    doc = json.loads((REPO / B.LEDGER_PATH).read_text())
    return next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)


def test_the_declaration_is_in_the_ledger_and_matches_the_code():
    e = _ledger_entry()
    d = e[R.KEY_REBUILD]
    for k, v in R.rebuild_declaration().items():
        assert d[k] == v, k
    assert set(d["amendments"]) == {"R1", "R2", "R3", "R4", "R5"} and set(d["orchestrator"]) == {f"O{i}" for i in
                                                                                                    range(1, 6)}
    assert set(d["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    assert "0ef6b94f128ecf552c7272ed224b8eb1b0f95deeac6fad8984b65b44a03bb442" in d["plan"]
    assert "87a7f82f635add546e0d39735659adc936ae8dc52f4cb393183c6ad82a65f95c" in d["plan"]
    assert d["read"]["table"]["order"] == [c["code"] for c in R.BRDR_TABLE]
    assert d["nets"]["sha256"] == {"0": R.NETS[0], "2": R.NETS[2]} and d["d0"]["sha256"] == R.D0_HASHES
    assert d["folds"]["counts"] == {"fold_0": 3, "fold_2": 12, "flagged": 1, "songs": 15}
    ks = list(e)
    assert ks.index(R.KEY_REBUILD) > ks.index(S.KEY_TRANSFER_OUT)
    assert all(ks.index(k) > ks.index(R.KEY_REBUILD) for k in R.REBUILD_KEYS[1:] if k in e)   # later seals come after
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(d), patterns=hexless) == []                    # hashes aside, nothing private


def test_the_twin_declares_t4b_and_stays_public_safe():
    doc = (REPO / B.PLAN).read_text()
    assert B.leaks(doc) == []
    t4b = doc[doc.index("## T4b: brd-rebuild"):]
    for w in ("brd-rebuild", "brdr-1", "phase_board_rebuild", "phase_board_rebuild_stop", "cprime-xlance",
              "BRDR-held", "BRDR-void", "BRDR-above", "BRDR-split", "BRDR-unknown", "BRDR-below", "BRDR-stopped",
              "home-ground", "flagged", "fold 2", "fold 0", "preview", "±96", "4,080", "0.62"):
        assert w in t4b, w
    assert "brd-rebuild" in (REPO / "docs" / "DOCS-INDEX.md").read_text()
    assert "T4b" in (REPO / "docs" / "ROADMAP.md").read_text()[:8000]
