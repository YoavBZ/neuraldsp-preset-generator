"""brd-dyn's crunch page brdd-1: the pure core and the declaration (ledger `board` `phase_board_dyn_page`; the brd-dyn
plan's P4, U4 and U5 with its review's amendments A7 to A9, and the dyn-raw audit's C1 to C5; the run is
`learn/board_dyn_page_run.py`).

The gate, as the orchestrator wrote it for this unit:
1. Board entry: brd-dyn (crunch) = October C′'s rebuilt DI (the fold rules as brd-rebuild's) levelled by the LUFS step
   only for crunch songs (the carrier rule unchanged for clean, C4), then brd-rebuild's search from brd-model's preset;
   read brdd-1 against brd-model.
2. Product change: crunch songs get it if heard above.
3. Cheapest: the plan's P4 page sized for power, fresh pages (10 fresh DI files, 14 reused with a new truth and backing; none of P1's 14 (DI, truth) pairs).
4. Next: BRDD1_TABLE (coded).
5. End to end: by ear, in the song.

- **Songs (DRAW_RULE).** 24 crunch songs: every fresh crunch DI file first (a DI file no earlier page drew), then crunch DI
  files an earlier page drew, each with a new true preset (a board-eligible crunch label of another DI file and player,
  never a label that DI file had on an earlier page) and a new backing (a session other than its former lender
  session). One song a DI file; no label twice; the amps 2/2/2 a session.
- **Sessions (SESSION_PLAN).** 4 sessions of 6, at least 3: the stored crunch session's sections no page used, the stored
  clean session in no K3 fold, and new sessions by `learn/board_backing.py`'s rule outside the stem-pairs bank (O4,
  A7), each new one heard on a scope card. The page runs on the sessions that pass, and says so.
- **Entry.** brd-rebuild's run, unchanged, through brdr-3's and brdr-4's machinery (`board_rebuild2_run`'s shared steps
  and `board_rebuild3_run`'s preview gate: the fold rules), with one declared parameter: the carrier's levelling is
  LEVELLING ("lufs", `board_dyn.LEVELLINGS`); every other carrier check unchanged. A song whose carrier fails keeps
  brd-model's preset, plays on one letter and is counted.
- **Read.** Two letters, blind, the songs once and 2 repeats, the letters balanced within session; the deciding row is
  all two-letter songs at 90% (BRDD1_TABLE, keyed by brdd-1); the hold rule unchanged. Beside, never deciding: by
  session at 95% and clustered by session, the fresh-DI songs, the reused DIs that were P1 or P3 songs (A8), by amp,
  the score with its halves, the fallbacks and the move tally.

Nothing here renders or reads a file. No numpy at import.
"""

from __future__ import annotations

import json
import random

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_backing as BK  # noqa: E402  (stdlib at import)
from learn import board_dyn as D  # noqa: E402  (stdlib at import)

READ = D.READ_CRUNCH                       # brdd-1
ENTRY, PAIR = D.DYN, D.DYN_PAIRS["crunch"]  # brd-dyn over brd-model (the crunch slot's best when the page is built)
RECIPE = "cprime-xlance-lufs"              # entry.json's rebuilds_di: October C′ by brd-rebuild's fold rules, LUFS only
LEVELLING = D.CPRIME_LEVELLING             # "lufs": the one declared change to brd-rebuild's run
KEY = D.KEY + "_page"                      # this declaration
KEY_SESSIONS = KEY + "_sessions"           # sessions-sealed.json (the scope page's verdicts), before the draw
KEY_DRAW = KEY + "_draw"
KEY_GO = KEY + "_go"                       # the orchestrator's go after the code review: no render step before it
KEY_MODELS = KEY + "_models"
KEY_PREVIEW = KEY + "_preview"
KEY_PLAN = KEY + "_plan"
KEY_STOP = KEY + "_stop"
KEY_ENTRY = D.KEY_ENTRY                    # phase_board_entry_brd-dyn: both entries' hashes on the page's root
KEY_READ = D.KEY_READ_CRUNCH
KEY_READ_OUT = KEY_READ + "_outcome"
KEYS = (KEY, KEY_SESSIONS, KEY_DRAW, KEY_GO, KEY_MODELS, KEY_PREVIEW, KEY_PLAN, KEY_STOP, KEY_ENTRY, KEY_READ,
        KEY_READ_OUT)
