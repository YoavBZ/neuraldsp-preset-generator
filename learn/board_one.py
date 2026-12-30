"""brd-one: one route for every song, the class picked from the song (the released-next plan, 2026-12-15, with its
review's binding amendments A1-A7 and the user's answers of 2026-12-16; ledger `board` `phase_board_one`). The pure
core and the declaration (unit U0); Phase 0's runner is `learn/board_one_check.py` (U1).

    $MAIN -m learn.board_one table              # the tables and their guards (zero renders)
    $MAIN -m learn.board_one declare            # phase_board_one's body, as JSON (zero renders)
    $MAIN -m learn.board_one power --cards N    # brdu-2's power at N cards (board.power; numpy)

**The entry, brd-one** (only steps 1 and 3 are new):
1. **The class from the song (A1).** brd-model's answers for both classes on each of the three amps (6 candidates),
   each rendered through the same four stock DIs (both classes' pairs: 24 fresh renders a song). The class is the one
   whose best amp has the least mean cosine distance to the song's stem over the four (`pick_amp_class`); within that
   class the amp is picked as shipped, on the class's own two DIs (`own_amp_pick`, `product_path.pick_amp`), so
   today's amp pick is kept wherever the class does not flip. Phase 0 reads whether this beats a coin on the built
   songs, within each class (A2, `CLP_TABLE`); if not, the class stays research's.
2. **The rebuilt guitar.** October C′ fold 2, as shipped. The default X-LANCE stem. (A4: no carrier or stem check.)
3. **One levelling.** Loudness only (`board_dyn.LEVELLINGS` "lufs") for every song; the average-guitar re-EQ goes.
   Phase 0 prices it on brda-1's 19 clean songs first (A3, `sfl-october`, `OCL_TABLE`); a cost goes to a decision agent
   (the user's Q5, 2026-12-16), which picks between the two options `PARTS_TABLE` codes.
4. **The search.** The product's, unchanged, behind one seam (`chain(search=...)`; `product_search` here), so another
   search can be swapped in for Phase 1 without touching Phase 0 (a separate search review is under way).
5. **After the search.** The shipped steps (0.7.140: the trim-back at 0.05, the level condition, the output level).
6. **The fallback.** Every declared failure gives brd-model's preset for the picked class, with its reason (A7: the
   picked class is passed to every class-keyed step).

The read **brdu-2**: the user's ear on their own songs, brd-one against brd-model for research's class (A7), blind
letters, level-matched (`BRDU2_TABLE`). Old songs whose pair is the one brdu-1 heard carry their answer forward
(A5, `CARRY_TABLE`). The level recording (LVL) is cut: the user, 2026-12-16, "not needed".

Standard library at import; numpy, the product's and the board's modules are imported where used. Tests:
tests/test_board_one.py.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

# --- names (grepped unused in learn, tests, scripts, docs, skills, reference, the ledger and the handover folder, 2026-12-16)

ONE = "brd-one"
READ = "brdu-2"
MODEL, TAME = "brd-model", "brd-tame"
OPPONENT = MODEL                                   # A7: brd-model's stored preset for research's class (brdu-1's letter)
ROW_OCL = "sfl-october"                            # A3's row: October C′'s stored DI, LUFS-only, the product's chain
KEY = "phase_board_one"                            # this declaration (zero renders)
KEY_CHECK = KEY + "_check"                         # Phase 0's records (records.json's sha256), before the outcome
KEY_CHECK_OUT = KEY + "_check_outcome"             # Phase 0's outcome (outcome.json's sha256), after the audit
KEY_DECISION = KEY + "_check_decision"             # only on OCL-cost: the decision agent's option, sealed
KEY_RELEASED = KEY + "_released"                   # Phase 1's records and the letters' key, before any install
KEY_BUILT = KEY + "_built"                         # Phase 3's records (the built songs, beside)
KEY_READ = "phase_board_read_" + READ
KEY_READ_OUT = KEY_READ + "_outcome"
KEYS = (KEY, KEY_CHECK, KEY_CHECK_OUT, KEY_DECISION, KEY + "_srch", KEY + "_srch_outcome", KEY_RELEASED, KEY_BUILT,
        KEY_READ, KEY_READ_OUT)
NAMES_GREPPED = ("brd-one", "brdu-2", "BRDU2", "CLP-", "OCL-", "PARTS-", "CARRY_TABLE", "phase_board_one",
                 "board_one", "board-one", "survey5", "srch-drive", "srch-cut", "DRV-", "SCUT-", "ONESRCH-",
                 "stored-form")
NAMES_TAKEN = {"the brdo, brdg, brdl and brdn page ids": "taken, each with its first page (the plan's grep)",
               "sfl-october": ("declared by phase_board_stemfit_lufs on brd-rebuild-2's clean songs and never run "
                               "(SFL-none); this key runs the same recipe on brda-1's 19 real-amp clean songs, under "
                               "OCL_TABLE, as the plan and its review name it"),
               "SFO": "taken (other uses in learn and docs): the A3 cell is OCL",
               "CUT_": "taken (other uses): the cost cut's cell is SCUT",
               "SEARCH-": ("taken (SEARCH-CHECK result labels in learn/scratch_notes.py and learn/scratch_exact.py; "
                           "the PR #730 review): the seam's cells are ONESRCH-")}
ROOT_DIR = "board-one"                             # <data>/board-one/
CHECK_DIR = "check"                                # Phase 0: <data>/board-one/check/
PAGE_DB = "survey5"                                # brdu-2's page db prefix (survey5/<song-id>), U3's

CLASSES = ("clean", "crunch")
CONF = 0.90                                        # the board's interval level
SCORE_TOL = 0.005                                  # board_tame.SCORE_TOL: the control row, |ln| on half B


def data_root(data=None):
    return pathlib.Path(data or "~/ndsp-presets").expanduser()


def root(data=None):
    return data_root(data) / ROOT_DIR


def check_root(data=None):
    return root(data) / CHECK_DIR


# --- the song sets ------------------------------------------------------------------------------------------------------------

BUILT = {                                          # Phase 0's class pick on known truth (A2), and A3's songs (brda-1)
    "brda-1": {"cls": "clean", "songs": 19, "what": "real-amp clean (brd-rebuild heard above brd-model 16/3/0)"},
    "brdd-1": {"cls": "crunch", "songs": 13, "what": "built crunch (brd-dyn heard above brd-model 8/3/2)"},
}
RELEASED_SETS = ("released", "released-2")         # brdu-1's 11 songs (board_tame.SONG_SETS), stored product runs
RELEASED_3 = {"songs": {}, "dir": None,
              "note": ("the slot for up to 9 more songs from the user, each named with its part (user yes, "
                       "2026-12-16; the list is to come); added with board_tame's song-set pattern in U2, each one "
                       "full product run")}
CHECK_SETS = ("brda-1", "brdd-1") + RELEASED_SETS  # Phase 0's class pick: 32 built, then 11 released


def released_songs():
    """{set: {tag: title}} of brdu-1's 11 songs (`board_tame.SONG_SETS`) and the released-3 slot (empty)."""
    from learn import board_tame as T

    out = {s: dict(T.SONG_SETS[s]["songs"]) for s in RELEASED_SETS}
    out["released-3"] = dict(RELEASED_3["songs"])
    return out


# --- step 1: the class from the song (A1; pure) -----------------------------------------------------------------------------

def cosine_distance(a, b):
    from learn import product_path as PA

    return PA.cosine_distance(a, b)


def mean_distance(stem_feat, feats, dis):
    """(Pure.) The mean cosine distance of the stem's features to one candidate's renders over the DIs `dis`.
    feats: {di: features}."""
    return sum(cosine_distance(stem_feat, feats[d]) for d in dis) / len(dis)


def pick_amp_class(stem_feat, render_feats, dis):
    """(Pure.) A1's class pick. render_feats: {cls: {amp: {di: features}}}, every candidate rendered through every DI
    of `dis` (the common set: both classes' stock pairs). Per class the amp with the least mean cosine distance over
    `dis`; the class whose best amp is nearer. Ties: `CLASSES` order (no class known to the pick, so none is
    preferred by it), marked. -> {"cls", "by_cls": {cls: {"amp", "dist"}}, "dist": {cls: {amp: d}}, "margin": the other
    class's best distance less the picked one's, "tie", "dis"}."""
    dis = list(dis)
    if len(set(dis)) != len(dis) or not dis:
        raise SystemExit(f"the common DI set {dis} is empty or repeats a DI")
    dist = {c: {a: mean_distance(stem_feat, f, dis) for a, f in sorted(render_feats[c].items())}
            for c in CLASSES if c in render_feats}
    if len(dist) != len(CLASSES):
        raise SystemExit(f"the class pick needs both classes' candidates, got {sorted(dist)}")
    for c in dist:
        if not all(isinstance(v, float) and math.isfinite(v) for v in dist[c].values()):
            raise SystemExit(f"a distance is not finite: {dist[c]}")
    best = {c: min(sorted(dist[c]), key=lambda a, c=c: dist[c][a]) for c in dist}
    cls = min(CLASSES, key=lambda c: dist[c][best[c]])
    other = next(c for c in CLASSES if c != cls)
    margin = dist[other][best[other]] - dist[cls][best[cls]]
    return {"cls": cls, "by_cls": {c: {"amp": best[c], "dist": dist[c][best[c]]} for c in CLASSES}, "dist": dist,
            "margin": margin, "tie": margin == 0.0, "dis": dis}


