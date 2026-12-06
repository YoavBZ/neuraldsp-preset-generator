"""brd-rebuild's second page (brdr-2): the pure core and the declaration (`docs/board-plan.md`, section "T4b: brdr-2";
ledger `board` `phase_board_rebuild_page2`). brdr-1 read BRDR-unknown (share 0.682 [0.429, 0.934] on 11 songs, power
0.37 at that share); the orchestrator, under the user's delegation of 2026-12-01, settles brd-rebuild with a second
deciding page instead of parking it (`phase_board_read_brdr-1_outcome`).

brdr-2 plays brd-rebuild against brd-model on 23 built songs with true DIs: the 20 songs of brd-search's screen (their
own board root, `board_search.screen_root`) and the board's 3 spares (their brd-rebuild presets and clips exist from
the first run). brd-rebuild's search, start, amp, lag, carrier rule, stops and hold rule are unchanged; the carrier gate
is pinned to page 2's own zero-render preview (`PREVIEW2`, 5 of the 20 failing), so the count rule is dropped for page 2
only (the orchestrator's call): the 5 named songs fall back to brd-model's preset, play on one letter and stay out of
the read. 18 songs decide. The deciding row is brdr-2 alone at the 90% interval, coded by BRDR_TABLE; beside it, never
deciding, the pooled brdr-1 + brdr-2 row at a 95% interval.

    $MAIN -m learn.board_rebuild2 declare   # phase_board_rebuild_page2's code-built part, as JSON

Nothing here renders, rebuilds or reads a file. No numpy or torch at import. Tested in tests/test_board_rebuild2.py; the
run, the page and the read are `learn/board_rebuild2_run.py`.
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
from learn import board_rebuild as RB  # noqa: E402  (stdlib at import)
from learn import board_search as S  # noqa: E402  (stdlib at import)

# --- names, keys, folders -----------------------------------------------------------------------------------------------------

READ2 = "brdr-2"
KEY2 = "phase_board_rebuild_page2"
KEY2_PLAN = KEY2 + "_plan"
KEY2_STOP = KEY2 + "_stop"
KEY2_ENTRY = KEY2 + "_entry"             # both screen entries' hashes (brd-rebuild's and brd-model's)
KEY2_READ = B.READ_KEY_PREFIX + READ2
KEY2_READ_OUT = KEY2_READ + "_outcome"
KEYS2 = (KEY2, KEY2_PLAN, KEY2_STOP, KEY2_ENTRY, KEY2_READ, KEY2_READ_OUT)
KEY_SCREEN_DRAW = S.KEY_SCREEN_DRAW      # the screen's draw.json (field draw_sha256)
KEY_TRANSFER = S.KEY_TRANSFER            # the transfer records (field sha256): each screen song's start preset
REBUILD_DIR = "rebuild"                  # under the screen root
SCHEMAS2 = {k: v.replace("board-rebuild-", "board-rebuild2-") for k, v in RB.SCHEMAS.items()}
PRODUCT_FILES = ("learn/product_path.py", "scripts/model_preset.py")   # brd-model's recipe files, unchanged since:
PRODUCT_COMMIT = B.MODEL_MAIN_COMMIT     # 0.7.130 (d0f6f87b), brd-model's sealed recipe
# The files the runners' guard diffs against PRODUCT_COMMIT (board->main milestone, phase_board_milestone_main). The
# board's brd-model chains run product_path's stages directly, so scripts/model_preset.py (changed by the product at
# 0.7.131) is not on them; PRODUCT_FILES stays as sealed in the declarations.
GUARD_FILES = ("learn/product_path.py",)
SCREEN_MODEL_COMMIT = "f4e2e0dc4aba45cb8aef4d555f4ec9402f8e47c0"   # the screen's transfer start (phase_board_search_transfer)


def screen_root(data=None):
    return S.screen_root(data)


def work_root(data=None):
    return screen_root(data) / REBUILD_DIR


# --- the songs, the sources (plan: name and check them) ------------------------------------------------------------------

SOURCES = {
    "songs": "the 20 screen songs of board-screen/draw.json (sealed: phase_board_search_screen_draw, draw_sha256), "
             "their Song, backing, true DI, true guitar and true preset in the board's layout under the screen root, "
             "checked against each song's place.json (board_build.song_files_refusal) and place.json's sha256 sealed "
             "with the plan; plus the board's 3 spares (board version 2, sealed)",
    "stem": "the product's X-LANCE stem of each screen song: its model folder's window under the screen root, key "
            "'stem' (product_path separate --start 0, version stem), the window's sha256 equal to D0's record of the "
            "same song",
    "start": "brd-model's preset for each screen song: screen/<tag>/model/preset.json (product_path render then pick, "
             "the stock-DI amp pick and the shipped loudness step), equal to the start_preset of that song's transfer "
             "record, whose sha256 is in transfer/records.json, sealed as phase_board_search_transfer; product_path.py "
             "and model_preset.py unchanged since d0f6f87b (0.7.130, brd-model's recipe), checked at the plan",
    "spares": "the 3 spares' brd-rebuild and brd-model presets, clips and scores are the sealed entries' "
              "(phase_board_entry_brd-rebuild, phase_board_entry_brd-model): no new search or render",
    "entries": "board-screen/entries/brd-rebuild and board-screen/entries/brd-model (scope built, the 20 screen songs), "
               "sealed together under phase_board_rebuild_page2_entry",
}
SCREEN_SONGS = 20
SPARES = 3
FOLD_COUNTS2 = {"fold_0": 6, "fold_2": 14, "flagged": 0, "songs": 20}   # D0's leak table: 6 on the session fold 0 holds

# --- the carrier gate: page 2's pinned zero-render preview (the orchestrator's call) -------------------------------------------
# The board's carrier rule (board_build.carrier_checks) on D0's saved rebuilds of the run's folds, 2026-12-01 (zero
# renders): (placement in whole ms, activity A, activity B, passes). Any difference stops the run before the plan.
PREVIEW2 = {
    "0567c3a50db0": (-2, 1.0, 1.0, True), "05728b2ef667": (-2, 0.933, 0.977, True),
    "0d8bbb12c495": (-1, 0.978, 1.0, True), "1496a4f2551f": (-2, 0.911, 0.955, True),
    "3655ef445521": (-2, 1.0, 1.0, True), "38a3d1c749bd": (-2, 0.644, 0.682, False),
    "6737345d3ca9": (-2, 1.0, 1.0, True), "70c066999ea8": (-2, 1.0, 1.0, True),
    "730de6fd6f94": (-3, 1.0, 1.0, False), "7a42850427c8": (-3, 1.0, 1.0, False),
    "878b54d03c0f": (-2, 1.0, 1.0, True), "9fe09f263627": (-2, 1.0, 0.977, True),
    "a5a72934cf6a": (-2, 1.0, 1.0, True), "c0dfa577cc55": (-1, 1.0, 0.977, True),
    "c3153ca58465": (-2, 1.0, 0.886, True), "c73ef48dde62": (-47, 1.0, 1.0, False),
    "c968d675c0be": (-2, 1.0, 1.0, True), "cdd66ea39847": (-1, 0.867, 0.977, True),
    "e09ec4fa1d34": (-2, 1.0, 0.977, True), "e53a31eca5e1": (-2, 0.889, 0.727, False),
}
FALLBACKS2 = tuple(sorted(t for t, v in PREVIEW2.items() if not v[3]))   # the 5 named songs
GATE2 = {
    "preview": "the carriers step must reproduce PREVIEW2 exactly: the same pass or fail, the same placement in whole ms, "
               "activity within 0.01; any difference writes stop.json (BRDR-stopped) before the plan",
    "fallbacks": "the 5 songs the preview fails (one sparse song whose own true DI is under 0.8 active on half A, one "
                 "whose rebuild loses half B's activity on both folds, three placed off: -3, -3 and -47 ms) fall back "
                 "to brd-model's preset, play on one letter and stay out of the read",
    "count_rule": "dropped for page 2 only (the orchestrator's call: page 2 is a new declaration made before any render, "
                  "so its exact gate is pinned); the entry's stop counts only fallbacks beyond the pinned five",
    "why": "with the count rule unchanged, 5 failing open songs would stop page 2 at zero renders",
}


NO_REBUILD = ("no rebuild: the rebuild of a near-silent separator stem is not finite; the song keeps brd-model's preset "
              "(the entry's fallback)")
NO_REBUILD_STEM_DB = -50.0               # the stem's rms in dBFS under which a non-finite rebuild is a fallback, not a fault


def no_rebuild_check():
    """(Pure.) The carrier-check record of a song with no rebuild: it fails, with no placement and no activity."""
    return {"why": NO_REBUILD, "finite": False, "samples": None, "activity": None, "placement_ms": None}


def no_rebuild_refusal(same_length, finite, stem_rms_db):
    """(Pure.) Why a non-finite rebuild may not count as a no-rebuild fallback (a fault), or None: only a rebuild of the
    stem's length from a stem under NO_REBUILD_STEM_DB rms. Used only by a page that declares NO_REBUILD_FALLBACK."""
    if finite:
        return "the rebuild is finite"
    if not same_length:
        return "the rebuild is not the stem's length"
    if not (isinstance(stem_rms_db, (int, float)) and stem_rms_db < NO_REBUILD_STEM_DB):
        return f"the stem is at {stem_rms_db} dB rms, not under {NO_REBUILD_STEM_DB} dB"
    return None


