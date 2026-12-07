"""brd-stemfit-lufs: the pure core and the declaration of the score cell SFL (`docs/board-plan.md`, section
"brd-stemfit-lufs"; ledger `board` `phase_board_stemfit_lufs`). Unit U0 of the planner's plan (handover
plans/stemfit-lufs-plan.md, sha256 a44571b6) with the independent review's binding amendments A1 to A9 applied (they
override the plan's body; A6 cuts the page's table, its board.py hooks and its ledger keys from this unit).

brd-stemfit-lufs is brd-rebuild's pipeline with two changes: the rebuild net is the retrained stemfit net that never
trained on the song's player (`board_retrain.net_for`, the sealed assign.json), and the carrier is levelled by the LUFS
step only (`board_dyn.LEVELLINGS` "lufs": no average-guitar re-EQ). A song whose carrier fails keeps brd-rebuild's
sealed preset. Phase A, the cell SFL: one row, `sfl-clean`, on the 19 stored clean songs of brd-rebuild-2's sealed run
(board and screen roots) with their stored stemfit rebuilds (zero net runs), searched as brd-rebuild searched, then each
song's presets scored through its true DI on X. It decides only whether page `brdf-1` (Phase B) is worth a sitting:
the page needs its own short amendment and review first (A1, A2, A6).

    $MAIN -m learn.board_stemfit table     # SFL_TABLE and its guard (zero renders)
    $MAIN -m learn.board_stemfit declare   # phase_board_stemfit_lufs's code-built part, as JSON

Nothing here renders, separates, trains or reads a file. No numpy at import. Tested in tests/test_board_stemfit.py. The
only module that reads truth for this cell is `learn/board_stemfit_check.py` (U1); the launcher is
`learn/board_stemfit_chain.zsh`.
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_dyn as D  # noqa: E402
from learn import board_retrain as BT  # noqa: E402

# --- names, keys, folders ------------------------------------------------------------------------------------------------

ENTRY = "brd-stemfit-lufs"               # the candidate entry (sealed only before a page: U4, U5)
READ = "brdf-1"                          # the page's read id, named only: its table, keys and board.py hooks are U4's (A6)
ROW = "sfl-clean"                        # the cell's one row: stemfit DI, LUFS-only carrier, brd-rebuild's search
ROW_OCTOBER = "sfl-october"              # October C′'s stored DI, LUFS-only: runs only on SFL-candidate (U3, its own plan)
ROWS = (ROW, ROW_OCTOBER)
OPPONENT = B.REBUILD                     # brd-rebuild's sealed entry: the current best for clean
NETS = BT.NETS                           # ("stemfit-no1", "stemfit-no24")
NAMES_GREPPED = ("brd-stemfit-lufs", "sfl-", "SFL", "brdf-", "BRDF", "board_stemfit", "board-stemfit",
                 "stemfit_lufs")         # free on origin/board and origin/main, 2026-12-07

KEY = "phase_board_stemfit_lufs"
KEY_PLAN = KEY + "_plan"                 # rows.json's and plan.json's sha256, before any render
KEY_STOP = KEY + "_stop"                 # a coded stop (SFL-stopped): stop.json's sha256
KEY_OUT = KEY + "_outcome"               # the cell and outcome.json's sha256, after the independent audit
KEY_OCT_PLAN = KEY + "_october_plan"     # sfl-october's own plan, only on SFL-candidate (U3)
KEYS = (KEY, KEY_PLAN, KEY_STOP, KEY_OUT, KEY_OCT_PLAN)

DATA_DIR = "board-stemfit"               # under the data root; Phase A's records under cell/
CELL_DIR = "cell"
SCHEMAS = {"rows": "board-stemfit-rows-1", "plan": "board-stemfit-plan-1", "repro": "board-stemfit-repro-1",
           "run": "board-stemfit-run-1", "score": "board-stemfit-score-1", "stop": "board-stemfit-stop-1",
           "outcome": "board-stemfit-outcome-1"}


def stemfit_root(data=None):
    """<data>/board-stemfit."""
    return pathlib.Path(data or B.DATA).expanduser() / DATA_DIR


def cell_root(data=None):
    """<data>/board-stemfit/cell: Phase A's records, each written once."""
    return stemfit_root(data) / CELL_DIR


