"""brd-rebuild's fourth page (brdr-4, T-A of the next tracks): clean songs on backing sessions the product's net (C′
fold 2) never saw; the pure core and the declaration of the code (ledger `board` `phase_board_rebuild_page4`, U0's
declaration, and `phase_board_rebuild_page4_code`, this unit's; the next-tracks plan, T-A, and its review's amendments
1, 8, 10 and 11).

- **Songs.** 24 clean songs: 4 backing sessions of 6 (the page runs on the sessions that pass, and says so). One DI file
  a song from the clean DI files the earlier pages used (the board's, the screen's and brdr-3's), each at the unit it
  was drawn at, balanced inside each session over the DI's former lender session; the true preset a stored clean label
  of another DI file and player (`board.label_fits`), never a label that DI file had before (no (DI, label) pair
  repeats an earlier page's), no label twice, the amps 2/2/2 a session. Overlap with earlier pages' true presets is
  counted, not excluded.
- **Sessions.** `learn/board_backing.py`'s session rule; the stored session (the main crunch lender session's sections
  no page has used, each through a donor unit's stored build) and new sessions (a multitrack D_CC never held, its six
  windows, the DI's former unit as the donor of the mix's draw, layout and mastering). One scope card a new session.
- **Fold 2 for every song** (`board_rebuild3.leak_row` must give fold 2 clean: a fault otherwise).
- **Entry and read.** brd-rebuild unchanged; two letters, blind, 24 first hearings and 2 repeats, the letters balanced
  within session; the deciding row all two-letter songs at 90%; the hold rule unchanged. Beside: by session at 95%,
  clustered by session, by amp, by the DI's former session, the five-page pooled clean row, the score with its halves,
  fallbacks, the true-preset overlap and the move tally (amendment 11). BRDR-above prints each session's share and the
  board line names any session not above (amendment 10).
- **Order (amendment 8).** Code and builds may proceed; the separations, searches and the sitting wait for the
  orchestrator's written answer to the gate's question 3 with C1's count in hand (`phase_board_rebuild_page4_go`).

No numpy at import. Tested in tests/test_board_rebuild4.py; the run is `learn/board_rebuild4_run.py`.
"""

from __future__ import annotations

import json
import pathlib
import random

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_backing as BK  # noqa: E402  (stdlib at import)
from learn import board_rebuild as RB  # noqa: E402
from learn import board_rebuild2 as R2  # noqa: E402
from learn import board_search as S  # noqa: E402

READ4 = B.READ_REBUILD4
KEY4 = B.KEY_REBUILD4                     # U0's declaration (not this code's)
KEY4_CODE = KEY4 + "_code"                # this unit's declaration: the page's `declaration()`
KEY4_SESSIONS = KEY4 + "_sessions"        # sessions.json with the scope page's verdicts, before the draw
KEY4_DRAW = KEY4 + "_draw"
KEY4_MODELS = KEY4 + "_models"
KEY4_PREVIEW = KEY4 + "_preview"
KEY4_PLAN = KEY4 + "_plan"
KEY4_STOP = KEY4 + "_stop"                # new in A2 (the shared steps' stop record)
KEY4_ENTRY = KEY4 + "_entry"
KEY4_GO = KEY4 + "_go"                    # new in A2: amendment 8's written gate answer before any separation
KEY4_READ = B.READ_KEY_PREFIX + READ4
KEY4_READ_OUT = KEY4_READ + "_outcome"
KEYS4 = (KEY4_CODE, KEY4_SESSIONS, KEY4_DRAW, KEY4_GO, KEY4_MODELS, KEY4_PREVIEW, KEY4_PLAN, KEY4_STOP, KEY4_ENTRY,
         KEY4_READ, KEY4_READ_OUT)