def preview2_problems(t, rec, preview=None, tol=RB.ACTIVITY_TOL):
    """(Pure.) How one screen song's carrier check differs from PREVIEW2, or []. rec: `carrier_checks`' record. A
    no-rebuild song (NO_REBUILD) matches only a preview row with no placement, no activity and a fail."""
    preview = PREVIEW2 if preview is None else preview
    if t not in preview:
        return [f"{t}: not in page 2's preview"]
    if rec.get("why") == NO_REBUILD:
        return [] if tuple(preview[t]) == (None, None, None, False) else [
            f"{t}: no rebuild; the preview {tuple(preview[t])} had one"]
    pl, a, b, passes = preview[t]
    out = []
    if (rec.get("why") is None) != passes:
        out.append(f"{t}: {'passes' if rec.get('why') is None else 'fails (' + str(rec.get('why')) + ')'}; the preview "
                   f"{'passes' if passes else 'fails'}")
    p = rec.get("placement_ms")
    if not (isinstance(p, (int, float)) and math.isfinite(p)) or round(p) != pl:
        out.append(f"{t}: placed {p} ms; the preview {pl} ms (whole ms)")
    act = rec.get("activity") or {}
    for h, want in (("A", a), ("B", b)):
        got = act.get(h)
        if not (isinstance(got, (int, float)) and abs(got - want) <= tol + 1e-9):
            out.append(f"{t}: half {h} activity {got}; the preview {want} (within {tol})")
    return out