def own_amp_pick(stem_feat, render_feats, cls, own_dis):
    """(Pure.) The amp pick as shipped (`product_path.pick_amp`) within class `cls`, on that class's own two stock DIs
    `own_dis`. -> (amp, {amp: distance})."""
    from learn import product_path as PA

    return PA.pick_amp(stem_feat, {a: [f[d] for d in own_dis] for a, f in render_feats[cls].items()})


def classify(stem_feat, render_feats, common, own):
    """(Pure.) Step 1 whole: the class over the common DIs (`pick_amp_class`), then the amp within it on its own DIs
    (`own_amp_pick`). own: {cls: [its two DIs]}. -> pick_amp_class's dict with "amp" and "own_dist"."""
    p = pick_amp_class(stem_feat, render_feats, common)
    amp, d = own_amp_pick(stem_feat, render_feats, p["cls"], own[p["cls"]])
    return {**p, "amp": amp, "own_dist": d}


# --- the exact interval (pure) ---------------------------------------------------------------------------------------------------

def _binom_cdf(k, n, q):
    return sum(math.comb(n, i) * q ** i * (1 - q) ** (n - i) for i in range(0, k + 1))


def exact_interval(k, n, conf=CONF):
    """(Pure.) The exact (Clopper-Pearson) two-sided interval of k successes in n, by bisection (the form of
    `scratch_search.clopper_pearson`). -> (lo, hi), or (None, None) when n is 0."""
    if n <= 0:
        return None, None
    if not 0 <= k <= n:
        raise SystemExit(f"{k} of {n}")
    a = (1 - conf) / 2

    def solve(f):
        lo, hi = 0.0, 1.0
        for _ in range(200):
            mid = (lo + hi) / 2
            if f(mid):
                lo = mid
            else:
                hi = mid
        return (lo + hi) / 2
    low = 0.0 if k == 0 else solve(lambda q: 1 - _binom_cdf(k - 1, n, q) < a)
    high = 1.0 if k == n else solve(lambda q: _binom_cdf(k, n, q) > a)
    return low, high


def fewest_above_half(n, conf=CONF):
    """(Pure.) The fewest right picks of n whose exact interval's lower end is above one half (None: none)."""
    return next((k for k in range(n + 1) if exact_interval(k, n, conf)[0] > 0.5), None)


# --- CLP: the class pick on known truth (A2) -----------------------------------------------------------------------------------

CLP_READS, CLP_OPEN, CLP_STOPPED = "CLP-reads", "CLP-open", "CLP-stopped"
CLP_RULE = ("per known class, the share of built songs whose picked class (pick_amp_class over the four stock DIs) is "
            "the known one: brda-1's 19 clean, brdd-1's 13 crunch, each with its exact 90% interval (Clopper-Pearson). "
            "CLP-reads only if the lower end is above one half within each class (A2: 'better than a coin', immune to "
            "the 19/13 balance); else CLP-open. The known class is read from the board record only after every pick "
            "is written")
CLP_TABLE = (
    {"code": CLP_STOPPED, "match": {"stopped": True},
     "when": "a coded stop (CLP_STOPS), stop.json written", "then": "to the orchestrator with stop.json; no cell",
     "best": OPPONENT},
    {"code": CLP_READS, "match": {"stopped": False, "clean_above": True, "crunch_above": True},
     "when": "the exact 90% interval's lower end above one half within both known classes",
     "then": "brd-one takes the class from the song (step 1)", "best": OPPONENT},
    {"code": CLP_OPEN, "match": ({"stopped": False, "clean_above": False}, {"stopped": False, "crunch_above": False}),
     "when": "either class's lower end at or under one half",
     "then": ("brd-one keeps research's class as the model's input (today's); with one levelling it is brd-tame with "
              "the LUFS step for every song. The plan goes on"), "best": OPPONENT},
)
CLP_STOPS = ("the stem's features differ between the two classes' answers (the pick's premise: the body reads no class)",
             "a stock render silent or failed (song_aug.lufs at or under -70)",
             "a distance that is not finite")


def clp_states():
    return [{"stopped": True}] + [{"stopped": False, "clean_above": a, "crunch_above": b}
                                  for a in (False, True) for b in (False, True)]


def clp_table_problems():
    from learn import board as B

    return B.table_problems(CLP_TABLE, (OPPONENT,), clp_states())


def clp_read(picks, known, conf=CONF):
    """(Pure.) CLP over the built songs. picks: {tag: picked class}; known: {tag: known class} (read after the picks).
    -> {"by_cls": {cls: {"n", "right", "share", "lo90", "hi90", "above", "wrong": [tags]}}, "state"}."""
    by = {}
    for c in CLASSES:
        tags = sorted(t for t in known if known[t] == c)
        missing = [t for t in tags if t not in picks]
        if missing:
            raise SystemExit(f"no pick for {missing}")
        right = [t for t in tags if picks[t] == c]
        lo, hi = exact_interval(len(right), len(tags), conf)
        by[c] = {"n": len(tags), "right": len(right), "share": len(right) / len(tags) if tags else None,
                 "lo90": lo, "hi90": hi, "above": lo is not None and lo > 0.5,
                 "wrong": sorted(set(tags) - set(right))}
    return {"by_cls": by, "state": {"stopped": False, **{f"{c}_above": by[c]["above"] for c in CLASSES}}}


# --- OCL: one levelling on the clean songs (A3; the row sfl-october) --------------------------------------------------------------

OCL_NONE, OCL_COST, OCL_OPEN, OCL_STOPPED = "OCL-none", "OCL-cost", "OCL-open", "OCL-stopped"
SHIPPED_ROW = "shipped"                            # product 0.7.140's clean preset: brd-tame Phase 1's trim-0.05
CONTROL_ROW = "control"                            # brda-1's stored brd-rebuild answer: the reproduction control
MODEL_ROW = "brd-model"                            # beside
OCL_ROWS = (CONTROL_ROW, SHIPPED_ROW, ROW_OCL, MODEL_ROW)
OCL_RULE = ("per brda-1 song ln(J0_B sfl-october / J0_B shipped) through the true DI (the realamp scorer, half B, both "
            "rendered in this run): sfl-october is brd-one's chain on the song's stored October C′ DI (the DI brda-1's "
            "carrier was built from) levelled by the LUFS step only, the product's search from brd-model's stored "
            "preset, the shipped steps and the output level; shipped is what product 0.7.140 ships on the same DI (the "
            "rule carrier): brd-tame Phase 1's trim-0.05 preset, sealed in phase_board_tame_trim_records. A song "
            "enters the deciding interval when its control reproduces within SCORE_TOL and sfl-october did not fall "
            "back for 'tame_reference' (B2's rule: a failed measurement, dropped and counted; beside, the read with it "
            "in as brd-model's preset). Every other fallback stays in as brd-model's preset: what brd-one ships. The "
            "90% t interval by song (product_stock.interval)")
OCL_TILT = ("the cell is tilted toward the rule: brda-1's true DIs are scored after song_bank.measure, the rule's own "
            "balance, so a preset fitted on a rule-balanced carrier is fitted to the card's DI; LUFS-only is not shown "
            "to cost on a player's own guitar by a cost here")
OCL_PREVIEW = {"rule_repro": "19 of 19 bit-exact", "lufs_carriers_pass": 17,
               "lufs_carriers_fail": ("537d2c324fa2", "f6524a629b7e"), "kind": "activity (a half under 0.8 active)",
               "source": ("the implementer's zero-render preview, 2026-12-16: board_dyn.carrier_check on the stored DIs; "
                          "the two fall back to brd-model in the row and stay in the read as brd-model's preset, what "
                          "brd-one would ship; the read over the songs both searched is beside")}
