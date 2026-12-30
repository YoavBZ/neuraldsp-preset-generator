"""Tone King Imperial MKII X groundwork (T11; the tk-groundwork plan, 2026-12-18, revised after its review, PASS WITH
AMENDMENTS B1-B9 and M1-M7 folded in; ledger `board` `phase_board_tk`). Unit U0, revised after its own review (2026-12-19,
PASS WITH FIXES, F1-F12): the declaration, the control table, the pure preset rules, the outcome tables, the guards, and
the interfaces and stand-ins U1-U5 code against. Zero renders.

    $MAIN -m learn.board_tk table              # everything below, printed (zero renders)
    $MAIN -m learn.board_tk declare            # phase_board_tk's and its amendments' bodies, as JSON (zero renders)
    $MAIN -m learn.board_tk coverage           # the coverage rows of docs/full-controls-plan.md, as markdown

**The entries.** `brd-tk-now`: today's Tone King output, sealed per song. `brd-tk-tame` (the user's yes of 2026-12-24,
KEY_B_GO): brd-tame's steps on Tone King X, started from brd-tk-now's preset; no training. `brd-tk-dial`:
brd-dial's approach on Tone King X; no training before brdi-1 is read.

**Phase B** (KEY_AMEND_5, KEY_AMEND_6; plan v2 of 2026-12-24). UB1 (tk_route), UB2 (board_tk_now) and UB3 (board_tk_page) code against
SIGNATURES, SIGNATURES_B, the rules FIRST_SONG_RULE to SURVEY6_RULE, and the stand-ins `stub_songs`, `stub_entry("B", data)` and
`install_stubs`. The first song run is the check (`tkp_state`, `song_refusal`); the others wait for its cell on main. Another song
that stops runs once more after its cause is recorded (STOPPED_RULE, `run_state`).

**The offline server** (KEY_AMEND_7). Tone King renders by recipe 3, whose server tells the plugin that it renders offline. Phases B and C
wait for A1's recheck on it (RECHECK_RULE, `recheck_refusal`), and the first song renders its start once more (START_AGAIN_RULE).

**The reads.** Deciding: `brdtk-1`, by ear on released songs, brd-tk-tame against brd-tk-now (BRDTK_TABLE). Phase A (TKR:
the renderer; TKS: the search) is a machinery check and Phase C (TKC, the channel cell) is labels: diagnostics, never a
verdict. Every table is ordered: the first matching cell applies (`cell_of`), the last cell is the catch-all, and no
cell switches the product.

**The control table** (`GROUPS`) is the only one: each of the 111 keys of packs/toneking_x/manifest.json is in exactly one
place (step 1, step 2, held with its rule, never). U1 builds its dims from `space`; no unit writes a second table.

**What U1-U3 take from here, so they can be coded at the same time.** The pure rules (`dry`, `canon`, `sound_form`,
`choose_start`, `move_plan`, `distinct_units`); the search's process handling (`Session`); the guards (`require_phase`,
`require_page`, `require_song`, `require_fit`); and the stand-ins for a unit not merged yet (`install_stubs`).

Standard library at import; nothing here renders, separates, trains or reads audio. No song path, preset setting, centre
or mic list is stored here: those live under <data>/board-tk/, sealed by hash. Tests: tests/test_board_tk.py.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import importlib
import inspect
import itertools
import json
import math
import pathlib
import sys
import textwrap
import types

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

# --- names (grepped unused in docs, learn, tests, scripts, skills, packs, the handover folder and memory, 2026-12-18 by the
# planner and 2026-12-19 by U0; the only hits are the plan, its review, U4's requirements and the board's own rows) --------

NOW, TAME, DIAL = "brd-tk-now", "brd-tk-tame", "brd-tk-dial"
READ = "brdtk-1"
PACK = "toneking_x"
PAGE_DB = "survey8"                                # brdtk-1's page db
ROOT_DIR = "board-tk"                              # <data>/board-tk/: the only folder a Tone King unit writes under
KEY = "phase_board_tk"                             # this declaration (zero renders)
KEY_RECIPE = KEY + "_recipe"                       # recipe.json's and factory.json's sha256, before A1
KEY_FIT_DRAW = KEY + "_fit_draw"                   # draw.json's sha256, before A1 (it reads on two units)
KEY_CHECK = KEY + "_check"                         # Phase A's cells (TKR, TKS) and A1's record by hash
KEY_NOW = KEY + "_now"                             # brd-tk-now's entry, before any search on a song
KEY_RELEASED = KEY + "_released"                   # both letters' presets and the letters' key, before any install
KEY_READ = "phase_board_read_" + READ              # board.READ_KEY_PREFIX + READ: the answers' sha256
KEY_READ_OUT = KEY_READ + "_outcome"               # the BRDTK cell, after the audit
KEY_FIT = KEY + "_fit"                             # Phase C's outcome (TKC, the channel cell)
KEY_AMEND = KEY + "_amend"                         # C1's amendment of KEY (`amendment`, 2026-12-23): both must be on main
KEY_AMEND_2 = KEY_AMEND + "_2"                     # R2's (2026-12-23): Phase B's hold, and the song's one more run
KEY_AMEND_3 = KEY_AMEND + "_3"                     # 2026-12-24: X's silence after a channel change, the server of our own
KEY_AMEND_4 = KEY_AMEND + "_4"                     # 2026-12-24: which keys leave the search, changed after A1's rerun
KEY_READINGS = KEY + "_key_readings"               # the two records the key rule reads, by hash: A1's and the late check's
KEY_HOLD_B = KEY + "_hold_b"                       # the cause and the fix of A2's `hold_b`, written by the orchestrator
KEY_SONG_AGAIN = KEY + "_song_again"               # what the song's one more run read, after KEY_HOLD_B
KEY_RECIPE_2 = KEY + "_recipe_2"                   # recipe-2.json's sha256: Tone King's own server (2026-12-24)
KEY_AMEND_5 = KEY_AMEND + "_5"                     # 2026-12-24: Phase B as the user said yes to it (plan v2)
KEY_AMEND_6 = KEY_AMEND + "_6"                     # 2026-12-24: a song that is not a check and stops (STOPPED_RULE)
KEY_AMEND_7 = KEY_AMEND + "_7"                     # 2026-12-24: why X fell silent, the offline server, A1 once more on it
KEY_PAGE_RULES = KEY + "_page_rules"               # 2026-12-30: the page shows the window and plays the DI (the user's rules of 2026-12-26)
KEY_RECIPE_3 = KEY + "_recipe_3"                   # recipe-3.json's sha256: the server that says it renders offline
KEY_RECHECK = KEY + "_a1_recheck"                  # A1 once more, on recipe 3 (`recheck_row`): Phases B and C wait for it
KEY_PRE = KEY + "_pre"                             # the first song's TKP cell and its `pre` record by hash: it opens the others
KEY_PRE_LEAD = KEY_PRE + "_lead"                   # the same for the first Lead song, when a brd-tk-now preset is on Lead
KEY_PRE_FIX = {"first": KEY_PRE + "_fix", "lead": KEY_PRE_LEAD + "_fix"}    # the cause and the fix of a TKP-hold, before its one more pass
KEY_SONGS = KEY + "_songs"                         # the 11 route records by hash, after their audit
KEY_MORE_GO = KEY + "_more_go"                     # the user's own yes to the 4 more cards ({"go"})
KEY_RELEASED_MORE = KEY_RELEASED + "_more"         # KEY_RELEASED for those 4 cards
KEY_READ_MORE = KEY_READ + "_more"                 # KEY_READ for the 11 cards together
KEY_READ_MORE_OUT = KEY_READ_MORE + "_outcome"
PRE_KEYS = {"first": KEY_PRE, "lead": KEY_PRE_LEAD}    # {a check: its key}
LATER_KEYS = (KEY_AMEND, KEY_AMEND_2, KEY_AMEND_3, KEY_AMEND_4, KEY_AMEND_5, KEY_AMEND_6, KEY_AMEND_7, KEY_PAGE_RULES, KEY_HOLD_B, KEY_SONG_AGAIN, KEY_RECIPE_2,
              KEY_RECIPE_3, KEY_RECHECK, KEY_READINGS, *PRE_KEYS.values(), *KEY_PRE_FIX.values(), KEY_SONGS, KEY_MORE_GO, KEY_RELEASED_MORE, KEY_READ_MORE,
              KEY_READ_MORE_OUT)    # not in KEYS, which KEY's row holds as sealed
KEYS = (KEY, KEY_RECIPE, KEY_FIT_DRAW, KEY_CHECK, KEY_NOW, KEY_RELEASED, KEY_READ, KEY_READ_OUT, KEY_FIT)
KEY_B_GO, KEY_C_GO = KEY + "_b_go", KEY + "_c_go"  # the user's answers ({"go", "rate_seen"}), written by the orchestrator
KEY_TKS_GO = KEY + "_tks_go"                       # the user's choice to go on after TKS-flat or TKS-open ({"go", "code"})
USER_KEYS = (KEY_TKS_GO, KEY_B_GO, KEY_C_GO)
C_FIXES_OWED = (                                   # TODO before Phase C: while one is listed no fit of it, and no report, runs
    "C2: TKC and tk_fit's thin_classes, more_rows, still_to_run decide by class (thin, none, open, the centres); the user's "
    "rule of 2026-12-19 is one read of closeness, pooled",
    "C3: the channel cell (CH) reads as a result on picking the channel; it may stay as a diagnostic only",
)                                                  # each is fixed by an amendment of its own, then taken off this list
SEAL_FIELDS = {                                    # the fields these keys hold, as the guards and loaders read them; a sha256
    KEY_RECIPE: ("recipe_sha256", "factory_sha256"),   # is of the stored file's bytes (an interface, like SIGNATURES: not in
    KEY_FIT_DRAW: ("sha256",),                     # the declaration's body). A key may hold more.
    KEY_CHECK: ("tkr", "tks", "hold_b", "a1_sha256"),    # the two cells; A2's `hold_b`, null when none; last, as tk_render reads
                                                   # it (SEAL_A1): the a1 record that counts (`last_record`)
    KEY_HOLD_B: ("cause", "fix"), KEY_SONG_AGAIN: ("sha256", "route", "hold_b"),
    KEY_RECIPE_2: ("recipe_sha256",),              # KEY_RECIPE's own recipe_sha256 is the first one's; its factory_sha256 holds
    KEY_RECIPE_3: ("recipe_sha256",), KEY_RECHECK: ("tkr", "same_config", "a1_sha256"),    # KEY_RECIPE_2's says what A1 and A2 were made with
    KEY_READINGS: ("a1_sha256", "late_check_sha256"),    # KEY_CHECK holds A1's again, with A2's cells
    KEY_TKS_GO: ("go", "code"), KEY_B_GO: ("go",), KEY_C_GO: ("go",),      # the last two also "rate_seen", after TKR-carry
    KEY_NOW: ("entry_sha256",),                    # now/entry.json's: tags and counts stay in that file (BLINDNESS_RULE)
    KEY_PRE: ("tkp", "sha256"), KEY_PRE_LEAD: ("tkp", "sha256"),    # the cell and the sha256 of the `pre` record that counts
    KEY_READ_OUT: ("code",),
    KEY_PRE_FIX["first"]: ("cause", "fix"), KEY_PRE_FIX["lead"]: ("cause", "fix"), KEY_MORE_GO: ("go",),
}
KEY_DIAL_RELEASED = "phase_board_dial_released"   # board_dial.KEY_RELEASED: the 11 released songs' tags (`released_tags`)
KEY_BRDI_OUT = "phase_board_read_brdi-1_outcome"   # board_dial.KEY_READ_OUT: Phase C waits for it
KEY_BRDI_ANSWERS = "phase_board_read_brdi-1"       # board_dial.KEY_READ: survey6's answers by hash, before Tone King's page
NAMES_GREPPED = ("brd-tk-tame", "brdtk-1", "board_tk", "tk_render", "tk_route", "tk_fit", "board_tk_now", "board_tk_page",
                 "phase_board_tk", "TKR-", "TKS-", "TKC-", "CH-pays", "CH-small", "CH-open", "BRDTK", "survey8",
                 "TKS-more", "phase_board_tk_tks_go")
NAMES_TAKEN = {"tk-stage1, tk-baseline": "October's Tone King work on the original plugin", "tk_search": "taken",
               "brdk-, brdx-, brdz-": "taken page ids", "survey7": "brd-multi's page db (brdj-1)",
               "_tk_renderer": "research/masx_checks.py's private function: not learn/tk_render.py"}

CLASSES = ("clean", "crunch")
CHANNELS = ("rhythm", "lead")                      # ampParameters/ampChannel: "false" Rhythm, "true" Lead
CHANNEL_KEY = "ampParameters/ampChannel"
OUTPUT = "parameters/outputGain"                   # loudness_step.OUTPUT
N_CONTROLS = 111                                   # the manifest's keys
STEP1_DIMS = {"rhythm": 41, "lead": 40}            # Morgan's c1a_space: 37 to 42
CONF = 0.90
TK_SEED = 20261218                                 # the fits' draw
SELECT = 0                                         # learn's shared calls carry Morgan's `select`; Tone King has none
TRIM_EPS = 0.05                                    # board_tame.EPS
SEARCH_TOL = 0.005                                 # scratch_search.START_TOL: the start check, TKR's reuse and key rules
BUDGETS = {"step1": 200, "rooms": 16, "mics_eq": 48}   # scratch_search.BUDGET, full_controls_c1b's two
PREROLL_S = 1.5                                    # silent, cut off (the listening page's, tk-arms)
MORGAN_LATENCY = 52                                # phase2_set3.LATENCY, hard-coded in note_replay.half_distance
LATENCY_NEAR = 10                                  # samples: inside, the judge's value barely matters (at most 0.08%)
LEVELLING = {"clean": "rule", "crunch": "lufs"}    # product_rebuild.LEVELLING


def data_root(data=None):
    return pathlib.Path(data or "~/ndsp-presets").expanduser()


def root(data=None):
    return data_root(data) / ROOT_DIR


# Files under <data>/board-tk/ ({tag}, {unit}, {channel}: one per cell). Each is written once and atomically.
FILES = {
    "recipe_first": "recipe.json", "recipe_second": "recipe-2.json", "recipe": "recipe-3.json", "factory": "factory.json", "a1": "check/a1.json", "a1_rerun": "check/a1-rerun.json",
    "late_check": "diag-lag/lag.json",             # 2026-12-24: does a control arrive a render late? 20 renders, between A1 and A2
    "a2": "check/a2.json", "a2_rerun": "check/a2-rerun.json", "a2_reread": "check/a2-reread.json",
    "dropped_seen": "check/dropped-seen.json", "check_song": "check/song/{tag}",
    "song_again": "check/a2-song-again.json", "check_song_again": "check/song-again/{tag}",
    "a1_recheck": "check/a1-recheck.json",         # RECHECK_RULE: never `last_record`'s, so the searches' configuration stays the sealed one
    "census": "fit/census.json", "draw": "fit/draw.json", "fit": "fit/fits/{cls}__{unit}__{channel}.json",
    "fit_run": "fit/runs/{cls}__{unit}__{channel}", "fit_report": "fit/report.json", "centres": "fit/centres.json",
    "now_map": "now/map.json", "now_collect": "now/collect.json", "now_entry": "now/entry.json",
    "now_preset": "now/presets/{tag}.json",
    "song": "songs/{tag}", "song_pass2": "songs-pass2/{tag}",    # the second: a song's one more pass (FIRST_SONG_RULE, STOPPED_RULE)
    "cause": "songs-check/{tag}-cause.json",       # STOPPED_RULE's cause, written by the orchestrator
    "pre": "songs-check/{tag}.json", "pre_pass2": "songs-check/{tag}-pass2.json",
    "key": "page/key.json", "match": "page/match.json", "cards": "page/cards.json", "answers": "page/answers.json",
    "read": "page/read.json", "survey6_flag": "survey6-answered.json",
    "key_more": "page/key-more.json", "match_more": "page/match-more.json", "cards_more": "page/cards-more.json",
    "answers_more": "page/answers-more.json", "read_more": "page/read-more.json",
    "beside": "page/beside.json",                  # the pooled score, for the hand-back only
    "morgan_before": "morgan-user-before.json", "morgan_after": "morgan-user-after.json",    # SURVEY6_RULE's hashes
    "quiet": "quiet.json",                         # while it says so, no Tone King render starts (SURVEY6_RULE)
}
# A search's records in its own folder: "song" (Phase B), "check_song" (A2's song, never Phase B's) or "fit_run" (a fit).
RUN_FILES = {"start": "start.json", "search": "search.json", "rerun": "search-rerun.json", "route": "route.json",
             "halves": "halves.jsonl", "fault": "fault.json", "kept": "kept-{which}.npy"}    # the last three: Phase B's (UB1)
SONG_KEPT = ("start", "untrimmed", "trimmed")           # the fresh renders a song's folder keeps, mono float64, dry


def path_of(name, data=None, **names):
    """<data>/board-tk/'s path of FILES[name]; a '/' in a name's value becomes '__' (full_controls.fname)."""
    return root(data) / FILES[name].format(**{k: str(v).replace("/", "__") for k, v in names.items()})


def recipe_sha(entry=None):
    """The sealed recipe every coming render goes by (KEY_RECIPE_3), as a record holds it (RECORD_RECIPE_RULE)."""
    sha = (((board_entry() if entry is None else entry) or {}).get(KEY_RECIPE_3) or {}).get("recipe_sha256")
    return sha or _stop(f"{KEY_RECIPE_3} is not sealed")


def record_recipe(rec, sha):
    """(Pure.) The key of the recipe a start, search or route record was made with: KEY_RECIPE_3 (sha: `recipe_sha`'s); KEY_RECIPE_2 for
    one that names none, as every record before RECORD_RECIPE_RULE; None for another."""
    got = rec.get("recipe_sha256")
    return KEY_RECIPE_2 if got is None else KEY_RECIPE_3 if got == sha else None


def recipe_refusal(rec, sha):
    """(Pure.) RECORD_RECIPE_RULE: why such a record may not be used, or None."""
    made = record_recipe(rec, sha)
    return None if made == KEY_RECIPE_3 else ("the stored record names no recipe: an older checkout made it" if made else
                                              "the stored record was made with another recipe")


def resume_refusal(rec, given_sha256, input_sha256=None):
    """(Pure.) Why a stored start, search or route record may not be taken up again, or None: it was made from another
    given preset (`settings_sha`), or through another render input. Every record a search writes is checked by it."""
    if rec.get("given_sha256") != given_sha256:
        return "the stored record was made from another given preset"
    if input_sha256 is not None and rec.get("input_sha256") != input_sha256:
        return "the stored record was made through another render input"
    return None


# --- the control table -----------------------------------------------------------------------------------------------------------

STEP1, STEP2, HELD, NEVER = "step 1", "step 2", "held", "never"
PLACES = (STEP1, STEP2, HELD, NEVER)
EQ_BANDS = tuple(f"toneKingEQ/toneKingEQBand{i}" for i in range(1, 10))
EQ_KEYS = EQ_BANDS + ("toneKingEQ/toneKingEQHpf", "toneKingEQ/toneKingEQLpf")
EQ_SWITCH = "eqParameters/sectionActive"
EQ_NEUTRAL = {**{k: "0" for k in EQ_BANDS}, EQ_KEYS[9]: "20", EQ_KEYS[10]: "20000"}   # flat, open ends (EQ_NEUTRAL's)
CUSTOM_IR = "16"                                   # the manifest's custom-IR slot: never searched
MIC_KEYS = {"left": "cabParameters/leftMicType", "right": "cabParameters/rightMicType"}
CAB_ON = {"left": "cabParameters/leftCabActive", "right": "cabParameters/rightCabActive"}
CHANNEL_KNOBS = {"rhythm": ("ampParameters/rhythmVolume", "ampParameters/rhythmTreble", "ampParameters/rhythmBass"),
                 "lead": ("ampParameters/leadVolume", "ampParameters/leadTone", "ampParameters/leadMidBite")}
BYPASS = "ampParameters/rhythmChannelAttenuationBypass"
DRIVES = tuple(f"drive{n}/drive{n}{k}" for n in (1, 2) for k in ("Active", "Drive", "Level", "Bass", "Treble"))
COMP = tuple(f"compressor/compressor{k}" for k in ("Active", "Compression", "Volume", "Blend"))
COMP_SPEED = "compressor/compressorSpeed"
CAB_PLACE = {s: (f"cabParameters/{s}CabPosition", f"cabParameters/{s}CabDistance") for s in ("left", "right")}
GATE = ("parameters/gateActive", "parameters/gateThreshold")
ROOMS = {s: (f"cabParameters/{s}RoomActive", f"cabParameters/{s}RoomMicLevel") for s in ("left", "right")}
PHASE = "cabParameters/rightCabPhase"

_SEARCH_ROUTE = "searched (A2, then brd-tk-tame); labels from the fits"
_SEARCH_BLOCK = "A1's render check; the fits are held until brdi-1 is read"
_FX_ROUTE = "research's values, merged back after the trim-back"
_FX_BLOCK = "effects are not readable from a song yet (brd-fx, brd-delay)"

# One row a group: (group, place, keys, rule, route to being learned, blocker). Every key once; "also" is step 2B's EQ.
GROUPS = (
    ("input", STEP1, ("parameters/inputGain",), "every_control's Tone King range", _SEARCH_ROUTE, _SEARCH_BLOCK),
    ("amp, both channels", STEP1, ("ampParameters/ampAttenuation", "ampParameters/hfComp"),
     "no Morgan twin. The attenuation's 6 ordered levels are one categorical dim (every_control's form), tried by "
     "coord_search at each new step size", _SEARCH_ROUTE, _SEARCH_BLOCK),
    ("amp, Rhythm", STEP1, CHANNEL_KNOBS["rhythm"] + (BYPASS,),
     "searched when the channel is Rhythm; on Lead held at the start's (silent)", _SEARCH_ROUTE, _SEARCH_BLOCK),
    ("amp, Lead", STEP1, CHANNEL_KNOBS["lead"],
     "searched when the channel is Lead; on Rhythm held at the start's (silent)", _SEARCH_ROUTE, _SEARCH_BLOCK),
    ("cab placement", STEP1, CAB_PLACE["left"] + CAB_PLACE["right"],
     "the left pair only when the start has the left cab on", _SEARCH_ROUTE, _SEARCH_BLOCK),
    ("right cab", STEP1, ("cabParameters/rightCabMicLevel", CAB_ON["right"]),
     "as Morgan's; the switch only when the start has the left cab on", _SEARCH_ROUTE, _SEARCH_BLOCK),
    ("EQ", STEP1, EQ_KEYS, "searched in step 1 and again in step 2B, as Morgan's", _SEARCH_ROUTE, _SEARCH_BLOCK),
    ("compressor", STEP1, COMP + (COMP_SPEED,), "as Morgan's pedals", _SEARCH_ROUTE, _SEARCH_BLOCK),
    ("drives", STEP1, DRIVES, "as Morgan's pedals", _SEARCH_ROUTE, _SEARCH_BLOCK),
    ("gate", STEP1, GATE, "as Morgan's: searched, then the written preset keeps the given preset's gate "
     "(board_tame.product_fixed, product_rebuild.GATE_FROM)", _SEARCH_ROUTE, _SEARCH_BLOCK),
    ("left cab and rooms", STEP2, (CAB_ON["left"], "cabParameters/leftCabMicLevel") + ROOMS["left"] + ROOMS["right"],
     "step 2A; with the right cab off the left room pair only", _SEARCH_ROUTE, _SEARCH_BLOCK),
    ("relative phase", STEP2, (PHASE,), "step 2A, right cab on; it sounds only with both cabs on (inert otherwise)",
     _SEARCH_ROUTE, _SEARCH_BLOCK),
    ("mics", STEP2, (MIC_KEYS["left"], MIC_KEYS["right"]), "step 2B, each cab that is on, over MIC_RULE's short list",
     _SEARCH_ROUTE, _SEARCH_BLOCK + "; the mics outside the short list are never tried"),
    ("channel", HELD, (CHANNEL_KEY,), "the start's", "the fits run each unit on both channels (the channel cell)",
     "the rebuilt carrier ranks amps at chance; the fits are held"),
    ("EQ switch", HELD, (EQ_SWITCH,), "on; a start with it off goes flat first (eq_start)", "its bands carry its sounds",
     "none: a reparametrisation"),
    ("sections", HELD, ("ampParameters/sectionActive", "cabParameters/sectionActive", "preFXParameters/sectionActive"),
     "on; a section the start has off comes on with its features off (SECTION_MEMBERS)",
     "each feature's own switch carries its sounds", "none: a reparametrisation"),
    ("wah", HELD, ("wahParameters/sectionActive", "wah/wahAutoWah", "wah/wahPosition", "wah/wahSensitivity",
                   "wah/wahAttack", "wah/wahRelease"),
     "section off in the search and the fits; research's block merged back, like the other effects. The amp is then tuned "
     "without it", _FX_ROUTE, "no wah reader from a song yet"),
    ("amp spring and tremolo", HELD, ("ampParameters/reverb", "ampParameters/tremoloDepth", "ampParameters/tremoloSpeed"),
     "level and depth 0 in the search, speed at the start's; research's values merged back", _FX_ROUTE, _FX_BLOCK),
    ("time effects section", HELD, ("postFXParameters/sectionActive",),
     "the start's, every effect in it off in the search; research's merged back", _FX_ROUTE, _FX_BLOCK),
    ("chorus", HELD, tuple(f"chorus/chorus{k}" for k in ("Active", "Rate", "Depth", "Mix")),
     "off in the search; research's block merged back", _FX_ROUTE, _FX_BLOCK),
    ("delay", HELD, tuple(f"delay/delay{k}" for k in ("Active", "Mix", "Feedback", "HighPass", "LowPass", "Mode", "Sync",
                                                       "NoteL", "NoteR", "Tempo", "TimeL", "TimeR")),
     "off in the search; research's block merged back", _FX_ROUTE, _FX_BLOCK),
    ("reverb", HELD, tuple(f"reverb/reverb{k}" for k in ("Active", "Mix", "Decay", "PreDelay", "LowCut", "HighCut")),
     "off in the search; research's block merged back", _FX_ROUTE, _FX_BLOCK),
    ("doubler", HELD, ("parameters/doublerActive", "parameters/doublerSpread"),
     "off in the search; research's merged back", _FX_ROUTE, "the judge is mono; no stereo target"),
    ("stereo", HELD, ("cabParameters/leftCabPan", "cabParameters/rightCabPan", "cabParameters/leftCabPhase"),
     "the start's", "a stereo term from the song's image", "the judge folds to mono"),
    ("output", HELD, (OUTPUT,), "the level step, last: the given preset's level on the class's stock DIs",
     "the level step", "the judge removes level"),
    ("pitch", HELD, ("parameters/transpose",), "no shift; a given preset with a shift is refused ('transpose')",
     "none: pitch, not tone", "none"),
    ("not controls", NEVER, ("/name", "/version", "/selectedAmp", "cabParameters/cabStereo",
                             "cabParameters/leftChosenIRFilePath", "cabParameters/rightChosenIRFilePath",
                             "cabParameters/leftIsCustomIR", "cabParameters/rightIsCustomIR",
                             "toneKingEQ/toneKingEQActive", "parameters/doublerSpreadLocked", "parameters/gateLocked",
                             "parameters/inputLocked", "parameters/outputLocked", "parameters/transposeLocked"),
     "bookkeeping, a file path, or not writable", "none", "not a tone control"),
)

_SW = ("switch", 0.0, 1.0, ("false", "true"))
_UNIT = ("cont", 0.0, 1.0, ())
_LEVEL = ("cont", -40.0, 6.0, ())
SPEC = {                                           # the searched keys' dims: kind, lo, hi, values (knob_ceiling.Dim's)
    "parameters/inputGain": ("cont", -24.0, 12.0, ()),
    "ampParameters/ampAttenuation": ("cat", 0.0, 1.0, tuple(str(i) for i in range(6))), "ampParameters/hfComp": _SW,
    **{k: _UNIT for ks in CHANNEL_KNOBS.values() for k in ks}, BYPASS: _SW,
    **{k: _UNIT for ks in CAB_PLACE.values() for k in ks}, "cabParameters/rightCabMicLevel": _LEVEL, CAB_ON["right"]: _SW,
    **{k: ("cont", -12.0, 12.0, ()) for k in EQ_BANDS},
    EQ_KEYS[9]: ("log", 20.0, 500.0, ()), EQ_KEYS[10]: ("log", 1000.0, 20000.0, ()),
    **{k: _SW if k.endswith("Active") else _UNIT for k in COMP + DRIVES}, COMP_SPEED: _SW,
    GATE[0]: _SW, GATE[1]: ("cont", -96.0, 0.0, ()),
    CAB_ON["left"]: _SW, "cabParameters/leftCabMicLevel": _LEVEL,
    **{r[0]: _SW for r in ROOMS.values()}, **{r[1]: _LEVEL for r in ROOMS.values()}, PHASE: _SW,
    **{k: ("cat", 0.0, 1.0, ()) for k in MIC_KEYS.values()},    # the values: MIC_RULE's short list with the current mic
}
SECTION_MEMBERS = {                                # what goes off when a section the start has off comes on; () refuses
    "preFXParameters/sectionActive": (COMP[0], DRIVES[0], DRIVES[5]),
    "ampParameters/sectionActive": (), "cabParameters/sectionActive": (),
}
SECTION_RULE = ("a section the start has off comes on with its features off, the same sound: the pre-FX section with the "
                "compressor and both drives off; the EQ section by eq_start. An amp or cab section that is off has no such "
                "form (every_control.tk_start's rule): the start is refused, and the route falls back with 'start_forms'")
DRY_OFF = {"chorus/chorusActive": "false", "delay/delayActive": "false", "reverb/reverbActive": "false",
           "parameters/doublerActive": "false", "wahParameters/sectionActive": "false", "ampParameters/reverb": "0",
           "ampParameters/tremoloDepth": "0", "parameters/transpose": "0"}   # every search renders with exactly these
BLOCK_GROUPS = ("wah", "amp spring and tremolo", "time effects section", "chorus", "delay", "reverb", "doubler")


def groups(place=None):
    return [g for g in GROUPS if place is None or g[1] == place]


def keys_of(place):
    return [k for g in groups(place) for k in g[2]]


def group_keys(name):
    return next(g[2] for g in GROUPS if g[0] == name)


def place_of(key):
    """(Pure.) A key's one place; KeyError for an unknown key, ValueError if the table ever holds it twice."""
    got = [g[1] for g in GROUPS for k in g[2] if k == key]
    if not got:
        raise KeyError(key)
    if len(got) > 1:
        raise ValueError(f"{key} is in {len(got)} places")
    return got[0]


BLOCK_KEYS = tuple(k for n in BLOCK_GROUPS for k in group_keys(n))     # research's block, taken off and merged back
SEARCHED = tuple(keys_of(STEP1) + keys_of(STEP2))


def control_problems(manifest_keys):
    """(Pure.) The table's guard against the manifest's keys. -> [why]."""
    mine = [k for g in GROUPS for k in g[2]]
    out = [f"{k} is in two places" for k in sorted({k for k in mine if mine.count(k) > 1})]
    out += [f"{k} is in no place" for k in sorted(set(manifest_keys) - set(mine))]
    out += [f"{k} is not a manifest key" for k in sorted(set(mine) - set(manifest_keys))]
    out += [f"{k} is searched without a dim" for k in SEARCHED if k not in SPEC]
    out += [f"{k} has a dim and is not searched" for k in SPEC if k not in SEARCHED]
    out += [f"{g[0]}: place {g[1]!r}" for g in GROUPS if g[1] not in PLACES]
    out += [f"{g[0]}: no rule" for g in GROUPS if not g[3]]
    return out


def is_on(settings, key):
    return str(settings.get(key, "false")).strip().lower() in ("true", "1")


def channel_of(settings):
    return "lead" if is_on(settings, CHANNEL_KEY) else "rhythm"


def spec(key, values=None):
    """(Pure.) One dim in scratch_search.dim_spec's form: {"module", "key", "kind", "lo", "hi", "values"}."""
    kind, lo, hi, vals = SPEC[key]
    m, k = key.rsplit("/", 1)
    return {"module": m, "key": k, "kind": kind, "lo": lo, "hi": hi, "values": list(vals if values is None else values)}


def dim_text(key):
    kind, lo, hi, vals = SPEC[key]
    return f"{kind} " + (f"{lo:g} to {hi:g}" if kind in ("cont", "log") else "/".join(vals) or "the short list")


def step1_keys(settings):
    """(Pure.) Step 1's keys for a start, in Morgan's `c1a_space` order (the search's seeded shuffle depends on it): input
    gain, the amp (the two controls of both channels, then the channel's own), the cab, the EQ, the pedals, the gate. With the
    left cab off the right one's switch is left out: moving it would turn both off (BOTH_OFF_RULE)."""
    ch, both = channel_of(settings), is_on(settings, CAB_ON["left"])
    left = CAB_PLACE["left"] if both else ()
    return (("parameters/inputGain", "ampParameters/ampAttenuation", "ampParameters/hfComp") + CHANNEL_KNOBS[ch]
            + ((BYPASS,) if ch == "rhythm" else ()) + left + CAB_PLACE["right"]
            + ("cabParameters/rightCabMicLevel",) + ((CAB_ON["right"],) if both else ()) + EQ_KEYS + COMP + DRIVES
            + (COMP_SPEED,) + GATE)


def rooms_keys(settings):
    """(Pure.) Step 2A's keys, in `full_controls_c1b.rooms_dims`'s order: with the right cab off the left room pair only."""
    if not is_on(settings, CAB_ON["right"]):
        return ROOMS["left"]
    return (CAB_ON["left"], "cabParameters/leftCabMicLevel") + ROOMS["left"] + ROOMS["right"] + (PHASE,)


def space(step, settings, lists=None, dropped=()):
    """(Pure.) The searched dims of one step for the settings it starts from, as ordered dim specs: the one source of every
    Tone King dim. step: "1", "2A" or "2B"; settings: {"module/key": stored}; lists: MIC_RULE's {"left": [...],
    "right": [...]} (step 2B only); dropped: A1's judge-invisible keys (INVISIBLE_RULE), left out of every step."""
    if step == "1":
        out = [spec(k) for k in step1_keys(settings)]
    elif step == "2A":
        out = [spec(k) for k in rooms_keys(settings)]
    elif step == "2B":
        out = [spec(MIC_KEYS[s], mic_values(lists[s], settings[MIC_KEYS[s]])) for s in ("left", "right")
               if is_on(settings, CAB_ON[s])] + [spec(k) for k in EQ_KEYS]
    else:
        raise ValueError(f"no step {step!r}")
    return [d for d in out if f"{d['module']}/{d['key']}" not in set(dropped)]


# When a searched key can sound: every condition must hold ("on": that switch is on; "channel"). The rest always can.
SOUNDS_WHEN = {
    **{k: (("channel", c),) for c in CHANNELS for k in CHANNEL_KNOBS[c]}, BYPASS: (("channel", "rhythm"),),
    **{k: (("on", COMP[0]),) for k in COMP[1:] + (COMP_SPEED,)},
    **{k: (("on", DRIVES[0]),) for k in DRIVES[1:5]}, **{k: (("on", DRIVES[5]),) for k in DRIVES[6:]},
    GATE[1]: (("on", GATE[0]),),
    **{k: (("on", CAB_ON[s]),) for s in ("left", "right")
       for k in CAB_PLACE[s] + (f"cabParameters/{s}CabMicLevel", MIC_KEYS[s], ROOMS[s][0])},
    **{ROOMS[s][1]: (("on", CAB_ON[s]), ("on", ROOMS[s][0])) for s in ("left", "right")},
    PHASE: (("on", CAB_ON["left"]), ("on", CAB_ON["right"])),
}


def sounds(key, settings):
    """(Pure.) Can a searched key change the sound of these settings (its section on, as the search holds it)?"""
    return all(channel_of(settings) == v if kind == "channel" else is_on(settings, v)
               for kind, v in SOUNDS_WHEN.get(key, ()))


CANON_RULE = ("the search's canonical form (`canon`): a searched key that cannot sound (`sounds` false) takes X's Default.xml "
              "value (every_control's rule for Tone King), read by U1 from the installed file into factory.json's `neutral`; "
              "the other channel's knobs stay at the start's")
INVISIBLE_RULE = (f"A1 moves each searched key once (`move_plan`): to the far end of its range, a switch flipped, another mic of the "
                  "short list, on a state where it can sound (the switches it needs on in both renders; the Rhythm bypass "
                  "with the attenuation on). Both renders are fresh, so nothing carried over can make a dead key look moved. "
                  "A key leaves the space only when every stored reading of it is inside "
                  f"{SEARCH_TOL} twice: `ln`, how much closer to or further from the recording it lands, and `apart`, how far it "
                  "moves the sound from its own twin. Its readings are A1's row and each one of the late check's that changes it "
                  f"alone (`late_readings`), both records sealed in {KEY_READINGS}; one that could not be read keeps the key. A key "
                  "that leaves is held at the start's value and is listed (`dropped`); the attenuation may be one, since J0 "
                  "removes level. A moved key that is silent has moved "
                  "(`ln` null). A dropped key of KEY_STOP_KEYS is reported to the orchestrator before A2 (`a2_refusal`)")
# KEY_AMEND_4's place as KEY sealed it on 2026-12-19
INVISIBLE_V1 = {"rules.invisible": (f"A1 moves each searched key once (`move_plan`): to the far end of its range, a switch flipped, another mic of the "
                  "short list, on a state where it can sound (the switches it needs on in both renders; the Rhythm bypass "
                  "with the attenuation on). Both renders are fresh, so nothing carried over can make a dead key look moved. "
                  f"One that moves J0 by {SEARCH_TOL} or less leaves the space, is held at the start's value and is listed "
                  "(`dropped`); the attenuation may be one, since J0 removes level. A moved key that is silent has moved "
                  "(`ln` null). A dropped key of KEY_STOP_KEYS is reported to the orchestrator before A2 (`a2_refusal`)")}


# --- the preset rules (pure, on settings {"module/key": stored}) ------------------------------------------------------------------

def to_x(settings):
    """{"module/key": v} -> {(module, key): v} (local_objective.tdict)."""
    return {tuple(k.rsplit("/", 1)): v for k, v in settings.items()}


def to_s(x):
    """{(module, key): v} -> {"module/key": v} (local_objective.sdict)."""
    return {f"{m}/{k}": v for (m, k), v in sorted(x.items())}


def dry(settings):
    """(Pure.) -> (the settings with DRY_OFF, the block {BLOCK_KEYS: as stored} to merge back)."""
    return {**settings, **DRY_OFF}, {k: settings[k] for k in BLOCK_KEYS if k in settings}


def merge_block(settings, block):
    """(Pure.) The settings with the block's keys as they were."""
    if set(block) - set(BLOCK_KEYS):
        raise ValueError(f"not the block's: {sorted(set(block) - set(BLOCK_KEYS))}")
    return {**settings, **block}


def wah_on(settings):
    """(Pure.) A song whose given preset uses the wah: noted in its route record and the hand-back only, never on the
    page."""
    return is_on(settings, "wahParameters/sectionActive")


def canon(settings, neutral):
    """(Pure.) CANON_RULE. neutral: factory.json's `neutral`. Idempotent: a switch whose own condition fails can free no
    other key, because every key behind it needs that condition too."""
    other = set(CHANNEL_KNOBS["lead"] + CHANNEL_KNOBS["rhythm"] + (BYPASS,))
    return {**settings, **{k: neutral[k] for k in SEARCHED if k not in other and not sounds(k, settings)}}


SOUND_FORM_RULE = ("the form two presets are compared in (`sound_form`): every section on, one that was off with its members off "
                   "(SECTION_MEMBERS) or, for the EQ, flat (eq_start); then CANON_RULE. An amp or cab section that is off has "
                   "no such form")


def sound_form(settings, neutral):
    """(Pure.) SOUND_FORM_RULE: the same sound with its sections held on. ValueError when the amp or cab section is off."""
    out = dict(settings)
    for section, members in SECTION_MEMBERS.items():
        if not is_on(out, section):
            if not members:
                raise ValueError(f"{section} is off: no form with it on has the same sound")
            out.update({m: "false" for m in members})
        out[section] = "true"
    return canon(eq_start(out), neutral)


def audible_changes(before, after):
    """(Pure.) The keys that differ between two sound forms and can sound in `after` (full_controls.audible_change's)."""
    return sorted(k for k in set(before) | set(after) if before.get(k) != after.get(k) and sounds(k, after))


BOTH_OFF_RULE = ("a setting with both cabs off (`both_cabs_off`) is never rendered. One guard stands before every render of a song's "
                 "route: step 1, step 2, the trim-back's own renders, the fresh renders and the level checks. It answers such a "
                 "setting without asking the plugin; the setting counts as unusable, with the worst value, and is counted beside, "
                 "never as a render. `trim_back` is used as it is: putting one cab's switch back alone can ask for such a "
                 "setting, and gets the worst value. A given preset with both cabs off falls back ('both_cabs_off'). Step 1 does "
                 "not move the right cab's switch while the start has the left cab off")


def both_cabs_off(settings):
    """(Pure.) BOTH_OFF_RULE's setting: neither cab plays."""
    return not any(is_on(settings, k) for k in CAB_ON.values())


def start_refusal(given):
    """(Pure.) The FALLBACKS code a given preset is refused by before any render, or None."""
    if both_cabs_off(given):
        return "both_cabs_off"
    if any(is_on(given, CAB_ON[s]) and str(given.get(MIC_KEYS[s])) == CUSTOM_IR for s in ("left", "right")):
        return "custom_ir"                         # only an IR on a cab that is on is heard
    if float(given.get("parameters/transpose") or 0) != 0:
        return "transpose"
    if any(not m and not is_on(given, s) for s, m in SECTION_MEMBERS.items()):
        return "start_forms"
    return None


def choose_start(given, neutral):
    """(Pure.) START_FORM_RULE. -> (form, the start's settings, {form: its audible changes}); (None, None, changes) when
    no form keeps the sound."""
    plain, _ = dry(given)
    try:
        base = sound_form(plain, neutral)
    except ValueError as e:
        return None, None, {f: [str(e)] for f in START_FORMS}
    bad = {}
    for form, turned in zip(START_FORMS, (not is_on(plain, GATE[0]), False)):
        start = sound_form({**plain, GATE[0]: "true"} if turned else plain, neutral)
        why = audible_changes(base, start)
        if not why:
            return form, start, bad
        bad[form] = why
    return None, None, bad


def same_sound(a, b, neutral):
    """(Pure.) SAME_SOUND_RULE on two settings."""
    def less(s):
        return {k: v for k, v in s.items() if k != OUTPUT}
    if less(a) == less(b):
        return True
    try:
        return less(sound_form(a, neutral)) == less(sound_form(b, neutral))
    except ValueError:
        return False


def neutral_of(default):
    """(Pure.) factory.json's `neutral` from Default.xml's settings."""
    return {k: str(default[k]) for k in SEARCHED}


# --- the start rules (pure) ------------------------------------------------------------------------------------------------------

MICS_KEPT = 4
MIC_RULE = (f"per side, the {MICS_KEPT} mic types most common among X's factory presets with that side's cab on (the two "
            "factory folders, 'Neural DSP' and 'Artists', and Default.xml; never User), ties to the lower index, plus the "
            "start's own mic; the custom-IR slot never. Zero renders. The list is computed from the installed folder, kept "
            "in factory.json and sealed by hash. Only the number of mics left out is ever published: their list would give "
            "the kept one away")


def mic_short_list(presets, side, n=MICS_KEPT):
    """(Pure.) MIC_RULE over factory presets' settings ([{"module/key": stored}]). -> the mic indexes, as stored strings,
    the commonest first."""
    count = {}
    for s in presets:
        if is_on(s, CAB_ON[side]):
            m = str(s[MIC_KEYS[side]])
            if m != CUSTOM_IR:
                count[m] = count.get(m, 0) + 1
    return sorted(count, key=lambda m: (-count[m], int(m)))[:n]


def mic_values(short, current):
    """(Pure.) One side's searched mic values: the short list with the current mic, by index (`mics_eq_dims`'s form). A
    start on the custom-IR slot is refused (the route's 'custom_ir')."""
    if str(current) == CUSTOM_IR:
        raise ValueError("the start plays a custom IR: never searched")
    return tuple(sorted({str(v) for v in short if str(v) != CUSTOM_IR} | {str(current)}, key=int))


EQ_START_RULE = ("the EQ section is held on (toneKingEQActive is not writable). A start with the section off first goes flat, "
                 "its bands to 0 dB and both filters to their open ends, so switching it on starts from no change "
                 "(knob_ceiling.eq_start's rule)")


def eq_start(settings):
    """(Pure.) EQ_START_RULE on {"module/key": stored}. -> a new dict."""
    out = dict(settings)
    if not is_on(out, EQ_SWITCH):
        out.update(EQ_NEUTRAL)
    out[EQ_SWITCH] = "true"
    return out


CHOICE_FILE = "docs/toneking-baseline-choice.json"     # October's measured picks (the original plugin; unconfirmed on X)
LEAD_START_RULE = ("the Rhythm start is the class's factory start; the Lead start is the class's Lead pick already measured in "
                   + CHOICE_FILE + " (`per_channel`), made dry; zero renders. The Lead picks were the best on Lead only, so "
                   "the two starts are not equally good, and the channel cell says so")


def start_name(cls, channel, choice=None):
    """The factory preset (a path below X's preset folder, no suffix) a class starts from on a channel. choice: the
    choice file's body (default: the repo's)."""
    if choice is None:
        choice = json.loads((PLUGIN_ROOT / CHOICE_FILE).read_text())
    name = choice["per_channel"][f"{cls}|{channel.capitalize()} Channel"]
    if channel == "rhythm" and name != choice["presets"][cls]:
        raise SystemExit(f"{cls}: the Rhythm pick is not the class's factory start")
    return name


START_FORMS = ("gate on", "gate as stored")
START_FORM_RULE = ("Morgan's two start forms (board_search_run.choose_start): the given preset made dry (DRY_OFF), then "
                   "SOUND_FORM_RULE; first with the gate on, else with the gate as stored; the first with no audible change. An "
                   "audible change is a key that can sound and differs between the start and `sound_form` of the dry preset. "
                   "A gate that has to be turned on always counts as one, as on Morgan, so no threshold is set for it and an "
                   "off gate starts as stored")


# --- the tables --------------------------------------------------------------------------------------------------------------------

UNCHANGED = "unchanged"                            # every cell's `product`: a switch is the user's call, then its own plan
NOT_READABLE = 0.05                                # an interval inside +-0.05 is not readable by the score


def cell_of(state, table):
    """(Pure.) The first cell, by order, whose `match` the state meets (the last cell's is empty: everything else)."""
    from learn import board as B

    for c in table:
        if B.matches(state, c["match"]):
            return c
    raise SystemExit(f"{state} hits no cell")


def code_of(state, table):
    return cell_of(state, table)["code"]


def guard(table, states):
    """(Pure.) Every state hits exactly one cell by order, every cell is reached, the codes are unique, only the last
    cell catches everything, and no cell switches the product. -> [why]."""
    codes = [c["code"] for c in table]
    out = ["a code twice"] if len(set(codes)) != len(codes) else []
    if [c["code"] for c in table if not c["match"]] != codes[-1:]:
        out.append("the catch-all is not exactly the last cell")
    hit = set()
    for s in states:
        try:
            hit.add(code_of(s, table))
        except SystemExit as e:
            out.append(str(e))
    out += [f"{c} is never reached" for c in codes if c not in hit]
    out += [f"{c['code']} changes the product" for c in table if c.get("product") != UNCHANGED]
    return out


def _cells(*rows):
    return tuple({"code": c, "match": m, "when": w, "then": t, "product": UNCHANGED, **(x[0] if x else {})}
                 for c, m, w, t, *x in rows)


def _states(**axes):
    return [dict(zip(axes, v)) for v in itertools.product(*axes.values())]


def beyond(ln, tol=SEARCH_TOL):
    """(Pure.) A ln ratio further than tol from 0; a missing or non-finite one counts as beyond."""
    return not (isinstance(ln, (int, float)) and math.isfinite(ln) and abs(ln) <= tol)


# Phase A1 -------------------------------------------------------------------------------------------------------------------------

KEY_STOP_KEYS = ("parameters/inputGain",) + CHANNEL_KNOBS["rhythm"] + CHANNEL_KNOBS["lead"] + DRIVES
TKR_STATES = ("the clean Rhythm start, dry", "the crunch Rhythm start, dry", "the crunch Lead start, dry (driven)")
A1_COUNT = {"fresh": 12, "reuse": 9, "latency": 2, "moves": 2 * 53}    # plus two for each twin that is not a state itself
TKR_RULE = ("A1, about 140 renders (a fresh render is two: the priming one, with the same settings, then the one kept). Each "
            "state fresh twice (12); once in a reused process after a changed state (3 each, 9); each of the 53 searched "
            "keys moved once, fresh (106, INVISIBLE_RULE), against its state's fresh render or a fresh twin with the "
            "switches it needs on (2 for each distinct twin, `a1_renders`); an impulse for the latency (2), measured "
            "first. Read by J0 on half A of the judged window, as the fits are (A1_READING); the null in dB is reported beside, "
            "never deciding. `moved` is false when the moved "
            "key's render is bit-identical to its twin, or, where fresh repeats are not bit-exact, no further from it in dB "
            "than the two fresh repeats are from each other. Beside, in TKR-carry and TKR-ok: the keys dropped, fresh "
            "repeats not bit-exact but inside the tolerance, the latency")
A1_READING = ("the input is a unit's true DI and the reference its real-amp recording (tk_fit.unit_inputs): the clean state on the "
              "sealed draw's first clean unit, both crunch states on its first crunch unit (`a1_units`), a key's twin and move on "
              "its state's. ln = ln(J0(this render) / J0(its twin)), both against that recording, half A, at the measured "
              "latency (`a1_ln`, judged by tk_route.half_judge); never one render against the other, whose J0 is 0 when they "
              "agree. The twin: of the second fresh repeat and of the reused render, the state's first fresh render; of a moved "
              "key, `move_plan`'s. A twin without a finite J0 is a named failure")
SILENCE_V6 = ("exact silence is never scored. In A1 a state's own render that is silent is a fault, the first of a process and one "
              "played between two states alike; a moved key that goes silent has moved, its `ln` null (a volume at 0 may do that). "
              "In A2, the fits and every search, a render that is silent before the plugin has sounded is the plugin's fault, "
              "as before; once it has sounded, a silent render stops the run where it is (`silence_stops`): it is counted and "
              "said, no record is written and no rerun is spent. A silent trial used to be judged the worst and the search went on")    # as KEY_AMEND_3 left it, before KEY_AMEND_7
SILENCE_RULE = ("exact silence is never scored, and a plugin that is not ready is never read as silence. Before every render the server plays a "
                "quiet tone, and renders only once the plugin has sounded. Not ready (it never sounds): the plugin's or its server's fault, "
                "whatever the settings (`NotReady`). In A1 that is a named failure, on a moved key too. Everywhere else the run stops where it is: "
                "nothing is scored, no record of a fit and no fault file is written, no rerun and no second pass is spent, and the run goes on once the "
                "cause is known. Ready, and the render is exact zeros: the settings themselves are silent. In A1 a state's own silent render is a "
                "failure, the first of a process and one played between two states alike; a moved key that goes silent has moved, its `ln` "
                "null (a volume at 0 may do that). In A2, the fits, every search and the page's level match a silent render stops the run where it "
                "is, whatever render of its process it is (`silence_stops`): it is counted and said, no record is written and no rerun is spent. A "
                "song of Phase B then records its stop, by FIRST_SONG_RULE and STOPPED_RULE")
# KEY_AMEND_3's place as KEY sealed it on 2026-12-19
SILENCE_V1 = {"rules.silence": ("silence stops a run only where it means the plugin did not start: the first render of a process "
                "(knob_ceiling.py's rule for Morgan X), and in A1 a state's own render. Any later silent render is returned "
                "and judged inf, the worst; in A1 a moved key that goes silent has moved, its `ln` null. In fresh mode every "
                "trial is a process's first render, so only the session's first trial stops it (`Session`)")}
LATENCY_RULE = (f"A1 measures X's latency (board: Morgan {MORGAN_LATENCY} samples). The Tone King judge always passes its own "
                f"value; beyond {LATENCY_NEAR} samples from Morgan's it matters, inside it barely does (at most 0.08%). A lag "
                "stored against Morgan renders moves by the difference: lag + 52 - latency (every_control.tk_lag)")
TKR_TABLE = _cells(
    ("TKR-fault", {"fault": True},
     f"silence (SILENCE_RULE), a crash, zeros past the pre-roll, or two fresh renders of one state more than {SEARCH_TOL} "
     "apart by J0", "fix, rerun once (a1-rerun), then stop"),
    ("TKR-key-stop", {"key_stop": True}, "input gain, a channel knob or a drive control does not move the render",
     "stop; tell the product session (the pack's mapping). No pack edit here"),
    ("TKR-carry", {"carry": True}, f"a reused render more than {SEARCH_TOL} by J0 from its fresh twin, on any state",
     "every search evaluation is fresh and primed: two renders each plus a process start. A2 runs at about 1.7k renders; "
     "Phase B would be about 7.2k and a fit about 540. Back to the user with the measured rate before B or C"),
    ("TKR-ok", {}, "otherwise", "A2"),
)


def tkr_states():
    return _states(fault=(False, True), key_stop=(False, True), carry=(False, True))


def tkr_state(rec):
    """(Pure.) TKR's state from A1's record (SCHEMAS['a1']). A named failure is the fault, however far A1 got; otherwise
    refuses a record that has not moved every searched key once or whose rows are not one for each of TKR_STATES."""
    if rec["failures"]:
        return {"fault": True, "key_stop": False, "carry": False}
    if sorted(r["key"] for r in rec["keys"]) != sorted(SEARCHED):
        off = sorted(set(SEARCHED) ^ {r["key"] for r in rec["keys"]})
        raise SystemExit(f"A1 has not moved each searched key exactly once: {off or 'a key twice'}")
    for part in ("fresh", "reuse"):
        if sorted(str(r["state"]) for r in rec[part]) != sorted(TKR_STATES):
            raise SystemExit(f"A1's {part} rows are {[r['state'] for r in rec[part]]}, not one for each of {TKR_STATES}")
    return {"fault": any(beyond(r["ln"]) for r in rec["fresh"]),
            "key_stop": any(not r["moved"] for r in rec["keys"] if r["key"] in KEY_STOP_KEYS),
            "carry": any(beyond(r["ln"]) for r in rec["reuse"])}


def a1_units(draw):
    """(Pure.) A1_READING's unit of each state, from the sealed draw. -> {one of TKR_STATES: the unit's id}."""
    clean, crunch = (draw["drawn"][c][0] for c in CLASSES)
    return dict(zip(TKR_STATES, (clean, crunch, crunch)))


def a1_ln(j0, j0_twin):
    """(Pure.) A1_READING's ln(J0(render) / J0(its twin)), both against the unit's recording; None for a silent render (J0
    inf). ValueError when the twin has no finite J0 above 0, or the render's is not a number: a failure of A1."""
    if not (math.isfinite(j0_twin) and j0_twin > 0):
        raise ValueError(f"the twin's J0 is {j0_twin}: nothing can be read against it")
    if j0 == math.inf:
        return None
    if not (math.isfinite(j0) and j0 > 0):
        raise ValueError(f"the render's J0 is {j0}")
    return math.log(j0 / j0_twin)


LATE_ALONE = {"S3": PHASE, "V0": CHANNEL_KNOBS["rhythm"][0]}    # the late check's states that are its S0 with one key moved


def late_readings(late):
    """(Pure.) The late check's readings of one key alone -> [{"key", "ln", "apart"}]: a key put back in a changed state
    (`key_put_back`, by its short name), and LATE_ALONE's states against S0."""
    out = []
    for name, r in late["key_put_back"].items():
        key, = [k for k in SEARCHED if k.rsplit("/", 1)[1] == name]
        out.append({"key": key, "ln": r["ln"], "apart": r["apart"]})
    for row in late["rows"]:
        if row["state"] in LATE_ALONE and row["previous"] == "S0":
            out.append({"key": LATE_ALONE[row["state"]], "ln": row["to_previous"]["ln"], "apart": row["to_previous"]["apart"]})
    return out


def dropped_keys(rec, late=None):
    """(Pure.) INVISIBLE_RULE -> the searched keys that leave the space, sorted. rec: A1's record; late: the late check's."""
    rows = list(rec["keys"]) + (late_readings(late) if late else [])
    acts = {r["key"] for r in rows if beyond(r["ln"]) or beyond(r.get("apart"))}
    return sorted({r["key"] for r in rows} - acts)


def render_config(rec, late=None):
    """(Pure.) What A1 fixes for every later render: the evaluation mode, the dropped keys and the judge's latency.
    Refuses on a stop cell. Without late, A1's readings alone: no search runs on that (`search_config`)."""
    code = code_of(tkr_state(rec), TKR_TABLE)
    if code not in ("TKR-carry", "TKR-ok"):
        raise SystemExit(f"{code}: no search runs")
    return {"code": code, "mode": "fresh" if code == "TKR-carry" else "reuse", "latency": int(rec["latency"]),
            "dropped": dropped_keys(rec, late)}


def search_config(data=None, entry=None):
    """`render_config` of the two records KEY_READINGS sealed: the one config A2, a fit and a song search by. It refuses a record
    that is not the sealed one, and a reused process unless the late check passed. tk_render.load_config cannot read the late
    check (the recipe hashes that file), so only this calls it, for KEY_CHECK's own refusal."""
    from learn import tk_render

    entry = (board_entry() if entry is None else entry) or {}
    seal, docs = entry.get(KEY_READINGS) or {}, []
    for path, field in zip((last_record("a1", data), path_of("late_check", data)), SEAL_FIELDS[KEY_READINGS]):
        if path is None or not path.exists():
            raise SystemExit(f"no record for {KEY_READINGS}'s {field}")
        raw = path.read_bytes()
        if seal.get(field) != hashlib.sha256(raw).hexdigest():
            raise SystemExit(f"{path.name} is not the one {KEY_READINGS} sealed ({field})")
        docs.append(json.loads(raw))
    tk_render.load_config(data, entry)
    config = render_config(*docs)
    if config["mode"] == "reuse" and docs[1]["verdict"] != "PASS":
        raise SystemExit("the late check did not pass: no search in a reused process")
    return config


def recheck_row(data=None, entry=None):
    """KEY_RECHECK's row from the stored recheck (RECHECK_RULE): its cell, whether it gives the searches the configuration they run by,
    and its sha256."""
    path = path_of("a1_recheck", data)
    raw, was = path.read_bytes(), search_config(data, entry)
    rec = json.loads(raw)
    code = code_of(tkr_state(rec), TKR_TABLE)
    same = code in ("TKR-ok", "TKR-carry") and render_config(rec, json.loads(path_of("late_check", data).read_text())) == was
    return {"tkr": code, "same_config": same, "a1_sha256": hashlib.sha256(raw).hexdigest()}


def a2_refusal(config, seen=None):
    """(Pure.) Why A2 waits after A1, or None: a KEY_STOP_KEYS control that left the space because J0 does not hear it is
    reported to the orchestrator first. config: `render_config`'s; seen: FILES['dropped_seen'] ({"keys": [...]}), written
    by the orchestrator, or None."""
    told = sorted(set(config["dropped"]) & set(KEY_STOP_KEYS) - set((seen or {}).get("keys") or ()))
    return f"dropped by J0 and not yet seen by the orchestrator: {', '.join(told)}" if told else None


def hold_refusal(rec, sha256, seen=None):
    """(Pure.) Why A2 waits on A1's own hold (`hold_a2`: an output gain not heard as asked, or a dropped key whose sound
    changed), or None. rec, sha256: A1's last record and its file's; seen: FILES['dropped_seen'], whose `hold_a2_seen` is
    that sha256 once the orchestrator has looked at it. A record that does not say it holds nothing is a hold."""
    if rec.get("hold_a2") is False or (seen or {}).get("hold_a2_seen") == sha256:
        return None
    return "A1 holds A2 and the orchestrator has not recorded that it was seen: " + (
        "; ".join(rec.get("before_a2") or ()) or "its record does not say why")


ATTENUATION, ATT_OFF, ATT_ON = "ampParameters/ampAttenuation", "5", "3"    # the manifest's members: "0 dB" and "-9 dB"


def far_end(key, current, lists):
    """(Pure.) Where A1 moves a key: the end of its range further from its value, the switch flipped, the attenuation's
    further end, another mic of the short list."""
    kind, lo, hi, vals = SPEC[key]
    if kind == "switch":
        return "false" if str(current).strip().lower() in ("true", "1") else "true"
    if key == ATTENUATION:
        return vals[-1] if int(current) < len(vals) / 2 else vals[0]
    if kind == "cat":
        side = next(s for s, k in MIC_KEYS.items() if k == key)
        return next(m for m in lists[side] if m != str(current))
    v = min(max(float(current), lo), hi)
    u = math.log(v / lo) / math.log(hi / lo) if kind == "log" else (v - lo) / (hi - lo)
    return f"{lo if u >= 0.5 else hi:g}"


def move_plan(states, lists):
    """(Pure.) INVISIBLE_RULE's moves. states: {one of TKR_STATES: the dry start's settings, as `choose_start` gives them}.
    The Lead knobs move on the Lead state, every other key on the clean Rhythm state. -> [{"key", "state", "twin": the
    settings it is compared with, "to": the moved value}], one a searched key; the moved settings are the twin's with that
    one value changed."""
    if set(states) != set(TKR_STATES):
        raise SystemExit(f"A1's states are {sorted(states)}, not {TKR_STATES}")
    out = []
    for k in SEARCHED:
        name = TKR_STATES[2] if k in CHANNEL_KNOBS["lead"] else TKR_STATES[0]
        twin = dict(states[name])
        twin.update({v: "true" for kind, v in SOUNDS_WHEN.get(k, ()) if kind == "on" and not is_on(twin, v)})
        if k == BYPASS and twin[ATTENUATION] == ATT_OFF:
            twin[ATTENUATION] = ATT_ON                  # with no attenuation there is nothing to bypass
        if not sounds(k, twin):
            raise SystemExit(f"{k} cannot sound on {name!r}")
        out.append({"key": k, "state": name, "twin": twin, "to": far_end(k, twin[k], lists)})
    return out


def a1_renders(plan, states):
    """(Pure.) A1's renders: A1_COUNT and two for each distinct twin that is not a state's own start (139 on the three
    factory starts, read at zero renders)."""
    own = {settings_sha(s) for s in states.values()}
    return sum(A1_COUNT.values()) + 2 * len({settings_sha(m["twin"]) for m in plan} - own)


# Phase A2 -------------------------------------------------------------------------------------------------------------------------

TKS_RULE = ("A2, about 860 renders (`fit_renders`: 270 a fit, two fits; about 322 for the song): the draw's first clean and "
            "first crunch unit fitted on Rhythm (the first two units of Phase C's draw, not extra ones), and one released song "
            "(`a2_song`, named before it runs) through the whole route from its class's dry factory start (no brd-tk-now "
            "preset exists yet), in a folder of its own. Per unit d = ln(final / start) on the held half B. The cell is read "
            f"from the mean d over all the units fitted, two or three, whatever their class ({KEY_AMEND}). A machinery check "
            "on two units and one song: it claims only that the search runs and moves the score. Beside, never deciding: "
            "each unit's d with its class, and, at zero renders, continuous controls left at a range end, before and after the "
            "trim (knob_ceiling.at_limit)")
TKS_TABLE = _cells(
    ("TKS-fault", {"fault": True},
     "a start miss, an unusable render, a route error, or the song route writes neither a preset nor a named fallback",
     "fix, rerun once (a2-rerun), then stop"),
    ("TKS-works", {"works": True}, "the mean d over all the units fitted below -0.05: two, or three on the re-read",
     "Phase B may be asked for (the user's yes)"),
    ("TKS-flat", {"flat": True}, "the first read: both units' d inside +-0.05, so their mean too",
     "no more renders. Report; the user picks: stop the Tone King search, or one reviewed change to the space"),
    ("TKS-more", {"more": True}, "the first read: the mean inside +-0.05 and a unit outside it",
     "undecided: one more unit, the draw's next whatever its class (`next_row`, about 270 renders), and one re-read on the "
     "mean of all three (a2-reread). If that fit faults it is set aside and fitted once more first (`reread_step`)"),
    ("TKS-open", {}, "anything else: the mean above +0.05, or a re-read whose mean is not below -0.05, a third unit that "
     "faulted twice included", "not known: undecided, not failed. Reported to the user as it is, a fault by its name; no more "
     "renders"),
)
TKS_V1 = {                                         # the same places as KEY sealed them on 2026-12-19 (`declaration(v1=True)`)
    "rules.TKS": ("A2, about 860 renders (`fit_renders`: 270 a fit, two fits; about 322 for the song): the draw's first clean and "
                  "first crunch unit fitted on Rhythm (the first two units of Phase C's draw, not extra ones), and one released song "
                  "(`a2_song`, named before it runs) through the whole route from its class's dry factory start (no brd-tk-now "
                  "preset exists yet), in a folder of its own. Per unit d = ln(final / start) on the held half B. A machinery check "
                  "on two units and one song: it claims only that the search runs and moves the score. Beside, at zero renders: "
                  "continuous controls left at a range end, before and after the trim (knob_ceiling.at_limit)"),
    "tables.TKS": _cells(
        ("TKS-fault", {"fault": True},
         "a start miss, an unusable render, a route error, or the song route writes neither a preset nor a named fallback",
         "fix, rerun once (a2-rerun), then stop"),
        ("TKS-works", {"works": True},
         "both units' d below -0.05; on the re-read, each class has a unit below -0.05 and no d is above +0.05",
         "Phase B may be asked for (the user's yes)"),
        ("TKS-flat", {"flat": True}, "both units' d inside +-0.05",
         "no more renders. Report; the user picks: stop the Tone King search, or one reviewed change to the space"),
        ("TKS-more", {"more": True}, "the first read: one class's d below -0.05, the other's inside +-0.05",
         "undecided: one more unit, the draw's next of the class that did not gain (`tks_more`, about 270 renders), and one "
         "re-read on all three (a2-reread). If that fit faults it is set aside and fitted once more first (`reread_step`)"),
        ("TKS-open", {}, "anything else: a d above +0.05, or a re-read that is not TKS-works, a third unit that "
         "faulted twice included", "undecided, not failed: reported to the user as it is, a fault by its name; no more renders")
    ),
}
FIT_RENDERS_RULE = ("a fit, reused process: 2 for the start, 1 + 200 for step 1, 1 + 16 + 48 for step 2, 2 for the final = 270; "
                    "fresh mode: 2 + 400 + 128 + 2 = 532. A song adds the trim-back, its reference and the two levels: about 322 "
                    "as measured on Morgan's 11 songs")


def fit_renders(mode="reuse"):
    """(Pure.) FIT_RENDERS_RULE: the most one fit renders without a rerun."""
    one, two = BUDGETS["step1"], BUDGETS["rooms"] + BUDGETS["mics_eq"]
    return 2 + (1 + one + 1 + two if mode == "reuse" else 2 * (one + two)) + 2


def a2_song(tags):
    """(Pure.) A2's released song, named by rule before anything runs: the first of the released songs' tags, sorted."""
    tags = sorted(set(tags))
    if len(tags) != N_SONGS:
        raise SystemExit(f"{len(tags)} released songs, not {N_SONGS}")
    return tags[0]


def tks_states():
    return [s for s in _states(fault=(False, True), works=(False, True), flat=(False, True), more=(False, True))
            if s["works"] + s["flat"] + s["more"] <= 1]


def tks_mean(units):
    """(Pure.) The mean d over the units fitted, None while one has no finite d."""
    ds = [u["d"] for u in units]
    if not ds or any(isinstance(d, bool) or not isinstance(d, (int, float)) or not math.isfinite(d) for d in ds):
        return None
    return math.fsum(ds) / len(ds)


def tks_state(units, fault=False):
    """(Pure.) units: [{"unit", "cls", "d"}], the first read's two, or three on the one re-read, the added one last; the class
    is not read. fault: the record names one. On the first read a fault is TKS-fault; on the re-read it is the third unit's
    second one, so nothing is decided and the state is TKS-open's."""
    if len(units) not in (2, 3):
        raise SystemExit("TKS reads two units, or three on the re-read")
    first, mean = len(units) == 2, tks_mean(units)
    if not first and tks_mean(units[:2]) is None:
        raise SystemExit("a re-read keeps the first two units' d, and one of them is missing")
    if fault or mean is None:
        return {"fault": first, "works": False, "flat": False, "more": False}
    flat = all(abs(u["d"]) <= NOT_READABLE for u in units)
    return {"fault": False, "works": mean < -NOT_READABLE, "flat": first and flat,
            "more": first and not flat and abs(mean) <= NOT_READABLE}


def tks_mixed(units):
    """(Pure.) R1: TKS-works with a unit that did not gain, said in one line; None in any other case. It never moves the cell."""
    if code_of(tks_state(units), TKS_TABLE) != "TKS-works":
        return None
    gained, worse = (sum(f(u["d"]) for u in units) for f in (lambda d: d < -NOT_READABLE, lambda d: d > NOT_READABLE))
    if gained == len(units):
        return None
    return (f"mixed: {gained} of {len(units)} units gained (d below -{NOT_READABLE}), {worse} got worse (d above +{NOT_READABLE}), "
            f"{len(units) - gained - worse} not readable. The result rests on the {gained} that gained. Any request for Phase B "
            "repeats this line")


def tks_notes(units):
    """(Pure.) What is printed beside the cell and never decides it: the mean, then each unit's d with its class."""
    mean = tks_mean(units)
    return [f"mean d over {len(units)} units: {'none' if mean is None else f'{mean:+.3f}'}"] + [
        f"beside, {u['cls']} {u['unit']}: d {'none' if u['d'] is None else format(u['d'], '+.3f')}" for u in units]


def a2_code(rec):
    """(Pure.) The TKS cell of an A2 record (SCHEMAS['a2']). A unit without a d must have its fault named in `faults`."""
    if not rec["faults"] and any(u["d"] is None for u in rec["units"]):
        raise SystemExit("a unit has no d and the record names no fault")
    return code_of(tks_state(rec["units"], bool(rec["faults"])), TKS_TABLE)


def reread_step(fit, moved):
    """(Pure.) What TKS-more's third unit needs next. fit: its fit record or None; moved: its first, faulted fit is already
    set aside. -> "fit"; "again" (`set_aside` its run folder, then its record, and fit once more); or "write" the re-read,
    the second fault named if there is one."""
    if fit is None:
        return "fit"
    return "write" if fit["usable"] or moved else "again"


def tks_more(units):
    """(Pure.) Does A2's first read ask for one more unit (TKS-more)?"""
    return tks_state(units)["more"]


def next_row(draw):
    """(Pure.) TKS-more's third fit: the first unit in the draw's own order of fits that A2 has not fitted, whatever its class,
    on Rhythm. It is fixed by the sealed draw, so no result picks it."""
    done = {r["unit"] for r in draw["a2"]}
    return {**next(r for r in draw["fits"] if r["unit"] not in done), "channel": CHANNELS[0]}


ATTEMPT_RULE = ("a rerun only after a fault, once: a1-rerun after TKR-fault, a2-rerun after TKS-fault; a2-reread only when A2's "
                "last reading is TKS-more. Each is written once; the last one written is the one read and sealed. A faulted fit "
                "or song is fitted again only after its records are moved aside (`set_aside`: A2's rerun, TKS-more's third unit, "
                "Phase C's refused fits), so none is taken up again and none is deleted. An item that was already moved is left "
                "alone, so a rerun that was interrupted resumes. "
                f"After a song that fell back (`hold_b`), once its cause and fix are on main ({KEY_HOLD_B}), the song's route alone "
                "runs once more (`tk_route check --song-again`), in a folder and a record of its own: both runs are kept, and A2's "
                f"record and cell stand. Phase B opens only when that run's record is on main ({KEY_SONG_AGAIN}) with the route "
                "`search` and no new hold; there is no third run")
HOLD_V1 = {                                        # KEY_AMEND_2's places as KEY sealed them on 2026-12-19
    "rules.attempts": ("a rerun only after a fault, once: a1-rerun after TKR-fault, a2-rerun after TKS-fault; a2-reread only when A2's "
                "last reading is TKS-more. Each is written once; the last one written is the one read and sealed. A faulted fit "
                "or song is fitted again only after its records are moved aside (`set_aside`: A2's rerun, TKS-more's third unit, "
                "Phase C's refused fits), so none is taken up again and none is deleted. An item that was already moved is left "
                "alone, so a rerun that was interrupted resumes"),
    "phases.B.when": "PROPOSED: only on the user's yes (" + KEY_B_GO + ")",
}


def attempt_refusal(name, codes):
    """(Pure.) ATTEMPT_RULE: why one of A1's and A2's records may not be written, or None. codes: {FILES name: its cell}
    for those that exist."""
    if name in codes:
        return f"{name} is written once"
    wants = {"a1": None, "a1_rerun": ("a1", "TKR-fault"), "a2": None, "a2_rerun": ("a2", "TKS-fault"),
             "a2_reread": ("a2_rerun" if "a2_rerun" in codes else "a2", "TKS-more")}[name]
    if wants and codes.get(wants[0]) != wants[1]:
        return f"{name} follows {wants[1]} only; {wants[0]} is {codes.get(wants[0])}"
    return None


def aside_path(path):
    path = pathlib.Path(path)
    return path.with_name(path.name + ".fault")


def set_aside(path, done=None):
    """Moves a faulted record or run folder to `<its name>.fault`, beside it, so its rerun starts clean. done: the rerun's
    own record (a2-rerun, a2-reread; None: Phase C's refused fits have none). While it is not written, a `.fault` that is
    there means "already moved": it is kept, what the rerun has written at `path` since is left alone, and the rerun goes
    on. Once it is written, refused. With nothing at `path` an empty `.fault` marks it, so a resumed rerun does not move its
    own work. -> the `.fault` path."""
    path, to = pathlib.Path(path), aside_path(path)
    if done is not None and pathlib.Path(done).exists():
        raise SystemExit(f"{pathlib.Path(done).name} is written: {path.name} is not rerun again")
    if not to.exists():
        if path.exists():
            path.rename(to)
        else:
            to.parent.mkdir(parents=True, exist_ok=True)
            to.touch()
    return to


def last_record(name, data=None):
    """The path of the A1 ('a1') or A2 ('a2') record that counts (ATTEMPT_RULE), or None when there is none."""
    paths = [path_of(n, data) for n in (name, name + "_rerun", name + "_reread") if n in FILES]
    return next((p for p in reversed(paths) if p.exists()), None)


# Phase B: the deciding read ---------------------------------------------------------------------------------------------------------

READING_RULE = ("board_dial.brdi_share's rule on the cards on the page: a preference 1 for brd-tk-tame, 0 for brd-tk-now, a "
                "listener's tie 0.5, each card one cluster, the 90% jackknife t interval on the mean; at least 6 cards. "
                "Same-sound songs get no card and are reported beside as ties on all songs")
SAME_SOUND_RULE = ("two presets have the same sound when `sound_form` gives the same settings for both, the output gain aside (the "
                   "channel and research's effects compared as stored), so an EQ held on and flat equals an EQ that is off; "
                   "such a song gets no card")
MIN_CARDS = 6                                      # board_dial.MIN_DIFF_CARDS
N_SONGS = 11                                       # the released songs on hand: 4 clean, 7 crunch
SONG_RENDERS = 346                                 # one song's route, as A2's song took: the search 269; the trim, levels and stock checks 77
PAGE_CARDS, MORE_CARDS = 7, 4                      # the page, and the 4 more only after a "not known" and the user's own yes
LETTER_RENDERS = 4                                 # a letter's level match
PHASE_B_V6 = N_SONGS * SONG_RENDERS + 2 * PAGE_CARDS * LETTER_RENDERS    # 3,862, before KEY_AMEND_7
PHASE_B_RENDERS = PHASE_B_V6 + 1                   # START_AGAIN_RULE's: the first song takes one more
POWER = {"cards": PAGE_CARDS, "ties": 0.0, "wins_needed": 6, "by_true_share": {"0.7": 0.33, "0.8": 0.58, "0.9": 0.85},
         "tie_one_in_five": {"0.7": 0.20, "0.8": 0.37, "0.9": 0.63}, "above_when_equal": 0.06,
         "with_the_4_more": {"cards": PAGE_CARDS + MORE_CARDS, "wins_needed": 9,
                             "by_true_share": {"0.7": 0.41, "0.8": 0.69, "0.9": 0.93},
                             "tie_one_in_five": {"0.7": 0.39, "0.8": 0.65, "0.9": 0.89}, "above_when_equal": 0.07}}
POWER_NOTE = ("READING_RULE computed exactly. 7 cards, no ties: heard above needs 6 of 7. The share is the chance that a card that is "
              "no tie goes to brd-tk-tame; with a tie on one card in five the page finds much less. When the two are truly equal it "
              "says 'heard above' 6 times in 100. 'Not known' is the likeliest result; it means too few songs, not that the two "
              "sound the same. The 4 more cards are read only after it, all 11 together. It is told to the user before the "
              "Tone King sitting, and not while survey6 is open")


# The first song's check (TKP): a machinery check on a song's own records ------------------------------------------------------------------

CHECKS = ("first", "lead")
TKP_FAULT_CODES = ("start_miss", "start_score")    # fallbacks that are the plugin's fault, not the song's
FIRST_SONG_RULE = ("there is no separate check run. The first song run is `a2_song`'s, from its brd-tk-now preset, in its own songs/ folder; "
                   "TKP is read from its records alone (the `pre` record). No other song runs until " + KEY_PRE + " holds TKP-ok with "
                   "that record's sha256. If a brd-tk-now preset is on Lead, the first such song (tags in order) is a second check, "
                   "read by the same table, and the rest wait for " + KEY_PRE_LEAD + " too; if the first song is on Lead it is both. "
                   "After TKP-fault, or after TKP-hold once its cause and fix are on main (" + KEY_PRE_FIX["first"] + ", "
                   + KEY_PRE_FIX["lead"] + "), the check's song runs once more, in a folder of its own (songs-pass2/): both passes are "
                   "kept, and the last one is read, sealed and used. There is no third pass. For a check song a render that is silent "
                   "after the plugin has sounded still stops the run and is never scored (SILENCE_RULE); it is recorded as "
                   "TKP-fault by its name, and the one more pass is this rule's")
FIRST_SONG_V6 = FIRST_SONG_RULE                    # before KEY_AMEND_7
FIRST_SONG_RULE = FIRST_SONG_V6 + (
    ". A plugin that was not ready is no such stop: nothing is recorded, and the same pass goes on later. The first song also renders "
    "its start once more (START_AGAIN_RULE)")
START_AGAIN_RULE = ("the first song only, one render more: when step 1 has done its last trial, its start is rendered once more in the same process, about "
                    "200 renders after its first scored render there. The two must be the same bit for bit, over the whole length the "
                    "judge gets. The process's memory at both is logged and kept with it, and decides nothing. No score is read. A difference, or a "
                    "render that is not there, reads as TKP-open: no other song until the orchestrator has it")
RECORD_RECIPE_RULE = (f"every start, search and route record holds the sha256 {KEY_RECIPE_3} sealed (`recipe_sha256`), so a run from an older "
                      "checkout, whose guards still pass, cannot be taken for one on the new server. A record without it, or with another, is "
                      "never taken up, a check song's `pre` record is not written from it, and the songs' seal and the page do not read it. The "
                      f"records made before this rule are A2's: they name none, count as made with {KEY_RECIPE_2}, and keep reading as they are")
RECHECK_RULE = ("A1 in full once more on recipe 3, 139 renders, by its own code, plan, units and table (`tk_render check --recheck`, once), into a record of "
                "its own: it certifies a server, and the server changed. Phases B and C open only when that record reads the same cell as the sealed "
                f"one ({KEY_CHECK}) and, with the sealed late check, gives the searches the same mode, latency and dropped keys; anything else goes to the "
                "orchestrator. The searches keep taking their configuration from the sealed records. The late check is not run again: every "
                "command now has a plugin instance of its own, so no setting can be left over from the render before, and 127 "
                "presets were bit-identical fresh and one after another. A2 is not run again: its evidence is in " + KEY_AMEND_7)
STOPPED_RULE = ("a song that is not a check and stops on a crash or a silent render: the stop is recorded in its folder (fault.json), nothing "
                "of it is scored, and the run ends there. Once its cause is recorded beside the checks' records (songs-check/, kept "
                "outside git, naming that stop by its sha256), the song runs once more, in songs-pass2/. A second stop gives it no "
                "card: it is reported with its reason, it counts as its given preset in the beside score, as a song that fell back does, "
                f"and the other songs go on. There is no third run. One more run is up to {SONG_RENDERS} renders beyond Phase B's total")
TKP_V6 = _cells(
    ("TKP-fault", {"fault": True},
     "a crash, a silent or non-finite render, a start miss twice, or neither a preset nor a named fallback",
     "fix, then one more pass in a folder of its own; a second fault stops Phase B and is reported"),
    ("TKP-hold", {"hold": True}, "the route fell back with a named reason",
     "no other song until the cause and fix are recorded; then one more pass in a folder of its own"),
    ("TKP-ok", {"ok": True}, "the route reached the search; every trial holds both half scores; the three renders are kept; the fresh "
     f"final is within {SEARCH_TOL} of the search's own value", "the other songs may run"),
    ("TKP-open", {}, "anything else, such as a half left out as blank or an incomplete record",
     "not known: to the orchestrator; no other song until it is read, and going on after it takes an amendment"),
)    # before KEY_AMEND_7
TKP_TABLE = tuple({**c, "when": c["when"] + ("; the first song's start rendered once more is bit-identical to its first scored render "
                                             "(START_AGAIN_RULE)")} if c["code"] == "TKP-ok" else c for c in TKP_V6)


def tkp_states():
    return [s for s in _states(fault=(False, True), hold=(False, True), ok=(False, True)) if sum(s.values()) <= 1]


def tkp_state(rec):
    """(Pure.) TKP's state from a `pre` record (SCHEMAS). What the record does not say is never read as ok."""
    route, code, h = rec.get("route"), rec.get("code"), rec.get("halves") or {}
    named = route == "search" and code is None or route == "fallback" and code in FALLBACKS
    if rec.get("fault") is not None or not named or code in TKP_FAULT_CODES:
        return {"fault": True, "hold": False, "ok": False}
    if route == "fallback":
        return {"fault": False, "hold": True, "ok": False}
    n, same = h.get("trials"), rec.get("check") != "first" or (rec.get("start_again") or {}).get("bit_exact") is True
    whole = isinstance(n, int) and not isinstance(n, bool) and n > 0 and h.get("both") == n and h.get("blank") == []
    return {"fault": False, "hold": False,
            "ok": whole and same and set(rec.get("kept") or ()) == set(SONG_KEPT) and not beyond(rec.get("final_ln"))}


def tkp_code(rec):
    return code_of(tkp_state(rec), TKP_TABLE)


BRDTK_TABLE = _cells(
    ("BRDTK-thin", {"thin": True}, f"under {MIN_CARDS} of the {N_SONGS} songs differ in sound",
     "no page, no sitting; brd-tk-now stays. The fallbacks' reasons are reported: a route fault to find, not a result", {"best": NOW}),
    ("BRDTK-void", {"read": False}, "under 85% answered (board.min_read)",
     "no read; the sitting is asked for once more", {"best": NOW}),
    ("BRDTK-above", {"reading": "heard above"}, "the share's 90% interval above 0.5 (6 or 7 of 7)",
     "brd-tk-tame is Tone King's current best and brd-tk-dial's opponent. The product switch is the user's call", {"best": TAME}),
    ("BRDTK-below", {"reading": "heard below"}, "the share's 90% interval below 0.5",
     "brd-tk-now stays. The Tone King search parks; brd-tk-dial's design (network, then search) goes to the user before any fan",
     {"best": NOW}),
    ("BRDTK-level-newer", {"share_ge_half": True}, "not known: the interval spans 0.5, the share 0.5 or more",
     "by the standing tie rule (2026-12-16) brd-tk-tame becomes current best. The reason that could keep brd-tk-now is the cost of "
     "a second plugin's route. The user confirms either way; the 4 more cards are recommended first", {"best": TAME}),
    ("BRDTK-level-keep", {}, "not known: the interval spans 0.5, the share under 0.5",
     "brd-tk-now stays: the ear leans against and it would add a route. The 4 more cards are recommended first; the stored "
     "untrimmed answers are the next thing to hear if the user wants one", {"best": NOW}),
)
NOT_KNOWN_CELLS = ("BRDTK-level-newer", "BRDTK-level-keep")
PAGE_B_V1 = {                                      # KEY_AMEND_5's places in the read, as KEY sealed them on 2026-12-19
    "read.power": {"cards": N_SONGS, "ties": 0.0, "wins_needed": 9, "by_true_share": {"0.7": 0.31, "0.75": 0.45, "0.8": 0.62,
                                                                             "0.9": 0.91}},
    "read.power_note": ("board.power, 11 cards, no ties: heard above needs 9 of 11. 'Not known' is the likeliest result. It is told to "
              "the user before the sitting"),
    "tables.BRDTK": _cells(
    ("BRDTK-thin", {"thin": True}, f"under {MIN_CARDS} cards differ", "no page, no sitting; brd-tk-now stays", {"best": NOW}),
    ("BRDTK-void", {"read": False}, "under 85% answered (board.min_read)",
     "no read; the sitting is asked for once more", {"best": NOW}),
    ("BRDTK-above", {"reading": "heard above"}, "the share's 90% interval above 0.5",
     "brd-tk-tame is Tone King's current best and brd-tk-dial's opponent", {"best": TAME}),
    ("BRDTK-below", {"reading": "heard below"}, "the share's 90% interval below 0.5",
     "brd-tk-now stays. brd-tk-dial's design (network, then search) goes to the user before any fan", {"best": NOW}),
    ("BRDTK-level-newer", {"share_ge_half": True}, "the interval spans 0.5, the share 0.5 or more",
     "default by the standing tie rule (2026-12-16): brd-tk-tame becomes current best. The reason that could keep brd-tk-now "
     "is the cost of a second plugin's route. The user confirms either way", {"best": TAME}),
    ("BRDTK-level-keep", {}, "the interval spans 0.5, the share under 0.5",
     "brd-tk-now stays. Stated reason: the ear leans against and it would add a route", {"best": NOW}),
),
}


def song_order(tags):
    """(Pure.) CARD_RULE's order of the songs, fixed by the tags alone: sorted, then shuffled by the board's page seed and the read."""
    import random

    from learn import board as B

    out = sorted(set(tags))
    if len(out) != N_SONGS:
        raise SystemExit(f"{len(out)} songs, not {N_SONGS}")
    random.Random(f"{B.PAGE_SEED}|{READ}|songs").shuffle(out)
    return out


def page_songs(tags, with_card, more=False):
    """(Pure.) CARD_RULE: the first 7 songs of `song_order` that have a card, or with more the next 4. with_card: the tags whose
    two presets differ in sound. Refuses under MIN_CARDS (BRDTK-thin)."""
    has = [t for t in song_order(tags) if t in set(with_card)]
    if len(has) < MIN_CARDS:
        raise SystemExit(f"BRDTK-thin: {len(has)} songs differ, under {MIN_CARDS}: no page")
    return has[PAGE_CARDS:PAGE_CARDS + MORE_CARDS] if more else has[:PAGE_CARDS]


CARD_RULE = (f"{PAGE_CARDS} cards: the first {PAGE_CARDS} songs, in an order drawn from the tags alone (`song_order`), whose two presets differ in "
             f"sound (SAME_SOUND_RULE; a song that fell back has none). The order was fixed before any brd-tk-now preset "
             f"existed, and no score picks a card. The next {MORE_CARDS} such songs are the more cards")
MORE_RULE = (f"the {MORE_CARDS} more cards: only after the first read is not known ({' or '.join(NOT_KNOWN_CELLS)}) and sealed "
             f"({KEY_READ_OUT}), recommended to the user then, built only on his own yes ({KEY_MORE_GO}), once. They join the same page "
             f"and db as cards {PAGE_CARDS + 1} to {PAGE_CARDS + MORE_CARDS}. All the cards are then read together by the same rule (9 of 11). Declared "
             "before any card was heard")
CLOSE_VALUES = {"very": 3, "close": 2, "some": 1, "far": 0}    # ear_vreal.CLOSE_VALUE: the earlier board pages' rating
PAGE_ANSWER_V7 = {                                 # one card's answer in survey8, by its field, before KEY_PAGE_RULES
    "closer": "'A', 'B' or 'tie': the only one that decides", "close": "{'A', 'B': 'very', 'close', 'some' or 'far'}, optional",
    "enough": "'yes', 'no' or None: 'Is the closer one close enough to use?', optional",
    "controls_seen": "bool: 'I looked at the knobs for this song'",
    "preset_recognised": "bool: 'I recognised one of the presets'", "note": "text, optional"}
PAGE_ANSWER = {**PAGE_ANSWER_V7,
               "di": "'good', 'usable', 'bad' or None: 'Does the DI sound right for this part?', optional; it never decides",
               "preset_heard_before_pick": "bool, saved by the page itself: a letter's clip was played on the card before `closer` was answered"}
BESIDE_READ_V7 = ("beside the read, never deciding: the share without the cards where either box is ticked (`unticked`), by the same rule; "
                    "each entry's closeness ratings (very close 3, close 2, somewhat 1, not close 0) and their gap where both "
                    "letters are rated; how often the closer one is close enough to use; the "
                    "songs with the same sound as ties. Over all 11 songs, in the hand-back only: brd-tk-tame's score against "
                    "brd-tk-now's through the rebuilt signal on both halves, its mean with a 90% interval, 'not readable' "
                    f"inside +-{NOT_READABLE}; it is in-sample, through the rebuilt signal, and no true guitar exists for these songs")
BESIDE_READ_RULE = BESIDE_READ_V7 + (". Counted over the cards on the page: how many DIs he called good, usable or bad, and on how many cards he played "
                                     "a letter's clip before his pick; and the share without them (`picked_first`), by the same rule")


def unticked(answers):
    """(Pure.) BESIDE_READ_RULE: the answered cards with neither box ticked. answers: {tag: PAGE_ANSWER's fields}. -> [tag]"""
    return sorted(t for t, a in answers.items() if a.get("closer") and not (a.get("controls_seen") or a.get("preset_recognised")))


def picked_first(answers):
    """(Pure.) BESIDE_READ_RULE: the answered cards on which no letter's clip was played before the pick. -> [tag]"""
    return sorted(t for t, a in answers.items() if a.get("closer") and not a.get("preset_heard_before_pick"))


def distinct_dry(presets, neutral):
    """(Pure.) How many different presets there are once the effects and the output gain are off: by `sound_form`, or as they are
    when there is no such form. presets: [S]. For the entry's own record and the orchestrator (NOW_RULES)."""
    def form(s):
        plain = dry(s)[0]
        try:
            plain = sound_form(plain, neutral)
        except ValueError:
            pass
        return settings_sha({k: v for k, v in plain.items() if k != OUTPUT and k not in BLOCK_KEYS})
    return len({form(s) for s in presets})


def brdtk_states():
    """Every reachable state: a thin page, a page not read, then each reading with the shares it allows."""
    read = [("heard above", True), ("heard below", False), ("not known by ear", True), ("not known by ear", False)]
    return [{"thin": True, "read": False, "reading": None, "share_ge_half": None},
            {"thin": False, "read": False, "reading": None, "share_ge_half": None}] + [
        {"thin": False, "read": True, "reading": r, "share_ge_half": s} for r, s in read]


def brdtk_share(cards, no_card=0):
    """READING_RULE (`board_dial.brdi_share`, imported; scipy or numpy where it needs them)."""
    from learn import board_dial as D

    return D.brdi_share(cards, no_card)


def brdtk_state(n_cards, n_answered=0, share=None):
    """(Pure.) BRDTK's state. n_cards: the cards on the page; n_answered: those answered; share: `brdtk_share`'s row on
    the answered cards."""
    from learn import board as B

    if n_answered > n_cards:
        raise SystemExit(f"{n_answered} answers on {n_cards} cards")
    if n_cards < MIN_CARDS:
        return {"thin": True, "read": False, "reading": None, "share_ge_half": None}
    if n_answered < B.min_read(n_cards):
        return {"thin": False, "read": False, "reading": None, "share_ge_half": None}
    got, reading = (share or {}).get("share"), (share or {}).get("reading")
    if isinstance(got, bool) or not isinstance(got, (int, float)) or not 0 <= got <= 1:
        raise SystemExit(f"the page's share is {got!r}: not a share")           # a missing or NaN share is never read as keep
    if reading not in {s["reading"] for s in brdtk_states()} - {None}:
        raise SystemExit(f"the page's reading is {reading!r}")
    return {"thin": False, "read": True, "reading": reading, "share_ge_half": got >= 0.5}


# Phase C ----------------------------------------------------------------------------------------------------------------------------

FITS_PER_CLASS = 15                                # units a class; each on both channels: 60 fits
MIN_CELL = 15                                      # usable fits a class and channel before a centre is written
USABLE_SHARE = 0.80
CHECKPOINTS, FIRST_FITS, BUDGET_SHARE = (50, 100, 200), 24, 0.90
GAIN_TRIALS = (50, 100, 150, 200)                  # ROUTE_STEPS' beside line: the share of step 1's gain by these trials
TKC_RULE = ("labels, not a measurement. Per class, d = ln(final / start) on the held half B over both channels' usable fits, "
            "the mean's 90% interval clustered by unit (a unit's two channel fits share it). The pool takes the first cell, "
            "by order, that any class hits: it names the next step. The centres follow each class's own cell "
            "(`centre_classes`): a class on TKC-labels gets its two, whatever the other class reads; any other class gets none")
TKC_TABLE = _cells(
    ("TKC-thin", {"thin": True}, "under 80% of a class's fits usable",
     "fix the refusals, rerun those once; still thin after it: no centre for that class, stop and report"),
    ("TKC-none", {"none": True}, "a class's held half decided not below its start (interval above 0, or inside +-0.05)",
     "no fitted centre for that class. The user is told; factory-centred draws are the named fallback, with October's "
     "failure beside it"),
    ("TKC-open", {"open": True}, f"a class undecided, or a cell under {MIN_CELL} usable fits",
     "no centre for that class yet. More units of it from the reserve until decided or the supply ends, then to the user"),
    ("TKC-labels", {}, f"every cell has {MIN_CELL} or more usable fits and both classes are decided below their start",
     "both classes' centres written"),
)


def tkc_states():
    return _states(thin=(False, True), none=(False, True), open=(False, True))


def _inside(lo, hi):
    return -NOT_READABLE <= lo and hi <= NOT_READABLE


def tkc_class(row):
    """(Pure.) One class's state. row: {"drawn", "usable", "cells": {"rhythm": n, "lead": n}, "lo90", "hi90"}."""
    lo, hi = row.get("lo90"), row.get("hi90")
    known = lo is not None and hi is not None and math.isfinite(lo) and math.isfinite(hi)
    return {"thin": row["usable"] < USABLE_SHARE * row["drawn"],
            "none": known and (lo > 0 or _inside(lo, hi)),
            "open": not known or lo <= 0 <= hi or min(row["cells"][c] for c in CHANNELS) < MIN_CELL}


def tkc_pool(rows):
    """(Pure.) {class: row} -> the pool's state: a flag is set when any class sets it."""
    each = [tkc_class(rows[c]) for c in CLASSES]
    return {k: any(s[k] for s in each) for k in ("thin", "none", "open")}


def centre_classes(rows):
    """(Pure.) {class: row} -> the classes whose own cell is TKC-labels: only these get centres."""
    return [c for c in CLASSES if code_of(tkc_class(rows[c]), TKC_TABLE) == "TKC-labels"]


CH_RULE = ("beside, zero renders: per unit, the channel picked by the search half A against a blind pick (the mean of the two "
           "channels), as ln on the held half B; the mean's 90% interval by unit. It compares two starts of unequal quality "
           "as well as two channels (LEAD_START_RULE); its row says so")
CH_STOCK_ROW = ("Phase C's channel read has one more row, beside: the stock-guitar pick, that is the channel whose dry start, played by the "
                "class's stock guitars, scores closer to the unit's recording, against the fits' own answer for that unit. Its "
                "renders are counted in Phase C's own plan")
CH_TABLE = _cells(
    ("CH-pays", {"below": True}, "the interval below 0", "brd-tk-dial treats the channel as Morgan's amp"),
    ("CH-small", {"small": True}, "the interval inside +-0.05, or above 0", "the channel is one more switch"),
    ("CH-open", {}, "otherwise",
     "undecided: both per-channel answers are kept and the channel stays research's; re-read when more units are in"),
)


def ch_states():
    return _states(below=(False, True), small=(False, True))


def ch_state(lo, hi):
    """(Pure.)"""
    if lo is None or hi is None or not (math.isfinite(lo) and math.isfinite(hi)):
        return {"below": False, "small": False}
    return {"below": hi < 0, "small": lo > 0 or _inside(lo, hi)}


def fit_budget(gains):
    """(Pure.) The remaining fits' budget: the smallest checkpoint whose mean gain over the first 24 fits reaches 90% of
    200's; 200 when 200 itself gains nothing. gains: {checkpoint: mean of -ln(best so far / start)}."""
    top = gains[CHECKPOINTS[-1]]
    return next((c for c in CHECKPOINTS if top > 0 and gains[c] >= BUDGET_SHARE * top - 1e-12), CHECKPOINTS[-1])


TABLES = {"TKR": (TKR_TABLE, tkr_states), "TKS": (TKS_TABLE, tks_states), "TKP": (TKP_TABLE, tkp_states), "BRDTK": (BRDTK_TABLE, brdtk_states),
          "TKC": (TKC_TABLE, tkc_states), "CH": (CH_TABLE, ch_states)}


def table_report():
    return {name: guard(t, f()) for name, (t, f) in TABLES.items()}


# --- what may run, and when ----------------------------------------------------------------------------------------------------------

B_ORDER_V6 = ("B1: the Morgan X User folder hashed, then brd-tk-now, sealed (" + KEY_NOW + "). "
              f"B2: the first song, which is also the check ({SONG_RENDERS} renders; " + KEY_PRE + "). "
              f"B3: the other {N_SONGS - 1}, the first Lead one alone before the rest ({(N_SONGS - 1) * SONG_RENDERS}; " + KEY_SONGS + "). "
              f"B4, only after survey6 (SURVEY6_RULE): the page and the install ({2 * PAGE_CARDS * LETTER_RENDERS}). B5: the sitting and the "
              f"read. Beyond the total: {SONG_RENDERS} for a check's one more pass, {2 * MORE_CARDS * LETTER_RENDERS} for the "
              f"{MORE_CARDS} more cards")
B_ORDER = B_ORDER_V6.replace(f"the check ({SONG_RENDERS} renders;", f"the check ({SONG_RENDERS + 1} renders, one of them START_AGAIN_RULE's;").replace(
    f"Beyond the total: {SONG_RENDERS} for", f"Beyond the total: up to {SONG_RENDERS + 1} for")
A1_RECHECK_RENDERS = 139                           # RECHECK_RULE's, counted by `a1_renders` on the sealed starts and draw

PHASES = {
    "C0": {"what": "the unit census; the fits' draw sealed", "renders": 0, "when": "after the declaration's review"},
    "A1": {"what": "the renderer check, the latency, the rate", "renders": 140,
           "when": "after the review and the sealed draw: it reads on the draw's first unit of each class"},
    "A2": {"what": "the search check: two units on Rhythm, one released song through the route", "renders": 860,
           "when": "after A1; about 270 more only on TKS-more, and once again if that fit faults"},
    "B": {"what": "brd-tk-now on 11 songs, brd-tk-tame, brdtk-1", "renders": PHASE_B_RENDERS, "agent_runs": "11, up to 22",
          "order": B_ORDER,
          "when": "PROPOSED: only on the user's yes (" + KEY_B_GO + "), and while A2's song fell back (`hold_b`) not before "
                  "its cause and fix (" + KEY_HOLD_B + ") and its one more run (" + KEY_SONG_AGAIN + ": route `search`, no new "
                  "hold) are on main"},
    "C": {"what": "the other 58 fits", "renders": 15700,
          "when": "HELD until brdi-1 is read (" + KEY_BRDI_OUT + ") and the user decides (" + KEY_C_GO + ")"},
}
RATES = {"seconds_per_render": 1.49, "note": "one 34-render smoke on the original plugin, 2026-10-22; replaced by A1's",
         "renders_per_song": SONG_RENDERS, "renders_per_fit": 270, "fresh_mode": {"A2": 1700, "B": 7200, "fit": 540}}


def _gave(entry, key):
    return isinstance((entry or {}).get(key), dict) and (entry or {})[key].get("go") is True


def hold_b_refusal(entry):
    """(Pure.) R2: why Phase B is held by A2's song, or None. KEY_CHECK must say whether it is (`hold_b`, null when not). A hold is
    lifted only by both its cause and fix (KEY_HOLD_B) and the song's one more run (KEY_SONG_AGAIN), which reached the search and
    set no new hold."""
    e = entry or {}
    check, again = e.get(KEY_CHECK) or {}, e.get(KEY_SONG_AGAIN)
    if "hold_b" not in check:
        return f"{KEY_CHECK} does not say whether A2's song holds Phase B (hold_b)"
    if check["hold_b"] is None:
        return None
    if not fix_recorded(e):
        return f"A2's song holds Phase B and {KEY_HOLD_B} does not hold its cause and fix: {check['hold_b']}"
    if again is None:
        return f"A2's song holds Phase B until it has run once more ({KEY_SONG_AGAIN}): {check['hold_b']}"
    if not isinstance(again, dict) or not set(SEAL_FIELDS[KEY_SONG_AGAIN]) <= set(again) or not again["sha256"]:
        return f"{KEY_SONG_AGAIN} does not hold {', '.join(SEAL_FIELDS[KEY_SONG_AGAIN])}"
    if again["route"] != "search" or again["hold_b"] is not None:
        return f"the song's second run holds Phase B ({KEY_SONG_AGAIN}): route {again['route']}, hold {again['hold_b']}"
    return None


def recheck_refusal(entry):
    """(Pure.) RECHECK_RULE: why Phases B and C wait for A1's recheck, or None."""
    e = entry or {}
    got, was = e.get(KEY_RECHECK) or {}, (e.get(KEY_CHECK) or {}).get("tkr")
    if not got.get("a1_sha256"):
        return f"{KEY_RECHECK} does not hold A1's recheck on recipe 3"
    if got.get("tkr") != was or got.get("same_config") is not True:
        return f"A1's recheck reads {got.get('tkr')}, the same configuration: {got.get('same_config')}. The sealed one is {was}"
    return None


def fix_recorded(entry, key=KEY_HOLD_B):
    """(Pure.) Does the ledger hold the cause and the fix of a hold (A2's, or with KEY_PRE_FIX's keys a check song's), both in words?"""
    fixed = (entry or {}).get(key)
    return isinstance(fixed, dict) and all(isinstance(fixed.get(f), str) and fixed[f].strip() for f in SEAL_FIELDS[key])


def song_again_refusal(rec, entry, done=False):
    """(Pure.) ATTEMPT_RULE: why A2's song may not run once more, or None. rec: A2's last record or None; done: that run's own
    record is written."""
    if done:
        return "the song ran once more already: never a third time"
    if rec is None or not rec.get("hold_b"):
        return "the song runs once more only after A2 held Phase B (hold_b)"
    code = a2_code(rec)
    if code in ("TKS-fault", "TKS-more"):
        return f"{code}: A2's own next step comes first"
    return None if fix_recorded(entry) else f"{KEY_HOLD_B} does not hold the cause and the fix of the hold"


def phase_refusal(phase, entry):
    """(Pure.) Why a phase may not run, or None. entry: the `board` entry of origin/main's ledger
    (`board_entry`). A song of Phase B has more to wait for: `song_refusal`. Every phase waits for the merged declaration and its amendments; A1 and A2 for the recipe and the draw; A2, B and C
    for the records the key rule reads (KEY_READINGS); B and C for
    TKR-ok or TKR-carry, and for TKS-works, or TKS-flat or TKS-open with the user's recorded choice to go on (KEY_TKS_GO, naming that cell). Both also wait
    for A1's recheck (`recheck_refusal`). That opens neither alone: B then waits for `hold_b_refusal` and the user's yes (KEY_B_GO), C for brdi-1's outcome, the user's go (KEY_C_GO) and
    an empty C_FIXES_OWED."""
    e = entry or {}
    if phase not in PHASES:
        raise ValueError(f"no phase {phase!r}")
    if e.get(KEY) != declaration(v1=True):
        return f"origin/main's ledger does not hold this {KEY}"
    for key in AMENDED:
        if e.get(key) != amendment(key):
            return f"origin/main's ledger does not hold this {key}"
    if phase == "C0":
        return None
    for key in (KEY_RECIPE, KEY_RECIPE_2, KEY_RECIPE_3):
        if not e.get(key):
            return f"{key} is not sealed"
    if not e.get(KEY_FIT_DRAW):
        return f"{KEY_FIT_DRAW} is not sealed"
    if phase == "A1":
        return None
    if not e.get(KEY_READINGS):
        return f"{KEY_READINGS} is not sealed"
    if phase == "A2":
        return None
    check = e.get(KEY_CHECK) or {}
    if check.get("tkr") not in ("TKR-ok", "TKR-carry"):
        return f"{KEY_CHECK} does not hold TKR-ok or TKR-carry (it holds {check.get('tkr')})"
    tks = check.get("tks")
    chose = tks in ("TKS-flat", "TKS-open") and _gave(e, KEY_TKS_GO) and e[KEY_TKS_GO].get("code") == tks
    if tks != "TKS-works" and not chose:
        return (f"{KEY_CHECK} does not hold TKS-works and {KEY_TKS_GO} does not hold the user's choice to go on after "
                f"TKS-flat or TKS-open (it holds {tks})")
    if recheck_refusal(e):
        return recheck_refusal(e)
    if phase == "B" and hold_b_refusal(e):
        return hold_b_refusal(e)
    if phase == "C" and not e.get(KEY_BRDI_OUT):
        return "Phase C is held until brdi-1 is read"
    go = KEY_B_GO if phase == "B" else KEY_C_GO
    if not _gave(e, go):
        return f"Phase {phase} is {'proposed' if phase == 'B' else 'held'}: no user's yes ({go})"
    if check.get("tkr") == "TKR-carry" and e[go].get("rate_seen") is not True:
        return f"TKR-carry: {go} does not say the user saw the measured rate"
    if phase == "C" and C_FIXES_OWED:
        return f"Phase C is shut until these are fixed: {'; '.join(C_FIXES_OWED)}"
    return None


# The guards: every function that renders, writes a phase's record or touches the page calls one of these first (GUARDS).

def board_entry():
    """origin/main's `board` ledger entry (`product_parity.main_entry`): the one place the guards read it."""
    from learn import product_parity as PP

    return PP.main_entry()


def _stop(why):
    if why:
        raise SystemExit(why)


def require_phase(phase, entry=None):
    """`phase_refusal`, enforced."""
    _stop(phase_refusal(phase, board_entry() if entry is None else entry))


def survey6_done(data=None, entry=None):
    """Is survey6 (brdi-1's page) answered, its answers sealed first (SURVEY6_RULE)? FILES['survey6_flag'] says {"answered": true}
    with the answers' sha256 that KEY_BRDI_ANSWERS holds on main."""
    entry = (board_entry() if entry is None else entry) or {}
    sealed = entry.get(KEY_BRDI_ANSWERS)
    try:
        flag = json.loads(path_of("survey6_flag", data).read_text())
        return flag.get("answered") is True and bool(sealed["sha256"]) and flag.get("answers_sha256") == sealed["sha256"]
    except (OSError, ValueError, AttributeError, KeyError, TypeError):
        return False


def page_refusal(entry, survey6_done):
    """(Pure.) Why nothing of brdtk-1's page may be staged, built or installed, or None: Phase B's refusal, or survey6 not
    answered yet, or its answers not sealed (SURVEY6_RULE). survey6_done: that function's answer."""
    why = phase_refusal("B", entry)
    if why is None and survey6_done is not True:
        why = "survey6 is not answered yet, or its answers are not sealed: no Tone King page, no staged files and no install"
    return why


def require_page(data=None, entry=None):
    """`page_refusal`, enforced: every step of the page, from its key to the install."""
    entry = board_entry() if entry is None else entry
    _stop(page_refusal(entry, survey6_done(data, entry or {})))


def quiet_refusal(data=None):
    """SURVEY6_RULE: why no Tone King render may start now, or None. FILES['quiet'], written by the orchestrator while the user sits
    the Morgan page: {"quiet": true}; {"quiet": false}, or no file, when he does not. Anything else counts as quiet."""
    path = path_of("quiet", data)
    if not path.exists():
        return None
    try:
        if json.loads(path.read_text())["quiet"] is False:
            return None
    except (OSError, ValueError, KeyError, TypeError):
        pass
    return "quiet.json: the user is at the plugin, so no Tone King render starts; the run goes on when it says false"


def require_quiet(data=None):
    """`quiet_refusal`, enforced: before each song, each agent run and the level match."""
    _stop(quiet_refusal(data))


def more_refusal(entry, read):
    """(Pure.) MORE_RULE: why the 4 more cards may not be built, or None. read: the first read's record (FILES['read']) or None."""
    e = entry or {}
    code = (read or {}).get("code")
    if code not in NOT_KNOWN_CELLS:
        return f"the more cards follow a first read that is not known; it is {code}"
    if (e.get(KEY_READ_OUT) or {}).get("code") != code:
        return f"{KEY_READ_OUT} does not hold {code}: the first read is sealed first"
    if not _gave(e, KEY_MORE_GO):
        return f"no user's yes to the more cards ({KEY_MORE_GO})"
    return f"{KEY_READ_MORE} is sealed: the more cards are read once" if e.get(KEY_READ_MORE) else None


def released_tags(entry):
    """(Pure.) The released songs' tags, from brdi-1's sealed record on main (KEY_DIAL_RELEASED)."""
    tags = sorted(((entry or {}).get(KEY_DIAL_RELEASED) or {}).get("songs") or ())
    if len(tags) != N_SONGS:
        raise SystemExit(f"{KEY_DIAL_RELEASED} holds {len(tags)} songs, not {N_SONGS}")
    return tags


def check_tags(tags, lead=()):
    """(Pure.) FIRST_SONG_RULE's check songs. tags: the 11; lead: those whose brd-tk-now preset is on Lead. -> {"first": `a2_song`'s,
    "lead": the first Lead one or None (none is on Lead, or the first song is)}."""
    tags, lead = set(tags), sorted(set(lead))
    first = a2_song(tags)
    if set(lead) - set(tags):
        raise SystemExit("a tag on Lead is not one of the songs")
    return {"first": first, "lead": None if not lead or first in lead else lead[0]}


def run_order(tags, lead=()):
    """(Pure.) The order the songs run in: the check songs first, then the rest by tag."""
    tags = sorted(set(tags))
    first = [t for t in check_tags(tags, lead).values() if t]
    return first + [t for t in tags if t not in first]


def check_open_refusal(check, entry, passes):
    """(Pure.) Why a check does not open the songs behind it yet, or None: its key on main holds TKP-ok and the sha256 of its last
    pass's record, which reads TKP-ok itself. passes: {(check, 1 or 2): (its TKP cell, its record's sha256)} for those stored."""
    key, seal = PRE_KEYS[check], (entry or {}).get(PRE_KEYS[check])
    last = passes.get((check, 2)) or passes.get((check, 1))
    if not isinstance(seal, dict) or seal.get("tkp") != "TKP-ok":
        return f"{key} does not hold TKP-ok: the other songs wait for the {check} check"
    if last is None or not seal.get("sha256") or tuple(last) != ("TKP-ok", seal["sha256"]):
        return f"the {check} check's last stored record is not the one {key} sealed as TKP-ok"
    return None


def stored_stop(tag, data=None):
    """STOPPED_RULE: a song's recorded stop in songs/, or None. -> {"fault_sha256", "cause": does FILES['cause'] name this stop with a
    cause, "again": its one more run's route record is there, "second": that run stopped too}."""
    first, second = path_of("song", data, tag=tag), path_of("song_pass2", data, tag=tag)
    if not (first / RUN_FILES["fault"]).exists():
        return None
    sha = hashlib.sha256((first / RUN_FILES["fault"]).read_bytes()).hexdigest()
    try:
        rec = json.loads(path_of("cause", data, tag=tag).read_text())
        named = (not record_problems("cause", rec) and rec["tag"] == tag and rec["fault_sha256"] == sha
                 and isinstance(rec["cause"], str) and bool(rec["cause"].strip()))
    except (OSError, ValueError, AttributeError):
        named = False
    return {"fault_sha256": sha, "cause": named, "again": (second / RUN_FILES["route"]).exists(),
            "second": (second / RUN_FILES["fault"]).exists()}


def cause_doc(tag, data=None, cause=""):
    """STOPPED_RULE: the body of FILES['cause'] for a song that stopped; the orchestrator fills in `cause`."""
    return {"schema": SCHEMAS["cause"][0], "tag": tag, "fault_sha256": stored_stop(tag, data)["fault_sha256"], "cause": cause}


def run_state(tag, data=None):
    """Where a song that is not a check stands (STOPPED_RULE): 'done' (its route record is in `counted_folder`), 'stopped' (one stop: the
    cause and one more run are next), 'no_card' (two stops) or 'open' (not run to an end). A check song's is its `pre` record."""
    stop = stored_stop(tag, data)
    if stop is None:
        return "done" if (path_of("song", data, tag=tag) / RUN_FILES["route"]).exists() else "open"
    return "no_card" if stop["second"] else "done" if stop["again"] else "stopped"


def song_refusal(tag, tags, lead, entry, passes, pass2=False, stop=None):
    """(Pure.) FIRST_SONG_RULE and STOPPED_RULE: why this song of Phase B may not run now, or None. tags, lead: `check_tags`'; passes:
    `check_open_refusal`'s; pass2: this is the song's one more pass; stop: `stored_stop`'s."""
    if tag not in tags:
        return f"{tag} is not one of the songs"
    checks = check_tags(tags, lead)
    mine = next((c for c in CHECKS if checks[c] == tag), None)
    for check in CHECKS[:CHECKS.index(mine)] if mine else CHECKS:
        why = check_open_refusal(check, entry, passes) if checks[check] else None
        if why:
            return why
    if not pass2:
        return None
    if mine is None:
        if stop is None:
            return f"{tag} is not a check's song and did not stop: it has no second run"
        if stop["second"]:
            return f"{tag} stopped twice: there is no third run, and it has no card"
        return None if stop["cause"] else f"{tag}: the cause of its stop is not recorded ({FILES['cause'].format(tag='<tag>')})"
    if (mine, 2) in passes and passes[mine, 2][0] != "TKP-ok":     # one that is ok may be read again when the run resumes
        return f"the {mine} check has had its one more pass, {passes[mine, 2][0]}: there is no third"
    code = (passes.get((mine, 1)) or (None,))[0]
    if code not in ("TKP-fault", "TKP-hold"):
        return f"one more pass follows TKP-fault or TKP-hold only; the first pass is {code}"
    if code == "TKP-hold" and not fix_recorded(entry, KEY_PRE_FIX[mine]):
        return f"{KEY_PRE_FIX[mine]} does not hold the cause and the fix of the hold"
    return None


def stored_passes(checks, data=None):
    """The check songs' stored `pre` records -> `check_open_refusal`'s passes. checks: `check_tags`'."""
    out = {}
    for check, tag in checks.items():
        for n, name in enumerate(("pre", "pre_pass2") if tag else (), 1):
            path = path_of(name, data, tag=tag)
            if not path.exists():
                continue
            raw = path.read_bytes()
            rec = json.loads(raw)
            bad = record_problems("pre", rec) + [f"its {k} is {rec.get(k)!r}" for k, v in (("tag", tag), ("check", check), ("pass", n))
                                                 if rec.get(k) != v]
            if bad:
                raise SystemExit(f"{path.name}: {'; '.join(bad)}")
            out[check, n] = (tkp_code(rec), hashlib.sha256(raw).hexdigest())
    return out


def counted_folder(tag, data=None):
    """The folder whose route counts for a song: its one more pass's once that has a `pre` record, or, after a stop, once it has come to
    its end; else songs/{tag}. After two stops neither folder has a route record (`run_state` 'no_card')."""
    stop = stored_stop(tag, data)
    two = path_of("pre_pass2", data, tag=tag).exists() or stop is not None and (stop["again"] or stop["second"])
    return path_of("song_pass2" if two else "song", data, tag=tag)


def song_phase(tag, folder=None, data=None, a2_tag=None):
    """(Pure.) The phase a song's route runs under, by its folder: A2 in check/song/ and, once more, in check/song-again/, for
    `a2_tag` (`a2_song`'s) only; B in songs/ and in songs-pass2/."""
    own, check = path_of("song", data, tag=tag), [path_of(n, data, tag=tag) for n in ("check_song", "check_song_again")]
    folder = own if folder is None else pathlib.Path(folder)
    if folder in check:
        if a2_tag is None or tag != a2_tag:
            raise SystemExit(f"{tag} is not A2's song: only `a2_song`'s runs in the check's folders")
        return "A2"
    if folder in (own, path_of("song_pass2", data, tag=tag)):
        return "B"
    raise SystemExit(f"{folder} is neither {own} nor {' nor '.join(map(str, check))}")


def require_song(tag, folder=None, data=None, entry=None):
    """`song_route`'s guard: A2's for `a2_song` alone, when `tk_route.check` gives its own folder; else Phase B's, with brd-tk-now
    sealed, the check songs first (`song_refusal`) and the quiet file (`quiet_refusal`)."""
    entry = board_entry() if entry is None else entry
    require_phase("A2", entry)
    tags = released_tags(entry)
    phase = song_phase(tag, folder, data, a2_song(tags))
    require_phase(phase, entry)
    if phase == "B":
        lead = sealed_now(data, entry)["lead"]
        pass2 = folder is not None and pathlib.Path(folder) == path_of("song_pass2", data, tag=tag)
        _stop(song_refusal(tag, tags, lead, entry, stored_passes(check_tags(tags, lead), data), pass2, stored_stop(tag, data)))
        require_quiet(data)


def _sealed_file(name, key, field, data, entry):
    path = path_of(name, data)
    if not path.exists():
        raise SystemExit(f"there is no {path.name} ({name}) for {key}")
    raw = path.read_bytes()
    seal = (entry or {}).get(key)
    if not isinstance(seal, dict) or hashlib.sha256(raw).hexdigest() != seal.get(field):
        raise SystemExit(f"{path.name} is not the one {key} sealed")
    return json.loads(raw)


def sealed_now(data=None, entry=None):
    """brd-tk-now's entry record, its file the one KEY_NOW sealed: no song of Phase B runs before it."""
    rec = _sealed_file("now_entry", KEY_NOW, "entry_sha256", data, board_entry() if entry is None else entry)
    if not isinstance(rec.get("lead"), list):
        raise SystemExit("brd-tk-now's entry does not say which presets are on Lead")
    return rec


def sealed_draw(data=None, entry=None):
    """The draw record, its file the one KEY_FIT_DRAW sealed: what A1, A2 and the fits read their units from."""
    return _sealed_file("draw", KEY_FIT_DRAW, "sha256", data, board_entry() if entry is None else entry)


def fit_phase(row, draw, a2=None):
    """(Pure.) The phase one fit runs under: A2 for the draw's two, and after TKS-more for `next_row`; else C. row: {"unit",
    "cls", "channel"}; draw: the draw record; a2: A2's last record or None."""
    def same(r):
        return all(r[k] == row[k] for k in ("unit", "cls", "channel"))
    if any(same(r) for r in draw["a2"]):
        return "A2"
    if a2 is not None and not a2["faults"] and len(a2["units"]) == 2 and tks_more(a2["units"]) and same(next_row(draw)):
        return "A2"
    if not any(same(r) for r in draw["fits"]) and row["unit"] not in draw["reserve"][row["cls"]]:
        raise SystemExit(f"{row} is not in the draw")
    return "C"


def require_fit(row, data=None, entry=None):
    """`fit_one`'s guard: `fit_phase` on the sealed draw and A2's last record, read here so that nothing comes before it."""
    entry = board_entry() if entry is None else entry
    require_phase("A2", entry)
    last = last_record("a2", data)
    a2 = None if last is None else json.loads(last.read_text())
    require_phase(fit_phase(row, sealed_draw(data, entry), a2), entry)


GUARDS = {                                         # {unit: {function: (guard, its phase or None)}}
    "tk_render": {"write_recipe": ("require_phase", "C0"), "write_factory": ("require_phase", "C0"),
                  "check": ("require_phase", "A1")},
    "tk_route": {"check": ("require_phase", "A2"), "song_route": ("require_song", None)},
    "tk_fit": {"census": ("require_phase", "C0"), "write_draw": ("require_phase", "C0"), "fit_one": ("require_fit", None),
               "fit": ("require_phase", "C"), "report": ("require_phase", "C")},
    "board_tk_now": {f: ("require_phase", "B") for f in ("prepare", "check", "route", "collect")},
    "board_tk_page": {**{f: ("require_phase", "B") for f in ("run", "morgan", "beside")},
                      **{f: ("require_page", None) for f in ("write_key", "stage_files", "match", "cards", "seal_doc", "install")}},
}


def _learn_names(node):
    """The names an import statement binds: learn's to their objects, any other (or one not merged yet) to None."""
    out = {}
    for a in node.names:
        full = f"{node.module}.{a.name}" if isinstance(node, ast.ImportFrom) else a.name
        name, obj = a.asname or a.name.split(".")[0], None
        if full.split(".")[0] == "learn" and not getattr(node, "level", 0) and (a.asname or isinstance(node, ast.ImportFrom)):
            try:
                obj = importlib.import_module(full)
            except ImportError:
                obj = getattr(sys.modules.get(full.rsplit(".", 1)[0]), a.name, None)
        out[name] = obj
    return out


def _guard_fault(func, obj, guard_name, phase):
    """Why `obj` is not held by its guard, or None: GUARD_FORM, read from the source."""
    if not inspect.isfunction(obj) or obj.__name__ != func or hasattr(obj, "__wrapped__"):
        return "is not a plain function"
    fn = ast.parse(textwrap.dedent(inspect.getsource(obj))).body[0]
    if not isinstance(fn, ast.FunctionDef) or fn.decorator_list:
        return "is not a plain function"
    names, body = dict(obj.__globals__), fn.body[1:] if ast.get_docstring(fn) is not None else list(fn.body)
    while body and isinstance(body[0], (ast.Import, ast.ImportFrom)):
        names.update(_learn_names(body.pop(0)))
    call = body[0].value if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Call) else None
    target, guard_ = getattr(call, "func", None), globals()[guard_name]
    if isinstance(target, ast.Attribute) and isinstance(target.value, ast.Name):
        target = getattr(names.get(target.value.id), target.attr, None)
    else:
        target = names.get(getattr(target, "id", None))
    if target is not guard_:
        return f"does not call {guard_name} first"
    if any(isinstance(a, ast.Starred) for a in call.args) or any(k.arg is None for k in call.keywords):
        return f"unpacks {guard_name}'s arguments"
    try:
        given = inspect.signature(guard_).bind(*call.args, **{k.arg: k.value for k in call.keywords}).arguments
    except TypeError as e:
        return f"calls {guard_name} wrongly: {e}"
    if "entry" in given:
        return f"hands {guard_name} an entry: it reads origin/main's itself"
    if phase and getattr(given.get("phase"), "value", None) != phase:
        return f"does not ask for phase {phase}"
    own = {a.arg for a in fn.args.posonlyargs + fn.args.args + fn.args.kwonlyargs}
    for p in inspect.signature(guard_).parameters:
        if p not in ("entry", "phase") and p in own and getattr(given.get(p), "id", None) != p:
            return f"does not hand {guard_name} its own {p}"
    return None


