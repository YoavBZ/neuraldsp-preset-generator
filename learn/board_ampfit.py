"""brd-ampfit: the amp picked on the song's own rebuilt guitar (the brd-ampfit plan, 2026-12-09, planner; its review
PASS WITH AMENDMENTS, the binding B1-B7 all accepted, the non-binding N1, N2 and N4 taken; ledger `board`
`phase_board_ampfit`). U0: the declaration and the pure parts. Standard library at import.

The product's rebuild route searches every setting but the amp (`product_rebuild.search_inputs` takes the start's amp).
The amp comes from the stock-DI pick (`product_path.pick_amp`), which flips with the stock DI on about half the songs.
brd-ampfit keeps the product's stages up to the carrier, then searches each amp from that amp's start (the model's
answer on the amp with the loudness step's output gain, `forced_preset`) through the song's own carrier with
`product_rebuild.do_search` unchanged, and keeps the amp a picker names (`pick`). Fallback songs (no carrier) and an
opponent amp whose search refused keep the opponent's preset.

The steps (the runner is `learn/board_ampfit_run.py`; the grid's page, B4, is `learn/board_ampfit_gridpage.py`):
- ampfit-n3 (zero renders): the swap's sealed and audited S3 outcome, read for its changed-amp searched songs (AFN).
  Never a stop by itself unless AFN-against holds on at least 6 songs or both classes (B1).
- the grid (AFG): every amp searched on the 21 routed sealed parity songs; each searched preset through the true DI;
  both opponents (the product with the old stock, and the swap's entry) read from the one grid (N1).
- on AFG-thin, AFG-lean or AFG-open: the user, offered the grid page `brdg-1` (B4: about 4 to 6 renders a song, one
  sitting) with own-value frozen before the grid; on AFG-candidate: the freeze (B6), the census and the fresh page
  `brdn-1` (U3, U4: later code).

Every number is by the score (J0, half B, through the true DI) unless heard. Records stay under <data>/board-ampfit/;
git gets tags, counts, codes and sha256 only.
"""

from __future__ import annotations

import json
import math

from learn import board as B
from learn import product_stock as S

# --- names (grepped free in docs, learn, scripts, tests and the ledger before use, 2026-12-09) --------------------------------

PHASE = "phase_board_ampfit"
KEY_N3 = PHASE + "_n3"                    # ampfit-n3's AFN code and numbers (zero renders)
KEY_PLAN = PHASE + "_plan"                # the grid's plan.json (a hash PR merged before any search)
KEY_OUTCOME = PHASE + "_outcome"          # the grid's outcome.json (AFG), after the audit
KEY_FREEZE = PHASE + "_freeze"            # B6's freeze, sealed before the census (U3)
KEY_PAGE_DRAW = PHASE + "_page_draw"      # brdn-1's draw (U3)
KEY_GRIDPAGE_DRAW = PHASE + "_gridpage_draw"          # B4: brdg-1's songs and the user's yes
KEY_GRIDPAGE_ENTRIES = PHASE + "_gridpage_entries"    # B4: brdg-1's two entries, sealed before any card render
ENTRY = "brd-ampfit"
READ = "brdn-1"                           # the fresh page (U4)
READ_GRID = "brdg-1"                      # B4: the grid's changed-amp songs, heard (this PR's page path)
ROOT_DIR = "board-ampfit"
OPP_PROD, OPP_OPEN = S.OPPONENT, S.ENTRY  # the product on the old stock (0.7.133) and the swap's entry (the new stock)
OPPONENTS = (OPP_PROD, OPP_OPEN)
AMPS = S.AMPS
CLASSES = S.CLASSES

# --- the reads (the house's) ------------------------------------------------------------------------------------------------

WITHIN_LN = S.WITHIN_LN                   # an interval inside +-0.05 reads "not readable by the score"
SONG_LN = S.SONG_LN                       # songs beyond +-0.10 each way are counted
PASS_LN = S.PASS_LN                       # "passes": decided better with the mean at -0.10 or beyond
BAND_LN = 0.05                            # own-value leaves the opponent's amp only beyond this, in ln (the judge's band)
AFN_MIN = 3                               # B5: under 3 songs no interval is read (AFN-none's text)
AFN_AGAINST_MIN = 6                       # B1: AFN-against stops only on at least 6 songs, or both classes present
AFG_THIN_MAX = 2                          # B5: 1 or 2 changed songs read AFG-thin (no interval)
FREEZE_MIN_CHANGED = 3                    # B6: a beside picker needs at least 3 changed songs to be frozen
CONTROL_REL = S.CONTROL_REL               # a sealed preset's card against its sealed J0, relative
GAIN_CHECK_LN = 0.01                      # N1 (code review N-c): the swap's own preset against the grid's, flagged above

# --- the pickers (declared before any render; own-value is primary) --------------------------------------------------------

PRIMARY = "own-value"
PICKERS = (
    {"name": "own-value", "role": "primary", "input": "value", "band_ln": BAND_LN,
     "rule": ("the amp with the lowest final search value (`route.json`'s final_value: the carrier against the stem, the "
              "search half); it leaves the opponent's amp only when ln(value of the opponent's amp / value of the "
              "best) exceeds 0.05: inside that band the judge cannot read the difference"),
     "product_cost": "2 more searches a song (about 528 renders, about +9 min at 276 s a search)"},
    {"name": "own-value-0", "role": "beside", "input": "value", "band_ln": 0.0,
     "rule": "the plain lowest final search value, no band (shows what the band cost)",
     "product_cost": "the same as own-value"},
    {"name": "own-start", "role": "beside", "input": "start", "band_ln": 0.0,
     "rule": ("the lowest start value: each amp's start (the model's answer with its output gain) through the carrier, "
              "before any search (`start.json`'s value)"),
     "product_cost": "6 renders (2 a start), then one search on the amp it names"},
    {"name": "own-feat", "role": "beside", "input": "feat", "band_ln": 0.0,
     "rule": ("the product's own cosine (`product_path.pick_amp` on `product_path._feats`) with each amp's model "
              "answer rendered through the carrier instead of the stock DIs"),
     "product_cost": "3 renders, then one search on the amp it names"},
    {"name": "own-value-at-50", "role": "beside", "input": "at50", "band_ln": BAND_LN,
     "rule": ("own-value read at the search's 50-render checkpoint (`search.json`'s checkpoints, step 1's incumbent, "
              "the search half), the same 0.05 band (N2)"),
     "product_cost": "about 50 renders a further amp, then the rest of one search (about +2 min)"},
    {"name": "own-value-at-100", "role": "beside", "input": "at100", "band_ln": BAND_LN,
     "rule": "own-value read at the 100-render checkpoint, the same 0.05 band (N2)",
     "product_cost": "about 100 renders a further amp, then the rest of one search"},
)
PICKER_NAMES = tuple(p["name"] for p in PICKERS)
TIE_RULE = ("on an exact tie the opponent's amp stays; between two other amps the earlier in AMPS order "
            "(pr12, sw50r, ac20)")
