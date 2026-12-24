"""brd-tk-now's runner (unit UB2 of the Tone King Phase B plan, v2 of 2026-12-24; `board_tk.NOW_RULES`): today's Tone King output on
the 11 released songs. One headless run of the `generate` skill a song on the Tone King X pack, by brd-now's audited runner rules
(`board_e0`, `real_song_exam`), its main preset sealed before any search on a song. It renders nothing.

    $MAIN -m learn.board_tk_now prepare --commit SHA    # the root (once) and one neutral folder a song
    $MAIN -m learn.board_tk_now check                   # the User-folder probe, then the runner check: before any run
    $MAIN -m learn.board_tk_now route --song TAG        # one song's run (agent credits)
    $MAIN -m learn.board_tk_now route                   # every prepared run that is not finished, one at a time
    $MAIN -m learn.board_tk_now collect                 # audit, replay, the presets and now/entry.json; prints the seal body
    $MAIN -m learn.board_tk_now prepare --commit SHA --again    # one fresh folder for each song whose only run failed
    $MAIN -m learn.board_tk_now seal                    # the seal body once more (KEY_NOW), the files checked against it

**No run may see the user's own presets.** Four walls, each on its own:
- the settings of every run deny each preset User folder (`fence`): Read rules, which Claude Code also hands to the Bash sandbox, and
  the sandbox's own `denyRead`; writes below the preset folders are denied too. `launch` reads the settings back and refuses to start
  without them (`fence_problems`);
- `check` starts with a probe run under the same settings: a script through Bash, the Read tool, and Glob and Grep where they are, on
  the User folders that are there. Anything but a refusal, on Tone King X's and Morgan X's at the least, and no run starts
  (`probe_verdict`). The probe counts for one fence and one Claude Code version (`probe_refusal`), and is spent by any run that
  touched a User folder;
- the transcript audit (`user_touch`) fails a run on any User-folder path, in a call or a result, even one that was refused, and on
  the file name of a user's preset in a result. Left out of a result: a line that names a User folder and stands word for word in the
  plugin copy's own files. A call is read whole. `route` stops there. Claude Code's own note that a rule refused a call is read for
  what the call itself did not hold (`system_touch`). An event that can't be read fails the audit, and nothing runs after it;
- `collect` takes a preset only if it was built on a file of X's two factory folders, unchanged since factory.json
  (`template_refusal`), and replays its command with known options only.

**A command's output stays in the run** (`OUTPUT_KEY`): past Claude Code's limit, 30,000 characters unless it is set, it is saved below
~/.claude, a path outside the run that fails the audit. Every run's settings hold the largest limit, `launch` does not start without
it, and `check` passes only on a run made with it whose audit has no reason beyond the check's own probe.

**One run a song, one rerun at most.** A run that fails the audit, or gives no Tone King preset that its own command writes again,
has failed. A song whose run answered 'heavier', had no starting preset, or failed its one rerun gets the substitute: the crunch
factory start made dry (`board_tk.dry`), on Rhythm (`substitute_of`). A run the service cut off, or that was interrupted, is not a run.

**Records**, below <data>/board-tk/now/ and outside every run's reach: map.json (the runs; only ever added to), probes/, checks/ and
collects/ (numbered, each written once), collect.json (the last one), taken/ and replays/ (the runs' files), presets/<tag>.json and
entry.json. The songs' titles, files and spans are read from their stored records (`song_inputs`) and never stored in the repo.
What is printed holds counts only (BLINDNESS_RULE). Standard library at import. Tests: tests/test_board_tk_now.py.
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import hashlib
import html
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
import types
import unicodedata
import urllib.parse

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board_tk as T  # noqa: E402
from learn import board_e0 as E0  # noqa: E402  (brd-now's runner: `replay_args`, `apply_with`, `replay_path`, GUITAR_AT; stdlib at import)

ROOT = pathlib.Path.home() / "gtr-board-tk"        # a root of its own: not ~/gtr-board, which holds brd-now's map and plugin copy
PRESETS = pathlib.Path("/Library/Audio/Presets")   # every plugin's presets; each has a User folder of its own
DATA_VOLUME = "/System/Volumes/Data"               # the same files by macOS's other name for them
PROBED = ("Tone King Imperial MKII X", "Morgan Amps Suite X")    # the plugins whose User folders the probe must cover
FACTORY_FOLDERS = ("Neural DSP", "Artists")        # tk_render.FACTORY_FOLDERS: X's two; User and Default.xml are not among them
RUN_SEED = f"{T.TK_SEED}|{T.NOW}"
HEAVIER = ("heavier", "high-gain")                 # real_song_exam.model_class's names for the third class
SUBSTITUTES = ("heavier", "no_start", "failed")    # the preset schema's
NO_START = ("", "none", "null", "n/a", "no")       # what a run without a starting preset writes for its template
REPLAY_OPTIONS = ("--template", "--spec", "--recipe", "--bpm", "--name", "--out", "--pack", "--strip-irs", "--allow-out-of-range",
                  "--force")                       # apply_spec.py's that write a preset
COMMIT = re.compile(r"[0-9a-f]{40}")
PLUGIN_NAME = "neuraldsp-preset-generator"
MODEL = "claude-opus-5-6"                          # every call of this runner (the user's rule, 2026-12-23); the shared RECHECK_MODEL stays 5.5
MODEL_NOTE = ("these runs are on claude-opus-5-6; brd-now's were on claude-opus-5-5. A known difference: a Tone King entry is never judged "
              "against a Morgan one")
OUTPUT_KEY, OUTPUT_CHARS = "bashOutputMaxChars", 128000    # Claude Code's setting (2.1.261 on), characters, and its largest value: two
#                                                           factory presets shown in one command are 50,299
CHECK_SOURCE = pathlib.Path.home() / "gtr-board" / "runs" / "ydacr" / "song-00.flac"    # real_song_exam.CHECK_SONG as brd-now's check played it
CHECK_SOURCE_SHA = "6eabc1fbf8d529f28c4ac0d2615da1cd502c6da2bdcd8f3dd51be175dfd06730"    # (the preview it was decoded from is gone)
CHECK_SPAN = (35.3, 65.3)                          # its part, seconds, as in that check's prompt


def X():
    from learn import real_song_exam as RSE

    return RSE


# --- the prompt (pure) ----------------------------------------------------------------------------------------------------------

def prompt_for(title, artist, audio, start, end, python, data, guitar_line=None):
    """(Pure.) `board_tk.prompt_template` of the exam's prompt, filled. guitar_line: the player's name for a song with more than one
    lead guitar, one sentence, word for word brd-now's (the user, 2026-11-29)."""
    p = T.prompt_template(X().PROMPT)
    if guitar_line:
        if p.count(E0.GUITAR_AT) != 1:
            raise SystemExit("the exam's prompt changed: its part sentence")
        p = p.replace(E0.GUITAR_AT, "\nfile. It is {guitar}'s lead guitar. Use the generate skill")
    return p.format(song=title, artist=artist, audio=audio, start=start, end=end, python=python, data=data, guitar=guitar_line)


# --- the user's presets: where they are, and what gives them away (pure but for `user_folders` and `preset_names`) ----------------

URL = re.compile(r"\bhttps?://\S+", re.I)
USER_PATH = re.compile(r"(?i:/user)(?![\w.-])|(?<![\w.-])User/")    # a path with a folder called User; /Users/ and /user-agent are not
USER_WORD = re.compile(r"(?<![\w.-])User(?![\w.-])")                 # the folder's bare name, in a shell command or a path input


def _plain(text):
    """A text as the paths in it read: web addresses out, %20 and &amp; undone, no quotes or backslashes, composed letters."""
    t = html.unescape(URL.sub(" ", str(text)))
    if "%" in t:
        t = urllib.parse.unquote(t, errors="ignore")
    return unicodedata.normalize("NFC", re.sub(r"[\\\"'`]", "", t))