ROOT_PART = "crunch"                       # <data>/board-dyn/crunch (board_dyn.PARTS)
WORK_DIR = "rebuild"
DRAW_SEED = B.BOARD_SEED + 13              # the board family: +3 to +9 and +12 taken
SESSIONS, MIN_SESSIONS, PER_SESSION = 4, 3, 6
SONGS = SESSIONS * PER_SESSION
AMPS_PER_SESSION = 2
DRAW_TRIES = 4000
BANK_SESSIONS = ("Silona", "Hannes Keseberg", "Chris Durban", "Peter White", "Ronnie Jones", "Saturn Syndicate",
                 "Boogie Snakes")         # the stem-pairs bank's backing sessions (learn/stem-pairs/plan.json; A7, O4)
NAMES_GREPPED = ("board_dyn_page", "phase_board_dyn_page", "cprime-xlance-lufs", "board-dyn/crunch")
SCHEMAS = {"carriers": "board-dyn-page-carriers-1", "draw": "board-dyn-page-draw-1", "folds": "board-dyn-page-folds-1",
           "hold": "board-dyn-page-hold-1", "models": "board-dyn-page-models-1", "plan": "board-dyn-page-plan-1",
           "preview": "board-dyn-page-preview-1", "preview_record": "board-dyn-page-preview-record-1",
           "rebuild": "board-dyn-page-di-1", "run": "board-dyn-page-run-1", "sessions": "board-dyn-page-sessions-1",
           "stop": "board-dyn-page-stop-1"}           # every key brdr-4's schemas hold (the shared steps read them)


def root(data=None):
    return D.dyn_root(data) / ROOT_PART


def work_root(data=None):
    return root(data) / WORK_DIR


# --- the sessions --------------------------------------------------------------------------------------------------------------

SESSION_PLAN = {
    "stored": ("the stored crunch session (the board's main crunch lender session) and the stored clean session in no "
               "K3 fold: each its sections no page has used, through a donor unit's stored build "
               "(board_rebuild4_run.stored_slots)"),
    "new": ("new sessions by board_backing.SESSION_RULE, outside the stem-pairs bank (BANK_SESSIONS: A7, O4), in the "
            "plan's order of preference less the bank: each heard on one scope card (Keep; Drop: a guitar or voice is "
            "heard; Drop: broken)"),
    "count": f"{SESSIONS} sessions of {PER_SESSION} songs, at least {MIN_SESSIONS}; the page runs on those that pass "
             "(stored first, then the kept new sessions in order) and says so",
}


def bank_refusal(session_name):
    """(Pure.) Why a session is the stem-pairs bank's (A7), or None."""
    low = str(session_name or "").lower().replace("_", " ")
    hit = [b for b in BANK_SESSIONS if b.lower() in low or b.lower().replace(" ", "") in low.replace(" ", "")]
    return f"a stem-pairs bank session ({hit[0]})" if hit else None


KEY_TRIM = KEY + "_trim"                    # the session rule's trim amendment (the orchestrator's option A), before
#                                             `sessions` re-runs


