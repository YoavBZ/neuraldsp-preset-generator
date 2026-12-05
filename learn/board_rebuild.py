"""brd-rebuild (T4b): the pure core and the declaration (`docs/board-plan.md`, section "T4b: brd-rebuild"; ledger `board`
`phase_board_rebuild`). Unit U0 of the planner's plan (handover plans/brd-rebuild-plan.md), with its orchestrator
decisions O1 to O5 and its independent review's five binding amendments (R1 to R5) applied.

brd-rebuild is brd-ceil's search (C2's staging, the J0 judge, half A, lag 0) with one lever changed: the carrier. The
dry guitar is rebuilt from the song's own X-LANCE stem by a stored C′ net (`learn/direc.py`, CPU), levelled as every
board DI is, and checked by the board's carrier rule; the target is the stem itself, blanked outside half A; the start
is brd-model's sealed preset on brd-model's amp. One preset per built board song (O4: the 12 open and the 3 spares; no
real song). The read `brdr-1` plays it against brd-model on the open built songs.

    $MAIN -m learn.board_rebuild table     # BRDR_TABLE and its guard (zero renders)
    $MAIN -m learn.board_rebuild declare   # phase_board_rebuild's code-built part, as JSON

Nothing here renders, rebuilds, reads a judge file or a board file. No numpy or torch at import. Tested in
tests/test_board_rebuild.py; the run is `learn/board_rebuild_run.py`, the read `learn/board_page.py` (`--read brdr-1`).

# Names, keys
- Entry `REBUILD = "brd-rebuild"`; read `READ_REBUILD = "brdr-1"`; recipe `RECIPE = "cprime-xlance"` (entry.json's
  `rebuilds_di`: no stored board carrier has it, so `board.carrier_flags` flags nothing). `REBUILD`, `REBUILD_PAIR`,
  `REBUILD_BESTS` and `BRDR_TABLE` live in `learn/board.py` (`board.READ_TABLES` holds the pair's table) and are
  re-exported here.
- Ledger keys (`REBUILD_KEYS`): `phase_board_rebuild` (this declaration), `_plan` (plan.json's sha256 before any search
  render), `_stop` (a coded stop, `BRDR-stopped`, the review's amendment 4), `phase_board_entry_brd-rebuild`,
  `phase_board_read_brdr-1` (the key) and `_outcome`.
- Folder: `rebuild_root(data)` = <board root>/rebuild/, outside the manifest (`board.SEALED_PARTS`).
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
from learn import board_search as S  # noqa: E402  (stdlib at import)

# --- names, keys -------------------------------------------------------------------------------------------------------------

REBUILD, REBUILD_PAIR, REBUILD_BESTS, BRDR_TABLE = B.REBUILD, B.REBUILD_PAIR, B.REBUILD_BESTS, B.BRDR_TABLE
READ_REBUILD = "brdr-1"                 # brd-rebuild over brd-model, the open built songs
REBUILD_LETTERS = 2
RECIPE = "cprime-xlance"                # entry.json's rebuilds_di
SCOPE = "built"                         # O4: the 12 open and the 3 spare built songs; real songs are out of scope

KEY_REBUILD = "phase_board_rebuild"
KEY_PLAN = KEY_REBUILD + "_plan"
KEY_STOP = KEY_REBUILD + "_stop"
KEY_ENTRY = B.ENTRY_KEY_PREFIX + REBUILD
KEY_READ = B.READ_KEY_PREFIX + READ_REBUILD
KEY_READ_OUT = KEY_READ + "_outcome"
REBUILD_KEYS = (KEY_REBUILD, KEY_PLAN, KEY_STOP, KEY_ENTRY, KEY_READ, KEY_READ_OUT)

SCHEMAS = {"folds": "board-rebuild-folds-1", "rebuild": "board-rebuild-di-1", "carriers": "board-rebuild-carriers-1",
           "plan": "board-rebuild-plan-1", "run": "board-rebuild-run-1", "stop": "board-rebuild-stop-1",
           "hold": "board-rebuild-hold-1"}
REBUILD_DIR = "rebuild"                 # under the board root


def rebuild_root(data=None):
    return B.board_root(data) / REBUILD_DIR


# --- the nets, the average, the recipe (plan 3.2; D0) -----------------------------------------------------------------------

NET_PATH = "learn/direc-sep/models-ctl-f{f}/fold{f}.pt"     # under the data root: C′ itself (D0, section 1)
NETS = {0: "103f9a304a237c9bf85b53750e6d0dbb606dd6f22a3e4753a57d3b3bafaf668e",
        2: "7b8b83f2349f287dcbd987eb77c0b089f9f88acf8a713c6087d650b1f8f81a92"}   # any other hash refuses
# The next tracks' amendment 6 (T-C, brda-1): C′ folds 1 and 3, pinned for real-amp songs whose band only they left out.
# Kept apart from NETS, which sealed declarations and plans (folds 0 and 2) print as they were. Their re-EQ is none, as
# fold 0's (their averages were not kept; the board's levelling step absorbs the balance). The fit records show no
# checkpoint chosen on its own held-out bands: each fold's net is its last C′ weights after the fixed-step schedule
# (no best-by-validation in that path), and the ctl stage's pick (step 0, its start) scored only two other folds'
# bands (`direc.fit`'s assertion; the fit logs name them). `pinned_net(f)` gives any pinned fold's sha256.
NETS_REAL = {1: "4b879c3e120e34b8063a05adae39867d244a82c85b27445acde02146fb318f5d",
             3: "14e088b9e78cd9d31bda3c58c71bca47dc1bc619dff6a2825d385333c80967f7"}   # any other hash refuses
NETS_REAL_REEQ = "none, as fold 0's: the folds' averages were not kept; the board's levelling step absorbs the balance"


def pinned_net(fold):
    """(Pure.) The pinned sha256 of a C′ fold's net (NETS, then NETS_REAL), or None."""
    return NETS.get(fold) or NETS_REAL.get(fold)


