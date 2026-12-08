"""The board's pages and its read (`docs/board-plan.md` section 4; unit U6). Every page renders nothing: it plays the
clips the render side wrote.

    $MAIN -m learn.board_page smoke [--data-dir D]                          # two cards of test tones (the clip loader)
    $MAIN -m learn.board_page scope [--data-dir D]                          # keep or drop: one card a self-built song
    $MAIN -m learn.board_page scope-answers --answers FILE [--data-dir D]   # -> scope/verdicts.json
    $MAIN -m learn.board_page page --read day1 [--first brd-ceil --second brd-now] [--data-dir D]
    # the key's sha256 goes into the ledger (phase_board_day1_key; later reads phase_board_read_<id>) before publishing
    $MAIN -m learn.board_page read --read day1 --answers FILE [--data-dir D]   # the rows and the BRD code, once
    $MAIN -m learn.board_page outcome --read day1 [--data-dir D]             # the code, its report, the ledger record
    $MAIN -m learn.board_page alone --read day1 [--data-dir D]               # on BRD-not-heard: page 1 with no backing
    # T3 (board version 2):
    $MAIN -m learn.board_page scope --real [--data-dir D]                    # keep or drop: one card a real candidate
    $MAIN -m learn.board_page scope-answers --real --answers FILE [--data-dir D]   # -> scope-v2/verdicts.json
    $MAIN -m learn.board_page page --read model-1 [--data-dir D]             # brd-model over brd-now, built and real
    $MAIN -m learn.board_page read --read model-1 --answers FILE [--data-dir D]   # BRDM_TABLE's cell, once
    $MAIN -m learn.board_page outcome --read model-1 [--data-dir D]          # the cell, rows, D5 note, confounds
    # T4 (brd-search over brd-model, board version 2, the open built songs only):
    $MAIN -m learn.board_page hold [--data-dir D]                            # the score's hold check -> reads/brds-1/hold.json
    $MAIN -m learn.board_page hold --user-yes "WORDS" [--data-dir D]        # on a hold, the user's ask to hear it, recorded
    $MAIN -m learn.board_page page --read brds-1 [--data-dir D]              # refused before the entry's seal, the hold
    $MAIN -m learn.board_page read --read brds-1 --answers FILE [--screen F] [--data-dir D]   # BRDS_TABLE's cell, once
    $MAIN -m learn.board_page read --read brds-1 [--screen F] [--data-dir D]                  # held: BRDS-held, no page
    $MAIN -m learn.board_page outcome --read brds-1 [--data-dir D]           # the cell, the home-ground note, the hold
    # T4b (brd-rebuild over brd-model, board version 2, the open built songs only; no --screen):
    $MAIN -m learn.board_page hold --read brdr-1 [--user-yes "WORDS"] [--data-dir D]   # -> reads/brdr-1/hold.json
    $MAIN -m learn.board_page page --read brdr-1 [--data-dir D]              # refused before the entry's seal, the hold
    $MAIN -m learn.board_page read --read brdr-1 [--answers FILE] [--data-dir D]   # BRDR_TABLE's cell, once
    $MAIN -m learn.board_page outcome --read brdr-1 [--data-dir D]           # the cell, the hold, the beside groups

**The regular layout only** (`ladder_ear`, `ear_vreal`, `c1a_ear`): one card a song with its own play buttons (the
Song and the lettered versions, looping together, switching instantly) and its own answer buttons; ranks with ties
(the same rank for any that can't be told apart), closeness and confidence optional, a can't-judge mark and a note;
answers saved in the page's db (`answers/<build>`) and in the browser, with Export. The intro asks for headphones and
the page asks what the listener plays it on (saved as the answers' `device`). Cards are headed "Song 1", "Song 2"; the
page names no self-built song's title, tag or source, no entry and no path (`board.leaks`).

**A read page** (`page`): the songs both entries cover (open; day one: the 12 self-built songs), 2 letters (first and
second; identical clips share one letter), and 2 repeats, one clean and one crunch, at least 4 cards after the first
hearing, the order and letters seeded (`board.PAGE_SEED`, `ladder_ear.page_order`). Every clip is levelled to -23 LUFS
by `ear_vreal.level_group` and held within 0.5 LU of the Song (`ladder_ear.level_refusal`; a miss stops), faded, and
written as clips/<id>.mp4 (`afconvert -f mp4f -d aac`, 96 kbps, mono). The page loads each clip with `fetch` and
`decodeAudioData`; its inline twin (artifact-inline.html) carries the same clips as base64 too, used if a fetch fails
in the viewer (the smoke page tells which worked). Written once: key.json (board-key-1, with `build`, `sitting` and
each item's `id`), page/index.html, page/artifact.html, page/artifact-inline.html, page/clips/, page/files.json (the
Artifact file map: the page and each clip's path). `reads.jsonl` gets the page's row.

**The seal** (the review's binding fix 1): `page` and `alone` play the sealed songs only, so board.json's and its
manifest's sha256 must be origin/board's `phase_board_seal` (`board.require_board_seal`), then `board.verify`.

**The read** (`read`): the key's sha256 must be the ledger's on origin/board (`board.require_seal`, field `sha256`),
the read is made once (`board.read_once_refusal`), and a page under 85% of its first hearings answered is refused
(`board.min_read`; logged as a `void` event: BRD-void, finish the page). A "Can't judge this one" mark is an answer for
that rule and never enters the share (binding fix 2); unanswered and can't-judge are reported apart. Cards
(`read_cards`) go to `board.read_rows` and, on day one, `board.day1_outcome` and its four-cell `BRD_TABLE`. Beside,
never deciding: the self-built songs by lender session (`lender_rows`). -> reads/<id>/answers.json (the raw answers),
read.json; reads.jsonl's `read` row. Every page's text is checked for leaks before anything of it is written.

**Clips and scores the render side writes** (the interface; `clip_paths`, `j0_of`):
    songs/<tag>/ref.npy                 the Song: the excerpt as a card plays it, mono 48 kHz
    entries/<name>/clips/<tag>.npy      the entry's render placed in the song, mono 48 kHz, the Song's length
    entries/<name>/clips/<tag>-alone.npy  the same render with no backing (the guitar-alone page)
    truth/<tag>/guitar.npy              the true guitar alone (the guitar-alone page's Song; built songs only)
    entries/<name>/score.json           {"songs": {tag: {"j0": J0, "j0_by_half": {"A": J0, "B": J0}}}} (self-built)

**The scope page** (`scope`): one card a live self-built song (day one), the Song only (the orchestrator, 2026-11-29:
no entry is heard before day one's blind page, so it needs the built songs' files only, no render), and five answers: Keep, "Drop: too heavy or too dense", "Drop: guitar buried", "Drop: processed or broken",
Not sure. Only Keep stays in (Not sure counts as a drop, as on every scope page). -> scope/key.json, scope/page/;
`scope-answers` -> scope/verdicts.json {build, verdicts: {tag: verdict}, keep, drop, notes}.

**T3: the real scope page** (`scope --real`, `board.REAL_SCOPE_RULE`): one card a real candidate of
real-v2/excerpts.json whose carrier passes its checks (`board_build stage-real`'s place.json), the Song only, the
title, the part and the guitar on the card, and the six answers `board.REAL_SCOPE_ANSWERS` (Keep, "Drop: singing in
it", "Drop: guitar buried", "Drop: not this part, or another lead guitar", "Drop: too heavy or too dense", Not sure),
each drop explained in plain words in the intro. Refused unless excerpts.json's sha256 is `phase_board_real_excerpts`'
on origin/board. -> scope-v2/key.json (the cards, the levels, the songs left off), scope-v2/page/; reads.jsonl is not
touched. `scope-answers --real` -> scope-v2/verdicts.json {build, verdicts: {"<tag>/<cand>": verdict}, keep, drop,
notes, device, excerpts_sha256}, `board_real final`'s input.

**T3: page model-1** (`page --read model-1`): any read other than day one is refused unless day one's read.json holds
BRD-heard (`board.model_page_refusal`); model-1 reads brd-model over brd-now on board version 2, sealed: every open song
both entries cover, built and real, once, and 2 repeats (one clean, one crunch). `read`: real cards carry their song's
`seen_by.carrier_recipe`; model-1 is coded by `board.entry_outcome(..., BRDM_TABLE)` (its void cell BRDM-void below 85%
answered), with the rows by recipe, the page-2 trigger, the D5 note and, with real rows, `board.REAL_CONFOUNDS`.
`outcome` prints the cell, the rows apart, the page-2 trigger, the D5 note, the confounds and the ledger's record
(phase_board_read_model-1_outcome: the code and read.json's sha256). The model-1 audit's three corrections
(`board.real_cards`): the real songs on the page are counted with their can't-judge cards, apart from the judged ones,
so "no real songs" is claimed only when no real card was shown; the page-2 trigger fires on real cards shown whose row
is not known by ear; the D5 note's home-ground chance simulates the real songs on the page at 0.5. They change no cell.

**T4: page brds-1** (`learn/board_search.py`'s declaration, plan section 3.7, amendments 5, 6 and 10): brd-search over
brd-model on board version 2's open built songs (12 first hearings and 2 repeats, 14 cards, 2 letters, no real card;
every open built song must be in both entries). Before the page, `hold` (zero renders) runs `board_search.hold_rule` on
both entries' score.json (half B, the page's built songs) and writes reads/brds-1/hold.json once; if it holds, the page
is not built unless the user's ask to hear it is recorded (`hold --user-yes`). `page` refuses unless model-1's cell made
brd-model the current best, brd-search's entry is sealed on origin/board (`board.entry_seal_refusal`), and hold.json
is written and does not hold (or the user asked). A song the search fell back on (entry.json's `fallbacks`: brd-model's
preset) plays on one letter and leaves the read (`same_letter`); the key lists them. `read` codes `BRDS_TABLE` by
`board_search.brds_outcome` (25 states: `held`, then BRDM's 24), its void cell BRDS-void (`board_search.void_code_of`);
with no page and a hold not overridden, `read` (no answers) records BRDS-held. Every BRDS cell carries the home-ground
note with the screen's ts-embed and ts-embed-oof rows (`--screen`: the screen read's JSON, default
<data>/board-screen/screen/read.json).

**T4b: page brdr-1** (`learn/board_rebuild.py`'s declaration; the plan's section 3.5, the review's amendments 1 and
3): the same held-read path (`HELD_READS`: brds-1 and brdr-1 share `hold`, `page`, `read` and `outcome`), brd-rebuild
over brd-model, 12 first hearings and 2 repeats, the fallbacks on one letter. `hold --read brdr-1` also writes the
beside groups by the score (`rebuild_beside`: clean and crunch, fold 0 and fold 2, the flagged song, the fallbacks,
the spares, whether the picked amp is the truth's, per song the lag, the controls moved and O5's balance offsets).
`read` codes `BRDR_TABLE` by `board_rebuild.brdr_outcome`: the flagged song (entry.json's `flagged`, in the key) is on
the page but read beside, the other open built songs decide; the void is the whole page's. Every BRDR cell carries
the home-ground note with the offsets, the hold and its groups, and the real songs' line (out of scope, O4). No screen
read is needed.

**T4d: page brdt-1** (`build_read_page_n`, run by `learn/board_retrain_read.py`): the same regular layout with n
entries (three: brd-rebuild-2, brd-rebuild, brd-model). Each song's entries whose clips (or presets) are identical share
one letter (`clip_groups`); the seeded order and repeats are `ladder_ear.page_order`'s; then the letters are balanced
within class over the cards with the same letter groups (`balance_letters_n`: Latin rotations, a class's cards ordered
by lender session first), and a repeat moves every group one letter on. The key names the entries and the deciding pair
(`first` over `second`), records the groups, the clips' sha256 and the balance, and re-derives from its seed
(`key_problems_n`). `j0_of_n` reads every entry's score under each song's root. The two-entry page is unchanged.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_rebuild as RB  # noqa: E402  (stdlib at import)
from learn import board_search as S  # noqa: E402  (stdlib at import)

SR = 48000
KBPS = 96
SMOKE = "smoke"
ALONE_SUFFIX = "-alone"
SCOPE_SCHEMA = "board-scope-1"
SCOPE_V2 = "scope-v2"                  # the real songs' scope page (board version 2)
SCOPE_VERDICTS = (("keep", "Keep"), ("dense", "Drop: too heavy or too dense"), ("buried", "Drop: guitar buried"),
                  ("processed", "Drop: processed or broken"), ("unsure", "Not sure"))
KEEP = "keep"
DEVICES = (("headphones", "Headphones"), ("earbuds", "Earbuds"), ("speakers", "Speakers"),
           ("built-in", "Phone or laptop speaker"))
SAVE_LINE = "Answers are saved in this browser as you go; tap <b>Export</b> any time and send the text."
LEAK_WORDS = ("brd-", "ceil", "brd_", "true preset", "truth", "self-built", "ladder", "lender", "GOAT", "BKS", "panel",
              "X-LANCE", "search", "J0")


# --- paths --------------------------------------------------------------------------------------------------------------

def scope_dir(root=None):
    return B._r(root) / "scope"


def clip_paths(tag, name, root=None, alone=False):
    """(The Song's clip, the entry's clip) for one song: placed in the song, or with no backing (`alone`)."""
    if alone:
        return B.truth_dir(tag, root) / "guitar.npy", B.clips_dir(name, root) / f"{tag}{ALONE_SUFFIX}.npy"
    return B.song_dir(tag, root) / B.SONG_FILES["ref"], B.clips_dir(name, root) / f"{tag}.npy"


def seal_key(rid):
    return B.KEY_DAY1_KEY if rid == B.DAY1 else B.READ_KEY_PREFIX + rid


# --- the pure parts (tests/test_board_page.py) ---------------------------------------------------------------------

def sitting_of(rid):
    """The seeded order's offset: day one 0, any other read a fixed number from its id (pure)."""
    return 0 if rid == B.DAY1 else int(hashlib.sha256(rid.encode()).hexdigest()[:6], 16)