def trim_declaration():
    """`phase_board_dyn_page_trim`'s code-built part: brdd-1's sessions read a session whose tracks differ only in
    length to its shortest kept track (board_backing.TRIM_RULE, an opt-in: brdr-4 unchanged); cells and matches
    unchanged."""
    return json.loads(json.dumps({
        "keys": {"this": KEY_TRIM, "after": KEY_AMEND, "read_from": B.BOARD_REF},
        "decision": "the orchestrator's option A (2026-12-06, technical): trim to the shortest kept track, no envelope "
                    "check; the scope card (Drop: broken) is the check, as with the stored sessions of differing "
                    "lengths; no one-shot exclusion (Nova-One stays out)",
        "rule": BK.TRIM_RULE, "session_rule": BK.SESSION_RULE,
        "measured": {"stored_sessions_differ_in_length": "Forkupines 10,181,688 to 20,168,430 frames",
                     "envelope_check_spread_ms": {"Forkupines": 11, "The Travelling Band": 12,
                                                  "Hazael A Mi Lado": 91},
                     "note": "an onset-envelope check could not separate a 10-ms shifted track from this spread"},
        "unchanged": "the BRDD cells and matches; the draw, the entry and the read"}, ensure_ascii=False))


KEY_PREVIEW_AMEND = KEY + "_preview_amend"  # the preview's no-rebuild fallback (the orchestrator's option A), before the
#                                             preview re-runs
NO_REBUILD_SONG = "8fbd62e887e3"


def preview_amend_declaration():
    """`phase_board_dyn_page_preview_amend`'s code-built part: a non-finite rebuild of a near-silent separator stem is
    the entry's declared fallback (board_rebuild2.NO_REBUILD; PageDyn.NO_REBUILD_FALLBACK, an opt-in: earlier pages
    still stop on it)."""
    from learn import board_rebuild2 as R2

    return json.loads(json.dumps({
        "keys": {"this": KEY_PREVIEW_AMEND, "after": KEY_TRIM, "read_from": B.BOARD_REF},
        "decision": "the orchestrator's option A (2026-12-06, a delegated technical call under the user's standing "
                    "instruction of 2026-11-23): a near-silent separator stem's non-finite rebuild counts as the "
                    "entry's declared fallback: brd-dyn keeps brd-model's preset, the card is counted and shown on one "
                    "letter, out of the deciding read; the sealed draw stays; the product falls back the same way when "
                    "separation fails",
        "rule": {"why": R2.NO_REBUILD, "stem_rms_db_under": R2.NO_REBUILD_STEM_DB,
                 "only": "a rebuild of the stem's length, not finite, from a stem under that level; any other "
                         "non-finite rebuild still stops the step",
                 "carried": "preview (no file, the fold row names no sha256), preview-gate and folds (a failing check "
                            "with no placement and no activity), rebuild-di (reproduced: still not finite, no file), "
                            "carriers (no carrier: the fallback), plan (the fallback)"},
        "song": {"tag": NO_REBUILD_SONG, "session": "North To Alaska", "stem_lufs": -66.8, "mix_lufs": -13.3,
                 "stem_rms_db": -76.0, "repeat_separation": "the same stem (-66.8 LUFS): deterministic",
                 "guitar_in_mix": "song minus backing -16.7 dB rms against the backing's -17.1 dB; bass-heavy "
                                  "(40-250 Hz)"},
        "deciding": 17,
        "unchanged": "the BRDD cells and matches; the draw, the sessions, the entry's other songs and the read"},
        ensure_ascii=False))


# --- the draw (pure apart from `random`) -------------------------------------------------------------------------------------

DRAW_RULE = {
    "fresh": "every crunch DI file of the board's eligible pool (board.draw_pool) that no earlier page drew (the board's, "
             "the screen's, brdr-3's draws): one song a DI file at its eligible unit",
    "reused": "then the crunch DI files an earlier page drew (P1's and P3's stored songs), at the unit drawn, each with "
              "a new true preset and a new backing session, up to the page's count",
    "labels": "the plan's rule: a board-eligible (mild) crunch label of another DI file and player (board.label_fits; "
              "Silent Waves and Drowning out by path: board_screen.trusted_labels); never a (DI file, label) pair an "
              "earlier page used (none of P1's 14 (DI, truth) pairs); no label twice; amps 2/2/2 a session. brdr-4's "
              "extra truth-label exclusions (board_screen.truth_labels) are not applied: with them 13 songs at most "
              "can hold a distinct true preset (the zero-render count of 2026-12-06), without them 26 (CALLS)",
    "sessions": "the rows taken fresh first (seeded), then the reused ones balanced over their former lender session; "
                "each session in order takes the next rows it may hold: a reused DI never on its former lender session "
                "(a new backing); the slots in each session's sealed order",
    "folds": "brd-rebuild's fold rules on each song (board_rebuild3.leak_row and fold_choice in the preview gate)",
    "retries": f"seeded ({DRAW_SEED}); retried while a session lacks rows or a song lacks a label, at most {DRAW_TRIES}",
}