OCL_TABLE = (
    {"code": OCL_STOPPED, "match": {"stopped": True},
     "when": "a coded stop (OCL_STOPS), stop.json written", "then": "to the orchestrator with stop.json; no cell",
     "best": OPPONENT},
    {"code": OCL_OPEN, "match": {"stopped": False, "finite": False},
     "when": "no interval: under 2 deciding songs, or a number that is not finite",
     "then": "stop and report; the levelling is not set by this run", "best": OPPONENT},
    {"code": OCL_COST, "match": {"stopped": False, "finite": True, "lo_gt": True},
     "when": "LUFS-only decided worse by the score: the 90% interval wholly above 0 (the house's 'decided' wording)",
     "then": ("a decision agent picks one of PARTS_TABLE's two options, with this read, its tilt (OCL_TILT) and the "
              "ear wins it would put at risk (brda-1 16/3/0) beside: 'one' (the LUFS step for every song) or "
              "'switch' (songs picked clean keep the rule: one route, no argument, one internal switch). The user "
              "delegated it, 2026-12-16 (Q5). Sealed under phase_board_one_check_decision. Never gates the sitting"),
     "best": OPPONENT},
    {"code": OCL_NONE, "match": {"stopped": False, "finite": True, "lo_gt": False},
     "when": "no cost shown by the score: the interval not wholly above 0",
     "then": ("brd-one levels every song by the LUFS step. Beside: 'decided better' (the interval wholly under 0), "
              "'not readable by the score' (inside +-0.05), else 'not shown'"), "best": OPPONENT},
)
OCL_STOPS = ("levelling 'rule' on a song's stored DI does not give brda-1's stored carrier bit-exact (the DI is not the "
             "one brda-1 searched)",
             "a scored J0 that is not finite or not positive",
             "a song's stored files are not plan.json's")
DECIDED_BETTER, NOT_READABLE, NOT_SHOWN = "decided better", "not readable by the score", "not shown"


def ocl_state(read, stopped=False):
    """(Pure.) The features OCL reads off a 90% interval ({"mean", "lo90", "hi90"})."""
    if stopped:
        return {"stopped": True}
    m, lo, hi = (read or {}).get("mean"), (read or {}).get("lo90"), (read or {}).get("hi90")
    fin = all(isinstance(v, (int, float)) and math.isfinite(v) for v in (m, lo, hi))
    return {"stopped": False, "finite": fin, "lo_gt": bool(fin and lo > 0)}


def ocl_states():
    return [{"stopped": True}, {"stopped": False, "finite": False, "lo_gt": False}] + [
        {"stopped": False, "finite": True, "lo_gt": g} for g in (False, True)]


def ocl_table_problems():
    from learn import board as B

    return B.table_problems(OCL_TABLE, (OPPONENT,), ocl_states())


def ocl_beside_words(read):
    """(Pure.) OCL-none's words beside: decided better (hi under 0), not readable (inside +-0.05), else not shown."""
    lo, hi = (read or {}).get("lo90"), (read or {}).get("hi90")
    if hi is not None and hi < 0:
        return DECIDED_BETTER
    if lo is not None and hi is not None and -0.05 < lo and hi < 0.05:
        return NOT_READABLE
    return NOT_SHOWN


def ocl_deciding(s):
    """(Pure.) A song enters OCL's deciding interval: the control reproduced, and no 'tame_reference' fallback."""
    return bool(s["control_ok"]) and s.get("fallback") != "tame_reference"


def ocl_lns(songs, keep=ocl_deciding, row=ROW_OCL, base=SHIPPED_ROW, half="B"):
    """(Pure.) {tag: ln(J0 row / J0 base)} on `half` over the songs `keep` admits; +inf when either is not a finite
    positive number (`board_tame.ln_of`)."""
    from learn import board_tame as T

    return {t: T.ln_of(s["j0"][row][half], s["j0"][base][half]) for t, s in sorted(songs.items()) if keep(s)}


def ocl_read(songs, sessions=None, tq=None):
    """(Pure.) OCL. songs: {tag: {"control_ok", "fallback": sfl-october's code or None, "j0": {row: {"A", "B"}}}}.
    -> {"code", "read", "d", "dropped", "beside": {...}, "words"}."""
    from learn import board_tame as T
    from learn import product_stock as S

    d = ocl_lns(songs)
    r = S.interval(list(d.values()), tq)
    code = B_code(ocl_state(r), OCL_TABLE)

    def one(dd):
        x = S.interval(list(dd.values()), tq)
        return {"d": dd, "read": x, "code": B_code(ocl_state(x), OCL_TABLE)}
    jk = {}
    for t in d:
        x = S.interval([v for k, v in d.items() if k != t], tq)
        jk[t] = B_code(ocl_state(x), OCL_TABLE)
    ctl = (lambda s: bool(s["control_ok"]))
    both = (lambda s: ocl_deciding(s) and not s.get("fallback"))
    beside = {"with_reference_misses": one(ocl_lns(songs, keep=ctl)),
              "both_searched": one(ocl_lns(songs, keep=both)),
              "half_A": one(ocl_lns(songs, half="A")),
              "against_brd_model": one(ocl_lns(songs, base=MODEL_ROW)),
              "shipped_against_brd_model": one(ocl_lns(songs, row=SHIPPED_ROW, base=MODEL_ROW)),
              "against_the_stored_answer": one(ocl_lns(songs, base=CONTROL_ROW)),
              "by_session": S.cluster_interval(d, sessions or {}, tq) if sessions is not None else None,
              "jackknife": {"codes": jk, "same": all(c == code for c in jk.values())},
              "fallbacks": {t: s.get("fallback") for t, s in sorted(songs.items()) if s.get("fallback")}}
    return {"code": code, "read": r, "d": d, "words": ocl_beside_words(r) if code == OCL_NONE else None,
            "dropped": {"control": sorted(t for t, s in songs.items() if not s["control_ok"]),
                        "reference": sorted(t for t, s in songs.items()
                                            if s["control_ok"] and s.get("fallback") == "tame_reference")},
            "beside": beside, "tilt": OCL_TILT, "ear_win_at_risk": T.BUILT_SETS["brda-1"]["won"]}


def B_code(state, table):
    """The one cell a state hits (`board.table_code`)."""
    from learn import board as B

    return B.table_code(state, table)


# --- PARTS: how Phase 0's cells fix brd-one ----------------------------------------------------------------------------------------

NET = "October C′ fold 2 (product_rebuild.FOLD), as shipped (A4: the retrained nets not checked in this entry)"
STEM = "the default X-LANCE stem (product_path version 'stem'), as shipped (A4: no centre-stem check)"
LEVEL_ONE = {"clean": "lufs", "crunch": "lufs"}    # by the picked class (board_dyn.LEVELLINGS names)
LEVEL_SWITCH = {"clean": "rule", "crunch": "lufs"}
OPTIONS = {"one": LEVEL_ONE, "switch": LEVEL_SWITCH}
PARTS_TABLE = (
    {"code": "PARTS-stopped", "match": ({"clp": CLP_STOPPED}, {"ocl": OCL_STOPPED}),
     "class_step": None, "levelling": None,
     "then": "to the orchestrator with stop.json: brd-one's parts are not set"},
    {"code": "PARTS-open", "match": {"clp": (CLP_READS, CLP_OPEN), "ocl": OCL_OPEN},
     "class_step": None, "levelling": None,
     "then": "stop and report: the levelling is not set (OCL-open)"},
    {"code": "PARTS-picked-lufs", "match": {"clp": CLP_READS, "ocl": OCL_NONE},
     "class_step": "picked", "levelling": LEVEL_ONE,
     "then": "brd-one as planned: the class from the song, the LUFS step for every song; Phase 1 next"},
    {"code": "PARTS-research-lufs", "match": {"clp": CLP_OPEN, "ocl": OCL_NONE},
     "class_step": "research", "levelling": LEVEL_ONE,
     "then": "brd-one is brd-tame with one levelling: research's class, the LUFS step for every song; Phase 1 next"},
    {"code": "PARTS-picked-decide", "match": {"clp": CLP_READS, "ocl": OCL_COST},
     "class_step": "picked", "levelling": "decide",
     "then": ("the decision agent's option (OPTIONS): 'one' keeps LEVEL_ONE; 'switch' gives songs picked clean the "
              "rule (LEVEL_SWITCH); either way the class from the song; Phase 1 next")},
    {"code": "PARTS-research-decide", "match": {"clp": CLP_OPEN, "ocl": OCL_COST},
     "class_step": "research", "levelling": "decide",
     "then": ("the decision agent's option: 'one' gives brd-tame with one levelling (research's class, LEVEL_ONE), "
              "Phase 1 next; 'switch' gives research's class with LEVEL_SWITCH, which is brd-tame itself (today's "
              "product): brd-one would carry nothing new, so stop and report (the user's call: more songs with "
              "brd-tame, the sealed brdu-1 step)")},
)


def parts_states():
    return [{"clp": c, "ocl": o} for c in (CLP_READS, CLP_OPEN, CLP_STOPPED)
            for o in (OCL_NONE, OCL_COST, OCL_OPEN, OCL_STOPPED)]


def parts_table_problems():
    """(Pure.) The guard: every (CLP, OCL) pair hits exactly one cell, every cell is reached, the codes are unique."""
    from learn import board as B

    out, hit = [], set()
    codes = [c["code"] for c in PARTS_TABLE]
    if len(set(codes)) != len(codes):
        out.append("a code twice")
    for s in parts_states():
        got = B.cells_of(s, PARTS_TABLE)
        if len(got) != 1:
            out.append(f"{s} hits {got or 'no cell'}")
        hit.update(got)
    return out + [f"{c} is never reached" for c in codes if c not in hit]