GUARD_FORM = ("a guarded function is a plain function whose first statement, after its docstring and its imports, is the call of "
              "its guard: unconditional, its own arguments passed on, its phase as a literal, and no ledger entry handed in")


def guard_problems(module):
    """Why a unit's module does not hold GUARDS in GUARD_FORM. Each unit's tests assert `guard_problems(<module>) == []`."""
    out = []
    for func, (guard_name, phase) in GUARDS[module.__name__.rsplit(".", 1)[-1]].items():
        obj = getattr(module, func, None)
        why = None if obj is None else _guard_fault(func, obj, guard_name, phase)
        if obj is None:
            out.append(f"no {func}")
        elif why:
            out.append(f"{func} {why}")
    return out


BLINDNESS_RULE = ("while survey6 is unanswered: per-song results on the 11 released songs stay in the hand-back files, the user "
                  "gets totals only, no page is published and nothing is installed in the Tone King X User folder. `page_refusal` "
                  "blocks the staged files, the cards and the install until the orchestrator writes survey6-answered.json")
LAUNCH_RULE = ("before every Tone King launch: pgrep for render processes (3 at most on the machine, Tone King takes only free "
               "slots, Morgan first), ask the ML session, the 15 GB disk guard, the run's own PIDs recorded; each cell is "
               "written atomically and a run resumes")