UNAVAILABLE_RULE = ("an amp whose search refused (route 'model': start_forms, start_score, start_miss, time_effects) or "
                    "whose picker input is missing or not finite and positive is not a candidate; a song with no carrier "
                    "(a carrier or rebuild fallback) and a song whose opponent amp has no searched value keep the "
                    "opponent's preset (as today)")
FREEZE_RULE = ("B6, for the fresh page only: the entry's picker is own-value, unless a beside picker with at least 3 "
               "changed songs has a mean over all 21 routed songs (unchanged songs at 0) lower than own-value's by more "
               "than own-value's 90% half-width over the same 21; then the lowest such picker is frozen instead, and "
               "the hand-back says it was chosen in sample. Pickers the user's D1 rules out are left out. Never on "
               "changed-song means alone. The grid page brdg-1 (B4) always plays own-value, frozen before the grid")
CLASS_GATE = ("declared now: if the cell is AFG-candidate or AFG-lean and one class's own mean (own-value, all songs of "
              "the class, unchanged at 0) is above 0, the page and any product change take the other class only; the "
              "page tests that choice on fresh songs")
TIER_RULE = (
    "the fresh page's songs by tier (U3's census prints the supply and the projection; nothing is picked by hand): "
    "1. the fold-2 DI files outside the screen, each a new song by brdd-1's rule (a new true preset from another DI "
    "file's label, true amps balanced three ways a class, a new backing session); 2. brdd-1's crunch DI files, each "
    "with a new true preset and a new backing session, flagged 'DI seen by the screen' and read apart; the B7 "
    "deciding share is also reported without tier 2; 3. the real-amp crunch songs taken in for brda-1 and never on a "
    "page (less the scope page's drops): true DIs, read apart; 4. route 3's sealed DI files only on the user's "
    "release (D3). Out: the clean fold-0 files (the product's rebuild net saw those DIs). The tier-1 crunch DI files "
    "that selected the LUFS-only carrier are flagged seen by the carrier choice (N10)")
HOME_GROUND = (
    "B7: every built song's true preset is one of brd-model's training labels, so the model's answer on the true amp "
    "may start near the truth and the true-amp search gets a head start; that inflates own-value on built songs, "
    "crunch most of all, where the opponent's amp is usually wrong. Leak-free songs: the grid's 8 clean real-amp songs "
    "and the fresh page's tier-3 real-amp crunch songs, reported as their own row in the grid, both pages and the "
    "board row. A heard win resting on built songs alone carries 'home ground: truths are model training labels' in "
    "the board row and in D5's text")
GAIN_NOTE = (
    "N4: 'and its gain' is read as the output gain, which stays on the loudness step for the kept amp: J0 is level-free "
    "and the cards are loudness-matched, so the board cannot judge a gain taken on the rebuilt DI; the amp's own gain "
    "and drive controls are searched. Beside: the kept amp's level gap to the factory start S on its amp through the "
    "true DI (SDL style), where an S card exists")
STOCK_RULE = (
    "N1: the grid does not wait for the swap's adoption or D-a. Every start takes its output gain from the sealed stock "
    "renders (`renders.json`) and the table that reproduces the sealed picks (the live s-table, or its Cambridge copy "
    "once the swap has adopted); a forced start for the sealed amp must reproduce the sealed preset.json body and "
    "start_sha256 on every routed song, else the plan refuses. The stock and model data now (`product_stock.stock_now`) "
    "are recorded at plan time and checked before every search and card: a change is AFG-stopped. Both opponents are "
    "read from the one grid: the old stock's product amp (the sealed pick) and the swap's (its sealed _answers' new "
    "amp), the latter's preset differing from the grid's on that amp only through the start's output gain, which J0 "
    "does not see when the swap's B3 passed. The deciding opponent is the product at outcome time: the swap's entry "
    "once its adoption is sealed on origin/main (and only with its B3 (a) passed, else AFG-stopped), else the old "
    "product; the other is beside. With the swap's entry live, the gain check (the swap's own new-preset J0 against "
    "the grid's on the same amp, half B) is a flagged control: a song beyond 0.01 in ln is named in the outcome and "
    "the hand-back (the grid's preset then stands in for the swap's less exactly than declared)")


# --- the tables ---------------------------------------------------------------------------------------------------------------

AFN_TABLE = (
    {"code": "AFN-none", "when": ("the swap's sealed S3 outcome gives fewer than 3 changed-amp songs searched on both "
                                  "amps with both cards (B5)"),
     "then": ("no free read: each song's numbers are printed (1 or 2 songs), no interval; the grid runs on this plan's "
              "own case; say so")},
    {"code": "AFN-against", "when": ("'take the lower value' is decided worse than the old amp (its 90% interval "
                                     "wholly above 0) on at least 6 songs or with both classes present (B1)"),
     "then": "the carrier's value misleads: stop before the grid and park; the hand-back gives every row"},
    {"code": "AFN-flat", "when": ("the two-amp bound's 90% interval has its lower end above -0.05 (even a perfect "
                                  "choice between the two stock-picked amps is not readable by the score)"),
     "then": ("a reported lean only, never a park (B1: ampfit-n3 sees only the two stock-picked amps, never pr12 on "
              "crunch nor sw50r on clean); the grid runs")},
    {"code": "AFN-go", "when": "anything else (an AFN-against on fewer than 6 songs and one class reads here, a lean)",
     "then": "the grid runs; ampfit-n3's numbers are reported as a lean only"},
)
AFN_CODES = tuple(c["code"] for c in AFN_TABLE)