# --- the songs (zero renders) -----------------------------------------------------------------------------------------------

ROOTS = ("board", "screen")              # brd-rebuild-2's two roots (`board_retrain.ROOTS`)
CLS = "clean"
SONG_RULE = ("the clean songs of brd-rebuild-2's sealed run plan (phase_board_retrain_plan: the board's live built songs "
             "and the screen's 20), in its order; each with its stored stemfit rebuilt DI (<root>/retrain/di/, its "
             "sha256 the plan's) and its net by the sealed assign.json (board_retrain.net_for: GOAT player 1's songs "
             "stemfit-no1, every other song stemfit-no24; each net never trained on its song's player). No net runs")
SONG_COUNTS = {"songs": 19, "by_root": {"board": 7, "screen": 12}, "by_net": {BT.NET_NO1: 10, BT.NET_NO24: 9}}
LEAK_KIND = "start_fold0"
LEAK_RULE = ("A1: each net never trained on its song's player, and its start weights (October fold 0) never saw the "
             "song's DI or backing session. Built roots: D0's leak table (board_rebuild.D0_HASHES, pinned) "
             "folds_clean_di_and_session contains 0. A song that fails it stops Phase A (all 19 pass on 2026-12-07); a "
             "page song that fails it is out of brdf-1 (U4's leak table holds this kind beside board_retrain.leak_hits)")


def start_fold0_clean(leak_row):
    """(Pure.) A1's start_fold0 kind: October fold 0 (the stemfit nets' start weights) saw neither the song's DI nor its
    backing or lender session. leak_row: D0's leak table row (built roots)."""
    folds = (leak_row or {}).get("folds_clean_di_and_session")
    return isinstance(folds, list) and 0 in folds


# --- the carrier and the preview (zero renders) ---------------------------------------------------------------------------

LEVELLING = "lufs"                       # board_dyn.LEVELLINGS: direc_check.to_lufs only, -22.9 LUFS, no EQ
CARRIER_RULE = ("sfl-clean's carrier: the song's stored stemfit rebuilt DI with silence in front, levelled by the LUFS "
                "step only (board_dyn.carrier_check, levelling 'lufs'), then the carrier rule's other checks unchanged: "
                "finite, length, both halves active at 0.8, placed within 2 ms of the stem. No truth enters it")
RULE_REPRO = ("the zero-render reproduction: board_dyn.carrier_check with levelling 'rule' on the same stored stemfit "
              "DIs gives brd-rebuild-2's stored carriers bit-exact (and fails where brd-rebuild-2's preview failed), "
              "else Phase A stops")
PREVIEW = {"passes": 17, "fails": ("0dbfb3c087b9", "38a3d1c749bd"), "kind": "activity",
           "source": "the planner's zero-render carrier preview, reproduced by the review on origin/board 9e46aec5"}
PREVIEW_RULE = ("the plan's A1 check: the rows step reproduces the preview (17 of 19 pass; the two named songs fail "
                "activity, the same two as under the rule), else Phase A stops")
FALLBACK_STOP = D.FALLBACK_STOP          # 3: board_rebuild's, reused (no new bar)
FALLBACK_RULE = ("a song whose sfl-clean carrier fails takes brd-rebuild's sealed preset: not searched, its number 0 "
                 "against brd-rebuild by rule (the same preset). 3 or more carrier failures beyond the two previewed "
                 "stop Phase A (board_rebuild's FALLBACK_STOP, reused)")


def fail_kind(chk):
    """(Pure.) Which of the carrier rule's checks a failing carrier check missed first (`board.carrier_refusal`'s
    order), or None when it passed: "finite", "length", "activity" or "placement"."""
    c = chk or {}
    if c.get("why") is None:
        return None
    if c.get("finite") is not True:
        return "finite"
    if c.get("samples") != B.CARRIER_SAMPLES:
        return "length"
    act = c.get("activity") or {}
    if any(not (isinstance(act.get(h), (int, float)) and act[h] >= B.ACTIVE) for h in ("A", "B")):
        return "activity"
    return "placement"


