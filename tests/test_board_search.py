"""brd-search's pure core and declaration (`learn/board_search.py`; docs/board-plan.md section "T4: brd-search"; ledger
`board` `phase_board_search`): names and keys, the three tables and their guards, the screen's statistics (Spearman,
the jackknife row, Holm, rho_wrong and d), the pick, the hold, the transfer read, the band, the carriers, the path
points, the start tolerances, the fallback, the power table (numpy, behind importorskip) and the docs twin. Pure: no
numpy at import; test keys are plainly made up."""

import json
import math
import pathlib
import random

import pytest

from learn import board as B
from learn import board_search as S

REPO = pathlib.Path(__file__).resolve().parents[1]
TAGS = [B.tag(f"made-up-screen-song-{i}") for i in range(20)]


# --- names, keys, seeds -----------------------------------------------------------------------------------------------------

def test_names_keys_and_seeds_are_the_declared_ones():
    assert S.SEARCH == B.SEARCH == "brd-search" and S.READ_SEARCH == "brds-1"
    assert S.SEARCH_PAIR == (B.SEARCH, B.MODEL) and S.SEARCH_BESTS == (B.SEARCH, B.MODEL)
    assert B.ENTRY_RE.match(S.SEARCH) and B.READ_RE.match(S.READ_SEARCH)
    # the plan's seeds, as offsets of the board's (test_board.py keeps the family's digits to board.py alone)
    assert (S.SCREEN_SEED - B.BOARD_SEED, S.CARRIER_SEED - B.BOARD_SEED, S.SIM_SEED) == (3, 4, B.SIM_SEED)
    assert str(S.SCREEN_SEED).endswith("04") and str(S.CARRIER_SEED).endswith("05")
    assert S.SEARCH_KEYS == ("phase_board_search", "phase_board_search_screen_draw", "phase_board_search_screen_records",
                             "phase_board_search_screen_outcome", "phase_board_search_transfer",
                             "phase_board_search_transfer_outcome", "phase_board_search_plan",
                             "phase_board_entry_brd-search", "phase_board_read_brds-1",
                             "phase_board_read_brds-1_outcome")
    assert S.KEY_ENTRY == B.entry_key(S.SEARCH)
    assert not set(S.SEARCH_KEYS) & set(B.KEYS + B.MODEL_KEYS)
    assert B.READ_TABLES[S.SEARCH_PAIR] is S.BRDS_TABLE
    assert S.PRIMARY == "ts-embed|matched-4|stem" and len(S.HOLM_ROWS) == 5 and S.PRIMARY not in S.HOLM_ROWS
    assert all(r.endswith("|stem") for r in S.HOLM_ROWS)
    assert len(S.SCREEN_CANDIDATES) == 12 and S.SCREEN_CANDIDATES[S.TRUTH_AT] == "truth"
    assert S.SCREEN_CANDIDATES[S.MODEL_AT] == "model" and S.EVALS == 264


def test_search_root_and_screen_root_are_outside_the_sealed_board(tmp_path):
    assert S.search_root(tmp_path) == tmp_path / "board" / "search"
    assert S.screen_root(tmp_path) == tmp_path / "board-screen"
    assert S.SEARCH_DIR not in B.SEALED_PARTS


def test_the_module_imports_no_numpy_at_import():
    import subprocess
    import sys

    code = "import sys; import learn.board_search; print('numpy' in sys.modules, 'scipy' in sys.modules)"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, cwd=REPO)
    assert out.stdout.strip() == "False False", out.stderr


# --- the tables and their guards ---------------------------------------------------------------------------------------------

def test_every_guard_passes():
    assert S.screen_table_problems() == [] and S.transfer_table_problems() == [] and S.brds_table_problems() == []
    assert len(S.screen_states()) == 48 and len(S.transfer_states()) == 2 and len(S.brds_states()) == 25
    assert S.guard(S.BRDS_SCREEN_TABLE_V1, S.screen_states_v1()) == [] and len(S.screen_states_v1()) == 24
    assert B.model_table_problems() == [] and B.table_problems() == []     # the earlier tables unchanged