AFG_TABLE = (
    {"code": "AFG-stopped", "when": ("a control fails: a sealed preset's card beyond 1e-3 relative of its sealed J0, a "
                                     "sealed file missing or changed (the manifest), the stock or the model data "
                                     "changed (mixed stock), a search input but the start not the sealed one, a "
                                     "needed search or card missing, or a technical stop"),
     "then": "fix and rerun; nothing is read"},
    {"code": "AFG-same", "when": "own-value changes the amp on no song",
     "then": "the entry equals the opponent: park, with the rows beside (the best amp by the truth, in sample)"},
    {"code": "AFG-thin", "when": "own-value changes the amp on 1 or 2 songs (B5: no interval is read)",
     "then": ("each song's d is reported, no interval; then the user (B4): the grid page brdg-1 on those songs (about 4 "
              "to 6 renders a song and one sitting), or park")},
    {"code": "AFG-worse", "when": "the 90% interval over the changed songs lies wholly above 0",
     "then": "drop: through the rebuilt DI own-value picks amps the score reads worse than the product's; no page"},
    {"code": "AFG-candidate", "when": "the interval lies wholly below 0 and the mean is at -0.10 or beyond (passes)",
     "then": "the freeze (B6, phase_board_ampfit_freeze), then the census and the fresh page brdn-1 (U3, U4)"},
    {"code": "AFG-flat", "when": "the interval lies inside +-0.05",
     "then": ("'not readable by the score, which is a coin flip for the ear under 0.05' (B3; the score has misread "
              "amps before). Park, no page; a heard changed amp on the swap's own page reopens it")},
    {"code": "AFG-lean", "when": "the mean is at -0.10 or beyond and the interval reaches 0",
     "then": ("undecided, not failed. The user (D2, B4): the grid page brdg-1 (about 100 renders, one sitting), the "
              "fresh page brdn-1 at the stated power (30k to 36k renders), or park")},
    {"code": "AFG-open", "when": "anything else",
     "then": ("undecided, not failed, never 'closed' (B3: the record's size, -0.05 to -0.08 against one other amp even "
              "with a perfect carrier, sits under the grid's resolution of about +-0.13). The user (B4): the grid page "
              "brdg-1 (about 100 renders, one sitting), or park with the effect size")},
)
AFG_CODES = tuple(c["code"] for c in AFG_TABLE)
AFG_TO_USER = ("AFG-thin", "AFG-lean", "AFG-open")        # B4: the grid page is offered to the user
AFG_PARK = ("AFG-same", "AFG-worse", "AFG-flat")

BRDN_TABLE = (
    {"code": "BRDN-void", "match": ({"stopped": True}, {"stopped": False, "read": False}),
     "when": "a technical stop, or under 85% of the first hearings answered (board.min_read)",
     "then": "fix or re-sit; the page is not read", "best": B.ROW_SECOND},
    {"code": "BRDN-above", "match": {"stopped": False, "read": True, "reading": B.HEARD_ABOVE},
     "when": "the share's 90% interval lies wholly above 0.5 (brd-ampfit heard above the product, the all row)",
     "then": ("brd-ampfit is the current best where it was read; the product change is the user's call (D5). B7: a "
              "win resting on built songs alone carries 'home ground: truths are model training labels'; the share "
              "without tier 2 is printed"), "best": B.ROW_FIRST},
    {"code": "BRDN-below", "match": {"stopped": False, "read": True, "reading": B.HEARD_BELOW},
     "when": "the share's 90% interval lies wholly below 0.5",
     "then": "drop; the amp stays on the stock pick", "best": B.ROW_SECOND},
    {"code": "BRDN-unknown", "match": {"stopped": False, "read": True, "reading": B.NOT_KNOWN},
     "when": "anything else (not known by ear)",
     "then": ("stays a candidate; the user chooses a second page (sized from the observed share, its supply named) or "
              "parks it. Never 'failed'"), "best": B.ROW_SECOND},
)
BRDN_CODES = tuple(c["code"] for c in BRDN_TABLE)

BRDG_TABLE = (
    {"code": "BRDG-void", "match": ({"stopped": True}, {"stopped": False, "read": False}),
     "when": "a technical stop, or under 85% of the first hearings answered (board.min_read)",
     "then": "fix or re-sit; the page is not read", "best": B.ROW_SECOND},
    {"code": "BRDG-above", "match": {"stopped": False, "read": True, "reading": B.HEARD_ABOVE},
     "when": ("brd-ampfit heard above the product on the grid's changed-amp songs (the all row, 90%, songs the "
              "clusters)"),
     "then": ("a heard lean on in-sample songs heard before (brdd-1, brda-1), most crunch songs one player's, B7's home "
              "ground on the built ones: not the board's current best yet. The user picks: the fresh page brdn-1 as "
              "the confirmation (D2), or the product change on this read (D5)"), "best": B.ROW_SECOND},
    {"code": "BRDG-below", "match": {"stopped": False, "read": True, "reading": B.HEARD_BELOW},
     "when": "brd-ampfit heard below the product on those songs",
     "then": "drop; the amp stays on the stock pick; the score beside and the clips are audited first",
     "best": B.ROW_SECOND},
    {"code": "BRDG-unknown", "match": {"stopped": False, "read": True, "reading": B.NOT_KNOWN},
     "when": "not known by ear",
     "then": ("undecided, not failed: the share, its interval and the power go to the user: the fresh page brdn-1, or "
              "park"), "best": B.ROW_SECOND},
)
BRDG_CODES = tuple(c["code"] for c in BRDG_TABLE)

USER_DECISIONS = (
    {"id": "D1", "question": "if it wins, may `generate` take about 9 more minutes a song (three searches)?",
     "when": "before the freeze", "recommendation": "yes if the page is to test own-value; else only a cheap picker"},
    {"id": "D2", "question": ("on AFG-lean: the grid page brdg-1 (B4, about 100 renders), the fresh page brdn-1 (30k to "
                              "36k renders) at the stated power, or park"),
     "when": "after the grid", "recommendation": "decide on the numbers then"},
    {"id": "D2-b", "question": "on AFG-thin or AFG-open (B4): the grid page brdg-1, or park with the effect size",
     "when": "after the grid", "recommendation": "the grid page: the cheapest heard read"},
    {"id": "D3", "question": "if the census is thin: release route 3's sealed DI files to brdn-1?",
     "when": "after the census", "recommendation": "only if the projected two-letter cards fall under 13"},
    {"id": "D4", "question": "sit brdn-1 (or brdg-1) and any new sessions' scope cards", "when": "at the page"},
    {"id": "D5", "question": "on BRDN-above (or brdg-1's above with the user's pick): switch the product, for the classes read",
     "when": "after the read"},
)


