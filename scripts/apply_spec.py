"""
Apply a HUMAN-valued parameter spec to a template preset.

    apply_spec.py --template IN.xml --spec SPEC.json --out OUT.xml [--strip-irs]

Values in the spec are HUMAN values, translated to the binary's stored encoding
using each parameter's `kind` in the pack manifest (packs/<id>/manifest.json):

    {
      "name": "Hotel California Lead",
      "parameters": [
        {"module": "",         "key": "selectedAmp",  "value": "SW50R"},
        {"module": "sw50rAmp", "key": "sw50rVolume",  "value": 62},
        {"module": "delay",    "key": "delayActive",  "value": true},
        {"module": "delay",    "key": "delayTime",    "value": 480}
      ]
    }

`rotation` controls are percent of rotation (0-100); `fraction` controls use
0.0-1.0 directly; everything else uses the unit the plugin shows. The full table
lives in reference/preset-spec.md — one copy, so it cannot drift from what the
code does.

A time or rate value may be given as a note division instead of a number, so a
recipe stays correct at any tempo:

    {"module": "delay", "key": "delayTime", "value": {"note": "1/8 dotted",
                                                      "bpm": 120}}   -> 375 ms

Escape hatch: "raw": true writes the value as the literal stored string,
bypassing translation and validation. Use only for IR file paths.

Illegal values abort with a message and a non-zero exit; the output file is
only written once every override has been validated.

Specs and recipes name controls the way the pack declares them, whichever layout
the template is in. A Morgan Amps Suite X template keeps one `cabStereo` where the
pack has `leftCabStereo` and `rightCabStereo`: the left one is written to it, and
the right one, which X has no switch for, is checked against it and never written
(`packs/layout.py`, the manifest's `x_layout`).

The X plugins set cab stereo themselves when a preset changes the doubler. A spec that
changes the doubler and says nothing of stereo gets stereo written to the doubler's new
value, and one that asks for the doubler on with stereo off gets stereo on, with a
warning (`packs/set_by_plugin.py`, the manifest's `set_by_plugin`).
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
from typing import Optional

# The plugin's own modules live beside this script, so the root is always
# derivable from __file__ — no environment variable needed, nothing to go stale.
PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN_ROOT))
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

from _cli import die, guarded, resolve_pack
from format.parser import parse_file
from format.structured import build, set_parameter
from format.translate import describe
from format.writer import write_file
from packs import layout, set_by_plugin
from packs.loader import load_pack
from packs.recipes import (
    amp_prefix_for,
    get_recipe,
    load_recipes,
    resolve_value,
    selected_amp_in,
    stack,
)


def main() -> None:
    ap = argparse.ArgumentParser(
        description="Apply a human-valued parameter spec to a template preset."
    )
    ap.add_argument("--template", help="existing .xml preset to clone")
    ap.add_argument("--spec", help="JSON file with parameter overrides")
    ap.add_argument(
        "--recipe",
        action="append",
        default=[],
        metavar="LAYER/ID",
        help="stack a recipe from the pack, e.g. amp/sw50r-singing-lead. Repeatable; "
        "later recipes win, and --spec is applied last so it can override them.",
    )
    ap.add_argument(
        "--bpm",
        type=float,
        help="tempo for recipes that carry a note division (e.g. a quarter-note delay)",
    )
    ap.add_argument("--name", help="new preset name (overrides spec.name)")
    ap.add_argument("--out", help="output .xml path")
    ap.add_argument("--pack", help="plugin pack id (default: detect from the template)")
    ap.add_argument(
        "--strip-irs",
        action="store_true",
        help="clear custom IR paths so the preset uses internal mics (portable)",
    )
    ap.add_argument(
        "--allow-out-of-range",
        action="store_true",
        help="downgrade declared-range violations from an error to a warning",
    )
    ap.add_argument(
        "--force",
        action="store_true",
        help="overwrite --out if it already exists",
    )
    ap.add_argument(
        "--dry-run",
        action="store_true",
        help="validate and print the before/after diff without writing --out",
    )
    ap.add_argument(
        "--list-recipes",
        action="store_true",
        help="print every available recipe with what it is for, and exit",
    )
    args = ap.parse_args()

    if args.list_recipes:
        list_recipes(args.pack)
        return

    run(args)


def list_recipes(pack_id: Optional[str]) -> None:
    """Print the recipe catalogue. The only other discovery path was guessing."""
    pack = load_pack(pack_id) if pack_id else load_pack()
    for layer, group in load_recipes(pack.pack_id).items():
        print(f"\n{layer}")
        width = max(len(rid) for rid in group)
        for rid, recipe in group.items():
            print(f"  {rid:<{width}}  {recipe.use_when}")


def run(args) -> None:
    if not args.template:
        die("--template is required (it is the preset the writer clones).")
    if not args.out:
        die("--out is required (where to write the result).")
    template = pathlib.Path(os.path.expanduser(args.template))
    out = pathlib.Path(os.path.expanduser(args.out))

    # --- guards ---------------------------------------------------------
    # These run for --dry-run too. A preview that reports success where the real
    # run would refuse to write is a preview that lies.
    if not template.exists():
        die(f"Template not found: {template}")
    if template.resolve() == out.resolve():
        die(
            f"--out is the same file as --template ({template}).\n"
            f"  Editing never overwrites its input; choose a different --out."
        )
    if out.exists() and not args.force:
        die(
            f"--out already exists: {out}\n"
            f"  Pass --force to overwrite it, or choose a different path."
        )

    if not args.spec and not args.recipe:
        die("Nothing to apply. Pass --spec, --recipe, or both.")

    spec = read_spec(pathlib.Path(args.spec)) if args.spec else {}
    tokens = parse_file(str(template))
    preset = build(tokens)

    pack = resolve_pack(args.pack, preset.file_header, template)

    # Recipes first, the hand-written spec last, so an explicit override always
    # beats a recipe default.
    entries = list(spec.get("parameters", []))
    if args.recipe:
        live = _amp_prefix(args, spec, pack, preset)
        stacked = stack(args.recipe, pack, live, pack_id=pack.pack_id)
        _refuse_other_amps(stacked, pack, live, args.recipe, spec)
        entries = stacked + entries

    # --- name -----------------------------------------------------------
    changes: list[tuple[str, str, str]] = []
    new_name = args.name or spec.get("name")
    if new_name:
        before = preset.preset_name
        name_key = next(
            (key for key in ("name", "presetNameProp") if ("", key) in preset.by_path),
            None,
        )
        if name_key is None:
            die(
                "This template has no writable preset-name field.\n"
                "  Omit --name or inspect the template with show.py."
            )
        set_parameter(preset, "", name_key, str(new_name))
        changes.append(("name", before, str(new_name)))

    # --- IR stripping ---------------------------------------------------
    warnings: list[str] = []
    if args.strip_irs:
        for module, key, before, after in strip_custom_irs(preset, pack):
            # Report these the way every other row is reported, so a mic index
            # reads as "Custom IR -> Dynamic 57" rather than a bare integer.
            # Only a genuinely emptied path is "(cleared)".
            meta = pack.get(module, key)
            changes.append((
                f"{module}/{key}" if module else key,
                render(meta, before),
                "(cleared)" if after == "" else render(meta, after),
            ))
        if not pack.custom_ir:
            left = unstripped_irs(preset, pack)
            # Not silent: the flag asks for a portable preset, and a pack that
            # cannot say where its IRs live leaves every path the template had.
            warnings.append(
                f"--strip-irs stripped nothing: {pack.display_name} declares no "
                f"custom-IR mapping (`custom_ir` in "
                f"packs/{pack.pack_id}/manifest.json), so nothing here knows which "
                f"mic to fall back to."
                + ("" if not left else
                   " These still point at files or at Custom IR:\n"
                   + "\n".join(f"    {path} = {value}" for path, value in left)
                   + "\n  Tell the user, or set them by hand in a --spec.")
            )

    # --- parameter overrides --------------------------------------------
    present = {layout.path_of(m, k) for m, k in preset.by_path}
    followers = layout.followers(pack)
    unwritten: list[tuple[str, str, str]] = []   # (control, its X key, stored value)
    template_values = {layout.path_of(*k): p.value for k, p in preset.by_path.items()}
    asked: set[str] = set()                      # the file's keys the entries set
    for i, entry in enumerate(entries):
        module, key, human = read_entry(entry, i)
        display = f"{module}/{key}" if module else key
        held = layout.holder(pack, layout.path_of(module, key), present)

        if held is None:
            die(
                f"{display} is not present in this template.\n"
                f"  The writer clones a template and mutates existing values; it "
                f"cannot add parameter slots.\n"
                f"  Run show.py on the template to see what it contains."
            )
        control = (module, key)
        if held != layout.path_of(module, key):
            # An X-layout template: the control lives under X's own key.
            module, key = layout.split(held)
            display = f"{module}/{key}" if module else key
        param = preset.by_path[(module, key)]

        if entry.get("raw"):
            # `raw` skips translation and range checks, not the read-only guard:
            # bypassing validation on an IR path is the point, corrupting the
            # format-version field is not.
            spec_meta = pack.get(*control)
            if spec_meta is not None and not spec_meta.writable:
                die(
                    f"{display} is marked read-only in the manifest and must not "
                    f"be written, with or without \"raw\"."
                )
            stored = str(human)
        else:
            spec_meta = pack.require(*control)
            human = resolve_value(human, spec_meta, args.bpm)
            stored = pack.to_stored(
                spec_meta, human, args.allow_out_of_range, warnings
            )

        if layout.path_of(*control) in followers and control != (module, key):
            # X has no switch of its own for this one: checked once every value is in.
            unwritten.append((layout.path_of(*control), held, stored))
            continue
        if stored != param.value:
            spec_meta = pack.get(*control)
            changes.append(
                (display, render(spec_meta, param.value), render(spec_meta, stored))
            )
        set_parameter(preset, module, key, stored)
        asked.add(held)

    # What the plugin sets itself when the doubler changes, written as it will hold it.
    also, said = set_by_plugin.settle(
        pack, template_values,
        {layout.path_of(*k): p.value for k, p in preset.by_path.items()}, asked)
    warnings.extend(said)
    for held, (stored, switch) in also.items():
        module, key = layout.split(held)
        spec_meta = pack.get(module, key)
        changes[:] = [c for c in changes if c[0] != held]
        if stored != template_values[held]:
            changes.append((held, render(spec_meta, template_values[held]),
                            f"{render(spec_meta, stored)}  (set with {switch}, as the plugin does)"))
        set_parameter(preset, module, key, stored)

    for control, held, stored in unwritten:
        if held in also:
            continue                             # settled and said above
        now = preset.by_path[layout.split(held)].value
        if now != stored:
            first = next(m[0] for x, m in layout.merged(pack).items() if x == held)
            warnings.append(
                f"{control} = {stored} was not written: this template is in the X "
                f"layout, whose one {held} follows {first} ({now})."
            )
    warnings.extend(legacy_stereo_warnings(preset, pack, present))
    out = enforce_preset_name(preset, pack, out, changes, warnings, args.force)

    # --- report ---------------------------------------------------------
    for w in warnings:
        print(f"warning: {w}", file=sys.stderr)

    if changes:
        width = max(len(path) for path, _, _ in changes)
        print(f"{len(changes)} change(s) against {template.name}:")
        for path, before, after in changes:
            print(f"  {path:<{width}}  {before}  ->  {after}")
    else:
        print(f"No changes against {template.name}.")

    if args.dry_run:
        print("\nDry run — nothing written.")
        return

    out.parent.mkdir(parents=True, exist_ok=True)
    write_file(str(out), preset.tokens)
    print(f"\nWrote {out}")


def enforce_preset_name(preset, pack, out, changes, warnings, force=False):
    """Keep the stored name, and the file name in a plugin's preset folder, inside what the plugin accepts.

    The X editions refuse names outside their rule (`preset_name_rule`, packs/preset_names.py) with a dialog at
    start-up and never use the preset, so the nearest accepted name is written instead, and said. A file name is
    only changed inside a plugin's preset folder, where the browser shows it.
    -> the path to write."""
    from packs import preset_names

    rule = pack.preset_name_rule
    if not rule:
        return out
    name_key = next((k for k in ("name", "presetNameProp") if ("", k) in preset.by_path), None)
    if name_key is not None:
        current = preset.by_path[("", name_key)].value
        fixed, why = preset_names.sanitize(current, rule)
        if why:
            set_parameter(preset, "", name_key, fixed)
            changes[:] = [c for c in changes if c[0] != "name"]
            changes.append(("name", repr(current), fixed))
            warnings.append(f"the name {current!r} becomes {fixed!r}: {pack.display_name} refuses "
                            f"a preset name {'; '.join(why)} (4 to 35 characters of letters, digits, "
                            f"spaces and {rule['specials']}).")
    stem_fixed, why = preset_names.sanitize(out.stem, rule)
    if not why or not preset_names.in_preset_folder(out):
        return out
    renamed = out.with_name(stem_fixed + out.suffix)
    if renamed.exists() and not force:
        die(f"--out becomes {renamed} ({pack.display_name} refuses the file name {out.name!r}: "
            f"{'; '.join(why)}), which already exists.\n  Pass --force, or choose another name.")
    warnings.append(f"writing {renamed.name!r} instead of {out.name!r}: {pack.display_name} refuses a preset "
                    f"file name {'; '.join(why)}.")
    return renamed


def legacy_stereo_warnings(preset, pack, present) -> list:
    """A cab stereo switch on, in a template that has the original edition's layout.

    The X edition loads such a file as a legacy preset and keeps the switch as written
    (docs/masx-only-plan.md, Phase 3: both on loaded on and re-saved as cabStereo
    true). Said anyway, so the file's layout is never a surprise; every shipped sample
    has them off, and a factory preset of the X edition carries X's own layout."""
    if not layout.merged(pack) or layout.is_x_file(pack, present):
        return []
    on = sorted(m for members in layout.merged(pack).values() for m in members
                if (param := preset.by_path.get(layout.split(m))) is not None
                and param.value == "true")
    if not on:
        return []
    return [f"{', '.join(on)} on, in a template with the original edition's layout. "
            f"{pack.display_name} loads such a file with its cab stereo switch as written "
            f"(checked 2026-12-05: both switches on loaded as cabStereo on, and re-saved as "
            f"cabStereo=\"true\"); a template from the X edition's own presets keeps X's "
            f"layout."]


