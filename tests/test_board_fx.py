"""brd-fx's declaration (`learn/board_fx.py`, unit U0): the names free before it, the tables' guards and their cells on
their edges, the block rule (N1 sync to free, N2 fixed off, Q3's reduced level), the dev and page draws (B2, B7, N5) and
the page size, the FXK, FXW, SET and brde-1 outcomes, the grid against the installed factory folder, and the ledger and
the docs equal to the code. Test songs and files are plainly made up."""

import json
import math
import pathlib

import pytest

from learn import board as B
from learn import board_fx as F

REPO = pathlib.Path(__file__).resolve().parents[1]


def _ledger_entry():
    doc = json.loads((REPO / B.LEDGER_PATH).read_text())
    return next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)


# --- names and guards ---------------------------------------------------------------------------------------------------

def test_the_names_were_free_before_the_declaration():
    e = _ledger_entry()
    ks = list(e)
    before = json.dumps({k: e[k] for k in ks[:ks.index(F.KEY)]})
    for n in F.NAMES_GREPPED:
        if n == "brd-fx":                                   # forward references only (T5 named it)
            continue
        assert n not in before, n
    assert F.READ == "brde-1" and F.PAIR == ("brd-fx", "brd-prod") and F.KEY == "phase_board_fx"
    assert len(set(F.FX_KEYS)) == len(F.FX_KEYS) and all(k.startswith("phase_board_") for k in F.FX_KEYS)
    assert F.SEED_DEV == B.BOARD_SEED + 10 and F.SEED_PAGE == B.BOARD_SEED + 11


def test_every_table_guard_passes_and_fails_on_a_removed_cell():
    assert F.fxk_table_problems() == [] and F.fxw_table_problems() == [] and F.set_table_problems() == []
    assert B.brde_table_problems() == []
    for table, states in ((F.FXK_EFFECT_TABLE, F.fxk_effect_states()), (F.FXK_RUN_TABLE, F.fxk_run_states())):
        for i in range(len(table)):
            assert B.table_problems(table[:i] + table[i + 1:], (F.UNCHANGED,), states), i
    assert all(c["best"] == F.UNCHANGED for t in (F.FXK_EFFECT_TABLE, F.FXK_RUN_TABLE, F.FXW_TABLE, F.SET_TABLE)
               for c in t)


# --- the block rule -----------------------------------------------------------------------------------------------------

TABLES = ({"13": "1/4", "14": "1/8"}, {"5": "1/8", "6": "1/16"})


def _factory(**over):
    s = {"reverb/reverbActive": "true", "reverb/reverbMix": "0.4", "reverb/reverbDecay": "2.5",
         "delay/delayActive": "true", "delay/delayTime": "350", "delay/delaySync": "1", "delay/delaySyncNote": "13",
         "delay/delayTempo": "90", "delay/delayMix": "0.3", "delay/delayFeedback": "0.25", "delay/delayPingPong": "true",
         "delay/delayWidth": "80", "tremolo/tremoloActive": "true", "tremolo/tremoloDepth": "0.6",
         "tremolo/tremoloRate": "3", "tremolo/tremoloSync": "true", "tremolo/tremoloSyncNote": "5",
         "amp/gain": "7"}
    s.update(over)
    return s