AVERAGE_SHA = "9aa3c3bfefc2bc5ba21394be29876b5ef5e0120ad2f55f0b890e599ec3bee9a8"   # `confirm_run.AVERAGE` (fold 2's)
AVERAGE_PATH = "learn/direc/cache/average-fold2.npy"   # under the data root (protected: read, never moved)
D0_HASHES = {"record.json": "ab2669dd8a77bb7a0b66e36adf22065a668f2d893bfe8892c31c5f153e90522e",
             "record-real.json": "203618c9b6497603847fe4f0bf3a23475ed5eeb383d9fe3bebf3a8616b21677d",
             "leak.json": "257c72716399fdc6cf9d34082e2f5c4581be310d4dda4c0c9763a5c76e37ffb8"}
D0_DIR = "board-rebuild/d0"             # under the data root: D0's records and saved rebuilds (read, never written)
D0_FILES = {0: "rebuilt-f0-noreeq.npy", 2: "rebuilt-f2.npy"}   # D0's saved recipe outputs, per fold
TORCH = {"venv": "the demucs venv (tools/demucs-venv under the data root; the main venv has no torch)",
         "device": "cpu", "threads": 2, "env": {"OMP_NUM_THREADS": "2"},
         "note": "a forward pass only: the MPS stft gradient bug does not apply; the torch version is recorded"}
RECIPE_RULE = {
    "rebuild": "direc.rebuild(net of the song's fold, the song's X-LANCE stem as float32), CPU, 2 threads: 6-s windows "
               "on a 5-s hop, crossfaded, per-window level normalisation (D0's loader, unchanged)",
    "re_eq": "fold 2: direc_check.eq_to(x, average_fold2 - average_fold2), the recipe's re-EQ (zero); fold 0: none, "
             "since fold 0's average was not kept (O1: the board's own levelling step absorbs it; the planner measured "
             "1.9-3.3 dB rms of balance difference before that step and 0.2-0.3 dB after it)",
    "level": "direc_check.to_lufs(x, -22.9)",
    "average": "fold 2's average, pinned by its sha256 (AVERAGE_SHA); a different file refuses",
    "nets": "learn/direc-sep/models-ctl-f{0,2} under the data root, pinned by sha256 (NETS); any other hash refuses",
    "d0": "D0's saved rebuilds are never inputs: rebuild-di rebuilds at the run's own commit and records its largest "
          "difference from D0's file of the same fold, and the torch version (the review's amendment 2)",
}

# --- the fold (O1, the review's amendment 1) ---------------------------------------------------------------------------------

FOLD_FLAG_WHY = ("the backing session was seen by fold 2 as bleed, with that session's other DIs; the song's own DI and "
                 "player were never seen")