def extra_fails(fails, preview=None):
    """(Pure.) The failing songs beyond the previewed two, in tag order."""
    return sorted(set(fails) - set((preview or PREVIEW)["fails"]))


def preview_problems(checks, preview=None):
    """(Pure.) Where the carrier checks {tag: check} differ from the preview: the pass count, the failing songs and
    their kind. -> [why] (empty: reproduced)."""
    pv = preview or PREVIEW
    fails = sorted(t for t, c in checks.items() if c.get("why") is not None)
    out = []
    if len(checks) - len(fails) != pv["passes"]:
        out.append(f"{len(checks) - len(fails)} pass, the preview {pv['passes']}")
    if fails != sorted(pv["fails"]):
        out.append(f"failing {fails}, the preview {sorted(pv['fails'])}")
    bad = sorted(t for t in fails if t in pv["fails"] and fail_kind(checks[t]) != pv["kind"])
    if bad:
        out.append(f"{bad} fail on another check than {pv['kind']}")
    return out


# --- the search, the score, the reproduction (renders; U1's runner) -------------------------------------------------------

SEARCH_RULE = ("brd-rebuild's search, unchanged, through the song's sfl-clean carrier (board_dyn_check.run_song: the stem "
               "blanked outside half A as the target, the J0 judge on half A at lag 0, brd-model's sealed preset on "
               "brd-model's amp as the start, START_TOL, budgets 200 / 16 / 48, the start reference rendered once in a "
               "fresh process); the first two songs alone (--first 2), a first-two lag estimate beyond +-96 samples "
               "stops; any refusal reruns once (--rerun); a refusal left after its rerun stops Phase A")
SCORE_RULE = ("on X, in this run: per song, each distinct preset among the row's (its search answer; for a carrier "
              "fallback, brd-rebuild's), brd-rebuild's sealed preset and brd-model's sealed preset rendered once "
              "through the song's stored true DI (board.render_preset, 2 renders a preset), J0 against the stored true "
              "guitar on both halves (board.judge_truth). A song's number: ln(J0 of the row / J0 of brd-rebuild) on "
              "half B, both from this run (one render path); a carrier fallback's is 0 by rule. A J0 that is not "
              "finite or not positive stops Phase A (no song leaves the row unseen)")
REPRO_RULE = ("board_dyn's A6, reused: before any search, the path reproduces brd-rebuild's stored start reference on "
              "the plan's first two songs through October's stored carrier: |ln(J0 now / J0 stored)| at most "
              f"phase_board_x_carry's per-song floor {D.X_FLOOR} (2 renders a song); a miss or a skip stops Phase A")
X_FLOOR = D.X_FLOOR
LAG_FLAG_SAMPLES = D.LAG_FLAG_SAMPLES
STOP_REASONS = (
    "the start reference with October's stored carrier is not reproduced on X within the X floor (A6's rule)",
    f"a first-two song's lag estimate beyond +-{LAG_FLAG_SAMPLES} samples",
    f"{FALLBACK_STOP} or more carrier failures beyond the two previewed",
    "a refusal left after its one rerun",
    "a scored J0 that is not finite or not positive",
    "the carrier checks do not reproduce the preview (the plan's A1 check)",
    "levelling 'rule' on the stored stemfit DIs does not give brd-rebuild-2's stored carriers bit-exact",
    "A1: a song's start weights (October fold 0) saw its DI or backing session",
)


# --- the cell, SFL_TABLE (the plan; A3, A5) ------------------------------------------------------------------------------------

BAR = D.PREMISE_BAR                      # -0.10: DYNC's mean-only gate, reused (no new bar)
AT, ABOVE, NONE = D.AT, D.ABOVE, D.NONE
UNCHANGED = D.UNCHANGED                  # the cell never moves a slot: every cell's "best"
DECIDING_RULE = ("the clean songs brd-rebuild's sealed entry does not flag (18 of 19 on 2026-12-07); each song's number "
                 "(SCORE_RULE) on half B; one song one cluster, the mean with its 90% delete-one-song jackknife "
                 "(board_search.jk_row). The mark is the mean alone (A5): at -0.10 or beyond, or above it")
