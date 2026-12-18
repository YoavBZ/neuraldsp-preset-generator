"""Tone King Imperial MKII X groundwork (T11; the tk-groundwork plan, 2026-12-18, revised after its review, PASS WITH
AMENDMENTS B1-B9 and M1-M7 folded in; ledger `board` `phase_board_tk`). Unit U0: the declaration, the control table, the
outcome tables and the interfaces U1-U5 code against. Zero renders.

    $MAIN -m learn.board_tk table              # everything below, printed (zero renders)
    $MAIN -m learn.board_tk declare            # phase_board_tk's body, as JSON (zero renders)
    $MAIN -m learn.board_tk coverage           # the coverage rows of docs/full-controls-plan.md, as markdown

**The entries.** `brd-tk-now`: today's Tone King output, sealed per song. `brd-tk-tame` (PROPOSED: nothing of it runs
before the user's yes): brd-tame's steps on Tone King X, started from brd-tk-now's preset; no training. `brd-tk-dial`:
brd-dial's approach on Tone King X; no training before brdi-1 is read.

**The reads.** Deciding: `brdtk-1`, by ear on released songs, brd-tk-tame against brd-tk-now (BRDTK_TABLE). Phase A (TKR:
the renderer; TKS: the search) is a machinery check and Phase C (TKC, the channel cell) is labels: diagnostics, never a
verdict. Every table is ordered: the first matching cell applies (`cell_of`), the last cell is the catch-all, and no
cell switches the product.

**The control table** (`GROUPS`) is the only one: each of the 111 keys of packs/toneking_x/manifest.json is in exactly one
place (step 1, step 2, held with its rule, never). U1 builds its dims from `space`; no unit writes a second table.

Standard library at import; nothing here renders, separates, trains or reads audio. No song path, preset setting, centre
or mic list is stored here: those live under <data>/board-tk/, sealed by hash. Tests: tests/test_board_tk.py.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import inspect
import itertools
import json
import math
import pathlib
import sys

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
KEY_FIT_DRAW = KEY + "_fit_draw"                   # draw.json's sha256, before any fit (A2's two included)
KEY_CHECK = KEY + "_check"                         # Phase A's cells (TKR, TKS) and A1's render configuration
KEY_NOW = KEY + "_now"                             # brd-tk-now's entry, before any search on a song
KEY_RELEASED = KEY + "_released"                   # both letters' presets and the letters' key, before any install
KEY_READ = "phase_board_read_" + READ              # board.READ_KEY_PREFIX + READ: the answers' sha256
KEY_READ_OUT = KEY_READ + "_outcome"               # the BRDTK cell, after the audit
KEY_FIT = KEY + "_fit"                             # Phase C's outcome (TKC, the channel cell)
KEYS = (KEY, KEY_RECIPE, KEY_FIT_DRAW, KEY_CHECK, KEY_NOW, KEY_RELEASED, KEY_READ, KEY_READ_OUT, KEY_FIT)
KEY_B_GO, KEY_C_GO = KEY + "_b_go", KEY + "_c_go"  # the user's answers ({"go", "rate_seen"}), written by U0's owner
KEY_BRDI_OUT = "phase_board_read_brdi-1_outcome"   # board_dial.KEY_READ_OUT: Phase C waits for it
NAMES_GREPPED = ("brd-tk-tame", "brdtk-1", "board_tk", "tk_render", "tk_route", "tk_fit", "board_tk_now", "board_tk_page",
                 "phase_board_tk", "TKR-", "TKS-", "TKC-", "CH-pays", "CH-small", "CH-open", "BRDTK", "survey8")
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
    "recipe": "recipe.json", "factory": "factory.json", "a1": "check/a1.json", "a2": "check/a2.json",
    "census": "fit/census.json", "draw": "fit/draw.json", "fit": "fit/fits/{unit}__{channel}.json",
    "fit_report": "fit/report.json", "centres": "fit/centres.json",
    "now_map": "now/map.json", "now_collect": "now/collect.json", "now_entry": "now/entry.json",
    "now_preset": "now/presets/{tag}.json",
    "song": "songs/{tag}", "start": "songs/{tag}/start.json", "search": "songs/{tag}/search.json",
    "rerun": "songs/{tag}/search-rerun.json", "route": "songs/{tag}/route.json",
    "key": "page/key.json", "match": "page/match.json", "cards": "page/cards.json", "answers": "page/answers.json",
    "read": "page/read.json", "survey6_flag": "survey6-answered.json",
}


def path_of(name, data=None, **names):
    """<data>/board-tk/'s path of FILES[name]; a '/' in a name's value becomes '__' (full_controls.fname)."""
    return root(data) / FILES[name].format(**{k: str(v).replace("/", "__") for k, v in names.items()})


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
    ("right cab", STEP1, ("cabParameters/rightCabMicLevel", CAB_ON["right"]), "as Morgan's", _SEARCH_ROUTE, _SEARCH_BLOCK),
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
                   "wah/wahAttack", "wah/wahRelease"), "section off, knobs at the start's",
     "a pedal reading from the song, or research", "no reader; research's wah is not merged back"),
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
    ("pitch", HELD, ("parameters/transpose",), "no shift", "none: pitch, not tone", "none"),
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
BLOCK_GROUPS = ("amp spring and tremolo", "time effects section", "chorus", "delay", "reverb", "doubler")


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
    gain, the amp (the two controls of both channels, then the channel's own), the cab, the EQ, the pedals, the gate."""
    ch = channel_of(settings)
    left = CAB_PLACE["left"] if is_on(settings, CAB_ON["left"]) else ()
    return (("parameters/inputGain", "ampParameters/ampAttenuation", "ampParameters/hfComp") + CHANNEL_KNOBS[ch]
            + ((BYPASS,) if ch == "rhythm" else ()) + left + CAB_PLACE["right"]
            + ("cabParameters/rightCabMicLevel", CAB_ON["right"]) + EQ_KEYS + COMP + DRIVES + (COMP_SPEED,) + GATE)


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