def carrier_stop2(checks, preview=None):
    """(Pure.) Page 2's carrier stop, or None: any difference from the pinned preview, or a preview song unchecked. No
    count rule. -> {"reason", "numbers"}."""
    preview = PREVIEW2 if preview is None else preview
    diff = [p for t in sorted(checks) for p in preview2_problems(t, checks[t], preview)]
    missing = sorted(set(preview) - set(checks))
    if diff or missing:
        return {"reason": STOP_REASONS2[0], "numbers": {"differences": diff, "not_checked": missing}}
    return None


ENTRY_STOP2 = 3                          # fallbacks beyond the pinned five (start refusals): stop before the seal


def entry_stop2(fallbacks, pinned=None):
    """(Pure.) Page 2's entry stop, or None: ENTRY_STOP2 or more fallbacks not named by the pinned preview."""
    pinned = set(FALLBACKS2 if pinned is None else pinned)
    extra = sorted(t for t in fallbacks if t not in pinned)
    if len(extra) >= ENTRY_STOP2:
        return {"reason": STOP_REASONS2[2], "numbers": {t: fallbacks[t]["reason"] for t in extra}}
    return None


STOP_REASONS2 = ("the carriers differ from page 2's pinned preview",
                 f"a first-two song's lag estimate is beyond +-{RB.LAG_FLAG_SAMPLES} samples",
                 f"{ENTRY_STOP2} or more songs beyond the pinned fallbacks fall back at the entry")