A3_LIMIT = ("under the board's average-guitar convention: every card's DI is measure(DI), the rule's own balance, so "
            "this cell is tilted toward the rule by construction; it does not show whether LUFS-only helps a player's "
            "own guitar")
LOSS_WORDING = ("a loss shows that this net's own balance does not beat the rule's; it does not show that the network "
                "is not the limit")
RESTS_NOTE = ("the candidate rests on the two opponent-fallback songs: the 18-song mean is at -0.10 or beyond while the "
              "both-searched songs' mean is above -0.10")
SFL_TABLE = (
    {"code": "SFL-stopped", "match": {"stopped": True},
     "when": "a coded stop (STOP_REASONS), stop.json sealed under phase_board_stemfit_lufs_stop",
     "then": "to the orchestrator with stop.json; no cell", "best": UNCHANGED},
    {"code": "SFL-candidate", "match": {"stopped": False, "mark": AT},
     "when": ("sfl-clean against brd-rebuild on half B, the deciding songs: the mean at -0.10 or beyond (a mean-only "
              "gate, not 'passes'; the decided interval beside)"),
     "then": ("the October LUFS-only row sfl-october beside, under its own plan (phase_board_stemfit_lufs_october_plan); "
              "it decides which entry a page carries (the review's R1, adopted: October fold 2 with LUFS-only "
              "levelling ships without a retrain, stemfit needs one net for all players and a new training yes). Then "
              "a short Phase B amendment with its own review (A1, A2, A6) before page brdf-1; the hand-back gives the "
              "share the mean implies and the power at that share (A2). Never called 'passes'"),
     "best": UNCHANGED},
    {"code": "SFL-none", "match": {"stopped": False, "mark": (ABOVE, NONE)},
     "when": "the mean above -0.10",
     "then": ("no page; clean keeps brd-rebuild as shipped; " + A3_LIMIT + "; " + LOSS_WORDING + ". Beside: 'decided "
              "worse' (the interval wholly above 0 and the mean at +0.10 or beyond), 'not readable' (the interval "
              "inside +-0.05), else 'not shown'; never 'failed'. The user update gives the effect size and this limit, "
              "and names brdd-1's read as the next board change (A9)"),
     "best": UNCHANGED},
)
DECIDED_WORSE, NOT_READABLE, NOT_SHOWN = "decided worse", "not readable", "not shown"


def sfl_states():
    """Every reachable state: the stop, and each mark."""
    return [{"stopped": True}] + [{"stopped": False, "mark": m} for m in (AT, ABOVE, NONE)]


def sfl_table_problems(table=SFL_TABLE):
    return B.table_problems(table, (UNCHANGED,), sfl_states())


def none_read(row):
    """(Pure.) SFL-none's words beside: DECIDED_WORSE (the 90% interval wholly above 0 and the mean at +0.10 or
    beyond), NOT_READABLE (the interval inside +-0.05), else NOT_SHOWN. Never 'failed'."""
    r = row or {}
    m, lo, hi = r.get("mean"), r.get("lo90"), r.get("hi90")
    if m is not None and lo is not None and lo > 0 and m >= 0.10 - 1e-12:
        return DECIDED_WORSE
    if lo is not None and hi is not None and lo >= -0.05 and hi <= 0.05:
        return NOT_READABLE
    return NOT_SHOWN


def sfl_outcome(row, both=None, stopped=None):
    """(Pure.) The cell. row: the deciding row {"mean", "lo90", "hi90", "songs"}; both: the both-searched songs' row
    (A4 (a)); stopped: stop.json's body or None. -> {"code", "state", "when", "then", ...}."""
    state = {"stopped": True} if stopped else {"stopped": False, "mark": D.premise_mark(row)}
    code = B.table_code(state, SFL_TABLE)
    cell = next(c for c in SFL_TABLE if c["code"] == code)
    out = {"code": code, "state": state, "when": cell["when"], "then": cell["then"], "rule": DECIDING_RULE}
    if not stopped:
        rests = code == "SFL-candidate" and D.premise_mark(both) != AT
        out.update({"decided_better": bool(row and row.get("hi90") is not None and row["hi90"] < 0),
                    "read_beside": none_read(row) if code == "SFL-none" else None,
                    "rests_on_fallbacks": rests, "first_line": RESTS_NOTE if rests else None})
    return out


