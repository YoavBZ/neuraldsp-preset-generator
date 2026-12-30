#!/usr/bin/env python3
"""Generate a Morgan preset from a song's audio file: the board's current best per class (generate's audio matching).

    python scripts/model_preset.py --song SONG.mp3 --cls clean|crunch [--part START END | --start S] \
        [--version stem|stem_C|stem_L|stem_R|stem_S|xlst_mdxc] [--route auto|model|rebuild] \
        --work WORK_DIR --out OUT.xml [--name NAME]

Runs the model path's four stages (`learn/product_path.py`), each in the environment it needs:
  separate  the song's 10-s window and its separated guitar (msst-venv);
  answers   the adopted model's settings on each of the three amps (torch);
  render    each amp's answer through the class's two stock DIs, 12 renders (the main venv);
  pick      the amp whose renders sound closest to the song's guitar, and the output gain that plays it
            at the factory start's loudness (torch).
That is brd-model's preset. Then the rebuild route (`learn/product_rebuild.py`) on both classes (`ROUTES`, the
board's current best per class: clean 2026-12-06, crunch 2026-12-07): a dry guitar rebuilt from the window's stem
(C' fold 2, the torch venv on the CPU), levelled by class (`LEVELLING`), then a search of every dry setting against
the stem through it, starting from brd-model's preset (the main venv, about 255 renders, about 4 min):
  clean     brd-rebuild: the carrier levelled by the average-guitar rule;
  crunch    brd-dyn: the carrier levelled by LUFS only (no average-guitar re-EQ).
On both, brd-tame's steps follow the search (0.7.140; Phase 1's TMK-keeps): the trim-back at 0.05 (each searched
setting put back toward brd-model's while the score stays within 0.05), the level condition, then the output level
(F84's rule on the stock DIs); a preset that cannot reach brd-model's level gives brd-model's (about 60 more renders).
The rebuild route runs only on the separation that was heard (`--version stem`, recorded in the window) and
without the delay reader; else, and whenever the rebuild or the search stops or falls back (a declared reason in
its route.json, a non-zero exit, no route.json), the preset is brd-model's, and the printed `Route:` line says
why. `--route model` forces brd-model's preset. The noise gate on the rebuild route follows `GATE_FROM` per class:
both take brd-model's. Clean: the search's gate never acted on the 10-s window it was heard on (product-parity audit,
sec. 5). Crunch: ML's D3 call by the score (2026-12-07), from the crunch parity's gate row (PCG-acts): where the gate
acts (3 of 13 songs), brd-model's gate scores closer or equal on both halves; inert on the other 10; not heard.
Each run first renders one fixed canary (`scripts/route_canary.py`, 2 renders) and records its sha256 and the
plugin version in WORK_DIR/canary.json, so a renderer drift can be traced; WORK_DIR/run.json logs the route and
each stage's seconds.
Then it writes the settings onto that amp's factory starting preset, from Morgan Amps Suite X's own
factory folder, in X's layout (the answer's two per-side cab stereo switches become X's one `cabStereo`,
which follows the left; packs/layout.py). Time effects stay off (but for
the delay reader's delay, below): the generate skill adds the song research's effects afterwards with apply_spec.

`--delay-reader` (off by default; the real-song test's third arm, a candidate) adds product_path's `delay` stage
(the main venv, zero renders): when it hears a delay it switches the delay on at the time it read, with the song
research's mix and feedback (`--delay-mix` and `--delay-feedback`, 0-1, together) or a declared 0.30/0.30 default.
When it hears none, the delay is left as research sets it.

Only on a machine with the model's data (`~/ndsp-presets`) and its environments: this repository's Mac, or a Mac
set up with `scripts/songfile_setup.py` (any-Mac plan U4). Interpreters: `~/ndsp-presets/tools/product-venv` for all
three roles once setup has marked it ready (`songfile-ready.json`), else this Mac's three as before (msst-venv,
demucs-venv, the repository's .venv); NDSP_MSST_PY, NDSP_TORCH_PY and NDSP_MAIN_PY override either.
A stage whose output exists is not run again, so a stopped run resumes with the same command (add `--force` when the stopped run already wrote --out); a
stopped search restarts its own stage from the start, because its record is written only at its end.
`--write-only` writes from an existing WORK_DIR (route.json's preset when the rebuild route made one).
No render slot is taken here: each child that renders (render, search, the canary) takes its own
(`direct_stems.wait_render_slot`, at most 3 render processes on the machine), so a parent holding one as well
would wait on itself (the parity deadlock of 2026-12-07).
"""

from __future__ import annotations

import argparse
import array
import hashlib
import json
import math
import os
import pathlib
import re
import shlex
import subprocess
import sys
import time
import zipfile

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN_ROOT))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from _cli import die, guarded
from format.parser import parse_file
from format.structured import build, set_parameter
from format.writer import write_file

DATA = pathlib.Path("~/ndsp-presets").expanduser()
TOOLS = DATA / "tools"
# Morgan Amps Suite X's factory folder: the same 108 presets at the same paths as the original's (2026-12-05).
FACTORY = pathlib.Path("/Library/Audio/Presets/Neural DSP/Morgan Amps Suite X")
ADOPTED = DATA / "learn/trusted-data/pipeline-fix/adopted-model.json"
# The one environment songfile_setup.py makes (scripts/songfile_manifest.json `environment`); used only once setup has
# written its ready marker, the install's last step.
PRODUCT_VENV = TOOLS / "product-venv"
PRODUCT_READY = PRODUCT_VENV / "songfile-ready.json"
PRODUCT_LOCK = PLUGIN_ROOT / "scripts" / "songfile-requirements.txt"    # the lock it must be made from
SETUP = "python3 " + shlex.quote(str(PLUGIN_ROOT / "scripts" / "songfile_setup.py"))   # said where data is missing
DELAY_DEFAULT_FROM = "the declared default (no song research given)"   # product_path's record of the default
VERSIONS = ("stem", "stem_C", "stem_L", "stem_R", "stem_S", "xlst_mdxc")   # learn/product_path.VERSIONS
VERSION_NAMES = {"stem": "both channels", "stem_C": "the centre only", "stem_L": "the left channel",
                 "stem_R": "the right channel", "stem_S": "the side (L-R)",
                 "xlst_mdxc": "the stereo pair, then its centre kept (MDX23C)"}
ASKED = "asked.json"                          # in WORK_DIR: the song file's sha256 and the part or start asked for
ASKED_SCHEMA = "product-asked-1"
SAME_S = 1e-6                                 # two times this close are the same (16.4 - 6.4 is a hair under 10)
STAGES = (("separate", "msst", "window.json"), ("answers", "torch", "answers.json"),
          ("render", "main", "renders.json"), ("pick", "torch", "preset.json"))