def parts_of(clp_code, ocl_code, decision=None):
    """(Pure.) brd-one's parts from Phase 0's cells (and, on OCL-cost, the decision agent's option). -> {"code",
    "class_step", "levelling": {cls: levelling} or None, "net", "stem", "go": Phase 1 runs, "then"}."""
    code = B_code({"clp": clp_code, "ocl": ocl_code}, PARTS_TABLE)
    cell = next(c for c in PARTS_TABLE if c["code"] == code)
    lev, go = cell["levelling"], cell["class_step"] is not None
    if lev == "decide":
        if decision not in OPTIONS:
            raise SystemExit(f"{code}: the decision agent's option is needed ({sorted(OPTIONS)}), got {decision!r}")
        lev = dict(OPTIONS[decision])
        go = not (cell["class_step"] == "research" and decision == "switch")
    elif decision is not None:
        raise SystemExit(f"{code} takes no decision, got {decision!r}")
    return {"code": code, "class_step": cell["class_step"], "levelling": lev, "decision": decision,
            "net": NET if go else None, "stem": STEM if go else None, "go": go, "then": cell["then"]}


# --- A5: old songs carried forward or re-heard ----------------------------------------------------------------------------------

CARRIED, REHEARD, LEFT_OFF = "carried", "re-heard", "left-off"
CARRY_TABLE = (
    {"code": LEFT_OFF, "match": {"same_as_opponent": True},
     "then": "brd-one's preset is brd-model's for research's class: the two letters are one preset; off the page, counted"},
    {"code": CARRIED, "match": {"same_as_opponent": False, "same_as_brdu1": True},
     "then": ("brd-one's preset equals brdu-1's brd-tame letter key for key, and the opponent is brdu-1's brd-model "
              "letter (A7): the identical blind pair was heard; brdu-1's answer is counted, the card is off the page")},
    {"code": REHEARD, "match": {"same_as_opponent": False, "same_as_brdu1": False},
     "then": "the card is on the page; only the new answer counts (never both)"},
)
CARRY_RULE = ("A5, declared before the page: an old song (released, released-2) is carried when brd-one's preset "
              "equals brdu-1's brd-tame letter key for key (board_tame_page.preset_key) and the opponent is brdu-1's "
              "brd-model letter (always, A7); else re-heard. A6's level condition is moot: LVL is cut (the user, "
              "2026-12-16: 'not needed'), so the pair is the whole condition. A carried answer keeps its tie, its tags "
              "and its note as given. Expected, not declared per song (titles and classes stay out of git): an old "
              "song research ran crunch whose class does not flip carries, its stored search and the shipped steps "
              "being brd-tame's letter; an old song research ran clean is re-heard under the LUFS step (a new search); "
              "a song whose class flips is re-heard. New songs (released-3) are always heard. A card left off is counted in a tally only, never on the deciding row")


def carry_states():
    return [{"same_as_opponent": o, "same_as_brdu1": b} for o in (False, True) for b in (False, True)]


def carry_code(same_as_opponent, same_as_brdu1):
    return B_code({"same_as_opponent": bool(same_as_opponent), "same_as_brdu1": bool(same_as_brdu1)}, CARRY_TABLE)


def carry_table_problems():
    from learn import board as B

    out, hit = [], set()
    for s in carry_states():
        got = B.cells_of(s, CARRY_TABLE)
        if len(got) != 1:
            out.append(f"{s} hits {got or 'no cell'}")
        hit.update(got)
    return out + [f"{c['code']} is never reached" for c in CARRY_TABLE if c["code"] not in hit]


# --- brdu-2's coded outcome (A7) -------------------------------------------------------------------------------------------------

HEARD_ABOVE, HEARD_BELOW, NOT_KNOWN = "heard above", "heard below", "not known by ear"   # board.READINGS
READINGS = (HEARD_ABOVE, HEARD_BELOW, NOT_KNOWN)
UNDONE = "brda-1 16/3/0 (clean, real-amp built), brdd-1 8/3/2 (crunch, built): card reads on the test set"
BRDU2_TABLE = (
    {"code": "BRDU2-void", "match": {"read": False},
     "when": "under 85% of the cards answered (`board.min_read`)", "then": "the sheet is not read; finish it",
     "best": MODEL},
    {"code": "BRDU2-above", "match": {"read": True, "reading": HEARD_ABOVE},
     "when": "brd-one heard above brd-model on the user's songs (the board's share rule, every card counted once)",
     "then": ("the user's call on the product switch, then Phase 4 (U5: one route, no class argument, one levelling, "
              "a parity check reproducing Phase 1's presets); brd-one is the current best for every song"),
     "best": ONE},
    {"code": "BRDU2-not-known", "match": {"read": True, "reading": NOT_KNOWN},
     "when": "brd-one over brd-model not known by ear",
     "then": ("the user's call between two one-route products: brd-one, or brd-model alone. Beside the call: brd-model "
              "alone is the simpler product, and the built wins it would give up were " + UNDONE + ". Not a drop: "
              "undecided is not failed"), "best": MODEL},
    {"code": "BRDU2-below", "match": {"read": True, "reading": HEARD_BELOW},
     "when": "brd-one heard below brd-model on the user's songs",
     "then": ("brd-model alone becomes the recommendation, as the user's call; the search route is parked with a board "
              "result on the user's songs, beside what it would undo: " + UNDONE), "best": MODEL},
)
BRDU2_BESTS = (MODEL, ONE)
BRDU2_DECIDING = ("brd-one over brd-model on every card: the re-heard and new cards' answers and the carried answers "
                  "(A5), each song once; the board's share rule (90% t interval wholly above 0.5, one song one "
                  "cluster)")
BRDU2_BESIDE = ("the new songs alone (released-3: the clean row; its power at that count is printed and is low at 9)",
                "the re-heard and new cards only (no carried answer)", "the carried answers only",
                "the songs where brd-one differs from brd-tame's letter",
                "by the picked class: clean and crunch",
                "without the two cards that motivated the class step (How Long, Long Road Out of Eden; N3)",
                "the score beside each card, never deciding")


def brdu2_states():
    return [{"read": r, "reading": x} for r in (False, True) for x in READINGS]


def brdu2_table_problems():
    from learn import board as B

    return B.table_problems(BRDU2_TABLE, BRDU2_BESTS, brdu2_states())


def brdu2_code(read, reading):
    return B_code({"read": bool(read), "reading": reading}, BRDU2_TABLE)


# --- the power (numpy) ------------------------------------------------------------------------------------------------------------

POWER_SHARES = (0.70, 0.75, 0.80)
POWER_TIES = (0.0, 0.2)
POWER_EXPECT = {11: {0.70: 0.31, 0.75: 0.45, 0.80: 0.62}, 20: {0.70: 0.61, 0.75: 0.78, 0.80: 0.91}}   # tie 0 (audit,
#                                                                                                 review section 6)


def power_rows(cards, draws=None, shares=POWER_SHARES, ties=POWER_TIES):
    """brdu-2's power at `cards` cards (`board.power`: the share rule, one song one cluster, SIM_SEED). numpy."""
    from learn import board as B

    draws = draws or B.POWER_DRAWS
    return [{"cards": cards, "share": s, "tie": t, "power": round(B.power(cards, s, t, draws), 4)}
            for s in shares for t in ties]


# --- the chain after the rebuild (renders; the search behind one seam) ------------------------------------------------------------

def product_search(d, part, x32, ref, start, stem, make, lists, log):
    """The product's search (`product_rebuild.run_stage`: brda-1's arguments, the start reference, search.json), with
    the product's one rerun on a technical start miss (search-rerun.json). -> (record, renders, fallback code or None).
    The seam: `chain(search=...)` takes any function of this signature (Phase 1 may swap the search; Phase 0 keeps
    this one)."""
    from learn import product_rebuild as PR

    rec = PR.run_stage(d, part, x32, ref, start, stem, make, lists, log, PR._p(d, "search"))
    renders = int(rec.get("renders") or 0) + int(rec.get("start_renders") or 0)
    code = PR.refusal_code(rec)
    if code == "start_miss":
        rec = PR.run_stage(d, part, x32, ref, start, stem, make, lists, log, PR._p(d, "rerun"))
        renders += int(rec.get("renders") or 0)
        code = PR.refusal_code(rec)
    return rec, renders, code