# --- the pairs and the rows beside (A4; pure) ---------------------------------------------------------------------------------

BESIDE = {
    "a_both_searched": ("A4 (a): the deciding songs both entries searched (brd-rebuild searched, not a fallback, and "
                        "sfl-clean's carrier passed): 15 on 2026-12-07, the 18 less 730de6, e53a31 and 38a3d1"),
    "b_opponent_x_shift": ("A4 (b): per song ln(J0 on X / stored J0) on half B of brd-rebuild's sealed preset, with "
                           "its mean: brd-rebuild searched on the original plugin, the row on X (at most 0.0194 a "
                           "song by phase_board_x_carry, a bias toward the row)"),
    "c_stored_rule": ("A4 (c): stored brd-rebuild-2 (stemfit with the rule) against stored brd-rebuild on half B, on the "
                      "deciding songs (+0.081 on 18) and the both-searched songs (+0.098 on 15)"),
    "d_opponent_fold": "A4 (d): the opponent's October fold per song (brd-rebuild's entry folds: fold 0 on 8 of 18)",
    "model": "sfl-clean against brd-model on half B, both on X in this run",
    "row_vs_stored_rule": ("sfl-clean on X against stored brd-rebuild-2 (stemfit with the rule) on half B: a path mix, "
                           "beside only"),
    "by_root": ("by root, which is nearly by net (the board root is stemfit-no24, the screen root stemfit-no1 but for "
                "two songs): one print, the confound named"),
    "half_A": "the deciding songs on half A (the search's own half)",
    "search_view": "the search's own half-A view through its carrier: ln(final / start reference)",
    "flagged": "the flagged song (brd-rebuild's entry) with its numbers, never deciding",
    "distance": ("each song's carriers against its true DI at zero renders: the octave-shape distance (63 Hz to 8 kHz, "
                 "dB rms) and the 2-8 kHz offset of the sfl-clean carrier, brd-rebuild-2's rule carrier and "
                 "brd-rebuild's October carrier where stored"),
    "fallbacks": "the carrier fallbacks and brd-rebuild's own fallbacks, named",
}


def deciding_songs(songs, order=None):
    """(Pure.) DECIDING_RULE's songs: those brd-rebuild's entry does not flag, in run order. songs: {tag: {"flagged"}}."""
    return [t for t in (order or sorted(songs)) if not songs[t].get("flagged")]


def both_searched(songs, order=None):
    """(Pure.) A4 (a): the deciding songs both entries searched (sfl-clean's carrier passed; brd-rebuild searched)."""
    return [t for t in deciding_songs(songs, order) if songs[t].get("searched") and
            songs[t].get("rebuild_status") == "searched"]


def cell_pairs(values, tags):
    """(Pure.) [(tag, ln)] over `tags` from {tag: ln}; a tag without a finite number refuses (no song left out unseen)."""
    import math

    out = []
    for t in tags:
        v = values.get(t)
        if not isinstance(v, (int, float)) or not math.isfinite(v):
            raise SystemExit(f"{t}: no finite number on half B: stop and audit")
        out.append((t, float(v)))
    return out


def octave_shape(x, sr=48000, edges=(63, 125, 250, 500, 1000, 2000, 4000, 8000)):
    """(numpy.) A signal's octave levels in dB (63 Hz to 8 kHz), less the mean of the 125 Hz to 2 kHz octaves: its
    long-term shape (the planner's and the review's spectrum read)."""
    import numpy as np

    x = np.asarray(x, np.float64)
    p = np.abs(np.fft.rfft(x)) ** 2
    f = np.fft.rfftfreq(len(x), 1.0 / sr)
    d = np.array([10 * np.log10(p[(f >= a) & (f < b)].sum() + 1e-20) for a, b in zip(edges[:-1], edges[1:])])
    return d - d[1:6].mean()


