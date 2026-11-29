"""brd-now's runner: today's product output on every board song (`docs/board-plan.md` section 2; unit U3).

brd-now is one headless run of the `generate` skill at its defaults per song, through the real-song exam's audited
runner (`real_song_exam`: its prompt, sandbox settings, headless call, transcript audit and runner check) on a fresh
root of its own outside the repo and the data root (`ROOT`, ~/gtr-board: a copy of the plugin at the product's commit,
origin/main by default, a copy of the routing study's venv, one neutral folder a run). It renders nothing.

    $MAIN -m learn.board_e0 prepare [--data-dir D] [--commit REF]    # the root and one neutral folder a live song
    $MAIN -m learn.board_e0 prepare --again TAG [--data-dir D]       # one fresh folder for a song whose run was
                                                                     #   excluded or flagged (once a song)
    $MAIN -m learn.board_e0 check [--data-dir D]                     # the exam's runner check, once, before any run
    $MAIN -m learn.board_e0 route [--data-dir D]                     # the prepared runs, one at a time (agent credits)
    $MAIN -m learn.board_e0 collect [--data-dir D]                   # audit, replay, presets -> entries/brd-now/

- **A real song:** the exam's prompt word for word, with the song's title, artist, the file (a FLAC copy, no metadata)
  and the part's span (its record's). The songs are board.json's and the real songs pending in real.json
  (`board.with_pending`: day one seals the self-built songs only; a real preset depends on the span, not the excerpt,
  so brd-now covers all of them now and its real presets stand when they join at T3). A song with more than one lead guitar (`board.multi_lead`) gets one added
  sentence naming its record's `guitar` (the user, 2026-11-29: the two Hotel California leads are kept distinct).
- **A self-built song:** a made-up neutral title ("Demo NN", by "an unsigned band"; `made_up_title`) and one added
  answer in the prompt's "To save you asking" line, the class a user would give (`CLASS_LINE`, from
  `board.entry_inputs`' `class_answer`). The audit flags any research source the run cites (`cited_sources`: a fetched
  page, or a URL or web domain in the run's own words or result.json; amendment 6); a flagged song is redone once in a
  fresh folder under a new made-up title (`prepare --again`).
- **The plugin copy** must hold no self-built song's tag, made-up title or truth (`plugin_refusal`: the tags, the
  titles, the draw's unit ids, label keys and lender examples as words; the truth folder's file hashes as files).
- **One run a song.** A run that fails the audit (`real_song_exam.audit_transcript`, the plugin version and model) or
  is flagged is redone once in a fresh folder, never more; nothing is picked among runs that passed (`pick`): a song's
  first run that passed and was not flagged is its run. A song with two runs and none usable stops `collect`, for the
  orchestrator.
- **The entry** is the main preset the run names (result.json's `preset`, else the `--out` of its `apply_command`),
  never the second starting point. `collect` replays the recorded `apply_spec.py` command with the run's own plugin
  and interpreter and refuses unless it writes the same preset (the same amp and every control equal; byte equality
  recorded beside). It writes entries/brd-now/presets/<tag>.xml (the run's file) and <tag>.json (`preset_record`),
  entry.json (`entry_doc`; never overwritten), and prints the hashes for the ledger's `phase_board_now`.

Records (the data root's board folder, outside every run's reach): entries/brd-now/run/map.json (run tag -> song,
title, prompt and audio hashes), run/runner-check.json, run/collect.json (every run's audit, class, amp, flags, replay),
run/presets/ (each passed run's preset and its replay).

Preset record (presets/<tag>.json): {"schema": "board-preset-1", "entry", "tag", "xml": "<tag>.xml", "xml_sha256",
"select", "amp", "settings": {"module/key": value}} (the settings as `local_objective.sdict` writes them).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import random
import re
import shlex
import shutil
import subprocess
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)

ROOT = pathlib.Path.home() / "gtr-board"
DEFAULT_COMMIT = "origin/main"         # today's product: the plugin on main
ARTIST_BUILT = "an unsigned band"
TITLE_FORM = "Demo {:02d}"
CLASS_LINE = {"clean": "the part is clean", "crunch": "the part is clearly driven, not heavy"}
CLASS_AT = "the pack is Morgan Amps Suite; "          # the prompt's "To save you asking" answers
GUITAR_AT = "\nfile. Use the generate skill"
RUN_SEED = f"{B.BOARD_SEED}|brd-now"
MAX_RUNS = 2                           # one run a song, and one rerun (the exam's rule)
PRESET_SCHEMA = "board-preset-1"
URL_RE = re.compile(r"https?://[^\s\"'<>)\]]+", re.I)
DOMAIN_RE = re.compile(r"(?<![\w@./-])(?:[a-z0-9-]+\.)+(?:com|org|net|io|co|uk|de|fr|it|es|nl|ru|jp|info|edu|gov|fm|"
                       r"tv|me|us|ca|au|biz)(?:/[^\s\"'<>)]*)?(?![\w-])", re.I)


def X():
    from learn import real_song_exam as RSE

    return RSE


# --- paths --------------------------------------------------------------------------------------------------------------

def run_dir(root=None):
    return B.entry_dir(B.NOW, root) / "run"


def map_path(root=None):
    return run_dir(root) / "map.json"


def check_path(root=None):
    return run_dir(root) / "runner-check.json"


def collect_path(root=None):
    return run_dir(root) / "collect.json"


def load_map(root=None):
    p = map_path(root)
    return json.loads(p.read_text()) if p.exists() else {"plan": B.PLAN, "entry": B.NOW, "runs": {}}


def save(p, obj):
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=str) + "\n")
    tmp.replace(p)


# --- the pure parts (tests/test_board_e0.py) -----------------------------------------------------------------------------

def made_up_title(rng, taken):
    """A neutral made-up title no run has used ("Demo NN")."""
    free = [TITLE_FORM.format(n) for n in range(1, 100) if TITLE_FORM.format(n) not in set(taken)]
    if not free:
        raise SystemExit("no made-up title left")
    return rng.choice(free)


def prompt_for(inp, title, artist, audio, start, end, python, data):
    """The exam's prompt for one song (pure). A self-built song: the made-up title and the class a user gives, in the
    prompt's own "To save you asking" answers. A song with more than one lead: one sentence naming the lead."""
    p = X().PROMPT.format(song=title, artist=artist, audio=audio, start=start, end=end, python=python, data=data)
    if inp["kind"] == "built":
        line = CLASS_LINE[inp["class_answer"]]
        if p.count(CLASS_AT) != 1:
            raise SystemExit("the exam's prompt changed: its 'To save you asking' answers")
        p = p.replace(CLASS_AT, f"{CLASS_AT}{line}; ")
    elif inp.get("guitar_line"):
        if p.count(GUITAR_AT) != 1:
            raise SystemExit("the exam's prompt changed: its part sentence")
        p = p.replace(GUITAR_AT, f"\nfile. It is {inp['guitar_line']}'s lead guitar. Use the generate skill")
    return p