def order_items(songs, first, second, same, seed=B.PAGE_SEED, sitting=0):
    """The page's items (pure apart from `random`): every song once and two repeats (one clean, one crunch) in a seeded
    order, each song's two entries on seeded letters, identical clips on one letter (`same`: {tag: bool}), a repeat on
    other letters. songs: [board song] -> [{card, id, tag, kind, cls, artist?, letters: {A: [names]}, repeat_of}]."""
    from learn import ladder_ear as LE

    cards = [{"key": s["tag"], "cls": s["class"], "groups": [(first, second)] if same.get(s["tag"]) else [(first,), (second,)]}
             for s in songs]
    by = {s["tag"]: s for s in songs}
    got = LE.page_order(cards, sitting, seed=seed, gap=LE.GAP)
    num = {it["id"]: it["n"] for it in got}
    out = []
    for it in got:
        s = by[it["key"]]
        x = {"card": it["n"], "id": it["id"], "tag": s["tag"], "kind": s["kind"], "cls": s["class"],
             "letters": {k: list(v) for k, v in sorted(it["letters"].items())},
             "repeat_of": num[it["repeat_of"]] if it["repeat_of"] else None}
        if s["kind"] == "real":
            x["artist"] = s["artist"]
        out.append(x)
    return out


def key_doc(rid, first, second, items, build, seed=B.PAGE_SEED, sitting=0, render_path=None):
    return {"schema": B.SCHEMAS["key"], "read": rid, "first": first, "second": second, "seed": seed, "sitting": sitting,
            "letters": B.DAY1_LETTERS, "build": build, "items": items,
            "render_path": B.RENDER_PATH if render_path is None else render_path}


def key_problems(key, songs, same):
    """(Pure.) The key re-derived from its seed: [] when its letters and order are the seed's."""
    again = order_items(songs, key["first"], key["second"], same, key["seed"], key["sitting"])
    return [] if again == key["items"] else ["the key's letters or order are not its seed's"]


def first_hearings(items):
    return sum(1 for it in items if not it["repeat_of"])


def read_cards(key, answers, j0s, recipes=None):
    """(Pure apart from the unblinding.) The read's cards (`board.read_rows`' form) from the key and the answers.
    j0s: {tag: {name: J0}} (self-built songs with scores) and optionally {tag: {"by_half": {...}}}. recipes: {tag: the
    real song's `seen_by.carrier_recipe`}, carried on each real card as "recipe" (`board.recipe_rows`)."""
    from learn import ladder_ear as LE

    out = []
    for it in key["items"]:
        item = {**it, "letters": {k: tuple(v) for k, v in it["letters"].items()}}
        j = j0s.get(it["tag"]) or {}
        c = {"tag": it["tag"], "kind": it["kind"], "cls": it["cls"], "repeat": bool(it["repeat_of"]), "item": item,
             "heard": LE.unblind(item, answers.get(it["id"])),
             "cant_judge": bool((answers.get(it["id"]) or {}).get("scope")),
             "j0": j.get("j0") if it["kind"] == "built" else None}
        if it["kind"] == "real":
            c["artist"] = it.get("artist")
            c["recipe"] = (recipes or {}).get(it["tag"])
        if j.get("by_half"):
            c["j0_by_half"] = j["by_half"]
        out.append(c)
    return out


def lender_rows(cards, board, first, second):
    """(Pure apart from the interval helpers.) Beside, never deciding: the self-built songs split by their record's
    `seen_by.lender_session`, one `board.read_rows` "all" row a session (None where no card of it was heard)."""
    sess = {s["tag"]: (s.get("seen_by") or {}).get("lender_session") for s in board["songs"] if s["kind"] == "built"}
    out = {}
    for name in sorted({v for v in sess.values() if v}):
        sub = [c for c in cards if c["kind"] == "built" and sess.get(c["tag"]) == name]
        out[name] = B.read_rows(sub, first, second)["all"]
    return out


def repeats_agree(key, answers):
    """Each repeat against its first hearing (pure): the first entry's preference both times, or None if unanswered."""
    from learn import ladder_ear as LE

    by = {it["card"]: it for it in key["items"]}
    out = []
    for it in key["items"]:
        if not it["repeat_of"]:
            continue
        pair = []
        for x in (by[it["repeat_of"]], it):
            item = {**x, "letters": {k: tuple(v) for k, v in x["letters"].items()}}
            h = LE.unblind(item, answers.get(x["id"]))
            pair.append(None if h is None else LE.pref(h, key["first"], key["second"]))
        out.append({"card": it["card"], "of": it["repeat_of"], "prefs": pair,
                    "same": None if None in pair else pair[0] == pair[1]})
    return out


def scope_verdicts(answers, items, verdicts=SCOPE_VERDICTS, key=lambda it: it["tag"]):
    """A stored scope `answers` -> {key(item): verdict} (a self-built song's tag; a real candidate's "<tag>/<cand>");
    refuses a partial sitting and an id or verdict the page never showed."""
    tag_of = {it["id"]: key(it) for it in items}
    known = {v for v, _ in verdicts}
    ids = {k: a for k, a in answers.items() if k in tag_of}
    bad = [k for k, a in answers.items() if (k in tag_of and (a or {}).get("conf") not in known)]
    if bad:
        raise SystemExit(f"answers this page never offered: {bad}")
    missing = [k for k in tag_of if k not in ids]
    if missing:
        raise SystemExit(f"{len(missing)} of {len(tag_of)} cards have no answer")
    return {tag_of[k]: a["conf"] for k, a in ids.items()}


# --- the page's HTML and player -----------------------------------------------------------------------------------------

LOAD_JS_OLD = """function bytes(k) { const b = atob(CLIPS[k]); const u = new Uint8Array(b.length);
  for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u.buffer; }
function decode(k) { if (!bufs[k]) bufs[k] = new Promise((ok, no) => actx.decodeAudioData(bytes(k), ok, no));
  return bufs[k]; }"""
LOAD_JS_NEW = """function b64(s) { const b = atob(s); const u = new Uint8Array(b.length);
  for (let i = 0; i < b.length; i++) u[i] = b.charCodeAt(i); return u.buffer; }
let LOADER = null;
function loaded(how) { if (LOADER === how) return; LOADER = how; ans._loader = how; save();
  const el = document.getElementById("loader");
  if (el) el.textContent = {files: "The clips loaded from the page's files.", inline: "The clips loaded from inside the page.",
    failed: "The clips did not load."}[how]; }
async function bytes(k) { const c = CLIPS[k];
  try { const r = await fetch(c.u); if (!r.ok) throw new Error("fetch " + r.status);
    const a = await r.arrayBuffer(); loaded("files"); return a; }
  catch (e) { if (c.b) { loaded("inline"); return b64(c.b); } loaded("failed"); throw e; } }
function decode(k) { if (!bufs[k]) { bufs[k] = bytes(k).then(a => new Promise((ok, no) => actx.decodeAudioData(a, ok, no)));
    bufs[k].catch(() => { delete bufs[k]; }); }
  return bufs[k]; }"""
DEVICE_JS = """
const devs = Array.from(document.querySelectorAll(".device button"));
function markDev() { devs.forEach(b => b.setAttribute("aria-pressed", String(ans.device === b.dataset.dev))); }
devs.forEach(b => b.addEventListener("click", () => {
  ans.device = ans.device === b.dataset.dev ? undefined : b.dataset.dev; save(); markDev(); }));
const paintCards = paint;
paint = function () { paintCards(); markDev(); };
"""
READ_JS_EDITS = (
    ('const STORE = "ladder-ear:" + DATA.build;', 'const STORE = "board:" + DATA.build;'),
    ("const NAMES = {ref: \"the record's guitar\",", 'const NAMES = {ref: "the Song",'),
    ('const lines = ["ladder-ear build "', 'const lines = ["board build "'),
    ('a.download = "ladder-ear-answers-"', 'a.download = "board-answers-"'),
    (LOAD_JS_OLD, LOAD_JS_NEW),
)
SCOPE_JS_EDITS = (
    ('const STORE = "real-song-exam:" + DATA.build;', 'const STORE = "board-scope:" + DATA.build;'),
    ("const NAMES = {ref: \"the record's guitar\", A: \"A\",", 'const NAMES = {ref: "the Song", A: "A",'),
    ('const full = it.dataset.letters.split("").every(l => r[l]);', "const full = !!a.conf;"),
    ('const lines = ["ear-vreal build "', 'const lines = ["board-scope build "'),
    ('a.download = "ear-vreal-answers-"', 'a.download = "board-scope-answers-"'),
    (LOAD_JS_OLD, LOAD_JS_NEW),
)
CARD_EDITS = (("<h3>Recording ", "<h3>Song "), ("Record (R)</button>", "Song (R)</button>"),
              ("1 closest to the Record", "1 closest to the Song"), ("How close is each one to the Record?",
                                                                     "How close is each one to the Song?"))


def _edit(js, edits, what):
    for old, new in edits:
        if old not in js:
            raise SystemExit(f"{what} changed: {old[:60]!r}")
        js = js.replace(old, new)
    return js


def _with_device(js):
    if not js.rstrip().endswith("paint();"):
        raise SystemExit("the player's end changed")
    return js.rstrip()[:-len("paint();")] + DEVICE_JS + "paint();\n"


def read_js():
    """The ladder page's player (`ladder_ear.player_js`: each card's own letters, ties, can't-judge, play and change
    times), loading clips by fetch with the base64 fallback, and the listening-device choice."""
    from learn import ladder_ear as LE

    return _with_device(_edit(LE.player_js(), READ_JS_EDITS, "the ladder page's player"))


def scope_js():
    """The exam's player (`real_song_exam.player_js`) for the scope cards: the verdicts are its `.conf` answers."""
    from learn import real_song_exam as X

    return _with_device(_edit(X.player_js(), SCOPE_JS_EDITS, "the exam's player"))


def device_html():
    return ('<div class="conf device"><span>What are you listening on?</span>'
            + "".join(f'<button type="button" data-dev="{v}" aria-pressed="false">{t}</button>' for v, t in DEVICES)
            + "</div>")


def intro(kind, count):
    """The page's intro: what plays, how to answer, headphones asked for, and the device choice."""
    if kind == "alone":
        what = ("<b>Song</b> is the song's guitar on its own. The lettered versions are the same guitar performance "
                "through other presets, also on their own")
    elif kind == SMOKE:
        what = ("A check of the page before the real one: <b>Song</b> and the letters are test tones. Play each, "
                "switch between them, give any ranks, and tell me whether they played")
    else:
        what = ("<b>Song</b> is the recording. The lettered versions are the same recording with the guitar in another "
                "tone, playing <b>the very same performance</b>, so every note lines up and only the guitar's tone "
                "differs")
    return (f'<h1>Which one sounds most like the song?</h1>\n<p class="intro">{count} songs of about 10 seconds, looping. '
            f"{what}. Everything loops together and switches instantly at the same moment: tap a button, or press R and "
            "the letters (or 1-3); Space stops. All clips are set to the same loudness. <b>Headphones, please.</b></p>\n"
            '<p class="intro">For each song, rank the letters: 1 is closest to the Song. Give the same rank to any you '
            "can't tell apart. Rating how close each one is, and saying whether you are sure, are optional. If you "
            "can't judge a song at all, tap <b>Can't judge this one</b>. Which is which is hidden and shuffled per song, "
            f"and a couple of songs come back later. {SAVE_LINE}</p>\n{device_html()}\n"
            '<p class="intro" id="loader"></p>')


def scope_intro(count):
    return ('<h1>Keep or drop</h1>\n<p class="intro">'
            f"{count} songs of about 10 seconds, looping. Keep a song if its guitar is clearly heard and it is a clean or "
            "crunch song whose guitar tone you could judge. Drop it if it is too heavy or too dense, if the guitar is "
            "buried, or if it sounds processed or broken. Only Keep stays in, so Not sure counts as dropped. Tap Song, "
            "or press R; Space stops. All songs are set to the same loudness. <b>Headphones, please.</b> "
            f"{SAVE_LINE}</p>\n{device_html()}\n" + '<p class="intro" id="loader"></p>')


def scope_real_intro(count):
    """The real scope page's intro, in plain words (each drop says what it means)."""
    return ('<h1>Keep or drop: the real songs</h1>\n<p class="intro">'
            f"{count} clips of about 10 seconds from the real recordings, looping. Some songs come twice, from two "
            "moments of the same part. Each card names the song, the part and, where the song has two lead guitars, "
            "the guitarist it should be. <b>Keep</b> a clip if that guitar is clearly heard, it is that part, and its "
            "tone is clean or crunch, one you could judge. Otherwise tap the reason: <b>singing in it</b> (a voice "
            "sings over any of it); <b>guitar buried</b> (the guitar is hard to hear under the rest); <b>not this part, "
            "or another lead guitar</b> (it is another section, or a different guitarist plays the lead); <b>too heavy "
            "or too dense</b> (too distorted or too crowded to judge the tone). If you can't decide, tap <b>Not "
            "sure</b>: it counts as dropped. Each song keeps its first kept clip. Tap Song, or press R; Space stops. "
            "All clips are set to the same loudness. <b>Headphones, please.</b> "
            f"{SAVE_LINE}</p>\n{device_html()}\n" + '<p class="intro" id="loader"></p>')


def real_scope_items(ex, songs, passing):
    """(Pure.) The real scope page's cards before the seeded order: one a candidate of excerpts.json whose carrier
    passes (`passing`: {(tag, cand): bool}). songs: real.json's records by tag. -> (items, {tag: why left off})."""
    items, off = [], {}
    for t, e in sorted(ex["songs"].items()):
        s = songs[t]
        got = [c for c in e["candidates"] if passing.get((t, c["id"]))]
        if not got:
            off[t] = "no candidate's carrier passes its checks (amendment 7)"
        for c in got:
            items.append({"tag": t, "candidate": c["id"], "rank": c["rank"], "excerpt": list(c["excerpt"]),
                          "title": s["title"], "artist": s["artist"], "part": s["part"], "guitar": s.get("guitar"),
                          "cls": s["class"]})
    return items, off