CANON_RULE = ("the search's canonical form: a searched key that cannot sound (`sounds` false) takes X's Default.xml value "
              "(every_control's rule for Tone King), read by U1 from the installed file into factory.json's `neutral`; the "
              "other channel's knobs stay at the start's")
INVISIBLE_RULE = (f"A1 moves each searched key once to the far end of its range (a switch flipped, another mic), on a state where it can sound (its switch on "
                  f"in both renders). One that moves J0 by {SEARCH_TOL} or less leaves the space, is held at the start's value "
                  "and is listed (`dropped`); the attenuation may be one, since J0 removes level")


# --- the start rules (pure) ------------------------------------------------------------------------------------------------------

MICS_KEPT = 4
MIC_RULE = (f"per side, the {MICS_KEPT} mic types most common among X's factory presets with that side's cab on (the two "
            "factory folders, 'Neural DSP' and 'Artists', and Default.xml; never User), ties to the lower index, plus the "
            "start's own mic; the custom-IR slot never. Zero renders. The list is computed from the installed folder, kept "
            "in factory.json and sealed by hash; the mics left out go to the coverage table's blocker")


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
START_FORM_RULE = ("Morgan's two start forms (board_search_run.choose_start): the given preset made dry (DRY_OFF), its sections "
                   "held on (SECTION_RULE), eq_start, canonical; first with the gate on, else with the gate as stored; the "
                   "first whose changes from the dry preset cannot sound. An off gate that is turned on takes the median "
                   "threshold of X's factory presets with the gate on (full_controls.factory_gate_median's rule, read by U1 "
                   "into factory.json)")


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
TKR_RULE = ("A1, about 110 renders. Each state rendered fresh twice, and once in a reused process after a changed state; each "
            "searched key moved once (INVISIBLE_RULE); an impulse for the latency. Read by J0 on the judged window, on "
            "half A; the null in dB is reported beside, never deciding. `moved` is false when the moved key's render is "
            "bit-identical to its twin, or, where fresh repeats are not bit-exact, no further from it in dB than the two "
            "fresh repeats are from each other. Beside, in TKR-carry and TKR-ok: the keys dropped, fresh repeats not "
            "bit-exact but inside the tolerance, the latency")
LATENCY_RULE = (f"A1 measures X's latency (board: Morgan {MORGAN_LATENCY} samples). The Tone King judge always passes its own "
                f"value; beyond {LATENCY_NEAR} samples from Morgan's it matters, inside it barely does (at most 0.08%). A lag "
                "stored against Morgan renders moves by the difference: lag + 52 - latency (every_control.tk_lag)")