def _refuse_other_amps(entries, pack, live, refs, spec) -> None:
    """Stop when a recipe is for another amp than the one the preset will use.

    Such settings land on an amp the preset doesn't use, so they change nothing you
    hear: `dry/pr12` on an SW50R preset would zero the idle PR12's spring and leave the
    live SW50R's spring wet, with no error. Two checks: a recipe tagged for an amp
    (`for_amp`, the dry recipes) must match the live amp; and no recipe may write
    another amp's own modules (`pr12Amp`, `pr12EQ`). The one exception is a spec that
    deliberately switches away from the amp an amp recipe selected: the settings the
    recipes made for that amp are knowingly left behind, so that only warns.
    """
    if live is None:
        return
    names = {prefix: name for name, prefix in (pack.amp_modules or {}).items()}
    live_name = names.get(live, live)
    for ref in refs:
        made_for = get_recipe(ref, pack.pack_id).for_amp
        if made_for and amp_prefix_for(pack, made_for) != live:
            die(f"recipe {ref} is for {made_for} presets, but this preset's amp is "
                f"{live_name}: use {ref.split('/')[0]}/{ref.split('/', 1)[1].replace(made_for.lower(), live)} for it.")
    stray = sorted({(e["module"], e["key"]) for e in entries if isinstance(e, dict)
                    and any(e.get("module") in (f"{o}Amp", f"{o}EQ")
                            for o in names if o != live)})
    if not stray:
        return
    listed = ", ".join(f"{m}/{k}" for m, k in stray)
    chosen = selected_amp_in(refs, pack.pack_id)
    chosen = amp_prefix_for(pack, chosen) if chosen is not None else None
    spec_sets_amp = any(isinstance(e, dict) and e.get("key") == "selectedAmp"
                        for e in spec.get("parameters", []))
    if (spec_sets_amp and chosen not in (None, live)
            and all(m in (f"{chosen}Amp", f"{chosen}EQ") for m, _ in stray)):
        print(f"warning: the spec's amp ({live_name}) overrides the {names.get(chosen)} "
              f"the recipes selected; their settings for it ({listed}) won't be heard.",
              file=sys.stderr)
        return
    die(f"recipe {', '.join(refs)} writes another amp's settings ({listed}), but this "
        f"preset's amp is {live_name}: use that amp's recipes "
        f"(for the dry rule, dry/{live}).")


