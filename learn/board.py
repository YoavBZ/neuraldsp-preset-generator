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
    manifest_path(root)     manifest.sha256       `shasum -a 256` lines over SEALED_PARTS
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

## key.json (U6 writes; its sha256 is sealed before publishing)
    {"schema": "board-key-1", "read": rid, "first": name, "second": name, "seed": 20262102, "letters": 2,
     "items": [{"card": int, "tag", "kind", "cls", "artist" (real), "letters": {"A": [name], "B": [name]},
                "repeat_of": card|None}]}
## reads.jsonl rows (`append_read`; `read_once_refusal` refuses a second read)
    {"time", "read": rid, "event": "page"|"read", "first", "second", "key_sha256", "page_sha256",
     "cards", "first_hearings", "answered", "code" (read only), "rows" (read only: `read_rows`' "all")}
## The read: `read_rows(cards, first, second)` over U6's cards
    cards: [{"tag", "kind", "cls", "artist" (real), "repeat": bool, "item": key item, "heard": ladder_ear.unblind
             (item, answer) (None: unanswered or can't judge, dropped), "j0": {name: J0} (built) | None,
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
GROUP_MAX = 2                          # songs from one session or player, kept and spares together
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


def manifest_path(root=None):
    return _r(root) / "manifest.sha256"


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

def manifest(root=None):
    """{relative path: sha256} for every file under SEALED_PARTS (sorted)."""
    r = _r(root)
    out = {}
    for part in SEALED_PARTS:
        p = r / part
        if p.is_file():
            out[part] = file_sha(p)
        elif p.is_dir():
            for f in sorted(x for x in p.rglob("*") if x.is_file()):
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


def write_manifest(root=None):
    """Write manifest.sha256 once (the seal step); -> its sha256."""
    p = manifest_path(root)
    if p.exists():
        raise SystemExit(f"{p} exists: the board is sealed once; a new version adds songs through a new manifest")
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
    """board.json sealed and valid, at least MIN_BUILT open self-built songs, every file's hash the manifest's.
    -> [why] (empty when it passes)."""
    out = []
    bj, mp = board_json(root), manifest_path(root)
    if not bj.exists():
        return [f"{bj}: missing"]
    board = json.loads(bj.read_text())
    if not board.get("sealed"):
        out.append("board.json is not sealed")
    out += board_problems(board)
    n = counts(board)["open_built"]
    if n < MIN_BUILT:
        out.append(f"{n} open self-built songs, under {MIN_BUILT}")
    if not mp.exists():
        out.append(f"{mp}: missing")
    else:
        out += manifest_problems(parse_manifest(mp.read_text()), manifest(root))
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


def draw_refusal(songs):
    """(Pure.) Why a drawn set breaks the declared limits, or None: 6/6 kept and 2/2 spares by class; kept amps 4/4/4;
    one song a DI file; at most GROUP_MAX a session or player; no lender section twice; no label twice; every label of
    its song's class, from another DI file and band or player."""
    kept = [s for s in songs if s["role"] == "kept"]
    spare = [s for s in songs if s["role"] == "spare"]
    for c in CLASSES:
        if sum(s["cls"] == c for s in kept) != KEPT[c]:
            return f"kept {c}: not {KEPT[c]}"
        if sum(s["cls"] == c for s in spare) != SPARES[c]:
            return f"spare {c}: not {SPARES[c]}"
    amps = {a: sum(s["amp"] == a for s in kept) for a in AMPS}
    if sorted(amps.values()) != [AMP_KEPT] * len(AMPS):
        return f"kept amps {amps}, not {AMP_KEPT} each"
    for field, lim in (("cluster", 1), ("group", GROUP_MAX)):
        c = {}
        for s in songs:
            c[s[field]] = c.get(s[field], 0) + 1
        bad = [k for k, v in c.items() if v > lim]
        if bad:
            return f"{field} {bad[0]!r} holds {c[bad[0]]} songs (at most {lim})"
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


def _attempt(rng, units):
    order = list(units)
    rng.shuffle(order)
    songs, clusters, groups, sections, lsess, labs = [], set(), {}, set(), {}, set()
    amps = {a: 0 for a in AMPS}
    for role, need in (("kept", KEPT), ("spare", SPARES)):
        spare_amps = {(c, a): 0 for c in CLASSES for a in AMPS}
        for c in CLASSES:
            for _ in range(need[c]):
                cands = [u for u in order if u["cls"] == c and u["cluster"] not in clusters and
                         groups.get(u["group"], 0) < GROUP_MAX and u["lender"]["section"] not in sections]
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


def board_draw(pool, labels, lends, seed=BOARD_SEED, tries=TRIES):
    """(Pure.) The self-built draw: 12 kept and 4 spares meeting every filter and limit of the plan's section 1, from a
    seeded order; the lender sessions spread as evenly as the pool allows (each pick takes the least-used session
    first). Refuses (`DrawShort`, the shortfall printed) when the pool can't fill it; never relaxes a filter."""
    units, left, sealed = draw_pool(pool, labels, lends)
    for c in CLASSES:
        if sum(u["cls"] == c for u in units) < _need(c):
            raise DrawShort(f"the board's draw is short: {_shortfall(units, left, labels)}")
    rng = random.Random(seed)
    for t in range(1, tries + 1):
        songs = _attempt(rng, units)
        if songs is not None and draw_refusal(songs) is None:
            spread = {"lender_sessions": {}, "amps": {}, "groups": {}, "classes": {}}
            for s in songs:
                for k, v in (("lender_sessions", s["lender"]["session"]), ("amps", s["amp"]), ("groups", s["group"]),
                             ("classes", s["cls"])):
                    spread[k][v] = spread[k].get(v, 0) + 1
            return {"schema": SCHEMAS["draw"], "seed": seed, "attempts": t,
                    "pool": {"units": len(pool), "eligible": len(units),
                             "by_class": {c: sum(u["cls"] == c for u in units) for c in CLASSES}},
                    "left_out": dict(sorted(left.items())), "sealed_overlap": sealed, "songs": songs,
                    "spread": {k: dict(sorted(v.items())) for k, v in spread.items()}}
    raise DrawShort(f"the board's draw is short: no draw met the limits in {tries} attempts; "
                    f"{_shortfall(units, left, labels)}")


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
    """First hearings answered (ranked, not can't-judge)."""
    return sum(1 for c in cards if not c.get("repeat") and c.get("heard"))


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
            "first_hearings": n_first, "rows": rows, "report": report}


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


# --- commands ------------------------------------------------------------------------------------------------------------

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
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main(sys.argv[1:])