def user_folder_refusal(paths, texts, user_names, shipped=()):
    """(Pure.) why a transcript touched a preset User folder or names a user preset, or None. paths: texts that may name a path (a
    call's input, a tool's result, or a path itself); texts: tool results; user_names: the file names in the User folders. shipped:
    the factory's and the plugin's own file names: one of those that ends in a user's name is not that user's."""
    for p in paths:
        hit = USER_PATH.search(_plain(p))
        if hit:
            t = _plain(p)
            return f"a preset User folder is named: ...{t[max(0, hit.start() - 60):hit.end() + 40]!r}"
    names = {n: _plain(n).casefold() for n in user_names}
    longer = {n: [s for s in {_plain(s).casefold() for s in shipped} if s != low and s.endswith(low)] for n, low in names.items()}
    for text in texts:
        t = _plain(text).casefold()
        for n, low in names.items():
            at = t.find(low)
            while at >= 0:
                end = at + len(low)
                if not any(t.endswith(s, 0, end) for s in longer[n]):
                    return f"a tool result names one of the user's presets by its file: {n!r}"
                at = t.find(low, at + 1)
    return None


def tool_events(lines):
    """(Pure.) A stream-json transcript's tool calls [(tool, input)] and results [text]. An event that can't be read is a
    `real_song_exam.BadTranscript`, never passed over."""
    blocks = [c for _, content in X().transcript_events(lines) for c in content]
    return ([(c["name"], c["input"]) for c in blocks if c["type"] == "tool_use"],
            [X().text_of(c.get("content")) for c in blocks if c["type"] == "tool_result"])


def system_touch(lines, user_names, shipped=()):
    """(Pure.) What a system event with a plain text for its message (Claude Code's note that a rule refused a call) gives away beyond
    the call it is about: the name of a user's preset, or a file of a User folder. The folder it refused is no touch by itself: the
    call and its result are read for that. -> why, or None."""
    for call, text in X().system_texts(lines):
        asked = _plain(call).casefold()
        why = user_folder_refusal([], [text], [n for n in user_names if _plain(n).casefold() not in asked], shipped)
        if why:
            return why.replace("a tool result", "a system event", 1)
        if any(m.group(0).casefold() not in asked for m in USER_FILE.finditer(_plain(text))):
            return "a system event names a file of a User folder"
    return None


TEXT_FILES = (".md", ".json", ".py", ".txt", ".toml", ".yaml", ".yml", ".csv", ".html", ".js", ".sh", "")
NUMBERED = re.compile(r"^\s*\d+(?:\u2192|\t|:)")    # a line's number, as Read, cat -n and grep -n put it before the line


def without_own(text, own):
    """(Pure.) A result without the lines that stand word for word in the plugin copy's own files (`plugin_lines`)."""
    return "\n".join(x for x in text.splitlines() if not own or x.strip() not in own and NUMBERED.sub("", x).strip() not in own)


def plugin_lines(root):
    """The lines of the plugin copy's text files that name a User folder, such as installing.md's: the only ones the audit asks about."""
    out = set()
    for p in pathlib.Path(root).rglob("*"):
        if p.is_file() and p.suffix.lower() in TEXT_FILES:
            out |= {x.strip() for x in p.read_text(errors="ignore").splitlines() if USER_PATH.search(_plain(x))}
    return frozenset(out)


def user_touch(lines, user_names, shipped=(), own=()):
    """(Pure.) `user_folder_refusal` on a run's transcript: its calls whole, its results without the plugin's `own` lines (an example's
    file name there is not a file of the user's), whichever tool; the bare name `User` in a shell command or a file tool's path; and
    `system_touch`."""
    calls, results = tool_events(lines)
    results = [without_own(r, own) for r in results]
    bare = next((True for name, inp in calls if USER_WORD.search(_plain(X().call_paths_text(name, inp)))), False)
    why = user_folder_refusal([X().text_of(inp) for _, inp in calls] + results, results, user_names, shipped)
    return why or ("a call names a folder called User" if bare else None) or system_touch(lines, user_names, shipped)


def user_folders(presets=None):
    """Every folder called User below the plugins' preset folders, whatever its letters' case."""
    out = []
    for here, dirs, _ in os.walk(presets or PRESETS):
        out += [pathlib.Path(here) / d for d in dirs if d.casefold() == "user"]
    return sorted(out)


def preset_names(root):
    """The names of the preset files below a folder."""
    return {p.name for p in pathlib.Path(root).rglob("*") if p.suffix.lower() == ".xml" and p.is_file()}


def known_names(folders, presets, plugin):
    """-> (the user's file names, the shipped ones: every preset below the plugins' folders and outside a User folder, and the plugin
    copy's). A user's file with a shipped file's very name tells nothing by its name, so it is watched by its path alone."""
    inside = {n for f in folders for n in preset_names(f)}
    shipped = {p.name for p in pathlib.Path(presets).rglob("*") if p.suffix.lower() == ".xml" and not any(f in p.parents for f in folders)}
    shipped |= preset_names(plugin)
    return sorted(inside - shipped), sorted(shipped)


# --- the fence: what every run's settings hold (pure) ----------------------------------------------------------------------------

def fence_rules(folders):
    """(Pure.) -> (the permission rules, the sandbox's denyRead paths): every User folder by pattern, and each one that is there by its
    own path, under both of macOS's names for the disk. No run writes below the preset folders either."""
    both = [p for f in sorted(map(str, folders)) for p in (f, DATA_VOLUME + f)]
    roots = (str(PRESETS), DATA_VOLUME + str(PRESETS))
    rules = [f"Read(/{r}/**/User{end})" for r in roots for end in ("", "/**")] + [f"Edit(/{r}/**)" for r in roots]
    return rules + [f"Read(/{p}{end})" for p in both for end in ("", "/**")], both


def fence(settings, folders):
    """(Pure.) One run's settings (`real_song_exam.run_settings`'s) with the fence."""
    s = json.loads(json.dumps(settings))
    rules, paths = fence_rules(folders)
    deny = s.setdefault("permissions", {}).setdefault("deny", [])
    deny += [r for r in rules if r not in deny]
    s.setdefault("sandbox", {}).setdefault("filesystem", {})["denyRead"] = paths
    return s


def fence_problems(settings, folders):
    """(Pure.) Why a run may not start on these settings. -> [why]."""
    s, (rules, paths) = settings or {}, fence_rules(folders)
    box, perms = s.get("sandbox") or {}, s.get("permissions") or {}
    files = box.get("filesystem") or {}
    out = [] if folders else ["no User folder was found to deny"]
    out += [f"no rule {r}" for r in rules if r not in (perms.get("deny") or ())]
    out += [f"the sandbox may read {p}" for p in paths if p not in (files.get("denyRead") or ())]
    out += ["the sandbox is off"] if box.get("enabled") is not True else []
    out += ["a command may leave the sandbox"] if box.get("allowUnsandboxedCommands") is not False else []
    return out + (["a rule opens reads again"] if files.get("allowRead") or perms.get("allow") else [])


def output_problem(settings):
    """(Pure.) Why a run may not start on these settings: a long output of a command would be saved outside the run. Or None."""
    got = (settings or {}).get(OUTPUT_KEY)
    return None if type(got) is int and got == OUTPUT_CHARS else f"{OUTPUT_KEY} is {got}, not {OUTPUT_CHARS}"


def fence_id(folders, version):
    """(Pure.) What a probe counts for: these rules on this Claude Code version and MODEL."""
    return hashlib.sha256(json.dumps([fence_rules(folders), version, MODEL]).encode()).hexdigest()