ROUTE_STEPS = (
    "inputs: the stored window, stem and rebuilt DI copied from the song's records (read only); the carrier re-levelled by "
    "the class (product_rebuild.do_carrier, LEVELLING) at zero renders",
    "the class: the one brd-tk-now chose; it levels the carrier and picks the stock DIs. A clash with the class stored for "
    "the song is counted and shown beside",
    "the start: `start_refusal`, then START_FORM_RULE on the given preset; research's block (BLOCK_KEYS, the wah included) "
    "kept aside",
    "the staged search (BUDGETS: step 1, 2A, 2B) over `space`, on the start's channel: J0 on the carrier against the stem, the mean "
    "of the two halves' scores (WINDOW_RULE), both stored for every trial; no setting with both cabs off is rendered "
    "(BOTH_OFF_RULE); the final fresh",
    "the gate back to the given preset's, then the trim-back toward the start at 0.05 (board_tame.trim_back, tidy_inert), "
    "under brd-tame's level condition: the search's step-back is held to settings the output gain can bring to the given "
    "preset's level. The given preset's own level on the class's stock DIs is the reference (board_tame_run.level_dict with "
    "`w_model` the given output gain)",
    "the trimmed preset's level measured on the same stock DIs (board_tame_run.level_ok); a miss is trimmed once more with "
    "the measured excess, and a second miss falls back ('tame_level')",
    "research's block merged back, then the output gain that gives the given preset's level (loudness_step.matched_gain). "
    "Every stock-DI level is measured with the given preset's block on, for both presets",
    "kept in the song's folder: the fresh renders of the start, the untrimmed answer and the trimmed one (SONG_KEPT, dry, before the "
    "output level), so that every score can be made again; the untrimmed answer's settings; the half scores of every trial",
    "beside, at zero renders, never deciding: the trial that half A alone would have picked, the share of step 1's gain by trials 50, "
    "100, 150 and 200, the trial at which a least gain of 0.005 would have halved the step, how often each switch was "
    "tried and kept",
    "a given preset with the wah on is noted in the route record (`wah`) and the hand-back, nowhere else",
    "every declared failure gives the given preset with a FALLBACKS reason",
)
WINDOW_RULE = ("a song's score is the mean of its two halves' J0 (1.0 to 5.5 s and 5.5 to 10.0 s of the window), each computed "
               "exactly as the half score of the search check (`tk_route.half_judge`). Both values are stored for every trial. A half whose stem is blank is left out and "
               "the other alone is the score, and the record says which; both blank is the 'reference' fallback. So a song has "
               "no unread half, and its score is in-sample. The fits are not changed: half A searched, half B held")
