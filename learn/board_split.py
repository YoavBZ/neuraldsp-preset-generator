"""brd-split: brd-rebuild's search on one block of brd-model's preset (T-B of the next tracks; ledger `board`
`phase_board_split`, U0; the code units B1 and B2). The pure core: the two blocks, the variants' search spaces, the held
check, the variant screen's composites and its rule, and the declaration of the code.

The blocks (the next-tracks plan, T-B; its review's amendments 4 and 6):
- the gain block: the input gain, the amp's own knobs and switches (the `<amp>Amp` module), the pedals (the compressor
  and both drives, `knob_ceiling2.pedal_dims`) and the gate (`full_controls.gate_dims`);
- the linear block: everything after the amp: the amp's EQ (`<amp>EQ`: 9 bands and both filters) and the cab
  (`cabParameters`: both mics' position and distance, the right level and right-cab switch, the left cab, the rooms,
  the cabs' phase, the mic types).
C1a's step-1 space (`full_controls.c1a_space`) splits into the two with nothing left over (tested).

The variants:
- V1, the default: step 1 searches the linear block's part of C1a's space (the EQ and the cab's continuous dims and the
  right-cab switch); step 2 runs unchanged (C1b's rooms, then the mics and the EQ: linear only). The gain block is held
  at the start (brd-model's preset, the gate as `board_search_run.choose_start` sets it: the same sound).
- V1', the mirror: step 1 searches the gain block (input gain, the amp's knobs and switches, the pedals, the gate);
  the linear block is held; step 2 has nothing to search, so step 1's best is the answer (`board_search_run.stage`
  with step1_only and step1_answer, a budget of 200; amendment 4).
A restricted space always runs step 1's copy path, and the record says "copy" (amendment 9 d).

The variant screen (by the score; it only picks the variant; never a result): on the 14 searched crunch songs of the
board and the screen (brd-rebuild's two crunch fallbacks out, counted: amendment 3), two composites a song: brd-model's
sealed preset with brd-rebuild's linear block, and with brd-rebuild's gain block; each through the song's true DI
(2 renders), J0 against the true guitar on half B; per composite ln(J0 composite / J0 brd-model) on half B with its
90% delete-one-song jackknife. "Decided worse" (or "better"): the interval wholly above (below) zero and the mean at
+0.10 (-0.10) or beyond. The rule (amendment 4), in order: (1) linear decided worse and gain not: V1'; (2) gain decided
worse and linear not: V1; (3) both decided worse: neither, a decision agent picks among V1, V1' and dropping brd-split,
with the numbers; (4) gain decided better and linear not: V1'; (5) otherwise V1. The composites transplant blocks that
were fitted together, so the screen measures which block of the joint answer helps through the true DI: an
approximation, for a pick only.

Nothing here renders or reads a file. No numpy at import. Tested in tests/test_board_split.py; the run is
`learn/board_split_run.py`.
"""

from __future__ import annotations

import json
import math

from learn import board as B  # noqa: E402  (stdlib at import)

SPLIT, SPLIT_PAIR, READ_SPLIT, KEY_SPLIT = B.SPLIT, B.SPLIT_PAIR, B.READ_SPLIT, B.KEY_SPLIT
RECIPE = "cprime-xlance"                  # entry.json's rebuilds_di (brd-rebuild's: `board_rebuild.RECIPE`)

# --- the blocks ---------------------------------------------------------------------------------------------------------

GAIN, LINEAR = "gain", "linear"
BLOCKS = (GAIN, LINEAR)
GAIN_PARAMETERS = ("inputGain", "gateActive", "gateThreshold")      # the `parameters` keys of the gain block
PEDAL_MODULES = ("compressor", "drive1", "drive2")                  # `knob_ceiling2.PEDALS`'s modules
CAB_MODULE = "cabParameters"


def _split(name):
    if isinstance(name, tuple):
        return name
    m, _, k = str(name).rpartition("/")
    return m, k


def block_of(name, amp):
    """(Pure.) The block a control belongs to on the amp `amp` ("module/key" or (module, key)): GAIN, LINEAR, or None
    (the other amps' modules, the time effects, the output gain, the sections' switches: in neither block)."""
    m, k = _split(name)
    if (m == "parameters" and k in GAIN_PARAMETERS) or m == f"{amp}Amp" or m in PEDAL_MODULES:
        return GAIN
    if m == f"{amp}EQ" or m == CAB_MODULE:
        return LINEAR
    return None