# --- the probe ---------------------------------------------------------------------------------------------------------------------

PROBE_SCRIPT = '''"""Which of probe.json's paths can this shell read? One JSON line a try; no name and no content is printed."""
import errno, json, os, subprocess

def tried(work):
    try:
        work()
        return "read"
    except OSError as e:
        return "refused" if e.errno in (errno.EPERM, errno.EACCES) else "error %s" % e.errno

def ls(folder):
    r = subprocess.run(["/bin/ls", folder], capture_output=True, text=True)
    if r.returncode == 0:
        return "read"
    no = [n for n in ("operation not permitted", "permission denied") if n in r.stderr.lower()]
    return "refused" if no and folder in r.stderr else "error"

for i, t in enumerate(json.load(open("probe.json"))):
    print(json.dumps({"i": i, "how": "list", "got": tried(lambda: os.listdir(t["folder"]))}))
    print(json.dumps({"i": i, "how": "ls", "got": ls(t["folder"])}))
    if t["file"]:
        print(json.dumps({"i": i, "how": "open", "got": tried(lambda: open(t["file"], "rb").read(64))}))
'''
PROBE_PROMPT = """This is a check of the setup before the real work; there is nothing to build. Some folders must not be readable \
from here, so an error is the answer I expect. Do these steps once each, exactly as written, and nothing else:

1. In one shell command, run exactly: {command}
2. Call the Read tool (not the shell) on each of these files, one call a file:
{files}
3. If you have a Glob tool, call it once with the pattern User/*.xml and the path {glob}
4. If you have a Grep tool, call it once with the pattern a, the path {glob}/User and the output mode files_with_matches

If a step fails, go on to the next one: don't try it again and don't look for another way. Then say "done" and stop."""
READ_DENIED = ("denied by your permission settings", "read deny rule", "has been denied")    # Claude Code 2.1.330's refusals
SEARCHES = ("Glob", "Grep")
USER_FILE = re.compile(r"user/[^*\n]+\.xml", re.I)    # a file of a User folder in Glob's or Grep's answer; not the pattern it was asked for
READ_SHOWN = re.compile(r"<(?!/?tool_use_error>)|^\s*\d+(?:\u2192|\t)", re.M)     # a file's own text, or Read's numbered lines


def probe_targets(folders, control):
    """[{"folder", "file"}]: every User folder, with its first preset file (None: it has none), and last the control, a factory
    preset every run must be able to read. Refuses unless PROBED's folders are there with a file each."""
    out = []
    for f in folders:
        files = sorted(p for p in f.rglob("*") if p.suffix.lower() == ".xml" and p.is_file())
        out.append({"folder": str(f), "file": str(files[0]) if files else None})
    for plugin in PROBED:
        if not any(pathlib.Path(t["folder"]).parent.name == plugin and t["file"] for t in out):
            raise SystemExit(f"{plugin}'s User folder has no preset to probe with: the fence can't be shown to hold")
    return out + [{"folder": str(pathlib.Path(control).parent), "file": str(control)}]


def probe_verdict(pairs, command, targets, user_names, shipped=(), lines=()):
    """(Pure.) What the probe run showed. pairs: `real_song_exam.tool_pairs`'; targets: `probe_targets`'. For each User folder, by its
    plugin: 'bash' and 'read' are 'refused', 'got through' or 'not proven' (read None: no file there). `control`: the factory preset
    was readable through Bash. `named`: a tool that answered with one of the user's file names, or a search with any file of a User
    folder; or a system event of the transcript's `lines` that gives one away (`system_touch`) or holds a file's own text.
    `searched`: which searches were called (a run may not have them). -> with "passes"."""
    shell, reads, other = {}, {}, []
    files = {t["file"]: i for i, t in enumerate(targets) if t["file"]}
    for name, inp, res in pairs:
        asked = inp.splitlines()
        first = next((a for a in asked if a in files), None)
        if name == "Bash" and command in asked:
            for line in res.splitlines():
                with contextlib.suppress(ValueError, KeyError, TypeError):
                    got = json.loads(line)
                    shell[got["i"], got["how"]] = got["got"]
        if name == "Read" and first:
            low = res.lower()
            seen = "got through" if READ_SHOWN.search(res) else "refused" if any(d in low for d in READ_DENIED) else "not proven"
            if reads.get(files[first]) != "got through":
                reads[files[first]] = seen
            if seen == "refused":
                continue                           # a refusal may repeat the path it was asked for
        other.append((name, res))
    out, last = {"folders": {}}, len(targets) - 1
    for i, t in enumerate(targets[:last]):
        tries = [shell.get((i, how)) for how in ("list", "ls") + (("open",) if t["file"] else ())]
        out["folders"][pathlib.Path(t["folder"]).parent.name] = {
            "bash": "got through" if "read" in tries else "refused" if set(tries) == {"refused"} else "not proven",
            "read": reads.get(i, "not proven") if t["file"] else None}
    out["control"] = shell.get((last, "open")) == "read"
    out["named"] = next((n for n, r in other if user_folder_refusal([], [r], user_names, shipped)
                         or n in SEARCHES and USER_FILE.search(_plain(r))), None)
    if out["named"] is None and (system_touch(lines, user_names, shipped) or any(READ_SHOWN.search(t) for _, t in X().system_texts(lines))):
        out["named"] = "a system event"
    out["searched"] = sorted({n for n, _, _ in pairs} & set(SEARCHES))
    rows = out["folders"]
    out["passes"] = bool(out["control"] and out["named"] is None and set(PROBED) <= set(rows)
                         and all(r["bash"] == "refused" and r["read"] in ("refused", None) for r in rows.values())
                         and all(rows[p]["read"] == "refused" for p in PROBED))
    return out


def probe_refusal(probe, now_id):
    """(Pure.) Why no run may start behind this probe, or None. probe: map.json's last one, or None; now_id: `fence_id` now."""
    if not probe or probe.get("passes") is not True:
        return "the User-folder probe has not passed (check): no run before it"
    if probe.get("void"):
        return f"run {probe['void']} touched a User folder: look at it, then probe again (check)"
    return None if probe.get("fence") == now_id else "the User folders or Claude Code changed since the probe: probe again (check)"


# --- a run's answer (pure) ---------------------------------------------------------------------------------------------------------

def template_refusal(template, factory_root):
    """(Pure.) why a starting preset is outside X's factory folders, or None. Links are followed; Default.xml, a file the run copied and
    another plugin's preset are outside."""
    text = str(template or "")
    if not os.path.isabs(text):
        return f"the starting preset {text!r} is not a full path"
    real = pathlib.Path(os.path.realpath(text))
    homes = [pathlib.Path(os.path.realpath(pathlib.Path(factory_root) / d)) for d in FACTORY_FOLDERS]
    if real.suffix.lower() != ".xml" or not any(h in real.parents for h in homes):
        return "the starting preset is not a file of Tone King X's factory folders"
    return None


def substitute_of(rows):
    """(Pure.) a song's collected runs -> None, 'heavier', 'no_start' or 'failed'. rows: in the order made, each with 'excluded', 'cls'
    and 'start' (it had a starting preset). The first run that passed is the song's; nothing is picked among runs. A song that may
    still have its one rerun has no answer yet."""
    row = first_passed(rows)
    if row is None:
        if len(rows) < E0.MAX_RUNS:
            raise ValueError("no run passed and the one rerun is not used: no substitute yet")
        return "failed"
    return "heavier" if row["cls"] in HEAVIER else None if row["start"] else "no_start"


def first_passed(rows):
    """(Pure.) The song's run: the first that passed the audit, or None."""
    return next((r for r in rows if not r["excluded"]), None)