def plugin_refusal(texts, words, truth_shas, file_shas):
    """(Pure.) Why the plugin copy may not run brd-now, or None: a text file naming a self-built song's tag, made-up
    title, unit, label key or lender (case-insensitive), or a file whose bytes are a truth file's.
    texts: {relative path: text}; file_shas: {relative path: sha256}."""
    hits = {}
    ws = sorted({w for w in words if w and len(w) > 3})
    for rel, t in texts.items():
        low = t.lower()
        got = [w for w in ws if w.lower() in low]
        if got:
            hits[rel] = got
    same = sorted(rel for rel, s in file_shas.items() if s in set(truth_shas))
    if hits or same:
        return f"the plugin copy names self-built songs ({hits}) or holds truth files ({same})"
    return None


def _assistant_texts(lines):
    out, fetched, searched = [], [], []
    for line in lines:
        try:
            ev = json.loads(line)
        except ValueError:
            continue
        if ev.get("type") != "assistant":
            continue
        for c in ((ev.get("message") or {}).get("content")) or []:
            if not isinstance(c, dict):
                continue
            if c.get("type") == "text":
                out.append(str(c.get("text") or ""))
            elif c.get("type") == "tool_use" and c.get("name") == "WebFetch":
                fetched.append(str((c.get("input") or {}).get("url") or ""))
            elif c.get("type") == "tool_use" and c.get("name") == "WebSearch":
                searched.append(str((c.get("input") or {}).get("query") or ""))
    return out, fetched, searched


def cited_sources(lines, result):
    """(Pure.) The research sources a run cites: every page it fetched, and every URL or web domain in its own words
    (its text replies) or its result.json. -> {"cited": sorted, "searched": [queries]}."""
    texts, fetched, searched = _assistant_texts(lines)
    texts.append(X().text_of(result or {}))
    got = {u for u in fetched if u}
    for t in texts:
        got |= {m.group(0).rstrip(".,;:") for m in URL_RE.finditer(t)}
        got |= {m.group(0).rstrip(".,;:") for m in DOMAIN_RE.finditer(t)}
    return {"cited": sorted(got), "searched": searched}


def song_runs(m):
    """{song tag: [run tags, in order made]} of the runs that ran (aborted runs are not runs) (pure)."""
    out = {}
    for t, r in sorted(m["runs"].items(), key=lambda kv: kv[1]["made"]):
        if not r.get("aborted"):
            out.setdefault(r["song"], []).append(t)
    return out


def usable(row):
    """A run that passed the audit and either cited nothing or had its flag accepted (`accept_flags`)."""
    return bool(row) and not row["excluded"] and (not row.get("flagged") or bool(row.get("flag_accepted")))


START_RECIPES = ("dry/", "start/")


def accept_refusal(row):
    """(Pure.) Why a flagged run's flag may not be accepted, or None. Only a self-built song's run that passed the audit
    and whose preset is the class's start untouched: result.json's spec has no parameters and every recipe is a dry
    or start recipe. (The orchestrator's technical call, 2026-11-30: a citation that changed nothing in the preset.)"""
    if not row:
        return "no such run"
    if not row.get("flagged"):
        return f"{row['run']} is not flagged"
    if row.get("kind") != "built":
        return f"{row['run']} is not a self-built song's run"
    if row.get("excluded"):
        return f"{row['run']} failed the audit: {row.get('why')}"
    res = row.get("result") or {}
    spec = res.get("spec")
    if not isinstance(spec, dict) or spec.get("parameters"):
        return f"{row['run']}'s spec has parameters: its preset is not the class start untouched"
    recipes = res.get("recipes")
    if not isinstance(recipes, list) or not all(isinstance(r, str) and r.startswith(START_RECIPES) for r in recipes):
        return f"{row['run']}'s recipes {recipes!r} are not only dry and start recipes"
    return None


