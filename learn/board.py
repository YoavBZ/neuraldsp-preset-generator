"""The board: the one measure of the product's job (`docs/board-plan.md`; ledger `board` `phase_board`).

A fixed set of about 20 clean/crunch songs with the guitar exposed. An entry is a method that outputs one preset per
board song; it is read blind by ear against the song, paired per song, ties allowed, beside the current best.
Self-built songs (a stored unit's true DI through a known true preset, in a stored lender's backing) also get the
score; real songs get the ear only. Day one (T2) reads brd-ceil over brd-now on the self-built songs; `BRD_TABLE`
codes the outcome. brd-ceil is a ceiling, never a product candidate: brd-now stays the current best in every cell.

    $MAIN -m learn.board table        # BRD_TABLE and its guard (zero renders); --model: T3's BRDM_TABLE
    $MAIN -m learn.board power        # section 1's power table, recomputed (numpy; zero renders)
    $MAIN -m learn.board verify       # board.json sealed, the manifest's hashes, the song counts (zero renders)

This module is U0 of the plan: the pure core every later unit builds on. Nothing here renders, separates or reads a
judge file. Its pure parts are tested in tests/test_board.py (the power table behind `pytest.importorskip("numpy")`).

# The shared API (U0 fixes it; later units add to it, never change it)

Two implementers build on this in parallel, sharing no file:
- **Render side** (U1, U2, U4, U5): `learn/board.py` (adds `inventory`, `draw`, `add-entry`, `render`, `score`,
  `status`), `learn/board_build.py`, `learn/board_ceil.py`. The real-song carrier (`learn/board_loudar.py`,
  `carrier --kind real`) is deferred to the first read that plays real songs (amendment 5).
- **Page side** (U3, U6): `learn/board_e0.py` (brd-now's headless runner), `learn/board_page.py` (scope, page,
  alone, smoke, read, outcome), and a `root=` keyword in `learn/real_song_exam.py`'s research helpers (default
  unchanged: `real_song_exam.WORK`).
Neither edits a file in `learn/route_guard.PIN_FILES` (import only) nor the ledger after U0.

## Names, keys, seeds
- Entries: `NOW = "brd-now"` (today's product output), `CEIL = "brd-ceil"` (the true-DI search preset, self-built
  songs only). Later: `brd-model` (T3), `brd-search` (T4), `brd-fx` (T5). Any entry name matches `ENTRY_RE`.
- Ledger `test_id: "board"`, append-only: `phase_board` (this declaration), then `phase_board_draw` (draw.json's
  sha256), `phase_board_now` and `phase_board_ceil` (each entry's `presets_sha256` and entry.json's sha256, before
  any board render of it), `phase_board_seal` (board.json's and manifest.sha256's sha256), `phase_board_day1_key`
  (day one's key.json sha256, before the page is published), `phase_board_day1_outcome` (the BRD code). Later:
  `phase_board_entry_<name>`, `phase_board_read_<id>`. Every seal is read from `origin/board` (`branch_entry`,
  `seal_refusal`, `require_seal`).
- Seeds: `BOARD_SEED = 20262101` (the draw and the tags), `PAGE_SEED = 20262102` (pages), `SIM_SEED = 20262103`
  (the power simulation).

## Paths (every helper takes `root=`, the board folder; default `board_root()` = ~/ndsp-presets/board; in a
## worktree pass the data root explicitly: `board_root(data)`)
    board_json(root)        board.json            the songs (schema below)
    draw_json(root)         draw.json             the self-built draw and spares (private)
    manifest_path(root, v)  manifest.sha256       `shasum -a 256` lines over SEALED_PARTS: board.json, draw.json and
                            (manifest-v<N>.sha256 the board's own songs' folders (songs/<tag>, truth/<tag>); version 1 is
                             after day one)       day one's seal, a later version's (`add_songs`) its own manifest,
                                                  sealed under `seal_key_of(N)` (phase_board_seal_v<N>)
    real_json(root)         real.json             the real songs (records, sources, notes): pending, outside day one's
                                                  seal (`pending_songs`, `with_pending`); they join at T3 as version 2
    reads_log(root)         reads.jsonl           append-only: every page built and read (`append_read`)
    song_dir(tag, root)     songs/<tag>/          SONG_FILES: song.wav (built), source.json (real: the user's
                                                  file's path and sha256, not copied), ref.npy, backing.npy,
                                                  place.json, carrier.npy (real, deferred)
    truth_dir(tag, root)    truth/<tag>/          TRUTH_FILES (built only): preset.json (+ preset.xml), di.npy,
                                                  guitar.npy. Read only by the board's render and score steps
    entry_dir(name, root)   entries/<name>/       entry.json, presets/<tag>.json (+ .xml), clips/, score.json
    entry_json(name, root), preset_path(name, tag, root), clips_dir(name, root), score_json(name, root)
    read_dir(rid, root)     reads/<rid>/          key.json (sealed), page/ (index.html, clips/*.mp4),
                                                  answers.json, read.json
    key_path(rid, root), page_dir(rid, root), answers_path(rid, root), read_json(rid, root)

## board.json (`board_problems(board)` lists what is wrong; `[]` is valid)
  Day one (version 1) seals the self-built songs only (the orchestrator, 2026-11-29). The real songs stay pending in
  real.json, open, outside the manifest; brd-now still runs on them (its real presets depend on the span only, and a tag
  holds no excerpt), and they join at T3 as version 2 with re-chosen excerpts (`add-songs`). Every step that reads the
  sealed songs checks board.json's and the manifest's sha256 on origin/board first (`require_board_seal`).
    {"schema": "board-1", "version": 1, "sealed": false,
     "seeds": {"draw": 20262101, "pages": 20262102, "sim": 20262103},
     "songs": [song, ...]}
  A self-built song:
    {"tag": tag(unit), "kind": "built", "class": "clean"|"crunch", "span": [0.0, 10.0], "excerpt": [0.0, 10.0],
     "carrier": "true-di", "seen_by": seen_by, "added_in": 1, "status": "open"|"spare"|"dropped"}
  A real song (titles are public; nothing else about it is):
    {"tag": tag(real_key(...)), "kind": "real", "title": str, "artist": str, "part": str, "leads": int >= 1,
     "guitar": str|None, "class": "clean"|"crunch", "span": [s, e], "excerpt": [s, s + 10.0],
     "carrier": None (deferred, amendment 5) | a recipe name, "seen_by": seen_by, "added_in": int, "status": ...}
  `guitar` names the player or the lead. It is required whenever the song has more than one lead guitar
  (`leads > 1`, or a song in `MULTI_LEAD`: the user, 2026-11-29, on Hotel California), it names one guitar only, and
  two records of one song are two parts, never merged (each its own tag, each its own card).
  seen_by (amendments 5 and 6):
    {"models": [stored models and labels that saw this DI (built) or song (real)],
     "lender_session": str (built) | None (real), "label_source": str (built: the true preset's label source, e.g.
     "c2r label <output key>") | None (real), "carrier_recipe": "true-di" (built) | None until the real carrier exists}
  A song is "live" when its status is open or spare. A newly added real song carries a higher `added_in` and its
  first read is reported apart ("fresh").

## draw.json (`board_draw(pool, labels, lends, seed)` writes its body; U1's `draw` adds the time and writes once)
    {"schema": "board-draw-1", "seed": 20262101, "attempts": int, "pool": {...counts}, "left_out": {reason: count},
     "sealed_overlap": {list name: pool units carrying it (all left out)}, "songs": [drawn, ...],
     "spread": {"lender_sessions": {...}, "amps": {...}, "groups": {...}, "classes": {...}}}
    drawn: {"tag", "role": "kept"|"spare", "unit", "set", "cls", "cluster", "group", "who", "amp",
            "label": {"unit", "amp", "source", "key", "sha", "cluster", "who"},
            "lender": {"example", "section", "session", "band"}, "seen_by": seen_by}
  The inputs (U1's `inventory` builds them; this module only filters and draws):
    pool:   [{"unit", "set", "cls", "cluster" (the DI file), "group" (the session, or GOAT's player), "who" (the
              band, or GOAT's player), "band", "mild": bool, "activity": {"A": share, "B": share},
              "scope": "keep"|"drop"|None (not asked), "sealed": [names from SEALED_LISTS], "models": [...]}]
    labels: [{"unit", "amp", "cls", "cluster", "who", "band", "source": "c2"|"c2r", "key", "sha"}]
    lends:  {unit: {"example", "section", "session", "band", "vocals": bool|None, "metal": bool|None}}
  An unknown vocals or metal flag (None) is out, counted: the draw never relaxes a filter.

## entry.json (`entry_refusal(entry, board, existing)`; `presets_sha(presets)`)
    {"schema": "board-entry-1", "name": "brd-...", "about": str, "commit": 40-hex, "date": "YYYY-MM-DD",
     "scope": "all"|"built", "product_candidate": bool, "rebuilds_di": None | a carrier recipe name,
     "presets": {tag: sha256 of presets/<tag>.json}, "presets_sha256": presets_sha(presets),
     "card_level": "again" (none: "once"; `CARD_LEVELS`)}
  brd-now: scope all, a product candidate. brd-ceil: scope built, never a candidate. An entry covers every live song in
  its scope, is never overwritten (a rerun is a new name), and is hashed into the ledger before any board render.
  `carrier_flags(entry, board)` names the songs whose carrier the entry rebuilds the same way (amendment 5).

## What an entry may see: `entry_inputs(board, tag, root)` only
    built: {"tag", "kind", "song": songs/<tag>/song.wav, "span", "class_answer"}   (the class line a user gives)
    real:  {"tag", "kind", "song": the user's file, "sha256", "span", "title", "artist", "part", "guitar"}
  Never anything under truth/, never a carrier.

## Added by the render side (U1, U2, U4, U5)
- Commands: `inventory` (read-only counts; nothing written), `draw` (draw.json once, the orchestrator's group rule
  `GROUP_RULE_NOTE`: HYBRID, else FALLBACK; `draw_with_rule`), `add-entry`, `render`, `score`, `status`, `seal`.
- A preset file (presets/<tag>.json): `PRESET_SCHEMA` "board-preset-1", at least {"select": int, "settings":
  {"module/key": stored}}; extra fields (brd-now's "entry", "tag", "xml", "amp") are kept and ignored.
- Clips (`clip_paths`): clips/<tag>.npy (the render placed in the song), clips/<tag>-alone.npy (the same render, levelled,
  no backing), clips/<tag>.json (the record, written last). Mono 48 kHz float32, the Song's length.
- score.json: {"songs": {tag: {"j0": half B's J0 (held), "j0_by_half": {"A", "B"}, "cen_j0", "ln_vs_cen", "knobs"}}}.
- controls/<tag>.json: each built song's truth control (the true preset and Cen re-rendered, once).
- ceil/: brd-ceil's start references, searches and answers report (`learn/board_ceil.py`).

## key.json (U6 writes; its sha256 is sealed before publishing)
    {"schema": "board-key-1", "read": rid, "first": name, "second": name, "seed": 20262102, "letters": 2,
     "items": [{"card": int, "tag", "kind", "cls", "artist" (real), "letters": {"A": [name], "B": [name]},
                "repeat_of": card|None}]}
## reads.jsonl rows (`append_read`; `read_once_refusal` refuses a second read)
    {"time", "read": rid, "event": "page"|"read", "first", "second", "key_sha256", "page_sha256",
     "cards", "first_hearings", "answered", "code" (read only), "rows" (read only: `read_rows`' "all")}
## The read: `read_rows(cards, first, second)` over U6's cards
    cards: [{"tag", "kind", "cls", "artist" (real), "repeat": bool, "item": key item, "heard": ladder_ear.unblind
             (item, answer) (None: unanswered or can't judge, out of the share), "cant_judge": bool (the card's
             can't-judge mark: answered for the 85% rule), "j0": {name: J0} (built) | None,
             "j0_by_half": {"A": {...}, "B": {...}} (optional)}]
  `day1_outcome(cards, n_first)` -> {"code", "answered", "min_read", "rows", "report"}.

# T3: brd-model, its read and the board's real half (ledger `phase_board_model`; U0 of the brd-model plan fixes this)

The declaration is `model_declaration()`, held equal to the ledger by a test. Three units build on it in parallel,
sharing no file: U1 `learn/board_model.py` (brd-model's runner); U2 `learn/board_real.py` (`excerpts`, `moises-check`,
`final`), `learn/board_loudar.py` (new), `learn/board_build.py` (`stage-real`, `build-real`); U3 this file's render
branch for real songs and `learn/board_page.py` (`scope --real`, `page`, `read`, `outcome` for `model-1`). None edits a
file in `route_guard.PIN_FILES`, `scripts/model_preset.py` or `learn/product_path.py` (they are the entry), or the
ledger except by a seal commit.

## Names and keys
- `MODEL = "brd-model"`, `READ_MODEL = "model-1"`, `MODEL_PAIR = (brd-model, brd-now)`, 2 letters.
- Ledger (append-only, read from origin/board): `KEY_MODEL` phase_board_model (this declaration), amended by
  `KEY_MODEL_AMEND` phase_board_model_amendment (`model_amendment`: main d0f6f87b, 0.7.130, the input level's record
  and the hold state in the model data; `latest_model_declaration` is what the runner checks);
  `KEY_ENTRY_MODEL` phase_board_entry_brd-model (presets_sha256, entry.json's `sha256`, `plan_sha256`: model/plan.json);
  `KEY_REAL_EXCERPTS` phase_board_real_excerpts (excerpts.json's `sha256`, before the real scope page is built);
  `KEY_SEAL_V2` phase_board_seal_v2 (`board_json_sha256`, `manifest_sha256`: `seal_key_of(2)`); `KEY_READ_MODEL`
  phase_board_read_model-1 (key.json's `sha256`, before publishing); `KEY_READ_MODEL_OUT` (`code`, `read_sha256`).
- Carriers: `CARRIER_XLANCE` "loudar-xlance", `CARRIER_MOISES` "loudar-moises" (`REAL_CARRIERS`). A real song's
  `carrier` is None until built, else one of them, and equals its `seen_by.carrier_recipe` (`song_refusal`).
- Schemas: `MODEL_SCHEMAS`.

## U1: brd-model's runner (`learn/board_model.py`; `MODEL_RECIPE`)
    model/plan.json     written once by `plan` (zero runs; MODEL_SCHEMAS["model_plan"]):
        {"schema", "time", "commit": the run commit (40-hex), "main_commit": MODEL_MAIN_COMMIT, "plugin_version",
         "files": {path: sha256} (MODEL_FILES and every module they import, equal to main's),
         "model_data": {key: sha256} (keys `model_data_keys(pipeline_fix.SEEDS)`; files MODEL_DATA under
                       `pipeline_fix.out_dir()`, each seed's best net as `product_path._adopted` finds it, and since
                       `phase_board_model_amendment` the input level's record and the C3-cabS hold state, MODEL_HOLD),
         "songs": {tag: {"kind", "argv": [...], "cls", "cls_from": "class_answer" | "brd-now research run <id>",
                         "span", "song_sha256" (real), "spec_effects": [] (`spec_effects`; any one refuses)}}}
    model/<tag>/        one folder a song, one run: work/ (the stages' folder), model.xml (the preset), run.log,
        run.json (MODEL_SCHEMAS["model_run"]; written last): {"tag", "argv", "exit", "seconds", "started", "ended",
         "commit", "window": {"chosen_by", "start_s", "candidates"} (the script's window line; built: "given"),
         "model_data": {key: sha256} read at the run's start}
  argv (section 2): the main venv's python, scripts/model_preset.py, --song (entry_inputs' song), --cls (built:
  class_answer; real: brd-now's sealed research run's result.gain_class), --work, --out; built `MODEL_BUILT_WINDOW`;
  real `--part S E --part-from "the user"` (amendment 4, `MODEL_PART_FROM`); --version and the delay reader at their
  defaults (`MODEL_VERSION`, none). `collect`: each model.xml read as a whole preset (`preset_from`), refused on a
  missing song, a time effect on (`time_effects_on`), a second run folder or changed model data
  (`model_data_refusal` of plan.json against every run.json); then `write_entry(MODEL, ..., "all", True,
  with_pending(board))`; prints the three hashes for KEY_ENTRY_MODEL.

## U2: the real half (`EXCERPT_RULE`, `MOISES_RULE`, `CARRIER_RULE`; nothing of it sealed until version 2)
    real-v2/excerpts.json     written once by `excerpts` (MODEL_SCHEMAS["excerpts"]):
        {"schema", "time", "rule": EXCERPT_RULE, "songs": {tag: {"span", "windows": int, "steady": int,
         "active": int, "fallback": {"steady": bool, "active": bool}, "candidates": [{"id": "c1"|"c2",
         "excerpt": [s, s + 10], "rank", "exposure_db", "steady_low_db", "activity": {"A", "B"}}]}}}
    real-v2/<tag>/<cand>/ref.npy        the Song: the excerpt, mono 48 kHz, 10 s (the card's Song)
    real-v2/<tag>/<cand>/<recipe>/      recipe CARRIER_XLANCE (always) or CARRIER_MOISES (a passing Moises song):
        guitar_in.npy (the separated guitar with LEAD_IN_S before the excerpt: LOUDAR's input, CARRIER_SAMPLES),
        stem.npy (the separated guitar over the excerpt), backing.npy (ref less stem: the Song is backing plus stem),
        source.json ({file: sha256} of every file here and the song file's sha256), loudar.npy and loudar.json (the
        run: setting, checkpoint and its sha256, seeds `loudar_run.seeds(LOUDAR_SEED_SLOT, j)`, seconds), then
        `stage-real`'s carrier.npy (levelled by `song_bank.measure`, the DI form) and place.json.
    real place.json (MODEL_SCHEMAS["real_place"]): {"schema", "tag", "kind": "real", "candidate", "excerpt", "recipe",
        "guitar_lufs" (stem.npy's LUFS: a render is brought to it), "lead_in_s", "carrier": {"finite", "samples",
        "activity": {"A", "B"}, "placement_ms", "why": `carrier_refusal` (None passes)}, "loudar": {...},
        "moises": None | {"lag_ms", "gain_db", "corr"}, "mono_fold_loss_db", "files": {name: sha256}}
      A carrier that fails `carrier_refusal` drops its candidate (reported with its numbers); a song with no passing
      candidate is left off the scope page and reported; only a code error stops the run (amendment 7).
    moises.json               the orchestrator writes it from the user's files (private; MODEL_SCHEMAS["moises"]):
        {"schema", "songs": {tag: {"stem": {"path", "sha256"}, "backtrack": {"path", "sha256"}, "made_from": str}}}
      `moises-check` -> real-v2/moises-check.json (MODEL_SCHEMAS["moises_check"]): per song the numbers
      {"lag_ms", "gain_db", "corr"} and `moises_files_refusal` or `moises_numbers_refusal` (None passes; a miss uses
      X-LANCE and is reported, never silent).
    real-v2.json              `final --answers FILE` (board-real-1, the `add-songs` input): the kept songs' records with
        the final excerpt, `carrier` and `seen_by.carrier_recipe` set to the recipe, plus {"chosen": {tag:
        {"candidate", "recipe"}}, "left_out": {tag: why}}; a song takes its first Keep in rank order
        (`REAL_SCOPE_ANSWERS`).
    songs/<tag>/ (real, `build-real`, new files only): source.json (exists), ref.npy, stem.npy (`SONG_FILES["stem"]`),
        backing.npy, carrier.npy, place.json: the kept candidate's files for its recipe.
  `entry_inputs` still returns no carrier, stem or excerpt.

## U3: real renders, the real scope page, model-1's read
- `render`: a real song with songs/<tag>/carrier.npy is rendered (`render_preset` through the carrier, 2 renders),
  brought to place.json's `guitar_lufs`, added to backing.npy, both clips written and level-checked (`level_check`
  against ref.npy, and the guitar alone against stem.npy); its record holds no J0 and names the recipe. A real song
  with no carrier is still skipped, and said.
- `scope --real` and `scope-answers --real` (into scope-v2/): one card a candidate, the Song only, the title, part and
  guitar on the card, the six answers `REAL_SCOPE_ANSWERS`, `REAL_SCOPE_RULE`.
- `page --read model-1 --first brd-model --second brd-now`: refused unless `model_page_refusal(day one's code)` is None
  (day one's read.json holds BRD-heard) and the board is version 2, sealed.
- `read`: real cards carry `"recipe"` (the song's `seen_by.carrier_recipe`); `entry_outcome(cards, n_first, MODEL,
  NOW, BRDM_TABLE)` -> {"code", "then", "best", ..., "rows" (+ "real_by_recipe"), "report", "state", "page2",
  "d5_note"}; `outcome` prints the cell, the report, the page-2 trigger, the D5 note and `REAL_CONFOUNDS` beside the
  real rows. The reads log's row carries the code: `current_best` takes the BRDM cell's best (`coded_cell`).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import random
import re
import subprocess
import sys
import time

REPO = pathlib.Path(__file__).resolve().parents[1]
LEDGER_PATH = "docs/dev-test-ledger.json"
LEDGER_ID = "board"
PLAN = "docs/board-plan.md"
KEY = "phase_board"
KEY_DRAW = "phase_board_draw"
KEY_NOW = "phase_board_now"
KEY_CEIL = "phase_board_ceil"
KEY_SEAL = "phase_board_seal"
KEY_DAY1_KEY = "phase_board_day1_key"
KEY_DAY1_OUT = "phase_board_day1_outcome"
KEYS = (KEY, KEY_DRAW, KEY_NOW, KEY_CEIL, KEY_SEAL, KEY_DAY1_KEY, KEY_DAY1_OUT)
ENTRY_KEY_PREFIX = "phase_board_entry_"           # + an entry's name, for every entry after day one
READ_KEY_PREFIX = "phase_board_read_"             # + a read's id, for every read after day one
BOARD_BRANCH = "board"
BOARD_REF = "origin/" + BOARD_BRANCH

BOARD_SEED = 20262101                 # the draw and the tags
PAGE_SEED = 20262102                  # every page's letters and order
SIM_SEED = 20262103                   # the power simulation

NOW, CEIL = "brd-now", "brd-ceil"
ENTRY_RE = re.compile(r"^brd-[a-z0-9]+(?:-[a-z0-9]+)*$")
READ_RE = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
DAY1 = "day1"                          # day one's read id
DAY1_PAIR = (CEIL, NOW)                # first over second
DAY1_LETTERS = 2                       # amendment 1: the half-way preset is cut
REPEATS = 2                            # a page's repeats: one clean, one crunch; not counted
MIN_SHARE = 0.85                       # R1's `min_read`: first hearings answered for a page to be read
HEX12 = re.compile(r"^[0-9a-f]{12}$")
SHA = re.compile(r"^[0-9a-f]{64}$")
COMMIT = re.compile(r"^[0-9a-f]{40}$")

# --- the draw's rule (plan section 1) --------------------------------------------------------------------------------
SETS = ("goat", "bks", "panel")        # cap1 and n12 are captures: out
CLASSES = ("clean", "crunch")
AMPS = ("pr12", "sw50r", "ac20")       # `pipeline_review.AMPS`
KEPT = {"clean": 6, "crunch": 6}
SPARES = {"clean": 2, "crunch": 2}
AMP_KEPT = 4                           # the kept songs' true presets: 4, 4 and 4 by amp
GROUP_MAX = 2                          # the 12 kept: songs from one session or player (the declared spread)
GROUP_MAX_ALL = 3                      # all 16 drawn (kept and spares), and the final 12 after a seal promotes a spare
# The group rule is the orchestrator's technical call of 2026-11-29 (U1's inventory found the pool's capacity at exactly
# 12 under 2 a group, all 16 counted): the hybrid above; if it can't fill, at most 3 a group for kept and spares alike.
GROUP_RULE_NOTE = ("decided by the orchestrator, technical (2026-11-29): the 12 kept at most 2 songs from one session "
                   "or player, all 16 drawn at most 3; a seal promotes a Keep spare only if the final 12 meet every "
                   "limit with the group cap at 3; if the hybrid can't fill, at most 3 a group for kept and spares")
HYBRID = {"kept": GROUP_MAX, "all": GROUP_MAX_ALL}
FALLBACK = {"kept": GROUP_MAX_ALL, "all": GROUP_MAX_ALL}
ACTIVE = 0.8                           # both halves active at least this (`ear_vreal.activity`)
OUT_BANDS = ("Silent Waves", "Drowning")
SEALED_LISTS = ("ladder-ear sitting 2", "route-3 fresh draw", "V-real", "reserve", "NS")
TRIES = 20000
MIN_BUILT = 12                         # done test 1 (amendment 7): at least 12 self-built songs, open
SONG_SECONDS = 10.0
# The board's disk guard (decimal GB, `pretrain_set.free_gb`): the user, 2026-12-01, "30GB is probably too strict".
# Every board step reads this one (board, board_build, board_ceil, board_model, board_e0, board_real, board_screen,
# board_search_run and through it board_rebuild_run; board_loudar keeps an equal copy). trusted_data.DISK_GUARD_GB, a
# pinned file of route 3's, and the finished historical modules keep 31 GB (ledger phase_board_disk_guard_split).
DISK_GUARD_GB = 15.0

# --- kinds, files, carriers --------------------------------------------------------------------------------------------
KINDS = ("built", "real")
STATUSES = ("open", "spare", "dropped")
LIVE = ("open", "spare")
SCOPES = ("all", "built")
CARRIER_TRUE = "true-di"               # a self-built song's carrier: its true DI
CARRIER_XLANCE = "loudar-xlance"       # T3: a real song's carrier, LOUDAR on X-LANCE's stem of the excerpt
CARRIER_MOISES = "loudar-moises"       # T3: a real song's carrier, LOUDAR on the user's Moises lead-guitar stem
REAL_CARRIERS = (CARRIER_XLANCE, CARRIER_MOISES)
MULTI_LEAD = (("eagles", "hotel california"),)   # the user, 2026-11-29: two lead guitars, kept distinct, never merged
MERGED_GUITAR = re.compile(r"\b(and|both|all|plus|with)\b|[&+/,]", re.I)
SONG_FILES = {"song": "song.wav", "source": "source.json", "ref": "ref.npy", "backing": "backing.npy",
              "place": "place.json", "carrier": "carrier.npy", "stem": "stem.npy"}
TRUTH_FILES = {"preset": "preset.json", "preset_xml": "preset.xml", "di": "di.npy", "guitar": "guitar.npy"}
SEALED_PARTS = ("board.json", "draw.json", "songs", "truth")   # what manifest.sha256 covers
SCHEMAS = {"board": "board-1", "draw": "board-draw-1", "entry": "board-entry-1", "key": "board-key-1"}

DATA = pathlib.Path("~/ndsp-presets").expanduser()


# --- paths -------------------------------------------------------------------------------------------------------------

def board_root(data=None):
    """The board folder under the data root (~/ndsp-presets by default; pass the data root in a worktree)."""
    return pathlib.Path(data or DATA).expanduser() / "board"


def _r(root):
    return pathlib.Path(root) if root is not None else board_root()


def board_json(root=None):
    return _r(root) / "board.json"


def draw_json(root=None):
    return _r(root) / "draw.json"


def manifest_path(root=None, version=1):
    """A version's manifest: manifest.sha256 (version 1, day one's seal), manifest-v<N>.sha256 after."""
    return _r(root) / ("manifest.sha256" if int(version) == 1 else f"manifest-v{int(version)}.sha256")


def real_json(root=None):
    """real.json: the real songs' records and sources, outside the day-one seal (`pending_songs`)."""
    return _r(root) / "real.json"


def seal_key_of(version):
    """The ledger key a board version's seal is recorded under: phase_board_seal, then phase_board_seal_v<N>."""
    return KEY_SEAL if int(version) == 1 else f"{KEY_SEAL}_v{int(version)}"


def reads_log(root=None):
    return _r(root) / "reads.jsonl"


def song_dir(tag, root=None):
    return _r(root) / "songs" / tag


def truth_dir(tag, root=None):
    return _r(root) / "truth" / tag


def entry_dir(name, root=None):
    if not ENTRY_RE.match(name or ""):
        raise ValueError(f"{name!r} is not an entry name (brd-...)")
    return _r(root) / "entries" / name


def entry_json(name, root=None):
    return entry_dir(name, root) / "entry.json"


def preset_path(name, tag, root=None):
    return entry_dir(name, root) / "presets" / f"{tag}.json"


def clips_dir(name, root=None):
    return entry_dir(name, root) / "clips"


def score_json(name, root=None):
    return entry_dir(name, root) / "score.json"


def read_dir(rid, root=None):
    if not READ_RE.match(rid or ""):
        raise ValueError(f"{rid!r} is not a read id")
    return _r(root) / "reads" / rid


def key_path(rid, root=None):
    return read_dir(rid, root) / "key.json"


def page_dir(rid, root=None):
    return read_dir(rid, root) / "page"


def answers_path(rid, root=None):
    return read_dir(rid, root) / "answers.json"


def read_json(rid, root=None):
    return read_dir(rid, root) / "read.json"


# --- tags and hashes ---------------------------------------------------------------------------------------------------

def tag(key, seed=BOARD_SEED):
    """A song's public tag: the first 12 hex of sha256("seed|key") (pure)."""
    return hashlib.sha256(f"{seed}|{key}".encode()).hexdigest()[:12]


def real_key(artist, title, part, guitar=None):
    """A real song's tag key: one part on one guitar (two leads are two keys, never one)."""
    return "|".join((artist.strip(), title.strip(), part.strip(), (guitar or "").strip()))


def file_sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def presets_sha(presets):
    """{tag: preset file sha256} -> one sha256 over the sorted map (pure)."""
    return hashlib.sha256(canon(dict(sorted(presets.items()))).encode()).hexdigest()


# --- the manifest ------------------------------------------------------------------------------------------------------

def board_tags(root=None):
    """The tags of board.json's own songs (none when there is no board.json yet)."""
    bj = board_json(root)
    return {x["tag"] for x in json.loads(bj.read_text()).get("songs") or []} if bj.exists() else set()