@pytest.mark.parametrize("which", ["screen", "transfer", "brds"])
def test_each_guard_fails_on_a_removed_cell_and_a_doubled_code(which):
    table, fn = {"screen": (S.BRDS_SCREEN_TABLE, S.screen_table_problems),
                 "transfer": (S.BRDS_TRANSFER_TABLE, S.transfer_table_problems),
                 "brds": (S.BRDS_TABLE, S.brds_table_problems)}[which]
    for drop in range(len(table)):
        t = tuple(c for i, c in enumerate(table) if i != drop)
        assert any("no cell" in w for w in fn(t)), (which, drop)
    twice = table[:-1] + (dict(table[-1], code=table[0]["code"]),)
    assert "a code twice" in fn(twice)


def test_brds_table_has_the_held_key_and_copies_brdms_real_tuples():
    by = {c["code"]: c for c in S.BRDS_TABLE}
    bm = {c["code"]: c for c in B.BRDM_TABLE}
    assert by["BRDS-held"]["match"] == {"held": True} and by["BRDS-held"]["best"] == B.MODEL
    for c in S.BRDS_TABLE:
        if c["code"] != "BRDS-held":
            ms = c["match"] if isinstance(c["match"], tuple) else (c["match"],)
            assert all(m["held"] is False for m in ms), c["code"]
    for x in ("above", "below"):
        assert {k: v for k, v in by[f"BRDS-{x}"]["match"].items() if k != "held"} == bm[f"BRDM-{x}"]["match"]
    assert tuple({k: v for k, v in m.items() if k != "held"} for m in by["BRDS-split"]["match"]) == \
        bm["BRDM-split"]["match"]
    assert [c["best"] for c in S.BRDS_TABLE] == [B.MODEL, B.MODEL, B.SEARCH, B.MODEL, B.MODEL, B.MODEL]
    assert S.table_code({"held": True}, S.BRDS_TABLE) == "BRDS-held"
    for s in S.brds_states()[1:]:
        assert S.table_code(s, S.BRDS_TABLE) != "BRDS-held"
    assert "Never 'failed'" in by["BRDS-unknown"]["then"] and "real-path check" in by["BRDS-above"]["then"]
    assert S.void_code_of(S.BRDS_TABLE) == "BRDS-void" and S.void_code_of(B.BRDM_TABLE) == "BRDM-void"
    other = tuple(dict(c, best=B.NOW) if c["code"] == "BRDS-above" else c for c in S.BRDS_TABLE)
    assert any("current best" in w for w in S.brds_table_problems(other))


def test_current_best_follows_each_brds_cells_best():
    for c in S.BRDS_TABLE:
        r = {"event": "read", "read": S.READ_SEARCH, "first": B.SEARCH, "second": B.MODEL, "code": c["code"],
             "rows": {"reading": B.HEARD_ABOVE}}
        assert B.current_best([r], {B.NOW, B.MODEL, B.SEARCH}, start=B.MODEL) == c["best"], c["code"]
        assert B.coded_cell(B.SEARCH, B.MODEL, c["code"]) == c


def test_the_screen_table_codes_each_state_as_declared():
    for s in S.screen_states():
        got = S.table_code(s, S.BRDS_SCREEN_TABLE)
        if s["void"]:
            want = "BRDS-screen-void"
        elif s["inverted"]:
            want = "BRDS-screen-inverted"
        elif s["carrier"] is None:
            want = "BRDS-screen-chance"
        elif s["amp"]:                         # the amendment: the amp may carry d
            want = "BRDS-screen-amp"
        elif s["conflict"]:
            want = "BRDS-screen-conflict"
        else:
            want = {"primary": "BRDS-screen-pass", "other": "BRDS-screen-other"}[s["carrier"]]
        assert got == want, s
    proceeds = {c["code"] for c in S.BRDS_SCREEN_TABLE if c["proceeds"]}
    assert proceeds == {"BRDS-screen-pass", "BRDS-screen-other"}
    assert all("transfer" in c["then"] for c in S.BRDS_SCREEN_TABLE if c["proceeds"])


# --- the statistics ----------------------------------------------------------------------------------------------------------