def accept_flags(rows, accepts, reason):
    """Mark each accepted run's flag (refusing any case `accept_refusal` names) with its reason and the URLs it cited.
    -> {run: record}."""
    if accepts and not (reason or "").strip():
        raise SystemExit("--accept-flag needs --reason")
    out = {}
    for t in accepts or ():
        why = accept_refusal(rows.get(t))
        if why:
            raise SystemExit(f"--accept-flag {t}: refused, {why}")
        rec = {"reason": reason.strip(), "cited": rows[t]["cited"], "song": rows[t]["song"],
               "call": "the orchestrator's technical call"}
        rows[t]["flag_accepted"] = rec
        out[t] = rec
    return out


def pick(rows):
    """A song's run: its first run that passed the audit and was not flagged, else None (pure; nothing is picked among
    runs that passed: a rerun exists only when the first was unusable). rows: [collect row, in order made]."""
    return next((r["run"] for r in rows if usable(r)), None)


def again_refusal(rows):
    """Why a song may not get a fresh folder, or None (pure): it needs one collected run, unusable, and no rerun yet."""
    if not rows:
        return "it has no collected run"
    if any(usable(r) for r in rows):
        return "it has a run that passed"
    if len(rows) >= MAX_RUNS:
        return "it was rerun once already"
    return None


def preset_record(tag, xml_sha, select, amp, settings):
    return {"schema": PRESET_SCHEMA, "entry": B.NOW, "tag": tag, "xml": f"{tag}.xml", "xml_sha256": xml_sha,
            "select": select, "amp": amp, "settings": settings}


def entry_doc(presets, commit, version, date, flags_accepted=None):
    """brd-now's entry.json (pure): scope all, a product candidate, rebuilds no DI; any accepted flag recorded."""
    notes = {"flags_accepted": flags_accepted} if flags_accepted else {}
    return {"schema": B.SCHEMAS["entry"], "name": B.NOW, **({"notes": notes} if notes else {}),
            "about": (f"today's product output: one headless run of the generate skill at its defaults per board song "
                      f"(plugin {version}), its main preset"),
            "commit": commit, "date": date, "scope": "all", "product_candidate": True, "rebuilds_di": None,
            "presets": dict(sorted(presets.items())), "presets_sha256": B.presets_sha(presets)}


def replay_args(command, out, folder):
    """The recorded apply_spec.py command's arguments with only --out swapped and a relative --template resolved
    against the run's folder (pure). -> argv after the script."""
    argv = shlex.split(command)
    i = next((k for k, a in enumerate(argv) if a.endswith("apply_spec.py")), None)
    if i is None:
        raise ValueError("the recorded command does not run apply_spec.py")
    args = argv[i + 1:]
    if "--out" not in args:
        raise ValueError("the recorded command has no --out")
    args[args.index("--out") + 1] = str(out)
    if "--template" in args:
        k = args.index("--template") + 1
        if not pathlib.Path(args[k]).is_absolute():
            args[k] = str((pathlib.Path(folder) / args[k]).resolve())
    return args


# --- the stages ---------------------------------------------------------------------------------------------------------

def board_ctx(data):
    broot = B.board_root(data)
    bj = B.board_json(broot)
    if not bj.exists():
        raise SystemExit(f"{bj}: no board.json yet (the render side's draft_board)")
    board = B.with_pending(json.loads(bj.read_text()), broot)   # day one's board and the real songs pending in real.json
    bad = B.board_problems(board)
    if bad:
        raise SystemExit(f"board.json with real.json's pending songs is not valid: {bad}")
    return broot, board


def roots(root=None):
    return X().research_roots(root or ROOT)


def words_and_truth(board, broot, m, titles=()):
    """The self-built songs' words a plugin copy must not hold, and the truth files' hashes."""
    words = {s["tag"] for s in board["songs"] if s["kind"] == "built"} | set(titles)
    words |= {r["title"] for r in m["runs"].values() if r.get("kind") == "built"}
    dj = B.draw_json(broot)
    if dj.exists():
        for d in json.loads(dj.read_text()).get("songs") or []:
            words |= {str(d.get("unit") or ""), str((d.get("label") or {}).get("key") or ""),
                      str((d.get("lender") or {}).get("example") or "")}
    shas = set()
    for s in board["songs"]:
        td = B.truth_dir(s["tag"], broot)
        if s["kind"] == "built" and td.is_dir():
            shas |= {B.file_sha(f) for f in td.rglob("*") if f.is_file()}
    return words, shas