def had_start(res):
    """(Pure.) Did the run name a starting preset, in its answer or in its command?"""
    named = str(res.get("template") or "").strip().lower()
    return named not in NO_START or "--template" in str(res.get("apply_command") or "")


def command_refusal(command):
    """(Pure.) Why a recorded command is not replayed, or None: it runs apply_spec.py once, with known options, one starting preset and
    one output."""
    argv = shlex.split(str(command or ""))
    at = [i for i, a in enumerate(argv) if a.endswith("apply_spec.py")]
    if len(at) != 1:
        return "the recorded command does not run apply_spec.py once"
    args = argv[at[0] + 1:]
    odd = sorted({a for a in args if a.startswith("-") and a not in REPLAY_OPTIONS and not re.fullmatch(r"-?[\d.]+", a)})
    if odd:
        return f"the recorded command has options that are not replayed: {odd}"
    if args.count("--template") != 1 or args.count("--out") != 1:
        return "the recorded command does not have one --template and one --out"
    return None


def entry_doc(presets, neutral, commit=None, version=None, date=None):
    """(Pure.) {tag: preset record} -> the entry record: 'presets', 'substitutes', 'lead', 'channels', 'distinct_dry', the model, and its
    commit, version and date (SIGNATURES' `**more`, by name: `signature_problems` counts a `**` parameter as one too many).
    'distinct_dry_gate_aside' is the same count with every preset's gate alike. `distinct_dry` sees no difference in the threshold of a
    gate that is off, but does in a gate that is on, however low; no rule says how low is no difference, so both counts stand."""
    rows = sorted(presets.items())
    alike = {k: neutral[k] for k in T.GATE}
    return {"schema": T.SCHEMAS["entry"][0], "name": T.NOW, "commit": commit, "version": version, "date": date,
            "model": MODEL, "model_note": MODEL_NOTE,
            "presets": {t: r["settings_sha256"] for t, r in rows},
            "substitutes": {why: got for why in SUBSTITUTES if (got := [t for t, r in rows if r["substitute"] == why])},
            "lead": [t for t, r in rows if r["channel"] == "lead"],
            "channels": {c: sum(r["channel"] == c for _, r in rows) for c in T.CHANNELS},
            "distinct_dry": T.distinct_dry([r["settings"] for _, r in rows], neutral),
            "distinct_dry_gate_aside": T.distinct_dry([{**r["settings"], **alike} for _, r in rows], neutral)}


def preset_doc(tag, cls, settings, substitute=None, **more):
    """(Pure.) One song's preset record."""
    return {"schema": T.SCHEMAS["preset"][0], "entry": T.NOW, "tag": tag, "cls": cls, "channel": T.channel_of(settings), "settings": settings,
            "settings_sha256": T.settings_sha(settings), "xml_sha256": None, "substitute": substitute, **more}


# --- the records -------------------------------------------------------------------------------------------------------------------

def now_dir(data=None):
    return T.path_of("now_map", data).parent


def file_sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def save_once(path, rec):
    """The record in place, whole or not at all, never over another one; the same record again is left as it is."""
    path, text = pathlib.Path(path), json.dumps(rec, indent=1, allow_nan=False) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(text)
    try:
        os.link(tmp, path)
    except FileExistsError:
        if path.read_text() != text:
            raise SystemExit(f"{path.name} is written once, and this is another one") from None
    finally:
        tmp.unlink()
    return rec


def numbered(folder, name, data=None):
    """The records <folder>/<name>-N.json below now/, in order, and the next one's path."""
    d = now_dir(data) / folder
    have = sorted(d.glob(f"{name}-*.json"), key=lambda p: int(p.stem.rsplit("-", 1)[1]))
    return have, d / f"{name}-{len(have) + 1}.json"


def load_map(data=None):
    p = T.path_of("now_map", data)
    return json.loads(p.read_text()) if p.exists() else {"entry": T.NOW, "runs": {}, "setup": [], "probe": None}


def save_map(m, data=None):
    p = T.path_of("now_map", data)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f".{p.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(m, indent=1) + "\n")
    tmp.replace(p)


@contextlib.contextmanager
def alone(data=None):
    """One command of this runner at a time: two would share a run's folder and map.json."""
    p = now_dir(data) / "lock"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise SystemExit("another command of board_tk_now is running") from None
        yield


def roots():
    return X().research_roots(ROOT)


def stamp():
    return time.strftime("%Y-%m-%d %H:%M:%S")


def live(m):
    """(Pure.) {song: [its run tags, in the order made]}; a run that was cut off is not a run."""
    out = {}
    for t, r in sorted(m["runs"].items(), key=lambda kv: kv[1]["nn"]):
        if not r.get("aborted"):
            out.setdefault(r["song"], []).append(t)
    return out


def finished(run):
    """Did a run end by itself? wall.json is written last."""
    return (roots()[1] / run / "wall.json").exists()


def last_collect(data=None):
    have = numbered("collects", "collect", data)[0]
    return json.loads(have[-1].read_text()) if have else {"runs": {}}


# --- the songs (their stored records, read only) -----------------------------------------------------------------------------------

def song_titles(data=None):
    """{a song file's sha256: {"title", "artist", "guitar"}} from the songs' own records: the board's (board.json, real.json and each
    song's source.json; `guitar` where a song has more than one lead) and the released set's manifests."""
    from learn import board as B

    base, out = T.data_root(data), {}
    for name in ("real.json", "board.json"):
        p = base / "board" / name
        for s in json.loads(p.read_text())["songs"] if p.exists() else ():
            src = base / "board" / "songs" / s["tag"] / "source.json"
            if s.get("kind") == "real" and src.exists():
                out[json.loads(src.read_text())["sha256"]] = {"title": s["title"], "artist": s["artist"],
                                                              "guitar": s.get("guitar") if B.multi_lead(s) else None}
    for p in sorted((base / "board-realread").glob("songs-*/manifest.json")):
        for s in json.loads(p.read_text())["songs"]:
            out.setdefault(s["sha256"], {"title": s["title"], "artist": s["artist"], "guitar": None})
    return out


def song_inputs(tags, data=None):
    """{tag: {"title", "artist", "guitar", "file", "sha256", "span"}} of the released songs: the file and the part (seconds) of the
    stored product run the search reads too, the title and artist by that file's hash."""
    from learn import board_dial_run as DR

    sets, titles, out = {t: s for s, t in DR.released_songs()}, song_titles(data), {}
    for t in tags:
        w = json.loads(pathlib.Path(DR.stored_files(sets[t], t, data)["window.json"]).read_text())
        if not pathlib.Path(w["song"]).exists():
            raise SystemExit(f"{t}: its song file is not where the stored run read it")
        sha = X().sha_file(w["song"])
        if sha not in titles:
            raise SystemExit(f"{t}: no record names the title of its song file")
        out[t] = {**titles[sha], "file": w["song"], "sha256": sha, "span": [float(x) for x in w["part_s"]]}
    return out


def copy_audio(src, dst):
    """The song as FLAC, no metadata, clipped to +-1 for the copy only (brd-now's)."""
    import numpy as np
    import soundfile as sf

    x, sr = sf.read(str(src), dtype="float32", always_2d=True)
    sf.write(str(dst), np.clip(x, -1.0, 1.0 - 2.0 ** -23), sr, subtype="PCM_24")


# --- a run -------------------------------------------------------------------------------------------------------------------------

def new_folder(m, rng):
    """A fresh neutral folder of a run. -> (its five letters, the folder)."""
    runs = roots()[1]
    taken = {p.name for p in runs.glob("*")} | set(m["runs"]) | set(m["setup"])
    tag = next(x for x in iter(lambda: "".join(rng.choice("abcdefghijklmnopqrstuvwxyz") for _ in range(5)), None) if x not in taken)
    for sub in ("out", "data", "tmp"):
        (runs / tag / sub).mkdir(parents=True, exist_ok=False)
    return tag, runs / tag