def cards_html(items, total):
    """The ladder page's cards (`ladder_ear.cards_html`), headed Song 1, Song 2, with the Song in place of the Record."""
    from learn import ladder_ear as LE

    html = LE.cards_html(items, total)
    for old, new in CARD_EDITS:
        if html.count(old) != len(items):
            raise SystemExit(f"the ladder page's cards changed: {old!r}")
        html = html.replace(old, new)
    return html


def real_heading(it):
    """A real scope card's heading: the title, then the artist, the part and, where named, the guitar (escaped)."""
    import html as H

    who = f'{H.escape(it["artist"])}: {H.escape(it["part"])}'
    if it.get("guitar"):
        who += f', played by {H.escape(it["guitar"])}'
    return f'<h3>Song {it["n"]}: {H.escape(it["title"])}</h3><p class="who">{who}</p>'


def scope_cards_html(items, verdicts=SCOPE_VERDICTS, heading=None):
    """One card a song (or a real candidate): the Song to play (no entry's render: the orchestrator, 2026-11-29), the
    verdicts as its answers, and a note. heading(item): the card's heading html (default "Song N")."""
    out = []
    for it in items:
        vs = "".join(f'<button type="button" data-c="{v}">{t}</button>' for v, t in verdicts)
        h = heading(it) if heading else f'<h3>Song {it["n"]}</h3>'
        out.append(
            f'<article class="item" data-id="{it["id"]}" data-n="{it["n"]}" data-letters="">'
            f'<div class="num">{it["n"]} / {len(items)}</div>{h}<div class="plays">'
            '<button type="button" class="src" data-k="ref" aria-pressed="false">Song (R)</button>'
            '<button type="button" class="stop" aria-label="Stop">&#9632;</button></div><p class="now"></p>'
            f'<div class="q">Keep or drop?</div><div class="conf verdicts">{vs}</div>'
            '<input class="note" type="text" placeholder="Note (optional)" aria-label="Note">'
            '<div class="done"></div></article>')
    return "".join(out)


SCOPE_CSS = ".verdicts { display:grid; grid-template-columns:1fr; gap:8px; }\n.verdicts button { min-height:52px; }\n" \
            ".device { margin:.8rem 0; }\n"


def page_html(head, cards, clips, build, items, js, css_extra=""):
    """The local page (`ear_vreal.PAGE`'s frame): head (the intro), cards, the clip map, the data. -> (html, css, js)."""
    from learn import ear_vreal as E
    from learn import ladder_ear as LE

    css = E.CSS + LE.CSS_EXTRA + SCOPE_CSS + css_extra
    a, b = E.PAGE.index("<h1>"), E.PAGE.index("@@CARDS@@")
    data = json.dumps({"build": build, "items": [{"id": it["id"], "n": it["n"]} for it in items]})
    page = (E.PAGE[:a] + head + "\n" + E.PAGE[b:]).replace("@@CARDS@@", cards).replace("@@CSS@@", css) \
        .replace("@@DATA@@", data).replace("@@CLIPS@@", json.dumps(clips)).replace("@@JS@@", js)
    return page.replace("<title>Record tone check</title>", "<title>Song tone check</title>"), css, js


def artifact_html(page, css, js, title, ladder=True):
    """The Artifact viewer's page (`c1a_ear.artifact_page`: answers kept in the page's db); the ladder player's first-play
    stamp armed once the db has restored (`ladder_ear.SYNC_END`)."""
    from learn import c1a_ear as C
    from learn import ladder_ear as LE

    art = C.artifact_page(page, css, js).replace("<title>Record A/B Check</title>", f"<title>{title}</title>")
    if ladder:
        if art.count(LE.SYNC_END[0]) != 1:
            raise SystemExit("C1a's db sync changed: its end")
        art = art.replace(*LE.SYNC_END)
    return art


def text_part(page):
    """The page's text a listener can see or a reader of its source can read, the clips' data left out."""
    a = page.index('<script id="clips"')
    return page[:a] + page[page.index("</script>", a):]


# --- clips (numpy, afconvert) -------------------------------------------------------------------------------------------

def level_group(group):
    """Every clip of a card to -23 LUFS (`ear_vreal.level_group`), each within 0.5 LU of the Song after levelling
    (`ladder_ear.level_refusal`). -> (levelled, info, lufs, off)."""
    import numpy as np

    from analysis import io
    from learn import ear_vreal as E
    from learn import ladder_ear as LE

    g = {k: np.asarray(v, np.float64) for k, v in group.items()}
    if len({len(v) for v in g.values()}) != 1:
        raise SystemExit(f"clip lengths differ: { {k: len(v) for k, v in g.items()} }")
    lev, info = E.level_group(g)
    lufs = {k: io.loudness_lufs(io.from_samples(y.reshape(-1, 1), SR)) for k, y in lev.items()}
    return lev, info, lufs, LE.level_refusal(lufs)


def write_mp4(y, out, cache):
    """A levelled clip, faded, -> out (.mp4, AAC 96 kbps mono, `afconvert -f mp4f -d aac`). -> its sha256."""
    import numpy as np
    import soundfile as sf

    from learn import build_data_review as BDR

    y = BDR.fade(np.asarray(y, np.float64))
    cache.mkdir(parents=True, exist_ok=True)
    flac = cache / f"{hashlib.sha256(y.astype(np.float32).tobytes()).hexdigest()[:16]}.flac"
    if not flac.exists():
        sf.write(str(flac), y, SR, subtype="PCM_24")
    m4 = cache / f"{flac.stem}-{KBPS}.mp4"
    if not m4.exists():
        tmp = m4.with_name(m4.stem + ".tmp.mp4")
        subprocess.run(["afconvert", "-f", "mp4f", "-d", "aac", "-b", str(KBPS * 1000), str(flac), str(tmp)], check=True)
        tmp.replace(m4)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(m4.read_bytes())
    return B.file_sha(out)


def write_pages(pdir, head, cards, items, clips_audio, js, title, words, ladder=True):
    """Every clip as clips/<id>.mp4; the local page, its Artifact page and its inline twin; the file map. clips_audio:
    {clip id: levelled y}. The page's text is checked for leaks (`board.leaks` on `words` and the path patterns) before
    anything is written: on a hit nothing is written and it refuses. -> {build, page_sha256, files, bytes}."""
    if pdir.exists() and any(pdir.iterdir()):
        raise SystemExit(f"{pdir} holds a page already: a rebuild hides the listener's stored answers")
    probe, _, _ = page_html(head, cards, {cid: {"u": f"clips/{cid}.mp4"} for cid in clips_audio}, "0" * 12, items, js)
    refuse_leaks(text_part(probe), words)
    cache = pdir.parent / "aac-cache"
    files, shas = {}, {}
    for cid, y in clips_audio.items():
        out = pdir / "clips" / f"{cid}.mp4"
        shas[cid] = write_mp4(y, out, cache)
        files[f"clips/{cid}.mp4"] = str(out)
    build = hashlib.sha256((json.dumps(sorted(shas.items())) + json.dumps([it.get("letters") for it in items])
                            + os.urandom(8).hex()).encode()).hexdigest()[:12]
    url = {cid: {"u": f"clips/{cid}.mp4"} for cid in clips_audio}
    inline = {cid: {"u": f"clips/{cid}.mp4", "b": base64.b64encode((pdir / "clips" / f"{cid}.mp4").read_bytes()).decode()}
              for cid in clips_audio}
    page, css, js2 = page_html(head, cards, url, build, items, js)
    page_in, _, _ = page_html(head, cards, inline, build, items, js)
    (pdir / "index.html").write_text(page)
    (pdir / "artifact.html").write_text(artifact_html(page, css, js2, title, ladder))
    (pdir / "artifact-inline.html").write_text(artifact_html(page_in, css, js2, title, ladder))
    fmap = {"page": str(pdir / "artifact.html"), "inline_page": str(pdir / "artifact-inline.html"), "build": build,
            "files": files, "note": "publish the page with its clips at these names; if a clip's fetch fails in the "
                                    "viewer, publish the inline page instead (the same build, the same answers)"}
    (pdir / "files.json").write_text(json.dumps(fmap, indent=1) + "\n")
    size = sum((pdir / "clips" / f"{c}.mp4").stat().st_size for c in clips_audio)
    return {"build": build, "page_sha256": B.file_sha(pdir / "index.html"), "text": text_part(page), "files": len(files),
            "bytes": size, "inline_bytes": (pdir / "artifact-inline.html").stat().st_size}


# --- the stages ---------------------------------------------------------------------------------------------------------

def ctx(data):
    broot = B.board_root(data)
    bj = B.board_json(broot)
    if not bj.exists():
        raise SystemExit(f"{bj}: no board.json")
    board = json.loads(bj.read_text())
    bad = B.board_problems(board)
    if bad:
        raise SystemExit(f"board.json is not valid: {bad}")
    return broot, board


def leak_words(board, broot, extra=()):
    """What no page may show: the entries' names, every self-built song's tag and made-up title (brd-now's run map), the
    draw's unit ids, label keys, lender examples, sessions and bands."""
    from learn import board_e0 as E0

    words = set(LEAK_WORDS) | set(extra)
    words |= {s["tag"] for s in board["songs"]}
    words |= {r["title"] for r in E0.load_map(broot)["runs"].values() if r.get("kind") == "built"}
    dj = B.draw_json(broot)
    if dj.exists():
        for d in json.loads(dj.read_text()).get("songs") or []:
            words |= {str(d.get("unit") or ""), str(d.get("cluster") or ""), str(d.get("who") or ""),
                      str((d.get("label") or {}).get("key") or ""), str((d.get("lender") or {}).get("example") or ""),
                      str((d.get("lender") or {}).get("session") or ""), str((d.get("lender") or {}).get("band") or "")}
    return {w for w in words if len(w) > 2}


def refuse_leaks(text, words):
    got = B.leaks(text, words)
    if got:
        raise SystemExit(f"the page names {got}")


def entry_doc(name, broot):
    p = B.entry_json(name, broot)
    if not p.exists():
        raise SystemExit(f"{name}: no entry.json")
    return json.loads(p.read_text())


def read_songs(board, first, second, broot):
    """The songs a read plays: open songs both entries cover."""
    a, b = entry_doc(first, broot), entry_doc(second, broot)
    return [s for s in board["songs"] if s["status"] == "open" and s["tag"] in a["presets"] and s["tag"] in b["presets"]]


def load_group(tag, first, second, broot, alone):
    import numpy as np

    ref, ca = clip_paths(tag, first, broot, alone)
    _, cb = clip_paths(tag, second, broot, alone)
    for p in (ref, ca, cb):
        if not p.exists():
            raise SystemExit(f"{tag}: {p.name} is not written: render first")
    return np.load(ref), np.load(ca), np.load(cb)


def build_read_page(args, rid, first, second, songs, board, broot, alone=False, one_letter=(), extra=None, roots=None,
                    words=(), alone_aid=False, max_same=None):
    """The read page and its key. one_letter: tags whose two entries share one preset (brd-search's fallbacks,
    amendment 6): they play on one letter (the first entry's clip) even where the two renders differ by a sample.
    extra: fields added to the key (brds-1: the fallbacks and hold.json's sha256). roots: {tag: the board root that
    holds the song's Song and clips} where it is not `broot` (brdr-2: the screen songs' root); words: more words no page
    may show. alone_aid (brde-1, B6): every card also plays the same clips with no backing (the true guitar and each
    letter alone, levelled as their own group), an aid in the card, never a separate rank; the first use is stamped
    (`alone_used`). max_same (brde-1, N8): the page is refused, before anything is written, when more songs than this
    play on one letter (the named one-letter songs and any whose two renders are identical). The key, the page and
    reads.jsonl are written under `broot`."""
    import numpy as np

    kp = B.key_path(rid, broot)
    if kp.exists():
        raise SystemExit(f"{kp} exists: a page is built once")
    groups, same = {}, {}
    for s in songs:
        ref, ya, yb = load_group(s["tag"], first, second, (roots or {}).get(s["tag"], broot), alone)
        groups[s["tag"]] = (ref, ya, yb)
        same[s["tag"]] = bool(np.array_equal(ya, yb)) or s["tag"] in set(one_letter)
        if alone_aid:
            groups[s["tag"] + ALONE_SUFFIX] = load_group(s["tag"], first, second, (roots or {}).get(s["tag"], broot),
                                                         True)
    if max_same is not None and sum(same.values()) > max_same:
        raise SystemExit(f"{sum(same.values())} songs play on one letter, the cap is {max_same} (N8): no page")
    sitting = sitting_of(rid)
    items = order_items(songs, first, second, same, B.PAGE_SEED, sitting)
    audio, levels = {}, {}
    for it in items:
        ref, ya, yb = groups[it["tag"]]
        by_name = {first: ya, second: yb}
        g = {"ref": ref, **{L: by_name[names[0]] for L, names in it["letters"].items()}}
        lev, info, lufs, off = level_group(g)
        if off:
            raise SystemExit(f"{it['tag']}: letters {off} are off the Song's loudness after levelling: stop and audit")
        levels[it["id"]] = {"levels": info, "lufs": lufs}
        for k, y in lev.items():
            audio[f"{it['id']}-{k}"] = y
        if alone_aid:
            ref, ya, yb = groups[it["tag"] + ALONE_SUFFIX]
            by_name = {first: ya, second: yb}
            g = {"ref": ref, **{L: by_name[names[0]] for L, names in it["letters"].items()}}
            lev, info, lufs, off = level_group(g)
            if off:
                raise SystemExit(f"{it['tag']}: alone letters {off} are off the guitar's loudness: stop and audit")
            levels[it["id"]]["alone"] = {"levels": info, "lufs": lufs}
            for k, y in lev.items():
                audio[f"{it['id']}-{k}{ALONE_KEY}"] = y
    n_first = first_hearings(items)
    head = intro("alone" if alone else "read", len(items)) + (ALONE_AID_INTRO if alone_aid else "")
    js = alone_aid_js(read_js()) if alone_aid else read_js()
    cards = cards_html([{**it, "n": it["card"]} for it in items], len(items))
    if alone_aid:
        cards = alone_aid_cards([{**it, "n": it["card"]} for it in items], len(items))
    got = write_pages(B.page_dir(rid, broot), head, cards, [{**it, "n": it["card"]} for it in items], audio, js,
                      "Song Tone Check", leak_words(board, broot, (first, second)) | {w for w in words if len(w) > 2})
    key = key_doc(rid, first, second, items, got["build"], B.PAGE_SEED, sitting)
    key["levels"] = levels
    key["alone"] = alone
    if alone_aid:
        key["alone_aid"] = True
    key.update(extra or {})
    kp.parent.mkdir(parents=True, exist_ok=True)
    kp.write_text(json.dumps(key, indent=1) + "\n")
    ks = B.file_sha(kp)
    B.append_read({"read": rid, "event": "page", "first": first, "second": second, "key_sha256": ks,
                   "page_sha256": got["page_sha256"], "cards": len(items), "first_hearings": n_first, "alone": alone},
                  broot)
    print(f"BOARD PAGE DONE: read {rid}, {len(items)} cards ({n_first} first hearings), build {got['build']}, "
          f"{got['bytes'] / 1e6:.1f} MB of clips (inline page {got['inline_bytes'] / 1e6:.1f} MB) -> "
          f"{B.page_dir(rid, broot)}\nfor the ledger's {seal_key(rid)}, before publishing: key.json sha256 {ks}")