# The route (clean-route plan, 2026-12-06, D1; crunch-route plan, 2026-12-07, the user's "Switch now"): the board's
# current best per class, brd-rebuild for clean and brd-dyn for crunch. The same tables as
# learn/product_rebuild.ROUTES and LEVELLING (a test holds them equal); this script never imports that module (its
# closure would take in the board's), it runs its two stages as subprocesses.
ROUTES = {"clean": "rebuild", "crunch": "rebuild"}
LEVELLING = {"clean": "rule", "crunch": "lufs"}  # the carrier's levelling per class (a route.json of another is refused)
# Whose noise gate the rebuild route's preset ships with, per class: "model" (brd-model's: every GATE_KEYS key reset)
# or "heard" (the search's own, as on the heard cards). Clean: "model" (the parity audit's sec. 5: inert on clean
# cards). Crunch: "model" too (ML's D3, 2026-12-07, a technical call by the score: the crunch parity's gate row read
# PCG-acts on 3 of 13 songs, where brd-model's gate scores closer or equal on both halves; inert on the other 10).
GATE_FROM = {"clean": "model", "crunch": "model"}
ROUTE_CHOICES = ("auto", "model", "rebuild")
HEARD_VERSION = "stem"                         # the only separation the rebuild route was heard on (review A5)
REBUILD_STAGES = (("rebuild", "torch", "rebuild.json"), ("search", "main", "route.json"))
REBUILD_THREADS = "2"                          # the rebuild runs on the CPU with 2 threads, as on the board
ROUTE_SCHEMA = "product-route-1"
GATE_KEYS = ("parameters/gateActive", "parameters/gateThreshold")   # every noise-gate key of the Morgan pack
OLD_ROUTE_LEVEL = ("Note: the output gain is the model's: this route record predates 0.7.139's output-level step "
                   "(use a new --work to get it)")
OLD_ROUTE_TAME = ("Note: not trimmed back toward the model's preset: this route record predates 0.7.140's trim-back "
                  "(use a new --work to get it)")
OLD_PLACEMENT = ("Note: this folder's rebuilt guitar was refused by the older check of its place (use a new --work to try "
                 "the route again)")
CARRIER_REFUSED = "the rebuilt guitar could not be used: "      # then `carrier_words`, in the `Route:` line
NO_CARRIER_WHY = "the reason was not recorded"
REASONS = {                                     # why the preset is brd-model's, in the `Route:` line
    "forced": "asked for with --route model",
    "version": "the rebuild route was tested by ear only with the default --version (stem); to get it, use a new --work "
               "without --version",
    "delay_reader": "the rebuild route was not tested by ear with the delay reader; to get it, use a new --work without "
                    "--delay-reader",
    "rebuild_stopped": "the rebuild stage stopped",
    "stopped": "the search stopped",
    "unread": "the search's record is not readable, or is another route's; use a new --work to run the route",
    "not_run": "the search has not run (--write-only)",
}
ANOTHER_PART = "; another part of the song may work"
FILE_FIX = (f" is missing on this Mac or is the wrong version; `{SETUP} verify --no-canary` says which, and once it is "
            "fixed use a new --work")
# route.json's own reason codes (`learn/product_rebuild.FALLBACKS`), in a user's words, with what to do where the user
# can do something. Its `fallback` holds the learning code's text, shown only for a code not listed here. "carrier" is
# worded from carrier.json (`carrier_words`). A test holds each learning-code text this wording was made from.
FALLBACK_WORDS = {
    "assets": "a file the guitar's rebuild needs" + FILE_FIX,
    "rebuild": "no usable guitar could be rebuilt from this part of the song" + ANOTHER_PART,
    "average": "a file that sets the rebuilt guitar's tone balance" + FILE_FIX,
    "reference": "the separated guitar is silent in the first half of the window, where the search listens" + ANOTHER_PART,
    "start_forms": "the search could not start from the model's preset without changing its sound",
    "start_score": "the search's starting preset could not be scored against the song",
    "start_miss": "the search's starting preset did not score the same when it was rendered again (tried twice)",
    "time_effects": "the searched preset had a delay, reverb, tremolo or doubler on, and this route must leave them off",
    "tame_replay": "the search's steps could not be retraced to trim its preset back",
    "tame_reference": "the searched preset did not score the same when it was rendered again (tried twice)",
    "tame_level": "the searched preset could not be matched in loudness to the model's preset with the output gain",
}


def main_python() -> pathlib.Path:
    """The main venv's interpreter: the nearest `.venv` at or above the plugin root."""
    for d in (PLUGIN_ROOT, *PLUGIN_ROOT.parents):
        p = d / ".venv/bin/python"
        if p.exists():
            return p
    die("No main .venv found at or above the plugin root (an installed copy has none): set NDSP_MAIN_PY to the "
        f"repository's .venv/bin/python, or set this Mac up with `{SETUP} plan` (then install).")


def product_python():
    """product-venv's interpreter once setup has marked it ready, else None (a half-made environment is not used). One
    made from another lock than this version's (an older plugin's) is refused: setup brings it up to date."""
    p = PRODUCT_VENV / "bin/python"
    if not (PRODUCT_READY.exists() and p.exists()):
        return None
    try:
        lock = json.loads(PRODUCT_READY.read_text()).get("lock_sha256")
    except (OSError, ValueError, AttributeError):
        lock = None
    if lock != file_sha(PRODUCT_LOCK):
        die(f"Audio matching's Python environment ({PRODUCT_VENV}) was made for another version of this plugin. Bring it up "
            f"to date with `{SETUP} plan` (then install), or answer by research instead.")
    return p


def interpreters() -> dict:
    """{role: interpreter}. NDSP_*_PY first; then product-venv for every role when ready; else 0.7.133's choice."""
    roles = (("msst", "NDSP_MSST_PY"), ("torch", "NDSP_TORCH_PY"), ("main", "NDSP_MAIN_PY"))
    prod = None if all(var in os.environ for _, var in roles) else product_python()     # all named: it is not used
    if prod is None:
        return {"msst": pathlib.Path(os.environ.get("NDSP_MSST_PY", TOOLS / "msst-venv/bin/python")),
                "torch": pathlib.Path(os.environ.get("NDSP_TORCH_PY", TOOLS / "demucs-venv/bin/python")),
                "main": pathlib.Path(os.environ["NDSP_MAIN_PY"]) if "NDSP_MAIN_PY" in os.environ else main_python()}
    return {role: pathlib.Path(os.environ[var]) if var in os.environ else prod for role, var in roles}


def stage_args(stage: str, args, near=None) -> list:
    """The stages run from the plugin root, so `run` resolves --song and --work first. `near`: `near_window`'s start."""
    if stage == "separate":
        out = [str(args.song), "--out", str(args.work)] + (["--version", args.version] if args.version != "stem" else [])
        start = args.start if args.start is not None else near
        if start is not None:
            return out + ["--start", str(start)]
        if args.part is not None:
            return out + ["--part", str(args.part[0]), str(args.part[1]), "--part-from", args.part_from]
        return out
    if stage == "answers":
        return [str(args.work), "--cls", args.cls]
    return [str(args.work)]


def delay_args(args) -> list:
    out = [str(args.work)]
    if args.delay_mix is not None:
        out += ["--mix", str(args.delay_mix), "--feedback", str(args.delay_feedback), "--source", args.delay_source]
    return out


