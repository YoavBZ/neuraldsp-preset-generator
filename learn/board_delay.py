"""brd-delay: the pure core and the declaration (`docs/board-plan.md`, section "brd-delay"; ledger `board`
`phase_board_delay`). Unit U0 of the delay detector plan (handover plans/delay-detector-plan.md, sha256 e284e50e, with
its appended review decisions), with ALL of the independent review's binding amendments B1 to B7 (review sha256
6a8aa883), the user's answers of 2026-12-09 and the orchestrator's technical calls of the same day.

brd-delay is the product's preset at 0.7.133 (brd-prod: route.json's settings with brd-model's gate, every time effect
off) with the delay block (on/off, time, mix, feedback) set from the song's X-LANCE stem by a dedicated detector: the
time-order measure (`learn/echo_asym.py`) and a small classifier and level regressors fitted on wet and dry twins of
the same performance (`learn/board_delay_fit.py`). It replaces nothing yet; the product stage is Phase 5, its own plan,
only on BRDL-above.

The order (B3, B5): Phase 0 this declaration -> Phase 1, screen part A at zero renders and zero separations (dev, E1e as
filtered by B2, the stem-pairs bank's dry stems; `learn/board_delay_screen.py`): a report, never a freeze -> Phase 2,
the twins' first round (2 batches of 200 pairs, 1,600 renders and 800 separations; `learn/board_delay_twins.py`) and
further batches only on the evidence stop (DLT_TABLE) -> the freeze (`board_delay_fit`, phase_board_delay_freeze) ->
Phase 3, the one held-out read of the 28 brd-fx page songs (DLS_TABLE) -> DLS-page: brdl-1 on those songs (their sealed
brd-prod presets and true DIs; about 4 renders a card); DLS-fresh: a fresh-song page (`learn/board_delay_page.py`'s
census and draw; U6 codes its run, only then); DLS-stop: no board read.

Amendment 1 (2026-12-09, `phase_board_delay_stopped`): after Phase 2's first round read DLT-freeze and its audit, the
user parked brd-delay before the held-out read (BRDL-stopped, STOP): the 28 held-out songs stay unread, the held-out
read refuses, and REOPEN names what reopens it.

    $MAIN -m learn.board_delay table                    # the tables and their guards (zero renders)
    $MAIN -m learn.board_delay declare                  # phase_board_delay's code-built part, as JSON

Nothing here renders, separates or reads audio. No numpy at import. Tested in tests/test_board_delay.py.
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
from learn import board_fx as F  # noqa: E402  (stdlib at import)

# --- names, keys, folders, seeds ---------------------------------------------------------------------------------------------

DELAY, PROD = B.DELAY, B.PROD
READ, READ_2 = B.READ_DELAY, B.READ_DELAY_2
PAIR = B.DELAY_PAIR
BRDL_TABLE = B.BRDL_TABLE
NAMES_GREPPED = ("brd-delay", "brdl-", "BRDL", "DLS-", "DLT-", "board_delay", "board-delay", "phase_board_delay",
                 "echo_asym")            # free on origin/main 7f0cce17 in docs/, the ledger, learn/, tests/, scripts/, skills/
KEY = "phase_board_delay"
KEY_SCREEN_A = KEY + "_screen_a"         # Phase 1's raw report (screen-a.json's sha256, after its audit)
KEY_TWINS = KEY + "_twins"               # Phase 2's twin draw (twins/draw.json's sha256), before any twin render
KEY_FREEZE = KEY + "_freeze"             # the frozen detector: freeze.json's sha256 (code, weights, operating point)
KEY_SCREEN_OUT = KEY + "_screen_outcome"  # the one held-out read and its DLS cell (held-out-read.json's sha256)
KEY_PAGE_DRAW = KEY + "_page_draw"       # brdl-1's songs (DLS-page: the held-out songs that fire; DLS-fresh: a draw)
KEY_ENTRY = B.ENTRY_KEY_PREFIX + DELAY
KEY_READ = B.READ_KEY_PREFIX + READ
KEY_READ_OUT = KEY_READ + "_outcome"
KEYS = (KEY, KEY_SCREEN_A, KEY_TWINS, KEY_FREEZE, KEY_SCREEN_OUT, KEY_PAGE_DRAW, KEY_ENTRY, KEY_READ, KEY_READ_OUT)
SEALS_FROM = "origin/main"

DATA_DIR = "board-delay"                 # under the data root: screen/, twins/, freeze/, page/
PARTS = ("screen", "twins", "freeze", "page")
SEED_TWINS = B.BOARD_SEED + 14           # the twin draw (offsets 3 to 13 are taken)
SEED_PAGE = B.BOARD_SEED + 15            # the page draw
SCHEMAS = {k: f"board-delay-{k}-1" for k in ("features", "screen-a", "twin-draw", "twin-row", "twin-report",
                                              "weights", "freeze", "held-out-read", "held-out-broken", "census",
                                              "page-draw")}
PLAN_SHA256 = "e284e50ec9a05576b44138c0065727c914570d37daae489732ac5a891b934b5c"
REVIEW_SHA256 = "6a8aa883551af6253f52be0445e3ac12ff7c5797f9215fcaba18e2ac1cc73ef8"
CODE_REVIEW_SHA256 = "42d87244c33aed57c07119bbfe0fb072b21f2752e574b81f1e30a5135376cabf"


def root(data=None):
    """<data>/board-delay."""
    return pathlib.Path(data or B.DATA).expanduser() / DATA_DIR


def part_root(part, data=None):
    if part not in PARTS:
        raise SystemExit(f"no part {part!r}: {PARTS}")
    return root(data) / part


# --- the gate and the decisions ----------------------------------------------------------------------------------------------

GATE = {
    "board_entry": ("brd-delay = the product's preset at 0.7.133 (brd-prod) plus the delay block (on/off, time, mix, "
                    "feedback) set from the song by a dedicated detector; opponent brd-prod (the shipped preset, delay "
                    "off on every built song); page brdl-1 (BRDL_TABLE)"),
    "product_change": ("on BRDL-above, generate sets the delay block from the song (Phase 5, its own plan): the detector "
                       "runs as a zero-render stage after separation on both routes and replaces D1's --delay-reader, "
                       "which today forces the model route; song reading wins over research and the product asks the "
                       "user on a conflict (the user, 2026-12-08)"),
    "cheapest": ("zero-render code first; Phase 1 at zero renders and zero separations; Phase 2's first round (1,600 "
                 "renders, 800 separations) before the freeze (B3); then one held-out read of the 28 unheard brd-fx "
                 "page songs, which are the first page if the detector fires on 8 or more (B5: their brd-prod presets "
                 "and true DIs are sealed on disk, about 4 renders a card); fresh songs only if not"),
    "next": ("DLS_TABLE: DLS-page -> brdl-1 on the held-out songs; DLS-fresh -> a fresh-song page sized from the "
             "held-out rates; DLS-stop -> no board read, delay stays as research sets it, the user picks the next "
             "effects route; DLS-broken -> fix and rerun under the unchanged freeze hash. After a page, BRDL_TABLE"),
    "end_to_end": ("yes: song -> the product's preset -> the detector's delay, heard against the song on brdl-1, "
                   "paired, ties allowed; J0 beside and never a hold"),
}
DRIFT_SIGNALS = (
    "(a) the screen is a component read on known truth (wet and dry twins); it only gates the page spend, never "
    "adoption",
    "(b) the planner's look explains why brd-fx's delay loop failed; it is bounded and chose the design; no further "
    "diagnosis runs before the freeze (the review)",
)
USER = {
    "date": "2026-12-09",
    "go": "GO on the reviewed plan (section 3, how this differs from what failed), with B1 to B7 accepted",
    "level": ("unreadable delay level -> the factory population's median (LEVEL_PRIOR, recomputed from the installed "
              "factory folder: mix 0.17, feedback 0.30)"),
    "page_levels": "the page keeps half the delays as shipped and half at a reduced level (the user, 2026-12-08, Q3)",
    "route_3": ("section 7.4(b), releasing route 3's 31 sealed DI files: NOT released (the orchestrator relayed); the "
                "census reports whether a fresh page would need them"),
    "spend": "section 7.6 with the go: Phase 2's first round; the page as the held-out read sizes it",
    "scope": "section 7.7: delay only; reverb and tremolo stay parked; ping-pong and width out (the board is mono)",
}
ORCHESTRATOR = {
    "date": "2026-12-09",
    "7.2": ("the wrong-echo trade-off: the declared rule, most true-ons minus false-ons at the page's wet share, the "
            "whole curve reported; an on-call at the wrong time counts as a false-on (N4 merged into it)"),
    "7.4a": "yes: fresh page songs may use DI files brd-fx already used, with a new section, backing, true preset and delay",
    "7.4c": ("yes: the 13 clean fold-0 DI files may be page songs (the product's rebuild net saw them; both letters "
             "share the dry preset); B2 removes the two that are E1e DI files"),
}
REVIEW = {
    "verdict": "PASS WITH AMENDMENTS (B1 to B7 binding, all accepted; N1 to N5 not binding)",
    "B1": ("the held-out wording (HELD_OUT_WORDING); no one opens the delay fields of brd-fx's page set records before "
           "the freeze (the held-out loader reads only the page draw and the work folders' audio, after the freeze); "
           "D1's beside row there is labelled 'already computed by brd-fx'; DLS-broken reruns only with the freeze "
           "hash unchanged"),
    "B2": ("E1e trains or tunes nothing the freeze holds unless filtered (E1E_RULE: its DI file and backing session "
           "outside the held-out forms and every page tier); a transfer row (trained on E1e, tested on X: dev now, the "
           "twins after Phase 2); the leave-out by session reports the held-out set's sessions apart; dev's four "
           "shared sessions named as a limit (LIMITS)"),
    "B3": "no freeze from Phase 1 alone: Phase 2's first round runs before the freeze (FREEZE_RULE)",
    "B4": ("every constant of the measure declared with its source (echo_asym.CONSTANTS_SOURCE); dev rows are in-sample "
           "and excluded from every rate that drives a projection; later constant changes only from the declared "
           "cross-validation on the twins and filtered E1e; '7 of 8' is quoted only as an unaudited first look"),
    "B5": ("the held-out set is page tier 0: the frozen detector fires on 8 or more of the 28 -> brdl-1 on them "
           "(readability only, true-on and false-on counts beside); otherwise a fresh page with its own merit gate, or "
           "DLS-stop. A fresh page 2 decides alone; the pooled row is beside at 95% (POOL_RULE)"),
    "B6": ("time hits split by a beat multiple of the backing's tempo; false-ons apart on dry forms and reverb-only "
           "forms, and per session; the 16-ms form counts as a miss; catch per wet form on any on-call, false-on from "
           "the bank's dry stems with the held-out dry rate beside; the size rows corrected (96 and 59, 67 and 42); "
           "the cards expected after can't-judge answers (brdd-1's share)"),
    "B7": ("the fresh page's wet blocks hold the delay module only (BLOCK_RULE); the twins' leak test covers all four "
           "pool roots, fold 0 and the page's sessions (board_delay_twins.leak_hits); the census lists the backing "
           "sessions a fresh page may use"),
    "N1": "not done here: the planner's look was not saved (the review accepted the statement on trust)",
    "N2": "done: the costs count about 25% fallbacks (about 210 renders a fresh song) and separation at 4.3 s a clip",
    "N3": "done: the twins' on/off curve with and without the reverb-on-both-sides pairs (twin report)",
    "N4": "done: merged into the orchestrator's section 7.2 call",
    "N5": "done: the label-source overlap (pool DI files that are only twin label sources) reported beside the leak test",
    "screen_stop_wording": "a screen stop reads 'no board read', never 'delay can't be read'",
}

# --- B1: the held-out set ---------------------------------------------------------------------------------------------------

HELD_OUT = "the 28 brd-fx page forms (16 with a delay, 12 without: 6 dry, 6 reverb or tremolo without delay)"
HELD_OUT_WORDING = ("read once by brd-fx's frozen setter (stem cepstrum time, cep_h, J0 delay loop; 21 forms; recorded in "
                    "set/*.json, not inspected beyond the audit's maximum); never read by the new detector; never heard")
HELD_OUT_RULE = {
    "wording": HELD_OUT_WORDING,
    "guard": ("the held-out loader (board_delay_screen.held_out) refuses unless phase_board_delay_freeze is sealed on "
              "origin/main with freeze.json's sha256 and everything it records is unchanged (FREEZE_RULE), and refuses "
              "a second read (held-out-read.json exists, or phase_board_delay_screen_outcome is in the ledger, or an "
              "earlier record is not DLS-broken under this same freeze). It reads the page draw's truth and the work "
              "folders' window audio and rebuilt guitar; it never opens set/*.json's delay fields"),
    "d1_beside": ("D1's row on the held-out set is labelled 'already computed by brd-fx' (brd-fx's setter read the "
                  "same stems' cepstrum); it is read after the freeze and decides nothing"),
    "broken": ("every form is measured before any detector runs; a data fault writes held-out-broken-<k>.json "
               "holding the fault and the freeze's sha256 only (no form, count or detector output), never "
               "held-out-read.json; after the data is fixed the read reruns only under the same freeze (a data "
               "fault, not a result)"),
    "window_sha256": "the read records each form's window audio file's sha256 for the audit (code review N11)",
    "sessions": "3 backing sessions carry 13, 11 and 3 forms, a fourth 1: the by-session rows are beside",
    "beat": ("3 of the 16 delay forms have true times within 1% of 512 ms, the Hazael backing's beat: time hits are "
             "split by a beat multiple (BEAT_RULE)"),
    "out_of_range": "one delay form at 16 ms (mix 1.0) lies outside 60 to 800 ms: it counts as a miss, declared",
}

# --- B2: E1e and the limits ------------------------------------------------------------------------------------------------------

E1E_RULE = ("E1e's 770 clips (original plugin; mixes over each song's own session) train or tune nothing the freeze "
            "holds unless their DI file and backing session are outside every held-out form and every page tier "
            "(the four pool roots' songs, folds 0 and 2): 199 clips kept on 4 sessions (157, 22, 15 and 5 clips); "
            "498 leave by session and 73 by DI file (a fifth pool DI file among them, 7 clips, beyond the plan "
            "review's four). E1e is a transfer row beside (trained on E1e and the bank, tested on X: dev in Phase 1, "
            "the twins in Phase 2's report), never the held-out set's sessions")


def session_name(s):
    """(Pure.) A backing session's comparable name: the last path part, '_Full' and case dropped."""
    n = str(s or "").rstrip("/").split("/")[-1].lower()
    return n[:-5] if n.endswith("_full") else n