FOLD_RULE = {
    "prefer": "fold 2 where fold 2 saw neither the song's DI nor its backing session (D0's leak table); else fold 0 "
              "where fold 0 saw neither (the songs on the backing session that K3 fold 0 holds); a song no fold of 0 "
              "and 2 left clean refuses",
    "amendment_1": "where the preferred fold is 0, fold 0's carrier fails the board's carrier rule and fold 2's passes "
                   "(both on D0's saved rebuilds, zero renders), the song takes fold 2 and is flagged: " + FOLD_FLAG_WHY
                   + "; it is read beside, never deciding. Fold 2 must not have seen the song's DI",
    "written": "folds.json once, before rebuild-di, from D0's leak table and saved rebuilds (their sha256 pinned); "
               "{tag: {fold, flag, why}} for every live built song; its sha256 into phase_board_rebuild_plan",
    "public": "D0's leak table (DI files, sessions, players) and folds.json stay private: the ledger holds their hashes "
              "and the counts",
    "uses": "truth-side metadata (the backing session) only to pick a net that never saw that session: leak avoidance, "
            "no answer information",
}
FOLD_COUNTS = {"fold_0": 3, "fold_2": 12, "flagged": 1, "songs": 15}   # O1 with amendment 1 (the review's preview)


def preferred_fold(clean_folds):
    """(Pure.) FOLD_RULE's preferred fold from the folds that saw neither the song's DI nor its session. -> 2, 0, or
    None (refuses)."""
    c = set(clean_folds or ())
    return 2 if 2 in c else 0 if 0 in c else None


def fold_choice(clean_folds, clean_di_folds, f0_why=None, f2_why=None):
    """(Pure.) One song's folds.json row by FOLD_RULE. clean_folds: the folds that saw neither its DI nor its session;
    clean_di_folds: the folds that never saw its DI; f0_why, f2_why: `board.carrier_refusal` of each fold's carrier on
    D0's saved rebuild (needed only where fold 0 is preferred). -> {"fold", "flag", "why", "prefer"}."""
    pref = preferred_fold(clean_folds)
    if pref is None:
        raise SystemExit(f"no fold of 0 and 2 saw neither the song's DI nor its session ({clean_folds})")
    row = {"fold": pref, "flag": False, "why": None, "prefer": pref}
    if pref == 0 and f0_why is not None and f2_why is None:
        if 2 not in set(clean_di_folds or ()):
            raise SystemExit("fold 0's carrier fails and fold 2 saw the song's DI: to the orchestrator")
        row.update({"fold": 2, "flag": True, "why": FOLD_FLAG_WHY, "fold_0_carrier": f0_why})
    return row


def folds_refusal(doc, live):
    """(Pure.) Why folds.json may not be used, or None: every live built song (`live`) holds a row, none outside it, each
    fold in 0-3 with a pinned net (NETS), and a flagged song a reason."""
    songs = (doc or {}).get("songs")
    if not isinstance(songs, dict):
        return "folds.json holds no songs"
    miss = sorted(set(live) - set(songs))
    if miss:
        return f"folds.json has no fold for live songs {miss}"
    extra = sorted(set(songs) - set(live))
    if extra:
        return f"folds.json names songs that are not live built songs: {extra}"
    for t, r in sorted(songs.items()):
        f = (r or {}).get("fold")
        if not isinstance(f, int) or isinstance(f, bool) or not 0 <= f <= 3:
            return f"{t}: fold {f!r} is outside 0-3"
        if f not in NETS:
            return f"{t}: fold {f} has no pinned net (only {sorted(NETS)})"
        if r.get("flag") and not (isinstance(r.get("why"), str) and r["why"].strip()):
            return f"{t}: flagged with no reason"
    return None


def fold_counts(doc):
    """(Pure.) folds.json's counts, as the ledger holds them."""
    songs = (doc or {}).get("songs") or {}
    out = {f"fold_{f}": sum(r["fold"] == f for r in songs.values()) for f in sorted(NETS)}
    out.update({"flagged": sum(bool(r.get("flag")) for r in songs.values()), "songs": len(songs)})
    return out


# --- the carrier (plan 3.2; the review's amendment 2) -------------------------------------------------------------------------