def chain(d, levelling, make=None, lists=None, log=print, search=None, carrier_checks=None, average_path=None,
          placement=None):
    """brd-one's chain after the rebuild, on a product folder (`product_rebuild`'s files: window, preset.json for the
    class, rebuild.json and rebuilt.npy): the carrier levelled by `levelling` (`product_rebuild.do_carrier`), the start
    form, the search (`search`, default `product_search`), the time-effects check, brd-tame's steps and the output level
    (`product_rebuild.tame`), each declared failure giving brd-model's preset with its reason. `product_rebuild.do_search`
    with the levelling a parameter in place of `LEVELLING[cls]` and the entry named brd-one (a test holds the two
    equal). `placement`: the reading of the carrier's place (`carrier_placement`, None: the product's).
    -> route.json's body (written once; an existing one is returned)."""
    from learn import board as B
    from learn import board_search_run as BSR
    from learn import product_rebuild as PR

    d = pathlib.Path(d)
    old = PR._read(PR._p(d, "route"))
    if old is not None:
        return old
    pre = PR.model_preset(d)
    cls = pre.get("cls")
    if cls not in CLASSES:
        raise SystemExit(f"{d}: preset.json's class is {cls!r}")
    search = search or product_search
    rms = PR.stem_rms_db(d)
    seen = {"stem_rms_db": rms, "warning": PR.near_silent_warning(rms)}
    model_route = {"entry": PR.MODEL_ENTRY, "levelling": levelling, **seen}
    rb = PR._read(PR._p(d, "rebuild"))
    if rb is None:
        raise SystemExit(f"{PR._p(d, 'rebuild')}: no rebuild")
    cj = PR.do_carrier(d, carrier_checks=carrier_checks, average_path=average_path, levelling=levelling,
                       placement=placement)
    hashes = {"stem": rb.get("stem_sha256"), "di": rb.get("di_sha256"), "carrier": cj.get("carrier_sha256"),
              "net": rb.get("net_sha256"), "average": rb.get("average_sha256")}

    def fallback(code, **extra):
        return PR._save_once(PR._p(d, "route"), PR.route_doc("model", cls, pre, code, extra={
            "hashes": hashes, **extra, **model_route}))
    if cj.get("fallback"):
        return fallback(cj["fallback"], render_path=None, placement_ms=(cj.get("check") or {}).get("placement_ms"))
    part, x32, ref, doc, stem, why = PR.search_inputs(d)
    hashes["start"] = PR.preset_sha(doc)
    if why:
        return fallback(why, render_path=None)
    form, start, bad = BSR.choose_start(doc["settings"], part["amp"])
    if form is None:
        return fallback("start_forms", start_form_changes=bad, render_path=None)
    make = make or PR.default_renderer()
    lists = lists if lists is not None else PR.default_lists()
    rec, renders, code = search(d, part, x32, ref, start, stem, make, lists, log)
    rp = PR.render_path_id()
    if code:
        return fallback(code, renders=renders, render_path=rp)
    ans = PR.board_doc(rec["answer"]["select"], rec["answer"]["settings"])
    if B.time_effects_on(ans["settings"]):
        return fallback("time_effects", renders=renders, render_path=rp)
    _, changed = PR.reset_inert_effects(ans["settings"], doc["settings"])
    hashes["answer"] = PR.preset_sha(ans)
    tm = PR.tame(rec, pre, x32, ref, make, lists, log)
    if tm["fallback"]:
        return fallback(tm["fallback"], renders=renders, render_path=rp, tame=tm["record"])
    answer = {"select": ans["select"], "settings": tm["settings"], "renders": renders,
              "lag_estimate": rec.get("lag_estimate"), "hashes": hashes, "output_gain": tm["level"]}
    return PR._save_once(PR._p(d, "route"), PR.route_doc("rebuild", cls, pre, answer=answer, extra={
        "answer_sha256": hashes["answer"], "start_sha256": hashes["start"], "start_form": form,
        "inert_reset": changed, "final_value": (rec.get("final_fresh") or {}).get("value"),
        "search_fallback": rec.get("fallback"), "render_path": rp, "entry": ONE, "levelling": levelling,
        "tame": tm["record"], **seen}))


# --- the two search checks (the search review, 2026-12-16, proposals 1 and 2; built songs, beside) -------------------------
#
# Each is a built-song check by the score through the true DI on half B with a 90% t interval by song. Neither gates the
# sitting. Each names a candidate search for `chain`'s seam (`SEARCH_TABLE`); the product's search stays the default.
# Their runner is a separate unit with its own review before any of their renders (`SRCH_RUNNER`).

KEY_SRCH = KEY + "_srch"                           # the two checks' records (records.json's sha256), before their read
KEY_SRCH_OUT = KEY_SRCH + "_outcome"               # their read, after the audit
ROW_DRIVE, ROW_DRIVE_FINE, ROW_CUT = "srch-drive", "srch-drive-fine", "srch-cut"
SRCH_RUNNER = ("a separate unit (its own code PR and independent review) runs both checks: zero renders are declared "
               "here, and no render of either runs before that unit's merge; it reads these rules and tables unchanged")
BRDR1_CRUNCH = ("1c2732ed5ed9", "729e143f973d", "949f85185c68", "aa9a472edb97", "dbcd9f4ce887", "f36202a18908",
                "4292aaf3e98d", "81b3cc94b58f")   # the first board's crunch songs: board/rebuild/plan.json's songs with
                                                  # cls 'crunch', in its order (plan sha256 c390868bc22c..., sealed in
                                                  # phase_board_rebuild_plan); each has a stored search.json (read
                                                  # 2026-12-16, zero renders)
DRIVE_SONGS = {"brdd-1": {"songs": 13, "tags": "brdd-1's sealed plan order (board-dyn/crunch/rebuild), every song "
                                                "its route ran", "runs": "board-dyn/crunch/rebuild/runs",
                          "carrier": "lufs: brd-dyn's LUFS-only levelling, brd-one's own",
                          "scorer": "board.judge_truth, lag 0"},
               "brdr-1": {"songs": len(BRDR1_CRUNCH), "tags": list(BRDR1_CRUNCH), "runs": "board/rebuild/runs",
                          "carrier": ("rule: brd-rebuild's average-guitar levelling (2026-12-01), not brd-one's; "
                                      "the stage is searched on the stored carrier as it is"),
                          "scorer": "board.judge_truth, lag 0"}}
DRIVE_CARRIERS = ("the carrier mix, named: 13 of 21 songs (brdd-1) are on the LUFS-only carrier brd-one ships, 8 of 21 "
                  "(brdr-1) on the rule carrier; the read is reported by set beside, and the mix is a caveat on the "
                  "fold, not a reason to refuse it")
DRIVE_PASS = -0.10                                  # the house's 'passes': decided better with the mean at -0.10 or beyond
DRIVE_RULE = ("search check 1, the drive stage (review proposal 1): from each of the 21 built crunch songs' stored "
              "answers (brdd-1's 13; the first board's 8, pinned by tag in BRDR1_CRUNCH from board/rebuild's sealed "
              "plan), on the song's stored carrier (the mix named in DRIVE_CARRIERS) and stem, with the search's own judge (J0, half A): for the incumbent and for each drive pedal "
              "flipped (drive1, drive2: the switch set), re-tune the three drive controls (input gain, the amp's level "
              "knob board_tame.LOCK_KNOB, the pedal's gain) at a quarter of the range, then an eighth (drive keys only), "
              "and keep the best (knob_search's set-then-re-tune device for mic types). About 45 renders a song")
ROW_STORED_FORM = "stored-form"                       # the stored answer in the shipped form, untrimmed (not 'shipped')
ROW_DRIVE_TRIM, ROW_STORED_TRIM = "srch-drive-trim", "stored-trim"
DRIVE_READ = ("per song ln(J0_B srch-drive / J0_B stored-form) through the song's true DI, both in this run: srch-drive "
              "is the stage's answer in the shipped form (board_tame_run.ship: the inert reset, brd-model's gate); "
              "stored-form is the stored answer in the same form, untrimmed (named apart from OCL's and SCUT's "
              "'shipped', which is TMK's trim-0.05 preset). The deciding rows hold no trim-back, so the stage alone is "
              "read. Beside (never deciding): srch-drive-trim against stored-trim, each row with brd-tame's steps at "
              "0.05 (board_tame_run.trim_rung, the level condition, the output level), as brd-one would ship it, so the "
              "fold's survival through the trim is shown; srch-drive-fine (the eighth steps only, no flip); the flips "
              "taken; by set (DRIVE_CARRIERS). A song whose stored answer does not render back within SCORE_TOL of its "
              "stored J0 (the control) is dropped and counted")
DRV_FOLDS, DRV_DROPS, DRV_OPEN, DRV_STOPPED = "DRV-folds", "DRV-drops", "DRV-open", "DRV-stopped"
DRV_TABLE = (
    {"code": DRV_STOPPED, "match": {"stopped": True}, "when": "a coded stop of the runner",
     "then": "to the orchestrator; the search is unchanged", "best": OPPONENT},
    {"code": DRV_OPEN, "match": {"stopped": False, "finite": False},
     "when": "no interval (under 2 deciding songs, or a number that is not finite)",
     "then": "dropped and reported; the search is unchanged", "best": OPPONENT},
    {"code": DRV_FOLDS, "match": {"stopped": False, "finite": True, "better": True},
     "when": ("passes by the score (the house rule): the 90% interval wholly under 0 and the mean at -0.10 or beyond "
              "(DRIVE_PASS)"),
     "then": "the drive stage folds into brd-one's search (SEARCH_TABLE); it is heard inside brd-one, never on its own "
             "letter", "best": OPPONENT},
    {"code": DRV_DROPS, "match": {"stopped": False, "finite": True, "better": False},
     "when": ("anything else: not decided better, decided better with the mean above -0.10, or not readable by the "
              "score (inside +-0.05: it adds renders)"),
     "then": "dropped; the search is unchanged", "best": OPPONENT},
)