def test_spearman_matches_a_hand_worked_case_and_ranks_non_finite_worst():
    assert S.ranks([10, 30, 20, 20]) == [1.0, 4.0, 2.5, 2.5]
    assert S.spearman([1, 2, 3, 4, 5], [5, 6, 7, 8, 7]) == pytest.approx(8 / math.sqrt(95))
    assert S.spearman([1, float("nan"), 3], [1, 3, 2]) == pytest.approx(1.0)
    assert S.spearman([1, float("inf"), 3], [1, 3, 2]) == pytest.approx(1.0)
    assert S.spearman([1, 1, 1], [1, 2, 3]) is None and S.spearman([1, 2], [2, 1]) is None
    assert S.spearman([3, 2, 1], [1, 2, 3]) == pytest.approx(-1.0)


def test_the_jackknife_row_matches_a_hand_worked_case():
    from learn import pretrain_set as PS

    r = S.jk_row([("a", 0.1), ("b", 0.2), ("c", 0.3), ("d", 0.4), ("e", None)])
    se = math.sqrt(sum((x - 0.25) ** 2 for x in (0.1, 0.2, 0.3, 0.4)) / 3) / 2
    assert r["mean"] == pytest.approx(0.25) and r["songs"] == 4
    assert r["lo90"] == pytest.approx(0.25 - PS.t90(3) * se) and r["hi90"] == pytest.approx(0.25 + PS.t90(3) * se)
    assert 0 < r["p_above"] < 0.05 and S.above(r)
    assert S.jk_row([]) is None


def test_holm_steps_down():
    assert S.holm([0.01, 0.04, 0.03, 0.2, 0.012]) == [True, False, False, False, True]
    assert S.holm([0.001, None, 0.02]) == [True, False, True]
    assert S.holm([0.06]) == [False]


def _rng_perm(rng, n=12):
    v = [rng.random() for _ in range(n)]
    return v