def test_a_synced_block_runs_free_at_the_backings_tempo_folded_into_range():
    b = F.block_settings(_factory(), ["delay"], "shipped", tempo=120.0, tables=TABLES)
    assert b["delay/delayTime"] == "500" and b["delay/delaySync"] == "0"            # 1/4 at 120 bpm
    assert b["delay/delayPingPong"] == "false" and b["delay/delayWidth"] == "0"    # N2
    assert set(b) == {k for k in _factory() if k.startswith("delay/")} and "amp/gain" not in b
    slow = F.block_settings(_factory(), ["delay"], "shipped", tempo=40.0, tables=TABLES)
    assert slow["delay/delayTime"] == "750"                                      # 1500 ms folded by an octave
    own = F.block_settings(_factory(), ["delay"], "shipped", tempo=None, tables=TABLES)
    assert own["delay/delayTime"] == "666.667"                                   # the block's own delayTempo (90)
    free = F.block_settings(_factory(**{"delay/delaySync": "0"}), ["delay"], "shipped", 120.0, TABLES)
    assert free["delay/delayTime"] == "350"
    t = F.block_settings(_factory(), ["tremolo"], "shipped", tempo=120.0, tables=TABLES)
    assert t["tremolo/tremoloRate"] == "4" and t["tremolo/tremoloSync"] == "false"   # 1/8 at 120 bpm = 250 ms
    assert F.fold(0.5, 1, 10) == 1.0 and F.fold(25, 1, 10) == 6.25
    with pytest.raises(ValueError):
        F.fold(0, 1, 10)


def test_the_reduced_level_halves_the_amount_only():
    sh = F.block_settings(_factory(), ["reverb", "delay", "tremolo"], "shipped", 120.0, TABLES)
    rd = F.block_settings(_factory(), ["reverb", "delay", "tremolo"], "reduced", 120.0, TABLES)
    assert rd["reverb/reverbMix"] == "0.2" and rd["delay/delayMix"] == "0.15" and rd["tremolo/tremoloDepth"] == "0.3"
    assert {k for k in sh if sh[k] != rd[k]} == set(F.REDUCE)
    with pytest.raises(ValueError):
        F.block_settings(_factory(), ["reverb"], "loud", tables=TABLES)
    with pytest.raises(ValueError):
        F.block_settings(_factory(), ["doubler"], "shipped", tables=TABLES)


def test_the_wet_truth_is_the_dry_truth_with_the_block_and_the_section_on():
    dry = {k: ("false" if k.endswith("Active") else v) for k, v in _factory().items()}
    dry[F.SECTION_KEY] = "false"
    b = F.block_settings(_factory(), ["reverb"], "shipped", 120.0, TABLES)
    w = F.wet_settings(dry, b)
    assert F.effects_on(w) == ["reverb"] and w[F.SECTION_KEY] == "true" and w["amp/gain"] == "7"
    with pytest.raises(SystemExit, match="lacks"):
        F.wet_settings({k: v for k, v in dry.items() if k != "reverb/reverbDecay"}, b)
    with pytest.raises(SystemExit, match="time effects on"):
        F.wet_settings({**dry, "delay/delayActive": "true"}, b)


# --- the draws and the size -----------------------------------------------------------------------------------------------

def _pool(n_clean=18, n_crunch=33, n_reuse=13):
    rows = []
    for i in range(n_clean):
        rows.append({"tag": f"c{i:011x}", "root": "board", "cls": "clean", "amp": "a", "di": f"di-c{i}",
                     "session": "s1", "who": None, "fold": 2, "flag": i < 3, "reuse": False})
    for i in range(n_crunch):
        rows.append({"tag": f"k{i:011x}", "root": "dyn", "cls": "crunch", "amp": "a", "di": f"di-k{i}",
                     "session": "s2", "who": None, "fold": 2, "flag": False, "reuse": i < n_reuse})
    return rows


def _factory_set():
    out = {}
    for i in range(40):
        on = [("reverb", "delay", "tremolo")[j] for j in range(3) if (i >> j) & 1] or ["reverb"]
        out[f"Made-Up/{i}.xml"] = {F.SWITCH[e]: ("true" if e in on else "false") for e in F.EFFECTS}
    return out


