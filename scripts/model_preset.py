#!/usr/bin/env python3
"""Generate a Morgan preset from a song with the trained model (generate's model path, behind its flag).

    python scripts/model_preset.py --song SONG.mp3 --cls clean|crunch [--part START END | --start S] \
        [--version stem|stem_C|stem_L|stem_R|stem_S|xlst_mdxc] --work WORK_DIR --out OUT.xml [--name NAME]

Runs the model path's four stages (`learn/product_path.py`), each in the environment it needs:
  separate  the song's 10-s window and its separated guitar (msst-venv);
  answers   the adopted model's settings on each of the three amps (torch);
  render    each amp's answer through the class's two stock DIs, 12 renders (the main venv);
  pick      the amp whose renders sound closest to the song's guitar, and the output gain that plays it
            at the factory start's loudness (torch).
Then it writes the picked settings onto that amp's factory starting preset, from Morgan Amps Suite X's own
factory folder, in X's layout (the answer's two per-side cab stereo switches become X's one `cabStereo`,
which follows the left; packs/layout.py). Time effects stay off (but for
the delay reader's delay, below): the generate skill adds the song research's effects afterwards with apply_spec.

`--delay-reader` (off by default; the real-song test's third arm, a candidate) adds product_path's `delay` stage
(the main venv, zero renders): when it hears a delay it switches the delay on at the time it read, with the song
research's mix and feedback (`--delay-mix` and `--delay-feedback`, 0-1, together) or a declared 0.30/0.30 default.
When it hears none, the delay is left as research sets it.

Only on a machine with the model's data (`~/ndsp-presets`) and its environments. Interpreters can be
set with NDSP_MSST_PY, NDSP_TORCH_PY and NDSP_MAIN_PY. A stage whose output exists is not run again,
so a stopped run resumes with the same command; `--write-only` writes from an existing WORK_DIR.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import subprocess
import sys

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
DELAY_DEFAULT_FROM = "the declared default (no song research given)"   # product_path's record of the default
VERSIONS = ("stem", "stem_C", "stem_L", "stem_R", "stem_S", "xlst_mdxc")   # learn/product_path.VERSIONS
VERSION_NAMES = {"stem": "both channels", "stem_C": "the centre only", "stem_L": "the left channel",
                 "stem_R": "the right channel", "stem_S": "the side (L-R)",
                 "xlst_mdxc": "the stereo pair, then its centre kept (MDX23C)"}
STAGES = (("separate", "msst", "window.json"), ("answers", "torch", "answers.json"),
          ("render", "main", "renders.json"), ("pick", "torch", "preset.json"))


def main_python() -> pathlib.Path:
    """The main venv's interpreter: the nearest `.venv` at or above the plugin root."""
    for d in (PLUGIN_ROOT, *PLUGIN_ROOT.parents):
        p = d / ".venv/bin/python"
        if p.exists():
            return p
    die("No main .venv found at or above the plugin root (an installed copy has none): set NDSP_MAIN_PY to the "
        "repository's .venv/bin/python.")


def interpreters() -> dict:
    return {"msst": pathlib.Path(os.environ.get("NDSP_MSST_PY", TOOLS / "msst-venv/bin/python")),
            "torch": pathlib.Path(os.environ.get("NDSP_TORCH_PY", TOOLS / "demucs-venv/bin/python")),
            "main": pathlib.Path(os.environ["NDSP_MAIN_PY"]) if "NDSP_MAIN_PY" in os.environ else main_python()}


def stage_args(stage: str, args) -> list:
    """The stages run from the plugin root, so `run` resolves --song and --work first."""
    if stage == "separate":
        out = [str(args.song), "--out", str(args.work)] + (["--version", args.version] if args.version != "stem" else [])
        if args.start is not None:
            return out + ["--start", str(args.start)]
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