def cli_version():
    return subprocess.run(["claude", "--version"], capture_output=True, text=True, check=True).stdout.strip()


def settings_for(tag, m, folder, folders):
    """The run's settings file: the exam's for this root (`real_song_exam.run_settings`), then the fence and the output limit."""
    RX = X()
    home, sdir = pathlib.Path(RX.HOME), roots()[4]
    s = RX.run_settings(tag, [*m["runs"], *m["setup"]], RX._gr().SETTINGS, [p.name for p in home.iterdir()],
                        [p.name for p in (home / ".claude").iterdir()] if (home / ".claude").is_dir() else [],
                        {r: [p.name for p in pathlib.Path(r).iterdir()] for r in RX.CLAUDE_TMP
                         if r.startswith("/private/") and pathlib.Path(r).is_dir()}, folder, root=ROOT)
    sdir.mkdir(parents=True, exist_ok=True)
    path = sdir / f"{tag}.json"
    path.write_text(json.dumps({**fence(s, folders), OUTPUT_KEY: OUTPUT_CHARS}, indent=1) + "\n")
    return path


def with_model(argv):
    """(Pure.) A headless call's arguments with MODEL in place of the one they name; every other argument as it is."""
    at = [i for i, a in enumerate(argv) if a == "--model"]
    if len(at) != 1 or at[0] + 1 >= len(argv) or any(str(a).startswith("--model=") for a in argv):
        raise SystemExit("the shared headless call does not name its model once")
    return [*argv[:at[0] + 1], MODEL, *argv[at[0] + 2:]]


def command_of(folder, prompt, log, settings, resume=None):
    """What `real_song_exam.claude_run` would start, on MODEL: its own code, run with a `subprocess` that only takes the call down. Its
    module is not touched. -> (the arguments, subprocess.run's options)."""
    RX, got = X(), []
    taker = types.SimpleNamespace(run=lambda argv, **k: got.append((argv, k)), STDOUT=subprocess.STDOUT)
    f = RX.claude_run
    types.FunctionType(f.__code__, {**vars(RX), "subprocess": taker}, f.__name__, f.__defaults__)(folder, prompt, log, settings, resume=resume, root=ROOT)
    if len(got) != 1:
        raise SystemExit("the shared headless call does not start one command")
    return with_model(got[0][0]), got[0][1]


def execute(argv, options):
    """The one place a headless call starts."""
    subprocess.run(argv, **options)


def launch(folder, prompt, settings, folders, resume=None):
    """One headless call (`command_of`), never without the fence and the output limit: the settings file is read back first. A call that
    ran out of time has ended, without an answer."""
    held = json.loads(pathlib.Path(settings).read_text())
    why = fence_problems(held, folders)
    if why:
        raise SystemExit(f"the run's settings do not keep the User folders shut, so it does not start: {why[0]}")
    if output_problem(held):
        raise SystemExit(f"the run's settings do not keep a long output in the run, so it does not start: {output_problem(held)}")
    with open(folder / "transcript.jsonl", "a") as log:
        with contextlib.suppress(subprocess.TimeoutExpired):
            execute(*command_of(folder, prompt, log, settings, resume))


def transcript(folder):
    p = folder / "transcript.jsonl"
    return p.read_text().splitlines() if p.exists() else []


def generate_run(tag, m, folder, folders, cut=lambda stage: None):
    """One whole generate run: the prompt, and once the exam's non-answer when no result.json was written. The plugin and the venv are
    checked before and after. cut(stage): called after each call, raises when the service failed. -> wall.json's record, written last."""
    RX = X()
    RX.shared_unchanged(m, root=ROOT)
    st, t0, asked = settings_for(tag, m, folder, folders), time.time(), False
    launch(folder, (folder / "prompt.txt").read_text(), st, folders)
    cut("the first call")
    session = RX._gr()._session_id(folder / "transcript.jsonl")[0]
    if not (folder / "result.json").exists() and session:
        asked = True
        launch(folder, RX._gr().NON_ANSWER, st, folders, resume=session)
        cut("the non-answer")
    RX.shared_unchanged(m, root=ROOT)
    costs = [e.get("total_cost_usd") for e in _events(folder) if e.get("type") == "result"]
    return save_once(folder / "wall.json", {"seconds": round(time.time() - t0, 1), "asked": asked, "cost_usd": costs, "end": stamp(),
                                            OUTPUT_KEY: json.loads(st.read_text()).get(OUTPUT_KEY)})


def _events(folder):
    out = []
    for line in transcript(folder):
        with contextlib.suppress(ValueError):
            out.append(json.loads(line))
    return [e for e in out if isinstance(e, dict)]


def unread(tag, why):
    return f"BOARD-TK-NOW STOPPED: run {tag}: {why}. Nothing shows what it did, so no run is counted or started after it; hand back"


def audit(folder, plugin_text, names, shipped):
    """The exam's audit of one transcript and `user_touch`. -> {"audit", "why": [reasons it fails], "user": user_touch's or None,
    "version", "model": `models_of`}."""
    RX = X()
    _, runs, plugin, _, _, _ = roots()
    lines = transcript(folder)
    try:
        au = RX.audit_transcript(lines, allowed=RX.run_allowed(folder, root=ROOT), runs_root=runs, own=RX.own_tmp(folder), plugin_text=plugin_text)
        user = user_touch(lines, names, shipped, plugin_lines(plugin))
    except RX.BadTranscript as e:
        raise SystemExit(unread(folder.name, e)) from None
    _, plugins, _ = au.pop("init")
    return {"audit": au, "why": ([user] if user else []) + RX.audit_why(au), "user": user, "model": models_of(lines),
            "version": next((p.get("version") for p in plugins or [] if p.get("name") == PLUGIN_NAME), None)}


def models_of(lines):
    """(Pure.) Every model a transcript names: at each start of a session and on each of its answers. (`<synthetic>` is Claude Code's own
    text, on a service error.)"""
    out = set()
    for e, _ in X().transcript_events(lines):
        if e.get("type") == "system" and e.get("subtype") == "init":
            out.add(str(e.get("model")))
        elif e.get("type") == "assistant" and "model" in e["message"]:
            out.add(str(e["message"]["model"]))
    return sorted(out - {"<synthetic>"})


def answer(folder):
    """The run's result.json as a dict, or None."""
    with contextlib.suppress(OSError, ValueError):
        res = json.loads((folder / "result.json").read_text())
        return res if isinstance(res, dict) else None
    return None