def di_name(d):
    """(Pure.) A DI file's comparable name: the part before '@', lower case."""
    return str(d or "").split("@")[0].lower()


def e1e_keep(clips, pool_dis, pool_sessions):
    """(Pure.) B2's filter. clips: [{"i", "di", "session", ...}]; pool_dis, pool_sessions: the held-out forms' and every
    page tier's DI files and backing sessions. -> (kept, {"di": n, "session": n} left out)."""
    dis = {di_name(d) for d in pool_dis}
    ses = {session_name(s) for s in pool_sessions}
    kept, out = [], {"di": 0, "session": 0}
    for c in clips:
        if session_name(c["session"]) in ses:
            out["session"] += 1
        elif di_name(c["di"]) in dis:
            out["di"] += 1
        else:
            kept.append(c)
    return kept, out


LIMITS = (
    "dev and the held-out set share the four pool backing sessions (unavoidable; B2): dev rows are in-sample and "
    "beside only",
    "home ground: the built songs' truths use Morgan's own delay; real records use other units and stereo echoes, and "
    "the board is mono",
    "the held-out page (B5) has three main backing sessions, and its truths' reverb and tremolo are shared by both "
    "letters",
    "the bank's dry stems were rendered on the original plugin (dry parity on X measured at J0 0.009); the twins "
    "render both forms on X",
    "E1e is on the original plugin, whose time effects differ from X's (x-editions-state 2026-12-05): a transfer row "
    "only",
)