def manifest(root=None, tags=None):
    """{relative path: sha256} (sorted) over SEALED_PARTS: board.json, draw.json, and the folders of the board's own
    songs only (songs/<tag>/, truth/<tag>/ for `tags`, default board.json's songs). A song not on the board yet (a real
    song pending in real.json, its source.json already written) is outside it, so adding songs later never breaks an
    earlier version's manifest."""
    r = _r(root)
    tags = board_tags(root) if tags is None else set(tags)
    out = {}
    for part in SEALED_PARTS:
        p = r / part
        if p.is_file():
            out[part] = file_sha(p)
        elif p.is_dir():
            for d in sorted(x for x in p.iterdir() if x.is_dir() and x.name in tags):
                for f in sorted(x for x in d.rglob("*") if x.is_file()):
                    out[f.relative_to(r).as_posix()] = file_sha(f)
    return dict(sorted(out.items()))


def manifest_text(m):
    """`shasum -a 256` lines (pure)."""
    return "".join(f"{sha}  {rel}\n" for rel, sha in sorted(m.items()))


def parse_manifest(text):
    out = {}
    for ln in text.splitlines():
        if ln.strip():
            sha, rel = ln.split("  ", 1)
            out[rel] = sha
    return out


def board_version(root=None):
    bj = board_json(root)
    return int(json.loads(bj.read_text()).get("version") or 1) if bj.exists() else 1


def write_manifest(root=None, version=None):
    """Write a version's manifest once (the seal step; version: board.json's); -> its sha256."""
    v = board_version(root) if version is None else int(version)
    p = manifest_path(root, v)
    if p.exists():
        raise SystemExit(f"{p} exists: a board version is sealed once; a new version adds songs through a new manifest")
    p.write_text(manifest_text(manifest(root)))
    return file_sha(p)


def manifest_problems(stored, now):
    """What differs between the stored manifest and the files now (pure). -> [why]."""
    out = []
    for rel in sorted(set(stored) | set(now)):
        if rel not in now:
            out.append(f"{rel}: missing")
        elif rel not in stored:
            out.append(f"{rel}: not in the manifest")
        elif stored[rel] != now[rel]:
            out.append(f"{rel}: sha256 {now[rel][:12]} is not the manifest's {stored[rel][:12]}")
    return out


def counts(board):
    """Live songs by kind and class, and the open self-built count (pure)."""
    out = {"built": 0, "real": 0, "open_built": 0, "spare": 0, "dropped": 0, "by_class": {c: 0 for c in CLASSES}}
    for s in board.get("songs") or []:
        if s.get("status") == "dropped":
            out["dropped"] += 1
            continue
        out[s["kind"]] += 1
        out["spare"] += s.get("status") == "spare"
        out["open_built"] += s["kind"] == "built" and s.get("status") == "open"
        out["by_class"][s["class"]] = out["by_class"].get(s["class"], 0) + 1
    return out


def verify(root=None):
    """board.json sealed and valid, at least MIN_BUILT open self-built songs, every file's hash its version's manifest's,
    and every earlier version's song files unchanged (songs are added, never changed: an earlier manifest's board.json
    line is the only one a later version may change). -> [why] (empty when it passes)."""
    out = []
    bj = board_json(root)
    if not bj.exists():
        return [f"{bj}: missing"]
    board = json.loads(bj.read_text())
    v = int(board.get("version") or 1)
    if not board.get("sealed"):
        out.append("board.json is not sealed")
    out += board_problems(board)
    n = counts(board)["open_built"]
    if n < MIN_BUILT:
        out.append(f"{n} open self-built songs, under {MIN_BUILT}")
    now = manifest(root)
    mp = manifest_path(root, v)
    if not mp.exists():
        out.append(f"{mp}: missing")
    else:
        out += manifest_problems(parse_manifest(mp.read_text()), now)
    for k in range(1, v):
        ep = manifest_path(root, k)
        if not ep.exists():
            out.append(f"{ep}: missing (version {k})")
            continue
        old = {rel: sha for rel, sha in parse_manifest(ep.read_text()).items() if rel != "board.json"}
        out += [f"version {k}: {w}" for w in manifest_problems(old, {rel: now[rel] for rel in old if rel in now})]
    return out


def pending_songs(board, root=None):
    """real.json's songs not on the board yet (day one seals the self-built songs only; real songs join at T3 as a
    version bump, `add_songs`). brd-now runs on them too: its real presets depend on the part span only."""
    p = real_json(root)
    if not p.exists():
        return []
    doc = json.loads(p.read_text())
    songs = doc.get("songs") if isinstance(doc, dict) else doc
    on = {s["tag"] for s in board.get("songs") or []}
    return [s for s in songs or [] if s.get("tag") not in on]


def with_pending(board, root=None):
    """(A view, never written.) The board with its pending real songs: the songs brd-now's runner covers."""
    return {**board, "songs": list(board.get("songs") or []) + pending_songs(board, root)}


def add_songs(board, songs):
    """(Pure.) The next board version: every song already on it unchanged, `songs` added open with `added_in` the new
    version, sealed again. Refuses an unsealed board, a tag already on it and an invalid result."""
    if not board.get("sealed"):
        raise SystemExit("songs are added to a sealed board only")
    v = int(board.get("version") or 1) + 1
    on = {s["tag"] for s in board["songs"]}
    twice = sorted(s["tag"] for s in songs if s["tag"] in on)
    if twice:
        raise SystemExit(f"already on the board (a song is never changed): {twice}")
    out = json.loads(json.dumps(board))
    out["version"] = v
    out["songs"] += [{**json.loads(json.dumps(s)), "added_in": v, "status": "open"} for s in songs]
    bad = board_problems(out)
    if bad:
        raise SystemExit("the new version is not valid: " + "; ".join(bad[:5]))
    return out


# --- the ledger's seals on origin/board ----------------------------------------------------------------------------------

def git(*a, text=True):
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=text)


def entry_of(text, ledger_id=LEDGER_ID):
    """The ledger text's `board` entry, or None (pure)."""
    try:
        doc = json.loads(text)
    except ValueError:
        return None
    return next((t for t in doc.get("tests", []) if t.get("test_id") == ledger_id), None)


def branch_entry(ref=BOARD_REF, fetch=True):
    """The `board` entry of the ledger on `ref` (origin/board after a fetch), or None."""
    if fetch:
        git("fetch", "-q", "origin", BOARD_BRANCH)
    r = git("show", f"{ref}:{LEDGER_PATH}")
    return entry_of(r.stdout) if r.returncode == 0 else None


def seal_refusal(entry, key, sha, field="sha256"):
    """(Pure.) Why a guarded step may not use a file whose sha256 is `sha`, or None: the branch's `board` entry must hold
    `key` as a dict whose `field` equals it."""
    rec = (entry or {}).get(key)
    if not isinstance(rec, dict) or not rec.get(field):
        return f"{BOARD_REF}'s {LEDGER_ID} entry has no {key} {field}: commit and push the seal first"
    if rec[field] != sha:
        return f"the file's sha256 {str(sha)[:12]} is not {key}'s {rec[field][:12]} on {BOARD_REF}"
    return None


def require_seal(key, path, field="sha256", entry=None):
    """Refuse (SystemExit) unless `path`'s sha256 is the seal's on origin/board. -> the branch entry."""
    e = branch_entry() if entry is None else entry
    why = seal_refusal(e, key, file_sha(path), field)
    if why:
        raise SystemExit(why)
    return e


def require_board_seal(root=None, entry=None):
    """Refuse (SystemExit) unless board.json's and its version's manifest's sha256 are origin/board's `phase_board_seal`
    (`seal_key_of(version)` after day one): `board_json_sha256` and `manifest_sha256`. Every step that reads the sealed
    songs (a read page, a sealed board's renders, the guitar-alone page) calls it. -> the branch entry."""
    v = board_version(root)
    mp = manifest_path(root, v)
    if not board_json(root).exists() or not mp.exists():
        raise SystemExit(f"the board is not sealed: {board_json(root).name} or {mp.name} is missing")
    e = branch_entry() if entry is None else entry
    require_seal(seal_key_of(v), board_json(root), "board_json_sha256", entry=e)
    require_seal(seal_key_of(v), mp, "manifest_sha256", entry=e)
    return e


# --- board.json --------------------------------------------------------------------------------------------------------

def _norm(s):
    return " ".join(str(s or "").lower().split())


def multi_lead(song):
    """Does this real song have more than one lead guitar (research's `leads`, or the user's list)? (pure)"""
    return int(song.get("leads") or 0) > 1 or (_norm(song.get("artist")), _norm(song.get("title"))) in MULTI_LEAD


def seen_by_refusal(seen, kind):
    """(Pure.) Why a song's seen_by record is incomplete, or None."""
    if not isinstance(seen, dict):
        return "no seen_by record"
    for k in ("models", "lender_session", "label_source", "carrier_recipe"):
        if k not in seen:
            return f"seen_by has no {k!r}"
    if not isinstance(seen["models"], list):
        return "seen_by's models is not a list"
    if kind == "built":
        for k in ("lender_session", "label_source"):
            if not (isinstance(seen[k], str) and seen[k].strip()):
                return f"a self-built song's seen_by needs its {k}"
        if seen["carrier_recipe"] != CARRIER_TRUE:
            return f"a self-built song's carrier recipe is {CARRIER_TRUE!r}"
    return None


def _span(x):
    return isinstance(x, (list, tuple)) and len(x) == 2 and all(isinstance(v, (int, float)) for v in x) and \
        0 <= x[0] < x[1]


def song_refusal(s):
    """(Pure.) Why one song record is not valid, or None."""
    if not isinstance(s, dict):
        return "a song is not a record"
    if not HEX12.match(str(s.get("tag") or "")):
        return f"tag {s.get('tag')!r} is not 12 hex"
    t = s["tag"]
    if s.get("kind") not in KINDS:
        return f"{t}: kind {s.get('kind')!r}"
    if s.get("class") not in CLASSES:
        return f"{t}: class {s.get('class')!r}"
    if s.get("status") not in STATUSES:
        return f"{t}: status {s.get('status')!r}"
    if not isinstance(s.get("added_in"), int) or s["added_in"] < 1:
        return f"{t}: added_in"
    if not _span(s.get("span")) or not _span(s.get("excerpt")):
        return f"{t}: span and excerpt are [start, end] in seconds"
    if abs(s["excerpt"][1] - s["excerpt"][0] - SONG_SECONDS) > 1e-6:
        return f"{t}: the excerpt is {SONG_SECONDS:g} s"
    why = seen_by_refusal(s.get("seen_by"), s["kind"])
    if why:
        return f"{t}: {why}"
    if s["kind"] == "built":
        if any(s.get(k) for k in ("title", "artist", "part", "guitar")):
            return f"{t}: a self-built song has no title, artist, part or guitar (its made-up title lives in brd-now's run)"
        if s.get("carrier") != CARRIER_TRUE:
            return f"{t}: a self-built song's carrier is {CARRIER_TRUE!r}"
        return None
    for k in ("title", "artist", "part"):
        if not (isinstance(s.get(k), str) and s[k].strip()):
            return f"{t}: a real song needs its {k}"
    if not isinstance(s.get("leads"), int) or s["leads"] < 1:
        return f"{t}: a real song records its lead guitars' count (leads >= 1)"
    g = s.get("guitar")
    if multi_lead(s) and not (isinstance(g, str) and g.strip()):
        return (f"{t}: {s['title']} has more than one lead guitar: name the player or lead this part is (`guitar`); "
                "each lead is its own part, never merged")
    if g is not None and (not isinstance(g, str) or not g.strip() or MERGED_GUITAR.search(g)):
        return f"{t}: guitar {g!r} must name one player or lead"
    c = s.get("carrier")
    if c is not None and c not in REAL_CARRIERS:
        return f"{t}: a real song's carrier is None (not built yet) or one of {REAL_CARRIERS}, not {c!r}"
    if c is not None and s["seen_by"]["carrier_recipe"] != c:
        return f"{t}: seen_by's carrier_recipe {s['seen_by']['carrier_recipe']!r} is not the carrier {c!r}"
    return None


def board_problems(board):
    """(Pure.) Everything wrong with a board.json document. -> [why] (empty when valid)."""
    if not isinstance(board, dict):
        return ["board.json is not a record"]
    out = []
    if board.get("schema") != SCHEMAS["board"]:
        out.append(f"schema {board.get('schema')!r} is not {SCHEMAS['board']!r}")
    if not isinstance(board.get("version"), int) or board["version"] < 1:
        out.append("version")
    if board.get("seeds") != {"draw": BOARD_SEED, "pages": PAGE_SEED, "sim": SIM_SEED}:
        out.append("seeds are not the declared ones")
    songs = board.get("songs")
    if not isinstance(songs, list) or not songs:
        return out + ["no songs"]
    seen, parts = set(), {}
    for s in songs:
        why = song_refusal(s)
        if why:
            out.append(why)
            continue
        if s["tag"] in seen:
            out.append(f"{s['tag']}: tag twice")
        seen.add(s["tag"])
        if isinstance(board.get("version"), int) and s["added_in"] > board["version"]:
            out.append(f"{s['tag']}: added in a later version than the board's")
        if s["kind"] == "real":
            k = (_norm(s["artist"]), _norm(s["title"]), _norm(s["part"]), _norm(s.get("guitar")))
            if k in parts:
                out.append(f"{s['tag']}: {s['title']} holds the same part and guitar as {parts[k]}")
            parts[k] = s["tag"]
    return out


def song_of(board, t):
    s = next((x for x in board.get("songs") or [] if x.get("tag") == t), None)
    if s is None:
        raise SystemExit(f"{t}: not a board song")
    return s


def live_tags(board, scope="all"):
    """The live songs' tags in an entry's scope (pure)."""
    return sorted(s["tag"] for s in board.get("songs") or [] if s.get("status") in LIVE and
                  (scope == "all" or s["kind"] == scope))


def entry_inputs(board, t, root=None):
    """Everything an entry may see of one song: the song file, its part span and, for a real song, the title, artist,
    part and guitar; for a self-built song the class line a user would give. Never truth/, never a carrier."""
    s = song_of(board, t)
    if s["status"] == "dropped":
        raise SystemExit(f"{t}: dropped from the board")
    d = song_dir(t, root)
    if s["kind"] == "built":
        return {"tag": t, "kind": "built", "song": str(d / SONG_FILES["song"]), "span": list(s["span"]),
                "class_answer": s["class"]}
    src = json.loads((d / SONG_FILES["source"]).read_text())
    return {"tag": t, "kind": "real", "song": src["path"], "sha256": src["sha256"], "span": list(s["span"]),
            "title": s["title"], "artist": s["artist"], "part": s["part"], "guitar": s.get("guitar")}


# --- entries -----------------------------------------------------------------------------------------------------------

# How a card's guitar reaches its level (the flow audit's J-5). The loudness meter leaves out what is under -70 LUFS, so
# one gain from the reading of a nearly silent render ends too quiet. CARD_AGAIN measures a second time at the level the
# card plays at, where that gate no longer matters. New entries name it; one that names none was made with one reading,
# and its clips rebuild as they were.
CARD_ONCE, CARD_AGAIN = "once", "again"
CARD_LEVELS = (CARD_ONCE, CARD_AGAIN)


def card_level_of(entry):
    """(Pure.) The card level an entry.json names (None or no field: a sealed entry, CARD_ONCE)."""
    v = (entry or {}).get("card_level", CARD_ONCE)
    if v not in CARD_LEVELS:
        raise SystemExit(f"{v!r} is not a card level ({', '.join(CARD_LEVELS)})")
    return v


def stored_card_level(name, root=None):
    """`card_level_of` the stored entry of that name."""
    p = entry_json(name, root)
    return card_level_of(json.loads(p.read_text()) if p.exists() else None)


def entry_refusal(entry, board, existing=()):
    """(Pure.) Why an entry may not be added, or None: its schema, a free brd- name (never overwritten: a rerun is a new
    name), a 40-hex commit, a preset hash for every live song in its scope and none outside the board or its scope,
    and its presets_sha256. brd-ceil's scope is the self-built songs and it is never a product candidate."""
    if not isinstance(entry, dict) or entry.get("schema") != SCHEMAS["entry"]:
        return f"entry.json's schema is not {SCHEMAS['entry']!r}"
    name = entry.get("name") or ""
    if not ENTRY_RE.match(name):
        return f"{name!r} is not an entry name (brd-...)"
    if name in set(existing):
        return f"{name} is on the board already: an entry is never overwritten; a rerun is a new entry with a new name"
    if not COMMIT.match(str(entry.get("commit") or "")):
        return f"{name}: commit is not a 40-hex sha"
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", str(entry.get("date") or "")):
        return f"{name}: date"
    if not (isinstance(entry.get("about"), str) and entry["about"].strip()):
        return f"{name}: about"
    scope = entry.get("scope")
    if scope not in SCOPES:
        return f"{name}: scope {scope!r}"
    if not isinstance(entry.get("product_candidate"), bool):
        return f"{name}: product_candidate"
    if name == CEIL and (scope != "built" or entry["product_candidate"]):
        return f"{CEIL} is the ceiling: self-built songs only, never a product candidate"
    pre = entry.get("presets")
    if not isinstance(pre, dict) or not all(SHA.match(str(v)) for v in pre.values()):
        return f"{name}: presets is {{tag: sha256}}"
    tags = {s["tag"]: s for s in board.get("songs") or []}
    want = set(live_tags(board, scope))
    if want - set(pre):
        return f"{name}: no preset for {sorted(want - set(pre))}"
    extra = [t for t in pre if t not in tags or (scope == "built" and tags[t]["kind"] != "built")]
    if extra:
        return f"{name}: presets for songs outside the board or its scope: {sorted(extra)}"
    if entry.get("presets_sha256") != presets_sha(pre):
        return f"{name}: presets_sha256 is not presets_sha(presets)"
    if entry.get("card_level", CARD_ONCE) not in CARD_LEVELS:
        return f"{name}: card level {entry['card_level']!r}"
    return None


def carrier_flags(entry, board):
    """(Pure.) The songs whose stored carrier the entry rebuilds the same way (amendment 5): an entry that rebuilds a DI
    like the carrier shares its errors and is favoured there; those songs are flagged on its reads."""
    r = (entry or {}).get("rebuilds_di")
    if not r:
        return []
    return sorted(s["tag"] for s in board.get("songs") or [] if (s.get("seen_by") or {}).get("carrier_recipe") == r)


# --- the draw (zero renders, no judge value) ----------------------------------------------------------------------------

class DrawShort(SystemExit):
    """The pool can't fill the declared draw; the message prints the shortfall. The draw never relaxes a filter."""


def unit_out(u, lend):
    """(Pure.) Why a pool unit can't be a self-built song, or None (the reasons are counted by name)."""
    if u.get("set") not in SETS:
        return "not GOAT, BKS or the panel"
    if u.get("cls") not in CLASSES:
        return "not clean or crunch"
    if u.get("band") in OUT_BANDS:
        return "Silent Waves or Drowning"
    if u["cls"] == "crunch" and not u.get("mild"):
        return "crunch over its set's median drive"
    act = u.get("activity") or {}
    if min(act.get("A", 0.0), act.get("B", 0.0)) < ACTIVE:
        return f"a half under {ACTIVE} active"
    if u.get("scope") not in (None, "keep"):
        return "not Keep on a scope page"
    for name in u.get("sealed") or ():
        return f"sealed: {name}"
    if not lend:
        return "no stored lender"
    if lend.get("vocals") is not False:
        return "lender has drawn vocals (or unknown)"
    if lend.get("metal") is not False:
        return "lender is a catalogue-metal band (or unknown)"
    return None


def label_fits(lb, u):
    """(Pure.) A true preset for unit u: a stored label of u's class, from another DI file and another band or player."""
    return lb["cls"] == u["cls"] and lb["cluster"] != u["cluster"] and lb["who"] != u["who"] and lb["unit"] != u["unit"]


def draw_pool(pool, labels, lends):
    """(Pure.) The eligible units with their fitting labels, and the left-out counts. -> (units, left, sealed)."""
    for u in pool:
        if not isinstance(u.get("models"), list):
            raise SystemExit(f"pool unit {u.get('unit')!r} carries no seen_by models list: the inventory computes it")
        for n in u.get("sealed") or ():
            if n not in SEALED_LISTS:
                raise SystemExit(f"pool unit {u.get('unit')!r}: {n!r} is not one of {SEALED_LISTS}")
    labs = [lb for lb in labels if lb.get("band") not in OUT_BANDS and lb.get("cls") in CLASSES and lb.get("amp") in AMPS]
    units, left, sealed = [], {}, {n: 0 for n in SEALED_LISTS}
    for u in pool:
        for n in u.get("sealed") or ():
            sealed[n] += 1
        lend = lends.get(u.get("unit"))
        why = unit_out(u, lend)
        if why is None:
            fit = [lb for lb in labs if label_fits(lb, u)]
            if not fit:
                why = "no true preset of its class from another DI file and band or player"
        if why:
            left[why] = left.get(why, 0) + 1
            continue
        units.append({**u, "lender": lend, "fit": fit})
    return units, left, sealed


def _need(cls):
    return KEPT[cls] + SPARES[cls]


def _shortfall(units, left, labels):
    lines = [f"left out: {left}"]
    for c in CLASSES:
        mine = [u for u in units if u["cls"] == c]
        amps = {a: len({(lb["unit"], lb["amp"]) for u in mine for lb in u["fit"] if lb["amp"] == a}) for a in AMPS}
        lines.append(f"{c}: {len(mine)} eligible units for {_need(c)} songs ({KEPT[c]} kept, {SPARES[c]} spares); "
                     f"{len({u['cluster'] for u in mine})} DI files, {len({u['group'] for u in mine})} sessions or "
                     f"players, {len({u['lender']['section'] for u in mine})} lender sections; labels by amp {amps}")
    return "; ".join(lines)


def _over(songs, field, lim, who):
    c = {}
    for s in songs:
        c[s[field]] = c.get(s[field], 0) + 1
    bad = [k for k, v in c.items() if v > lim]
    return f"{field} {bad[0]!r} holds {c[bad[0]]} songs{who} (at most {lim})" if bad else None


def kept_refusal(kept, group_max=GROUP_MAX, amps_free=False):
    """(Pure.) Why a set of kept songs breaks the kept limits, or None: 6/6 by class, amps 4/4/4, at most `group_max` a
    session or player. The seal reads it on the final 12 with group_max GROUP_MAX_ALL. `amps_free` leaves the amp split
    out (the seal's `--promote` only: the orchestrator's call of 2026-11-30)."""
    for c in CLASSES:
        if sum(s["cls"] == c for s in kept) != KEPT[c]:
            return f"kept {c}: not {KEPT[c]}"
    amps = {a: sum(s["amp"] == a for s in kept) for a in AMPS}
    if not amps_free and sorted(amps.values()) != [AMP_KEPT] * len(AMPS):
        return f"kept amps {amps}, not {AMP_KEPT} each"
    return _over(kept, "group", group_max, " among the kept")


def draw_refusal(songs, limits=None):
    """(Pure.) Why a drawn set breaks the declared limits, or None: 6/6 kept and 2/2 spares by class; kept amps 4/4/4;
    one song a DI file; the group rule (`limits`, HYBRID by default: at most 2 a session or player among the kept, 3
    among all drawn; FALLBACK: 3 and 3); no lender section twice; no label twice; every label of its song's class, from
    another DI file and band or player."""
    lim = limits or HYBRID
    kept = [s for s in songs if s["role"] == "kept"]
    spare = [s for s in songs if s["role"] == "spare"]
    why = kept_refusal(kept, lim["kept"])
    if why:
        return why
    for c in CLASSES:
        if sum(s["cls"] == c for s in spare) != SPARES[c]:
            return f"spare {c}: not {SPARES[c]}"
    why = _over(songs, "cluster", 1, "") or _over(songs, "group", lim["all"], " among all drawn")
    if why:
        return why
    secs = [s["lender"]["section"] for s in songs]
    if len(set(secs)) != len(secs):
        return "a lender section twice"
    labs = [(s["label"]["unit"], s["label"]["amp"]) for s in songs]
    if len(set(labs)) != len(labs):
        return "a label twice"
    for s in songs:
        lb = s["label"]
        if lb["cluster"] == s["cluster"] or lb["who"] == s["who"] or lb["unit"] == s["unit"] or lb["amp"] != s["amp"]:
            return f"{s['tag']}: its true preset is from its own DI file, band or player"
    return None


def _attempt(rng, units, limits=None):
    lim = limits or HYBRID
    order = list(units)
    rng.shuffle(order)
    songs, clusters, groups, gkept, sections, lsess, labs = [], set(), {}, {}, set(), {}, set()
    amps = {a: 0 for a in AMPS}
    for role, need in (("kept", KEPT), ("spare", SPARES)):
        spare_amps = {(c, a): 0 for c in CLASSES for a in AMPS}
        # the classes' order within a phase is drawn per attempt: a fixed clean-first order can spend, on the clean
        # spares, the only groups the crunch spares could come from (a search choice; no limit changes)
        for c in rng.sample(CLASSES, len(CLASSES)):
            for _ in range(need[c]):
                cands = [u for u in order if u["cls"] == c and u["cluster"] not in clusters and
                         groups.get(u["group"], 0) < lim["all"] and
                         (role == "spare" or gkept.get(u["group"], 0) < lim["kept"]) and
                         u["lender"]["section"] not in sections]
                cands.sort(key=lambda u: lsess.get(u["lender"]["session"], 0))     # stable: the most even spread first
                pick = None
                for u in cands:
                    fit = [lb for lb in u["fit"] if (lb["unit"], lb["amp"]) not in labs and
                           (role == "spare" or amps[lb["amp"]] < AMP_KEPT)]
                    if not fit:
                        continue
                    rng.shuffle(fit)
                    fit.sort(key=lambda lb: amps[lb["amp"]] if role == "kept" else spare_amps[(c, lb["amp"])])
                    pick = (u, fit[0])
                    break
                if pick is None:
                    return None
                u, lb = pick
                clusters.add(u["cluster"])
                groups[u["group"]] = groups.get(u["group"], 0) + 1
                sections.add(u["lender"]["section"])
                lsess[u["lender"]["session"]] = lsess.get(u["lender"]["session"], 0) + 1
                labs.add((lb["unit"], lb["amp"]))
                if role == "kept":
                    amps[lb["amp"]] += 1
                    gkept[u["group"]] = gkept.get(u["group"], 0) + 1
                else:
                    spare_amps[(c, lb["amp"])] += 1
                ld = u["lender"]
                songs.append({
                    "tag": tag(u["unit"]), "role": role, "unit": u["unit"], "set": u["set"], "cls": c,
                    "cluster": u["cluster"], "group": u["group"], "who": u["who"], "amp": lb["amp"],
                    "label": {k: lb[k] for k in ("unit", "amp", "source", "key", "sha", "cluster", "who")},
                    "lender": {k: ld.get(k) for k in ("example", "section", "session", "band")},
                    "seen_by": {"models": list(u["models"]), "lender_session": ld["session"],
                                "label_source": f"{lb['source']} label {lb['key']}", "carrier_recipe": CARRIER_TRUE}})
    return songs


def board_draw(pool, labels, lends, seed=BOARD_SEED, tries=TRIES, limits=None):
    """(Pure.) The self-built draw: 12 kept and 4 spares meeting every filter and limit of the plan's section 1 under the
    group rule `limits` (HYBRID by default), from a seeded order; the lender sessions spread as evenly as the pool
    allows (each pick takes the least-used session first). Refuses (`DrawShort`, the shortfall printed) when the pool
    can't fill it; never relaxes a filter (`draw_with_rule` alone falls back to FALLBACK, the orchestrator's call)."""
    lim = limits or HYBRID
    units, left, sealed = draw_pool(pool, labels, lends)
    for c in CLASSES:
        if sum(u["cls"] == c for u in units) < _need(c):
            raise DrawShort(f"the board's draw is short: {_shortfall(units, left, labels)}")
    rng = random.Random(seed)
    for t in range(1, tries + 1):
        songs = _attempt(rng, units, lim)
        if songs is not None and draw_refusal(songs, lim) is None:
            spread = {"lender_sessions": {}, "amps": {}, "groups": {}, "classes": {}}
            for s in songs:
                for k, v in (("lender_sessions", s["lender"]["session"]), ("amps", s["amp"]), ("groups", s["group"]),
                             ("classes", s["cls"])):
                    spread[k][v] = spread[k].get(v, 0) + 1
            return {"schema": SCHEMAS["draw"], "seed": seed, "attempts": t,
                    "limits": {"group_kept": lim["kept"], "group_all": lim["all"],
                               "rule": "hybrid" if lim == HYBRID else "fallback" if lim == FALLBACK else "custom"},
                    "pool": {"units": len(pool), "eligible": len(units),
                             "by_class": {c: sum(u["cls"] == c for u in units) for c in CLASSES}},
                    "left_out": dict(sorted(left.items())), "sealed_overlap": sealed, "songs": songs,
                    "spread": {k: dict(sorted(v.items())) for k, v in spread.items()}}
    raise DrawShort(f"the board's draw is short: no draw met the limits in {tries} attempts; "
                    f"{_shortfall(units, left, labels)}")


def limits_of(draw):
    """A draw.json body's group rule as `draw_refusal`'s limits (a draw written before `limits` existed: HYBRID)."""
    lim = draw.get("limits")
    return {"kept": lim["group_kept"], "all": lim["group_all"]} if lim else dict(HYBRID)


def draw_with_rule(pool, labels, lends, seed=BOARD_SEED, tries=TRIES):
    """(Pure.) The orchestrator's group rule (`GROUP_RULE_NOTE`): the hybrid first; only if it can't fill, the fallback
    (at most 3 a group for kept and spares). -> the draw body, its `limits` naming the rule used and `notes` holding
    the decision and, on a fallback, the hybrid's shortfall. Every other filter and limit is unchanged."""
    try:
        d = board_draw(pool, labels, lends, seed, tries, HYBRID)
        d["notes"] = {"group_rule": GROUP_RULE_NOTE}
    except DrawShort as e:
        d = board_draw(pool, labels, lends, seed, tries, FALLBACK)
        d["notes"] = {"group_rule": GROUP_RULE_NOTE, "fallback": f"the hybrid could not fill: {e}"}
    return d


# --- the read (zero renders) ---------------------------------------------------------------------------------------------