# --- the pure parts: the reads -----------------------------------------------------------------------------------------------

def t90(df):
    return S.t90(df)


def interval(lns, tq=None):
    """(Pure, given the t quantile.) `product_stock.interval` with the degrees of freedom stated (B5): n-1, or None
    under 2 songs."""
    out = S.interval(lns, tq)
    out["df"] = out["n"] - 1 if out["n"] >= 2 else None
    return out


def place(read):
    return S.place(read)


def cluster_interval(lns, clusters, tq=None):
    return S.cluster_interval(lns, clusters, tq)


def afn_code(n, both_classes, lower, bound_lo):
    """(Pure.) The one AFN_TABLE cell (first match wins). n: changed-amp searched songs with both cards; both_classes:
    clean and crunch both present; lower: `place` of "take the lower value"'s interval; bound_lo: the two-amp bound's
    lower 90% end (None when not read)."""
    if n < AFN_MIN:
        return "AFN-none"
    if lower["above"] and (n >= AFN_AGAINST_MIN or both_classes):
        return "AFN-against"
    if bound_lo is not None and bound_lo > -WITHIN_LN:
        return "AFN-flat"
    return "AFN-go"


def _places():
    return [{"above": a, "inside": i, "below": b} for a in (False, True) for i in (False, True)
            for b in (False, True) if not (a and b)]


def afn_states():
    """Every (n, both_classes, lower place, bound_lo) state the read can reach."""
    return [(n, c, p, lo) for n in (0, 1, 2, 3, 5, 6, 10) for c in (False, True) for p in _places()
            for lo in (None, -0.2, -0.05, -0.01)]


def afn_table_problems():
    """(Pure.) The AFN guard: every state hits one known cell and every cell is hit. -> [problems]."""
    out, hit = [], set()
    for st in afn_states():
        c = afn_code(*st)
        if c not in AFN_CODES:
            out.append(f"{st} -> unknown {c}")
        hit.add(c)
    return out + [f"{c} is never hit" for c in AFN_CODES if c not in hit]


def afg_code(stopped, n_changed, pl, mean):
    """(Pure.) The one AFG_TABLE cell (first match wins). n_changed: songs where own-value leaves the opponent's amp;
    pl: `place` of the 90% interval over them (df n-1); mean: their mean d."""
    if stopped:
        return "AFG-stopped"
    if n_changed == 0:
        return "AFG-same"
    if n_changed <= AFG_THIN_MAX:
        return "AFG-thin"
    if pl["above"]:
        return "AFG-worse"
    if pl["below"] and mean is not None and mean <= PASS_LN:
        return "AFG-candidate"
    if pl["inside"]:
        return "AFG-flat"
    if mean is not None and mean <= PASS_LN:
        return "AFG-lean"
    return "AFG-open"


def afg_states():
    """Every (stopped, n changed, place, mean) state (B5: n in 0, 1, 2 and 3 or more)."""
    return [(s, n, p, m) for s in (False, True) for n in (0, 1, 2, 3, 12) for p in _places()
            for m in (None, -0.3, -0.10, -0.07, 0.0, 0.2)]


def afg_table_problems():
    """(Pure.) The AFG guard: every state hits one known cell and every cell is hit. -> [problems]."""
    out, hit = [], set()
    for st in afg_states():
        c = afg_code(*st)
        if c not in AFG_CODES:
            out.append(f"{st} -> unknown {c}")
        hit.add(c)
    return out + [f"{c} is never hit" for c in AFG_CODES if c not in hit]


def page_states():
    """Every reachable state of a page table (BRDN, BRDG): a stop; a page not read or read, with each reading."""
    out = [{"stopped": True}]
    for r in (False, True):
        out += [{"stopped": False, "read": r, "reading": x} for x in B.READINGS]
    return out


def brdn_table_problems(table=BRDN_TABLE):
    return B.table_problems(table, (B.ROW_FIRST, B.ROW_SECOND), page_states())


def brdg_table_problems(table=BRDG_TABLE):
    return B.table_problems(table, (B.ROW_FIRST, B.ROW_SECOND), page_states())


def page_code(table, stopped=False, read=False, reading=B.NOT_KNOWN):
    """(Pure.) A page table's one cell."""
    state = {"stopped": True} if stopped else {"stopped": False, "read": bool(read), "reading": reading}
    return B.table_code(state, table)


def cell(table, code):
    return next(c for c in table if c["code"] == code)


# --- the pure parts: the pickers ---------------------------------------------------------------------------------------------

def picker(name):
    for p in PICKERS:
        if p["name"] == name:
            return p
    raise ValueError(f"no picker {name!r}")


def _usable(r, key):
    v = (r or {}).get(key)
    return bool((r or {}).get("searched")) and isinstance(v, (int, float)) and not isinstance(v, bool) and \
        math.isfinite(v) and v > 0


def pick(rows, name, opponent):
    """(Pure.) The amp picker `name` keeps for one song. rows: {amp: {searched, value, start, at50, at100, feat}} (an
    amp with no row, or `searched` False, was not searched or refused); opponent: the opponent's amp. A song with no
    rows (no carrier) or whose opponent amp has no usable input keeps the opponent's amp (UNAVAILABLE_RULE). The band
    is in ln of the input (a J0 value); TIE_RULE on ties."""
    p = picker(name)
    key, band = p["input"], p["band_ln"]
    rows = rows or {}
    if not _usable(rows.get(opponent), key):
        return opponent
    cands = [a for a in AMPS if _usable(rows.get(a), key)]
    best = min(cands, key=lambda a: (rows[a][key], a != opponent, AMPS.index(a)))
    if best == opponent:
        return opponent
    gain = math.log(rows[opponent][key] / rows[best][key])
    return best if gain > band else opponent


def d_of(j0, picked, opp_amp, half="B"):
    """(Pure.) d = ln(J0 of the picked amp's preset / J0 of the opponent's preset) on `half`, 0 where the picker keeps
    the opponent's amp; None when either card is missing or not finite and positive. j0: {amp: {"A": .., "B": ..}}."""
    if picked == opp_amp:
        return 0.0
    a, b = ((j0 or {}).get(picked) or {}).get(half), ((j0 or {}).get(opp_amp) or {}).get(half)
    if not all(isinstance(v, (int, float)) and math.isfinite(v) and v > 0 for v in (a, b)):
        return None
    return math.log(a / b)