def check_delay(args, d: dict, p) -> None:
    """An existing delay.json must hold the mix and feedback asked for (research's pair, or the default with none)."""
    if args.delay_mix is None:
        if d["mix_feedback_from"] != DELAY_DEFAULT_FROM:
            die(f"{p} was read with research's mix and feedback ({d['mix']}, {d['feedback']}); pass them again, or "
                f"use a new --work for the default.")
    elif abs(d["mix"] - args.delay_mix) > 1e-9 or abs(d["feedback"] - args.delay_feedback) > 1e-9:
        die(f"{p} was read with another mix and feedback ({d['mix']}, {d['feedback']}); remove it or use a new --work.")


def run_delay(args, py) -> None:
    """The delay stage, after the pick, unless delay.json exists (checked when it is read)."""
    if (args.work / "delay.json").exists():
        return
    cmd = [str(py["main"]), "-m", "learn.product_path", "delay", *delay_args(args)]
    print(f"[delay] {' '.join(cmd)}", flush=True)
    if subprocess.run(cmd, cwd=PLUGIN_ROOT).returncode != 0:
        die("The delay stage failed; fix it and run the same command again to resume.")


# Run by the separate stage's own interpreter (this one may have no audio library): the song's length, or why nothing here
# can read it, in analysis/io.py's words (it names the converter).
SONG_CHECK = """
import json, sys
sys.path.insert(0, sys.argv[2])
import soundfile as sf
try:
    seconds = sf.info(sys.argv[1]).duration
    sf.read(sys.argv[1], frames=1)
except sf.LibsndfileError:
    from analysis.io import load
    try:
        seconds = load(sys.argv[1]).duration_s
    except ValueError as e:
        print(json.dumps({"refused": str(e)}))
        sys.exit(0)
print(json.dumps({"duration_s": seconds}))
"""


def song_seconds(song, py):
    """The song file's length in seconds, asked before the first stage; a file that is missing or that nothing here can
    read stops with what to do about it. None when the check itself can't run: the stage then says what is wrong."""
    if not pathlib.Path(song).exists():
        die(f"The song file does not exist: {song}")
    done = subprocess.run([str(py), "-c", SONG_CHECK, str(song), str(PLUGIN_ROOT)], cwd=PLUGIN_ROOT, capture_output=True,
                          text=True)
    try:
        got = json.loads(done.stdout.splitlines()[-1])
    except (IndexError, ValueError):
        return None
    if got.get("refused"):
        die(f"{got['refused']}\n  Then run the same command with the converted file.")
    return got.get("duration_s")


def near_window(part, seconds: float):
    """(Pure.) The window to name with `--start` where the separate stage's own choice has none: it takes only windows
    2 s clear of the track's ends (`learn/product_path.candidate_starts`). -> the start of the one inside the part
    farthest from both ends; None where the stage has a window to choose (it chooses, as ever) or the part holds under
    10 s."""
    from learn import product_path as PP                  # standard library at import

    lo, hi = part_held(part, seconds)
    if PP.candidate_starts(part or (0.0, seconds), seconds) or hi - lo < PP.WINDOW_S - SAME_S:
        return None
    return round(min(max((seconds - PP.WINDOW_S) / 2, lo), hi - PP.WINDOW_S), 3)


def part_held(part, seconds: float) -> tuple:
    """(Pure.) What of the part lies inside the song: (start, end) in seconds."""
    lo, hi = part or (0.0, seconds)
    return max(0.0, float(lo)), min(float(seconds), float(hi))


def part_refusal(part, seconds: float, name: str):
    """(Pure.) Why no 10-s window can be read, or None: the file is shorter, or its end cuts the part. Never sent to
    `--start`: past the file's last 10 s the stage fills the window up with silence."""
    from learn import product_path as PP

    lo, hi = part_held(part, seconds)
    if hi - lo >= PP.WINDOW_S - SAME_S:
        return None
    down = lambda s: f"{math.floor((s + SAME_S) * 10) / 10:.1f}"     # noqa: E731  (rounded up, 9.96 would read as 10.0)
    if seconds < PP.WINDOW_S - SAME_S:
        return (f"{name} is {down(seconds)} s long, and the model reads a 10-s window: use a longer recording of the "
                f"song.")
    named = f"The part {part[0]:.1f}-{part[1]:.1f} s"
    if hi <= lo:
        return f"{named} lies outside this {seconds:.1f}-s file: check its time."
    return (f"{named} holds {down(hi - lo)} s of this {seconds:.1f}-s file, and the model reads a 10-s window: name a "
            f"part inside the file (its last 10 s start at {down(seconds - PP.WINDOW_S)} s).")


# The separated guitar's level (rms, dBFS) under which there is almost no guitar: the line of the product's own warning
# (`learn/product_rebuild.near_silent_warning`, `learn/board_rebuild2.NO_REBUILD_STEM_DB`; a test holds them equal).
NO_GUITAR_DB = -50.0


def stem_level_db(work: pathlib.Path):
    """The separated window's level (`product_rebuild.stem_rms_db`'s measure) from window.npz, by the standard library:
    this interpreter may have no numpy. None when the file can't be read so; the next stage then says what is wrong."""
    try:
        with zipfile.ZipFile(work / "window.npz") as z:
            b = z.read("stem.npy")
        head = 10 + int.from_bytes(b[8:10], "little")
        if b[:8] != b"\x93NUMPY\x01\x00" or b"'<f4'" not in b[10:head]:
            return None
        x = array.array("f", b[head:])
        return 20 * math.log10(math.sqrt(sum(v * v for v in x) / len(x)) + 1e-12)
    except (OSError, KeyError, ValueError, ZeroDivisionError, zipfile.BadZipFile):
        return None


def weak_guitar(w: dict):
    """(Pure.) Whether the separated guitar sits more than 12 dB under the mix in the window (the picker's own bound,
    `learn/product_path.PRESENT_DB`), or None where window.json doesn't hold it."""
    from learn import product_path as PP

    db = (w.get("window") or {}).get("exposure_db")
    return None if db is None else not db >= -PP.PRESENT_DB


def no_guitar(work: pathlib.Path):
    """Why the separated window can't make a preset (almost no guitar in it), or None. Read from the stem alone, after
    the separation and before the model's answer, which would raise near silence to the level of a guitar. The mix only
    chooses the words: a guitar at its usual place under the mix means that the file itself is almost silent there."""
    db = stem_level_db(work)
    if db is None or not db < NO_GUITAR_DB:
        return None
    w = json.loads((work / "window.json").read_text())
    part, start = asked_part(w, read_asked(work))
    where = "" if start is not None else \
        f", the window read in {f'the part {part[0]:.1f}-{part[1]:.1f} s' if part else 'the whole song'}"
    level = f"{db:.0f} dBFS" if db > -120 else "silent"
    if weak_guitar(w) is False:
        what, then = "The song file is almost silent", "Name a louder part with --part, or raise the file's level, and"
    else:
        what = "The separator found almost no guitar"
        then = "Name a part where the guitar plays clearly with --part, and"
    return (f"{what} at {w['start_s']:.1f}-{w['start_s'] + 10:.1f} s{where} (the separated guitar: {level}; under "
            f"{NO_GUITAR_DB:.0f} dBFS counts as none).\n  No preset was made. {then} use a new --work.")