# --- brde-1: the alone aid (B6), the one-letter cap (N8), the tremolo flag ---------------------------------------------------

ALONE_KEY = "_al"                      # a clip key's suffix for the same clip with no backing (ref_al, A_al, B_al)
ALONE_AID_INTRO = ('<p class="intro">Each song also has <b>alone</b> buttons: the same moment with the guitar on its own '
                   "(the song's guitar, and each letter's). They are there to help you hear the tails and echoes; "
                   "please still rank the letters as they sound <b>in the song</b>.</p>")
ALONE_JS_EDITS = (
    ('function keysOf(it) { return ["ref"].concat(it.dataset.letters.split("")); }',
     'function keysOf(it) { const k = ["ref"].concat(it.dataset.letters.split(""));\n'
     '  return it.dataset.alone ? k.concat(k.map(x => x + "_al")) : k; }'),
)
ALONE_JS = """
NAMES.ref_al = "the Song's guitar alone";
["A", "B", "C", "D", "E"].forEach(l => { NAMES[l + "_al"] = l + " alone"; });
const pickInSong = pick;
pick = function (it, k) {
  if (k.endsWith("_al") && stampReady) { const a0 = ans[it.dataset.id] = ans[it.dataset.id] || {};
    if (!a0.alone_used) { a0.alone_used = Date.now(); save(); } }
  pickInSong(it, k); };
"""


def alone_aid_js(js):
    """The read page's player with the alone aid: each card's keys gain the alone clips; the first alone play is
    stamped in the card's answer (`alone_used`, a diagnostic split)."""
    js = _edit(js, ALONE_JS_EDITS, "the board's player")
    if not js.rstrip().endswith("paint();"):
        raise SystemExit("the player's end changed")
    return js.rstrip()[:-len("paint();")] + ALONE_JS + "paint();\n"


def alone_row(letters):
    return ('<div class="plays alone"><button type="button" class="src" data-k="ref_al" aria-pressed="false">'
            "Song's guitar alone</button>"
            + "".join(f'<button type="button" class="src" data-k="{k}{ALONE_KEY}" aria-pressed="false">{k} alone</button>'
                      for k in sorted(letters)) + "</div>")


def alone_aid_cards(items, total):
    """The read cards (`cards_html`, the regular layout), each with a row of alone buttons under its plays."""
    out = []
    for it in items:
        html = cards_html([it], total)
        for old, new in (('<article class="item" ', '<article class="item" data-alone="1" '),
                         ('</div><p class="now"></p>', '</div>' + alone_row(it["letters"]) + '<p class="now"></p>')):
            if html.count(old) != 1:
                raise SystemExit(f"the read card changed: {old!r}")
            html = html.replace(old, new)
        out.append(html)
    return "".join(out)


def alone_used(answers):
    """(Pure.) {card id: True} where the listener played an alone clip (B6's diagnostic split)."""
    return {k: True for k, a in (answers or {}).items() if (a or {}).get("alone_used")}


def brde_key_extra(one_letter, tremolo, max_one=None):
    """(Pure.) brde-1's key fields: the one-letter songs (N8: at most ONE_LETTER_MAX, refused above) and the
    tremolo-flagged songs (their score is phase-sensitive: the hold leaves them out, B5)."""
    from learn import board_fx as F

    cap = F.ONE_LETTER_MAX if max_one is None else max_one
    if len(set(one_letter)) > cap:
        raise SystemExit(f"{len(set(one_letter))} one-letter cards, the cap is {cap} (N8)")
    return {"one_letter": sorted(set(one_letter)), "phase_sensitive": sorted(set(tremolo)),
            "phase_sensitive_note": "tremolo on in either letter's preset: the score is phase-sensitive"}


def brde_prerolls(songs, broot, roots=None):
    """{tag: (brd-fx's clip record preroll_s, brd-prod's)} from each entry's clip record (`board.clip_paths`'s
    <tag>.json); None where a record or its preroll is missing."""
    from learn import board_fx as F

    out = {}
    for s in songs:
        root = (roots or {}).get(s["tag"], broot)
        got = []
        for name in (F.FX, F.PROD):
            p = B.clip_paths(name, s["tag"], root)[2]
            got.append(json.loads(p.read_text()).get("preroll_s") if p.exists() else None)
        out[s["tag"]] = tuple(got)
    return out


def build_brde_page(args, songs, board, broot, roots, one_letter=(), tremolo=(), extra=None, words=()):
    """brde-1's page: brd-fx against brd-prod on the page songs, the regular layout with the alone aid (B6), the
    one-letter songs (N8, capped) on one letter, the tremolo flag in the key. Refused unless both entries' clips of
    every song sit at one preroll (phase_board_fx_tail_amend: X's output depends on it; under one preroll two identical
    presets render bit-exact, so the one-letter equality holds)."""
    from learn import board_fx as F

    why = F.preroll_refusal(brde_prerolls(songs, broot, roots))
    if why:
        raise SystemExit(f"the page: {why}")
    ex = {**brde_key_extra(one_letter, tremolo), **(extra or {})}
    return build_read_page(args, F.READ, F.FX, F.PROD, songs, board, broot, one_letter=ex["one_letter"], extra=ex,
                           roots=roots, words=tuple(words) + (F.FX, F.PROD, "fx-wet", "fx-oof"), alone_aid=True,
                           max_same=F.ONE_LETTER_MAX)


# --- the n-entry page (brdt-1: three letters; `learn/board_retrain_read.py`) ----------------------------------------------
# The two-entry page above is unchanged. A page of n entries (brdt-1: brd-rebuild-2, brd-model and brd-rebuild) keeps the
# regular layout and the seeded order (`ladder_ear.page_order`, two repeats); identical clips share one letter; the
# letters are balanced within each class (`balance_letters_n`); the key names the entries and the deciding pair.

def clip_groups(names, same):
    """(Pure.) One song's letter groups over `names`: entries whose clips are identical share a group (`same(a, b)`,
    closed over transitively). -> [tuple of names], each group in `names` order, the groups by their first name."""
    names = list(names)
    root = {n: n for n in names}

    def find(x):
        while root[x] != x:
            x = root[x]
        return x

    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if find(a) != find(b) and same(a, b):
                root[find(b)] = find(a)
    out = {}
    for n in names:
        out.setdefault(find(n), []).append(n)
    return sorted((tuple(g) for g in out.values()), key=lambda g: names.index(g[0]))


def latin_orders(groups):
    """(Pure.) The orders a card's groups take on its letters, in turn: the rotations of the groups, then those of the
    groups reversed. Every run of len(groups) cards in turn puts each group on each letter exactly once."""
    g = list(groups)
    rev = g[::-1]
    return [g[i:] + g[:i] for i in range(len(g))] + [rev[i:] + rev[:i] for i in range(len(g))]


def _shape(it):
    return tuple(sorted(tuple(v) for v in it["letters"].values()))


def balance_letters_n(items, seed=B.PAGE_SEED, strata=None, restart=False):
    """(Pure apart from `random`.) The letters balanced within each class: the first hearings of one class that hold the
    same letter groups (most cards hold one entry a letter; a card where two clips are identical has one letter fewer,
    so its balance is its own), in a seeded order (sorted by `strata` first where given, {tag: stratum}: the review's
    note N5, class x session), take `latin_orders` of their groups in turn: each entry sits on each letter floor(n/k)
    or ceil(n/k) times over those n cards of k letters. A repeat takes its first hearing's letters moved one letter on
    (every group on another letter). With `restart` (brdr-4: the letters balanced within session) the turn restarts at
    each stratum, so each stratum's cards are balanced on their own. -> new items (order, ids and cards kept)."""
    import random

    from learn import ladder_ear as LE

    rng = random.Random(f"{seed}|balance-n")
    out = [{**it, "letters": {k: list(v) for k, v in it["letters"].items()}} for it in items]
    firsts = [it for it in out if not it["repeat_of"]]
    for cls, shape in sorted({(it["cls"], _shape(it)) for it in firsts}):
        mine = sorted((it for it in firsts if (it["cls"], _shape(it)) == (cls, shape)), key=lambda it: it["card"])
        rng.shuffle(mine)
        if strata:
            mine.sort(key=lambda it: str(strata.get(it["tag"]) or ""))     # stable: seeded within a stratum
        orders = latin_orders([list(g) for g in shape])
        pos = {}
        for i, it in enumerate(mine):
            if restart and strata:
                st = str(strata.get(it["tag"]) or "")
                i = pos.get(st, 0)
                pos[st] = i + 1
            it["letters"] = {LE.LETTERS[j]: list(g) for j, g in enumerate(orders[i % len(orders)])}
    by_card = {it["card"]: it for it in out}
    for it in out:
        if it["repeat_of"]:
            orig = by_card[it["repeat_of"]]["letters"]
            ks = sorted(orig)
            it["letters"] = dict(sorted((ks[(j + 1) % len(ks)], list(orig[k])) for j, k in enumerate(ks)))
    return out


def letter_balance(items, names):
    """(Pure.) Per class and letter count, per entry, how many first hearings put it on each letter (the key's record of
    the balance): {"<class>/<k> letters": {name: {letter: n}}}."""
    out = {}
    for it in items:
        if it["repeat_of"]:
            continue
        row = out.setdefault(f"{it['cls']}/{len(it['letters'])} letters", {n: {} for n in names})
        for L, g in sorted(it["letters"].items()):
            for n in g:
                row[n][L] = row[n].get(L, 0) + 1
    return out


def order_items_n(songs, names, groups, seed=B.PAGE_SEED, sitting=0, strata=None, restart=False):
    """The n-entry page's items (pure apart from `random`): `order_items` with each song's letter groups (`groups`:
    {tag: [tuple of names]}, `clip_groups`), then `balance_letters_n`."""
    from learn import ladder_ear as LE

    cards = [{"key": s["tag"], "cls": s["class"], "groups": [tuple(g) for g in groups[s["tag"]]]} for s in songs]
    by = {s["tag"]: s for s in songs}
    got = LE.page_order(cards, sitting, seed=seed, gap=LE.GAP)
    num = {it["id"]: it["n"] for it in got}
    out = [{"card": it["n"], "id": it["id"], "tag": it["key"], "kind": by[it["key"]]["kind"],
            "cls": by[it["key"]]["class"], "letters": {k: list(v) for k, v in sorted(it["letters"].items())},
            "repeat_of": num[it["repeat_of"]] if it["repeat_of"] else None} for it in got]
    return balance_letters_n(out, seed, strata, restart)


def key_doc_n(rid, names, deciding, items, build, seed=B.PAGE_SEED, sitting=0, render_path=None):
    """An n-entry page's key: the entries (`names`), the deciding pair as `first` over `second` (what `read_cards`,
    `repeats_agree` and `board.read_rows` read), the seed, the sitting, the letters, the build and the items."""
    a, b = deciding
    if a not in names or b not in names or a == b:
        raise SystemExit(f"the deciding pair {deciding} is not two of {names}")
    return {"schema": B.SCHEMAS["key"], "read": rid, "names": list(names), "first": a, "second": b,
            "others": [n for n in names if n not in (a, b)], "seed": seed, "sitting": sitting, "letters": len(names),
            "build": build, "items": items, "render_path": B.RENDER_PATH if render_path is None else render_path}


def key_problems_n(key, songs, groups, strata=None):
    """(Pure.) An n-entry key re-derived from its seed: [] when its letters and order are the seed's."""
    again = order_items_n(songs, key["names"], groups, key["seed"], key["sitting"], strata,
                          bool(key.get("strata_restart")))
    return [] if again == key["items"] else ["the key's letters or order are not its seed's"]