HEARD_ABOVE, HEARD_BELOW, NOT_KNOWN = "heard above", "heard below", "not known by ear"   # `ladder_ear.reading`
READINGS = (HEARD_ABOVE, HEARD_BELOW, NOT_KNOWN)


def min_read(n_first):
    """First hearings answered for a page to be read: R1's rule (`r1_ear.min_read`: 12 of 14, else at least 85%)."""
    from learn import r1_ear

    return r1_ear.min_read(n_first)


SCORE_FIELDS = ("j0_mean", "j0_lo90", "j0_hi90", "j0_first_closer", "j0_agrees_untied")


def _row(cards, a, b, cluster):
    """One pair's row (`ladder_ear.pair_row`) with `cluster` as the cluster; the score's fields only when every card
    carries J0 (self-built), else None."""
    from learn import ladder_ear as LE

    if not cards:
        return None
    scored = all(c.get("j0") for c in cards)
    cs = [{"id": c["tag"], "cluster": c[cluster], "heard": c["heard"], "item": c["item"],
           "j0": c["j0"] if scored else {a: 1.0, b: 1.0}} for c in cards]
    r = LE.pair_row(cs, a, b)
    if not scored:
        r.update({k: None for k in SCORE_FIELDS})
    else:
        r["gap_agreement"] = gap_agreement(cs, a, b)
    r["clustered_by"] = "song" if cluster == "tag" else cluster
    return r


def gap_agreement(cards, a, b, bins=None):
    """(Pure.) How often the ear and the score agree on untied cards, split by |ln(J0_a / J0_b)| (under 0.05, 0.05 to
    0.15, 0.15 and over: `ladder_ear.GAP_BINS`)."""
    from learn import ladder_ear as LE

    lo, hi = bins or LE.GAP_BINS
    out = {}
    for c in cards:
        if LE.same_letter(c["item"], a, b):
            continue
        g = abs(math.log(c["j0"][a] / c["j0"][b]))
        name = f"under {lo:g}" if g < lo else f"{lo:g} to {hi:g}" if g < hi else f"{hi:g} and over"
        row = out.setdefault(name, {"cards": 0, "untied": 0, "agree": 0})
        p = LE.pref(c["heard"], a, b)
        row["cards"] += 1
        if p != 0.5:
            row["untied"] += 1
            row["agree"] += int((c["j0"][a] < c["j0"][b]) == (p == 1.0))
    for row in out.values():
        row["agreement"] = row["agree"] / row["untied"] if row["untied"] else None
    return out


def read_rows(cards, first, second):
    """(Pure apart from the interval helpers.) The read's rows for "first over second", first hearings only, one song
    one vote (songs are the clusters): "all" (deciding), and beside it "built", "real", "clean", "crunch",
    "real_by_artist" (artists as the clusters) and, where cards carry `j0_by_half`, "half_A" and "half_B" (the score
    per half; the ear the same). Unanswered or can't-judge cards (heard None) are left out."""
    use = [c for c in cards if not c.get("repeat") and c.get("heard")]
    rows = {"all": _row(use, first, second, "tag")}
    for k in KINDS:
        rows[k] = _row([c for c in use if c["kind"] == k], first, second, "tag")
    for c in CLASSES:
        rows[c] = _row([x for x in use if x["cls"] == c], first, second, "tag")
    rows["real_by_artist"] = _row([c for c in use if c["kind"] == "real"], first, second, "artist")
    halves = sorted({h for c in use for h in (c.get("j0_by_half") or {})})
    for h in halves:
        rows[f"half_{h}"] = _row([{**c, "j0": c["j0_by_half"][h]} for c in use if h in (c.get("j0_by_half") or {})],
                                 first, second, "tag")
    return rows


# --- day one's coded outcome ----------------------------------------------------------------------------------------------

# Every reachable (page read?, reading) pair hits exactly one cell; brd-now stays the current best in every cell
# (brd-ceil is a ceiling, never a product candidate). Cells match on their `match` keys.
BRD_TABLE = (
    {"code": "BRD-void", "match": {"read": False},
     "when": "the page has under 85% of its first hearings answered",
     "then": "the page is not read; finish it", "best": NOW},
    {"code": "BRD-inverted", "match": {"read": True, "reading": HEARD_BELOW},
     "when": "brd-ceil heard below brd-now",
     "then": "stop; audit the clips and the score. Nothing proceeds", "best": NOW},
    {"code": "BRD-not-heard", "match": {"read": True, "reading": NOT_KNOWN},
     "when": "brd-ceil over brd-now not known by ear",
     "then": ("report the share, its 90% interval and the simulated power at the interval's upper end; then build the "
              "guitar-alone page (zero renders); to the user with the options: a fresh draw for more songs, or a "
              "change of material. Never 'failed'"), "best": NOW},
    {"code": "BRD-heard", "match": {"read": True, "reading": HEARD_ABOVE},
     "when": "brd-ceil heard above brd-now",
     "then": "T3 (brd-model) and T4 (brd-search) run against brd-now", "best": NOW},
)


def reachable():
    """Every reachable (read, reading) pair: a page not read still carries some reading of its answers."""
    return [{"read": r, "reading": x} for r in (False, True) for x in READINGS]


def matches(state, match):
    """(Pure.) Does a state hit a cell's `match`? A match is a dict of keys, each value one value or a tuple of the
    values it takes (any of them), or a tuple of such dicts (alternatives: any of them). Day one's cells are plain
    dicts of single values, so their meaning is unchanged."""
    if isinstance(match, (list, tuple)):
        return any(matches(state, m) for m in match)
    return all((state.get(k) in v) if isinstance(v, (list, tuple)) else state.get(k) == v for k, v in match.items())


def cells_of(state, table=BRD_TABLE):
    return [c["code"] for c in table if matches(state, c["match"])]


def table_problems(table=BRD_TABLE, bests=(NOW,), states=None):
    """(Pure.) The guard: every reachable state hits exactly one cell, every cell is reachable, the codes are unique, and
    every cell's current best is one of `bests`. The default is day one's: (page read?, reading) pairs, brd-now the
    current best in every cell. T3 passes `MODEL_BESTS` and `model_states()`. -> [why]."""
    out = []
    codes = [c["code"] for c in table]
    if len(set(codes)) != len(codes):
        out.append("a code twice")
    hit = set()
    for s in (reachable() if states is None else states):
        got = cells_of(s, table)
        if len(got) != 1:
            out.append(f"{s} hits {got or 'no cell'}")
        hit.update(got)
    out += [f"{c} is never reached" for c in codes if c not in hit]
    out += [f"{c['code']}: the current best is {c.get('best')!r}, not {' or '.join(bests)}" for c in table
            if c.get("best") not in bests]
    return out


def brd_code(read, reading, table=BRD_TABLE):
    """The one cell a (read, reading) pair hits (the guard proves there is exactly one)."""
    got = cells_of({"read": bool(read), "reading": reading}, table)
    if len(got) != 1:
        raise SystemExit(f"BRD_TABLE: ({read}, {reading}) hits {got}")
    return got[0]


def answered(cards):
    """First hearings answered: ranked, or marked "Can't judge this one" (`cant_judge`). A can't-judge mark is a
    finished answer for the 85% rule (the review's binding fix 2, the orchestrator's call 2026-11-29); it never enters
    the share (its `heard` is None)."""
    return sum(1 for c in cards if not c.get("repeat") and (c.get("heard") or c.get("cant_judge")))


def cant_judge(cards):
    """First hearings marked can't-judge (out of the share, counted as answered)."""
    return sum(1 for c in cards if not c.get("repeat") and not c.get("heard") and c.get("cant_judge"))


def unanswered(cards):
    """First hearings with no answer at all: the only ones BRD-void's "finish it" asks for."""
    return sum(1 for c in cards if not c.get("repeat") and not c.get("heard") and not c.get("cant_judge"))


def day1_outcome(cards, n_first, sim_draws=200000):
    """(Pure apart from the power simulation, numpy, which runs only for BRD-not-heard.) Day one's read of brd-ceil over
    brd-now: the rows, the page's answered count against `min_read`, the code and its report."""
    a, b = DAY1_PAIR
    got, need = answered(cards), min_read(n_first)
    rows = read_rows(cards, a, b)
    row = rows["all"]
    reading = row["reading"] if row else NOT_KNOWN
    code = brd_code(got >= need, reading)
    report = {"share": (row or {}).get("share"), "lo90": (row or {}).get("lo90"), "hi90": (row or {}).get("hi90"),
              "closeness_gap": (row or {}).get("closeness_gap"), "j0_mean": (row or {}).get("j0_mean")}
    if code == "BRD-not-heard":
        report.update(not_heard_power(row, draws=sim_draws))
    cell = next(c for c in BRD_TABLE if c["code"] == code)
    return {"code": code, "then": cell["then"], "best": cell["best"], "answered": got, "min_read": need,
            "first_hearings": n_first, "cant_judge": cant_judge(cards), "unanswered": unanswered(cards), "rows": rows,
            "report": report}


# --- the power table (plan section 1; ported from the planner's board-power.py) ------------------------------------------

POWER_N = (12, 16, 20, 24)
POWER_DRAWS = 200000
# (true share, tie rate, songs) -> the share of draws read "heard above", as section 1's table prints them
POWER_FIGURES = {
    (0.90, 0.0, 12): 0.97, (0.90, 0.2, 12): 1.00, (0.90, 0.0, 20): 1.00, (0.90, 0.2, 20): 1.00,
    (0.90, 0.0, 24): 1.00, (0.90, 0.2, 24): 1.00,
    (0.80, 0.0, 12): 0.79, (0.80, 0.2, 12): 0.85, (0.80, 0.0, 20): 0.91, (0.80, 0.2, 20): 0.96,
    (0.80, 0.0, 24): 0.91, (0.80, 0.2, 24): 0.98, (0.80, 0.0, 16): 0.80, (0.80, 0.2, 16): 0.92,
    (0.75, 0.0, 12): 0.65, (0.75, 0.2, 12): 0.69, (0.75, 0.0, 20): 0.79, (0.75, 0.2, 20): 0.85,
    (0.75, 0.0, 24): 0.77, (0.75, 0.2, 24): 0.91,
    (0.50, 0.0, 12): 0.07, (0.50, 0.5, 12): 0.05, (0.50, 0.0, 20): 0.06, (0.50, 0.5, 20): 0.05,
    (0.50, 0.0, 24): 0.03, (0.50, 0.5, 24): 0.05,
}
POWER_TOL = 0.02


def power(n, share, tie=0.0, draws=POWER_DRAWS, seed=SIM_SEED):
    """The share of `draws` simulated reads of n songs, each preferring the first with chance `share` (a tie, counting
    half, at rate `tie`), read "heard above" by the declared rule: the 90% t interval wholly above 0.5
    (`ladder_ear.sim_prefs`, `sim_read`; one song one cluster, so the jackknife t is the plain t). numpy."""
    import numpy as np

    from learn import ladder_ear as LE

    x = LE.sim_prefs(np.random.default_rng(seed), draws, n, share, tie)
    return float(LE.sim_read(x)["above"].mean())


def power_table(draws=POWER_DRAWS, seed=SIM_SEED, keys=None):
    """{(share, tie, n): power} over POWER_FIGURES' cells (or `keys`)."""
    return {k: power(k[2], k[0], k[1], draws, seed) for k in (keys or POWER_FIGURES)}


def not_heard_power(row, draws=POWER_DRAWS, seed=SIM_SEED):
    """BRD-not-heard's report (amendment 4): the simulated power at the interval's upper end, on the read's own song
    count and tie rate. The share is capped where the tie rate leaves room (1 - tie / 2)."""
    n = (row or {}).get("cards") or 0
    hi = (row or {}).get("hi90")
    if n < 3 or hi is None:
        return {"power_at_hi90": None, "power_n": n, "power_tie": None}
    tie = row["ties"] / n
    share = min(max(hi, 0.5), 1.0 - tie / 2)
    return {"power_at_hi90": power(n, share, tie, draws, seed), "power_n": n, "power_tie": tie, "power_share": share}


# --- T3: brd-model, its read and the board's real half (phase_board_model) ------------------------------------------------
#
# U0 of the brd-model plan: names, the entry's recipe, BRDM_TABLE and its guard, the general read outcome, the D5 note,
# the page-2 trigger, and the real half's rules (excerpts, Moises, carriers) as constants. Nothing here runs, renders or
# separates. The ledger's `phase_board_model` holds `model_declaration()` (a test holds them equal).

MODEL = "brd-model"                    # T3: the existing settings model as it is, one preset a song
READ_MODEL = "model-1"                 # its first read: brd-model over brd-now
MODEL_PAIR = (MODEL, NOW)              # first over second
MODEL_LETTERS = 2
MODEL_BESTS = (MODEL, NOW)             # every BRDM cell's "current best after" is one of these
MODEL_BOARD_VERSION = 2                # the read plays board version 2: the 12 open built songs and the kept real songs
KEY_MODEL = "phase_board_model"                      # this declaration
KEY_ENTRY_MODEL = ENTRY_KEY_PREFIX + MODEL           # presets_sha256, entry.json's and plan.json's sha256
KEY_REAL_EXCERPTS = "phase_board_real_excerpts"      # excerpts.json's sha256, before the real scope page is built
KEY_SEAL_V2 = seal_key_of(MODEL_BOARD_VERSION)       # board_json_sha256 and manifest_sha256 of version 2
KEY_READ_MODEL = READ_KEY_PREFIX + READ_MODEL        # model-1's key.json sha256, before publishing
KEY_READ_MODEL_OUT = KEY_READ_MODEL + "_outcome"     # the BRDM code and read.json's sha256
MODEL_KEYS = (KEY_MODEL, KEY_ENTRY_MODEL, KEY_REAL_EXCERPTS, KEY_SEAL_V2, KEY_READ_MODEL, KEY_READ_MODEL_OUT)
NO_REAL = "no real songs"              # the real row's state when no real card at all is on the page
MODEL_SCHEMAS = {"model_plan": "board-model-plan-1", "model_run": "board-model-run-1", "excerpts": "board-excerpts-1",
                 "moises": "board-moises-1", "moises_check": "board-moises-check-1", "real_place": "board-real-place-1",
                 "real_v2": "board-real-1"}

# --- the entry (plan section 2, review amendments 4 and 5) ---
# The base declaration's values (phase_board_model, 2026-11-30) stay as declared (`model_declaration`); the amendment
# (`phase_board_model_amendment`, `model_amendment`) moves the entry to main at 0.7.130, where the model's input level
# has a sealed record (the training inputs were cleaned off the machine on 2026-11-23). The runner reads the latest.
MODEL_MAIN_COMMIT_V1 = "621ebe6db8697fc07887d86e8dc6db14becdb8f9"   # origin/main at plugin 0.7.129
MODEL_PLUGIN_VERSION_V1 = "0.7.129"
MODEL_MAIN_COMMIT = "d0f6f87b49f79b6b207340d4ec165997c890960f"      # origin/main at plugin 0.7.130 (#670)
MODEL_PLUGIN_VERSION = "0.7.130"
MODEL_FILES = ("scripts/model_preset.py", "learn/product_path.py")   # the entry: never edited; they and every module
#                                                                      they import equal MODEL_MAIN_COMMIT's at the run
MODEL_VERSION = "stem"                 # the script's default --version (X-LANCE on the mono mix)
MODEL_BUILT_WINDOW = ("--start", "0")  # a built song's file is exactly 10 s: the selector holds no window (2 s edges)
MODEL_PART_FROM = "the user"           # amendment 4: a real song's span came from brd-now's prompt, as the exam's arm M
MODEL_CLASS_FROM = {"built": "entry_inputs' class_answer (the class line a user gives)",
                    "real": "brd-now's sealed research run's result.gain_class (brd-now's run/collect.json)"}
def model_recipe(main_commit, plugin_version):
    """(Pure.) brd-model's recipe at one main commit and plugin version (the declaration and its amendment)."""
    return {
        "script": "scripts/model_preset.py, the shipped script, one run a live song, from a frozen detached worktree at "
                  "the run commit; its model-path files and every module they import equal origin/main " + main_commit,
        "plugin_version": plugin_version,
        "files": list(MODEL_FILES),
        "built": {"song": "entry_inputs' song", "cls": MODEL_CLASS_FROM["built"], "window": list(MODEL_BUILT_WINDOW),
                  "window_line": "chosen_by 'given' (the steadiness check is skipped)"},
        "real": {"song": "entry_inputs' song, the user's file, its sha256 checked", "cls": MODEL_CLASS_FROM["real"],
                 "window": ["--part", "<span start>", "<span end>", "--part-from", MODEL_PART_FROM],
                 "window_line": "the script's own selector picks the window inside the span; the record keeps its "
                                "chosen_by, start and candidates"},
        "version": MODEL_VERSION, "delay_reader": False,
        "effects": "the model path adds research's effects afterwards; research set none on any board song, so the "
                   "runner stops (for the orchestrator) if a research spec holds an effect (`spec_effects`) or a model "
                   "preset has a time effect on (`time_effects_on`); nothing is dropped silently",
        "inputs": "entry_inputs only, plus brd-now's sealed research class; nothing under truth/, no carrier, no stem, "
                  "no excerpt",
        "one_run": "one run a song; a stopped run resumes with the same command; a song that fails twice stops, for the "
                   "orchestrator; nothing is picked among runs",
        "not_brd_model": "another separator version, the delay reader, a class other than research's, or a rerun under "
                         "the same name",
        "entry": {"scope": "all", "product_candidate": True, "rebuilds_di": None},
    }


MODEL_RECIPE_V1 = model_recipe(MODEL_MAIN_COMMIT_V1, MODEL_PLUGIN_VERSION_V1)   # phase_board_model's
MODEL_RECIPE = model_recipe(MODEL_MAIN_COMMIT, MODEL_PLUGIN_VERSION)            # the amendment's: the runner's
SPEC_EFFECT_MODULES = ("reverb", "delay", "tremolo")     # with the doubler and the amp's own spring reverb (`spec_effects`)


def spec_effects(spec):
    """(Pure.) The effect parameters a research spec ({"parameters": [{"module", "key", "value"}]}) holds: anything in
    the reverb, delay or tremolo modules, the doubler, and an amp's own spring reverb (an amp module's Reverb or Dwell).
    Any one, set on or off, stops brd-model's runner for the orchestrator. -> ["module/key"]."""
    out = []
    for p in (spec or {}).get("parameters") or []:
        m, k = str(p.get("module") or ""), str(p.get("key") or "")
        if m in SPEC_EFFECT_MODULES or k.lower().startswith("doubler") or \
                (m.endswith("Amp") and k.lower().endswith(("reverb", "dwell"))):
            out.append(f"{m}/{k}")
    return out


# The model's data, sealed with the entry (amendment 5): plan.json holds each file's sha256 (names relative to the
# pipeline-fix data folder, `pipeline_fix.out_dir()`); collect refuses if any changed between the first run and the last.
MODEL_DATA_V1 = {"adopted": "adopted-model.json", "s_table": "ls/s-table.json", "stock_dis": "a1/plan.json"}
# The amendment adds the input level's sealed record (`product_path.INPUT_LUFS`), the one #670 wrote, by its sha256.
MODEL_DATA = {**MODEL_DATA_V1, "input_lufs": "model-input-lufs.json"}
MODEL_INPUT_LUFS = {"file": "model-input-lufs.json",
                    "sha256": "0c528feac2b178860526575311834b0e3ae8130ea979e0a88728dc6483685b17",
                    "lufs": -13.73368497202804, "run": "C3r-all-20261042 (rung b, 1787 own training inputs)",
                    "from": "74 stored model-path answers.json (the real-song exam and R1, before the cleanup), all equal",
                    "reproduced": "with it, 9 stored windows re-answer and 9 stored runs re-pick to every stored field "
                                  "exactly (7 R1 songs, 2 exam units)"}
MODEL_NET = "net_{seed}"               # each seed's best net: runs/<base>-<seed>.json's models.best (`product_path._adopted`)
# The C3-cabS hold's state (the amendment): what `full_controls_c3.hold_for` reads in the answers and pick stages (the
# trace of 2026-11-30), one sha256 over every file below (paths relative to the data root; each folder's files, all).
MODEL_HOLD_KEY = "hold_state"
MODEL_HOLD = {"files": ["learn/trusted-data/pipeline-fix/c2/records.json", "learn/song-settings/armB/menu-S.json"],
              "dirs": ["learn/trusted-data/pipeline-fix/goat/search-c2", "learn/trusted-data/pipeline-fix/real/search-c2"],
              "hash": "sha256 of the `shasum -a 256` lines (manifest_text) over the files, sorted by path"}


def model_data_keys(seeds):
    """(Pure.) plan.json's model_data keys (the amendment's): the files, the hold state and one best net a seed
    (`pipeline_fix.SEEDS`)."""
    return sorted(MODEL_DATA) + [MODEL_HOLD_KEY] + [MODEL_NET.format(seed=s) for s in seeds]


def hold_state_sha(shas):
    """(Pure.) The hold state's one sha256 from {relative path: sha256} (MODEL_HOLD's rule)."""
    return hashlib.sha256(manifest_text(shas).encode()).hexdigest()


def model_data_refusal(planned, now, seeds):
    """(Pure.) Why the model's data a run read differs from plan.json's, or None. planned, now: {key: sha256}."""
    want = model_data_keys(seeds)
    for name, d in (("plan.json", planned), ("the run", now)):
        if not isinstance(d, dict) or sorted(d) != sorted(want):
            return f"{name}'s model data is not {want}"
        bad = [k for k, v in d.items() if not SHA.match(str(v))]
        if bad:
            return f"{name}'s model data has no sha256 for {bad}"
    diff = sorted(k for k in want if planned[k] != now[k])
    return f"the model's data changed between runs: {diff}" if diff else None


# --- the real excerpts (plan section 3, amendment 7) ---
EXCERPT_HOP_S = 0.5                    # candidates: the 10-s windows on a 0.5-s hop wholly inside the span
EXCERPT_GAP_S = 5.0                    # the second candidate starts at least 5 s from the first, where the span allows
EXCERPT_IDS = ("c1", "c2")             # rank 1, then the best window at least EXCERPT_GAP_S away
EXCERPT_STEADY = {"db": 12.0, "block_s": 0.5}   # `product_path.steady_whole` (STEADY_DB, BLOCK_S), unchanged
LEAD_IN_S = 0.25                       # the DI section's lead-in (`pretrain_set.TRIM_S`): the carrier's input is 10.25 s
EXCERPT_RULE = {
    "span": "the song's span, the record's, unchanged (a changed span is refused)",
    "separate": "the span read as the mono mix (`pretrain_set.load_mono`) with the carrier's lead-in before it (clamped "
                "at the file's start), separated once by X-LANCE gtr_mss as the product's selector does "
                "(`direct_stems.stem_separator`, the MPS checked free)",
    "hop_s": EXCERPT_HOP_S, "seconds": SONG_SECONDS,
    "steady": "keep the windows where `product_path.steady_whole` passes (every 0.5 s of the stem within 12 dB of the "
              "window); if none, all are kept and the record says so",
    "steady_db": EXCERPT_STEADY["db"], "steady_block_s": EXCERPT_STEADY["block_s"],
    "active": ACTIVE,
    "activity": "then keep those whose stem is active at ACTIVE or more on both halves (`ear_vreal.activity`); if none, "
                "the steady ones are kept and the record says so (amendment 7)",
    "rank": "exposure, the stem's LUFS less the mix's (`song_aug.lufs`), highest first, the earliest on a tie",
    "candidates": list(EXCERPT_IDS), "gap_s": EXCERPT_GAP_S,
    "second": "the best-ranked window starting at least gap_s from the first, where the span allows one",
    "renders": 0, "user_time": "none: the user hears every candidate once, on the real scope page",
}

# --- the real scope page (plan section 3) ---
REAL_SCOPE_ANSWERS = (("keep", "Keep"), ("singing", "Drop: singing in it"), ("buried", "Drop: guitar buried"),
                      ("part", "Drop: not this part, or another lead guitar"), ("dense", "Drop: too heavy or too dense"),
                      ("unsure", "Not sure"))
REAL_SCOPE_RULE = ("one card a candidate, the Song only, one tap each; the card shows the title, part and guitar; a song "
                   "takes its first Keep in rank order; a song with no Keep stays out of version 2 and is reported")

# --- the Moises rule (plan section 4, made exact by amendment 6) ---
MOISES_PARTS = ("stem", "backtrack")   # both, or the song uses X-LANCE: no stem-only pass
MOISES_SUFFIX = ".wav"
MOISES_LAG_MS = 100.0
MOISES_GAIN_DB_V1 = 1.0                # phase_board_model's declared gain bound (amendment 6)
MOISES_GAIN_DB = 6.0                   # phase_board_moises_amendment (the orchestrator, technical, 2026-11-30)
MOISES_MATCH_R = 0.999                 # `board_real.MATCH_R`, the exam's rule
MOISES_RULE_V1 = {
    "needs": "the lead-guitar stem and the backtrack, both WAV, made from the board's own file, listed in moises.json "
             "(the orchestrator writes it from the user's files)",
    "parts": list(MOISES_PARTS), "format": MOISES_SUFFIX,
    "lag": "the cross-correlation peak of (stem + backtrack) against the excerpt within +-lag_ms",
    "lag_ms": MOISES_LAG_MS,
    "gain": "the least-squares gain of (stem + backtrack) onto the excerpt, within gain_db of unity",
    "gain_db": MOISES_GAIN_DB_V1,
    "corr": "the correlation of (stem + backtrack), after the lag and gain, with the excerpt: match_r or more",
    "match_r": MOISES_MATCH_R,
    "guitar": "the stem with that lag and gain applied", "backing": "the excerpt less the guitar",
    "else": "a song with no backtrack, an MP3 stem or any miss uses X-LANCE, reported with its numbers, never silently",
    "stem_only_pass": False,
    "one_way": "a song sealed with X-LANCE keeps it: sealed songs never change",
}
MOISES_RULE = {**MOISES_RULE_V1, "gain_db": MOISES_GAIN_DB,
               "gain": ("the least-squares gain of (stem + backtrack) onto the excerpt, fitted and applied, within "
                        "+-gain_db (the export's level offset; identity is proven by the lag and the correlation)"),
               "amended_by": "phase_board_moises_amendment"}
KEY_MOISES_AMEND = "phase_board_moises_amendment"
MOISES_AMEND_REASON = (
    "the Moises export is the same master (correlation 0.9999, a constant 46-ms lag) at a constant 2.52 dB under the "
    "source; Moises likely exports every stem that way, so the 1-dB rule would reject every stem the user is about to "
    "make. The gain is fitted and applied anyway: identity is proven by the lag and the correlation, not by unity gain. "
    "This rests on a property of the tool, not on any entry's result")
MOISES_AMEND_SHOWN_BY = {
    "song": "Autumn Leaves", "tag": "e387c6e0ae1e", "check": "board_real moises-check, 2026-11-30, at bd4d6f21",
    "candidates": {"c1": {"lag_ms": 46.4375, "gain_db": 2.515, "corr": 0.99991},
                   "c2": {"lag_ms": 46.4375, "gain_db": 2.518, "corr": 0.99985}},
    "under_the_old_rule": "both missed on the gain only (+2.52 dB beyond 1 dB); lag and correlation passed"}


def moises_amendment():
    """`phase_board_moises_amendment`'s code-built part (the ledger holds it; a test holds them equal): the gain bound
    from MOISES_GAIN_DB_V1 to MOISES_GAIN_DB; the lag, correlation and both-files-WAV rules unchanged."""
    d = {"keys": {"this": KEY_MOISES_AMEND, "amends": KEY_MODEL + " moises (amendment 6)", "read_from": BOARD_REF},
         "gain_db": {"old": MOISES_GAIN_DB_V1, "new": MOISES_GAIN_DB},
         "unchanged": {"lag_ms": MOISES_LAG_MS, "match_r": MOISES_MATCH_R, "parts": list(MOISES_PARTS),
                       "format": MOISES_SUFFIX, "stem_only_pass": False},
         "rule": MOISES_RULE, "reason": MOISES_AMEND_REASON, "shown_by": MOISES_AMEND_SHOWN_BY,
         "decided": "decided by the orchestrator, technical (2026-11-30)"}
    return json.loads(json.dumps(d))


def moises_files_refusal(files):
    """(Pure.) Why a song's moises.json record can't give its card (the song then uses X-LANCE, reported), or None:
    both MOISES_PARTS, each with a path ending .wav and a sha256."""
    for part in MOISES_PARTS:
        f = (files or {}).get(part)
        if not isinstance(f, dict) or not f.get("path"):
            return f"no Moises {part}: X-LANCE (no stem-only pass)"
        if not str(f["path"]).lower().endswith(MOISES_SUFFIX):
            return f"the Moises {part} is not WAV: X-LANCE"
        if not SHA.match(str(f.get("sha256") or "")):
            return f"the Moises {part} has no sha256: X-LANCE"
    return None


def moises_numbers_refusal(numbers):
    """(Pure.) Why (stem + backtrack) does not align with the excerpt, or None. numbers: {"lag_ms", "gain_db", "corr"}
    (the found lag, the least-squares gain in dB, the correlation after both)."""
    n = numbers or {}
    vals = [n.get(k) for k in ("lag_ms", "gain_db", "corr")]
    if not all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in vals):
        return f"the alignment numbers are not all finite ({vals}): X-LANCE"
    lag, gain, r = vals
    if abs(lag) > MOISES_LAG_MS:
        return f"the lag {lag:+.1f} ms is outside +-{MOISES_LAG_MS:g} ms: X-LANCE"
    if abs(gain) > MOISES_GAIN_DB:
        return f"the gain {gain:+.2f} dB is not within +-{MOISES_GAIN_DB:g} dB: X-LANCE"
    if r < MOISES_MATCH_R:
        return f"the correlation {r:.5f} is under {MOISES_MATCH_R}: X-LANCE"
    return None