def drv_state(read, stopped=False):
    if stopped:
        return {"stopped": True}
    m, lo, hi = (read or {}).get("mean"), (read or {}).get("lo90"), (read or {}).get("hi90")
    fin = all(isinstance(v, (int, float)) and math.isfinite(v) for v in (m, lo, hi))
    return {"stopped": False, "finite": fin, "better": bool(fin and hi < 0 and m <= DRIVE_PASS)}


def drv_states():
    return [{"stopped": True}, {"stopped": False, "finite": False, "better": False}] + [
        {"stopped": False, "finite": True, "better": b} for b in (False, True)]


CUT_RULE = ("search check 2, the cost cut (review proposal 2): no step 2, the gate out of the searched keys, step 1 "
            "stopped at its 100th evaluation. Read on TMK's 32 built songs (brda-1's 19 clean, brdd-1's 13 crunch) "
            "from their stored searches with no search rerun: step 1's accepted state at its 100th evaluation "
            "(board_tame.replay's path, zero renders), with brd-model's gate (the shipped form, which replaces a "
            "searched gate in the product anyway), then the shipped steps (the trim-back at 0.05 along the replayed "
            "path up to evaluation 100, the level condition, the output level), about 55 renders a song. Limit, "
            "named: a search with the gate out of its keys may walk another path; the check reads the stored path's "
            "state, not that search")
CUT_READ = ("per class, TMK's own read (board_tame.tmk_code on the 90% t interval by song) of ln(J0_B srch-cut / "
            "J0_B shipped), shipped being brd-tame Phase 1's trim-0.05 preset (product 0.7.140, sealed in "
            "phase_board_tame_trim_records), both rendered in this run; the control row as TMK's (dropped and counted)")
SCUT_FOLDS, SCUT_DROPS, SCUT_STOPPED = "SCUT-folds", "SCUT-drops", "SCUT-stopped"
SCUT_TABLE = (
    {"code": SCUT_STOPPED, "match": {"stopped": True}, "when": "a coded stop of the runner",
     "then": "to the orchestrator; the search is unchanged", "best": OPPONENT},
    {"code": SCUT_FOLDS, "match": {"stopped": False, "clean": "TMK-keeps", "crunch": "TMK-keeps"},
     "when": "no cost shown by TMK's rule on either class (TMK-keeps on both)",
     "then": "the cut folds into brd-one's search (SEARCH_TABLE): about 150 renders a song fewer, one stage fewer",
     "best": OPPONENT},
    {"code": SCUT_DROPS, "match": ({"stopped": False, "clean": ("TMK-costs", "TMK-open")},
                                   {"stopped": False, "crunch": ("TMK-costs", "TMK-open")}),
     "when": "a cost shown, or open, on either class",
     "then": "dropped; the search is unchanged", "best": OPPONENT},
)
TMK_CODES = ("TMK-keeps", "TMK-costs", "TMK-open")


def scut_states():
    return [{"stopped": True}] + [{"stopped": False, "clean": a, "crunch": b} for a in TMK_CODES for b in TMK_CODES]


def scut_state(reads, stopped=False):
    """(Pure.) reads: {cls: {"mean", "lo90", "hi90"}} -> SCUT's state by TMK's code per class."""
    from learn import board_tame as T

    if stopped:
        return {"stopped": True}
    return {"stopped": False, **{c: T.tmk_code((reads or {}).get(c)) for c in CLASSES}}


SEARCHES = {"product": "product_search: the product's search, unchanged (the default)",
            "drive": "the product's search, then the drive stage (DRIVE_RULE) on step 1's answer",
            "cut": "cut_search: step 1 only, stopped at 100 evaluations, the gate out of its keys (CUT_RULE)",
            "cut+drive": "cut_search, then the drive stage"}
DRV_UNREAD, SCUT_UNREAD = "DRV-unread", "SCUT-unread"   # a check not sealed before Phase 1's run: unread or late
SEARCH_TABLE = (
    {"code": "ONESRCH-product", "match": {"drv": (DRV_DROPS, DRV_OPEN, DRV_STOPPED, DRV_UNREAD),
                                          "scut": (SCUT_DROPS, SCUT_STOPPED, SCUT_UNREAD)}, "search": "product"},
    {"code": "ONESRCH-drive", "match": {"drv": DRV_FOLDS, "scut": (SCUT_DROPS, SCUT_STOPPED, SCUT_UNREAD)},
     "search": "drive"},
    {"code": "ONESRCH-cut", "match": {"drv": (DRV_DROPS, DRV_OPEN, DRV_STOPPED, DRV_UNREAD), "scut": SCUT_FOLDS},
     "search": "cut"},
    {"code": "ONESRCH-cut-drive", "match": {"drv": DRV_FOLDS, "scut": SCUT_FOLDS}, "search": "cut+drive"},
)
SEARCH_WHEN = ("a check sets brd-one's search through chain's seam only if its read is sealed on main before Phase 1's "
               "run starts; a check unread then, or read later (late), enters SEARCH_TABLE as DRV-unread or "
               "SCUT-unread, which keep the product's search; a late read informs the product unit (U5) only and the "
               "sitting stays as made. Neither check gates the sitting")


def search_states():
    return [{"drv": d, "scut": c} for d in (DRV_FOLDS, DRV_DROPS, DRV_OPEN, DRV_STOPPED, DRV_UNREAD)
            for c in (SCUT_FOLDS, SCUT_DROPS, SCUT_STOPPED, SCUT_UNREAD)]


def search_input(code, sealed_before_phase1, unread):
    """(Pure.) One check's SEARCH_TABLE input: its sealed code if sealed before Phase 1's run, else its unread state."""
    return code if (code is not None and sealed_before_phase1) else unread


def _guard(table, states, bests=None):
    from learn import board as B

    out, hit = [], set()
    codes = [c["code"] for c in table]
    if len(set(codes)) != len(codes):
        out.append("a code twice")
    for st in states:
        got = B.cells_of(st, table)
        if len(got) != 1:
            out.append(f"{st} hits {got or 'no cell'}")
        hit.update(got)
    out += [f"{c} is never reached" for c in codes if c not in hit]
    if bests is not None:
        out += [f"{c['code']}: best {c.get('best')!r}" for c in table if c.get("best") not in bests]
    return out


def drv_table_problems():
    return _guard(DRV_TABLE, drv_states(), (OPPONENT,))


def scut_table_problems():
    return _guard(SCUT_TABLE, scut_states(), (OPPONENT,))


def search_table_problems():
    return _guard(SEARCH_TABLE, search_states())


def search_of(drv_code, scut_code, sealed_before_phase1=None):
    """(Pure.) brd-one's search variant (`SEARCHES` names) from the two checks' codes (None: unread) and whether each
    was sealed before Phase 1's run ({"drv": bool, "scut": bool}; None: both were)."""
    sb = {"drv": True, "scut": True} if sealed_before_phase1 is None else sealed_before_phase1
    code = B_code({"drv": search_input(drv_code, sb.get("drv"), DRV_UNREAD),
                   "scut": search_input(scut_code, sb.get("scut"), SCUT_UNREAD)}, SEARCH_TABLE)
    return next(c["search"] for c in SEARCH_TABLE if c["code"] == code)


class NoGateSpace:
    """The cost cut's step-1 space: C1a's (`full_controls.c1a_space(amp, start)`) less the gate's keys; the record
    names it by `name` (`board_tame.LockSpace`'s form)."""

    name = "one-no-gate"

    def __call__(self, amp, start):
        from learn import full_controls as F

        gate = {"/".join(k) for k in F.GATE_KEYS}
        dims = F.c1a_space(amp, start)
        if not any(d.name in gate for d in dims):
            raise SystemExit(f"no gate key in C1a's space on {amp}: the cut would remove nothing")
        return [d for d in dims if d.name not in gate]

    def __repr__(self):
        return f"NoGateSpace({self.name!r})"


CUT_BUDGET = 100