def _lab(lb):
    return (lb["unit"], lb["amp"])


def label_filter(fresh, reused, labels):
    """(Pure apart from board_screen's label helpers.) DRAW_RULE's labels: each row's fit kept to the trusted labels
    (Silent Waves and Drowning out by path); brdr-4's truth-label exclusions not applied (the plan's rule).
    -> (fresh, reused, {"out": the labels left out by path})."""
    from learn import board_screen as SC

    trusted, n_out = SC.trusted_labels(labels)
    keep = {SC._lab_key(lb) for lb in trusted}

    def f(rows):
        return [{**r, "fit": [lb for lb in r["fit"] if SC._lab_key(lb) in keep]} for r in rows]
    return f(fresh), f(reused), {"out": n_out}


def draw_page(fresh, reused, sessions, used_pairs, earlier_labels=(), seed=DRAW_SEED, tries=DRAW_TRIES,
              per=PER_SESSION):
    """(Pure apart from `random`.) brdd-1's draw (DRAW_RULE). fresh, reused: [{"unit", "cluster", "set", "group",
    "who", "fit": [labels], "former": {"session", "tag", "page"} (reused only)}]; sessions: [{"id", "mode", "band",
    "session", "slots"}]; used_pairs: {(DI file, label unit, label amp)} of the earlier pages. -> the draw's body."""
    from learn import board_rebuild4 as R4

    rng = random.Random(seed)
    need = per * len(sessions)
    files = {r["cluster"] for r in fresh} | {r["cluster"] for r in reused}
    if len(files) < need:
        raise SystemExit(f"{len(files)} DI files for {need} songs")
    for attempt in range(1, tries + 1):
        fr = list(fresh)
        rng.shuffle(fr)
        order = fr + R4.balanced_order(list(reused), rng)
        left, songs, used, ok = list(order), [], set(), True
        for ses in sessions:
            amps = {a: 0 for a in B.AMPS}
            slots = list(ses["slots"][:per])
            take = []
            for r in list(left):
                if len(take) == per:
                    break
                if r.get("former") and r["former"].get("session") and \
                        str(r["former"]["session"]).split("/")[-1] == str(ses["session"]).split("/")[-1]:
                    continue                                         # a reused DI never on its former session
                fit = [lb for lb in r["fit"] if _lab(lb) not in used and (r["cluster"], lb["unit"], lb["amp"])
                       not in used_pairs and amps[lb["amp"]] < AMPS_PER_SESSION]
                if not fit:
                    continue
                rng.shuffle(fit)
                lb = min(fit, key=lambda x: amps[x["amp"]])
                used.add(_lab(lb))
                amps[lb["amp"]] += 1
                take.append((r, lb))
                left.remove(r)
            if len(take) < per or len(slots) < per:
                ok = False
                break
            songs += [song_row(r, lb, ses, slot, seed) for (r, lb), slot in zip(take, slots)]
        if ok and any(not r.get("former") for r in left) and len(fresh) <= need:
            ok = False                                               # every fresh DI file first (the page's count allows)
        if ok:
            break
    else:
        raise SystemExit(f"brdd-1's draw: none in {tries} attempts ({len(fresh)} fresh, {len(reused)} reused DI "
                         f"files, {len(sessions)} sessions)")
    songs = sorted(songs, key=lambda s: s["tag"])
    return {"songs": songs, "attempts": attempt, "seed": seed, "rule": DRAW_RULE,
            "counts": {"fresh": sum(1 for s in songs if s["fresh"]), "reused": sum(1 for s in songs if not s["fresh"]),
                       "fresh_available": len(fresh), "reused_available": len(reused)},
            "spread": {"sessions": {s["id"]: sum(1 for x in songs if x["session_id"] == s["id"]) for s in sessions},
                       "amps": {f"{s['id']}|{a}": sum(1 for x in songs if x["session_id"] == s["id"] and x["amp"] == a)
                                for s in sessions for a in B.AMPS}},
            "true_preset_overlap": sum(1 for x in songs if (x["label"]["unit"], x["label"]["amp"]) in
                                       set(earlier_labels))}