# --- the carrier (plan section 4, amendment 7) ---
LOUDAR_CHECKPOINT = "GuitarFx-175000.pt"   # `loudar_run.CHECKPOINT`, as released
LOUDAR_SETTING = "released"
LOUDAR_THREADS = 4
LOUDAR_SEED_SLOT = 0                   # seeds `loudar_run.seeds(0, j)`, j the candidate's index in sorted order
CARRIER_SR = 48000
CARRIER_SAMPLES = int(round((LEAD_IN_S + SONG_SECONDS) * CARRIER_SR))   # 492,000: the built songs' DI form
PLACEMENT_MS = 2.0                     # `scratch_loudar.PLACEMENT_MS`: the carrier's median whole-clip lag
CARRIER_RULE = {
    "recipes": list(REAL_CARRIERS),
    "recipe": "per song: loudar-moises where its Moises files pass (MOISES_RULE), else loudar-xlance; recorded in "
              "seen_by.carrier_recipe and the record's carrier; the real row is also reported by recipe",
    "loudar": {"checkpoint": LOUDAR_CHECKPOINT, "setting": LOUDAR_SETTING, "device": "cpu", "threads": LOUDAR_THREADS,
               "seed_slot": LOUDAR_SEED_SLOT, "runs_in": "the LOUDAR venv; imports nothing from the project but "
                                                         "loudar_run"},
    "input": "the separated guitar over the excerpt with the DI section's lead-in (lead_in_s), once",
    "lead_in_s": LEAD_IN_S, "samples": CARRIER_SAMPLES,
    "levelled": "as every DI is (`song_bank.measure`), stored in the built songs' DI form, so the board's render runs "
                "unchanged",
    "checks": {"finite": True, "samples": CARRIER_SAMPLES, "active": ACTIVE, "placement_ms": PLACEMENT_MS},
    "on_fail": "a carrier failing a check drops that candidate, reported with its numbers; a song with no passing "
               "candidate is left off the scope page and reported; only a code error stops the run (amendment 7)",
    "song": "the excerpt, mono 48 kHz; the backing is the excerpt less the separated guitar, so the Song equals backing "
            "plus guitar exactly",
    "candidate_clip": "the preset rendered through the carrier (fresh, primed, R1's tail rule), brought to the separated "
                      "guitar's loudness, added to the backing",
}


def carrier_refusal(rec):
    """(Pure.) Why a stored carrier fails its checks, or None. rec: {"finite": bool, "samples": int, "activity":
    {"A", "B"}, "placement_ms": float}, and `carrier_placement.FIELDS` where that module's own reading made it (it then
    says what its place is refused for; PLACEMENT_MS is the sealed records'). A failure drops the candidate (amendment
    7); it never stops the night."""
    r = rec or {}
    if r.get("finite") is not True:
        return "not finite"
    if r.get("samples") != CARRIER_SAMPLES:
        return f"{r.get('samples')} samples, not {CARRIER_SAMPLES}"
    act = r.get("activity") or {}
    low = [h for h in ("A", "B") if not (isinstance(act.get(h), (int, float)) and act[h] >= ACTIVE)]
    if low:
        return f"half {', '.join(low)} under {ACTIVE} active ({act})"
    from learn import carrier_placement as CP

    if r.get("reading"):
        return CP.refusal(r)
    p = r.get("placement_ms")
    if p is None:
        return CP.NOT_MEASURED
    if not (isinstance(p, (int, float)) and math.isfinite(p) and abs(p) <= PLACEMENT_MS):
        return f"placed {p} ms off, outside +-{PLACEMENT_MS:g} ms"
    return None


# The real-song card's confounds, printed with every real-song read (plan section 4; the 10th is the review's note 3).
REAL_CONFOUNDS = (
    "the carrier is not the player's DI: by the score it searched 0.19 worse than the true DI "
    "(phase_scratch_loudar_outcome); it can favour the preset that best hides its errors",
    "the backing keeps whatever guitar the separator missed and lacks whatever else it took; it is the same for every "
    "candidate",
    "the Song has the record's room, effects and mastering; a dry candidate cannot",
    "cards are the mono fold; the fold's loss is recorded per song",
    "an entry that rebuilds a DI the carrier's way shares its errors (rebuilds_di); brd-model does not",
    "on songs whose card uses X-LANCE, brd-model matched the same stem the card is levelled to; Moises cards remove this",
    "X-LANCE's guitar is every guitar: where rhythm guitars sit under the lead, the carrier holds them too",
    "the real cards have never been shown to carry a heard difference: a real row not known by ear cannot tell a weak "
    "entry from a weak card",
    "brd-model's class is research's, which differs from the record's on two songs; a wrong class changes the answer "
    "and the amp pick, unmeasured",
    "LOUDAR removes distortion, not the record's reverb or delay: every candidate inherits them through the carrier "
    "(minor for T3, both entries dry; central for T5)",
)

# --- the read (plan section 5, review amendments 1 to 3) ---
MODEL_CONTAMINATION = (
    "the built half is brd-model's home ground: C3r-all, the adopted model, saw the DI of every built song with that "
    "DI's own labels as the target; every built song's true preset is one of its training labels (on other units); "
    "the built songs' backings come from the three lender sessions its pretraining used")
EXAM_EAR_PRIOR = {"pair": "M over R", "share": 0.679, "lo90": 0.464, "hi90": 0.893, "above_tied_below": [6, 1, 3],
                  "units": 10, "reading": "not known by ear: the page had no power here (its control was not heard)",
                  "source": "the real-song exam's ear read, 2026-11-17 (ledger pipeline-fix phase_exam_ear)"}
EXAM_SCORE_PRIOR = {"pair": "M - R", "mean": -0.019, "lo90": -0.126, "hi90": 0.088, "parts": 10, "bands": 7,
                    "reading": "undecided by the score",
                    "source": "the real-song exam, 2026-11-17 (ledger pipeline-fix phase_exam_outcome)"}
PAGE2 = {"when": "the page is read, the built row is heard above and the real row (real songs on the page) is not "
                 "known by ear",
         "records": "real-path check to be re-planned",
         "where": "computed on the rows in every read cell (BRDM-above or BRDM-unknown in practice); never a cell",
         "source": "the board review's amendment 2, made row-based by T3's review amendment 2"}
D5_SAYS = {
    NO_REAL: "No real song was heard on this page: the case for the flip would rest on songs the model plays at home.",
    NOT_KNOWN: "The real row alone is not known by ear: the case for the flip would rest on songs the model plays at "
               "home.",
    HEARD_ABOVE: "The real row is heard above brd-now on its own.",
    HEARD_BELOW: "The real row is heard below brd-now on its own.",
}
# The model-1 audit's correction 1 (2026-11-30): real cards shown but none judged (every one can't-judge or unanswered).
# The real row's state is then NOT_KNOWN (never NO_REAL), which every coded table reads exactly as NO_REAL.
D5_NONE_JUDGED = ("{n} real songs were on the page and none was judged ({cj} can't-judge, {un} unanswered): there is no "
                  "real-song evidence either way; the case for the flip rests wholly on songs the model plays at home.")
D5_REAL_TIES = (0.0, 0.25, 0.5)        # the home-ground chance across real tie rates when no real card was judged
D5_XLANCE_ONLY = ("The real row's 'heard above' is not carried by Moises cards: songs whose card uses X-LANCE, the stem "
                  "brd-model read, carry it (confound 6). Flagged.")

BRDM_TABLE = (
    {"code": "BRDM-void", "match": {"read": False},
     "when": "the page has under 85% of its first hearings answered",
     "then": "the page is not read; finish it", "best": NOW},
    {"code": "BRDM-above", "match": {"read": True, "reading": HEARD_ABOVE, "real": (HEARD_ABOVE, NOT_KNOWN, NO_REAL)},
     "when": "brd-model heard above brd-now (the all row), the real row not heard below",
     "then": ("brd-model becomes the current best; D5 goes to the user with the built and real rows apart and the D5 "
              "note; T4 (brd-search) runs against brd-model"), "best": MODEL},
    {"code": "BRDM-split", "match": ({"read": True, "reading": HEARD_ABOVE, "real": HEARD_BELOW},
                                     {"read": True, "reading": HEARD_BELOW, "real": HEARD_ABOVE}),
     "when": "the all row and the real row are heard in opposite directions (one above, one below)",
     "then": ("the current best stays brd-now; the case goes to the user with both rows; D5 is neither offered nor "
              "closed; T4 (brd-search) runs against brd-now"), "best": NOW},
    {"code": "BRDM-unknown", "match": {"read": True, "reading": NOT_KNOWN},
     "when": "brd-model over brd-now not known by ear (the all row)",
     "then": ("report the share, its 90% interval, the closeness gap, the power at the interval's upper end and the "
              "score beside; the model path stays behind its flag; T4 (brd-search) runs against brd-now. Never "
              "'failed'"), "best": NOW},
    {"code": "BRDM-below", "match": {"read": True, "reading": HEARD_BELOW, "real": (HEARD_BELOW, NOT_KNOWN, NO_REAL)},
     "when": "brd-model heard below brd-now (the all row), the real row not heard above",
     "then": "the model path stays off; D5 is closed with the effect size; T4 (brd-search) runs against brd-now",
     "best": NOW},
)
# T4: brd-search (ledger `phase_board_search`; its pure core and declaration are `learn/board_search.py`). The name, its
# pair and bests, and BRDS_TABLE live here only because `READ_TABLES` must hold the pair's table without an import cycle;
# `board_search` re-exports them, guards the table (25 states: the `held` key plus BRDM's 24) and codes the read.
SEARCH = "brd-search"                  # T4: a song-only search over every setting, through stock dry guitars
SEARCH_PAIR = (SEARCH, MODEL)          # first over second: brd-search over brd-model, the current best after model-1
SEARCH_BESTS = (SEARCH, MODEL)         # every BRDS cell's "current best after" is one of these
BRDS_TABLE = (
    {"code": "BRDS-held", "match": {"held": True},
     "when": "the score holds the page (brd-search decided worse on the held half B: the 90% interval of ln(J0 "
             "brd-search / J0 brd-model) wholly above zero and the mean at +0.10 or beyond) and the user has not asked "
             "to hear it",
     "then": "the effect size by the score; option 2 (a learned measure through the product's path) next. Not an ear "
             "result", "best": MODEL},
    {"code": "BRDS-void", "match": {"held": False, "read": False},
     "when": "the page has under 85% of its first hearings answered",
     "then": "the page is not read; finish it", "best": MODEL},
    {"code": "BRDS-above", "match": {"held": False, "read": True, "reading": HEARD_ABOVE,
                                     "real": (HEARD_ABOVE, NOT_KNOWN, NO_REAL)},
     "when": "brd-search heard above brd-model (the all row), the real row not heard below",
     "then": ("brd-search becomes the current best; the default question goes to the user with the home-ground note "
              "(ts-embed-oof's row printed); 'real-path check to be planned' is recorded; T5 (brd-fx) builds on "
              "brd-search"), "best": SEARCH},
    {"code": "BRDS-split", "match": ({"held": False, "read": True, "reading": HEARD_ABOVE, "real": HEARD_BELOW},
                                     {"held": False, "read": True, "reading": HEARD_BELOW, "real": HEARD_ABOVE}),
     "when": "the all row and the real row are heard in opposite directions (unreachable on brds-1, which has no real "
             "card)",
     "then": "brd-model stays the current best; to the user with both rows", "best": MODEL},
    {"code": "BRDS-unknown", "match": {"held": False, "read": True, "reading": NOT_KNOWN},
     "when": "brd-search over brd-model not known by ear (the all row)",
     "then": ("report the share, its 90% interval, the closeness gap, the power at the interval's upper end and the "
              "score beside; option 2 next. Never 'failed'"), "best": MODEL},
    {"code": "BRDS-below", "match": {"held": False, "read": True, "reading": HEARD_BELOW,
                                     "real": (HEARD_BELOW, NOT_KNOWN, NO_REAL)},
     "when": "brd-search heard below brd-model (the all row), the real row not heard above",
     "then": ("this objective is dropped with its effect size; where the score said closer, the clips and the score are "
              "audited first; options 2 and 3 next"), "best": MODEL},
)
# T4b: brd-rebuild (ledger `phase_board_rebuild`; its pure core and declaration are `learn/board_rebuild.py`). As for
# brd-search, the name, its pair and bests, and BRDR_TABLE live here so `READ_TABLES` holds the pair's table without an
# import cycle; `board_rebuild` re-exports them and guards the table over BRDS's 25 states (the review's amendment 3).
REBUILD = "brd-rebuild"                # T4b: brd-search's staging through a dry guitar rebuilt from the song's own stem
REBUILD_PAIR = (REBUILD, MODEL)        # first over second: brd-rebuild over brd-model, the current best after model-1
REBUILD_BESTS = (REBUILD, MODEL)       # every BRDR cell's "current best after" is one of these
BRDR_TABLE = (
    {"code": "BRDR-held", "match": {"held": True},
     "when": "the score holds the page (brd-rebuild decided worse on the held half B: the 90% interval of ln(J0 "
             "brd-rebuild / J0 brd-model) wholly above zero and the mean at +0.10 or beyond) and the user has not asked "
             "to hear it",
     "then": ("the effect size by the score; the DI branch is parked again, with a board result; option 2 (a learned "
              "measure through the product's path; training needs the user's yes) next. Not an ear result"),
     "best": MODEL},
    {"code": "BRDR-void", "match": {"held": False, "read": False},
     "when": "the page has under 85% of its first hearings answered",
     "then": "the page is not read; finish it", "best": MODEL},
    {"code": "BRDR-above", "match": {"held": False, "read": True, "reading": HEARD_ABOVE,
                                     "real": (HEARD_ABOVE, NOT_KNOWN, NO_REAL)},
     "when": "brd-rebuild heard above brd-model (the all row), the real row not heard below",
     "then": ("brd-rebuild becomes the current best, reported with the home-ground note; 'real-song judging method to "
              "be planned' is recorded; then the rebuild retrained on trusted pairs through X-LANCE (the user's yes), "
              "with T5 (brd-fx) on top"), "best": REBUILD},
    {"code": "BRDR-split", "match": ({"held": False, "read": True, "reading": HEARD_ABOVE, "real": HEARD_BELOW},
                                     {"held": False, "read": True, "reading": HEARD_BELOW, "real": HEARD_ABOVE}),
     "when": "the all row and the real row are heard in opposite directions (unreachable on brdr-1, which has no real "
             "card)",
     "then": "brd-model stays the current best; to the user with both rows", "best": MODEL},
    {"code": "BRDR-unknown", "match": {"held": False, "read": True, "reading": NOT_KNOWN},
     "when": "brd-rebuild over brd-model not known by ear (the all row)",
     "then": ("report the share, its 90% interval, the closeness gap, the power at the interval's upper end and the "
              "score beside; the DI branch is parked; option 2 next. Never 'failed'"), "best": MODEL},
    {"code": "BRDR-below", "match": {"held": False, "read": True, "reading": HEARD_BELOW,
                                     "real": (HEARD_BELOW, NOT_KNOWN, NO_REAL)},
     "when": "brd-rebuild heard below brd-model (the all row), the real row not heard above",
     "then": ("dropped with its effect size; where the score said closer, the clips and the score are audited first; "
              "the DI branch is parked; option 2 next"), "best": MODEL},
)
# T4d: brd-rebuild-2 (ledger `phase_board_retrain`; its pure core and declaration are `learn/board_retrain.py`). As for
# brd-rebuild, the name, its pair and bests, and BRDT_TABLE live here so `READ_TABLES` holds the pair's table without an
# import cycle; `board_retrain` re-exports them, guards the table over its 8 states (a coded stop, the hold, and the
# page's read states with no real card: brdt-1 holds built songs only) and codes the read and section 7's branch.
REBUILD2 = "brd-rebuild-2"             # T4d: brd-rebuild's pipeline with the rebuild nets retrained on X-LANCE stems
REBUILD2_PAIR = (REBUILD2, MODEL)      # first over second: the deciding pair of the three-letter page brdt-1
REBUILD2_BESTS = (REBUILD2, MODEL)     # every BRDT cell's "current best after" is one of these
BRDT_TABLE = (
    {"code": "BRDT-stopped", "match": {"stopped": True},
     "when": "a coded stop (phase_board_retrain_stop): a pairs, training, preview, search or entry stop, a kept step 0 "
             "on either net included (the review's amendment 4)",
     "then": ("section 7 item 1: October C′ is kept and the confirmation page runs on the 12 fresh clean songs (about "
              "4,500 renders, no training); if that page does not confirm, the DI branch is parked and option 2 (a "
              "learned tone measure) is next"), "best": MODEL},
    {"code": "BRDT-held", "match": {"stopped": False, "held": True},
     "when": "the score holds the page (brd-rebuild-2 decided worse on the held half B: the 90% interval of ln(J0 "
             "brd-rebuild-2 / J0 brd-model) wholly above zero and the mean at +0.10 or beyond) and the user has not "
             "asked to hear it",
     "then": ("the effect size by the score; section 7 item 1 (no page, so no ear row against brd-rebuild exists). Not "
              "an ear result"), "best": MODEL},
    {"code": "BRDT-void", "match": {"stopped": False, "held": False, "read": False},
     "when": "the page has under 85% of its first hearings answered",
     "then": "the page is not read; finish it", "best": MODEL},
    {"code": "BRDT-above", "match": {"stopped": False, "held": False, "read": True, "reading": HEARD_ABOVE},
     "when": "brd-rebuild-2 heard above brd-model (the all row of brdt-1's first pair)",
     "then": ("brd-rebuild-2 becomes the current best on used built songs (provisional, the review's amendment 8b), "
              "reported with the home-ground note and the recognition check; then real songs (the real-song entry and "
              "a Keep/Drop page through the new carriers), then the 12 fresh clean songs as the confirmation, then the "
              "product net (one net on all players, a third fit run). If the fresh-song confirmation is not heard "
              "above brd-model, brd-model is restored as the current best"), "best": REBUILD2},
    {"code": "BRDT-unknown", "match": {"stopped": False, "held": False, "read": True, "reading": NOT_KNOWN},
     "when": "brd-rebuild-2 over brd-model not known by ear (the all row)",
     "then": ("report the share, its 90% interval, the closeness gap, the power at the interval's upper end and the "
              "score beside. Section 7 by the beside row brd-rebuild-2 over brd-rebuild: heard above, item 3 (one more "
              "round: the data scaled once, crunch-led); otherwise item 1. Never 'failed'"), "best": MODEL},
    {"code": "BRDT-below", "match": {"stopped": False, "held": False, "read": True, "reading": HEARD_BELOW},
     "when": "brd-rebuild-2 heard below brd-model (the all row)",
     "then": ("dropped with its effect size; where the score said closer, the clips and the score are audited first. "
              "Section 7 by the beside row brd-rebuild-2 over brd-rebuild: heard above, item 3; otherwise item 1"),
     "best": MODEL},
)
# The next tracks (2026-12-05; the next-tracks plan and its review's binding amendments 1 to 12; U0). T-A, brdr-4:
# brd-rebuild over brd-model on backings fold 2 never saw (BRDR_TABLE by its pair). T-B, brd-split: a new entry, read
# brdp-1 (BRDP_TABLE). T-C, brda-1: real-amp songs with a true DI, two pairs on one page, one per class row (BRDA_TABLE,
# keyed by its read id, amendment 7: a brda-1 code never resolves through BRDR_TABLE). T-D's BRDQ table lives in
# `learn/board_scorecheck.py` (unit D1), declared here by name only: T-D starts only on the user's yes (amendment 3).
# The current best is per kind and class (`current_bests`, amendment 7). The ledger declarations:
# `next_tracks_declarations`.
SPLIT = "brd-split"                    # T-B: brd-rebuild's search on brd-model's linear block only (V1; V1' the mirror)
SPLIT_PAIR = (SPLIT, MODEL)            # first over second: brd-split over brd-model
SPLIT_BESTS = (SPLIT, MODEL)           # every BRDP cell's "current best after" is one of these
READ_REBUILD4 = "brdr-4"               # T-A: brd-rebuild over brd-model, clean, other backings, fold 2
READ_SPLIT = "brdp-1"                  # T-B: brd-split over brd-model, crunch built songs
READ_REALAMP = "brda-1"                # T-C: real-amp songs, the preset through the true DI in the real backing
READ_SCORECHECK = "brdq-1"             # T-D: declared by name only; its table and code are unit D1's
REALAMP_ROWS = {"clean": REBUILD_PAIR, "crunch": SPLIT_PAIR}   # brda-1: each class row's pair, first over second
ROW_FIRST, ROW_SECOND = "the row's first entry", "the row's second entry"   # a BRDA cell's best, resolved per row
BRDP_TABLE = (
    {"code": "BRDP-held", "match": {"held": True},
     "when": "the score holds the page (brd-split decided worse on the held half B: the 90% interval of ln(J0 "
             "brd-split / J0 brd-model) wholly above zero and the mean at +0.10 or beyond) and the user has not asked "
             "to hear it",
     "then": "the effect size by the score goes to the user; no page unless asked. Not an ear result", "best": MODEL},
    {"code": "BRDP-void", "match": {"held": False, "read": False},
     "when": "the page has under 85% of its first hearings answered",
     "then": "the page is not read; finish it", "best": MODEL},
    {"code": "BRDP-above", "match": {"held": False, "read": True, "reading": HEARD_ABOVE},
     "when": "brd-split heard above brd-model (the all row)",
     "then": ("brd-split becomes the current best for crunch built songs, on one backing session (declared); "
              "brda-1's crunch row plays brd-split; crunch routing waits for that row; then T5 (brd-fx)"),
     "best": SPLIT},
    {"code": "BRDP-unknown", "match": {"held": False, "read": True, "reading": NOT_KNOWN},
     "when": "brd-split over brd-model not known by ear (the all row)",
     "then": ("report the share, its 90% interval, the closeness gap, the power at the interval's upper end and the "
              "score beside. If the share is over 0.5, brda-1's crunch row still plays brd-split; otherwise crunch "
              "stays brd-model and option 2 is next for crunch. Never 'failed'"), "best": MODEL},
    {"code": "BRDP-below", "match": {"held": False, "read": True, "reading": HEARD_BELOW},
     "when": "brd-split heard below brd-model (the all row)",
     "then": "dropped with its effect size; crunch stays brd-model; brda-1's crunch songs are not searched",
     "best": MODEL},
)
# One BRDA cell a class row (amendment 2: no song bar; amendment 12: the "underpowered at n" note). No hold: nothing on
# a brda-1 card came from the search, so the score cannot hold it.
BRDA_TABLE = (
    {"code": "BRDA-none", "match": {"run": False},
     "when": "the row has no song: its class count is zero, or (crunch) brdp-1 did not call it (it runs only on "
             "BRDP-above, or BRDP-unknown with the share over 0.5)",
     "then": "no read for this class; the count and the reason are printed", "best": ROW_SECOND},
    {"code": "BRDA-void", "match": {"run": True, "read": False},
     "when": "the page has under 85% of its first hearings answered",
     "then": "the page is not read; finish it", "best": ROW_SECOND},
    {"code": "BRDA-above", "match": {"run": True, "read": True, "reading": HEARD_ABOVE},
     "when": "the row's first entry heard above brd-model on this class's real-amp songs (its 90% row)",
     "then": ("that entry becomes the current best for its class on real-amp songs; routing for the class goes to the "
              "user (clean: with brdr-4's cell, by CLEAN_ROUTING); 'underpowered at n' is printed where the power at "
              "a share of 0.75 is under 0.5"), "best": ROW_FIRST},
    {"code": "BRDA-unknown", "match": {"run": True, "read": True, "reading": NOT_KNOWN},
     "when": "the row's first entry over brd-model not known by ear on this class's real-amp songs",
     "then": ("report the share, its 90% interval, the closeness gap and the power at the interval's upper end and at "
              "the count; no routing from this row; more songs (downloads) or T-D: the user's call. Never 'failed'"),
     "best": ROW_SECOND},
    {"code": "BRDA-below", "match": {"run": True, "read": True, "reading": HEARD_BELOW},
     "when": "the row's first entry heard below brd-model on this class's real-amp songs",
     "then": "no routing for the class; for clean, the DI branch is parked for the product and option 2 is next",
     "best": ROW_SECOND},
)
# Clean routing, brdr-4's cell and brda-1's clean cell together (the plan's table): a recommendation to the user, never
# coded into the product here.
CLEAN_ROUTING = (
    ({"brdr-4": "above", "brda-1 clean": "above"}, "recommend routing clean songs"),
    ({"brdr-4": "above", "brda-1 clean": "unknown"}, "a scope call with both effect sizes and the plugin A/B"),
    ({"brdr-4": "above", "brda-1 clean": "below"}, "no routing: a home-ground win"),
    ({"brdr-4": "unknown or below", "brda-1 clean": "above"}, "audit first; more real songs before routing"),
    ({"brdr-4": "unknown or below", "brda-1 clean": "unknown or below"}, "no routing; park the DI branch; option 2"),
)
# brdr-4's own table, keyed by its read id (the orchestrator's call of 2026-12-05, implemented 2026-12-06; ledger
# `phase_board_rebuild_page4_table`): BRDR_TABLE's codes, brdr-4's next text. brdr-4 follows brdr-3's BRDR-above
# (built clean: brd-rebuild), so a BRDR-unknown keeps brd-rebuild's one-session clean claim; only BRDR-below returns
# built clean to brd-model (amendment 7). brdr-4 holds built clean songs only: no real card, no BRDR-split.
BRDR4_TABLE = (
    {"code": "BRDR-held", "match": {"held": True},
     "when": "the score holds the page (brd-rebuild decided worse on the held half B: the 90% interval of ln(J0 "
             "brd-rebuild / J0 brd-model) wholly above zero and the mean at +0.10 or beyond) and the user has not asked "
             "to hear it",
     "then": "the effect size by the score goes to the user; no page unless asked. The clean claim stays one session. "
             "Not an ear result", "best": REBUILD},
    {"code": "BRDR-void", "match": {"held": False, "read": False},
     "when": "the page has under 85% of its first hearings answered",
     "then": "the page is not read; finish it", "best": REBUILD},
    {"code": "BRDR-above", "match": {"held": False, "read": True, "reading": HEARD_ABOVE},
     "when": "brd-rebuild heard above brd-model on brdr-4's songs (the all row)",
     "then": ("the clean win holds off S5 on the product's net on the sessions it is heard above on (amendment 10: each "
              "session's share and row printed, the board line names any session not above); clean routing goes to "
              "the user as a scope call, with brda-1's clean row beside if read; then T5"), "best": REBUILD},
    {"code": "BRDR-unknown", "match": {"held": False, "read": True, "reading": NOT_KNOWN},
     "when": "brd-rebuild over brd-model not known by ear on brdr-4's songs (the all row)",
     "then": ("share, interval, closeness gap, power at the upper end. Board line: clean heard above on one session, not "
              "known on others; brd-rebuild stays the current best for built clean songs on that one session's claim. "
              "No routing from built songs; brda-1's clean row is the next evidence. Never 'failed'"), "best": REBUILD},
    {"code": "BRDR-below", "match": {"held": False, "read": True, "reading": HEARD_BELOW},
     "when": "brd-rebuild heard below brd-model on brdr-4's songs (the all row)",
     "then": ("board line: clean not settled; brd-model is the product's answer for built clean songs. brda-1's clean "
              "row decides; if that is not above either, the DI branch is parked and option 2 is next"), "best": MODEL},
)
UNDERPOWERED_SHARE, UNDERPOWERED_POWER, CENSUS_TIE = 0.75, 0.5, 0.1   # amendment 12's note; amendment 2's tie rate
CENSUS_SHARES = (0.70, 0.75, 0.80)                                       # amendment 2's power table at the count
READ_TABLES = {DAY1_PAIR: BRD_TABLE, MODEL_PAIR: BRDM_TABLE,   # a read of this pair takes its cell's current best
               SEARCH_PAIR: BRDS_TABLE, REBUILD_PAIR: BRDR_TABLE, REBUILD2_PAIR: BRDT_TABLE,
               SPLIT_PAIR: BRDP_TABLE,
               READ_REALAMP: BRDA_TABLE,                       # keyed by read id: two pairs on one page (amendment 7)
               READ_REBUILD4: BRDR4_TABLE}                     # keyed by read id: brdr-4's own bests (2026-12-06)
READ_ID_TABLES = tuple(k for k in READ_TABLES if isinstance(k, str))
# The board's current best, per kind and class (amendment 7; CLAUDE.local.md's board shows them apart). A read moves
# the slots its page covered: declared here by read id (the reads so far, and the new tracks'), else the read row's
# "slots", else every slot (the rule before 2026-12-05).
SLOTS = (("built", "clean"), ("built", "crunch"), ("real", "clean"), ("real", "crunch"))
READ_SLOTS = {DAY1: SLOTS, READ_MODEL: SLOTS,
              "brds-1": SLOTS[:2], "brdr-1": SLOTS[:2], "brdr-2": SLOTS[:2], "brdt-1": SLOTS[:2],   # built pages
              "brdr-3": (("built", "clean"),), READ_REBUILD4: (("built", "clean"),),
              READ_SPLIT: (("built", "crunch"),)}                   # brda-1: per class row, ("real", class)
# brd-dyn (2026-12-06; ledger `phase_board_dyn`; its pure core and declaration are `learn/board_dyn.py`): brd-rebuild's
# pipeline with a level stage learned on trusted pairs on top of a frozen C′. Two reads, one a class, each keyed by its
# read id with its own table (the review's amendment 7): brdd-1 (built crunch) against the crunch slot's current best,
# brdd-2 (built clean) against the clean slot's current best when the page is made (brd-rebuild or brd-model). A cell's
# best is the read's first or second entry (ROW_FIRST, ROW_SECOND), resolved per read by `current_bests`.
DYN = "brd-dyn"
READ_DYN_CRUNCH, READ_DYN_CLEAN = "brdd-1", "brdd-2"
DYN_READS = {"crunch": READ_DYN_CRUNCH, "clean": READ_DYN_CLEAN}
DYN_PAIRS = {"crunch": (DYN, MODEL), "clean": (DYN, REBUILD)}     # first over second, as declared (2026-12-06); the
#                                                                   second is the slot's current best at the page (A7)
DYN_SECONDS = {"crunch": (MODEL, SPLIT), "clean": (REBUILD, MODEL)}   # every second a page may meet, per class


