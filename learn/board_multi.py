"""brd-multi: the product's search from several starts, the best kept by the product's own score (N3 of the brd-dial
next plan, 2026-12-17; the user's choice that day; ledger `board` `phase_board_multi`, this module's `declaration()`).
The tables, rules and reads are pure and import the standard library only; the steps that render reuse brd-dial's
runner (`learn/board_dial_run.py`) and the product's stage (`product_rebuild`, `board_one.chain`), imported.

The starts (the next plan's review, amendments 3 and 4): the dial preset (brd-dial's own run), brd-model's preset (the
stored brd-tame run: TMK's trim-0.05 preset on a built song, the brd-tame preset brdu-1 heard on a released song) and one
random start (RANDOM_RULE). A start's finished preset is eligible only on the dial run's picked amp and class (the
carrier ranks amps at chance, T8). The pick (PICK_RULE) re-scores every eligible candidate in one fresh renderer process
on the dial run's carrier and half; another start replaces the dial preset only when it is lower by more than PICK_EPS.

    $MAIN -m learn.board_multi table                                               # zero renders: every table's guard
    $MAIN -m learn.board_multi declare                                             # zero renders: the ledger body
    $MAIN -m learn.board_multi draw --data-dir ~/ndsp-presets                      # zero renders: draw.json, once
    ... draw.json's sha256 sealed as phase_board_multi_draw (with phase_board_dial_freeze), then:
    $MAIN -u -m learn.board_multi pick2 --data-dir ~/ndsp-presets                  # Phase 5: the two-start pick, 11 songs
    $MAIN -u -m learn.board_multi random --part built --shard k/3 --data-dir ...   # Phase 6: random starts, 32 songs
    $MAIN -m learn.board_multi records --data-dir ~/ndsp-presets                   # zero renders: records.json, once
    ... records.json sealed as phase_board_multi_built, the audit, then:
    $MAIN -m learn.board_multi outcome --data-dir ~/ndsp-presets                   # zero renders: the MSB cell, once
    $MAIN -u -m learn.board_multi random --part released --shard k/3 ...           # Phase 8, only on MSB-gains/-undecided

Every step refuses unless origin/main's ledger holds `phase_board_multi` equal to `declaration()` and brd-dial's runner
guards pass (`board_dial_run.guard`); random-start renders also need `phase_board_multi_draw` equal to draw.json's sha256,
and the released random starts `phase_board_multi_built_outcome` with MSB-gains or MSB-undecided. Writes go under
<data>/board-dial/multi/ only, each record once.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board_dial as D  # noqa: E402  (stdlib at import)
from learn import carrier_placement as CP  # noqa: E402  (stdlib at import)

MULTI = "brd-multi"
READ_J = "brdj-1"
KEY = "phase_board_multi"                          # this declaration (zero renders)
KEY_DRAW = KEY + "_draw"                           # the random starts of all 43 songs, before any board render
KEY_BUILT = KEY + "_built"                         # Phase 6's records (records.json), before the MSB read
KEY_BUILT_OUT = KEY + "_built_outcome"             # the MSB cell, after the audit
KEY_RELEASED = KEY + "_released"                   # Phase 8: brdj-1's presets and the letters' key, before any install
KEY_READ = "phase_board_read_" + READ_J
KEY_READ_OUT = KEY_READ + "_outcome"
KEYS = (KEY, KEY_DRAW, KEY_BUILT, KEY_BUILT_OUT, KEY_RELEASED, KEY_READ, KEY_READ_OUT)
NAMES_GREPPED = ("brd-multi", "board_multi", "phase_board_multi", "MSB-", "brdj-1", "BRDJ-", "survey7",
                 "phase_board_dial_growth_end")
PAGE_DB = "survey7"                                # brdj-1's page db prefix
ROOT_DIR = "multi"                                 # <data>/board-dial/multi/
STARTS = ("dial", "model", "random")               # the dial preset, brd-model's preset (brd-tame's run), one random start
FREE_STARTS = ("dial", "model")                    # no search beyond the runs already made
PICK_EPS = 0.05                                    # board_tame.EPS (the trim-back's; a test holds them equal)
ALTERNATES = D.ALTERNATES                          # sealed redraws a song, taken in order on a quiet start (3)
OPPONENT = "the current best after brdi-1"         # brdj-1's other letter: brd-dial on a BRDI switch, else the product
CONF = D.CONF

# --- the rules (declared) ------------------------------------------------------------------------------------------------------

STARTS_RULE = (
    "the next plan's review, amendment 3: a start's finished preset is eligible for the pick only when it is on the dial "
    "run's picked amp and was searched with the same class (carrier). Why: the rebuilt carrier ranks amps at chance (T8, "
    "the best amp on 5 of 21), the stock-DI pick holds a heard win (A3), and the plan left per-amp starts out for that "
    "reason. brd-model's start is brd-tame's stored run (built: TMK's trim-0.05 preset, its sha256 in "
    "phase_board_tame_trim_records; released: the brd-tame preset brdu-1 heard, its sha256 in "
    "phase_board_tame_released(_2)), eligible where its amp and class equal the dial run's; ineligible songs are counted "
    "beside by class. The random start runs on the dial folder's carrier and amp, so it is always eligible")
RANDOM_RULE = (
    "the next plan's review, amendment 4: the redraw set is the continuous coordinates (kinds cont and log) of the "
    "product's step-1 key set for the picked amp, full_controls.c1a_space(amp, start) built from the dial preset's "
    "start form (board_search_run.choose_start), less the product-fixed keys (board_tame.product_fixed: the gate, "
    "whose shipped value GATE_FROM takes from the folder preset, so a drawn gate would act only inside the search and "
    "the quiet check: the PR #749 review's finding 7); each drawn uniform in the search's own unit coordinates (log "
    "kinds on their log scale: knob_ceiling.Dim.from_unit), written in knob_ceiling.fmt's form. What stays the dial's: "
    "every switch (pedals, compressor, gate, cab, room), the gate's threshold, the mic types, step 2's keys, the class "
    "and the amp. The seed: random.Random('<DIAL_SEED>|brd-multi|<tag>|<k>') for draw k = 0 and its ALTERNATES (3) sealed "
    "alternates. A quiet or silent start (the product's level condition: board_tame_run.loudness on the class's two "
    "live stock DIs against the dial preset's, product_rebuild.silent_refusal or board_tame_run.level_ok failing) takes "
    "the next alternate in order, recorded as C3 records them; a song with every draw refused has no random start "
    "(counted beside, the dial preset stands). A random start whose route fell back (any route but 'rebuild': the "
    "fallback writes the unsearched dial preset) is no candidate: the dial preset stands, and the fallbacks are counted "
    "beside by class (the PR #749 review's finding 1). The trim-back reverts toward the dial preset's start form (the "
    "reference), not the random start: its candidate set is every searched control that differs from the reference "
    "(board_tame.moved_keys over the searched dims), by board_tame_run.trim_rung wrapped, never edited. The renders are "
    "recorded per song (289 is the model-start rate, measured; the random start's is first measured here)")
PICK_RULE = (
    "the next plan's review, amendments 5 and S5: per song, every eligible start's finished preset (after its own "
    "trim-back and output level) is re-scored in ONE fresh renderer process primed with the dial preset's output, on "
    "the brd-dial run's carrier and search half (board_search_run.j0_judge; board_tame_run.Evaluator), the dial preset "
    "included (equal footing; never in-search values). Another start replaces the dial preset only when ln(its re-score "
    "/ the dial's re-score) is below -PICK_EPS (0.05, board_tame.EPS: the trim-back's tolerance on the same score); "
    "among several the lowest wins. Inside that the dial preset stays. The pick reads no half-B and no true-DI number")
MSB_RULE = (
    "per class, d = ln(J0_B brd-multi / J0_B brd-dial) through the true DI, half B, on the 32 built songs, coded "
    "exactly as DKS (board_dial.dks_state: inside +-0.05 not readable, a cost the lower end above 0, a gain the upper "
    "end below 0), the 90% t interval by song (product_stock.interval), session-clustered beside. brd-dial's and "
    "brd-tame's J0 are DKS's records; the random start's preset is scored the same way (2 renders a distinct preset). A "
    "song whose DKS control did not reproduce is dropped and counted. Beside (S1 and the plan): per class the songs where "
    "the pick differs from the dial and d on them (dilution), the two free starts alone, each start left out (the pick "
    "over the other two, zero renders), how often each start wins, and the ineligible songs by class")
MSB_TABLE = (
    {"code": "MSB-open", "match": {"finite": False},
     "when": "a class has no finite interval (no records, under 2 songs, or a number that is not finite)",
     "then": "stop and report", "best": OPPONENT},
    {"code": "MSB-costs", "match": {"finite": True, "cost": True},
     "when": "a class decided worse by the score (the lower end above 0, beyond +-0.05)",
     "then": "brd-multi dropped with that result; no released random starts, no brdj-1", "best": OPPONENT},
    {"code": "MSB-gains", "match": {"finite": True, "cost": False, "gain": True},
     "when": "a class gains (the upper end below 0, beyond +-0.05) and no class costs",
     "then": "random-start searches on the 11 released songs (about 3.2k renders), then brdj-1 if at least 6 cards "
             "differ", "best": OPPONENT},
    {"code": "MSB-level", "match": {"finite": True, "cost": False, "gain": False, "all_inside": True},
     "when": "both classes inside +-0.05",
     "then": ("no more renders, no page. Row: by the score, several starts are level with one, at about three times the "
              "search; the single start stays (user decision 1, USER_DECISION)"), "best": OPPONENT},
    {"code": "MSB-undecided", "match": {"finite": True, "cost": False, "gain": False, "all_inside": False},
     "when": "a class spans 0 beyond +-0.05; no gain, no cost",
     "then": "as MSB-gains (undecided is not failed)", "best": OPPONENT},
)
PHASE8_CELLS = ("MSB-gains", "MSB-undecided")
BRDJ_DECIDING = (
    "brd-multi with all three starts (its pick per song) over the current best after brdi-1 (brd-dial on BRDI-above or "
    "BRDI-level-switch, else the product, brd-tame), on brdu-1's 11 released songs, both letters dry, cards only where "
    "the two sound different by SAME_SOUND_RULE, at least MIN_DIFF_CARDS (6) or no sitting; the regular card page, db "
    "survey7; the share rule as BRDI's (board_dial.brdi_share)")
BRDJ_TABLE = (
    {"code": "BRDJ-void", "match": {"read": False},
     "when": "under 85% of the cards answered (`board.min_read`)", "then": "the sheet is not read; finish it",
     "best": OPPONENT},
    {"code": "BRDJ-thin", "match": {"read": True, "enough": False},
     "when": "fewer than MIN_DIFF_CARDS cards differ (the ear is not read)",
     "then": "keep the single start. Stated reason: too few cards differ to read", "best": OPPONENT},
    {"code": "BRDJ-above", "match": {"read": True, "enough": True, "reading": D.HEARD_ABOVE},
     "when": "the share's 90% interval above 0.5",
     "then": ("the product searches from several starts and ships what was heard (amendment 11: a start may be removed "
              "only if it was picked on none of brdj-1's cards; otherwise removing brd-model's start goes to the user "
              "with that fact)"), "best": MULTI},
    {"code": "BRDJ-level-keep",
     "match": {"read": True, "enough": True, "reading": D.NOT_KNOWN, "share_ge_half": True},
     "when": "the interval spans 0.5, the share 0.5 or more",
     "then": ("keep the single start. Stated reason (user decision 1, sealed before any MSB record): an extra route (a "
              "second model kept as a start, or a search mode) and about three times the search time, with no gain "
              "heard"), "best": OPPONENT},
    {"code": "BRDJ-lean-keep",
     "match": {"read": True, "enough": True, "reading": D.NOT_KNOWN, "share_ge_half": False},
     "when": "the interval spans 0.5, the share under 0.5",
     "then": "keep the single start. Stated reason: the ear leans against", "best": OPPONENT},
    {"code": "BRDJ-below", "match": {"read": True, "enough": True, "reading": D.HEARD_BELOW},
     "when": "the share's 90% interval below 0.5", "then": "brd-multi dropped", "best": OPPONENT},
)
BESTS = (MULTI, OPPONENT)
USER_DECISION = {
    "by": "the orchestrator, sealing the planner's recommendation; the user was told on 2026-12-17 and can override "
          "before the reads",
    "rule": ("a level or not-known multi-start result keeps the single start: MSB-level and BRDJ-level-keep (not known, "
             "share 0.5 or more). Reason: an extra route (a second model kept as a start, or a search mode) plus about "
             "three times the search time, with no gain shown. If the user takes the tie rule's alternative instead, "
             "those cells are recoded before any MSB record exists (the review's amendment 7)"),
}
AGREE_RULE = (
    "the next plan's review, amendment 8: inside brdi-1, descriptive only, gating nothing. On brdi-1's cards, the "
    "two-start pick (sealed with the letters' key in phase_board_dial_released) is the dial letter or the product "
    "letter; agreement per card is 1 when the ear chose the picked letter, 0.5 on a tie, 0 otherwise. Reported beside "
    "its independence expectation from the same cards: p s + (1 - p)(1 - s), p the pick's dial rate, s the ear's dial "
    "share (ties half); the pick's split; 'not readable: one-sided pick' when the pick falls on one letter on all cards "
    "but at most one")
REMOVAL_RULE = ("the next plan's review, amendment 11: after BRDJ-above a start may be removed only if it was picked on "
                "none of brdj-1's cards (the heard presets unchanged); otherwise removing brd-model's start goes to the "
                "user with that fact")
DRAW_RULE = ("draw.json, once, zero renders, after phase_board_dial_freeze is sealed (it needs each song's picked amp "
             "and class): for all 43 songs (the 32 built, the 11 released) the dial preset's start form, the redraw "
             "set's names and specs, and draw 0 with its sealed alternates; sealed as " + KEY_DRAW + " in the same "
             "hash PR as phase_board_dial_freeze, before any board render")
PHASES = {
    "pick2": ("Phase 5, after the dial runs on the 11 released songs: the two free starts (dial, model) re-scored per "
              "song (PICK_RULE; about 3 render calls a song), picks2.json once, sealed with brdi-1's letters' key in "
              "phase_board_dial_released before any install"),
    "built": ("Phase 6: the random start on each of the 32 built songs (its own folder, the dial folder's carrier, "
              "board_one.chain with the search seam), the three-start re-score and pick, the random preset through the "
              "true DI; records.json sealed as " + KEY_BUILT + ", the audit, the MSB cell sealed as " + KEY_BUILT_OUT),
    "released": ("Phase 8, only on " + " or ".join(PHASE8_CELLS) + ": the random start on the 11 released songs, the "
                 "three-start re-score and pick; brdj-1's letters (brd-multi's pick against " + OPPONENT + "); "
                 "sealed as " + KEY_RELEASED + " before any install; then " + KEY_READ + " and " + KEY_READ_OUT),
}
GATE = {
    "board_entry": ("brd-multi (new, the user's choice 2026-12-17): the product's search from several starts, the best "
                    "kept by its own score. Read by the score on the built songs (MSB), by ear for free inside brdi-1 "
                    "(descriptive), and by ear on brdj-1 only on MSB-gains or MSB-undecided"),
    "product_change": ("on BRDJ-above the product searches from several starts on the dial's picked amp and carrier and "
                       "keeps the best by its score, shipping what was heard (REMOVAL_RULE)"),
    "cheapest": ("two of three starts cost no search (both runs already exist); the random start one search a song "
                 "(about 9.3k renders on the 32 built songs); brdj-1 only if the built read earns it"),
    "next": "MSB_TABLE, then BRDJ_TABLE",
    "end_to_end": "brdj-1, song to preset by ear on the released songs, decides; MSB gates spend only",
}
DRIFT = ("work centred on starting presets: the user chose it knowingly; bounded (one built read, one conditional "
         "released run, at most one extra page)",
         "a proxy may end it: MSB-level or MSB-costs drops it on the built score alone (named by the review)",
         "more reads of the same reused parts: the 32 built songs read again, the 11 released heard a second (and "
         "maybe third) time, by the user's 'existing songs only'")


# --- pure parts -------------------------------------------------------------------------------------------------------------------

def eligible(amp, cls, dial_amp, dial_cls):
    """(Pure.) STARTS_RULE: on the dial run's amp and class."""
    return amp == dial_amp and cls == dial_cls