def build_read_page_n(rid, names, deciding, songs, board, broot, roots=None, shared=None, extra=None, words=(),
                      strata=None, restart=False):
    """An n-entry read page and its key (zero renders). names: the entries; deciding: (first, second); songs: [board
    song]; roots: {tag: the root holding the song's Song and clips} where not `broot`; shared: {tag: [names that hold one
    preset]} (identical presets play on one letter even where two renders differ by a sample); words: more words no page
    may show; strata: `balance_letters_n`'s. The clips of a group play the group's first entry's render. The key, the
    page and reads.jsonl are written under `broot`. -> the key."""
    import numpy as np

    kp = B.key_path(rid, broot)
    if kp.exists():
        raise SystemExit(f"{kp} exists: a page is built once")
    clips, refs, groups, csha = {}, {}, {}, {}
    for s in songs:
        t = s["tag"]
        root = (roots or {}).get(t, broot)
        clips[t], csha[t] = {}, {}
        for n in names:
            ref, cp = clip_paths(t, n, root)
            for p in (ref, cp):
                if not p.exists():
                    raise SystemExit(f"{t}: {p.name} is not written: render first")
            refs[t] = np.load(ref)
            clips[t][n] = np.load(cp)
            csha[t][n] = B.file_sha(cp)
        tied = [set(g) for g in (shared or {}).get(t) or ()]
        groups[t] = clip_groups(names, lambda a, b, t=t, tied=tied: bool(np.array_equal(clips[t][a], clips[t][b]))
                                or any(a in g and b in g for g in tied))
    sitting = sitting_of(rid)
    items = order_items_n(songs, names, groups, B.PAGE_SEED, sitting, strata, restart)
    audio, levels = {}, {}
    for it in items:
        card = {"ref": refs[it["tag"]], **{L: clips[it["tag"]][grp[0]] for L, grp in it["letters"].items()}}
        lev, info, lufs, off = level_group(card)
        if off:
            raise SystemExit(f"{it['tag']}: letters {off} are off the Song's loudness after levelling: stop and audit")
        levels[it["id"]] = {"levels": info, "lufs": lufs}
        for k, y in lev.items():
            audio[f"{it['id']}-{k}"] = y
    n_first = first_hearings(items)
    shown = [{**it, "n": it["card"]} for it in items]
    got = write_pages(B.page_dir(rid, broot), intro("read", len(items)), cards_html(shown, len(items)), shown, audio,
                      read_js(), "Song Tone Check", leak_words(board, broot, tuple(names)) | {w for w in words if len(w) > 2})
    key = key_doc_n(rid, names, deciding, items, got["build"], B.PAGE_SEED, sitting)
    key.update({"levels": levels, "alone": False, "groups": {t: [list(g) for g in v] for t, v in sorted(groups.items())},
                "clip_sha256": csha, "strata": strata, "balance": letter_balance(items, names)})
    if restart:
        key["strata_restart"] = True                 # brdr-4: the turn restarts at each stratum (key_problems_n)
    key.update(extra or {})
    kp.parent.mkdir(parents=True, exist_ok=True)
    kp.write_text(json.dumps(key, indent=1) + "\n")
    ks = B.file_sha(kp)
    B.append_read({"read": rid, "event": "page", "first": key["first"], "second": key["second"], "names": list(names),
                   "key_sha256": ks, "page_sha256": got["page_sha256"], "cards": len(items), "first_hearings": n_first,
                   "alone": False}, broot)
    print(f"BOARD PAGE DONE: read {rid}, {len(names)} letters, {len(items)} cards ({n_first} first hearings), build "
          f"{got['build']}, {got['bytes'] / 1e6:.1f} MB of clips (inline page {got['inline_bytes'] / 1e6:.1f} MB) -> "
          f"{B.page_dir(rid, broot)}\nfor the ledger's {seal_key(rid)}, before publishing: key.json sha256 {ks}")
    return key


def j0_of_n(key, roots, broot):
    """{tag: {"j0": {name: J0}, "by_half": {h: {name: J0}}}} from every entry's score.json under each song's root
    (`roots`: {tag: root}, else `broot`): an n-entry page's `j0_of`. A song missing any entry's score is left out."""
    docs = {}
    out = {}
    for it in key["items"]:
        t = it["tag"]
        root = (roots or {}).get(t, broot)
        rows = []
        for n in key["names"]:
            if (n, str(root)) not in docs:
                p = B.score_json(n, root)
                docs[(n, str(root))] = json.loads(p.read_text()).get("songs", {}) if p.exists() else {}
            rows.append(docs[(n, str(root))].get(t))
        if it["kind"] != "built" or None in rows:
            continue
        out[t] = {"j0": {n: r["j0"] for n, r in zip(key["names"], rows)}}
        halves = sorted(set.intersection(*[set(r.get("j0_by_half") or {}) for r in rows]))
        if halves:
            out[t]["by_half"] = {h: {n: r["j0_by_half"][h] for n, r in zip(key["names"], rows)} for h in halves}
    return out


def day1_code(broot):
    """Day one's BRD code from reads/day1/read.json, or None (not read yet)."""
    p = B.read_json(B.DAY1, broot)
    return json.loads(p.read_text()).get("code") if p.exists() else None


SEARCH_BOARD_VERSION = B.MODEL_BOARD_VERSION   # brds-1 plays board version 2's open built songs
HOLD_SCHEMA = "board-search-hold-1"
HOLD_FILE = "hold.json"
NOT_CHECKED = "not checked"                    # page_refusal's default for brds-1's entry seal: it refuses
# The held reads (a hold by the score before the page, the `held` key in the table): brd-search's brds-1 and
# brd-rebuild's brdr-1. Both play board version 2's open built songs against brd-model, 2 letters, no real card.
HELD_READS = {
    S.READ_SEARCH: {"pair": S.SEARCH_PAIR, "table": B.BRDS_TABLE, "prefix": "BRDS", "key_read": S.KEY_READ,
                    "hold_schema": HOLD_SCHEMA, "screen": True},
    RB.READ_REBUILD: {"pair": RB.REBUILD_PAIR, "table": B.BRDR_TABLE, "prefix": "BRDR", "key_read": RB.KEY_READ,
                      "hold_schema": RB.SCHEMAS["hold"], "screen": False},
}


def held_read(rid):
    """(Pure.) A held read's registry row (HELD_READS), refused for any other read."""
    if rid not in HELD_READS:
        raise SystemExit(f"{rid!r} is not a held read ({sorted(HELD_READS)})")
    return HELD_READS[rid]


def held_rid_of(first, second):
    """(Pure.) The held read playing `first` over `second`, or None."""
    return next((rid for rid, h in HELD_READS.items() if h["pair"] == (first, second)), None)


def hold_path(root=None, rid=S.READ_SEARCH):
    return B.read_dir(rid, root) / HOLD_FILE


def model1_code(broot):
    """model-1's code from reads/model-1/read.json, or None (not read yet)."""
    p = B.read_json(B.READ_MODEL, broot)
    return json.loads(p.read_text()).get("code") if p.exists() else None


def _iv(row, fmt="{:+.3f}"):
    """(Pure.) A row's mean and 90% interval as text (or "none")."""
    if not row or row.get("mean") is None:
        return "none"
    lo, hi = row.get("lo90"), row.get("hi90")
    return (fmt.format(row["mean"]) + " (90% " + ("?" if lo is None else fmt.format(lo)) + " to "
            + ("?" if hi is None else fmt.format(hi)) + f", {row.get('songs')} songs)")


def held_why(hold):
    """(Pure.) The refusal's text when the score holds the page: the effect size, and what the user may do. The read is
    hold.json's `read` (brds-1 when absent)."""
    rid = hold.get("read") or S.READ_SEARCH
    h = held_read(rid)
    a, b = h["pair"]
    flag = "" if rid == S.READ_SEARCH else f"--read {rid} "
    return (f"{h['prefix']}-held: by the score {a} reads decided worse than {b} on half {hold.get('half')}: ln(J0 "
            f"{a} / J0 {b}) {_iv(hold.get('row'))}. The page is not built unless the user asks to hear it "
            f"(`hold {flag}--user-yes \"WORDS\"`); else `read --read {rid}` records {h['prefix']}-held")


def search_page_refusal(first, second, version, model1, seal=NOT_CHECKED, hold=None, rid=S.READ_SEARCH):
    """(Pure.) Why a held read's page (brds-1, brdr-1) may not be built, or None: its pair (brd-search, or brd-rebuild,
    over brd-model) on board version 2; model-1's cell made brd-model the current best; the entry sealed on origin/board
    (`seal`: `board.entry_seal_refusal`'s answer, None when sealed); the hold checked (`hold`: hold.json) and not
    holding, or the user's ask recorded."""
    pair = held_read(rid)["pair"]
    if (first, second) != pair:
        return f"{rid} reads {pair[0]} over {pair[1]}"
    if version != SEARCH_BOARD_VERSION:
        return f"{rid} reads the board's version {SEARCH_BOARD_VERSION}; board.json is version {version}"
    cell = B.coded_cell(*B.MODEL_PAIR, model1)
    if not cell or cell["best"] != B.MODEL:
        return f"{rid} reads against brd-model as the current best; model-1 read {model1!r}"
    if seal:
        return f"{rid}: {pair[0]}'s entry is not sealed: {seal}"
    if hold is None:
        flag = "" if rid == S.READ_SEARCH else f" --read {rid}"
        return f"{rid}: the hold is not checked: run `learn.board_page hold{flag}` first (zero renders)"
    if S.held_state(hold, bool(hold.get("user_yes"))):
        return held_why({"read": rid, **hold})
    return None


def page_refusal(rid, first, second, version, day1, model1=None, seal=NOT_CHECKED, hold=None):
    """(Pure.) Why a read page may not be built, or None. Day one: brd-ceil over brd-now on version 1. Any later read:
    day one's read.json holds BRD-heard (`board.model_page_refusal`); model-1: brd-model over brd-now on version 2;
    brds-1: `search_page_refusal` (model1, seal and hold are its inputs)."""
    if first == second:
        return "a read is two entries"
    if rid == B.DAY1:
        if (first, second) != B.DAY1_PAIR:
            return f"day one reads {B.DAY1_PAIR[0]} over {B.DAY1_PAIR[1]}"
        if version != 1:
            return f"day one's page reads the board's version 1 only; board.json is version {version}"
        return None
    why = B.model_page_refusal(day1)
    if why:
        return f"page {rid}: {why}"
    if rid == B.READ_MODEL:
        if (first, second) != B.MODEL_PAIR:
            return f"{B.READ_MODEL} reads {B.MODEL_PAIR[0]} over {B.MODEL_PAIR[1]}"
        if version != B.MODEL_BOARD_VERSION:
            return f"{B.READ_MODEL} reads the board's version {B.MODEL_BOARD_VERSION}; board.json is version {version}"
    if rid in HELD_READS:
        return search_page_refusal(first, second, version, model1, seal, hold, rid)
    return None


def search_entry_seal(broot, ledger=None, name=S.SEARCH):
    """A held read's entry seal on origin/board (brd-search's by default): None when sealed, else why
    (`board.entry_seal_refusal`)."""
    p = B.entry_json(name, broot)
    if not p.exists():
        return f"{p.name}: no entry.json"
    e = json.loads(p.read_text())
    return B.entry_seal_refusal(B.branch_entry() if ledger is None else ledger, e, B.file_sha(p))


def search_songs(board, broot, rid=S.READ_SEARCH):
    """A held read's songs: the board's open built songs, every one in both entries (else it refuses); no real card."""
    first, second = held_read(rid)["pair"]
    a, b = entry_doc(first, broot), entry_doc(second, broot)
    songs = [s for s in board["songs"] if s["status"] == "open" and s["kind"] == "built"]
    miss = [s["tag"] for s in songs if s["tag"] not in a["presets"] or s["tag"] not in b["presets"]]
    if miss:
        raise SystemExit(f"{rid}: open built songs not in both entries: {miss}")
    if not songs:
        raise SystemExit(f"{rid}: no open built song")
    return songs


def fallback_tags(broot, name=S.SEARCH):
    """The entry's songs that fell back on brd-model's preset (entry.json's `fallbacks`; brd-search's by default)."""
    return sorted(entry_doc(name, broot).get("fallbacks") or {})


def hold_doc(search_scores, model_scores, tags, fallbacks=(), rid=S.READ_SEARCH):
    """(Pure apart from the interval helpers.) hold.json's body: `board_search.hold_rule` on the two entries' score.json
    songs over the page's built songs (half B), the fallback songs named. They stay in the hold: the declared rule reads
    the open built songs, and a fallback's ln ratio is about zero, so keeping it can only make a hold less likely.
    search_scores: the read's first entry's (brd-search's or brd-rebuild's)."""
    h = held_read(rid)
    s = S.hold_rule(search_scores, model_scores, tags)
    return {"schema": h["hold_schema"], "read": rid, "first": h["pair"][0], "second": h["pair"][1],
            "tags": sorted(tags), "fallbacks": sorted(fallbacks), **s, "user_yes": None}


def rebuild_beside(board, broot, first_scores, second_scores, tags):
    """brdr-1's hold beside (zero renders, after the entry's seal): the score's groups (clean and crunch, fold 0 and
    fold 2, the flagged song and the deciding songs, the fallbacks, the spares), and per song the ln ratios by half,
    the fold, the flag, the fallback, the lag estimate, how many controls moved from brd-model's preset, whether the
    picked amp is the truth's, and the true DI's and the carrier's balance offsets (O5). A file that is not there
    leaves its field None. -> {"groups": {name: row}, "spares": row, "per_song": {tag: {...}}}."""
    import math

    from learn import board_rebuild_run as RR

    e = entry_doc(RB.REBUILD, broot)
    folds, flagged, fb, lags = (e.get("folds") or {}), (e.get("flagged") or {}), (e.get("fallbacks") or {}), (
        e.get("lag_samples") or {})
    cls = {s["tag"]: s["class"] for s in board["songs"]}
    spares = sorted(s["tag"] for s in board["songs"] if s["kind"] == "built" and s["status"] == "spare")
    groups = {"clean": [t for t in tags if cls[t] == "clean"], "crunch": [t for t in tags if cls[t] == "crunch"],
              "fold 0": [t for t in tags if folds.get(t) == 0], "fold 2": [t for t in tags if folds.get(t) == 2],
              "flagged": [t for t in tags if t in flagged], "deciding": [t for t in tags if t not in flagged],
              "fallbacks": [t for t in tags if t in fb]}
    try:
        _, _, rdocs = B.load_entry(RB.REBUILD, broot)
        _, _, mdocs = B.load_entry(B.MODEL, broot)
    except (SystemExit, OSError, KeyError, ValueError):
        rdocs, mdocs = {}, {}
    cj = RR.read_json(pathlib.Path(broot) / RB.REBUILD_DIR / "carriers.json")   # <board root>/rebuild/carriers.json

    def ln(t, half, scores_a, scores_b):
        a = ((scores_a.get(t) or {}).get("j0_by_half") or {}).get(half)
        b = ((scores_b.get(t) or {}).get("j0_by_half") or {}).get(half)
        return math.log(a / b) if isinstance(a, (int, float)) and isinstance(b, (int, float)) and a > 0 and b > 0 else \
            None

    per = {}
    for t in sorted(set(tags) | set(spares)):
        tp = B.truth_dir(t, broot) / B.TRUTH_FILES["preset"]
        truth_amp = json.loads(tp.read_text()).get("amp") if tp.exists() else None
        md, rd = mdocs.get(t), rdocs.get(t)
        di = B.truth_dir(t, broot) / B.TRUTH_FILES["di"]
        off = None
        if di.exists():
            import numpy as np

            off = RR.balance_offset_db(np.load(di))
        per[t] = {"status": "spare" if t in spares else "open", "cls": cls.get(t),
                  "ln_A": ln(t, "A", first_scores, second_scores), "ln_B": ln(t, "B", first_scores, second_scores),
                  "fold": folds.get(t), "flagged": t in flagged, "fallback": (fb.get(t) or {}).get("reason"),
                  "lag_samples": lags.get(t), "moved": RR.moved(rd["settings"], md["settings"]) if rd and md else None,
                  "amp_is_truth": (md.get("amp") == truth_amp) if (md and truth_amp) else None,
                  "true_di_offset_db": off,
                  "carrier_offset_db": (((cj or {}).get("songs") or {}).get(t) or {}).get("carrier_offset_db")}
    amp = {"picked amp is the truth's": [t for t in tags if per[t]["amp_is_truth"] is True],
           "picked amp is not the truth's": [t for t in tags if per[t]["amp_is_truth"] is False]}
    groups.update(amp)
    return {"groups": RB.hold_groups(first_scores, second_scores, groups),
            "group_tags": groups, "spares": S.hold_rule(first_scores, second_scores, spares)["row"] if spares else None,
            "per_song": per, "real_line": RB.REAL_LINE}