def test_the_dev_draw_follows_its_rule():
    d = F.dev_draw(_pool(), _factory_set())
    assert F.dev_draw_refusal(d) is None and d == F.dev_draw(_pool(), _factory_set())
    assert sum(s["cls"] == "clean" for s in d["songs"]) == 8 and all(s["reuse"] for s in d["songs"]
                                                                       if s["cls"] == "crunch")
    for s in d["songs"]:
        assert set(s["effects"]) <= set(F.effects_on(_factory_set()[s["file"]]))
    assert sorted((o["cls"], o["effect"]) for o in d["oof"]) == [("clean", "delay"), ("clean", "reverb"),
                                                                  ("crunch", "delay"), ("crunch", "reverb")]
    bad = {**d, "songs": d["songs"][:-1] + [{**d["songs"][-1], "di": d["songs"][0]["di"]}]}
    assert F.dev_draw_refusal(bad) == "a DI file twice"
    with pytest.raises(SystemExit, match="distinct DI files"):
        F.dev_draw(_pool(n_reuse=5), _factory_set())


def test_the_page_draw_is_disjoint_from_dev_by_di_and_factory_file():
    pool, fac = _pool(), _factory_set()
    dev = F.dev_draw(pool, fac)
    p = F.page_draw(pool, dev, fac, 24, false_on=0.2)
    assert F.page_draw_refusal(p, dev) is None and p["n"] == 24 and p["n_dry"] == 8
    assert sum(s["form"] == "wet" for s in p["songs"]) == 16
    wet = [s for s in p["songs"] if s["form"] == "wet"]
    for cls in ("clean", "crunch"):
        lv = [s["level"] for s in wet if s["cls"] == cls]
        assert abs(lv.count("shipped") - lv.count("reduced")) <= 1
    low = F.page_draw(pool, dev, fac, 24, false_on=0.05)
    assert low["n_dry"] == 5                                                   # N4: 1:4 (round(24 / 5))
    clash = {**p, "songs": p["songs"] + [{**dev["songs"][0], "form": "wet"}]}
    assert "dev DI file" in F.page_draw_refusal(clash, dev)
    w0 = next(i for i, s in enumerate(p["songs"]) if s["form"] == "wet")
    same_file = {**p, "songs": [{**s, "file": dev["songs"][0]["file"]} if i == w0 else s
                                for i, s in enumerate(p["songs"])]}
    assert "factory file" in F.page_draw_refusal(same_file, dev)


def test_the_page_size():
    assert F.page_size(0.9, 0.2, 51) == (24, pytest.approx(2 / 3 * 0.9 + 1 / 3 * 0.2))
    n, r = F.page_size(0.3, 0.05, 51)
    assert r == pytest.approx(0.8 * 0.3 + 0.2 * 0.05) and math.ceil(13 / r) == 52 and n == 51   # capped by the pool
    assert F.page_size(0.0, 0.0, 51)[0] == 24 and F.page_size(0.3, 0.05, 40)[0] == 40


# --- the outcomes -----------------------------------------------------------------------------------------------------------

def _stem(v, e=None, ve=None):
    st = {f: v for f in F.FEATURE.values()}
    if e:
        st[F.FEATURE[e]] = ve
    return {"stem": st}


def _songs(e, seps, wet_mean=-0.1, n_other=2, feat_up=True):
    """e's songs (the J0 separation g_dry - g_wet given) and songs of another kind (no J0 for e)."""
    out = []
    other = "tremolo" if e != "tremolo" else "reverb"
    for i, s in enumerate(seps):
        g_w = wet_mean
        g_d = g_w + s
        out.append({"tag": f"s{i}", "effects": [e], "dropped": False,
                    "j0": {"wet": {"base": 1.0, e: math.exp(g_w)}, "dry": {"base": 1.0, e: math.exp(g_d)}},
                    "feat": {"wet": _stem(0.2, e, 1.0 if feat_up else 0.0), "dry": _stem(0.2, e, 0.5)}})
    for i in range(n_other):
        out.append({"tag": f"o{i}", "effects": [other], "dropped": False,
                    "j0": {"wet": {"base": 1.0, other: 1.0}, "dry": {"base": 1.0, other: 1.0}},
                    "feat": {"wet": _stem(0.2), "dry": _stem(0.2)}})
    return out