def _brdd_table(cls, above_then, unknown_then):
    """One class row's BRDD cells (the plan's BRDD_TABLE, one row a class); bests ROW_FIRST (brd-dyn) or ROW_SECOND
    (the slot's best on the page: unchanged)."""
    return (
        {"code": "BRDD-stopped", "match": {"stopped": True},
         "when": "a coded stop of phase_board_dyn (P1 to P3's tables, or a run stop)",
         "then": "by P1 to P3's tables (DYNP, DYNF, DYNS); no page", "best": ROW_SECOND},
        {"code": "BRDD-held", "match": {"stopped": False, "held": True},
         "when": f"the score holds the {cls} page (brd-dyn decided worse on the held half B: the 90% interval of ln(J0 "
                 "brd-dyn / J0 of the second) wholly above zero and the mean at +0.10 or beyond) and the user has not "
                 "asked to hear it",
         "then": "the effect size by the score goes to the user; no page unless asked. Not an ear result",
         "best": ROW_SECOND},
        {"code": "BRDD-void", "match": {"stopped": False, "held": False, "read": False},
         "when": "the page has under 85% of its first hearings answered",
         "then": "the page is not read; finish it", "best": ROW_SECOND},
        {"code": "BRDD-above", "match": {"stopped": False, "held": False, "read": True, "reading": HEARD_ABOVE},
         "when": f"brd-dyn heard above the {cls} slot's best on the page (the all row, 90%)",
         "then": above_then, "best": ROW_FIRST},
        {"code": "BRDD-unknown", "match": {"stopped": False, "held": False, "read": True, "reading": NOT_KNOWN},
         "when": f"brd-dyn over the {cls} slot's best not known by ear (the all row)",
         "then": unknown_then, "best": ROW_SECOND},
        {"code": "BRDD-below", "match": {"stopped": False, "held": False, "read": True, "reading": HEARD_BELOW},
         "when": f"brd-dyn heard below the {cls} slot's best (the all row)",
         "then": f"dropped for {cls} with its effect size; where the score said closer, the clips and the score are "
                 f"audited first. The {cls} slot is unchanged", "best": ROW_SECOND},
    )


BRDD1_TABLE = _brdd_table(
    "crunch",
    "brd-dyn becomes the current best for crunch built songs (with the home-ground note); brda-1's crunch real-amp row "
    "plays brd-dyn; then one net fitted on all players for the product (the user's D4 call), then T5 (brd-fx)",
    "report the share, its 90% interval, the closeness gap, the power at the interval's upper end and the score beside. "
    "If the share is over 0.5, brda-1's crunch row still plays brd-dyn (a point-estimate routing rule, for a beside "
    "venue only); otherwise crunch keeps its best and route 2 (a learned tone measure) is next. Never 'failed'")
BRDD2_TABLE = _brdd_table(
    "clean",
    "brd-dyn becomes the current best for clean built songs (with the home-ground note); clean routing stays the user's "
    "scope call",
    "report the share, its 90% interval, the closeness gap, the power at the interval's upper end and the score beside; "
    "clean keeps its best (brd-rebuild or brd-model, whichever the page played). Never 'failed'")
BRDD_TABLES = {READ_DYN_CRUNCH: BRDD1_TABLE, READ_DYN_CLEAN: BRDD2_TABLE}
READ_TABLES.update(BRDD_TABLES)                                    # keyed by read id: the second varies by slot (A7)
READ_ID_TABLES = tuple(k for k in READ_TABLES if isinstance(k, str))
READ_SLOTS.update({READ_DYN_CRUNCH: (("built", "crunch"),), READ_DYN_CLEAN: (("built", "clean"),)})


def brdd_states():
    """Every reachable state of one BRDD class row: a stop; the hold; the page's read states (built songs only)."""
    return [{"stopped": True}, {"stopped": False, "held": True}] + [
        {"stopped": False, "held": False, "read": r, "reading": x} for r in (False, True) for x in READINGS]


def brdd_table_problems(table):
    """(Pure.) A BRDD table's guard over its 8 states; a cell's best is the read's first or second entry."""
    return table_problems(table, (ROW_FIRST, ROW_SECOND), brdd_states())


# brd-fx (T5, declared 2026-12-08; ledger `phase_board_fx`; its pure core and declaration are `learn/board_fx.py`): the
# product's preset at 0.7.133 (brd-prod: its route.json with brd-model's gate, time effects off on every board song)
# with reverb, delay and tremolo set from the song. One read, brde-1, keyed by its read id (the review's B4): built
# wet twins and dry controls on one page, the deciding row the pooled two-letter cards at 90%. brd-prod is not a new
# method: it is the product's output, which reproduces each built slot's current best (`PROD_OF`), so a brde-1 cell
# moves a built slot whose best is brd-rebuild (clean) or brd-dyn (crunch) as if that entry were the read's second.
FX, PROD = "brd-fx", "brd-prod"
READ_FX = "brde-1"
FX_PAIR = (FX, PROD)                   # first over second
PROD_OF = {("built", "clean"): REBUILD, ("built", "crunch"): DYN}   # 0.7.133's route per built slot (the parities)
PROD_READS = (READ_FX,)
BRDE_THIN = 8                          # judged two-letter first hearings: under 8, board.power at a true share of 0.8
#                                        is at most 0.5 (0.50 at 8, 0.26 at 6; 40,000 draws, 2026-12-08)
BRDE_HOLD_CITES = ("F47: J0's weighting of effects against tone does not hold across pages",
                   "F70: a 0.02 keep margin gave 3 false keeps of 3 on dry captures")
BRDE_STOPS = ("FXK-none: no effect readable through the stem and the carrier (Phase 1's coded stop)",
              "SET-none: no effect leans better on dev by the score (Phase 2's coded stop)",
              "a technical stop (phase_board_fx_stop: the tail check, a repeat not bit-exact, the render path)")
BRDE_TABLE = (
    {"code": "BRDE-stopped", "match": {"stopped": True},
     "when": "a coded stop of phase_board_fx before the page: " + "; ".join(BRDE_STOPS),
     "then": ("no page; the stop goes to the user naming which effects are unreadable, with the evidence (FXK's rows) "
              "and the next route (a stem that keeps tails); the built slots keep their best"), "best": ROW_SECOND},
    {"code": "BRDE-held", "match": {"stopped": False, "held": True},
     "when": ("the score holds the page: ln(J0 brd-fx / J0 brd-prod) on half B through the true DI against the wet "
              "truth, over the page's two-letter songs without the tremolo-flagged ones (B5: J0 is frame-aligned, so a "
              "tremolo's rate or phase reads as a loss), has its 90% interval wholly above zero and the mean at +0.10 "
              "or beyond, and the user has not asked to hear it"),
     "then": ("the effect size by the score goes to the user with " + " and ".join(BRDE_HOLD_CITES) + ", recommending "
              "the page be sat anyway; no page unless asked. Not an ear result"), "best": ROW_SECOND},
    {"code": "BRDE-void", "match": {"stopped": False, "held": False, "read": False},
     "when": "the page has under 85% of its first hearings answered (board.min_read)",
     "then": "the page is not read; finish it", "best": ROW_SECOND},
    {"code": "BRDE-thin", "match": {"stopped": False, "held": False, "read": True, "thin": True},
     "when": (f"fewer than {BRDE_THIN} two-letter first hearings judged (ranked, not can't-judge): at 8 the board's "
              "power at a true share of 0.8 is 0.5"),
     "then": ("not a read: the counts and the share go to the user; a second page sized from the observed share and "
              "dev's catch rate, or the user decides"), "best": ROW_SECOND},
    {"code": "BRDE-above",
     "match": {"stopped": False, "held": False, "read": True, "thin": False, "reading": HEARD_ABOVE},
     "when": "brd-fx heard above brd-prod on the pooled two-letter cards (the all row, 90%, delete-one-song)",
     "then": ("brd-fx is the current best for built songs with in-plugin effects (B8: the wet truths use Morgan's own "
              "reverb, delay and tremolo, so the setter's grid can reproduce them exactly; the factory prior may be "
              "lusher than records; the read is against off, not against song research; released songs stay unjudged "
              "until the Phase 4 live A/B). The product stage (Phase 4) is planned: song reading wins over research, "
              "and on a conflict the product asks the user (the user, 2026-12-08)"), "best": ROW_FIRST},
    {"code": "BRDE-unknown",
     "match": {"stopped": False, "held": False, "read": True, "thin": False, "reading": NOT_KNOWN},
     "when": "brd-fx over brd-prod not known by ear (the all row)",
     "then": ("brd-fx stays a candidate: the share, its 90% interval, the closeness gap, the power at the interval's "
              "upper end and the split rows (wet, dry, by class, clustered by backing session) to the user; a second "
              "page sized from the observed share, or the user decides. Never 'failed'"), "best": ROW_SECOND},
    {"code": "BRDE-below",
     "match": {"stopped": False, "held": False, "read": True, "thin": False, "reading": HEARD_BELOW},
     "when": "brd-fx heard below brd-prod (the all row)",
     "then": ("dropped as built, with its effect size; the dry row (false-ons) and the wet row (wrong settings) and the "
              "card notes say which lost; that effect's threshold is raised or its setter dropped. Where the score "
              "said closer, the clips and the score are audited first"), "best": ROW_SECOND},
)
READ_TABLES[READ_FX] = BRDE_TABLE                                  # keyed by read id: its second resolves per slot
READ_ID_TABLES = tuple(k for k in READ_TABLES if isinstance(k, str))
READ_SLOTS[READ_FX] = (("built", "clean"), ("built", "crunch"))


def brde_states():
    """Every reachable state of BRDE_TABLE: a stop; the hold; a page not read (any thinness and reading); a read page
    thin (any reading) or not thin with each reading."""
    out = [{"stopped": True}, {"stopped": False, "held": True}]
    for r in (False, True):
        for th in (False, True):
            out += [{"stopped": False, "held": False, "read": r, "thin": th, "reading": x} for x in READINGS]
    return out


def brde_table_problems(table=BRDE_TABLE):
    """(Pure.) BRDE_TABLE's guard over its states; a cell's best is the read's first or second entry."""
    return table_problems(table, (ROW_FIRST, ROW_SECOND), brde_states())


# brd-delay (declared 2026-12-09; ledger `phase_board_delay`; its pure core and declaration are `learn/board_delay.py`):
# the product's preset at 0.7.133 (brd-prod) with the delay block set from the song by a dedicated detector. Its first
# page brdl-1 (the review's B5: the 28 held-out brd-fx page songs when the frozen detector fires on 8 or more of them,
# else fresh songs), a later fresh page brdl-2 (its own deciding row; the pooled row beside at 95%). Keyed by read id;
# brd-prod stands for each built slot's product entry (`PROD_OF`, `prod_second`) as on brde-1. No held cell: the score
# sits beside and never holds the page (brd-fx showed J0 cannot tell the right delay from none).
DELAY = "brd-delay"
READ_DELAY, READ_DELAY_2 = "brdl-1", "brdl-2"
DELAY_PAIR = (DELAY, PROD)             # first over second
PROD_READS = (READ_FX, READ_DELAY, READ_DELAY_2)
BRDL_THIN = BRDE_THIN                  # judged two-letter first hearings: under 8, not a read
BRDL_STOPS = ("DLS-stop: no board read (the held-out read neither fired on enough songs nor showed the merit and "
              "supply for a fresh page); never 'delay cannot be set from the song'",
              "a technical stop of phase_board_delay (a data fault rerun under the unchanged freeze hash, the render "
              "path, a repeat not bit-exact)")
BRDL_TABLE = (
    {"code": "BRDL-stopped", "match": {"stopped": True},
     "when": "no page: " + "; ".join(BRDL_STOPS),
     "then": ("no board read; the part that fell short (time, on/off or level) with its numbers goes to the user; "
              "delay stays as research sets it; the user picks the next effects route. The built slots keep their "
              "best"), "best": ROW_SECOND},
    {"code": "BRDL-void", "match": {"stopped": False, "read": False},
     "when": "the page has under 85% of its first hearings answered (board.min_read)",
     "then": "the page is not read; finish it", "best": ROW_SECOND},
    {"code": "BRDL-thin", "match": {"stopped": False, "read": True, "thin": True},
     "when": (f"fewer than {BRDL_THIN} two-letter first hearings judged (ranked, not can't-judge): at 8 the board's "
              "power at a true share of 0.8 is 0.5"),
     "then": "not a read: the counts and the share go to the user", "best": ROW_SECOND},
    {"code": "BRDL-above", "match": {"stopped": False, "read": True, "thin": False, "reading": HEARD_ABOVE},
     "when": "brd-delay heard above brd-prod on the pooled two-letter cards (the all row, 90%, delete-one-song)",
     "then": ("brd-delay is the current best for built songs where a delay is read (Morgan's own delay in the truth; "
              "released songs stay unjudged). The product stage (Phase 5) is planned; the user's call. Its parity runs "
             "on the stock DIs in force at that time, named in its plan (board_delay.STOCK_RULE)"),
     "best": ROW_FIRST},
    {"code": "BRDL-unknown", "match": {"stopped": False, "read": True, "thin": False, "reading": NOT_KNOWN},
     "when": "brd-delay over brd-prod not known by ear (the all row)",
     "then": ("brd-delay stays a candidate: the share, its 90% interval, the closeness gap, the power at the "
              "interval's upper end and the split rows to the user, who chooses a second page (brdl-2, sized from the "
              "observed share, its supply named) or parks it. Never 'failed'"), "best": ROW_SECOND},
    {"code": "BRDL-below", "match": {"stopped": False, "read": True, "thin": False, "reading": HEARD_BELOW},
     "when": "brd-delay heard below brd-prod (the all row)",
     "then": ("dropped as built, with its effect size; the card notes and the rows (true-on against false-on cards, "
              "right against wrong time, shipped against reduced) say what lost; one evidence-led fix to that part, "
              "then the user decides on a re-read"), "best": ROW_SECOND},
)
for _rid in (READ_DELAY, READ_DELAY_2):
    READ_TABLES[_rid] = BRDL_TABLE                                 # keyed by read id: its second resolves per slot
    READ_SLOTS[_rid] = (("built", "clean"), ("built", "crunch"))
del _rid
READ_ID_TABLES = tuple(k for k in READ_TABLES if isinstance(k, str))


def brdl_states():
    """Every reachable state of BRDL_TABLE: a stop; a page not read (any thinness and reading); a read page thin (any
    reading) or not thin with each reading. No hold: the score sits beside."""
    out = [{"stopped": True}]
    for r in (False, True):
        for th in (False, True):
            out += [{"stopped": False, "read": r, "thin": th, "reading": x} for x in READINGS]
    return out


def brdl_table_problems(table=BRDL_TABLE):
    """(Pure.) BRDL_TABLE's guard over its states; a cell's best is the read's first or second entry."""
    return table_problems(table, (ROW_FIRST, ROW_SECOND), brdl_states())


def prod_second(rid, second, slot, cur):
    """(Pure.) The read's second as seen by a slot: on a brd-prod read (`PROD_READS`), brd-prod stands for the entry
    the product reproduces on that slot (`PROD_OF`) when that entry is the slot's current best; otherwise `second`."""
    if rid in PROD_READS and second == PROD and PROD_OF.get(tuple(slot)) == cur:
        return cur
    return second


def row_best(cell_best, first, second):
    """(Pure.) A cell's "current best after" on a read: ROW_FIRST and ROW_SECOND resolve to the read's first and second
    entries (the BRDD tables); any other value is itself."""
    return first if cell_best == ROW_FIRST else second if cell_best == ROW_SECOND else cell_best


# What T3 does after day one's read, by day one's cell (plan section 5)
T3_BY_DAY1 = {
    "BRD-heard": "the version-2 seal, the real renders, page model-1 and its read go ahead",
    "BRD-void": "wait for day one to be finished",
    "BRD-not-heard": "no read: brd-model's presets and scores stand; the board's change goes to the user first",
    "BRD-inverted": "nothing proceeds; tonight's files are untouched and harmless",
}


def model_states():
    """Every reachable (page read?, the all row's reading, the real row's reading or NO_REAL) state."""
    return [{"read": r, "reading": x, "real": y} for r in (False, True) for x in READINGS
            for y in READINGS + (NO_REAL,)]


def model_table_problems(table=BRDM_TABLE):
    """(Pure.) BRDM_TABLE's guard (amendment 1): `table_problems` over `model_states()`, the current bests
    brd-model and brd-now."""
    return table_problems(table, MODEL_BESTS, model_states())


def table_code(state, table):
    """The one cell a state hits (the guard proves there is exactly one)."""
    got = cells_of(state, table)
    if len(got) != 1:
        raise SystemExit(f"{state} hits {got}")
    return got[0]


def coded_cell(first, second, code, rid=None):
    """(Pure.) The cell a read's code names in its table (`READ_TABLES`), or None. A read keyed by its id (brda-1) is
    looked up in its own table only, never by pair; without `rid` only pair tables are searched."""
    t = READ_TABLES.get(rid) if rid in READ_ID_TABLES else READ_TABLES.get((first, second))
    return next((c for c in t if c["code"] == code), None) if t and code else None


def table_of_read(rid, first=None, second=None):
    """(Pure.) The outcome table a read is coded by: its own (keyed by read id: brda-1's BRDA_TABLE), day one's
    BRD_TABLE, its pair's, else None (an uncoded read: its rows only)."""
    if rid in READ_ID_TABLES:
        return READ_TABLES[rid]
    return BRD_TABLE if rid == DAY1 else READ_TABLES.get((first, second))


def brdp_states():
    """Every reachable state of BRDP_TABLE: the hold; the page's read states with no real card (brdp-1 holds built
    crunch songs only)."""
    return [{"held": True}] + [{"held": False, "read": r, "reading": x, "real": NO_REAL}
                               for r in (False, True) for x in READINGS]


def brdp_table_problems(table=BRDP_TABLE):
    """(Pure.) BRDP_TABLE's guard over its 7 states, the current bests brd-split and brd-model."""
    return table_problems(table, SPLIT_BESTS, brdp_states())


def brdr4_states():
    """Every reachable state of BRDR4_TABLE: the hold; the page's read states with no real card."""
    return [{"held": True}] + [{"held": False, "read": r, "reading": x, "real": NO_REAL}
                               for r in (False, True) for x in READINGS]


def brdr4_table_problems(table=BRDR4_TABLE):
    """(Pure.) BRDR4_TABLE's guard over its 7 states, the current bests brd-rebuild and brd-model."""
    return table_problems(table, REBUILD_BESTS, brdr4_states())


def brda_states():
    """Every reachable state of one BRDA class row: not run; run, with the page read or not, by its reading."""
    return [{"run": False}] + [{"run": True, "read": r, "reading": x} for r in (False, True) for x in READINGS]


def brda_table_problems(table=BRDA_TABLE):
    """(Pure.) BRDA_TABLE's guard over its 7 row states; a cell's best is the row's first or second entry."""
    return table_problems(table, (ROW_FIRST, ROW_SECOND), brda_states())


def brda_row_best(cls, code):
    """(Pure.) The current best a BRDA code leaves on one class row (its pair from REALAMP_ROWS), or None."""
    pair = REALAMP_ROWS.get(cls)
    cell = next((c for c in BRDA_TABLE if c["code"] == code), None)
    if pair is None or cell is None:
        return None
    return pair[0] if cell["best"] == ROW_FIRST else pair[1]


def census_power(counts, tie=CENSUS_TIE, shares=CENSUS_SHARES, draws=POWER_DRAWS, seed=SIM_SEED):
    """Amendment 2's table (numpy): {name: {"n", "tie", "power": {share: power}, "note"}} for each count (clean,
    crunch, ...), at tie rate 0.1 and the shares 0.70, 0.75 and 0.80; the note is amendment 12's "underpowered at n"
    where the power at 0.75 is under 0.5. No bar: the read runs on every usable song."""
    out = {}
    for name, n in counts.items():
        pw = {f"{s:.2f}": (power(n, s, tie, draws, seed) if n >= 3 else 0.0) for s in shares}
        out[name] = {"n": n, "tie": tie, "power": pw,
                     "note": f"underpowered at {n}" if pw[f"{UNDERPOWERED_SHARE:.2f}"] < UNDERPOWERED_POWER else None}
    return out


# --- the render path (amendment 1; zero renders) ---------------------------------------------------------------------
# Every render record, entry, score and page key records `render_path`; a read refuses when what it plays was rendered
# on more than one path. A record with none is "original" (the original plugin through the bounded AU server,
# `knob_ceiling.Renderer`): every sealed record before 2026-12-05. Sealed files are never edited.
RENDER_PATH_ORIGINAL = "original"
# The path this code renders on: Morgan Amps Suite X's record since 2026-12-05 (`morgan_edition.render_path()`:
# {bundle, version, server_sha256}; "original" is a read-only label: no new render selects it, 2026-12-12).
# Sealed records stay "original"; they carry over to X on phase_board_x_parity.
from learn import morgan_edition as _ME  # noqa: E402  (stdlib at import)

RENDER_PATH = _ME.render_path()
RENDER_PATH_FIELDS = ("bundle", "version", "server_sha256")   # a new path's record: the plugin bundle, its version and
#                                                               the render server binary's sha256
RENDER_PATH_RULE = {
    "field": "render_path on every render record, build, entry, plan, score and page key: 'original' or {bundle, "
             "version, server_sha256}; a record with none is 'original' (every sealed record before 2026-12-05; "
             "sealed files are never edited)",
    "guard": "a read refuses unless the Song's build (built songs), the model presets' renders, the searches and the "
             "cards share one path (render_path_refusal over read_path_docs)",
    "x_check": "before any render on Morgan Amps Suite X counts: the sealed true presets and brd-model's presets "
               "through their true DIs (the 16 board and screen crunch songs and 8 clean songs) on X; level, ln J0 "
               "against the stored guitar and the null residual beside the original path's repeat-render spread. "
               "Inside it: sealed songs, scores and records carry over, declared in the ledger. Outside: steps that "
               "read sealed built songs run on the original path with the user's yes for that step, or wait for "
               "those songs rebuilt on X; new builds are built on X from the start",
    "truth_control": "a failed truth control on an old-path song rendered on X is a path mismatch: it goes to the X "
                     "check, it is not a fault stop",
    "pooled_rows": "pooled and beside rows print by path",
    "x_controls": "any control X adds is held at its default, listed, and part of the product's XML",
    "order": "code, T-C's count and the scope pages go ahead now; no render step starts until the X check has run or "
             "the user names the path for that step",
}


def render_path_id(rp):
    """(Pure.) A render path's one-line id: None -> 'original'; a string as given; a dict by RENDER_PATH_FIELDS."""
    if rp is None:
        return RENDER_PATH_ORIGINAL
    if isinstance(rp, str) and rp:
        return rp
    if isinstance(rp, dict) and all(rp.get(k) for k in RENDER_PATH_FIELDS):
        return "|".join(str(rp[k]) for k in RENDER_PATH_FIELDS)
    raise SystemExit(f"a render path is 'original' or {{{', '.join(RENDER_PATH_FIELDS)}}}, not {rp!r}")


def render_path_of(doc):
    """(Pure.) A record's render path id; a record with no `render_path` is 'original'."""
    return render_path_id((doc or {}).get("render_path"))


X_CARRY_KEY = "phase_board_x_carry"     # the ledger's carry-over of sealed "original" records to X (the X check)


def path_carry(entry=None):
    """{old path id: new path id} the ledger's `board` entry declares carried over (`phase_board_x_carry`: the X
    check, phase_board_x_parity, held the sealed records on X). `entry` None: this checkout's ledger. -> dict."""
    if entry is None:
        p = REPO / LEDGER_PATH
        entry = entry_of(p.read_text()) if p.exists() else None
    rec = (entry or {}).get(X_CARRY_KEY) or {}
    if not (rec.get("from") and rec.get("to")):
        return {}
    return {render_path_id(rec["from"]): render_path_id(rec["to"])}


def render_path_refusal(docs, carry=None):
    """Why a read may not go ahead, or None: everything it plays ({label: record}) shares one render path, once the
    ledger's carry-over (`path_carry`; pass `carry` to test) maps a sealed record's path onto the one it carried to."""
    carry = path_carry() if carry is None else carry
    paths = {}
    for label, d in sorted(docs.items()):
        rp = render_path_of(d)
        paths.setdefault(carry.get(rp, rp), []).append(label)
    if len(paths) <= 1:
        return None
    return "a read mixes render paths: " + "; ".join(f"{p}: {', '.join(v[:4])}{' ...' if len(v) > 4 else ''}"
                                                     for p, v in sorted(paths.items()))


def read_path_docs(key, roots):
    """{label: record} of what a page plays, for `render_path_refusal`: the key; under each root, board.json and each
    of the key's entries' entry.json, score.json and clip records of the key's songs (the files that exist)."""
    out = {"key": key}
    names = [n for n in (key.get("names") or [key.get("first"), key.get("second")]) if n]
    tags = sorted({it["tag"] for it in key.get("items") or [] if it.get("tag")})
    for i, root in enumerate(r for r in roots if r is not None):
        files = [(f"board.json@{i}", board_json(root))] + [(f"{n}/entry.json@{i}", entry_json(n, root)) for n in names]
        files += [(f"{n}/score.json@{i}", score_json(n, root)) for n in names]
        files += [(f"{n}/{t}@{i}", clip_paths(n, t, root)[2]) for n in names for t in tags]
        for label, p in files:
            if p.exists():
                out[label] = json.loads(p.read_text())
    return out


def read_path_refusal(key, roots):
    """Why a page's read may not go ahead (it mixes render paths), or None."""
    return render_path_refusal(read_path_docs(key, roots))


# --- the next tracks' declarations (U0; the ledger holds them; tests hold them equal) ---------------------------------
KEY_REBUILD4 = "phase_board_rebuild_page4"
KEY_SPLIT = "phase_board_split"
KEY_REALAMP = "phase_board_realamp"
KEY_SCORECHECK = "phase_board_scorecheck"
KEY_REALAMP_CENSUS = KEY_REALAMP + "_census"
NEXT_KEYS = (KEY_REBUILD4, KEY_SPLIT, KEY_REALAMP, KEY_SCORECHECK)
NEXT_AFTER = "phase_board_rebuild_real_presets"   # the ledger's last key when U0 was declared
NEXT_PLAN = ("handover plans/next-tracks-plan.md (sha256 26ded2ea), its review next-tracks-plan-review.md: PASS WITH "
             "AMENDMENTS, binding amendments 1 to 12")
NEXT_ORDER = ("U0 (amendments 1 and 7)", "C1, the census (zero renders)", "T-B's code (B1, then B2)",
              "T-A's code (A1, then A2 after B1 merged: amendment 9a); T-A's separations, searches and sitting wait "
              "for C1's sealed count (amendment 8)", "no render starts until the X check has run or the user names "
              "the path (amendment 1 f)", "T-D only on the user's yes (amendment 3)")


def _cells(table):
    return {c["code"]: {k: c[k] for k in ("match", "when", "then", "best")} for c in table}


def _later(*keys):
    return {"declared_for_later": list(keys), "read_from": BOARD_REF}