FALLBACKS = {
    "rebuild": "the rebuild is not usable", "average": "the carrier's average guitar is not the pinned one",
    "carrier": "the carrier failed its checks", "reference": "the stem is blank where it is searched",
    "custom_ir": "the given preset plays a custom IR on a cab that is on",
    "both_cabs_off": "the given preset has both cabs off: it makes no sound to start from",
    "transpose": "the given preset shifts the pitch, which the search does not do",
    "start_forms": "no start form keeps the given preset's sound (its amp or cab section is off)",
    "start_score": "the start's score is not finite", "start_miss": "the start check missed, twice",
    "time_effects": "a time effect is on in the searched answer",
    "tame_replay": "the search's record does not replay for the trim-back",
    "tame_reference": "the answer did not render back within the start tolerance, twice",
    "tame_level": "the trimmed preset cannot reach the given preset's level with the output gain",
}
LEAK_SETS = {"brda-1": 19, "brdd-1": 13, "brdi-1": N_SONGS}    # board_dial's census `which`: 32 built songs, 11 released
LEAK_RULE = ("brd-dial's leak rule (board_dial.leak_hits) for the 32 built and the 11 released songs against the fits' units: "
             "no unit on a protected song's DI file, recording session or backing session, none whose stored label is a "
             "song's truth or was made on its DI file, none by a released song's band. Every hit is dropped and counted; the "
             "table on what is kept must be empty. Before any draw")