def picker_read(songs, name, opp_amps, j0s, cls_of, sessions=None, tq=None):
    """(Pure, given the t quantile.) One picker against one opponent over the songs. songs: {tag: picker rows};
    opp_amps: {tag: the opponent's amp}; j0s: {tag: {amp: {A, B}}}. -> {picks, d, changed, changed_read, all_read,
    by_class, by_session, missing}. `changed_read` decides (own-value against the live opponent); the rest is beside."""
    picks, d, missing = {}, {}, []
    for t in songs:
        if t not in opp_amps:
            continue
        a = pick(songs[t], name, opp_amps[t])
        picks[t] = a
        v = d_of(j0s.get(t), a, opp_amps[t])
        if v is None:
            missing.append(t)
        else:
            d[t] = v
    changed = sorted(t for t in picks if picks[t] != opp_amps[t])
    out = {"picker": name, "picks": picks, "d": d, "changed": changed, "missing": sorted(missing),
           "changed_read": interval([d[t] for t in changed if t in d], tq),
           "all_read": interval([d[t] for t in picks if t in d], tq),
           "by_class": {c: {"all": interval([d[t] for t in picks if t in d and cls_of.get(t) == c], tq),
                            "changed": interval([d[t] for t in changed if t in d and cls_of.get(t) == c], tq)}
                        for c in CLASSES}}
    if sessions is not None:
        out["by_session"] = cluster_interval({t: d[t] for t in picks if t in d}, sessions, tq)
        out["changed_by_session"] = cluster_interval({t: d[t] for t in changed if t in d}, sessions, tq)
    return out


def best_by_truth(j0s, opp_amps, rows=None, tq=None):
    """(Pure.) Beside only, in sample and optimistic: per song the searched amp with the lowest J0 on half B against
    the opponent's. The most any amp picker could give."""
    d = {}
    for t, opp in opp_amps.items():
        cand = [a for a in AMPS if ((j0s.get(t) or {}).get(a) or {}).get("B") is not None
                and (rows is None or bool(((rows.get(t) or {}).get(a) or {}).get("searched")))]
        if opp not in cand:
            continue
        a = min(cand, key=lambda x: (j0s[t][x]["B"], x != opp, AMPS.index(x)))
        d[t] = d_of(j0s[t], a, opp)
    return {"d": d, "read": interval([v for v in d.values() if v is not None], tq),
            "note": "an oracle row: in sample, beside only, never deciding"}


def freeze(reads, allowed=None):
    """(Pure.) B6's freeze for the fresh page. reads: {picker: picker_read against the live opponent}; allowed: the
    pickers D1 allows (default all). -> {picker, in_sample, why}."""
    prim = reads[PRIMARY]["all_read"]
    allowed = set(PICKER_NAMES if allowed is None else allowed)
    if prim.get("mean") is None:
        return {"picker": PRIMARY, "in_sample": False, "why": "own-value has no all-songs read"}
    half = (prim["hi90"] - prim["mean"]) if prim.get("hi90") is not None and math.isfinite(prim["hi90"]) else math.inf
    best = None
    for p in PICKER_NAMES:
        if p == PRIMARY or p not in allowed or p not in reads:
            continue
        r = reads[p]
        m = r["all_read"].get("mean")
        if m is None or len(r["changed"]) < FREEZE_MIN_CHANGED:
            continue
        if m < prim["mean"] - half and (best is None or m < reads[best]["all_read"]["mean"]):
            best = p
    if best is None:
        return {"picker": PRIMARY, "in_sample": False, "why": "no beside picker beats own-value by its half-width"}
    return {"picker": best, "in_sample": True,
            "why": (f"{best}'s all-songs mean {reads[best]['all_read']['mean']:+.4f} lies below own-value's "
                    f"{prim['mean']:+.4f} by more than its 90% half-width {half:.4f}, on "
                    f"{len(reads[best]['changed'])} changed songs: chosen in sample")}


def class_gate(code, by_class):
    """(Pure.) CLASS_GATE: the classes the page and any product change take. by_class: {cls: own-value's all-songs read
    of the class}."""
    if code not in ("AFG-candidate", "AFG-lean"):
        return list(CLASSES)
    above = [c for c in CLASSES if ((by_class.get(c) or {}).get("all") or {}).get("mean") is not None
             and by_class[c]["all"]["mean"] > 0]
    return [c for c in CLASSES if c not in above] if len(above) == 1 else list(CLASSES)


def true_amp_counts(truth, picks):
    """(Pure.) Beside, crunch only: how often each picker's amp is the true amp. truth: {tag: amp}; picks: {name:
    {tag: amp}}."""
    return {n: {"n": sum(t in p for t in truth), "true": sum(p.get(t) == truth[t] for t in truth if t in p)}
            for n, p in picks.items()}