def next_tracks_declarations():
    """{ledger key: body} of the four next-track declarations (U0). Public-safe: no title, band, session or path."""
    tally = ("the move tally, zero renders (amendment 11): EQ bands moved to the limit, the compressor switched on, "
             "input-gain moves of 8 dB or more, brd-rebuild or brd-split against brd-model, by class")
    rebuild4 = {
        "declared": "2026-12-05 (U0); nothing drawn, built, separated, searched or heard for brdr-4; zero renders",
        "after": NEXT_AFTER, "plan": NEXT_PLAN, "order": list(NEXT_ORDER),
        "keys": {"this": KEY_REBUILD4, **_later(KEY_REBUILD4 + "_draw", KEY_REBUILD4 + "_sessions",
                                                KEY_REBUILD4 + "_models", KEY_REBUILD4 + "_preview",
                                                KEY_REBUILD4 + "_plan", KEY_REBUILD4 + "_entry",
                                                READ_KEY_PREFIX + READ_REBUILD4,
                                                READ_KEY_PREFIX + READ_REBUILD4 + "_outcome")},
        "gate": {"board_entry": "brd-rebuild, read brdr-4 (it confirms an existing entry: a drift signal, named)",
                 "product_change": "on a pass, clean songs route to rebuild-then-search (fold 2); the scope is the "
                                   "user's call",
                 "cheapest": "24 clean songs on backing sessions the product's net never saw; about 6.7k renders, 24 "
                             "separations, one sitting of 26 cards; asked again in writing once C1's count is sealed "
                             "(amendment 8): if brda-1's clean row runs with a usable count, brdr-4 runs after "
                             "brda-1's clean cell, otherwise as planned",
                 "next": "BRDR_TABLE (by its pair), with brdr-4's own next text and amendment 10's session split",
                 "end_to_end": "by ear, in the song, against brd-model; the score beside"},
        "names": {"read": READ_REBUILD4, "entry": REBUILD, "pair": list(REBUILD_PAIR), "table": "BRDR_TABLE",
                  "root": "<data>/board-clean4", "code": ["learn/board_backing.py", "learn/board_rebuild4.py",
                                                          "learn/board_rebuild4_run.py"]},
        "songs": "24 clean songs: 4 backing sessions of 6 (the page runs on the sessions that pass, and says so); one "
                 "DI file a song from the 32 clean DI files in seeded order, balanced over the DI's former session "
                 "inside each new session; the true preset a stored clean label of another DI file and player, never "
                 "the label that DI had before, amps 2/2/2 a session; no (DI, label) pair repeats an earlier page's; "
                 "overlap with earlier pages' true presets counted, not excluded",
        "sessions": "a backing session qualifies when its band is in no K3 fold (fold 2 leak-free: "
                    "board_rebuild3.leak_row), it is not S5's or S7's band, not on a sealed list, "
                    "not catalogue metal, not Silent Waves or Drowning, its tracks share one timeline, and it has 6 "
                    "windows of 10 s at least 20 s apart with the backing active on both halves at ACTIVE; the backing "
                    "is the session's tracks without vocals and without any guitar; T-C has first call on sessions "
                    "with usable guitar pairs; one scope card a new session (Keep, Drop: a guitar or voice is heard, "
                    "Drop: broken)",
        "mix": "the truth guitar levelled and placed by board_build.place_mix; a new session's gains from "
               "preset_ladder.ladder_gains at exposure -3 with the DI's former unit's stored draw, layout and "
               "mastering; only the stems change",
        "entry": "brd-rebuild unchanged: X-LANCE stem, C′ fold 2 for every song, the aligned J0 search from "
                 "brd-model's preset on brd-model's amp, 200/16/48; a song whose carrier fails falls back, plays on "
                 "one letter and is counted",
        "read": "two letters, blind, 24 first hearings and 2 repeats, letters balanced within session; the deciding "
                "row all two-letter songs at 90% (delete-one-song); the hold rule unchanged (a hold goes to the user, "
                "it is not a result)",
        "beside": ["by session at 95%", "clustered by session", "by amp", "by the DI's former session",
                   "the five-page pooled clean row, by render path (amendment 1 d)", "the score with its halves",
                   "fallbacks", "the true-preset overlap", tally],
        "brdr_above_text": "amendment 10: the cell prints each session's share and the rows by session; the board line "
                           "names any session not above and claims 'holds off the first session' only for the "
                           "sessions it holds on",
        "render_path": RENDER_PATH_RULE,
        "open": "BRDR_TABLE's BRDR-unknown cell names brd-model as the best after; with the best per class, a brdr-4 "
                "BRDR-unknown would return built clean to brd-model. A2 decides with its own next text (a brdr-4 table "
                "keyed by read id, if needed)",
    }
    split = {
        "declared": "2026-12-05 (U0); no variant screened, nothing drawn, built, searched or heard for brdp-1; zero "
                    "renders",
        "after": NEXT_AFTER, "plan": NEXT_PLAN, "order": list(NEXT_ORDER),
        "keys": {"this": KEY_SPLIT, **_later(KEY_SPLIT + "_screen", KEY_SPLIT + "_draw", KEY_SPLIT + "_plan",
                                             entry_key(SPLIT), READ_KEY_PREFIX + READ_SPLIT,
                                             READ_KEY_PREFIX + READ_SPLIT + "_outcome")},
        "gate": {"board_entry": "the new entry brd-split, read brdp-1",
                 "product_change": "if heard above brd-model, crunch songs get the split preset",
                 "cheapest": "a score screen of about 56 renders picks the variant; then every fresh crunch DI file "
                             "plus reused ones with new true presets, sized to decide (amendment 5)",
                 "next": "BRDP_TABLE", "end_to_end": "by ear, in the song, against brd-model"},
        "names": {"entry": SPLIT, "read": READ_SPLIT, "pair": list(SPLIT_PAIR), "bests": list(SPLIT_BESTS),
                  "rebuilds_di": "cprime-xlance", "code": ["learn/board_split.py", "learn/board_split_run.py"],
                  "note": "-split is already a cell suffix (BRDM-split, BRDS-split, BRDR-split): no BRDP cell ends in "
                          "-split"},
        "table": {"order": [c["code"] for c in BRDP_TABLE], "cells": _cells(BRDP_TABLE),
                  "guard": "brdp_table_problems over 7 states (the hold; read? by reading, no real card): each hits "
                           "exactly one cell, every cell reached, codes unique, the best brd-split or brd-model"},
        "variants": {"V1": "searched: the amp EQ (9 bands, 2 filters), the cab's mic position, distance, right level "
                           "and right-cab switch, rooms, mic types; held at the start (brd-model's preset, the gate as "
                           "choose_start sets it): input gain, the amp's knobs and switches, pedals, gate. The default",
                     "V1'": "the mirror: searched input gain, the amp's knobs and switches, pedals, gate; held EQ, cab, "
                            "rooms, mics; step1_only at a budget of 200 (amendment 4)",
                     "rejected": {"V2": "not first: the tone stack sits before the drive", "V3": "a made-up weight",
                                  "EQ only": "drops the cab and mics", "start elsewhere": "more code, no reason"},
                     "budgets": "200/16/48 for V1; V1' step 1 only, 200",
                     "copy_path": "with a space set, step 1 runs the copy path and the record says so (amendment 9 d)"},
        "screen": {"songs": "the 14 searched crunch songs of the board and the screen; the two brd-rebuild fallbacks "
                            "excluded and counted",
                   "composites": "brd-model with brd-rebuild's linear block, and brd-model with brd-rebuild's gain "
                                 "block, each through the true DI, J0 against the true guitar on half B; the "
                                 "composites transplant blocks that were fitted together, so the screen measures "
                                 "which block of the joint answer helps through the true DI: an approximation, for a "
                                 "pick only",
                   "statistic": "per composite ln(J0 composite / J0 brd-model) on half B, its 90% jackknife over songs",
                   "decided": "the interval wholly on one side of zero and the mean at +-0.10 or beyond",
                   "rule": ["1. linear block decided worse and gain block not: V1'",
                            "2. gain block decided worse and linear block not: V1",
                            "3. both decided worse: neither; a decision agent picks among V1, V1' and dropping "
                            "brd-split, with the numbers",
                            "4. gain block decided better and linear block not: V1'", "5. otherwise: V1"],
                   "printed": ["both rows", tally], "never": "a result: it only picks the variant"},
        "songs": "every fresh crunch DI file, then reused crunch DI files with new true presets (a label of another "
                 "DI file and player; no (DI, label) pair repeats an earlier page's; new sections of the stored "
                 "lender session), to about T-A's count; the power at the count reached is printed (amendment 5). All "
                 "on one stored lender session (declared privately); fold 2 for all, leak_row clean for every drawn "
                 "song (amendment 9 b)",
        "read": "brd-split against brd-model, two letters, blind, 2 repeats, the hold rule unchanged",
        "accept": "the entry is named brd-split with rebuilds_di 'cprime-xlance'; a fallback plays on one letter; "
                  "every held key of every answer equals the start's",
        "render_path": RENDER_PATH_RULE,
    }
    realamp = {
        "declared": "2026-12-05 (U0); the census is C1, zero renders and zero downloads; nothing built, searched or "
                    "heard for brda-1",
        "after": NEXT_AFTER, "plan": NEXT_PLAN, "order": list(NEXT_ORDER),
        "keys": {"this": KEY_REALAMP, **_later(KEY_REALAMP_CENSUS, KEY_REALAMP + "_intake", KEY_REALAMP + "_build",
                                               KEY_REALAMP + "_scope", KEY_REALAMP + "_plan",
                                               READ_KEY_PREFIX + READ_REALAMP,
                                               READ_KEY_PREFIX + READ_REALAMP + "_outcome")},
        "gate": {"board_entry": "brd-rebuild's clean real row and brd-split's crunch real row, read brda-1; the census "
                                "makes no entry, it decides whether the row can exist",
                 "product_change": "with brdr-4, it settles whether clean routing reaches real recordings",
                 "cheapest": "the census is zero renders and zero downloads; then about 275 renders a song, no build "
                             "renders",
                 "next": "the count and its power table to the orchestrator (no bar, amendment 2); then BRDA_TABLE",
                 "end_to_end": "by ear: each preset through the true DI in the real backing, against the real amp "
                               "track in the same backing"},
        "names": {"read": READ_REALAMP, "rows": {k: list(v) for k, v in REALAMP_ROWS.items()},
                  "table": "BRDA_TABLE, keyed by the read id (amendment 7): a brda-1 code never resolves through "
                           "BRDR_TABLE", "root": "<data>/board-realamp", "census": "<data>/board-realamp/census.json",
                  "code": ["learn/board_realamp.py", "learn/board_realamp_run.py"]},
        "table": {"order": [c["code"] for c in BRDA_TABLE], "cells": _cells(BRDA_TABLE),
                  "row_bests": [ROW_FIRST, ROW_SECOND],
                  "guard": "brda_table_problems over 7 row states (not run; run, read? by reading): each hits exactly "
                           "one cell, every cell reached, codes unique",
                  "no_hold": "nothing on the card came from the search"},
        "census": {"tiers": {"label": "the label table's parts (docs/label-table-parts.json)",
                             "held13": "the kept parts of the older held-out sets 1 to 3",
                             "set45": "the kept parts of sets 4 and 5: counted in their own tier, unspent until the "
                                      "user says yes (the orchestrator's call, 2026-12-05)"},
                   "rules": ["one guitar part: its DI and at least one real amp or mic track of the same take (the "
                             "stored waveform test; the lag recorded)", "class clean or crunch",
                             "a 10-s window with the DI active on both halves at ACTIVE and the vocal tracks silent "
                             "(board_realamp.VOCAL_RULE, bleed-relative; the count with the vocals left to the scope "
                             "page printed beside)",
                             "a free multitrack source with its backing tracks on disk",
                             "not on a sealed list (V-real, the reserve, NS, R1, ladder-ear sitting 2, the route-3 "
                             "fresh draw): the overlap is zero",
                             "not released into training (cc_pool.refuse_test: the user's rule of 2026-10-28, never a "
                             "test again; the count if allowed printed beside)",
                             "not Silent Waves or Drowning, not catalogue metal, not on the plan's left-out list",
                             "a C′ fold that saw neither its DI nor its session",
                             "no label of its amp track in brd-model's training rows; seen_by recorded (brd-model, the "
                             "separator's training membership where known, the board's lender sessions, earlier "
                             "held-out uses)", "at most GROUP_MAX songs a session"],
                   "no_bar": "amendment 2: no song bar; brda-1 runs on every usable song in each class; the count's "
                             "output is census_power at the count (shares 0.70, 0.75, 0.80; tie 0.1) for clean and "
                             "crunch; an underpowered count goes to the user with that table (more songs or T-D)",
                   "folds": "amendment 6: C′ folds 1 and 3 pinned by sha256 (board_rebuild.NETS_REAL), re-EQ none, as "
                            "fold 0's; before relying on them the fit records are checked that no checkpoint was "
                            "chosen on its own held-out bands; the count is printed with and without folds 1 and 3, "
                            "and by fold; brda-1 prints a fold-2-only row beside",
                   "public": "census.json stays private; the ledger holds its sha256 and counts only"},
        "song": "the part's amp tracks summed at their recorded balance, placed at the board's exposure (3 dB under "
                "everything else) in its own session's other tracks, the session's other guitars as recorded and no "
                "vocal track, mastered as every board song: Song = master(backing + the placed amp track); the sum "
                "before mastering equals backing plus the placed amp track to 1e-6 (amendments 7, 9 c); the "
                "session's own balance printed beside; a Song-only scope page by the user, then the set is sealed",
        "card": "each preset through the true DI, moved by the measured lag, levelled to the amp track, placed in the "
                "exact backing, through the same master as the Song; nothing on the card came from the search",
        "entries": "the song file only: X-LANCE stem, brd-model by the product path, then brd-rebuild (clean) or "
                   "brd-split (crunch) through the C′ fold leak-free for that song (fold 2 where it is)",
        "rows": "deciding: clean (brd-rebuild over brd-model) and crunch (brd-split over brd-model), each at 90%, no "
                "hold; the crunch row runs only on BRDP-above or BRDP-unknown with the share over 0.5 (else "
                "BRDA-none); beside: J0 through the true DI against the amp track on half B, clustered by band, by "
                "source, by fold, the fold-2-only row, seen_by, bleed",
        "residuals": "printed with every row: live sessions' bleed of the real amp in the backing narrows the gap; the "
                     "separator may have trained on these sessions, which helps the rebuild route more than brd-model",
        "clean_routing": [{"when": w, "to_user": t} for w, t in CLEAN_ROUTING],
        "render_path": "the Song involves no render; the searches and the cards share one path (RENDER_PATH_RULE)",
    }
    scorecheck = {
        "declared": "2026-12-05 (U0), by name only; nothing built or run. T-D starts only after the user answers "
                    "decision 4 (whether a row 'by the measure' may move the board) or asks for it (amendment 3 a): "
                    "until then it feeds no entry",
        "after": NEXT_AFTER, "plan": NEXT_PLAN,
        "keys": {"this": KEY_SCORECHECK, **_later(KEY_SCORECHECK + "_records", READ_KEY_PREFIX + READ_SCORECHECK,
                                                  READ_KEY_PREFIX + READ_SCORECHECK + "_outcome")},
        "gate": {"board_entry": "none by itself; it would unblock a real-song row for brd-rebuild and brd-split where "
                                "no true DI exists, once the user rules a row by the measure may move the board",
                 "product_change": "none by itself", "cheapest": "a zero-render pass over stored records, then 116 "
                                                                 "renders",
                 "next": "BRDQ_TABLE, in learn/board_scorecheck.py (unit D1)",
                 "end_to_end": "no: its read is a score; on real songs it reads 'by the measure', never 'heard'"},
        "names": {"read": READ_SCORECHECK, "table": "BRDQ_TABLE in learn/board_scorecheck.py (unit D1)",
                  "code": ["learn/board_scorecheck.py", "learn/board_scorecheck_run.py"]},
        "primary_row": {"row": "ts-hand|matched-4|stem",
                        "why": "fixed before any validation number; ts-both's higher rho on the brd-search screen was "
                               "seen and passed over because ts-embed is brd-model's own feature (amendment 3 f)"},
        "follows": "BRDQ-follows needs a_m and a_r each decided above 0.5 (90% jackknife) and pooled agreement above "
                   "0.5; the side-balanced lean printed beside; the power of a_m at its count printed (amendment 3 b)",
        "d1": "independent of the carrier; shares the stem target (amendment 3 c); scored on the same renders against "
              "the true guitar as well as the stem on the built songs, the difference in lean pricing the shared "
              "target (amendment 3 d); T-C's usable songs with both entries searched join the validation (3 e)",
        "d2": "beside only, or dropped; no step depends on it",
    }
    return json.loads(json.dumps({KEY_REBUILD4: rebuild4, KEY_SPLIT: split, KEY_REALAMP: realamp,
                                  KEY_SCORECHECK: scorecheck}, ensure_ascii=False))


def model_page_refusal(day1_code):
    """(Pure.) Why page model-1 (and the version-2 seal and the real renders) may not go ahead, or None: day one's
    read.json must hold BRD-heard."""
    if day1_code == "BRD-heard":
        return None
    return f"day one read {day1_code!r}, not BRD-heard: {T3_BY_DAY1.get(day1_code, 'day one is not read yet')}"


def recipe_rows(cards, first, second):
    """(Pure apart from the interval helpers.) Beside, never deciding: the real songs by their card's carrier recipe
    (each real card's "recipe"), one row a recipe, songs as the clusters."""
    use = [c for c in cards if not c.get("repeat") and c.get("heard") and c["kind"] == "real"]
    return {r: _row([c for c in use if (c.get("recipe") or "none recorded") == r], first, second, "tag")
            for r in sorted({c.get("recipe") or "none recorded" for c in use})}


def real_cards(cards):
    """(Pure.) The real songs on the page (the model-1 audit's correction 1): first hearings of real songs, every card
    shown, counted apart from the judged ones (`heard`), the can't-judge marks and the unanswered. -> {"on_page",
    "judged", "cant_judge", "unanswered", "label"}; "label" is NO_REAL only when no real card was on the page."""
    fh = [c for c in cards if not c.get("repeat") and c.get("kind") == "real"]
    judged = sum(1 for c in fh if c.get("heard"))
    cj = sum(1 for c in fh if not c.get("heard") and c.get("cant_judge"))
    un = len(fh) - judged - cj
    if not fh:
        label = NO_REAL
    elif cj == len(fh):
        label = f"{len(fh)} real songs on the page, all can't-judge"
    else:
        label = f"{len(fh)} real songs on the page: {judged} judged, {cj} can't-judge, {un} unanswered"
    return {"on_page": len(fh), "judged": judged, "cant_judge": cj, "unanswered": un, "label": label}


def _real_count(rows, real):
    """The real songs on the page: `real_cards`' count when given, else (an older caller) the real row's cards."""
    if real is not None:
        return real["on_page"]
    return (rows.get("real") or {}).get("cards") or 0


def real_state(rows, real=None):
    """(Pure.) The real row's state: its reading when a real card was judged; NOT_KNOWN when real cards were on the
    page but none was judged (correction 1: never NO_REAL then); NO_REAL only when no real card was on the page.
    real: `real_cards(cards)` (None: an older caller, the rows alone)."""
    if rows.get("real"):
        return rows["real"]["reading"]
    return NOT_KNOWN if _real_count(rows, real) else NO_REAL


def page2_trigger(rows, read, real=None):
    """(Pure.) The board's page-2 trigger, on the rows (amendment 2): the page read, the built row heard above and the
    real row (real songs on the page) not known by ear. The model-1 audit's correction 2: "real songs on the page"
    counts every real card shown, can't-judge and unanswered included (`real_cards`), so a page whose real cards were
    all can't-judge fires it. real: `real_cards(cards)` (None: an older caller, the rows alone).
    -> {"trigger", "why", "records"}."""
    b = (rows.get("built") or {}).get("reading")
    n = _real_count(rows, real)
    r = real_state(rows, real)
    if not read:
        why = "the page is not read"
    elif not n:
        why = "no real song on the page: there is no real row to check"
    else:
        why = f"built row {b or 'not on the page'}, real row {r}" + (f" ({real['label']})" if real else "")
    hit = bool(read) and b == HEARD_ABOVE and n > 0 and r == NOT_KNOWN
    return {"trigger": hit, "why": why, "records": PAGE2["records"] if hit else None}


def two_group_power(n1, s1, t1, n2, s2, t2, draws=POWER_DRAWS, seed=SIM_SEED):
    """The share of `draws` simulated reads of n1 + n2 songs, the first group preferring the first entry with chance
    s1 (ties at rate t1), the second with s2 (t2), read "heard above" by the declared rule over all of them
    (`ladder_ear.sim_prefs`, `sim_read`, as `power`). numpy."""
    import numpy as np

    from learn import ladder_ear as LE

    rng = np.random.default_rng(seed)
    parts = [LE.sim_prefs(rng, draws, n, s, t) for n, s, t in ((n1, s1, t1), (n2, s2, t2)) if n]
    return float(LE.sim_read(np.concatenate(parts, 1))["above"].mean())


def _fit(share, tie):
    return min(max(share, tie / 2), 1.0 - tie / 2)


def home_ground_chance(built, real, draws=POWER_DRAWS, seed=SIM_SEED, n_real=None, real_tie=None):
    """The D5 note's number (amendment 3): the simulated chance that the all row reads "heard above" from the home
    ground alone, with the built share at its observed value (and tie rate) and the real share at 0.5 (at the real
    row's tie rate, 0 where no real card was judged), on the page's own song counts. n_real (the model-1 audit's
    correction 3): the real songs on the page, can't-judge included (`real_cards`' on_page); None: the real row's
    judged count (an older caller). real_tie: a given real tie rate in place of the observed one. draws 0: not
    simulated."""
    nb = (built or {}).get("cards") or 0
    judged = (real or {}).get("cards") or 0
    nr = judged if n_real is None else n_real
    out = {"chance": None, "n_built": nb, "n_real": nr, "real_share": 0.5, "draws": draws, "seed": seed}
    if not nb or (built or {}).get("share") is None:
        return {**out, "note": "no built song heard"}
    tb = built["ties"] / nb
    tr = real_tie if real_tie is not None else (real["ties"] / judged if judged else 0.0)
    sb = _fit(built["share"], tb)
    out.update({"built_share": sb, "built_tie": tb, "real_tie": tr})
    if not draws:
        return {**out, "note": "not simulated (draws 0)"}
    if nb + nr < 3:
        return {**out, "note": "under 3 songs"}
    return {**out, "chance": two_group_power(nb, sb, tb, nr, 0.5, tr, draws, seed)}


def _brief(r):
    return None if r is None else {k: r.get(k) for k in ("cards", "share", "lo90", "hi90", "reading", "above", "ties",
                                                         "below")}


def d5_note(rows, sim_draws=POWER_DRAWS, seed=SIM_SEED, real=None):
    """(Pure apart from the simulation.) The D5 note, in the report of every BRDM cell, descriptive, changing no cell
    (amendment 3): the contamination; the built and real rows' shares and intervals; the real row by recipe; the
    simulated chance of a false "heard above" from the home ground alone; the exam's ear prior (and the score's).
    real: `real_cards(cards)` (the model-1 audit's corrections 1 and 3): the real songs on the page are counted with
    their can't-judge cards, so `real_on_page` is true whenever a real card was shown, the case is never NO_REAL then,
    and the home-ground chance simulates the real songs on the page at 0.5 (where none was judged, so no real tie rate
    is seen: at tie 0, with the chance at each of D5_REAL_TIES beside). None: an older caller, the rows alone."""
    built, rrow = rows.get("built"), rows.get("real")
    case = real_state(rows, real)
    n = _real_count(rows, real)
    byr = rows.get("real_by_recipe") or {}
    xl_only = case == HEARD_ABOVE and (byr.get(CARRIER_MOISES) or {}).get("reading") != HEARD_ABOVE
    if n and not rrow and real is not None:
        says = D5_NONE_JUDGED.format(n=n, cj=real["cant_judge"], un=real["unanswered"])
    else:
        says = D5_SAYS[case]
    if xl_only:
        says += " " + D5_XLANCE_ONLY
    hg = home_ground_chance(built, rrow, sim_draws, seed, n_real=None if real is None else n)
    if real is not None and n and not rrow and hg.get("chance") is not None:
        hg["chance_by_real_tie"] = {str(t): home_ground_chance(built, None, sim_draws, seed, n, t)["chance"]
                                    for t in D5_REAL_TIES}
    out = {"contamination": MODEL_CONTAMINATION, "real_on_page": n > 0, "real_case": case, "says": says,
           "built": _brief(built), "real": _brief(rrow), "real_by_recipe": {k: _brief(v) for k, v in byr.items()},
           "home_ground": hg, "xlance_only": xl_only,
           "exam_ear_prior": EXAM_EAR_PRIOR, "exam_score_prior": EXAM_SCORE_PRIOR, "changes_no_cell": True}
    if real is not None:
        out["real_cards"] = real
    return out


def entry_outcome(cards, n_first, first, second, table, sim_draws=POWER_DRAWS):
    """(Pure apart from the simulations, numpy, which run only where they report.) Any later read of `first` over
    `second` coded by `table`: day one's body made general (`day1_outcome` and `BRD_TABLE` unchanged). The state is
    (page read?, the all row's reading, the real row's reading or NO_REAL); a table's cells match on their keys only, so
    `BRD_TABLE` reads here exactly as in `day1_outcome`. Beside the rows: the real songs by carrier recipe, the page-2
    trigger (every read cell), the power at the interval's upper end where the all row is not known by ear, and for a
    BRDM table the D5 note. The real state is `real_state` on `real_cards` (the model-1 audit's corrections): NO_REAL
    only when no real card was shown, NOT_KNOWN when real cards were shown but none judged; the count goes in
    "real_cards". sim_draws 0 skips every simulation (reported so)."""
    got, need = answered(cards), min_read(n_first)
    rows = read_rows(cards, first, second)
    rows["real_by_recipe"] = recipe_rows(cards, first, second)
    row, real = rows["all"], real_cards(cards)
    state = {"read": got >= need, "reading": row["reading"] if row else NOT_KNOWN, "real": real_state(rows, real)}
    code = table_code(state, table)
    cell = next(c for c in table if c["code"] == code)
    report = {k: (row or {}).get(k) for k in ("share", "lo90", "hi90", "closeness_gap", "j0_mean")}
    if state["read"] and state["reading"] == NOT_KNOWN:
        report.update(not_heard_power(row, draws=sim_draws) if sim_draws else
                      {"power_at_hi90": None, "power_n": (row or {}).get("cards") or 0, "power_tie": None,
                       "power_note": "not simulated (sim_draws 0)"})
    out = {"code": code, "then": cell["then"], "best": cell["best"], "answered": got, "min_read": need,
           "first_hearings": n_first, "cant_judge": cant_judge(cards), "unanswered": unanswered(cards), "rows": rows,
           "report": report, "state": state, "real_cards": real, "page2": page2_trigger(rows, state["read"], real)}
    if all(c["code"].startswith("BRDM-") for c in table):
        out["d5_note"] = d5_note(rows, sim_draws, real=real)
    return out


MODEL_SONGS = {
    "entry": "every live song of board version 1 and the pending real songs (`with_pending`): 15 built (12 open, 3 "
             "spares) and 7 real, frozen in the ledger before any board render",
    "read": "one page over every open song of board version 2 both entries cover: the 12 open built songs and the real "
            "songs the user keeps, each once, and 2 repeats (one clean, one crunch); 2 letters, blind",
    "deciding_row": "all",
    "beside": ["built", "real", "clean", "crunch", "real_by_artist", "real_by_recipe", "by_lender_session", "half_A",
               "half_B", "the repeats", "the listening device", "the score on built songs (half B held; the model "
               "reads half A)"],
    "no_real": "if no real song survives the real scope page, the page runs on the 12 built songs with the same table "
               "and the D5 note says no real song was heard",
    "downloads": "not in T3's read: they join later as version 3, their first read reported apart",
}
MODEL_COUNTS = {
    "model_path_runs": 22, "built_songs": 15, "real_songs": 7, "renders_per_run": 12,
    "renders": {"model_path": 264, "built_clips": 30, "real_clips": 28, "total": 322},
    "mps_separations": {"model_path": 29, "excerpt_rule": 7, "total": 36},
    "loudar_runs": {"tonight": 14, "more_if_moises_up_to": 7},
    "cards": {"scope_up_to": 14, "read_first_hearings_up_to": 19, "repeats": REPEATS},
    "headless_agent_runs": 0,
    "rates": "measured: a model-path run 46 to 66 s (the exam's 41 runs); board renders 32 in about 30 s a shard; "
             "LOUDAR 59 s per 4.5-s clip, 116.8 s on the authors' 10.96-s clip",
}


def model_declaration():
    """`phase_board_model`'s code-built part (the ledger holds it; a test holds them equal)."""
    d = {"keys": {"this": KEY_MODEL, "declared_for_later": list(MODEL_KEYS[1:]), "read_from": BOARD_REF},
         "names": {"entry": MODEL, "read": READ_MODEL, "pair": list(MODEL_PAIR), "letters": MODEL_LETTERS,
                   "board_version": MODEL_BOARD_VERSION, "no_real": NO_REAL, "carriers": list(REAL_CARRIERS)},
         "entry": MODEL_RECIPE_V1, "model_data": {"files": MODEL_DATA_V1, "nets": MODEL_NET,
                                               "rule": "plan.json holds each file's sha256 and is hashed into "
                                                       f"{KEY_ENTRY_MODEL}; collect refuses if any changed between "
                                                       "the first run and the last"},
         "songs": MODEL_SONGS,
         "table": {"order": [c["code"] for c in BRDM_TABLE],
                   "cells": {c["code"]: {"match": c["match"], "when": c["when"], "then": c["then"], "best": c["best"]}
                             for c in BRDM_TABLE},
                   "bests": list(MODEL_BESTS),
                   "guard": "model_table_problems: every reachable (page read?, the all row's reading, the real row's "
                            "reading or 'no real songs') state hits exactly one cell, every cell is reached, codes "
                            "unique, every current best brd-model or brd-now; tested, and tested to fail on a removed "
                            "cell or a doubled code"},
         "page2": PAGE2, "d5_note": {"contamination": MODEL_CONTAMINATION, "exam_ear_prior": EXAM_EAR_PRIOR,
                                     "exam_score_prior": EXAM_SCORE_PRIOR, "says": D5_SAYS,
                                     "xlance_only": D5_XLANCE_ONLY,
                                     "home_ground": "the simulated chance that the all row reads heard above with the "
                                                    "real share at 0.5 and the built share at its observed value "
                                                    "(two groups, the page's own counts and tie rates, seed "
                                                    f"{SIM_SEED}, {POWER_DRAWS} draws)",
                                     "changes_no_cell": True},
         "after_day1": T3_BY_DAY1,
         "excerpts": EXCERPT_RULE, "real_scope": {"answers": [list(a) for a in REAL_SCOPE_ANSWERS],
                                                  "rule": REAL_SCOPE_RULE},
         "moises": MOISES_RULE_V1, "carrier": CARRIER_RULE, "confounds": list(REAL_CONFOUNDS),
         "counts": MODEL_COUNTS, "schemas": MODEL_SCHEMAS}
    return json.loads(json.dumps(d))


KEY_MODEL_AMEND = KEY_MODEL + "_amendment"   # the latest declaration of brd-model's entry (2026-11-30, after #670)
MODEL_DECLARATIONS = (KEY_MODEL, KEY_MODEL_AMEND)   # in order: the latest present one holds the entry and its data
MODEL_AMEND_NOTE = (
    "brd-now ran at plugin 0.7.129 (main 621ebe6d). 0.7.129 and 0.7.130 differ only in where the model path's input "
    "level comes from (its training inputs, else the sealed record that reproduces them exactly); brd-now's research "
    "route never reads it, so brd-now stands as sealed")
MODEL_AMEND_SKIPPED = (
    "the adopted model's sha256 in the record's key (the reviewer's non-binding extra): the key is product_path's, so it "
    "needs a second product PR; adopted-model.json's sha256 is frozen in plan.json's model data already")


def model_amendment():
    """`phase_board_model_amendment`'s code-built part (the ledger holds it; a test holds them equal): the entry at main
    d0f6f87b (0.7.130), the input level's record in the model data, the C3-cabS hold state frozen in plan.json."""
    d = {"keys": {"this": KEY_MODEL_AMEND, "amends": KEY_MODEL, "read_from": BOARD_REF,
                  "rule": "the runner reads the latest declaration present (`latest_model_declaration`)"},
         "entry": MODEL_RECIPE,
         "model_data": {"files": MODEL_DATA, "nets": MODEL_NET, "hold_state": {"key": MODEL_HOLD_KEY, **MODEL_HOLD},
                        "input_lufs": MODEL_INPUT_LUFS,
                        "rule": "plan.json holds each file's sha256, the hold state's and each seed's net's, and is "
                                f"hashed into {KEY_ENTRY_MODEL}; plan refuses an input-level record other than "
                                "input_lufs' sha256; collect refuses if any changed between the first run and the last"},
         "changes": {"main_commit": [MODEL_MAIN_COMMIT_V1, MODEL_MAIN_COMMIT],
                     "plugin_version": [MODEL_PLUGIN_VERSION_V1, MODEL_PLUGIN_VERSION],
                     "model_data_added": ["input_lufs", MODEL_HOLD_KEY]},
         "note": MODEL_AMEND_NOTE, "skipped": MODEL_AMEND_SKIPPED}
    return json.loads(json.dumps(d))