ROOT_DIR = "board-clean4"
REBUILD_DIR = "rebuild"
DRAW_SEED = B.BOARD_SEED + 9              # the board family: +3 to +6 and +8 taken
SESSIONS, PER_SESSION = 4, 6
SONGS4 = SESSIONS * PER_SESSION
AMPS_PER_SESSION = 2                      # 2/2/2 over the three amps
DRAW_TRIES = 2000
SCHEMAS4 = {**{k: v.replace("board-rebuild-", "board-rebuild4-") for k, v in RB.SCHEMAS.items()},
            "draw": "board-rebuild4-draw-1", "models": "board-rebuild4-models-1",
            "preview_record": "board-rebuild4-preview-record-1", "preview": "board-rebuild4-preview-1",
            "sessions": "board-rebuild4-sessions-1"}
EARLIER_PAGES = ("board", "screen", "brdr-3")    # the draws whose clean DI files and (DI, label) pairs brdr-4 reuses


def root4(data=None):
    return (pathlib.Path(data).expanduser() if data else B.DATA) / ROOT_DIR


def work_root(data=None):
    return root4(data) / REBUILD_DIR


# --- the draw (pure apart from `random`) -------------------------------------------------------------------------------------

DRAW_RULE4 = {
    "dis": "every clean DI file an earlier page drew (the board's, the screen's, brdr-3's), at the unit it was drawn at, "
           "eligible by the board's pool (board.draw_pool) and fold-2 clean on the DI (board_rebuild3.leak_row); one "
           "song a DI file",
    "sessions": f"{SESSIONS} sessions of {PER_SESSION} songs (the sealed sessions.json: the rule and the scope page's "
                "Keep); inside each session the DI files balanced over their former lender session: a round over the "
                "former sessions in a seeded order, each session's round starting at the next former session",
    "labels": "a stored clean label of another DI file and player (board.label_fits), kept by the board's truth-label "
              "exclusions (board_screen.truth_labels), never a label the DI file had on an earlier page, no label "
              f"twice; amps {AMPS_PER_SESSION}/{AMPS_PER_SESSION}/{AMPS_PER_SESSION} a session; retried while a "
              "song has no label",
    "backing": "a stored session's slot: a section no page has used, through a donor unit's stored build (its lend has "
               "no drawn vocals and is not metal; one section a song); a new session's slot: one of its six windows",
    "fold": "fold 2 for every song: board_rebuild3.leak_row on the drawn song must list fold 2 (a fault otherwise)",
    "overlap": "the true presets an earlier page also used are counted (true_preset_overlap), not excluded",
}


def _label_key(lb):
    return (lb["unit"], lb["amp"])


def balanced_order(dis, rng):
    """(Pure apart from `rng`.) The DI rows in the draw's order: grouped by former lender session (each group shuffled),
    then taken in rounds over the groups. -> [rows]."""
    groups = {}
    for d in dis:
        groups.setdefault(d["former"]["session"], []).append(d)
    keys = sorted(groups)
    rng.shuffle(keys)
    for k in keys:
        rng.shuffle(groups[k])
    out = []
    while any(groups.values()):
        for k in keys:
            if groups[k]:
                out.append(groups[k].pop(0))
    return out