def seed_str(tag, k):
    return f"{D.DIAL_SEED}|{MULTI}|{tag}|{k}"


def random_units(names, tag, k):
    """(Pure.) RANDOM_RULE's draw k for song `tag`: one uniform unit value per name, in `names` order."""
    rng = random.Random(seed_str(tag, k))
    return {n: rng.random() for n in names}


def redraw_specs(specs):
    """(Pure.) RANDOM_RULE's redraw set: the continuous coordinates (cont, log) of the step-1 specs that the product does
    not fix itself (`board_tame.product_fixed`: the gate), in order."""
    from learn import board_tame as T

    return [s for s in specs if s["kind"] in ("cont", "log") and not T.product_fixed(f"{s['module']}/{s['key']}")]


def wet_keys(settings):
    """(Pure.) The time effects (`board.time_effects_on`) and the effect switches (board_dial.EFFECT_SWITCHES) that are
    on in a preset's settings."""
    from learn import board as B
    from learn import pipeline_review as PRV

    return sorted(set(B.time_effects_on(settings)) | {k for k in D.EFFECT_SWITCHES if PRV.on(settings.get(k))})


def wet_refusal(docs):
    """(Pure.) Why a set of presets ({name: board doc}) may not be re-scored in one process or put on a dry page: a time
    effect or an effect switch on in any (the carry-over rule; the page's dry note), or None."""
    bad = {n: wet_keys(d["settings"]) for n, d in sorted(docs.items())}
    bad = {n: k for n, k in bad.items() if k}
    return f"a time effect or an effect switch is on: {bad} (the dry rule)" if bad else None