def test_fxk_cells_on_their_edges():
    on_edge = F.fxk_effect_row("delay", _songs("delay", [0.10, 0.10, 0.10], feat_up=False))
    assert on_edge["code"] == "FXK-loop"
    under = F.fxk_effect_row("delay", _songs("delay", [0.099, 0.099, 0.099], feat_up=False))
    assert under["code"] == "FXK-off" and not under["j0"]["passes"]
    wet_up = F.fxk_effect_row("delay", _songs("delay", [0.2, 0.2, 0.2], wet_mean=0.01, feat_up=False))
    assert wet_up["code"] == "FXK-off"                                           # the judge must prefer the effect
    direct = F.fxk_effect_row("delay", _songs("delay", [0.0, 0.0, 0.0]))
    assert direct["code"] == "FXK-direct" and direct["feature"]["auc"] == 1.0
    trem = F.fxk_effect_row("tremolo", _songs("tremolo", [0.5, 0.5, 0.5], feat_up=False))
    assert trem["code"] == "FXK-off" and not trem["j0"]["allowed"]              # tremolo is never read by J0
    thin = F.fxk_effect_row("reverb", _songs("reverb", [0.5, 0.5]))
    assert thin["code"] == "FXK-thin"
    songs = _songs("delay", [0.2, 0.2, 0.2])
    out = F.fxk_outcome(songs)
    assert out["code"] == "FXK-go" and out["passing"] == ["delay"] and out["modes"]["delay"] == "loop"
    assert F.fxk_outcome(_songs("delay", [0.0, 0.0, 0.0], feat_up=False))["code"] == "FXK-none"
    assert F.fxk_outcome([], stopped="the tail check failed")["code"] == "FXK-stopped"


def test_fxw_and_set_cells():
    assert F.fxw_outcome([("a", 0.3), ("b", 0.4)])["code"] == "FXW-thin"
    assert F.fxw_outcome([("a", 0.3), ("b", 0.4), ("c", 0.35), ("d", 0.32)])["code"] == "FXW-pushes"
    assert F.fxw_outcome([("a", -0.3), ("b", 0.4), ("c", 0.05), ("d", 0.0)])["code"] == "FXW-none"
    assert F.set_outcome({"delay": {"mean": -0.01}, "reverb": None})["code"] == "SET-lean"
    assert F.set_outcome({"delay": {"mean": 0.02}, "reverb": None, "tremolo": None})["code"] == "SET-none"
    tal = F.tally({"ac20EQ/ac20EQBand1": "-12", "ac20EQ/ac20EQBand2": "12", "parameters/gateActive": "true"}, "ac20")
    assert tal["bands_at_12"] == 2 and tal["band1_le_minus11"] and tal["gate"] and not tal["compressor"]


def test_brde_stopped_held_and_thin_and_the_one_letter_keep():
    assert F.brde_outcome([], 0, stopped=True)["code"] == "BRDE-stopped"
    assert F.brde_outcome([], 0, held=True)["code"] == "BRDE-held"
    out = F.brde_outcome([], 0, sim_draws=0)
    assert out["code"] == "BRDE-thin" and out["transfer_limits"] == F.TRANSFER_LIMITS
    keep = F.one_letter_keep([f"t{i}" for i in range(7)])
    assert len(keep) == F.ONE_LETTER_MAX and keep == F.one_letter_keep([f"t{i}" for i in range(7)][::-1])
    assert F.all_songs_row([], ["a", "b"])["share"] == 0.5


def test_the_hold_leaves_the_tremolo_flagged_songs_out():
    fx = {f"t{i}": {"j0_by_half": {"B": 1.2}, "preroll_s": 0.0} for i in range(4)}
    prod = {f"t{i}": {"j0_by_half": {"B": 1.0}, "preroll_s": 0.0} for i in range(4)}
    got = F.hold_rule(fx, prod, list(fx), flagged=["t0"])               # no escape (the code review's NB 12)
    assert got["flagged_out"] == ["t0"] and got["cites"] == list(B.BRDE_HOLD_CITES)