def leak_table(songs, units):
    """(Pure.) LEAK_RULE. songs: brd-dial's census songs ({"tag", "which", "di", "session", "backing", "label", "band"},
    comparable names); units: [{"unit", "label", "di", "session", "band"}] (comparable names). Refuses unless every
    protected set is whole. -> `board_dial.leak_hits`'s rows, a label hit's `pool` its label key."""
    from learn import board_dial as D

    use = [s for s in songs if s["which"] in LEAK_SETS]
    got = {w: sum(s["which"] == w for s in use) for w in LEAK_SETS}
    if got != LEAK_SETS:
        raise SystemExit(f"the protected songs are {got}, not {LEAK_SETS}")
    return D.leak_hits(use, {"windows": [{"id": u["unit"], "di": u["di"], "session": u["session"], "band": u.get("band")}
                                         for u in units], "backings": [],
                             "labels": [{"key": u["label"], "cluster": u["di"]} for u in units]})


def capture_of(unit):
    """(Pure.) The capture behind a unit id: the id without its `#amp` (board_dial.capture_base)."""
    return str(unit).split("#", 1)[0]


def distinct_units(rows):
    """(Pure.) DISTINCT_RULE on the rows LEAK_RULE kept. rows: [{"unit", "cls", ...}]. -> (the kept rows, sorted by class
    and id; [{"unit", "why"}])."""
    clean = {capture_of(r["unit"]) for r in rows if r["cls"] == "clean"}
    kept, dropped, seen = [], [], set()
    for r in sorted(rows, key=lambda r: (CLASSES.index(r["cls"]), r["unit"])):
        cap = capture_of(r["unit"])
        if r["cls"] != "clean" and cap in clean:
            dropped.append({"unit": r["unit"], "why": "its capture is a clean unit"})
        elif cap in seen:
            dropped.append({"unit": r["unit"], "why": "another row of its capture is kept"})
        else:
            seen.add(cap)
            kept.append(r)
    return kept, dropped


DISTINCT_RULE = ("a distinct unit is a capture: the unit id without its `#amp`. Rows of one capture can have different DIs, so the "
                 "row is picked by rule: after LEAK_RULE, the first by sorted id. A capture with rows left in both classes is a "
                 "clean unit (the scarcer class) and leaves crunch, so none is drawn twice. The full row id, with its amp, "
                 "stays in every record and file name (`distinct_units`)")
FIT_UNIT_RULE = ("the units behind brd-dial's 142 kept labels: 97 amp-capture rows and 45 GOAT rows, no BKS (a held-out set, "
                 "unused). All clean references are amp captures. Supply before the leak rule: 26 clean captures and 64 crunch, "
                 "5 of them in both classes, so 59 crunch by DISTINCT_RULE. Clean is nearly one set (25 of 26, 15 creators): "
                 "the capture creators are counted beside, a class and set. Recordings, DIs and lags from "
                 "full_controls_c3r.read_units, matched through stem_pairs.labels_by_key (read only)")
FIT_DRAW_RULE = (f"{FITS_PER_CLASS} units a class after LEAK_RULE and DISTINCT_RULE: within each class the units of each "
                 f"set in their own seeded order (random.Random(f'{TK_SEED}|<class>|<set>') over sorted unit ids), then the "
                 "sets in turn (sorted names) until spent, so every prefix stays balanced by set. The first 15 are the draw, "
                 "the rest, in order, the reserve. Each drawn unit on both channels: 60 fits. The first unit of each class on "
                 "Rhythm is A2's. Written once, sealed by hash before any fit")
FIT_RULE = ("the same staged search with the real-amp recording as reference and the true DI as input, from LEAD_START_RULE's "
            "start for the class and channel; the search judges half A; the held half B is judged on the same fresh start and "
            "final renders, handed over by the search's `keep` hook, at zero extra renders; a resumed fit whose stored start or "
            "final has no kept audio renders it again, fresh, and counts it. The wah and every effect are off. No trim, no level "
            f"step. The first 24 fits keep checkpoints at 50, 100 and 200; the rest use `fit_budget`'s. Centres: "
            f"`centre_classes`, and only at {MIN_CELL} or more usable fits a class and channel")

PROMPT_CHANGES = (                                 # brd-tk-now's prompt: the exam's, changed in exactly these four places
    ("I'd like a Morgan Amps Suite preset", "I'd like a Tone King Imperial MKII X preset"),
    ("the pack is Morgan Amps Suite;", "the pack is Tone King Imperial MKII X;"),
    ('"amp": "pr12", "sw50r" or "ac20",', '"channel": "Rhythm" or "Lead",'),
    ("on why this class and amp.", "on why this class and channel."),
)


def prompt_template(exam_prompt):
    """(Pure.) `real_song_exam.PROMPT` with PROMPT_CHANGES; refuses unless each old text is there exactly once."""
    p = exam_prompt
    for old, new in PROMPT_CHANGES:
        if p.count(old) != 1:
            raise SystemExit(f"the exam's prompt changed: {old!r} is there {p.count(old)} times")
        p = p.replace(old, new)
    return p


NOW_RULES = (
    "one headless generate run a song, by brd-now's audited runner rules (board_e0, real_song_exam), one rerun at most; the "
    "main preset only, never a second starting point; the plugin commit passed explicitly, the same for every run",
    "a run that answers 'heavier', has no starting preset, or fails its one rerun: the entry is the crunch factory start "
    "made dry, on Rhythm, counted and shown beside its card",
    "a new root of its own directly under the home folder, not ~/gtr-board (it holds brd-now's map and plugin copy)",
    "no run may see the user's own presets (U4's requirements, 2026-12-19): reads of every plugin's preset User folder are "
    "denied for Read and for Bash; the runner check probes both and refuses to start if either gets through; the audit stops "
    "on any User-folder path and on any user preset's file name in a tool result; collect refuses a template outside X's "
    "factory folders",
    "collect replays the recorded command and refuses a different preset; it mirrors board_e0's take_preset and cmd_collect, "
    "which are Morgan-wired",
    "sealed as " + KEY_NOW + " before any search on a song",
    "its record (now/entry.json, sealed by hash) also holds the tags whose preset is on Lead, the pooled count of presets a "
    "channel, and how many of the 11 presets are different once the effects are off (`distinct_dry`). The orchestrator is told that "
    "count before the page; it is not in the ledger and not told to the user before the page is answered, unless he asks",
    "the Morgan X User folder is hashed before the first run (SURVEY6_RULE)",
    "the user is told, before he answers the page, that something about it is being held back, and that he gets it if he asks",
)
PAGE_RULES_V7 = (                                  # before KEY_PAGE_RULES
    "the regular card layout, one card a song (CARD_RULE), blind letters in a seeded order a song, both letters with the same "
    "research effects, level-matched by the output gain only, within 0.5 dB, a headphones note, db " + PAGE_DB + "; no entry name on "
    "the page, and nothing on it tells that a preset uses a wah (the route records and the hand-back do)",
    "the page asks him to load each preset by its name and to keep the plugin's editor closed until he has answered the card",
    "a card asks which letter is closer to the song, a tie allowed. That alone decides. Two boxes: 'I looked at the knobs for this "
    "song' and 'I recognised one of the presets'. Optional: how close each letter is (very close, close, somewhat, not close: the "
    "earlier board pages' rating) and 'Is the closer one close enough to use?'. A note",
    "before the sitting the user is told what 7 cards can show (POWER, ties included)",
    "each written file is parsed back before install; a letter that does not load voids its card",
    f"under {MIN_CARDS} differing songs no page is built (BRDTK-thin)",
    "answers are saved in the page; they are exported and sealed (" + KEY_READ + ") before the read, which runs once",
)
PAGE_RULES = PAGE_RULES_V7 + (
    "each card says at which part of the song to compare the presets: its start and end in the user's own file, and that file's length",
    "each card plays that part as five looped clips, switched at the same place: the record, the separated guitar, the rebuilt dry guitar (DI), "
    "and the DI through each letter. The last two are the final renders of the level match, so the clips take no render of their own. One "
    "DI and one gain for both letters. The guitar, the DI, and the mean of the two letters play at one level, the record at the guitar's "
    "gain, and all five go down together where one would peak too high. A clip that is missing, silent, of another length or not the "
    "match's own stops the page, whichever letter it is",
    "a card asks whether the DI is good, usable or bad, optional, and the page notes a letter's clip played before the first question was "
    "answered. Both stand beside the read (BESIDE_READ_RULE) and decide nothing",
    "no list of tone words anywhere: a card asks which letter is closer and takes a free note",
)
INSTALL_RULE = ("the install waits for " + KEY_RELEASED + " and for SURVEY6_RULE. It writes only into Tone King X's own preset User folder "
                "and refuses any other path, a Morgan folder first. Every target name is checked before anything is written: if one "
                "exists, nothing is written and the names are reported. Each file is created exclusively (it fails if the name is there), "
                "so an existing file is never opened for writing. Nothing in that folder is ever deleted, moved or renamed, not even "
                "after an install that stopped half-way: that is reported, and the orchestrator asks")
SURVEY6_RULE = ("until survey6 is answered no part of this page is built, staged or installed: `page_refusal` waits for its answers' "
                "sha256 on main (" + KEY_BRDI_ANSWERS + ") and for survey6-answered.json, which the orchestrator writes only after "
                "the answers were exported and sealed, with that same sha256. No Tone King render runs while the user sits that page: "
                "the orchestrator asks before each launch, and writes quiet.json if he starts; every song checks it first, so a run "
                "stops between two songs (`quiet_refusal`). The Morgan X User folder's files are hashed before B1 and after B5, "
                "names and hashes kept outside git; a difference is reported")
PAGE_RULES_V1 = (
    "the regular card layout, one card a song whose two presets differ (SAME_SOUND_RULE), blind letters in a seeded order a "
    "song, level-matched by the output gain only, db " + PAGE_DB + "; no entry name on the page, and nothing on it tells "
    "that a preset uses a wah (the route records and the hand-back do)",
    "each written file is parsed back before install; a letter that does not load voids its card",
    f"under {MIN_CARDS} differing cards no page is built (BRDTK-thin)",
    "the install waits for " + KEY_RELEASED + " and survey6-answered.json, writes only into the Tone King X User folder and "
    "never replaces a file (cp -n)",
)


# --- the record schemas ---------------------------------------------------------------------------------------------------------------
# {field: what it holds}. `record_problems` checks the schema id and that every field is there; more fields are allowed.
# settings: {"module/key": stored string}, every manifest key that is not NEVER. LUFS, dB and samples as floats and ints.