def stop_record2(reason, numbers, step):
    """(Pure.) Page 2's stop.json body (BRDR-stopped)."""
    if reason not in STOP_REASONS2:
        raise SystemExit(f"{reason!r} is not one of {STOP_REASONS2}")
    return {"schema": SCHEMAS2["stop"], "code": RB.STOP_CODE, "page": READ2, "reason": reason, "step": step,
            "numbers": numbers, "next": RB.STOP_RULE["next"],
            "lag_note": RB.STOP_RULE["lag_note"] if reason == STOP_REASONS2[1] else None}


# --- the read (the orchestrator's calls) ------------------------------------------------------------------------------------

DECIDING = 18                            # 15 screen songs with a carrier + the 3 spares
PAGE_SONGS = SCREEN_SONGS + SPARES       # 23 first hearings (the 5 fallbacks on one letter) and 2 repeats
POWER_TIE = 1 / 11                       # brdr-1's tie rate
POWER_18 = {0.5: 0.053, 0.6: 0.235, 0.682: 0.517, 0.75: 0.769, 0.8: 0.906, 0.85: 0.978}   # board.power(18, s, 1/11)
POWER_TOL = B.POWER_TOL
POWER_STATEMENT = (
    "brdr-2 decides on its 18 songs alone at the 90% interval. Its chance of reading heard above (tie rate 1/11): 0.05 "
    "at a true share of 0.5, 0.24 at 0.60, 0.52 at 0.682 (brdr-1's observed share), 0.77 at 0.75, 0.91 at 0.80, 0.98 at "
    "0.85. It is underpowered for shares under about 0.75; not known is not evidence of no effect. brdr-1 alone had "
    "0.37 at 0.682 (its audit's correction 1)")
POOLED_RULE = ("beside, never deciding: brdr-1's 11 deciding songs and brdr-2's 18, one song one cluster, the share's "
               "95% delete-one-song jackknife t interval (a 90% pooled row would lift a false 'above' to 13-15% given "
               "brdr-1's lean; at 95% about 7%)")
HOLD_RULE2 = ("by the score, before the page, the BRDS rule unchanged: ln(J0 brd-rebuild / J0 brd-model) on half B over "
              "the 23 page songs (a fallback at ln 0); if the 90% interval lies wholly above zero and the mean is +0.10 "
              "or beyond, the page is not built by default (BRDR-held unless the user asks to hear it)")
READ_RULE2 = {
    "page": "brdr-2: the 23 songs as first hearings (20 screen songs and the 3 spares; the 5 fallbacks on one letter) "
            "and 2 repeats (one clean, one crunch), 2 letters, blind, the regular layout; no real card",
    "deciding_row": "brdr-2's all row alone (the one-letter cards leave it): 18 songs, 90% interval, BRDR_TABLE",
    "void": "under 85% of the page's 23 first hearings answered (board.min_read)",
    "pooled": POOLED_RULE,
    "beside": ["clean and crunch", "the screen songs and the spares", "fold 0 and fold 2", "clustered by lender session "
               "(3 clusters)", "clustered by truth source", "the repeats and the device", "the score with its halves",
               "the fallbacks", "the lag estimates", "each song's balance offsets (O5)", "the real songs' line"],
    "power": POWER_STATEMENT,
}
T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365, 8: 2.306, 9: 2.262, 10: 2.228,
       11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145, 15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
       21: 2.080, 22: 2.074, 23: 2.069, 24: 2.064, 25: 2.060, 26: 2.056, 27: 2.052, 28: 2.048, 29: 2.045, 30: 2.042,
       40: 2.021, 60: 2.000, 120: 1.980}