LEAD = int(round(B.LEAD_IN_S * B.CARRIER_SR))      # 12,000 zero samples in front: the carrier is 492,000 samples
CARRIER_RULE = {
    "form": f"{LEAD} zero samples ({B.LEAD_IN_S} s) then the recipe's output (480,000 samples)",
    "check": "board_build.carrier_checks(silence + recipe, silence + stem), unchanged: levelled as every board DI is "
             "(song_bank.measure), finite, 492,000 samples, both halves active at 0.8 or more, placed within 2 ms of "
             "the stem",
    "fails": "a failing song falls back to brd-model's preset (one letter, out of the read); 3 or more open built "
             "songs falling back stops the run before any search render (BRDR-stopped)",
    "preview": "the carriers step must reproduce the review's preview table (PREVIEW): the same pass or fail, the same "
               "placement in whole ms, activity within 0.01; any difference stops the run before the plan seal "
               "(BRDR-stopped)",
}
ACTIVITY_TOL = 0.01
FALLBACK_STOP = 3                         # open built songs falling back: stop (at the carriers, and at the entry)
# The review's preview (2026-12-01): the carrier rule on D0's saved rebuilds of the run's folds. Placement in whole ms;
# activity on halves A and B. Every song passes.
PREVIEW = {
    "0dbfb3c087b9": (-2, 0.84, 0.89), "0efcece68e89": (-1, 1.0, 1.0), "1c2732ed5ed9": (-1, 1.0, 1.0),
    "729e143f973d": (-2, 1.0, 1.0), "949f85185c68": (-1, 1.0, 1.0), "9ceb85c7c945": (-2, 1.0, 1.0),
    "aa9a472edb97": (0, 1.0, 0.95), "af8ab2ead5eb": (-2, 0.98, 1.0), "cfab7fed5df1": (-2, 1.0, 1.0),
    "dbcd9f4ce887": (-2, 1.0, 1.0), "e66ecd08e703": (-2, 1.0, 1.0), "f36202a18908": (-2, 1.0, 0.98),
    "4292aaf3e98d": (-2, 1.0, 1.0), "81b3cc94b58f": (-1, 1.0, 1.0), "f8de47665a08": (-1, 1.0, 1.0),
}
PREVIEW_FOLD0_FAIL = {"0dbfb3c087b9": 0.64}       # amendment 1: fold 0's carrier, half A's activity (fails at 0.8)


def preview_problems(t, rec, preview=None, tol=ACTIVITY_TOL):
    """(Pure.) How one song's carrier check differs from the review's preview, or []. rec: `carrier_checks`' record
    ({"why", "placement_ms", "activity": {"A", "B"}}); preview: PREVIEW unless given. Every preview song passes."""
    preview = PREVIEW if preview is None else preview
    if t not in preview:
        return [f"{t}: not in the review's preview"]
    pl, a, b = preview[t]
    out = []
    if rec.get("why") is not None:
        out.append(f"{t}: fails ({rec['why']}); the preview passes")
    p = rec.get("placement_ms")
    if not (isinstance(p, (int, float)) and math.isfinite(p)) or round(p) != pl:
        out.append(f"{t}: placed {p} ms; the preview {pl} ms (whole ms)")
    act = rec.get("activity") or {}
    for h, want in (("A", a), ("B", b)):
        got = act.get(h)
        if not (isinstance(got, (int, float)) and abs(got - want) <= tol + 1e-9):
            out.append(f"{t}: half {h} activity {got}; the preview {want} (within {tol})")
    return out


def carrier_stop(checks, status, preview=None):
    """(Pure.) The carriers step's stop (amendment 2), or None. checks: {tag: carrier_checks' record}; status: {tag:
    "open" | "spare"}. -> {"reason", "numbers"}: FALLBACK_STOP or more open built songs failing (named first: the
    preview passes every song, so it differs too), else any difference from the preview; the numbers hold both.
    preview: PREVIEW unless given."""
    preview = PREVIEW if preview is None else preview
    diff = [p for t in sorted(checks) for p in preview_problems(t, checks[t], preview)]
    missing = sorted(set(preview) - set(checks))
    failed = sorted(t for t, r in checks.items() if r.get("why") is not None and status.get(t) == "open")
    numbers = {"differences": diff, "not_checked": missing, "open_failed": {t: checks[t].get("why") for t in failed}}
    if len(failed) >= FALLBACK_STOP:
        return {"reason": STOP_REASONS[1], "numbers": numbers}
    if diff or missing:
        return {"reason": STOP_REASONS[0], "numbers": numbers}
    return None


# --- the search (plan 3.2; O3) -----------------------------------------------------------------------------------------------