def draw4(dis, sessions, used_pairs, earlier_labels=(), seed=DRAW_SEED, tries=DRAW_TRIES, per=PER_SESSION):
    """(Pure apart from `random`.) brdr-4's draw (DRAW_RULE4). dis: [{"unit", "cluster", "set", "group", "who",
    "former": {"session", ...}, "fit": [labels]}]; sessions: [{"id", "mode", "band", "session", "slots": [slot] (at
    least `per`)}]; used_pairs: {(DI file, label unit, label amp)} of the earlier pages; earlier_labels: {(label unit,
    amp)} the earlier pages' true presets (counted). -> {"songs", "attempts", "spread", ...}; refuses after `tries`."""
    rng = random.Random(seed)
    need = per * len(sessions)
    if len(dis) < need:
        raise SystemExit(f"{len(dis)} DI files for {need} songs")
    for attempt in range(1, tries + 1):
        order = balanced_order(dis, rng)
        songs, used, ok = [], set(), True
        for j, ses in enumerate(sessions):
            mine = order[j::len(sessions)][:per]          # each session a round-robin share of the balanced order
            amps = {a: 0 for a in B.AMPS}
            slots = list(ses["slots"][:per])
            for d, slot in zip(mine, slots):
                fit = [lb for lb in d["fit"] if _label_key(lb) not in used
                       and (d["cluster"], lb["unit"], lb["amp"]) not in used_pairs
                       and amps[lb["amp"]] < AMPS_PER_SESSION]
                if not fit:
                    ok = False
                    break
                rng.shuffle(fit)
                lb = min(fit, key=lambda x: amps[x["amp"]])
                used.add(_label_key(lb))
                amps[lb["amp"]] += 1
                songs.append(song_row(d, lb, ses, slot, seed))
            if not ok or len(mine) < per:
                ok = False
                break
        if ok:
            break
    else:
        raise SystemExit(f"brdr-4's draw: none in {tries} attempts ({len(dis)} DI files, {len(sessions)} sessions)")
    songs = sorted(songs, key=lambda s: s["tag"])
    return {"songs": songs, "attempts": attempt, "seed": seed, "rule": DRAW_RULE4,
            "spread": {"sessions": {s["id"]: sum(1 for x in songs if x["session_id"] == s["id"]) for s in sessions},
                       "amps": {f"{x['session_id']}|{a}": sum(1 for y in songs if y["session_id"] == x["session_id"]
                                                               and y["amp"] == a) for x in songs for a in B.AMPS},
                       "former": {f"{x['session_id']}|{x['former_session']}": sum(
                           1 for y in songs if y["session_id"] == x["session_id"]
                           and y["former_session"] == x["former_session"]) for x in songs}},
            "true_preset_overlap": sum(1 for x in songs if (x["label"]["unit"], x["label"]["amp"]) in
                                       set(earlier_labels))}


def song_row(d, lb, ses, slot, seed=DRAW_SEED):
    """(Pure.) One drawn song's row: the DI's unit, its true preset, its backing (the session and the slot)."""
    lender = {"session": ses["session"], "band": ses.get("band"), "section": slot.get("section"),
              "example": slot.get("example"), "start_s": slot.get("start_s")}
    return {"tag": B.tag(f"{d['unit']}|{ses['id']}", seed), "role": READ4, "unit": d["unit"], "set": d.get("set"),
            "cls": "clean", "cluster": d["cluster"], "group": d.get("group"), "who": d.get("who"), "amp": lb["amp"],
            "label": {k: lb.get(k) for k in ("unit", "amp", "source", "key", "sha", "cluster", "who")},
            "session_id": ses["id"], "mode": ses["mode"], "lender": lender,
            "donor": slot.get("donor_unit"), "former_session": d["former"]["session"],
            "former": {k: d["former"].get(k) for k in ("session", "tag", "page")},
            "seen_by": {"models": list(d.get("models") or []), "lender_session": ses["session"],
                        "label_source": f"{lb.get('source')} label {lb.get('key')}", "carrier_recipe": B.CARRIER_TRUE}}


def draw4_refusal(d, used_pairs, per=PER_SESSION):
    """(Pure.) Why a drawn set breaks DRAW_RULE4, or None (a fault): clean only, distinct DI files, tags and true
    presets; no (DI, label) pair of an earlier page; each true preset from another DI file and player on the song's amp;
    each session `per` songs with its amps 2/2/2; distinct backing slots."""
    songs = d["songs"]
    if not songs or any(s["cls"] != "clean" for s in songs):
        return "no songs, or a song not clean"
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
    return None


def fold2_refusal(songs, k3):
    """(Pure.) Why a drawn song is not fold-2 clean (`board_rebuild3.leak_row`), or None (amendment 9 b's rule)."""
    from learn import board_rebuild3 as R3

    bad = [s["tag"] for s in songs if 2 not in R3.leak_row(s, k3)["folds_clean_di_and_session"]]
    return f"not fold-2 clean: {bad}" if bad else None