def t95(df):
    """The two-sided 95% t quantile for df >= 1: exact to 30 df, then the table's next smaller df (wider)."""
    return T95[max(k for k in T95 if k <= df)]


def pooled_row(cards, pair=RB.REBUILD_PAIR):
    """(Pure apart from the interval helpers.) The pooled row: first hearings heard on two letters, one song one
    cluster, the share with its 95% delete-one-song jackknife t interval. cards: brdr-1's deciding cards and brdr-2's.
    -> {"cards", "above", "ties", "below", "share", "lo95", "hi95", "reading"} or None."""
    from learn import ladder_ear as LE
    from learn import score_ear as SE

    a, b = pair
    use = [c for c in cards if not c.get("repeat") and c.get("heard") and not LE.same_letter(c["item"], a, b)]
    if not use:
        return None
    pr = [(c["tag"], LE.pref(c["heard"], a, b)) for c in use]
    iv = SE.interval(pr, t95)
    above, below = sum(v == 1.0 for _, v in pr), sum(v == 0.0 for _, v in pr)
    lo, hi = iv.get("lo"), iv.get("hi")
    return {"cards": len(pr), "above": above, "ties": len(pr) - above - below, "below": below, "share": iv["mean"],
            "lo95": lo, "hi95": hi, "reading": LE.reading(lo, hi), "interval": "95%", "deciding": False}


def cluster_row(cards, key, pair=RB.REBUILD_PAIR):
    """(Pure apart from the interval helpers.) The all row clustered by `key` ({tag: cluster}), 90% (beside)."""
    use = [{**c, "cl": key.get(c["tag"], c["tag"])} for c in cards]
    return B._row([c for c in use if not c.get("repeat") and c.get("heard")], *pair, "cl")


def brdr2_outcome(cards, n_first, held=False, hold=None, cards1=None, clusters=None, groups=None, offsets=None,
                  sim_draws=B.POWER_DRAWS):
    """(Pure apart from the interval helpers and the power simulation.) brdr-2's coded outcome: `board_search.
    held_outcome` on BRDR_TABLE over brdr-2's own cards (the one-letter fallback cards leave the all row); beside it,
    never deciding: the pooled brdr-1 + brdr-2 row at 95% (`cards1`: brdr-1's deciding cards), the clustered rows
    (`clusters`: {name: {tag: cluster}}), the groups by ear (`groups`: {name: tags}), the declared power statement and
    the home-ground note."""
    out = S.held_outcome(RB.BRDR_TABLE, RB.REBUILD_PAIR, [] if held else cards, n_first, held, hold, sim_draws)
    out["home_ground"] = RB.home_ground_note(offsets)
    out["power_statement"] = POWER_STATEMENT
    out["power_18"] = {str(k): v for k, v in POWER_18.items()}
    if held:
        return out
    beside = {"pooled_brdr1_brdr2": pooled_row(list(cards1 or []) + list(cards)) if cards1 is not None else None}
    if clusters:
        beside["clustered"] = {name: cluster_row(cards, key) for name, key in clusters.items()}
    if groups:
        beside["groups"] = RB.group_rows(cards, groups)
    out["beside"] = beside
    return out


# --- the declaration -----------------------------------------------------------------------------------------------------

COUNTS2 = {"page_songs": PAGE_SONGS, "screen": SCREEN_SONGS, "spares": SPARES, "deciding": DECIDING,
           "fallbacks": len(FALLBACKS2), "folds": FOLD_COUNTS2,
           "renders": {"search": "about 15 x 261 = about 3,900 (the 5 fallbacks are not searched)",
                       "board": "80 (the 20 screen songs through both entries, 2 each; truth controls exist)",
                       "total": "about 4,000", "rate": "about 30 to 40 minutes on 3 processes, at brdr-1's measured "
                                                   "2,300 to 2,750 renders an hour a process"},
           "rebuilds": "20 CPU forward passes", "separations_training_downloads": 0,
           "page": {"cards": PAGE_SONGS + B.REPEATS, "first_hearings": PAGE_SONGS, "repeats": B.REPEATS}}