LAG = 0                                 # fixed for every song (O3); the estimate is recorded beside, never used
LAG_FLAG_SAMPLES = 96                   # +-2 ms at 48 kHz: a song beyond is flagged; a first-two song beyond stops
SEARCH_RULE = {
    "staging": "brd-ceil's: board_search_run.stage (C2's staging, a test-proven copy of scratch_search.run_part) with "
               "the J0 judge (board_search_run.j0_judge), step 1 at 200 evaluations (the pinned search, START_TOL), "
               "then rooms (16) and mics and EQ (48), the final rendered fresh, C2's peak guard",
    "step1": 200, "rooms": 16, "mics_eq": 48,
    "carrier": "the song's carrier (rebuilt, levelled, checked): the dry guitar every evaluation renders and the "
               "judge's DI",
    "target": "the song's X-LANCE stem (brd-model's sealed run window, key 'stem', the whole 10 s) blanked outside "
              "half A (board_ceil.blank_truth, checked by blank_refusal)",
    "start": "brd-model's sealed preset, equal by sha256 (board_search_run.choose_start's forms); an initial vector only",
    "amp": "brd-model's (the stock-DI pick); one amp",
    "lag": f"{LAG} for every song; estimate_lag of the stem against the start reference's render recorded beside; a "
           f"song beyond +-{LAG_FLAG_SAMPLES} samples flagged, its lag unchanged; a first-two song beyond stops the "
           "rest (BRDR-stopped; one render can lock onto a pitch period: look before parking)",
    "output_gain": "as the search leaves it, as in brd-ceil (no loudness step)",
    "shrink": "none: the deciding entry is the unshrunk answer",
    "effects": "dry only: time effects stay off",
    "inputs": "entry_inputs, brd-model's sealed preset and run folder, the folds, the nets and the average; never "
              "truth/, a board carrier, draw.json or a board score (a test runs the path with those readers patched to "
              "raise)",
    "equivalence": "a stub-renderer test runs this path with the true DI as carrier, the blanked truth as target, Cen as "
                   "start and the truth's amp: its COMPARE_FIELDS equal board_ceil's search_row_part call on the same "
                   "stub (the review's amendment 5); the four differences from brd-ceil (carrier, target, start, amp) "
                   "are by design",
    "first": "the first two open built songs in tag order run alone first (--first 2); the rest waits for their start "
             "checks and lag estimates",
    "order": "every shard: the open built songs, then the spares, each in tag order",
}
EVALS = SEARCH_RULE["step1"] + SEARCH_RULE["rooms"] + SEARCH_RULE["mics_eq"]   # 264 searched evaluations a song
FALLBACK_REASONS = ("the carrier failed its checks", "both start forms change what sounds", "the start check missed")
FALLBACK_RULE = ("a song whose carrier fails its checks or whose start refuses gets brd-model's sealed preset, named in "
                 "entry.json's fallbacks; it plays on one letter and leaves the read; a technical refusal reruns once; "
                 f"{FALLBACK_STOP} or more open built songs falling back stops before the entry seal (BRDR-stopped)")


def fallback_record(reason, start_sha256):
    """(Pure.) entry.json's fallbacks[tag] for a song that falls back: `board_search.fallback_record` with this entry's
    reasons."""
    return S.fallback_record(reason, start_sha256, reasons=FALLBACK_REASONS)


def lag_flag(lag):
    """(Pure.) A lag estimate (samples) beyond +-LAG_FLAG_SAMPLES, or not an integer: flagged."""
    return not isinstance(lag, int) or isinstance(lag, bool) or abs(lag) > LAG_FLAG_SAMPLES


# --- the stops (the review's amendment 4) -------------------------------------------------------------------------------------

STOP_CODE = "BRDR-stopped"
STOP_REASONS = ("the carriers differ from the review's preview",
                f"{FALLBACK_STOP} or more open built songs fail their carrier check",
                f"a first-two song's lag estimate is beyond +-{LAG_FLAG_SAMPLES} samples",
                f"{FALLBACK_STOP} or more open built songs fall back at the entry")
STOP_RULE = {
    "code": STOP_CODE, "key": KEY_STOP,
    "record": "rebuild/stop.json, written once by the step that stops, with the reason and the per-song numbers; its "
              "sha256 and the code into phase_board_rebuild_stop; every later step refuses while it stands",
    "next": "a rerun under the same plan only for a technical cause the orchestrator names (stop.json moved aside, the "
            "cause recorded); otherwise the DI branch is parked with this result, and option 2 is next",
    "lag_note": "estimate_lag on one render can lock onto a pitch period (6 ms off on 1 part in 27): look before parking",
}