# --- the read (pure apart from the interval helpers) ---------------------------------------------------------------------------

NEXT4 = {
    "BRDR-held": "the effect size by the score goes to the user; no page unless asked. The clean claim stays one session",
    "BRDR-void": "finish the page",
    "BRDR-above": "the clean win holds off S5 on the product's net on the sessions it is heard above on (amendment 10: "
                  "each session's share and its row are printed, and the board line names any session not above); "
                  "clean routing goes to the user as a scope call, with brda-1's clean row beside if read; then T5",
    "BRDR-unknown": "share, interval, closeness gap, power at the upper end. Board line: clean heard above on one "
                    "session, not known on others. No routing from built songs; brda-1's clean row is the next evidence",
    "BRDR-below": "board line: clean not settled; brd-model is the product's answer. brda-1's clean row decides; if that "
                  "is not above either, the DI branch is parked and option 2 is next",
}
HOLD_RULE4 = ("by the score, before the page, the BRDS rule unchanged: ln(J0 brd-rebuild / J0 brd-model) on half B over "
              "the page's songs; a hold (the 90% interval wholly above zero, the mean +0.10 or beyond) goes to the "
              "user, it is not a result")
POOLED_RULE4 = ("beside, never deciding: brd-rebuild over brd-model on the clean songs of all five pages (brdr-1's "
                "deciding, brdr-2's, brdt-1's beside pair, brdr-3's and brdr-4's), one song one cluster, 95%; the "
                "earlier pages rendered on the original path (carried to Morgan Amps Suite X by phase_board_x_carry), "
                "brdr-4 on X: printed by path (amendment 1 d)")


def session_lines(rows, code):
    """(Pure.) Amendment 10's board line from the per-session rows ({session: row at 95%})."""
    above = sorted(s for s, r in rows.items() if r and r.get("reading") == B.HEARD_ABOVE)
    not_above = sorted(s for s in rows if s not in above)
    line = f"heard above over {len(above)} of {len(rows)} sessions"
    if not_above:
        line += f"; not above: {', '.join(not_above)}"
    return {"above": above, "not_above": not_above, "line": line,
            "claim": "holds off S5 on the sessions it is heard above on only" if code == "BRDR-above" else None}


def brdr4_outcome(cards, n_first, held=False, hold=None, cards1=None, clusters=None, groups=None, offsets=None,
                  sim_draws=B.POWER_DRAWS, sessions=None, label_overlap=None, flagged=(), tally=None):
    """(Pure apart from the interval helpers and the power simulation.) brdr-4's coded outcome: `board_search.
    held_outcome` on BRDR_TABLE over its cards (the deciding row: every two-letter song); its next text (NEXT4) and,
    beside, never deciding: each session's row at 95% and amendment 10's board line, the clustered rows, the groups by
    ear, the five-page pooled clean row at 95% (`cards1`: the earlier pages' clean cards), the true-preset overlap, the
    move tally, the power at the count read and the home-ground note. sessions: {tag: session id}."""
    out = S.held_outcome(B.BRDR4_TABLE, RB.REBUILD_PAIR, [] if held else cards, n_first, held, hold, sim_draws)
    out["home_ground"] = RB.home_ground_note(offsets)
    out["next"] = NEXT4.get(out["code"])
    if held or not out["state"].get("read"):
        return out
    if flagged:
        raise SystemExit("brdr-4 flags no song (fold 2 for every song): stop and audit")
    beside = {}
    if sessions:
        by = {}
        for t, sid in sessions.items():
            by.setdefault(sid, set()).add(t)
        rows = {sid: R2.pooled_row([c for c in cards if c["tag"] in tags]) for sid, tags in sorted(by.items())}
        beside["sessions_95"] = rows
        beside["session_line"] = session_lines(rows, out["code"])
    if clusters:
        beside["clustered"] = {name: R2.cluster_row(cards, key) for name, key in clusters.items()}
    if groups:
        beside["groups"] = RB.group_rows(cards, groups)
    if cards1 is not None:
        p = R2.pooled_row(list(cards1) + list(cards))
        beside["pooled_clean"] = None if p is None else {**p, "label": "pooled clean, five pages (by path: the four "
                                                                        "earlier on the original, carried; brdr-4 on X)"}
        beside["pooled_rule"] = POOLED_RULE4
    if label_overlap is not None:
        beside["true_presets_shared_with_earlier_pages"] = label_overlap
    if tally is not None:
        beside["move_tally"] = tally
    out["beside"] = beside
    n = (out.get("rows") or {}).get("all", {}).get("cards") or 0
    out["power_at_count"] = B.census_power({"brdr-4": n}, draws=sim_draws)["brdr-4"] if sim_draws and n >= 3 else None
    return out