# --- the detector (U1, U4) ---------------------------------------------------------------------------------------------------

LEVEL_PRIOR = {"delay/delayMix": 0.17, "delay/delayFeedback": 0.30}
LEVEL_PRIOR_RULE = ("the user (2026-12-09): an unreadable level takes the factory population's median, recomputed from "
                    "the installed X factory folder (board_fx.FACTORY_RULE): the delay mix over the test population "
                    "(the delay-on blocks' mix as shipped and halved in equal share: Q3, as board_fx.GRID), the "
                    "feedback over the delay-on blocks as shipped (feedback is never reduced); rounded to 2 decimals "
                    "(72 delay-on files on 2026-12-09: mix 0.17, feedback 0.30)")
DETECTOR_RULE = {
    "time": ("echo_asym's highest one-way lag on the stem in 60 to 800 ms (refined by a parabola); the mix's lag "
             "beside, never used"),
    "on_off": ("an L2 logistic regression (board_delay_fit.CLASSIFIER) on the stem's and the mix's FEATURES, the "
               "stem-to-mix time agreement and the window's exposure (lufs stem - lufs mix), standardised on the "
               "training rows; classes weighted equally"),
    "level": ("ridge regressors for the mix (in log) and the feedback on the repeat-to-source and second-repeat level "
              "reads; each kept only when it beats LEVEL_PRIOR under the declared cross-validation (FIT_RULE), else "
              "LEVEL_PRIOR"),
    "output": ("brd-prod's preset with delay/delayActive on, delayTime the read time (ms, sync off: board_fx.FIXED), "
               "delayMix and delayFeedback from the regressors or the prior; every other delay key as brd-prod's "
               "preset holds it (product_rebuild's inert reset: brd-model's values); nothing else changes"),
    "renders": "none: the detector reads the stem and the mix only (asserted in U6 through the injected renderer)",
    "rebuilt_guitar": ("the rebuilt guitar's reads are beside only (dev, the held-out set): it carries the echo (the "
                       "planner's look, 7 of 7), but it is missing on the product's fallbacks and on the twins"),
}
TIME_TOL, TIME_TOL_TIGHT = 0.10, 0.05    # a true-on's time gate (D1's); the 5% row beside
BEAT_FRACTIONS = (0.25, 0.5, 0.75, 1.0, 2.0)   # B6: on the beat within 10% of one of these x the beat (3/4: N7)
BEAT_RULE = ("B6: a delay form's true time is 'on the beat' when it lies within 10% of 1/4, 1/2, 3/4 (a dotted "
             "eighth), 1 or 2 beats of its "
             "backing's tempo (the backing's tempo as the page draw resolved it, board_fx.tempo_of); time hits are "
             "reported apart on and off the beat")


def on_beat(true_ms, tempo_bpm, fractions=BEAT_FRACTIONS, tol=TIME_TOL):
    """(Pure.) BEAT_RULE: is a true delay time within tol of a beat fraction of the tempo? None tempo -> None."""
    if not tempo_bpm or not true_ms:
        return None
    beat = 60000.0 / float(tempo_bpm)
    return any(abs(float(true_ms) - f * beat) <= tol * f * beat for f in fractions)


# --- the operating point (the orchestrator's section 7.2 call) ---------------------------------------------------------------

WET_SHARE = 16 / 28                      # the first page's wet share (B5: the held-out set's composition, in the plan)
WET_SHARES_BESIDE = (4 / 5, 2 / 3)       # the fresh page's (board_fx.DRY_SHARE_LOW, DRY_SHARE): curves beside
OPERATING_RULE = ("on the declared cross-validation's held-out scores (FIT_RULE), the threshold that maximises "
                  "expected true-ons minus false-ons per page song at the page's wet share: wet_share x (true-on rate "
                  "- wrong-time rate) on delay-on rows - (1 - wet_share) x on-call rate on delay-off rows. A true-on "
                  "is an on-call on a delay-on row with the read time within 10% of the truth; an on-call on a "
                  "delay-on row at the wrong time counts as a false-on (the orchestrator, section 7.2). Ties go to "
                  "the higher threshold (fewer on-calls); no on-call at all is the floor (objective 0). The whole "
                  "curve is reported, and beside it the curves at wet shares 4/5 and 2/3")


def operating_curve(rows, wet_share=WET_SHARE):
    """(Pure.) rows: [{"score", "wet" (delay on in the truth), "time_ok" (read time within 10%)}]. -> the curve over
    every distinct score as a threshold (an on-call when score >= threshold), plus +inf (never): [{"threshold", "tp",
    "wrong", "fp", "objective"}], rates per delay-on and delay-off row."""
    wet = [r for r in rows if r["wet"]]
    dry = [r for r in rows if not r["wet"]]
    nw, nd = max(1, len(wet)), max(1, len(dry))
    out = []
    for th in sorted({float(r["score"]) for r in rows}) + [math.inf]:
        tp = sum(1 for r in wet if r["score"] >= th and r["time_ok"]) / nw
        wrong = sum(1 for r in wet if r["score"] >= th and not r["time_ok"]) / nw
        fp = sum(1 for r in dry if r["score"] >= th) / nd
        out.append({"threshold": th, "tp": tp, "wrong": wrong, "fp": fp,
                    "objective": wet_share * (tp - wrong) - (1 - wet_share) * fp})
    return out


def operating_point(rows, wet_share=WET_SHARE):
    """(Pure.) OPERATING_RULE: (threshold, its curve row, the curve). Ties to the higher threshold; +inf (never) when
    nothing beats 0."""
    curve = operating_curve(rows, wet_share)
    best = max(curve, key=lambda c: (round(c["objective"], 12), c["threshold"]))
    return best["threshold"], best, curve