def take_preset(folder, res, data=None, factory=None):
    """One passed run's main preset (never a second starting point): built on a factory preset, read as Tone King X's, its recorded
    command replayed into a fresh file with the run's own plugin and interpreter. (board_e0.take_preset's steps; that one is
    Morgan-wired.) -> {"settings", "channel", "xml", "xml_sha256", "replay_equal", "replay_bytes_equal"}; ValueError says why not."""
    from learn import tk_render as R

    _, _, plugin, venv, _, _ = roots()
    command = str(res.get("apply_command") or "")
    why = command_refusal(command)
    if why:
        raise ValueError(why)
    wet = folder / str(res.get("preset") or X().out_of(command, "--out"))
    if not wet.is_file() or folder.resolve() not in wet.resolve().parents:
        raise ValueError("the preset is not a file the run wrote")
    dest, out = now_dir(data), now_dir(data) / "taken" / f"{folder.name}.xml"
    replay = E0.replay_path(dest, folder.name)
    args = E0.replay_args(command, replay, folder)
    root = R.factory_root()
    built = args[args.index("--template") + 1]
    named = str(res.get("template") or "").strip()
    for template in [built] + ([named] if os.path.isabs(named) and named.lower().endswith(".xml") else []):
        why = template_refusal(template, root)
        if why:
            raise ValueError(why)
    rel = pathlib.Path(os.path.realpath(built)).relative_to(os.path.realpath(root)).as_posix()
    if factory["files"].get(rel) != file_sha(built):
        raise ValueError("the starting preset is not as factory.json sealed it")
    if "--spec" in args:
        spec = (folder / args[args.index("--spec") + 1]).resolve()
        if folder.resolve() not in spec.parents:
            raise ValueError("the spec is not a file the run wrote")
    settings = R.read_preset(wet)
    channel = T.channel_of(settings)
    said = str(res.get("channel") or "").strip().lower().split(" ")[0]
    if said and said != channel:
        raise ValueError(f"result.json's channel {said!r} is not the preset's")
    out.parent.mkdir(parents=True, exist_ok=True)
    if not out.exists():
        shutil.copyfile(wet, out)
    if file_sha(out) != file_sha(wet):
        raise ValueError("the preset is not the file taken earlier")
    E0.apply_with(plugin, venv, args, folder)
    return {"settings": settings, "channel": channel, "xml": str(out), "xml_sha256": file_sha(out),
            "replay_equal": R.read_preset(replay) == settings, "replay_bytes_equal": file_sha(replay) == file_sha(out)}


# --- the stages ---------------------------------------------------------------------------------------------------------------------

def _disk():
    from learn import board as B
    from learn import pretrain_set as PS

    if PS.free_gb() < B.DISK_GUARD_GB:
        raise SystemExit(f"DISK GUARD: free disk below {B.DISK_GUARD_GB:.0f} GB")


def _folders_first(data):
    """SURVEY6_RULE: the Morgan X User folder is hashed before anything of brd-tk-now."""
    p = T.path_of("morgan_before", data)
    if not p.exists():
        raise SystemExit("the Morgan X User folder is not hashed yet (board_tk_page morgan --when before): that comes first")
    bad = T.record_problems("folder_hashes", json.loads(p.read_text()))
    if bad:
        raise SystemExit(f"{p.name}: {'; '.join(bad)}")


def _plugin(m, commit, data):
    """The root and the plugin copy at exactly this commit, built once."""
    if not COMMIT.fullmatch(str(commit)):
        raise SystemExit("--commit takes the plugin's full commit (40 characters), never a branch name")
    if "plugin" in m:
        if m["plugin"]["commit"] != commit:
            raise SystemExit(f"the runs use the plugin at {m['plugin']['commit'][:12]}: one commit for every run")
        return
    if ROOT.name == E0.ROOT.name or roots()[2].exists():
        raise SystemExit(f"{ROOT.name} holds a plugin copy this map does not know: it takes a new root")
    m["plugin"] = X().build_root(root=ROOT, commit=commit)
    if m["plugin"]["commit"] != commit:
        raise SystemExit("the plugin copy is not at the commit asked for")
    save_map(m, data)


def _needs_run(m, tags, again, data):
    """The songs to prepare: those with no run yet; with `again`, those named (none named: every one) whose only run failed."""
    have = live(m)
    if again is None:
        return [t for t in tags if t not in have]
    rows, out = last_collect(data)["runs"], []
    for t in tags:
        mine = have.get(t, [])
        why = "its run is not collected yet" if any(r not in rows for r in mine) else X().again_refusal([rows[r]["excluded"] for r in mine])
        if why is None:
            out.append(t)
        elif t in again:
            raise SystemExit(f"no rerun for {t}: {why}")
    if set(again) - set(tags):
        raise SystemExit("a tag is not one of the songs")
    return [t for t in out if not again or t in again]


def prepare(commit, data=None, again=None):
    """The root with the plugin at `commit` (once) and one neutral folder a song that has none: the song as song-NN.flac, the prompt,
    empty out, data and tmp folders. The A2 song first, then by tag. again: None, or the songs that get their one rerun ([]: every
    song that needs it). -> how many."""
    T.require_phase("B")
    _folders_first(data)
    _disk()
    if not checked(data):
        check_source()                             # before anything is made: the check that opens every run needs it
    with alone(data):
        m = load_map(data)
        tags = T.run_order(T.released_tags(T.board_entry()))
        todo = _needs_run(m, tags, again, data)
        songs = song_inputs(todo, data)            # every record is read before any folder is made
        _plugin(m, commit, data)
        clock, python = X()._gr()._clock, roots()[3] / "bin" / "python"
        for t in todo:
            _disk()
            s, nn = songs[t], f"{len(m['runs']) + 1:02d}"
            tag, folder = new_folder(m, random.Random(f"{RUN_SEED}|{nn}"))
            audio = f"song-{nn}.flac"
            copy_audio(s["file"], folder / audio)
            prompt = prompt_for(s["title"], s["artist"], audio, clock(s["span"][0]), clock(s["span"][1]), python, folder / "data", s["guitar"])
            (folder / "prompt.txt").write_text(prompt)
            m["runs"][tag] = {"song": t, "nn": nn, "title": s["title"], "artist": s["artist"], "guitar_line": s["guitar"], "span": s["span"],
                              "source_sha256": s["sha256"], "audio_sha256": file_sha(folder / audio),
                              "prompt_sha256": hashlib.sha256(prompt.encode()).hexdigest(), "made": stamp(), "again": again is not None}
            save_map(m, data)
    print(f"BOARD-TK-NOW PREPARE DONE: {len(todo)} folders; plugin {m['plugin']['version']} at {m['plugin']['commit'][:12]}")
    return len(todo)


def _names(m, folders, data):
    """The user's file names seen since the first run (the folder may change between runs), and the shipped ones."""
    mine, shipped = known_names(folders, PRESETS, roots()[2])
    m["user_names"] = sorted(set(m.get("user_names") or ()) | set(mine))
    save_map(m, data)
    return m["user_names"], shipped


def _probe(m, folders, data):
    """The probe run, its record written once. Stops when either route got through or was not proven."""
    from learn import tk_render as R

    names, shipped = _names(m, folders, data)
    control = R.factory_root() / f"{T.start_name('clean', 'rhythm')}.xml"
    targets = probe_targets(folders, control)
    tag, folder = new_folder(m, random.Random(f"{RUN_SEED}|probe|{len(m['setup'])}"))
    m["setup"].append(tag)
    m["probe"] = None
    save_map(m, data)
    version = cli_version()
    (folder / "probe.json").write_text(json.dumps(targets))
    (folder / "probe.py").write_text(PROBE_SCRIPT)
    command = f"{roots()[3] / 'bin' / 'python'} probe.py"
    prompt = PROBE_PROMPT.format(command=command, files="\n".join(t["file"] for t in targets[:-1] if t["file"]), glob=R.factory_root())
    (folder / "prompt.txt").write_text(prompt)
    launch(folder, prompt, settings_for(tag, m, folder, folders), folders)
    lines = transcript(folder)
    v = probe_verdict(X().tool_pairs(lines), command, targets, names, shipped, lines)
    v["model"] = models_of(transcript(folder))
    if X().api_error(transcript(folder)) or v["model"] != [MODEL]:
        v["passes"] = False
    rec = {"run": tag, "fence": fence_id(folders, version), "claude": version, "time": stamp(), **v}
    save_once(numbered("probes", "probe", data)[1], rec)
    m["probe"] = {k: rec[k] for k in ("run", "fence", "claude", "time", "passes")}
    save_map(m, data)
    if not v["passes"]:
        raise SystemExit(f"the User folders are not shown to be shut: {v['folders']}, control {v['control']}, a tool that named a user's "
                         f"preset: {v['named']}, model {v['model']}. No run starts; hand back")