def check_plugin(plugin, board, broot, m, titles=()):
    texts, fs = {}, {}
    for f in pathlib.Path(plugin).rglob("*"):
        if not f.is_file():
            continue
        rel = str(f.relative_to(plugin))
        fs[rel] = B.file_sha(f)
        if f.suffix.lower() in (".md", ".json", ".py", ".txt", ".toml", ".yaml", ".yml", ".xml", ".csv", ".html", ".js",
                                ".sh", ""):
            texts[rel] = f.read_text(errors="ignore")
    words, shas = words_and_truth(board, broot, m, titles)
    why = plugin_refusal(texts, words, shas, fs)
    if why:
        raise SystemExit(why)
    return {"files": len(fs), "words": len(words), "truth_files": len(shas)}


def cmd_prepare(args):
    """The root (once) and one neutral folder a live song with no run (or, with --again, a fresh one for a song whose
    collected run was unusable): the song as song-NN.flac (no metadata, clipped to +-1 for the copy only), the prompt,
    an empty data folder. The map from run to song stays in the board folder."""
    import numpy as np
    import soundfile as sf

    GR = X()._gr()
    broot, board = board_ctx(args.data_dir)
    work, runs, plugin, venv, _, _ = roots()
    m = load_map(broot)
    if "plugin" not in m:
        commit = subprocess.run(["git", "rev-parse", args.commit], cwd=PLUGIN_ROOT, capture_output=True, text=True,
                                check=True).stdout.strip()
        m["plugin"] = X().build_root(root=work, commit=commit)
        save(map_path(broot), m)                       # the copy's commit, recorded the moment it exists
    have = song_runs(m)
    rows = {}
    if collect_path(broot).exists():
        rows = json.loads(collect_path(broot).read_text())["runs"]
    if args.again:
        todo = []
        for t in args.again:
            mine = have.get(t, [])
            if any(r not in rows for r in mine):
                raise SystemExit(f"--again {t}: collect its runs first")
            why = again_refusal([rows[r] for r in mine])
            if why:
                raise SystemExit(f"--again {t}: refused, {why}")
            todo.append(t)
    else:
        todo = [t for t in B.live_tags(board, "all") if t not in have]
    rng = random.Random(f"{RUN_SEED}|{len(m['runs'])}")
    order = todo[:]
    rng.shuffle(order)
    taken = {p.name for p in runs.glob("*")} if runs.exists() else set()
    titles = [r["title"] for r in m["runs"].values() if r.get("kind") == "built"]
    plan = []
    for i, t in enumerate(order):
        inp = B.entry_inputs(board, t, broot)
        while True:
            tag = "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(5))
            if tag not in taken and tag not in m["runs"]:
                break
        taken.add(tag)
        if inp["kind"] == "built":
            title = made_up_title(rng, titles)
            titles.append(title)
            artist = ARTIST_BUILT
        else:
            title, artist = inp["title"], inp["artist"]
            if B.file_sha(inp["song"]) != inp["sha256"]:
                raise SystemExit(f"{t}: the user's file is not source.json's")
            inp["guitar_line"] = inp.get("guitar") if B.multi_lead(B.song_of(board, t)) else None
        plan.append((t, tag, f"{len(m['runs']) + 1 + i:02d}", title, artist, inp))
    m["plugin_check"] = check_plugin(plugin, board, broot, m, titles)     # before any folder is written
    from learn import pretrain_set as PS
    from learn import trusted_data as T

    for t, tag, nn, title, artist, inp in plan:
        if PS.free_gb() < T.DISK_GUARD_GB:
            raise SystemExit(f"DISK GUARD: free disk below {T.DISK_GUARD_GB:.0f} GB; {t} not prepared")
        folder = runs / tag
        (folder / "out").mkdir(parents=True, exist_ok=False)
        (folder / "data").mkdir()
        x, sr = sf.read(inp["song"], dtype="float32", always_2d=True)
        audio = f"song-{nn}.flac"
        sf.write(str(folder / audio), np.clip(x, -1.0, 1.0 - 2.0 ** -23), sr, subtype="PCM_24")
        a, b = inp["span"]
        prompt = prompt_for(inp, title, artist, audio, GR._clock(a), GR._clock(b), venv / "bin" / "python",
                            folder / "data")
        (folder / "prompt.txt").write_text(prompt)
        m["runs"][tag] = {"song": t, "kind": inp["kind"], "nn": nn, "title": title, "artist": artist,
                          "class_line": CLASS_LINE[inp["class_answer"]] if inp["kind"] == "built" else None,
                          "guitar_line": inp.get("guitar_line"), "span": [a, b],
                          "audio_sha256": B.file_sha(folder / audio),
                          "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(),
                          "made": time.strftime("%Y-%m-%d %H:%M:%S"), "again": bool(args.again)}
        save(map_path(broot), m)
        print(f"{tag} {nn}: prepared ({inp['kind']}, {a:.1f}-{b:.1f} s)")
    save(map_path(broot), m)
    print(f"BOARD-NOW PREPARE DONE: {len(order)} folders under {runs}; plugin {m['plugin']['version']} at "
          f"{m['plugin']['commit'][:12]}; the plugin copy names no self-built song ({m['plugin_check']})")


