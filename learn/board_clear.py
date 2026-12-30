"""brd-clear's stop test (plan of 2026-12-30, amendments E1 to E10): the names, songs, caps and file layout shared by
its units, and (below them) the declared reads and outcome table. Pure; the standard library only.

The test asks one question before any net is trained: does the product's own search come closer to the song's guitar when
it plays through the dry recordings of every guitar the stem holds (`TWOG`) than through today's rebuilt guitar? It
makes no preset for the board and can end the route.

- U1 (`learn/clear_inputs.py`) writes the inputs under `<data>/board-clear/inputs/` in the layout of the path functions
  here; U2 (`learn/clear_settle.py`) reads them, renders, and writes under `<data>/board-clear/{rank,...}` only.
- Song tags and library titles only: no audio, no local song path, no setting value, no per-song score is kept here.
"""

from __future__ import annotations

import json
import pathlib

ENTRY = "brd-clear"
PLAN_DOC = "handover 2026-12-30/plans/next-entry-plan.md (amendments E1 to E10; docs/board-plan.md, brd-clear)"
BRANCH = "ml/brd-clear"                              # E2: the guards read the ledger from origin/<BRANCH>
# E4: the opponent's one name, in the declaration, the reads and every report.
OPPONENT = "the board's stored product search (searched 2026-12-06, trimmed 2026-12-15)"

# --- the ledger's phases and the arms -----------------------------------------------------------------------------------

PHASE_RANK = "phase_board_clear_rank"                # R1
PHASE_TWOG = "phase_board_clear_twog"                # R2
PHASE_RECORD = "phase_board_clear_record"            # R3
PHASES = (PHASE_RANK, PHASE_TWOG, PHASE_RECORD)

TWOG = "TWOG"                                        # the search through the dry sum of every guitar in the stem
ONEG_T = "ONEG-T"                                    # the second guitar removed perfectly, the true guitar
ONEG = "ONEG"                                        # the audit's stored arm: the same stem, its rebuilt guitar
GUITARS = ("today", "true", "sum")                   # R1's three: today's rebuilt guitar, the true one, the dry sum

# --- the songs (the plan's lists; review A2) ----------------------------------------------------------------------------

SECOND_DRY = ("14561c71fa72", "27af973299e3", "2c38c7058032", "40b507b96621", "535de94945fc", "537d2c324fa2",
              "635f78ef5f20", "8da9edcc41ca", "8f5ffd4d41b5", "930e10fee400", "abc49f27f30c", "eacf361c0d63")
ONE_GUITAR = ("498a84f37e7f", "8e2aa53f8d9f", "f6524a629b7e")          # the dry sum is the true guitar
SONGS = SECOND_DRY + ONE_GUITAR                                        # R1 and R2, in this order
SECONDS = {t: (2 if t in ("2c38c7058032", "930e10fee400") else 1) for t in SECOND_DRY}   # dry second guitars a song
LEFT_OUT = ("95311fb9adb6", "be845a7cf64b", "de6d05f8ffd8", "ef92319b966b")              # a dry recording is missing
# The other guitar over -5 dB in the stem (a line drawn after looking: a beside row and a flag, never the outcome).
LOUD = ("14561c71fa72", "27af973299e3", "2c38c7058032", "40b507b96621", "535de94945fc", "635f78ef5f20", "8f5ffd4d41b5",
        "930e10fee400")

RECORD_ONEG_T = ("0640d7622402", "32b99a60685e", "5979ba307dfb", "210bf663dd50", "8e2aa53f8d9f")     # R3, ONEG-T
RECORD_TWOG = ("8e2aa53f8d9f", "5979ba307dfb", "14561c71fa72", "535de94945fc")                       # R3, TWOG
ADDED = ("8e2aa53f8d9f", "5979ba307dfb")             # R3's TWOG songs whose second guitar mixes.py added; the other two
#                                                      hold the session's own, so their dry sum is R2's
RECORD_SONGS = tuple(dict.fromkeys(RECORD_ONEG_T + RECORD_TWOG))
# The stored made song (whole-known/songs/<tag>/<name>/work) each R3 search takes its stem from.
RECORD_STEM = {ONEG_T: {t: "ALL-G" for t in RECORD_ONEG_T},
               TWOG: {"8e2aa53f8d9f": "ALL", "5979ba307dfb": "ALL", "14561c71fa72": "ALL-G", "535de94945fc": "ALL-G"}}