def stop_record(reason, numbers, step):
    """(Pure.) stop.json's body (BRDR-stopped)."""
    if reason not in STOP_REASONS:
        raise SystemExit(f"{reason!r} is not one of {STOP_REASONS}")
    return {"schema": SCHEMAS["stop"], "code": STOP_CODE, "reason": reason, "step": step, "numbers": numbers,
            "next": STOP_RULE["next"], "lag_note": STOP_RULE["lag_note"] if reason == STOP_REASONS[2] else None}


def entry_stop(fallbacks, status):
    """(Pure.) The entry's stop (O3), or None: FALLBACK_STOP or more open built songs falling back. fallbacks: {tag:
    record}; status: {tag: "open" | "spare"}."""
    opn = sorted(t for t in fallbacks if status.get(t) == "open")
    if len(opn) >= FALLBACK_STOP:
        return {"reason": STOP_REASONS[3], "numbers": {t: fallbacks[t]["reason"] for t in opn}}
    return None


# --- the read (plan 3.4 to 3.6; the review's amendments 1 and 3; O5) ----------------------------------------------------------

HOLD_HALF, HOLD_MEAN, HOLD_RULE = S.HOLD_HALF, S.HOLD_MEAN, (
    "by the score, before the page: on the 12 open built songs, ln(J0 of brd-rebuild / J0 of brd-model) on half B (the "
    "BRDS rule unchanged): if its 90% jackknife interval lies wholly above zero and its mean is +0.10 or beyond, the "
    "page is not built by default (BRDR-held unless the user asks to hear it). A fallback and the flagged song stay in "
    "the hold (a fallback at ln 0). The score never promotes an entry; here it only spares a sitting")
FLAGGED_RULE = ("a flagged song (amendment 1: fold 2 where fold 0's carrier failed) is on the page as a first hearing, "
                "but its card is read beside, never in the deciding all row: the other open built songs decide (11)")
HOME_GROUND = (
    "The built songs' true presets are exactly reachable in the plugin.",
    "C′ was trained on this plugin's renders.",
    "The board's true DIs sit 0.6-4.1 dB rms off the average balance after the levelling step (the +-15 dB measure "
    "clip), against 0.35-0.9 dB for the carriers: the search bakes each true DI's residual into its EQ and the board "
    "renders through that DI again, which can only hurt brd-rebuild; each song's offset is printed beside (O5).",
    "The search starts from brd-model's preset.",
    "The guitar is exposed and alone in the window; about 35-45% of real songs have such a window.",
    "C′'s training data predates the trusted-data rule.",
    "The product would ship fold 2's net; the fold-0 songs test a sibling net, read beside.",
)
HOME_GROUND_NOTE = ("home ground: " + " ".join(HOME_GROUND) + " So a built-song win says the rebuild adds to the model "
                    "at home, and nothing yet about real records")
REAL_LINE = "real songs: out of scope (O4): no preset, no card, no score on this entry"
READ_RULE = {
    "page": "brdr-1: the 12 open built songs as first hearings and 2 repeats (one clean, one crunch), 2 letters, blind; "
            "the board's declared read unchanged (build_read_page); brd-rebuild over brd-model; no real card",
    "deciding_row": "all, without the flagged song (FLAGGED_RULE)",
    "beside": ["clean and crunch", "the fold-0 and fold-2 songs apart", "the flagged song", "by lender session",
               "the repeats and the listening device", "the score with its halves apart", "the spares, by the score",
               "whether the picked amp is the truth's", "how many controls moved from the start", "the fallbacks",
               "the lag estimates", "each song's true-DI and carrier balance offsets (O5)", "the real songs' line"],
    "power": "on 12 songs a true 0.80 share reads heard above 0.79 (no ties) to 0.85 (ties 0.2) of the time, 0.75 0.65 to "
             "0.69; on the 11 deciding songs 0.80 reads 0.62 to 0.82, 0.75 0.45 to 0.66 (POWER_11)",
}
POWER_11 = {(0.80, 0.0): 0.616, (0.80, 0.2): 0.823, (0.75, 0.0): 0.454, (0.75, 0.2): 0.656, (0.50, 0.0): 0.033}
POWER_TOL = B.POWER_TOL


def brdr_states():
    """Every reachable state of BRDR_TABLE: BRDS's 25 (the review's amendment 3)."""
    return S.brds_states()