def pick(values, ok, eps=PICK_EPS):
    """(Pure.) PICK_RULE. values: {start: re-score}; ok: {start: eligible}. -> {"pick", "ln": {start: ln vs dial},
    "why"}. The dial stays unless another eligible start is lower by more than eps; a non-finite dial value keeps the
    dial (no footing)."""
    vd = values.get("dial")
    if not (isinstance(vd, (int, float)) and math.isfinite(vd) and vd > 0):
        return {"pick": "dial", "ln": {}, "why": "the dial's re-score is not finite"}
    ln = {}
    for s, v in values.items():
        if s == "dial" or not ok.get(s):
            continue
        ln[s] = math.log(v / vd) if isinstance(v, (int, float)) and math.isfinite(v) and v > 0 else math.inf
    best = min(ln, key=lambda s: (ln[s], STARTS.index(s)), default=None)
    if best is not None and ln[best] < -eps:
        return {"pick": best, "ln": ln, "why": f"{best} lower by {-ln[best]:.4f} (more than {eps})"}
    return {"pick": "dial", "ln": ln, "why": f"no start lower by more than {eps}"}


def subset_picks(values, ok, eps=PICK_EPS):
    """(Pure.) The leave-one-out and the free-starts picks (zero renders): the pick over every subset holding the dial.
    -> {"dial+model", "dial+random", "all"}."""
    def only(keep):
        return pick({s: v for s, v in values.items() if s in keep}, ok, eps)["pick"]
    return {"dial+model": only(("dial", "model")), "dial+random": only(("dial", "random")), "all": only(STARTS)}


def msb_class_state(read):
    """(Pure.) One class's features: board_dial.dks_state's, folded to finite, inside, cost, gain."""
    st = D.dks_state(read)
    if not st["finite"]:
        return {"finite": False}
    inside = st["inside"]
    return {"finite": True, "inside": inside, "cost": (not inside) and st["lo_gt0"],
            "gain": (not inside) and st["hi_lt0"]}


def msb_state(by_cls):
    """(Pure.) MSB_TABLE's state from {cls: {"mean", "lo90", "hi90"}} over both classes."""
    sts = [msb_class_state(by_cls.get(c)) for c in D.CLASSES]
    if not all(s["finite"] for s in sts):
        return {"finite": False}
    cost = any(s["cost"] for s in sts)
    if cost:
        return {"finite": True, "cost": True}
    gain = any(s["gain"] for s in sts)
    if gain:
        return {"finite": True, "cost": False, "gain": True}
    return {"finite": True, "cost": False, "gain": False, "all_inside": all(s["inside"] for s in sts)}