def _row(kind, rng, tags=TAGS):
    """A made-up row: kind "song" (own values order like J0, wrong ones random), "generic" (every stem orders like
    J0: a population preference), "random", "inverted"."""
    j0 = {t: [0.5 + rng.random() for _ in range(12)] for t in tags}
    cls = {t: "clean" if i < len(tags) // 2 else "crunch" for i, t in enumerate(tags)}
    recs = []
    for t in tags:
        own = {"song": list(j0[t]), "generic": list(j0[t]), "random": _rng_perm(rng),
               "inverted": [-x for x in j0[t]]}[kind]
        wrong = {u: (list(j0[t]) if kind == "generic" else _rng_perm(rng)) for u in tags if u != t and cls[u] == cls[t]}
        recs.append({"song": t, "cls": cls[t], "own": own, "wrong": wrong, "j0": j0[t]})
    return recs


def test_a_population_preference_does_not_read_the_song():
    rng = random.Random(1)
    g = S.screen_row(_row("generic", rng))
    assert g["rho_own"]["mean"] == pytest.approx(1.0) and S.above(g["rho_own"])
    assert g["d"]["mean"] == pytest.approx(0.0) and not g["reads_song"]
    s = S.screen_row(_row("song", rng))
    assert s["reads_song"] and s["d"]["lo90"] > 0 and s["rho_own"]["lo90"] > 0
    assert set(s["by_class"]) == {"clean", "crunch"} and len(s["per_song"]) == 20


def _picks(rng, worse=False, tags=TAGS):
    out = []
    for t in tags:
        j0 = [0.5 + rng.random() for _ in range(12)]
        values = list(range(12))
        pick = 1                                            # the objective's best non-truth candidate: Cen
        values[0], values[pick] = 99, -1
        j0[S.MODEL_AT] = 1.0
        j0[pick] = 1.5 + 0.1 * rng.random() if worse else 0.7 + 0.1 * rng.random()
        out.append({"song": t, "cls": "clean", "values": values, "j0": j0})
    return out


def test_pick_gain_takes_the_best_non_truth_candidate():
    rng = random.Random(2)
    p = S.pick_gain(_picks(rng))
    assert all(x["pick"] == "cen" for x in p["per_song"]) and p["gain"]["mean"] < 0 and not p["decided_worse"]
    w = S.pick_gain(_picks(rng, worse=True))
    assert w["gain"]["mean"] > 0.3 and w["decided_worse"]
    assert p["truth_rank_chance"] == 6.5 and p["truth_rank_mean"] == 12.0
    assert not S.decided_worse({"lo90": 0.01, "hi90": 0.04, "mean": 0.02})        # inside +-0.05: not readable


def test_screen_read_reaches_each_code():
    rng = random.Random(3)
    ok = {t: 0.001 for t in TAGS}
    good = {k: _row("random", rng) for k in S.DECIDING_ROWS}
    good[S.PRIMARY] = _row("song", rng)
    picks = {S.PRIMARY: _picks(rng)}
    r = S.screen_read(good, picks, 20, ok)
    assert r["code"] == "BRDS-screen-pass" and r["carrying_row"] == S.PRIMARY and r["proceeds"]
    assert S.screen_read(good, picks, 17, ok)["code"] == "BRDS-screen-void"
    assert S.screen_read(good, picks, 20, {**ok, TAGS[0]: 0.02})["code"] == "BRDS-screen-void"
    assert S.screen_read(good, {S.PRIMARY: _picks(rng, worse=True)}, 20, ok)["code"] == "BRDS-screen-conflict"
    inv = dict(good, **{S.PRIMARY: _row("inverted", rng)})
    assert S.screen_read(inv, picks, 20, ok)["code"] == "BRDS-screen-inverted"
    gen = dict(good, **{S.PRIMARY: _row("generic", rng)})
    assert S.screen_read(gen, picks, 20, ok)["code"] == "BRDS-screen-chance"
    other = dict(gen, **{S.HOLM_ROWS[2]: _row("song", rng)})
    o = S.screen_read(other, picks, 20, ok)
    assert o["code"] == "BRDS-screen-other" and o["carrying_row"] == S.HOLM_ROWS[2] and o["flagged_chosen_on_screen"]
    assert o["rows"][S.HOLM_ROWS[2]]["holm"] and o["rows"][S.HOLM_ROWS[2]]["reads_song_holm"]
    home = dict(good, **{S.OOF_ROW: _row("random", rng)})
    assert S.screen_read(home, picks, 20, ok)["first_line"].startswith("home ground carries the screen")
    assert S.screen_read(dict(good, **{S.OOF_ROW: _row("song", rng)}), picks, 20, ok)["first_line"] is None


def test_the_blind_ranker_reads_d_zero():
    rng = random.Random(4)
    recs = []
    for t in TAGS:
        pen = [rng.random() for _ in range(12)]
        j0 = [p + 0.2 * rng.random() for p in pen]
        recs.append({"song": t, "cls": "clean", "own": pen, "wrong": {u: pen for u in TAGS if u != t}, "j0": j0})
    b = S.screen_row(recs)
    assert S.above(b["rho_own"]) and b["d"]["mean"] == pytest.approx(0.0) and not b["reads_song"]


# --- the transfer check and the hold ---------------------------------------------------------------------------------------------

def _transfer(rng, up):
    out = []
    for i, t in enumerate(TAGS):
        s = 1.0
        out.append({"song": t, "cls": "clean" if i % 2 else "crunch", "j0_start": s,
                    "j0_cp50": s * math.exp(up / 2 + 0.02 * rng.random()), "j0_cp100": s * math.exp(up + 0.05 * rng.random()),
                    "value_start": 1.0, "value_cp50": 0.8, "value_cp100": 0.6 + 0.1 * rng.random()})
    return out


def test_the_transfer_read_flags_a_fooled_objective():
    rng = random.Random(5)
    f = S.transfer_read(_transfer(rng, 0.2))
    assert f["code"] == "BRDS-transfer-fooled" and not f["proceeds"] and f["rows"]["cp100"]["lo90"] > 0
    g = S.transfer_read(_transfer(rng, -0.2))
    assert g["code"] == "BRDS-transfer-go" and g["proceeds"] and set(g["rows"]) == {"cp100", "cp50", "clean", "crunch"}
    assert g["r_songs"] == 20 and -1 <= g["r_value_j0"] <= 1


def test_the_hold_rule_holds_only_a_decided_large_loss_on_half_b():
    tags = TAGS[:12]
    model = {t: {"j0_by_half": {"A": 1.0, "B": 1.0}} for t in tags}

    def search(b):
        return {t: {"j0_by_half": {"A": 0.5, "B": b * (1 + 0.01 * (i % 3))}} for i, t in enumerate(tags)}

    h = S.hold_rule(search(1.2), model, tags)
    assert h["hold"] and h["half"] == "B" and h["songs"] == 12 and h["row"]["mean"] >= S.HOLD_MEAN
    small = S.hold_rule(search(1.05), model, tags)
    assert not small["hold"] and S.above(small["row"])                # decided, but under +0.10
    assert not S.hold_rule(search(0.8), model, tags)["hold"]
    miss = S.hold_rule({}, model, tags)
    assert not miss["hold"] and miss["missing"] == tags
    assert S.held_state(h) and not S.held_state(h, user_yes=True) and not S.held_state(small)


def _card(i, search_rank, model_rank, cls="clean"):
    a, b = S.SEARCH_PAIR
    item = {"letters": {"A": [a], "B": [b]} if i % 2 else {"A": [b], "B": [a]}}
    heard = None if search_rank is None else {a: {"rank": search_rank, "close": 2}, b: {"rank": model_rank, "close": 1}}
    return {"tag": B.tag(f"made-up-unit-{i}"), "kind": "built", "cls": cls, "artist": None, "repeat": False,
            "item": item, "heard": heard, "j0": {a: 0.8, b: 1.0}}


def test_brds_outcome_codes_held_and_the_read_cells():
    h = S.brds_outcome([], 12, held=True, hold={"hold": True})
    assert h["code"] == "BRDS-held" and h["best"] == B.MODEL and h["home_ground"]["says"] == S.HOME_GROUND_NOTE
    up = S.brds_outcome([_card(i, 1, 2) for i in range(12)], 12, sim_draws=0)
    assert up["code"] == "BRDS-above" and up["best"] == B.SEARCH and up["state"] == {
        "held": False, "read": True, "reading": B.HEARD_ABOVE, "real": B.NO_REAL}
    assert S.brds_outcome([_card(i, 2, 1) for i in range(12)], 12, sim_draws=0)["code"] == "BRDS-below"
    un = S.brds_outcome([_card(i, 1 + i % 2, 2 - i % 2) for i in range(12)], 12, sim_draws=0)
    assert un["code"] == "BRDS-unknown" and "home_ground" in un and "d5_note" not in un
    void = S.brds_outcome([_card(i, 1, 2) for i in range(9)] + [_card(i, None, None) for i in range(9, 12)], 12,
                          sim_draws=0)
    assert void["code"] == "BRDS-void"
    oof = {"rho_own": {"mean": 0.1}, "d": {"mean": 0.0}, "reads_song": False}
    assert S.brds_outcome([], 12, held=True, oof=oof)["home_ground"]["ts_embed_oof"]["reads_song"] is False


# --- the band, the carriers, the path points ----------------------------------------------------------------------------------

SPECS = [{"module": "amp", "key": "gain", "kind": "cont", "lo": 0.0, "hi": 10.0, "values": []},
         {"module": "eq", "key": "freq", "kind": "log", "lo": 100.0, "hi": 10000.0, "values": []},
         {"module": "drive1", "key": "drive1Active", "kind": "switch", "lo": 0.0, "hi": 1.0,
          "values": ["false", "true"]}]


def test_the_band_its_penalty_and_its_weight():
    labels = [{"amp/gain": str(i / 4), "eq/freq": "1000", "drive1/drive1Active": "true"} for i in range(41)]
    band = S.band_of(labels, SPECS)
    g = band["controls"]["amp/gain"]
    assert band["rule"] == "p5-p95" and band["labels"] == 41 and set(band["controls"]) == {"amp/gain", "eq/freq"}
    assert g["median"] == pytest.approx(0.5) and g["half"] == pytest.approx(0.45)
    assert band["controls"]["eq/freq"]["half"] == S.BAND_MIN_HALF                 # no spread: the floor
    small = S.band_of(labels[:10], SPECS)
    assert small["rule"] == "range" and small["controls"]["amp/gain"]["half"] == pytest.approx(0.1125)
    inside = {"amp/gain": "5", "eq/freq": "1000"}
    assert S.penalty(inside, band) == 0.0
    assert S.penalty({"amp/gain": "9.5", "eq/freq": "1000"}, band) == pytest.approx(0.0, abs=1e-12)   # the edge
    out = S.penalty({"amp/gain": "10", "eq/freq": "1000"}, band)
    assert out == pytest.approx(((0.5 - 0.45) / 0.45) ** 2 / 2)
    assert S.penalty({}, band) == 0.0
    assert S.iqr([1, 2, 3, 4, 5]) == pytest.approx(2.0) and S.iqr([1]) is None
    assert S.band_weight([1.0, None, 3.0, 2.0]) == 2.0 and S.band_weight([None]) is None
    assert S.percentile([1, 2, 3, 4], 0.5) == 2.5


def _song(i, label_unit, label_cluster, cls="clean"):
    return {"unit": f"made-up-song-unit-{i}", "cluster": f"made-up-song-di-{i}", "cls": cls,
            "label": {"unit": label_unit, "amp": "pr12", "cluster": label_cluster}}


def test_label_exclusions_drop_every_listed_kind():
    drawn = [_song(i, f"made-up-truth-unit-{i}", f"made-up-truth-di-{i}") for i in range(16)]
    screen = [_song(100, "made-up-screen-truth-unit", "made-up-screen-truth-di")]

    def lb(unit, cluster, amp="ac20", band="Made-Up Band"):
        return {"unit": unit, "amp": amp, "cls": "clean", "cluster": cluster, "band": band}

    labels = [lb("made-up-keep", "made-up-keep-di"),
              lb("made-up-x", "made-up-x-di", band="Drowning"),
              lb("made-up-sealed", "made-up-sealed-di"),
              lb("made-up-truth-unit-3", "made-up-truth-di-3", amp="pr12"),        # a truth label itself
              lb("made-up-other-on-truth-di", "made-up-truth-di-5"),               # its cluster, another amp
              lb("made-up-song-unit-7", "made-up-song-di-7"),                      # a drawn song's own unit
              lb("made-up-other-on-song-di", "made-up-song-di-15"),                # a drawn song's DI file
              lb("made-up-z", "made-up-screen-truth-di"),
              lb("made-up-y", "made-up-song-di-100")]
    kept, left = S.label_exclusions(labels, drawn, {"made-up-sealed"}, screen)
    assert [k["unit"] for k in kept] == ["made-up-keep"]
    assert left == {S.EXCLUSION_REASONS[0]: 1, S.EXCLUSION_REASONS[1]: 1, S.EXCLUSION_REASONS[2]: 2,
                    S.EXCLUSION_REASONS[3]: 2, S.EXCLUSION_REASONS[4]: 1, S.EXCLUSION_REASONS[5]: 1}
    kept2, _ = S.label_exclusions(labels, drawn, {"made-up-sealed"})
    assert {k["unit"] for k in kept2} == {"made-up-keep", "made-up-z", "made-up-y"}
    with pytest.raises(SystemExit):
        S.label_exclusions(labels, drawn[:15])                                   # all 16 drawn, or refused
    assert S.band_counts(kept)["clean|ac20"] == 1 and len(S.band_counts(kept)) == 6


def _pool(n=12, files=6):
    return [{"id": f"made-up-section-{i}", "di_file": f"made-up-file-{i % files}", "onset_rate": float(i),
             "pitch_median": 100.0 + i, "pitch_spread": 1.0} for i in range(n)]


def test_match_carriers_takes_the_nearest_on_distinct_files():
    pool = _pool()
    m = S.match_carriers({"onset_rate": 0.0, "pitch_median": 100.0, "pitch_spread": 1.0}, pool)
    assert [c["id"] for c in m["carriers"]] == [f"made-up-section-{i}" for i in range(4)]
    assert len({c["di_file"] for c in m["carriers"]}) == 4 and m["dropped_keys"] == ["pitch_spread"]
    far = S.match_carriers({"onset_rate": 11.0, "pitch_median": 111.0, "pitch_spread": float("nan")}, pool)
    assert [c["id"] for c in far["carriers"]] == [f"made-up-section-{i}" for i in (11, 10, 9, 8)]
    assert S.match_carriers({"onset_rate": 11.0, "pitch_median": 111.0}, list(reversed(pool))) == \
        S.match_carriers({"onset_rate": 11.0, "pitch_median": 111.0}, pool)
    tie = [dict(r, onset_rate=0.0, pitch_median=100.0) for r in pool] + [dict(pool[0], id="made-up-x",
                                                                              onset_rate=50.0)]
    a = S.match_carriers({"onset_rate": 0.0, "pitch_median": 100.0}, tie)
    assert a == S.match_carriers({"onset_rate": 0.0, "pitch_median": 100.0}, tie)       # the seeded order: stable
    assert a != S.match_carriers({"onset_rate": 0.0, "pitch_median": 100.0}, tie, seed=1)
    with pytest.raises(SystemExit):
        S.match_carriers({"onset_rate": 0.0}, _pool(12, 3))


def test_between_moves_continuous_dims_and_takes_the_nearer_end_otherwise():
    a = {"amp/gain": "2", "eq/freq": "100", "drive1/drive1Active": "false", "cab/mic": "1", "only/a": "x"}
    b = {"amp/gain": "8", "eq/freq": "10000", "drive1/drive1Active": "true", "cab/mic": "3", "only/b": "y"}
    third = S.between(a, b, SPECS, 1 / 3)
    assert float(third["amp/gain"]) == pytest.approx(4.0)
    assert float(third["eq/freq"]) == pytest.approx(100.0 * 100.0 ** (1 / 3), rel=1e-5)     # a third in log space
    assert third["drive1/drive1Active"] == "false" and third["cab/mic"] == "1"
    assert third["only/a"] == "x" and third["only/b"] == "y"
    two = S.between(a, b, SPECS, 2 / 3)
    assert float(two["amp/gain"]) == pytest.approx(6.0) and two["drive1/drive1Active"] == "true" and two["cab/mic"] == "3"
    assert float(S.between(a, b, SPECS, 0.0)["amp/gain"]) == 2.0 and float(S.between(a, b, SPECS, 1.0)["amp/gain"]) == 8.0
    with pytest.raises(ValueError):
        S.between(a, b, SPECS, 1.5)


# --- the search's rules ------------------------------------------------------------------------------------------------------

def test_the_start_tolerances_and_within():
    assert S.START_TOLS == {o: 0.005 for o in S.OBJECTIVES}
    assert S.start_tol_from_repeats([(1.0, 1.0), (2.0, 2.0)]) == (0.005, True)
    tol, exact = S.start_tol_from_repeats([(1.0, 1.001), (2.0, 2.0)])
    assert not exact and tol == 0.005                                        # 2 x 0.001 under the base
    tol, _ = S.start_tol_from_repeats([(1.0, math.exp(0.01))])
    assert tol == pytest.approx(0.02)
    with pytest.raises(SystemExit):
        S.start_tol_from_repeats([(1.0, float("nan"))])
    assert S.start_tol("ts-embed") == 0.005 and S.start_tol("ts-embed", {"start_tols": {"ts-embed": 0.02}}) == 0.02
    assert S.within(1.004, 1.0, 0.005) and not S.within(1.006, 1.0, 0.005) and S.within(1.006, 1.0, 0.01)
    assert not S.within(float("inf"), 1.0, 0.1) and not S.within(1.0, 0.0, 0.1)


def test_the_fallback_record_and_the_entry_takes_it():
    sha = "a" * 64
    rec = S.fallback_record(S.FALLBACK_REASONS[1], sha)
    assert rec == {"fallback": "start", "reason": "the start check missed", "preset_sha256": sha}
    with pytest.raises(SystemExit):
        S.fallback_record("made up", sha)
    with pytest.raises(SystemExit):
        S.fallback_record(S.FALLBACK_REASONS[0], "abc")
    board = {"songs": [{"tag": B.tag("made-up-unit-1"), "kind": "built", "status": "open"}]}
    pre = {B.tag("made-up-unit-1"): sha}
    e = B.entry_doc(S.SEARCH, "made up", "b" * 40, "2026-12-01", "all", True, None, pre)
    e["fallbacks"] = {B.tag("made-up-unit-1"): rec}
    assert B.entry_refusal(e, board) is None                                 # the extra key is accepted


# --- the power table (numpy) ---------------------------------------------------------------------------------------------------

def test_the_screen_power_table_is_held():
    pytest.importorskip("numpy")
    got = S.screen_power_table()
    assert set(got) == set(S.SCREEN_POWER_FIGURES)
    for k, v in S.SCREEN_POWER_FIGURES.items():
        assert got[k][0] == pytest.approx(v[0], abs=S.SCREEN_POWER_TOL), k
        assert got[k][1] == pytest.approx(v[1], abs=S.SCREEN_POWER_TOL), k
    assert round(S.screen_edge(20), 2) == 0.12                              # "a mean of about 0.12 at the edge"
    assert S.SCREEN_POWER_FIGURES[(0.5, 0.0, 20)][0] > 0.9 > 0.1 > S.SCREEN_POWER_FIGURES[(0.5, 0.0, 20)][1]


# --- the declaration and the docs --------------------------------------------------------------------------------------------

def _ledger_entry():
    doc = json.loads((REPO / B.LEDGER_PATH).read_text())
    return next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)


