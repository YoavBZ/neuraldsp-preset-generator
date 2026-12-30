"""brd-tk-tame's runner over the 11 released songs, and brdtk-1's page: brd-tk-tame against brd-tk-now, by ear, on Tone King X
(unit UB3 of Tone King's Phase B; every rule, table, schema, guard and signature is learn/board_tk.py's, named `T` here).

    $MAIN -m learn.board_tk_page morgan --when before     # the Morgan X User folder hashed, before brd-tk-now's first run
    $MAIN -u -m learn.board_tk_page run                   # the song that is due, then a stop; after its seal, the others; resumes
    $MAIN -u -m learn.board_tk_page run --pass2           # the one more pass of what stopped, then on
    $MAIN -m learn.board_tk_page beside                   # zero renders: the pooled score, for the hand-back only
    # from here on only after survey6's answers are sealed; each step takes --more for the 4 more cards
    $MAIN -m learn.board_tk_page key                      # zero renders: who plays which letter; after phase_board_tk_songs
    $MAIN -m learn.board_tk_page files                    # zero renders: the letters' X files
    $MAIN -u -m learn.board_tk_page match                 # 4 renders a letter, the last of them kept for the clips; an interrupted
                                                          # song starts over, and its record counts both times
    $MAIN -m learn.board_tk_page cards                    # zero renders: the clips and cards.json, what the page is built from
    $MAIN -m learn.board_tk_page seal                     # zero renders: phase_board_tk_released's body
    $MAIN -m learn.board_tk_page install                  # after that key is on main
    $MAIN -m learn.board_tk_page read --answers FILE      # after phase_board_read_brdtk-1 holds the file's sha256
    $MAIN -m learn.board_tk_page morgan --when after      # after the last read

**The run.** What may run is `T.require_song`'s word, and every song goes through `tk_route.checked_route`. A check song's `pre` record
is written and the run stops until its key is on main. Any other song that stops on a crash or a silent render ends the run
(T.STOPPED_RULE): the body of its cause's file is printed for the orchestrator to fill in, and `--pass2` runs it once more. A second
stop gives it no card, and the others go on. **Never start a separation beside `run` or `match`**: the separation jobs do not see
these commands.

**What is printed** is totals and the ledger bodies, and the tag of a song that stopped. What tk_route says about a song goes to
logs/songs/<tag>.log; per-song values stay in the records, all outside git.

**The page.** cards.json holds every text of the page in the earlier pages' layout; the page itself is published from it and from
page/clips/. Answers come back as {"answers": {tag: T.PAGE_ANSWER's fields}}. Nothing on a card, in a file's name or in the file
tells which entry it is, but the knobs do: so the editor stays closed until the card is answered.

**The window and the clips** (T.KEY_PAGE_RULES, the user's rules of 2026-12-26). A card says at which part of the song to compare its
presets, in the times of the user's own file, and plays that part five times: the record, the separated guitar, the DI, the DI
through A and through B. The last two are the renders the level match ends with, so they cost none; A and B get one gain. A card
with a clip that is missing, silent or not the match's own stops the page.

**One checkout for the whole page.** `key` to `read` run from a checkout that holds T.KEY_PAGE_RULES. A match, a song's record of it or
cards of the older form are refused, and so are cards of another key or match. The records do not say which code wrote them, so
two checkouts that write the same form are not told apart.

**The install** writes new files into Tone King X's User folder and nothing else, anywhere: `target_refusal` for every name, then
each file created exclusively. Nothing there is ever replaced, moved or deleted, not even after an install that stopped.

Standard library at import. Tests: tests/test_board_tk_page.py (stand-ins, zero renders).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pathlib
import random
import re
import sys
import time
import unicodedata

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board_tk as T  # noqa: E402  (stdlib at import)

PRESETS = pathlib.Path("/Library/Audio/Presets/Neural DSP")
PLUGIN, MORGAN = "Tone King Imperial MKII X", "Morgan Amps Suite X"
ROUTE, FAULT = T.RUN_FILES["route"], T.RUN_FILES["fault"]
BESIDE_SCHEMA, INSTALL_SCHEMA = (f"tk-{k}-1" for k in ("score-beside", "install"))
MATCH_SCHEMA, CARDS_SCHEMA = (f"tk-{k}-2" for k in ("match", "cards"))    # 2: the finals are kept, and the cards hold clips and a window
MATCH_DB = 0.5                                     # PAGE_RULES
PEAK_DBFS = -1.0                                   # the higher peak of a card's two finals, at most: a louder card plays lower, both letters
NULL_FLOOR_DB = -300.0                             # two renders that agree to the bit (JSON holds no -inf)
CLIPS = (("record", "Record"), ("guitar", "Separated guitar"), ("di", "DI"), ("A", "DI + preset A"), ("B", "DI + preset B"))
CLIP_LUFS = -18.0                                  # the guitar, the DI, and A and B together: the earlier page's clips
CLIP_PEAK_DBFS = -3.0                              # a clip's peak before AAC, at most: the encoder adds up to 1.5 dB on made-up driven sounds
SILENT_LUFS = -69.0                                # song_aug.lufs says -70 for silence

HEADPHONES = "Please listen on headphones."
PAGE_NOTES = (
    HEADPHONES,
    f"The presets are in {PLUGIN}, not in Morgan. Load each one by its name, and keep the plugin's editor closed until you have "
    "answered the card.",
    "Play the song at the times the card shows, then play that part yourself through A and through B, as often as you like.",
    "If it is too quiet, turn up your monitor or headphones, not the plugin: the two presets are set to the same level.",
    "Only the first question is needed. A tie is a good answer when neither is closer.",
    "Each card also plays that part of the song as five looped clips: the record, the separated guitar, the DI, and the DI through each "
    "preset. They are there so you can hear whether the DI is sound.",
    "If a preset does not load, leave that card unanswered and say so in its note.",
    "Your answers are saved in this page as you go.",
)
LEVEL_NOTE = "A and B play at the same level."
LOAD_NOTE = "Load by name, with the editor closed: {}."
CLOSER = ("Which one is closer to the song?", (("A", "A"), ("B", "B"), ("tie", "Tie")))
CLOSE = ("How close is each one? (optional)", (("very", "Very close"), ("close", "Close"), ("some", "Somewhat"), ("far", "Not close")))
ENOUGH = ("Is the closer one close enough to use? (optional)", (("yes", "Yes"), ("no", "No")))
WINDOW_NOTE = "Compare the presets at {} to {} of your song file, which is {} long."
OLDER = "is an older one's, which kept no render and has no clips: this page's steps run from one checkout"
CLIPS_NOTE = ("The same part each time, looped: switch whenever you like. The DI is the dry guitar rebuilt from the separated guitar, and "
              "A and B both play through it. The clips are best played after your pick: if you play A or B here before it, the page notes it.")
DI_SOUND = ("Does the DI sound right for this part? (optional)", (("good", "Good"), ("usable", "Usable"), ("bad", "Bad")))
PAGE_SAVES = ("preset_heard_before_pick",)         # what the page saves by itself: no question
BOXES = (("controls_seen", "I looked at the knobs for this song"), ("preset_recognised", "I recognised one of the presets"))
HINTS = re.compile(r"brd-|\b(tame|dial|search\w*|research\w*|stock|factory|today\w*|trim\w*|fall\w*back|generat\w*|wah|entry|opponent)\b", re.I)


# --- files ----------------------------------------------------------------------------------------------------------------------

def _stop(why):
    if why:
        raise SystemExit(why)


def _sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def _write_once(path, rec, schema=None):
    """The record in place, whole or not at all, never over another one. -> rec."""
    _stop("; ".join(T.record_problems(schema, rec)) if schema else None)
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(rec, indent=1, ensure_ascii=False, allow_nan=False) + "\n")
    try:
        os.link(tmp, path)
    except FileExistsError:
        raise SystemExit(f"{path.name} is written once") from None
    finally:
        tmp.unlink()
    return rec


def _load(path, what):
    """(a stored record, its file's sha256)."""
    path = pathlib.Path(path)
    if not path.exists():
        raise SystemExit(f"there is no {path.name}: {what} first")
    raw = path.read_bytes()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()


def _file(name, data, more):
    return T.path_of(name + ("_more" if more else ""), data)


def _page(data):
    return T.path_of("key", data).parent


def _now():
    return time.strftime("%Y-%m-%d %H:%M:%S")


# --- the runner -----------------------------------------------------------------------------------------------------------------

def _ready(data, make):
    """Before each song that renders: the quiet file, then, when the plugin itself will render, the disk guard and the wait for a
    render slot, and the quiet file again."""
    T.require_quiet(data)
    if make is None:
        from learn import product_parity as PP

        PP.disk_guard()
        PP.machine_check()
        T.require_quiet(data)


def _song_log(tag, data):
    path = T.root(data) / "logs" / "songs" / f"{tag}.log"

    def log(line):
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a") as f:
            f.write(f"{_now()} {line}\n")
    return log


def song_record(tag, preset, data=None):
    """A song's record that counts -> (`T.run_state`'s word, the route record or None, its path or None). After two stops ('no_card') the
    path is its second fault record's. preset: its brd-tk-now record."""
    state, folder = T.run_state(tag, data), T.counted_folder(tag, data)
    route, fault = folder / ROUTE, folder / FAULT
    if fault.exists() and route.exists():
        raise SystemExit(f"{tag}: its folder holds a route and a fault: a pass that no record allowed")
    if state == "no_card":
        return state, None, fault
    if state != "done":
        return state, None, None
    rec = json.loads(route.read_text())
    given = T.settings_sha(preset["settings"])
    bad = T.record_problems("route", rec) + [w for w in (T.resume_refusal(rec, given), T.recipe_refusal(rec, T.recipe_sha())) if w] + [
        f"its {k} is {rec.get(k)!r}" for k, v in (("tag", tag), ("cls", preset["cls"])) if rec.get(k) != v]
    if not bad and rec["route"] == "fallback" and T.settings_sha(rec["settings"]) != given:
        bad = ["it fell back to another preset than the given one"]
    if bad:
        raise SystemExit(f"{tag}: {'; '.join(bad)}")
    return state, rec, route


def _entry_now(data, entry):
    """brd-tk-now's presets, one a released song."""
    from learn import board_tk_now

    given = board_tk_now.load_entry(data, entry)
    if set(given) != set(T.released_tags(entry)):
        raise SystemExit(f"{T.NOW}'s entry does not hold the {T.N_SONGS} songs")
    return given


def _run_song(tag, given, data, make, pass2):
    """A song's route in its folder of this pass, the machine checked first. -> its record, or None when it stopped."""
    from learn import tk_route

    _ready(data, make)
    return tk_route.checked_route(tag, given[tag]["settings"], given[tag]["cls"], data=data, make=make, log=_song_log(tag, data), pass2=pass2)


def _run_check(check, tag, given, data, make, pass2):
    """A check song's pass and its `pre` record."""
    from learn import tk_route

    _run_song(tag, given, data, make, pass2)
    _write_once(T.path_of("pre_pass2" if pass2 else "pre", data, tag=tag), tk_route.pre_doc(tag, check, data, pass2), "pre")


def _say_stopped(tags, data, log):
    """STOPPED_RULE: each stopped song's cause file, its cause still to be filled in; the run ends here."""
    for tag in tags:
        log(f"{tag} stopped once; its fault.json says why. Fill in the cause, in {T.path_of('cause', data, tag=tag)}:")
        log(json.dumps(T.cause_doc(tag, data)))
    raise SystemExit(f"{len(tags)} song(s) stopped on a crash or a silent render: the cause is recorded first, then `run --pass2` runs it "
                     "once more and goes on")


def _due_check(checks, entry, data):
    """The first check whose key does not open the songs behind it yet, or None."""
    passes = T.stored_passes(checks, data)
    return next((c for c in T.CHECKS if checks[c] and T.check_open_refusal(c, entry, passes)), None), passes


def _say_check(check, passes, log):
    """A check's cell, and its key's body once no pass may follow (it is sealed once, with the last pass)."""
    n = 2 if (check, 2) in passes else 1
    code, sha = passes[check, n]
    log(f"{code} (the {check} check, pass {n}): {next(c['then'] for c in T.TKP_TABLE if c['code'] == code)}")
    if n == 1 and code in ("TKP-fault", "TKP-hold"):
        log("nothing to seal yet: `run --pass2` is its one more pass"
            + (f", once {T.KEY_PRE_FIX[check]} holds the cause and the fix" if code == "TKP-hold" else ", after the fix"))
        return None
    body = {T.PRE_KEYS[check]: {"tkp": code, "sha256": sha}}
    log(json.dumps(body))
    return body


def songs_body(records, given, neutral):
    """(Pure but for the files' hashes.) phase_board_tk_songs' body: every song's record by hash (its route record's, or after two stops
    its second fault record's, not said which) and the `totals`. Nothing about one song can be read from it."""
    return {T.KEY_SONGS: {"routes": {t: _sha(path) for t, (_, _, path) in sorted(records.items())}, "totals": totals(records, given, neutral)}}


def totals(records, given, neutral):
    """(Pure.) What may be said of the 11 songs: counts only."""
    recs = {t: rec for t, (_, rec, _) in records.items()}
    codes = sorted(r["code"] for r in recs.values() if r and r["route"] == "fallback")
    differ = sum(r is not None and not T.same_sound(r["settings"], given[t]["settings"], neutral) for t, r in recs.items())
    return {"songs": len(recs), "searched": sum(r is not None and r["route"] == "search" for r in recs.values()),
            "fell_back": {c: codes.count(c) for c in dict.fromkeys(codes)}, "stopped_twice": sum(r is None for r in recs.values()),
            "two_sounds": differ, "enough_for_a_page": differ >= T.MIN_CARDS,
            "renders": sum(r["renders"] for r in recs.values() if r)}


def finished(given, data=None):
    """Every song's `song_record`; refuses while one has not ended."""
    records = {t: song_record(t, given[t], data) for t in sorted(given)}
    left = sum(state in ("open", "stopped") for state, _, _ in records.values())
    _stop(f"{left} of the {len(records)} songs have not ended: `run` first" if left else None)
    return records


def run(data=None, shard=(0, 1), make=None, log=print, pass2=False):
    """brd-tk-tame over the songs: the check that is due, then a stop; once the checks' keys are on main the other songs, one record a
    song. pass2: the one more pass of what stopped (a check's, or another song's; the guard says whether it may). -> the ledger
    body it printed, or None."""
    T.require_phase("B")
    k, n = shard
    _stop(None if 0 <= k < n else f"no shard {k}/{n}")
    entry = T.board_entry()
    given = _entry_now(data, entry)
    checks = T.check_tags(given, T.sealed_now(data, entry)["lead"])
    due, passes = _due_check(checks, entry, data)
    log(f"pid {os.getpid()}")
    if due:
        _stop("one process while a check is due" if n > 1 else None)
        if (due, 2 if pass2 else 1) not in passes:
            _run_check(due, checks[due], given, data, make, pass2)
            passes = T.stored_passes(checks, data)
        return _say_check(due, passes, log)
    rest = [t for t in T.run_order(given, T.sealed_now(data, entry)["lead"]) if t not in checks.values()][k::n]
    states = {t: song_record(t, given[t], data)[0] for t in rest}
    once = [t for t in rest if states[t] == "stopped"]
    if once and not pass2:
        _say_stopped(once, data, log)
    _stop("no song waits for one more pass" if pass2 and not once else None)
    for i, tag in enumerate(once + [t for t in rest if t not in once], 1):
        if states[tag] in ("open", "stopped") and _run_song(tag, given, data, make, states[tag] == "stopped") is None:
            if states[tag] == "open":
                _say_stopped([tag], data, log)
            states[tag] = "no_card"
        if states[tag] == "no_card":
            why = _load(T.path_of("song_pass2", data, tag=tag) / FAULT, "its run")[0]["why"]
            log(f"{tag} stopped twice: no card, and the others go on ({why})")
        log(f"{i} of {len(rest)} songs ended")
    records = {t: song_record(t, given[t], data) for t in given}
    if any(state in ("open", "stopped") for state, _, _ in records.values()):
        return None                                # another shard's
    from learn import tk_render

    body = songs_body(records, given, tk_render.load_factory(data, entry)["neutral"])
    log(f"totals: {json.dumps(body[T.KEY_SONGS]['totals'])}")
    log(f"after the audit: {json.dumps(body)}")
    return body


# --- the Morgan X User folder (read only) ------------------------------------------------------------------------------------------

def folder_files(folder):
    """{path below the folder: sha256} of every file at any depth; a link is its target's text, never followed."""
    folder = pathlib.Path(folder)
    if not folder.is_dir():
        raise SystemExit(f"there is no folder {folder.parent.name}/{folder.name}")
    return {p.relative_to(folder).as_posix(): hashlib.sha256(os.readlink(p).encode()).hexdigest() if p.is_symlink() else _sha(p)
            for p in sorted(folder.rglob("*")) if p.is_symlink() or not p.is_dir()}


def folder_change(before, after):
    """(Pure.) -> {'added', 'gone', 'changed'}: names."""
    return {"added": sorted(set(after) - set(before)), "gone": sorted(set(before) - set(after)),
            "changed": sorted(n for n in set(before) & set(after) if before[n] != after[n])}


def morgan(when, data=None, user_dir=None):
    """The Morgan X User folder's hashes, written once. when: 'before' brd-tk-now's first run, or 'after' the read, which also holds
    what differs (`differs`)."""
    T.require_phase("B")
    if when not in ("before", "after"):
        raise SystemExit(f"when is 'before' or 'after', not {when!r}")
    folder = PRESETS / MORGAN / "User" if user_dir is None else pathlib.Path(user_dir)
    if folder.parts[-2:] != (MORGAN, "User"):
        raise SystemExit(f"{folder} is not {MORGAN}'s User folder")
    was = _load(T.path_of("morgan_before", data), "`morgan --when before`")[0] if when == "after" else None
    rec = {"schema": T.SCHEMAS["folder_hashes"][0], "folder": f"{MORGAN}/User", "files": folder_files(folder), "time": _now()}
    if was:
        rec["differs"] = folder_change(was["files"], rec["files"])
    return _write_once(T.path_of(f"morgan_{when}", data), rec, "folder_hashes")


# --- the pooled score beside ----------------------------------------------------------------------------------------------------------

def kept_score(lines, sha):
    """(Pure.) The score of a kept render, from halves.jsonl's last line of it: the mean of the halves it holds (WINDOW_RULE)."""
    line = next((x for x in reversed(lines) if x.get("render_sha256") == sha), None)
    got = [line[h] for h in ("a", "b") if line.get(h) is not None] if line else []
    if not got or not all(math.isfinite(v) and v > 0 for v in got):
        raise ValueError("a kept render has no score")
    return sum(got) / len(got)


def score_reading(lo, hi):
    """(Pure.) BESIDE_READ_RULE's words for an interval of ln(brd-tk-tame / brd-tk-now)."""
    if lo is None or hi is None:
        return "undecided by the score"
    if -T.NOT_READABLE <= lo and hi <= T.NOT_READABLE:
        return "not readable by the score"
    return "closer by the score" if hi < 0 else "farther by the score" if lo > 0 else "undecided by the score"


def beside(data=None):
    """page/beside.json, once: BESIDE_READ_RULE's pooled score over the 11 songs. A song without a preset of its own (it fell back, or
    stopped twice) is 0. For the hand-back only."""
    T.require_phase("B")
    from learn import ladder_ear

    given = _entry_now(data, T.board_entry())
    ln, zero = {}, 0
    for tag, (_, rec, path) in finished(given, data).items():
        if rec is None or rec["route"] == "fallback":
            ln[tag], zero = 0.0, zero + 1
            continue
        halves = path.with_name(T.RUN_FILES["halves"])
        if not halves.exists() or _sha(halves) != rec["halves"]["sha256"]:
            raise SystemExit(f"{tag}: {halves.name} is not the one its route names")
        lines = [json.loads(x) for x in halves.read_text().splitlines() if x.strip()]
        try:
            ln[tag] = math.log(kept_score(lines, rec["kept"]["trimmed"]) / kept_score(lines, rec["kept"]["start"]))
        except (KeyError, ValueError) as e:
            raise SystemExit(f"{tag}: no score of its start or its final: {e}") from None
    iv = ladder_ear.mean_interval(sorted(ln.items()))
    row = {"mean": iv["mean"], "lo90": iv.get("lo"), "hi90": iv.get("hi"), "songs": len(ln), "at_zero": zero}
    return _write_once(T.path_of("beside", data), {
        "schema": BESIDE_SCHEMA, "pair": [T.TAME, T.NOW], "pooled": {**row, "reading": score_reading(row["lo90"], row["hi90"])},
        "songs": ln, "rule": T.BESIDE_READ_RULE, "use": "the hand-back only; it decides nothing", "time": _now()})


# --- the key --------------------------------------------------------------------------------------------------------------------------

def letters(presets, neutral, seed=None):
    """(Pure.) {tag: {entry: S}} -> the key record's songs. Blind letters in a seeded order a song; None, no card, when the two have the
    same sound or brd-tk-tame has no preset."""
    from learn import board as B

    out = {}
    for tag, two in sorted(presets.items()):
        order = sorted(two)
        random.Random(f"{B.PAGE_SEED if seed is None else seed}|{T.READ}|{tag}").shuffle(order)
        card = set(two) == {T.NOW, T.TAME} and not T.same_sound(two[T.TAME], two[T.NOW], neutral)
        out[tag] = {"letters": dict(zip("AB", order)) if card else None, "presets": {e: T.settings_sha(s) for e, s in sorted(two.items())}}
    return out


def songs_refusal(entry, body):
    """(Pure.) Why no key may be written yet, or None: phase_board_tk_songs on main holds each song's record and the totals as they are
    now. body: `songs_body`'s."""
    seal = (entry or {}).get(T.KEY_SONGS)
    if not isinstance(seal, dict):
        return f"origin/main's ledger has no {T.KEY_SONGS}: the songs' audit comes before the page"
    same = all(seal.get(k) == v for k, v in body[T.KEY_SONGS].items())
    return None if same else f"the songs' records are not the ones {T.KEY_SONGS} sealed"


def _sources(data, entry):
    """({tag: {entry: S}}, {tag: the folder that counts}, `songs_body`'s) of the 11 songs."""
    from learn import tk_render

    given = _entry_now(data, entry)
    records = finished(given, data)
    presets = {t: {T.NOW: given[t]["settings"], **({T.TAME: rec["settings"]} if rec else {})} for t, (_, rec, _) in records.items()}
    return presets, {t: path.parent for t, (_, _, path) in records.items()}, songs_body(
        records, given, tk_render.load_factory(data, entry)["neutral"])


def _more_open(data, entry, reading=False):
    """MORE_RULE, enforced. reading: the pooled read, which comes after its own answers' seal."""
    path = T.path_of("read", data)
    first = json.loads(path.read_text()) if path.exists() else None
    e = {k: v for k, v in (entry or {}).items() if not (reading and k == T.KEY_READ_MORE)}
    _stop(T.more_refusal(e, first))


def _open(data, more):
    """The ledger entry; with more, MORE_RULE held."""
    entry = T.board_entry()
    if more:
        _more_open(data, entry)
    return entry


def write_key(data=None, more=False):
    """The key, once: `letters` over the 11 songs; `order`, the cards' songs; `cards`, how many."""
    T.require_page(data)
    from learn import tk_render

    entry = _open(data, more)
    presets, _, body = _sources(data, entry)
    _stop(songs_refusal(entry, body))
    songs = letters(presets, tk_render.load_factory(data, entry)["neutral"])
    order = T.page_songs(songs, [t for t, s in songs.items() if s["letters"]], more)
    _stop("no song with two sounds is left for more cards" if not order else None)
    if any(T.dry(presets[t][T.NOW])[1] != T.dry(presets[t][T.TAME])[1] for t in order):
        raise SystemExit("a card's two presets do not have the same effects")
    if more and _load(T.path_of("key", data), "`key`")[0]["songs"] != songs:
        raise SystemExit("the letters are not the first key's")
    return _write_once(_file("key", data, more), {"schema": T.SCHEMAS["key"][0], "read": T.READ, "songs": songs, "cards": len(order),
                                                  "order": order, "first_card": T.PAGE_CARDS + 1 if more else 1, "time": _now()}, "key")


# --- the files and the level match --------------------------------------------------------------------------------------------------------

def titles():
    """{tag: (title, the part to play or None)} of the released songs, as the earlier pages named them."""
    from learn import board_dial_page as DP

    return {t: (title, part) for t, (_, title, part) in DP.titles().items()}


def preset_name(title, letter):
    """A letter's preset name; its file is this with .xml. The song and the letter, nothing else."""
    return f"{title} - {letter}"


def _put(settings, path, name):
    """S as an X file of our own, on X's Default.xml for both letters, parsed back. One that is there must hold the same."""
    from learn import tk_render

    if not path.exists():
        tk_render.write_preset(settings, path, name, tk_render.factory_root() / f"{tk_render.DEFAULT}.xml")
    if tk_render.read_preset(path) != {k: str(v) for k, v in settings.items()}:
        raise SystemExit(f"{path.name} does not hold its preset")
    return _sha(path)


def _letters_of(data, more, entry):
    """The page's letters: [(tag, title, {letter: S})] in card order, each S the one the key names; and the key's sha256."""
    key, sha = _load(_file("key", data, more), "`key`")
    presets, folders, _ = _sources(data, entry)
    names, out = titles(), []
    for tag in key["order"]:
        song = key["songs"][tag]
        if any(T.settings_sha(s) != song["presets"].get(e) for e, s in presets[tag].items()):
            raise SystemExit("a preset is not the one the key names")
        out.append((tag, names[tag][0], {L: presets[tag][e] for L, e in sorted(song["letters"].items())}))
    return out, sha, folders


def stage_files(data=None, more=False):
    """Each letter's X file below page/staged/, parsed back. -> {tag: {letter: the file's sha256}}."""
    T.require_page(data)
    songs, _, _ = _letters_of(data, more, _open(data, more))
    return {tag: {L: _put(s, _page(data) / "staged" / f"{preset_name(title, L)}.xml", preset_name(title, L)) for L, s in two.items()}
            for tag, title, two in songs}


def _peak_db(y):
    import numpy as np

    return 20 * math.log10(max(float(np.max(np.abs(y))), 1e-12))


def _counted(make, path):
    """`make`, with a line in `path` for every render the plugin finishes, a silent one too: what a song took before it was interrupted is
    still known when it starts over."""
    path.parent.mkdir(parents=True, exist_ok=True)

    def add():
        with path.open("a") as f:
            f.write("1\n")

    class Counted:
        def __init__(self, r):
            self._r = r

        def __getattr__(self, name):
            return getattr(self._r, name)

        def render(self, di32, select, x):
            try:
                y = self._r.render(di32, select, x)
            except T.Silent:
                add()
                raise
            add()
            return y
    return lambda: Counted(make())


def _match_song(title, two, x32, make, t_default, data):
    """One card's level match, 4 renders a letter: each fresh as it is, the output gain that brings it to the common level, each fresh
    again from its final file. Where the higher peak of the two would pass PEAK_DBFS there, both letters go to the level at which it
    does not. That last render is kept below page/renders/: it is the letter's clip (`_song_clips`). -> the song's row."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import board_tame_page as TP
    from learn import tk_render

    def play(path):
        x = T.to_x(tk_render.read_preset(path))
        return np.asarray(AM.fresh_render(make, x32, T.SELECT, x, x), np.float64)
    top, page = TP.GAIN_RANGE[1], _page(data)
    raw = {L: play(page / "staged" / f"{preset_name(title, L)}.xml") for L in two}
    was = {L: float(s[T.OUTPUT]) for L, s in two.items()}
    target, why = TP.target_of({L: TP.lufs_full(y * 10 ** ((top - was[L]) / 20)) for L, y in raw.items()}, t_default)
    room = PEAK_DBFS + min(TP.lufs_full(y) - _peak_db(y) for y in raw.values())
    lowered, down = room < target, room < target + 0.05    # the output gain's step may round up by half of it
    if lowered:
        target, why = room, f"the level at which the higher peak of the two is at {PEAK_DBFS:g} dBFS"
    rows = {}
    for L, s in two.items():
        d = TP.gain_for(lambda dd, y=raw[L]: TP.lufs_full(y * 10 ** (dd / 20)), target, target - TP.lufs_full(raw[L]))
        near = round(math.floor((was[L] + d) / 0.1 + 1e-6) * 0.1, 6) if down else TP.grid(was[L] + d)
        gain = min(top, max(TP.GAIN_RANGE[0], near))
        path = page / "final" / f"{preset_name(title, L)}.xml"
        sha = _put({**s, T.OUTPUT: f"{gain:.1f}"}, path, preset_name(title, L))
        y = play(path)
        kept = page / "renders" / f"{preset_name(title, L)}.npy"
        kept.parent.mkdir(parents=True, exist_ok=True)
        np.save(kept, y.astype(np.float32))
        rows[L] = {"gain_before": was[L], "gain_after": gain, "lufs_before": TP.lufs_full(raw[L]), "lufs_after": TP.lufs_full(y),
                   "null_db": max(TP.null_db(y, raw[L], gain - was[L]), NULL_FLOOR_DB), "file_sha256": sha,
                   "peak_after_dbfs": _peak_db(y), "render_sha256": _sha(kept)}
    after = [r["lufs_after"] for r in rows.values()]
    return {"target_lufs": target, "why": why, "lowered": lowered, "letters": rows,
            "spread_db": max(after) - min(after)}


def match(data=None, make=None, log=print, more=False):
    """The match record, once: the output gain each letter plays at. The level is the earlier released page's (its Model median), or the
    loudest both letters of the card reach with no peak over PEAK_DBFS. Resumes by the song, from this form's records alone; the output
    gain is all that differs from the staged file."""
    T.require_page(data)
    import numpy as np

    from learn import board_tame_page as TP
    from learn import tk_render

    entry = _open(data, more)
    out = _file("match", data, more)
    _stop(f"{out.name} is written once" if out.exists() else None)
    songs, key_sha, folders = _letters_of(data, more, entry)
    paths = {tag: _page(data) / "match-songs" / f"{tag}.json" for tag, _, _ in songs}
    held = [json.loads(p.read_text()) for p in paths.values() if p.exists()]
    _stop(f"a song's record of the match {OLDER}" if any(
        not r.get("di_sha256") or any(not v.get("render_sha256") for v in r["letters"].values()) for r in held) else None)
    level, rows = TP.t_default(data), {}
    for i, (tag, title, two) in enumerate(songs, 1):
        path, count = paths[tag], _page(data) / "match-renders" / f"{tag}.txt"
        if not path.exists():
            _ready(data, make)
            for L, s in two.items():
                _put(s, _page(data) / "staged" / f"{preset_name(title, L)}.xml", preset_name(title, L))
            di = folders[tag] / "rebuilt.npy"
            x32 = np.load(di).astype(np.float32)
            mk = T.silence_stops(_counted(tk_render.new_renderer if make is None else make, count), lambda line: None)
            row = _match_song(title, two, x32, mk, level, data)
            _write_once(path, {"key_sha256": key_sha, "di_sha256": _sha(di), **row, "renders": len(count.read_text().split())})
        rows[tag] = json.loads(path.read_text())
        if rows[tag]["key_sha256"] != key_sha:
            raise SystemExit(f"{path.name} was made from another key")
        log(f"matched {i} of {len(songs)}")
    wide = sum(not r["spread_db"] <= MATCH_DB for r in rows.values())
    _stop(f"on {wide} song(s) the letters are more than {MATCH_DB} dB apart (match-songs/ holds which): no page" if wide else None)
    hot = sum(any(not v["peak_after_dbfs"] <= 0 for v in r["letters"].values()) for r in rows.values())
    _stop(f"on {hot} song(s) a final peaks over 0 dBFS (match-songs/ holds which): no page" if hot else None)
    rec = _write_once(out, {"schema": MATCH_SCHEMA, "key_sha256": key_sha, "songs": rows, "renders": sum(r["renders"] for r in rows.values()),
                            "time": _now()})
    nulls, peaks = ([r[k] for s in rows.values() for r in s["letters"].values()] for k in ("null_db", "peak_after_dbfs"))
    log(f"{rec['renders']} renders; the widest pair {max(r['spread_db'] for r in rows.values()):.2f} dB; {sum(v > TP.NULL_DB for v in nulls)} of "
        f"{len(nulls)} finals are not their first render with another gain; the highest peak {max(peaks):.1f} dBFS, {sum(r['lowered'] for r in rows.values())} "
        "cards lowered for it")
    return rec


# --- the clips and the window ---------------------------------------------------------------------------------------------------------------

def clip_gains(lufs, peaks):
    """(Pure.) {clip: dB} for one card's CLIPS. A and B get one figure, from the mean of the two, so their levels stay as the match left
    them; the record gets the guitar's, so the guitar is as loud in both. All five go down together where a clip would peak over
    CLIP_PEAK_DBFS."""
    pair, guitar = CLIP_LUFS - (lufs["A"] + lufs["B"]) / 2, CLIP_LUFS - lufs["guitar"]
    out = {"record": guitar, "guitar": guitar, "di": CLIP_LUFS - lufs["di"], "A": pair, "B": pair}
    down = min(0.0, CLIP_PEAK_DBFS - max(peaks[c] + g for c, g in out.items()))
    return {c: g + down for c, g in out.items()}


def _song_clips(tag, title, folder, row, data):
    """One card's five clips in page/clips/, zero renders: the stored window's record and guitar, the DI both letters were matched on, and
    the match's own last render of each letter. row: the song's in the match record. -> (their length in seconds, [{'id', 'label', 'file',
    'sha256'}])."""
    import numpy as np

    from learn import board_page as BP
    from learn import board_tame_page as TP

    page = _page(data)
    paths = {"di": folder / "rebuilt.npy", **{L: page / "renders" / f"{preset_name(title, L)}.npy" for L in "AB"}}
    want = {"di": row["di_sha256"], **{L: row["letters"][L]["render_sha256"] for L in "AB"}}
    if any(not p.exists() or _sha(p) != want[c] for c, p in paths.items()):
        raise SystemExit("a DI or a render of the level match is missing or changed: no cards")
    with np.load(folder / "window.npz") as stored:
        y = {"record": stored["mix"], "guitar": stored["stem"]}
    y = {c: np.asarray(v, np.float64) for c, v in {**y, **{c: np.load(p) for c, p in paths.items()}}.items()}
    if len({v.shape for v in y.values()}) != 1 or y["di"].ndim != 1:
        raise SystemExit("a card's five clips do not have one length: no cards")
    lufs = {c: TP.lufs_full(v) if np.any(v) else -math.inf for c, v in y.items()}
    if not all(v > SILENT_LUFS for v in lufs.values()):
        raise SystemExit("a clip is silent: no cards")
    gain, out = clip_gains(lufs, {c: _peak_db(v) for c, v in y.items()}), []
    for c, label in CLIPS:
        path = page / "clips" / f"{tag}-{c}.mp4"
        sha = BP.write_mp4(y[c] * 10 ** (gain[c] / 20), path, page / "aac-cache")
        out.append({"id": c, "label": label, "file": f"clips/{path.name}", "sha256": sha})
    return len(y["di"]) / BP.SR, out


def clock(seconds):
    """(Pure.) 78.5 -> '1:18.5'; a whole second has no tenth."""
    tenths = round(seconds * 10)
    whole, tenth = divmod(tenths, 10)
    return f"{whole // 60}:{whole % 60:02d}" + (f".{tenth}" if tenth else "")


def window_of(tag, folder, seconds, data=None):
    """The part of the song the card is about, in the user's own file: where the stored run cut the audio the song's folder holds, that
    long. -> {'start_s', 'end_s', 'file_s', 'text'}. The file's name and place go nowhere."""
    from learn import tk_route

    files = tk_route.stored_run(tag, data)["files"]
    if "window.json" not in files or _sha(files["window.npz"]) != _sha(folder / "window.npz"):
        raise SystemExit("a song's window is not known: its stored run has no window.json, or another window's audio")
    w = json.loads(pathlib.Path(files["window.json"]).read_text())
    start, whole = float(w["start_s"]), float(w["duration_s"])
    end = start + seconds
    if not 0 <= start < end <= whole + 0.05:
        raise SystemExit("a song's window is not inside its file")
    return {"start_s": start, "end_s": end, "file_s": whole, "text": WINDOW_NOTE.format(clock(start), clock(end), clock(round(whole)))}


def clips_refusal(cards_, page):
    """Why a page may not be made of these cards, or None: each plays every one of CLIPS, in that order, and each file is the one the card
    names. A clip that only one letter has would tell the two apart."""
    for c in cards_:
        ids = [x["id"] for x in c.get("clips") or ()]
        gone = [x["file"] for x in c.get("clips") or () if not (page / x["file"]).exists() or _sha(page / x["file"]) != x["sha256"]]
        if ids != [i for i, _ in CLIPS] or gone:
            return f"card {c['card']} does not play its five clips as they were made: no page"
    return None


# --- the cards ----------------------------------------------------------------------------------------------------------------------------

def _choice(name, asked, optional=False):
    label, options = asked
    return {"id": name, "label": label, "options": [{"value": v, "label": t} for v, t in options], "optional": optional}


def card_of(number, tag, title, part, window, clips):
    """(Pure.) One song's card: PAGE_ANSWER's fields in the earlier pages' layout. window: `window_of`'s; clips: `_song_clips`'."""
    names = [preset_name(title, L) for L in "AB"]
    return {"card": number, "song_id": tag, "title": title, **({"part": part} if part else {}), "letters": ["A", "B"], "presets": names,
            "files": [f"{n}.xml" for n in names], "db": f"{T.PAGE_DB}/{tag}", "note": LOAD_NOTE.format(" and ".join(names)), "monitor": LEVEL_NOTE,
            "window": window, "clips": clips, "clips_note": CLIPS_NOTE, "page_saves": list(PAGE_SAVES),
            "questions": [_choice("closer", CLOSER), {**_choice("close", CLOSE, True), "per_letter": True}, _choice("enough", ENOUGH, True),
                          _choice("di", DI_SOUND, True)],
            "checkboxes": [{"id": i, "label": t, "kind": "checkbox"} for i, t in BOXES],
            "text": {"id": "note", "label": "A note (optional)", "kind": "text"}}


def hints(doc):
    """(Pure.) The texts of cards.json that could tell the entries apart: any with a word of HINTS once the songs' own titles and parts
    are taken out of it. The presets' and files' names are read too."""
    own = sorted({v for c in doc["cards"] for v in (c["title"], c.get("part")) if v}, key=len, reverse=True)

    def rest(text):
        for v in own:
            text = " ".join(text.split(v))
        return text

    def texts(x):
        if isinstance(x, dict):
            return [t for v in x.values() for t in texts(v)]
        return [t for v in x for t in texts(v)] if isinstance(x, (list, tuple)) else [x] if isinstance(x, str) else []
    return [t for t in texts(doc) + [LOAD_NOTE] if HINTS.search(rest(t))]


def _matched(data, more):
    """(key, its sha256, match, its sha256), the match made from this key."""
    key, key_sha = _load(_file("key", data, more), "`key`")
    m, match_sha = _load(_file("match", data, more), "`match`")
    _stop(f"the match {OLDER}" if m.get("schema") != MATCH_SCHEMA else None)
    _stop("the match was made from another key" if m["key_sha256"] != key_sha or list(m["songs"]) != key["order"] else None)
    return key, key_sha, m, match_sha


def cards(data=None, more=False):
    """The clips and cards.json, once: one card a song, in the key's order; what the page is published from. Zero renders. A step that
    stopped on the way is only repeated."""
    T.require_page(data)
    out = _file("cards", data, more)
    _stop(f"{out.name} is written once" if out.exists() else None)
    key, key_sha, m, match_sha = _matched(data, more)
    folders, names, made = _letters_of(data, more, _open(data, more))[2], titles(), []
    for number, tag in enumerate(key["order"], key["first_card"]):
        seconds, clips = _song_clips(tag, names[tag][0], folders[tag], m["songs"][tag], data)
        made.append(card_of(number, tag, *names[tag], window_of(tag, folders[tag], seconds, data), clips))
    doc = {"schema": CARDS_SCHEMA, "read": T.READ, "db": T.PAGE_DB, "page_notes": list(PAGE_NOTES), "cards": made,
           "key_sha256": key_sha, "match_sha256": match_sha, "time": _now()}
    _stop(clips_refusal(made, _page(data)))
    _stop(f"a text on the page could tell the letters apart: {hints(doc)}" if hints(doc) else None)
    return _write_once(out, doc)


# --- the seal and the install ---------------------------------------------------------------------------------------------------------------

def _carded(data, more, key_sha, match_sha):
    """cards.json's sha256, the cards being this form's, made from this key and match, with every clip there as it was made."""
    doc, sha = _load(_file("cards", data, more), "`cards`")
    _stop(f"cards.json {OLDER}" if doc.get("schema") != CARDS_SCHEMA else None)
    _stop("cards.json was made from another key or match" if (doc["key_sha256"], doc["match_sha256"]) != (key_sha, match_sha) else None)
    _stop(clips_refusal(doc["cards"], _page(data)))
    return sha


def seal_doc(data=None, more=False):
    """phase_board_tk_released's body: hashes, and the songs' tags in card order. Each letter's installed file by hash, never which
    entry it holds."""
    T.require_page(data)
    _open(data, more)
    key, key_sha, m, match_sha = _matched(data, more)
    return {T.KEY_RELEASED_MORE if more else T.KEY_RELEASED: {
        "read": T.READ, "key_sha256": key_sha, "match_sha256": match_sha, "cards_sha256": _carded(data, more, key_sha, match_sha),
        "songs": {t: {L: r["file_sha256"] for L, r in m["songs"][t]["letters"].items()} for t in key["order"]}, "cards": key["cards"]}}


def install_refusal(entry, key_sha, match_sha, survey6_done, more=False):
    """(Pure.) INSTALL_RULE: why nothing may be installed yet, or None."""
    e, name = entry or {}, T.KEY_RELEASED_MORE if more else T.KEY_RELEASED
    why = T.page_refusal(e, survey6_done)
    if why:
        return why
    seal = e.get(name)
    if not isinstance(seal, dict):
        return f"origin/main's ledger has no {name}: the key is sealed before the install"
    if not key_sha or not match_sha or (seal.get("key_sha256"), seal.get("match_sha256")) != (key_sha, match_sha):
        return f"{name} does not hold this key and this match"
    return T.more_refusal(e, e.get(T.KEY_READ_OUT)) if more else None


def _folded(name):
    return unicodedata.normalize("NFC", name).casefold()


def target_refusal(names, user_dir):
    """INSTALL_RULE: why nothing may be written, or None. Every name is looked up before anything is written, in any case or form."""
    folder, own = pathlib.Path(user_dir), PRESETS / PLUGIN / "User"
    real = pathlib.Path(os.path.realpath(folder))
    for p in (folder, real):
        if any("morgan" in part.lower() for part in p.parts):
            return f"{p} is in a Morgan folder: nothing of Tone King's page is ever written there"
    if folder != own or real != pathlib.Path(os.path.realpath(PRESETS)) / PLUGIN / "User":
        return f"{folder} is not {PLUGIN}'s own User folder"
    if not folder.is_dir():
        return f"{PLUGIN} has no User folder"
    names = list(names)
    bad = [n for n in names if not n.endswith(".xml") or n.startswith(".") or "/" in n or "\\" in n or "\0" in n]
    if bad or not names:
        return f"not a preset's file name: {bad}" if bad else "no file to install"
    if len({_folded(n) for n in names}) != len(names):
        return "two files have the same name"
    held = {_folded(n) for n in os.listdir(folder)}
    there = [n for n in names if _folded(n) in held or os.path.lexists(folder / n)]
    return f"nothing is written: {', '.join(there)} is in {PLUGIN}'s User folder already" if there else None


def install(data=None, user_dir=None, more=False):
    """INSTALL_RULE. -> the install record; the Morgan X User folder is hashed before and after. An install that stopped half-way is
    recorded and reported, and leaves what it wrote."""
    T.require_page(data)
    entry = _open(data, more)
    key, key_sha, m, match_sha = _matched(data, more)
    _stop(install_refusal(entry, key_sha, match_sha, T.survey6_done(data, entry), more))
    if entry[T.KEY_RELEASED_MORE if more else T.KEY_RELEASED].get("cards_sha256") != _carded(data, more, key_sha, match_sha):
        raise SystemExit("cards.json is not the sealed one")
    out = _page(data) / ("install-more.json" if more else "install.json")
    _stop(f"{out.name} is written once" if out.exists() else None)
    folder, names, files = PRESETS / PLUGIN / "User" if user_dir is None else pathlib.Path(user_dir), titles(), {}
    for tag in key["order"]:
        for L, row in sorted(m["songs"][tag]["letters"].items()):
            name = f"{preset_name(names[tag][0], L)}.xml"
            files[name] = (_page(data) / "final" / name).read_bytes()
            if hashlib.sha256(files[name]).hexdigest() != row["file_sha256"]:
                raise SystemExit(f"{name} is not the matched file")
    _stop(target_refusal(list(files), folder))
    morgan_dir = PRESETS / MORGAN / "User"
    before, put, why = folder_files(morgan_dir), {}, None
    for name, raw in files.items():
        try:
            with open(folder / name, "xb") as f:
                f.write(raw)
            put[name] = _sha(folder / name)
            why = None if put[name] == hashlib.sha256(raw).hexdigest() else f"{name} did not read back"
        except OSError as e:
            why = f"{name}: {type(e).__name__}"
        if why:
            break
    rec = _write_once(out, {"schema": INSTALL_SCHEMA, "folder": f"{PLUGIN}/User", "installed": put, "asked": len(files), "stopped": why,
                            "morgan_change": folder_change(before, folder_files(morgan_dir)), "time": _now()})
    _stop(f"THE INSTALL STOPPED after {len(put)} of {len(files)} files ({why}; that one may be there, not whole). Nothing was deleted or "
          "renamed, and nothing will be: ask first"
          if why else None)
    return rec


# --- the read ---------------------------------------------------------------------------------------------------------------------------

def pref_of(closer, letters_):
    """(Pure.) One card's preference for brd-tk-tame: 1, 0, or 0.5 for a tie; None when it is not answered."""
    if closer in (None, ""):
        return None
    if closer == "tie":
        return 0.5
    if closer not in letters_:
        raise SystemExit(f"an answer is {closer!r}: not A, B or a tie")
    return 1.0 if letters_[closer] == T.TAME else 0.0


def _ratings(order, songs, answers):
    """(Pure but for the interval.) Each entry's closeness ratings, and their gap (brd-tk-tame's less brd-tk-now's) where both are rated."""
    from learn import ladder_ear

    got = {T.TAME: [], T.NOW: []}
    gap = []
    for t in order:
        rated = {songs[t]["letters"][L]: v for L, v in (answers.get(t, {}).get("close") or {}).items() if v}
        if set(rated.values()) - set(T.CLOSE_VALUES):
            raise SystemExit("a closeness rating is not one of the page's")
        rated = {e: T.CLOSE_VALUES[v] for e, v in rated.items()}
        for e, v in rated.items():
            got[e].append(v)
        if len(rated) == 2:
            gap.append((t, rated[T.TAME] - rated[T.NOW]))
    iv = ladder_ear.mean_interval(gap) if gap else {}
    return {**{e: {"rated": len(v), "mean": sum(v) / len(v) if v else None} for e, v in got.items()},
            "gap": {"cards": len(gap), "mean": iv.get("mean"), "lo90": iv.get("lo"), "hi90": iv.get("hi")}}


def _enough(order, songs, answers, prefs):
    """(Pure.) How often the closer one is close enough to use, and by which one was closer."""
    said = {t: answers.get(t, {}).get("enough") or None for t in order}
    if set(said.values()) - {"yes", "no", None}:
        raise SystemExit("an 'enough' answer is neither yes nor no")
    by = {T.TAME: 1.0, T.NOW: 0.0, "tie": 0.5}
    return {"yes": sum(v == "yes" for v in said.values()), "no": sum(v == "no" for v in said.values()),
            "yes_when_closer": {e: sum(v == "yes" and prefs.get(t) == p for t, v in said.items()) for e, p in by.items()}}


def _di_said(order, answers):
    """(Pure.) What he said of the DIs, counted over the cards: it stands beside the read and decides nothing."""
    said = [answers.get(t, {}).get("di") or None for t in order]
    if set(said) - {v for v, _ in DI_SOUND[1]} - {None}:
        raise SystemExit("an answer about a DI is not one of the page's")
    return {v: said.count(v) for v, _ in DI_SOUND[1]}


def page_read(key, answers):
    """(Pure but for the interval.) The BRDTK cell from `closer` alone, and what stands beside it. key: the key record, its `order` the
    cards read (with the more cards, all of them); answers: {tag: PAGE_ANSWER's fields}."""
    from learn import board as B

    order, songs = key["order"], key["songs"]
    if set(answers) - set(order):
        raise SystemExit("an answer is for a song that is not on the page")
    prefs = {t: p for t in order for p in (pref_of(answers.get(t, {}).get("closer"), songs[t]["letters"]),) if p is not None}
    out = {"cards": len(order), "answered": len(prefs)}
    if len(order) < T.MIN_CARDS or len(prefs) < B.min_read(len(order)):    # thin or void: no share is worked out
        state = T.brdtk_state(len(order), len(prefs))
        return {**out, "share": None, "state": state, "code": T.code_of(state, T.BRDTK_TABLE), "beside": None, "prefs": prefs}
    same = sum(s["letters"] is None for s in songs.values())
    share = T.brdtk_share(sorted(prefs.items()), same)
    state = T.brdtk_state(len(order), len(prefs), share)
    clean, first = ([t for t in some(answers) if t in prefs] for some in (T.unticked, T.picked_first))
    return {**out, "share": share, "state": state, "code": T.code_of(state, T.BRDTK_TABLE), "prefs": prefs, "beside": {
        "unticked": T.brdtk_share([(t, prefs[t]) for t in clean]) if clean else None,
        "same_as_ties": {"same_sound_songs": same, "songs": len(prefs) + same, **share["all_songs"]},
        "ratings": _ratings(order, songs, answers), "enough": _enough(order, songs, answers, prefs),
        "ticked": {b: sum(bool(answers.get(t, {}).get(b)) for t in order) for b, _ in BOXES}, "di": _di_said(order, answers),
        "heard_before_pick": sum(bool(answers.get(t, {}).get(PAGE_SAVES[0])) for t in order),
        "picked_first": T.brdtk_share([(t, prefs[t]) for t in first]) if first else None}}


def answers_refusal(entry, sha, answered, asked, more=False):
    """(Pure.) Why the answers may not be read yet, or None. It says how many are there, so that too few are not sealed."""
    from learn import board as B

    name = T.KEY_READ_MORE if more else T.KEY_READ
    seal = (entry or {}).get(name)
    if not isinstance(seal, dict) or not seal.get("sha256"):
        few = "" if answered >= B.min_read(asked) else ": too few for a read (BRDTK-void), so ask for the sitting once more before sealing"
        return f"origin/main's ledger has no {name}. {answered} of {asked} cards are answered{few}"
    return None if seal["sha256"] == sha else f"the answers are not the ones {name} sealed"


def read(answers_path, data=None, more=False):
    """The read record, once. A void sitting (BRDTK-void) is returned and not written: it is no read."""
    T.require_page(data)
    entry, out = T.board_entry(), _file("read", data, more)
    _stop(f"{out.name} is written once: the page is read once" if out.exists() else None)
    if more:
        _more_open(data, entry, reading=True)
    doc, sha = _load(answers_path, "the exported answers")
    answers, parts = doc.get("answers"), []
    if not isinstance(answers, dict):
        raise SystemExit("the answers file has no 'answers'")
    for m, name in ((False, T.KEY_RELEASED), (True, T.KEY_RELEASED_MORE))[:1 + more]:
        key, key_sha, _, match_sha = _matched(data, m)
        seal = entry.get(name) or {}
        if (seal.get("key_sha256"), seal.get("match_sha256")) != (key_sha, match_sha):
            raise SystemExit(f"the key and the match are not the ones {name} sealed")
        parts.append((key, key_sha))
    key = {**parts[0][0], "order": [t for k, _ in parts for t in k["order"]]}
    _stop(answers_refusal(entry, sha, sum(bool(answers.get(t, {}).get("closer")) for t in key["order"]), len(key["order"]), more))
    score = _load(T.path_of("beside", data), "`beside`")[0]["pooled"]
    got = page_read(key, answers)
    if more:
        first = json.loads(T.path_of("read", data).read_text())["prefs"]
        if any(got["prefs"].get(t) != p for t, p in first.items()):
            raise SystemExit("an answer of the first cards changed after they were read: to the orchestrator")
    if got["beside"] is not None:
        got["beside"]["score"] = score
    rec = {"schema": T.SCHEMAS["read"][0], "read": T.READ, "key_sha256": parts[-1][1], "answers_sha256": sha, **got, "time": _now()}
    return rec if got["code"] == "BRDTK-void" else _write_once(out, rec, "read")


# --- the command line ---------------------------------------------------------------------------------------------------------------------

def _shard(text):
    k, n = text.split("/")
    return int(k), int(n)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_tk_page", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    alone = "Never start a separation while this runs: agree it with the ML session first."
    says = {"run": f"about {T.SONG_RENDERS} renders a song. {alone}", "match": f"{T.LETTER_RENDERS} renders a letter. {alone}"}
    for c in ("run", "morgan", "beside", "key", "files", "match", "cards", "seal", "install", "read"):
        p = sub.add_parser(c, help=says.get(c), description=says.get(c))
        p.add_argument("--data-dir", default=None)
        if c == "run":
            p.add_argument("--pass2", action="store_true")
            p.add_argument("--shard", type=_shard, default=(0, 1), metavar="K/N")
        elif c == "morgan":
            p.add_argument("--when", choices=("before", "after"), required=True)
        elif c != "beside":
            p.add_argument("--more", action="store_true")
        if c == "read":
            p.add_argument("--answers", required=True)
    a = ap.parse_args(argv)

    def log(line):
        print(line, flush=True)
    if a.cmd == "run":
        run(a.data_dir, a.shard, log=log, pass2=a.pass2)
    elif a.cmd == "morgan":
        rec = morgan(a.when, a.data_dir)
        log(f"{len(rec['files'])} files" + "".join(f"; {len(v)} {k}" for k, v in rec.get("differs", {}).items()))
    elif a.cmd == "beside":
        beside(a.data_dir)
        log("beside.json is written: for the hand-back only")
    elif a.cmd == "key":
        log(f"{write_key(a.data_dir, a.more)['cards']} cards")
    elif a.cmd == "files":
        log(f"{sum(map(len, stage_files(a.data_dir, a.more).values()))} files, each parsed back")
    elif a.cmd == "match":
        match(a.data_dir, log=log, more=a.more)
    elif a.cmd == "cards":
        n = len(cards(a.data_dir, a.more)["cards"])
        log(f"{n} cards in {_file('cards', a.data_dir, a.more).name}, {n * len(CLIPS)} clips in clips/, 0 renders")
    elif a.cmd == "seal":
        log(json.dumps(seal_doc(a.data_dir, a.more), indent=1))
    elif a.cmd == "install":
        rec = install(a.data_dir, more=a.more)
        log(f"{len(rec['installed'])} files installed; the Morgan X User folder is "
            + ("unchanged" if not any(rec["morgan_change"].values()) else "CHANGED during the install, not by it: install.json names what"))
    else:
        rec = read(a.answers, a.data_dir, a.more)
        share = {k: rec["share"][k] for k in ("share", "lo90", "hi90", "above", "below", "ties")} if rec["share"] else None
        log(json.dumps({"code": rec["code"], "cards": rec["cards"], "answered": rec["answered"], "share": share}))
        log(T.cell_of(rec["state"], T.BRDTK_TABLE)["then"])
        if rec["code"] != "BRDTK-void":
            name = T.KEY_READ_MORE_OUT if a.more else T.KEY_READ_OUT
            log(f"after the audit: {json.dumps({name: {'code': rec['code'], 'read_sha256': _sha(_file('read', a.data_dir, a.more))}})}")


if __name__ == "__main__":
    main()