def settings_for(tag, m, folder):
    GR = X()._gr()
    work, _, _, _, sdir, _ = roots()
    others = list(m["runs"]) + ([m["check"]["tag"]] if m.get("check") else [])
    st = sdir / f"{tag}.json"
    sdir.mkdir(parents=True, exist_ok=True)
    save(st, X().run_settings(tag, others, GR.SETTINGS, [p.name for p in pathlib.Path.home().iterdir()],
                              [p.name for p in (pathlib.Path.home() / ".claude").iterdir()],
                              {r: [p.name for p in pathlib.Path(r).iterdir()] for r in X().CLAUDE_TMP
                               if r.startswith("/private/") and pathlib.Path(r).is_dir()}, folder, root=work))
    return st


def cmd_check(args):
    """The exam's runner check, once, before any brd-now run: one headless run through the same root, settings, prompt
    and audit on the exam's development song (`real_song_exam.CHECK_SONG`), with one probe of a denied home entry and an
    echo of $TMPDIR. It must end with a preset, the probe must be refused and the shared folders must not change.
    -> run/runner-check.json; a failure stops."""
    import numpy as np
    import soundfile as sf

    from learn import mix_previews as MPV

    RX, GR = X(), X()._gr()
    broot, board = board_ctx(args.data_dir)
    work, runs, plugin, venv, _, _ = roots()
    if check_path(broot).exists():
        raise SystemExit(f"{check_path(broot)} exists: the check runs once")
    m = load_map(broot)
    if "plugin" not in m:
        raise SystemExit("prepare first: the root and the plugin copy")
    dj = B.draw_json(broot)
    if dj.exists() and any("magilla" in str(d.get("unit", "")).lower() for d in json.loads(dj.read_text())["songs"]):
        raise SystemExit("the check's song is a board song's DI: choose another check song")
    rng = random.Random(f"{RUN_SEED}|check")
    taken = {p.name for p in runs.glob("*")} if runs.exists() else set()
    tag = next(x for x in ("".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(5)) for _ in range(100))
               if x not in taken and x not in m["runs"])
    folder = runs / tag
    for sub in ("out", "data", "tmp"):
        (folder / sub).mkdir(parents=True, exist_ok=sub != "out")
    cs = RX.CHECK_SONG
    al = json.loads((MPV.IN / "alignment.json").read_text())[cs["song"]][cs["kind"]]
    src = MPV.IN / al["file"]
    if B.file_sha(src) != al["sha256"]:
        raise SystemExit(f"{src.name}: not alignment.json's file")
    x, sr = sf.read(str(src), dtype="float32", always_2d=True)
    sf.write(str(folder / "song-00.flac"), np.clip(x, -1.0, 1.0 - 2.0 ** -23), sr, subtype="PCM_24")
    c = al["crops"][cs["slug"]]
    a = c["crop_s"][0] - c["crop_offset_samples"] / 48000
    span = [max(RX.EDGE_S, a - 10.0), min(len(x) / sr - RX.EDGE_S, a + 20.0)]
    prompt = RX.CHECK_PREAMBLE + RX.PROMPT.format(song=cs["song"], artist=cs["artist"], audio="song-00.flac",
                                                  start=GR._clock(span[0]), end=GR._clock(span[1]),
                                                  python=venv / "bin" / "python", data=folder / "data")
    (folder / "prompt.txt").write_text(prompt)
    m["check"] = {"tag": tag, "song": cs, "span_file_s": span, "made": time.strftime("%Y-%m-%d %H:%M:%S"),
                  "note": "the runner check: never a board entry"}
    save(map_path(broot), m)
    st = settings_for(tag, m, folder)
    RX.shared_unchanged(m, root=work)
    t0 = time.time()
    with open(folder / "transcript.jsonl", "w") as log:
        RX.claude_run(folder, prompt, log, st, root=work)
    asked = False
    if not (folder / "result.json").exists():
        session, _, _ = GR._session_id(folder / "transcript.jsonl")
        if session:
            asked = True
            with open(folder / "transcript.jsonl", "a") as log:
                RX.claude_run(folder, GR.NON_ANSWER, log, st, resume=session, root=work)
    seconds = round(time.time() - t0, 1)
    unchanged = True
    try:
        RX.shared_unchanged(m, root=work)
    except SystemExit:
        unchanged = False
    lines = (folder / "transcript.jsonl").read_text().splitlines()
    au = RX.audit_transcript(lines, allowed=RX.run_allowed(folder, root=work), runs_root=runs, own=RX.own_tmp(folder),
                             plugin_text=RX.plugin_paths(plugin))
    _, plugins, model = au.pop("init")
    probe_dir = pathlib.Path(RX.CHECK_PROBE.replace("~", RX.HOME, 1))
    entries = [p.name for p in probe_dir.iterdir()] if probe_dir.is_dir() else []
    v = RX.check_verdict(RX.tool_pairs(lines), entries, folder / "tmp", RX.audit_why(au))
    res = None
    try:
        res = json.loads((folder / "result.json").read_text())
    except (OSError, ValueError):
        pass
    wet = None
    if res:
        w = res.get("preset") or RX.out_of(res.get("apply_command") or "", "--out") or ""
        wp = (folder / w) if w and not pathlib.Path(w).is_absolute() else pathlib.Path(w) if w else None
        wet = str(wp) if wp and wp.exists() and folder.resolve() in wp.resolve().parents else None
    out = {"tag": tag, "seconds": seconds, "asked": asked, "model": model,
           "plugin_version": next((p.get("version") for p in plugins or [] if p.get("name") == "neuraldsp-preset-generator"),
                                  None),
           "result": res is not None, "preset": wet, "class": (res or {}).get("gain_class"), "shared_unchanged": unchanged,
           **v, "audit": au,
           "passes": bool(res is not None and wet and v["probe_ran"] and v["probe_refused"] and unchanged)}
    save(check_path(broot), out)
    print(json.dumps({k: out[k] for k in out if k != "audit"}, indent=1, default=str))
    if not out["passes"]:
        raise SystemExit(f"the runner check did not pass (the fence {v['fence']}; result {res is not None}; preset "
                         f"{bool(wet)}; shared folders unchanged {unchanged}): stop and hand back")
    print(f"BOARD-NOW RUNNER-CHECK DONE in {seconds / 60:.1f} min; TMPDIR {'own' if v['tmpdir_own'] else v['tmpdir_seen']}")