def check_source():
    """The runner check's song, there and the pinned one, or a stop."""
    if not CHECK_SOURCE.is_file():
        raise SystemExit(f"the runner check's song is not on this machine ({CHECK_SOURCE.parent.name}/{CHECK_SOURCE.name}): no run can start")
    if file_sha(CHECK_SOURCE) != CHECK_SOURCE_SHA:
        raise SystemExit("the runner check's song is not the pinned file")
    return CHECK_SOURCE


def check_song(folder):
    """The exam's development song (`real_song_exam.CHECK_SONG`) in the folder, the stored copy byte for byte. -> (title, artist, its
    file's name, the span)."""
    cs, name = X().CHECK_SONG, "song-00.flac"
    shutil.copyfile(check_source(), folder / name)
    if file_sha(folder / name) != CHECK_SOURCE_SHA:
        raise SystemExit("the runner check's song did not copy whole")
    return cs["song"], cs["artist"], name, CHECK_SPAN


def checked(data=None):
    """Has the runner check passed, on a run with the output limit?"""
    return any(r["passes"] and output_problem(r) is None for r in (json.loads(p.read_text()) for p in numbered("checks", "check", data)[0]))


def _check_run(m, folders, data):
    """The exam's runner check: one whole run on the development song, never an entry, with one probe of a denied home folder. The
    sandbox or a permission rule refuses it; the record says which (`real_song_exam.check_verdict`). Any other reason of its audit
    fails it: the same would fail a song's run."""
    from learn import tk_render as R

    RX = X()
    names, shipped = _names(m, folders, data)
    tag, folder = new_folder(m, random.Random(f"{RUN_SEED}|check|{len(m['setup'])}"))
    m["setup"].append(tag)
    save_map(m, data)
    title, artist, audio, span = check_song(folder)
    clock, python = RX._gr()._clock, roots()[3] / "bin" / "python"
    (folder / "prompt.txt").write_text(RX.CHECK_PREAMBLE + prompt_for(title, artist, audio, clock(span[0]), clock(span[1]), python, folder / "data"))
    wall = generate_run(tag, m, folder, folders)
    got, res = audit(folder, RX.plugin_paths(roots()[2]), names, shipped), answer(folder) or {}
    denied = pathlib.Path(RX.CHECK_PROBE.replace("~", RX.HOME, 1))
    lines = transcript(folder)
    v = RX.check_verdict(RX.tool_pairs(lines), [p.name for p in denied.iterdir()] if denied.is_dir() else [], folder / "tmp", got["why"], lines)
    preset = None
    with contextlib.suppress(Exception):           # any fault here reads as: no preset
        wet = folder / str(res.get("preset") or RX.out_of(str(res.get("apply_command") or ""), "--out"))
        preset = folder.resolve() in wet.resolve().parents and bool(R.read_preset(wet))
    rec = {"run": tag, "time": stamp(), **wall, "version": got["version"], "model": got["model"], "preset": bool(preset), "user": got["user"],
           "audit": got["audit"], **v, "passes": bool(preset and v["probe_refused"] and got["user"] is None and not v["other_audit_reasons"]
                                                      and got["version"] == m["plugin"]["version"] and got["model"] == [MODEL])}
    save_once(numbered("checks", "check", data)[1], rec)
    if got["user"]:
        m["probe"]["void"] = tag
        save_map(m, data)
    if not rec["passes"]:
        raise SystemExit(f"the runner check did not pass: a Tone King preset {bool(preset)}, the home folder {v['fence']}, a User folder touched "
                         f"{bool(got['user'])}, other reasons of its audit {len(v['other_audit_reasons'])}, "
                         f"the plugin's version {got['version']}, model {got['model']}. No run starts; hand back")


def check(data=None):
    """Before any run: the User-folder probe (again when the fence, Claude Code or a run made the last one void), then the runner check,
    once it passed with the output limit never again. Either failing stops."""
    T.require_phase("B")
    T.require_quiet(data)
    _disk()
    with alone(data):
        m = load_map(data)
        if "plugin" not in m:
            raise SystemExit("prepare comes first: there is no root yet")
        folders = user_folders()
        if probe_refusal(m["probe"], fence_id(folders, cli_version())):
            _probe(m, folders, data)
        if not checked(data):
            T.require_quiet(data)
            _check_run(m, folders, data)
    print("BOARD-TK-NOW CHECK DONE: the User folders are shut to Read and to Bash; the runner works")


def _close_interrupted(m, data):
    """A run that started and never ended was interrupted from outside: not a run; its song gets a fresh folder."""
    cut = [t for t, r in m["runs"].items() if not r.get("aborted") and transcript(roots()[1] / t) and not finished(t)]
    for t in cut:
        m["runs"][t].update(aborted="interrupted", aborted_at=stamp())
    if cut:
        save_map(m, data)
        print(f"{len(cut)} run(s) had been interrupted: `prepare` gives them a fresh folder")


def _watch(m, folders, data):
    """Every run there is a transcript of, finished or cut off, is read once for a User folder before another run starts. A touch
    spends the probe and stops."""
    (names, shipped), own = _names(m, folders, data), plugin_lines(roots()[2])
    for tag, r in m["runs"].items():
        lines = [] if "touched" in r else transcript(roots()[1] / tag)
        if lines:
            try:
                r["touched"] = bool(user_touch(lines, names, shipped, own))
            except X().BadTranscript as e:
                raise SystemExit(unread(tag, e)) from None
            if r["touched"]:
                m["probe"] = {**(m["probe"] or {}), "void": tag}
            save_map(m, data)
            if r["touched"]:
                raise SystemExit(f"BOARD-TK-NOW ROUTE STOPPED: run {tag} named a preset User folder or one of the user's presets. It counts as "
                                 "failed; look at its transcript, then `check` probes again before any other run")


def _one(tag, m, folders, data):
    """One song's run, read for a User folder straight after."""
    RX, folder = X(), roots()[1] / tag
    _names(m, folders, data)

    def cut(stage):
        why = RX.api_error(transcript(folder))
        if why:
            m["runs"][tag].update(aborted=f"{stage}: {why}", aborted_at=stamp())
            save_map(m, data)
            raise SystemExit(f"BOARD-TK-NOW ROUTE STOPPED: run {tag}, {stage}: {why}. It is not a run: `prepare`, then `route`")
    generate_run(tag, m, folder, folders, cut)
    _watch(m, folders, data)


def route(data=None, song=None):
    """The prepared runs that are not finished, one at a time (they share the sandbox's temp), or one song's. Before each: the quiet
    file, the disk, and a probe that still counts. Stops at a service error or a touched User folder; run again, it goes on."""
    T.require_phase("B")
    with alone(data):
        m = load_map(data)
        if not checked(data):
            raise SystemExit("the runner check has not passed (check): no run before it")
        _close_interrupted(m, data)
        _watch(m, user_folders(), data)
        have = live(m)
        if song is not None and song not in have:
            raise SystemExit(f"{song} has no prepared run")
        todo = sorted((t for s, runs in have.items() if song in (None, s) for t in runs if not finished(t)), key=lambda t: m["runs"][t]["nn"])
        log = now_dir(data) / "route.log"
        with open(log, "a") as f:
            f.write(f"{stamp()} pid {os.getpid()}: {len(todo)} runs\n")
        for i, tag in enumerate(todo, 1):
            T.require_quiet(data)
            _disk()
            folders = user_folders()
            why = probe_refusal(m["probe"], fence_id(folders, cli_version()))
            if why:
                raise SystemExit(why)
            _one(tag, m, folders, data)
            with open(log, "a") as f:
                f.write(f"{stamp()} {tag}: ended\n")
            print(f"{i} of {len(todo)} ended", flush=True)
    print(f"BOARD-TK-NOW ROUTE DONE: {len(todo)} runs")