def latest_model_declaration(entry):
    """(Pure.) The latest brd-model declaration in a ledger `board` entry: (key, record), or (None, None)."""
    for k in reversed(MODEL_DECLARATIONS):
        if isinstance((entry or {}).get(k), dict):
            return k, entry[k]
    return None, None


# --- leaks and the reads log ---------------------------------------------------------------------------------------------

PATH_PATTERNS = (r"~/", r"/Users/", r"/private/", r"/tmp/", r"ndsp-presets", r"\bPF/", r"gtr-board", r"gtr-q",
                 r"\.wav\b", r"\.npy\b", r"\.npz\b", r"\.mp4\b", r"\.m4a\b", r"\.flac\b", r"\.xml\b",
                 r"\w+_Full/", r"DI\.wav", r"@\d+(\.\d+)?#", r"\bsets-1-2/", r"\bset5/", r"\bcambridge/",
                 r"\bgoat/", r"\bitem_\d+", r"\b[0-9a-f]{13,}\b", r"\"settings\"\s*:", r"\"select\"\s*:")


def leaks(text, words=(), patterns=PATH_PATTERNS):
    """(Pure.) What in `text` must not be public: each of `words` found (case-insensitive: a built song's made-up
    title, a tag's source key, an entry name on a blind page) and each pattern hit (paths, audio and data files, part
    keys, long hashes, preset settings). -> sorted [hit]."""
    low = text.lower()
    out = {w for w in words if w and w.lower() in low}
    for p in patterns:
        for m in re.finditer(p, text):
            out.add(m.group(0))
    return sorted(out)


def append_read(row, root=None):
    """Append one row to reads.jsonl (append-only; the time stamped here)."""
    p = reads_log(root)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f:
        f.write(canon({**row, "time": time.strftime("%Y-%m-%d %H:%M:%S")}) + "\n")


def read_log(root=None):
    p = reads_log(root)
    return [json.loads(ln) for ln in p.read_text().splitlines() if ln.strip()] if p.exists() else []


def read_once_refusal(rows, rid):
    """(Pure.) A read is made once: why not, or None."""
    if any(r.get("read") == rid and r.get("event") == "read" for r in rows):
        return f"read {rid} was read already: a page is read once"
    if not any(r.get("read") == rid and r.get("event") == "page" for r in rows):
        return f"read {rid} has no page in reads.jsonl"
    return None


# --- U1: the inventory (zero renders, no judge value) ---------------------------------------------------------------------

# The C3r models whose training rows saw a DI, named as their runs are (`pipeline_fix.ft_name` at the declared lr and
# cap): the all-labels pair `<base>` (the adopted product model is "C3r-all"), the fold models `<base>-k<k>`, and the
# inner runs `<base>-k<k>-inner`, for both arms.
C3R_ARMS = ("all", "ctl")
C3R_FOLDS = 4
LADDER_EXPOSURE = "-3"                 # the lender mix: the target 3 dB under everything else, no other guitar (xlnoG@-3)


def model_names(base):
    """(Pure.) Every C3r run of one base: (name, k, inner)."""
    out = [(base, None, False)]
    for k in range(C3R_FOLDS):
        out += [(f"{base}-k{k}", k, False), (f"{base}-k{k}-inner", k, True)]
    return out


def models_of(ents, di, bases, split):
    """(Pure on C3r's rotation entries.) The C3r runs whose training rows hold a unit on DI file `di` (any unit sharing
    the DI identity). bases: {arm: base name}; split: `full_controls_c3r.split`. -> sorted names."""
    out = set()
    for arm, base in bases.items():
        for name, k, inner in model_names(base):
            tr = split(ents, k, inner, arm)[0]
            if any(("di", di) in e["ids"] for e in tr):
                out.add(name)
    return sorted(out)


def scope_of(unit, di, unit_verdicts, unit_out, di_verdicts):
    """(Pure.) A unit's scope verdict: "drop" when either page did not keep it (the unit page's `out` list, or its DI
    file not kept on the DI page), "keep" when a page kept it, else None (not asked)."""
    u, d = unit_verdicts.get(unit), di_verdicts.get(di)
    if unit in unit_out or (u is not None and u != "keep") or (d is not None and d != "keep"):
        return "drop"
    return "keep" if "keep" in (u, d) else None


def sealed_of(rec, lists):
    """(Pure.) The sealed lists a pool unit is on, by name (SEALED_LISTS' order). rec: {unit, di, band, group};
    lists: {"ladder-ear sitting 2": units, "route-3 fresh draw": DI files, "V-real": bands, "reserve": DI files,
    "NS": {"bands", "sessions"}}."""
    out = []
    if rec["unit"] in lists["ladder-ear sitting 2"]:
        out.append("ladder-ear sitting 2")
    if rec["di"] in lists["route-3 fresh draw"]:
        out.append("route-3 fresh draw")
    if rec.get("band") in lists["V-real"]:
        out.append("V-real")
    if rec["di"] in lists["reserve"]:
        out.append("reserve")
    ns = lists["NS"]
    if rec.get("band") in ns["bands"] or rec.get("group") in ns["sessions"]:
        out.append("NS")
    return out


def group_who(set_, prt):
    """(Pure.) A unit's group (its session; GOAT's player) and who (its band; GOAT's player)."""
    band = prt.get("band")
    if set_ == "goat":
        return band, band
    return prt["di"].rsplit("/", 1)[0], band


def label_rows(lab, unit_info, sealed_units):
    """(Pure.) The true-preset pool from `ladder_ear.labels`: {(unit, amp): label} -> [{unit, amp, cls, cluster, who,
    band, source, key, sha}], only labels of the board's sets (GOAT, BKS, the panel: a tone a real amp once had), of
    clean or mild-crunch units (no heavy true preset), not on a sealed list and not dropped on a scope page.
    unit_info: {unit: pool record}; sealed_units: units on a sealed list. -> (rows, {reason: count})."""
    rows, left = [], {}
    for (u, amp), lb in sorted(lab.items()):
        info = unit_info.get(u)
        why = None
        if info is None or info["set"] not in SETS:
            why = "a label outside GOAT, BKS and the panel"
        elif info["cls"] not in CLASSES:
            why = "a label of no class"
        elif info["cls"] == "crunch" and not info["mild"]:
            why = "a label of crunch over its set's median drive"
        elif u in sealed_units:
            why = "a label of a unit on a sealed list"
        elif info.get("scope") == "drop":
            why = "a label of a unit not kept on a scope page"
        elif info.get("band") in OUT_BANDS:
            why = "a label of Silent Waves or Drowning"
        if why:
            left[why] = left.get(why, 0) + 1
            continue
        rows.append({"unit": u, "amp": amp, "cls": info["cls"], "cluster": info["cluster"], "who": info["who"],
                     "band": info.get("band"), "source": "c2r" if lb["which"] else "c2", "key": lb["output_key"],
                     "sha": lb["sha"]})
    return rows, dict(sorted(left.items()))


def lender_flags(ld, x, metal_bands):
    """(Pure.) One unit's stored lender as the draw reads it. ld: lends.json's record; x: the lender example's D_CC plan
    row (None: not in the recipe's kept examples, so its flags are unknown). Vocals are `preset_ladder.lender_mix`'s
    rule (drawn and the vocal variant differs)."""
    from learn import pipeline_fix as P

    voc = met = None
    if x is not None:
        voc = bool(x["draw"]["vocals_drawn"] and x["stems"]["v"] != x["stems"]["n"])
        met = x["band"] in metal_bands
    return {"example": ld["lend"], "section": ld["section"], "session": P.session_of(ld["section"]),
            "band": ld["band"], "vocals": voc, "metal": met}


def inventory():
    """The draw's inputs in U0's documented form (zero renders; no judge file opened: C3r's state carries the C2 and C2r
    outputs, of which only the label's own fields are read). -> (pool, labels, lends, info)."""
    import numpy as np

    from learn import capture_labels as CL
    from learn import ear_vreal as E
    from learn import fresh_world as FW
    from learn import full_controls_c3r as R
    from learn import ladder_ear as LE
    from learn import pipeline_fix as P
    from learn import preset_ladder as L
    from learn import pretrain_set as PS

    pf = P.out_dir()
    st = R.state()
    units = {}
    for ru in R.read_units(st):
        units.setdefault(ru["unit"], ru)
    plan = json.loads((pf / "ladder" / "ear" / "plan.json").read_text())
    sit2 = {p["unit"] for p in plan["sittings"]["2"]}
    fdraw = json.loads((pf / "fs" / "fresh" / "draw.json").read_text())
    funits = json.loads((pf / "fs" / "fresh" / "units.json").read_text())
    fresh = set(fdraw["rule"]["files"]) | set(fdraw.get("di_files") or []) | \
        {p["di"] for p in fdraw.get("parts") or [] if p.get("di")} | {u["di"] for u in funits["units"].values()}
    inv = json.loads(PS.INVENTORY.read_text())
    lists = {"ladder-ear sitting 2": sit2, "route-3 fresh draw": fresh, "V-real": set(P.VREAL_BANDS),
             "reserve": set(PS.stage_f_dis(inv)),
             "NS": {"bands": {"Adam Buckley", "The Maybe Next Years"}, "sessions": set(P.NS_SESSIONS)}}
    if not {"Adam Buckley", "The Maybe Next Years"} <= set(CL.HELD_BANDS):
        raise SystemExit("NS's bands are no longer capture_labels.HELD_BANDS': the inventory's NS list is stale")
    sv = json.loads((pf / "scope" / "verdicts.json").read_text())
    dv = json.loads((pf / "di-scope" / "verdicts.json").read_text())
    nl = json.loads((pf / "scope" / "list.json").read_text())["nl"]
    cls_of = {u: ru["prt"]["cls"] for u, ru in units.items()}
    drive = {s: {} for s in ("goat", "bks")}
    for u, ru in units.items():
        if ru["set"] in drive:
            drive[ru["set"]][u] = nl.get(u)
    mild = LE.mild_units(drive, cls_of)
    import statistics

    medians = {s: statistics.median([v for u, v in d.items() if cls_of[u] == "crunch" and v is not None])
               for s, d in drive.items()}
    cached = plan["held_activity"]
    bases = {arm: R.BASE[(arm, st["recipe"])] for arm in C3R_ARMS}
    e = P.require("phase_dfix")
    _, kept, _, sp, _ = P.recipe_inputs(pin=e.get("phase_3_doubles"))
    dcc = {}
    for kind in ("train", "fs"):
        for i in sp[kind]:
            dcc.setdefault(kept[i]["di"], set()).add(kind)
    lab = LE.labels(st)
    own_labels = {}
    for (u, amp), lb in lab.items():
        own_labels.setdefault(units[u]["prt"]["di"] if u in units else u, []).append(
            f"{'c2r' if lb['which'] else 'c2'} label {lb['output_key']}")
    pool, computed = [], 0
    for u, ru in sorted(units.items()):
        prt, s = ru["prt"], ru["set"]
        di = prt["di"]
        group, who = group_who(s, prt)
        if u in cached:
            act = cached[u]
        else:
            act = E.activity(np.asarray(P.real_amp_track(prt["sd"], prt["track"], prt["start_s"]), np.float64))
            computed += 1
        rec = {"unit": u, "set": s, "cls": prt["cls"], "cluster": di, "di": di, "group": group, "who": who,
               "band": prt.get("band"), "mild": prt["cls"] == "clean" or (s == "panel") or u in mild.get(s, set()),
               "activity": {h: act[h] for h in ("A", "B")},
               "scope": scope_of(u, di, sv["verdicts"], set(sv["out"]), dv["verdicts"])}
        rec["sealed"] = sealed_of(rec, lists)
        rec["models"] = models_of(st["entries"], di, bases, R.split) + sorted(own_labels.get(di, [])) + \
            [f"D_CC {k} (W's plugin-trained rows)" for k in sorted(dcc.get(di, ()))]
        pool.append(rec)
    info_of = {r["unit"]: r for r in pool}
    sealed_units = {r["unit"] for r in pool if r["sealed"]}
    labels, label_left = label_rows(lab, info_of, sealed_units)
    lends = {}
    for u, ld in L.lends()["units"].items():
        lends[u] = lender_flags(ld, kept.get(ld["lend"]), FW.METAL_BANDS)
    info = {"units": len(pool), "by_set": {s: sum(r["set"] == s for r in pool) for s in ("goat", "bks", "panel", "cap1",
                                                                                         "n12")},
            "activity_computed": computed, "crunch_medians": medians,
            "ladder_ear_crunch_medians": {s: plan["crunch_medians"].get(s) for s in medians},
            "labels": len(labels), "labels_left_out": label_left,
            "labels_by": {f"{c}|{a}": sum(lb["cls"] == c and lb["amp"] == a for lb in labels)
                          for c in CLASSES for a in AMPS},
            "sealed_lists": {k: len(v) if not isinstance(v, dict) else {kk: len(vv) for kk, vv in v.items()}
                             for k, v in lists.items()},
            "c3r_sha256": st["sha256"], "bases": bases,
            "lenders": {"units": len(lends), "vocals": sum(v["vocals"] is True for v in lends.values()),
                        "metal": sum(v["metal"] is True for v in lends.values()),
                        "unknown": sum(v["vocals"] is None for v in lends.values())}}
    return pool, labels, lends, info


def drawn_overlap(songs, pool, lists_by_unit):
    """(Pure.) The drawn units on each sealed list (each must be zero: the draw leaves every sealed unit out).
    lists_by_unit: {unit: [sealed names]}. -> {name: count}."""
    out = {n: 0 for n in SEALED_LISTS}
    for s in songs:
        for n in lists_by_unit.get(s["unit"], ()):
            out[n] += 1
    return out


def cmd_inventory(args):
    """The draw's inputs, counted per filter, and whether the pool fills 12 + 4 (zero renders; writes nothing)."""
    pool, labels, lends, info = inventory()
    units, left, sealed = draw_pool(pool, labels, lends)
    print(json.dumps({"inventory": info}, indent=1))
    by_cls = ", ".join(f"{c} {sum(u['cls'] == c for u in units)}" for c in CLASSES)
    print(f"pool units {len(pool)}; eligible {len(units)} ({by_cls}); left out by filter:")
    for k, v in sorted(left.items(), key=lambda kv: -kv[1]):
        print(f"  {v:4d}  {k}")
    print(f"pool units on each sealed list (all left out): {sealed}")
    for c in CLASSES:
        mine = [u for u in units if u["cls"] == c]
        print(f"{c}: {len(mine)} eligible units, {len({u['cluster'] for u in mine})} DI files, "
              f"{len({u['group'] for u in mine})} sessions or players, "
              f"{len({u['lender']['section'] for u in mine})} lender sections, "
              f"{len({u['lender']['session'] for u in mine})} lender sessions; labels by amp "
              f"{ {a: len({(lb['unit'], lb['amp']) for u in mine for lb in u['fit'] if lb['amp'] == a}) for a in AMPS} }")
    try:
        d = draw_with_rule(pool, labels, lends, BOARD_SEED, args.tries)
    except DrawShort as e:
        print(f"BOARD INVENTORY: THE DRAW IS SHORT under both group rules: {e}")
        raise SystemExit(1)
    print(f"BOARD INVENTORY: the pool fills {sum(s['role'] == 'kept' for s in d['songs'])} kept and "
          f"{sum(s['role'] == 'spare' for s in d['songs'])} spares in {d['attempts']} attempts under the "
          f"{d['limits']['rule']} group rule {json.dumps(d['limits'])}; spread {json.dumps(d['spread'])}"
          f"{'; ' + d['notes']['fallback'] if 'fallback' in d['notes'] else ''} "
          "(nothing written; `draw` writes draw.json once)")