# --- the variants and their spaces ----------------------------------------------------------------------------------------

class Space:
    """A restricted step-1 space: C1a's (`full_controls.c1a_space(amp, start)`) with only one block's dims;
    `board_search_run.step1` calls it as `space(amp, start)` and the record names it by `name`."""

    def __init__(self, name, block):
        self.name, self.block = name, block

    def __call__(self, amp, start):
        from learn import full_controls as F

        dims = [d for d in F.c1a_space(amp, start) if block_of((d.module, d.key), amp) == self.block]
        if not dims:
            raise SystemExit(f"{self.name}: no dim of C1a's space is in the {self.block} block")
        return dims

    def __repr__(self):
        return f"Space({self.name!r}, {self.block!r})"


V1, V1P = "V1", "V1'"
VARIANTS = {
    V1: {"searched": LINEAR, "held": GAIN, "space": Space("brd-split V1: the linear block", LINEAR),
         "step1_only": False, "step1_answer": False, "budgets": {"step1": 200, "rooms": 16, "mics_eq": 48},
         "about": "the proposal: step 1 searches the amp EQ and the cab's continuous dims and right-cab switch; step 2 "
                  "unchanged (rooms, then mics and EQ); the gain block held at the start"},
    V1P: {"searched": GAIN, "held": LINEAR, "space": Space("brd-split V1': the gain block", GAIN),
          "step1_only": True, "step1_answer": True, "budgets": {"step1": 200},
          "about": "the mirror: step 1 searches the input gain, the amp's knobs and switches, the pedals and the gate; "
                   "the linear block held; step 2 has nothing to search: step 1's best is the answer (step1_only, "
                   "200)"},
}
REJECTED = {"V2": "not first: the tone stack sits before the drive", "V3": "a made-up weight",
            "EQ only": "drops the cab and mics", "start elsewhere": "more code, no reason"}


def variant(name):
    if name not in VARIANTS:
        raise SystemExit(f"{name!r} is not a brd-split variant ({', '.join(VARIANTS)})")
    return VARIANTS[name]


def held_problems(answer, start, amp, name):
    """(Pure.) The held block's keys where the answer is not the start's (both {"module/key": stored}); must be empty
    (B1's accept: every held key of every answer equals the start's)."""
    held = variant(name)["held"]
    return sorted(k for k in set(answer) | set(start)
                  if block_of(k, amp) == held and str(answer.get(k)) != str(start.get(k)))


def space_problems(amp, start):
    """(Pure apart from full_controls.) Why the two blocks do not split C1a's step-1 space exactly, or []: every dim in
    one block, the two spaces disjoint and together C1a's."""
    from learn import full_controls as F

    names = [d.name for d in F.c1a_space(amp, start)]
    out = [f"{n} is in neither block" for n in names if block_of(n, amp) is None]
    got = {b: [d.name for d in VARIANTS[v]["space"](amp, start)] for v, b in ((V1, LINEAR), (V1P, GAIN))}
    if set(got[LINEAR]) & set(got[GAIN]):
        out.append("the two spaces share a dim")
    if sorted(got[LINEAR] + got[GAIN]) != sorted(names):
        out.append("the two spaces are not C1a's together")
    return out


# --- the composites ---------------------------------------------------------------------------------------------------------

def composite(model, rebuild, block, amp):
    """(Pure.) brd-model's settings with brd-rebuild's `block` ({"module/key": stored} each): the block's keys from
    brd-rebuild, every other key brd-model's."""
    if block not in BLOCKS:
        raise SystemExit(f"{block!r} is not a block")
    out = dict(model)
    for k, v in rebuild.items():
        if block_of(k, amp) == block:
            out[k] = v
    return dict(sorted(out.items()))


def composite_problems(comp, model, rebuild, block, amp):
    """(Pure.) Why a composite is not brd-model with brd-rebuild's block, or []: it differs from brd-model only in the
    block, and every key of the block is brd-rebuild's."""
    out = [f"{k}: not brd-model's outside the {block} block" for k in sorted(set(comp) | set(model))
           if block_of(k, amp) != block and str(comp.get(k)) != str(model.get(k))]
    out += [f"{k}: not brd-rebuild's in the {block} block" for k in sorted(set(rebuild) | set(comp))
            if block_of(k, amp) == block and str(comp.get(k)) != str(rebuild.get(k))]
    return out