def test_the_hold_refuses_letters_at_different_prerolls():
    """phase_board_fx_tail_amend: X's output depends on the preroll, so both letters of a song use one."""
    fx = {f"t{i}": {"j0_by_half": {"B": 1.2}, "preroll_s": 0.0} for i in range(4)}
    prod = {f"t{i}": {"j0_by_half": {"B": 1.0}, "preroll_s": 0.0} for i in range(4)}
    prod["t2"]["preroll_s"] = 6.0
    with pytest.raises(SystemExit, match=r"different or unrecorded prerolls on \['t2'\]"):
        F.hold_rule(fx, prod, list(fx))
    assert F.hold_rule(fx, prod, list(fx), flagged=["t2"])["flagged_out"] == ["t2"]   # a song left out is not read
    del fx["t1"]["preroll_s"]
    with pytest.raises(SystemExit, match="t1"):
        F.hold_rule(fx, prod, list(fx), flagged=["t2"])
    assert F.preroll_refusal({"a": (6.0, 6)}) is None and "a" in F.preroll_refusal({"a": (6.0, None)})


def test_one_preroll_is_0_s_and_the_tail_amendment_is_in_the_ledger():
    assert F.PRE_COMPARE_S == 0.0
    e = _ledger_entry()
    ks = list(e)
    assert e[F.KEY_TAIL_AMEND] == {**F.tail_amend_doc(), **{k: e[F.KEY_TAIL_AMEND][k] for k in (
        "declared", "tail_pre_amend_sha256")}}
    assert ks.index(F.KEY_TAIL_AMEND) > ks.index(F.KEY_DRAW) > ks.index(F.KEY_AMEND)
    assert F.KEY_TAIL_AMEND not in F.FX_KEYS
    assert e[F.KEY_TAIL_AMEND]["tail_pre_amend_sha256"].startswith("039aa718")
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(e[F.KEY_TAIL_AMEND]), patterns=hexless) == []


def test_the_grid_is_the_installed_factory_folders():
    if not pathlib.Path(F.FACTORY).exists():
        pytest.skip("no X factory folder on this machine")
    pytest.importorskip("numpy")
    fac = F.load_factory()
    assert len(fac) == 108
    assert F.grid_from(fac) == F.GRID


# --- the ledger and the docs --------------------------------------------------------------------------------------------------

