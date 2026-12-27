"""(Pure.) Controls a plugin moves itself when a preset changes a switch, from the manifest's `set_by_plugin` block.

Morgan X and Tone King X set cab stereo to the doubler's new value when a preset changes the doubler and leaves
stereo as it was (docs/measuring-against-the-plugin.md, "Cab stereo follows the doubler"). A file that turns the
doubler on and keeps the template's stereo off so plays differently from what it says. `settle` writes such a
control as the plugin will hold it.

The block: {switch: {"controls": [...], "why": ..., "check": ...}}, in the pack's control names. `why` is said when
an asked value can't be loaded; `check` when the finished preset can come up different after another preset.
"""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Mapping, Tuple

from packs import layout


def is_on(stored: Any) -> bool:
    return str(stored).strip().lower() in ("true", "1", "1.0")


def _like(stored: str, on: bool) -> str:
    """On or off, spelled the way `stored` is."""
    words = str(stored).strip().lower() in ("true", "false")
    return ("true" if on else "false") if words else ("1" if on else "0")


def settle(pack, before: Mapping[str, str], after: Mapping[str, str],
           asked: Iterable[str]) -> Tuple[Dict[str, Tuple[str, str]], List[str]]:
    """What to write besides what was asked, and what to say. -> ({path in the file: (stored value, the switch)}, warnings).

    before, after: {path: stored value} of the template and of the preset with the asked values in. asked: the
    file's paths the spec set. A control nobody asked for moves only when its switch does. An asked "off" that the
    plugin can't load is written on when the spec sets the switch on too; with the switch left alone, it is
    written as asked, and said."""
    asked, write, said = set(asked), {}, []
    for switch, rule in pack.set_by_plugin.items():
        held = layout.holder(pack, switch, after)
        if held is None:
            continue
        on = is_on(after[held])
        keys = sorted({k for c in rule["controls"] if (k := layout.holder(pack, c, after)) is not None})
        wrong = [k for k in keys if is_on(after[k]) != on]
        if not wrong:
            continue
        shown = ", ".join(wrong)
        if not asked & set(keys):
            if is_on(before[held]) != on:
                write.update({k: (_like(after[k], on), held) for k in wrong})
        elif not on:
            said.append(rule["check"])
        elif held in asked:
            write.update({k: (_like(after[k], True), held) for k in wrong})
            said.append(f"{shown} is written on, not off as asked: {rule['why']}.")
        else:
            said.append(f"{shown} is written off as asked, but will play on: {rule['why']}.")
    return write, said


def validate(block: Any, params: Mapping[str, Any]) -> List[str]:
    """Problems with a manifest's `set_by_plugin`, against its declared parameters."""
    if not isinstance(block, dict):
        return ["set_by_plugin must be an object"]
    issues = []
    for switch, rule in block.items():
        if switch == "note":
            continue
        if switch not in params or params[switch].kind != "switch":
            issues.append(f"set_by_plugin: {switch} is not a declared switch")
        if not isinstance(rule, dict) or set(rule) != {"controls", "why", "check"}:
            issues.append(f"set_by_plugin: {switch} needs `controls`, `why` and `check`")
            continue
        if not isinstance(rule["controls"], list) or not rule["controls"]:
            issues.append(f"set_by_plugin: {switch} lists no controls")
            continue
        issues += [f"set_by_plugin: {c} is not a declared control" for c in rule["controls"] if c not in params]
        issues += [f"set_by_plugin: {switch} has no `{k}` text" for k in ("why", "check")
                   if not (isinstance(rule[k], str) and rule[k].strip())]
    return issues