# --- Phase 1 (screen A) and Phase 2 (the twins) ---------------------------------------------------------------------------------

SCREEN_A_RULE = {
    "sources": ("brd-fx dev (16 songs, wet and dry forms: stems, mixes, rebuilt guitars on disk; in-sample for the "
                "measure's constants, B4: beside only), E1e filtered by B2 (training and the transfer row), the "
                "stem-pairs bank's dry stems (2,941 usable: negatives; the false-on measure; their mixes recomputed "
                "by stem_pairs.mix_of at zero renders). The held-out stems are not opened"),
    "reads": ("time within 10% and 5% on delay-on rows (stem, mix, rebuilt guitar on dev), by source; the on/off curve "
              "under leave-one-backing-session-out and leave-one-DI-file-out (FIT_RULE) with OPERATING_RULE's point; "
              "the bank's false-on at that point; the mix and feedback error against LEVEL_PRIOR; the E1e-to-X transfer "
              "row (fitted on E1e, read on dev); D1 beside on the same forms (dev: brd-fx's stored D1 reads); "
              "classic_on beside"),
    "then": ("a report (screen-a.json), audited, sealed as phase_board_delay_screen_a; never a freeze (B3): Phase 2's "
             "first round runs next whatever it shows"),
}
BATCH = 200                              # twin pairs a batch
FIRST_ROUND = 2                          # batches before the first evidence check (B3)
TWIN_RULE = {
    "recipes": ("pairs of the stem-pairs bank (plan.json: a DI window, a dry true preset from another DI file's "
                "label, a backing section of the bank's 7 sessions, the mix draws), usable (rendered, built, not "
                "dropped), one twin a DI window per round, seeded (SEED_TWINS)"),
    "leak": ("no twin's DI window is a DI file of any of the four pool roots (folds 0 and 2) or of the held-out set, "
             "and no twin's backing session is a pool or page session (B7); pool DI files that appear only as label "
             "sources are counted beside (N5)"),
    "forms": ("each twin has a dry form (the label preset, every time effect off) and a wet form (the same preset with "
              "the drawn delay block, and with the drawn reverb on both forms where drawn); both rendered on X by "
              "board_fx_build.render_doc (a fresh process, one silent prime, the kept render at 0 s), mixed by "
              "stem_pairs.mix_of with the pair's own recipe, separated by X-LANCE (stem_pairs' separator): 4 renders "
              "and 2 separations a twin. The two forms differ only in the delay block (tested)"),
    "blocks": ("per batch of 200: 100 factory delay modules (the delay module only, board_fx.block_settings at the "
               "bank backing's tempo; 50 as shipped, 50 reduced: Q3) from the twins' factory files, and 100 uniform "
               "draws (time log-uniform in 60 to 800 ms, mix uniform in 0.04 to 0.60, feedback uniform in 0 to 0.60, "
               "the other delay keys from a twin factory file); 50 twins carry a factory reverb module as shipped on "
               "both forms (N3: the curve with and without them). A factory module whose resolved time is under "
               "60 ms (free-running times are not folded) is redrawn from the next file of the twin's seeded order, "
               "so every wet twin's true time lies in 60 to 800 ms (code review N3)"),
    "factory_split": ("the delay-on factory files less every file brd-fx's page draw used (the held-out truths) are "
                      "split once, seeded (SEED_TWINS): half the twins', half the fresh page's (BLOCK_RULE), so no "
                      "page block's file trained the detector"),
    "repeat": "the first 2 twins of a round render their wet form twice; the two must be bit-exact, else a technical stop",
    "stop_rule": ("DLT's check compares two AUCs on the same evaluation rows: every training row except the newest "
                  "batch's twins, scored leave-one-backing-session-out by a fit without and a fit with the newest "
                  "batch added to every fold's training rows (its own session's rows left out too) (code review N4)"),
    "transfer": ("B2's transfer row in the twin report: a fit on E1e (kept) and the bank alone, read on every twin "
                 "form: the AUC, and at its threshold the true-ons, wrong times and false-ons (code review fix 4)"),
    "disk": "about 5.4 MB a twin form (render, mix, stem): about 4.3 GB a first round (code review N10)",
    "machine": "renders under product_parity's machine check (a render slot, at most 3 machine-wide); disk guard 15 GB; "
               "separations in the MSST venv after the renders, never beside them",
}
DLT_TABLE = (
    {"code": "DLT-more", "match": {"first_round": False, "improves": True},
     "when": ("after the first round, on the same evaluation rows (every training row but the newest batch's twins), "
              "the cross-validated on/off AUC with the newest batch in training exceeds the AUC without it by more "
              "than the half-width of the first's 90% delete-one-session interval (TWIN_RULE stop_rule)"),
     "then": "add a batch of 200 (its draw sealed under phase_board_delay_twins' rule), then check again",
     "best": F.UNCHANGED},
    {"code": "DLT-round", "match": {"first_round": True},
     "when": f"fewer than {FIRST_ROUND} batches built (B3: the first round)",
     "then": "build the next batch of the first round", "best": F.UNCHANGED},
    {"code": "DLT-freeze", "match": {"first_round": False, "improves": False},
     "when": "the newest batch did not improve the curve beyond its interval",
     "then": "fit on every batch and freeze (FREEZE_RULE)", "best": F.UNCHANGED},
)


def dlt_states():
    return [{"first_round": True}, {"first_round": False, "improves": True},
            {"first_round": False, "improves": False}]


def dlt_table_problems(table=DLT_TABLE):
    return B.table_problems(table, (F.UNCHANGED,), dlt_states())


def twin_next(batches, check=None):
    """(Pure.) DLT_TABLE's cell after `batches` batches. check: {"with": {"auc", "lo90", "hi90"}, "without": {"auc"}},
    the newest batch's TWIN_RULE stop_rule read (needed from FIRST_ROUND batches on). -> (code, state)."""
    if batches < FIRST_ROUND:
        state = {"first_round": True}
    else:
        new, old = check["with"], check["without"]
        half = (new["hi90"] - new["lo90"]) / 2 if new.get("hi90") is not None and new.get("lo90") is not None else 0.0
        state = {"first_round": False, "improves": bool(new["auc"] - old["auc"] > half)}
    return B.table_code(state, DLT_TABLE), state


FIT_RULE = {
    "training": ("the twins (both forms, every batch), the bank's dry stems (negatives) and E1e as filtered by B2; dev "
                 "and the held-out set never train or tune"),
    "cross_validation": ("leave one backing session out (every session's rows predicted by a fit without them), and "
                         "beside it leave one DI file out; the operating point, the level regressors' test and the "
                         "projection's false-on rate read the session scheme's predictions"),
    "levels": ("each level regressor is kept when its cross-validated mean absolute error on the true-on delay-on rows "
               "(the read time within 10%) is below LEVEL_PRIOR's, the 90% delete-one-session interval of the "
               "difference wholly below 0; else that level is LEVEL_PRIOR's"),
    "constants": "every constant of the fit is declared in board_delay_fit (CLASSIFIER, RIDGE); none is tuned",
}
FREEZE_RULE = ("after Phase 2's evidence stop (DLT-freeze), never from Phase 1 alone (B3): fit on the training rows, "
               "the operating point on the cross-validated scores (OPERATING_RULE), the level regressors or the prior "
               "(FIT_RULE); weights.json written once; freeze.json records the sha256 of weights.json and report.json "
               "(its false-on rate decides DLS-fresh against DLS-stop), of the detector's code "
               "(board_delay_fit.FROZEN_FILES), of every file that builds the read's inputs or decides its cell "
               "(READ_FILES: board_delay, board_delay_screen, board_delay_page, song_aug, board_fx), the source of "
               "board.py's cell functions (READ_FUNCTIONS: table_code, cells_of, matches), numpy's version, and the "
               "census (the supply the projection uses, never recomputed at the read: N8); sealed as "
               "phase_board_delay_freeze before the held-out read; every later stage refuses on any difference "
               "(code review fixes 1 and 2)")