def msb_states():
    return [{"finite": False}, {"finite": True, "cost": True}, {"finite": True, "cost": False, "gain": True},
            {"finite": True, "cost": False, "gain": False, "all_inside": True},
            {"finite": True, "cost": False, "gain": False, "all_inside": False}]


def msb_code(by_cls):
    return D.B_code(msb_state(by_cls), MSB_TABLE)


def brdj_states():
    out = [{"read": False}, {"read": True, "enough": False}]
    out += [{"read": True, "enough": True, "reading": r, "share_ge_half": s}
            for r in (D.HEARD_ABOVE, D.HEARD_BELOW) for s in ((True,) if r == D.HEARD_ABOVE else (False,))]
    out += [{"read": True, "enough": True, "reading": D.NOT_KNOWN, "share_ge_half": s} for s in (False, True)]
    return out


def brdj_state(read, reading, share, diff_cards):
    """(Pure.) BRDJ's state from the page's read (`board_dial.brdi_share` on the cards only) and the differing cards."""
    if not read:
        return {"read": False}
    if int(diff_cards) < D.MIN_DIFF_CARDS:
        return {"read": True, "enough": False}
    return {"read": True, "enough": True, "reading": reading, "share_ge_half": share is not None and share >= 0.5}


def brdj_code(read, reading, share, diff_cards):
    return D.B_code(brdj_state(read, reading, share, diff_cards), BRDJ_TABLE)


TABLES = {"MSB": (MSB_TABLE, msb_states), "BRDJ": (BRDJ_TABLE, brdj_states)}


def table_report():
    return {name: D.guard(t, f(), BESTS) for name, (t, f) in TABLES.items()}


def phase8_refusal(entry):
    """(Pure.) Phase 8 needs origin/main's phase_board_multi_built_outcome with MSB-gains or MSB-undecided."""
    rec = (entry or {}).get(KEY_BUILT_OUT)
    if not isinstance(rec, dict) or not rec.get("code"):
        return f"origin/main's ledger has no {KEY_BUILT_OUT}: the MSB read first"
    if rec["code"] not in PHASE8_CELLS:
        return f"{rec['code']}: no released random starts (needs one of {list(PHASE8_CELLS)})"
    return None


def draw_refusal(entry, sha):
    """(Pure.) Random-start renders need origin/main's phase_board_multi_draw to hold draw.json's sha256."""
    rec = (entry or {}).get(KEY_DRAW)
    if not isinstance(rec, dict) or not rec.get("sha256"):
        return f"origin/main's ledger has no {KEY_DRAW}: seal draw.json first"
    return None if rec["sha256"] == sha else f"draw.json is not {KEY_DRAW}'s"


def removal_refusal(start, picks_on_cards):
    """(Pure.) REMOVAL_RULE: why `start` may not be removed after BRDJ-above (it was picked on a brdj-1 card), or None."""
    n = sum(1 for p in picks_on_cards if p == start)
    if n:
        return (f"{start} was picked on {n} of brdj-1's cards: removing it changes the heard presets"
                + ("; the removal of brd-model's start goes to the user with that fact" if start == "model" else ""))
    return None


def agree_read(cards):
    """(Pure.) AGREE_RULE. cards: [(pick_is_dial: bool, ear: 1 dial, 0 the other letter, 0.5 a tie)]. -> {"cards",
    "agreement", "expected", "pick_dial_rate", "ear_dial_share", "split", "readable"}."""
    cards = list(cards)
    n = len(cards)
    if not n:
        return {"cards": 0, "agreement": None, "expected": None, "pick_dial_rate": None, "ear_dial_share": None,
                "split": {"dial": 0, "other": 0}, "readable": "not readable: no cards"}
    agree = [e if p else 1.0 - e for p, e in cards]
    pdial = sum(1 for p, _ in cards if p)
    p, s = pdial / n, sum(e for _, e in cards) / n
    split = {"dial": pdial, "other": n - pdial}
    one_sided = min(split.values()) <= 1
    return {"cards": n, "agreement": sum(agree) / n, "expected": p * s + (1 - p) * (1 - s), "pick_dial_rate": p,
            "ear_dial_share": s, "split": split,
            "readable": "not readable: one-sided pick" if one_sided else "descriptive"}


def msb_read(songs, sessions=None, tq=None):
    """(Pure apart from product_stock's interval.) MSB per class with its beside rows. songs: {tag: {"cls",
    "control_ok", "j0": {"dial", "model", "random": {"A", "B"}} (random None when it did not run), "values": {start:
    re-score}, "ok": {start: eligible}}}. -> {"classes", "code", "then"}."""
    from learn import board_tame as T
    from learn import product_stock as S

    out, reads = {}, {}
    for cls in D.CLASSES:
        mine = {t: s for t, s in sorted(songs.items()) if s["cls"] == cls}
        keep = {t: s for t, s in mine.items() if s["control_ok"]}
        picks = {t: subset_picks(s["values"], s["ok"]) for t, s in keep.items()}

        def d_of(which):
            return {t: T.ln_of(keep[t]["j0"][picks[t][which]]["B"], keep[t]["j0"]["dial"]["B"]) for t in keep}
        d = d_of("all")
        reads[cls] = S.interval(list(d.values()), tq)
        moved = {t: v for t, v in d.items() if picks[t]["all"] != "dial"}
        out[cls] = {"songs": len(mine), "deciding_songs": len(keep), "d": d, "read": reads[cls],
                    "state": msb_class_state(reads[cls]),
                    "by_session": S.cluster_interval(d, sessions or {}, tq) if sessions is not None and d else None,
                    "dropped": sorted(t for t in mine if t not in keep),
                    "dilution": {"moved": len(moved), "read_moved": S.interval(list(moved.values()), tq)},
                    "free_starts": S.interval(list(d_of("dial+model").values()), tq),
                    "without_model": S.interval(list(d_of("dial+random").values()), tq),
                    "wins": {st: sum(1 for t in keep if picks[t]["all"] == st) for st in STARTS},
                    "random_fallback": {t: s["random_route"] for t, s in mine.items()
                                        if (s.get("random_route") or {}).get("route", "rebuild") != "rebuild"},
                    "ineligible": {st: sorted(t for t, s in mine.items() if not s["ok"].get(st)) for st in STARTS
                                   if st != "dial"}}
    code = msb_code(reads)
    return {"classes": out, "code": code, "then": next(c["then"] for c in MSB_TABLE if c["code"] == code)}