def _amp_prefix(args, spec, pack, preset):
    """Module prefix for the amp the finished preset will use.

    Order matters and matches the order values are applied: an explicit --spec
    wins, then whichever amp the recipe stack selects, then the template's
    current amp. Getting this wrong is silent — an {amp}EQ recipe resolved
    against the wrong amp writes to a module the live amp doesn't use, so the EQ
    simply does nothing.
    """
    for entry in spec.get("parameters", []):
        if isinstance(entry, dict) and entry.get("key") == "selectedAmp" and "value" in entry:
            return amp_prefix_for(pack, entry["value"])

    selected = selected_amp_in(args.recipe, pack.pack_id)
    if selected is not None:
        return amp_prefix_for(pack, selected)

    param = preset.by_path.get(("", "selectedAmp"))
    return amp_prefix_for(pack, param.value) if param else None


def render(spec, stored: str) -> str:
    """Human form of a stored value, for the change list."""
    if spec is None:
        return repr(stored)
    name = spec.member_name(stored)
    if name:
        return name
    try:
        return describe(spec.kind, stored, spec.unit)
    except (ValueError, OverflowError):
        # A "raw" write, or a template value that does not read as its kind.
        # The change list is a preview; it must not be what refuses the write.
        return repr(stored)



def read_spec(path: pathlib.Path) -> dict:
    if not path.exists():
        die(f"Spec file not found: {path}")
    try:
        spec = json.loads(path.read_text())
    except json.JSONDecodeError as e:
        die(f"Spec file {path} is not valid JSON: {e}")
    if not isinstance(spec, dict):
        die(f"Spec file {path} must contain a JSON object, got {type(spec).__name__}.")
    params = spec.get("parameters", [])
    if not isinstance(params, list):
        die(f"Spec file {path}: 'parameters' must be a list.")
    return spec