def _cut_stage(d, part, x32, ref, start, stem, make, lists, log, out):
    """`product_rebuild.run_stage` with the cut's stage arguments (step 1 only on `NoGateSpace` at `CUT_BUDGET`, step
    1's best the answer). -> the record, written once to `out`."""
    import hashlib

    from learn import board_rebuild as RB
    from learn import board_rebuild_run as R
    from learn import board_search_run as BSR
    from learn import product_rebuild as PR
    from learn import scratch_search as SS

    old = PR._read(out)
    if old is not None:
        return old
    judge = BSR.j0_judge(x32, ref, RB.LAG, PR.search_half())
    key = {"sha256": hashlib.sha256((SS.npy_sha(x32) + PR.preset_sha(PR.board_doc(part["select"], {
        "/".join(k): v for k, v in start.items()}))).encode()).hexdigest()}
    sref, used, lag = R.start_reference(PR._Ctx(make), part["pkey"], key, part, x32, judge, start, stem,
                                        path=PR._p(d, "start"))
    base = {"carrier_sha256": SS.npy_sha(x32), "lag": RB.LAG, "start_renders": used, "lag_estimate": lag,
            "lag_flagged": RB.lag_flag(lag), "search": "cut"}
    if not (isinstance(sref, (int, float)) and math.isfinite(sref)):
        return PR._save_once(out, {**base, "refused": {"start_score": sref}, "renders": 0})
    rec = BSR.stage(part, x32, judge, make, lists, start, sref, SS.START_TOL, log=log, budget=CUT_BUDGET,
                    step1_only=True, step1_answer=True, space=NoGateSpace())
    return PR._save_once(out, {**base, **rec})


def cut_search(d, part, x32, ref, start, stem, make, lists, log):
    """The cost cut's search, a candidate for `chain`'s seam (`product_search`'s signature and its one rerun on a
    technical start miss): `_cut_stage`. Used only if SEARCH_TABLE says so; the runner unit's acceptance holds it
    through brd-tame's steps (the replay of a step-1-only record)."""
    from learn import product_rebuild as PR

    rec = _cut_stage(d, part, x32, ref, start, stem, make, lists, log, PR._p(d, "search"))
    renders = int(rec.get("renders") or 0) + int(rec.get("start_renders") or 0)
    code = PR.refusal_code(rec)
    if code == "start_miss":
        rec = _cut_stage(d, part, x32, ref, start, stem, make, lists, log, PR._p(d, "rerun"))
        renders += int(rec.get("renders") or 0)
        code = PR.refusal_code(rec)
    return rec, renders, code


def srch_rules():
    """The two search checks, declared (zero renders)."""
    return {
        "keys": {"records": KEY_SRCH, "outcome": KEY_SRCH_OUT},
        "runner": SRCH_RUNNER, "never_gates_the_sitting": True, "when": SEARCH_WHEN,
        "drive": {"rule": DRIVE_RULE, "read": DRIVE_READ, "songs": DRIVE_SONGS, "carriers": DRIVE_CARRIERS,
                  "pass_mean": DRIVE_PASS, "deciding_rows": [ROW_DRIVE, ROW_STORED_FORM],
                  "beside_rows": [ROW_DRIVE_TRIM, ROW_STORED_TRIM, ROW_DRIVE_FINE],
                  "renders_about": 1000,
                  "table": [{k: c[k] for k in ("code", "match", "when", "then")} for c in DRV_TABLE]},
        "cut": {"rule": CUT_RULE, "read": CUT_READ, "songs": {"brda-1": 19, "brdd-1": 13}, "row": ROW_CUT,
                "budget": CUT_BUDGET, "space": NoGateSpace.name, "renders_about": 1800,
                "table": [{k: c[k] for k in ("code", "match", "when", "then")} for c in SCUT_TABLE]},
        "search_table": {"searches": SEARCHES,
                         "cells": [{k: c[k] for k in ("code", "match", "search")} for c in SEARCH_TABLE],
                         "unread": {"drv": DRV_UNREAD, "scut": SCUT_UNREAD}},
        "source": "the search review (handover, sha256 a46da6629f7a...), proposals 1 and 2; added by the orchestrator, 2026-12-16",
        "not_declared": "proposal 3 (record half B beside every evaluation): no read, a record only; not in this key"}


# --- the declaration -----------------------------------------------------------------------------------------------------------------

GATE = {
    "board_entry": ("brd-one: one route for every song, the class picked from the song; read brdu-2 against brd-model "
                    "(research's class, A7) on the user's songs"),
    "product_change": ("the product drops its clean/crunch split: the class is picked from the song, with one levelling "
                       "(LUFS only); every branch ends at one route or fewer"),
    "cheapest": ("Phase 0 first, before any sitting: the class pick (about 1.0k fresh renders, about 2.1k counted with "
                 "priming, 43 songs) and sfl-october on brda-1's 19 clean songs (about 6k to 8.5k renders); beside, "
                 "the two search checks on built songs (about 1.0k and 1.8k renders, after their runner's review); "
                 "zero renders at this declaration"),
    "next": ("CLP-open: brd-one takes research's class. OCL-cost: a decision agent picks between the single levelling "
             "and an internal clean switch (PARTS_TABLE). Then Phase 1, the presets"),
    "end_to_end": ("the deciding read is brdu-2, the user's ear on their own songs (released mixes), against "
                   "brd-model; the built songs are scored beside"),
}
USER = {"date": "2026-12-16",
        "Q1": "go on brd-one",
        "Q2": "no level recording: LVL cut entirely (no `level` command, no host trim); 'not needed'",
        "Q3": "unknown: the How Long anchor and any own-preset rule dropped",
        "Q4": "yes, up to 9 more songs later: the released-3 slot is left",
        "Q5": "delegated: if A3 shows a cost a decision agent decides; both options' tables coded (PARTS_TABLE)"}
ORCHESTRATOR = {"Q6": "the retrained nets left out this round (A4)", "Q7": "no third letter (keeps the sitting short)",
                "audit_wording": ("brdu-1's audit line reads 'the in-sample gain did not transfer', not 'the score did "
                                  "not predict the ear'; the score's lead was near-guaranteed: in-sample on the "
                                  "search's own half, within EPS + START_TOL (N5)")}
AMENDMENTS = {
    "A1": ("the class pick renders all six candidates through the same four stock DIs (both classes' pairs); the class "
           "is the one whose best amp has the least mean cosine distance over the four; the amp within it as shipped, "
           "on its own two DIs (pick_amp_class, own_amp_pick, classify; a test shows that swapping the classes' DI "
           "pairs cannot change the class picked for identical answers)"),
    "A2": "CLP reads within each known class (CLP_TABLE): 14 of 19 clean and 10 of 13 crunch at the least",
    "A3": "sfl-october on brda-1's 19 clean songs moves into Phase 0, before Phase 1; it never gates the sitting",
    "A4": ("the drive table and the pairs check (RPC) are cut: October C′ and the default stem stay; the retrained nets "
           "(stemfit-no1, stemfit-no24) are not checked in this entry: their carrier rows score both letters on halves "
           "that hold the search's own half A (the in-sample artefact), 9 rows on 11 cards pass by luck about 1 in 4, "
           "a row chosen on the old cards would then decide on them, and no score can pick a carrier on these songs"),
    "A5": CARRY_RULE,
    "A6": "moot: LVL is cut (the user, 2026-12-16)",
    "A7": ("the opponent is brd-model's stored preset for research's class (brdu-1's letter); the picked class is passed "
           "to every class-keyed step (GATE_FROM, the shipped form, the output level's s-table and stock DIs, the "
           "fallback): chain reads the class from the folder's preset.json, which U2 writes for the picked class"),
}
NOTES_TAKEN = {"N2": ("a fallback card whose preset differs from the opponent stays on the page (the product would ship "
                      "it); one equal to the opponent is left off and counted"),
               "N3": "the deciding row without How Long and Long Road Out of Eden, and the new songs alone, beside",
               "N4": "render figures corrected (GATE cheapest, RENDERS)",
               "N6": "the key-for-key carry test runs after TMK's sealed read (done: TMK-keeps, 0.7.140)",
               "N7": "brdu-1's regular page layout (U3)",
               "U2-route-decision": ("U2's acceptance (the PR #730 review, finding 9): `chain` skips "
                                     "product_rebuild.route_decision's non-class refusals (a window whose version is "
                                     "not 'stem', the delay reader on), which give brd-model's preset in the product; "
                                     "U2 either calls route_decision inside chain and falls back with its reason, or "
                                     "shows the case cannot reach chain. No effect on Phase 0: all 19 brda-1 windows "
                                     "are 'stem'")}
DRIFT_SIGNALS = (
    "Phase 0 studies two parts of brd-one: bounded, two declared cells, no follow-up tables; both set the entry",
    ("the class step is a choice of start vector (which brd-model answer the search starts from); defended: the class "
     "also sets the menu preset S per amp, whose held parts (mic types) the search cannot move, the gate source, the "
     "output-level table and the stock DIs"),
    ("the design was motivated by two of the old cards' notes (How Long, Long Road Out of Eden), which sit on the "
     "deciding row: the row without them and the new songs alone are beside (N3)"),
    "sfl-october is a by-the-score proxy, tilted toward the rule (OCL_TILT): it sets a part, never the read",
    "brdu-2 re-hears some old songs; carried answers (A5) keep the sitting to the cards that changed",
    ("the two search checks study the search (the search review's proposals 1 and 2): bounded to two declared reads "
     "by the score on built songs; each folds into brd-one's search or is dropped, and neither gates the sitting"),
)
RENDERS = {"clp": {"songs": 43, "fresh": 24, "counted_a_song": 48, "about": 2064},
           "ocl": {"songs": 19, "about": "6000 to 8500 (the product run 263 + 12 + 2 + 4, the trim 53 to 172, the "
                                         "score 2 a distinct preset)"},
           "srch": {"drive": {"songs": 21, "about": 1000}, "cut": {"songs": 32, "about": 1800}},
           "note": "expectations, not limits (F2); every hand-back reports the renders used", "declaration": 0}