_SETTINGS = "settings {'module/key': stored string}"
SCHEMAS = {
    "recipe": ("tk-recipe-1", {
        "bundle": "the component's name", "plugin_version": "its own version", "server_sha256": "tk_render.SERVER's, Tone King's own",
        "isolate": "true", "preroll_s": "PREROLL_S", "average_sha256": "the average guitar the carrier rule reads"}),
    "factory": ("tk-factory-1", {
        "files": "{path below X's folder: sha256}, the two factory folders and Default.xml",
        "lists": "MIC_RULE: {'left': [index], 'right': [index]}", "left_out": "{'left': n, 'right': n}: counts only",
        "neutral": "CANON_RULE: {searched key: stored} (`neutral_of`)"}),
    "a1": ("tk-a1-1", {
        "recipe_sha256": "", "factory_sha256": "", "draw_sha256": "", "units": "{state: unit id}, `a1_units`'s",
        "failures": "[text]: SILENCE_RULE's, crashes, zeros past the pre-roll, a twin without a finite J0",
        "fresh": "[{'state', 'ln', 'db', 'bit_exact'}] the second fresh render of each state against the first; ln `a1_ln`'s",
        "reuse": "[{'state', 'ln', 'db'}] the reused render against the state's first fresh one",
        "keys": "[{'key', 'state', 'to', 'moved', 'ln', 'db', 'apart'}] `move_plan`'s, every searched key once; ln, db and apart "
                "None when the moved render is silent. apart: its J0 with its twin as the reference (`tk_route.apart_judge`) over "
                "the twin's J0 against the recording",
        "hold_a2": "bool: the orchestrator looks before A2 (`hold_refusal`)", "before_a2": "[text], why",
        "latency": "samples, an int",
        "seconds_per_render": "{'reuse', 'fresh'}", "renders": "int"}),
    "dropped_seen": ("tk-dropped-seen-1", {
        "keys": "[KEY_STOP_KEYS dropped], written by the orchestrator. Beside, `hold_a2_seen`: the sha256 of the a1 record "
                "whose hold it has looked at (`hold_refusal`)"}),
    "survey6_flag": ("tk-survey6-1", {"answered": "true, written by the orchestrator",
                                      "answers_sha256": "KEY_BRDI_ANSWERS' sha256: the exported answers' (SURVEY6_RULE)"}),
    "pre": ("tk-pre-1", {
        "tag": "", "check": "'first' or 'lead'", "pass": "1 or 2", "route": "'search', 'fallback', or None after a fault",
        "code": "None or a FALLBACKS key", "fault": "None or text", "route_sha256": "route.json's, or fault.json's",
        "halves": "{'trials': n, 'both': how many hold both half scores, 'blank': [the halves left out]}",
        "kept": "[SONG_KEPT names that are there and are the records' own renders]",
        "final_ln": "ln(the fresh final's score / the search's own value for it), None when there is none", "renders": "int",
        "seconds": "float", "start_again": "START_AGAIN_RULE's reading from the search record, None when there is none"}),
    "cause": ("tk-cause-1", {"tag": "", "fault_sha256": "its songs/ fault.json's", "cause": "text, the orchestrator's (STOPPED_RULE)"}),
    "folder_hashes": ("tk-folder-1", {"folder": "its name, no path", "files": "{name: sha256}", "time": ""}),
    # start, search and route records also hold `recipe_sha256` (RECORD_RECIPE_RULE); it is no required field, because A2's have none
    "start": ("tk-start-1", {
        "part": "the song or unit id", "given_sha256": "settings_sha of the given preset (a fit: its factory start's)",
        "input_sha256": "the render input", "value": "J0 of the first evaluation, fresh", "peak_dbfs": "", "render_sha256": "",
        "lag": "int", "latency": "int", "renders": "int"}),
    "search": ("tk-search-1", {
        "part": "the song or unit id", "given_sha256": "as the start's", "channel": "'rhythm' or 'lead'", "mode": "'reuse' or 'fresh'", "dropped": "[key]",
        "budget": "int", "start_settings": _SETTINGS, "tolerance": "SEARCH_TOL", "input_sha256": "the render input",
        "lag": "int", "latency": "int", "path": "the record's own path below board-tk",
        "step1": "board_search_run.stage's step1: evaluations, curve, searched_keys, trials, start, bound, best_index, "
                 "best_value, checkpoints", "step2": "its step2: start_kind, first_start_miss, trace, best_value",
        "final_fresh": "{'value', 'peak_dbfs', 'render_sha256', 'unusable'}", "fallback": "None, 'step1' or 'start'",
        "answer": "{'settings': " + _SETTINGS + "}", "searched_dims": "[spec]", "at_limit": "[key]", "renders": "int",
        "refused": "None, or {'start': ...} or {'start_score': ...} (then the fields of a search are None)"}),
    "route": ("tk-route-1", {
        "tag": "", "route": "'search' or 'fallback'", "code": "None or a FALLBACKS key", "reason": "None or its text",
        "cls": "the class used", "stored_cls": "the song's stored class", "class_clash": "bool", "levelling": "LEVELLING[cls]",
        "given_sha256": "the given preset's settings", "start_form": "START_FORMS or None", "settings": _SETTINGS,
        "block": "research's block {key: stored}", "wah": "bool: the given preset's wah is on (hand-back only)", "trim": "None, or {'passes': trim_back's records less their settings, "
                 "each with its level check}",
        "at_limit": "{'before': [key], 'after': [key]}", "level": "None, or {'from', 'to', 'wanted', 'shortfall'}",
        "hashes": "{'stem', 'di', 'carrier', 'answer'}",
        "renders": "int, the plugin's own. In Phase B also: 'untrimmed' S or None; 'halves' {'used': ['A', 'B'], 'blank': [], "
                   "'sha256': halves.jsonl's}; 'kept' {SONG_KEPT name: its render_sha256}; 'both_off': the settings turned away "
                   "(BOTH_OFF_RULE); 'beside': `song_beside`'s (None after a fallback)"}),
    "a2": ("tk-a2-1", {
        "units": "[{'unit', 'cls', 'd', 'record_sha256'}], three on the re-read, the added one last; d None when the fit faulted",
        "mean": "`tks_mean`'s: what the cell is read from; None when a unit has no d",
        "mixed": "`tks_mixed`'s line or None: TKS-works with a unit that did not gain. Never the cell",
        "hold_b": "None, or text: the song fell back, so Phase B is not asked for until the cause is known. Never the cell",
        "song": "{'tag', 'route', 'code', 'record_sha256', 'wah'}, the tag `a2_song`'s; route None when it faulted",
        "faults": "[text], each naming its unit or the song; on the re-read the third unit's second fault", "at_limit": "{id: {'before': n, 'after': n}}", "renders": "int", "seconds": "float"}),
    "census": ("tk-census-1", {
        "units": "[{'unit', 'set', 'cls', 'label', 'di', 'session', 'band', 'creator', 'lag'}] kept, `distinct_units`'s; unit "
                 "the full row id",
        "dropped": "[{'unit', 'why'}]", "leaks": "leak_table on the kept units: []", "counts": "{class: {set: n}}",
        "creators": "{class: {set: the number of different capture creators}}, beside"}),
    "draw": ("tk-draw-1", {
        "census_sha256": "", "seed": "TK_SEED", "drawn": "{class: [unit]}, 15 each", "reserve": "{class: [unit]}",
        "fits": "[{'unit', 'cls', 'channel'}], 60", "a2": "[{'unit', 'cls', 'channel'}], 2 on Rhythm"}),
    "fit": ("tk-fit-1", {
        "unit": "", "cls": "", "channel": "", "start": "start_name's", "search": "a search record",
        "held": "{'start': J0, 'final': J0, 'd': ln(final / start)} on half B", "checkpoints": "{'50', '100', '200': J0}",
        "usable": "bool", "why": "None or text", "renders": "int"}),
    "fit_report": ("tk-fit-report-1", {
        "classes": "{class: tkc_class's row with 'mean'}", "tkc": "the pool's code", "tkc_by_class": "{class: code}",
        "channel": "{'mean', 'lo90', 'hi90', 'units', 'code', 'note': LEAD_START_RULE}", "budget": "fit_budget's",
        "renders": "int", "centres_sha256": "None when `centre_classes` is empty"}),
    "centres": ("tk-centres-1", {"cells": "{'class|channel': {'n', 'settings'}}", "fits_sha256": "{fit file: sha256}"}),
    "preset": ("tk-preset-1", {
        "entry": "NOW or TAME", "tag": "", "cls": "", "channel": "", "settings": _SETTINGS, "settings_sha256": "settings_sha's",
        "xml_sha256": "None until a file is written", "substitute": "None, 'heavier', 'no_start' or 'failed'"}),
    "entry": ("tk-entry-1", {
        "name": "", "commit": "", "version": "the plugin's", "date": "", "presets": "{tag: settings_sha256}",
        "substitutes": "{reason: [tag]}. brd-tk-now's also holds 'lead': [the tags on Lead, sorted], 'channels': {channel: n} and "
                       "'distinct_dry': n (NOW_RULES)"}),
    "key": ("tk-key-1", {
        "read": "READ", "songs": "{tag: {'letters': {'A': entry, 'B': entry} or None (no card), 'presets': {entry: sha256}}}",
        "cards": "int"}),
    "read": ("tk-read-1", {
        "key_sha256": "", "answers_sha256": "", "cards": "int", "answered": "int", "share": "brdtk_share's row",
        "state": "brdtk_state's", "code": "the BRDTK cell",
        "beside": "BESIDE_READ_RULE's: {'unticked': brdtk_share's row or None, 'ratings', 'enough', 'ticked': {box: n}, 'di': {answer: n}, "
                  "'heard_before_pick': n, 'picked_first': brdtk_share's row or None, 'same_as_ties': "
                  "brdtk_share's row with the same-sound songs as ties}"}),
}


def record_problems(name, rec):
    """(Pure.) Why a record is not SCHEMAS[name]'s: its schema id and its missing fields. -> [why]."""
    sid, fields = SCHEMAS[name]
    out = [] if rec.get("schema") == sid else [f"schema {rec.get('schema')!r}, not {sid!r}"]
    return out + [f"no {f}" for f in fields if f not in rec]


def settings_sha(settings):
    """(Pure.) A preset's identity: sha256 of its settings as sorted JSON (no file bytes, no name)."""
    return hashlib.sha256(json.dumps(sorted((k, str(v)) for k, v in settings.items())).encode()).hexdigest()


# --- the function signatures U1-U5 code against ------------------------------------------------------------------------------------------
# Conventions. S: settings {"module/key": stored string}; X: {(module, key): stored string} (local_objective.tdict and
# sdict convert). di32: mono float32 at 48 kHz. A render: mono float64, the two channels' mean, len(di32) samples, the
# pre-roll already cut. make: a zero-argument callable that opens a renderer. factory: the factory record. config:
# render_config's dict. data: the data root or None. entry: origin/main's `board` ledger entry or None (read then).
# folder: a search's own folder (RUN_FILES in it). keep: None, or keep(which, y), called with "start" and "final" and the
# audio of the two fresh renders a search already makes; a record taken up from disk calls nothing. The pure rules above
# (dry, merge_block, start_refusal, sound_form, same_sound, move_plan, distinct_units, ...) are called from here by every
# unit; tk_render wraps only `canon` and `choose_start`, for X.
# lag: always as stored (against Morgan renders); the judges shift it by judge_lag themselves, no caller does.
# A function that refuses raises SystemExit with the reason; a pure *_refusal returns the reason or None. A function in
# GUARDS calls its guard first, in GUARD_FORM; "Refuses by" names the phase.

SIGNATURES = {
    "tk_render": {                                 # U1
        "TkRenderer.__init__(self, binary=None, preroll_s=1.5)":
            "opens Tone King X through its own server (tk_render.SERVER), one isolating process; `.r` the AudioUnitRenderer, `.renders`. "
            "ValueError for a pre-roll that does not cover the zeros every render starts with",
        "TkRenderer.render(self, di32, select, x)":
            "-> the render of X `x`; `select` ignored (SELECT). Every writable control (each key that is not "
            "NEVER; `x` holds them all) is sent explicitly on every render, the priming one included: nothing proves which "
            "state the plugin starts in. `heard(y, first)` on every render: silence raises Silent on the process's first render only, and is returned later (what then: SILENCE_RULE). A "
            "crash or zeros past the pre-roll raises RuntimeError; a plugin that never sounded NotReady (SILENCE_RULE)",
        "TkRenderer.memory_mb(self)": "-> the plugin process's memory, or None",
        "TkRenderer.close(self)": "ends its own process only",
        "new_renderer()": "-> TkRenderer, recipe checked: the default `make`",
        "open_session(make, di32, prime, mode='reuse')":
            "-> board_tk.Session(make, di32, prime, mode), as it is",
        "write_recipe(data=None)": "-> the recipe record, written once (opens one renderer, no render). Refuses by C0",
        "write_factory(data=None, root=None)": "-> the factory record of factory_doc, written once. Refuses by C0",
        "check_recipe(rr, data=None, entry=None)":
            "refuses another plugin version, server or average, a non-isolating renderer, or a recipe-3.json that is "
            "not KEY_RECIPE_3's recipe_sha256",
        "read_preset(path)": "-> S of an X preset file, NEVER keys left out",
        "write_preset(settings, out, name, template)": "-> the file's sha256; parsed back equal to S or refused; never overwrites",
        "factory_doc(root=None)": "-> the factory record from X's preset folder (pure reading; User never opened)",
        "load_factory(data=None, entry=None)": "-> the stored factory record, its sha256 equal to KEY_RECIPE's factory_sha256",
        "step_dims(step, x, factory, dropped=())": "-> [knob_ceiling.Dim] of board_tk.space('1' | '2A' | '2B') for X `x`",
        "make_canon(factory)": "-> canon(X) -> X: board_tk.canon with the factory record's neutral, through to_s and to_x",
        "choose_start(settings, factory)": "-> board_tk.choose_start's answer with the start as X",
        "factory_start(cls, channel, root=None)": "-> (start_name's name, S as stored)",
        "measure_latency(make)": "-> samples (an impulse through a dry clean start)",
        "check(data=None, make=None, rerun=False, log=print, recheck=False)":
            "Phase A1 -> the a1 record (rerun: a1-rerun, by attempt_refusal; recheck: a1-recheck, by RECHECK_RULE), written once: move_plan's twins and moves, each "
            "fresh, read by A1_READING on sealed_draw's `a1_units` (tk_fit.unit_inputs and tk_route.half_judge, imported in the "
            "call). Refuses by A1",
        "load_config(data=None, entry=None)":
            "-> board_tk.render_config of last_record('a1'); once KEY_CHECK is sealed, refused unless its sha256 is that "
            "key's a1_sha256. No search runs on it: board_tk.search_config",
        "main(argv=None)": "recipe, factory, check",
    },
    "tk_route": {                                  # U2
        "judge_lag(lag, latency)": "-> LATENCY_RULE's shifted lag",
        "j0_judge(x32, ref_blank, lag, search, latency)":
            "-> judge(y, xs=None) -> (J0, peak dBFS, sha256); equals board_search_run.j0_judge at latency 52",
        "half_judge(x32, ref, lag, latency)": "-> judge(y, half) -> J0 on half 'A' or 'B' (the fits' held half)",
        "apart_judge(x32, latency)": "-> judge(y, twin) -> J0 on half A of one render with another as its reference, no lag between "
            "them: A1's `apart`, beside A1_READING and never its ln",
        "first_evaluation(start, factory)": "-> the X the search renders first: the canonical start, as rendered",
        "start_reference(p, x32, judge, make, factory, start, lag, config, path=None, keep=None)":
            "-> (J0, renders used) of the first evaluation, fresh; the start record written once to path (resume_refusal on one "
            "that is there). keep('start', y) when it renders. p: {'pkey', 'channel', 'given_sha256'}",
        "stage(p, x32, judge, make, factory, start, start_ref, tol, config, log=print, budget=None, keep=None)":
            "-> the search record's fields (board_search_run.stage mirrored over step_dims and open_session). keep('final', y) "
            "on the fresh final",
        "search(p, x32, judge, make, factory, start, config, folder, lag, log=print, budget=None, keep=None)":
            "-> the search record: start_reference, stage, one rerun on a start miss; each written once under folder "
            "(RUN_FILES), each checked by resume_refusal before it is taken up",
        "replay(rec, factory, strict=True)":
            "-> board_tame.replay's {'path', 'path_values', 'answer_matches', ...}; raises board_tame.ReplayMismatch",
        "trim(rec, given, cls, given_lufs, x32, judge, make, factory, config, log=print)":
            "-> {'settings': S (dry) or None, 'fallback': None or a code, 'record', 'lufs': its stock LUFS, 'renders'}: the given "
            "gate, trim_back under the level condition with given_lufs as the reference, tidy_inert, the level check and its one "
            "repair (ROUTE_STEPS). given: S with its effects; the level checks render with its block merged",
        "stock_lufs(make, settings, cls)": "-> [LUFS] on the class's stock DIs, each fresh",
        "set_level(make, settings, given_lufs, cls, own_lufs=None)":
            "-> (S with the output gain, the route's `level` record, renders); own_lufs: trim's, so nothing renders again",
        "prepare_song(tag, cls, data=None, folder=None)":
            "-> the song's folder: the stored window and rebuilt DI copied in, do_carrier run at LEVELLING[cls]",
        "song_route(tag, given, cls, data=None, make=None, factory=None, config=None, log=print, folder=None)":
            "-> the route record, written once in folder (None: songs/{tag}): ROUTE_STEPS. given: S; cls: the class brd-tk-now "
            "chose. A record there from another given preset is refused (resume_refusal). Refuses by require_song: B, or A2 in "
            "check/song/{tag}",
        "check(data=None, make=None, rerun=False, reread=False, log=print)":
            "Phase A2 -> the a2 record, written once (attempt_refusal): the draw's two units (tk_fit.fit_one, imported in the "
            "call) and a2_song in check/song/{tag}; rerun: the faulted ones again, after set_aside(.., done=a2-rerun); reread: "
            "TKS-more's one more unit (next_row) by reread_step, set_aside(.., done=a2-reread). Its cell: a2_code. Refuses by A2, "
            "by a2_refusal and by hold_refusal. One more parameter, song_again=False: the song's route alone once more after a hold "
            "(song_again_refusal), in check/song-again/{tag}; its record is a2-song-again's, and A2's stands",
        "main(argv=None)": "check (A2; --rerun, --reread, --song-again), song (B: no folder option)",
    },
    "tk_fit": {                                    # U3
        "kept_units(data=None)": "-> [unit row of the census] before the leak rule: FIT_UNIT_RULE, read only",
        "census(data=None)": "-> the census record, written once: LEAK_RULE, then distinct_units. Refuses by C0",
        "draw(census, seed=20261218)": "-> the draw record's fields (pure): FIT_DRAW_RULE",
        "write_draw(data=None)": "-> the draw record of the stored census, written once. Refuses by C0",
        "unit_inputs(unit, data=None)": "-> (di32, ref float64, lag): the true DI and the real-amp recording as the judge reads them, unit the full row id. "
            "A1's material too",
        "fit_one(row, data=None, make=None, factory=None, config=None, budget=None, log=print)":
            "-> the fit record of one {'unit', 'cls', 'channel'}, written once, its search under fit_run: FIT_RULE; the held half "
            "from `keep`. A fault is a record too: `usable` false, its `why`, no d. Refuses by require_fit: C, or A2 for the draw's two and TKS-more's one",
        "fit(data=None, shard=(0, 1), make=None, log=print)": "Phase C's fits in draw order; resumes. Refuses by C",
        "centres(fits)": "-> the centres record's cells (pure); a cell under MIN_CELL is left out",
        "report(data=None)": "-> the fit report from records only; writes centres.json for centre_classes only. Refuses by C",
        "main(argv=None)": "census, draw, fit, report",
    },
    "board_tk_now": {                              # UB2 (U4): brd-tk-now, NOW_RULES
        "prompt_for(title, artist, audio, start, end, python, data, guitar_line=None)": "-> prompt_template filled (pure)",
        "user_folder_refusal(paths, texts, user_names)":
            "(Pure.) why a transcript touched a preset User folder or names a user preset, or None",
        "template_refusal(template, factory_root)": "(Pure.) why a starting preset is outside X's factory folders, or None",
        "substitute_of(rows)": "(Pure.) a song's collected runs -> None, 'heavier', 'no_start' or 'failed'",
        "entry_doc(presets, neutral, **more)":
            "(Pure.) {tag: preset record} -> the entry record: 'presets', 'substitutes', 'lead' (sorted), 'channels', 'distinct_dry' "
            "(board_tk.distinct_dry); more: its commit, version and date",
        "prepare(commit, data=None, again=None)": "the runner's root, one folder a song; commit required. Refuses while "
            "FILES['morgan_before'] is not written (SURVEY6_RULE). Refuses by B",
        "check(data=None)": "the runner check with the User-folder probe through Read and Bash, before any run. Refuses by B",
        "route(data=None)": "the prepared runs, one at a time, board_tk.require_quiet before each. Refuses by B",
        "collect(data=None)": "-> the entry record; audits, replays, writes the preset records and now/entry.json once. It prints "
            "KEY_NOW's body (entry_sha256 alone) and, on a line of its own for the orchestrator, distinct_dry. Refuses by B",
        "load_entry(data=None, entry=None)": "-> {tag: preset record}, every one the board_tk.sealed_now record's",
        "main(argv=None)": "prepare, check, route, collect",
    },
    "board_tk_page": {                             # UB3 (U5): the entry's runner and brdtk-1's page. more: MORE_RULE's 4 cards, by
        "run(data=None, shard=(0, 1), make=None, log=print, pass2=False)":    # more_refusal, in the files whose names end in _more
            "brd-tk-tame over board_tk.run_order's songs, from load_entry's presets and classes; resumes. Every song goes through "
            "tk_route.checked_route. A check song's `pre` record (tk_route.pre_doc) is written once, the body for its key is printed, and "
            "the run stops there. The others by board_tk.run_state (STOPPED_RULE): a stop ends the run, with board_tk.cause_doc printed "
            "for the orchestrator to fill in; 'no_card' is reported and passed over. What may run now is require_song's word, not this "
            "function's. pass2: the one more pass, in FILES['song_pass2'], of the check song or else of each song that is 'stopped'. One process at a time when a check runs. "
            "Refuses by B",
        "morgan(when, data=None, user_dir=None)": "when 'before' or 'after' -> the folder_hashes record of the Morgan X User folder, "
            "written once; read only, no subfolder left out; 'after' also returns what differs from 'before'. Refuses by B",
        "beside(data=None)": "-> beside.json, once: BESIDE_READ_RULE's pooled score over the 11 songs, from the counted folders' half "
            "scores of the start and the trimmed render (counted_folder), a song that fell back, or has no card after two stops, 0; zero renders; for the hand-back only. Refuses by B",
        "letters(presets, neutral, seed=None)": "(Pure.) {tag: {entry: S}} -> the key record's songs; no card by board_tk.same_sound",
        "write_key(data=None, more=False)": "-> key.json, once: `letters` over the 11 songs, `cards` board_tk.page_songs' "
            "(BRDTK-thin refuses there). Refuses by page_refusal",
        "stage_files(data=None, more=False)": "writes each letter's X file under board-tk/page and parses it back. Refuses by page_refusal",
        "match(data=None, make=None, log=print, more=False)": "-> the match record: the output gain each letter plays at, 4 renders a "
            "letter, within 0.5 dB; the last one of each letter is kept for its clip; board_tk.require_quiet before each song. Refuses by page_refusal",
        "cards(data=None, more=False)": "-> the clips and cards.json, by PAGE_RULES, zero renders: the window, the five clips, the texts, the "
            "two boxes, the optional ratings and questions, no entry name. Refuses by page_refusal",
        "seal_doc(data=None, more=False)": "-> KEY_RELEASED's body (more: KEY_RELEASED_MORE's): hashes and tags only. Refuses by page_refusal",
        "install_refusal(entry, key_sha, match_sha, survey6_done, more=False)":
            "(Pure.) page_refusal, then the released key's hashes, then with more more_refusal's own, or None",
        "target_refusal(names, user_dir)": "why nothing may be written, or None: user_dir is not Tone King X's own User folder (a "
            "Morgan folder said by name), a name leaves it, or any name is there already (INSTALL_RULE)",
        "install(data=None, user_dir=None, more=False)": "INSTALL_RULE: target_refusal for all the names, then each file created with "
            "open(.., 'xb'); its sha256 read back. Refuses by page_refusal and install_refusal",
        "page_read(key, answers)": "(Pure but for the interval.) {tag: PAGE_ANSWER's fields} -> the read record's 'cards', 'answered', "
            "'share', 'state', 'code' and 'beside' (BESIDE_READ_RULE); only `closer` moves the code",
        "read(answers_path, data=None, more=False)": "-> the read record, once, after KEY_READ (more: KEY_READ_MORE, both sets of cards) "
            "holds the answers' sha256",
        "main(argv=None)": "run (--pass2), morgan (--when), beside, key, files, match, cards, seal, install, read (each with --more)",
    },
}
# What UB1 adds to a module that is merged already, or changes in it. Kept apart so that tk_route's own test holds until UB1 is in; UB1's
# test asserts `signature_problems(tk_route, SIGNATURES_B) == []` beside the first one.
SIGNATURES_B = {
    "tk_route": {
        "never_both_off(make)":
            "-> make, BOTH_OFF_RULE's one guard, around `silence_stops(make)` and never inside it, with `stops_on_silence` True, so "
            "`search` does not wrap it again. Its renderers answer a setting with both cabs off with zeros, the plugin not asked: the "
            "judge then gives inf, which `scratch_search.usable` refuses. make.turned_away: how many, never counted in a "
            "route's `renders`. song_route hands this make to search, trim, stock_lufs and set_level. A start, a final or a level "
            "check with both cabs off raises RuntimeError: that is a fault of ours",
        "window_judge(x32, ref, lag, latency, path=None)":
            "-> judge(y, xs=None) -> (score, peak dBFS, sha256), j0_judge's form by WINDOW_RULE; ref: the stem, not blanked. judge.used: "
            "['A', 'B'] or the one half that is not blank; judge.blank: the rest; both blank: used []. judge.part: a text song_route "
            "sets ('search', 'trim'), written with each line. path (RUN_FILES['halves']): one JSON line a call, appended as it is "
            "judged: {'part', 'value', 'a', 'b', 'render_sha256'}, a half left out null; the lines of a run that was "
            "interrupted stay, and the last one with a render_sha256 is that render's",
        "song_beside(rec, halves, factory=None)": "(Pure; without the factory record the last two are None.) a search record and halves.jsonl's lines -> {'half_a_pick': {'step1': index, 'step2': "
            "index or None, 'same': bool}, 'gain_share': {'50', '100', '150', '200': share}, 'least_gain_trial': int or None, 'switches': "
            "{key: {'tried': n, 'kept': n}}}: ROUTE_STEPS' beside line, zero renders",
        "trim(rec, given, cls, given_lufs, x32, judge, make, factory, config, log=print, keep=None)":
            "as before; keep('final', y) on the trimmed answer's fresh render",
        "song_route(tag, given, cls, data=None, make=None, factory=None, config=None, log=print, folder=None)":
            "as before in A2's two folders, field for field (half A, no kept audio), and Phase B's form in songs/ and songs-pass2/: "
            "window_judge, never_both_off, the three renders of SONG_KEPT (mono float64, as tk_fit keeps its own; one that is missing "
            "after an interruption is rendered again, fresh, held to its stored score and counted), and the route schema's Phase B "
            "fields. A fallback keeps no audio it does not have",
        "search(p, x32, judge, make, factory, start, config, folder, lag, log=print, budget=None, keep=None, again=False)":
            "as before; again: START_AGAIN_RULE's one more render at the end of step 1, its reading in the record's `start_again`",
        "checked_route(tag, given, cls, data=None, make=None, factory=None, config=None, log=print, pass2=False)":
            "any Phase B song's route: song_route in songs/{tag}, or in songs-pass2/{tag}. -> the route record, or None after a stop: a "
            "RuntimeError, or a SilentTrial (FIRST_SONG_RULE, STOPPED_RULE; never a NotReady), is written once to RUN_FILES['fault'] as {'schema', 'tag', 'why', 'time'} and "
            "never tried again in that folder. Any other SystemExit is a refusal and passes on",
        "pre_doc(tag, check, data=None, pass2=False)": "-> the `pre` record (SCHEMAS) of a check song, from its folder's files alone: "
            "route.json or fault.json, search.json, halves.jsonl, the kept renders (each judged against its record's sha256). Zero "
            "renders, nothing written; its cell is board_tk.tkp_code's",
    },
}
UNITS = {"U1": "tk_render", "U2": "tk_route", "U3": "tk_fit", "U4": "board_tk_now", "U5": "board_tk_page"}
MORGAN_WIRED = ("board_search_run.stage (its step 2 dims come from full_controls_c1b, not from its space argument)",
                "board_search_run.first_evaluation", "board_rebuild_run.start_reference", "board_tame.replay",
                "board_search_run.j0_judge (Morgan's latency)", "board_e0.take_preset and cmd_collect",
                "board_tame_page's User folder")   # mirrored in the units, never imported
TRIAL_ORDER_RULE = ("U2's mirror test: Morgan's stage runs on the stub renderer with full_controls.c1a_space, make_canon, "
                    "full_controls_c1b.rooms_dims, mics_eq_dims, make_canon, c1b_start, raw_start, audible_change, "
                    "dry_start_problems and plugin patched to the same stub dims as tk_render.step_dims, and must ask for the "
                    "same settings in the same order")


def _params(args):
    a = ast.parse(f"def f{args}: pass").body[0].args
    pos = a.posonlyargs + a.args
    gap = len(pos) - len(a.defaults)
    return [(p.arg, ast.literal_eval(a.defaults[i - gap]) if i >= gap and not isinstance(a.defaults[i - gap], ast.Name)
             else a.defaults[i - gap].id if i >= gap else inspect.Parameter.empty) for i, p in enumerate(pos)]


def signature_problems(module, table=None):
    """Why a unit's module is not SIGNATURES': a missing function, or other parameter names, order or defaults. Extra
    functions are free, and so are extra parameters with a default after the declared ones. Each unit's tests assert
    `signature_problems(<module>) == []`. module: the imported module; table: SIGNATURES, or SIGNATURES_B."""
    sigs = (SIGNATURES if table is None else table)[module.__name__.rsplit(".", 1)[-1]]
    return [why for why in (_sig_fault(module, s) for s in sigs) if why]


def _sig_fault(module, sig):
    name, args = sig.split("(", 1)
    obj = module
    for part in name.split("."):
        obj = getattr(obj, part, None)
    if obj is None:
        return f"no {name}"
    want = _params("(" + args)
    got = [(p.name, p.default.__name__ if callable(p.default) and p.default is not inspect.Parameter.empty
            else p.default) for p in inspect.signature(obj).parameters.values()]
    if got[:len(want)] != want or any(d is inspect.Parameter.empty for _, d in got[len(want):]):
        return f"{name}: {got}, not {want}"
    return None


class Silent(RuntimeError):
    """A process's first render was silent although the plugin had sounded before it: its settings are silent (SILENCE_RULE)."""


class NotReady(SystemExit):
    """The plugin never sounded after a state write: its fault or its server's, whatever the settings (SILENCE_RULE). A SystemExit, so
    that no path takes it for a fault of its fit or its song; A1 alone catches it, by name."""


class SilentTrial(SystemExit):
    """A2, a fit or a search kept an exactly silent render: its settings are silent, the run stops, nothing is scored or written."""


def silence_stops(make, log=print):
    """`make` for A2, a fit and a search: a render that is exact zeros for an input that is not stops the run (SilentTrial), whatever
    render of its process it is; so does a plugin that was not ready (NotReady, passed on). The renders so far and the last one's
    settings sha256 are said. Wrapped once: a wrapped make comes back as it is."""
    if getattr(make, "stops_on_silence", False):
        return make
    told = {"renders": 0}

    class Heard:
        def __init__(self, r):
            self._r = r

        def __getattr__(self, name):
            return getattr(self._r, name)

        def render(self, di32, select, x):
            import numpy as np

            told["renders"] += 1
            try:
                y = self._r.render(di32, select, x)
            except Silent:
                y = np.zeros(1)
            except NotReady:
                log(f"NOT READY: render {told['renders']}, settings {settings_sha(to_s(x))}. The run stops here, and nothing is spent")
                raise
            if np.any(di32) and not np.any(y):
                why = (f"SILENT RENDER: 1 of {told['renders']} renders, the last, is exact silence (settings "
                       f"{settings_sha(to_s(x))}). The run stops here: silence is never scored, no record is written and no rerun "
                       "is spent")
                log(why)
                raise SilentTrial(why)
            return y

    def wrapped():
        return Heard(make())
    wrapped.stops_on_silence = True
    return wrapped


def heard(di32, y, first):
    """SILENCE_RULE in a renderer: raises Silent when its process's first render is exact zeros for an input that is not;
    returns y otherwise, a later silent render included."""
    import numpy as np

    if first and np.any(di32) and not np.any(y):
        raise Silent("the first render of a process is exact silence. The plugin was ready, so the settings themselves are silent")
    return y