SILENT_LUFS = -70.0       # the loudness a silent or failed render reads (`learn/product_rebuild.SILENT_LUFS`, held equal)


def silent_renders(work: pathlib.Path) -> list:
    """The amps of which a stock render was silent (renders.json's `lufs`): the pick then had no true reading of them."""
    try:
        lufs = json.loads((work / "renders.json").read_text()).get("lufs") or {}
    except (OSError, ValueError, AttributeError):
        return []
    heard = lambda v: isinstance(v, (int, float)) and math.isfinite(v) and v > SILENT_LUFS       # noqa: E731
    return sorted(a for a, vs in lufs.items() if not all(heard(v) for v in vs))


def silent_warning(silent: list, gain_from) -> str:
    """(Pure.) What a silent stock render means for this preset. `gain_from`: the amp whose stock renders set the output
    gain that ships, or None where the search route measured it again (a silent render there stops that step)."""
    return (f"the test render of {', '.join(silent)} was silent or almost silent, so the amp was picked without a true "
            f"reading of it"
            + ("; the output gain was set from it too, so it can be far off" if gain_from in silent else "")
            + ". Run the song again with a new --work.")


def stage_failed(stage: str, code: int) -> str:
    """(Pure.) What a failed stage's message adds to the error the stage itself printed: how to go on, and the way
    without audio matching."""
    return (f"The {stage} stage failed (exit code {code}); its own error is just above.\n  No preset was written. Fix it "
            f"if you can, then run the same command again once: the stages already done are kept. If it fails again, answer "
            f"by research and tell the user why audio matching did not run.")