# --- the declaration ------------------------------------------------------------------------------------------------------------

GATE4 = {
    "board_entry": "brd-rebuild, read brdr-4 (it confirms an existing entry: a drift signal, named)",
    "product_change": "on a pass, clean songs route to rebuild-then-search (fold 2); the scope is the user's call",
    "cheapest": "24 clean songs on backing sessions the product's net never saw; about 6.7k renders, 24 separations, "
                "one sitting of 26 cards; the code and the builds go ahead, the separations, searches and sitting wait "
                "for the orchestrator's written answer with C1's count in hand (amendment 8, phase_board_rebuild_page4_go)",
    "next": "BRDR_TABLE (by its pair) with brdr-4's own next text (NEXT4) and amendment 10's session split",
    "end_to_end": "by ear, in the song, against brd-model; the score beside",
}
OPEN4 = ("BRDR_TABLE's BRDR-unknown cell names brd-model as the best after, so board.current_bests returns built clean "
         "to brd-model on a brdr-4 BRDR-unknown, while the plan's brdr-4 text keeps brd-rebuild's one-session claim; "
         "U0's tests pin brdr-4 to BRDR_TABLE by its pair. Not changed here: the orchestrator's call (a brdr-4 table "
         "keyed by read id would change U0's two pinned assertions)")


KEY4_TABLE = KEY4 + "_table"             # OPEN4 resolved: brdr-4's own table (board.BRDR4_TABLE), keyed by read id


def table_note4():
    """`phase_board_rebuild_page4_table`'s code-built part: the orchestrator's decision on OPEN4 (option b) and the
    table it gives (the ledger holds it; a test holds them equal)."""
    return json.loads(json.dumps({
        "declared": "2026-12-06, before any brdr-4 step: zero renders",
        "decision": "the orchestrator (option b, its call of 2026-12-05, implemented 2026-12-06): brdr-4 gets its own "
                    "table keyed by its read id; a brdr-4 BRDR-unknown keeps brd-rebuild's one-session clean claim (no "
                    "demotion to brd-model); only BRDR-below returns built clean to brd-model (amendment 7)",
        "resolves": f"{KEY4_CODE}'s 'open' (OPEN4) and U0's 'open' note in {KEY4}; it supersedes {KEY4_CODE}'s "
                    "'next: BRDR_TABLE (by its pair)'",
        "table": {"name": "BRDR4_TABLE", "keyed_by": READ4, "order": [c["code"] for c in B.BRDR4_TABLE],
                  "cells": {c["code"]: {k: c[k] for k in ("match", "when", "then", "best")} for c in B.BRDR4_TABLE},
                  "guard": "brdr4_table_problems over 7 states (the hold; read? by reading, no real card)"},
        "precondition": "brdr-4 runs only after brdr-3's sealed BRDR-above (Page4.prior_refusal), so built clean's best "
                        "is brd-rebuild when brdr-4 is read",
        "tests_changed": ["tests/test_board.py: READ_ID_TABLES is (brda-1, brdr-4)",
                          "tests/test_board.py: table_of_read(brdr-4) is BRDR4_TABLE"],
        "unchanged": "BRDR_TABLE and every earlier read's coding (brdr-1, brdr-2, brdr-3 by their pair)",
    }, ensure_ascii=False))