class Session:
    """The search's renders: U1's `open_session` returns this as it is, and it needs only `make`. mode 'reuse': one process,
    primed once with `prime`; 'fresh': every render in its own process, primed with the same settings
    (`audibility_measure.fresh_render`'s form), two renders each. Silence by SILENCE_RULE: in fresh mode a trial's own
    process starts with it, so a silent trial comes back as zeros once any render of this session was heard; a silent first
    trial raises Silent. A2, the fits and the search never see those zeros: their `make` stops first (`silence_stops`). `renders` counts every render, the priming ones too."""

    def __init__(self, make, di32, prime, mode="reuse"):
        if mode not in ("reuse", "fresh"):
            raise ValueError(f"no mode {mode!r}")
        self.make, self.di32, self.mode, self.renders, self.sounded, self.r = make, di32, mode, 0, False, None
        if mode == "reuse":
            self.r = make()
            try:
                self._one(self.r, prime)
            except BaseException:
                self.close()
                raise

    def _one(self, r, x):
        import numpy as np

        self.renders += 1
        y = np.asarray(r.render(self.di32, SELECT, x), np.float64)
        self.sounded = self.sounded or bool(np.any(y))
        return y

    def render(self, x):
        import numpy as np

        if self.mode == "reuse":
            return self._one(self.r, x)
        r = self.make()
        try:
            self._one(r, x)
            return self._one(r, x)
        except Silent:
            if not self.sounded:
                raise
            return np.zeros(len(self.di32))
        finally:
            r.close()

    def close(self):
        if self.r is not None:
            self.r.close()
            self.r = None


# --- the stand-ins for a unit that is not merged yet (tests only; every value is made up) -------------------------------------------
STUB_RULE = ("StubRenderer scales its input, and J0 removes level, so the real judge scores every setting the same through it "
             "(0.0030 at gains 0.5, 0.75 and 1, as the review measured). A search test must inject a judge that hears level: "
             "`stub_judge`")


class StubRenderer:
    """The renderer contract without the plugin, for U1-U5's tests (numpy). `render` returns the input scaled by `gain(x)`
    (default: a fixed value a setting, from its hash; 0 is a silent setting) and keeps every asked setting in `calls`.
    STUB_RULE: give a search `stub_judge`, never the real J0."""

    def __init__(self, gain=None):
        self.calls, self.renders, self.closed, self._gain = [], 0, False, gain or self.hashed

    @staticmethod
    def hashed(x):
        h = hashlib.sha256(json.dumps(sorted((*k, str(v)) for k, v in x.items())).encode()).hexdigest()
        return 0.5 + int(h[:8], 16) / 2 ** 33

    def render(self, di32, select, x):
        import numpy as np

        if self.closed:
            raise RuntimeError("the stub is closed")
        self.calls.append(dict(x))
        self.renders += 1
        return heard(di32, np.asarray(di32, np.float64) * self._gain(x), self.renders == 1)

    def close(self):
        self.closed = True


def _level_distance(y, target):
    import numpy as np

    rms = float(np.sqrt(np.mean(np.square(np.asarray(y, np.float64))))) if len(y) else 0.0
    return 0.01 + abs(math.log(rms / target)) if rms > 0 else math.inf


def stub_judge(target=0.75):
    """A judge that hears level, in `j0_judge`'s form: judge(y, xs=None) -> (0.01 + |ln(rms / target)|, peak dBFS, sha256);
    silence is inf."""
    def judge(y, xs=None):
        import numpy as np

        y = np.ascontiguousarray(y, np.float64)
        pk = float(np.max(np.abs(y))) if len(y) else 0.0
        return (_level_distance(y, target), 20 * math.log10(pk) if pk > 0 else -math.inf,
                hashlib.sha256(y.tobytes()).hexdigest())
    return judge


def stub_settings(channel="rhythm", **over):
    """A whole made-up preset (every key that is not NEVER): all sections on but the wah's, both cabs on, pedals, rooms, gate
    and effects off, every other searched control mid-range. over: {"module/key": stored}."""
    out = {}
    for k in (k for g in GROUPS if g[1] != NEVER for k in g[2]):
        kind, lo, hi, _ = SPEC.get(k, (None, 0, 0, ()))
        name = k.rsplit("/", 1)[1]
        if kind in ("cont", "log"):
            out[k] = f"{math.sqrt(lo * hi) if kind == 'log' else (lo + hi) / 2:g}"
        elif kind == "switch" or name.endswith(("Active", "AutoWah", "Sync", "Phase")):
            out[k] = "false"
        else:
            out[k] = "2" if kind == "cat" else "0"
    out.update({k: "true" for k in (*SECTION_MEMBERS, EQ_SWITCH, "postFXParameters/sectionActive", *CAB_ON.values())})
    out[CHANNEL_KEY] = "true" if channel == "lead" else "false"
    return {**out, **over}


def stub_factory():
    """A made-up factory record."""
    return {"schema": SCHEMAS["factory"][0], "files": {}, "lists": {s: ["2", "0", "5", "7"] for s in ("left", "right")},
            "left_out": {"left": 0, "right": 0}, "neutral": neutral_of(stub_settings())}


STUB_TAGS = tuple(f"stub-{i:02d}" for i in range(N_SONGS))


def stub_draw(data):
    """Writes a made-up draw record under a test's own data root. -> the record."""
    drawn = {c: [f"stub/{c}{i:02d}#x1" for i in range(FITS_PER_CLASS)] for c in CLASSES}
    rec = {"schema": SCHEMAS["draw"][0], "census_sha256": "0", "seed": TK_SEED, "drawn": drawn,
           "reserve": {c: [f"stub/{c}{FITS_PER_CLASS}#x1"] for c in CLASSES},
           "fits": [{"unit": u, "cls": c, "channel": ch} for c in CLASSES for u in drawn[c] for ch in CHANNELS],
           "a2": [{"unit": drawn[c][0], "cls": c, "channel": "rhythm"} for c in CLASSES]}
    path = path_of("draw", data)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec))
    return rec


def _stub_write(path, rec):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(rec))
    return rec


def stub_pre(tag, check="first", code="TKP-ok", n=1):
    """A made-up `pre` record that reads as `code`."""
    rec = {"schema": SCHEMAS["pre"][0], "tag": tag, "check": check, "pass": n, "route": "search", "code": None, "fault": None,
           "route_sha256": "0", "halves": {"trials": 9, "both": 9, "blank": []}, "kept": list(SONG_KEPT), "final_ln": 0.0, "renders": 9,
           "seconds": 1.0, "start_again": {"bit_exact": True} if check == "first" else None}
    return {**rec, **{"TKP-ok": {}, "TKP-fault": {"route": None, "fault": "RuntimeError: made up"},
                      "TKP-hold": {"route": "fallback", "code": "tame_level", "final_ln": None}, "TKP-open": {"kept": []}}[code]}


def stub_songs(data, lead=(), first="TKP-ok", second="TKP-ok"):
    """Writes under a test's own data root what Phase B's song guard reads: brd-tk-now's entry (lead: the tags on Lead) and the check
    songs' `pre` records, by their cells (None: not there). `stub_entry("B", data)` then holds their hashes, a key only for TKP-ok.
    -> `check_tags`'."""
    n = len(STUB_TAGS)
    _stub_write(path_of("now_entry", data), {
        "schema": SCHEMAS["entry"][0], "name": NOW, "commit": "0", "version": "0", "date": "0", "presets": {t: "0" for t in STUB_TAGS},
        "substitutes": {}, "lead": sorted(lead), "channels": {"rhythm": n - len(lead), "lead": len(lead)}, "distinct_dry": 1})
    checks = check_tags(STUB_TAGS, lead)
    for (check, tag), code in zip(checks.items(), (first, second)):
        if tag and code:
            _stub_write(path_of("pre", data, tag=tag), stub_pre(tag, check, code))
    return checks


def _stub_seals(data):
    """KEY_NOW and the checks' keys as the files under a test's data root have them."""
    path = path_of("now_entry", data)
    if not path.exists():
        return {}
    out = {KEY_NOW: {"entry_sha256": hashlib.sha256(path.read_bytes()).hexdigest()}}
    passes = stored_passes(check_tags(STUB_TAGS, json.loads(path.read_text())["lead"]), data)
    for check, key in PRE_KEYS.items():
        code, sha = passes.get((check, 2)) or passes.get((check, 1)) or (None, None)
        if code == "TKP-ok":
            out[key] = {"tkp": code, "sha256": sha}
    return out


def stub_entry(phase, data=None):
    """A made-up `board` ledger entry that lets `phase` run (give it as `board_entry`'s answer). data: a test's data root,
    whose draw.json, and in Phase B `stub_songs`' files, are then the sealed ones."""
    draw = path_of("draw", data) if data is not None else None
    sha = hashlib.sha256(draw.read_bytes()).hexdigest() if draw is not None and draw.exists() else "0"
    e = {KEY: declaration(v1=True), KEY_AMEND: amendment(), KEY_AMEND_2: amendment(KEY_AMEND_2), KEY_AMEND_3: amendment(KEY_AMEND_3),
         KEY_AMEND_4: amendment(KEY_AMEND_4), KEY_AMEND_5: amendment(KEY_AMEND_5),
         KEY_AMEND_6: amendment(KEY_AMEND_6), KEY_READINGS: {f: "0" for f in SEAL_FIELDS[KEY_READINGS]},
         KEY_RECIPE: {f: "0" for f in SEAL_FIELDS[KEY_RECIPE]}, KEY_RECIPE_2: {"recipe_sha256": "0"}, KEY_RECIPE_3: {"recipe_sha256": "0"},
         KEY_AMEND_7: amendment(KEY_AMEND_7), KEY_PAGE_RULES: amendment(KEY_PAGE_RULES), KEY_FIT_DRAW: {"sha256": sha},
         KEY_DIAL_RELEASED: {"songs": {t: {} for t in STUB_TAGS}}}
    if phase in ("B", "C"):
        e.update({KEY_CHECK: {"tkr": "TKR-ok", "tks": "TKS-works", "hold_b": None, "a1_sha256": "0"},
                  KEY_RECHECK: {"tkr": "TKR-ok", "same_config": True, "a1_sha256": "0"}, KEY_B_GO: {"go": True},
                  **(_stub_seals(data) if data is not None else {})})
    if phase == "C":
        e.update({KEY_BRDI_OUT: {"code": "-"}, KEY_C_GO: {"go": True}})
    return e


def _stub_render(gain, mode, latency, dropped):
    class TkRenderer(StubRenderer):
        def __init__(self, binary=None, preroll_s=1.5):
            super().__init__(gain)

    def new_renderer():
        return TkRenderer()

    def open_session(make, di32, prime, mode="reuse"):
        return Session(make, di32, prime, mode)

    def load_factory(data=None, entry=None):
        return stub_factory()

    def load_config(data=None, entry=None):
        return {"code": "TKR-carry" if mode == "fresh" else "TKR-ok", "mode": mode, "latency": latency, "dropped": list(dropped)}

    def step_dims(step, x, factory, dropped=()):
        from learn import scratch_search as SS

        return [SS.dim_of(d) for d in space(step, to_s(x), factory["lists"], dropped)]

    def make_canon(factory):
        return lambda x: to_x(canon(to_s(x), factory["neutral"]))

    def stub_choose_start(settings, factory):
        form, start, changes = choose_start(settings, factory["neutral"])
        return form, None if start is None else to_x(start), changes

    def factory_start(cls, channel, root=None):
        return f"stub {cls}", stub_settings(channel)
    return {"TkRenderer": TkRenderer, "new_renderer": new_renderer, "open_session": open_session,
            "load_factory": load_factory, "load_config": load_config, "step_dims": step_dims, "make_canon": make_canon,
            "choose_start": stub_choose_start, "factory_start": factory_start}