def song_row(r, lb, ses, slot, seed=DRAW_SEED):
    """(Pure.) One drawn song's row (brdr-4's form: the shared steps and the page read it)."""
    lender = {"session": ses["session"], "band": ses.get("band"), "section": slot.get("section"),
              "example": slot.get("example"), "start_s": slot.get("start_s")}
    former = r.get("former") or {}
    return {"tag": B.tag(f"{r['unit']}|{ses['id']}|brdd-1", seed), "role": READ, "unit": r["unit"], "set": r.get("set"),
            "cls": "crunch", "cluster": r["cluster"], "group": r.get("group"), "who": r.get("who"), "amp": lb["amp"],
            "label": {k: lb.get(k) for k in ("unit", "amp", "source", "key", "sha", "cluster", "who")},
            "session_id": ses["id"], "mode": ses["mode"], "lender": lender, "donor": slot.get("donor_unit"),
            "fresh": not former, "former_session": former.get("session"),
            "former": {k: former.get(k) for k in ("session", "tag", "page")} if former else None,
            "seen_by": {"models": list(r.get("models") or []), "lender_session": ses["session"],
                        "label_source": f"{lb.get('source')} label {lb.get('key')}", "carrier_recipe": B.CARRIER_TRUE}}


def draw_refusal(d, used_pairs, per=PER_SESSION):
    """(Pure.) Why a drawn set breaks DRAW_RULE, or None (a fault)."""
    songs = d["songs"]
    if not songs or any(s["cls"] != "crunch" for s in songs):
        return "no songs, or a song not crunch"
    for field, what in (("cluster", "DI file"), ("tag", "tag")):
        v = [s[field] for s in songs]
        if len(set(v)) != len(v):
            return f"a {what} twice"
    if len({(s["label"]["unit"], s["label"]["amp"]) for s in songs}) != len(songs):
        return "a true preset twice"
    for s in songs:
        lb = s["label"]
        if lb["cluster"] == s["cluster"] or lb["who"] == s["who"] or lb["amp"] != s["amp"]:
            return f"{s['tag']}: its true preset is from its own DI file or player, or on another amp"
        if (s["cluster"], lb["unit"], lb["amp"]) in used_pairs:
            return f"{s['tag']}: a (DI, label) pair an earlier page used"
        if not s["fresh"] and str(s["former_session"] or "").split("/")[-1] == str(s["lender"]["session"]).split("/")[-1]:
            return f"{s['tag']}: a reused DI on its former lender session"
    by = {}
    for s in songs:
        by.setdefault(s["session_id"], []).append(s)
    for sid, ss in by.items():
        if len(ss) != per:
            return f"session {sid}: {len(ss)} songs, not {per}"
        if sorted(sum(1 for s in ss if s["amp"] == a) for a in B.AMPS) != [AMPS_PER_SESSION] * len(B.AMPS):
            return f"session {sid}: amps not {AMPS_PER_SESSION} each"
    slots = [(s["session_id"], s["lender"].get("section"), s["lender"].get("start_s")) for s in songs]
    if len(set(slots)) != len(slots):
        return "a backing slot twice"
    if len(by) < MIN_SESSIONS:
        return f"{len(by)} sessions, under {MIN_SESSIONS}"
    fresh_seen = sum(1 for s in songs if s["fresh"])
    if fresh_seen < min(d.get("counts", {}).get("fresh_available", 0), len(songs)):
        return f"{fresh_seen} fresh DI files on the page, fewer than the {d['counts']['fresh_available']} available"
    return None