def shape_distance(x, ref):
    """(numpy.) {"rms_db": the octave-shape distance of x from ref, "hi_db": its 2-8 kHz offset}."""
    import numpy as np

    d = octave_shape(x) - octave_shape(ref)
    return {"rms_db": float(np.sqrt(np.mean(d ** 2))), "hi_db": float(d[5:].mean())}


# --- the declaration ------------------------------------------------------------------------------------------------------

GATE = {
    "board_entry": ("brd-stemfit-lufs: the retrained stemfit nets, LUFS-only carrier levelling, then brd-rebuild's "
                    "search, against brd-rebuild (the current best for clean). This step is the score cell SFL on 18 "
                    "stored clean songs; page brdf-1 runs only on SFL-candidate, under a separate amendment"),
    "product_change": ("if heard above, the clean route swaps its net and its levelling; the product cannot hold a net "
                       "out per player, so it needs one net for all players (a new training run, the user's yes) or "
                       "October fold 2 with LUFS-only levelling (sfl-october)"),
    "cheapest": "the score cell (about 4.6k renders), no user time; the page only on a candidate",
    "next": ("SFL-candidate: sfl-october, then a page amendment; SFL-none: clean stays as shipped, effort to crunch "
             "(brdd-1) and released songs"),
    "end_to_end": "the cell only gates; the page against the song (brdf-1) decides adoption",
}
DRIFT_SIGNALS = ("Phase A is a by-the-score component read on 18 stored clean songs, each scored at least five times "
                 "before", "the planner's and the review's spectrum reads are component diagnostics",
                 "no released song has ear evidence; the clean route shipped without one",
                 "an SFL-none leaves the board unchanged; brdd-1's read (waiting on the user) is the next board change")
PREDICTION = ("the planner predicts SFL-none (a candidate about 1 in 8, by the score): the rule erases the difference "
              "between the nets, and stemfit's raw output is darker than October's; told to the user on 2026-12-07 "
              "before any run (A9)")
ORCHESTRATOR = {
    "1": "the score cell first; the page only on SFL-candidate",
    "2": "seal on origin/board, by pushed seal commits, one at a time, rebased, never forced (A7)",
    "3": "the page set is brdr-3's clean songs plus brda-1's (after A1 and A2: at most 19)",
    "4": "the entry's fallback is brd-rebuild's sealed preset",
    "5": "sfl-october only on a candidate",
    "R1": "adopted: on a candidate, sfl-october decides which entry the page carries",
    "decision": "delegated technical calls under the user's standing instruction of 2026-11-23; the user said yes to "
                "this check on 2026-12-06",
}
AMENDMENTS = {
    "A1": "the start_fold0 leak kind (LEAK_RULE): asserted for Phase A's 19 songs; U4's leak table holds it for the page",
    "A2": "Phase B's set is at most 19 (brdr-3's unflagged songs and brda-1's fold-0-clean songs); its power at 19; at "
          "a candidate the hand-back gives the implied share and the power there",
    "A3": "the wording limit for SFL-none (A3_LIMIT) and the planner's fix (LOSS_WORDING)",
    "A4": "the rows beside (BESIDE a to d), never deciding; RESTS_NOTE on the hand-back's first line when it applies",
    "A5": "SFL-candidate is a mean-only gate, never called 'passes'",
    "A6": "U0 declares only this key, SFL_TABLE and its guard, the constants and the rows beside; the page's table, its "
          "board.py hooks and its ledger keys move to U4, after a Phase B amendment with its own review",
    "A7": "each seal commit rebased on origin/board right before its push, never forced; ledger conflicts keep both "
          "sets of rows in push order; one agent pushes at a time",
    "A8": "the machine rules in the chain: the PACE licence daemon never touched, no permanent delete, no worktree "
          "removal while a job runs, pgrep -fl for render processes and the 15 GB disk check before each launch",
    "A9": PREDICTION,
}
PHASE_B = {
    "when": "only on SFL-candidate, after sfl-october, under a short amendment with its own review",
    "songs": ("brdr-3's unflagged clean songs (stemfit-no1) and brda-1's fold-0-clean real-amp clean songs "
              "(stemfit-no24): at most 19; the 11 brda-1 songs October fold 0 trained on are out (A1)"),
    "power_19": {"source": "board.power on origin/board, 4,000 draws (the review)",
                 "tie_0.1": {"0.60": 0.22, "0.65": 0.39, "0.70": 0.59, "0.75": 0.78},
                 "tie_0.3": {"0.60": 0.26, "0.65": 0.46, "0.70": 0.70, "0.75": 0.88}},
    "not_now": "BRDF_TABLE, READ_TABLES and READ_SLOTS hooks and the page keys are U4's (A6)",
}
HOME_GROUND = ("built songs only;", "truths reachable in the plugin;", "the true DI has the average-guitar form;",
               "the opponent is the sealed board entry (sibling folds on 8 of 18 songs);",
               "the 18 songs were scored many times before.")