def test_the_declaration_is_in_the_ledger_and_matches_the_code():
    e = _ledger_entry()
    d = e[S.KEY_SEARCH]
    for k, v in S.search_declaration().items():
        assert d[k] == v, k
    assert set(d["amendments"]) == {str(i) for i in range(1, 11)}
    assert set(d["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    assert "109abb4c8b0e979c4372ffe8a9290de28786a3a060b89613d247ee0a4fcbaa3a" in d["plan"]
    assert d["read"]["table"]["order"] == [c["code"] for c in S.BRDS_TABLE]
    assert d["screen"]["table"]["order"] == [c["code"] for c in S.BRDS_SCREEN_TABLE_V1]   # as declared
    assert d["transfer"]["table"]["order"] == [c["code"] for c in S.BRDS_TRANSFER_TABLE]
    ks = list(e)
    assert ks.index(S.KEY_SEARCH) > ks.index(B.KEY_READ_MODEL_OUT)
    assert all(ks.index(k) > ks.index(S.KEY_SEARCH) for k in S.SEARCH_KEYS[1:] if k in e)   # later seals come after


def test_the_amendment_is_in_the_ledger_after_the_declaration_and_matches_the_code():
    e = _ledger_entry()
    d = e[S.KEY_AMEND]
    for k, v in S.amendment_declaration().items():
        assert d[k] == v, k
    ks = list(e)
    assert ks.index(S.KEY_AMEND) > ks.index(S.KEY_SEARCH)
    assert ks.index(S.KEY_AMEND) < min([ks.index(k) for k in (S.KEY_SCREEN_RECORDS, S.KEY_SCREEN_OUT) if k in e] or
                                       [len(ks)])                           # before the screen's records and read
    assert d["screen_table"]["declared_v1"] == [c["code"] for c in S.BRDS_SCREEN_TABLE_V1]
    assert "BRDS-screen-amp" in d["screen_table"]["order"] and S.screen_table_problems() == []
    assert d["calls"]["screen_draw"]["need"] == {"clean": 12, "crunch": 8}
    assert B.leaks(json.dumps(d)) == []


def test_the_12_8_power_table_recomputes():
    pytest.importorskip("numpy")
    for (g, sg), v in S.SCREEN_POWER_FIGURES_12_8.items():
        got = S.screen_power(20, g, sg, split=(12, 8))
        assert got[0] == pytest.approx(v[0], abs=S.SCREEN_POWER_TOL) and got[1] == pytest.approx(v[1],
                                                                                                abs=S.SCREEN_POWER_TOL)
    with pytest.raises(ValueError):
        S.screen_power(20, 0.0, 0.0, draws=10, split=(12, 7))


def test_the_twin_declares_t4_and_stays_public_safe():
    doc = (REPO / B.PLAN).read_text()
    assert B.leaks(doc) == []
    t4 = doc[doc.index("## T4: brd-search"):]
    for w in ("brd-search", "brds-1", "phase_board_search", "ts-embed", "ts-hand", "ts-both", "ts-embed-oof",
              "matched-4", "fixed-2", "band-prior", "BRDS-screen-void", "BRDS-screen-inverted", "BRDS-screen-conflict",
              "BRDS-screen-pass", "BRDS-screen-other", "BRDS-screen-chance", "BRDS-transfer-fooled",
              "BRDS-transfer-go", "BRDS-held", "BRDS-void", "BRDS-above", "BRDS-split", "BRDS-unknown", "BRDS-below",
              "rho_wrong", "Holm", "home ground", "fallback", "33.2", str(S.SCREEN_SEED), str(S.CARRIER_SEED)):
        assert w in t4, w
    assert "brd-search" in (REPO / "docs" / "DOCS-INDEX.md").read_text()
    assert "T4" in (REPO / "docs" / "ROADMAP.md").read_text()[:6000]