CUT = {"LVL": "the user, 2026-12-16: no level recording ('not needed'); no `level` command, no host trim",
       "drive table": "A4: descriptive, gates nothing", "RPC": "A4: cannot tell (section 5 of the review)",
       "How Long anchor": "the user, 2026-12-16 (Q3): own presets' origin unknown",
       "centre-stem separations": "A4: with RPC"}


def check_rules():
    """Phase 0's run rules (U1's runner), declared."""
    return {
        "order": ["plan (zero renders)", "answers (the torch venv, zero renders)", "render --shard k/3 (24 a song)",
                  "pick (the torch venv, zero renders)", "search --shard k/3 (sfl-october and its score)",
                  "records (zero renders)", "summary (zero renders; the raw hand-back, then the audit)",
                  f"the seal {KEY_CHECK}", "outcome (once)"],
        "clp": {"songs": "brda-1's 19 and brdd-1's 13 (the stored plans' searched songs), then brdu-1's 11 (released, "
                         "released-2)",
                "answers": ("product_path.cmd_answers for each class on a copy of the stored window (the adopted "
                            "model; class-independent stem features, else a stop)"),
                "renders": ("each class's answer on each amp through the four stock DIs (a1/plan.json's clean and "
                            "crunch pairs, song_bank.measure'd sections) as product_path.cmd_render renders one DI: "
                            "fresh, primed, trimmed, LUFS, the model-input mel at the model's input gain; under the "
                            "decided render path"),
                "pick": ("product_path.cmd_pick's features on each render; classify; the picked class's brd-model "
                         "preset with its matched output gain (cmd_pick's rule on its own DIs): Phase 1's start for a "
                         "flipped song"),
                "rule": CLP_RULE, "stops": list(CLP_STOPS),
                "needs": {c: {"n": BUILT[s]["songs"], "fewest": fewest_above_half(BUILT[s]["songs"])}
                          for s, c in (("brda-1", "clean"), ("brdd-1", "crunch"))},
                "beside": ["each song's distance margin (the other class's best less the picked one's)", "ties",
                           "the 11 released songs' picks against research's class (the flips), beside the user's "
                           "brdu-1 notes in the hand-back only", "the own-DI amp pick for research's class against the "
                           "stored preset's amp (today's pick reproduced or not)",
                           "the research-class answers against the stored answers.json"]},
        "ocl": {"songs": "brda-1's 19 clean songs (BUILT_SETS['brda-1'] of board_tame)", "row": ROW_OCL,
                "rule": OCL_RULE, "rows": list(OCL_ROWS), "stops": list(OCL_STOPS), "tilt": OCL_TILT,
                "preview": OCL_PREVIEW,
                "beside": ["the songs both searched (sfl-october not a fallback)", "the read with the reference "
                           "misses in", "half A", "against brd-model; shipped against brd-model", "against the stored "
                           "answer", "by session (product_stock.sessions_of)", "the delete-one-song jackknife",
                           "the fallbacks by reason"],
                "carrier": ("the song's stored DI (board-realamp/work/di/, its sha256 the stored plan's) with silence "
                            "in front, levelled by the LUFS step (product_rebuild.do_carrier 'lufs'); before any render "
                            "the rule levelling of the same DI must give brda-1's stored carrier bit-exact"),
                "search": ("chain(..., 'lufs', search=product_search) from brd-model's stored preset: the product's "
                           "search unchanged; a later search review changes Phase 1 only, through the seam"),
                "score": ("board_realamp_run.render_card + judge_amp through the song's true DI, 2 renders a "
                          "distinct preset; the control within SCORE_TOL of brda-1's stored J0 on half B, else "
                          "dropped and counted"),
                "score_tol": SCORE_TOL, "tmk_records": "phase_board_tame_trim_records (the shipped row's presets)"},
        "guards": ["origin/main's ledger holds phase_board_one equal to this declaration",
                   "HEAD on origin/main, nothing uncommitted under learn/ or scripts/, and plan.json's commit",
                   "the decided render path (phase_product_render_path)", "the stock and model data as planned",
                   "every stored file as planned (sha256)", "the disk guard (15 GB) and the machine check before "
                   "each song's renders", "writes under <data>/board-one/check/ only, each record once",
                   f"outcome refuses before {KEY_CHECK} holds records.json's sha256 on origin/main, and reads once"],
    }


def declaration():
    """`phase_board_one`'s body (zero renders; deterministic: the run refuses unless origin/main's ledger holds exactly
    this)."""
    d = {
        "declared": ("2026-12-16, units U0 and U1 of the released-next plan (2026-12-15) with its review's binding "
                     "amendments A1-A7 (PASS WITH AMENDMENTS) and the user's answers of 2026-12-16; zero renders"),
        "sources": {"plan": "handover, sha256 f77d18c1d55e...", "review": "handover, sha256 2ceafd876239...",
                    "search_review": "handover, sha256 a46da6629f7a..."},
        "gate": GATE, "user": USER, "orchestrator": ORCHESTRATOR, "amendments": AMENDMENTS, "notes": NOTES_TAKEN,
        "drift_signals": list(DRIFT_SIGNALS), "cut": CUT,
        "names": {"entry": ONE, "read": READ, "opponent": OPPONENT, "row": ROW_OCL, "page_db": PAGE_DB,
                  "data_folder": f"<data>/{ROOT_DIR}/", "grepped_free": list(NAMES_GREPPED), "taken": NAMES_TAKEN},
        "keys": {"this": KEY, "declared_for_later": list(KEYS[1:])},
        "entry": {"steps": ["the class from the song (A1; CLP decides whether it is used)",
                            "the rebuilt guitar: " + NET, "the stem: " + STEM,
                            "one levelling: the LUFS step for every song (OCL decides)",
                            "the product's search, unchanged, behind one seam (chain's `search`)",
                            "the shipped steps after it (0.7.140: trim-back at 0.05, level condition, output level)",
                            "every declared failure gives brd-model's preset for the picked class, with its reason"],
                  "sets": {"built": {s: dict(v) for s, v in BUILT.items()}, "released": list(RELEASED_SETS),
                           "released-3": RELEASED_3}},
        "phase0": check_rules(),
        "tables": {
            "CLP": {"rule": CLP_RULE, "cells": [{k: c[k] for k in ("code", "match", "when", "then")}
                                                for c in CLP_TABLE]},
            "OCL": {"rule": OCL_RULE, "cells": [{k: c[k] for k in ("code", "match", "when", "then")}
                                                for c in OCL_TABLE], "tilt": OCL_TILT},
            "PARTS": {"options": OPTIONS, "cells": [{k: c[k] for k in ("code", "match", "class_step", "levelling",
                                                                       "then")} for c in PARTS_TABLE]},
            "CARRY": {"rule": CARRY_RULE, "cells": [{k: c[k] for k in ("code", "match", "then")} for c in CARRY_TABLE]},
            "BRDU2": {"deciding": BRDU2_DECIDING, "beside": list(BRDU2_BESIDE),
                      "cells": [{k: c[k] for k in ("code", "match", "when", "then", "best")} for c in BRDU2_TABLE],
                      "power_expect_tie0": {str(n): {f"{s:.2f}": p for s, p in v.items()} for n, v in
                                            POWER_EXPECT.items()}}},
        "search_checks": srch_rules(),
        "renders": RENDERS,
        "code": ["learn/board_one.py", "learn/board_one_check.py"],
    }
    return json.loads(json.dumps(d, ensure_ascii=False))


# --- the command line (zero renders but power) ----------------------------------------------------------------------------------

def table_report():
    return {"CLP": clp_table_problems(), "OCL": ocl_table_problems(), "PARTS": parts_table_problems(),
            "CARRY": carry_table_problems(), "BRDU2": brdu2_table_problems(), "DRV": drv_table_problems(),
            "SCUT": scut_table_problems(), "SEARCH": search_table_problems()}


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_one", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("table")
    sub.add_parser("declare")
    p = sub.add_parser("power")
    p.add_argument("--cards", type=int, required=True)
    a = ap.parse_args(argv)
    if a.cmd == "table":
        for name, why in table_report().items():
            print(f"{name}_TABLE: {why or 'passes its guard'}")
        print(f"CLP needs: {check_rules()['clp']['needs']}")
    elif a.cmd == "declare":
        print(json.dumps({KEY: declaration()}, indent=1, ensure_ascii=False))
    else:
        for r in power_rows(a.cards):
            print(f"{r['cards']} cards, share {r['share']:.2f}, ties {r['tie']:.1f}: power {r['power']:.2f}")


if __name__ == "__main__":
    main()
