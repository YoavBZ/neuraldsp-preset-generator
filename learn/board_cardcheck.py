"""The card check cardcheck-1: is a real-song card through a C′ rebuilt DI fair to brd-rebuild? The pure core and the
declaration (Phase 1 of the real-song plan, handover plans/real-song-plan.md with its review's binding amendments A1 to
A9; `docs/board-plan.md`, section "Real-song step: cardcheck-1"; ledger `board` `phase_board_cardcheck`).

brd-rebuild chose each preset by rendering through a C′ DI rebuilt from the song's X-LANCE stem and matching that stem.
A real-song card plays a preset through the same C′ DI in "Song minus stem" (`board.render_real_song`'s card with the
carrier changed), so it plays the very audio the search optimised (`board.REAL_CONFOUNDS` item 5). Before any real read
of this entry counts, the card is checked by ear on built songs whose answer is known:

- **Part 1, real cards (Keep/Drop, the scope layout).** One card a real song: the Song and one Version, brd-model's
  sealed preset through the C′ fold-2 carrier in "Song minus stem". The 5 real songs of board version 2, and Autumn Leaves
  twice (X-LANCE-backed, recipe cprime-xlance, and Moises-backed, recipe cprime-moises), not yet scoped. The answers
  `KEEP_ANSWERS`.
- **Part 2, the known-truth check (the read layout, two letters, blind).** Built songs carded the real way: the X-LANCE
  stem, the backing the Song less the stem, brd-rebuild's own C′ carrier (A9: the carrier and stem the search used, by
  sha256), brd-rebuild against brd-model. The songs: `SELECTION_RULE` (A1) on the sealed hearings of brdr-1, brdr-2,
  brdr-3 and brdt-1 and the sealed half-B scores of brdr-1, brdr-2 and brdr-3. Rows (`card_rows`, A2): agreement,
  the truth-model side a_m, the truth-rebuild side a_r, the lean (the share for brd-rebuild), each with the 90%
  delete-one-song jackknife interval against 0.5, by class and by fold beside.
- **The score screen first** (`screen_prediction`, A6): zero listening; it predicts a_m, a_r, the agreement and the lean
  by the score before the sitting. The ear decides.

    $MAIN -m learn.board_cardcheck table     # BRDK_TABLE and its guard (zero renders)
    $MAIN -m learn.board_cardcheck declare   # phase_board_cardcheck's code-built part, as JSON

Nothing here renders or reads a file. No numpy or torch at import. Tested in tests/test_board_cardcheck.py; the run is
`learn/board_cardcheck_run.py`, the pages and the read `learn/board_cardcheck_page.py`.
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
from learn import board_rebuild as RB  # noqa: E402  (stdlib at import)

# --- names, keys, folders ---------------------------------------------------------------------------------------------------

READ = "cardcheck-1"
REBUILD, MODEL = B.REBUILD, B.MODEL
PAIR = (REBUILD, MODEL)                  # the page's two entries, brd-rebuild first (the lean is its share)
KEY = "phase_board_cardcheck"            # this declaration
KEY_SONGS = KEY + "_songs"               # songs.json's sha256, before any card is staged
KEY_SCREEN = KEY + "_screen"             # screen.json's sha256 (the score's prediction, the carrier record), before pages
KEY_READ = B.READ_KEY_PREFIX + READ      # both pages' keys (sha256: the known-truth page; keep_sha256: the real cards)
KEY_READ_OUT = KEY_READ + "_outcome"
KEYS = (KEY, KEY_SONGS, KEY_SCREEN, KEY_READ, KEY_READ_OUT)
WORK_DIR = "cardcheck"                   # under the board root: songs.json, rebuild-real/, cardsets.json, screen.json, ...
CARDSETS_DIR = "cardsets"                # under the board root: one root a card set, the board's layout (songs/, entries/)
KEEP_DIR = "keep"                        # under reads/cardcheck-1/: the real cards' page and key
SCHEMAS = {"songs": "board-cardcheck-songs-1", "rebuild": "board-cardcheck-rebuild-1",
           "cardsets": "board-cardcheck-cardsets-1", "place": "board-cardcheck-place-1",
           "screen": "board-cardcheck-screen-1", "render": "board-cardcheck-render-1",
           "keep_key": "board-cardcheck-keep-key-1", "read": "board-cardcheck-read-1"}

RECIPE_XLANCE = RB.RECIPE                # cprime-xlance: C′ on the song's X-LANCE stem (brd-rebuild's own recipe)
RECIPE_MOISES = "cprime-moises"          # C′ on the user's Moises lead-guitar stem (Autumn Leaves' staged files)
RECIPES = (RECIPE_XLANCE, RECIPE_MOISES)
OWN, OTHER, MOISES = "own", "other", "moises"
CARDSETS = {OWN: RECIPE_XLANCE,                     # brd-rebuild's own carrier (built) and fold 2 (real)
            OTHER: RECIPE_XLANCE + "-otherfold",    # the screen only: the fold brd-rebuild did not use (built songs)
            MOISES: RECIPE_MOISES}                  # Autumn Leaves' Moises-backed card
REAL_FOLD = 2                            # every real card: fold 2 (the net the product would ship; Phase 2's)


def work_root(data=None):
    return B.board_root(data) / WORK_DIR


def cardset_root(which, data=None):
    """A card set's root, in the board's layout: songs/<tag>/{ref,stem,backing,carrier}.npy and place.json;
    entries/<name>/clips/<tag>.npy (and -alone.npy, <tag>.json)."""
    if which not in CARDSETS:
        raise SystemExit(f"{which!r} is not a card set ({sorted(CARDSETS)})")
    return B.board_root(data) / CARDSETS_DIR / CARDSETS[which]


# --- the sources (sealed; read, never written) ---------------------------------------------------------------------------------

SOURCE_READS = ("brdr-1", "brdr-2", "brdr-3", "brdt-1")      # every hearing of brd-rebuild against brd-model
HOLD_READS = ("brdr-1", "brdr-2", "brdr-3")                  # each hold.json's per-song ln_B (brd-rebuild over brd-model)
ROOTS = {"board": "board", "screen": "board-screen", "clean3": "board-clean3"}   # under the data root
READ_ROOTS = {"brdr-1": {None: "board"}, "brdr-2": {"board": "board", "screen": "screen"},
              "brdr-3": {"screen": "clean3"}, "brdt-1": {"board": "board", "screen": "screen"}}
NOT_YET_SCOPED = {"e387c6e0ae1e": {"title": "Autumn Leaves", "candidate": "c1"}}   # real.json's song, off version 2


def root_label(rid, key, tag):
    """(Pure.) The root that holds a sealed read's song: brdr-1's songs are the board's; the others' key names the root
    per song (`roots`: "board" or "screen"; brdr-3's "screen" is its own root, board-clean3); a song the key's roots
    leave out is the board's (the page builders' default, brdr-2's spares)."""
    m = READ_ROOTS[rid]
    if None in m:
        return m[None]
    w = (key.get("roots") or {}).get(tag, "board")
    if w not in m:
        raise SystemExit(f"{rid}: {tag}'s root {w!r} is not one of {sorted(map(str, m))}")
    return m[w]


# --- the selection rule (A1) -------------------------------------------------------------------------------------------------

SELECTION_RULE = {
    "hearings": "every card of brdr-1, brdr-2, brdr-3 and brdt-1 that holds brd-rebuild and brd-model on two letters "
                "(first hearings, re-hearings and repeats), unblinded from the sealed key and answers; an unanswered or "
                "can't-judge card is no hearing (counted); a shared letter is no hearing",
    "known_truth": "a song is known truth only if every hearing picked the same entry with no tie and the sealed half-B "
                   "score (hold.json's ln_B, J0 brd-rebuild over brd-model against the true guitar) agrees in sign: "
                   "truth-model (every hearing brd-model, ln_B > 0) or truth-rebuild (every hearing brd-rebuild, ln_B < 0)",
    "take": "every eligible truth-model song",
    "pair": "each truth-model song paired with a truth-rebuild song of the same class nearest in |ln_B|, without "
            "replacement: repeatedly the nearest such pair over all classes (ties: the smaller difference, then the "
            "tags); where a class runs out, the nearest of the other class; the residual class imbalance recorded. No "
            "'largest gaps first'",
    "page": "the selected songs as first hearings, and 2 repeats (one clean, one crunch: the board's page order); the "
            "letters balanced within class and side",
    "screen": "every eligible known-truth song (both sides, paired or not) is scored by the screen",
}


def hearing_prefs(key, answers, first=REBUILD, second=MODEL):
    """(Pure apart from the unblinding.) A sealed page's hearings of `first` over `second`: [(tag, item id, pref)] with
    pref 1.0 (first), 0.0 (second) or 0.5 (a tie), over every card holding both on two letters, repeats included;
    -> (hearings, {"no_answer": n, "same_letter": n})."""
    from learn import ladder_ear as LE

    out, skipped = [], {"no_answer": 0, "same_letter": 0}
    for it in key["items"]:
        names = {n for g in it["letters"].values() for n in g}
        if first not in names or second not in names:
            continue
        item = {**it, "letters": {k: tuple(v) for k, v in it["letters"].items()}}
        if LE.same_letter(item, first, second):
            skipped["same_letter"] += 1
            continue
        h = LE.unblind(item, answers.get(it["id"]))
        if h is None:
            skipped["no_answer"] += 1
            continue
        out.append((it["tag"], it["id"], LE.pref(h, first, second)))
    return out, skipped


def truth_of(prefs, ln_b):
    """(Pure.) A song's side by SELECTION_RULE: prefs, its hearings (1.0 brd-rebuild, 0.0 brd-model, 0.5 tie); ln_b, its
    half-B ln(J0 brd-rebuild / J0 brd-model). -> ("model" | "rebuild" | None, why or None)."""
    if not prefs:
        return None, "never heard on two letters"
    if any(p == 0.5 for p in prefs):
        return None, "a tie"
    if len(set(prefs)) > 1:
        return None, "the hearings disagree"
    if ln_b is None:
        return None, "no half-B score"
    if prefs[0] == 0.0 and ln_b > 0:
        return "model", None
    if prefs[0] == 1.0 and ln_b < 0:
        return "rebuild", None
    return None, "the score disagrees in sign"


def pair_sides(tm, tr):
    """(Pure.) A1's pairs. tm, tr: {tag: {"cls", "gap"}} (gap |ln_B|), the truth-model and truth-rebuild songs. Every
    truth-model song is taken; the nearest same-class pairs first, over all classes, then across classes for what is
    left. -> {"pairs": [...], "unpaired_model": [tags], "cross_class": n, "imbalance": {...}}."""
    left_m, left_r = dict(tm), dict(tr)
    pairs = []

    def take(same):
        while True:
            best = None
            for m, a in left_m.items():
                for r, b in left_r.items():
                    if (a["cls"] == b["cls"]) != same:
                        continue
                    k = (abs(a["gap"] - b["gap"]), m, r)
                    best = k if best is None or k < best else best
            if best is None:
                return
            d, m, r = best
            a, b = left_m.pop(m), left_r.pop(r)
            pairs.append({"model": m, "rebuild": r, "cls_model": a["cls"], "cls_rebuild": b["cls"],
                          "gap_model": a["gap"], "gap_rebuild": b["gap"], "gap_difference": d, "same_class": same})

    take(True)
    take(False)
    pairs.sort(key=lambda p: (not p["same_class"], p["model"]))
    side = {"truth-model": {}, "truth-rebuild": {}}
    for p in pairs:
        side["truth-model"][p["cls_model"]] = side["truth-model"].get(p["cls_model"], 0) + 1
        side["truth-rebuild"][p["cls_rebuild"]] = side["truth-rebuild"].get(p["cls_rebuild"], 0) + 1
    for m in left_m:
        side["truth-model"][tm[m]["cls"]] = side["truth-model"].get(tm[m]["cls"], 0) + 1
    classes = sorted(set(side["truth-model"]) | set(side["truth-rebuild"]))
    residual = {c: side["truth-model"].get(c, 0) - side["truth-rebuild"].get(c, 0) for c in classes}
    return {"pairs": pairs, "unpaired_model": sorted(left_m), "unpaired_rebuild": sorted(left_r),
            "cross_class": sum(not p["same_class"] for p in pairs),
            "imbalance": {"by_side": {k: dict(sorted(v.items())) for k, v in side.items()}, "residual": residual,
                          "balanced": all(v == 0 for v in residual.values())}}


def select_known_truth(songs):
    """(Pure.) SELECTION_RULE over every heard song. songs: {tag: {"cls", "prefs": [pref], "ln_b"}} -> {"eligible":
    {tag: side}, "excluded": {tag: why}, "pairing": pair_sides(...), "page": [tags], "counts": {...}}."""
    elig, excl = {}, {}
    for t, s in sorted(songs.items()):
        side, why = truth_of(s["prefs"], s["ln_b"])
        if side is None:
            excl[t] = why
        else:
            elig[t] = side
    tm = {t: {"cls": songs[t]["cls"], "gap": abs(songs[t]["ln_b"])} for t, v in elig.items() if v == "model"}
    tr = {t: {"cls": songs[t]["cls"], "gap": abs(songs[t]["ln_b"])} for t, v in elig.items() if v == "rebuild"}
    pr = pair_sides(tm, tr)
    page = sorted(set(tm) | {p["rebuild"] for p in pr["pairs"]})

    def by_cls(tags):
        out = {}
        for t in tags:
            out[songs[t]["cls"]] = out.get(songs[t]["cls"], 0) + 1
        return dict(sorted(out.items()))
    counts = {"heard": len(songs), "eligible": len(elig), "excluded": len(excl),
              "truth_model": by_cls(tm), "truth_rebuild": by_cls(tr), "page": len(page),
              "page_truth_model": by_cls([t for t in page if elig[t] == "model"]),
              "page_truth_rebuild": by_cls([t for t in page if elig[t] == "rebuild"]),
              "cross_class_pairs": pr["cross_class"]}
    return {"eligible": elig, "excluded": excl, "pairing": pr, "page": page, "counts": counts,
            "cls": {t: songs[t]["cls"] for t in elig}, "hearings": {t: len(songs[t]["prefs"]) for t in elig},
            "ln_b": {t: songs[t]["ln_b"] for t in elig}}


# --- the real cards (part 1) ----------------------------------------------------------------------------------------------------

KEEP = "keep"
KEEP_ANSWERS = (("keep", "Keep"), ("notes", "Drop: missing or wrong notes"),
                ("others", "Drop: other instruments changed"), ("processed", "Drop: guitar processed or broken"),
                ("unsure", "Not sure"))
KEEP_RULE = ("one card a real song: the Song and one Version (brd-model's sealed preset through the C′ fold-2 carrier, "
             "levelled to the separated guitar, in the Song less the separated guitar); one answer of KEEP_ANSWERS and "
             "an optional note; only Keep keeps (Not sure and an unanswered card count as not kept). The 5 real songs "
             "of board version 2 (recipe cprime-xlance) and Autumn Leaves twice (cprime-xlance and cprime-moises, from "
             "the staged Moises files), the latter marked 'not yet scoped' in the key (never on the page)")


def keep_state(verdicts):
    """(Pure.) Part 1's answers -> {"keep": any cprime-xlance card kept, "moises_keep": the Moises card kept (None with
    no Moises card), "kept": [card ids], "answered": n}. verdicts: {card id: {"cardset", "verdict" or None}}."""
    xl = [k for k, v in verdicts.items() if v["cardset"] == OWN and v.get("verdict") == KEEP]
    mo = [v.get("verdict") == KEEP for v in verdicts.values() if v["cardset"] == MOISES]
    return {"keep": bool(xl), "moises_keep": (any(mo) if mo else None),
            "kept": sorted(k for k, v in verdicts.items() if v.get("verdict") == KEEP),
            "answered": sum(1 for v in verdicts.values() if v.get("verdict"))}


# --- the rows (A2) ------------------------------------------------------------------------------------------------------------

ROWS_RULE = {
    "cards": "the known-truth page's first hearings with an answer (a can't-judge card counts as answered and never "
             "enters a row; a repeat never enters a row); one song one cluster; the 90% delete-one-song jackknife t "
             "interval (`ladder_ear.mean_interval`) against 0.5",
    "agreement": "the card's answer matches the song's truth: 1, the other entry 0, a tie 0.5",
    "a_m": "agreement on the truth-model songs alone (the side where circularity shows)",
    "a_r": "agreement on the truth-rebuild songs alone",
    "lean": "the share for brd-rebuild over every card: 0.5 if the card is fair (equal sides cancel retest noise)",
    "beside": "each row by class and by fold (the entry's carrier fold); the screen's prediction by the score",
}


def _row(pairs):
    """(Pure apart from the interval helpers.) (cluster, value) -> the row: share, 90% interval, reading, counts."""
    from learn import ladder_ear as LE

    if not pairs:
        return None
    iv = LE.mean_interval(pairs) or {}
    lo, hi = iv.get("lo"), iv.get("hi")
    vals = [v for _, v in pairs]
    return {"cards": len(pairs), "clusters": iv.get("clusters"), "share": iv.get("mean"), "lo90": lo, "hi90": hi,
            "reading": LE.reading(lo, hi), "above": sum(v == 1.0 for v in vals), "ties": sum(v == 0.5 for v in vals),
            "below": sum(v == 0.0 for v in vals)}


def card_values(cards, truth):
    """(Pure.) [(tag, pref of brd-rebuild over brd-model, agreement)] over the first hearings heard on two letters.
    cards: `board_page.read_cards`' form; truth: {tag: "model" | "rebuild"}."""
    from learn import ladder_ear as LE

    out = []
    for c in cards:
        if c.get("repeat") or not c.get("heard") or LE.same_letter(c["item"], *PAIR):
            continue
        p = LE.pref(c["heard"], *PAIR)
        out.append((c["tag"], p, p if truth[c["tag"]] == "rebuild" else 1.0 - p))
    return out


def balanced_lean(values, truth):
    """(Pure apart from `pretrain_set.t90`.) The code review's fix 1: the side-balanced lean, the mean of brd-rebuild's
    share on the truth-rebuild songs and its share on the truth-model songs (0.5 for a truthful card whatever the
    sides' sizes), with a 90% delete-one-song jackknife t interval (None when a side has under 2 songs). values:
    [(tag, pref, agreement)]."""
    import math

    from learn import ladder_ear as LE
    from learn import pretrain_set as PS

    by = {}
    for t, p, _ in values:
        by.setdefault(t, []).append(p)
    side = {t: truth[t] for t in by}

    def point(tags):
        m = [x for t in tags if side[t] == "model" for x in by[t]]
        r = [x for t in tags if side[t] == "rebuild" for x in by[t]]
        return None if not m or not r else (sum(r) / len(r) + sum(m) / len(m)) / 2
    tags = sorted(by)
    n_m, n_r = sum(side[t] == "model" for t in tags), sum(side[t] == "rebuild" for t in tags)
    est = point(tags)
    if est is None:
        return None
    lo = hi = None
    if n_m >= 2 and n_r >= 2:
        th = [point([x for x in tags if x != d]) for d in tags]
        n = len(th)
        mt = sum(th) / n
        se = math.sqrt((n - 1) / n * sum((x - mt) ** 2 for x in th))
        h = PS.t90(n - 1) * se
        lo, hi = est - h, est + h
    return {"share": est, "lo90": lo, "hi90": hi, "reading": LE.reading(lo, hi), "sides": [n_m, n_r],
            "label": "side-balanced: the mean of the truth-rebuild and truth-model sides' shares for brd-rebuild"}


def rows_of(values, truth):
    """(Pure apart from the interval helpers.) values: [(tag, pref, agreement)] -> the four rows, and beside them the
    side-balanced lean (`balanced_lean`); the raw lean labelled centred or not by the sides' sizes."""
    out = {"agreement": _row([(t, a) for t, _, a in values]),
           "a_m": _row([(t, a) for t, _, a in values if truth[t] == "model"]),
           "a_r": _row([(t, a) for t, _, a in values if truth[t] == "rebuild"]),
           "lean": _row([(t, p) for t, p, _ in values])}
    n_m = len({t for t, _, _ in values if truth[t] == "model"})
    n_r = len({t for t, _, _ in values if truth[t] == "rebuild"})
    if out["lean"] is not None:
        out["lean"]["note"] = ("centred" if n_m == n_r else "not centred") + f" (sides {n_m}/{n_r})"
    out["lean_balanced"] = balanced_lean(values, truth)
    return out


def card_rows(cards, truth, classes=None, folds=None):
    """(Pure apart from the interval helpers.) A2's rows: agreement, a_m, a_r and lean, and beside them the same by
    class (`classes`: {tag: cls}) and by fold (`folds`: {tag: fold})."""
    vals = card_values(cards, truth)
    out = rows_of(vals, truth)
    out["by_class"] = {c: rows_of([v for v in vals if classes[v[0]] == c], truth)
                       for c in sorted({classes[v[0]] for v in vals})} if classes else None
    out["by_fold"] = {f"fold {f}": rows_of([v for v in vals if folds[v[0]] == f], truth)
                      for f in sorted({folds[v[0]] for v in vals})} if folds else None
    return out


# --- the score screen (A6) -----------------------------------------------------------------------------------------------------

SCREEN_RULE = {
    "renders": "brd-rebuild's and brd-model's sealed presets through each known-truth song's carrier (its own, and the "
               "other fold where that fold saw neither the song's DI nor its backing session), placed in the Song less "
               "the stem exactly as the card plays them",
    "card_order": "per song and half, ln(J0(the brd-rebuild card vs the Song) / J0(the brd-model card vs the Song)) "
                  "(A6 a: the card's own order); the predicted pick is brd-rebuild where the sum over both halves is "
                  "below zero, brd-model where above, a tie at zero; each half's prediction beside",
    "prediction": "the predicted a_m, a_r, agreement and lean (the rows of ROWS_RULE on the predicted picks), into the "
                  "user update before the sitting; the ear decides",
    "beside": "the same order on the guitar alone against the stem (half A is the search's own objective) and against "
              "the true guitar (truth's direction through the carrier); the screen alone reads truth/",
    "other_fold": "the other fold's row leaves out the songs that fold saw (D0's leak table; page 3's preview leak "
                  "rows) and says how many (A6 b); a song whose other-fold carrier fails the carrier rule is left out, "
                  "counted",
    "carrier_pick": "the page plays brd-rebuild's own carrier on every song (A9, binding: each card's carrier sha256 is "
                    "the one the search used); the other fold's row is beside only",
}
HALVES = ("A", "B")


def predicted_pref(ln_by_half):
    """(Pure.) The screen's predicted pick from {half: ln(J0 rebuild card / J0 model card)}: 1.0 brd-rebuild (the sum
    below zero), 0.0 brd-model, 0.5 a tie (zero or a missing half)."""
    xs = [ln_by_half.get(h) for h in HALVES]
    if any(x is None for x in xs):
        return 0.5
    s = sum(xs)
    return 1.0 if s < 0 else 0.0 if s > 0 else 0.5


def screen_prediction(lns, truth, half=None):
    """(Pure apart from the interval helpers.) A6 a's predicted rows. lns: {tag: {half: ln}} (the card's own order);
    truth: {tag: side}; half: one half alone, else both. -> rows_of on the predicted picks."""
    vals = []
    for t, ln in sorted(lns.items()):
        if half is None:
            p = predicted_pref(ln)
        else:
            x = ln.get(half)
            p = 0.5 if x is None or x == 0 else (1.0 if x < 0 else 0.0)
        vals.append((t, p, p if truth[t] == "rebuild" else 1.0 - p))
    return rows_of(vals, truth)


# --- the outcome table (A2, A3) -------------------------------------------------------------------------------------------------

ABOVE, BELOW, NOT_KNOWN = B.HEARD_ABOVE, B.HEARD_BELOW, B.NOT_KNOWN
BEST_UNCHANGED = "unchanged (brd-rebuild for clean built songs only, brd-model elsewhere)"
NEXT_DI_FREE = "brdr-4 (re-run the gate when it comes up), and the DI-free options go to the user"
BRDK_TABLE = (
    {"code": "BRDK-void", "match": {"read": False},
     "when": "under 85% of either page's cards answered (board.min_read)",
     "then": "finish the page", "best": BEST_UNCHANGED},
    {"code": "BRDK-bad", "match": {"read": True, "keep": False},
     "when": "no X-LANCE-backed real card (cprime-xlance) is Keep",
     "then": "if the Moises card is Keep: ask the user for Moises stems and rebuild part 1. Otherwise there is no "
             "rebuilt-DI real card: " + NEXT_DI_FREE, "best": BEST_UNCHANGED},
    {"code": "BRDK-inverted", "match": {"read": True, "keep": True, "agreement": BELOW},
     "when": "agreement heard below 0.5",
     "then": "a fault audit of clips and letters; if no fault is found, the card is not truthful: the BRDK-flips next "
             "(" + NEXT_DI_FREE + ")", "best": BEST_UNCHANGED},
    {"code": "BRDK-flips", "match": {"read": True, "keep": True, "agreement": (ABOVE, NOT_KNOWN), "lean": ABOVE},
     "when": "the lean heard above 0.5",
     "then": "the card favours the entry that searched through it, so no real read through it counts: " + NEXT_DI_FREE,
     "best": BEST_UNCHANGED},
    {"code": "BRDK-follows", "match": {"read": True, "keep": True, "agreement": ABOVE, "a_m": ABOVE,
                                       "lean": (BELOW, NOT_KNOWN)},
     "when": "agreement heard above 0.5, a_m heard above 0.5, and the lean not heard above",
     "then": "Phase 2 (brdr-r1) on the Keep songs (A7: no real song enters without a Keep on its C′ card)",
     "best": BEST_UNCHANGED},
    {"code": "BRDK-unknown", "match": ({"read": True, "keep": True, "agreement": NOT_KNOWN, "lean": (BELOW, NOT_KNOWN)},
                                       {"read": True, "keep": True, "agreement": ABOVE, "a_m": (BELOW, NOT_KNOWN),
                                        "lean": (BELOW, NOT_KNOWN)}),
     "when": "otherwise: agreement not known, or agreement heard above with a_m not heard above, and the lean not heard "
             "above",
     "then": "report both rows; a decision agent picks: more known-truth cards, or Phase 2 with the real row beside, "
             "marked unverified (A4: a brdr-r1 cell then never changes the current best and never routes the product)",
     "best": BEST_UNCHANGED},
)
BRDK_BESTS = (BEST_UNCHANGED,)
READINGS = B.READINGS


def brdk_states():
    """Every reachable state of BRDK_TABLE: (read, keep, agreement, a_m, lean), 2 x 2 x 3 x 3 x 3 = 108."""
    return [{"read": r, "keep": k, "agreement": a, "a_m": m, "lean": n}
            for r in (False, True) for k in (False, True) for a in READINGS for m in READINGS for n in READINGS]


def brdk_table_problems(table=BRDK_TABLE):
    """(Pure.) The guard: each of the 108 states hits exactly one cell, every cell is reached, codes unique, every
    current best unchanged."""
    from learn import board_search as S

    return S.guard(table, brdk_states(), BRDK_BESTS)


def brdk_code(state, table=BRDK_TABLE):
    got = B.cells_of(state, table)
    if len(got) != 1:
        raise SystemExit(f"BRDK_TABLE: {state} hits {got}")
    return got[0]


# --- the printed limits (A8) -----------------------------------------------------------------------------------------------------

def limits(selection, flagged=()):
    """(Pure.) A8's three limits, printed with every BRDK cell. selection: `select_known_truth`'s doc (its `cls` and
    `hearings`); flagged: the weak-carrier or leak songs of brdr-1 and brdr-3."""
    clean_tm = sorted(t for t, s in selection["eligible"].items() if s == "model" and selection["cls"][t] == "clean")
    fl = sorted(set(clean_tm) & set(flagged))
    heard = [selection["hearings"][t] for t in selection["page"]]
    return {
        "clean_truth_model": {"count": len(clean_tm), "flagged": len(fl), "tags": clean_tm, "flagged_tags": fl,
                              "says": f"only {len(clean_tm)} clean truth-model songs exist ({len(fl)} of them flagged): "
                                      "Phase 2 decides on clean songs, but its card calibration on the side where "
                                      "circularity shows rests on these"},
        "familiarity": {"heard_before": [min(heard), max(heard)] if heard else None,
                        "says": "the listener has heard every known-truth song before (" + (
                            f"{min(heard)} to {max(heard)} times" if heard else "not counted") + "); the letters are "
                        "blind, but a remembered tone can inflate agreement"},
        "separation": {"says": "built stems separate more easily than real ones: C′'s input is worse on real songs, so "
                               "the lean is likely larger there; BRDK-flips carries over to real songs, BRDK-follows "
                               "does not fully"},
    }


def brdk_outcome(verdicts, cards, truth, n_keep, n_first, classes=None, folds=None, lims=None, prediction=None):
    """(Pure apart from the interval helpers.) cardcheck-1's coded outcome. verdicts: part 1's {card id: {"cardset",
    "verdict"}} over its `n_keep` cards; cards: part 2's (`board_page.read_cards`) with `n_first` first hearings; truth:
    {tag: side}. The void: either page under `board.min_read`. -> {code, then, best, state, rows, keep, limits, ...}."""
    ks = keep_state(verdicts)
    got2, need2 = B.answered(cards), B.min_read(n_first)
    need1 = B.min_read(n_keep)
    read = got2 >= need2 and ks["answered"] >= need1
    rows = card_rows(cards, truth, classes, folds)
    rd = {k: (rows[k] or {}).get("reading") or NOT_KNOWN for k in ("agreement", "a_m", "a_r", "lean")}
    state = {"read": read, "keep": ks["keep"], "agreement": rd["agreement"], "a_m": rd["a_m"], "lean": rd["lean"]}
    code = brdk_code(state)
    cell = next(c for c in BRDK_TABLE if c["code"] == code)
    return {"code": code, "then": cell["then"], "best": cell["best"], "state": state, "a_r_reading": rd["a_r"],
            "rows": rows, "keep": ks, "answered": {"keep": ks["answered"], "keep_cards": n_keep, "keep_min": need1,
                                                    "first_hearings": n_first, "answered": got2, "min_read": need2,
                                                    "cant_judge": B.cant_judge(cards), "unanswered": B.unanswered(cards)},
            "limits": lims, "prediction": prediction}


# --- the declaration -----------------------------------------------------------------------------------------------------------

GATE = {
    "board_entry": "brd-rebuild's real-song row: cardcheck-1 directly unblocks it by testing whether a C′ real-song card "
                   "is fair (no real read of this entry can be interpreted through a circular card)",
    "product_change": "none by itself; if the later real read is heard above, generate gains rebuild-then-search for "
                      "clean songs (the scope is the user's call)",
    "cheapest": "about 210 renders (the screen and the real cards) and one sitting of two short pages, before any real "
                "search",
    "next": "BRDK_TABLE: follows -> Phase 2 (brdr-r1); flips or bad -> brdr-4 and the DI-free options to the user",
    "end_to_end": "the card is judged by ear against known truth; the later real read is by ear against the real song",
}
CARD_RULE = {
    "built": "the song's Song (its root's stored ref, by sha256), its X-LANCE stem (brd-model's sealed run "
             "window, key 'stem'; sha256 the plan's stem_sha256), the backing the Song less the stem (float32; the "
             "Song equals backing plus stem within 1e-6, board_real.song_of_parts), brd-rebuild's own carrier "
             "(its stored rebuild carrier; sha256 the carriers.json and plan.json entry: A9)",
    "real": "the sealed song's Song, stem and backing (board version 2, songs/<tag>/, each by place.json's sha256); "
            "Autumn Leaves' staged c1 files (loudar-xlance's and loudar-moises' stem and backing, by source.json's "
            "sha256); the carrier C′ fold 2 rebuilt from that stem at the run's commit (the demucs venv, CPU, 2 threads, "
            "the nets and the average pinned by sha256: board_rebuild_run.torch_recipe), its largest difference from "
            "D0's saved real rebuild recorded where D0 made one",
    "carrier": "board_build.carrier_checks(silence + rebuild, silence + stem), unchanged (brd-rebuild's form); a "
               "failing real carrier leaves its card off part 1, reported",
    "other_fold": "the screen only: the fold brd-rebuild did not use, from D0's saved rebuilds (board and screen roots, "
                  "by D0's record) or page 3's preview rebuilds (by its record), through the same carrier rule",
    "clip": "board.render_real_song's card unchanged (render_card: the preset through the carrier, fresh and primed, "
            "brought to the stem's loudness, added to the backing; both clips level-checked within 0.5 LU); a test "
            "holds the two equal on a stub renderer",
    "layout": "<board root>/cardsets/<card set>/ in the board's layout (songs/<tag>/, entries/<name>/clips/); no sealed "
              "song is changed",
}
RUN_ORDER = ("select (zero renders), then seal phase_board_cardcheck_songs",
             "rebuild-real (the demucs venv, CPU: 7 forward passes)",
             "cardsets (zero renders: the card sets, the carrier rule, A9)",
             "screen (renders: both entries through each known-truth song's carriers; J0), then seal "
             "phase_board_cardcheck_screen; the prediction into the user update",
             "render (renders: brd-model on the real cards; part 2's clips checked against the screen's)",
             "page (zero renders: both pages), then seal phase_board_read_cardcheck-1 before publishing",
             "the sitting, read (once), the audit, then phase_board_read_cardcheck-1_outcome")
FAULT_STOPS = ("a seal or sha256 that differs (a sealed read, hold, plan, carrier, stem, net or average)",
               "a truth, score or clip reader outside the screen (tests patch them to raise)",
               "broken audio (non-finite, wrong length, a clip off the Song by more than 0.5 LU), a crash, the disk "
               "guard (board.DISK_GUARD_GB)")
REPORTED = ("a real carrier failing the carrier rule: its card left off part 1, named",
            "an other-fold carrier failing the carrier rule, or a song that fold saw: out of the other-fold row, counted",
            "the selection's exclusions, unpaired songs and residual class imbalance")
DECISIONS = {
    "two_pages": "part 1 and part 2 are two pages of one sitting (their layouts differ); one read id, cardcheck-1; part "
                 "1's key under reads/cardcheck-1/keep/, both keys' sha256 in phase_board_read_cardcheck-1",
    "carrier_pick": "A9 binds the page to brd-rebuild's own carrier; the screen's other-fold row is beside only, so the "
                    "plan's 'record the carrier pick' step records 'own (A9)'",
    "no_answer": "an unanswered or can't-judge card on a source page is no hearing (counted); it neither qualifies nor "
                 "disqualifies a song",
    "pairing": "the nearest pair over all classes first (greedy, deterministic), then across classes",
    "screen_songs": "the screen scores every eligible known-truth song, paired or not; its prediction is reported on the "
                    "page's songs (deciding) and on all eligible songs (beside)",
    "screen_clips": "the screen's own-carrier clips are the page's clips; render renders part 1 and checks part 2's "
                    "against the screen's records",
    "keep_void": "BRDK-void applies board.min_read to each page: part 1 over its cards, part 2 over its first hearings",
    "layout": "card sets in the board's layout (cardsets/<set>/songs/<tag>/) so the board's page builders and "
              "render_real_song's steps read them unchanged; board_real.stage_recipe writes only under real-v2/, so "
              "its checks (song_of_parts) and its write-once saver are reused",
}


def _cells(table):
    return {c["code"]: {k: c[k] for k in ("match", "when", "then", "best")} for c in table}


def declaration(counts=None):
    """`phase_board_cardcheck`'s code-built part (the ledger holds it; a test holds them equal)."""
    d = {"keys": {"this": KEY, "declared_for_later": list(KEYS[1:]), "read_from": B.BOARD_REF},
         "names": {"read": READ, "entries": list(PAIR), "recipes": list(RECIPES),
                   "cardsets": {k: f"<board root>/{CARDSETS_DIR}/{v}" for k, v in CARDSETS.items()},
                   "work": f"<board root>/{WORK_DIR}", "page_root": f"<board root>/reads/{READ}",
                   "keep_page": f"<board root>/reads/{READ}/{KEEP_DIR}",
                   "code": ["learn/board_cardcheck.py", "learn/board_cardcheck_run.py", "learn/board_cardcheck_page.py"]},
         "gate": GATE, "plan": "handover plans/real-song-plan.md, its review's binding amendments A1 to A9",
         "sources": {"reads": list(SOURCE_READS), "holds": list(HOLD_READS),
                     "roots": {k: f"<data>/{v}" for k, v in ROOTS.items()},
                     "not_yet_scoped": {t: v["title"] for t, v in NOT_YET_SCOPED.items()}},
         "selection": SELECTION_RULE, "cards": CARD_RULE, "real_fold": REAL_FOLD,
         "keep": {"rule": KEEP_RULE, "answers": [v for v, _ in KEEP_ANSWERS], "labels": [t for _, t in KEEP_ANSWERS]},
         "rows": ROWS_RULE, "screen": SCREEN_RULE,
         "table": {"order": [c["code"] for c in BRDK_TABLE], "cells": _cells(BRDK_TABLE), "bests": list(BRDK_BESTS),
                   "guard": "brdk_table_problems over the 108 states (read, keep, agreement, a_m, lean): each hits "
                            "exactly one cell, every cell reached, codes unique, the current best unchanged in every "
                            "cell; tested to fail on a removed cell, a doubled code, and follows without a_m"},
         "limits": "A8: the clean truth-model count (and how many flagged), the familiarity confound, and that built "
                   "stems separate more easily than real ones, printed with every cell (limits())",
         "run_order": list(RUN_ORDER), "fault_stops": list(FAULT_STOPS), "reported": list(REPORTED),
         "standing_rule": "the user's (memory learn-from-improvements): no arbitrary predefined limits; stop only on "
                          "real faults; count and threshold checks are reported; the only declared decision rule is "
                          "BRDK_TABLE on the 90% rows",
         "implementer_calls": DECISIONS, "counts": counts or COUNTS, "schemas": SCHEMAS}
    return json.loads(json.dumps(d))


# --- the code review's amendments (phase_board_cardcheck_amend; the declaration is not edited) ------------------------

KEY_AMEND = KEY + "_amend"
AMEND = {
    "review": "the cardcheck-1 code review (2026-12-05, handover cardcheck-code-review.md): PASS WITH AMENDMENTS; binding "
              "fixes 1 to 3 applied here, before any step runs; the declaration (phase_board_cardcheck) is not edited",
    "fix_1_balanced_lean": "every row set (the screen's page, eligible and other-fold sets, and the read's rows) carries "
                           "beside its lean the side-balanced lean (balanced_lean: the mean of brd-rebuild's share on "
                           "the truth-rebuild songs and on the truth-model songs, a 90% delete-one-song jackknife "
                           "interval); the raw lean is labelled 'centred' or 'not centred (sides n_m/n_r)'. The page's "
                           "sides are 10/10, so its lean, the one BRDK_TABLE reads, is centred and unchanged",
    "fix_2_printout": "the outcome lines print the rows by class and by fold (agreement, a_m, a_r, lean, each marked "
                      "beside), as A2 says",
    "fix_3_write_once": "the page step checks the real cards (keep_items and its empty check) before anything is "
                        "written: with no passing real carrier it refuses and writes nothing under reads/cardcheck-1/",
    "non_binding": ["each card's place.json is pinned to cardsets.json's `places` sha256 where the screen and render "
                    "read it", "a crash inside one song's screen leaves that song's clips: move them aside by hand "
                    "before the rerun (the write-once refusal is correct)", "the user update before the sitting "
                    "carries the aggregate predicted rows only, never per-song predictions"],
}


def amendment():
    """`phase_board_cardcheck_amend`'s code-built part (the ledger holds it; a test holds them equal)."""
    return json.loads(json.dumps({"keys": {"this": KEY_AMEND, "amends": KEY, "before": KEY_SONGS}, **AMEND}))


COUNTS = {
    "selection": {"heard": 41, "eligible": 29, "truth_model": {"clean": 4, "crunch": 6},
                  "truth_rebuild": {"clean": 16, "crunch": 3},
                  "excluded": {"the score disagrees in sign": 5, "the hearings disagree": 4, "a tie": 3},
                  "page": 20, "page_truth_rebuild": {"clean": 7, "crunch": 3}, "cross_class_pairs": 3,
                  "residual_imbalance": {"clean": -3, "crunch": 3},
                  "clean_truth_model_flagged": 2, "heard_before": [1, 3],
                  "from": "`select --dry-run` on the sealed reads at origin/board 449f2a20 (zero renders, nothing "
                          "written); `select` reports any difference, it never stops on one"},
    "renders": {"screen_own": "4 a song on 29 songs: 116", "screen_other": "4 a song on the 20 songs whose other fold "
                "is clean: 80 (9 left out by A6 b)", "real_cards": "2 a card on 7 cards: 14", "total": "about 210",
                "rate": "measured render rates: minutes on one process"},
    "rebuilds": "7 forward passes on the CPU (C′ fold 2 on the real cards' stems)",
    "pages": {"keep": "7 cards (5 real songs, Autumn Leaves twice)", "read": "20 first hearings and 2 repeats"},
    "separations": 0, "downloads": 0, "training": 0,
}


def cmd_table(_args):
    print(f"BRDK_TABLE: {[c['code'] for c in BRDK_TABLE]}; guard: {brdk_table_problems() or 'passes'}")


def cmd_declare(_args):
    print(json.dumps(declaration(), indent=1, ensure_ascii=False))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_cardcheck", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("table").set_defaults(fn=cmd_table)
    sub.add_parser("declare").set_defaults(fn=cmd_declare)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