def test_the_declaration_is_in_the_ledger_and_matches_the_code():
    """phase_board_fx stays as first declared (append-only); the code matches phase_board_fx_amend, the declaration as
    amended after the code review."""
    e = _ledger_entry()
    first = e[F.KEY]
    assert first["keys"]["this"] == F.KEY and first["declared"]["renders"] == 0
    d = e[F.KEY_AMEND]
    for k, v in F.declaration().items():
        assert d[k] == v, k
    ks = list(e)
    assert ks.index(F.KEY) > ks.index("phase_product_crunch_route_u3")
    assert ks.index(F.KEY_AMEND) == ks.index(F.KEY) + 1
    assert all(ks.index(k) > ks.index(F.KEY_AMEND) for k in F.FX_KEYS[2:] if k in e)
    assert d["amends"] == F.KEY and d["keys"]["this"] == F.KEY_AMEND and d["code_review_sha256"].startswith("1cf7c2f5")
    assert set(d["amendment"]["binding"]) == {"1", "2", "3"}
    assert set(d["amendment"]["non_binding_done"]) | set(d["amendment"]["non_binding_not_done"]) >= {
        str(i) for i in range(1, 13)}
    assert set(d["review"]) >= {f"B{i}" for i in range(1, 9)} | {f"N{i}" for i in range(1, 10)}
    assert set(d["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(d), patterns=hexless) == []
    assert d["plan_sha256"].startswith("1b293049") and d["review_sha256"].startswith("66ac3c10")
    assert d["declared"]["renders"] == 0


def test_the_docs_name_the_entry_its_read_and_its_tables():
    doc = (REPO / B.PLAN).read_text()
    assert B.leaks(doc) == []
    sec = doc[doc.index("## brd-fx: effects set from the song"):]
    for w in ("brd-fx", "brd-prod", "brde-1", "phase_board_fx", "FXK-loop", "FXK-direct", "FXK-off", "FXK-thin",
              "FXK-none", "FXK-go", "FXK-stopped", "FXW-pushes", "SET-lean", "SET-none",
              *[c["code"] for c in B.BRDE_TABLE], "wet twin", "B1", "B2", "B7", "N7", "Q3", "x0.5", "alone"):
        assert w in sec, w
    road = (REPO / "docs" / "ROADMAP.md").read_text()
    assert "brd-fx" in road and "brde-1" in road
    assert "board_fx" in (REPO / "docs" / "DOCS-INDEX.md").read_text()


# --- the code review's fixes (2026-12-08) -------------------------------------------------------------------------------------

@pytest.mark.parametrize("bad", [math.inf, math.nan, 0.0, -1.0, None])
def test_a_non_finite_j0_drops_the_song_and_never_passes_fxk(bad):
    """Binding 3: an inf on a dry form's P0 + e made the mean +inf, a pass while the wet mean was below 0."""
    songs = _songs("delay", [0.0, 0.0, 0.0, 0.0], feat_up=False)
    assert F.fxk_effect_row("delay", songs)["code"] == "FXK-off"
    songs[0]["j0"]["dry"]["delay"] = bad
    row = F.fxk_effect_row("delay", songs)
    assert row["code"] == "FXK-off" and row["songs"] == 3 and row["non_finite_j0"] == 1
    assert math.isfinite(row["j0"]["separation"]["mean"])
    assert F.j0_bad(songs[0]) and not F.j0_bad(songs[1]) and F.j0_bad({"j0": {}})
    songs[0]["j0"]["dry"]["delay"] = 1.0
    songs[0]["j0"]["wet"]["base"] = bad
    assert F.fxk_effect_row("delay", songs)["non_finite_j0"] == 1


def test_three_songs_with_one_non_finite_are_thin_not_a_pass():
    songs = _songs("delay", [0.2, 0.2, 0.2])
    songs[0]["j0"]["dry"]["delay"] = math.inf
    row = F.fxk_effect_row("delay", songs)
    assert row["songs"] == 2 and row["code"] == "FXK-thin" and row["non_finite_j0"] == 1
    assert row["j0"]["g_wet"] is not None                                 # the wet mean's interval beside


def test_the_grid_reaches_the_shipped_upper_quartile():
    pytest.importorskip("numpy")
    for e, k in (("reverb", "reverb/reverbMix"), ("delay", "delay/delayMix"), ("tremolo", "tremolo/tremoloDepth")):
        assert len(F.GRID[e][k]) == 4 and F.GRID[e][k][-1] > F.GRID[e][k][-2]
    fac = {f"f{i}": {"reverb/reverbActive": "true", "reverb/reverbMix": str(v), "reverb/reverbDecay": "2",
                     "delay/delayActive": "true", "delay/delayMix": str(v), "delay/delayFeedback": "0.3",
                     "tremolo/tremoloActive": "true", "tremolo/tremoloDepth": str(v)}
           for i, v in enumerate((0.2, 0.4, 0.6, 0.8))}
    g = F.grid_from(fac)
    for e, k in (("reverb", "reverb/reverbMix"), ("delay", "delay/delayMix"), ("tremolo", "tremolo/tremoloDepth")):
        assert len(g[e][k]) == 4 and g[e][k][-1] == 0.65                # the shipped 75th, not the pooled one
    assert len(g["reverb"]["reverb/reverbDecay"]) == 3 and len(g["delay"]["delay/delayFeedback"]) == 2


def test_the_draw_counts_delays_outside_the_range():
    songs = [{"tag": "a", "effects": ["delay"], "block": {"delay/delayTime": "900"}},
             {"tag": "b", "effects": ["delay"], "block": {"delay/delayTime": "400"}},
             {"tag": "c", "effects": ["reverb"], "block": {}},
             {"tag": "d", "effects": ["delay", "reverb"], "block": {"delay/delayTime": "40"}}]
    got = F.delay_out_of_range(songs)
    assert got["count"] == 2 and got["tags"] == ["a", "d"] and got["range_ms"] == list(F.DELAY_RANGE_MS)


def test_the_dev_outcome_and_the_freeze_are_sealed_and_the_code_is_the_frozen_setters():
    from learn import board_fx_set as FS

    e = _ledger_entry()
    ks = list(e)
    out, fz = e[F.KEY_DEV_OUT], e[F.KEY_FREEZE]
    assert out["sha256"].startswith("d9c2c310") and out["code"] == "SET-lean" and out["audit_sha256"]
    assert set(out["corrections"]) == {str(i) for i in range(1, 7)} and out["catch_rate"] == F.CATCH_RULE
    assert ks.index(F.KEY_FREEZE) == ks.index(F.KEY_DEV_OUT) + 1 > ks.index(F.KEY_DEV) + 1
    assert fz["set_dev_sha256"] == out["sha256"] and fz["thresholds_sha256"] == out["thresholds_sha256"]
    assert fz["thresholds"]["delay"] == "never" and fz["thresholds"]["reverb"] == pytest.approx(0.0031025718801628186)
    assert fz["thresholds"]["tremolo"] == pytest.approx(22.123517634232293)
    assert FS.freeze_refusal(fz) is None                     # the setter's files are the frozen ones
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(out), patterns=hexless) == [] and B.leaks(json.dumps(fz), patterns=hexless) == []


def test_the_page_size_catch_rate_is_per_wet_form():
    """CATCH_RULE (the dev audit's correction 6): a wet form with two effects set counts once; dry forms give false-on."""
    plan = {"forms": [{"form": f, "of": of} for f, of in (("w1", "wet"), ("w2", "wet"), ("w3", "wet"), ("w4", "wet"),
                                                            ("d1", "dry"), ("d2", "dry"))]}
    rows = [{"form": "w1", "set": ["reverb", "delay"]}, {"form": "w2", "set": []}, {"form": "w3", "set": ["tremolo"]},
            {"form": "w4", "set": []}, {"form": "d1", "set": []}, {"form": "d2", "set": ["reverb"]}]
    assert F.dev_page_rates(plan, rows) == (0.5, 0.5)
    with pytest.raises(SystemExit):
        F.dev_page_rates(plan, rows[:4])
    assert "per wet form" in F.CATCH_RULE


def test_the_page_draw_counts_tremolo_rates_outside_the_range():
    """The FXK audit's correction 7: a free-running tremolo keeps its shipped rate (15 Hz on a dev block)."""
    songs = [{"tag": "a", "effects": ["tremolo"], "block": {"tremolo/tremoloRate": "15"}},
             {"tag": "b", "effects": ["tremolo"], "block": {"tremolo/tremoloRate": "3.5"}},
             {"tag": "c", "effects": ["delay"], "block": {"tremolo/tremoloRate": "20"}},
             {"tag": "d", "effects": ["tremolo"], "block": {"tremolo/tremoloRate": "0.5"}}]
    got = F.tremolo_out_of_range(songs)
    assert got == {"count": 2, "tags": ["a", "d"], "range_hz": list(F.TREMOLO_RANGE_HZ)}


def test_the_fxk_outcome_is_sealed_with_its_audit_and_the_audit_amendment_matches_the_code():
    e = _ledger_entry()
    ks = list(e)
    out = e[F.KEY_FXK_OUT]
    assert out["sha256"].startswith("ade3d5d8") and out["code"] == "FXK-go"
    assert out["audit_sha256"] and out["plan_sha256"].startswith("e039e5ad")
    assert {r: c["code"] for r, c in out["effects"].items()} == {"reverb": "FXK-loop", "delay": "FXK-loop",
                                                                  "tremolo": "FXK-direct"}
    am = e[F.KEY_FXK_AUDIT]
    assert am == {**F.fxk_audit_doc(), **{k: am[k] for k in ("declared", "audit_sha256", "fxk_outcome_sha256")}}
    assert am["audit_sha256"] == out["audit_sha256"] and am["fxk_outcome_sha256"] == out["sha256"]
    assert set(am["corrections"]) == {str(i) for i in range(1, 8)} and am["renders"] == 0
    assert ks.index(F.KEY_FXK_AUDIT) == ks.index(F.KEY_FXK_OUT) + 1 > ks.index(F.KEY_TAIL_AMEND) + 1
    assert F.KEY_FXK_AUDIT not in F.FX_KEYS and F.ONE_SONG in am["corrections"]["1"]
    hexless = tuple(p for p in B.PATH_PATTERNS if "0-9a-f" not in p)
    assert B.leaks(json.dumps(out), patterns=hexless) == [] and B.leaks(json.dumps(am), patterns=hexless) == []


def test_the_dev_list_is_sealed_after_the_fxk_outcome():
    e = _ledger_entry()
    ks = list(e)
    dev = e[F.KEY_DEV]
    assert dev["sha256"].startswith("ff18ae7e") and dev["fxk_outcome_sha256"] == e[F.KEY_FXK_OUT]["sha256"]
    assert ks.index(F.KEY_DEV) > ks.index(F.KEY_FXK_AUDIT)
    assert dev["counts"] == {"songs": 14, "search": 20, "reused": 8} and len(set(dev["search"]) & set(dev["reused"])) == 0
    assert dev["modes"] == {"reverb": "loop", "delay": "loop", "tremolo": "direct"}


def _fx_card(i, fx_rank, cls="crunch"):
    item = {"id": f"i{i}", "letters": {"A": [F.FX], "B": [F.PROD]} if i % 2 else {"A": [F.PROD], "B": [F.FX]}}
    heard = {F.FX: {"rank": fx_rank, "close": 2}, F.PROD: {"rank": 3 - fx_rank, "close": 1}}
    return {"tag": f"t{i:011x}", "kind": "built", "cls": cls, "artist": None, "repeat": False, "item": item,
            "heard": heard, "j0": {F.FX: 0.9, F.PROD: 1.0}}


def test_brde_outcome_reads_the_alone_split_and_the_class_counts_beside():
    cards = [_fx_card(i, 1, "clean" if i < 3 else "crunch") for i in range(10)]
    plain = F.brde_outcome(cards, 10, sim_draws=0)
    out = F.brde_outcome(cards, 10, sim_draws=0, alone={"i0": True, "i4": True})
    assert out["code"] == plain["code"] and out["rows"] == plain["rows"]        # the aid never touches the cell
    assert out["beside"]["alone_used"]["cards"] == 2 and out["beside"]["alone_not_used"]["cards"] == 8
    assert "alone_used" not in plain["beside"]
    assert out["beside"]["class_counts"] == {"clean": 3, "crunch": 7} and out["beside"]["class_note"] == F.CLASS_NOTE
    assert F.brde_outcome(cards, 10, sim_draws=0, alone={})["beside"]["alone_used"] is None
    assert any("backing sessions" in t for t in F.TRANSFER_LIMITS) and "backing sessions" in F.PAGE_RULE