# --- the read (pure apart from the interval helpers) ---------------------------------------------------------------------------

HOLD_RULE = ("by the score, before the page, the BRDS rule unchanged: ln(J0 brd-dyn / J0 brd-model) on half B over the "
             "page's songs; a hold (the 90% interval wholly above zero, the mean +0.10 or beyond) goes to the user, it "
             "is not a result (BRDD-held)")
BESIDE_V1 = ("by session at 95% and clustered by session; the fresh-DI songs; the reused DIs that were P1 or P3 songs "
             "(A8); by amp; the score with its halves; the fallbacks; the move tally; the power at the count read")
BESIDE = ("by session at 95% and clustered by session; the fresh-DI songs (one GOAT player's DIs); the songs on a DI file "
          "of the 14-song cell that chose the LUFS step (the selection set: the review's amendment 4 i); the songs on any "
          "earlier page's crunch DI file (A8); the songs whose true preset an earlier page also used (amendment 4 ii); by "
          "amp; the score with its halves; the fallbacks; the move tally; the power at the count read")
PAGE_HOME_GROUND = ("10 fresh DI files (one GOAT player's) and 14 reused with a new truth and a new backing, about 12 of "
                    "them on DI files of the 14-song cell that chose the LUFS step: a selection set, read beside")


def brdd1_outcome(cards, n_first, held=False, hold=None, sessions=None, fresh=(), reused_p1=(), groups=None,
                  clusters=None, sim_draws=B.POWER_DRAWS, tally=None, flagged=(), selection=(), shared_truths=(), **_):
    """(Pure apart from the interval helpers and the power simulation.) brdd-1's coded outcome: BRDD1_TABLE on its
    deciding row (`board_dyn.brdd_outcome`, keyed by read id), with BESIDE, never deciding."""
    from learn import board_rebuild as RB
    from learn import board_rebuild2 as R2

    out = D.brdd_outcome(READ, [] if held else cards, n_first, *PAIR, held=held, sim_draws=sim_draws)
    out["home_ground"] = out.get("home_ground", "") + " " + PAGE_HOME_GROUND
    if held or not (out.get("state") or {}).get("read"):
        return out
    if flagged:
        raise SystemExit("brdd-1 flags no song (brd-rebuild's fold rule: a flagged song would count in the deciding "
                         "row): stop and audit")
    beside = {}
    if sessions:
        by = {}
        for t, sid in sessions.items():
            by.setdefault(sid, set()).add(t)
        beside["sessions_95"] = {sid: R2.pooled_row([c for c in cards if c["tag"] in tags], PAIR)
                                 for sid, tags in sorted(by.items())}
        beside["clustered_by_session"] = R2.cluster_row(cards, sessions, PAIR)
    for name, tags in (("fresh_dis", fresh), ("reused_earlier_crunch_dis", reused_p1),
                       ("selection_set_dis", selection), ("shared_truths", shared_truths)):
        sub = [c for c in cards if c["tag"] in set(tags)]
        beside[name] = B.read_rows(sub, *PAIR)["all"] if sub else None
    if groups:
        beside["groups"] = RB.group_rows(cards, groups, PAIR)
    if clusters:
        beside["clustered"] = {k: R2.cluster_row(cards, v, PAIR) for k, v in clusters.items()}
    if tally is not None:
        beside["move_tally"] = tally
    out["beside"] = beside
    n = ((out.get("rows") or {}).get("all") or {}).get("cards") or 0
    out["power_at_count"] = B.census_power({READ: n}, draws=sim_draws)[READ] if sim_draws and n >= 3 else None
    return out