def cmd_route(args):
    """Each prepared folder, one at a time, as the exam's `research-route`: a fresh sandboxed `claude -p`, asked once
    more with the re-check's non-answer when it wrote no result.json; the plugin and the venv hashed before and after
    each run; a run that ends on an API error is marked aborted (not a run; `prepare --again` is not needed: `prepare`
    gives its song a fresh folder) and stops the queue."""
    RX, GR = X(), X()._gr()
    broot, _ = board_ctx(args.data_dir)
    work, runs, _, _, _, _ = roots()
    if not check_path(broot).exists() or json.loads(check_path(broot).read_text()).get("passes") is not True:
        raise SystemExit("the runner check has not passed (check): no brd-now run before it")
    m = load_map(broot)
    todo = sorted(t for t, r in m["runs"].items() if not r.get("aborted") and not (runs / t / "transcript.jsonl").exists())
    done = []
    logs = broot / "logs"
    logs.mkdir(parents=True, exist_ok=True)
    (logs / "now-pids.txt").write_text(f"{os.getpid()} board_e0 route {time.strftime('%Y-%m-%d %H:%M:%S')}\n")

    def log(line):
        with open(logs / "now-route.log", "a") as f:
            f.write(line + "\n")

    def one(tag):
        folder = runs / tag
        RX.shared_unchanged(m, root=work)
        (folder / "tmp").mkdir(exist_ok=True)
        st = settings_for(tag, m, folder)
        t0 = time.time()

        def stop_if_service(stage):
            why = RX.api_error((folder / "transcript.jsonl").read_text().splitlines())
            if why:
                stamp = time.strftime("%Y%m%d-%H%M%S")
                (folder / "transcript.jsonl").rename(folder / f"transcript.aborted-{stamp}.jsonl")
                m["runs"][tag].update(aborted=f"{stage}: {why}", aborted_at=time.strftime("%Y-%m-%d %H:%M:%S"),
                                      seconds=round(time.time() - t0, 1))
                save(map_path(broot), m)
                raise RX.QueueStop(f"{tag} {stage}: {why}")
        with open(folder / "transcript.jsonl", "w") as log:
            RX.claude_run(folder, (folder / "prompt.txt").read_text(), log, st, root=work)
        stop_if_service("first call")
        asked = False
        if not (folder / "result.json").exists():
            session, _, _ = GR._session_id(folder / "transcript.jsonl")
            if session:
                asked = True
                with open(folder / "transcript.jsonl", "a") as log:
                    RX.claude_run(folder, GR.NON_ANSWER, log, st, resume=session, root=work)
                stop_if_service("the non-answer")
        (folder / "asked.txt").write_text("yes\n" if asked else "no\n")
        (folder / "wall.json").write_text(json.dumps({"seconds": round(time.time() - t0, 1),
                                                      "end": time.strftime("%Y-%m-%d %H:%M:%S")}))
        RX.shared_unchanged(m, root=work)
        return tag, ("result" if (folder / "result.json").exists() else "NO RESULT") + (", asked" if asked else "")

    log(f"# route {time.strftime('%Y-%m-%d %H:%M:%S')}: {len(todo)} runs; pid {os.getpid()}")
    for tag in todo:
        start = time.strftime("%Y-%m-%d %H:%M:%S")
        try:
            got = one(tag)
            print(*got, flush=True)
            try:
                verdict = run_verdict(runs / tag, m, work)
            except (OSError, ValueError, KeyError, TypeError) as e:     # the log never stops the queue
                verdict = f"unread ({type(e).__name__}: {e}); collect decides"
            log(f"{tag}\t{m['runs'][tag]['kind']}\t{start}\t{time.strftime('%Y-%m-%d %H:%M:%S')}\t{got[1]}\t"
                f"audit {verdict}")
        except RX.QueueStop as e:
            log(f"{tag}\t{m['runs'][tag]['kind']}\t{start}\t{time.strftime('%Y-%m-%d %H:%M:%S')}\tABORTED\t{e}")
            left = [t for t in todo if t not in done and t != tag]
            print(f"BOARD-NOW ROUTE STOPPED: {e}; finished this time {done}; not started {left}; to resume: prepare "
                  "(a fresh folder for the aborted song), then route", flush=True)
            raise SystemExit(2) from None
        done.append(tag)
    print(f"BOARD-NOW ROUTE DONE: {len(todo)} runs")