def declaration():
    """`phase_board_multi`'s body (zero renders; deterministic: every step refuses unless origin/main's ledger holds
    exactly this)."""
    d = {
        "declared": ("2026-12-17, unit N3 of the brd-dial next plan (sha256 4cc8d302...) with its review PASS WITH "
                     "AMENDMENTS (amendments 3-8, 10, 11 apply here) and the orchestrator's resolution; the user chose "
                     "the multi-start arm on 2026-12-17; zero renders"),
        "gate": GATE, "drift_signals": list(DRIFT), "user_decision": USER_DECISION,
        "names": {"entry": MULTI, "read": READ_J, "page_db": PAGE_DB, "data_folder": f"<data>/board-dial/{ROOT_DIR}/",
                  "grepped_free": list(NAMES_GREPPED)},
        "starts": {"names": list(STARTS), "free": list(FREE_STARTS), "rule": STARTS_RULE, "random": RANDOM_RULE,
                   "alternates": ALTERNATES, "seed": seed_str("<tag>", "<k>")},
        "pick": {"rule": PICK_RULE, "eps": PICK_EPS},
        "draw": DRAW_RULE, "phases": PHASES,
        "msb": {"rule": MSB_RULE, "cells": [{k: c[k] for k in ("code", "match", "when", "then", "best")}
                                            for c in MSB_TABLE], "phase8_cells": list(PHASE8_CELLS)},
        "brdj": {"deciding": BRDJ_DECIDING, "share": D.SHARE_RULE, "same_sound": D.SAME_SOUND_RULE,
                 "min_diff_cards": D.MIN_DIFF_CARDS,
                 "cells": [{k: c[k] for k in ("code", "match", "when", "then", "best")} for c in BRDJ_TABLE]},
        "agree": AGREE_RULE, "removal": REMOVAL_RULE,
        "guards": ["every step: origin/main's ledger holds " + KEY + " equal to this declaration, and brd-dial's "
                   "runner guards (" + D.KEY_GROWTH_END + ", " + D.KEY_FREEZE + ", the code, plan.json's commit)",
                   "the draw (sealed with the freeze, so before it): this declaration, " + D.KEY_GROWTH_END + ", the "
                   "code, freeze.json on disk and each dial preset equal to its freeze pick record",
                   "random-start renders: draw.json made from plan.json's freeze.json and dial presets",
                   "random-start renders: origin/main's " + KEY_DRAW + " equals draw.json's sha256",
                   "Phase 8: origin/main's " + KEY_BUILT_OUT + " holds MSB-gains or MSB-undecided",
                   "a brdj-1 install: origin/main's " + KEY_RELEASED + " holds the key's and the match's sha256",
                   "the stored brd-tame presets reused are checked against their sealed hashes (amendment 9)"],
        "renders_about": {"pick2": 33, "built_random": 9300, "built_rescore": 128, "released_random": 3200,
                          "note": "expectations, not limits; every hand-back reports the renders used"},
        "keys": {"this": KEY, "draw": KEY_DRAW, "built": KEY_BUILT, "built_outcome": KEY_BUILT_OUT,
                 "released": KEY_RELEASED, "read": KEY_READ, "read_outcome": KEY_READ_OUT},
        "code": ["learn/board_multi.py", "learn/board_dial_run.py", "learn/board_dial_page.py"],
    }
    return json.loads(json.dumps(d, ensure_ascii=False))


# --- the steps (renders: the product's stage, imported) ---------------------------------------------------------------------------

def mroot(data=None):
    return D.root(data) / ROOT_DIR


def draw_path(data=None):
    return mroot(data) / "draw.json"


def picks2_path(data=None):
    return mroot(data) / "picks2.json"


def records_path(data=None):
    return mroot(data) / "records.json"


def outcome_path(data=None):
    return mroot(data) / "outcome.json"


def song_dir(part, s, t, data=None):
    return mroot(data) / part / s / t


def random_folder(part, s, t, data=None):
    return song_dir(part, s, t, data) / "product"


def save_once(p, obj, data=None):
    from learn import board_dial_run as DR

    try:
        pathlib.Path(p).resolve().relative_to(mroot(data).resolve())
    except ValueError:
        raise SystemExit(f"{p} is outside {mroot(data)}: refused")
    p = pathlib.Path(p)
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=float) + "\n")
    tmp.replace(p)
    return DR.file_sha(p)


def declared_refusal(entry):
    """(Pure.) origin/main's ledger holds phase_board_multi equal to this declaration, or why not."""
    rec = (entry or {}).get(KEY)
    if not isinstance(rec, dict):
        return f"origin/main's ledger has no {KEY}: the declaration PR merges first"
    return None if rec == declaration() else f"origin/main's {KEY} is not this code's: the code moved after the seal"


def guard(data=None, entry=None, code=None, draw=False):
    """This declaration, brd-dial's runner guards (growth_end, the freeze's seal, the code, the plan's commit) and, for
    random-start renders, the draw's seal. -> (entry, the dial runner's plan)."""
    from learn import board_dial_run as DR
    from learn import product_parity as PP

    e = PP.main_entry() if entry is None else entry
    why = declared_refusal(e)
    if why:
        raise SystemExit(why)
    e, plan = DR.run_guard(data, e, code)
    if draw:
        p = draw_path(data)
        why = draw_refusal(e, DR.file_sha(p) if p.exists() else "none")
        if why:
            raise SystemExit(why)
    return e, plan


def draw_song(pre, tag, start_of=None, space_of=None):
    """RANDOM_RULE's draws for one song (zero renders): the dial preset's start form (`board_search_run.choose_start`),
    the redraw set's specs (`full_controls.c1a_space`) and draw 0 with its ALTERNATES, each value in
    `knob_ceiling.fmt`'s form. `start_of`, `space_of` are the tests' seams."""
    from learn import board_tame as T
    from learn import knob_ceiling as K
    from learn import local_objective as LO

    if start_of is None:
        from learn import board_search_run as BSR

        start_of = BSR.choose_start
    if space_of is None:
        from learn import full_controls as F
        from learn import scratch_search as SS

        def space_of(amp, start):
            return [SS.dim_spec(d) for d in F.c1a_space(amp, start)]
    form, start, bad = start_of(pre["settings"], pre["amp"])
    if form is None:
        return {"form": None, "why": bad, "amp": pre["amp"], "cls": pre["cls"]}
    specs = redraw_specs(space_of(pre["amp"], start))
    names = [f"{x['module']}/{x['key']}" for x in specs]
    draws = []
    for k in range(1 + ALTERNATES):
        u = random_units(names, tag, k)
        draws.append({n: K.fmt(T.dim_of(x).from_unit(u[n])) for n, x in zip(names, specs)})
    return {"form": form, "amp": pre["amp"], "cls": pre["cls"], "start": LO.sdict(start), "specs": specs,
            "draws": draws}


def draw_guard(data=None, entry=None, code=None):
    """The draw's guards (it is sealed WITH the freeze, so it cannot wait for the freeze's seal): this declaration and
    growth_end on origin/main, the code clean on origin/main, freeze.json on disk. -> (entry, freeze.json's body, the
    commit)."""
    from learn import board_dial_run as DR
    from learn import board_tame_run as TR
    from learn import product_parity as PP

    e = PP.main_entry() if entry is None else entry
    why = declared_refusal(e)
    if why:
        raise SystemExit(why)
    if not D.growth_end_state(e):
        raise SystemExit(f"origin/main's ledger has no {D.KEY_GROWTH_END}")
    on, dirty, head = TR.code_state() if code is None else code
    why = TR.code_refusal(on, dirty)
    if why:
        raise SystemExit(why)
    fz = DR.freeze_paths(data)[0]
    if not fz.exists():
        raise SystemExit(f"no {fz}: the freeze first")
    return e, DR.read(fz), head