def _stub_route(target, songs=None):
    songs = dict(songs or {})

    def fresh(make, di32, x):
        r = make()
        try:
            r.render(di32, SELECT, x)
            return r.render(di32, SELECT, x)
        finally:
            r.close()

    def take_up(path, p):
        if path is None or not pathlib.Path(path).exists():
            return None
        rec = json.loads(pathlib.Path(path).read_text())
        _stop(resume_refusal(rec, p["given_sha256"]) or recipe_refusal(rec, recipe_sha()))
        return rec

    def write(path, rec):
        if path is not None:
            path = pathlib.Path(path)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(json.dumps(rec))
        return rec

    def judge_lag(lag, latency):
        return int(lag) + MORGAN_LATENCY - int(latency)

    def j0_judge(x32, ref_blank, lag, search, latency):
        return stub_judge(target)

    def half_judge(x32, ref, lag, latency):
        return lambda y, half: _level_distance(y[:len(y) // 2] if half == "A" else y[len(y) // 2:], target)

    def apart_judge(x32, latency):                 # the level between the two: 0 when they agree, inf for silence
        def judge(y, twin):
            import numpy as np

            return _level_distance(y, float(np.sqrt(np.mean(np.square(twin))))) - 0.01
        return judge

    def first_evaluation(start, factory):
        return to_x(canon(to_s(start), factory["neutral"]))

    def start_reference(p, x32, judge, make, factory, start, lag, config, path=None, keep=None):
        old = take_up(path, p)
        if old:
            return old["value"], 0
        y = fresh(make, x32, first_evaluation(start, factory))
        if keep:
            keep("start", y)
        v, pk, sha = judge(y)
        write(path, {"schema": SCHEMAS["start"][0], "recipe_sha256": recipe_sha(), "part": p["pkey"], "given_sha256": p["given_sha256"], "input_sha256": "stub",
                     "value": v, "peak_dbfs": pk, "render_sha256": sha, "lag": lag, "latency": config["latency"], "renders": 2})
        return v, 2

    def search(p, x32, judge, make, factory, start, config, folder, lag, log=print, budget=None, keep=None, again=False):
        folder = pathlib.Path(folder)
        ref, n = start_reference(p, x32, judge, make, factory, start, lag, config, folder / RUN_FILES["start"], keep)
        old = take_up(folder / RUN_FILES["search"], p)
        if old:
            return old
        s = to_s(start)
        answer = {**s, EQ_BANDS[0]: far_end(EQ_BANDS[0], s[EQ_BANDS[0]], None)}        # one made-up move, no search
        y = fresh(make, x32, to_x(answer))
        if keep:
            keep("final", y)
        v, pk, sha = judge(y)
        marks = {str(c): {"index": 0, "value": ref, "settings": s} for c in CHECKPOINTS}
        return write(folder / RUN_FILES["search"], {
            "schema": SCHEMAS["search"][0], "recipe_sha256": recipe_sha(), "part": p["pkey"], "given_sha256": p["given_sha256"], "channel": p["channel"],
            "mode": config["mode"], "dropped": config["dropped"], "budget": budget or BUDGETS["step1"], "start_settings": s,
            "tolerance": SEARCH_TOL, "input_sha256": "stub", "lag": lag, "latency": config["latency"], "path": "stub",
            "step1": {"evaluations": 1, "curve": [ref], "searched_keys": [EQ_BANDS[0]], "trials": [], "start": {"value": ref},
                      "bound": None, "best_index": 0, "best_value": ref, "checkpoints": marks},
            "step2": {"start_kind": "canonical", "first_start_miss": None, "trace": [], "best_value": v},
            "final_fresh": {"value": v, "peak_dbfs": pk, "render_sha256": sha, "unusable": None}, "fallback": None,
            "answer": {"settings": answer}, "searched_dims": [spec(EQ_BANDS[0])], "at_limit": [EQ_BANDS[0]],
            "renders": n + 2, "refused": None})

    def song_route(tag, given, cls, data=None, make=None, factory=None, config=None, log=print, folder=None):
        if data is None:
            raise SystemExit("the stub writes only under a test's own data root")
        require_song(tag, folder=folder, data=data)
        folder = path_of("song", data, tag=tag) if folder is None else pathlib.Path(folder)
        if (folder / RUN_FILES["fault"]).exists():
            raise SystemExit(f"{tag}: its route stopped in this folder")
        path, does = folder / RUN_FILES["route"], songs.get(tag)
        old = take_up(path, {"given_sha256": settings_sha(given)})
        if old:
            return old
        if does == "fault":
            raise RuntimeError("the stub's fault")
        code = does if does in FALLBACKS else None
        moved = {**given, EQ_BANDS[0]: far_end(EQ_BANDS[0], given[EQ_BANDS[0]], None)}
        settings = dict(given) if code or does == "same" else moved
        folder.mkdir(parents=True, exist_ok=True)
        lines = [] if code else [{"part": "search", "value": v, "a": v, "b": v, "render_sha256": w} for v, w in ((2.0, "s"), (1.0, "t"))]
        (folder / RUN_FILES["halves"]).write_text("".join(json.dumps(x) + "\n" for x in lines))
        return write(path, {
            "schema": SCHEMAS["route"][0], "recipe_sha256": recipe_sha(), "tag": tag, "route": "fallback" if code else "search", "code": code,
            "reason": FALLBACKS[code] if code else None, "cls": cls, "stored_cls": cls, "class_clash": False, "levelling": LEVELLING[cls],
            "given_sha256": settings_sha(given), "start_form": START_FORMS[1], "settings": settings, "block": dry(given)[1],
            "wah": wah_on(given), "trim": None, "at_limit": {"before": [], "after": []}, "level": None,
            "hashes": {"stem": "0", "di": "0", "carrier": "0", "answer": None if code else settings_sha(moved)}, "renders": SONG_RENDERS,
            "untrimmed": None if code else moved, "halves": {"used": ["A", "B"], "blank": [], "sha256": "0"},
            "kept": {} if code else {"start": "s", "untrimmed": "t", "trimmed": "t"}, "both_off": 0, "beside": None, "seconds": 1.0})

    def checked_route(tag, given, cls, data=None, make=None, factory=None, config=None, log=print, pass2=False):
        folder = path_of("song_pass2" if pass2 else "song", data, tag=tag)
        if (folder / RUN_FILES["fault"]).exists():
            return None
        try:
            return song_route(tag, given, cls, data=data, make=make, factory=factory, config=config, log=log, folder=folder)
        except (RuntimeError, SilentTrial) as e:
            write(folder / RUN_FILES["fault"], {"schema": "tk-song-fault-1", "tag": tag, "why": f"{type(e).__name__}: {e}", "time": "0"})
            return None

    def pre_doc(tag, check, data=None, pass2=False):
        folder = path_of("song_pass2" if pass2 else "song", data, tag=tag)
        fault = folder / RUN_FILES["fault"]
        path = fault if fault.exists() else folder / RUN_FILES["route"]
        rec, sha = json.loads(path.read_text()), hashlib.sha256(path.read_bytes()).hexdigest()
        out = {**stub_pre(tag, check, n=2 if pass2 else 1), "route_sha256": sha}
        if fault.exists():
            return {**out, "route": None, "fault": rec["why"]}
        return {**out, "route": rec["route"], "code": rec["code"], "kept": sorted(rec["kept"]), "renders": rec["renders"],
                "final_ln": 0.0 if rec["route"] == "search" else None}
    return {"song_route": song_route, "checked_route": checked_route, "pre_doc": pre_doc, "judge_lag": judge_lag, "j0_judge": j0_judge, "half_judge": half_judge, "apart_judge": apart_judge,
            "first_evaluation": first_evaluation,
            "start_reference": start_reference, "search": search}


def _stub_fit(ds):
    def unit_inputs(unit, data=None):
        import numpy as np

        r = np.random.default_rng(int(hashlib.sha256(str(unit).encode()).hexdigest()[:8], 16))
        di = r.uniform(-1, 1, 4800).astype(np.float32)
        return di, 0.5 * np.asarray(di, np.float64), 0

    def fit_one(row, data=None, make=None, factory=None, config=None, budget=None, log=print):
        if data is None:
            raise SystemExit("the stub writes only under a test's own data root")
        path = path_of("fit", data, **row)
        if path.exists():
            return json.loads(path.read_text())
        d = ds.get(row["unit"], -0.2)
        ok = d is not None and math.isfinite(d)
        rec = {"schema": SCHEMAS["fit"][0], **row, "start": f"stub {row['cls']}", "search": {}, "checkpoints": {
            str(c): 0.5 for c in CHECKPOINTS}, "held": {"start": 1.0, "final": math.exp(d) if ok else None, "d": d if ok else None},
               "usable": ok, "why": None if ok else "stub", "renders": fit_renders()}
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(rec))
        return rec
    return {"unit_inputs": unit_inputs, "fit_one": fit_one}


def _stub_now():
    def load_entry(data=None, entry=None):
        lead, out = sealed_now(data, entry)["lead"], {}
        for i, t in enumerate(STUB_TAGS):
            s = stub_settings("lead" if t in lead else "rhythm")
            out[t] = {"schema": SCHEMAS["preset"][0], "entry": NOW, "tag": t, "cls": CLASSES[i % 2], "channel": channel_of(s),
                      "settings": s, "settings_sha256": settings_sha(s), "xml_sha256": None, "substitute": None}
        return out
    return {"load_entry": load_entry}


def stub_unit(name, gain=None, mode="reuse", latency=MORGAN_LATENCY, dropped=(), target=0.75, ds=None, songs=None):
    """A module standing in for tk_render, tk_route, tk_fit or board_tk_now: what the other units call of it, with SIGNATURES' (and
    SIGNATURES_B's) parameters, the pure rules being the real ones. gain: StubRenderer's; mode, latency, dropped:
    `load_config`'s; target: `stub_judge`'s; ds: {unit: d} of `fit_one`'s made-up fits (default -0.2); songs: {tag: what
    song_route does: a FALLBACKS code, 'same' (the given preset's sound) or 'fault'} (default: one EQ band moved)."""
    body = {"tk_render": lambda: _stub_render(gain, mode, latency, dropped), "tk_route": lambda: _stub_route(target, songs),
            "tk_fit": lambda: _stub_fit(dict(ds or {})), "board_tk_now": _stub_now}[name]()
    m = types.ModuleType("learn." + name)
    m.__dict__.update(body)
    return m


def install_stubs(monkeypatch, *names, phase=None, data=None, **kw):
    """Puts `stub_unit(name, **kw)` where `from learn import <name>` finds it, for one test; phase: also answers the guards
    with `stub_entry(phase, data)` instead of origin/main's ledger. -> {name: module}."""
    import learn

    out = {n: stub_unit(n, **kw) for n in names}
    for n, m in out.items():
        monkeypatch.setitem(sys.modules, "learn." + n, m)
        monkeypatch.setattr(learn, n, m, raising=False)
    if "tk_render" in out:                         # `search_config` reads real records: the stand-in's answer instead
        monkeypatch.setattr(sys.modules[__name__], "search_config", out["tk_render"].load_config)
    if phase:
        monkeypatch.setattr(sys.modules[__name__], "board_entry", lambda: stub_entry(phase, data))
    return out


# --- the declaration ----------------------------------------------------------------------------------------------------------------------

GATE_ANSWERS = {
    "board_entry": ("puts brd-tk-now on the board and unblocks brd-tk-dial; proposes brd-tk-tame, conditional on the user's "
                    "yes"),
    "product_change": ("none from this declaration. If a Tone King entry is heard above brd-tk-now, generate on Tone King X "
                       "searches its dry settings from the song; research's effects stay on top. The cost, named: a search "
                       "route on a second plugin"),
    "cheapest": "this record costs zero renders and fixes the tables first; then about 1,000 renders of checks",
    "next": "independent review, U1-U3 against these signatures, the census and draw, A1, A2; every outcome by its table",
    "end_to_end": "brdtk-1, by ear against the song on released songs; Phases A and C are diagnostics",
}
ROUTE_COST = ("the cost of a second plugin's route, the stated reason that can keep brd-tk-now on a level read: six modules "
              f"that mirror Morgan-wired staging, about {SONG_RENDERS} renders a song, new product pins and a parity check, and every later "
              "change to the Morgan search made twice")
OPPONENT_RULE = ("the board's rule: an entry is judged against the current best entry. brd-tk-tame faces brd-tk-now; brd-tk-dial "
                 "faces the best Tone King entry at that time")
DRIFT_SIGNALS = (
    "true-DI rows: A2's two fits and all of Phase C; labels and one machinery check, no study of why a fit falls short",
    "a parked consumer: the fits feed only brd-tk-dial, which parks by default if brdi-1 is heard below; so they wait",
    "starting presets: no work is spent choosing or confirming starts",
    "reused parts: the 11 released songs would be heard a third time",
    "groundwork with no board change: Phase A changes no row; Phase B is the named task that does",
)
BRDI_FORK = {
    "heard above": "Phase C, then brd-tk-dial by brd-dial's recipe under its own plan and review",
    "level": "the user's tie call; on a switch as above, on keep Phase C and brd-tk-dial are the user's call",
    "heard below": "no fans and no fits by default; brd-tk-tame stands as the Tone King candidate",
}


ORCHESTRATOR_CALLS = (                             # technical calls, 2026-12-19, by the orchestrator: none is the user's
    "TKS: one more unit and one re-read only when the first two units' mean d is inside +-0.05 and one of them is not; it is the "
    "draw's next, whatever its class. Any other undecided mean goes to the user, with no more renders",
    "the wah goes back on with research's block (all 6 keys) and stays off in the search and the fits; noted in the records "
    "and the hand-back only, so nothing on the page tells",
    "only the number of mics left out is published",
    "a dropped KEY_STOP_KEYS control is reported to the orchestrator before A2",
    "centres are decided a class at a time",
    "the user's choice after TKS-flat or TKS-open has its own key (" + KEY_TKS_GO + "), and Phases B and C take it in place of "
    "TKS-works. It opens neither alone: B still needs " + KEY_B_GO + ", C still needs brdi-1's outcome and " + KEY_C_GO,
    "a start with a transpose is refused, with its own fallback reason",
    "A1 is read on real recordings: the clean state on the draw's first clean unit, both crunch states on its first crunch "
    "unit; so it waits for the sealed draw",
    "a third unit that faults is set aside and fitted once more; a second fault gives TKS-open, to the user, named",
    "a rerun that was interrupted resumes: what was already moved aside stays",
    "only `a2_song` runs in A2's song folder; Phases B and C need TKR-ok or TKR-carry",
    "no gate-on threshold: a gate that has to be turned on always counts as audible",
)


TKS_V1["orchestrator_calls.0"] = (
    "TKS: any d above +0.05 goes straight to the user, reported as undecided, with no more renders; one more unit and one "
    "re-read only when one class gained and the other is inside +-0.05, of the class that did not gain")
def _ordered(table):
    return [{"order": i + 1, **{k: c[k] for k in ("code", "match", "when", "then", "product", "best") if k in c}}
            for i, c in enumerate(table)]


ABSENT = object()                                  # a place an amendment adds: KEY's row does not have it
PHASE_B_V1 = {                                     # KEY_AMEND_5's places as KEY sealed them on 2026-12-19
    **PAGE_B_V1,
    "read.route_cost": ROUTE_COST.replace(f"about {SONG_RENDERS} renders", "about 322 renders"),
    "rates.renders_per_song": 322, "phases.B.renders": 3700, "phases.B.order": ABSENT, "tables.TKP": ABSENT,
    "controls.groups.5.rule": "as Morgan's",
    "rules.route": [*ROUTE_STEPS[:3], "the staged search (BUDGETS: step 1, 2A, 2B) over `space`: J0 on the carrier against the stem, half A; "
                    "the final fresh", *ROUTE_STEPS[4:7], *ROUTE_STEPS[9:]],
    "rules.fallbacks.reference": "the stem's search half is blank",
    "rules.now": list(NOW_RULES[:-3]), "rules.page": list(PAGE_RULES_V1),
    **{f"rules.{k}": ABSENT for k in ("both_cabs_off", "window", "first_song", "cards", "more", "install", "survey6", "beside_read",
                                      "CH_stock_row")},
    "rules.fallbacks.both_cabs_off": ABSENT, "read.page_answer": ABSENT,
    "guards.board_tk_page": {"run": "require_phase B", "match": "require_phase B", "seal_doc": "require_phase B",
                             "stage_files": "require_page", "cards": "require_page", "install": "require_page"},
    "schemas.pre": ABSENT, "schemas.folder_hashes": ABSENT,
}
V1 = {KEY_AMEND: TKS_V1, KEY_AMEND_2: HOLD_V1, KEY_AMEND_3: SILENCE_V1, KEY_AMEND_4: INVISIBLE_V1,
      KEY_AMEND_5: PHASE_B_V1,
      KEY_AMEND_6: {"rules.now": list(NOW_RULES[:-1]), "rules.stopped_song": ABSENT, "schemas.cause": ABSENT},
      KEY_AMEND_7: {"rules.silence": SILENCE_V6, "rules.first_song": FIRST_SONG_V6, "tables.TKP": _ordered(TKP_V6), "phases.B.renders": PHASE_B_V6,
                    "phases.B.order": B_ORDER_V6, "rules.recheck": ABSENT, "rules.start_again": ABSENT, "rules.record_recipe": ABSENT},
      KEY_PAGE_RULES: {"rules.page": list(PAGE_RULES_V7), "read.page_answer": PAGE_ANSWER_V7, "rules.beside_read": BESIDE_READ_V7}}
# {an amendment's key, in order: {place: its text before that amendment, or ABSENT}}. A place changed twice: `amendment` and `declaration`
AMENDED = {key: tuple(was) for key, was in V1.items()}    # the places each changes, as paths into the declaration's body


def _place(d, path):
    """(Pure.) The holder and the key or index of a dotted path."""
    *way, last = path.split(".")
    for k in way:
        d = d[int(k)] if isinstance(d, list) else d[k]
    return d, int(last) if isinstance(d, list) else last


A2_RESCORED = (                                    # KEY_AMEND_7: A2's two units, stored and as the reviewer's renders score (by half). Nothing of the song
    ("clean unit", "start", "searched", 6.0135, 6.0136), ("clean unit", "start", "held", 6.1028, 6.1028),
    ("clean unit", "final", "searched", 2.6527, 2.6528), ("clean unit", "final", "held", 2.6474, 2.6474),
    ("crunch unit", "start", "searched", 6.6067, 6.6066), ("crunch unit", "start", "held", 5.8511, 5.8511),
    ("crunch unit", "final", "searched", 2.9979, 2.9979), ("crunch unit", "final", "held", 4.5721, 4.5721),
)


def amendment(key=KEY_AMEND):
    """An amendment's body: KEY's row stays as it was sealed, and this one holds the new text of each of its places (AMENDED). Every
    phase refuses unless origin/main's ledger holds the row and each amendment exactly."""
    now, after = {}, list(V1)[list(V1).index(key) + 1:]
    for path in AMENDED[key]:
        d, k = _place(declaration(), path)
        now[path] = next((V1[a][path] for a in after if path in V1[a]), d[k])    # a later amendment's place: what this one had put there
    if key == KEY_PAGE_RULES:
        return {
            "declared": ("2026-12-30, after the page was declared and before any part of it was built: no letter was drawn, no card made, nothing "
                         "answered. The user's rules of 2026-12-26, which name this page"),
            "amends": KEY,
            "reason": ("the user wants to know at which part of a song to compare the presets, and to hear the guitar behind them, so that a bad "
                       "rebuilt guitar is not taken for a bad preset. He wants no lists of tone words. The page as declared had no window and "
                       "no clip (the full-flow audit's finding TK-2, 2026-12-29)"),
            "window": ("the part shown is the 10 s brd-tk-tame was fitted on (its score starts 1 s in). brd-tk-now's research was given a longer part "
                       "of the song, which contains those 10 s, on all 11 songs. So a card only says where to compare, and this "
                       "difference stays off the page"),
            "changed_after_the_data": ("the 11 songs' searches were over and audited. This change was made without opening a score, a preset or a letter, and "
                                       "nobody had listened"),
            "blind": ("whatever a card holds for one letter it holds for the other: the same clips in the same order, one DI, one gain, one length, "
                      "one encoder, names that differ in the letter alone"),
            "answers": ("two more fields in the same db, `di` and `preset_heard_before_pick`; `closer` alone decides, as before. The share without "
                        "the cards where a letter's clip was played before the pick is declared here, beside the read"),
            "stays": ("the songs, their order and the letters' draw; the level match and its renders; the keys and the fields they seal (the cards' "
                      "sha256 now covers every clip); the first question, its table and its power; the install"),
            "note": f"{KEY} and its seven earlier amendments stay as declared",
            "now": now, "renders": 0, "page_renders": {"cards": 2 * PAGE_CARDS * LETTER_RENDERS, "more": 2 * MORE_CARDS * LETTER_RENDERS},
        }
    if key == KEY_AMEND_7:
        return {
            "declared": ("2026-12-24, after the cause of the silent renders was found and reviewed (cause CONFIRMED WITH CORRECTIONS, prototype PASS "
                         "WITH FIXES, A2 stands by the score) and before any song of Phase B; a technical amendment by the orchestrator. The user "
                         "turned the repeated state writes down that day, as a workaround and no fix, and asked for the root cause"),
            "amends": KEY,
            "reason": ("three things make the running plugin mute itself until its main thread has finished them: a new instance's own start, another "
                       "amp channel, and the effects section switched off. In a live host that takes milliseconds. Our server renders faster than "
                       "real time with its main thread busy, and never told the plugin that it renders offline, as Apple's AUAudioUnit header "
                       "asks of a host with no real-time deadline. So the plugin waited for a turn that did not come. Told so before it "
                       "allocates, it finishes the change inside its own render calls"),
            "supersedes": (f"the reason and the fix in {KEY_AMEND_3}: neither the state nor the allocation has to be repeated. Each write there "
                           "also rendered one block and turned the main loop once, which finishes one change. A state that changes the "
                           "channel and switches the section off needs two, so it stayed silent; how many writes were enough was an accident"),
            "evidence": {
                "contrast": ("the reviewer's: one binary, the same steps, each instance first started the way the earlier server starts it, only the "
                             "offline property different. 10 states, each with and without it, predictions on file first: 20 of 20 right. Without it "
                             "the 5 states that change the channel or switch the section off are refused and the other 5 sound; with it all 10 sound"),
                "predictions": ("the first study's, on file before the renders: 35 of 36; after one correction of the rule 12 of 12, of which only "
                                "2 were predicted silent"),
                "corrected": ("the first study's control, the server with the property left out refusing 3 of 3 presets, does not show the two changes: "
                              "it also covers the instance's own start, and one of the three needs no change at all"),
                "presets": ("all 127 factory presets sound on it, fresh and one after another in one process, and the two are bit-identical"),
                "renders": {"study": 626, "review": 79, "diff_review": 12}},
            "a2": {
                "reads": ("A2 stands, by the score, and is not run again: the reviewer rendered its seven stored states on the new server's prototype. "
                          "The two units' scores are listed, each within 0.00005 of the stored one by ln, against the 0.005 of the start check. "
                          "The song's three agree as well and stay outside git"),
                "scores": [{"part": p, "state": w, "half": h, "stored": a, "new": b} for p, w, h, a, b in A2_RESCORED],
                "mean_d": {"stored": -0.5409, "new": -0.5409}},
            "fix": ("learn/au_render_server_offline.swift takes the place of the two-write server, whose file is removed: no sealed record needs "
                    "the file, recipe 2 keeps its hash and git its text. A command is one new plugin instance, told it is offline; the state, "
                    "once; the resources; a quiet tone until the plugin sounds; the resources again, so that every modulator starts at its "
                    "beginning; the render. Every render starts with 1,280 zero samples, so the renderer refuses a pre-roll that does not cover "
                    "them. The shared server and every Morgan seal are unchanged. After the prototype's renders only the "
                    "comments and how a state that never sounded is reported changed. The diff's reviewer rendered the final text: A2's seven stored states "
                    "are bit-identical to the prototype's, and the opt-in plugin test passes"),
            "not_taken": ("a self-check at the server's start: the readiness error already stops a plugin that no longer honours the property"),
            "changed_after_the_data": ("A1, the late check and A2 had been read, all on the two-write server. Their records and cells stay as they are; "
                                       "no table, threshold or start changes but TKP's one more condition, and no song had run"),
            "recipe": (f"recipe-3.json, sealed as {KEY_RECIPE_3}: written once this row is on main and the code is final, because it hashes the "
                       f"code. Every coming run needs it. {KEY_RECIPE} and {KEY_RECIPE_2} stay: they say what the first checks were made with"),
            "state": ("no song of Phase B had run and no page existed. brd-tk-now's runs were over, and their entry is sealed beside this row "
                      f"({KEY_NOW}); they render nothing and do not depend on the server"),
            "stays": ("the control table, the starts, every other table and count, the searches' configuration, the discarded render before "
                      "a kept one (shared with Morgan, and harmless)"),
            "note": f"{KEY} and its six earlier amendments stay as declared. A place that is new has no text in {KEY}",
            "new_places": [p for p, was in V1[key].items() if was is ABSENT],
            "fields": {k: list(SEAL_FIELDS[k]) for k in (KEY_RECIPE_3, KEY_RECHECK)},
            "now": now, "renders": {"a1_recheck": A1_RECHECK_RENDERS, "first_song": SONG_RENDERS + 1, "phase_b": PHASE_B_RENDERS},
        }
    if key == KEY_AMEND_6:
        return {
            "declared": ("2026-12-24, after the review of the fifth amendment (PASS) and before anything of Phase B ran; a technical "
                         "amendment by the orchestrator, on the reviewer's advice"),
            "amends": KEY,
            "reason": ("a song that is not a check and stops on a crash or a silent render had no declared ending: it came back to the "
                       "orchestrator, and a repeat would have stopped at the same place"),
            "changed_after_the_data": "no: no brd-tk-now preset, no song and no page of Phase B existed",
            "check_text": {KEY_CHECK: ("one point of the audit that the row leaves out: on the same three targets Tone King ended slightly "
                                       "farther than Morgan, by the score. That is too few to say which plugin is better. The row stays as "
                                       "sealed")},
            "supersedes": (f"in {KEY_AMEND_5}'s calls, that such a stop on a song that is no check comes back to the orchestrator: it still "
                           "does, once, for its cause"),
            "stays": ("the check songs' rule and TKP, the silence rule (a silent render is never scored), every table, count of cards and "
                      "render rule, every recipe file"),
            "note": f"{KEY} and its five earlier amendments stay as declared. A place that is new has no text in {KEY}",
            "new_places": [p for p, was in V1[key].items() if was is ABSENT],
            "now": now, "renders": 0,
        }
    if key == KEY_AMEND_2:
        return {
            "declared": "2026-12-23, after the re-check of the merged code (PASS WITH FIXES, R2); a technical amendment by the "
                        "orchestrator",
            "amends": KEY,
            "reason": ("when A2's song falls back to its given preset, every song of Phase B might: until now that was only printed. "
                       "And a repaired route had no way to be checked again before Phase B, because a fallback is not a fault"),
            "state": ("nothing had been rendered. The census, the draw, the factory record and the recipe were written and their "
                      "hashes sealed with this; A1 and A2 had not run"),
            "note": f"{KEY} and {KEY_AMEND} stay as declared",
            "fields": {k: list(SEAL_FIELDS[k]) for k in (KEY_CHECK, KEY_HOLD_B, KEY_SONG_AGAIN)},
            "now": now, "renders": 0,
        }
    if key == KEY_AMEND_3:
        return {
            "declared": "2026-12-24, after A1 read TKR-fault; a technical amendment by the orchestrator",
            "amends": KEY,
            "reason": ("Tone King X rendered exact silence whenever the amp's channel had just changed, in either direction. X starts "
                       "on Rhythm, so A1's Lead start was silent. Its engine starts again only after a turn of the host's main run "
                       "loop and then the state written and the resources allocated once more; the turn alone or the repeat alone leaves "
                       "it silent. Whether the state or the allocation is what must be repeated is not known: the fix repeats both"),
            "first_explanations": ("the first two were wrong. First: a main-loop turn after the state write is enough (tested: it is "
                                   "not, nor are two). Second: one throwaway render on the shared server is enough (tested: Lead "
                                   "stays silent there however often it is rendered)"),
            "fix": ("Tone King renders through a server of its own, learn/au_render_server_tkx.swift: the shared one plus a second "
                    "whole state write after the turn, on every render. The shared server is unchanged, and so is every Morgan "
                    "seal that holds its hash. The new file's header comment still tells the first explanation; the file is kept "
                    "byte for byte as it was checked, and this row is the right one"),
            "relaxed_after_the_data": ("Rhythm on the new server was first to be bit-exact with the shared server's. After the "
                                       "first changed server missed that (a difference at -72 dB of the render; ln J0 at most "
                                       "0.000015) the orchestrator relaxed it to 0.005 by the score, and bit-exact against "
                                       "itself. The reason: no Tone King render is "
                                       "sealed, so nothing depends on the shared server's exact bits"),
            "check": ("17 renders on the new server, conditions set before the first: all sound; Lead and Rhythm each repeat "
                      "bit-exact in fresh processes; Rhythm, Lead, Rhythm in one process within 0.005 by the score of the fresh "
                      "renders, twice; Lead is no copy of Rhythm on the same settings"),
            "state": ("11 A1 renders (TKR-fault; the record is kept, its one rerun unused) and 54 diagnostic renders had been made, "
                      "the 17 included. No search and no fit had run; the score had only compared renders with each other"),
            "recipe": (f"recipe-2.json, sealed as {KEY_RECIPE_2}. recipe.json and {KEY_RECIPE} stay as written, and its factory_sha256 "
                       "still holds. A1's one rerun uses the new recipe"),
            "note": f"{KEY}, {KEY_AMEND} and {KEY_AMEND_2} stay as declared. No table, threshold, unit or start changes",
            "fields": {KEY_RECIPE_2: list(SEAL_FIELDS[KEY_RECIPE_2])},
            "now": now, "renders": {"a1": 11, "diagnostic": 54},
        }
    if key == KEY_AMEND_5:
        return {
            "declared": "2026-12-24, after the user's yes to Phase B and before anything of it ran; the plan's and its review's rules (A1 to "
                        "A10), and the orchestrator's technical calls below",
            "amends": KEY,
            "sources": {"plan": "handover tk-phase-b-plan-v2.md, 2026-12-24 (its sha256 in " + KEY_B_GO + ")",
                        "review": "handover tk-phase-b-plan-review.md, sha256 50042351..."},
            "reason": ("Phase B was declared before the search had ever run on Tone King. The search check then showed what it left "
                       "open. On its crunch recording the half that was searched gained 0.790 by the score and the other half 0.247, "
                       "and a song's route never read its other half. A start with one cab off could lead to a setting with both "
                       "off. A song's renders were not kept. And 7 cards find a clear preference about as often as 11 when "
                       "nothing is a tie, less often with ties, for about two thirds of the sitting"),
            "changed_after_the_data": ("the route was changed after the search check's records were read. The check's one song is among "
                                       "the 11, so its scores had been seen; no other song had run. The page's size, its order and "
                                       "the 4 more cards are fixed before any brd-tk-now preset exists"),
            "calls": ["one search a song, on the channel of its brd-tk-now preset: the channel is neither searched nor chosen by the score",
                      "a song's score is the mean of the two halves' scores, not one score over 9 s, so half A's numbers stay comparable",
                      "step sizes, budgets, the trim-back and its 0.05 are unchanged; the untrimmed answer is stored, not on the page",
                      "no separate check run: the first of the 11 songs is the check, so it costs no render of its own",
                      "each check song (the first; the first on Lead, if any) has one more pass at most, each read by TKP",
                      "a render that goes silent on a check song reads as TKP-fault, as the plan's table says; on any other song it "
                      "stops the run and comes back to the orchestrator",
                      "TKP-open keeps the other songs shut; going on after it takes an amendment"],
            "not_known": ("whether any of this sounds closer. With a stock preset as its anchor, what the trim-back costs is not known; "
                          "Lead has never been searched; whether both cabs off is exact silence was never rendered"),
            "state": ("1,094 renders so far: 224 before the search check and its 870. No brd-tk-now run, no song of Phase B, no page"),
            "stays": ("the control table, the starts, the canonical form, the silence rule, the reading rule, every recipe file, Phase C "
                      "and its shut door. It covers no product switch"),
            "note": f"{KEY} and its four earlier amendments stay as declared. A place that is new has no text in {KEY}",
            "new_places": [p for p, was in V1[key].items() if was is ABSENT],
            "fields": {k: list(SEAL_FIELDS[k]) for k in (KEY_NOW, *PRE_KEYS.values(), *KEY_PRE_FIX.values(), KEY_MORE_GO)},
            "now": now, "renders": {"before": 224, "a2": 870},
        }
    if key == KEY_AMEND_4:
        return {
            "declared": "2026-12-24, after A1's rerun read TKR-ok and before A2; a technical amendment by the orchestrator",
            "amends": KEY,
            "changed_after_the_data": ("the rule for which keys leave the search was changed after A1's readings and the late check's "
                                       "were seen. A2 had not run, so no search result could have led to it"),
            "a1": ("TKR-ok, 139 renders: every fresh repeat bit-exact, every reused start within 0.00002 of its fresh render by "
                   "the score. By the sealed rule (ln alone) four keys left: the compressor's switch, HF Comp, the gate's switch "
                   "and EQ band 9. The cell and the record stay as they are"),
            "late_check": ("20 renders, conditions set before the first: PASS. The 23 keys that are the same in A1's three starts, "
                           "moved in a reused process, each state within 0.0001 of its own fresh render: no control arrives a "
                           "render late. Two keys were put back alone in a changed state"),
            "reason": ("ln alone drops a key that changes the sound and lands as far from the recording as before. The compressor's "
                       "switch read ln 0.001 and apart 0.266; without it its four other controls do nothing. And one reading on "
                       "one state is not every state: HF Comp did nothing with the attenuation off and read apart 0.066 with "
                       "it on; the gate's switch read apart 0.0001 at A1's threshold and 0.023 at a high one. So: both scales, "
                       "every stored reading, one rule and no list of exceptions"),
            "result": "one key leaves, EQ band 9 (ln 0.0005, apart 0.0009); 52 of the 53 are searched",
            "limits": ("HF Comp and the gate's switch stay on one reading each, one render against a fresh one. EQ band 9 has one "
                       "reading, on the clean start"),
            "state": ("A1 had rendered 11 (TKR-fault) and 139 (TKR-ok); 54 silence diagnostics and the late check's 20 were made "
                      "besides: 224 in all. No search and no fit had run"),
            "stays": ("A1's cell and record; the silence rule; the reused process, as A1's cell says; every recipe file. A1's own "
                      "hold on A2 stands until the orchestrator records that it was seen"),
            "note": (f"{KEY} and its three earlier amendments stay as declared. {KEY_CHECK} is sealed after A2, with both cells; until "
                     f"then {KEY_READINGS} holds A1's record by hash"),
            "fields": {KEY_READINGS: list(SEAL_FIELDS[KEY_READINGS])},
            "now": now, "renders": {"a1": 11, "a1_rerun": 139, "diagnostic": 54, "late_check": 20},
        }
    return {
        "declared": "2026-12-23, after the review of units U2 and U3 (PASS WITH FIXES, C1); a technical amendment by the orchestrator",
        "amends": KEY,
        "reason": ("the user's rule of 2026-12-19: only how close the sound is to the target counts, over all songs together; the "
                   "class and a matched amp are never a result or a gate. A2's table asked for a gain in each class and "
                   "picked its third unit by class"),
        "state": "nothing had been rendered: no Tone King phase had run, and no recipe, draw or check was sealed",
        "note": (f"{KEY} stays as declared; `board_tk.declaration(v1=True)` is that row and `declaration()` the two read together. "
                 "The class still picks the inputs (the two first units, the carrier's levelling, the stock guitars, the "
                 "factory start) and is printed beside each unit's d"),
        "still_owed": ("TKC and the channel cell keep their sealed text for now. Phase C is shut in code (C_FIXES_OWED) until each "
                       "has an amendment of its own"),
        "now": now, "renders": 0,
    }


def declaration(v1=False):
    """The declaration (zero renders; deterministic). v1: `phase_board_tk`'s row as it was sealed on 2026-12-19; else with
    the amendments' places as they read now."""
    d = {
        "declared": ("2026-12-19, unit U0 of the tk-groundwork plan (2026-12-18, revised after its review: PASS WITH "
                     "AMENDMENTS, B1-B9 and M1-M7 folded in), revised the same day after its own review (PASS WITH FIXES, "
                     "F1-F12; re-check R1-R3, N1-N4) and before any phase ran; zero renders"),
        "sources": {"plan": "handover tk-groundwork-plan.md, sha256 ae8d1bea1e22...",
                    "review": "handover tk-groundwork-plan-review.md",
                    "u4_requirements": "handover tk-u4-requirements.md, 2026-12-19",
                    "u0_review": "handover tk-u0-review.md, 2026-12-19"},
        "orchestrator_calls": list(ORCHESTRATOR_CALLS),
        "gate": GATE_ANSWERS, "drift_signals": list(DRIFT_SIGNALS),
        "entries": {NOW: "today's Tone King X output, sealed per song", DIAL: "no training before brdi-1 is read",
                    TAME: "PROPOSED, conditional on the user's yes: brd-tame's steps from brd-tk-now's preset"},
        "read": {"id": READ, "pair": [TAME, NOW], "page_db": PAGE_DB, "opponent": OPPONENT_RULE, "songs": N_SONGS,
                 "rule": READING_RULE, "same_sound": SAME_SOUND_RULE, "min_cards": MIN_CARDS, "power": POWER,
                 "power_note": POWER_NOTE, "route_cost": ROUTE_COST, "page_answer": PAGE_ANSWER},
        "names": {"grepped_free": list(NAMES_GREPPED), "taken": NAMES_TAKEN, "data_folder": f"<data>/{ROOT_DIR}/"},
        "keys": {"this": KEY, "in_order": list(KEYS[1:]), "user_answers": list(USER_KEYS)},
        "controls": {"n": N_CONTROLS, "step1_dims": STEP1_DIMS, "groups": [
            {"group": g, "place": p, "keys": list(ks), "rule": r} for g, p, ks, r, _, _ in GROUPS]},
        "dims": {k: dim_text(k) for k in SPEC},
        "sounds_when": {k: " and ".join(f"{v} {'channel' if kind == 'channel' else 'on'}" for kind, v in c)
                        for k, c in SOUNDS_WHEN.items()},
        "section_members": {k: list(v) for k, v in SECTION_MEMBERS.items()}, "dry_off": DRY_OFF, "block_keys": list(BLOCK_KEYS),
        "key_stop_keys": list(KEY_STOP_KEYS), "tkr_states": list(TKR_STATES), "a1_count": A1_COUNT,
        "prompt_changes": [list(c) for c in PROMPT_CHANGES],
        "guards": {u: {f: g if p is None else f"{g} {p}" for f, (g, p) in fs.items()} for u, fs in GUARDS.items()},
        "rules": {"canon": CANON_RULE, "sound_form": SOUND_FORM_RULE, "invisible": INVISIBLE_RULE, "silence": SILENCE_RULE, "a1_reading": A1_READING, "guard_form": GUARD_FORM,
                  "mics": MIC_RULE, "eq_start": EQ_START_RULE, "attempts": ATTEMPT_RULE, "fit_renders": FIT_RENDERS_RULE,
                  "lead_start": LEAD_START_RULE, "start_forms": START_FORM_RULE, "sections": SECTION_RULE,
                  "latency": LATENCY_RULE, "trial_order": TRIAL_ORDER_RULE, "leak": LEAK_RULE, "fit_units": FIT_UNIT_RULE,
                  "distinct_units": DISTINCT_RULE,
                  "fit_draw": FIT_DRAW_RULE, "fit": FIT_RULE, "blindness": BLINDNESS_RULE, "launch": LAUNCH_RULE,
                  "route": list(ROUTE_STEPS), "fallbacks": FALLBACKS, "now": list(NOW_RULES), "page": list(PAGE_RULES),
                  "both_cabs_off": BOTH_OFF_RULE, "window": WINDOW_RULE, "first_song": FIRST_SONG_RULE, "stopped_song": STOPPED_RULE, "cards": CARD_RULE,
                  "more": MORE_RULE, "install": INSTALL_RULE, "survey6": SURVEY6_RULE, "beside_read": BESIDE_READ_RULE,
                  "recheck": RECHECK_RULE, "start_again": START_AGAIN_RULE, "record_recipe": RECORD_RECIPE_RULE, "TKR": TKR_RULE, "TKS": TKS_RULE, "TKC": TKC_RULE, "CH": CH_RULE, "CH_stock_row": CH_STOCK_ROW},
        "budgets": BUDGETS, "trim_eps": TRIM_EPS, "tolerance": SEARCH_TOL, "not_readable": NOT_READABLE,
        "fits": {"units_a_class": FITS_PER_CLASS, "fits": 4 * FITS_PER_CLASS, "min_cell": MIN_CELL,
                 "usable_share": USABLE_SHARE, "checkpoints": list(CHECKPOINTS), "first": FIRST_FITS, "seed": TK_SEED},
        "tables": {name: _ordered(t) for name, (t, _) in TABLES.items()},
        "phases": PHASES, "rates": RATES, "brdi_1_fork": BRDI_FORK,
        "schemas": {n: sid for n, (sid, _) in SCHEMAS.items()},
        "signatures": "learn/board_tk.py SIGNATURES (interfaces, not sealed)",
        "mirrored_not_imported": list(MORGAN_WIRED),
        "renders": 0,
        "code": ["learn/board_tk.py"] + [f"learn/{m}.py" for m in UNITS.values()],
    }
    d = json.loads(json.dumps(d, ensure_ascii=False))
    for path, was in ((p, w) for places in reversed(V1.values()) for p, w in places.items()) if v1 else ():
        at, k = _place(d, path)
        if was is ABSENT:
            del at[k]
        else:
            at[k] = json.loads(json.dumps(_ordered(was) if isinstance(was, tuple) else was, ensure_ascii=False))
    return d


# --- the coverage rows and the command line (zero renders) -----------------------------------------------------------------------------------

def coverage_rows():
    """docs/full-controls-plan.md's rows, one a manifest key: the place, the rule, the route, the blocker."""
    out = ["| Control | Place | Rule now | Route to being learned | Blocker |", "|---|---|---|---|---|"]
    return out + [f"| `{k}` | {p} | {r} | {w} | {b} |" for g, p, ks, r, w, b in GROUPS for k in ks]


def lines():
    """Everything `table` prints."""
    out = [f"{KEY}: {N_CONTROLS} keys; step 1 {STEP1_DIMS['rhythm']} dims on Rhythm, {STEP1_DIMS['lead']} on Lead"]
    for k, v in GATE_ANSWERS.items():
        out.append(f"  {k}: {v}")
    out += ["", "# entries and reads", f"{NOW}; {TAME} (PROPOSED, on the user's yes); {DIAL} (after brdi-1)",
            OPPONENT_RULE, ROUTE_COST, "", "# the control table"]
    for g, p, ks, r, _, _ in GROUPS:
        out.append(f"[{p}] {g}: {', '.join(ks)}\n    {r}")
    out += ["", "# the dims"] + [f"{k}: {dim_text(k)}" for k in SPEC]
    for name, (t, _) in TABLES.items():
        out += ["", f"# {name}: {guard(t, TABLES[name][1]()) or 'passes its guard'}"]
        out += [f"{i + 1}. {c['code']}: {c['when']}\n    -> {c['then']}" + (f" [best: {c['best']}]" if "best" in c else "")
                for i, c in enumerate(t)]
    d = declaration()
    out += ["", "# the rules"]
    for k, v in d["rules"].items():
        items = v.items() if isinstance(v, dict) else enumerate(v, 1) if isinstance(v, list) else None
        out += [f"{k}: {v}"] if items is None else [f"{k}:"] + [f"  {a}. {b}" for a, b in items]
    out += ["", "# the read", READING_RULE, SAME_SOUND_RULE, f"power: {json.dumps(POWER)}; {POWER_NOTE}", "", "# phases"]
    out += [f"{k}: {v['what']}; about {v['renders']} renders; {v['when']}" for k, v in PHASES.items()]
    out += [f"rates: {json.dumps(RATES)}", f"after brdi-1: {json.dumps(BRDI_FORK)}"]
    for key, places in AMENDED.items():
        out += ["", f"# {key}: what it changes of {KEY}", *places, amendment(key)["reason"]]
    out += ["", "# Phase C is shut until", *C_FIXES_OWED, "", "# ledger keys beside the row's", *LATER_KEYS]
    out += ["", "# ledger keys, in order", *KEYS, f"the user's answers: {', '.join(USER_KEYS)}", "", "# files"]
    out += [f"{k}: <data>/{ROOT_DIR}/{v}" for k, v in FILES.items()]
    out += [f"in song, check_song and fit_run: {', '.join(RUN_FILES.values())}", "", "# the guards"]
    out += [f"{u}.{f}: {g}" for u, fs in d["guards"].items() for f, g in fs.items()]
    out += ["", "# the orchestrator's technical calls", *ORCHESTRATOR_CALLS, "", "# the stand-ins", STUB_RULE]
    out += ["", "# record schemas"]
    for n, (sid, f) in SCHEMAS.items():
        out += [f"{n} ({sid})"] + [f"    {k}: {v or 'str'}" for k, v in f.items()]
    for u, m in UNITS.items():
        out += ["", f"# {u}: learn/{m}.py"] + [f"{s}\n    {w}" for s, w in SIGNATURES[m].items()]
    for m, sigs in SIGNATURES_B.items():
        out += ["", f"# UB1: what Phase B adds to learn/{m}.py"] + [f"{s}\n    {w}" for s, w in sigs.items()]
    return out + ["", "# mirrored, never imported", *MORGAN_WIRED]


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_tk", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("table", "declare", "coverage"):
        sub.add_parser(c)
    a = ap.parse_args(argv)
    if a.cmd == "table":
        print("\n".join(lines()))
    elif a.cmd == "coverage":
        print("\n".join(coverage_rows()))
    else:
        print(json.dumps({KEY: declaration(v1=True), **{k: amendment(k) for k in AMENDED}}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