# --- Phase 3: the held-out read and DLS_TABLE (B5) --------------------------------------------------------------------------------

FIRE_MIN = B.BRDL_THIN                   # B5: the held-out songs are page 1 when the detector fires on 8 or more
CATCH_RULE = ("B6: the size rule's catch rate is per wet form: the share of the held-out set's delay forms on which the "
              "frozen detector made any on-call (a wrong time included); the false-on rate is the bank's dry stems' "
              "on-call share at the frozen threshold under the session cross-validation (the freeze report's row), "
              "the held-out set's dry rate beside")
MERIT_RULE = ("on the held-out set: true-ons (delay forms switched on with the time within 10%) exceed false-ons "
              "(no-delay forms switched on, and delay forms switched on at a wrong time). It gates a fresh page's "
              "spend only; on the held-out page itself the gate is the count of on-calls (the review's condition 2)")
DLS_TABLE = (
    {"code": "DLS-broken", "match": {"broken": True},
     "when": "a data fault in the held-out read (a non-finite feature, a misaligned or missing stem or truth)",
     "then": ("held-out-broken-<k>.json holds the fault and the freeze's sha256 only; fix the data and rerun the "
              "read with the freeze unchanged (B1); not a result"), "best": F.UNCHANGED},
    {"code": "DLS-page", "match": {"broken": False, "fires": True},
     "when": f"the frozen detector makes an on-call on at least {FIRE_MIN} of the 28 held-out songs (B5: readability "
             "only; true-on and false-on counts beside)",
     "then": ("brdl-1 on those songs (their sealed brd-prod presets and true DIs; at most 3 one-letter consistency "
              "cards among the rest); page draw sealed (phase_board_delay_page_draw); BRDL_TABLE"),
     "best": F.UNCHANGED},
    {"code": "DLS-fresh", "match": {"broken": False, "fires": False, "merit": True, "supply": True},
     "when": (f"fewer than {FIRE_MIN} on-calls on the held-out set, but its true-ons exceed its false-ons (MERIT_RULE) "
              "and the census supply x the expected two-letter share (SIZE_RULE, from the held-out read's catch and "
              "the bank's false-on) gives at least 8 two-letter cards"),
     "then": ("a fresh-song page brdl-1, sized from the held-out read's observed rates (board_delay_page's census and "
              "draw; its run is U6, coded only then); BRDL_TABLE"), "best": F.UNCHANGED},
    {"code": "DLS-stop",
     "match": ({"broken": False, "fires": False, "merit": False},
               {"broken": False, "fires": False, "merit": True, "supply": False}),
     "when": "otherwise: too few on-calls, and no merit or not enough supply for a readable fresh page",
     "then": ("no board read (never 'delay cannot be read'); report which part fell short (on/off, time or level) with "
              "its numbers; delay stays as research sets it; the user picks the next effects route (BRDL-stopped)"),
     "best": F.UNCHANGED},
)


def dls_states():
    out = [{"broken": True}]
    for m in (True, False):
        for s in (True, False):
            out.append({"broken": False, "fires": True, "merit": m, "supply": s})
            out.append({"broken": False, "fires": False, "merit": m, "supply": s})
    return out


def dls_table_problems(table=DLS_TABLE):
    return B.table_problems(table, (F.UNCHANGED,), dls_states())


def held_out_counts(rows):
    """(Pure.) The held-out read's counts. rows: [{"form", "wet" (a delay in the truth), "kind" ("delay", "dry" or
    "reverb-only": a no-delay form with reverb or tremolo), "on", "time_ok", "session", "on_beat"}]. -> counts and the
    beside splits (B6)."""
    wet = [r for r in rows if r["wet"]]
    dry = [r for r in rows if not r["wet"]]
    tp = [r for r in wet if r["on"] and r["time_ok"]]
    wrong = [r for r in wet if r["on"] and not r["time_ok"]]
    fp = [r for r in dry if r["on"]]
    out = {"songs": len(rows), "on_calls": sum(1 for r in rows if r["on"]), "wet": len(wet), "dry": len(dry),
           "true_on": len(tp), "wrong_time": len(wrong), "false_on_dry": len(fp), "false_on": len(fp) + len(wrong),
           "catch": (sum(1 for r in wet if r["on"]) / len(wet)) if wet else None,
           "dry_false_on_rate": (len(fp) / len(dry)) if dry else None}
    out["by_kind"] = {k: {"forms": sum(1 for r in dry if r["kind"] == k),
                          "on": sum(1 for r in dry if r["kind"] == k and r["on"])} for k in ("dry", "reverb-only")}
    ses = sorted({str(r.get("session")) for r in rows})
    out["by_session"] = {s: {"forms": sum(1 for r in rows if str(r.get("session")) == s),
                             "true_on": sum(1 for r in tp if str(r.get("session")) == s),
                             "false_on": sum(1 for r in fp + wrong if str(r.get("session")) == s)} for s in ses}
    out["beat"] = {str(b): {"delay_forms": sum(1 for r in wet if r.get("on_beat") is b),
                            "time_hits": sum(1 for r in wet if r.get("on_beat") is b and r["on"] and r["time_ok"])}
                   for b in (True, False, None)}
    return out


def dls_outcome(counts, supply_cards, broken=None):
    """(Pure.) Phase 3's cell. counts: held_out_counts; supply_cards: the census supply x r (SIZE_RULE's point, after
    can't-judge). broken: a named data fault, or None."""
    if broken:
        state = {"broken": True}
    else:
        state = {"broken": False, "fires": counts["on_calls"] >= FIRE_MIN,
                 "merit": counts["true_on"] > counts["false_on"],
                 "supply": supply_cards is not None and supply_cards >= FIRE_MIN}
    code = B.table_code(state, DLS_TABLE)
    cell = next(c for c in DLS_TABLE if c["code"] == code)
    return {"code": code, "state": state, "then": cell["then"], "broken": broken, "counts": counts,
            "supply_cards": supply_cards}


# --- the page: its size, its tiers, its blocks (U5) ---------------------------------------------------------------------------

TARGET_TWO_LETTER = F.BRDD1_TWO_LETTER   # 13: brdd-1's two-letter count
BRDD1_CANT_JUDGE = (0, 13)               # brdd-1's can't-judge answers among its 13 two-letter first hearings (B6)
WILSON_Z90 = 1.6448536269514722          # a two-sided 90% interval's z
SIZE_RULE = ("board_fx.page_size with no base: n = ceil(13 / r), r = wet share x catch + dry share x false-on "
             "(board_fx.dry_share: 1/5 when false-on is at most 0.10, else 1/3), capped by the supply; catch per wet "
             "form on any on-call, false-on from the bank (CATCH_RULE). Printed at the point and at catch's 90% Wilson "
             "lower bound; the cards expected on the supply = supply x r, and after can't-judge answers at brdd-1's "
             "observed share (0 of 13). The DLS supply cell reads the point")