def declaration4():
    """`phase_board_rebuild_page4_code`'s code-built part (the ledger holds it; a test holds them equal)."""
    d = {"declared": "2026-12-06 (A2: code and tests only; nothing drawn, built, separated, searched, rendered or heard); "
                     "zero renders",
         "after": KEY4, "keys": {"this": KEY4_CODE, "declared_for_later": list(KEYS4[1:]), "read_from": B.BOARD_REF,
                                 "new_in_a2": [KEY4_CODE, KEY4_GO, KEY4_STOP]},
         "names": {"read": READ4, "entries": list(RB.REBUILD_PAIR), "recipe": RB.RECIPE, "root": f"<data>/{ROOT_DIR}",
                   "folder": f"<data>/{ROOT_DIR}/{REBUILD_DIR}", "page_root": "<board root>/reads/" + READ4,
                   "code": ["learn/board_backing.py", "learn/board_rebuild4.py", "learn/board_rebuild4_run.py",
                            "learn/board_rebuild3_run.py (page 3's steps, through the page adapter)",
                            "learn/board_rebuild2_run.py (the shared steps)"]},
         "gate": GATE4, "seed": {"draw": DRAW_SEED},
         "songs": {"sessions": SESSIONS, "per_session": PER_SESSION, "songs": SONGS4, "earlier_pages": list(EARLIER_PAGES),
                   "runs_on_what_passes": "if fewer sessions pass, the page runs on those and says so"},
         "draw": DRAW_RULE4, "sessions": BK.SESSION_RULE,
         "mix": {"stored": "a donor unit's stored ladder build (board_build.ladder_parts, its ladder check) on a section "
                           "of the main crunch lender session no page has used",
                 "new_session": "board_backing.new_session_parts: the backing tracks at the window, the gains at "
                                "exposure -3 by preset_ladder.ladder_gains with the DI's former unit's lender draw, "
                                "its layout and mastering (the review's non-binding note, taken); the mix code rebuilds "
                                "stored builds sha256 for sha256 (board_backing.recipe_check, `backing-check`)",
                 "song": "board_backing.build_song: the truth through the DI (2 renders), the song by the assembling "
                         "path, place_mix replaying its mid exactly (the first check); guitar-to-rest recorded"},
         "entry": "brd-rebuild unchanged: X-LANCE stem, C′ fold 2 for every song, the aligned J0 search from brd-model's "
                  "preset on brd-model's amp, 200/16/48; a song whose carrier fails falls back, plays on one letter "
                  "and is counted",
         "read": {"page": "two letters, blind, the songs as first hearings and 2 repeats, the letters balanced within "
                          "session (board_page.build_read_page_n's strata)",
                  "deciding_row": "all two-letter songs at 90% (delete-one-song), BRDR_TABLE", "hold": HOLD_RULE4,
                  "beside": ["by session at 95%", "clustered by session", "by amp", "by the DI's former session",
                             POOLED_RULE4, "the score with its halves", "fallbacks", "the true-preset overlap",
                             "the move tally (amendment 11)", "the power at the count read"],
                  "next": NEXT4},
         "order": "amendment 8: the code and the builds go ahead; separate, model, search and the page refuse until "
                  f"origin/board holds {KEY4_GO} (the orchestrator's written answer to the gate's question 3 with C1's "
                  "count in hand)",
         "render_path": B.RENDER_PATH_RULE["field"],
         "counts": {"build": "24 x 2 = 48, and 24 x 4 = 96 for the truth controls", "separations": 24,
                    "model_path": "about 24 x 6 = 144", "search": "about 24 x 265 = about 6,400",
                    "board": "96 (both entries, 2 each)", "total": "about 6,700 to 6,800"},
         "open": OPEN4, "schemas": SCHEMAS4}
    return json.loads(json.dumps(d, ensure_ascii=False))