TKR_TABLE = _cells(
    ("TKR-fault", {"fault": True},
     f"silence, a crash, zeros past the pre-roll, or two fresh renders of one state more than {SEARCH_TOL} apart by J0",
     "fix, rerun once, then stop"),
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
    refuses a record that has not moved every searched key or not covered every state."""
    if rec["failures"]:
        return {"fault": True, "key_stop": False, "carry": False}
    missing = sorted(set(SEARCHED) - {r["key"] for r in rec["keys"]})
    if missing:
        raise SystemExit(f"A1 has not moved {missing}")
    for part in ("fresh", "reuse"):
        if len({r["state"] for r in rec[part]}) != len(TKR_STATES):
            raise SystemExit(f"A1's {part} rows do not cover the {len(TKR_STATES)} states")
    return {"fault": any(beyond(r["ln"]) for r in rec["fresh"]),
            "key_stop": any(not r["moved"] for r in rec["keys"] if r["key"] in KEY_STOP_KEYS),
            "carry": any(beyond(r["ln"]) for r in rec["reuse"])}


def render_config(rec):
    """(Pure.) What A1 fixes for every later render: the evaluation mode, the dropped keys and the judge's latency.
    Refuses on a stop cell."""
    code = code_of(tkr_state(rec), TKR_TABLE)
    if code not in ("TKR-carry", "TKR-ok"):
        raise SystemExit(f"{code}: no search runs")
    return {"code": code, "mode": "fresh" if code == "TKR-carry" else "reuse", "latency": int(rec["latency"]),
            "dropped": sorted({r["key"] for r in rec["keys"] if not beyond(r["ln"])})}


# Phase A2 -------------------------------------------------------------------------------------------------------------------------

TKS_RULE = ("A2, about 860 renders: the draw's first clean and first crunch unit fitted on Rhythm (the first two units of "
            "Phase C's draw, not extra ones), and one released song through the whole route from its class's dry factory "
            "start (no brd-tk-now preset exists yet). Per unit d = ln(final / start) on the held half B. A machinery check on "
            "two units and one song: it claims only that the search runs and moves the score. Beside, at zero renders: "
            "continuous controls left at a range end, before and after the trim (knob_ceiling.at_limit)")
TKS_TABLE = _cells(
    ("TKS-fault", {"fault": True},
     "a start miss, an unusable render, a route error, or the song route writes neither a preset nor a named fallback",
     "fix, rerun once, then stop"),
    ("TKS-works", {"works": True},
     "both units' d below -0.05; on the re-read, each class has a unit below -0.05 and no d is above +0.05",
     "Phase B may be asked for (the user's yes)"),
    ("TKS-flat", {"flat": True}, "both units' d inside +-0.05",
     "no more renders. Report; the user picks: stop the Tone King search, or one reviewed change to the space"),
    ("TKS-open", {}, "anything else (one gains and one does not, or a d above +0.05)",
     "report; the draw's next unit of the lagging class (`tks_lagging`, about 270 renders) and one re-read on all three; "
     "on the re-read: to the user"),
)


def tks_states():
    return [s for s in _states(fault=(False, True), works=(False, True), flat=(False, True))
            if not (s["works"] and s["flat"])]


def tks_state(units, fault=False):
    """(Pure.) units: [{"unit", "cls", "d"}], two (one a class), or three on the one re-read."""
    ds = {c: [u["d"] for u in units if u["cls"] == c] for c in CLASSES}
    if len(units) not in (2, 3) or not all(ds.values()):
        raise SystemExit("TKS reads one unit a class, or three on the re-read")
    every = [u["d"] for u in units]
    if fault or any(not isinstance(d, (int, float)) or not math.isfinite(d) for d in every):
        return {"fault": True, "works": False, "flat": False}
    return {"fault": False, "works": all(min(v) < -NOT_READABLE for v in ds.values()) and max(every) <= NOT_READABLE,
            "flat": len(units) == 2 and all(abs(d) <= NOT_READABLE for d in every)}


def tks_lagging(units):
    """(Pure.) TKS-open's lagging class: the one with the higher d (a tie: clean)."""
    return max(CLASSES, key=lambda c: (max(u["d"] for u in units if u["cls"] == c), c == "clean"))


# Phase B: the deciding read ---------------------------------------------------------------------------------------------------------

READING_RULE = ("board_dial.brdi_share's rule on the cards on the page: a preference 1 for brd-tk-tame, 0 for brd-tk-now, a "
                "listener's tie 0.5, each card one cluster, the 90% jackknife t interval on the mean; at least 6 cards. "
                "Same-sound songs get no card and are reported beside as ties on all songs")
SAME_SOUND_RULE = ("two presets have the same sound when they are identical apart from the output gain after CANON_RULE (the "
                   "channel and research's effects compared as stored); such a song gets no card")
MIN_CARDS = 6                                      # board_dial.MIN_DIFF_CARDS
N_SONGS = 11                                       # the released songs on hand: 4 clean, 7 crunch
POWER = {"cards": N_SONGS, "ties": 0.0, "wins_needed": 9, "by_true_share": {"0.7": 0.31, "0.75": 0.45, "0.8": 0.62,
                                                                             "0.9": 0.91}}
POWER_NOTE = ("board.power, 11 cards, no ties: heard above needs 9 of 11. 'Not known' is the likeliest result. It is told to "
              "the user before the sitting")
BRDTK_TABLE = _cells(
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
)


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

    if n_cards < MIN_CARDS:
        return {"thin": True, "read": False, "reading": None, "share_ge_half": None}
    if n_answered < B.min_read(n_cards):
        return {"thin": False, "read": False, "reading": None, "share_ge_half": None}
    return {"thin": False, "read": True, "reading": share["reading"], "share_ge_half": share["share"] >= 0.5}


# Phase C ----------------------------------------------------------------------------------------------------------------------------

FITS_PER_CLASS = 15                                # units a class; each on both channels: 60 fits
MIN_CELL = 15                                      # usable fits a class and channel before a centre is written
USABLE_SHARE = 0.80
CHECKPOINTS, FIRST_FITS, BUDGET_SHARE = (50, 100, 200), 24, 0.90
TKC_RULE = ("labels, not a measurement. Per class, d = ln(final / start) on the held half B over both channels' usable fits, "
            "the mean's 90% interval clustered by unit (a unit's two channel fits share it). The pool takes the first cell, "
            "by order, that any class hits; each class's own cell is reported beside")
TKC_TABLE = _cells(
    ("TKC-thin", {"thin": True}, "under 80% of a class's fits usable",
     "fix the refusals, rerun those once; still thin after it: stop and report"),
    ("TKC-none", {"none": True}, "a class's held half decided not below its start (interval above 0, or inside +-0.05)",
     "no fitted centre for that class. The user is told; factory-centred draws are the named fallback, with October's "
     "failure beside it"),
    ("TKC-open", {"open": True}, f"a class undecided, or a cell under {MIN_CELL} usable fits",
     "no centres yet. More units of that class from the reserve until decided or the supply ends, then to the user"),
    ("TKC-labels", {}, f"every cell has {MIN_CELL} or more usable fits and both classes are decided below their start",
     "centres written"),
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


CH_RULE = ("beside, zero renders: per unit, the channel picked by the search half A against a blind pick (the mean of the two "
           "channels), as ln on the held half B; the mean's 90% interval by unit. It compares two starts of unequal quality "
           "as well as two channels (LEAD_START_RULE); its row says so")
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


TABLES = {"TKR": (TKR_TABLE, tkr_states), "TKS": (TKS_TABLE, tks_states), "BRDTK": (BRDTK_TABLE, brdtk_states),
          "TKC": (TKC_TABLE, tkc_states), "CH": (CH_TABLE, ch_states)}


def table_report():
    return {name: guard(t, f()) for name, (t, f) in TABLES.items()}


# --- what may run, and when ----------------------------------------------------------------------------------------------------------

PHASES = {
    "C0": {"what": "the unit census; the fits' draw sealed", "renders": 0, "when": "after the declaration's review"},
    "A1": {"what": "the renderer check, the latency, the rate", "renders": 110, "when": "after the review"},
    "A2": {"what": "the search check: two units on Rhythm, one released song through the route", "renders": 860,
           "when": "after A1"},
    "B": {"what": "brd-tk-now on 11 songs, brd-tk-tame, brdtk-1", "renders": 3700, "agent_runs": "11, up to 22",
          "when": "PROPOSED: only on the user's yes (" + KEY_B_GO + ")"},
    "C": {"what": "the other 58 fits", "renders": 15700,
          "when": "HELD until brdi-1 is read (" + KEY_BRDI_OUT + ") and the user decides (" + KEY_C_GO + ")"},
}
RATES = {"seconds_per_render": 1.49, "note": "one 34-render smoke on the original plugin, 2026-10-22; replaced by A1's",
         "renders_per_song": 322, "renders_per_fit": 270, "fresh_mode": {"A2": 1700, "B": 7200, "fit": 540}}


def _gave(entry, key):
    return isinstance((entry or {}).get(key), dict) and (entry or {})[key].get("go") is True


def phase_refusal(phase, entry):
    """(Pure.) Why a phase may not run, or None. entry: the `board` entry of origin/main's ledger
    (`product_parity.main_entry`). Every phase waits for the merged declaration; A1 for the recipe; A2 for the draw; B
    for a works cell and the user's yes; C for brdi-1's outcome and the user's go."""
    e = entry or {}
    if phase not in PHASES:
        raise ValueError(f"no phase {phase!r}")
    if e.get(KEY) != declaration():
        return f"origin/main's ledger does not hold this {KEY}"
    if phase == "C0":
        return None
    if not e.get(KEY_RECIPE):
        return f"{KEY_RECIPE} is not sealed"
    if phase == "A1":
        return None
    if not e.get(KEY_FIT_DRAW):
        return f"{KEY_FIT_DRAW} is not sealed"
    if phase == "A2":
        return None
    check = e.get(KEY_CHECK) or {}
    if check.get("tks") != "TKS-works":
        return f"{KEY_CHECK} does not hold TKS-works"
    if phase == "C" and not e.get(KEY_BRDI_OUT):
        return "Phase C is held until brdi-1 is read"
    go = KEY_B_GO if phase == "B" else KEY_C_GO
    if not _gave(e, go):
        return f"Phase {phase} is {'proposed' if phase == 'B' else 'held'}: no user's yes ({go})"
    if check.get("tkr") == "TKR-carry" and e[go].get("rate_seen") is not True:
        return f"TKR-carry: {go} does not say the user saw the measured rate"
    return None


BLINDNESS_RULE = ("while survey6 is unanswered: per-song results on the 11 released songs stay in the hand-back files, the user "
                  "gets totals only, no page is published and nothing is installed in the Tone King X User folder. U5's "
                  "install refuses until the orchestrator writes survey6-answered.json")
LAUNCH_RULE = ("before every Tone King launch: pgrep for render processes (3 at most on the machine, Tone King takes only free "
               "slots, Morgan first), ask the ML session, the 15 GB disk guard, the run's own PIDs recorded; each cell is "
               "written atomically and a run resumes")
ROUTE_STEPS = (
    "inputs: the stored window, stem and rebuilt DI copied from the song's records (read only); the carrier re-levelled by "
    "the class (product_rebuild.do_carrier, LEVELLING) at zero renders",
    "the class: the one brd-tk-now chose; it levels the carrier and picks the stock DIs. A clash with the class stored for "
    "the song is counted and shown beside",
    "the start: START_FORM_RULE on the given preset; research's block (BLOCK_KEYS) kept aside",
    "the staged search (BUDGETS: step 1, 2A, 2B) over `space`: J0 on the carrier against the stem, half A; the final fresh",
    "the gate back to the given preset's, then the trim-back toward the start at 0.05 (board_tame.trim_back, tidy_inert)",
    "research's block merged back, then the output level on the class's stock DIs to the given preset's level "
    "(loudness_step.matched_gain), both presets with the same block on",
    "every declared failure gives the given preset with a FALLBACKS reason",
)
FALLBACKS = {
    "rebuild": "the rebuild is not usable", "average": "the carrier's average guitar is not the pinned one",
    "carrier": "the carrier failed its checks", "reference": "the stem's search half is blank",
    "custom_ir": "the given preset plays a custom IR", "start_forms": "both start forms change what sounds",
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


FIT_UNIT_RULE = ("the units behind brd-dial's 142 kept labels: 97 amp-capture rows and 45 GOAT rows, no BKS (a held-out set, "
                 "unused). All clean references are amp captures. Supply: 26 distinct clean units, 64 crunch. Recordings, DIs "
                 "and lags from full_controls_c3r.read_units, matched through stem_pairs.labels_by_key (read only)")
FIT_DRAW_RULE = (f"{FITS_PER_CLASS} units a class after LEAK_RULE, one row a distinct unit: within each class the units of each "
                 f"set in their own seeded order (random.Random(f'{TK_SEED}|<class>|<set>') over sorted unit ids), then the "
                 "sets in turn (sorted names) until spent, so every prefix stays balanced by set. The first 15 are the draw, "
                 "the rest, in order, the reserve. Each drawn unit on both channels: 60 fits. The first unit of each class on "
                 "Rhythm is A2's. Written once, sealed by hash before any fit")
FIT_RULE = ("the same staged search with the real-amp recording as reference and the true DI as input, from LEAD_START_RULE's "
            "start for the class and channel; the search judges half A; the held half B is judged on the same fresh start and "
            "final renders, at zero extra renders. No trim, no level step. The first 24 fits keep checkpoints at 50, 100 and "
            f"200; the rest use `fit_budget`'s. Centres are written only at {MIN_CELL} or more usable fits a class and channel")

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
)
PAGE_RULES = (
    "the regular card layout, one card a song whose two presets differ (SAME_SOUND_RULE), blind letters in a seeded order a "
    "song, level-matched by the output gain only, db " + PAGE_DB + "; no entry name on the page",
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
        "bundle": "the component's name", "plugin_version": "its own version", "server_sha256": "learn's bounded server source",
        "isolate": "true", "preroll_s": "PREROLL_S", "average_sha256": "the average guitar the carrier rule reads"}),
    "factory": ("tk-factory-1", {
        "files": "{path below X's folder: sha256}, the two factory folders and Default.xml",
        "lists": "MIC_RULE: {'left': [index], 'right': [index]}", "left_out": "{'left': [index], 'right': [index]}",
        "gate_on_db": "START_FORM_RULE's median threshold, a stored string", "neutral": "CANON_RULE: {searched key: stored}"}),
    "a1": ("tk-a1-1", {
        "recipe_sha256": "", "factory_sha256": "", "failures": "[text]: silence, crashes, zeros past the pre-roll",
        "fresh": "[{'state', 'ln', 'db', 'bit_exact'}] the two fresh renders of each state",
        "reuse": "[{'state', 'ln', 'db'}] the reused render against its fresh twin",
        "keys": "[{'key', 'state', 'to', 'moved', 'ln', 'db'}] every searched key once", "latency": "samples, an int",
        "seconds_per_render": "{'reuse', 'fresh'}", "renders": "int"}),
    "search": ("tk-search-1", {
        "part": "the song or unit id", "channel": "'rhythm' or 'lead'", "mode": "'reuse' or 'fresh'", "dropped": "[key]",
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
        "block": "research's block {key: stored}", "trim": "None, or trim_back's record less its settings",
        "at_limit": "{'before': [key], 'after': [key]}", "level": "None, or {'from', 'to', 'wanted', 'shortfall'}",
        "hashes": "{'stem', 'di', 'carrier', 'answer'}", "renders": "int"}),
    "a2": ("tk-a2-1", {
        "units": "[{'unit', 'cls', 'd', 'record_sha256'}]", "song": "{'tag', 'route', 'code', 'record_sha256'}",
        "faults": "[text]", "at_limit": "{id: {'before': n, 'after': n}}", "renders": "int", "seconds": "float"}),
    "census": ("tk-census-1", {
        "units": "[{'unit', 'set', 'cls', 'label', 'di', 'session', 'band', 'lag'}] kept, one row a distinct unit",
        "dropped": "[{'unit', 'why'}]", "leaks": "leak_table on the kept units: []", "counts": "{class: {set: n}}"}),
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
        "renders": "int", "centres_sha256": "None unless TKC-labels"}),
    "centres": ("tk-centres-1", {"cells": "{'class|channel': {'n', 'settings'}}", "fits_sha256": "{fit file: sha256}"}),
    "preset": ("tk-preset-1", {
        "entry": "NOW or TAME", "tag": "", "cls": "", "channel": "", "settings": _SETTINGS, "settings_sha256": "settings_sha's",
        "xml_sha256": "None until a file is written", "substitute": "None, 'heavier', 'no_start' or 'failed'"}),
    "entry": ("tk-entry-1", {
        "name": "", "commit": "", "version": "the plugin's", "date": "", "presets": "{tag: settings_sha256}",
        "substitutes": "{reason: [tag]}"}),
    "key": ("tk-key-1", {
        "read": "READ", "songs": "{tag: {'letters': {'A': entry, 'B': entry} or None (no card), 'presets': {entry: sha256}}}",
        "cards": "int"}),
    "read": ("tk-read-1", {
        "key_sha256": "", "answers_sha256": "", "cards": "int", "answered": "int", "share": "brdtk_share's row",
        "state": "brdtk_state's", "code": "the BRDTK cell"}),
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
# A function that refuses raises SystemExit with the reason; a pure *_refusal returns the reason or None.