def wilson_lo(k, n, z=WILSON_Z90):
    """(Pure.) The Wilson interval's lower end for k of n (None when n is 0)."""
    if not n:
        return None
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return max(0.0, (c - h) / d)


def projection(catch, false_on, supply, catch_k=None, catch_n=None, cant_judge=BRDD1_CANT_JUDGE,
               target=TARGET_TWO_LETTER):
    """(Pure.) SIZE_RULE. -> {"n", "r", "cards", "cards_after_cj", "n_lo", "r_lo", "cards_lo", "cards_lo_after_cj",
    "dry_share"}."""
    keep = 1 - (cant_judge[0] / cant_judge[1] if cant_judge and cant_judge[1] else 0.0)
    n, r = F.page_size(catch, false_on, cap=supply, base=0, target=target)
    out = {"n": n, "r": r, "cards": supply * r, "cards_after_cj": supply * r * keep, "dry_share": F.dry_share(false_on),
           "supply": supply, "target": target, "cant_judge_keep": keep}
    lo = wilson_lo(catch_k, catch_n) if catch_n else None
    if lo is not None:
        n_lo, r_lo = F.page_size(lo, false_on, cap=supply, base=0, target=target)
        out.update({"catch_lo90": lo, "n_lo": n_lo, "r_lo": r_lo, "cards_lo": supply * r_lo,
                    "cards_lo_after_cj": supply * r_lo * keep})
    return out


SIZE_ROWS = (                            # B6 (F5): the plan's rows corrected; a test recomputes them
    {"rates": "D1 on brd-fx dev (1 of 7; 1 of 21)", "catch": 1 / 7, "false_on": 1 / 21, "n13": 105, "n8": 65},
    {"rates": "D1 on the 770 synthetic clips, all delays (15.2%; 10.6%)", "catch": 0.152, "false_on": 0.106,
     "n13": 96, "n8": 59},
    {"rates": "D1, audible third (23.9%; 10.6%)", "catch": 0.239, "false_on": 0.106, "n13": 67, "n8": 42},
)
TIERS = ("held-out", "fold0-clean", "screen", "dev", "route-3")
TIER_RULE = {
    "held-out": ("tier 0 (B5): the 28 held-out songs as built, with their sealed brd-prod presets and true DIs; the "
                 "first page when the detector fires on 8 or more"),
    "fold0-clean": ("tier 1 of a fresh page: the clean fold-0 DI files of the four pool roots (the product's rebuild "
                    "net saw them; the orchestrator's 7.4(c)), less E1e's DI files (B2)"),
    "screen": "tier 2: the 28 held-out DI files, each with a new section, backing, true preset and delay (7.4(a))",
    "dev": "tier 3: brd-fx dev's 16 DI files (the planner's look tuned on them), the same way, last",
    "route-3": ("tier 4: route 3's 31 sealed fresh DI files: NOT released (the user's 7.4(b)); the census reports "
                "whether a fresh page would need them and never opens their list; if they are ever released, "
                "their DI files are first checked against the kept E1e clips, the bank's windows and the twins "
                "(code review N9)"),
}
ROUTE3_FILES = 31                        # the plan's count; the sealed list is never opened here
BLOCK_RULE = ("B7, pinned: a fresh page's wet song holds the delay module only (board_fx.block_settings with "
              "('delay',), sync resolved at its backing's tempo, ping-pong and width off: board_fx.FIXED), from the "
              "fresh page's half of the factory split (TWIN_RULE factory_split: files no twin used), half the wet "
              "songs as shipped and half reduced (the user's Q3, 2026-12-08); dry songs carry no time effect. The "
              "held-out page (B5) keeps its truths as built (whole factory blocks as shipped by brd-fx's PAGE_RULE)")
STOCK_HELD_OUT = "the 0.7.133 stock DIs (Cambridge) under brd-prod's sealed presets, for all 28 songs"
STOCK_RULE = {
    "held_out": ("the held-out page's base is one for all its songs: " + STOCK_HELD_OUT + "; its draw records the "
                 "sealed brd-prod entry (phase_board_entry_brd-prod: presets_sha256 and entry.json's sha256) and this "
                 "base, and builds no product run"),
    "fresh": ("a fresh page takes one base for all its songs: its runner (U6) records board_model.model_data_now() at "
              "plan time and for each song, and refuses on any change (stock_refusal; the stock-DI swap review's B4)"),
    "phase_5": "on BRDL-above, Phase 5's parity runs on the stock in force at that time, named in its plan",
}


def stock_refusal(at_plan, now):
    """(Pure.) STOCK_RULE's fresh-page check: why a song's model data differs from the plan's, or None."""
    if not at_plan:
        return "no model data recorded at plan time"
    diff = sorted(k for k in set(at_plan) | set(now or {}) if (now or {}).get(k) != at_plan.get(k))
    return f"the model data changed since the plan: {diff}" if diff else None


PAGE_RULE = {
    "held_out": ("DLS-page: every held-out song where the frozen detector made an on-call is a two-letter song; at "
                 "most 3 of the rest are one-letter consistency cards (board_fx.one_letter_keep at SEED_PAGE); the rest "
                 "leave the page and count as ties in the all-songs row beside. brd-prod: brd-fx's sealed entry "
                 "(phase_board_entry_brd-prod) on the page root; brd-delay: those presets plus the detector's block"),
    "fresh": ("DLS-fresh: n songs (SIZE_RULE) from the tiers in order (fold0-clean, screen, dev; route-3 never), one "
              "song a DI file, built as brdd-1's (board_dyn_page.draw_page's label rule, new sections and backings "
              "on non-bank sessions), the dry share by board_fx.dry_share; BLOCK_RULE's blocks; the draw sealed before "
              "any build (phase_board_delay_page_draw)"),
    "cards": ("the regular layout: one card a song with its own play and answer buttons, ties allowed, can't-judge and "
              "a note, headphones asked, a guitar-alone switch as an aid only (its use recorded, a beside split)"),
    "score": "J0 sits beside and never holds the page (unlike brd-fx's BRDE-held)",
    "renders": "every compared render with delay on: a fresh process, one silent prime, 0 s (phase_board_fx_tail_amend)",
    "stock": STOCK_RULE,
}
POOL_RULE = ("a fresh page 2 (brdl-2) after BRDL-unknown or BRDL-thin decides alone with its own BRDL cell at 90%; the "
             "pooled row (brdl-1's and brdl-2's two-letter songs, one song one cluster) is beside at 95%, never "
             "deciding (as brdr-1 and brdr-2)")
BESIDE = ("true-on against false-on cards", "right against wrong time", "shipped against reduced", "by class",
          "by backing session (95%) and clustered by session", "fresh against reused DI file",
          "the guitar-alone aid used or not", "the all-songs row with the no-delay songs as ties",
          "the score beside (ln J0 brd-delay / brd-prod, half B), never a hold")
