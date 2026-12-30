"""brd-dyn: the pure core and the declaration (`docs/board-plan.md`, section "brd-dyn"; ledger `board`
`phase_board_dyn`). Unit U0 of the planner's plan (handover plans/crunch-dynamics-plan.md, sha256 f4ca91e8), with the
independent review's binding amendments A1 to A13 and the orchestrator's calls O1 to O4, Q1 and Q2 applied (they
override the plan's body).

brd-dyn is brd-rebuild's pipeline (brd-ceil's search through a dry guitar rebuilt from the song's own X-LANCE stem by
October C′) with one change: a level stage learned on trusted pairs multiplies C′'s output by a gain over time,
output = C′(stem) x 10^(g(t)/20), C′ frozen, before the board's carrier rule. Two reads, one a class: `brdd-1` (built
crunch, against the crunch slot's best: brd-model today) and `brdd-2` (built clean, against the clean slot's best when
the page is made: brd-rebuild or brd-model).

Before any training, the premise check P1 (O1: a strict gate; no trainer code before its cell): on the 14 stored
searched crunch songs, two oracle rows through brd-rebuild's search, each preset then scored through the true DI:
- `dyn-true-di`: the song's stored true DI as the carrier, levelled as every carrier, checked for finite, length and
  activity; exempt from the placement check only (Q2: aligned by construction; brd-ceil searches it at lag 0);
- `dyn-true-level`: C′'s stored output times the gain that makes it carry the stored true DI's 5-ms level (Q1, a′:
  the stage's own loss optimum, refined before the carrier rule), then the full carrier rule. It runs only on DYNP's
  coded call (the true-DI row at -0.10 or beyond).
Both are oracle rows (they read the truth): drift-signal diagnostics that gate the training, never results.

    $MAIN -m learn.board_dyn table     # the four tables and their guards (zero renders)
    $MAIN -m learn.board_dyn declare   # phase_board_dyn's code-built part, as JSON

Nothing here renders, separates, trains or reads a file. No numpy at import (the level functions import it when
called). Tested in tests/test_board_dyn.py. The only module that reads truth for this entry is
`learn/board_dyn_check.py` (U1, P1's rows and score); the launcher is `learn/board_dyn_chain.zsh` (U6). U2 to U5 (the
level stage's trainer, the entry run, the fresh songs, the pages) are declared here and built only after P1 says
DYNP-level (O1).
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

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import carrier_placement as CP  # noqa: E402  (stdlib at import)

# --- names, keys, folders ------------------------------------------------------------------------------------------------

DYN, READ_CRUNCH, READ_CLEAN = B.DYN, B.READ_DYN_CRUNCH, B.READ_DYN_CLEAN
DYN_PAIRS, DYN_SECONDS, BRDD_TABLES = B.DYN_PAIRS, B.DYN_SECONDS, B.BRDD_TABLES
BRDD1_TABLE, BRDD2_TABLE = B.BRDD1_TABLE, B.BRDD2_TABLE
RECIPE = "cprime-dynfit"                 # entry.json's rebuilds_di: October C′, frozen, times the learned level stage
NET_NO1, NET_NO24 = "dynfit-no1", "dynfit-no24"
NETS = (NET_NO1, NET_NO24)
ROW_TRUE_DI, ROW_TRUE_LEVEL = "dyn-true-di", "dyn-true-level"
ROWS = (ROW_TRUE_DI, ROW_TRUE_LEVEL)
NAMES_GREPPED = ("brd-dyn", "brdd-", "BRDD", "board_dyn", "board-dyn", "dynfit", "dyn_level", "dyn-level",
                 "phase_board_dyn", "DYNP", "DYNF", "DYNS", "dyn-true", "cprime-dynfit")   # free on origin/board

KEY = "phase_board_dyn"
KEY_PREMISE = KEY + "_premise"           # P1: rows.json's and plan.json's sha256, before any P1 render
KEY_PREMISE_STOP = KEY + "_premise_stop"  # a coded P1 stop (DYNP-stopped): stop.json's sha256
KEY_PREMISE_OUT = KEY + "_premise_outcome"   # P1's cell and outcome.json's sha256, after the audit
KEY_FIT = KEY + "_fit"                   # P2 (after DYNP-level): the features' and the leak table's sha256
KEY_NETS = KEY + "_nets"                 # the two kept level nets' sha256 (nets.json)
KEY_FIT_OUT = KEY + "_fit_outcome"       # P2's DYNF cell
KEY_DATA_ROUND = KEY + "_data_round"     # the one data round, only on DYNS-crunch-round
KEY_STORED = KEY + "_stored"             # P3's run plan
KEY_STORED_OUT = KEY + "_stored_outcome"  # P3's DYNS cells
KEY_STOP = KEY + "_stop"                 # a coded stop after P1
KEY_ENTRY = B.ENTRY_KEY_PREFIX + DYN
KEY_READ_CRUNCH = B.READ_KEY_PREFIX + READ_CRUNCH
KEY_READ_CLEAN = B.READ_KEY_PREFIX + READ_CLEAN
DYN_KEYS = (KEY, KEY_PREMISE, KEY_PREMISE_STOP, KEY_PREMISE_OUT, KEY_FIT, KEY_NETS, KEY_FIT_OUT, KEY_DATA_ROUND,
            KEY_STORED, KEY_STORED_OUT, KEY_STOP, KEY_ENTRY, KEY_READ_CRUNCH, KEY_READ_CRUNCH + "_outcome",
            KEY_READ_CLEAN, KEY_READ_CLEAN + "_outcome")

DATA_DIR = "board-dyn"                   # under the data root: premise/, stored/, crunch/, clean/
PARTS = ("premise", "stored", "crunch", "clean")
LEVEL_DIR = "learn/dyn-level"            # under the data root: the level stage's features and nets (protect in cleanup)
SCHEMAS = {"rows": "board-dyn-rows-1", "plan": "board-dyn-plan-1", "repro": "board-dyn-repro-1",
           "run": "board-dyn-run-1", "score": "board-dyn-score-1", "stop": "board-dyn-stop-1",
           "outcome": "board-dyn-outcome-1"}


def dyn_root(data=None):
    """<data>/board-dyn."""
    return pathlib.Path(data or B.DATA).expanduser() / DATA_DIR


def premise_root(data=None):
    return dyn_root(data) / "premise"


def level_root(data=None):
    return pathlib.Path(data or B.DATA).expanduser() / LEVEL_DIR


# --- the stored songs (P1, P3; zero renders) --------------------------------------------------------------------------------

STORED_ROOTS = {"board": "the board root", "screen": "brd-search's screen root", "clean3": "brdr-3's clean root"}
PREMISE_ROOTS = ("board", "screen")      # the clean3 root holds no crunch song
STORED_RULE = ("a stored song is a song of the root's draw.json of the class whose brd-rebuild entry (sealed: "
               "phase_board_entry_brd-rebuild, phase_board_rebuild_page2_entry, brdr-3's) holds a searched preset: in "
               "its presets, not in its fallbacks, not flagged. Crunch: the board and screen roots (14: 13 on one "
               "backing session, 1 on another); clean: the board, screen and clean3 roots (24)")
STORED_COUNTS = {"crunch": 14, "clean": 24}


def stored_songs(draw_songs, entry, cls):
    """(Pure.) STORED_RULE on one root: the draw's songs of `cls` brd-rebuild searched (in its presets, not a fallback,
    not flagged), in tag order."""
    pres, fb, fl = set(entry.get("presets") or {}), set(entry.get("fallbacks") or {}), set(entry.get("flagged") or {})
    return sorted(s["tag"] for s in draw_songs if s.get("cls") == cls and s["tag"] in pres and s["tag"] not in fb
                  and s["tag"] not in fl)


# --- the level (A1 with Q1 (a′), A11; numpy when called) --------------------------------------------------------------------

SR = 48000
LEAD = int(round(B.LEAD_IN_S * B.CARRIER_SR))   # 12,000: a carrier's lead-in (silence before a rebuilt DI)
FRAME = 240                              # 5-ms frames at 48 kHz: the stage's gain rate and its target's frames
FLOOR_DB = 50.0                          # the target's frames: within 50 dB of the DI's loudest; below it, the floor
REFINE = 3                               # Q1 (a′): passes after the first, each g += target - the output's level
LEVEL_TOL_DB = 0.5                       # A1: the row's output carries the DI's 5-ms level within 0.5 dB (median over
#                                          the active frames, per song, read before the carrier rule)
LAG_BELOW_HZ = 2000.0                    # A11: C′'s output against the DI, GCC-PHAT below 2 kHz (`rank_margin.gcc_lag`)
LAG_MAX = 2000
LEVEL_RULE = {
    "frames": f"{FRAME} samples (5 ms at 48 kHz), not overlapping, from the clip's first sample; a frame's level is "
              "10 log10 of its mean square",
    "scaling": "each signal at unit RMS over its 10 s before its frames are measured (the usual RMS scaling)",
    "target": f"the stored true DI's frame level, time-aligned to C′'s output (A11), floored at its loudest frame less "
              f"{FLOOR_DB:g} dB; the active frames are those at or above the floor",
    "gain": "g in dB a frame, linearly interpolated between frame centres to every sample (held at the ends); the "
            "output is C′'s output times 10^(g/20)",
    "oracle": f"Q1 (a′), the orchestrator's call: g starts at target - C′'s frame level and is refined {REFINE} times "
              "(g += target - the output's frame level) so the output carries the target's 5-ms level: the stage's "
              "own loss optimum (its loss is L1 on the level after the gain), applied before the carrier rule; then "
              "the carrier rule as for every carrier",
    "check": f"before the carrier rule, the median over active frames of |output level - target| is at most "
             f"{LEVEL_TOL_DB:g} dB on every song, else P1 stops (DYNP-stopped: the oracle was not built)",
    "lag": f"A11: the lag of C′'s output against the DI's 10 s (GCC-PHAT below {LAG_BELOW_HZ:g} Hz, at most "
           f"{LAG_MAX} samples); the DI is shifted onto C′'s timing before its frames are measured (its lead-in and "
           "zeros past its end fill the shift); the lags are recorded",
    "c_prime": "C′'s output is brd-rebuild's stored rebuilt DI (its file under brd-rebuild's run folder, its sha256 in brd-rebuild's "
               "sealed plan): C′'s forward pass, fold 2's eq_to with a zero curve (identity) and the LUFS step, one "
               "scalar from the raw output, which the unit-RMS scaling removes",
    "no_transplant_steps": "A1: no re-EQ and no LUFS step of rank_margin.transplant's; the carrier rule's levelling "
                           "(song_bank.measure) is the board's, as for every carrier",
}


def frame_db(x, hop=FRAME):
    """(numpy.) A signal's frame levels in dB (non-overlapping frames of `hop` samples; a tail shorter than a frame is
    left out)."""
    import numpy as np

    x = np.asarray(x, np.float64)
    k = len(x) // hop
    return 10 * np.log10(np.mean(x[:k * hop].reshape(k, hop) ** 2, axis=1) + 1e-20)


def unit_rms(x):
    """(numpy.) x at unit RMS."""
    import numpy as np

    x = np.asarray(x, np.float64)
    r = float(np.sqrt(np.mean(x ** 2)))
    if not r > 0:
        raise ValueError("a silent signal has no level")
    return x / r


def gain_curve(g, n, hop=FRAME):
    """(numpy.) Frame gains in dB, linearly interpolated between frame centres to n samples, as linear factors."""
    import numpy as np

    g = np.asarray(g, np.float64)
    centres = np.arange(len(g)) * hop + (hop - 1) / 2.0
    return 10 ** (np.interp(np.arange(n), centres, g) / 20.0)


def aligned_section(di, lag, n, lead=LEAD):
    """(numpy.) The stored DI's section onto the rebuild's timing: di is the DI section with its lead-in (lead + n
    samples, the board's DI form); the rebuild lags the DI's 10 s by `lag` samples (`rank_margin.gcc_lag(rebuild,
    di[lead:])`), so sample i of the result is di[lead + i - lag] (zeros outside)."""
    import numpy as np

    di = np.asarray(di, np.float64)
    pad = abs(int(lag)) + lead + n
    z = np.concatenate([np.zeros(pad), di, np.zeros(pad)])
    s = pad + lead - int(lag)
    return z[s:s + n]


def level_target(d, floor_db=FLOOR_DB, hop=FRAME):
    """(numpy.) The target frame levels of the (aligned) DI section at unit RMS, floored, and the active frames.
    -> (target dB, active mask)."""
    import numpy as np

    ld = frame_db(unit_rms(d), hop)
    floor = float(ld.max()) - floor_db
    return np.maximum(ld, floor), ld >= floor


def oracle_gain(c, d, refine=REFINE, hop=FRAME):
    """(numpy.) Q1 (a′): the gain in dB a frame that makes c (C′'s output) carry d's target frame level, refined
    `refine` times through the interpolated gain. -> (g, target, active, [median error after each pass])."""
    import numpy as np

    c = np.asarray(c, np.float64)
    tgt, act = level_target(d, hop=hop)
    lc = frame_db(unit_rms(c), hop)
    m = min(len(tgt), len(lc))
    tgt, act, lc = tgt[:m], act[:m], lc[:m]
    g = tgt - lc
    hist = []
    for k in range(refine + 1):
        ly = frame_db(unit_rms(c * gain_curve(g, len(c), hop)), hop)[:m]
        hist.append(float(np.median(np.abs(ly - tgt)[act])))
        if k < refine:
            g = g + (tgt - ly)
    return g, tgt, act, hist


def level_error(y, tgt, act, hop=FRAME):
    """(numpy.) {median, p95} of |y's frame level at unit RMS - tgt| over the active frames."""
    import numpy as np

    ly = frame_db(unit_rms(y), hop)
    m = min(len(ly), len(tgt))
    e = np.abs(ly[:m] - tgt[:m])[act[:m]]
    return {"median": float(np.median(e)), "p95": float(np.percentile(e, 95))}


def level_stats(x, d):
    """(numpy.) The review's beside measures of x against d (both at unit RMS, 10-ms frames): quiet frames (20 to 40 dB
    under d's loudest) and loud frames (within 10 dB of it) as mean dB differences, the crest difference
    (`rank_margin.crest_db`), and the 1-ms level spread inside d's loud 10-ms frames (median difference)."""
    import numpy as np

    from learn import rank_margin as RM

    n = min(len(x), len(d))
    x, d = unit_rms(np.asarray(x, np.float64)[:n]), unit_rms(np.asarray(d, np.float64)[:n])
    fx, fd = frame_db(x, 480), frame_db(d, 480)
    pk = fd.max()
    quiet, loud = (fd < pk - 20) & (fd > pk - 40), fd > pk - 10

    def spread(v):
        k = len(v) // 480
        f = v[:k * 480].reshape(k, 10, 48)
        return (10 * np.log10(np.mean(f ** 2, axis=2) + 1e-20)).std(axis=1)

    return {"quiet_db": float(np.mean(fx[quiet] - fd[quiet])) if quiet.any() else None,
            "loud_db": float(np.mean(fx[loud] - fd[loud])),
            "crest_db": float(RM.crest_db(x) - RM.crest_db(d)),
            "spread_1ms_db": float(np.median(spread(x)[loud] - spread(d)[loud]))}


# --- P1's rows and checks (U1; the orchestrator's Q2) -----------------------------------------------------------------------

ROW_RULE = {
    ROW_TRUE_DI: ("the song's stored true DI (the song's truth folder, the board's DI form with its own lead-in) through "
                  "board_build.carrier_checks against silence + the stem, as every carrier; Q2: exempt from the "
                  "placement check only (aligned by construction; brd-ceil searches it at lag 0), it must pass finite, "
                  "length and activity; its placement is printed beside. A ceiling for any rebuild net in this pipeline"),
    ROW_TRUE_LEVEL: ("brd-rebuild's stored C′ output times 10^(g/20), g the oracle gain (LEVEL_RULE), with silence in "
                     "front, through board_build.carrier_checks with the full rule (placement included). A ceiling for "
                     "a level-only fix: the stage's own oracle (A1, Q1)"),
}
SEARCH_RULE = ("brd-rebuild's search, unchanged, through the row's carrier: the stem blanked outside half A as the target "
               "(board_ceil.blank_truth), the J0 judge on half A at lag 0 (board_search_run.j0_judge), brd-model's sealed "
               "preset on brd-model's amp as the start (board_search_run.choose_start), START_TOL, budgets 200 / 16 / 48 "
               "(board_search_run.stage); the start reference rendered once in a fresh process "
               "(board_rebuild_run.start_reference); the first two songs alone (--first 2); a technical refusal reruns "
               "once; a song still refused keeps brd-model's preset (counted; its ln is 0, no render)")
SCORE_RULE = ("each row's preset through the song's stored true DI (board.render_preset, 2 renders a song, on this "
              "code's render path, X), J0 against the stored true guitar on both halves (board.judge_truth); the row's "
              "number a song is ln(J0 of the row / J0 of brd-model) on half B, brd-model's from its stored score.json "
              "(the original path, carried to X by phase_board_x_carry: at most 0.0194 ln a song)")
X_FLOOR = 0.0194                         # A6: phase_board_x_carry's max_abs_ln_shift_per_song
REPRO_RULE = ("A6: before any row's search, the path reproduces brd-rebuild's start reference on the plan's first two "
              "songs with October's stored carrier: |ln(J0 now / J0 stored)| at most phase_board_x_carry's per-song "
              f"floor {X_FLOOR} (2 renders a song); a miss or a skip stops P1 (DYNP-stopped). The search's own START_TOL "
              "start check is unchanged. Zero-render beside it: the carrier rule on brd-rebuild's stored rebuilt DI "
              "reproduces its stored carrier bit-exact on every song, else P1 stops")
FALLBACK_STOP = 3                        # board_rebuild.FALLBACK_STOP, reused (no new bar): songs dropped or fallen back
DROP_RULE = (f"a song whose true-DI carrier fails finite, length or activity, or whose level carrier fails the carrier "
             f"rule, is dropped from both rows (paired songs) and counted; {FALLBACK_STOP} or more dropped stops P1 "
             f"(brd-rebuild's FALLBACK_STOP, reused); the same for songs a row's search leaves at brd-model's preset")
LAG_FLAG_SAMPLES = 96                    # board_rebuild.LAG_FLAG_SAMPLES: a first-two start beyond +-96 samples stops
STOP_REASONS = ("the carrier rule on brd-rebuild's stored rebuilt DI does not reproduce its stored carrier",
                f"{FALLBACK_STOP} or more songs dropped (a carrier failing) or fallen back (a refused search)",
                f"the level oracle misses the DI's 5-ms level by more than {LEVEL_TOL_DB:g} dB (median, before the rule)",
                "the start reference with October's stored carrier is not reproduced within the X floor (A6)",
                f"a first-two song's lag estimate beyond +-{LAG_FLAG_SAMPLES} samples")
STOP_REASONS_V1 = STOP_REASONS           # phase_board_dyn's five; the code review's amendment 4 adds the sixth
STOP_REASONS = STOP_REASONS_V1 + ("a scored song's J0 through the true DI is not finite or not positive (no song "
                                  "leaves a row unseen: the code review's amendment 4)",)


# --- P1's table, DYNP (A4, A5; the orchestrator's calls) --------------------------------------------------------------------

PREMISE_BAR = -0.10                      # A5: a lenient premise gate on the mean alone (a wrong drop is the costly error)
AT, ABOVE, NONE, NOT_RUN = "at -0.10 or beyond", "above -0.10", "no song", "not run"
UNCHANGED = "unchanged"                  # P1 to P3 never move a slot: every cell's "best"


def premise_mark(row):
    """(Pure.) A row's premise mark: AT when its mean is -0.10 or beyond, ABOVE otherwise, NONE without a mean."""
    m = (row or {}).get("mean")
    if m is None:
        return NONE
    return AT if m <= PREMISE_BAR + 1e-12 else ABOVE


DYNP_TABLE_V1 = (                        # as phase_board_dyn declared it; DYNP_TABLE is the amended one (below)
    {"code": "DYNP-stopped", "match": {"stopped": True},
     "when": "a coded P1 stop (STOP_REASONS)",
     "then": "nothing proceeds; to the orchestrator with stop.json (sealed under phase_board_dyn_premise_stop)",
     "best": UNCHANGED},
    {"code": "DYNP-no-carrier", "match": {"stopped": False, "true_di": ABOVE, "true_di_amp": (ABOVE, NONE)},
     "when": "dyn-true-di's mean is above -0.10, and so is its mean on the songs where brd-model's amp is the truth's",
     "then": ("route 1 is dropped for crunch: even the true DI as the carrier does not reach the size the ear follows, "
              "with brd-model's amp held and the stem as the target. No training. To the user: route 2 (a learned tone "
              "measure); and that one more row (the true DI on the true amp) would say whether the amp pick is the "
              "lever"), "best": UNCHANGED},
    {"code": "DYNP-no-carrier-amp", "match": {"stopped": False, "true_di": ABOVE, "true_di_amp": AT},
     "when": "dyn-true-di's mean is above -0.10, but at -0.10 or beyond on the songs where brd-model's amp is the "
             "truth's (A4)",
     "then": ("no training. To the user, not 'route 2': a faithful carrier may need a song-only amp choice through it. "
              "The priced option: each amp's start rendered through the carrier against the stem, then a search on the "
              "songs whose amp changes; or route 2"), "best": UNCHANGED},
    {"code": "DYNP-carrier-only", "match": {"stopped": False, "true_di": AT, "true_level": ABOVE,
                                            "true_level_amp": (ABOVE, NONE)},
     "when": "dyn-true-di at -0.10 or beyond; dyn-true-level above -0.10, on all songs and on the right-amp songs",
     "then": ("the carrier matters, its level alone does not. No level stage. To the user with both numbers: a "
              "crunch-led fine-tune of the whole net (October's 1a terms; low odds by the October record; a 1-ms oracle "
              "row first is the review's non-binding suggestion) or route 2"), "best": UNCHANGED},
    {"code": "DYNP-carrier-only-amp", "match": {"stopped": False, "true_di": AT, "true_level": ABOVE,
                                                "true_level_amp": AT},
     "when": "dyn-true-di at -0.10 or beyond; dyn-true-level above -0.10, but at -0.10 or beyond on the right-amp "
             "songs (A4)",
     "then": ("no level stage yet. To the user with both numbers: the level fix may need a song-only amp choice "
              "through the carrier (the priced option as in DYNP-no-carrier-amp), a crunch-led fine-tune, or route 2"),
     "best": UNCHANGED},
    {"code": "DYNP-level", "match": {"stopped": False, "true_di": AT, "true_level": AT},
     "when": "both rows at -0.10 or beyond",
     "then": ("P2 (U2 to U5 are built; A13: the user is told before any training). Whether each row is decided, and the "
              "level row's share of the true-DI row, are printed"), "best": UNCHANGED},
)

# The code review's amendment 1 (2026-12-06, phase_board_dyn_amend): dyn-true-di's carrier is the true DI after the
# carrier rule's levelling, which is also a whole-signal EQ toward the average guitar (song_bank.measure), not the raw
# DI brd-ceil and the score use. The drop cells say so and offer the raw-DI row (priced, never run automatically)
# before route 1 is called dropped. Matches and codes are unchanged.
ROW_RAW_DI = "dyn-raw-di"                # offered only: runs on the user's yes (KEY_RAW_DI)
RAW_DI_NOTE = ("dyn-true-di's carrier is the true DI after the carrier rule's levelling, which re-EQs it toward the "
               "average guitar (song_bank.measure: a whole-signal EQ, then the LUFS step), not the raw DI brd-ceil and "
               "the score use; on the stored songs that rule alone adds about +2.8 dB (median) of quiet-frame fill to a "
               "perfect carrier, so a miss here may be the rule's and not the carrier content's")
RAW_DI_OFFER = ("before route 1 is called dropped, the priced option (about 3.45k renders, never run automatically): "
                "the raw-DI row dyn-raw-di, the stored true DI with the LUFS step only (no EQ), the same search and "
                "score; it runs only on the user's yes, sealed as phase_board_dyn_raw_di")
_AMENDED_THEN = {
    "DYNP-no-carrier": ("route 1 is not yet dropped for crunch: dyn-true-di, the true DI through the carrier rule, does "
                        "not reach the size the ear follows, with brd-model's amp held and the stem as the target. "
                        + RAW_DI_NOTE + ". No training. To the user: " + RAW_DI_OFFER + "; else route 2 (a learned "
                        "tone measure); and one more row (the true DI on the true amp) would say whether the amp pick "
                        "is the lever"),
    "DYNP-no-carrier-amp": ("no training. " + RAW_DI_NOTE + ". To the user, not route 2 alone: a faithful carrier may "
                            "need a song-only amp choice through it (the priced option: each amp's start rendered "
                            "through the carrier against the stem, then a search on the songs whose amp changes); and "
                            + RAW_DI_OFFER + "; or route 2"),
}
DYNP_TABLE = tuple({**c, "then": _AMENDED_THEN.get(c["code"], c["then"])} for c in DYNP_TABLE_V1)


def dynp_states():
    """Every reachable state: the stop; the true-DI row above -0.10 (the level row not run); at -0.10 or beyond (the
    level row run). The right-amp marks may be NONE (no right-amp song left)."""
    out = [{"stopped": True}]
    for a in (AT, ABOVE, NONE):
        out.append({"stopped": False, "true_di": ABOVE, "true_di_amp": a, "true_level": NOT_RUN,
                    "true_level_amp": NOT_RUN})
        for lv in (AT, ABOVE):
            for la in (AT, ABOVE, NONE):
                out.append({"stopped": False, "true_di": AT, "true_di_amp": a, "true_level": lv, "true_level_amp": la})
    return out


def dynp_table_problems(table=DYNP_TABLE):
    return B.table_problems(table, (UNCHANGED,), dynp_states())


def level_runs(true_di_row):
    """(Pure.) DYNP's call for the second row: dyn-true-level runs only when dyn-true-di's mean is -0.10 or beyond."""
    return premise_mark(true_di_row) == AT


def dynp_outcome(rows, stopped=None):
    """(Pure.) P1's coded cell. rows: {"dyn-true-di": row, "dyn-true-level": row or None}, each row {"mean", "lo90",
    "hi90", "songs", "by_amp": {"right": row, "wrong": row}, ...}. stopped: stop.json's body or None."""
    if stopped:
        state = {"stopped": True}
    else:
        di, lv = rows.get(ROW_TRUE_DI), rows.get(ROW_TRUE_LEVEL)
        state = {"stopped": False, "true_di": premise_mark(di),
                 "true_di_amp": premise_mark(((di or {}).get("by_amp") or {}).get("right"))}
        if state["true_di"] == NONE:
            raise SystemExit("dyn-true-di has no mean: score it first")
        if state["true_di"] == AT:
            if lv is None:
                raise SystemExit("dyn-true-di is at -0.10 or beyond: dyn-true-level runs before the cell")
            state["true_level"] = premise_mark(lv)
            state["true_level_amp"] = premise_mark((lv.get("by_amp") or {}).get("right"))
            if state["true_level"] == NONE:
                raise SystemExit("dyn-true-level has no mean")
        else:
            state["true_level"] = state["true_level_amp"] = NOT_RUN
    code = B.table_code(state, DYNP_TABLE)
    cell = next(c for c in DYNP_TABLE if c["code"] == code)
    out = {"code": code, "state": state, "when": cell["when"], "then": cell["then"], "rule": PREMISE_RULE}
    if not stopped:
        di, lv = rows.get(ROW_TRUE_DI), rows.get(ROW_TRUE_LEVEL)
        out["decided_better"] = {r: bool(x and x.get("hi90") is not None and x["hi90"] < 0)
                                 for r, x in ((ROW_TRUE_DI, di), (ROW_TRUE_LEVEL, lv))}
        out["level_share_of_true_di"] = (lv["mean"] / di["mean"] if lv and di and di.get("mean") else None)
    return out


PREMISE_RULE = ("each row: ln(J0 of the row / J0 of brd-model) on half B through the true DI, one song one cluster, the "
                "mean with its 90% delete-one-song jackknife (board_search.jk_row); a row's mark is its mean alone, at "
                "-0.10 or beyond or above it (A5: a lenient premise gate, not 'passes'); beside, never deciding: whether "
                "it is decided (the interval wholly below 0), the split by amp (brd-model's amp is the truth's or not: "
                "the -amp cells, A4) and by session, half A, the search's own view through its carrier against the "
                "true DI's, brd-rebuild's stored row on the same songs, the level row's share of the true-DI row")


# --- P2's table, DYNF (A3) ------------------------------------------------------------------------------------------------

DYNF_TABLE = (
    {"code": "DYNF-learned", "match": {"crunch_lower_both": True, "kept_zero": False},
     "when": "on crunch, the mean level error of C′ + stage is decided lower than C′'s for both nets (each net's read "
             "half, clustered by DI file, 90%), and neither kept step is 0",
     "then": "P3 (the stored songs through brd-dyn's path)", "best": UNCHANGED},
    {"code": "DYNF-flat", "match": ({"crunch_lower_both": False}, {"kept_zero": True}),
     "when": "otherwise (a kept step 0 on either net included)",
     "then": ("no board run. To the user: the stem alone does not reveal the compression. Options: a level stage that "
              "is also told the candidate preset's gain block, or the measured average DI's dynamics as the carrier's "
              "level (both need a yes), or route 2"), "best": UNCHANGED},
)


def dynf_states():
    return [{"crunch_lower_both": a, "kept_zero": b} for a in (True, False) for b in (True, False)]


def dynf_table_problems(table=DYNF_TABLE):
    return B.table_problems(table, (UNCHANGED,), dynf_states())


def decided_lower(row):
    """(Pure.) A row of (DI file, stage error - C′ error) is decided lower: its 90% interval wholly below 0."""
    return bool(row) and row.get("hi90") is not None and row["hi90"] < 0


def dynf_outcome(nets):
    """(Pure.) P2's cell. nets: {net: {"crunch_row": jk row of (DI file, stage error - C′ error) on the read half,
    "kept_step": int}} for both nets."""
    if sorted(nets) != sorted(NETS):
        raise SystemExit(f"DYNF reads both nets {NETS}, got {sorted(nets)}")
    state = {"crunch_lower_both": all(decided_lower(nets[n].get("crunch_row")) for n in NETS),
             "kept_zero": any(int(nets[n]["kept_step"]) == 0 for n in NETS)}
    code = B.table_code(state, DYNF_TABLE)
    cell = next(c for c in DYNF_TABLE if c["code"] == code)
    return {"code": code, "state": state, "when": cell["when"], "then": cell["then"]}


# --- P3's table, DYNS (A5, A10) -----------------------------------------------------------------------------------------------

PASSES, LEAN, WORSE, OTHER = "passes", "lean", "decided worse", "other"


def rule_of(row, bar=0.10):
    """(Pure.) A5's three-way rule on ln(J0 brd-dyn / J0 the slot's best): PASSES (the house rule: the 90% interval
    wholly below 0 and the mean at -0.10 or beyond), LEAN (the mean at -0.10 or beyond, not decided), WORSE (the
    interval wholly above 0), OTHER."""
    if not row or row.get("mean") is None:
        return OTHER
    m, lo, hi = row["mean"], row.get("lo90"), row.get("hi90")
    if m <= -bar + 1e-12:
        return PASSES if (hi is not None and hi < 0) else LEAN
    if lo is not None and lo > 0:
        return WORSE
    return OTHER


DYNS_TABLE = (
    {"code": "DYNS-crunch-page", "match": {"cls": "crunch", "rule": PASSES},
     "when": "crunch, brd-dyn / brd-model on the 14 stored songs passes (decided better, the mean at -0.10 or beyond)",
     "then": "brdd-1", "best": UNCHANGED},
    {"code": "DYNS-crunch-lean", "match": {"cls": "crunch", "rule": LEAN},
     "when": "crunch: the mean at -0.10 or beyond, not decided (A5)",
     "then": "brdd-1 only on the user's yes (undecided is not failed); the numbers to the user", "best": UNCHANGED},
    {"code": "DYNS-crunch-round", "match": {"cls": "crunch", "rule": (WORSE, OTHER), "top_bin_worse": True,
                                            "round_done": False},
     "when": "crunch: otherwise, and P2's top lift bin is decided worse than the rest (A10), and the data round has not "
             "run",
     "then": "the one data round (1,500 crunch pairs; 25 GB free at launch), then P2 and P3 once more",
     "best": UNCHANGED},
    {"code": "DYNS-crunch-none", "match": ({"cls": "crunch", "rule": (WORSE, OTHER), "top_bin_worse": False},
                                           {"cls": "crunch", "rule": (WORSE, OTHER), "round_done": True}),
     "when": "crunch: otherwise, with no data-round trigger, or after the round",
     "then": "no crunch page; crunch keeps its best; route 2 is next", "best": UNCHANGED},
    {"code": "DYNS-clean-page", "match": {"cls": "clean", "rule": PASSES},
     "when": "clean, brd-dyn / the clean slot's best on the 24 stored songs passes",
     "then": "brdd-2", "best": UNCHANGED},
    {"code": "DYNS-clean-lean", "match": {"cls": "clean", "rule": LEAN},
     "when": "clean: the mean at -0.10 or beyond, not decided (A5)",
     "then": "brdd-2 only on the user's yes; clean keeps its best", "best": UNCHANGED},
    {"code": "DYNS-clean-worse", "match": {"cls": "clean", "rule": WORSE},
     "when": "clean: decided worse (the interval wholly above 0)",
     "then": ("no clean page; clean keeps its best; the size is reported as the routing cost (A13: what a clean song "
              "routed as crunch would get)"), "best": UNCHANGED},
    {"code": "DYNS-clean-none", "match": {"cls": "clean", "rule": OTHER},
     "when": "clean: otherwise",
     "then": "no clean page; clean keeps its best; the size reported", "best": UNCHANGED},
)


def dyns_states():
    out = [{"cls": "crunch", "rule": r} for r in (PASSES, LEAN)]
    out += [{"cls": "crunch", "rule": r, "top_bin_worse": a, "round_done": b} for r in (WORSE, OTHER)
            for a in (True, False) for b in (True, False)]
    out += [{"cls": "clean", "rule": r} for r in (PASSES, LEAN, WORSE, OTHER)]
    return out


def dyns_table_problems(table=DYNS_TABLE):
    return B.table_problems(table, (UNCHANGED,), dyns_states())


def dyns_outcome(cls, row, top_bin_worse=False, round_done=False):
    """(Pure.) One P3 class row's cell. row: the jk row of ln(J0 brd-dyn / J0 the slot's best) on half B."""
    state = {"cls": cls, "rule": rule_of(row)}
    if cls == "crunch" and state["rule"] in (WORSE, OTHER):
        state.update({"top_bin_worse": bool(top_bin_worse), "round_done": bool(round_done)})
    code = B.table_code(state, DYNS_TABLE)
    cell = next(c for c in DYNS_TABLE if c["code"] == code)
    return {"code": code, "state": state, "when": cell["when"], "then": cell["then"]}


# --- A2's lift bins and A10's data-round trigger ---------------------------------------------------------------------------

LIFT_BINS = 4                            # equal-width bins over the training pairs' own lift range
THIN_SHARE = 0.05                        # a bin under 5% of the training crunch pairs merges into its inner neighbour
LIFT_RULE = (f"A2: {LIFT_BINS} equal-width lift bins over the training crunch pairs' own range (min to max of the lift "
             "measured on each training pair, stem against its DI); a bin holding under "
             f"{THIN_SHARE:.0%} of them merges into its neighbour toward the middle (an end bin into its only neighbour; "
             "an inner bin into the smaller neighbour), repeated until none is thin. Computed from the training pairs "
             "only; never from a board song. Inside crunch the bins are drawn equally; crunch and clean half each")


def lift_bins(lifts, n_bins=LIFT_BINS, thin=THIN_SHARE):
    """(Pure.) A2's bin edges [e0, ..., ek] over the lifts (equal width, thin bins merged). The last bin is closed."""
    xs = [float(v) for v in lifts]
    if not xs:
        raise ValueError("no lifts")
    lo, hi = min(xs), max(xs)
    if hi == lo:
        return [lo, hi]
    edges = [lo + (hi - lo) * i / n_bins for i in range(n_bins + 1)]
    need = thin * len(xs)

    def counts(e):
        out = [0] * (len(e) - 1)
        for v in xs:
            j = min(sum(1 for b in e[1:-1] if v >= b), len(out) - 1)
            out[j] += 1
        return out

    while len(edges) > 2:
        c = counts(edges)
        thin_bins = [j for j, k in enumerate(c) if k < need]
        if not thin_bins:
            break
        j = thin_bins[0]
        if j == 0:
            del edges[1]
        elif j == len(c) - 1:
            del edges[-2]
        else:
            del edges[j + 1 if c[j + 1] <= c[j - 1] else j]   # into the smaller neighbour
    return edges


def bin_of(v, edges):
    """(Pure.) The bin index of one lift."""
    return min(sum(1 for b in edges[1:-1] if v >= b), len(edges) - 2)


def cluster_diff(rows, t90=None):
    """(Pure apart from `pretrain_set.t90`.) rows: [(cluster, in_top: bool, value)]. The mean in the top group less
    the mean in the rest, with its 90% delete-one-cluster jackknife t interval. -> {"diff", "lo90", "hi90",
    "clusters"} (no interval under 3 clusters)."""
    if t90 is None:
        from learn import pretrain_set as PS

        t90 = PS.t90

    def diff(rs):
        top = [v for _, t, v in rs if t]
        rest = [v for _, t, v in rs if not t]
        if not top or not rest:
            return None
        return sum(top) / len(top) - sum(rest) / len(rest)

    point = diff(rows)
    names = sorted({c for c, _, _ in rows})
    out = {"diff": point, "clusters": len(names), "lo90": None, "hi90": None}
    if point is None or len(names) < 3:
        return out
    th = [d for d in (diff([r for r in rows if r[0] != k]) for k in names) if d is not None]
    n = len(th)
    if n < 3:
        return out
    mt = sum(th) / n
    se = math.sqrt((n - 1) / n * sum((x - mt) ** 2 for x in th))
    h = t90(n - 1) * se
    return {**out, "lo90": point - h, "hi90": point + h, "se": se, "df": n - 1}


DATA_ROUND_RULE = ("A10: the stage's residual quiet-frame error (dB, frames 20 to 40 dB under the DI's loudest) on P2's "
                   "read half, a value a pair, clustered by DI file; the top lift bin (A2) against the rest; decided "
                   "worse when the 90% delete-one-DI-file interval of (top mean - rest mean) lies wholly above 0. Only "
                   "then, and only when P3's crunch row is not at -0.10 or beyond, the one data round runs (DYNS)")


def data_round_trigger(rows, edges):
    """(Pure apart from t90.) rows: [(DI file, lift, residual quiet error)]; edges: A2's bins. -> (decided worse?,
    the row)."""
    top = len(edges) - 2
    r = cluster_diff([(c, bin_of(l, edges) == top, v) for c, l, v in rows])
    return bool(r["lo90"] is not None and r["lo90"] > 0), r


# --- the level stage (U2, declared now; built only after DYNP-level: O1) ----------------------------------------------------

STAGE = {
    "what": "output = C′(stem) x 10^(g(t)/20); C′ frozen (October fold by folds.json, O3); g in dB on 5-ms frames, "
            "interpolated to samples (LEVEL_RULE); applied to C′'s output before the board's carrier rule",
    "input": "frame rate 5 ms: the stem's log-mel (64 bands), the stem's frame level, C′'s output frame level; from "
             "the stem alone",
    "net": "three 1-D convolutions and a two-layer bidirectional GRU (128 units) over the 2,000 frames, one output a "
           "frame; declared in code before training, never changed on board songs",
    "target": "Q1 (a′): the gain that makes C′'s output carry the DI's 5-ms target level (LEVEL_RULE's oracle, the "
              "stage's own loss optimum), the DI time-aligned to C′'s output per pair (A11: the lag measured per pair "
              "and its distribution recorded; a planted-lag test)",
    "loss": "L1 on the output's level in dB after the gain, at 10 ms and at 50 ms, on the active frames; each scale "
            "weighted to an equal share at step 0 (October's share rule), computed on training pairs only; no STFT; "
            "the CPU",
    "sampling": "half crunch, half clean; inside crunch the A2 lift bins drawn equally (LIFT_RULE)",
    "nets": {NET_NO1: "trains on GOAT player group two, validates on group one (player 1)",
             NET_NO24: "trains on group one, validates on group two (players 2 and 4)"},
    "bases": "each net sees C′'s outputs from October folds 0 and 2, so it works on either base",
    "selection": "A3: each net's validation player's DI files split (seeded, by DI file) into a selection half and a read "
                 "half; the kept step, the share rule's step-0 calibration where it uses validation data, and the 0.2% "
                 "rule use the selection half only; DYNF reads the read half only, clustered by DI file",
    "kept": "the lowest selection-half level error, step 0 (g = 0, C′ exactly) included; a later step replaces it only "
            "when lower by more than 0.2%; a kept step 0 on either net is DYNF-flat",
    "stops": "a non-finite loss, a fold or data hash mismatch, the disk guard; output under learn/direc-sep/, "
             "learn/rebuild-gap/ or learn/stem-pairs/ refused; fit and features wait until no render or separation runs",
    "bit_exact": "A12: apply with a zeroed stage reproduces brd-rebuild's stored rebuilt DI bit-exact on two songs, under "
                 "$TORCH_PY with OMP_NUM_THREADS=2 on the CPU; a skip is a failure of the check",
    "features_disk": "the stem's log-mel stored once a pair, not once a fold (about 1.5 GB at float32 per the review)",
    "pairs": "learn/stem-pairs (2,941 pairs: 1,787 crunch, 1,154 clean; sealed by phase_board_retrain_pairs), zero "
             "renders, zero separations for the first fit",
}
SEED_SPLIT = B.BOARD_SEED + 12           # A3's selection/read split, by DI file
KEEP_REL = 0.002
LEAK_KINDS = ("di_file", "session", "player", "lender_session", "label", "own_session", "fold", "backing")
LEAK_RULE = ("A8: the stem-pairs leak kinds (DI file, session, player, lender session, label, own session) re-run "
             "against each dynfit net's actual training rows for every P3 song and every brdd song, plus the fold row "
             "(a pair is used with a base fold only if that fold never saw its DI band: board_rebuild3.leak_row) and "
             "the backing row (a fresh song's backing session is never a session of the stem-pairs bank); any hit "
             "stops; re-run after a data round")
DATA_ROUND = {"pairs": 1500, "labels": "crunch labels whose existing pairs sit in the upper half of the measured lift",
              "launch_free_gb": 25.0, "renders_min": 38, "separations_min": 70, "gb": 7.0,
              "note": "the 'upper half of the lift' was motivated by the stored board crunch songs sitting at the 89th "
                      "lift percentile: a training-distribution choice informed by board songs, not an entry "
                      "parameter (the review's section 1 caveat, told to the user)"}

# --- the pages (U4, U5; declared now) ------------------------------------------------------------------------------------

BRDD1_SONGS = ("every fresh crunch DI file first, then crunch DI files used before with a new true preset (a stored "
               "mild-crunch label of another DI file and player, never one that DI had) and a new backing, up to 24 "
               "songs; each DI file at most once a page (A8)")
BRDD1_BACKINGS = ("at least three sessions, 6 to 8 songs each, amps balanced: the stored crunch session, the stored clean "
                  "session in no K3 fold, and the backing builder's new sessions outside the stem-pairs bank; one scope "
                  "card a new session")
BRDD1_BESIDE = ("fresh-DI songs only; reused DIs that were P1 or P3 songs (A8); by session at 95% and clustered by "
                "session; by net; by whether brd-model's amp is the truth's; the score with its halves; the carrier's "
                "view against the true DI's; fallbacks")
BRDD2_RULE = ("A7: the second letter is board.current_bests(...)[('built', 'clean')] when the page is made "
              "(brd-rebuild or brd-model); brdr-4's clean songs on sessions outside the stem-pairs bank (bank sessions "
              "last in brdr-4's session order: a requirement passed to brdr-4, O4); before the page, brdd-2's song "
              "count outside the bank and its power (board.power) are printed; if too few, brdd-2 builds its own clean "
              "songs by U4's rules. If brdr-4's key is not sealed yet, brd-dyn joins it as a third letter and brdr-4's "
              "deciding row stays byte-equal (the page notice names the three-letter context)")
PAGE_RULE = {"letters": 2, "repeats": B.REPEATS, "layout": "the regular layout, ranks with ties, letters balanced "
                                                           "within session",
             "deciding": "brd-dyn over the page's second, all two-letter songs, 90% delete-one-song interval",
             "hold": "the score's 90% interval of ln(J0 brd-dyn / J0 the second) on half B wholly above 0 with the mean "
                     "at +0.10 or beyond: no page unless the user asks (BRDD-held)",
             "min_share": B.MIN_SHARE}
POWER_24 = {(0.75, 0.0): 0.77, (0.75, 0.2): 0.91, (0.80, 0.0): 0.91, (0.80, 0.2): 0.98}   # board.POWER_FIGURES at 24
POWER_12 = {(0.75, 0.0): 0.65, (0.75, 0.2): 0.69}
HOME_GROUND = ("built songs only;", "truths reachable in the plugin;", "C′'s weights predate the trusted-data rule;",
               "training guitars come from the same dataset as most songs, never the same player for a song;",
               "P1 and P3 used the 14 stored crunch songs, the page uses others;", "reused DIs are counted.")
HOME_GROUND_NOTE = "home ground: " + " ".join(HOME_GROUND)


def brdd_outcome(rid, cards, n_first, first, second, stopped=False, held=False, sim_draws=B.POWER_DRAWS):
    """(Pure apart from the interval helpers and the power simulation.) A brdd read's coded cell on its own table
    (keyed by read id): a stop, the hold, or the page's all row of first over second."""
    table = BRDD_TABLES[rid]
    if first != DYN or second not in DYN_SECONDS["crunch" if rid == READ_CRUNCH else "clean"]:
        raise SystemExit(f"{rid}: {first} over {second} is not a declared pair")
    if stopped or held:
        state = {"stopped": True} if stopped else {"stopped": False, "held": True}
        code = B.table_code(state, table)
        cell = next(c for c in table if c["code"] == code)
        return {"code": code, "state": state, "then": cell["then"],
                "best": B.row_best(cell["best"], first, second), "home_ground": HOME_GROUND_NOTE}
    got = B.entry_outcome(cards, n_first, first, second,
                          tuple({**c, "match": {k: v for k, v in c["match"].items() if k not in ("stopped", "held")}}
                                for c in table if c["code"] not in ("BRDD-stopped", "BRDD-held")),
                          sim_draws=sim_draws)
    got["best"] = B.row_best(got["best"], first, second)
    got["home_ground"] = HOME_GROUND_NOTE
    return got


# --- the declaration ------------------------------------------------------------------------------------------------------

GATE = {
    "board_entry": "brd-dyn: brd-rebuild's pipeline with a level stage learned on a frozen C′; reads brdd-1 (crunch, "
                   "against the crunch slot's best) and brdd-2 (clean, against the clean slot's best). This declaration "
                   "builds P1, which decides whether the entry can exist before any training",
    "product_change": "heard above on crunch: crunch songs get brd-dyn's preset; clean changes only on a heard win, else "
                      "it keeps its best; shipping weights stays the user's D4 call",
    "cheapest": "P1: two oracle rows on the 14 stored crunch songs (at most about 7.5k renders) before any trainer code "
                "(O1)",
    "next": "DYNP: no-carrier (or -amp) drops the route for crunch, to the user; carrier-only (or -amp) to the user; "
            "level runs P2 (DYNF), then P3 (DYNS), then the pages (BRDD)",
    "end_to_end": "P1's rows are oracle rows: drift-signal diagnostics that gate the training, never results; the entry "
                  "is judged by ear on fresh songs against the class's current best",
}
ORCHESTRATOR = {
    "O1": "P1 is a strict gate: no trainer code before P1's cell; U2 to U5 are not built now",
    "O2": "two level nets split by GOAT player, as brd-rebuild-2: each song rebuilt by the net that never trained on its "
          "player",
    "O3": "the base is the October fold brd-rebuild would use for the song (fold 2 where the session is in no K3 fold); "
          "C′ is not retrained in this round",
    "O4": "brdr-4's session order puts the stem-pairs bank's sessions last (A7: a requirement)",
    "Q1": "(a′): g refined before the carrier rule until the stage's output carries the stored DI's 5-ms level; then the "
          "carrier rule as for every carrier; the 0.5-dB check read before the rule; the carrier figures beside (its "
          "level against the stored DI and against the dyn-true-di carrier; quiet, loud, crest, 1-ms spread). Reason: "
          "the stage's own loss optimum (its ceiling), and both rows go through the same levelling",
    "Q2": "(ii): the true DI is exempt from the carrier rule's placement check only (aligned by construction: brd-ceil "
          "searches it at lag 0; the check exists to catch misplaced rebuilt carriers); it must pass finite, length and "
          "activity; all 14 run in both rows; the placement figures printed beside; the level row's carrier keeps the "
          "full rule",
    "small": "P1 in the plan's order (dyn-true-di first: running the level row first saves renders only if a passing "
             "level row stood in for the true-DI row, which changes the drop logic); BRDD as two tables keyed by read "
             "id with the clean-slot resolver (board.row_best in current_bests); DYNP's -amp and -stopped cells; "
             "FALLBACK_STOP reused; each row against brd-model's stored half-B J0 with brd-rebuild's stored row beside; "
             "`outcome --phase stored` refuses until U3",
}
AMENDMENTS = {
    "A1": "dyn-true-level is the stage's own oracle: 5-ms frames, the same interpolation, floor and RMS scaling, before "
          "the carrier rule, no transplant re-EQ or LUFS (with Q1's refinement); the acceptance: the DI's 5-ms level "
          "within 0.5 dB on active frames; the long-term-spectrum change reported, not forced; carrier stats beside",
    "A2": "equal-width lift bins with a thin-bin merge rule, from training pairs only (LIFT_RULE)",
    "A3": "selection half and read half per validation player, by DI file (STAGE['selection'])",
    "A4": "P1's rows split by amp (right 5, wrong 9) and by session (13 and 1) beside; the -amp cells",
    "A5": "each cell names its rule: P1 lenient on the mean; P3 crunch the house 'passes' with DYNS-crunch-lean; P3 "
          "clean three-way with the decided-worse row reported",
    "A6": "U1's start-reference reproduction within phase_board_x_carry's per-song floor (REPRO_RULE)",
    "A7": "brdd-2's second is the clean slot's best at the page; the count outside the bank and its power printed; O4 a "
          "requirement (BRDD2_RULE)",
    "A8": "every leak kind against each net's training rows; each DI file once a page; reused P1/P3 DIs beside",
    "A9": "ROADMAP, DOCS-INDEX, the plan doc and the ledger change in U0 and in one post-merge docs commit only",
    "A10": "the data-round trigger coded (DATA_ROUND_RULE, data_round_trigger)",
    "A11": "the target aligned per pair by the measured lag; its distribution recorded; a planted-lag test",
    "A12": "the bit-exact apply under $TORCH_PY, OMP_NUM_THREADS=2, the CPU; a skip is a failure",
    "A13": "the user told before P2 trains: the design (a learned level stage on a frozen C′), the routing (P3's clean "
           "row is what a clean song routed as crunch would get), the lift caveat",
}
DRIFT_SIGNALS = ("P1's two rows are oracle rows (the true DI), one bounded run that only gates the training, never "
                 "quoted as a result", "P2 and P3 are component reads by the score",
                 "component work on the rebuild net, allowed only because its read is the board",
                 "the 14 stored crunch songs are scored again",
                 "real songs get no ear evidence from this plan until a built-song win")
IMPLEMENTER_CALLS = [
    "the level target's sub-floor frames use the floor (the DI's loudest less 50 dB) rather than no gain, so the "
    "oracle also lowers C′'s fill where the DI is near-silent; the active frames (at or above the floor) carry the check",
    "a song a row's search leaves at brd-model's preset (a refusal after its one rerun) scores ln 0 with no render "
    "(it is brd-model's preset); counted toward FALLBACK_STOP",
    "P1's rows use the same paired songs: a song dropped from either row is dropped from both",
    "the 1-ms spread beside is the review's measure (the std of the 1-ms levels inside the DI's loud 10-ms frames, the "
    "carrier's less the DI's, median)",
]


KEY_AMEND = KEY + "_amend"               # the code review's amendments (2026-12-06), before the premise seal
KEY_RAW_DI = KEY + "_raw_di"             # the user's yes for the offered raw-DI row (only then may it run)
RAW_DI_RULE = ("dyn-raw-di's carrier: the stored true DI with the LUFS step only (direc_check.to_lufs, no EQ), checked "
               "for finite, length and activity, exempt from placement as dyn-true-di (Q2); built at zero renders "
               "beside the other two in rows.json but never under the paired drop rule; searched and scored as the "
               "other rows only once origin/board holds phase_board_dyn_raw_di (the user's yes); printed beside DYNP, "
               "never deciding it")
RENDER_PATH_RULE = ("the code review's amendment 2: every start, search and score record carries render_path; repro, "
                    "search and score refuse unless this process's render path (board.render_path_id) is the plan's; "
                    "outcome refuses unless board.render_path_refusal passes (the carry mapped) over the plan, repro, "
                    "every start, search and score record and brd-model's stored score.json files")
ROWS_BESIDE = ("the code review's amendment 1 and its note: beside each song in rows.json, zero renders: the true-DI "
               "carrier (measure(DI)) against the raw DI (quiet, loud, crest, correlation, rank_margin.band_levels); "
               "brd-rebuild's stored carrier against raw C′ (the same); the oracle gain's range and its largest "
               "frame-to-frame step")
MODEL_X_RULE = ("the code review's non-binding note, taken: beside each row, ln(J0 of the row / brd-model's X-rendered "
                "J0) on half B where phase_board_x_parity's sealed x-parity.json holds brd-model's song (the board "
                "root's), so that part of the ratio has no path mix; never deciding")
CODE_REVIEW = {
    "verdict": "PASS WITH AMENDMENTS (2026-12-06), four binding; taken through phase_board_dyn_amend before any seal",
    "1": "the drop cells name the carrier rule's re-EQ and offer the raw-DI row (priced, never run automatically); "
         "the zero-render figures beside in rows.json",
    "2": "the render-path guard (RENDER_PATH_RULE)",
    "3": "the chain records every PID it starts (itself, caffeinate, every python step) and names still-running "
         "shards in STOPPED.json without killing them",
    "4": "no silent song loss: a scored song whose J0 is not finite or not positive stops P1 (STOP_REASONS[5])",
    "not_binding_taken": "the oracle gain's range and largest step in rows.json; brd-model's X-rendered half-B J0 "
                         "beside (MODEL_X_RULE)",
}


def _cells(table):
    return {c["code"]: {k: c[k] for k in ("match", "when", "then", "best")} for c in table}


def declaration(v1=False):
    """The code-built declaration. v1: `phase_board_dyn` as declared (the ledger holds it; a test holds them equal);
    otherwise the amended one `phase_board_dyn_amend` holds (the code review's amendments; `declaration_refusal`
    compares against it)."""
    table, reasons = (DYNP_TABLE_V1, STOP_REASONS_V1) if v1 else (DYNP_TABLE, STOP_REASONS)
    later = list(DYN_KEYS[1:]) + ([] if v1 else [KEY_AMEND, KEY_RAW_DI])
    d = {"keys": {"this": KEY, "declared_for_later": later, "read_from": B.BOARD_REF},
         "names": {"entry": DYN, "reads": {READ_CRUNCH: "crunch", READ_CLEAN: "clean"},
                   "pairs": {k: list(v) for k, v in DYN_PAIRS.items()},
                   "seconds": {k: list(v) for k, v in DYN_SECONDS.items()}, "recipe": RECIPE, "nets": list(NETS),
                   "rows": list(ROWS), "data_folder": f"<data>/{DATA_DIR}", "parts": list(PARTS),
                   "level_folder": f"<data>/{LEVEL_DIR}", "grepped_free": list(NAMES_GREPPED),
                   "code_now": ["learn/board_dyn.py", "learn/board_dyn_check.py", "learn/board_dyn_chain.zsh"],
                   "code_after_p1": ["learn/dyn_level.py", "learn/board_dyn_run.py", "learn/board_dyn_songs.py",
                                     "learn/board_dyn_read.py"]},
         "gate": GATE, "drift_signals": list(DRIFT_SIGNALS), "orchestrator": ORCHESTRATOR, "amendments": AMENDMENTS,
         "implementer_calls": IMPLEMENTER_CALLS,
         "stored": {"roots": STORED_ROOTS, "premise_roots": list(PREMISE_ROOTS), "rule": STORED_RULE,
                    "counts": STORED_COUNTS},
         "premise": {"rows": ROW_RULE, "level": LEVEL_RULE,
                     "constants": {"frame": FRAME, "floor_db": FLOOR_DB, "refine": REFINE, "level_tol_db": LEVEL_TOL_DB,
                                   "lag_below_hz": LAG_BELOW_HZ, "lag_max": LAG_MAX, "x_floor": X_FLOOR,
                                   "fallback_stop": FALLBACK_STOP, "lag_flag_samples": LAG_FLAG_SAMPLES,
                                   "premise_bar": PREMISE_BAR},
                     "search": SEARCH_RULE, "score": SCORE_RULE, "repro": REPRO_RULE, "drops": DROP_RULE,
                     "stop_reasons": list(reasons), "rule": PREMISE_RULE,
                     "order": "dyn-true-di, then dyn-true-level only on DYNP's call (level_runs)",
                     "table": {"order": [c["code"] for c in table], "cells": _cells(table),
                               "states": len(dynp_states())}},
         "fit": {"stage": STAGE, "seed_split": SEED_SPLIT, "keep_rel": KEEP_REL, "lift": LIFT_RULE,
                 "lift_bins": LIFT_BINS, "thin_share": THIN_SHARE, "leak": {"kinds": list(LEAK_KINDS),
                                                                             "rule": LEAK_RULE},
                 "table": {"order": [c["code"] for c in DYNF_TABLE], "cells": _cells(DYNF_TABLE)}},
         "stored_run": {"data_round": DATA_ROUND, "data_round_rule": DATA_ROUND_RULE,
                        "table": {"order": [c["code"] for c in DYNS_TABLE], "cells": _cells(DYNS_TABLE)}},
         "pages": {"brdd-1": {"songs": BRDD1_SONGS, "backings": BRDD1_BACKINGS, "beside": BRDD1_BESIDE},
                   "brdd-2": BRDD2_RULE, "page": PAGE_RULE,
                   "power": {"24": [{"share": s, "tie": t, "power": v} for (s, t), v in sorted(POWER_24.items())],
                             "12": [{"share": s, "tie": t, "power": v} for (s, t), v in sorted(POWER_12.items())]},
                   "home_ground": list(HOME_GROUND),
                   "tables": {rid: {"order": [c["code"] for c in t], "cells": _cells(t)}
                              for rid, t in BRDD_TABLES.items()},
                   "slots": {READ_CRUNCH: [list(s) for s in B.READ_SLOTS[READ_CRUNCH]],
                             READ_CLEAN: [list(s) for s in B.READ_SLOTS[READ_CLEAN]]}},
         "schemas": SCHEMAS}
    if not v1:
        d["keys"]["this"] = KEY_AMEND
        d["premise"]["code_review"] = CODE_REVIEW
        d["premise"]["raw_di"] = {"row": ROW_RAW_DI, "note": RAW_DI_NOTE, "offer": RAW_DI_OFFER, "rule": RAW_DI_RULE,
                                  "key": KEY_RAW_DI}
        d["premise"]["render_path"] = RENDER_PATH_RULE
        d["premise"]["rows_beside"] = ROWS_BESIDE
        d["premise"]["model_x"] = MODEL_X_RULE
    return json.loads(json.dumps(d))


# --- the rule-flip check (after P1's audit; ledger phase_board_dyn_ruleflip) --------------------------------------------------
#
# The orchestrator's technical call of 2026-12-06, from the P1 audit's section 4 (handover dyn-p1-audit.md, CONFIRMED
# WITH CORRECTIONS): before the raw-DI row is offered, does the carrier rule's levelling (song_bank.measure, a whole-signal
# EQ toward the average guitar) flip how the stem ranks presets? A diagnostic (a drift signal: a component read on the 13
# P1 songs, never a result, no entry). No search: each sealed preset rendered once through each of two carriers of the
# true DI, J0 against the stem.

KEY_RULEFLIP = KEY + "_ruleflip"
KEY_RULEFLIP_OUT = KEY_RULEFLIP + "_outcome"
RF_PRESETS = ("brd-model", "brd-rebuild", ROW_TRUE_DI)   # brd-model's sealed start, brd-rebuild's sealed entry, P1's row
RF_DECIDING = ROW_TRUE_DI                                # the preset whose flip decides (the row dyn-raw-di would redo)
RF_CARRIERS = ("measured", "raw")                        # P1's dyn-true-di carrier (measure(DI)) and dyn-raw-di's (LUFS)
RF_CARRIER_ROWS = {"measured": ROW_TRUE_DI, "raw": ROW_RAW_DI}
RF_RENDERS = 2 * len(RF_PRESETS) * len(RF_CARRIERS)      # a song: 12 (board.render_preset, fresh and primed)
RF_SONGS_RULE = ("the 13 P1 songs (plan.json's order); the deciding songs are the right-amp songs (brd-model's amp is "
                 "the truth's) on the backing session that holds most P1 songs: the audit's four first-session "
                 "right-amp songs. The other right-amp song (the other session) and the 8 wrong-amp songs are beside")
RF_MEASURE = ("each preset through each carrier by board.render_preset (2 renders, a fresh primed process, the judge "
              "renders' trim), then J0 against the stem on both halves at lag 0 (board.judge_truth with the stem as the "
              "reference and the carrier as the dry input); half A decides, as the search's own half; J0 against the "
              "true guitar beside on both halves. d(song, preset, carrier) = ln(J0 of the preset / J0 of brd-model's), "
              "against the stem on half A, through that carrier")
RF_RULE = ("a song flips when, for dyn-true-di's preset, d through the measured carrier is below 0 (the rule-levelled "
           "carrier prefers the searched preset) and d through the raw carrier is above 0 (the raw DI prefers "
           "brd-model's). DYNR-flip: on the deciding songs, the mean of d measured is below 0, the mean of d raw is "
           "above 0, and at least 3 of the 4 songs flip (a majority of the four, written before any number); "
           "otherwise DYNR-none. brd-rebuild's preset is read the same way, beside, never deciding")
DYNR_TABLE = (
    {"code": "DYNR-flip", "match": {"flip": True},
     "when": "the carrier rule flips the stem's ranking of dyn-true-di's preset against brd-model's on the deciding "
             "right-amp songs (RF_RULE)",
     "then": ("the rule is the likely lever: offer the user dyn-raw-di (the true DI with the LUFS step only, the same "
              "search and score, about 3.45k renders; it runs only once phase_board_dyn_raw_di holds the user's yes); "
              "the fine-tune and the level stage stay held"), "best": UNCHANGED},
    {"code": "DYNR-none", "match": {"flip": False},
     "when": "no such flip (RF_RULE)",
     "then": ("the rule hypothesis is dropped; route 2 (a learned tone measure) returns as the lead for crunch, with "
              "the numbers; dyn-raw-di is not offered as the next step"), "best": UNCHANGED},
)
RF_DRIFT = ("a component read by the score on the 13 stored P1 songs scored again; an oracle carrier (the true DI); no "
            "entry, no board change")


def dynr_table_problems(table=DYNR_TABLE):
    return B.table_problems(table, (UNCHANGED,), [{"flip": True}, {"flip": False}])


def deciding_songs(songs):
    """(Pure.) RF_SONGS_RULE: songs {tag: {"right_amp", "session"}} -> the right-amp songs on the modal session, in tag
    order."""
    from collections import Counter

    if not songs:
        return []
    top = Counter(s["session"] for s in songs.values()).most_common()
    main = sorted(k for k, n in top if n == top[0][1])[0]
    return sorted(t for t, s in songs.items() if s["right_amp"] and s["session"] == main)


def ruleflip_d(j0):
    """(Pure.) j0: {preset: {carrier: J0 against the stem, half A}} for one song -> {preset: {carrier: d}} for the two
    searched presets (ln against brd-model's J0 through the same carrier)."""
    out = {}
    for p in RF_PRESETS[1:]:
        out[p] = {c: math.log(j0[p][c] / j0[RF_PRESETS[0]][c]) for c in RF_CARRIERS}
    return out


def flips(d):
    """(Pure.) One song's flip for one preset: d measured below 0 and d raw above 0."""
    return d["measured"] < 0 and d["raw"] > 0


def ruleflip_outcome(per_song, deciding):
    """(Pure.) DYNR's cell. per_song: {tag: {preset: {carrier: d}}} (ruleflip_d); deciding: the deciding tags.
    -> {"code", "state", "then", "deciding": {...}, "beside": {...}}."""
    def summary(tags, preset):
        rows = [per_song[t][preset] for t in tags]
        if not rows:
            return {"songs": 0, "mean_measured": None, "mean_raw": None, "flipped": 0, "flipped_tags": []}
        return {"songs": len(rows), "mean_measured": sum(r["measured"] for r in rows) / len(rows),
                "mean_raw": sum(r["raw"] for r in rows) / len(rows),
                "flipped": sum(1 for r in rows if flips(r)),
                "flipped_tags": [t for t in tags if flips(per_song[t][preset])]}

    dec = summary(deciding, RF_DECIDING)
    flip = bool(dec["songs"]) and dec["mean_measured"] < 0 < dec["mean_raw"] and dec["flipped"] >= 3
    state = {"flip": flip}
    code = B.table_code(state, DYNR_TABLE)
    cell = next(c for c in DYNR_TABLE if c["code"] == code)
    rest = sorted(t for t in per_song if t not in deciding)
    return {"code": code, "state": state, "when": cell["when"], "then": cell["then"], "deciding": dec,
            "beside": {"brd-rebuild_deciding": summary(deciding, "brd-rebuild"),
                       "dyn-true-di_other_songs": summary(rest, RF_DECIDING),
                       "brd-rebuild_other_songs": summary(rest, "brd-rebuild")},
            "rule": RF_RULE, "drift": RF_DRIFT}


RF_CALLS = {
    "orchestrator": "the orchestrator's technical call (2026-12-06): declare, then run the audit's rule-flip check; "
                    "flip -> offer dyn-raw-di to the user; no flip -> route 2 returns; at most about 160 renders",
    "implementer": ["dyn-true-di's preset decides (the row dyn-raw-di would redo with the rule removed); brd-rebuild's "
                    "beside",
                    "the audit's amp-ranking renders are not in this batch: with them the batch would be about 312 "
                    "renders (2 x 3 amps x 13 songs x 2 carriers more) against the call's 160, and the start each amp "
                    "would take is not declared; left for the orchestrator",
                    "the code check is HEAD on origin/board with learn/ clean (the P1 plan's commit pin does not apply "
                    "to this later code); every record carries the commit and the render path, and the render path must "
                    "be P1's plan's"]}


def ruleflip_declaration():
    """`phase_board_dyn_ruleflip`'s code-built part (the ledger holds it before any render; a test holds them
    equal)."""
    d = {"keys": {"this": KEY_RULEFLIP, "declared_for_later": [KEY_RULEFLIP_OUT], "read_from": B.BOARD_REF},
         "presets": list(RF_PRESETS), "deciding_preset": RF_DECIDING, "carriers": list(RF_CARRIERS),
         "carrier_rows": RF_CARRIER_ROWS, "renders_a_song": RF_RENDERS, "renders": 13 * RF_RENDERS,
         "songs": RF_SONGS_RULE, "measure": RF_MEASURE, "rule": RF_RULE, "drift": RF_DRIFT, "calls": RF_CALLS,
         "table": {"order": [c["code"] for c in DYNR_TABLE], "cells": _cells(DYNR_TABLE)}}
    return json.loads(json.dumps(d))


# --- the deployable row dyn-cprime-lufs (ledger phase_board_dyn_cprime_lufs) ------------------------------------------------
#
# The orchestrator's call of 2026-12-06 after DYNR-flip, under the user's approval of renders for this crunch route (the
# orchestrator's decision, not the user's yes by name): C′'s stored rebuilt DI (the same one brd-rebuild used: no truth in
# the carrier) levelled by the LUFS step only, no re-EQ, then P1's search and score on the same 13 songs. The levelling is
# a declared parameter of one carrier check (LEVELLINGS), not a fork of the path.

ROW_CPRIME_LUFS = "dyn-cprime-lufs"
KEY_CPRIME = KEY + "_cprime_lufs"           # this declaration, before any of its renders
KEY_CPRIME_PLAN = KEY_CPRIME + "_plan"      # the row's plan (cprime-plan.json) and rows (cprime-rows.json) sealed
KEY_CPRIME_OUT = KEY_CPRIME + "_outcome"
LEVELLINGS = {"rule": "song_bank.measure: the board's carrier rule (the average-guitar EQ, then -22.9 LUFS)",
              "lufs": "direc_check.to_lufs only: -22.9 LUFS, no EQ"}
CPRIME_LEVELLING = "lufs"
CPRIME_RULE = ("dyn-cprime-lufs's carrier: brd-rebuild's stored rebuilt DI (October C′'s output for the song, its "
               "sha256 in brd-rebuild's sealed plan) with silence in front, levelled by the LUFS step only (LEVELLINGS "
               "'lufs'), then the carrier rule's other checks unchanged: finite, length, both halves active at 0.8, "
               "placed within 2 ms of the stem. The same 13 songs as P1 (a song failing a check is dropped and counted; 3 "
               "or more stop the row); P1's search and score unchanged (SEARCH_RULE, SCORE_RULE); its own plan, sealed "
               "before its first render, carries P1's sealed plan's songs, starts and scores; P1's A6 reproduction "
               "stands for the path. No truth enters the carrier: it is the deployable variant")
CPRIME_BAR = PREMISE_BAR
DYNC_TABLE = (
    {"code": "DYNC-candidate", "match": {"mark": AT},
     "when": "dyn-cprime-lufs against brd-model on half B: the mean at -0.10 or beyond (a mean-only gate, not 'passes'; "
             "the decided interval is reported beside)",
     "then": ("the candidate crunch entry for a page: brd-dyn's rebuilt DI becomes October C′ levelled by the LUFS step "
              "only (no level stage), declared as an entry with its own plan, its fresh crunch songs and brdd-1 against "
              "the crunch slot's best (U3 to U5's path); the orchestrator and the user decide the page"),
     "best": UNCHANGED},
    {"code": "DYNC-none", "match": {"mark": (ABOVE, NONE)},
     "when": "the mean above -0.10",
     "then": ("not a candidate: the deployable carrier does not carry the raw-DI row's gain; to the user with "
              "dyn-raw-di's and this row's numbers: route 1 continues only with a new carrier idea, else route 2"),
     "best": UNCHANGED},
)
CPRIME_BESIDE = ("never deciding: the decided interval; the right- and wrong-amp split; by session; half A; the "
                 "search's own view; brd-rebuild's stored row and brd-model's X J0 row on the same songs; P1's "
                 "dyn-true-di and dyn-true-level rows and the dyn-raw-di row on the same songs")


def level_step(levelling):
    """The levelling step a LEVELLINGS name stands for (numpy when called): "rule" song_bank.measure, "lufs"
    direc_check.to_lufs. -> f(x float64) -> float64."""
    if levelling == "rule":
        from learn import song_bank as SB

        return SB.measure
    if levelling == "lufs":
        from learn.direc_check import to_lufs

        return to_lufs
    raise SystemExit(f"no levelling {levelling!r}: {sorted(LEVELLINGS)}")


def carrier_check(raw, gin, levelling, level=None, placement=None):
    """`board_build.carrier_checks` with its levelling step a declared parameter (LEVELLINGS; `level` overrides the
    step, for tests): "rule" equals carrier_checks (tested); every other check unchanged: finite, length, both halves
    active; its place against the input by the reading `placement` names (`carrier_placement`, None: PHASE). Entry-path
    safe (reads no truth). -> (carrier float32 or None, check)."""
    import numpy as np

    from learn import ear_vreal as E

    if levelling not in LEVELLINGS:
        raise SystemExit(f"no levelling {levelling!r}: {sorted(LEVELLINGS)}")
    step = level or level_step(levelling)
    raw = np.asarray(raw, np.float64)
    rec = {"finite": bool(np.isfinite(raw).all()), "samples": int(len(raw)), "activity": None, "placement_ms": None,
           "levelling": levelling}
    car = None
    if rec["finite"] and np.any(raw):
        car = np.asarray(step(raw), np.float32)
        rec["finite"] = bool(np.isfinite(car).all())
    if car is not None and rec["finite"] and len(car) > LEAD:
        rec["activity"] = E.activity(np.asarray(car[LEAD:], np.float64))
        gin = np.asarray(gin, np.float64)
        if len(gin) == len(car):
            rec.update(CP.read(gin[LEAD:], car[LEAD:], placement))
    rec["why"] = B.carrier_refusal(rec) if car is not None else ("silent" if rec["finite"] else "not finite")
    return (car if rec["why"] is None else None), rec


def dync_table_problems(table=DYNC_TABLE):
    return B.table_problems(table, (UNCHANGED,), [{"mark": m} for m in (AT, ABOVE, NONE)])


def dync_outcome(row):
    """(Pure.) The row's cell from its 'all' row (the mean alone; decided beside)."""
    state = {"mark": premise_mark(row)}
    code = B.table_code(state, DYNC_TABLE)
    cell = next(c for c in DYNC_TABLE if c["code"] == code)
    return {"code": code, "state": state, "when": cell["when"], "then": cell["then"],
            "decided_better": bool(row and row.get("hi90") is not None and row["hi90"] < 0), "beside": CPRIME_BESIDE}


def cprime_declaration():
    """`phase_board_dyn_cprime_lufs`'s code-built part (in the ledger before any of the row's renders)."""
    d = {"keys": {"this": KEY_CPRIME, "declared_for_later": [KEY_CPRIME_PLAN, KEY_CPRIME_OUT],
                  "read_from": B.BOARD_REF},
         "row": ROW_CPRIME_LUFS, "levellings": LEVELLINGS, "levelling": CPRIME_LEVELLING, "rule": CPRIME_RULE,
         "bar": CPRIME_BAR, "search": SEARCH_RULE, "score": SCORE_RULE, "beside": CPRIME_BESIDE,
         "decision": ("the orchestrator's call (2026-12-06) after DYNR-flip, under the user's approval of renders for "
                      "this crunch route; not the user's yes by name"),
         "review": ("the orchestrator's quick check is skipped for this row: it reuses P1's reviewed path with the "
                    "levelling step swapped, a declared and tested parameter"),
         "table": {"order": [c["code"] for c in DYNC_TABLE], "cells": _cells(DYNC_TABLE)}}
    return json.loads(json.dumps(d))


# --- the deployable row's song set, amended (ledger phase_board_dyn_cprime_lufs_amend) ---------------------------------------
#
# The audit of dyn-raw-di and dyn-cprime-lufs (CONFIRMED WITH CORRECTIONS, C1): the deployable row's songs are decided by
# its own carrier checks, not by P1's truth-built level carrier. Over P1's 14 stored crunch songs: 3655ef (dropped in P1
# by the level oracle's activity) rejoins and is searched; 4292aa (its own C′-LUFS carrier fails placement) counts as
# brd-model's fallback, ln 0, as a deployed product falls back. The cell is read on 14 songs by the same DYNC rule.

KEY_CPRIME_AMEND = KEY_CPRIME + "_amend"              # this declaration, before 3655ef's renders
KEY_CPRIME_ADD_PLAN = KEY_CPRIME_AMEND + "_plan"      # the added song's plan and rows, sealed before its renders
KEY_CPRIME14_OUT = KEY_CPRIME_AMEND + "_outcome"      # the 14-song cell
CPRIME14_SONGS = 14
CPRIME14_RULE = ("the song set: every stored crunch song of P1's rows (14), each by this row's own carrier checks "
                 "(CPRIME_RULE): a song whose carrier passes is searched and scored under the row's plans (the 12 "
                 "already scored under phase_board_dyn_cprime_lufs_plan; the songs not yet searched, 3655ef, under the "
                 "added plan phase_board_dyn_cprime_lufs_amend_plan, the same search and score); a song whose carrier "
                 "fails (4292aa: placement) counts as brd-model's fallback, ln 0, and toward the stop at 3. The cell: "
                 "DYNC_TABLE on the 14 songs' mean (mean-only, -0.10); the decided interval, the 13-song figure without "
                 "the added song, the 12-song figure, the amp and session splits beside, never deciding")
CPRIME14_NEXT = {
    "DYNC-candidate": ("the cell holds on 14 songs: page brdd-1 on fresh crunch songs from more than one backing "
                       "session (the entry: October C′ levelled by the LUFS step only for crunch songs, the carrier "
                       "rule unchanged for clean, C4), declared and sealed before any of its renders; the fresh-song "
                       "expectation is about -0.12 to -0.145 by the score (C5)"),
    "DYNC-none": ("the cell flips on 14 songs: crunch stays brd-model; to the user with the 14-, 13- and 12-song "
                  "figures and dyn-raw-di's beside; no page"),
}


def cprime14_pairs(scored, fallbacks):
    """(Pure.) The 14-song values: scored {tag: ln B} for searched songs, fallbacks (tags at brd-model's preset: ln
    0). A tag twice refuses."""
    both = set(scored) & set(fallbacks)
    if both:
        raise SystemExit(f"a song both searched and fallen back: {sorted(both)}")
    return sorted(scored.items()) + [(t, 0.0) for t in sorted(fallbacks)]


def cprime14_outcome(row):
    """(Pure.) The 14-song cell: DYNC on the 14 songs' row, with the amendment's next step."""
    out = dync_outcome(row)
    out["then"] = CPRIME14_NEXT[out["code"]]
    return out


def cprime_amend_declaration():
    """`phase_board_dyn_cprime_lufs_amend`'s code-built part (in the ledger before 3655ef's renders)."""
    d = {"keys": {"this": KEY_CPRIME_AMEND, "declared_for_later": [KEY_CPRIME_ADD_PLAN, KEY_CPRIME14_OUT],
                  "read_from": B.BOARD_REF},
         "row": ROW_CPRIME_LUFS, "songs": CPRIME14_SONGS, "rule": CPRIME14_RULE, "next": CPRIME14_NEXT,
         "bar": CPRIME_BAR, "table": {"order": [c["code"] for c in DYNC_TABLE]},
         "why": ("the audit's C1: the deployable row's song set inherited a drop that depended on the truth (3655ef's "
                 "level-oracle carrier); C2: 4292aa at brd-model's fallback is the deployable treatment"),
         "clean": "no clean row; the carrier rule stays the clean default (the audit's C4)",
         "decision": "the orchestrator's call (2026-12-06), under the user's approval of renders for this crunch route"}
    return json.loads(json.dumps(d))


# --- the command line (zero renders) ---------------------------------------------------------------------------------------

def cmd_table(_args):
    for name, codes, why in (("DYNP_TABLE", DYNP_TABLE, dynp_table_problems()),
                             ("DYNF_TABLE", DYNF_TABLE, dynf_table_problems()),
                             ("DYNS_TABLE", DYNS_TABLE, dyns_table_problems()),
                             ("BRDD1_TABLE", BRDD1_TABLE, B.brdd_table_problems(BRDD1_TABLE)),
                             ("BRDD2_TABLE", BRDD2_TABLE, B.brdd_table_problems(BRDD2_TABLE))):
        print(f"{name}: {[c['code'] for c in codes]}; guard: {why or 'passes'}")


def cmd_declare(_args):
    print(json.dumps(declaration(), indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_dyn", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("table").set_defaults(fn=cmd_table)
    sub.add_parser("declare").set_defaults(fn=cmd_declare)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