SIGNATURES = {
    "tk_render": {                                 # U1
        "TkRenderer.__init__(self, binary=None, preroll_s=1.5)":
            "opens Tone King X through learn's bounded server, one isolating process; `.r` the AudioUnitRenderer, `.renders`",
        "TkRenderer.render(self, di32, select, x)":
            "-> the render of X `x`; `select` ignored (SELECT). Edits are differences from Default.xml; silence, a crash or "
            "zeros past the pre-roll raises RuntimeError",
        "TkRenderer.close(self)": "ends its own process only",
        "new_renderer()": "-> TkRenderer, recipe checked: the default `make`",
        "open_session(make, di32, prime, mode='reuse')":
            "-> an object with render(x) -> audio, renders, close(). 'reuse': one process primed once with `prime`; 'fresh': "
            "every render in its own process, primed with the same x (audibility_measure.fresh_render), two renders each",
        "write_recipe(data=None)": "-> the recipe record, written once (opens one renderer, no render)",
        "check_recipe(rr, data=None, entry=None)":
            "refuses another plugin version, server or average, a non-isolating renderer, or a file that is not KEY_RECIPE's",
        "read_preset(path)": "-> S of an X preset file, NEVER keys left out",
        "write_preset(settings, out, name, template)": "-> the file's sha256; parsed back equal to S or refused; never overwrites",
        "factory_doc(root=None)": "-> the factory record from X's preset folder (pure reading; User never opened)",
        "load_factory(data=None, entry=None)": "-> the stored factory record, its sha256 equal to KEY_RECIPE's",
        "step_dims(step, x, factory, dropped=())": "-> [knob_ceiling.Dim] of board_tk.space('1' | '2A' | '2B') for X `x`",
        "make_canon(factory)": "-> canon(X) -> X: CANON_RULE",
        "dry(settings)": "-> (S with DRY_OFF, the block {BLOCK_KEYS: stored})",
        "choose_start(settings, factory)": "-> (form, X, {form: [audible changes]}); (None, None, changes): START_FORM_RULE",
        "factory_start(cls, channel, root=None)": "-> (start_name's name, S as stored)",
        "measure_latency(make)": "-> samples (an impulse through a dry clean start)",
        "check(data=None, make=None, log=print)": "Phase A1 -> the a1 record, written once",
        "load_config(data=None, entry=None)": "-> board_tk.render_config of the a1 record; once KEY_CHECK is sealed, refused unless its sha256 is that key's",
        "main(argv=None)": "recipe, factory, check",
    },
    "tk_route": {                                  # U2
        "judge_lag(lag, latency)": "-> LATENCY_RULE's shifted lag",
        "j0_judge(x32, ref_blank, lag, search, latency)":
            "-> judge(y, xs=None) -> (J0, peak dBFS, sha256); equals board_search_run.j0_judge at latency 52",
        "half_judge(x32, ref, lag, latency)": "-> judge(y, half) -> J0 on half 'A' or 'B' (the fits' held half)",
        "first_evaluation(start, factory)": "-> the X the search renders first: the canonical start, as rendered",
        "start_reference(make, x32, judge, start, factory, path=None)":
            "-> (J0, renders used) of the first evaluation, fresh; written once to path",
        "stage(p, x32, judge, make, factory, start, start_ref, tol, config, log=print, budget=None)":
            "-> the search record's fields (board_search_run.stage mirrored over step_dims). p: {'pkey', 'channel'}",
        "search(p, x32, judge, make, factory, start, config, folder, log=print, budget=None)":
            "-> the search record: start_reference, stage, one rerun on a start miss; each written once under folder",
        "replay(rec, factory, strict=True)":
            "-> board_tame.replay's {'path', 'path_values', 'answer_matches', ...}; raises board_tame.ReplayMismatch",
        "trim(rec, given, x32, judge, make, factory, config, log=print)":
            "-> {'settings': S or None, 'fallback': None or a code, 'record', 'renders'}: the given gate, trim_back, tidy_inert",
        "merge_effects(settings, block)": "-> S with the block's keys set (pure)",
        "stock_lufs(make, settings, cls)": "-> [LUFS] on the class's stock DIs, each fresh",
        "set_level(make, settings, given_lufs, cls)": "-> (S with the output gain, the route's `level` record, renders)",
        "prepare_song(tag, cls, data=None)":
            "-> the song's folder: the stored window and rebuilt DI copied in, do_carrier run at LEVELLING[cls]",
        "song_route(tag, given, cls, data=None, make=None, factory=None, config=None, log=print)":
            "-> the route record, written once: ROUTE_STEPS. given: S; cls: the class brd-tk-now chose",
        "check(data=None, make=None, reread=False, log=print)":
            "Phase A2 -> the a2 record, written once (tk_fit.fit_one for the units, imported in the call); reread: TKS-open's "
            "one more unit of tks_lagging's class, from the draw",
        "main(argv=None)": "check, song",
    },
    "tk_fit": {                                    # U3
        "kept_units(data=None)": "-> [unit row of the census] before the leak rule: FIT_UNIT_RULE, read only",
        "census(data=None)": "-> the census record, written once: LEAK_RULE",
        "draw(census, seed=20261218)": "-> the draw record's fields (pure): FIT_DRAW_RULE",
        "unit_inputs(unit, data=None)": "-> (di32, ref float64, lag): the true DI and the real-amp recording as the judge reads them",
        "fit_one(row, data=None, make=None, factory=None, config=None, budget=None, log=print)":
            "-> the fit record of one {'unit', 'cls', 'channel'}, written once: FIT_RULE",
        "fit(data=None, shard=(0, 1), make=None, log=print)": "Phase C's fits in draw order; resumes; refuses by phase_refusal('C')",
        "centres(fits)": "-> the centres record's cells (pure); a cell under MIN_CELL is left out",
        "report(data=None)": "-> the fit report from records only; writes centres.json only on TKC-labels",
        "main(argv=None)": "census, draw, fit, report",
    },
    "board_tk_now": {                              # U4 (on the user's yes)
        "prompt_for(title, artist, audio, start, end, python, data, guitar_line=None)": "-> prompt_template filled (pure)",
        "user_folder_refusal(paths, texts, user_names)":
            "(Pure.) why a transcript touched a preset User folder or names a user preset, or None",
        "template_refusal(template, factory_root)": "(Pure.) why a starting preset is outside X's factory folders, or None",
        "substitute_of(rows)": "(Pure.) a song's collected runs -> None, 'heavier', 'no_start' or 'failed'",
        "prepare(commit, data=None, again=None)": "the runner's root, one folder a song; commit required",
        "check(data=None)": "the runner check with the User-folder probe through Read and Bash, before any run",
        "route(data=None)": "the prepared runs, one at a time; refuses by phase_refusal('B')",
        "collect(data=None)": "-> the entry record; audits, replays, writes the preset records",
        "load_entry(data=None, entry=None)": "-> {tag: preset record}, the entry equal to KEY_NOW's",
        "main(argv=None)": "prepare, check, route, collect",
    },
    "board_tk_page": {                             # U5 (on the user's yes)
        "run(data=None, shard=(0, 1), make=None, log=print)":
            "brd-tk-tame: tk_route.song_route over the songs from load_entry; refuses by phase_refusal('B')",
        "same_sound(a, b, factory)": "(Pure.) SAME_SOUND_RULE on two S",
        "letters(presets, seed=None)": "(Pure.) {tag: {entry: S}} -> the key record's songs",
        "stage_files(data=None)": "writes each letter's X file under board-tk/page and parses it back",
        "match(data=None, make=None, log=print)": "-> the match record: the output gain each letter plays at",
        "cards(data=None)": "-> cards.json; refuses under MIN_CARDS",
        "seal_doc(data=None)": "-> KEY_RELEASED's body: hashes and tags only",
        "install_refusal(entry, key_sha, match_sha, survey6_done)": "(Pure.) PAGE_RULES' last line, or None",
        "install(data=None, user_dir=None)": "cp -n into the Tone King X User folder",
        "read(answers_path, data=None)": "-> the read record, once, after KEY_READ holds the answers' sha256",
        "main(argv=None)": "run, letters, files, match, cards, seal, install, read",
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


def signature_problems(module):
    """Why a unit's module is not SIGNATURES': a missing function, or other parameter names, order or defaults. Extra
    functions are free, and so are extra parameters with a default after the declared ones. Each unit's tests assert
    `signature_problems(<module>) == []`. module: the imported module."""
    out = []
    for sig in SIGNATURES[module.__name__.rsplit(".", 1)[-1]]:
        name, args = sig.split("(", 1)
        obj = module
        for part in name.split("."):
            obj = getattr(obj, part, None)
        if obj is None:
            out.append(f"no {name}")
            continue
        want = _params("(" + args)
        got = [(p.name, p.default.__name__ if callable(p.default) and p.default is not inspect.Parameter.empty
                else p.default) for p in inspect.signature(obj).parameters.values()]
        if got[:len(want)] != want or any(d is inspect.Parameter.empty for _, d in got[len(want):]):
            out.append(f"{name}: {got}, not {want}")
    return out


class StubRenderer:
    """The renderer contract without the plugin, for U1-U5's tests (numpy). `render` returns the input scaled by `gain(x)`
    (default: a fixed value a setting, from its hash) and keeps every asked setting in `calls`."""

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
        return np.asarray(di32, np.float64) * self._gain(x)

    def close(self):
        self.closed = True


# --- the declaration ----------------------------------------------------------------------------------------------------------------------

GATE_ANSWERS = {
    "board_entry": ("puts brd-tk-now on the board and unblocks brd-tk-dial; proposes brd-tk-tame, conditional on the user's "
                    "yes"),
    "product_change": ("none from this declaration. If a Tone King entry is heard above brd-tk-now, generate on Tone King X "
                       "searches its dry settings from the song; research's effects stay on top. The cost, named: a search "
                       "route on a second plugin"),
    "cheapest": "this record costs zero renders and fixes the tables first; then about 970 renders of checks",
    "next": "independent review, U1-U3 against these signatures, the census and draw, A1, A2; every outcome by its table",
    "end_to_end": "brdtk-1, by ear against the song on released songs; Phases A and C are diagnostics",
}
ROUTE_COST = ("the cost of a second plugin's route, the stated reason that can keep brd-tk-now on a level read: six modules "
              "that mirror Morgan-wired staging, about 322 renders a song, new product pins and a parity check, and every later "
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


def declaration():
    """`phase_board_tk`'s body (zero renders; deterministic: every phase refuses unless origin/main's ledger holds
    exactly this)."""
    d = {
        "declared": ("2026-12-19, unit U0 of the tk-groundwork plan (2026-12-18, revised after its review: PASS WITH "
                     "AMENDMENTS, B1-B9 and M1-M7 folded in); zero renders"),
        "sources": {"plan": "handover tk-groundwork-plan.md, sha256 ae8d1bea1e22...",
                    "review": "handover tk-groundwork-plan-review.md",
                    "u4_requirements": "handover tk-u4-requirements.md, 2026-12-19"},
        "gate": GATE_ANSWERS, "drift_signals": list(DRIFT_SIGNALS),
        "entries": {NOW: "today's Tone King X output, sealed per song", DIAL: "no training before brdi-1 is read",
                    TAME: "PROPOSED, conditional on the user's yes: brd-tame's steps from brd-tk-now's preset"},
        "read": {"id": READ, "pair": [TAME, NOW], "page_db": PAGE_DB, "opponent": OPPONENT_RULE, "songs": N_SONGS,
                 "rule": READING_RULE, "same_sound": SAME_SOUND_RULE, "min_cards": MIN_CARDS, "power": POWER,
                 "power_note": POWER_NOTE, "route_cost": ROUTE_COST},
        "names": {"grepped_free": list(NAMES_GREPPED), "taken": NAMES_TAKEN, "data_folder": f"<data>/{ROOT_DIR}/"},
        "keys": {"this": KEY, "in_order": list(KEYS[1:]), "user_answers": [KEY_B_GO, KEY_C_GO]},
        "controls": {"n": N_CONTROLS, "step1_dims": STEP1_DIMS, "groups": [
            {"group": g, "place": p, "keys": list(ks), "rule": r} for g, p, ks, r, _, _ in GROUPS]},
        "dims": {k: dim_text(k) for k in SPEC},
        "rules": {"canon": CANON_RULE, "invisible": INVISIBLE_RULE, "mics": MIC_RULE, "eq_start": EQ_START_RULE,
                  "lead_start": LEAD_START_RULE, "start_forms": START_FORM_RULE, "sections": SECTION_RULE,
                  "latency": LATENCY_RULE, "trial_order": TRIAL_ORDER_RULE, "leak": LEAK_RULE, "fit_units": FIT_UNIT_RULE,
                  "fit_draw": FIT_DRAW_RULE, "fit": FIT_RULE, "blindness": BLINDNESS_RULE, "launch": LAUNCH_RULE,
                  "route": list(ROUTE_STEPS), "fallbacks": FALLBACKS, "now": list(NOW_RULES), "page": list(PAGE_RULES),
                  "TKR": TKR_RULE, "TKS": TKS_RULE, "TKC": TKC_RULE, "CH": CH_RULE},
        "budgets": BUDGETS, "trim_eps": TRIM_EPS, "tolerance": SEARCH_TOL, "not_readable": NOT_READABLE,
        "fits": {"units_a_class": FITS_PER_CLASS, "fits": 4 * FITS_PER_CLASS, "min_cell": MIN_CELL,
                 "usable_share": USABLE_SHARE, "checkpoints": list(CHECKPOINTS), "first": FIRST_FITS, "seed": TK_SEED},
        "tables": {name: [{"order": i + 1, **{k: c[k] for k in ("code", "match", "when", "then", "product", "best") if k in c}}
                          for i, c in enumerate(t)] for name, (t, _) in TABLES.items()},
        "phases": PHASES, "rates": RATES, "brdi_1_fork": BRDI_FORK,
        "schemas": {n: sid for n, (sid, _) in SCHEMAS.items()},
        "signatures": "learn/board_tk.py SIGNATURES (interfaces, not sealed)",
        "mirrored_not_imported": list(MORGAN_WIRED),
        "renders": 0,
        "code": ["learn/board_tk.py"] + [f"learn/{m}.py" for m in UNITS.values()],
    }
    return json.loads(json.dumps(d, ensure_ascii=False))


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
    out += ["", "# ledger keys, in order", *KEYS, f"the user's answers: {KEY_B_GO}, {KEY_C_GO}", "", "# files"]
    out += [f"{k}: <data>/{ROOT_DIR}/{v}" for k, v in FILES.items()]
    out += ["", "# record schemas"]
    for n, (sid, f) in SCHEMAS.items():
        out += [f"{n} ({sid})"] + [f"    {k}: {v or 'str'}" for k, v in f.items()]
    for u, m in UNITS.items():
        out += ["", f"# {u}: learn/{m}.py"] + [f"{s}\n    {w}" for s, w in SIGNATURES[m].items()]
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
        print(json.dumps({KEY: declaration()}, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
