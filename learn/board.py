"""The board: the one measure of the product's job (`docs/board-plan.md`; ledger `board` `phase_board`).

A fixed set of about 20 clean/crunch songs with the guitar exposed. An entry is a method that outputs one preset per
board song; it is read blind by ear against the song, paired per song, ties allowed, beside the current best.
Self-built songs (a stored unit's true DI through a known true preset, in a stored lender's backing) also get the
score; real songs get the ear only. Day one (T2) reads brd-ceil over brd-now on the self-built songs; `BRD_TABLE`
codes the outcome. brd-ceil is a ceiling, never a product candidate: brd-now stays the current best in every cell.

    $MAIN -m learn.board table        # BRD_TABLE and its guard (zero renders)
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
     "presets": {tag: sha256 of presets/<tag>.json}, "presets_sha256": presets_sha(presets)}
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

# --- kinds, files, carriers --------------------------------------------------------------------------------------------
KINDS = ("built", "real")
STATUSES = ("open", "spare", "dropped")
LIVE = ("open", "spare")
SCOPES = ("all", "built")
CARRIER_TRUE = "true-di"               # a self-built song's carrier: its true DI
MULTI_LEAD = (("eagles", "hotel california"),)   # the user, 2026-11-29: two lead guitars, kept distinct, never merged
MERGED_GUITAR = re.compile(r"\b(and|both|all|plus|with)\b|[&+/,]", re.I)
SONG_FILES = {"song": "song.wav", "source": "source.json", "ref": "ref.npy", "backing": "backing.npy",
              "place": "place.json", "carrier": "carrier.npy"}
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


def cells_of(state, table=BRD_TABLE):
    return [c["code"] for c in table if all(state.get(k) == v for k, v in c["match"].items())]


def table_problems(table=BRD_TABLE):
    """(Pure.) The guard: every reachable pair hits exactly one cell, every cell is reachable, the codes are unique, and
    brd-now is the current best in every cell. -> [why]."""
    out = []
    codes = [c["code"] for c in table]
    if len(set(codes)) != len(codes):
        out.append("a code twice")
    hit = set()
    for s in reachable():
        got = cells_of(s, table)
        if len(got) != 1:
            out.append(f"{s} hits {got or 'no cell'}")
        hit.update(got)
    out += [f"{c} is never reached" for c in codes if c not in hit]
    out += [f"{c['code']}: the current best is {c.get('best')!r}, not {NOW}" for c in table if c.get("best") != NOW]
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


def entry_doc(name, about, commit, date, scope, candidate, rebuilds_di, presets):
    """(Pure.) entry.json's body; presets: {tag: sha256 of the preset file}."""
    pre = dict(sorted(presets.items()))
    return {"schema": SCHEMAS["entry"], "name": name, "about": about, "commit": commit, "date": date, "scope": scope,
            "product_candidate": candidate, "rebuilds_di": rebuilds_di, "presets": pre, "presets_sha256": presets_sha(pre)}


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
    mix, gtr = BB.mix_candidate(y, place, parts["backing"])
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
           "mix_mode": place["mode"], "renders": 2, "clip_sha256": file_sha(cp), "alone_sha256": file_sha(ap),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    rp.write_text(json.dumps(rec, indent=1, default=float) + "\n")
    return rec