def brdr_table_problems(table=BRDR_TABLE):
    """(Pure.) BRDR_TABLE's guard over the 25 states, the current bests brd-rebuild and brd-model."""
    return S.guard(table, brdr_states(), REBUILD_BESTS)


def home_ground_note(offsets=None):
    """(Pure.) The home-ground note printed with every BRDR cell: the note, its items, and each song's balance offsets
    (O5: {tag: {"true_di_db", "carrier_db"}}) when given."""
    return {"table": "BRDR", "says": HOME_GROUND_NOTE, "items": list(HOME_GROUND), "offsets": offsets}


def group_rows(cards, groups, pair=REBUILD_PAIR):
    """(Pure apart from the interval helpers.) Beside rows by ear: per group {name: tags}, the all row of its cards."""
    return {name: B.read_rows([c for c in cards if c["tag"] in set(tags)], *pair)["all"]
            for name, tags in groups.items()}


def brdr_outcome(cards, n_first, held=False, hold=None, flagged=(), groups=None, offsets=None,
                 sim_draws=B.POWER_DRAWS):
    """(Pure apart from the interval helpers and the power simulation.) brdr-1's coded outcome: `board_search.
    held_outcome` on BRDR_TABLE over the deciding cards (every card but the flagged songs', FLAGGED_RULE); the void is
    the whole page's (under 85% of its first hearings answered: BRDR-void on the whole page, whatever the deciding
    songs hold), then the beside rows: the flagged songs, the page with them, and `groups` by ear. With no flagged song
    and no groups it equals `held_outcome` plus the home-ground note."""
    note = home_ground_note(offsets)
    if held:
        out = S.held_outcome(BRDR_TABLE, REBUILD_PAIR, [], n_first, held=True, hold=hold)
        out["home_ground"] = note
        return out
    fl = set(flagged)
    if B.answered(cards) < B.min_read(n_first):            # the page is void, decided on the whole page
        out = S.held_outcome(BRDR_TABLE, REBUILD_PAIR, cards, n_first, False, hold, sim_draws)
        out["home_ground"] = note
        return out
    dec = [c for c in cards if c["tag"] not in fl]
    n_dec = n_first - len({c["tag"] for c in cards if c["tag"] in fl and not c.get("repeat")})
    out = S.held_outcome(BRDR_TABLE, REBUILD_PAIR, dec, n_dec, False, hold, sim_draws)
    if not out["state"]["read"]:                           # not reached on brdr-1's 12 first hearings (min_read 11, 10)
        raise SystemExit(f"the page is read ({B.answered(cards)} of {n_first} answered) but its deciding songs are not: "
                         "stop and audit")
    out["home_ground"] = note
    if fl or groups:
        beside = {"flagged_tags": sorted(fl), "deciding_songs": n_dec}
        if fl:
            beside["flagged"] = B.read_rows([c for c in cards if c["tag"] in fl], *REBUILD_PAIR)["all"]
            beside["with_flagged"] = B.read_rows(cards, *REBUILD_PAIR)["all"]
        if groups:
            beside["groups"] = group_rows(cards, groups)
        out["beside"] = beside
    return out


def hold_groups(first, second, groups, half=HOLD_HALF):
    """(Pure apart from the interval helpers.) The hold's beside rows by the score: per group {name: tags}, the mean of
    ln(J0 first / J0 second) on `half` with its 90% interval (`board_search.hold_rule`'s row)."""
    return {name: S.hold_rule(first, second, tags, half)["row"] for name, tags in groups.items()}


# --- the declaration -----------------------------------------------------------------------------------------------------

COUNTS = {"songs": 15, "built_open": 12, "built_spare": 3, "real": 0, "deciding": 11, "flagged": 1,
          "renders_per_song": 270,
          "renders_per_song_split": {"start_reference": 2, "step1": 201, "step2": 65, "final": 2},
          "search_renders": 4050, "board_renders": 30, "total_renders": 4080,
          "rate": "about 38 minutes at the measured 6,407 renders an hour, 3 processes",
          "rebuilds": "15 forward passes on the CPU, about 0.1 s each; zero separations, MPS jobs, training or downloads",
          "page": {"cards": 14, "first_hearings": 12, "repeats": B.REPEATS}, "disk": "under 1 GB written"}