# The stored made song whose product search is the opponent ("the record search") of an R3 song.
RECORD_SEARCH = {t: ("ALL-G" if t in ("14561c71fa72", "535de94945fc") else "ALL") for t in RECORD_SONGS}

SESSION = {"14561c71fa72": "back-to-the-nineties", "27af973299e3": "back-to-the-nineties", "2c38c7058032": "prodigal",
           "930e10fee400": "prodigal", "40b507b96621": "first-offering", "8f5ffd4d41b5": "first-offering",
           "535de94945fc": "57-chevy", "635f78ef5f20": "57-chevy", "537d2c324fa2": "gym-hours",
           "8da9edcc41ca": "russian-cream", "abc49f27f30c": "sculptors-request", "eacf361c0d63": "sculptors-request",
           "498a84f37e7f": "bloomlight", "8e2aa53f8d9f": "pretty-peace", "f6524a629b7e": "fragments"}
BAND = {"back-to-the-nineties": "Sonnet & Alcohol", "prodigal": "Starnes And Shah", "57-chevy": "Rebecca Haviland",
        "first-offering": "Dom McLennon", "gym-hours": "Dom McLennon", "russian-cream": "Dom McLennon",
        "sculptors-request": "Dom McLennon", "bloomlight": "Eggy", "fragments": "Eggy", "pretty-peace": "Briana Maia"}

# --- the caps (renders) -------------------------------------------------------------------------------------------------

CAPS = {PHASE_RANK: 336, PHASE_TWOG: 5500, PHASE_RECORD: 3100}
CAP_ALL = 9000
TIMING_TOL = 48                                      # samples: the two halves of a window agree on a guitar's delay (U1)
SR = 48000
SAMPLES = 480000                                     # the 10 seconds of true.npy and sum.npy

# --- the files between U1 and U2 (amendment E6) -------------------------------------------------------------------------

ROOT_DIR = "board-clear"
# A search folder's files, by the product's own names (`product_rebuild.FILES`). INPUTS and GUITAR are what a search
# reads; STORED are the stored search's own records, kept for the controls and never copied into an arm's folder.
FOLDER_INPUTS = ("window.npz", "window.json", "preset.json")
FOLDER_GUITAR = ("rebuild.json", "rebuilt.npy", "carrier.json", "carrier.npy")
FOLDER_STORED = ("start.json", "search.json")
FOLDER_FILES = FOLDER_INPUTS + FOLDER_GUITAR + FOLDER_STORED


def data_root(data=None):
    return pathlib.Path(data or "~/ndsp-presets").expanduser()


def root(data=None):
    return data_root(data) / ROOT_DIR


def inputs_dir(data=None):
    return root(data) / "inputs"


def song_dir(tag, data=None):
    """R1 and R2: true.npy, sum.npy, guitars.json and folder/."""
    return inputs_dir(data) / tag


def record_dir(tag, data=None):
    """R3: true.npy, sum.npy (the TWOG songs), guitars.json, folder-oneg-t/, folder-twog/."""
    return inputs_dir(data) / "record" / tag


def true_path(tag, data=None, record=False):
    return (record_dir if record else song_dir)(tag, data) / "true.npy"


def sum_path(tag, data=None, record=False):
    return (record_dir if record else song_dir)(tag, data) / "sum.npy"


def guitars_path(tag, data=None, record=False):
    return (record_dir if record else song_dir)(tag, data) / "guitars.json"


def folder(tag, data=None):
    """The folder of the stored product search of an R1/R2 song."""
    return song_dir(tag, data) / "folder"


RECORD_FOLDER = {ONEG_T: "folder-oneg-t", TWOG: "folder-twog"}


def record_folder(arm, tag, data=None):
    """The folder an R3 search starts from (its stem, start preset and the stored guitar of that stem)."""
    return record_dir(tag, data) / RECORD_FOLDER[arm]


def folder_json(d):
    """The folder's hash record: {"files": {name: sha256}, "matched": true, ...}."""
    return pathlib.Path(d) / "folder.json"


def check_path(data=None):
    """U1's check.json: {"ok", "files": {path relative to inputs/: sha256}, "answers": {...}}."""
    return inputs_dir(data) / "check.json"


def read_json(p):
    p = pathlib.Path(p)
    return json.loads(p.read_text()) if p.exists() else None