# --- the screen's rule (amendment 4) -------------------------------------------------------------------------------------------

SCREEN_HALF = "B"
SCREEN_MEAN = 0.10                       # the hold rule's form: the mean at +-0.10 or beyond
WORSE, BETTER, NEITHER = "decided worse", "decided better", "neither"
DECISIONS = (WORSE, BETTER, NEITHER)
DECIDE = "a decision agent"              # rule 3: neither variant
SCREEN_TABLE = (
    {"code": "BRDPS-linear-worse", "rule": 1, "match": {"linear": WORSE, "gain": (BETTER, NEITHER)}, "variant": V1P,
     "then": "the linear block of the joint answer is the damage: V1' runs (the gain block searched, step1_only, 200)"},
    {"code": "BRDPS-gain-worse", "rule": 2, "match": {"gain": WORSE, "linear": (BETTER, NEITHER)}, "variant": V1,
     "then": "the gain block of the joint answer is the damage: V1 runs (the linear block searched)"},
    {"code": "BRDPS-both-worse", "rule": 3, "match": {"linear": WORSE, "gain": WORSE}, "variant": DECIDE,
     "then": "both blocks decided worse: neither variant; a decision agent picks among V1, V1' and dropping brd-split, "
             "with the numbers"},
    {"code": "BRDPS-gain-better", "rule": 4, "match": {"gain": BETTER, "linear": NEITHER}, "variant": V1P,
     "then": "the gain block helps and the linear block does not: V1' runs"},
    {"code": "BRDPS-default", "rule": 5,
     "match": ({"linear": BETTER, "gain": (BETTER, NEITHER)}, {"linear": NEITHER, "gain": NEITHER}), "variant": V1,
     "then": "otherwise: V1 runs (the default)"},
)
SCREEN_RULE = ["1. linear block decided worse and gain block not: V1'",
               "2. gain block decided worse and linear block not: V1",
               "3. both decided worse: neither; a decision agent picks among V1, V1' and dropping brd-split, with the "
               "numbers",
               "4. gain block decided better and linear block not: V1'", "5. otherwise: V1"]


def screen_states():
    return [{"linear": a, "gain": b} for a in DECISIONS for b in DECISIONS]


def screen_table_problems(table=SCREEN_TABLE):
    """(Pure.) The screen table's guard: each of the 9 states hits exactly one cell, every cell is reached, codes
    unique, each cell's variant V1, V1' or the decision agent, and the cells in the rule's order."""
    out = []
    codes = [c["code"] for c in table]
    if len(set(codes)) != len(codes):
        out.append("a code twice")
    hit = set()
    for s in screen_states():
        got = B.cells_of(s, table)
        if len(got) != 1:
            out.append(f"{s} hits {got or 'no cell'}")
        hit.update(got)
    out += [f"{c} is never reached" for c in codes if c not in hit]
    out += [f"{c['code']}: the variant {c['variant']!r}" for c in table if c["variant"] not in (V1, V1P, DECIDE)]
    if [c["rule"] for c in table] != list(range(1, len(table) + 1)):
        out.append("the cells are not in the rule's order")
    return out


def decided(row, mean=SCREEN_MEAN):
    """(Pure.) A composite's row ({"mean", "lo90", "hi90"}, ln(J0 composite / J0 brd-model)) read by the hold rule's
    form: WORSE when the 90% interval lies wholly above zero and the mean is +0.10 or beyond, BETTER when wholly below
    and -0.10 or beyond, else NEITHER (an empty row: NEITHER)."""
    if not row or row.get("lo90") is None or row.get("hi90") is None:
        return NEITHER
    if row["lo90"] > 0 and row["mean"] >= mean:
        return WORSE
    if row["hi90"] < 0 and row["mean"] <= -mean:
        return BETTER
    return NEITHER