GATE = {
    "board_entry": "brd-rebuild (T4b): one preset per built board song (12 open, 3 spare) from the song alone: brd-ceil's "
                   "search through a dry guitar rebuilt from the song's own X-LANCE stem by C′",
    "product_change": "if heard above brd-model (BRDR-above), generate gains rebuild-then-search, setting every dry "
                      "control per song (fold 2's net); effects stay T5; shipping C′'s weights is the user's call",
    "cheapest": "about 4,080 renders (built songs only, O4) after a zero-render carrier gate; no cheaper deciding read",
    "next": "a score hold: BRDR-held, the DI branch parked, option 2 next; a page: the user's ear decides (BRDR_TABLE); "
            "a stop: BRDR-stopped",
    "end_to_end": "page brdr-1 against brd-model on the open built songs, heard against the song; J0 against the true "
                  "guitar on half B beside",
}


def _cells(table):
    return {c["code"]: {k: c[k] for k in ("match", "when", "then", "best")} for c in table}


def rebuild_declaration():
    """`phase_board_rebuild`'s code-built part (the ledger holds it; a test holds them equal)."""
    d = {"keys": {"this": KEY_REBUILD, "declared_for_later": list(REBUILD_KEYS[1:]), "read_from": B.BOARD_REF},
         "names": {"entry": REBUILD, "read": READ_REBUILD, "pair": list(REBUILD_PAIR), "bests": list(REBUILD_BESTS),
                   "letters": REBUILD_LETTERS, "recipe": RECIPE, "scope": SCOPE,
                   "folder": f"<board root>/{REBUILD_DIR}",
                   "code": ["learn/board_rebuild.py", "learn/board_rebuild_run.py"]},
         "gate": GATE,
         "nets": {"path": NET_PATH, "sha256": {str(k): v for k, v in NETS.items()}, "average_sha256": AVERAGE_SHA,
                  "torch": TORCH, "recipe": RECIPE_RULE},
         "d0": {"dir": D0_DIR, "sha256": D0_HASHES, "files": "D0's saved recipe output per song and fold (0, 2)"},
         "folds": {**FOLD_RULE, "flag_why": FOLD_FLAG_WHY, "counts": FOLD_COUNTS},
         "carrier": {**CARRIER_RULE, "lead_samples": LEAD, "activity_tol": ACTIVITY_TOL, "fallback_stop": FALLBACK_STOP,
                     "preview": {t: {"placement_ms": v[0], "activity": {"A": v[1], "B": v[2]}}
                                 for t, v in sorted(PREVIEW.items())},
                     "preview_fold0_fail": {t: {"activity_A": v} for t, v in PREVIEW_FOLD0_FAIL.items()}},
         "search": {**SEARCH_RULE, "evals": EVALS, "lag": LAG, "lag_flag_samples": LAG_FLAG_SAMPLES,
                    "fallback_reasons": list(FALLBACK_REASONS), "fallback_rule": FALLBACK_RULE},
         "stop": {**STOP_RULE, "reasons": list(STOP_REASONS)},
         "read": {**READ_RULE, "hold": {"half": HOLD_HALF, "mean": HOLD_MEAN, "rule": HOLD_RULE},
                  "flagged": FLAGGED_RULE, "home_ground": list(HOME_GROUND), "real_line": REAL_LINE,
                  "power_11": [{"share": s, "tie": t, "songs": 11, "power": v} for (s, t), v in sorted(POWER_11.items())],
                  "table": {"order": [c["code"] for c in BRDR_TABLE], "cells": _cells(BRDR_TABLE),
                            "bests": list(REBUILD_BESTS),
                            "guard": "brdr_table_problems over BRDS's 25 states ({held: True}, and the 24 (page read?, "
                                     "the all row's reading, the real row's reading or 'no real songs') states with held "
                                     "False): each hits exactly one cell, every cell reached, codes unique, every "
                                     "current best brd-rebuild or brd-model; BRDR-split is unreachable on brdr-1; tested "
                                     "to fail on a removed cell or a doubled code"}},
         "counts": COUNTS, "schemas": SCHEMAS}
    return json.loads(json.dumps(d))


# --- the command line (zero renders) ------------------------------------------------------------------------------------------

def cmd_table(_args):
    print(f"BRDR_TABLE: {[c['code'] for c in BRDR_TABLE]}; guard: {brdr_table_problems() or 'passes'}")


def cmd_declare(_args):
    print(json.dumps(rebuild_declaration(), indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_rebuild", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("table").set_defaults(fn=cmd_table)
    sub.add_parser("declare").set_defaults(fn=cmd_declare)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
