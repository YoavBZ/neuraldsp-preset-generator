"""(Pure.) The preset names the X editions accept, and the nearest one they accept.

Morgan Amps Suite X and Tone King Imperial MKII X refuse a preset whose name is shorter than 4 or longer than 35
characters, or holds a character other than letters, digits, spaces and `# % ( ) ~ ' - ^ _ $ ! { } @ &`: they show
an "Invalid Preset Name(s)" dialog at start-up and do not use the preset (checked in both apps, 2026-12-05). A pack
declares the rule in its manifest (`preset_name_rule`); the writers call `sanitize` on the name they store and, when
the file goes into a plugin's preset folder, on the file name the browser shows.
"""

from __future__ import annotations

import pathlib
import re
import unicodedata
from typing import Any, Dict, List, Mapping, Tuple

FILLER = "_"           # pads a name that is too short
REPLACEMENT = "-"      # stands in for a character the plugin refuses
FALLBACK = "Preset"    # for a name with nothing left in it


def _allowed(rule: Mapping[str, Any]) -> re.Pattern:
    return re.compile(r"[A-Za-z0-9 " + re.escape(rule["specials"]) + r"]")


def problems(name: str, rule: Mapping[str, Any]) -> List[str]:
    """Why the plugin would refuse `name`, or [] if it would not."""
    found = []
    if len(name) < rule["min"]:
        found.append(f"shorter than {rule['min']} characters")
    if len(name) > rule["max"]:
        found.append(f"longer than {rule['max']} characters")
    allowed = _allowed(rule)
    bad = sorted({c for c in name if not allowed.fullmatch(c)})
    if bad:
        found.append("characters it does not accept: " + " ".join(repr(c) for c in bad))
    return found


def sanitize(name: str, rule: Mapping[str, Any]) -> Tuple[str, List[str]]:
    """(the nearest name the plugin accepts, why it changed). Accented letters lose their accents, every other
    refused character becomes `-` (runs collapsed), the result is trimmed to the maximum and padded with `_` to the
    minimum. A name the plugin accepts comes back unchanged."""
    why = problems(name, rule)
    if not why:
        return name, []
    allowed = _allowed(rule)
    plain = unicodedata.normalize("NFKD", name)
    out = []
    for c in plain:
        if unicodedata.combining(c):
            continue
        out.append(c if allowed.fullmatch(c) else REPLACEMENT)
    text = re.sub(re.escape(REPLACEMENT) + "{2,}", REPLACEMENT, "".join(out)).strip()
    if not text.strip(REPLACEMENT + " "):
        text = FALLBACK
    text = text[:rule["max"]].rstrip()
    if len(text) < rule["min"]:
        text = text + FILLER * (rule["min"] - len(text))
    return text, why


def in_preset_folder(path: pathlib.Path) -> bool:
    """Whether `path` is inside a Neural DSP plugin's preset folder (where the browser shows its file name)."""
    parts = pathlib.Path(path).expanduser().parts
    return any(parts[i] == "Neural DSP" and i > 0 and parts[i - 1] in ("Presets", "Documents")
               for i in range(len(parts)))


def validate(rule: Dict[str, Any]) -> List[str]:
    """Problems with a manifest's `preset_name_rule`."""
    if not isinstance(rule, dict):
        return ["preset_name_rule must be an object"]
    issues = []
    if not (isinstance(rule.get("min"), int) and isinstance(rule.get("max"), int) and 0 < rule["min"] <= rule["max"]):
        issues.append("preset_name_rule needs integer min <= max")
    if not isinstance(rule.get("specials"), str):
        issues.append("preset_name_rule needs its specials as a string")
    return issues