RENDERS = {
    "phase_0_1_3": "0 renders, 0 separations (CPU: the bank's 2,941 stems and mixes, minutes)",
    "phase_2_batch": ("800 renders and 400 separations a batch of 200 twins: about 10 min of renders on 3 processes "
                      "(5,050 an hour, brd-fx dev) and 29 min of separations at 4.3 s a clip, serial, never beside "
                      "renders"),
    "phase_2_first_round": "1,600 renders and 800 separations (about 19 min of renders, 57 min of separations, about 4.3 GB: N10)",
    "held_out_page": "about 4 renders a card (2 a letter: brd-delay's clip and brd-prod's), only where it fires",
    "fresh_page": ("about 210 renders a fresh song (build 2, model 12, search about 263 on the 75% that do not fall "
                   "back, cards 4; N2) and one separation"),
}

CODE_REVIEW = {
    "doc": "delay-code-review.md (2026-12-09, PR #695: PASS WITH FIXES, 5 binding, 11 not)",
    "fix_1": "the freeze covers every file and pinned function the read depends on, and numpy's version (FREEZE_RULE)",
    "fix_2": "report.json's sha256 is checked by the freeze (its false-on rate decides the DLS cell)",
    "fix_3": ("DLS-broken writes the fault only, to held-out-broken-<k>.json, and the read reruns only under the same "
              "freeze (HELD_OUT_RULE broken)"),
    "fix_4": "B2's E1e-to-twins transfer row in the twin report (TWIN_RULE transfer)",
    "fix_5": "the declared stock base (STOCK_RULE)",
    "taken": ("N1 (199 E1e clips), N2 (the plan doc's wording), N3 (short factory times redrawn), N4 (DLT on fixed "
              "evaluation rows), N6 (float64 band levels), N7 (3/4 of a beat), N8 (the census in the freeze), N9 "
              "(route 3's overlap check if released), N10 (the disk estimate), N11 (window sha256s)"),
    "noted": "N5: the level prior 0.30 is right (0.32 was the grid's upper point); for the next user update",
}

IMPLEMENTER_CALLS = [
    "the measure's own constants (echo_asym.CONSTANTS_SOURCE): 1-ms frames of 1024 samples, whole-tone bands 100 to "
    "6,400 Hz, a strong start rises 3 dB over 5 ms (largest within 15 ms; level the peak within 20 ms; within 40 dB of "
    "the band's loudest), a start weighs its rise capped at 30 dB, one-way when 1 to 40 dB quieter, the lag "
    "histogram smoothed by 1% of the lag (at least 1 ms), lags to 1.7 s; set a priori and checked on synthetic "
    "signals only",
    "a band-support feature: the share of bands near the peak lag with more forward than backward weight (on the "
    "synthetic notes, two partials beating in one band made decaying one-way rises at their own period)",
    "the classifier: L2 logistic regression (ridge 1.0 on standardised inputs, IRLS, classes weighted equally) on 32 "
    "inputs (15 stem features, 15 mix features, the stem-to-mix time agreement, the exposure); the level regressors "
    "ridge 1.0; no tuning",
    "the rebuilt guitar's reads beside only (missing on fallbacks and on the twins)",
    "the operating point at the first page's wet share 16/28 (B5), curves at 4/5 and 2/3 beside",
    "BRDL_TABLE gains BRDL-stopped (DLS-stop or a technical stop) and BRDL-void (the 85% rule) beside the plan's four "
    "cells; no held cell",
    "DLS_TABLE gains DLS-fresh: under B5 a fresh page follows only when the held-out set fires on fewer than 8 songs "
    "but shows merit and supply",
    "the twins' composition per batch: 100 factory delay modules (50 shipped, 50 reduced), 100 uniform draws (time "
    "log-uniform 60 to 800 ms, mix 0.04 to 0.60, feedback 0 to 0.60), 50 with a factory reverb on both forms",
    "the factory split: the delay-on files less brd-fx's page draw's files, halved by seed between the twins and a "
    "fresh page",
    "Phase 2's evidence stop: add a batch while the cross-validated AUC gains more than the half-width of its 90% "
    "delete-one-session interval (DLT_TABLE)",
    "a fresh page's wet blocks hold the delay module only (B7's pin)",
    "B6's beat multiples: 1/4, 1/2, 1 and 2 beats, within 10%",
    "the level prior recomputed from the installed factory folder: mix 0.17 (the test population) and feedback 0.30 "
    "(the delay-on blocks as shipped); the user's 'about 0.32' was board_fx.GRID's upper feedback point",
    "the catch's lower bound for the projection: the 90% Wilson interval",
    "the code review's fix 1: board.py is pinned by its cell functions' source (it changes with every board step); "
    "the other read files whole",
    "the code review's N3: a short factory time is redrawn, not declared",
    "the code review's N4: DLT's check on the evaluation rows without the newest batch, fitted with and without it",
]


def _cells(table):
    return {c["code"]: {k: c[k] for k in ("match", "when", "then", "best")} for c in table}


def declaration():
    """The code-built part of phase_board_delay (the ledger holds it; a test holds them equal)."""
    from learn import echo_asym as EA

    d = {"keys": {"this": KEY, "declared_for_later": list(KEYS[1:]), "read_from": SEALS_FROM},
         "names": {"entry": DELAY, "opponent": PROD, "reads": [READ, READ_2], "pair": list(PAIR),
                   "data_folder": f"<data>/{DATA_DIR}", "parts": list(PARTS), "grepped_free": list(NAMES_GREPPED),
                   "seeds": {"twins": SEED_TWINS, "page": SEED_PAGE},
                   "code": ["learn/board_delay.py", "learn/echo_asym.py", "learn/board_delay_screen.py",
                            "learn/board_delay_twins.py", "learn/board_delay_fit.py", "learn/board_delay_page.py",
                            "learn/board.py (BRDL_TABLE)"]},
         "gate": GATE, "drift_signals": list(DRIFT_SIGNALS), "user": USER, "orchestrator": ORCHESTRATOR,
         "review": REVIEW, "code_review": CODE_REVIEW, "implementer_calls": IMPLEMENTER_CALLS,
         "limits": list(LIMITS),
         "held_out": {"set": HELD_OUT, **HELD_OUT_RULE}, "e1e": E1E_RULE,
         "measure": EA.declaration(),
         "detector": {**DETECTOR_RULE, "level_prior": LEVEL_PRIOR, "level_prior_rule": LEVEL_PRIOR_RULE,
                      "time_tol": TIME_TOL, "time_tol_tight": TIME_TOL_TIGHT, "beat": BEAT_RULE,
                      "beat_fractions": list(BEAT_FRACTIONS), "fixed": F.FIXED["delay"]},
         "operating_point": {"rule": OPERATING_RULE, "wet_share": [16, 28], "beside": [[4, 5], [2, 3]]},
         "screen_a": SCREEN_A_RULE,
         "twins": {**TWIN_RULE, "batch": BATCH, "first_round": FIRST_ROUND, "seed": SEED_TWINS,
                   "table": {"order": [c["code"] for c in DLT_TABLE], "cells": _cells(DLT_TABLE)}},
         "fit": FIT_RULE, "freeze": FREEZE_RULE, "stock": STOCK_RULE,
         "held_out_read": {"fire_min": FIRE_MIN, "catch": CATCH_RULE, "merit": MERIT_RULE,
                           "table": {"order": [c["code"] for c in DLS_TABLE], "cells": _cells(DLS_TABLE)}},
         "page": {"size": SIZE_RULE, "size_rows": [dict(r) for r in SIZE_ROWS], "target_two_letter": TARGET_TWO_LETTER,
                  "brdd1_cant_judge": list(BRDD1_CANT_JUDGE), "tiers": TIER_RULE, "route_3_files": ROUTE3_FILES,
                  "blocks": BLOCK_RULE, "rule": PAGE_RULE, "pool": POOL_RULE, "beside": list(BESIDE),
                  "one_letter_max": F.ONE_LETTER_MAX, "thin": B.BRDL_THIN, "seed": SEED_PAGE,
                  "table": {"order": [c["code"] for c in BRDL_TABLE], "cells": _cells(BRDL_TABLE)},
                  "slots": [list(s) for s in B.READ_SLOTS[READ]],
                  "prod_of": {f"{k[0]} {k[1]}": v for k, v in B.PROD_OF.items()}},
         "renders": RENDERS, "schemas": SCHEMAS}
    return json.loads(json.dumps(d))


