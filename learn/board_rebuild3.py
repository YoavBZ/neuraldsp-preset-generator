"""brd-rebuild's third page (brdr-3): a confirmatory read on fresh clean songs; the pure core and the declaration
(`docs/board-plan.md`, section "T4b: brdr-3"; ledger `board` `phase_board_rebuild_page3`).

brdr-1 and brdr-2 read BRDR-unknown. Pooled, the clean songs leaned toward brd-rebuild (12/1/2, 0.833 [0.633, 1.034] at
95%) but that row was beside, and class was confounded with the backing session (`phase_board_read_brdr-2_outcome`,
correction 1). The retrained nets' page brdt-1 then read BRDT-unknown (`phase_board_read_brdt-1_outcome`). The user
chose (2026-12-03) the confirmation page on fresh clean songs no page or screen has used, with the orchestrator's option
a on the pool. The pool holds 12, each with one eligible unit
whose stored backing is fixed: 7 on one lender session, 5 on another, none on the crunch session; 7 of the 12 need fold
0 (the sibling net). Both confounds are declared up front and read beside. If brdr-3 confirms, a confound-breaking page
(new backings, a declared departure from the board's draw) may follow before any product routing.

The songs are drawn by the board's own rules (`board_screen.screen_draw` on the board's eligible units) into their own
root (<data>/board-clean3/, the screen's layout), built, separated (X-LANCE, the product's path) and given brd-model's
preset by the product's model path at 0.7.130 (answers, render, pick), all sealed. Then a zero-render preview: both C′
folds rebuilt for every song, the leak rule (D0's, extended: `leak_row`) and the carrier rule, written once and sealed
as the gate. Then brd-rebuild's steps unchanged (`learn/board_rebuild2_run.py` through page 3's adapter), the hold, and
a page with the letters balanced within class.

    $MAIN -m learn.board_rebuild3 declare   # phase_board_rebuild_page3's code-built part, as JSON

Nothing here renders or reads a file. No numpy or torch at import. Tested in tests/test_board_rebuild3.py; the run is
`learn/board_rebuild3_run.py`.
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
from learn import board_rebuild2 as R2  # noqa: E402  (stdlib at import)
from learn import board_search as S  # noqa: E402  (stdlib at import)

# --- names, keys, folders, the seed ----------------------------------------------------------------------------------------

READ3 = "brdr-3"
KEY3 = "phase_board_rebuild_page3"
KEY3_DRAW = KEY3 + "_draw"               # draw.json (field draw_sha256), before any build render
KEY3_MODELS = KEY3 + "_models"           # models.json: brd-model's presets on the fresh songs, before the preview
KEY3_PREVIEW = KEY3 + "_preview"         # preview.json: the gate (folds, carrier checks), before the plan
KEY3_PLAN = KEY3 + "_plan"
KEY3_STOP = KEY3 + "_stop"
KEY3_ENTRY = KEY3 + "_entry"
KEY3_READ = B.READ_KEY_PREFIX + READ3
KEY3_READ_OUT = KEY3_READ + "_outcome"
KEYS3 = (KEY3, KEY3_DRAW, KEY3_MODELS, KEY3_PREVIEW, KEY3_PLAN, KEY3_STOP, KEY3_ENTRY, KEY3_READ, KEY3_READ_OUT)
ROOT_DIR = "board-clean3"                # under the data root: the fresh songs' own root, in the screen's layout
REBUILD_DIR = "rebuild"                  # under it
DRAW_SEED = B.BOARD_SEED + 5             # page 3's draw (the board's family: +3 the screen, +4 carrier ties)
SCHEMAS3 = {**{k: v.replace("board-rebuild-", "board-rebuild3-") for k, v in RB.SCHEMAS.items()},
            "draw": "board-rebuild3-draw-1", "models": "board-rebuild3-models-1",
            "preview_record": "board-rebuild3-preview-record-1", "preview": "board-rebuild3-preview-1"}


def root3(data=None):
    return (pathlib.Path(data).expanduser() if data else B.DATA) / ROOT_DIR


def work_root(data=None):
    return root3(data) / REBUILD_DIR


# --- the songs (the orchestrator's option a) ---------------------------------------------------------------------------------

NEED = {"clean": 12, "crunch": 0}
SONGS3 = 12
SESSION_COUNTS = (7, 5)                  # songs per backing session, largest first (names stay private)
SHARED_SECTIONS = 2                      # lender sections two songs share (the departure above)
FOLD_EXPECTED = {"fold_0": 7, "fold_2": 5}   # before the preview's carrier rule (amendment 1 may move a song to fold 2)
DRAW_RULE3 = {
    "pool": "the board's eligible units (board.draw_pool on board.inventory: its activity, scope, sealed-list, lender and "
            "out-band filters), clean only, less every unit on a DI file of the board's 16 drawn songs or the screen's 20 "
            "songs, and Silent Waves and Drowning by path: 12 clean DI files counted 2026-12-02, one eligible unit each",
    "draw": "every unit of the pool, one song a DI file; each true preset a stored label of the class from another DI "
            "file and player (board.label_fits), kept by the board's truth-label exclusions (board_screen.truth_labels), "
            "no label twice, the amps as even as the pool allows, in board_screen._order's seeded order (DRAW_SEED)",
    "departure": "two songs may share a lender section: the 12 units sit on 10 sections, and the board's 'no section "
                 "twice' would cap the page at 10 (sessions 6/4); the orchestrator's spec is all 12, and the user's "
                 "standing rule keeps no limit that is not a fault. Two pairs share their backing audio; counted",
    "backing": "each unit's backing is its stored lender mix (board.draw_pool's lends): fixed by the board's build rules",
    "sessions": "7 songs on one lender session, 5 on another, none on the crunch session (a 58/42 split; the brief's "
                "40% cap cannot be met by two sessions): declared, read beside",
    "root": f"<data>/{ROOT_DIR}: draw.json, songs/, truth/, controls/ (the board's layout) and screen/<tag>/model/",
}
CONFOUNDS = {
    "session": "class against backing session: all 12 fresh songs are clean and sit on two of the three lender sessions "
               "(7 and 5), none on the crunch session; brdr-3 cannot tell 'clean' from 'those backings' (brdr-2's audit, "
               "correction 1). Read beside: by session",
    "fold": "7 of the 12 sit on the backing session K3 fold 0 holds, so only fold 0's net is clean for them (the product "
            "would ship fold 2's); 5 use fold 2. Read beside: fold 0 against fold 2",
    "home_ground": "built songs on this plugin, C′ trained on its renders, the guitar exposed and alone: a win says nothing "
                   "yet about real records",
}
NEXT = {
    "above": "the clean claim is confirmed on fresh songs on a declared row: brd-rebuild becomes the current best for "
             "clean songs (the product's scope is the user's call); then the real-song step; a confound-breaking page "
             "(clean DIs on other backings, a declared departure from the board's draw) may come before any product "
             "routing",
    "otherwise": "the DI branch is parked with this result; review option 2 is next (training needs the user's yes)",
}

# --- the sources and the seals -------------------------------------------------------------------------------------------------

SOURCES3 = {
    "build": "board_build.build_song and board.truth_control on the draw (2 renders a song, and 4 for its control), "
             "under the draw's seal",
    "separation": "the product's X-LANCE stem: product_path separate --start 0 under the MSST venv, one at a time, never "
                  "beside renders (board_model.wait_renders): 12 separations",
    "model": "brd-model's preset: the product's model path at 0.7.130: product_path answers (the demucs venv), render, "
             "then pick (the stock-DI amp pick and the shipped loudness step); product_path.py and model_preset.py "
             "unchanged since d0f6f87b (checked); models.json (each preset's, window's and answers' sha256, the code "
             "commit) sealed as phase_board_rebuild_page3_models before the preview",
    "leak": "D0's leak rule extended to the fresh songs (`leak_row` on D0's k3.json, sha256 pinned): the folds that saw "
            "neither the song's DI nor its backing session",
    "preview": "both folds rebuilt for every song (demucs venv, CPU, 2 threads), then the fold rule with amendment 1 and "
               "the board's carrier rule on the chosen fold: preview.json, written once and sealed as "
               "phase_board_rebuild_page3_preview: the gate. folds, rebuild-di and carriers must reproduce it",
}
K3_SHA = "0a434685b8272a0606c65e79e4618e8a9df917b0c961aac182e8ccc1409bda99"   # D0's k3.json (K3 at C′'s commit)


def _band_of_session(sess, k3):
    """(Pure.) D0's matching of a session (or DI) name to a K3 band (`d0.py`'s k3_band_of_session), or None."""
    fo = k3["fold_of_band"]
    sessions = {}
    for v in k3["parts"].values():
        sessions.setdefault(v["band"], set()).add(f"{v['source']}/{v['song']}")
    s = sess.lower().replace("_", " ")
    for b, ss in sessions.items():
        for x in ss:
            if x.lower().replace("_", " ").split("/")[-1] in s and x.split("/")[0].lower() in s:
                return b
    for b in fo:                                       # D0's band match, made general: spaces dropped on both sides
        if b.lower().replace(" ", "") in s.replace(" ", ""):
            return b
    return None


def leak_row(song, k3):
    """(Pure.) D0's leak rule for one drawn song (`d0.py`'s leak_table, its band match made general: equal to D0's own
    rows on all 48 songs, its 36 and page 3's 12): the K3 band of its DI (by DI file,
    DI session, player or group), Guitar-TECHS P1, the K3 band of its lender session; per fold whether it saw the DI and
    the session. -> {"tag", "folds_clean_di_and_session", "folds_clean_di", "flag"}."""
    fo = k3["fold_of_band"]
    if song.get("set") == "goat":
        dsess = song["cluster"]
    elif song.get("set") == "bks":
        dsess = "/".join(song["cluster"].split("/")[:2])
    else:
        dsess = song.get("group") or ""
    names = [song["cluster"], dsess, song.get("who") or "", song.get("group") or ""]
    di_band = None
    for n in names:
        if n in fo:
            di_band = n
        b = _band_of_session(n, k3)
        if b:
            di_band = b
    di_p1 = any("guitar-techs" in n.lower() or n.strip() == "P1" for n in names)
    lend = (song.get("lender") or {}).get("session") or ""
    lb = (song.get("lender") or {}).get("band")
    lb = lb if lb in fo else _band_of_session(lend, k3)
    clean, clean_di = [], []
    for f in range(4):
        di_seen = di_p1 or (di_band is not None and fo[di_band] != f)
        lend_seen = lb is not None and fo[lb] != f
        if not di_seen:
            clean_di.append(f)
            if not lend_seen:
                clean.append(f)
    return {"tag": song["tag"], "folds_clean_di_and_session": clean, "folds_clean_di": clean_di, "flag": not clean}


def preview_tuple(rec):
    """(Pure.) preview.json's row in the gate's form (`board_rebuild2.preview2_problems`): (placement in whole ms,
    activity A, activity B, passes)."""
    act = rec.get("activity") or {}
    p = rec.get("placement_ms")
    return (round(p) if isinstance(p, (int, float)) and math.isfinite(p) else None, act.get("A"), act.get("B"),
            rec.get("why") is None)


STOP_REASONS3 = ("the carriers differ from page 3's sealed preview",
                 f"a first-two song's lag estimate is beyond +-{RB.LAG_FLAG_SAMPLES} samples",
                 f"{R2.ENTRY_STOP2} or more songs beyond the sealed preview's fallbacks fall back at the entry")


def stop_record3(reason, numbers, step):
    if reason not in STOP_REASONS3:
        raise SystemExit(f"{reason!r} is not one of {STOP_REASONS3}")
    return {**R2.stop_record2(R2.STOP_REASONS2[0], numbers, step), "page": READ3, "reason": reason,
            "lag_note": RB.STOP_RULE["lag_note"] if reason == STOP_REASONS3[1] else None}


def entry_stop3(fallbacks, pinned):
    """(Pure.) Page 3 has no entry stop (the user's standing rule: stop only on real faults; count checks are reported):
    the fallbacks beyond the sealed preview's are counted in answers.json and the hand-back. -> None."""
    return None


FAULT_STOPS = ("the carriers differ from the sealed preview (the rebuild or the carrier rule is not reproducible: a "
               "code or data fault)", "a first-two song's lag estimate beyond +-96 samples (misaligned audio)",
               "a leak (a truth, score or clip reader on the search's path: tests patch them to raise)",
               "broken audio (non-finite, wrong length), a crash, the disk guard (board.DISK_GUARD_GB)")
REPORTED = ("the fallbacks (the preview's and any start refusal), counted", "the session and fold split, counted",
            "the lag estimates, the balance offsets and the letters' balance")


# --- the read ---------------------------------------------------------------------------------------------------------------------

POWER_TIE, POWER_TOL = R2.POWER_TIE, R2.POWER_TOL
POWER_12 = {0.5: 0.054, 0.6: 0.187, 0.682: 0.394, 0.7: 0.45, 0.75: 0.616, 0.8: 0.778, 0.833: 0.87,
            0.85: 0.909}                 # board.power(12, s, 1/11), 200,000 draws
POWER_STATEMENT3 = (
    "brdr-3 decides on its 12 fresh clean songs alone at the 90% interval. Its chance of reading heard above (tie rate "
    "1/11): 0.05 at a true share of 0.5, 0.19 at 0.60, 0.39 at 0.682, 0.45 at 0.70, 0.62 at 0.75, 0.78 at 0.80, 0.87 at "
    "0.833 (brdr-1 and brdr-2's pooled clean share), 0.91 at 0.85. It is underpowered for shares under about 0.8; not "
    "known is not evidence of no effect")
HOLD_RULE3 = ("by the score, before the page, the BRDS rule unchanged: ln(J0 brd-rebuild / J0 brd-model) on half B over "
              "the 12 page songs (a fallback at ln 0); a hold (the 90% interval wholly above zero, the mean +0.10 or "
              "beyond) spares the sitting unless the user asks to hear it")
POOLED_CLEAN_RULE = ("beside, never deciding: brd-rebuild over brd-model on the clean songs of all four pages: brdr-1's "
                     "deciding (5), brdr-2's deciding (10), brdt-1's brd-rebuild-over-brd-model cards (its beside pair; "
                     "the same songs heard again) and brdr-3's; one song one cluster (a song heard on several pages is "
                     "one cluster, its hearings averaged), the share's 95% delete-one-song jackknife t interval")
READ_RULE3 = {
    "page": "brdr-3: the 12 fresh clean songs as first hearings and 2 repeats, 2 letters, blind, the regular layout; the "
            "letters balanced within class (brd-rebuild on letter A for half the two-letter cards, each repeat on the "
            "letters swapped from its original's: board_page.balance_letters); a fallback on one letter, out of the read",
    "deciding_row": "brdr-3's all row alone: the 12 fresh clean songs heard on two letters, 90% interval, BRDR_TABLE",
    "void": "under 85% of the page's first hearings answered (board.min_read)",
    "pooled": POOLED_CLEAN_RULE,
    "beside": ["by lender session (class x session: all clean, two sessions)", "fold 0 against fold 2",
               "clustered by lender session and by truth source", "the repeats and the device",
               "the score with its halves", "the fallbacks", "the lag estimates", "each song's balance offsets (O5)",
               "the letters: brd-rebuild on A against B", "the real songs' line"],
    "power": POWER_STATEMENT3,
}


def true_presets_line(label_overlap):
    """(Pure.) Confound 3 with draw.json's count (the amendment)."""
    n = "not counted" if label_overlap is None else f"{label_overlap} of {SONGS3}"
    return f"{CONFOUND_TRUE_PRESETS} Counted: {n}"


def brdr3_outcome(cards, n_first, held=False, hold=None, cards1=None, clusters=None, groups=None, offsets=None,
                  flagged=(), label_overlap=None, sim_draws=B.POWER_DRAWS):
    """(Pure apart from the interval helpers and the power simulation.) brdr-3's coded outcome: `board_search.
    held_outcome` on BRDR_TABLE over its own deciding cards (`flagged`, the amendment-1 songs, out: FLAGGED_RULE3; the
    void on the whole page, as brdr-1's); beside it, never deciding: the flagged songs and the page with them, the pooled
    clean row of the four pages at 95% (`cards1`: the earlier pages' clean cards; brdr-3's deciding cards), the
    clustered rows, the groups at 90% and the session and fold rows at 95% (GROUPS95_RULE), the power statement, the
    three confounds (the third with draw.json's count, `label_overlap`) and the home-ground note."""
    out = S.held_outcome(RB.BRDR_TABLE, RB.REBUILD_PAIR, [] if held else cards, n_first, held, hold, sim_draws)
    out["home_ground"] = RB.home_ground_note(offsets)
    out["power_statement"] = POWER_STATEMENT3
    out["power_12"] = {str(k): v for k, v in POWER_12.items()}
    out["confounds"] = {**CONFOUNDS, "true_presets": true_presets_line(label_overlap)}
    out["next"] = NEXT
    if held or not out["state"].get("read"):
        return out
    fl = set(flagged)
    dec = [c for c in cards if c["tag"] not in fl]
    if fl:
        n_dec = n_first - len({c["tag"] for c in cards if c["tag"] in fl and not c.get("repeat")})
        out = {**S.held_outcome(RB.BRDR_TABLE, RB.REBUILD_PAIR, dec, n_dec, False, hold, sim_draws),
               **{k: out[k] for k in ("home_ground", "power_statement", "power_12", "confounds", "next")}}
        if not out["state"].get("read"):
            raise SystemExit(f"the page is read but its deciding songs are not ({n_dec} first hearings): stop and audit")
    beside = {}
    if fl:
        beside["flagged"] = B.read_rows([c for c in cards if c["tag"] in fl], *RB.REBUILD_PAIR)["all"]
        beside["with_flagged"] = B.read_rows(cards, *RB.REBUILD_PAIR)["all"]
    if label_overlap is not None:
        beside["true_presets_shared_with_screen"] = label_overlap
    if cards1 is not None:
        p = R2.pooled_row(list(cards1) + dec)
        beside["pooled_clean"] = None if p is None else {**p, "label": "pooled clean, brdr-1 + brdr-2 + brdt-1 + brdr-3"}
    if clusters:
        beside["clustered"] = {name: R2.cluster_row(dec, key) for name, key in clusters.items()}
    if groups:
        beside["groups"] = RB.group_rows(cards, groups)
        beside["groups_95"] = {name: R2.pooled_row([c for c in dec if c["tag"] in set(tags)])
                               for name, tags in groups.items() if name.startswith("session ") or name in GROUPS95}
    out["beside"] = beside
    return out


# --- the amendment (phase_board_rebuild_page3_amend: the code review of 2026-12-03, before the draw) -----------------------

KEY3_AMEND = KEY3 + "_amend"
GROUPS95 = ("fold 0", "fold 2")
FLAGGED_RULE3 = (
    "a song amendment 1 moves from fold 0 to fold 2 (fold 0's carrier fails, fold 2's passes; fold 2 saw its backing "
    "session) is read beside, never deciding: its tag in the page's key (field flagged, from the entry); its cards out "
    "of the deciding row, the first hearings counted less it (brdr-1's FLAGGED_RULE; the void on the whole page); beside "
    "as 'flagged (amendment 1)' and the page with it; out of brdr-3's part of the pooled clean row, the clustered rows "
    "and the 95% session and fold rows; in the hold (its rule unchanged) and the 90% groups by ear")
GROUPS95_RULE = (
    "beside, never deciding: the rows by lender session (class x session) and by fold (fold 0, fold 2) also at 95% "
    "(board_rebuild2.pooled_row: one song one cluster, the delete-one-song jackknife t interval) over the deciding "
    "cards; the 90% group rows stay beside as declared")
CONFOUND_TRUE_PRESETS = (
    "true presets: the DIs and backings are fresh, but most true presets are not: draw.json counts the songs whose true "
    "preset (its stored label's unit, on its amp) is also a screen song's true preset, heard on brdr-2 and brdt-1 "
    "(screen_label_overlap; 9 of 12 in the review's in-memory draw). Read beside: the count in the outcome.")
AMEND3 = {
    "review": "the brdr-3 code review (2026-12-03): PASS WITH AMENDMENTS; binding amendments 1 to 4 applied here, before "
              "the draw; the declaration (phase_board_rebuild_page3) is not edited",
    "flagged": FLAGGED_RULE3,
    "groups_95": GROUPS95_RULE,
    "confound_3": CONFOUND_TRUE_PRESETS,
    "stop_reasons": {"never_used": [2], "text": STOP_REASONS3[2],
                     "why": "never used (the user's standing rule: stop only on real faults); entry_stop3 returns None"},
    "deciding_row": "brdr-3's all row over its 12 fresh clean songs less any flagged song, 90%, BRDR_TABLE: the only "
                    "declared decision rule",
    "wording": {
        "leak_row": "D0's leak rule made general (the band match drops spaces on both sides), not unchanged: equal to "
                    "D0's own rows on all 48 songs (D0's 36 and page 3's 12)",
        "pooled": "a song heard on several pages is one cluster: the point is the card mean, the interval clustered by "
                  "song (score_ear.interval), not its hearings averaged",
        "repeats": "on a one-class page the two repeats are drawn from the two-letter cards where two exist (a fallback "
                   "on one letter is never a repeat)",
        "model": "do_model checks the frozen code (ctx.code_check) before the product path, so brd-model's presets are "
                 "made at the commit models.json records",
        "hold": "a hold (by the score) spares the sitting only with the user's word: a hold is taken to the user, it is "
                "not a result"},
}


def amendment3():
    """`phase_board_rebuild_page3_amend`'s code-built part (the ledger holds it; a test holds them equal)."""
    return json.loads(json.dumps({"keys": {"this": KEY3_AMEND, "amends": KEY3, "before": KEY3_DRAW}, **AMEND3}))


# --- the declaration -----------------------------------------------------------------------------------------------------

COUNTS3 = {"songs": SONGS3, "class": "clean", "sessions": list(SESSION_COUNTS), "shared_sections": SHARED_SECTIONS,
           "folds_expected": FOLD_EXPECTED,
           "renders": {"build": "12 x 2 = 24, and 12 x 4 = 48 for the truth controls",
                       "model_path": "about 12 x 6 = 72 (render, then pick)",
                       "search": "about 12 x 265 = about 3,200 (a preview fallback is not searched)",
                       "board": "48 (both entries, 2 each)", "total": "about 3,400 to 3,600",
                       "rate": "about 30 minutes on 3 processes"},
           "separations": 12, "rebuilds": "24 preview forward passes and 12 at rebuild-di (CPU)",
           "training_downloads": 0, "page": {"cards": SONGS3 + B.REPEATS, "first_hearings": SONGS3, "repeats": B.REPEATS}}
GATE = {
    "board_entry": "brd-rebuild (T4b): a confirmatory read brdr-3 on 12 fresh clean built songs with true DIs; one preset "
                   "per song from the song alone",
    "product_change": "if confirmed, clean songs' presets come from rebuild-then-search (the scope is the user's call)",
    "cheapest": "about 3,400 to 3,600 renders and 12 separations, no training: the cheapest fresh test of the clean "
                "claim",
    "next": "heard above: the clean claim confirmed, then a confound-breaking page or retraining aimed at crunch; "
            "otherwise the DI branch is parked and option 2 is next",
    "end_to_end": "page brdr-3 against brd-model, heard against the song, on the board",
}
DECISION = ("the user (2026-12-03), after brdt-1 read BRDT-unknown: the confirmation page on fresh clean songs (brdr-2's "
            "audit, option c); on the pool, the orchestrator's option a: the 12 fresh clean songs as they are (sessions "
            "7/5, folds 7 on fold 0 and 5 on fold 2), both confounds declared")


def declaration3():
    """`phase_board_rebuild_page3`'s code-built part (the ledger holds it; a test holds them equal)."""
    d = {"keys": {"this": KEY3, "declared_for_later": list(KEYS3[1:]), "read_from": B.BOARD_REF},
         "names": {"read": READ3, "entries": list(RB.REBUILD_PAIR), "recipe": RB.RECIPE, "root": f"<data>/{ROOT_DIR}",
                   "folder": f"<data>/{ROOT_DIR}/{REBUILD_DIR}", "page_root": "<board root>/reads/" + READ3,
                   "code": ["learn/board_rebuild3.py", "learn/board_rebuild3_run.py",
                            "learn/board_rebuild2_run.py (the shared steps, through page 3's adapter)"]},
         "gate": GATE, "decision": DECISION, "seed": {"draw": DRAW_SEED},
         "draw": {**DRAW_RULE3, "need": NEED}, "confounds": CONFOUNDS, "next": NEXT, "sources": SOURCES3,
         "k3_sha256": K3_SHA,
         "unchanged": ["brd-rebuild's search (board_search_run.stage, the J0 judge, half A, START_TOL, 200 / 16 / 48)",
                       "the start (brd-model's preset by sha256) and the amp (brd-model's)", "lag 0, the estimate beside, "
                       "the first-two lag stop", "the nets, the average, the recipe, the fold rule with amendment 1, the "
                       "carrier rule", "the hold rule", "BRDR_TABLE", "the home-ground note"],
         "gate_rule": {"preview": "the carriers step must reproduce the sealed preview exactly: the same pass or fail, "
                                  "placement in whole ms, activity within 0.01; a difference is a fault and stops before "
                                  "the plan",
                       "fallbacks": "a song the preview fails falls back to brd-model's preset, on one letter, out of "
                                    "the read, counted; no count rule",
                       "standing_rule": "the user's: stop only on real faults (FAULT_STOPS); count and threshold checks "
                                        "are reported (REPORTED); the only declared decision rule is the read's 90% cell",
                       "fault_stops": list(FAULT_STOPS), "reported": list(REPORTED)},
         "stop": {"code": RB.STOP_CODE, "key": KEY3_STOP, "reasons": list(STOP_REASONS3), "next": RB.STOP_RULE["next"]},
         "read": {**READ_RULE3, "hold": HOLD_RULE3, "table": [c["code"] for c in RB.BRDR_TABLE],
                  "power_12": [{"share": s, "tie": round(POWER_TIE, 4), "songs": SONGS3, "power": v}
                               for s, v in sorted(POWER_12.items())]},
         "counts": COUNTS3, "schemas": SCHEMAS3}
    return json.loads(json.dumps(d))


def cmd_declare(_args):
    print(json.dumps(declaration3(), indent=1))


def cmd_amend(_args):
    print(json.dumps(amendment3(), indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_rebuild3", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("declare").set_defaults(fn=cmd_declare)
    sub.add_parser("amend").set_defaults(fn=cmd_amend)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