def cmd_hold(args):
    """The score's hold check before a held read's page (`--read`, brds-1 by default; brdr-1), zero renders:
    -> reads/<id>/hold.json, once. With --user-yes, on a hold, the user's ask to hear the page anyway is recorded in it
    (before the page, and never after the held cell is read). brdr-1's hold also holds its beside groups
    (`rebuild_beside`)."""
    broot, board = ctx(args.data_dir)
    rid = getattr(args, "read", None) or S.READ_SEARCH
    h = held_read(rid)
    first, second = h["pair"]
    hp = hold_path(broot, rid)
    flag = "" if rid == S.READ_SEARCH else f" --read {rid}"
    if getattr(args, "user_yes", None):
        if not hp.exists():
            raise SystemExit(f"{hp}: no hold check yet: run `hold{flag}` first")
        doc = json.loads(hp.read_text())
        if not doc.get("hold"):
            raise SystemExit("the score does not hold the page: there is nothing to override")
        if doc.get("user_yes"):
            raise SystemExit(f"the user's ask is recorded already: {doc['user_yes']}")
        if B.read_json(rid, broot).exists() or B.key_path(rid, broot).exists():
            raise SystemExit(f"{rid} has a page or a read already: the ask comes before either")
        doc["user_yes"] = {"said": args.user_yes, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        hp.write_text(json.dumps(doc, indent=1) + "\n")
        B.append_read({"read": rid, "event": "hold-yes", "hold_sha256": B.file_sha(hp)}, broot)
        print(f"BOARD HOLD: the user's ask recorded; the page may be built (hold.json sha256 {B.file_sha(hp)})")
        return
    if hp.exists():
        raise SystemExit(f"{hp} exists: the hold is checked once")
    if B.board_version(broot) != SEARCH_BOARD_VERSION:
        raise SystemExit(f"{rid} reads the board's version {SEARCH_BOARD_VERSION}")
    why = search_entry_seal(broot, name=first)
    if why:
        raise SystemExit(f"{first}: {why}")
    sealed_board(broot)
    tags = [s["tag"] for s in search_songs(board, broot, rid)]
    docs = {}
    for name in h["pair"]:
        p = B.score_json(name, broot)
        if not p.exists():
            raise SystemExit(f"{name}: no score.json: `learn.board score {name}` first")
        docs[name] = json.loads(p.read_text()).get("songs") or {}
    doc = hold_doc(docs[first], docs[second], tags, fallback_tags(broot, first), rid)
    if doc["missing"]:
        raise SystemExit(f"no half-{doc['half']} score for {doc['missing']}: score both entries first")
    if rid == RB.READ_REBUILD:
        doc["beside"] = rebuild_beside(board, broot, docs[first], docs[second], tags)
    doc["scores_sha256"] = {n: B.file_sha(B.score_json(n, broot)) for n in h["pair"]}
    doc["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    hp.parent.mkdir(parents=True, exist_ok=True)
    hp.write_text(json.dumps(doc, indent=1, default=str) + "\n")
    B.append_read({"read": rid, "event": "hold", "hold": doc["hold"], "row": doc["row"], "songs": doc["songs"],
                   "hold_sha256": B.file_sha(hp)}, broot)
    print(f"BOARD HOLD {rid}: ln(J0 {first} / J0 {second}) on half {doc['half']}, by the score: {_iv(doc['row'])}; "
          f"fallback songs {len(doc['fallbacks'])}")
    for line in beside_hold_lines(doc.get("beside")):
        print(line)
    print(held_why(doc) if doc["hold"] else f"the score does not hold the page: `page --read {rid}` may be built")
    print(f"hold.json sha256 {B.file_sha(hp)}")


def beside_hold_lines(beside):
    """(Pure.) brdr-1's hold beside groups by the score, as printed lines (none for brds-1)."""
    if not beside:
        return []
    out = ["beside, by the score (ln J0 ratio, half B; never deciding):"]
    for name, row in (beside.get("groups") or {}).items():
        out.append(f"  {name}: {_iv(row)}")
    out.append(f"  the spares: {_iv(beside.get('spares'))}")
    for t, r in sorted((beside.get("per_song") or {}).items()):
        out.append(f"  {t} {r.get('status')} {r.get('cls')} fold {r.get('fold')}{' flagged' if r.get('flagged') else ''}"
                   f"{' fallback' if r.get('fallback') else ''}: ln B {_num(r.get('ln_B'))}, A {_num(r.get('ln_A'))}; "
                   f"lag {r.get('lag_samples')}; moved {r.get('moved')}; amp is the truth's {r.get('amp_is_truth')}; "
                   f"offset dB true DI {_num(r.get('true_di_offset_db'), '{:.2f}')}, carrier "
                   f"{_num(r.get('carrier_offset_db'), '{:.2f}')}")
    out.append(f"  {beside.get('real_line')}")
    return out


def _num(x, fmt="{:+.3f}"):
    return "none" if x is None else fmt.format(x)


def cmd_page(args):
    if args.read in HELD_READS:
        return cmd_page_search(args)
    broot, board = ctx(args.data_dir)
    pair = B.MODEL_PAIR if args.read == B.READ_MODEL else B.DAY1_PAIR
    first, second = args.first or pair[0], args.second or pair[1]
    why = page_refusal(args.read, first, second, B.board_version(broot),
                       None if args.read == B.DAY1 else day1_code(broot))
    if why:
        raise SystemExit(why)
    sealed_board(broot)
    songs = read_songs(board, first, second, broot)
    if args.read == B.DAY1:
        songs = [s for s in songs if s["kind"] == "built"]
    if len({s["class"] for s in songs}) < 2:
        raise SystemExit("a page needs clean and crunch songs (its repeats)")
    build_read_page(args, args.read, first, second, songs, board, broot)


def cmd_page_search(args):
    """A held read's page (brds-1, brdr-1): its entry over brd-model, the open built songs once and 2 repeats, the
    fallbacks on one letter; brdr-1's key also names the flagged songs and the folds."""
    broot, board = ctx(args.data_dir)
    rid = args.read
    pair = held_read(rid)["pair"]
    first, second = args.first or pair[0], args.second or pair[1]
    hp = hold_path(broot, rid)
    hold = json.loads(hp.read_text()) if hp.exists() else None
    seal = search_entry_seal(broot, name=first) if (first, second) == pair else NOT_CHECKED
    why = page_refusal(rid, first, second, B.board_version(broot), day1_code(broot), model1_code(broot), seal, hold)
    if why:
        raise SystemExit(why)
    sealed_board(broot)
    songs = search_songs(board, broot, rid)
    if sorted(s["tag"] for s in songs) != hold.get("tags"):
        raise SystemExit("hold.json was checked on other songs than the page's: stop and audit")
    if len({s["class"] for s in songs}) < 2:
        raise SystemExit("a page needs clean and crunch songs (its repeats)")
    fb = fallback_tags(broot, first)
    extra = {"fallbacks": fb, "hold_sha256": B.file_sha(hp), "board_version": SEARCH_BOARD_VERSION}
    if rid == RB.READ_REBUILD:
        e = entry_doc(first, broot)
        extra.update({"flagged": sorted(e.get("flagged") or {}), "folds": e.get("folds") or {}})
    build_read_page(args, rid, first, second, songs, board, broot, one_letter=fb, extra=extra)


def sealed_board(broot):
    """A read page plays the sealed songs only: board.json's and the manifest's sha256 must be origin/board's seal
    (`board.require_board_seal`: the review's binding fix 1), then the files the manifest's (`board.verify`)."""
    B.require_board_seal(broot)
    bad = B.verify(broot)
    if bad:
        raise SystemExit(f"the board does not verify: {bad}")


def cmd_alone(args):
    """Day one's guitar-alone page: page 1's songs and renders with no backing (zero renders), only on BRD-not-heard."""
    broot, board = ctx(args.data_dir)
    sealed_board(broot)
    rj = B.read_json(args.read, broot)
    if not rj.exists():
        raise SystemExit(f"{args.read} is not read yet")
    r = json.loads(rj.read_text())
    if args.read == B.DAY1 and r.get("code") != "BRD-not-heard":
        raise SystemExit(f"the guitar-alone page follows BRD-not-heard only; day one read {r.get('code')}")
    key = json.loads(B.key_path(args.read, broot).read_text())
    tags = {it["tag"] for it in key["items"]}
    songs = [s for s in board["songs"] if s["tag"] in tags]
    build_read_page(args, f"{args.read}-alone", key["first"], key["second"], songs, board, broot, alone=True)


def j0_of(key, broot):
    """{tag: {"j0": {first: J0, second: J0}, "by_half": {...}}} from both entries' score.json (self-built songs)."""
    docs = {}
    for name in (key["first"], key["second"]):
        p = B.score_json(name, broot)
        docs[name] = json.loads(p.read_text()).get("songs", {}) if p.exists() else {}
    out = {}
    for it in key["items"]:
        t = it["tag"]
        rows = [docs[n].get(t) for n in (key["first"], key["second"])]
        if it["kind"] != "built" or None in rows:
            continue
        out[t] = {"j0": {key["first"]: rows[0]["j0"], key["second"]: rows[1]["j0"]}}
        halves = sorted(set(rows[0].get("j0_by_half") or {}) & set(rows[1].get("j0_by_half") or {}))
        if halves:
            out[t]["by_half"] = {h: {key["first"]: rows[0]["j0_by_half"][h], key["second"]: rows[1]["j0_by_half"][h]}
                                 for h in halves}
    return out


def read_table(rid, first, second):
    """The outcome table a read is coded by (`board.table_of_read`): its own by read id (brda-1's BRDA_TABLE), day
    one's BRD_TABLE, a coded pair's (`board.READ_TABLES`: model-1's BRDM_TABLE, brds-1's BRDS_TABLE), else None (an
    uncoded read: its rows only)."""
    return B.table_of_read(rid, first, second)


def void_code(table):
    """The table's code for a page under 85% answered (the cell whose match holds read False: BRD-void, BRDM-void,
    BRDS-void, whose match also holds held False), else "void" (`board_search.void_code_of`)."""
    return S.void_code_of(table or ())


SCREEN_READ = ("screen", "read.json")          # the screen read's default place under board_search.screen_root


def screen_rows_of(args):
    """The screen's ts-embed and ts-embed-oof rows for the home-ground note (amendment 10): --screen FILE, else
    <data>/board-screen/screen/read.json; its "rows" keyed by `board_search` row ids. -> (embed, oof, sha256, path).
    Refuses when the file is missing or holds no primary row: every BRDS cell prints the note with them."""
    p = pathlib.Path(args.screen).expanduser() if getattr(args, "screen", None) else \
        S.screen_root(args.data_dir).joinpath(*SCREEN_READ)
    if not p.exists():
        raise SystemExit(f"{p}: no screen read: every BRDS cell prints the screen's ts-embed and ts-embed-oof rows "
                         "(pass --screen FILE)")
    rows = json.loads(p.read_text()).get("rows") or {}
    if S.PRIMARY not in rows:
        raise SystemExit(f"{p}: no {S.PRIMARY} row: not the screen's read")
    return rows[S.PRIMARY], rows.get(S.OOF_ROW), B.file_sha(p), str(p)


def rebuild_offsets(hold):
    """(Pure.) O5's per-song offsets from brdr-1's hold beside: {tag: {"true_di_db", "carrier_db"}}, or None."""
    per = ((hold or {}).get("beside") or {}).get("per_song")
    if not per:
        return None
    return {t: {"true_di_db": r.get("true_di_offset_db"), "carrier_db": r.get("carrier_offset_db")}
            for t, r in sorted(per.items())}


def read_held(args, broot, rid=S.READ_SEARCH):
    """A held read with no page: the score held it (hold.json) and the user did not ask to hear it -> its held cell
    (BRDS-held, BRDR-held), once."""
    h = held_read(rid)
    hp = hold_path(broot, rid)
    flag = "" if rid == S.READ_SEARCH else f" --read {rid}"
    if not hp.exists():
        raise SystemExit(f"{rid}: no key and no hold check: run `hold{flag}`, then `page --read {rid}`")
    hold = json.loads(hp.read_text())
    if not S.held_state(hold, bool(hold.get("user_yes"))):
        raise SystemExit(f"{rid}: no key, and the score does not hold the page (or the user asked to hear it): build "
                         "the page first")
    if getattr(args, "answers", None):
        raise SystemExit(f"{h['prefix']}-held reads no answers: the page was never built")
    if B.read_json(rid, broot).exists() or any(r.get("read") == rid and r.get("event") == "read"
                                               for r in B.read_log(broot)):
        raise SystemExit(f"read {rid} was read already: a page is read once")
    extra = {}
    if h["screen"]:
        emb, oof, ssha, spath = screen_rows_of(args)
        out = S.brds_outcome([], len(hold.get("tags") or ()), held=True, hold=hold, oof=oof, embed=emb)
        extra = {"screen_sha256": ssha, "screen": spath}
    else:
        out = RB.brdr_outcome([], len(hold.get("tags") or ()), held=True, hold=hold, offsets=rebuild_offsets(hold))
        extra = {"real_line": RB.REAL_LINE}
    out.update({"read": rid, "first": hold["first"], "second": hold["second"], "hold_sha256": B.file_sha(hp),
                **extra, "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    B.read_dir(rid, broot).mkdir(parents=True, exist_ok=True)
    B.read_json(rid, broot).write_text(json.dumps(out, indent=1, default=str) + "\n")
    B.append_read({"read": rid, "event": "read", "first": out["first"], "second": out["second"], "code": out["code"],
                   "held": True, "hold_sha256": out["hold_sha256"],
                   "rows": {"reading": "held by the score (no ear read)", "cards": 0}}, broot)
    print(held_why(hold))
    print(f"BOARD READ DONE: {rid} {out['code']} -> {B.read_json(rid, broot)} (sha256 "
          f"{B.file_sha(B.read_json(rid, broot))})")


def cmd_read(args):
    from learn import ear_eat as EE

    broot, board = ctx(args.data_dir)
    rid = args.read
    kp = B.key_path(rid, broot)
    if rid in HELD_READS and not kp.exists():
        return read_held(args, broot, rid)
    if not kp.exists():
        raise SystemExit(f"{rid}: no key")
    if not getattr(args, "answers", None):
        raise SystemExit(f"{rid}: --answers FILE is required")
    if B.read_json(rid, broot).exists():
        raise SystemExit(f"{rid}: read.json exists: a page is read once")
    why = B.read_once_refusal(B.read_log(broot), rid)
    if why:
        raise SystemExit(why)
    B.require_seal(seal_key(rid), kp)
    key = json.loads(kp.read_text())
    why = B.read_path_refusal(key, [broot])
    if why:
        raise SystemExit(f"{rid}: {why}: stop (amendment 1)")
    raw = pathlib.Path(args.answers).read_text()
    ex = EE.stored_answers(raw)
    if ex.get("build") != key["build"]:
        raise SystemExit(f"{args.answers}: build {ex.get('build')}, this page's is {key['build']}")
    answers = ex.get("answers") or {}
    j0s = j0_of(key, broot)
    recipes = {s["tag"]: (s.get("seen_by") or {}).get("carrier_recipe") for s in board["songs"] if s["kind"] == "real"}
    cards = read_cards(key, answers, j0s, recipes)
    n_first = first_hearings(key["items"])
    got, need = B.answered(cards), B.min_read(n_first)
    cj, un = B.cant_judge(cards), B.unanswered(cards)
    table = read_table(rid, key["first"], key["second"])
    if got < need:
        B.append_read({"read": rid, "event": "void", "first": key["first"], "second": key["second"],
                       "key_sha256": B.file_sha(kp), "first_hearings": n_first, "answered": got, "cant_judge": cj,
                       "unanswered": un}, broot)
        raise SystemExit(f"{void_code(table)}: {got} of {n_first} first hearings answered ({cj} of them can't-judge "
                         f"marks), under {need}: the page is not read; finish its {un} unanswered songs")
    held_rid = held_rid_of(key["first"], key["second"])
    search = held_rid == S.READ_SEARCH
    if held_rid:
        hp = hold_path(broot, held_rid)
        hold = json.loads(hp.read_text()) if hp.exists() else None
        if hold is None or B.file_sha(hp) != key.get("hold_sha256"):
            raise SystemExit(f"{rid}: hold.json is not the one the page was built on: stop and audit")
        if S.held_state(hold, bool(hold.get("user_yes"))):
            raise SystemExit(f"{rid}: the hold holds and no ask is recorded, yet a page exists: stop and audit")
    if search:
        emb, oof, ssha, spath = screen_rows_of(args)
    B.answers_path(rid, broot).write_text(raw)
    if rid == B.DAY1:
        out = B.day1_outcome(cards, n_first)
    elif search:
        out = S.brds_outcome(cards, n_first, held=False, hold=hold, oof=oof, embed=emb,
                             sim_draws=getattr(args, "sim_draws", B.POWER_DRAWS))
        out.update({"fallbacks": key.get("fallbacks") or [], "hold_sha256": key.get("hold_sha256"),
                    "screen_sha256": ssha, "screen": spath})
    elif held_rid == RB.READ_REBUILD:
        beside = (hold or {}).get("beside") or {}
        tags = {it["tag"] for it in key["items"]}
        groups = {k: [t for t in v if t in tags] for k, v in (beside.get("group_tags") or {}).items()
                  if k not in ("flagged", "deciding")}
        out = RB.brdr_outcome(cards, n_first, held=False, hold=hold, flagged=key.get("flagged") or (),
                              groups=groups, offsets=rebuild_offsets(hold),
                              sim_draws=getattr(args, "sim_draws", B.POWER_DRAWS))
        out.update({"fallbacks": key.get("fallbacks") or [], "flagged": key.get("flagged") or [],
                    "hold_sha256": key.get("hold_sha256"), "real_line": RB.REAL_LINE})
    elif table is not None:
        out = B.entry_outcome(cards, n_first, key["first"], key["second"], table,
                              sim_draws=getattr(args, "sim_draws", B.POWER_DRAWS))
        if out["rows"].get("real") or (out.get("real_cards") or {}).get("on_page"):
            out["real_confounds"] = list(B.REAL_CONFOUNDS)
    else:
        rows = B.read_rows(cards, key["first"], key["second"])
        out = {"code": None, "answered": got, "min_read": need, "first_hearings": n_first, "cant_judge": cj,
               "unanswered": un, "rows": rows,
               "report": {k: (rows["all"] or {}).get(k) for k in ("share", "lo90", "hi90", "closeness_gap", "j0_mean")}}
    out["rows"]["by_lender_session"] = lender_rows(cards, board, key["first"], key["second"])   # beside only
    out.update({"read": rid, "build": key["build"], "first": key["first"], "second": key["second"],
                "key_sha256": B.file_sha(kp), "answers_sha256": B.file_sha(B.answers_path(rid, broot)),
                "device": answers.get("device"), "loader": answers.get("_loader"),
                "repeats": repeats_agree(key, answers), "scored_songs": sorted(j0s), "alone": key.get("alone", False),
                "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    B.read_json(rid, broot).write_text(json.dumps(out, indent=1, default=str) + "\n")
    B.append_read({"read": rid, "event": "read", "first": key["first"], "second": key["second"],
                   "key_sha256": out["key_sha256"], "cards": len(key["items"]), "first_hearings": n_first,
                   "answered": got, "cant_judge": cj, "unanswered": un, "code": out["code"],
                   "rows": out["rows"]["all"]}, broot)
    print(json.dumps({k: out[k] for k in ("code", "answered", "cant_judge", "unanswered", "min_read", "report", "device",
                                          "repeats")}, indent=1,
                     default=str))
    print(f"BOARD READ DONE: {rid} -> {B.read_json(rid, broot)} (sha256 {B.file_sha(B.read_json(rid, broot))})")


def _row_line(name, row):
    if not row:
        return f"  {name}: no card heard"
    return (f"  {name}: {row.get('reading')}; share {row.get('share')} (90% {row.get('lo90')} to {row.get('hi90')}) on "
            f"{row.get('cards')} songs; above/ties/below {row.get('above')}/{row.get('ties')}/{row.get('below')}")


def _screen_line(name, row):
    if not row:
        return f"  {name} on the screen: not given"
    return (f"  {name} on the screen: plain rho {_iv(row.get('rho_own'))}; d {_iv(row.get('d'))}; reads the song: "
            f"{row.get('reads_song')}")


def home_ground_lines(hg):
    """(Pure.) The home-ground note, printed with every BRDS cell (amendment 10: with the screen's rows) and every
    BRDR cell (with each song's balance offsets, O5). A plain note (brdd-1's) prints as it is, its own leading
    "home ground:" (board_dyn.HOME_GROUND_NOTE's) printed once."""
    if isinstance(hg, str):
        note = hg.strip()
        if note.startswith("home ground:"):
            note = note[len("home ground:"):].strip()
        return [f"home ground: {note}"]
    if hg.get("table") == "BRDR":
        out = [f"home ground (printed with every BRDR cell): {hg.get('says')}"]
        for t, o in sorted((hg.get("offsets") or {}).items()):
            out.append(f"  {t}: balance offset dB, true DI {_num(o.get('true_di_db'), '{:.2f}')}, carrier "
                       f"{_num(o.get('carrier_db'), '{:.2f}')}")
        return out
    return [f"home ground (printed with every BRDS cell): {hg.get('says')}",
            _screen_line("ts-embed", hg.get("ts_embed")), _screen_line("ts-embed-oof", hg.get("ts_embed_oof")),
            f"  ({hg.get('oof_note')})"]


def hold_line(hold):
    """(Pure.) The hold, by the score, beside every held read's cell."""
    if not hold:
        return "the hold: not recorded"
    ask = hold.get("user_yes")
    a, b = hold.get("first") or S.SEARCH, hold.get("second") or B.MODEL
    return (f"the hold, by the score (half {hold.get('half')}, ln(J0 {a} / J0 {b})): {_iv(hold.get('row'))}; "
            f"holds: {'yes' if hold.get('hold') else 'no'}" + (f"; the user asked to hear it: {ask.get('said')!r}"
                                                               if ask else "")
            + f"; fallback songs {len(hold.get('fallbacks') or [])}")


def rebuild_lines(r):
    """(Pure.) brdr-1's beside rows by ear (the flagged song, the page with it, the groups) and the real songs' line."""
    out = []
    bs = r.get("beside") or {}
    if bs:
        out.append(f"beside, by ear (never deciding; {bs.get('deciding_songs')} songs decide, flagged "
                   f"{bs.get('flagged_tags')}):")
        if "flagged" in bs:
            out += [_row_line("the flagged song", bs.get("flagged")),
                    _row_line("the page with the flagged song", bs.get("with_flagged"))]
        for name, row in (bs.get("groups") or {}).items():
            out.append(_row_line(name, row))
    if r.get("real_line"):
        out.append(r["real_line"])
    return out


def outcome_text(r, cell, read_sha, ledger_key):
    """(Pure.) A coded read's outcome (model-1's BRDM cell, brds-1's BRDS cell): the cell, the report, the rows apart
    (the all row decides; the built, real and real-by-recipe rows beside), the real songs on the page (judged and
    can't-judge apart), the page-2 trigger, the D5 note and, with real cards on the page, the real card's confounds;
    a BRDS or BRDR cell also the home-ground note and the hold (the held cell: those only, no ear read); a BRDR cell
    also the hold's beside groups by the score, the beside rows by ear and the real songs' line; then the ledger's
    record."""
    rows = r.get("rows") or {}
    out = [f"{r['code']}: {cell['when']}", f"  -> {cell['then']} (current best: {cell['best']})"]
    if r.get("home_ground"):
        out += home_ground_lines(r["home_ground"])
    if "hold" in r:
        out.append(hold_line(r.get("hold")))
        out += beside_hold_lines((r.get("hold") or {}).get("beside"))
    if (r.get("state") or {}).get("held"):
        out.append("not an ear result: no page was built")
        if r.get("real_line"):
            out.append(r["real_line"])
        out.append(f"for the ledger's {ledger_key}: {json.dumps({'code': r['code'], 'read_sha256': read_sha})}")
        return "\n".join(out)
    out += rebuild_lines(r)
    out += ["report: " + json.dumps(r.get("report"), default=str), "rows (the all row decides; the rest beside):",
            _row_line("all", rows.get("all")), _row_line("built", rows.get("built")), _row_line("real", rows.get("real"))]
    for rec, row in sorted((rows.get("real_by_recipe") or {}).items()):
        out.append(_row_line(f"real, {rec}", row))
    rc = r.get("real_cards")
    if rc:
        out.append(f"real songs on the page: {rc.get('label')} (judged {rc.get('judged')}, can't-judge "
                   f"{rc.get('cant_judge')}, unanswered {rc.get('unanswered')})")
    if "fallbacks" in r:
        out.append(f"fallback songs (brd-model's preset, one letter, out of the read): {len(r['fallbacks'] or [])}; "
                   f"same-letter cards left out of the all row: {(rows.get('all') or {}).get('same_letter')}")
    p2 = r.get("page2") or {}
    out.append(f"page-2 trigger: {'YES: ' + str(p2.get('records')) if p2.get('trigger') else 'no'} ({p2.get('why')})")
    d5 = r.get("d5_note")
    if d5:
        hg = d5.get("home_ground") or {}
        ear = d5.get("exam_ear_prior") or {}
        by_tie = hg.get("chance_by_real_tie")
        out += [f"D5 note (descriptive, changes no cell): {d5.get('says')}",
                f"  contamination: {d5.get('contamination')}",
                f"  home ground alone reads heard above: {hg.get('chance')} ({hg.get('note') or str(hg.get('draws')) + ' draws'}"
                f"; {hg.get('n_built')} built, {hg.get('n_real')} real songs on the page at 0.5)"
                + (f"; across real tie rates {by_tie}" if by_tie else ""),
                f"  the exam's ear prior: {ear.get('pair')} {ear.get('share')} [{ear.get('lo90')}, {ear.get('hi90')}], "
                f"{ear.get('reading')}"]
    if rows.get("real") or (rc or {}).get("on_page"):
        out.append("the real cards' confounds (printed with every real-song read):")
        out += [f"  {i}. {c}" for i, c in enumerate(r.get("real_confounds") or B.REAL_CONFOUNDS, 1)]
    out.append(f"for the ledger's {ledger_key}: {json.dumps({'code': r['code'], 'read_sha256': read_sha})}")
    return "\n".join(out)


def cmd_outcome(args):
    broot, _ = ctx(args.data_dir)
    rj = B.read_json(args.read, broot)
    if not rj.exists():
        raise SystemExit(f"{args.read} is not read yet")
    r = json.loads(rj.read_text())
    if args.read != B.DAY1:
        cell = B.coded_cell(r.get("first"), r.get("second"), r.get("code"), rid=args.read)
        if cell is None:
            print(json.dumps(r["report"], indent=1))
            return
        print(outcome_text(r, cell, B.file_sha(rj), B.READ_KEY_PREFIX + args.read + "_outcome"))
        return
    cell = next(c for c in B.BRD_TABLE if c["code"] == r["code"])
    print(f"{r['code']}: {cell['when']}\n  -> {cell['then']} (current best: {cell['best']})")
    print(json.dumps(r["report"], indent=1, default=str))
    print(f"for the ledger's {B.KEY_DAY1_OUT}: {json.dumps({'code': r['code'], 'read_sha256': B.file_sha(rj)})}")
    if r["code"] == "BRD-not-heard":
        print(f"next: $MAIN -m learn.board_page alone --read {B.DAY1}")


def smoke_tones():
    """Two cards of test tones (numpy): Song a sine, the letters a sine and a square at the same pitch, 4 s each."""
    import numpy as np

    t = np.arange(int(4 * SR)) / SR
    out = {}
    for n, f in ((1, 220.0), (2, 330.0)):
        sine = 0.2 * np.sin(2 * np.pi * f * t)
        out[n] = {"ref": sine, "A": 0.2 * np.sin(2 * np.pi * f * t + 0.3), "B": 0.1 * np.sign(sine)}
    return out


def cmd_smoke(args):
    """Two cards of test tones through the read page's own path (clips as files, fetched; the inline twin), to publish
    privately and play before any real page: does a fetch work in the viewer, or does the inline page?"""
    broot = B.board_root(args.data_dir)
    items = [{"card": n, "n": n, "id": f"i{n}", "letters": {"A": ["one"], "B": ["two"]}, "repeat_of": None}
             for n in (1, 2)]
    audio = {}
    for n, g in smoke_tones().items():
        lev, _, _, _ = level_group(g)
        for k, y in lev.items():
            audio[f"i{n}-{k}"] = y
    got = write_pages(B.page_dir(SMOKE, broot), intro(SMOKE, 2), cards_html(items, 2), items, audio, read_js(),
                      "Page Check", set(LEAK_WORDS))
    B.append_read({"read": SMOKE, "event": "page", "page_sha256": got["page_sha256"], "cards": len(items)}, broot)
    print(f"BOARD SMOKE DONE: build {got['build']}, {got['files']} clips -> {B.page_dir(SMOKE, broot)} (files.json)")


def cmd_scope(args):
    """One card a live self-built song, the Song only (the orchestrator, 2026-11-29: brd-now is not heard before day
    one's blind page); Keep or one of three drops, or Not sure. It needs only the built songs' files (ref.npy), no
    entry's render."""
    import random

    import numpy as np

    if getattr(args, "real", False):
        return cmd_scope_real(args)
    broot, board = ctx(args.data_dir)
    d = scope_dir(broot)
    if (d / "key.json").exists():
        raise SystemExit(f"{d / 'key.json'} exists: a rebuild hides the listener's stored answers")
    songs = [s for s in board["songs"] if s["kind"] == "built" and s["status"] in B.LIVE]
    if not songs:
        raise SystemExit("no live self-built song")
    order = sorted(s["tag"] for s in songs)
    random.Random(f"{B.PAGE_SEED}|scope").shuffle(order)
    by = {s["tag"]: s for s in songs}
    items, audio, levels = [], {}, {}
    for n, t in enumerate(order, 1):
        ref = B.song_dir(t, broot) / B.SONG_FILES["ref"]
        if not ref.exists():
            raise SystemExit(f"{t}: {ref.name} is not written: build the song first")
        lev, info, lufs, _ = level_group({"ref": np.load(ref)})
        if lufs["ref"] is None:
            raise SystemExit(f"{t}: the Song has no loudness to level: stop and audit")
        it = {"id": f"s{n}", "n": n, "tag": t, "cls": by[t]["class"]}
        items.append(it)
        levels[it["id"]] = {"levels": info, "lufs": lufs}
        audio[f"{it['id']}-ref"] = lev["ref"]
    got = write_pages(d / "page", scope_intro(len(items)), scope_cards_html(items), items, audio, scope_js(),
                      "Keep Or Drop", leak_words(board, broot), ladder=False)
    key = {"schema": SCOPE_SCHEMA, "build": got["build"], "seed": B.PAGE_SEED, "items": items, "levels": levels,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    (d / "key.json").write_text(json.dumps(key, indent=1) + "\n")
    B.append_read({"read": "scope", "event": "page", "key_sha256": B.file_sha(d / "key.json"),
                   "page_sha256": got["page_sha256"], "cards": len(items)}, broot)
    print(f"BOARD SCOPE PAGE DONE: {len(items)} cards, build {got['build']} -> {d / 'page'}; key sha256 "
          f"{B.file_sha(d / 'key.json')}")


def scope_v2_dir(root=None):
    return B._r(root) / SCOPE_V2


def cmd_scope_real(args):
    """The real scope page (board version 2): one card a real candidate whose carrier passes, the Song only, the title,
    part and guitar on the card, the six answers `board.REAL_SCOPE_ANSWERS`. Refused unless excerpts.json's sha256 is
    `phase_board_real_excerpts`' on origin/board. -> scope-v2/key.json, scope-v2/page/ (reads.jsonl untouched: tonight
    writes only scope-v2/)."""
    import random

    import numpy as np

    from learn import board_real as BR

    broot, board = ctx(args.data_dir)
    exp = BR.excerpts_path(broot)
    if not exp.exists():
        raise SystemExit(f"{exp}: run `learn.board_real excerpts` first")
    B.require_seal(B.KEY_REAL_EXCERPTS, exp)
    ex = json.loads(exp.read_text())
    d = scope_v2_dir(broot)
    if (d / "key.json").exists():
        raise SystemExit(f"{d / 'key.json'} exists: a rebuild hides the listener's stored answers")
    real = {s["tag"]: s for s in json.loads(B.real_json(broot).read_text())["songs"]}
    for t, e in ex["songs"].items():
        why = BR.span_refusal(real[t]["span"], e["span"])
        if why:
            raise SystemExit(f"{t}: {why}")
    passing = {(t, c["id"]): bool(BR.passing_recipes({r: BR.place_of(t, c["id"], r, broot) for r in B.REAL_CARRIERS}))
               for t, e in ex["songs"].items() for c in e["candidates"]}
    items, off = real_scope_items(ex, real, passing)
    if not items:
        raise SystemExit(f"no real candidate passes its carrier checks: nothing to ask ({off})")
    order = [f"{it['tag']}/{it['candidate']}" for it in items]
    random.Random(f"{B.PAGE_SEED}|{SCOPE_V2}").shuffle(order)
    by = {f"{it['tag']}/{it['candidate']}": it for it in items}
    items, audio, levels = [], {}, {}
    for n, k in enumerate(order, 1):
        it = {"id": f"r{n}", "n": n, **by[k]}
        cd = BR.cand_dir(it["tag"], it["candidate"], broot)
        src = json.loads((cd / B.CARRIER_XLANCE / "source.json").read_text())
        ref = cd / B.SONG_FILES["ref"]
        if B.file_sha(ref) != src["files"]["ref"]:
            raise SystemExit(f"{k}: ref.npy is not the file the excerpt staged")
        lev, info, lufs, _ = level_group({"ref": np.load(ref)})
        if lufs["ref"] is None:
            raise SystemExit(f"{k}: the Song has no loudness to level: stop and audit")
        items.append(it)
        levels[it["id"]] = {"levels": info, "lufs": lufs}
        audio[f"{it['id']}-ref"] = lev["ref"]
    words = leak_words(board, broot) | set(real)
    got = write_pages(d / "page", scope_real_intro(len(items)), scope_cards_html(items, B.REAL_SCOPE_ANSWERS, real_heading),
                      items, audio, scope_js(), "Keep Or Drop", words, ladder=False)
    key = {"schema": SCOPE_SCHEMA, "kind": "real", "build": got["build"], "seed": B.PAGE_SEED, "items": items,
           "levels": levels, "answers": [v for v, _ in B.REAL_SCOPE_ANSWERS], "rule": B.REAL_SCOPE_RULE,
           "excerpts_sha256": B.file_sha(exp), "left_off": off, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    (d / "key.json").write_text(json.dumps(key, indent=1) + "\n")
    print(f"BOARD REAL SCOPE PAGE DONE: {len(items)} cards over {len({it['tag'] for it in items})} songs, build "
          f"{got['build']} -> {d / 'page'} (files.json); left off {off or 'none'}; key sha256 {B.file_sha(d / 'key.json')}")


def cmd_scope_answers_real(args):
    from learn import ear_eat as EE

    broot = B.board_root(args.data_dir)
    d = scope_v2_dir(broot)
    if (d / "verdicts.json").exists():
        raise SystemExit(f"{d / 'verdicts.json'} exists: the scope page is read once")
    key = json.loads((d / "key.json").read_text())
    raw = pathlib.Path(args.answers).read_text()
    ex = EE.stored_answers(raw)
    if ex.get("build") != key["build"]:
        raise SystemExit(f"{args.answers}: build {ex.get('build')}, this page's is {key['build']}")
    cand = lambda it: f"{it['tag']}/{it['candidate']}"           # noqa: E731
    got = scope_verdicts(ex["answers"], key["items"], B.REAL_SCOPE_ANSWERS, cand)
    notes = {cand(it): (ex["answers"].get(it["id"]) or {}).get("note") for it in key["items"]
             if (ex["answers"].get(it["id"]) or {}).get("note")}
    (d / "answers.json").write_text(raw)
    out = {"schema": SCOPE_SCHEMA, "kind": "real", "build": key["build"], "verdicts": dict(sorted(got.items())),
           "keep": sorted(k for k, v in got.items() if v == KEEP), "drop": sorted(k for k, v in got.items() if v != KEEP),
           "notes": notes, "device": ex["answers"].get("device"), "excerpts_sha256": key["excerpts_sha256"],
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    (d / "verdicts.json").write_text(json.dumps(out, indent=1) + "\n")
    c = {}
    for v in got.values():
        c[v] = c.get(v, 0) + 1
    print(f"BOARD REAL SCOPE ANSWERS: {len(got)} cards; {c}; keep {len(out['keep'])}, drop {len(out['drop'])} -> "
          f"{d / 'verdicts.json'} (next: `board_real final --answers` it)")


def cmd_scope_answers(args):
    from learn import ear_eat as EE

    if getattr(args, "real", False):
        return cmd_scope_answers_real(args)
    broot = B.board_root(args.data_dir)
    d = scope_dir(broot)
    if (d / "verdicts.json").exists():
        raise SystemExit(f"{d / 'verdicts.json'} exists: the scope page is read once")
    key = json.loads((d / "key.json").read_text())
    raw = pathlib.Path(args.answers).read_text()
    ex = EE.stored_answers(raw)
    if ex.get("build") != key["build"]:
        raise SystemExit(f"{args.answers}: build {ex.get('build')}, this page's is {key['build']}")
    got = scope_verdicts(ex["answers"], key["items"])
    notes = {it["tag"]: (ex["answers"].get(it["id"]) or {}).get("note") for it in key["items"]
             if (ex["answers"].get(it["id"]) or {}).get("note")}
    (d / "answers.json").write_text(raw)
    out = {"schema": SCOPE_SCHEMA, "build": key["build"], "verdicts": got, "keep": sorted(t for t, v in got.items() if v == KEEP),
           "drop": sorted(t for t, v in got.items() if v != KEEP), "notes": notes,
           "device": ex["answers"].get("device"), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    (d / "verdicts.json").write_text(json.dumps(out, indent=1) + "\n")
    c = {}
    for v in got.values():
        c[v] = c.get(v, 0) + 1
    print(f"BOARD SCOPE ANSWERS: {len(got)} cards; {c}; keep {len(out['keep'])}, drop {len(out['drop'])}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_page", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("smoke", cmd_smoke), ("scope", cmd_scope), ("scope-answers", cmd_scope_answers),
                     ("page", cmd_page), ("read", cmd_read), ("outcome", cmd_outcome), ("alone", cmd_alone),
                     ("hold", cmd_hold)):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        if name in ("page", "read", "outcome", "alone"):
            p.add_argument("--read", required=True)
        if name == "page":
            p.add_argument("--first", default=None)
            p.add_argument("--second", default=None)
        if name == "scope-answers":
            p.add_argument("--answers", required=True)
        if name == "read":
            p.add_argument("--answers", default=None, help="the exported answers (required unless brds-1 is held)")
            p.add_argument("--screen", default=None, help="brds-1: the screen read's JSON (default "
                                                          "<data>/board-screen/screen/read.json)")
        if name == "hold":
            p.add_argument("--read", default=None, help=f"the held read: {S.READ_SEARCH} (default) or "
                                                        f"{RB.READ_REBUILD}")
            p.add_argument("--user-yes", default=None, help="on a hold: the user's words asking to hear the page")
        if name in ("scope", "scope-answers"):
            p.add_argument("--real", action="store_true", help="the real songs' scope page (board version 2, scope-v2/)")
        if name == "read":
            p.add_argument("--sim-draws", type=int, default=B.POWER_DRAWS, help=argparse.SUPPRESS)
        p.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main(sys.argv[1:])