# --- the declaration ------------------------------------------------------------------------------------------------------------

GATE = {
    "board_entry": "brd-dyn (crunch): October C′'s rebuilt DI (brd-rebuild's fold rules) levelled by the LUFS step only "
                   "for crunch songs (the carrier rule unchanged for clean, C4), then brd-rebuild's search from "
                   "brd-model's preset; read brdd-1 against brd-model",
    "product_change": "crunch songs get it if heard above brd-model",
    "cheapest": "the plan's P4 page sized for power (24 songs, 4 sessions of 6, at least 3), fresh songs only",
    "next": "BRDD1_TABLE (coded, keyed by brdd-1)",
    "end_to_end": "by ear, in the song, against brd-model; the score beside",
}
COUNTS = {"build": "24 x 2 = 48, and 24 x 4 = 96 for the truth controls", "separations": "24 (MPS, never beside renders)",
          "model_path": "about 24 x 6 = 144", "search": "about 24 x 263 = about 6,300",
          "board": "96 (both entries, 2 each)", "total": "about 6,650",
          "runtime": ("measured rates: the searches about 381 s a song a process on 3 processes after the first two "
                      "alone (about 8 min): about 55 min; builds, controls, model renders and card renders about 6 min "
                      "(fresh processes, about 4,300 an hour); 24 separations about 10 min: about 75 min of machine "
                      "time, then one sitting of 26 cards (about 39 min)")}
CALLS = [
    "the sessions: the stored crunch session (Forkupines) and the stored clean session in no K3 fold, then new sessions "
    "outside the stem-pairs bank in the plan's order of preference less the bank (Jeff Hirata, Nova-One, Goran Levi, "
    "North To Alaska): the plan's named option, recorded as the orchestrator's delegated call; whether set-5 sessions "
    "may be spent as backings is open (split-code hand-back)",
    "the draw takes every fresh crunch DI file (10 by the zero-render count) and reused crunch DI files of P1's 16 "
    "stored songs for the rest, never on their former session",
    "24 songs: 4 sessions of 6, as brdr-4 (the plan's 6 to 8 a session, 24 in all); at least 3 sessions or no page",
    "the labels: the plan's rule (a mild crunch label of another DI file and player, never one that DI had), without "
    "brdr-4's extra truth-label exclusions, which leave at most 13 songs a distinct true preset (all 10 fresh DI files "
    "are one GOAT player's and share 6 labels); recorded as the orchestrator's delegated call (the plan's named option)",
    "the second letter is brd-model, the crunch slot's best when the page is built: `page` refuses otherwise (A7)",
    "A8 for these nets: brd-rebuild's leak rows (board_rebuild3.leak_row) choose a clean C′ fold per song; the dynfit "
    "nets are not used",
]


KEY_AMEND = KEY + "_amend"                  # the code review's amendments (2026-12-06), before any brdd-1 step
GATE_V1 = dict(GATE)
GATE = {**GATE, "cheapest": ("the plan's P4 page sized for power (24 songs, 4 sessions of 6, at least 3), fresh pages: "
                             "10 fresh DI files and 14 reused with a new truth and a new backing, about 12 of them on "
                             "the 14-song cell's DI files")}
CALLS_V1 = list(CALLS)
CALLS = ["the sessions: the stored crunch session (Forkupines) and the stored clean session in no K3 fold, then new "
         "sessions outside the stem-pairs bank in the plan's order of preference less the bank (Jeff Hirata, Nova-One, "
         "Goran Levi, North To Alaska): the plan's named option, the orchestrator's delegated call; set-5 sessions as "
         "backings (Nova-One's backing only is a new spend): the orchestrator's delegated data-set call, written into "
         f"{KEY_GO}'s decision before any render (not covered by the user's brda-1 yes)"] + CALLS_V1[1:]