def do_draw(data=None, entry=None, code=None, start_of=None, space_of=None):
    """draw.json, once (zero renders): DRAW_RULE for all 43 songs, each dial preset checked against freeze.json's pick
    record. -> (doc, sha256)."""
    from learn import board_dial_run as DR

    _, freeze, head = draw_guard(data, entry, code)
    songs = {}
    for s, t in DR.built_songs(data) + DR.released_songs():
        src = DR.dial_source(s, t, data)
        pick_rec = (freeze.get("picks") or {}).get(f"{DR.pick_kind(s)}-{t}") or {}
        if not src.exists() or pick_rec.get("sha256") != DR.file_sha(src):
            raise SystemExit(f"{s}/{t}: the freeze pick's preset is not the one freeze.json names")
        songs[DR.song_key(s, t)] = {**draw_song(DR.read(src), t, start_of, space_of), "dial_sha256": DR.file_sha(src)}
    if len(songs) != 43:
        raise SystemExit(f"{len(songs)} songs, not the 43 (32 built, 11 released)")
    doc = {"schema": "board-multi-draw-1", "rule": RANDOM_RULE, "draw_rule": DRAW_RULE, "seed": seed_str("<tag>", "<k>"),
           "freeze_sha256": DR.file_sha(DR.freeze_paths(data)[0]), "commit": head, "songs": songs, "renders": 0,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    sha = save_once(draw_path(data), doc, data)
    return doc, sha


def draw_matches_plan(draw, plan):
    """(Pure.) The draw was made from the freeze the plan ran on, and each song's dial preset is the plan's."""
    if draw.get("freeze_sha256") != plan.get("freeze_sha256"):
        return "draw.json was made from another freeze.json than plan.json's"
    bad = sorted(k for k, sp in plan["songs"].items() if (draw["songs"].get(k) or {}).get("dial_sha256")
                 != sp["dial"]["sha256"])
    return f"draw.json's dial presets are not the plan's: {bad[:5]}" if bad else None


def candidates_of(s, t, plan, data=None, part="built", with_random=True):
    """{start: (board doc, amp, cls)} of song t's finished presets: the dial folder's output, brd-tame's sealed preset
    (checked against the plan's sealed sha256, amendment 9), the random folder's output when it ran."""
    from learn import board_dial_run as DR

    sp = plan["songs"][DR.song_key(s, t)]
    route = DR.read(DR.folder("dial", s, t, data) / "route.json")
    if route is None:
        raise SystemExit(f"{s}/{t}: the dial run has not run")
    out = {"dial": (DR.output_doc(route), route.get("amp"), route.get("cls"))}
    tp = DR.tame_source(s, t, data)
    if DR.file_sha(tp) != sp["tame"]["sha256"]:
        raise SystemExit(f"{s}/{t}: brd-tame's preset is not the sealed one (amendment 9)")
    tame = DR.read(tp)
    out["model"] = (DR.bare(tame), tame.get("amp"), tame.get("cls"))
    rr = DR.read(random_folder(part, s, t, data) / "route.json")
    if with_random and rr is not None and rr.get("route") == "rebuild":       # a fallback is the unsearched dial preset
        out["random"] = (DR.output_doc(rr), rr.get("amp"), rr.get("cls"))
    return out


def random_route(part, s, t, data=None):
    """The random start's outcome for song t: 'rebuild' (a candidate), the fallback's route and reason, or 'none' (every
    draw quiet, or no start form)."""
    from learn import board_dial_run as DR

    rec = DR.read(song_dir(part, s, t, data) / "random.json") or {}
    if not rec.get("ran"):
        return {"route": "none", "reason": rec.get("why")}
    return {"route": rec.get("route"), "reason": rec.get("reason")}


def rescore(s, t, cands, data=None, make=None):
    """PICK_RULE's re-scores (renders: one fresh process primed with the dial's output, 1 render a distinct candidate
    plus the prime). -> ({start: value}, renders)."""
    from learn import board as B
    from learn import board_dial_run as DR
    from learn import board_rebuild as RB
    from learn import board_search_run as BSR
    from learn import board_tame_run as TR
    from learn import product_rebuild as PR

    why = wet_refusal({st: doc for st, (doc, _, _) in cands.items()})
    if why:
        raise SystemExit(f"{s}/{t}: {why}")
    d = DR.folder("dial", s, t, data)
    _, x32, ref, _, _, _ = PR.search_inputs(d)
    dial_doc, amp, _ = cands["dial"]
    judge = BSR.j0_judge(x32, ref, RB.LAG, B.SEARCH_HALF)
    ev = TR.Evaluator(make, x32, dial_doc["select"], judge, TR.canon_of(amp), dial_doc["settings"], cache={})
    try:
        vals = {st: ev(doc["settings"])["value"] for st, (doc, a, _) in cands.items()
                if int(doc["select"]) == int(dial_doc["select"]) and a == amp}
    finally:
        ev.close()
    return vals, ev.renders


def pick_song(s, t, cands, values):
    """(Pure.) The song's pick record from its candidates and re-scores."""
    dial_doc, amp, cls = cands["dial"]
    ok = {st: eligible(a, c, amp, cls) for st, (_, a, c) in cands.items()}
    p = pick(values, ok)
    return {"set": s, "tag": t, "values": values, "ok": ok, "pick": p["pick"], "ln": p["ln"], "why": p["why"],
            "subsets": subset_picks(values, ok), "amps": {st: a for st, (_, a, _) in cands.items()},
            "classes": {st: c for st, (_, _, c) in cands.items()}}


def do_pick2(data=None, make=None, log=print, entry=None, code=None):
    """Phase 5: the two-start pick on the 11 released songs (renders), picks2.json once."""
    from learn import board_dial_run as DR
    from learn import board_tame_run as TR

    _, plan = guard(data, entry, code)
    mk = make or TR.path_gate(plan)
    songs, renders = {}, 0
    for s, t in plan["released"]:
        cands = candidates_of(s, t, plan, data, with_random=False)
        ok = {st: eligible(a, c, cands["dial"][1], cands["dial"][2]) for st, (_, a, c) in cands.items()}
        vals, n = rescore(s, t, {st: v for st, v in cands.items() if ok[st]}, data, mk)
        renders += n
        songs[t] = {**pick_song(s, t, cands, vals), "docs": {st: DR.doc_sha(doc) for st, (doc, _, _) in cands.items()}}
        log(f"PICK2 {s}/{t}: {songs[t]['pick']} ({songs[t]['why']})")
    doc = {"schema": "board-multi-picks2-1", "rule": PICK_RULE, "songs": songs, "renders": renders,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    sha = save_once(picks2_path(data), doc, data)
    return doc, sha


def reference_of(draw_song):
    """The trim-back's reference for a random start: the dial preset's start form (RANDOM_RULE)."""
    return dict(draw_song["start"])


class trim_toward:
    """RANDOM_RULE's wrap of `board_tame_run.trim_rung` (never edited): inside the block its `start` argument is the
    reference, so the trim-back reverts toward the dial preset's start form."""

    def __init__(self, reference):
        self.reference = dict(reference)

    def __enter__(self):
        from learn import board_tame_run as TR

        self.orig = TR.trim_rung
        ref = self.reference

        def wrapped(mk, x32, sel, judge, canon, prime, cache, shipped, start, *a, **k):
            return self.orig(mk, x32, sel, judge, canon, prime, cache, shipped, dict(ref), *a, **k)
        TR.trim_rung = wrapped
        return self

    def __exit__(self, *exc):
        from learn import board_tame_run as TR

        TR.trim_rung = self.orig
        return False


def quiet_refusal(own, dial_level):
    """(Pure apart from product_rebuild's.) RANDOM_RULE's quiet start: silent, or off the product's level condition."""
    from learn import board_tame_run as TR
    from learn import product_rebuild as PR

    why = PR.silent_refusal(own["lufs"])
    if why:
        return why
    ok, extra = TR.level_ok(own, dial_level)
    return None if ok else f"the level condition misses by {extra:+.2f} dB"


def start_settings(draw_song, k, canon=None):
    """Draw k's start ({"module/key": value}): the dial preset's start form with the redraw set's values, in the
    search's canonical form (`full_controls.make_canon(amp)`; `canon` is the tests' seam)."""
    from learn import local_objective as LO

    x = LO.tdict({**draw_song["start"], **draw_song["draws"][k]})
    if canon is None:
        from learn import full_controls as F

        canon = F.make_canon(draw_song["amp"])
    return LO.sdict(canon(x))


def random_song(part, s, t, plan, draw, data=None, make=None, lists=None, log=print, chain=None, loud=None,
                canon=None, carrier=None):
    """One song's random start (renders): its folder (the dial folder's files, its carrier checked equal), the quiet
    check in order over the sealed draws, then board_one.chain with the search seam and the trim wrap. Writes
    random.json once. -> renders."""
    from learn import board_dial_run as DR
    from learn import board_one as O
    from learn import board_tame_run as TR
    from learn import local_objective as LO
    from learn import product_rebuild as PR

    out = song_dir(part, s, t, data) / "random.json"
    if out.exists():
        return 0
    ds = draw["songs"][DR.song_key(s, t)]
    src, d = DR.folder("dial", s, t, data), random_folder(part, s, t, data)
    if ds.get("form") is None:
        save_once(out, {"set": s, "tag": t, "ran": False, "why": "no start form", "renders": 0}, data)
        return 0
    d.mkdir(parents=True, exist_ok=True)
    for n in ("window.npz", "window.json", "preset.json", "rebuilt.npy", "rebuild.json"):
        if not (d / n).exists():
            (d / n).write_bytes((src / n).read_bytes())
    pre = DR.read(d / "preset.json")
    dial = DR.read(src / "carrier.json")
    kw = {"placement": CP.reading_of(dial)} if carrier is None else {}          # held to it, so read as it was read
    cj = (carrier or PR.do_carrier)(d, levelling=PR.LEVELLING[pre["cls"]], **kw)
    if cj.get("carrier_sha256") != dial.get("carrier_sha256"):
        raise SystemExit(f"{s}/{t}: the random folder's carrier is not the dial folder's")
    loud = loud or TR.loudness
    dial_level = loud(make, pre["select"], pre["settings"], pre["amp"], pre["cls"])
    renders, tried, chosen = dial_level["renders"], [], None
    for k in range(len(ds["draws"])):
        st = start_settings(ds, k, canon)
        own = loud(make, pre["select"], {**pre["settings"], **st}, pre["amp"], pre["cls"])
        renders += own["renders"]
        why = quiet_refusal(own, dial_level)
        tried.append({"draw": k, "refused": why, "level": own})
        if why is None:
            chosen = k
            break
    if chosen is None:
        save_once(out, {"set": s, "tag": t, "ran": False, "why": "every draw quiet or silent", "tried": tried,
                        "renders": renders}, data)
        return renders
    start = LO.tdict(start_settings(ds, chosen, canon))

    def seam(d_, part_, x32, ref, _start, stem, make_, lists_, log_):
        return O.product_search(d_, part_, x32, ref, start, stem, make_, lists_, log_)
    with trim_toward(reference_of(ds)):
        route = (chain or O.chain)(d, PR.LEVELLING[pre["cls"]], make=make, lists=lists, log=log, search=seam)
    n = DR.route_renders(route)
    save_once(out, {"set": s, "tag": t, "ran": True, "draw": chosen, "tried": tried, "route": route["route"],
                    "reason": route.get("reason"), "renders": renders + n,
                    "route_sha256": DR.file_sha(d / "route.json")}, data)
    log(f"RANDOM {s}/{t}: draw {chosen}; {route['route']}; {renders + n} renders")
    return renders + n


def built_song(s, t, plan, draw, data=None, make=None, lists=None, log=print, chain=None, loud=None,
               score_parts=None):
    """Phase 6 on one built song (renders): the random start, the three-start re-score and pick, the random preset
    through the true DI (DKS's scorer; 2 renders unless equal to a scored row). msb.json once. -> renders."""
    from learn import audibility_measure as AM
    from learn import board_dial_run as DR
    from learn import board_realamp_run as RAR
    from learn import board_tame_built as TB

    out = song_dir("built", s, t, data) / "msb.json"
    if out.exists():
        return 0
    sc = DR.read(DR.score_path(s, t, data))
    if sc is None:
        raise SystemExit(f"{s}/{t}: DKS's score first")
    n = random_song("built", s, t, plan, draw, data, make, lists, log, chain, loud)
    cands = candidates_of(s, t, plan, data, "built")
    ok = {st: eligible(a, c, cands["dial"][1], cands["dial"][2]) for st, (_, a, c) in cands.items()}
    vals, r = rescore(s, t, {st: v for st, v in cands.items() if ok[st]}, data, make)
    n += r
    rec = pick_song(s, t, cands, vals)
    j0 = {"dial": sc["rows"][DR.DIAL_ROW]["j0"], "model": sc["rows"][DR.TAME_ROW]["j0"], "random": None}
    shas = {st: DR.doc_sha(doc) for st, (doc, _, _) in cands.items()}
    if "random" in cands:
        same = next((st for st in ("dial", "model") if shas[st] == shas["random"]), None)
        if same:
            j0["random"] = j0[same]
        else:
            di, judge = TB.scorer(s, t, data) if score_parts is None else score_parts
            y, _ = RAR.render_card(di, cands["random"][0], make)
            n += 2
            j0["random"] = dict(judge(y))
            j0["random_render_sha256"] = AM.audio_sha(y)
    save_once(out, {"schema": "board-multi-msb-1", **rec, "j0": j0, "docs": shas, "control_ok": sc["control"]["ok"],
                    "random_route": random_route("built", s, t, data),
                    "cls": sc["cls"], "renders": n, "time": time.strftime("%Y-%m-%d %H:%M:%S")}, data)
    return n


def do_random(part, shard, data=None, make=None, lists=None, log=print, entry=None, code=None, chain=None, loud=None,
              checks=None, score_parts=None):
    """Phase 6 (part 'built') or Phase 8 (part 'released', gated on the MSB cell) on this shard. -> renders."""
    from learn import board_dial_run as DR
    from learn import board_tame_run as TR

    e, plan = guard(data, entry, code, draw=True)
    if part == "released":
        why = phase8_refusal(e)
        if why:
            raise SystemExit(why)
    draw = DR.read(draw_path(data))
    why = draw_matches_plan(draw, plan)
    if why:
        raise SystemExit(why)
    mk = make or TR.path_gate(plan)
    total = 0
    for s, t in DR.mine(plan[part], shard):
        (checks or (lambda: DR.song_checks(s, t, plan, data)))()
        if part == "built":
            total += built_song(s, t, plan, draw, data, mk, lists, log, chain, loud, score_parts)
        else:
            total += released_song(s, t, plan, draw, data, mk, lists, log, chain, loud)
    return total


def released_song(s, t, plan, draw, data=None, make=None, lists=None, log=print, chain=None, loud=None):
    """Phase 8 on one released song (renders): the random start, then the three-start re-score and pick. pick3.json
    once. -> renders."""
    out = song_dir("released", s, t, data) / "pick3.json"
    if out.exists():
        return 0
    n = random_song("released", s, t, plan, draw, data, make, lists, log, chain, loud)
    cands = candidates_of(s, t, plan, data, "released")
    ok = {st: eligible(a, c, cands["dial"][1], cands["dial"][2]) for st, (_, a, c) in cands.items()}
    vals, r = rescore(s, t, {st: v for st, v in cands.items() if ok[st]}, data, make)
    from learn import board_dial_run as DR

    save_once(out, {"schema": "board-multi-pick3-1", **pick_song(s, t, cands, vals),
                    "random_route": random_route("released", s, t, data),
                    "docs": {st: DR.doc_sha(doc) for st, (doc, _, _) in cands.items()}, "renders": n + r}, data)
    return n + r


def do_records(data=None):
    """records.json (once, zero renders): every built song's msb.json and random.json sha256, the renders."""
    from learn import board_dial_run as DR

    plan = DR.the_plan(data)
    files, renders, miss = {}, 0, []
    for s, t in plan["built"]:
        sd = song_dir("built", s, t, data)
        if not (sd / "msb.json").exists():
            miss.append(f"{s}/{t}")
            continue
        for p in sorted([sd / "msb.json", sd / "random.json"] + ([sd / "product" / "route.json"]
                                                                 if (sd / "product" / "route.json").exists() else [])):
            files[str(p.relative_to(mroot(data)))] = DR.file_sha(p)
        renders += int(DR.read(sd / "msb.json")["renders"])
    if miss:
        raise SystemExit(f"{len(miss)} built songs not run yet: {miss[:5]}")
    doc = {"schema": "board-multi-records-1", "draw_sha256": DR.file_sha(draw_path(data)), "files": files,
           "renders": renders, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    return doc, save_once(records_path(data), doc, data)


def msb_songs(plan, data=None):
    from learn import board_dial_run as DR

    out = {}
    for s, t in plan["built"]:
        m = DR.read(song_dir("built", s, t, data) / "msb.json")
        out[t] = {"cls": m["cls"], "control_ok": m["control_ok"], "j0": m["j0"], "values": m["values"], "ok": m["ok"],
                  "random_route": m["random_route"]}
    return out


def do_outcome(data=None, entry=None, sessions=None, tq=None):
    """The MSB read, outcome.json once (zero renders), after phase_board_multi_built holds records.json's sha256."""
    from learn import board_dial_run as DR
    from learn import product_parity as PP
    from learn import product_stock as S

    e = PP.main_entry() if entry is None else entry
    rec = (e or {}).get(KEY_BUILT) or {}
    sha = DR.file_sha(records_path(data)) if records_path(data).exists() else None
    if not rec.get("sha256") or rec["sha256"] != sha:
        raise SystemExit(f"origin/main's {KEY_BUILT} does not hold records.json's sha256")
    r = DR.read(records_path(data))
    bad = [k for k, v in r["files"].items() if DR.file_sha(mroot(data) / k) != v]
    if bad:
        raise SystemExit(f"records changed after records.json: {bad[:5]}")
    body = msb_read(msb_songs(DR.the_plan(data), data), S.sessions_of(data) if sessions is None else sessions, tq)
    doc = {"schema": "board-multi-outcome-1", "records_sha256": sha, **body, "rule": MSB_RULE,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    return doc, save_once(outcome_path(data), doc, data)


# --- the command line ----------------------------------------------------------------------------------------------------------

def main(argv=None):
    from learn import board_dial_run as DR

    ap = argparse.ArgumentParser(prog="learn.board_multi", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("table")
    sub.add_parser("declare")
    for c in ("draw", "pick2", "random", "records", "outcome"):
        p = sub.add_parser(c)
        p.add_argument("--data-dir", default=None)
        if c == "random":
            p.add_argument("--part", choices=("built", "released"), required=True)
            p.add_argument("--shard", type=DR.shard, default=(0, 1), help="k/n, at most 3 at once (the render rule)")
    a = ap.parse_args(argv)
    log = lambda m: print(m, flush=True)                                                          # noqa: E731
    if a.cmd == "table":
        for name, why in table_report().items():
            print(f"{name}_TABLE: {why or 'passes its guard'}")
    elif a.cmd == "declare":
        print(json.dumps({KEY: declaration()}, indent=1, ensure_ascii=False))
    elif a.cmd == "draw":
        doc, sha = do_draw(a.data_dir)
        print(f"DRAW: {len(doc['songs'])} songs; for {KEY_DRAW}: sha256 {sha}")
    elif a.cmd == "pick2":
        doc, sha = do_pick2(a.data_dir, log=log)
        print(f"PICK2: {doc['renders']} renders; sha256 {sha}")
    elif a.cmd == "random":
        t0 = time.time()
        n = do_random(a.part, a.shard, a.data_dir, log=log)
        log(f"DONE random {a.part} {a.shard[0]}/{a.shard[1]}: {n} renders, {time.time() - t0:.0f} s")
    elif a.cmd == "records":
        guard(a.data_dir)
        doc, sha = do_records(a.data_dir)
        print(f"RECORDS: {len(doc['files'])} files, {doc['renders']} renders; for {KEY_BUILT}: sha256 {sha}")
    else:
        doc, sha = do_outcome(a.data_dir)
        print(json.dumps({"code": doc["code"], "sha256": sha}))


if __name__ == "__main__":
    main()