HOME_GROUND_NOTE = "home ground: " + " ".join(HOME_GROUND)


def declaration():
    """`phase_board_stemfit_lufs`'s code-built part (the ledger holds it before any render; a test holds them equal)."""
    d = {"keys": {"this": KEY, "declared_for_later": list(KEYS[1:]), "read_from": B.BOARD_REF},
         "names": {"entry": ENTRY, "read": READ, "rows": list(ROWS), "opponent": OPPONENT, "nets": list(NETS),
                   "data_folder": f"<data>/{DATA_DIR}/{CELL_DIR}", "grepped_free": list(NAMES_GREPPED),
                   "code": ["learn/board_stemfit.py", "learn/board_stemfit_check.py", "learn/board_stemfit_chain.zsh"]},
         "gate": GATE, "prediction": PREDICTION, "drift_signals": list(DRIFT_SIGNALS), "orchestrator": ORCHESTRATOR,
         "amendments": AMENDMENTS,
         "songs": {"roots": list(ROOTS), "cls": CLS, "rule": SONG_RULE, "counts": SONG_COUNTS,
                   "leak": {"kind": LEAK_KIND, "rule": LEAK_RULE}},
         "carrier": {"levelling": LEVELLING, "levellings": D.LEVELLINGS, "rule": CARRIER_RULE,
                     "rule_repro": RULE_REPRO, "preview": {**PREVIEW, "fails": list(PREVIEW["fails"])},
                     "preview_rule": PREVIEW_RULE, "fallback": FALLBACK_RULE, "fallback_stop": FALLBACK_STOP},
         "cell": {"search": SEARCH_RULE, "score": SCORE_RULE, "repro": REPRO_RULE, "x_floor": X_FLOOR,
                  "lag_flag_samples": LAG_FLAG_SAMPLES, "stop_reasons": list(STOP_REASONS), "bar": BAR,
                  "deciding": DECIDING_RULE, "a3_limit": A3_LIMIT, "loss_wording": LOSS_WORDING,
                  "rests_note": RESTS_NOTE, "beside": BESIDE,
                  "table": {"order": [c["code"] for c in SFL_TABLE],
                            "cells": {c["code"]: {k: c[k] for k in ("match", "when", "then", "best")}
                                      for c in SFL_TABLE}, "states": len(sfl_states())}},
         "phase_b": PHASE_B, "home_ground": list(HOME_GROUND), "schemas": SCHEMAS}
    return json.loads(json.dumps(d))


# --- the command line (zero renders) ---------------------------------------------------------------------------------------

def cmd_table(_args):
    print(f"SFL_TABLE: {[c['code'] for c in SFL_TABLE]}; guard: {sfl_table_problems() or 'passes'}")


def cmd_declare(_args):
    print(json.dumps(declaration(), indent=1, ensure_ascii=False))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_stemfit", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("table").set_defaults(fn=cmd_table)
    sub.add_parser("declare").set_defaults(fn=cmd_declare)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