def level_gap_rows(lufs_kept, lufs_s):
    """(Pure.) N4 beside: per song |LUFS of the kept preset - LUFS of S on its amp| through the true DI, where both
    exist. lufs_kept: {tag: LUFS}; lufs_s: {tag: LUFS of S on the kept amp, or None}."""
    rows = {t: abs(lufs_kept[t] - lufs_s[t]) for t in lufs_kept if isinstance(lufs_s.get(t), (int, float))}
    vals = sorted(rows.values())
    med = (vals[len(vals) // 2] if len(vals) % 2 else (vals[len(vals) // 2 - 1] + vals[len(vals) // 2]) / 2) \
        if vals else None
    return {"songs": rows, "n": len(rows), "median_db": med, "within_1_db": sum(v <= 1.0 for v in vals),
            "within_2_db": sum(v <= 2.0 for v in vals)}


# --- the pure parts: the start, ampfit-n3 --------------------------------------------------------------------------------------

def forced_preset(ans, rec, table, amp, distances=None):
    """(Pure apart from `loudness_step`.) The start on `amp`: `product_path.cmd_pick`'s body with the amp forced
    (the model's answer on that amp, the loudness step's matched output gain on the stock renders `rec` and the
    table). distances: the sealed pick's (they are the same for every amp). For the sealed amp it equals the sealed
    preset.json body (time left out). -> preset.json's body without its time."""
    from learn import loudness_step as L

    if amp not in AMPS:
        raise ValueError(f"no amp {amp!r}")
    cls = ans["cls"]
    x = ans["answers"][amp]
    g0 = float(x["settings"][L.OUTPUT])
    gain, want, short = L.matched_gain(g0, table[amp][cls], rec["lufs"][amp])
    return {"amp": amp, "select": x["select"], "settings": L.with_output(x["settings"], gain),
            "distances": distances, "output_gain": {"from": g0, "to": gain, "wanted": want, "shortfall": short},
            "cls": cls}


def n3_rows(outcome, cards, routes):
    """(Pure.) ampfit-n3's rows from the swap's sealed S3 outcome: on each changed-amp song searched on both amps (the
    sealed route and the set's both 'rebuild'), both final search values and both true-DI J0s on half B (the swap's
    cards: 'old' brd-prod, 'new' the swap's entry). outcome: the swap's outcome.json; cards: its cards.json songs;
    routes: {tag: {"old": route.json, "new": route.json}}. -> {tag: {cls, amp_old, amp_new, value_old, value_new,
    j0_old, j0_new}}."""
    out = {}
    kinds = outcome.get("kinds") or {}
    for t in outcome.get("changed") or []:
        if kinds.get(t) != "search":
            continue
        ro, rn = (routes.get(t) or {}).get("old") or {}, (routes.get(t) or {}).get("new") or {}
        if ro.get("route") != "rebuild" or rn.get("route") != "rebuild":
            continue
        c = cards.get(t) or {}
        out[t] = {"cls": ro.get("cls"), "amp_old": ro.get("amp"), "amp_new": rn.get("amp"),
                  "value_old": ro.get("final_value"), "value_new": rn.get("final_value"),
                  "j0_old": ((c.get("old") or {}).get("j0") or {}).get("B"),
                  "j0_new": ((c.get("new") or {}).get("j0") or {}).get("B")}
    return out


def _pos(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v > 0


def n3_read(rows, tq=None):
    """(Pure, given the t quantile.) ampfit-n3's numbers and its AFN code: the size (mean |ln J0 new / J0 old|, counts
    beyond +-0.10), the direction (k of n where the lower value names the amp better through the truth; 'take the
    lower value' d against the old amp, with its interval), the bound (the better of the two by the truth, per song,
    d <= 0), by class. Beside only; B1's limits printed."""
    use = {t: r for t, r in rows.items() if all(_pos(r.get(k)) for k in ("value_old", "value_new", "j0_old", "j0_new"))}
    size = {t: math.log(r["j0_new"] / r["j0_old"]) for t, r in use.items()}
    lower = {t: (math.log(r["j0_new"] / r["j0_old"]) if r["value_new"] < r["value_old"] else 0.0)
             for t, r in use.items()}
    bound = {t: min(0.0, size[t]) for t in use}
    agree = {t: (r["value_new"] < r["value_old"]) == (r["j0_new"] < r["j0_old"]) for t, r in use.items()}
    classes = {r.get("cls") for r in use.values()}
    lower_read, bound_read = interval(list(lower.values()), tq), interval(list(bound.values()), tq)
    code = afn_code(len(use), set(CLASSES) <= classes, place(lower_read) if len(use) >= AFN_MIN else
                    {"above": False, "inside": False, "below": False},
                    bound_read.get("lo90") if len(use) >= AFN_MIN else None)
    against_lean = (len(use) >= AFN_MIN and place(lower_read)["above"] and code != "AFN-against")
    return {"code": code, "n": len(use), "songs": sorted(use), "left_out": sorted(set(rows) - set(use)),
            "size": {"mean_abs": (sum(abs(v) for v in size.values()) / len(size)) if size else None,
                     "beyond_plus": sum(v > SONG_LN for v in size.values()),
                     "beyond_minus": sum(v < -SONG_LN for v in size.values()), "d": size},
            "direction": {"agree": sum(agree.values()), "of": len(agree), "songs": agree, "lower": lower_read,
                          "lower_d": lower},
            "bound": {"read": bound_read, "d": bound}, "classes": sorted(c for c in classes if c),
            "against_lean": against_lean,
            "then": cell(AFN_TABLE, code)["then"],
            "limits": ("a lean at most (B1): its songs are selected (the stock pick is unstable there), it never covers "
                       "an amp neither stock picks (pr12 on crunch, sw50r on clean), n can be 0 to 2 (B5), and on built "
                       "crunch songs it inherits B7's home ground")}


# --- the outcome (pure) --------------------------------------------------------------------------------------------------------

def afg_outcome(plan, rows, j0s, controls, live, tq=None, feats=None, lufs_s=None):
    """(Pure, given the t quantile.) The grid's outcome. plan: the grid's plan.json (songs with cls, routed, amp_old,
    amp_open, session, truth_amp); rows: {tag: {amp: {searched, value, start, at50, at100}}} (routed songs);
    j0s: {tag: {amp: {A, B}}} from the cards; controls: [stop reasons] (empty when every control passed); live: the
    deciding opponent (OPP_PROD or OPP_OPEN); feats: {tag: {amp: cosine distance}} (own-feat, None where not read);
    lufs_s: {tag: {amp: LUFS of S through the true DI}} (N4, where the cards exist). -> the outcome body."""
    songs = plan["songs"]
    routed = [t for t in plan["order"] if songs[t].get("routed")]
    cls_of = {t: songs[t]["cls"] for t in plan["order"]}
    sess = {t: songs[t].get("session") or t for t in plan["order"]}
    full = {}
    for t in routed:
        full[t] = {a: dict(r) for a, r in (rows.get(t) or {}).items()}
        for a, v in ((feats or {}).get(t) or {}).items():
            full[t].setdefault(a, {})["feat"] = v
    opp = {OPP_PROD: {t: songs[t]["amp_old"] for t in routed},
           OPP_OPEN: {t: songs[t]["amp_open"] for t in routed if songs[t].get("amp_open")}}
    reads = {o: {p: picker_read(full, p, opp[o], j0s, cls_of, sess, tq) for p in PICKER_NAMES} for o in OPPONENTS}
    stop = list(controls)
    if live not in OPPONENTS:
        stop.append(f"no live opponent {live!r}")
        live = OPP_PROD
    if live == OPP_OPEN and len(opp[OPP_OPEN]) != len(routed):
        stop.append("the swap's entry is the live opponent but its new amp is not known on every routed song")
    dec = reads[live][PRIMARY]
    if dec["missing"]:
        stop.append(f"no card for the deciding read on {dec['missing']}")
    ch = dec["changed_read"]
    code = afg_code(bool(stop), len(dec["changed"]), place(ch) if len(dec["changed"]) > AFG_THIN_MAX else
                    {"above": False, "inside": False, "below": False}, ch.get("mean"))
    truth = {t: songs[t]["truth_amp"] for t in routed if songs[t].get("truth_amp")}
    leak_free = [t for t in routed if cls_of[t] == "clean"]
    home = [t for t in routed if cls_of[t] == "crunch"]
    kept = {t: dec["picks"][t] for t in routed if t in dec["picks"]}
    body = {
        "code": code, "then": cell(AFG_TABLE, code)["then"], "stops": stop, "live": live,
        "beside_opponent": OPP_OPEN if live == OPP_PROD else OPP_PROD, "picker": PRIMARY,
        "songs": len(routed), "changed": dec["changed"],
        "deciding": {**ch, "df": ch.get("df"), "songs_d": {t: dec["d"].get(t) for t in dec["changed"]}},
        "all_songs": dec["all_read"], "by_class": dec["by_class"], "by_session": dec.get("by_session"),
        "changed_by_session": dec.get("changed_by_session"),
        "home_ground": {"leak_free_clean_realamp": interval([dec["d"][t] for t in leak_free if t in dec["d"]], tq),
                        "built_crunch": interval([dec["d"][t] for t in home if t in dec["d"]], tq),
                        "note": HOME_GROUND},
        "pickers": {o: {p: {k: reads[o][p][k] for k in ("picks", "changed", "changed_read", "all_read", "by_class",
                                                         "missing")} for p in PICKER_NAMES} for o in OPPONENTS},
        "best_by_truth": {o: best_by_truth(j0s, opp[o], rows, tq) for o in OPPONENTS},
        "true_amp_crunch": true_amp_counts(truth, {**{p: reads[live][p]["picks"] for p in PICKER_NAMES},
                                                    "stock": opp[OPP_PROD],
                                                    **({"stock_open": opp[OPP_OPEN]} if opp[OPP_OPEN] else {})}),
        "class_gate": class_gate(code, dec["by_class"]),
        "freeze_preview": freeze(reads[live]) if code == "AFG-candidate" else None,
        "fallbacks": [t for t in plan["order"] if not songs[t].get("routed")],
        "fallback_note": "equal by construction: no carrier, so brd-ampfit keeps the opponent's preset",
        "level_gap_n4": level_gap_rows({t: ((j0s.get(t) or {}).get(kept[t]) or {}).get("lufs") for t in kept
                                        if ((j0s.get(t) or {}).get(kept[t]) or {}).get("lufs") is not None},
                                       {t: ((lufs_s or {}).get(t) or {}).get(kept[t]) for t in kept}),
        "wording": ("every number by the score (J0, half B, through the true DI); an interval inside +-0.05 reads 'not "
                    "readable by the score', never 'equal'; undecided is not failed"),
    }
    if code == "AFG-thin":
        body["thin_songs"] = {t: dec["d"].get(t) for t in dec["changed"]}
    return body


# --- the declaration ---------------------------------------------------------------------------------------------------------

GATE = {
    "board_entry": (f"brd-ampfit: the product's preset except that the amp is the one whose searched preset fits the "
                    f"song's stem best through the song's own rebuilt DI (own-value), against the product at page time "
                    f"({OPP_OPEN} once the swap adopts, else {OPP_PROD} 0.7.133); both opponents read from one grid"),
    "product_change": ("`generate` searches each of the three amps through the carrier and keeps own-value's (about +9 "
                       "min a song, D1); the output gain and the fallback stay as they are"),
    "cheapest": ("U0+U1 code only, zero renders; ampfit-n3 is free inside the swap's S3; the grid is one score cell on "
                 "the 21 routed sealed songs (about 11.3k renders); B4's grid page about 100 renders; the fresh page "
                 "(30k to 36k) only on AFG-candidate or the user's D2"),
    "next": ("the AFG table: AFG-candidate -> freeze, census, brdn-1; AFG-thin, AFG-lean, AFG-open -> the user with the "
             "grid page brdg-1 (B4); AFG-same, AFG-worse, AFG-flat -> park with the measured size"),
    "end_to_end": ("song file -> one preset against the song by ear: brdg-1 (the grid's changed-amp songs) or brdn-1 "
                   "(fresh built songs), the score beside; ampfit-n3 and the grid are score gates on true-DI cards"),
}
DRIFT = ("the grid's 'best amp by the truth' row and the 'picked amp = true amp' count are oracle and diagnostic rows, "
         "beside only; the 26 parity songs are scored again (read on brda-1, brdd-1, both parities and the swap); "
         "a stop at ampfit-n3 or the grid is a milestone with no board change, the next entry the user's pick; a "
         "third gate that is score-only and parks without an ear read is the 'deciding read is a proxy' signal "
         "(B4's grid page answers it)")
EVIDENCE = (
    "B2's corrected record: F73 (22,684 renders, audited) is a decided small cost of a wrong amp after a true-DI "
    "search, -0.054 [-0.063, -0.044] against a blind pick (about 0.05 to 0.08 against one other amp); the real-song "
    "exam's stock pick before any search read at chance, -0.005 [-0.066, +0.056]; dyn-raw-di's wrong/right-amp split "
    "and P1's split are neutral (same-amp comparisons; P1's right-amp losses were the rule's re-EQ); brdd-1's "
    "zero-render between-song read is weak. Odds (judgements): planner 10 to 15% heard win, reviewer under 10% for "
    "AFG-candidate, both unconditional")
RENDERS = {
    "ampfit_n3": 0,
    "grid": ("42 searches (21 routed songs x 2 amps, about 264 each: about 11.1k) + cards 3 a song x 2 renders (126) + "
             "own-feat 3 a song (63) + the card-path control 4: about 11.3k, about 1.8 h at 6,407 an hour on 3 "
             "processes; no S3 search is reused (one stock, one gain rule for every search)"),
    "grid_page": "the songs copied (zero renders), 2 a letter, 2 letters a song, the truth control 4 a built song",
    "fresh_page": "about 815 a routed song (three searches): 30k to 36k on about 50 songs (U3, U4)",
}


def declaration():
    """The ledger's `phase_board_ampfit` (declared before any run; a test holds the ledger equal)."""
    return json.loads(json.dumps({
        "declared": ("2026-12-09, the brd-ampfit plan (planner) with its review PASS WITH AMENDMENTS (B1-B7 binding, all "
                     "accepted; N1, N2 and N4 taken; N3 noted) and the orchestrator's decisions; zero renders at "
                     "declaration"),
        "gate": GATE, "drift": DRIFT, "evidence": EVIDENCE,
        "entry": ENTRY, "opponents": list(OPPONENTS), "reads": {"fresh": READ, "grid": READ_GRID},
        "unchanged": ["learn/product_path.py", "learn/product_rebuild.py", "scripts/model_preset.py",
                      "learn/product_stock.py"],
        "songs": {"clean": list(S.PP.PARITY_TAGS), "crunch": list(S.PC.ORDER),
                  "routed": "the 21 whose sealed route.json is 'rebuild'; the 5 crunch fallbacks are equal by "
                            "construction"},
        "pickers": [dict(p) for p in PICKERS], "primary": PRIMARY, "band_ln": BAND_LN, "tie_rule": TIE_RULE,
        "unavailable_rule": UNAVAILABLE_RULE, "freeze_rule": FREEZE_RULE, "class_gate": CLASS_GATE,
        "tier_rule": TIER_RULE, "home_ground": HOME_GROUND, "gain_note": GAIN_NOTE, "stock_rule": STOCK_RULE,
        "start": ("forced_preset: the model's answer on the amp (answers.json), its output gain by "
                  "`loudness_step.matched_gain` on the sealed stock renders (renders.json) and the plan's table; the "
                  "sealed folder's answers, window, rebuild and carrier copied and hash-checked; "
                  "`product_rebuild.do_search` unchanged in <data>/board-ampfit/grid/<tag>/<amp>/"),
        "ampfit_n3": {"reads": ("only the swap's sealed, audited S3 outcome (its _outcome seal on origin/main), its cards "
                                "and the two route records of each changed-amp searched song"),
                      "table": list(AFN_TABLE), "min": AFN_MIN, "against_min": AFN_AGAINST_MIN,
                      "sequence": ("ampfit-n3 runs once the swap's _outcome is sealed; the grid does not wait for it "
                                   "(N1: S3 waits on the user's D-a). An AFN-against sealed before the grid's plan "
                                   "stops the grid (`plan` refuses); sealed after it, ampfit-n3 sits beside the AFG "
                                   "cell, which reads all three amps")},
        "grid": {"read": ("for picker p and song s, d = ln(J0 of p's preset / J0 of the opponent's preset), half B, "
                          "through the true DI (the swap's card path); d is 0 where p keeps the opponent's amp. "
                          "Deciding: own-value against the live opponent over the songs where it changes the amp, the "
                          "mean and a 90% t interval by song (df n-1). Beside: the mean over all 21 (unchanged at 0), "
                          "by class, the leak-free clean real-amp row against the built crunch row (B7), clustered by "
                          "session, songs beyond +-0.10, every other picker, both opponents, the best amp by the truth "
                          "(in sample), picked amp = true amp on crunch, the kept amp's level gap to S (N4)"),
                 "table": list(AFG_TABLE), "thin_max": AFG_THIN_MAX, "pass_ln": PASS_LN, "within_ln": WITHIN_LN,
                 "song_ln": SONG_LN, "controls": [
                     "the card path: the parity's own sealed preset on the two Any-Mac songs within 1e-3 relative of "
                     "its sealed J0 on half B (4 renders)",
                     "the sealed parity folders' sha256 manifest taken at plan and equal at the outcome",
                     "the stock and model data recorded at plan and equal before every search, card and the outcome",
                     "every grid search's stem, DI, carrier, net and average hashes equal the sealed route's",
                     "a forced start for the sealed amp reproduces the sealed preset.json and start_sha256 (plan)"],
                 "power": ("about 10 to 14 changed songs; at a per-song spread like brd-dyn's (about 0.25) the 90% "
                           "half-width is about 0.12 to 0.14: a true -0.10 would read AFG-lean, the record's -0.05 to "
                           "-0.08 AFG-open")},
        "grid_page": {"read": READ_GRID, "when": ("AFG-thin, AFG-lean or AFG-open, and the user's yes (B4); own-value "
                                                  "frozen before the grid, no in-sample switch"),
                      "songs": ("own-value's changed-amp songs against the live opponent at the draw, every one a "
                                "two-letter card; no one-letter cards"),
                      "letters": ("brd-ampfit (the grid's searched preset on own-value's amp, as the product writes "
                                  "it: route.json with brd-model's gate) against the live product's own preset; on the "
                                  "swap's stock both letters take that stock's output gain (one stock a page)"),
                      "cards": ("the songs' files copied from brdd-1's and brda-1's roots (sha256 checked against "
                                "their build records) under <data>/board-ampfit/gridpage/; crunch letters by "
                                "`board.render_song` (its truth control first), clean by brda-1's `card_song`, both "
                                "on the sealed render path"),
                      "page": ("the regular layout (`board_page.build_read_page`): one card a song, its own play and "
                               "answer buttons, blind letters, ties allowed, two repeats; the key sealed before "
                               "publishing"),
                      "table": list(BRDG_TABLE),
                      "caveats": ("the songs were heard before (brdd-1, brda-1); most crunch songs are one player's; "
                                  "B7's home ground on the built songs; in sample for the grid")},
        "fresh_page": {"read": READ, "table": list(BRDN_TABLE),
                       "steps": "U3 (freeze, census, draw) and U4 (the page run): later code, on AFG-candidate or D2"},
        "user_decisions": list(USER_DECISIONS), "renders": RENDERS,
        "machine": ("every render step holds a render slot (3 render processes machine-wide, no separation beside) and "
                    "stops below the 15 GB disk guard; nothing is written outside <data>/board-ampfit/ (the board "
                    "root's reads/brdg-1 for the grid page's key and page); the sealed folders are only read"),
        "seals": {"n3": KEY_N3, "plan": KEY_PLAN, "outcome": KEY_OUTCOME, "freeze": KEY_FREEZE,
                  "page_draw": KEY_PAGE_DRAW, "gridpage_draw": KEY_GRIDPAGE_DRAW,
                  "gridpage_entries": KEY_GRIDPAGE_ENTRIES, "gridpage_key": B.READ_KEY_PREFIX + READ_GRID},
        "code": ("learn/board_ampfit.py, learn/board_ampfit_run.py, learn/board_ampfit_gridpage.py; their tests"),
    }))