DECLARED = {"date": "2026-12-09", "unit": "U0 to U5 (one code PR; U6 only on DLS-page)", "renders": 0,
            "separations": 0, "by": "the implementer, on the orchestrator's brief; independent review before merge"}


def ledger_row():
    """phase_board_delay as the ledger holds it: the declaration, when, and the plan's and review's sha256."""
    return {**declaration(), "declared": DECLARED, "plan_sha256": PLAN_SHA256, "review_sha256": REVIEW_SHA256,
            "code_review_sha256": CODE_REVIEW_SHA256,
            "plan_doc": "delay-detector-plan.md (2026-12-09, with its appended review decisions)",
            "review_doc": "delay-detector-plan-review.md (PASS WITH AMENDMENTS: B1 to B7 binding, all accepted)"}


# --- amendment 1 (2026-12-09): the stop before the held-out read ------------------------------------------------------------
# After Phase 2's first round (DLT-freeze) and its audit, the user parked brd-delay and kept the 28 held-out songs unread.
# phase_board_delay above stays as sealed; these keys come after it.

KEY_TWIN_REPORT = KEY + "_twin_report"   # Phase 2's first-round report (report-round1.json) and the time diagnostic beside
KEY_STOPPED = KEY + "_stopped"           # the pre-read stop (BRDL-stopped): the held-out read refuses while it is sealed
AMENDMENT_KEYS = (KEY_SCREEN_A, KEY_TWIN_REPORT, KEY_STOPPED)
AUDIT_SHA256 = "0556429639d553579be5d733013a9b866adeaaa4df795e9db7ebbc9271f85e46"   # delay-twins-audit.md
STOP_CODE = "BRDL-stopped"
REOPEN_TIME_SHARE = 0.60                 # a stem time reader's share within TIME_TOL on factory-kind twins
REOPEN = {
    "any_of": [
        (f"a stem time reader within {TIME_TOL:.0%} of the true time on at least {REOPEN_TIME_SHARE:.0%} of the "
         "factory-kind twins' wet stems, scored with the twins' backing sessions held out (no session of its training "
         "in its test)"),
        "an ear check showing that factory-level delays (as shipped and reduced) are heard in the band mix",
    ],
    "how": ("a sealed amendment names the condition met and its evidence, and lifts this stop in code; until then the "
            "held-out read refuses and the 28 songs stay unread"),
}
STOP = {
    "code": STOP_CODE,
    "kind": "a stop before the held-out read: no freeze, no held-out read, no page",
    "decided": {"by": "the user", "date": "2026-12-09",
                "choice": ("park brd-delay and keep the 28 held-out songs unread (parked, not dropped: every control "
                           "is still to be learned, 2026-11-09 and 2026-11-12)")},
    "why_this_code": ("BRDL_TABLE's BRDL-stopped (match: stopped) is the cell for no page, and its 'then' is this "
                      "park's: no board read, the part that fell short goes to the user, delay stays as research sets "
                      "it, the built slots keep their best (brd-prod). DLS-stop is not used: its match is an outcome of "
                      "the held-out read (fires, merit), and that read never runs, so every DLS cell stays unreached"),
    "basis": ("the audit's projection (delay-twins-audit.md, CONFIRMED WITH CORRECTIONS): under the declared rule the "
              "frozen detector would make about 0.2 on-calls on the 28 held-out songs (its threshold on the full "
              "training rows fires under the session cross-validation on 5 of 400 twin wet forms, all at the right "
              "time, 1 of 400 twin dry forms, 0 of 125 E1e forms and 2 of 2,941 bank stems), so DLS-stop above 99%, "
              "and DLS-fresh would need about 1,000 songs against a supply of 57 to 88; the read would spend the "
              "held-out set and B5's cheap page for no information"),
    "fell_short": ("time: on the twins' separated stems the best reader is within 10% on 125 of 400 (the declared "
                   "measure and D1's cepstrum; the cepstrum the more informative above chance), on the guitar-alone "
                   "renders 186 of 400 at best, and near chance under mix 0.15 where the factory delays sit; "
                   "on/off: AUC 0.660 [0.638, 0.682] by session on a fit to the twins alone, 0.49 under mix 0.15 and "
                   "0.56 at the reduced factory level"),
    "held_out": ("unread: board_delay_screen.held_out refuses while this key is in the ledger, before the freeze or "
                 "any file is opened"),
    "twins": "the 400 twins stay on disk as reusable data; nothing deleted",
    "reopen": REOPEN,
    "then": ("delay stays as research sets it; the user picks the next route; brd-delay's entry, page and read keys "
             "stay unsealed"),
}


def stop_cell():
    """(Pure.) BRDL_TABLE's cell for the stop: (code, then, best)."""
    code = B.table_code({"stopped": True}, BRDL_TABLE)
    cell = next(c for c in BRDL_TABLE if c["code"] == code)
    return code, cell["then"], cell["best"]


def stop_row():
    """phase_board_delay_stopped as the ledger holds it (a test holds them equal)."""
    code, then, best = stop_cell()
    return json.loads(json.dumps({**STOP, "cell": {"code": code, "then": then, "best": best},
                                  "audit_sha256": AUDIT_SHA256, "renders": 0, "separations": 0}))


def stopped(entry):
    """(Pure.) The stop as sealed in the ledger's entry, or None."""
    return (entry or {}).get(KEY_STOPPED) or None


# --- the command line (zero renders) ----------------------------------------------------------------------------------------

def cmd_table(_args):
    for name, table, why in (("DLT_TABLE", DLT_TABLE, dlt_table_problems()),
                             ("DLS_TABLE", DLS_TABLE, dls_table_problems()),
                             ("BRDL_TABLE", BRDL_TABLE, B.brdl_table_problems())):
        print(f"{name}: {[c['code'] for c in table]}; guard: {why or 'passes'}")
    for r in SIZE_ROWS:
        p13 = F.page_size(r["catch"], r["false_on"], cap=10 ** 6, base=0)[0]
        p8 = F.page_size(r["catch"], r["false_on"], cap=10 ** 6, base=0, target=8)[0]
        print(f"size: {r['rates']}: {p13} songs for 13 cards, {p8} for 8")


def cmd_declare(_args):
    print(json.dumps(declaration(), indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_delay", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("table").set_defaults(fn=cmd_table)
    sub.add_parser("declare").set_defaults(fn=cmd_declare)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