def render_plan(board, entry, k, n):
    """(Pure.) An entry's songs for one shard: the live songs in its scope, built ones rendered, real ones skipped
    (their carrier is deferred, amendment 5). -> (built tags of this shard, {tag: why skipped})."""
    live = live_tags(board, entry["scope"])
    kinds = {s["tag"]: s["kind"] for s in board["songs"]}
    built = [t for t in live if kinds[t] == "built"]
    skipped = {t: "a real song: its carrier is deferred to the first read that plays real songs (amendment 5)"
               for t in live if kinds[t] == "real"}
    return [t for j, t in enumerate(sorted(built)) if j % n == k], skipped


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
    """One shard of an entry's renders (2 a song, and each song's truth control once: 4), refused unless the entry's
    hashes are on origin/board; a sealed board is verified against its manifest first."""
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
    from learn import trusted_data as T

    k, n = args.shard
    tags, skipped = render_plan(board, e, k, n)
    for t, w in sorted(skipped.items()):
        print(f"{t}: skipped ({w})")
    todo = [t for t in tags if not clip_paths(args.name, t, root)[2].exists()]
    NR.no_separation_beside()
    LO._wait_cap()
    renders, t0 = 0, time.time()
    for t in todo:
        if PS.free_gb() < T.DISK_GUARD_GB:
            raise SystemExit(f"DISK GUARD: free disk below {T.DISK_GUARD_GB:.0f} GB")
        had = control_path(t, root).exists()
        rec = render_song(args.name, t, docs[t], root)
        renders += rec["renders"] + (0 if had else 4)
        print(f"{args.name} {t}: J0 A {rec['j0']['A']:.4f} B {rec['j0']['B']:.4f}; ln/Cen "
              f"{json.dumps(rec['ln_vs_cen'])}; levels {json.dumps(rec['levels_lufs'])}; renders so far {renders}",
              flush=True)
    print(f"BOARD RENDER DONE {args.name} {k}/{n}: {len(todo)} songs, {renders} renders, {time.time() - t0:.0f} s",
          flush=True)


def score_doc(entry, recs, board):
    """(Pure.) score.json's body from an entry's clip records, in the layout `board_page.j0_of` reads: per built song
    "j0" (the held half B's J0: half A is in-sample for brd-ceil) and "j0_by_half" ({"A", "B"}), beside them Cen's J0,
    ln(J0 / Cen's) per half and the knobs against the truth. Refuses a live built song with no record."""
    want = [t for t in live_tags(board, entry["scope"]) if song_of(board, t)["kind"] == "built"]
    miss = [t for t in want if t not in recs]
    if miss:
        raise SystemExit(f"{entry['name']}: {len(miss)} songs not rendered ({miss[:3]})")
    per = {t: {"j0": recs[t]["j0"][HELD_HALF], "j0_by_half": dict(recs[t]["j0"]),
               **{k: recs[t][k] for k in ("cen_j0", "ln_vs_cen", "knobs", "preset_sha256", "levels_lufs")}}
           for t in want}
    out = {}
    for h in ("A", "B"):
        v = [per[t]["ln_vs_cen"][h] for t in want if per[t]["ln_vs_cen"][h] is not None]
        out[h] = {"songs": len(v), "mean_ln_vs_cen": sum(v) / len(v) if v else None}
    return {"entry": entry["name"], "presets_sha256": entry["presets_sha256"], "held": HELD_HALF,
            "searched": SEARCH_HALF, "j0_is": f"half {HELD_HALF} (held)", "halves": out, "songs": per}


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
    candidate) takes its place; anything else leaves it."""
    best = start
    for r in reads:
        if r.get("event") != "read" or r.get("second") != best or r.get("first") not in candidates:
            continue
        if ((r.get("rows") or {}).get("reading") or r.get("reading")) == HEARD_ABOVE:
            best = r["first"]
    return best


def board_table(entries, reads):
    """(Pure.) CLAUDE.local.md's board table: | Entry | What it is | Result against the current best |.
    entries: [entry.json bodies]; reads: reads.jsonl rows."""
    cands = {e["name"] for e in entries if e.get("product_candidate")}
    best = current_best(reads, cands) if entries else None
    lines = ["| Entry | What it is | Result against the current best |", "|---|---|---|"]
    if not entries:
        return "\n".join(lines + ["| (none yet) | The board is being built (T1) | — |"])
    last = {}
    for r in reads:
        if r.get("event") == "read":
            last[r.get("first")] = r
    for e in sorted(entries, key=lambda x: (x["name"] != best, x["date"], x["name"])):
        name = e["name"]
        if name == best:
            res = "the current best"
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


def cmd_table(_args):
    for c in BRD_TABLE:
        print(f"{c['code']:14s} {c['when']}\n{'':14s} -> {c['then']} (current best: {c['best']})")
    bad = table_problems()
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
    sub.add_parser("table").set_defaults(fn=cmd_table)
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