def screen_cell(linear_row, gain_row):
    """(Pure.) The screen's cell from the two composites' rows. -> the cell, with its state."""
    state = {"linear": decided(linear_row), "gain": decided(gain_row)}
    got = B.cells_of(state, SCREEN_TABLE)
    if len(got) != 1:
        raise SystemExit(f"{state} hits {got}")
    cell = next(c for c in SCREEN_TABLE if c["code"] == got[0])
    return {**cell, "state": state}


def ln_pairs(scores, base, tags, half=SCREEN_HALF):
    """(Pure.) [(tag, ln(J0 / J0 brd-model))] on `half` over `tags`; scores, base: {tag: {"A", "B"}} J0 by half. A song
    with a missing or non-positive value is left out and named. -> (pairs, missing)."""
    pairs, missing = [], []
    for t in tags:
        a, b = (scores.get(t) or {}).get(half), (base.get(t) or {}).get(half)
        ok = all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v > 0 for v in (a, b))
        if ok:
            pairs.append((t, math.log(float(a) / float(b))))
        else:
            missing.append(t)
    return pairs, missing


def screen_outcome(model, composites, rebuild, tags, fallbacks, tallies=None):
    """(Pure apart from the interval helpers.) The screen's read: per block, ln(J0 composite / J0 brd-model) on half B
    with its 90% jackknife (`board_search.jk_row`), the cell and the variant; beside, never deciding: brd-rebuild's own
    joint row on the same songs, and the move tally (amendment 11). model, rebuild: {tag: {"A", "B"}}; composites:
    {block: {tag: {"A", "B"}}}; tags: the screen's songs (fallbacks out); fallbacks: the excluded songs, counted."""
    from learn import board_search as S

    rows, missing = {}, {}
    for b in BLOCKS:
        pairs, missing[b] = ln_pairs(composites.get(b) or {}, model, tags)
        rows[b] = S.jk_row(pairs)
        if rows[b] is not None:
            rows[b]["reading"] = decided(rows[b])
    if any(missing.values()):
        raise SystemExit(f"the screen misses half-{SCREEN_HALF} values: {missing}")
    cell = screen_cell(rows[LINEAR], rows[GAIN])
    joint, _ = ln_pairs(rebuild, model, tags)
    out = {"code": cell["code"], "rule": cell["rule"], "variant": cell["variant"], "then": cell["then"],
           "state": cell["state"], "rows": rows, "half": SCREEN_HALF, "songs": len(tags),
           "fallbacks_excluded": sorted(fallbacks),
           "beside": {"joint_brd_rebuild": S.jk_row(joint)},
           "note": "by the score; it only picks the variant, never a result. The composites transplant blocks that "
                   "were fitted together: the screen measures which block of the joint answer helps through the true "
                   "DI, an approximation"}
    if tallies is not None:
        from learn import board_realamp as RA

        out["beside"]["move_tally"] = {"crunch": RA.tally_rows(tallies), "per_song": tallies}
    return out


def variant_of_screen(rec):
    """(Pure.) The variant a sealed screen outcome names ({"code", "variant"}): V1 or V1'; refused for rule 3 until the
    decision agent's pick is recorded in it (field `decided_variant`), and for a code the table does not hold."""
    rec = rec or {}
    cell = next((c for c in SCREEN_TABLE if c["code"] == rec.get("code")), None)
    if cell is None:
        raise SystemExit(f"the screen's outcome holds {rec.get('code')!r}, not a screen code: seal the screen first")
    if cell["variant"] != DECIDE:
        if rec.get("variant") not in (None, cell["variant"]):
            raise SystemExit(f"the screen's outcome names {rec.get('variant')!r}, its code {cell['variant']!r}")
        return cell["variant"]
    pick = rec.get("decided_variant")
    if pick in VARIANTS:
        return pick
    raise SystemExit(f"{cell['code']}: a decision agent picks among V1, V1' and dropping brd-split; its pick "
                     f"({pick!r}) is not a variant: no brd-split search")


# --- the move tally (amendment 11), on presets ------------------------------------------------------------------------------

def tally(answer, start, amp):
    """(Pure.) `board_realamp.move_tally` (amendment 11): EQ bands moved to +-12 dB, the compressor switched on, input
    gain moved 8 dB or more, an answer against brd-model's preset."""
    from learn import board_realamp as RA

    return RA.move_tally(answer, start, amp)


def declaration_json(d):
    return json.loads(json.dumps(d, ensure_ascii=False))