REVIEW = {
    "verdict": "PASS WITH AMENDMENTS (2026-12-06), six binding",
    "1": "the draw runs on the declaration and the 14-song cell, not on the go (do_draw's gate)",
    "2": "the hold's refusal looks up the read's table by read id, then by pair (board_rebuild2_run.page_refusal; "
         "earlier pages' text byte-equal)",
    "3": "brdr-4's fold-2 guard at the draw (board_rebuild4.fold2_refusal) and a flagged-song refusal in brdd1_outcome",
    "4": "the selection-set row and the shared-truth row beside (BESIDE); the wording of 'fresh' corrected "
         "(PAGE_HOME_GROUND, GATE's cheapest)",
    "5": "the run brief: every PID recorded, kill only those, no_bg_nice, caffeinate, at most 3 render processes, no "
         "separation beside renders; the set-5 call in the go key",
    "6": "a test that no other page adapter supplies carrier_checks",
    "deciding_row": "the all row, as declared (the orchestrator's call; the user is told about the reused DIs)",
}


def declaration(v1=False):
    """The code-built declaration. v1: `phase_board_dyn_page` as declared (the ledger holds it); otherwise the amended
    one `phase_board_dyn_page_amend` holds (the code review's amendments), which the page's plan step compares."""
    later = list(KEYS[1:]) + ([] if v1 else [KEY_AMEND])
    d = {"keys": {"this": KEY if v1 else KEY_AMEND, "declared_for_later": later, "read_from": B.BOARD_REF},
         "after": D.KEY_CPRIME14_OUT,
         "names": {"read": READ, "entry": ENTRY, "pair": list(PAIR), "recipe": RECIPE, "levelling": LEVELLING,
                   "root": f"<data>/{D.DATA_DIR}/{ROOT_PART}", "grepped_free": list(NAMES_GREPPED),
                   "code": ["learn/board_dyn_page.py", "learn/board_dyn_page_run.py",
                            "learn/board_rebuild4_run.py and learn/board_rebuild3_run.py (sessions, build, separate, "
                            "model, preview, through the page adapter)", "learn/board_rebuild2_run.py (the shared "
                            "steps; one default-preserving hook: a page may supply its carrier check)"]},
         "gate": GATE_V1 if v1 else GATE, "seed": DRAW_SEED,
         "songs": {"sessions": SESSIONS, "min_sessions": MIN_SESSIONS, "per_session": PER_SESSION, "songs": SONGS},
         "session_plan": SESSION_PLAN, "session_rule": BK.SESSION_RULE, "bank": list(BANK_SESSIONS), "draw": DRAW_RULE,
         "entry": ("brd-rebuild's run unchanged (X-LANCE stem, C′ by the fold rules, the aligned J0 search from "
                   "brd-model's preset on brd-model's amp, 200/16/48) with the carrier's levelling LEVELLING; a song "
                   "whose carrier fails keeps brd-model's preset, plays on one letter and is counted"),
         "read": {"page": "two letters, blind, the songs once and 2 repeats, the letters balanced within session",
                  "deciding": "all two-letter songs at 90% (delete-one-song), BRDD1_TABLE keyed by brdd-1",
                  "hold": HOLD_RULE, "beside": BESIDE_V1 if v1 else BESIDE,
                  "home_ground": D.HOME_GROUND_NOTE if v1 else D.HOME_GROUND_NOTE + " " + PAGE_HOME_GROUND},
         "order": ("zero-render steps (sessions, scope, scope-answers, draw, models, preview, preview-gate) may run on "
                   "their seals; every render step (build, separate, model, search, render, page) refuses until "
                   f"origin/board holds {KEY_GO}, the orchestrator's go after the code review"),
         "counts": COUNTS, "calls": CALLS_V1 if v1 else CALLS, "schemas": SCHEMAS}
    if not v1:
        d["review"] = REVIEW
    return json.loads(json.dumps(d, ensure_ascii=False))