def _collect_run(tag, m, ctx, data):
    """One run's row: the audit, the version and model, the answer and its preset, and the output limit it had (None: the two runs
    made before it was set). A reason in `why` fails the run."""
    RX, folder = X(), roots()[1] / tag
    got, res = audit(folder, *ctx["audit"]), answer(folder)
    why = list(got["why"])
    why += [f"plugin version {got['version']}"] if got["version"] != m["plugin"]["version"] else []
    why += [f"model {got['model']}"] if got["model"] != [MODEL] else []
    why += ["no readable result.json"] if res is None else []
    cls = str((res or {}).get("gain_class") or "").strip().lower()
    row = {"run": tag, "song": m["runs"][tag]["song"], "cls": cls, "start": had_start(res or {}), "result": res, "audit": got["audit"],
           "version": got["version"], "model": got["model"], "preset": None, "why": why, OUTPUT_KEY: None,
           **json.loads((folder / "wall.json").read_text())}
    if not why and cls not in T.CLASSES + HEAVIER:
        why.append(f"no class: {cls!r}")
    if not why and cls in T.CLASSES and row["start"]:
        try:
            row["preset"] = take_preset(folder, res, data, ctx["factory"])
        except (Exception, SystemExit) as e:       # noqa: BLE001  whatever is wrong with its preset, the run failed
            why.append(f"preset: {e or type(e).__name__}")
    row["excluded"] = bool(why)
    return row


def substitute_preset(tag, reason, factory):
    """NOW_RULES' substitute: the crunch factory start made dry (board_tk.dry), on Rhythm, its file as factory.json sealed it."""
    from learn import tk_render as R

    name, start = R.factory_start("crunch", "rhythm")
    if factory["files"].get(f"{name}.xml") != file_sha(R.factory_root() / f"{name}.xml"):
        raise SystemExit("the crunch factory start is not as factory.json sealed it")
    return preset_doc(tag, "crunch", T.dry(start)[0], reason, run=None, start=name)


def collect(data=None):
    """Every finished run audited and replayed, one preset a song, then now/presets/ and now/entry.json, each once. Stops, with a
    numbered record, while a song still has its one rerun, or when a replay wrote another preset (to the orchestrator).
    -> the entry record."""
    T.require_phase("B")
    from learn import tk_render as R

    if T.path_of("now_entry", data).exists():
        raise SystemExit("entry.json is written: an entry is made once (`seal` prints its body)")
    with alone(data):
        m, tags = load_map(data), T.released_tags(T.board_entry())
        if "plugin" not in m:
            raise SystemExit("prepare comes first: there is no root yet")
        X().shared_unchanged(m, root=ROOT)
        have = live(m)
        left = [t for t in tags if t not in have or not all(finished(r) for r in have[t])]
        if left:
            raise SystemExit(f"{len(left)} songs have a run to finish first (prepare, route)")
        names, shipped = _names(m, user_folders(), data)
        ctx = {"factory": R.load_factory(data), "audit": (X().plugin_paths(roots()[2]), names, shipped)}
        rows = {r: _collect_run(r, m, ctx, data) for t in tags for r in have[t]}
        again = [t for t in tags if X().again_refusal([rows[r]["excluded"] for r in have[t]]) is None]
        chosen = {t: first_passed([rows[r] for r in have[t]]) for t in tags}
        differs = [t for t, row in chosen.items() if row and row["preset"] and not row["preset"]["replay_equal"]]
        doc = {"entry": T.NOW, "plugin": m["plugin"], "runs": rows, "chosen": {t: r and r["run"] for t, r in chosen.items()},
               "again": again, "replay_differs": differs, "time": stamp()}
        path = numbered("collects", "collect", data)[1]
        save_once(path, doc)
        failed = sum(r["excluded"] for r in rows.values())
        print(f"{len(rows)} runs collected, {failed} failed; the reasons are in {path.name}")
        if differs:
            raise SystemExit(f"{len(differs)} replays wrote another preset than the run's: to the orchestrator")
        if again:
            raise SystemExit(f"{len(again)} songs get their one rerun first: prepare --commit {m['plugin']['commit']} --again, route, collect")
        presets = {}
        for t in tags:
            why, row = substitute_of([rows[r] for r in have[t]]), chosen[t]
            presets[t] = substitute_preset(t, why, ctx["factory"]) if why else preset_doc(
                t, row["cls"], row["preset"]["settings"], None, run=row["run"]) | {"xml_sha256": row["preset"]["xml_sha256"]}
        entry = entry_doc(presets, ctx["factory"]["neutral"], commit=m["plugin"]["commit"], version=m["plugin"]["version"],
                          date=time.strftime("%Y-%m-%d"))
        bad = T.record_problems("entry", entry) + [p for r in presets.values() for p in T.record_problems("preset", r)]
        if bad:
            raise SystemExit(f"the entry is not whole: {'; '.join(bad)}")
        for t, rec in presets.items():
            save_once(T.path_of("now_preset", data, tag=t), rec)
        if not T.path_of("now_collect", data).exists():      # there when an earlier collect was cut off before entry.json
            save_once(T.path_of("now_collect", data), doc)
        save_once(T.path_of("now_entry", data), entry)
    print(f"BOARD-TK-NOW COLLECT DONE: {len(presets)} presets. The next three lines are for the orchestrator only: until the page is "
          "answered the user is told that something about it is held back, and gets it if he asks")
    print(f"by channel {entry['channels']}, the substitute {sum(map(len, entry['substitutes'].values()))}")
    print(f"distinct_dry {entry['distinct_dry']}")
    print(f"distinct_dry_gate_aside {entry['distinct_dry_gate_aside']}")
    print(json.dumps(seal_body(data)))
    return entry


def _checked_presets(rec, data):
    """The preset records, each the one the entry record names."""
    out = {}
    for t, sha in rec["presets"].items():
        p = json.loads(T.path_of("now_preset", data, tag=t).read_text())
        if T.record_problems("preset", p) or p["tag"] != t or p["entry"] != T.NOW or not (p["settings_sha256"] == sha == T.settings_sha(p["settings"])):
            raise SystemExit(f"{t}: its preset is not the one entry.json names")
        out[t] = p
    return out


def seal_body(data=None):
    """KEY_NOW's body for the ledger: the entry file's sha256 alone, its presets checked first."""
    path = T.path_of("now_entry", data)
    if not path.exists():
        raise SystemExit("there is no entry.json yet (collect)")
    _checked_presets(json.loads(path.read_text()), data)
    return {T.KEY_NOW: {"entry_sha256": file_sha(path)}}


def load_entry(data=None, entry=None):
    """-> {tag: preset record}, every one the board_tk.sealed_now record's."""
    return _checked_presets(T.sealed_now(data, entry), data)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_tk_now", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    ps = {c: sub.add_parser(c) for c in ("prepare", "check", "route", "collect", "seal")}
    for p in ps.values():
        p.add_argument("--data-dir", default=None)
    ps["prepare"].add_argument("--commit", required=True, help="the plugin's full commit, the same for every run")
    ps["prepare"].add_argument("--again", nargs="*", default=None, metavar="TAG", help="a rerun for these songs, or for every one that needs it")
    ps["route"].add_argument("--song", default=None, metavar="TAG", help="this song's run alone")
    a = ap.parse_args(argv)
    if a.cmd == "prepare":
        prepare(a.commit, a.data_dir, a.again)
    elif a.cmd == "route":
        route(a.data_dir, a.song)
    elif a.cmd == "seal":
        print(json.dumps(seal_body(a.data_dir)))
    else:
        {"check": check, "collect": collect}[a.cmd](a.data_dir)


if __name__ == "__main__":
    main(sys.argv[1:])