def read_entry(entry, index: int):
    where = f"parameters[{index}]"
    if not isinstance(entry, dict):
        die(f"{where} must be an object with 'module', 'key' and 'value'.")
    missing = [f for f in ("module", "key", "value") if f not in entry]
    if missing:
        die(
            f"{where} is missing {', '.join(repr(m) for m in missing)}.\n"
            f"  Each entry needs: "
            f'{{"module": "delay", "key": "delayMix", "value": 35}}\n'
            f"  Top-level parameters use an empty module: "
            f'{{"module": "", "key": "selectedAmp", "value": "PR12"}}'
        )
    return entry["module"], entry["key"], entry["value"]


def strip_custom_irs(preset, pack=None) -> list:
    """Clear custom IR file paths so the cab falls back to internal mics.

    Returns (module, key, before, after) for each field it changed. Which fields
    those are comes from the pack's `custom_ir` slots; with no pack given, the
    one the preset's own header names is used.

    A custom IR is an absolute path that only resolves on the machine that
    saved the preset. "No custom IR" is that field set to an empty string,
    byte-identical to how an IR-free preset stores it.

    Clearing the path is not enough on its own. The mic selector is what decides
    whether the cab plays a modelled mic or the file, and a preset that uses an
    IR holds it at "Custom IR". Clear only the path and the plugin is left
    showing `Custom IR / No File` — so the selector is moved back to the
    plugin's own default for that side whenever it was pointing at the file.
    The X editions store a third field, `flag`, saying the side plays a file: it
    goes to "false", which is how every IR-free X preset holds it.
    """
    if pack is None:
        from packs.loader import detect_pack

        pack = detect_pack(preset.file_header)
        if pack is None:
            return []
    changed = []
    for slot in pack.custom_ir:
        module, _, key = slot["path"].rpartition("/")
        param = preset.by_path.get((module, key))
        if param is not None and param.value != "":
            before = param.value
            set_parameter(preset, module, key, "")
            changed.append((module, key, before, ""))

        module, _, key = slot["selector"].rpartition("/")
        mic = preset.by_path.get((module, key))
        if mic is not None and _same_index(mic.value, slot["custom"]):
            before = mic.value
            set_parameter(preset, module, key, slot["default"])
            changed.append((module, key, before, slot["default"]))

        module, _, key = slot.get("flag", "").rpartition("/")
        flag = preset.by_path.get((module, key))
        if flag is not None and flag.value == "true":
            set_parameter(preset, module, key, "false")
            changed.append((module, key, "true", "false"))
    return changed


def unstripped_irs(preset, pack) -> list:
    """The IR-looking fields a pack with no `custom_ir` mapping left alone.

    Every non-empty `path` field, and every selector sitting on a member named
    "Custom IR". Listed rather than cleared: without a declared mapping there is
    no known default to fall back to, and a guessed one is a tone change nobody
    chose.
    """
    found = []
    for param in preset.parameters:
        spec = pack.get(param.module_path, param.key)
        if spec is None:
            continue
        shown = f"{spec.module}/{spec.key}" if spec.module else spec.key
        if spec.kind == "path" and param.value != "":
            found.append((shown, param.value))
        elif spec.kind == "enum" and spec.member_name(param.value) == "Custom IR":
            found.append((shown, "Custom IR"))
    return found


def _same_index(stored: str, index: str) -> bool:
    """Stored selectors are text ("10") or doubles ("16"); compare as numbers."""
    try:
        return float(stored) == float(index)
    except ValueError:
        return stored == index


if __name__ == "__main__":
    guarded(main)