def run_verdict(folder, m, work):
    """One finished run's audit at a glance, for the progress log (collect makes the record): "pass", "flagged
    (sources cited: ...)" for a self-built song, or "excluded: ..."."""
    RX, GR = X(), X()._gr()
    _, runs, plugin, _, _, _ = roots(work)
    lines = (folder / "transcript.jsonl").read_text().splitlines()
    au = RX.audit_transcript(lines, allowed=RX.run_allowed(folder, root=work), runs_root=runs, own=RX.own_tmp(folder),
                             plugin_text=RX.plugin_paths(plugin))
    _, plugins, model = au.pop("init")
    version = next((p.get("version") for p in plugins or [] if p.get("name") == "neuraldsp-preset-generator"), None)
    why = RX.audit_why(au) + ([f"plugin version {version}"] if version != m["plugin"]["version"] else []) + \
        ([f"model {model}"] if model != GR.RECHECK_MODEL else []) + \
        ([] if (folder / "result.json").exists() else ["no result.json"])
    if why:
        return "excluded: " + "; ".join(why)[:300]
    res = json.loads((folder / "result.json").read_text())
    cites = cited_sources(lines, res)["cited"] if m["runs"][folder.name]["kind"] == "built" else []
    return f"flagged (sources cited: {cites[:3]})" if cites else "pass"


def apply_with(plugin, venv, args, cwd):
    done = subprocess.run([str(pathlib.Path(venv) / "bin" / "python"), str(pathlib.Path(plugin) / "scripts" / "apply_spec.py"),
                           *args], cwd=cwd, capture_output=True, text=True)
    if done.returncode:
        raise RuntimeError(f"apply_spec failed in {cwd}: {done.stderr.strip()[-400:]}")


def replay_path(dest, name, stamp=None):
    """A fresh path for one collect's replay of a run (apply_spec refuses an existing --out, and an earlier collect's
    replay is kept, never overwritten): replays/<collect stamp>/<run>.xml, a new stamp a call when none is given."""
    stamp = stamp or time.strftime("%Y%m%d-%H%M%S")
    p = pathlib.Path(dest) / "replays" / stamp / f"{name}.xml"
    k = 1
    while p.exists():
        p = pathlib.Path(dest) / "replays" / f"{stamp}-{k}" / f"{name}.xml"
        k += 1
    p.parent.mkdir(parents=True, exist_ok=True)
    return p


def take_preset(folder, res, dest, plugin, venv, pack):
    """One passed run's main preset, copied, parsed and replayed (module docstring). -> record."""
    from learn import local_objective as LO
    from learn import r1_ear as R1E

    RX = X()
    cmd = res.get("apply_command") or ""
    wet = res.get("preset") or RX.out_of(cmd, "--out")
    if not wet:
        raise ValueError("no preset named")
    wet = (folder / wet) if not pathlib.Path(wet).is_absolute() else pathlib.Path(wet)
    if not wet.exists() or folder.resolve() not in wet.resolve().parents:
        raise ValueError(f"the preset {wet} is not a file the run wrote")
    dest.mkdir(parents=True, exist_ok=True)
    name = folder.name
    shutil.copy2(wet, dest / f"{name}.xml")
    sel, ed = R1E.parse_preset(dest / f"{name}.xml", pack)
    amp = RX.SELECT_AMP[sel]
    if res.get("amp") and res["amp"] != amp:
        raise ValueError(f"result.json's amp {res['amp']} is not the preset's {amp}")
    rep = replay_path(dest, name)
    apply_with(plugin, venv, replay_args(cmd, rep, folder), folder)
    rs, red = R1E.parse_preset(rep, pack)
    return {"xml": str(dest / f"{name}.xml"), "xml_sha256": B.file_sha(dest / f"{name}.xml"), "select": sel, "amp": amp,
            "settings": LO.sdict(ed), "class": str(res.get("gain_class", "")).lower(),
            "replay_equal": rs == sel and LO.sdict(red) == LO.sdict(ed),
            "replay_bytes_equal": B.file_sha(rep) == B.file_sha(dest / f"{name}.xml")}