GATE = {
    "board_entry": "brd-rebuild (T4b): a second deciding read, brdr-2, on 23 built songs with true DIs (20 screen songs "
                   "and the 3 spares); one preset per song from the song alone",
    "product_change": "if heard above brd-model (BRDR-above), generate gains rebuild-then-search",
    "cheapest": "about 4,000 renders, no separation, MPS job or training: 3 to 6 times cheaper than option 2",
    "next": "brdr-2 heard above: brd-rebuild becomes the current best; not known or below: the DI branch is parked and "
            "option 2 is next (the user's yes for training)",
    "end_to_end": "page brdr-2 against brd-model, heard against the song, on built songs with true DIs",
}
DECISION = ("BRDR-unknown on brdr-1 -> a second page (brdr-2) instead of parking; decided by the orchestrator under the "
            "user's delegation of 2026-12-01, after the user's question; option (b) for page 2's gate, the "
            "orchestrator's technical call")


def declaration2():
    """`phase_board_rebuild_page2`'s code-built part (the ledger holds it; a test holds them equal)."""
    d = {"keys": {"this": KEY2, "declared_for_later": list(KEYS2[1:]), "read_from": B.BOARD_REF},
         "names": {"read": READ2, "entries": list(RB.REBUILD_PAIR), "recipe": RB.RECIPE,
                   "folder": f"<screen root>/{REBUILD_DIR}", "entries_root": "<screen root>/entries",
                   "page_root": "<board root>/reads/" + READ2, "code": ["learn/board_rebuild2.py",
                                                                        "learn/board_rebuild2_run.py"]},
         "gate": GATE, "decision": DECISION, "sources": SOURCES,
         "product": {"files": list(PRODUCT_FILES), "unchanged_since": PRODUCT_COMMIT,
                     "screen_model_commit": SCREEN_MODEL_COMMIT},
         "unchanged": ["brd-rebuild's search (board_search_run.stage, the J0 judge, half A, START_TOL, 200 / 16 / 48)",
                       "the start (brd-model's preset by sha256) and the amp (brd-model's)", "lag 0, the estimate "
                       "beside, the first-two lag stop", "the nets, the average, the recipe, the fold rule with "
                       "amendment 1, the carrier rule", "the hold rule", "BRDR_TABLE", "the home-ground note"],
         "folds": {"rule": RB.FOLD_RULE, "counts": FOLD_COUNTS2},
         "carrier_gate": {**GATE2, "activity_tol": RB.ACTIVITY_TOL,
                          "preview": {t: {"placement_ms": v[0], "activity": {"A": v[1], "B": v[2]}, "passes": v[3]}
                                      for t, v in sorted(PREVIEW2.items())},
                          "fallbacks": list(FALLBACKS2), "entry_stop_beyond_pinned": ENTRY_STOP2},
         "stop": {"code": RB.STOP_CODE, "key": KEY2_STOP, "reasons": list(STOP_REASONS2),
                  "next": RB.STOP_RULE["next"]},
         "read": {**READ_RULE2, "hold": HOLD_RULE2, "table": [c["code"] for c in RB.BRDR_TABLE],
                  "power_18": [{"share": s, "tie": round(POWER_TIE, 4), "songs": DECIDING, "power": v}
                               for s, v in sorted(POWER_18.items())],
                  "pooled_t95": {str(k): v for k, v in T95.items()}},
         "counts": COUNTS2, "schemas": SCHEMAS2}
    return json.loads(json.dumps(d))


def cmd_declare(_args):
    print(json.dumps(declaration2(), indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_rebuild2", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("declare").set_defaults(fn=cmd_declare)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