def run_stages(args) -> None:
    py = interpreters()
    for name, p in py.items():
        if not p.exists():
            die(f"The {name} interpreter is missing: {p}")
    done = args.work / "window.json"
    if done.exists():                     # a resumed run must be the same song and window
        w = json.loads(done.read_text())
        if pathlib.Path(w["song"]) != args.song or (
                args.start is not None and abs(float(w["start_s"]) - args.start) > 1e-6) or (
                args.part is not None and [float(x) for x in w.get("part_s") or []] != [float(x) for x in args.part]) or (
                w.get("version", "stem") != args.version):
            die(f"{args.work} holds another song, window, part or version ({w['song']} at {w['start_s']} s, part "
                f"{w.get('part_s')}, version {w.get('version', 'stem')}); use a new --work.")
    ans = args.work / "answers.json"
    if ans.exists() and json.loads(ans.read_text())["cls"] != args.cls:
        die(f"{args.work} was answered for another class; use a new --work.")
    for stage, env, marker in STAGES:
        if (args.work / marker).exists():
            continue
        cmd = [str(py[env]), "-m", "learn.product_path", stage, *stage_args(stage, args)]
        print(f"[{stage}] {' '.join(cmd)}", flush=True)
        if subprocess.run(cmd, cwd=PLUGIN_ROOT).returncode != 0:
            die(f"The {stage} stage failed; fix it and run the same command again to resume.")
    if args.delay_reader:
        run_delay(args, py)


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


def write_preset(result: dict, out: pathlib.Path, name, template=None) -> list:
    """The picked settings (stored values) onto the amp's factory start. -> [(path, before, after)] changed.

    Written in the start's own layout: on an X-layout start a control X keeps under another key is written
    to that key, and one X has no switch for is checked against it, with a warning when they differ."""
    from packs import layout
    from packs.loader import load_pack

    pack = load_pack("morgan")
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
    return changes


SELECTOR_LEVELS = {          # learn/product_path.select_window's fallbacks, as its `chosen_by` names them
    "steady and present": "where the guitar holds steady and sits within 12 dB of the mix",
    "steady only": "where the guitar holds steady (none had it within 12 dB of the mix)",
    "none steady": "of all windows: none held the guitar steady, so read it with care",
}


def window_how(w: dict) -> str:
    """How the window was chosen, with the selector's fallback level when it used one."""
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
    ap.add_argument("--song", help="the song file (any format the separator reads)")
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
    ap.add_argument("--force", action="store_true", help="overwrite --out")
    ap.add_argument("--write-only", action="store_true", help="write from WORK_DIR/preset.json, run nothing")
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
    if args.part is not None and args.part[1] - args.part[0] < 10:
        die("--part must span at least 10 s, the window the model reads.")
    if (args.delay_mix is None) != (args.delay_feedback is None):
        die("Pass --delay-mix and --delay-feedback together (the song research's pair), or neither for the default.")
    if args.delay_mix is not None and not args.delay_reader:
        die("--delay-mix and --delay-feedback go with --delay-reader.")
    if args.delay_mix is not None and not (0 <= args.delay_mix <= 1 and 0 <= args.delay_feedback <= 1):
        die("--delay-mix and --delay-feedback are 0 to 1 (0.3 for 30%).")
    if not args.write_only:
        if not args.song or not args.cls:
            die("--song and --cls are required unless --write-only.")
        if not ADOPTED.exists():
            die(f"The model path needs the model's data ({ADOPTED}); use the research path instead.")
        args.work.mkdir(parents=True, exist_ok=True)
        run_stages(args)
    result = json.loads((args.work / "preset.json").read_text())
    window = json.loads((args.work / "window.json").read_text())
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
    g = result["output_gain"]
    print(f"\nAmp: {result['amp']} ({result['cls']}); distances "
          + ", ".join(f"{a} {d:.4f}" for a, d in sorted(result["distances"].items(), key=lambda kv: kv[1])))
    print(f"Window: {window['start_s']:.1f} s ({window_how(window)}); separated from {VERSION_NAMES[window.get('version', 'stem')]}")
    print(f"Output gain: {g['from']:+.1f} -> {g['to']:+.1f} dB" + (f" (clamped, {g['shortfall']:+.1f} dB short)"
                                                                   if g["shortfall"] else ""))
    if delay is not None:
        print(delay_line(delay))
    print(f"{len(changes)} value(s) changed against {template_for(result['amp'], result['cls']).name}")
    print(f"Wrote {out}")


def main() -> None:
    guarded(lambda: run(build_parser().parse_args()))


if __name__ == "__main__":
    main()