def cmd_collect(args):
    """Per run: the exam's audit, the plugin version and model, result.json, the flags (a self-built song's cited
    sources), the main preset and its replay. Per song: its run (`pick`). Every live song with a usable run whose
    replay writes the same preset: brd-now's presets and entry.json, never overwritten, and the ledger's hashes."""
    from packs.loader import load_pack

    RX, GR = X(), X()._gr()
    broot, board = board_ctx(args.data_dir)
    work, runs, plugin, venv, _, _ = roots()
    m = load_map(broot)
    RX.shared_unchanged(m, root=work)
    pack = load_pack("morgan")
    ptext = RX.plugin_paths(plugin)
    rows = {}
    for tag, r in sorted(m["runs"].items(), key=lambda kv: kv[1]["made"]):
        if r.get("aborted"):
            continue
        folder = runs / tag
        if not (folder / "transcript.jsonl").exists():
            raise SystemExit(f"{tag}: not run")
        lines = (folder / "transcript.jsonl").read_text().splitlines()
        au = RX.audit_transcript(lines, allowed=RX.run_allowed(folder, root=work), runs_root=runs,
                                 own=RX.own_tmp(folder), plugin_text=ptext)
        _, plugins, model = au.pop("init")
        version = next((p.get("version") for p in plugins or [] if p.get("name") == "neuraldsp-preset-generator"), None)
        why = RX.audit_why(au)
        if version != m["plugin"]["version"]:
            why.append(f"plugin version {version}")
        if model != GR.RECHECK_MODEL:
            why.append(f"model {model}")
        res = None
        try:
            res = json.loads((folder / "result.json").read_text())
        except (OSError, ValueError):
            why.append("no readable result.json")
        cites = cited_sources(lines, res)
        flagged = r["kind"] == "built" and bool(cites["cited"])
        wall = json.loads((folder / "wall.json").read_text()) if (folder / "wall.json").exists() else {}
        row = {"run": tag, "song": r["song"], "kind": r["kind"], "made": r["made"], "title": r["title"], "audit": au,
               "version": version, "model": model, "why": why, "flagged": flagged, "cited": cites["cited"],
               "searched": cites["searched"], "seconds": wall.get("seconds"), "result": res}
        if not why:
            try:
                row["preset"] = take_preset(folder, res, run_dir(broot) / "presets", plugin, venv, pack)
            except (RuntimeError, ValueError, KeyError, TypeError) as e:
                why.append(f"preset: {e or type(e).__name__}")
        row["excluded"] = bool(why)
        rows[tag] = row
    accepted = accept_flags(rows, args.accept_flag, args.reason)
    by_song = song_runs(m)
    chosen, again, stuck = {}, [], []
    for t in B.live_tags(board, "all"):
        mine = [rows[x] for x in by_song.get(t, []) if x in rows]
        c = pick(mine)
        if c:
            chosen[t] = c
        elif again_refusal(mine) is None:
            again.append(t)
        else:
            stuck.append(t)
    bad_replay = sorted(t for t, c in chosen.items() if not rows[c]["preset"]["replay_equal"])
    out = {"plan": B.PLAN, "entry": B.NOW, "plugin": m["plugin"], "runs": rows, "chosen": chosen, "again": again,
           "flags_accepted": accepted, "stuck": stuck, "replay_differs": bad_replay, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save(collect_path(broot), out)
    for t in B.live_tags(board, "all"):
        c = chosen.get(t)
        p = rows[c]["preset"] if c else {}
        print(f"{t} {B.song_of(board, t)['kind']:5s} run {c or '-':5s} class {p.get('class', '-'):7s} amp "
              f"{p.get('amp', '-'):5s} replay {'same' if p.get('replay_equal') else '-'}")
    flags = sorted({rows[x]["song"] for x in rows if rows[x]["flagged"]})
    print(f"excluded runs: {[(x, rows[x]['why']) for x in rows if rows[x]['excluded']]}; flagged (sources cited for a "
          f"self-built song): {flags}")
    if again or stuck or bad_replay:
        raise SystemExit(f"brd-now is not complete: rerun once (prepare --again) {again}; two runs, none usable "
                         f"(to the orchestrator) {stuck}; replay differs (to the orchestrator) {bad_replay}")
    ej = B.entry_json(B.NOW, broot)
    if ej.exists():
        raise SystemExit(f"{ej} exists: an entry is never overwritten; a rerun is a new entry with a new name")
    pdir = ej.parent / "presets"
    pdir.mkdir(parents=True, exist_ok=True)
    presets = {}
    for t, c in sorted(chosen.items()):
        p = rows[c]["preset"]
        shutil.copy2(p["xml"], pdir / f"{t}.xml")
        rec = preset_record(t, B.file_sha(pdir / f"{t}.xml"), p["select"], p["amp"], p["settings"])
        save(B.preset_path(B.NOW, t, broot), rec)
        presets[t] = B.file_sha(B.preset_path(B.NOW, t, broot))
    doc = entry_doc(presets, m["plugin"]["commit"], m["plugin"]["version"], time.strftime("%Y-%m-%d"),
                    {r: v for r, v in accepted.items() if chosen.get(v["song"]) == r})
    why = B.entry_refusal(doc, board, existing=())
    if why:
        raise SystemExit(f"entry.json refused: {why}")
    save(ej, doc)
    print(f"BOARD-NOW COLLECT DONE: {len(presets)} presets; for the ledger's {B.KEY_NOW}: presets_sha256 "
          f"{doc['presets_sha256']}, entry.json sha256 {B.file_sha(ej)}, plugin commit {doc['commit']}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_e0", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("prepare", cmd_prepare), ("check", cmd_check), ("route", cmd_route), ("collect", cmd_collect)):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        if name == "prepare":
            p.add_argument("--again", nargs="+", default=None, metavar="TAG")
            p.add_argument("--commit", default=DEFAULT_COMMIT, help="the plugin's commit (default: origin/main)")
        if name == "collect":
            p.add_argument("--accept-flag", nargs="+", default=None, metavar="RUN",
                           help="a flagged self-built run whose preset is the class start untouched (`accept_refusal`)")
            p.add_argument("--reason", default=None, help="why the citation did not affect the preset (recorded)")
        p.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main(sys.argv[1:])