def cmd_draw(args):
    """The self-built draw, written once to draw.json (zero renders); its sha256 printed for `phase_board_draw`."""
    root = board_root(args.data_dir)
    e = branch_entry()
    if not e or KEY not in e:
        raise SystemExit(f"{BOARD_REF}'s {LEDGER_ID} entry has no {KEY}: the declaration first")
    p = draw_json(root)
    if p.exists():
        raise SystemExit(f"{p} exists: the board is drawn once (a fresh draw is a new board version with a new seed)")
    pool, labels, lends, info = inventory()
    d = draw_with_rule(pool, labels, lends, BOARD_SEED, args.tries)
    why = draw_refusal(d["songs"], limits_of(d))
    if why:
        raise SystemExit(f"the draw breaks a limit: {why}")
    over = drawn_overlap(d["songs"], pool, {u["unit"]: u["sealed"] for u in pool})
    if any(over.values()):
        raise SystemExit(f"a drawn unit is on a sealed list: {over}")
    d.update({"inventory": info, "drawn_on_sealed_lists": over, "ledger": f"{LEDGER_ID} {KEY}",
              "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1, sort_keys=False) + "\n")
    for n, v in over.items():
        print(f"drawn units on {n}: {v}")
    print(f"spread: {json.dumps(d['spread'])}; group rule {json.dumps(d['limits'])}")
    if "fallback" in d["notes"]:
        print(f"FALLBACK GROUP RULE USED: {d['notes']['fallback']}")
    print(f"BOARD DRAW DONE: {sum(s['role'] == 'kept' for s in d['songs'])} kept, "
          f"{sum(s['role'] == 'spare' for s in d['songs'])} spares; record in the ledger's {KEY_DRAW}: "
          f"sha256 {file_sha(p)}")


# --- U4: presets, entries, renders, scores, the board table, the seal ------------------------------------------------------

PRESET_SCHEMA = "board-preset-1"
TIME_EFFECTS = ("reverb/reverbActive", "delay/delayActive", "tremolo/tremoloActive", "parameters/doublerActive")
CONTROL_SHARE = 0.01                   # the truth re-rendered scores under 1% of Cen's distance, on both halves, else stop
SEARCH_HALF, HELD_HALF = "A", "B"      # brd-ceil searched half A (in-sample for it): halves are reported apart
SCOPE_KEEP = "keep"


def preset_doc(select, settings):
    """(Pure.) A board preset: {"schema", "select": the amp's selection index, "settings": {"module/key": stored}}."""
    return {"schema": PRESET_SCHEMA, "select": int(select), "settings": {str(k): v for k, v in sorted(settings.items())}}


def preset_refusal(doc):
    """(Pure.) Why a preset file's body is not a board preset, or None."""
    if not isinstance(doc, dict) or doc.get("schema") != PRESET_SCHEMA:
        return f"not a {PRESET_SCHEMA} preset"
    if not isinstance(doc.get("select"), int) or isinstance(doc.get("select"), bool):
        return "select is not an int"
    st = doc.get("settings")
    if not isinstance(st, dict) or not st or not all(isinstance(k, str) and "/" in k for k in st):
        return "settings is not {'module/key': value}"
    return None


def preset_bytes(doc):
    return (json.dumps(doc, indent=1, sort_keys=True) + "\n").encode()


def load_preset(path):
    """A board preset file, refused unless valid."""
    doc = json.loads(pathlib.Path(path).read_text())
    why = preset_refusal(doc)
    if why:
        raise SystemExit(f"{path}: {why}")
    return doc


def preset_from(src, t):
    """One song's preset in a source folder: <tag>.json (a board preset, or any {"select", "settings"}), else
    <tag>.xml parsed as a whole preset (`r1_ear.parse_preset`, Morgan's pack). -> (doc, xml path or None)."""
    src = pathlib.Path(src)
    j, x = src / f"{t}.json", src / f"{t}.xml"
    if j.exists():
        d = json.loads(j.read_text())
        return preset_doc(d["select"], d["settings"]), (x if x.exists() else None)
    if x.exists():
        from packs.loader import load_pack

        from learn import local_objective as LO
        from learn import r1_ear as R1

        sel, ed = R1.parse_preset(x, load_pack("morgan"))
        return preset_doc(sel, LO.sdict(ed)), x
    return None, None


def time_effects_on(settings):
    """(Pure.) The time effects on in a preset (they ring across renders in one process: R1's tail rule applies)."""
    from learn import pipeline_review as PR

    return [k for k in TIME_EFFECTS if PR.on(settings.get(k))]


def entry_key(name):
    """The ledger key an entry's hashes are sealed under."""
    return {NOW: KEY_NOW, CEIL: KEY_CEIL}.get(name, ENTRY_KEY_PREFIX + name)


def entry_seal_refusal(ledger, entry, entry_sha):
    """(Pure.) Why an entry may not be rendered, or None: origin/board's ledger holds the entry's key with its
    presets_sha256 and entry.json's sha256."""
    key = entry_key(entry["name"])
    return seal_refusal(ledger, key, entry["presets_sha256"], "presets_sha256") or \
        seal_refusal(ledger, key, entry_sha, "sha256")


def entry_doc(name, about, commit, date, scope, candidate, rebuilds_di, presets, render_path=None):
    """(Pure.) entry.json's body; presets: {tag: sha256 of the preset file}; render_path: the path its presets were
    rendered and searched on (amendment 1; default this code's RENDER_PATH)."""
    pre = dict(sorted(presets.items()))
    rp = RENDER_PATH if render_path is None else render_path
    render_path_id(rp)
    return {"schema": SCHEMAS["entry"], "name": name, "about": about, "commit": commit, "date": date, "scope": scope,
            "product_candidate": candidate, "rebuilds_di": rebuilds_di, "presets": pre, "presets_sha256": presets_sha(pre),
            "render_path": rp, "card_level": CARD_AGAIN}


def existing_entries(root=None):
    d = _r(root) / "entries"
    return sorted(p.name for p in d.iterdir() if p.is_dir()) if d.exists() else []


def head_commit():
    r = git("rev-parse", "HEAD")
    if r.returncode != 0:
        raise SystemExit("git rev-parse HEAD failed")
    return r.stdout.strip()


def write_entry(name, docs, about, commit, scope, candidate, board, root=None, rebuilds_di=None, xmls=None,
                date=None):
    """An entry, written once: presets/<tag>.json (+ .xml copies), then entry.json. docs: {tag: board preset}.
    Refuses (`entry_refusal`) before writing anything. -> (entry, entry.json's sha256)."""
    for t, d in docs.items():
        why = preset_refusal(d)
        if why:
            raise SystemExit(f"{name} {t}: {why}")
    pre = {t: hashlib.sha256(preset_bytes(d)).hexdigest() for t, d in docs.items()}
    e = entry_doc(name, about, commit, date or time.strftime("%Y-%m-%d"), scope, candidate, rebuilds_di, pre)
    why = entry_refusal(e, board, existing_entries(root))
    if why:
        raise SystemExit(why)
    ed = entry_dir(name, root)
    if ed.exists():
        raise SystemExit(f"{ed} exists: an entry is never overwritten")
    (ed / "presets").mkdir(parents=True)
    for t, d in docs.items():
        preset_path(name, t, root).write_bytes(preset_bytes(d))
        if xmls and xmls.get(t):
            (ed / "presets" / f"{t}.xml").write_bytes(pathlib.Path(xmls[t]).read_bytes())
    entry_json(name, root).write_text(json.dumps(e, indent=1) + "\n")
    return e, file_sha(entry_json(name, root))


def load_board(root=None):
    p = board_json(root)
    if not p.exists():
        raise SystemExit(f"{p}: no board.json yet (`learn.board_build draft`)")
    b = json.loads(p.read_text())
    bad = board_problems(b)
    if bad:
        raise SystemExit("board.json is not valid: " + "; ".join(bad[:5]))
    return b


def load_entry(name, root=None):
    """entry.json and its preset files, each preset's sha256 checked against entry.json. -> (entry, sha, {tag: doc})."""
    p = entry_json(name, root)
    if not p.exists():
        raise SystemExit(f"{p}: no such entry")
    e = json.loads(p.read_text())
    docs = {}
    for t, sha in e["presets"].items():
        f = preset_path(name, t, root)
        if file_sha(f) != sha:
            raise SystemExit(f"{name} {t}: the preset file is not the one entry.json hashed")
        docs[t] = load_preset(f)
    return e, file_sha(p), docs


def control_path(t, root=None):
    return _r(root) / "controls" / f"{t}.json"


def control_refusal(rec, share=CONTROL_SHARE):
    """(Pure.) The truth control: the true preset re-rendered must score under `share` of Cen's distance against the
    stored truth on both halves. -> why, or None."""
    for h in ("A", "B"):
        d, c = (rec.get("truth") or {}).get(h), (rec.get("cen") or {}).get(h)
        if not (isinstance(d, (int, float)) and isinstance(c, (int, float)) and math.isfinite(d) and math.isfinite(c)
                and c > 0):
            return f"half {h}: the truth or Cen has no finite distance ({d}, {c})"
        if d >= share * c:
            return f"half {h}: the truth re-rendered scores {d:.4g}, not under {share:.0%} of Cen's {c:.4g}"
    return None


def cen_preset(amp, cls):
    """Cen on an amp and class (PF/ladder/centres.json, the all-labels R-all centre) as a board preset."""
    from learn import preset_ladder as L

    c = json.loads((L.ladder_dir() / "centres.json").read_text())["centres"]["cen"][amp][cls]
    return preset_doc(c["select"], c["settings"])


def render_preset(di32, doc):
    """A board preset fresh and primed in its own process through a DI section (2 renders), with R1's preroll when a
    time effect is on (`r1_ear.pre_s`, the tail rule's decision), trimmed as the judge renders are, mono.
    -> (y float64, preroll seconds)."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import cc_build as CB
    from learn import local_objective as LO
    from learn import pretrain_set as PS
    from learn import r1_ear as R1

    pre = R1.pre_s() if time_effects_on(doc["settings"]) else 0.0
    trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
    y = np.asarray(R1.render_kept(CB.new_renderer, AM, np.asarray(di32, np.float32), doc["select"],
                                  LO.tdict(doc["settings"]), trim, pre), np.float64)
    return (np.mean(y, 1) if y.ndim == 2 else y), pre


def judge_truth(truth, y, di32):
    """J0 against the stored truth on both halves; lag 0 (the truth is a render of the same DI)."""
    import numpy as np

    from learn import knob_ceiling as K
    from learn import pretrain_set as PS

    dj = np.asarray(di32, np.float64)[int(PS.TRIM_S * PS.SR):int((PS.TRIM_S + PS.SEC_S) * PS.SR)]
    if not np.isfinite(y).all():
        return {"A": math.inf, "B": math.inf}
    return K.judge(np.asarray(truth, np.float64), np.asarray(y, np.float64), dj, 0)


def song_parts(t, root=None):
    """A built song's stored parts (zero renders), its files checked against the build's record."""
    import numpy as np

    from learn import board_build as BB

    why = BB.song_files_refusal(t, root)
    if why:
        raise SystemExit(why)
    sd, td = song_dir(t, root), truth_dir(t, root)
    return {"place": json.loads((sd / SONG_FILES["place"]).read_text()),
            "ref": np.load(sd / SONG_FILES["ref"]).astype(np.float64), "backing": np.load(sd / SONG_FILES["backing"]),
            "di": np.load(td / TRUTH_FILES["di"]), "truth": np.load(td / TRUTH_FILES["guitar"]).astype(np.float64),
            "truth_preset": json.loads((td / TRUTH_FILES["preset"]).read_text())}


def truth_control(t, parts, root=None):
    """The truth control for one built song, once (4 renders: the true preset and Cen, each fresh): controls/<tag>.json.
    -> the record (stop on a failure is the caller's)."""
    p = control_path(t, root)
    if p.exists():
        return json.loads(p.read_text())
    tp = parts["truth_preset"]
    cen = cen_preset(tp["amp"], tp["cls"])
    yt, pt = render_preset(parts["di"], preset_doc(tp["select"], tp["settings"]))
    yc, pc = render_preset(parts["di"], cen)
    rec = {"tag": t, "truth": judge_truth(parts["truth"], yt, parts["di"]),
           "cen": judge_truth(parts["truth"], yc, parts["di"]), "preroll_s": {"truth": pt, "cen": pc}, "renders": 4,
           "cen_preset_sha256": hashlib.sha256(preset_bytes(cen)).hexdigest(), "share": CONTROL_SHARE}
    rec["why"] = control_refusal(rec)
    rec["passed"] = rec["why"] is None
    rec["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(rec, indent=1, default=float) + "\n")
    return rec


ALONE_SUFFIX = "-alone"                # `board_page.ALONE_SUFFIX`: the same render with no backing


def clip_paths(name, t, root=None):
    """(The clip placed in the song, the same render alone, the clip's record): clips/<tag>.npy, <tag>-alone.npy (mono
    48 kHz float32, the Song's length; the layout `board_page.clip_paths` reads) and <tag>.json (written last)."""
    d = clips_dir(name, root)
    return d / f"{t}.npy", d / f"{t}{ALONE_SUFFIX}.npy", d / f"{t}.json"


def level_check(ref, mix):
    """Both clips levelled as a card levels them (`ear_vreal.level_group`, -23 LUFS, the group's peak cut), measured as
    the ladder page measures them. -> ({name: LUFS}, [names off the Song's loudness by more than 0.5 LU])."""
    from analysis import io

    from learn import build_data_review as BDR
    from learn import ear_vreal as E
    from learn import ladder_ear as LE

    lev, _ = E.level_group({"ref": ref, "cand": mix})
    lufs = {k: io.loudness_lufs(io.from_samples(y.reshape(-1, 1), BDR.SR)) for k, y in lev.items()}
    return lufs, LE.level_refusal(lufs)


def knob_record(doc, truth_preset):
    from learn import real_song_exam as RSE

    params = json.loads((REPO / "packs" / "morgan" / "manifest.json").read_text())["parameters"]
    return {"same_amp": doc["select"] == truth_preset["select"],
            **RSE.knob_distance(doc["settings"], truth_preset["settings"], truth_preset["amp"], params)}


def render_song(name, t, doc, root=None):
    """One song of an entry (2 renders, plus the song's truth control once: 4): the preset through the song's true DI,
    scored against the truth, levelled to the truth's level and placed in the song; both clips levelled and checked.
    -> the clip record (written after the clips)."""
    import numpy as np

    from learn import board_build as BB

    parts = song_parts(t, root)
    ctl = truth_control(t, parts, root)
    if not ctl["passed"]:
        raise SystemExit(f"{t}: THE TRUTH CONTROL FAILED ({ctl['why']}): stop; nothing of this song is rendered")
    y, pre = render_preset(parts["di"], doc)
    j0 = judge_truth(parts["truth"], y, parts["di"])
    place = parts["place"]
    rule = stored_card_level(name, root)
    held, _ = BB.settle(y, place.get("target_lufs"), rule)
    mix, gtr = BB.mix_candidate(held, place, parts["backing"])
    lufs, bad = level_check(parts["ref"], mix)
    if bad:
        raise SystemExit(f"{name} {t}: after levelling {bad} sit more than 0.5 LU off the Song ({lufs}): stop")
    alone_lufs, bad = level_check(parts["truth"], gtr)
    if bad:
        raise SystemExit(f"{name} {t}: the guitar alone sits more than 0.5 LU off the true guitar after levelling "
                         f"({alone_lufs}): stop")
    cp, ap, rp = clip_paths(name, t, root)
    cp.parent.mkdir(parents=True, exist_ok=True)
    np.save(cp, np.asarray(mix, np.float32))
    np.save(ap, np.asarray(gtr, np.float32))
    from learn import audibility_measure as AM

    rec = {"entry": name, "tag": t, "preset_sha256": hashlib.sha256(preset_bytes(doc)).hexdigest(),
           "render_sha256": AM.audio_sha(y), "preroll_s": pre, "time_effects": time_effects_on(doc["settings"]),
           "j0": j0, "cen_j0": ctl["cen"], "held": HELD_HALF, "search_half": SEARCH_HALF,
           "ln_vs_cen": {h: (math.log(j0[h] / ctl["cen"][h]) if math.isfinite(j0[h]) and j0[h] > 0 else None)
                         for h in ("A", "B")},
           "knobs": knob_record(doc, parts["truth_preset"]), "levels_lufs": lufs, "alone_levels_lufs": alone_lufs,
           "mix_mode": place["mode"], "card_level": rule, "renders": 2, "render_path": RENDER_PATH,
           "clip_sha256": file_sha(cp), "alone_sha256": file_sha(ap), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    rp.write_text(json.dumps(rec, indent=1, default=float) + "\n")
    return rec


REAL_RENDER_NOTE = ("the plugin's 52-sample latency is left in, as on every board render: the candidate guitar sits "
                    "about 1.1 ms behind the backing, the same for every entry")


def real_parts(t, root=None):
    """A real song's stored card (zero renders): songs/<tag>/place.json, ref.npy, stem.npy, backing.npy, carrier.npy,
    each file's sha256 the one place.json names (`build-real` copied them), the carrier passing its checks."""
    import numpy as np

    d = song_dir(t, root)
    pp = d / SONG_FILES["place"]
    if not pp.exists():
        raise SystemExit(f"{t}: no songs/{t}/place.json: not built")
    place = json.loads(pp.read_text())
    if place.get("kind") != "real" or place.get("recipe") not in REAL_CARRIERS:
        raise SystemExit(f"{t}: place.json is not a real song's card")
    why = carrier_refusal(place.get("carrier"))
    if why:
        raise SystemExit(f"{t}: the stored carrier fails its checks ({why})")
    out = {"place": place}
    for name in ("ref", "stem", "backing", "carrier"):
        f = d / SONG_FILES[name]
        if not f.exists() or file_sha(f) != (place.get("files") or {}).get(name):
            raise SystemExit(f"{t}: {f.name} is not the file place.json names")
        out[name] = np.load(f)
    return out


def render_real_song(name, t, doc, root=None):
    """One real song of an entry (2 renders): the preset through the song's stored carrier (`render_preset`: fresh,
    primed, R1's tail rule), brought to the separated guitar's loudness (place.json's `guitar_lufs`,
    `pipeline_fix.dfix_level`), added to the stored backing; both clips levelled and checked (`level_check`: the clip
    against the Song, the guitar alone against the separated guitar). No J0: a real song has no truth.
    -> the clip record (written after the clips)."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import board_build as BB
    from learn import pipeline_fix as P
    from learn import song_aug as SA

    parts = real_parts(t, root)
    place = parts["place"]
    y, pre = render_preset(parts["carrier"], doc)
    ref = np.asarray(parts["ref"], np.float64)
    n = len(ref)
    if len(y) != n or not np.isfinite(y).all():
        raise SystemExit(f"{name} {t}: the render has {len(y)} samples for the Song's {n}, or a non-finite one: stop")
    rule = stored_card_level(name, root)
    held, first = BB.settle(np.asarray(y, np.float64), place["guitar_lufs"], rule)
    gtr, gain = P.dfix_level(held, place["guitar_lufs"], SA.lufs)
    mix = np.asarray(parts["backing"], np.float64)[:n] + gtr
    lufs, bad = level_check(ref, mix)
    if bad:
        raise SystemExit(f"{name} {t}: after levelling {bad} sit more than 0.5 LU off the Song ({lufs}): stop")
    alone_lufs, bad = level_check(np.asarray(parts["stem"], np.float64), gtr)
    if bad:
        raise SystemExit(f"{name} {t}: the guitar alone sits more than 0.5 LU off the separated guitar after levelling "
                         f"({alone_lufs}): stop")
    cp, ap, rp = clip_paths(name, t, root)
    cp.parent.mkdir(parents=True, exist_ok=True)
    np.save(cp, np.asarray(mix, np.float32))
    np.save(ap, np.asarray(gtr, np.float32))
    rec = {"entry": name, "tag": t, "kind": "real", "recipe": place["recipe"], "candidate": place.get("candidate"),
           "preset_sha256": hashlib.sha256(preset_bytes(doc)).hexdigest(), "render_sha256": AM.audio_sha(y),
           "preroll_s": pre, "time_effects": time_effects_on(doc["settings"]), "j0": None,
           "guitar_lufs": place["guitar_lufs"], "gain_db": first + gain, "card_level": rule,
           "levels_lufs": lufs, "alone_levels_lufs": alone_lufs,
           "carrier_sha256": place["files"]["carrier"], "latency": REAL_RENDER_NOTE, "renders": 2,
           "render_path": RENDER_PATH, "clip_sha256": file_sha(cp), "alone_sha256": file_sha(ap),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    rp.write_text(json.dumps(rec, indent=1, default=float) + "\n")
    return rec


def render_plan(board, entry, k, n, carriers=()):
    """(Pure.) An entry's songs for one shard: the live songs in its scope; built ones rendered, real ones rendered when
    the song has a stored carrier (`carriers`: the tags with songs/<tag>/carrier.npy, board version 2) and skipped,
    said, when not. -> (tags of this shard, {tag: why skipped})."""
    live = live_tags(board, entry["scope"])
    kinds = {s["tag"]: s["kind"] for s in board["songs"]}
    has = set(carriers)
    todo = [t for t in live if kinds[t] == "built" or t in has]
    skipped = {t: "a real song with no stored carrier: its carrier is deferred to board version 2 (build-real)"
               for t in live if kinds[t] == "real" and t not in has}
    return [t for j, t in enumerate(sorted(todo)) if j % n == k], skipped


def cmd_add_entry(args):
    """An entry from a folder of presets (<tag>.json or <tag>.xml, one a live song in its scope), written once; its
    hashes printed for the ledger (zero renders)."""
    root = board_root(args.data_dir)
    board = load_board(root)
    scope = args.scope or ("built" if args.name == CEIL else "all")
    candidate = args.candidate if args.candidate is not None else args.name != CEIL
    docs, xmls = {}, {}
    for t in live_tags(board, scope):
        d, x = preset_from(args.src, t)
        if d is None:
            raise SystemExit(f"{args.name}: no preset for {t} in {args.src}")
        docs[t], xmls[t] = d, x
    e, sha = write_entry(args.name, docs, args.about, args.commit or head_commit(), scope, candidate, board, root,
                         args.rebuilds_di, xmls)
    print(f"BOARD ENTRY {args.name}: {len(docs)} presets; record in the ledger's {entry_key(args.name)}: "
          f"presets_sha256 {e['presets_sha256']}, sha256 {sha} (entry.json); push it before any render")


def cmd_render(args):
    """One shard of an entry's renders (2 a song, and each built song's truth control once: 4; a real song with a stored
    carrier, board version 2: 2, `render_real_song`), refused unless the entry's hashes are on origin/board; a sealed
    board is verified against its manifest first."""
    root = board_root(args.data_dir)
    board = load_board(root)
    e, sha, docs = load_entry(args.name, root)
    ledger = branch_entry()
    why = entry_seal_refusal(ledger, e, sha)
    if why:
        raise SystemExit(f"{args.name}: {why}")
    if board.get("sealed"):
        require_board_seal(root, entry=ledger)        # the sealed songs are the ledger's, not only self-consistent
        bad = verify(root)
        if bad:
            raise SystemExit("board verify fails: " + "; ".join(bad[:5]))
    from learn import local_objective as LO
    from learn import note_replay as NR
    from learn import pretrain_set as PS

    k, n = args.shard
    kinds = {s["tag"]: s["kind"] for s in board["songs"]}
    carriers = {t for t, kd in kinds.items() if kd == "real" and (song_dir(t, root) / SONG_FILES["carrier"]).exists()}
    tags, skipped = render_plan(board, e, k, n, carriers)
    for t, w in sorted(skipped.items()):
        print(f"{t}: skipped ({w})")
    todo = [t for t in tags if not clip_paths(args.name, t, root)[2].exists()]
    NR.no_separation_beside()
    LO._wait_cap()
    renders, t0 = 0, time.time()
    for t in todo:
        if PS.free_gb() < DISK_GUARD_GB:
            raise SystemExit(f"DISK GUARD: free disk below {DISK_GUARD_GB:.0f} GB")
        if kinds[t] == "real":
            rec = render_real_song(args.name, t, docs[t], root)
            renders += rec["renders"]
            print(f"{args.name} {t}: real ({rec['recipe']}); levels {json.dumps(rec['levels_lufs'])}; alone "
                  f"{json.dumps(rec['alone_levels_lufs'])}; renders so far {renders}", flush=True)
            continue
        had = control_path(t, root).exists()
        rec = render_song(args.name, t, docs[t], root)
        renders += rec["renders"] + (0 if had else 4)
        print(f"{args.name} {t}: J0 A {rec['j0']['A']:.4f} B {rec['j0']['B']:.4f}; ln/Cen "
              f"{json.dumps(rec['ln_vs_cen'])}; levels {json.dumps(rec['levels_lufs'])}; renders so far {renders}",
              flush=True)
    print(f"BOARD RENDER DONE {args.name} {k}/{n}: {len(todo)} songs, {renders} renders, {time.time() - t0:.0f} s",
          flush=True)


def require_scores(name, recs):
    """(Pure.) Stop unless every record's J0 is a finite number above 0 on both halves. A render the judge refuses
    scores infinity: a search may lose to it, a score file may not hold it (nor a mean leave it out)."""
    bad = [f"{t} half {h} ({v})" for t, r in sorted(recs.items()) for h in (SEARCH_HALF, HELD_HALF)
           for v in [(r.get("j0") or {}).get(h)] if v is None or not (math.isfinite(v) and v > 0)]
    if bad:
        raise SystemExit(f"{name}: {len(bad)} scores are not a finite number above 0: {'; '.join(bad[:3])}")


def score_doc(entry, recs, board):
    """(Pure.) score.json's body from an entry's clip records, in the layout `board_page.j0_of` reads: per built song
    "j0" (the held half B's J0: half A is in-sample for brd-ceil) and "j0_by_half" ({"A", "B"}), beside them Cen's J0,
    ln(J0 / Cen's) per half and the knobs against the truth. Refuses a live built song with no record or with a score
    that is not a number (`require_scores`)."""
    want = [t for t in live_tags(board, entry["scope"]) if song_of(board, t)["kind"] == "built"]
    miss = [t for t in want if t not in recs]
    if miss:
        raise SystemExit(f"{entry['name']}: {len(miss)} songs not rendered ({miss[:3]})")
    require_scores(entry["name"], {t: recs[t] for t in want})
    per = {t: {"j0": recs[t]["j0"][HELD_HALF], "j0_by_half": dict(recs[t]["j0"]),
               **{k: recs[t][k] for k in ("cen_j0", "ln_vs_cen", "knobs", "preset_sha256", "levels_lufs")}}
           for t in want}
    out = {}
    for h in ("A", "B"):
        v = [per[t]["ln_vs_cen"][h] for t in want if per[t]["ln_vs_cen"][h] is not None]
        out[h] = {"songs": len(v), "mean_ln_vs_cen": sum(v) / len(v) if v else None}
    carry = path_carry()                 # sealed 'original' records carried to X (phase_board_x_carry) count as X
    paths = sorted({carry.get(p, p) for p in {render_path_of(recs[t]) for t in want} | {render_path_of(entry)}})
    if len(paths) > 1:
        raise SystemExit(f"{entry['name']}: its records and entry.json sit on more than one render path ({paths})")
    return {"entry": entry["name"], "presets_sha256": entry["presets_sha256"], "held": HELD_HALF,
            "searched": SEARCH_HALF, "j0_is": f"half {HELD_HALF} (held)", "halves": out, "songs": per,
            "render_path": paths[0]}


def cmd_score(args):
    """An entry's score.json from its clip records (zero renders), written once."""
    root = board_root(args.data_dir)
    board = load_board(root)
    e, _, _ = load_entry(args.name, root)
    p = score_json(args.name, root)
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    recs = {}
    for t in live_tags(board, e["scope"]):
        rp = clip_paths(args.name, t, root)[2]
        if rp.exists():
            recs[t] = json.loads(rp.read_text())
    doc = score_doc(e, recs, board)
    p.write_text(json.dumps(doc, indent=1, default=float) + "\n")
    print(f"BOARD SCORE {args.name}: {json.dumps(doc['halves'])} (ln(J0 / Cen's J0), by the score; half B held); "
          f"sha256 {file_sha(p)}")


def current_best(reads, candidates, start=NOW):
    """(Pure.) The current best after the reads in order: an entry heard above the current best (and a product
    candidate) takes its place; anything else leaves it. A read whose pair has a coded table (`READ_TABLES`: brd-model
    over brd-now, `BRDM_TABLE`) takes its cell's "current best after" instead, so `BRDM-split` (the "all" row heard
    above, the real row heard below) leaves brd-now."""
    best = start
    for r in reads:
        if r.get("event") == "read" and r.get("read") in READ_ID_TABLES:
            raise SystemExit(f"{r['read']} is coded by its read id: the board's best is per class (current_bests)")
        if r.get("event") != "read" or r.get("second") != best or r.get("first") not in candidates:
            continue
        cell = coded_cell(r.get("first"), r.get("second"), r.get("code"))
        if cell is not None:
            best = cell["best"]
            continue
        if ((r.get("rows") or {}).get("reading") or r.get("reading")) == HEARD_ABOVE:
            best = r["first"]
    return best


def read_slots(r):
    """(Pure.) The (kind, class) slots a read moves: READ_SLOTS by its id, else the row's own "slots", else all."""
    if r.get("read") in READ_SLOTS:
        return READ_SLOTS[r["read"]]
    own = r.get("slots")
    return tuple(tuple(s) for s in own) if own else SLOTS


def current_bests(reads, candidates, start=NOW):
    """(Pure.) The current best per (kind, class) slot after the reads in order (amendment 7). A coded read moves each
    slot it covers (`read_slots`) whose current best is one of its pair to its cell's "current best after" (a product
    candidate, or the slot's own best); an uncoded read moves a slot whose best is its second when heard above. brda-1
    (keyed by read id) moves ("real", class) by each class row's code: its row holds "codes" {class: code}; a code
    resolves only through BRDA_TABLE. -> {(kind, class): entry}."""
    best = {s: start for s in SLOTS}
    for r in reads:
        if r.get("event") != "read":
            continue
        rid = r.get("read")
        if rid == READ_REALAMP:
            for cls, code in sorted((r.get("codes") or {}).items()):
                pair = REALAMP_ROWS.get(cls)
                if pair is None or coded_cell(*pair, code, rid=rid) is None:
                    raise SystemExit(f"{rid}: {cls} row's code {code!r} is not a {rid} cell")
                new, slot = brda_row_best(cls, code), ("real", cls)
                if best[slot] in pair and (new in candidates or new == best[slot]):
                    best[slot] = new
            continue
        first, second = r.get("first"), r.get("second")
        cell = coded_cell(first, second, r.get("code"), rid=rid)         # brdr-4: its own table, by its read id
        heard = ((r.get("rows") or {}).get("reading") or r.get("reading")) == HEARD_ABOVE
        for s in read_slots(r):
            cur = best[s]
            if cell is not None:
                sec = prod_second(rid, second, s, cur)                   # brde-1: brd-prod is the slot's product entry
                after = row_best(cell["best"], first, sec)               # brd-dyn's BRDD tables: the read's own pair
                if cur in (first, sec) and (after in candidates or after == cur):
                    best[s] = after
            elif cur == second and first in candidates and heard:
                best[s] = first
    return best


def slot_words(slots):
    """(Pure.) "built clean and real crunch songs" for a list of (kind, class) slots."""
    w = [f"{k} {c}" for k, c in slots]
    return (", ".join(w[:-1]) + " and " + w[-1] if len(w) > 1 else w[0]) + " songs"


def board_table(entries, reads):
    """(Pure.) CLAUDE.local.md's board table: | Entry | What it is | Result against the current best |.
    entries: [entry.json bodies]; reads: reads.jsonl rows."""
    cands = {e["name"] for e in entries if e.get("product_candidate")}
    lines = ["| Entry | What it is | Result against the current best |", "|---|---|---|"]
    if not entries:
        return "\n".join(lines + ["| (none yet) | The board is being built (T1) | — |"])
    bests = current_bests(reads, cands)
    held = {n: [s for s in SLOTS if bests[s] == n] for n in set(bests.values())}
    last = {}
    for r in reads:
        if r.get("event") == "read" and r.get("first"):
            last[r.get("first")] = r
    for e in sorted(entries, key=lambda x: (x["name"] not in held, x["date"], x["name"])):
        name = e["name"]
        if len(held.get(name) or ()) == len(SLOTS):
            res = "the current best"
        elif name in held and name in last:
            r = last[name]
            res = f"the current best for {slot_words(held[name])}; last read {r.get('code') or ''} over {r.get('second')}"
        elif name in held:
            res = f"the current best for {slot_words(held[name])}"
        elif name in last:
            r = last[name]
            row = r.get("rows") or {}
            sh, lo, hi = row.get("share"), row.get("lo90"), row.get("hi90")
            res = (f"{r.get('code') or ''} over {r.get('second')}: {row.get('reading') or 'read'}; share "
                   f"{sh if sh is None else round(sh, 2)} (90% {lo if lo is None else round(lo, 2)} to "
                   f"{hi if hi is None else round(hi, 2)}) on {row.get('cards')} songs").strip()
        else:
            res = "not read yet"
        what = e["about"] + ("" if e.get("product_candidate") else " (a ceiling, never a product candidate)")
        lines.append(f"| {name} | {what} | {res} |")
    return "\n".join(lines)


def cmd_status(args):
    root = board_root(args.data_dir)
    ents = [json.loads(entry_json(n, root).read_text()) for n in existing_entries(root)
            if entry_json(n, root).exists()]
    print(board_table(ents, read_log(root)))
    if board_json(root).exists():
        b = json.loads(board_json(root).read_text())
        print(f"\nboard.json: {'sealed' if b.get('sealed') else 'draft'}; {counts(b)}")


def scope_verdicts(doc):
    """(Pure.) The scope page's answers as {tag: verdict}: {"answers": {...}}, {"verdicts": {...}} or {tag: ...}; a
    verdict a string or a record with "verdict", "answer" or "choice"."""
    d = doc.get("answers") or doc.get("verdicts") or doc if isinstance(doc, dict) else None
    if not isinstance(d, dict):
        raise SystemExit("the scope answers are not {tag: verdict}")
    out = {}
    for t, v in d.items():
        if isinstance(v, dict):
            v = v.get("verdict") or v.get("answer") or v.get("choice")
        out[t] = str(v or "").strip().lower()
    return out


def promote_refusal(kept, drops, keep_spares, drawn, promote, reason):
    """(Pure.) Why `seal --promote TAG` may not fill a drop, or None: exactly one kept song dropped, TAG a Keep spare,
    a reason given, and the final 12 meeting every kept limit (6/6 by class, at most GROUP_MAX_ALL a group) except the
    amp split. (The orchestrator's technical call, 2026-11-30: the class balance the read needs over the amps' spread.)"""
    if not (reason or "").strip():
        return "--promote needs --reason"
    if len(drops) != 1:
        return f"--promote fills one dropped kept song; {len(drops)} were dropped"
    if promote not in keep_spares:
        return f"{promote} is not a Keep spare (Keep spares: {sorted(keep_spares)})"
    return kept_refusal(kept + [drawn[promote]], GROUP_MAX_ALL, amps_free=True)


def seal_board(board, draw, verdicts, promote=None, reason=None):
    """(Pure.) The seal: only Keep songs stay. A kept song not Keep is dropped and its place filled by Keep spares, a
    set of them chosen (sorted, the first that fits) so that the final 12 meet every kept limit with the group cap at
    GROUP_MAX_ALL (the orchestrator's rule; the DI-file, lender-section and label limits hold over all 16 already). A
    spare not Keep is dropped; a Keep spare not promoted stays a spare. Real songs are unchanged. Refuses (SystemExit)
    an unanswered self-built song, or drops the spares can't fill. -> (sealed board, report)."""
    import itertools

    drawn = {s["tag"]: s for s in draw["songs"]}
    built = [s for s in board["songs"] if s["kind"] == "built" and s["status"] in LIVE]
    miss = sorted(s["tag"] for s in built if s["tag"] not in verdicts)
    if miss:
        raise SystemExit(f"{len(miss)} self-built songs have no scope answer: {miss}")
    keep = {s["tag"] for s in built if verdicts[s["tag"]] == SCOPE_KEEP}
    kept = [drawn[s["tag"]] for s in built if drawn[s["tag"]]["role"] == "kept" and s["tag"] in keep]
    drops = [s["tag"] for s in built if drawn[s["tag"]]["role"] == "kept" and s["tag"] not in keep]
    spares = sorted(s["tag"] for s in built if drawn[s["tag"]]["role"] == "spare" and s["tag"] in keep)
    promoted, override = None, None
    if promote:
        why = promote_refusal(kept, drops, spares, drawn, promote, reason)
        if why:
            raise SystemExit(f"seal --promote {promote}: refused, {why}")
        promoted = [promote]
        final = kept + [drawn[promote]]
        override = {"call": "decided by the orchestrator, technical (2026-11-30)", "promote": promote,
                    "fills": drops, "reason": reason.strip(), "rule_left_out": "kept amps 4/4/4",
                    "amp_split": {a: sum(x["amp"] == a for x in final) for a in AMPS},
                    "class_split": {c: sum(x["cls"] == c for x in final) for c in CLASSES}}
    for combo in (() if promote else itertools.combinations(spares, len(drops))):
        if kept_refusal(kept + [drawn[t] for t in combo], GROUP_MAX_ALL) is None:
            promoted = list(combo)
            break
    if promoted is None:
        raise SystemExit(f"THE SEAL CAN'T FILL: {len(drops)} kept songs dropped ({drops}), Keep spares {spares}; no set "
                         f"of them leaves 12 meeting the kept limits with at most {GROUP_MAX_ALL} a group "
                         f"({kept_refusal(kept + [drawn[t] for t in spares[:len(drops)]], GROUP_MAX_ALL)}): to the "
                         "orchestrator")
    out = json.loads(json.dumps(board))
    for s in out["songs"]:
        if s["kind"] != "built" or s["status"] not in LIVE:
            continue
        t = s["tag"]
        s["status"] = "open" if (t in keep and drawn[t]["role"] == "kept") or t in promoted else \
            "spare" if t in keep else "dropped"
    out["sealed"] = True
    out.setdefault("notes", {})["seal"] = {"rule": GROUP_RULE_NOTE, "dropped": sorted(set(drops) | {
        s["tag"] for s in built if drawn[s["tag"]]["role"] == "spare" and s["tag"] not in keep}),
        "promoted": promoted, "verdicts": dict(sorted(verdicts.items())),
        **({"override": override} if override else {})}
    rep = {"kept": len(kept), "dropped_kept": drops, "promoted": promoted, "override": override,
           "open_built": sum(s["kind"] == "built" and s["status"] == "open" for s in out["songs"])}
    return out, rep


def cmd_seal(args):
    """The seal (zero renders): the scope page's answers keep only Keep songs, spares fill drops under the rule;
    board.json sealed, then manifest.sha256 written once; both hashes printed for `phase_board_seal`."""
    root = board_root(args.data_dir)
    board = load_board(root)
    if board.get("sealed"):
        raise SystemExit("board.json is sealed already")
    dp = draw_json(root)
    require_seal(KEY_DRAW, dp)
    draw = json.loads(dp.read_text())
    sealed, rep = seal_board(board, draw, scope_verdicts(json.loads(pathlib.Path(args.answers).read_text())),
                             args.promote, args.reason)
    bad = board_problems(sealed)
    if bad:
        raise SystemExit("the sealed board is not valid: " + "; ".join(bad[:5]))
    if counts(sealed)["open_built"] < MIN_BUILT:
        raise SystemExit(f"the sealed board holds {counts(sealed)['open_built']} open self-built songs, under {MIN_BUILT}")
    board_json(root).write_text(json.dumps(sealed, indent=1) + "\n")
    msha = write_manifest(root)
    print(f"BOARD SEAL: {json.dumps(rep)}; record in the ledger's {KEY_SEAL}: board_json_sha256 "
          f"{file_sha(board_json(root))}, manifest_sha256 {msha}")


# --- commands ------------------------------------------------------------------------------------------------------------

def cmd_add_songs(args):
    """The next board version (zero renders): the sealed board's seal checked on origin/board and verified, the songs
    added (`add_songs`), each real song's source.json present, board.json rewritten and the new version's manifest
    written once; both hashes printed for `seal_key_of(version)`. T3 runs it with the real songs' re-chosen excerpts."""
    root = board_root(args.data_dir)
    board = load_board(root)
    require_board_seal(root)
    bad = verify(root)
    if bad:
        raise SystemExit("board verify fails: " + "; ".join(bad[:5]))
    doc = json.loads(pathlib.Path(args.songs).read_text())
    songs = doc.get("songs") if isinstance(doc, dict) else doc
    new = add_songs(board, songs or [])
    miss = [s["tag"] for s in songs if s["kind"] == "real" and not (song_dir(s["tag"], root) / SONG_FILES["source"]).exists()]
    if miss:
        raise SystemExit(f"no source.json for {miss}: write the real songs' sources first")
    v = new["version"]
    if manifest_path(root, v).exists():
        raise SystemExit(f"{manifest_path(root, v).name} exists: version {v} is sealed once")
    board_json(root).write_text(json.dumps(new, indent=1) + "\n")
    msha = write_manifest(root, v)
    print(f"BOARD VERSION {v}: {len(songs)} songs added, {counts(new)}; record in the ledger's {seal_key_of(v)}: "
          f"board_json_sha256 {file_sha(board_json(root))}, manifest_sha256 {msha}")


def cmd_table(args):
    table = BRDM_TABLE if getattr(args, "model", False) else BRD_TABLE
    for c in table:
        print(f"{c['code']:14s} {c['when']}\n{'':14s} -> {c['then']} (current best: {c['best']})")
    bad = model_table_problems() if table is BRDM_TABLE else table_problems()
    print("guard:", "passes" if not bad else bad)
    if bad:
        raise SystemExit(1)


def cmd_power(args):
    got = power_table(args.draws)
    for (share, tie, n), v in sorted(got.items(), key=lambda kv: (-kv[0][0], kv[0][1], kv[0][2])):
        want = POWER_FIGURES[(share, tie, n)]
        print(f"share {share:.2f} ties {tie:.1f} n={n:2d}: {v:.3f} (section 1: {want:.2f})")


def cmd_verify(args):
    root = board_root(args.data_dir)
    bad = verify(root)
    for b in bad:
        print("BOARD VERIFY:", b)
    if bad:
        raise SystemExit(f"board verify: {len(bad)} problems")
    print(f"BOARD VERIFY PASSES: {counts(json.loads(board_json(root).read_text()))}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("table")
    p.add_argument("--model", action="store_true", help="BRDM_TABLE (T3) and its guard, in place of day one's")
    p.set_defaults(fn=cmd_table)
    p = sub.add_parser("power")
    p.add_argument("--draws", type=int, default=POWER_DRAWS)
    p.set_defaults(fn=cmd_power)
    p = sub.add_parser("verify")
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_verify)
    p = sub.add_parser("inventory")
    p.add_argument("--tries", type=int, default=TRIES)
    p.set_defaults(fn=cmd_inventory)
    p = sub.add_parser("draw")
    p.add_argument("--data-dir", default=None)
    p.add_argument("--tries", type=int, default=TRIES)
    p.set_defaults(fn=cmd_draw)
    from learn import board_build as BB

    p = sub.add_parser("add-entry")
    p.add_argument("name")
    p.add_argument("--from", dest="src", required=True)
    p.add_argument("--about", required=True)
    p.add_argument("--commit", default=None)
    p.add_argument("--scope", choices=SCOPES, default=None)
    p.add_argument("--candidate", dest="candidate", action="store_true", default=None)
    p.add_argument("--not-candidate", dest="candidate", action="store_false")
    p.add_argument("--rebuilds-di", default=None)
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_add_entry)
    p = sub.add_parser("render")
    p.add_argument("name")
    p.add_argument("--shard", type=BB.shard, default=(0, 1))
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_render)
    p = sub.add_parser("score")
    p.add_argument("name")
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_score)
    p = sub.add_parser("status")
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_status)
    p = sub.add_parser("seal")
    p.add_argument("--answers", required=True)
    p.add_argument("--promote", default=None, metavar="TAG",
                   help="a Keep spare filling the one dropped kept song, the amp split left out (`promote_refusal`)")
    p.add_argument("--reason", default=None)
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_seal)
    p = sub.add_parser("add-songs")
    p.add_argument("--songs", required=True, help="a real.json-form file: the songs to add, excerpts final")
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_add_songs)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main(sys.argv[1:])
