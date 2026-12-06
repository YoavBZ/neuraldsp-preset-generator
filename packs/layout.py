"""(Pure.) An X edition's preset layout, read and written in the control names its pack declares.

Morgan Amps Suite X keeps the original's controls under the original's names, but for three things:
one `cabStereo` switch where the original has `leftCabStereo` and `rightCabStereo`; two `*IsCustomIR`
flags the original lacks; and browser tags, each a top-level `value`. The Morgan pack keeps the
original's names, because every recipe, search dimension and model answer is written in them. This
module is the one place that maps them to and from an X-layout file or an X plugin's live state, from
the manifest's `x_layout` block:

- `audio_unit_subtypes`: the plugins whose live state is in this layout (the renderer folds edits for
  these, and for no other);
- `merged`: {an X key: [the pack's controls it stands for]}. X follows the first one: through the
  board's mono render on the original, (left true, right false) rendered bit-identical to (true, true),
  and X with cabStereo on matched (true, false) at -50 dB (2026-12-05). The others are read from the X
  key and never written;
- `not_controls`: keys a file may hold that are not controls of the pack (tags, flags), skipped on read.

A legacy-layout file (one that holds the pack's own keys) passes through unchanged.

Paths are "module/key", with "/key" for a top-level key, as the manifest spells them.
"""

from __future__ import annotations

from typing import Any, Dict, FrozenSet, Iterable, List, Optional, Sequence, Tuple


def path_of(module: str, key: str) -> str:
    """("module", "key") as the manifest spells it: "module/key", or "/key" at the top level."""
    return f"{module}/{key}"


def split(path: str) -> Tuple[str, str]:
    module, _, key = path.rpartition("/")
    return module, key


def _block(pack) -> Dict[str, Any]:
    return getattr(pack, "x_layout", None) or {}


def subtypes(pack) -> FrozenSet[str]:
    """The Audio Unit subtypes whose live state is in this layout."""
    return frozenset(_block(pack).get("audio_unit_subtypes", ()))


def merged(pack) -> Dict[str, Tuple[str, ...]]:
    """{X key: (the pack's controls it stands for, the one X follows first)}."""
    return {k: tuple(v) for k, v in (_block(pack).get("merged") or {}).items()}


def not_controls(pack) -> FrozenSet[str]:
    return frozenset(_block(pack).get("not_controls", ()))


def followers(pack) -> FrozenSet[str]:
    """The merged controls X does not follow: read from their X key, never written to it."""
    return frozenset(m for members in merged(pack).values() for m in members[1:])


def is_x_file(pack, present: Iterable[str]) -> bool:
    """Whether a file holding the paths `present` is in the X layout (it holds a merged X key)."""
    keys = set(merged(pack))
    return any(p in keys for p in present)


def holder(pack, path: str, present: Iterable[str]) -> Optional[str]:
    """The key in a file (its paths `present`) that holds the pack's control `path`, or None.

    The control's own key when the file has it (a legacy-layout file, or any control X did not
    rename); in an X-layout file, the X key a merged control is read from."""
    present = set(present)
    if path in present:
        return path
    for x_key, members in merged(pack).items():
        if path in members and x_key in present:
            return x_key
    return None


def canonical_items(pack, items: Iterable[Tuple[str, Any]]) -> List[Tuple[str, Any]]:
    """A file's (path, value) items in the pack's control names, in the file's order.

    A merged X key becomes every control it stands for, at its place in the file, unless the file
    also holds those controls (then the X key is dropped and the file's own keys stand); the
    `not_controls` keys are dropped; everything else passes through. A legacy-layout file is
    returned unchanged."""
    items = list(items)
    present = {p for p, _ in items}
    groups = merged(pack)
    skip = not_controls(pack)
    out: List[Tuple[str, Any]] = []
    for path, value in items:
        if path in skip:
            continue
        if path in groups:
            members = [m for m in groups[path] if m not in present]
            out.extend((m, value) for m in members)
            continue
        out.append((path, value))
    return out


def fold_edits(pack, edits: Sequence[Dict[str, Any]]) -> Tuple[List[Dict[str, Any]], List[str]]:
    """Edits [{"module", "key", "value"}] in the pack's names, as an X plugin's live state holds them.

    Every other edit is kept in order; then each merged X key is appended, set from the first of its
    controls. The other controls are dropped, with a warning when one differs from that value or
    comes without it (X has no switch of its own for it). -> (edits, warnings).
    Learn's `x_edits` (learn/morgan_edition.py) gives the same edits in the same order, but refuses
    a follower that comes alone."""
    groups = merged(pack)
    member_of = {m: x for x, members in groups.items() for m in members}
    kept: List[Dict[str, Any]] = []
    sides: Dict[str, Dict[str, str]] = {}
    for edit in edits:
        path = path_of(edit["module"], edit["key"])
        if path in member_of:
            sides.setdefault(member_of[path], {})[path] = str(edit["value"])
        else:
            kept.append(edit)
    warnings: List[str] = []
    for x_key, values in sides.items():
        first = groups[x_key][0]
        for other in groups[x_key][1:]:
            if other not in values:
                continue
            if first not in values:
                warnings.append(
                    f"{other} has no switch of its own on this plugin ({x_key} follows {first}), "
                    f"so it was not written")
            elif values[other] != values[first]:
                warnings.append(
                    f"{other}={values[other]} differs from {first}={values[first]}; this plugin "
                    f"has one {x_key}, which follows {first}")
        if first in values:
            module, key = split(x_key)
            kept.append({"module": module, "key": key, "value": values[first]})
    return kept, warnings


def validate(block: Dict[str, Any], declared: Iterable[str]) -> List[str]:
    """Problems with a manifest's `x_layout` block against its declared parameter paths."""
    declared = set(declared)
    problems = []
    if not isinstance(block, dict):
        return ["x_layout must be an object"]
    for x_key, members in (block.get("merged") or {}).items():
        if x_key in declared:
            problems.append(f"x_layout.merged: {x_key} is a declared parameter, not an X key")
        if not isinstance(members, list) or not members:
            problems.append(f"x_layout.merged: {x_key} stands for no controls")
            continue
        for m in members:
            if m not in declared:
                problems.append(f"x_layout.merged: {m} is not a declared parameter")
    for key in block.get("not_controls", ()):
        if key in declared:
            problems.append(f"x_layout.not_controls: {key} is a declared parameter")
    subs = block.get("audio_unit_subtypes", [])
    if not isinstance(subs, list) or not all(isinstance(s, str) and len(s) == 4 for s in subs):
        problems.append("x_layout.audio_unit_subtypes must be a list of four-character subtypes")
    return problems