def file_sha(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def read_asked(work: pathlib.Path):
    """The work folder's asked.json, or None: a folder made before the script kept one (2026-12-30)."""
    try:
        got = json.loads((work / ASKED).read_text())
    except (OSError, ValueError):
        return None
    return got if isinstance(got, dict) and got.get("schema") == ASKED_SCHEMA else None


def asked_part(window: dict, asked) -> tuple:
    """(Pure.) What a work folder's window was asked for with. -> (its part or None, its start or None); both None: the
    whole song. From asked.json, else from window.json."""
    if asked:
        return asked.get("part"), asked.get("start")
    if window.get("chosen_by") == "given":
        return None, float(window["start_s"])
    if window.get("part_s") and not str(window.get("part_from", "")).startswith("the whole song"):
        return [float(x) for x in window["part_s"]], None
    return None, None


def folder_refusal(args, w: dict, asked):
    """Why a work folder with a window can't answer this command, or None: another song, window, part or version; a song
    file that changed since (where asked.json holds its hash); or the part or start the folder was made with dropped."""
    part, start = asked_part(w, asked)
    if pathlib.Path(w["song"]) != args.song or (
            args.start is not None and abs(float(w["start_s"]) - args.start) > SAME_S) or (
            args.part is not None and [float(x) for x in args.part] not in (part, w.get("part_s"))) or (
            w.get("version", "stem") != args.version):
        return (f"{args.work} holds another song, window, part or version ({w['song']} at {w['start_s']} s, part "
                f"{part}, version {w.get('version', 'stem')}); use a new --work.")
    if args.part is None and args.start is None and (part or start is not None):
        made = f"--part {part[0]:g} {part[1]:g}" if part else f"--start {start:g}"
        return f"{args.work} was made with {made}. Pass that again, or use a new --work to search the whole song."
    if asked and args.song.exists() and file_sha(args.song) != asked.get("song_sha256"):
        return (f"{args.song} has changed since {args.work} was made from it: use a new --work to make a preset from the "
                f"file as it is now.")
    return None


def run_stages(args) -> dict:
    """The model path's stages, each skipped when its output exists. -> {stage: seconds, or "done before"}."""
    py = interpreters()
    times = {}
    for name, p in py.items():
        if not p.exists():
            die(f"The {name} interpreter is missing: {p}\n  On a Mac without this repository's environments, set it up "
                f"with `{SETUP} plan` (then install).")
    done, near = args.work / "window.json", None
    if done.exists():                     # a resumed run must be the same song, file and window
        why = folder_refusal(args, json.loads(done.read_text()), read_asked(args.work))
        if why:
            die(why)
    else:
        seconds = song_seconds(args.song, py["msst"])
        if seconds is not None and args.start is None:
            why = part_refusal(args.part, seconds, args.song.name)
            if why:
                die(why)
            near = near_window(args.part, seconds)
        (args.work / ASKED).write_text(json.dumps({
            "schema": ASKED_SCHEMA, "song_sha256": file_sha(args.song), "part": args.part, "start": args.start,
            "part_from": args.part_from if args.part else None, "near_start": near}, indent=1) + "\n")
    ans = args.work / "answers.json"
    if ans.exists() and json.loads(ans.read_text())["cls"] != args.cls:
        die(f"{args.work} was answered for another class; use a new --work.")
    for stage, env, marker in STAGES:
        if (args.work / marker).exists():
            times[stage] = "done before"
            continue
        why = no_guitar(args.work) if stage == "answers" else None
        if why:
            die(why)
        cmd = [str(py[env]), "-m", "learn.product_path", stage, *stage_args(stage, args, near)]
        print(f"[{stage}] {' '.join(cmd)}", flush=True)
        t0 = time.time()
        code = subprocess.run(cmd, cwd=PLUGIN_ROOT).returncode
        if code != 0:
            die(stage_failed(stage, code))
        times[stage] = round(time.time() - t0, 1)
    if args.delay_reader:
        run_delay(args, py)
    return times


# --- the route ------------------------------------------------------------------------------------------------------

def decide_route(cls: str, asked: str, window: dict, delay: bool) -> tuple:
    """(Pure.) The route before any route stage (review A5, failing closed: U1 review N4). -> (route, reason code or
    None). A window that does not record the heard version (an older folder) takes the model, as does the delay
    reader, asked for or present on disk."""
    if asked not in ROUTE_CHOICES or cls not in ROUTES:
        raise ValueError(f"route {asked!r}, class {cls!r}")
    if asked == "model":
        return "model", "forced"
    if asked == "auto" and ROUTES[cls] == "model":
        return "model", "class"
    if window.get("version") != HEARD_VERSION:
        return "model", "version"
    if delay:
        return "model", "delay_reader"
    return "rebuild", None


def level_note(level) -> str:
    """(Pure.) The rebuild route's output level on the route line (0.7.139, B1): nothing unless the clamp bound, else
    the gain it stopped at and the shortfall (`learn/product_rebuild.level_note`'s words; a test holds them equal)."""
    short = (level or {}).get("shortfall") or 0.0
    if not short:
        return ""
    if short < 0:                                   # clamped at the bottom: it plays louder than the rule wants
        return f"; output gain clamped at {level['to']:+.1f} dB, {-short:.1f} dB too loud"
    return f"; output gain clamped at {level['to']:+.1f} dB, {short:+.1f} dB short"


def route_line(route: str, cls: str, reason=None, text=None, level=None) -> str:
    """(Pure.) The one line that says which route made the preset: `Route: rebuild and search (<class>)` or `Route:
    the model (fallback: <reason>)` (a forced `--route model` reads "asked for with --route model" on both classes);
    `Route: the model (<class>)` only for a class whose table entry is the model. `text`: the words for a fallback
    route.json declares (`FALLBACK_WORDS`, `carrier_words`, else its own `fallback`). `level`: the rebuild route's
    `output_gain` record (`level_note`)."""
    if route == "rebuild":
        return f"Route: rebuild and search ({cls})" + level_note(level)
    if reason in (None, "class"):                 # "class": a class whose table entry is the model (none since 0.7.133)
        return f"Route: the model ({cls})"
    return f"Route: the model (fallback: {text or REASONS.get(reason, reason)})"


def carrier_words(cj) -> tuple:
    """(Pure.) Why the rebuilt guitar (the carrier) was refused, in a user's words, from carrier.json's `check.why`.
    -> (words, never empty; whether the older check of its place refused it).

    `why` is written by `learn/board.carrier_refusal` and the two carrier checks that call it. The reasons of
    `learn/carrier_placement` are plain words and pass (without a second "the rebuilt guitar", which the line has said);
    the short codes are put into words; a reason not known here passes as it is. The older check of the place wrote
    "placed N ms off" and no `reading` in its record; the present one always names its reading and never writes
    "placed". A refusal made before the place is read (not finite, silent) names no reading either, so both signs are
    needed."""
    from learn import carrier_placement as CP       # standard library at import

    check = cj.get("check") if isinstance(cj, dict) else None
    check = check if isinstance(check, dict) else {}
    why = check.get("why")
    why = " ".join(why.split()) if isinstance(why, str) else ""
    if why.startswith("placed") and CP.reading_of(cj) == CP.ENVELOPE:
        m = re.match(r"placed (-?\d+(?:\.\d+)?) ms off, outside \+-(\d+(?:\.\d+)?) ms", why)
        if not m:
            return "the older check could not read its place against the separated guitar", True
        ms = float(m[1])
        return (f"the older check of its place read it {abs(ms):g} ms too {'late' if ms > 0 else 'early'} against the "
                f"separated guitar (at most {m[2]} ms)"), True
    m = re.match(r"half (A|B|A, B) under (\d+(?:\.\d+)?) active", why)
    if m:
        halves = m[1].split(", ")
        where = "both halves" if len(halves) == 2 else {"A": "the first half", "B": "the second half"}[halves[0]]
        act = check.get("activity") if isinstance(check.get("activity"), dict) else {}
        shares = [act.get(h) for h in halves]
        said = ""
        if all(isinstance(v, (int, float)) and 0 <= v <= 1 for v in shares):           # rounded down: never "80%" refused
            said = (f" ({' and '.join(f'{math.floor(100 * v + 1e-9)}%' for v in shares)} of the time, at least "
                    f"{100 * float(m[2]):.0f}% is needed)")
        return f"it sounds for too little of {where} of the window{said}{ANOTHER_PART}", False
    if re.match(r"\S+ samples, not \d+", why):
        return "it has the wrong length", False
    return {"": NO_CARRIER_WHY, "not finite": "its audio is broken (some of its samples are not numbers)",
            "silent": "it is silent" + ANOTHER_PART}.get(
                why, re.sub(r"^the rebuilt guitar (?=sits |does not match )", "it ", why)), False


def read_carrier(work: pathlib.Path):
    """The work folder's carrier.json, or None when it is missing or not readable."""
    try:
        return json.loads((work / "carrier.json").read_text())
    except (OSError, ValueError):
        return None


def canonical_gate(settings: dict, model: dict, cls: str = "clean") -> tuple:
    """(Pure.) The searched settings with the gate `GATE_FROM[cls]` names: "model" sets every gate key to brd-model's
    (the parity audit's sec. 5: on clean the search's gate is a draw that never acted on its dense 10-s window, and a
    live guitar has rests; it changes no clean card render); "heard" keeps the search's own. -> (settings, [keys
    changed])."""
    out, changed = dict(settings), []
    if GATE_FROM[cls] == "heard":
        return out, changed
    for k in GATE_KEYS:
        if k in model and out.get(k) != model[k]:
            out[k] = model[k]
            changed.append(k)
    return out, changed


def route_refusal(r, pre: dict):
    """(Pure.) Why route.json cannot give this work folder's preset, or None."""
    if not isinstance(r, dict) or r.get("schema") != ROUTE_SCHEMA:
        return "not a route record"
    if r.get("route") not in ("rebuild", "model"):
        return f"route {r.get('route')!r}"
    if r.get("cls") != pre.get("cls") or r.get("amp") != pre.get("amp"):
        return f"made for {r.get('cls')} {r.get('amp')}, the model's preset is {pre.get('cls')} {pre.get('amp')}"
    if r["route"] == "rebuild":
        have = r.get("levelling") or "rule"             # 0.7.132's clean records hold none: the rule
        if have != LEVELLING[r["cls"]]:
            return f"levelled {have!r}, the {r['cls']} route levels {LEVELLING[r['cls']]!r}: another route's folder"
        if int(r.get("select", -1)) != int(pre["select"]):
            return "another amp's selector"
        if not isinstance(r.get("settings"), dict) or set(r["settings"]) != set(pre["settings"]):
            return "its settings are not the model preset's controls"
    return None


def rebuild_cmd(stage: str, args, py: dict) -> list:
    out = [str(py[dict((s, e) for s, e, _ in REBUILD_STAGES)[stage]]), "-m", "learn.product_rebuild", stage,
           str(args.work), "--data-dir", str(DATA)]
    return out + (["--route", "rebuild"] if args.route == "rebuild" else [])


def run_child(cmd: list, env=None) -> int:
    """One route stage from the plugin root, its stdout streamed through but for its own `Route:` line: the stage
    prints one, and this script prints the run's only one after the preset is written. stderr passes as it is.
    -> the exit code."""
    proc = subprocess.Popen(cmd, cwd=PLUGIN_ROOT, env=env, stdout=subprocess.PIPE, text=True, bufsize=1)
    for line in proc.stdout:
        if not line.startswith("Route:"):
            print(line, end="", flush=True)
    proc.stdout.close()
    return proc.wait()


def run_rebuild_route(args, times: dict) -> tuple:
    """The rebuild route's two stages (`learn.product_rebuild rebuild` then `search`), each skipped when its record
    exists. A non-zero exit or a missing route.json gives brd-model's preset (the U1 review's N1): the user always
    gets one preset. -> (route.json's body or None, reason code when None)."""
    py = interpreters()
    for stage, _, marker in REBUILD_STAGES:
        if (args.work / marker).exists():
            times[stage] = "done before"
            continue
        cmd = rebuild_cmd(stage, args, py)
        env = {**os.environ, "OMP_NUM_THREADS": REBUILD_THREADS} if stage == "rebuild" else None
        print(f"[{stage}] {' '.join(cmd)}", flush=True)
        t0 = time.time()
        code = run_child(cmd, env)
        times[stage] = round(time.time() - t0, 1)
        if code != 0:
            print(f"warning: the {stage} stage stopped (exit {code}); the preset is the model's. Run the same command "
                  f"with --force to try the route again.", file=sys.stderr)
            return None, "rebuild_stopped" if stage == "rebuild" else "stopped"
    p = args.work / "route.json"
    if not p.exists():
        return None, "stopped"
    try:
        return json.loads(p.read_text()), None
    except ValueError:
        return None, "unread"


def run_canary(args, times: dict):
    """One fixed canary render per work folder (`scripts/route_canary.py`; the parity audit's sec. 6), before the route.
    Beside the run: a failure is recorded and the run goes on. -> canary.json's body or None."""
    p = args.work / "canary.json"
    if not p.exists():
        cmd = [str(interpreters()["main"]), str(PLUGIN_ROOT / "scripts" / "route_canary.py"), "--out", str(p)]
        print(f"[canary] {' '.join(cmd)}", flush=True)
        t0 = time.time()
        code = subprocess.run(cmd, cwd=PLUGIN_ROOT).returncode
        times["canary"] = round(time.time() - t0, 1)
        if code != 0 or not p.exists():
            print(f"warning: the canary render failed (exit {code}); the run goes on without it.", file=sys.stderr)
            return {"error": f"exit {code}"}
    else:
        times["canary"] = "done before"
    try:
        return json.loads(p.read_text())
    except ValueError:
        return {"error": "canary.json is not readable"}


def choose_preset(args, pre: dict, window: dict, run_route: bool, times: dict) -> dict:
    """The preset to write and how it was made. `run_route`: run the rebuild route's stages if their records are
    missing (False on --write-only). -> {route, reason, line, result (for write_preset), gate_changed, renders}."""
    delay = bool(args.delay_reader) or (args.work / "delay.json").exists()
    route, reason = decide_route(pre["cls"], args.route, window, delay)
    out = {"route": "model", "reason": reason, "text": None, "result": pre, "model": pre, "gate_changed": [],
           "renders": 0, "warning": None}
    if route == "rebuild":
        if run_route:
            r, why = run_rebuild_route(args, times)
        else:
            p = args.work / "route.json"
            r, why = None, "not_run"
            if p.exists():
                try:
                    r, why = json.loads(p.read_text()), None
                except ValueError:
                    r, why = None, "unread"
        bad = route_refusal(r, pre) if r is not None else None
        if bad:
            print(f"warning: {args.work / 'route.json'}: {bad}; the preset is the model's.", file=sys.stderr)
            r, why = None, "unread"
        if r is not None:
            out["warning"] = r.get("warning")      # the stage's near-silent stem warning (under -50 dB), or None
        if r is None:
            out["reason"] = why
        elif r["route"] == "model":
            out.update(reason=r.get("reason"), renders=int(r.get("renders") or 0),
                       text=FALLBACK_WORDS.get(str(r.get("reason"))) or r.get("fallback"))
            if r.get("reason") == "carrier":           # route.json says only that it failed; carrier.json says why
                why, out["old_placement"] = carrier_words(read_carrier(args.work))
                out["text"] = CARRIER_REFUSED + why
        else:
            settings, changed = canonical_gate(r["settings"], pre["settings"], pre["cls"])
            out.update(route="rebuild", reason=None, gate_changed=changed, renders=int(r.get("renders") or 0),
                       level=r.get("output_gain"),     # B1 (0.7.139); a record made before holds none
                       tame=r.get("tame") is not None,  # brd-tame (0.7.140); a record made before holds none
                       result={**pre, "select": int(r["select"]), "settings": settings,
                               "output_gain": r.get("output_gain") or pre["output_gain"]})
    out["line"] = route_line(out["route"], pre["cls"], out["reason"], out["text"], out.get("level"))
    return out


def write_run_log(args, chosen: dict, times: dict, canary) -> None:
    """WORK_DIR/run.json: this run's route, its stage seconds and the canary (overwritten each run)."""
    doc = {"schema": "product-run-1", "plugin": plugin_version(), "route": chosen["route"],
           "reason": chosen["reason"], "line": chosen["line"], "renders_search": chosen["renders"],
           "gate_from_model": chosen["gate_changed"], "warning": chosen.get("warning"),
           "silent_renders": silent_renders(args.work), "stages_s": times,
           "canary": canary,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    (args.work / "run.json").write_text(json.dumps(doc, indent=1) + "\n")


def plugin_version() -> str:
    try:
        return json.loads((PLUGIN_ROOT / ".claude-plugin" / "plugin.json").read_text())["version"]
    except (OSError, ValueError, KeyError):
        return "unknown"


DRIFTED = ("the plugin renders differently on this Mac than when audio matching was released (the canary above). The preset "
           "is made the same way, but how close it comes to a song was tested on the release's sound. The files this Mac "
           "has are not the cause: installing them again changes nothing")


def canary_line(c) -> str:
    if not c or c.get("error"):
        return f"Canary: not rendered ({(c or {}).get('error', 'none')})"
    same = {True: "the same as at release", False: "NOT the release's: the renderer drifted",
            None: "no release pin for this plugin"}[c.get("same_as_release")]
    return (f"Canary: {c['render_sha256'][:12]} on {c['plugin']} {c['plugin_version']} ({same})")


def template_for(amp: str, cls: str) -> pathlib.Path:
    from learn.knob_ceiling import START       # the factory starts the model's answers are edits of

    p = FACTORY / f"{START[cls][amp].removeprefix('factory:')}.xml"
    if not p.exists():
        die(f"The factory starting preset is missing: {p}")
    return p


def installed_path(out: pathlib.Path) -> pathlib.Path:
    """`out`, with its file name made one Morgan X accepts when it goes into a plugin's preset folder (the browser
    shows the file name; packs/preset_names.py), and said."""
    from packs import preset_names
    from packs.loader import load_pack

    rule = load_pack("morgan").preset_name_rule
    fixed, why = preset_names.sanitize(out.stem, rule) if rule else (out.stem, [])
    if not why or not preset_names.in_preset_folder(out):
        return out
    renamed = out.with_name(fixed + out.suffix)
    print(f"warning: writing {renamed.name!r} instead of {out.name!r}: Morgan Amps Suite X refuses a preset file "
          f"name {'; '.join(why)}.", file=sys.stderr)
    return renamed


def value_problem(spec, stored: str):
    """(Pure.) Why the plugin can't hold a stored value, by the pack's kind, members and range, or None. Nothing is
    changed: a value is right or it is named."""
    # What it can't check, because the pack doesn't say what they may hold: the two room mics
    # (cabParameters/leftRoomMicType and rightRoomMicType: any whole number passes), and the IR paths and text fields
    # (cabParameters/leftChosenIRFilePath and rightChosenIRFilePath, /name, /version: anything passes).
    if spec is None:
        return "not a control of the pack"
    if spec.kind in ("path", "string"):
        return None
    if spec.kind == "switch" and spec.switch_encoding == "text":
        return None if stored in ("true", "false") else "not true or false"
    try:
        v = float(stored)
    except ValueError:
        return "not a number"
    if not math.isfinite(v):
        return "not a finite number"
    if spec.kind in ("enum", "switch"):
        if v != int(v) or (spec.members is not None and str(int(v)) not in spec.members):
            return "not one of its choices" + (f" ({', '.join(spec.members)})" if spec.members else "")
        return None
    lo, hi = (0.0, 1.0) if spec.kind in ("rotation", "fraction") else (spec.min, spec.max)
    if (lo is not None and v < lo) or (hi is not None and v > hi):
        return f"outside its range, {lo:g} to {hi:g}{' ' + spec.unit if spec.unit else ''}"
    return None


def write_preset(result: dict, out: pathlib.Path, name, template=None) -> list:
    """The picked settings (stored values) onto the amp's factory start. -> [(path, before, after)] changed.

    Every value is checked against the pack first (`value_problem`): with one the plugin can't hold, nothing is written.

    Written in the start's own layout: on an X-layout start a control X keeps under another key is written
    to that key, and one X has no switch for is checked against it, with a warning when they differ."""
    from packs import layout, set_by_plugin
    from packs.loader import load_pack

    pack = load_pack("morgan")
    bad = [f"{path} = {value!r}: {why}" for path, value in sorted(result["settings"].items())
           if (why := value_problem(pack.parameters.get(path), str(value)))]
    if bad:
        die("The run's preset has a value the plugin can't hold, so nothing was written:\n    " + "\n    ".join(bad)
            + "\n  Run the song again with a new --work; if it comes back, answer by research.")
    template = template or template_for(result["amp"], result["cls"])
    preset = build(parse_file(str(template)))
    amp = preset.by_path.get(("", "selectedAmp"))
    if amp is None or int(float(amp.value)) != int(result["select"]):
        die(f"{template.name} plays amp {amp and amp.value}, the model's answer amp {result['select']}.")
    present = {layout.path_of(m, k) for m, k in preset.by_path}
    followers = layout.followers(pack)
    changes, unwritten = [], []
    for path, value in sorted(result["settings"].items()):
        held = layout.holder(pack, path, present)
        if held is None:
            die(f"{path} is not in {template.name}; the answer and the start disagree.")
        stored = str(value)
        if held != path and path in followers:
            unwritten.append((path, held, stored))
            continue
        module, key = layout.split(held)
        param = preset.by_path[(module, key)]
        if stored != param.value:
            changes.append((held, param.value, stored))
            set_parameter(preset, module, key, stored)
    for path, held, stored in unwritten:
        now = preset.by_path[layout.split(held)].value
        if now != stored:
            print(f"warning: {path} = {stored} was not written: {template.name} is in the X layout, whose one "
                  f"{held} follows the left switch ({now}).", file=sys.stderr)
    if name:
        key = next((k for k in ("name", "presetNameProp") if ("", k) in preset.by_path), None)
        if key:
            set_parameter(preset, "", key, str(name))
    key = next((k for k in ("name", "presetNameProp") if ("", k) in preset.by_path), None)
    if key and pack.preset_name_rule:          # Morgan X refuses some names (packs/preset_names.py)
        from packs import preset_names

        current = preset.by_path[("", key)].value
        fixed, why = preset_names.sanitize(current, pack.preset_name_rule)
        if why:
            set_parameter(preset, "", key, fixed)
            print(f"warning: the name {current!r} becomes {fixed!r}: {pack.display_name} refuses a preset name "
                  f"{'; '.join(why)}.", file=sys.stderr)
    out.parent.mkdir(parents=True, exist_ok=True)
    write_file(str(out), preset.tokens)
    held = {layout.path_of(*k): p.value for k, p in preset.by_path.items()}
    for note in {r["check"] for r in pack.set_by_plugin.values()} & set(set_by_plugin.settle(pack, held, held, held)[1]):
        print(f"note: {note}.", file=sys.stderr)
    return changes


SELECTOR_LEVELS = {          # learn/product_path.select_window's fallbacks, as its `chosen_by` names them
    "steady and present": "where the guitar holds steady and sits within 12 dB of the mix",
    "steady only": ("where the guitar holds steady (none had it within 12 dB of the mix, so there may be little guitar "
                    "in it)"),
    "none steady": "of all windows: none held the guitar steady, so read it with care",
}


def window_how(w: dict, asked=None) -> str:
    """How the window was chosen, with the selector's fallback level when it used one. `asked`: the folder's asked.json,
    which tells a window the script named near the track's ends (`near_window`)."""
    if asked and asked.get("near_start") is not None:
        from learn import product_path as PP

        part = asked.get("part")
        where = f"in the part {part[0]:.1f}-{part[1]:.1f} s from {asked.get('part_from')}" if part else \
            "over the whole song (no part named)"
        care = "; the guitar does not hold steady in it" if (w.get("window") or {}).get("steady") is False else ""
        if weak_guitar(w):
            care += "; the guitar sits more than 12 dB under the mix, so there may be little guitar in it"
        if PP.EDGE_S <= w["start_s"] <= w["duration_s"] - PP.EDGE_S - PP.WINDOW_S:
            return f"the only 10-s window {where}{care}"
        return (f"the window farthest from the track's ends {where}, where every 10-s window comes within {PP.EDGE_S:g} s "
                f"of the track's start or end, so check it for a fade or an ending{care}")
    if w.get("chosen_by") == "given":
        return "given"
    how = str(w.get("chosen_by", ""))
    level = next((v for k, v in SELECTOR_LEVELS.items() if how.endswith(k)), None)
    if level is None:
        return how or "chosen by the model path"
    if str(w.get("part_from", "")).startswith("the whole song"):
        return f"the most typical window {level}, over the whole song (no part named)"
    a, b = w["part_s"]
    return f"the most typical window {level}, in the part {a:.1f}-{b:.1f} s from {w.get('part_from')}"


def delay_line(d: dict) -> str:
    if not d["on"]:
        return f"Delay reader: heard none (vote {d['vote']:.2f}); the delay is left to the song research"
    return (f"Delay reader: on (vote {d['vote']:.2f}), {d['time_ms']:.0f} ms ({d['time_from']}), mix {d['mix']:.2f} "
            f"and feedback {d['feedback']:.2f} from {d['mix_feedback_from']}")


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--song", help="the audio file of the song: WAV, FLAC, AIFF, Ogg or MP3 (.m4a and .aac must be "
                                   "converted first; the script says how)")
    ap.add_argument("--cls", choices=("clean", "crunch"), help="the part's class, from the song research")
    ap.add_argument("--part", type=float, nargs=2, metavar=("START", "END"), default=None,
                    help="the part's span in seconds (named by the user, or from research); the most typical steady "
                         "10-s window inside it is read. Without --part or --start, the whole song is searched")
    ap.add_argument("--part-from", default="research", help="where --part came from: 'the user' or 'research'")
    ap.add_argument("--version", choices=VERSIONS, default="stem",
                    help="what the separator reads: both channels (stem, the default), the centre only (stem_C), "
                         "one channel (stem_L, stem_R), the side (stem_S), or the stereo pair then its centre "
                         "(xlst_mdxc, for a centred part); the model's mix stays the full mix")
    ap.add_argument("--start", type=float, default=None,
                    help="force the window's start, in seconds (no steadiness check); prefer --part")
    ap.add_argument("--work", type=pathlib.Path, required=True, help="a folder for the stages' files")
    ap.add_argument("--out", type=pathlib.Path, required=True, help="the preset to write")
    ap.add_argument("--name", help="the preset's name")
    ap.add_argument("--delay-reader", action="store_true",
                    help="also read the delay from the song (a candidate; the real-song test's third arm)")
    ap.add_argument("--delay-mix", type=float, help="the delay mix from the song research, 0-1 (with --delay-feedback)")
    ap.add_argument("--delay-feedback", type=float, help="the delay feedback from the song research, 0-1 (with --delay-mix)")
    ap.add_argument("--delay-source", default="the song research", help="where the delay mix and feedback came from")
    ap.add_argument("--route", choices=ROUTE_CHOICES, default="auto",
                    help="auto (default): the rebuild route on both classes (brd-rebuild for clean, brd-dyn for "
                         "crunch); model: brd-model's preset on either class; rebuild: the rebuild route")
    ap.add_argument("--force", action="store_true", help="overwrite --out")
    ap.add_argument("--write-only", action="store_true",
                    help="write from WORK_DIR (route.json's preset on the rebuild route, else preset.json); "
                         "run nothing")
    return ap


def run(args) -> None:
    args.work = args.work.expanduser().resolve()      # the stages run from the plugin root, not the caller's folder
    out = installed_path(args.out.expanduser().resolve())
    if args.song:
        args.song = pathlib.Path(args.song).expanduser().resolve()
    if out.exists() and not args.force:
        die(f"--out already exists: {out}\n  Pass --force to overwrite it, or choose a different path.")
    if args.part is not None and args.start is not None:
        die("Pass --part or --start, not both.")
    if args.part is not None and args.part[1] - args.part[0] < 10 - SAME_S:
        die("--part must span at least 10 s, the window the model reads; for a shorter section pass --start with the "
            "second it begins at, at least 10 s before the file's end.")
    if (args.delay_mix is None) != (args.delay_feedback is None):
        die("Pass --delay-mix and --delay-feedback together (the song research's pair), or neither for the default.")
    if args.delay_mix is not None and not args.delay_reader:
        die("--delay-mix and --delay-feedback go with --delay-reader.")
    if args.delay_mix is not None and not (0 <= args.delay_mix <= 1 and 0 <= args.delay_feedback <= 1):
        die("--delay-mix and --delay-feedback are 0 to 1 (0.3 for 30%).")
    if args.route == "rebuild" and (args.version != HEARD_VERSION or args.delay_reader):
        die("--route rebuild runs only on --version stem and without --delay-reader (the rebuild route was heard on "
            "that alone).")
    times, canary = {}, None
    if not args.write_only:
        if not args.song or not args.cls:
            die("--song and --cls are required unless --write-only.")
        if not ADOPTED.exists():
            die(f"Audio matching needs the model's data ({ADOPTED}): set this Mac up with `{SETUP} status`, then "
                f"`plan` and `install`; or answer by research instead.")
        args.work.mkdir(parents=True, exist_ok=True)
        times = run_stages(args)
    result = json.loads((args.work / "preset.json").read_text())
    window = json.loads((args.work / "window.json").read_text())
    if args.cls and args.cls != result["cls"]:
        die(f"{args.work} holds a {result['cls']} preset, not {args.cls}; use a new --work.")
    if not args.write_only:
        canary = run_canary(args, times)
    chosen = choose_preset(args, result, window, not args.write_only, times)
    result = chosen["result"]
    delay = None
    if args.delay_reader:
        p = args.work / "delay.json"
        if not p.exists():
            die(f"--delay-reader: {p} is missing; run without --write-only first.")
        delay = json.loads(p.read_text())
        check_delay(args, delay, p)
        if delay["amp"] != result["amp"]:
            die(f"{p} was read for {delay['amp']}, the pick is {result['amp']}.")
        result = {**result, "settings": {**result["settings"], **delay["settings"]}}
    changes = write_preset(result, out, args.name)
    if not args.write_only:
        write_run_log(args, chosen, times, canary)
    g = result["output_gain"]
    print(f"\n{chosen['line']}")
    print(f"Amp: {result['amp']} ({result['cls']}); distances "
          + ", ".join(f"{a} {d:.4f}" for a, d in sorted(result["distances"].items(), key=lambda kv: kv[1])))
    sep = VERSION_NAMES[window["version"]] if window.get("version") in VERSION_NAMES else "a version not recorded"
    print(f"Window: {window['start_s']:.1f} s ({window_how(window, read_asked(args.work))}); separated from {sep}")
    if chosen["route"] == "rebuild":
        moved = sum(result["settings"][k] != chosen["model"]["settings"][k] for k in result["settings"])
        gate = ("the model's" + (f" ({', '.join(chosen['gate_changed'])} reset)" if chosen["gate_changed"] else "")
                if GATE_FROM[result["cls"]] == "model" else "the search's own, as heard")
        print(f"Search: {chosen['renders']} renders; {moved} setting(s) moved from the model's preset; the noise gate "
              f"is {gate}")
    if chosen.get("warning"):
        print(f"Warning: {chosen['warning']}")
    silent = silent_renders(args.work)
    if silent:
        print(f"Warning: {silent_warning(silent, result['amp'] if chosen.get('level') is None else None)}")
    print(f"Output gain: {g['from']:+.1f} -> {g['to']:+.1f} dB" + (f" (clamped, {g['shortfall']:+.1f} dB short)"
                                                                   if g["shortfall"] else ""))
    if chosen["route"] == "rebuild" and chosen.get("level") is None:
        print(OLD_ROUTE_LEVEL)
    if chosen["route"] == "rebuild" and not chosen.get("tame"):
        print(OLD_ROUTE_TAME)
    if chosen.get("old_placement"):
        print(OLD_PLACEMENT)
    if delay is not None:
        print(delay_line(delay))
    if canary is not None:
        print(canary_line(canary))
        if canary.get("same_as_release") is False:
            print(f"Warning: {DRIFTED}.")
    if times:
        print("Stages: " + ", ".join(f"{k} {v if isinstance(v, str) else f'{v:.0f} s'}" for k, v in times.items()))
    print(f"{len(changes)} value(s) changed against {template_for(result['amp'], result['cls']).name}")
    print(f"Wrote {out}")



def main() -> None:
    guarded(lambda: run(build_parser().parse_args()))


if __name__ == "__main__":
    main()
