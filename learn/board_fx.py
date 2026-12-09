"""brd-fx (T5): the pure core and the declaration (`docs/board-plan.md`, section "brd-fx"; ledger `board`
`phase_board_fx`). Unit U0 of the planner's plan (handover plans/brd-fx-plan.md, sha256 1b293049), with the
independent review's binding amendments B1 to B8 and its non-binding N1 to N9 as the orchestrator accepted them, and
the user's answers of 2026-12-08 (they override the plan's body).

brd-fx is the product's preset at 0.7.133 (brd-prod: route.json's settings with brd-model's gate, every time effect
off on every board song) with reverb, delay and tremolo set from the song by a setter that renders candidate effects
through the song's own rebuilt dry guitar (its carrier) and compares them with its X-LANCE stem. One read, brde-1:
built wet twins (an existing built song's DI, backing and dry true preset, plus a Morgan X factory preset's effect
block) and dry controls, by ear in the song, two letters, ties allowed; J0 beside.

The order (B1): Phase 0 this declaration -> the user's go (given 2026-12-08) -> Phase 1, the readability check FIRST
(16 dev wet twins built; separated and rebuilt by the product's own chain; brd-model's preset P0 by the model path
only; FXK: P0 and P0 plus each true effect module through each form's carrier against its stem, beside the effect
features; FXK's coded stop "no effect readable -> no page") -> the product searches only for songs carrying a passing
effect (B2: crunch dry forms reused from product-parity-crunch's sealed 0.7.133 runs) and FXW -> Phase 2, the setter
frozen on dev -> Phase 3, the page brde-1 (BRDE_TABLE) -> Phase 4 only on BRDE-above (a separate plan).

    $MAIN -m learn.board_fx table                       # the tables and their guards (zero renders)
    $MAIN -m learn.board_fx declare                     # phase_board_fx's code-built part, as JSON
    $MAIN -m learn.board_fx draw --dry-run --data-dir ~/ndsp-presets   # the dev draw previewed (zero renders)
    $MAIN -m learn.board_fx draw --data-dir ~/ndsp-presets             # dev/draw.json, once (zero renders)

Nothing here renders or separates. No numpy at import (the draw's tempo reads the backing when called). Tested in
tests/test_board_fx.py. U1 builds the twins (`learn/board_fx_build.py`), U2 runs the product chain and the
diagnostics (`learn/board_fx_run.py`), U3 is the setter (`learn/board_fx_set.py`), U4 the page hooks
(`learn/board.py`'s BRDE_TABLE, `learn/board_page.py`'s card aid and flags).
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import random
import sys

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)

# --- names, keys, folders ------------------------------------------------------------------------------------------------

FX, PROD, READ = B.FX, B.PROD, B.READ_FX
PAIR = B.FX_PAIR
BRDE_TABLE = B.BRDE_TABLE
NAMES_GREPPED = ("brd-fx", "brd-prod", "brde-", "BRDE", "FXW", "FXK", "SET-", "phase_board_fx", "board-fx", "board_fx",
                 "fx-wet", "fx-oof")         # free on origin/main 861f819c (brd-fx only as forward references); FXR is
#                                              taken in docs/, so FXK carries the readability check
KEY = "phase_board_fx"
KEY_DRAW = KEY + "_draw"                 # dev/draw.json's sha256 (songs, kinds, levels, blocks, tempos), before any build
KEY_FXK_OUT = KEY + "_fxk_outcome"       # Phase 1's readability cells (FXK), the tail record, the twins' and plan's sha256
KEY_DEV = KEY + "_dev"                   # the dev product runs' plan (which forms are searched, which are reused)
KEY_DEV_OUT = KEY + "_dev_outcome"       # FXW's cell, the setter's dev read (SET), D1 beside
KEY_FREEZE = KEY + "_freeze"             # the setter's frozen rule: its thresholds and its code's sha256
KEY_PAGE_DRAW = KEY + "_page_draw"       # the page's draw, sized, with its blocks: before any page song is built (B7)
KEY_STOP = KEY + "_stop"                 # a coded stop (stop.json's sha256)
KEY_AMEND = KEY + "_amend"               # the code review's fixes (2026-12-08): the declaration as amended
KEY_TAIL_AMEND = KEY + "_tail_amend"     # X's tail check and the one-preroll rule (2026-12-08; not in FX_KEYS, which the
                                         # first amendment holds)
KEY_FXK_AUDIT = KEY + "_fxk_audit_amend"  # the FXK audit's wording and the dev stage's beside rows (2026-12-09; not in
#                                          FX_KEYS, like KEY_TAIL_AMEND)
KEY_ENTRY_FX = B.ENTRY_KEY_PREFIX + FX
KEY_ENTRY_PROD = B.ENTRY_KEY_PREFIX + PROD
KEY_READ = B.READ_KEY_PREFIX + READ
KEY_READ_OUT = KEY_READ + "_outcome"
FX_KEYS = (KEY, KEY_AMEND, KEY_DRAW, KEY_FXK_OUT, KEY_DEV, KEY_DEV_OUT, KEY_FREEZE, KEY_PAGE_DRAW, KEY_STOP, KEY_ENTRY_FX,
           KEY_ENTRY_PROD, KEY_READ, KEY_READ_OUT)
SEALS_FROM = "origin/main"               # origin/board is gone (2026-12-07); every seal is read from main's ledger

DATA_DIR = "board-fx"                    # under the data root: dev/ and page/
PARTS = ("dev", "page")
SEED_DEV = B.BOARD_SEED + 10             # the dev draw (offsets 3 to 9, 12 and 13 are taken)
SEED_PAGE = B.BOARD_SEED + 11            # the page draw
SCHEMAS = {k: f"board-fx-{k}-1" for k in ("draw", "plan", "tail", "fxk", "features", "fxk-outcome", "dev", "fxw",
                                          "set", "freeze", "page-draw", "stop", "d1", "place")}


def fx_root(data=None):
    """<data>/board-fx."""
    return pathlib.Path(data or B.DATA).expanduser() / DATA_DIR


def part_root(part, data=None):
    if part not in PARTS:
        raise SystemExit(f"no part {part!r}: {PARTS}")
    return fx_root(data) / part


# --- the effects (Q2: reverb, delay and tremolo; the doubler, width and the amp's spring out of v1) ------------------------

EFFECTS = ("reverb", "delay", "tremolo")
SWITCH = {e: f"{e}/{e}Active" for e in EFFECTS}
OUT_OF_SCOPE = ("parameters/doublerActive", "the amp's spring knobs (PR12, SW50R)", "delay/delayWidth as a setting",
                "delay/delayPingPong as a setting")
UNCHANGED = "unchanged"                   # a diagnostic cell never moves the board
SECTION_KEY = "fxParameters/sectionActive"   # the effects section: "true" on every truth and route (checked)


def module_keys(settings, e):
    """(Pure.) An effect's keys in a settings dict: every "<e>/..." key."""
    return sorted(k for k in settings if k.startswith(e + "/"))


def effects_on(settings):
    """(Pure.) The time effects of EFFECTS switched on in a settings dict."""
    from learn import product_rebuild as PR

    return [e for e in EFFECTS if PR.effect_on(settings.get(SWITCH[e]))]


# --- the block rule (the test effects: Q3, N1, N2) -------------------------------------------------------------------------

FACTORY = "/Library/Audio/Presets/Neural DSP/Morgan Amps Suite X"
FACTORY_RULE = ("the X factory presets: every preset file under Artists/ and Neural DSP/, and the Default preset; "
                "never User/ (108 on 2026-12-08); parsed by r1_ear.parse_preset with the Morgan pack; a file is "
                "eligible for a set of effects when each of them is on in it")
LEVELS = ("shipped", "reduced")
REDUCE = {"reverb/reverbMix": 0.5, "delay/delayMix": 0.5, "tremolo/tremoloDepth": 0.5}
LEVEL_RULE = ("Q3 (the user, 2026-12-08): half the truth blocks as shipped, half at a reduced level. Reduced: the "
              "effect's amount key times 0.5 (reverb mix, delay mix, tremolo depth: about -6 dB on the wet level of a "
              "reverb or delay, half the gain swing of a tremolo); every other key as shipped (decay, time, feedback, "
              "rate, cuts). Assigned by the seeded draw, one of each level per (class, kind) cell on dev and half of "
              "each class's wet songs on the page")
DELAY_RANGE_MS = (60.0, 800.0)          # knob_ceiling2.EFFECTS' delay time range; fx_reader.CEP_RANGE
TREMOLO_RANGE_HZ = (1.0, 10.0)          # knob_ceiling2.EFFECTS' tremolo rate range
FIXED = {"delay": {"delay/delaySync": "0", "delay/delayPingPong": "false", "delay/delayWidth": "0"},
         "tremolo": {"tremolo/tremoloSync": "false"}, "reverb": {}}
SYNC_RULE = ("N1 (accepted): a synced block's delay time is the backing's tempo times its sync note "
             "(packs/morgan/manifest.json enums delayNote; packs.timing.note_ms), folded by octaves into 60 to 800 ms; "
             "a synced tremolo's rate is 1000 / (tempo times its note, enums tremoloNote) Hz, folded by octaves into 1 to "
             "10 Hz; both then run free (delaySync 0, tremoloSync false). The tempo: analysis.features.tempo on the "
             "song's stored backing (its mean channel); where it finds none, the block's own delayTempo. N2 (accepted "
             "as 'fixed off'): delayPingPong false and delayWidth 0 in every test block and every setter point (the "
             "board folds to mono)")


def note_tables():
    """The Morgan pack's sync-note enums: ({index: '1/4'} for the delay, the same for the tremolo)."""
    m = json.loads((PLUGIN_ROOT / "packs" / "morgan" / "manifest.json").read_text())["enums"]
    return m["delayNote"], m["tremoloNote"]


def fold(v, lo, hi):
    """(Pure.) v moved by octaves (x2, /2) into [lo, hi]."""
    v = float(v)
    if not (math.isfinite(v) and v > 0):
        raise ValueError(f"not a positive time: {v}")
    while v > hi:
        v /= 2.0
    while v < lo:
        v *= 2.0
    return v


def fmt(v):
    """(Pure.) A stored value as the presets store numbers."""
    return f"{float(v):.6g}"


def synced(settings, e):
    """(Pure.) Is a block's effect on its tempo sync (delaySync DAW or Tap; tremoloSync true)?"""
    if e == "delay":
        return str(settings.get("delay/delaySync", "0")).strip() not in ("0", "0.0")
    if e == "tremolo":
        return str(settings.get("tremolo/tremoloSync", "false")).strip().lower() in ("true", "1")
    return False


def block_settings(factory, effects, level, tempo=None, tables=None):
    """(Pure apart from the pack's enums.) The truth's effect block: for each effect in `effects`, every key of its
    module as the factory preset holds it, switched on, a synced time or rate resolved at `tempo` (N1; the block's own
    delayTempo when tempo is None), the fixed keys (N2), the amount at the level (Q3). factory: {"module/key": str}.
    -> {"module/key": str}."""
    from packs.timing import note_ms

    if level not in LEVELS:
        raise ValueError(f"level must be one of {LEVELS}")
    bad = [e for e in effects if e not in EFFECTS]
    if bad or not effects:
        raise ValueError(f"effects must be some of {EFFECTS}: {effects}")
    dn, tn = tables or note_tables()
    bpm = float(tempo) if tempo else float(factory.get("delay/delayTempo", 120))
    out = {}
    for e in effects:
        for k in module_keys(factory, e):
            out[k] = str(factory[k])
        out[SWITCH[e]] = "true"
        if e == "delay" and synced(factory, e):
            note = dn[str(int(float(factory["delay/delaySyncNote"])))]
            out["delay/delayTime"] = fmt(fold(note_ms(bpm, note), *DELAY_RANGE_MS))
        if e == "tremolo" and synced(factory, e):
            note = tn[str(int(float(factory["tremolo/tremoloSyncNote"])))]
            out["tremolo/tremoloRate"] = fmt(fold(1000.0 / note_ms(bpm, note), *TREMOLO_RANGE_HZ))
        out.update(FIXED[e])
        if level == "reduced":
            for k, f in REDUCE.items():
                if k.startswith(e + "/"):
                    out[k] = fmt(float(out[k]) * f)
    return out


def wet_settings(dry, block):
    """(Pure.) The wet truth: the dry true preset with the block's keys set; the effects section on; every other key
    (the doubler included) as the dry truth holds it. A block key the dry preset lacks refuses."""
    miss = sorted(k for k in block if k not in dry)
    if miss:
        raise SystemExit(f"the block holds keys the dry preset lacks: {miss}")
    if effects_on(dry):
        raise SystemExit(f"the dry truth has time effects on: {effects_on(dry)}")
    out = dict(dry)
    out.update(block)
    out[SECTION_KEY] = "true"
    return out


# --- the pool (zero renders) -----------------------------------------------------------------------------------------------

ROOTS = {"board": "board", "screen": "board-screen", "clean3": "board-clean3", "dyn": "board-dyn/crunch"}
REUSE_ROOT = "dyn"                       # B2: product-parity-crunch's sealed 0.7.133 runs are brdd-1's 18 songs
REUSE_DIR = "product-parity-crunch"
POOL_RULE = ("every song of the four built roots (the board, brd-search's screen, brdr-3's clean, brdd-1's crunch) "
             "whose rebuild/folds.json gives fold 2 (the product's C′ fold: it never saw the song's DI; 51 on "
             "2026-12-08, 18 clean and 33 crunch, 44 DI files, 4 backing sessions). The 3 songs flagged for session "
             "bleed stay in, flagged (the flag is beside; both letters share the dry search, so it cannot favour one). "
             "A song's DI file is its unit before '@'; its backing session is its lender's session; reusable (B2) when "
             "it is a brdd-1 song whose product-parity-crunch route.json took the rebuild route (13)")


def pool_row(root, song, fold_rec, reuse=False):
    """(Pure.) One pool row from a root's draw.json song and its folds.json record."""
    lend = song.get("lender") or {}
    return {"tag": song["tag"], "root": root, "cls": song["cls"], "amp": song.get("amp"), "di": song["unit"].split("@")[0],
            "session": lend.get("session"), "who": song.get("who"), "fold": int(fold_rec["fold"]),
            "flag": bool(fold_rec.get("flag")), "reuse": bool(reuse)}


def pool_of(roots):
    """(Pure.) roots: {root: {"songs": draw.json songs, "folds": folds.json songs, "reuse": set of reusable tags}}.
    -> the fold-2 pool rows, sorted by (root, tag)."""
    out = []
    for root in sorted(roots):
        r = roots[root]
        for s in r["songs"]:
            f = r["folds"].get(s["tag"])
            if f is None or int(f["fold"]) != 2:
                continue
            out.append(pool_row(root, s, f, s["tag"] in set(r.get("reuse") or ())))
    return sorted(out, key=lambda x: (x["root"], x["tag"]))


def load_pool(data=None):
    """The pool from disk (zero renders): each root's draw.json and folds.json, and the reusable crunch songs (their
    product-parity-crunch route.json on the rebuild route)."""
    d = pathlib.Path(data or B.DATA).expanduser()
    roots = {}
    for name, rel in ROOTS.items():
        draw = json.loads((d / rel / "draw.json").read_text())
        folds = json.loads((d / rel / "rebuild" / "folds.json").read_text())["songs"]
        reuse = set()
        if name == REUSE_ROOT:
            for s in draw["songs"]:
                rp = d / REUSE_DIR / "work" / s["tag"] / "route.json"
                if rp.exists() and json.loads(rp.read_text()).get("route") == "rebuild":
                    reuse.add(s["tag"])
        roots[name] = {"songs": draw["songs"], "folds": folds, "reuse": reuse}
    return pool_of(roots)


def song_root(row, data=None):
    """The board root folder a pool row's song lives in."""
    return pathlib.Path(data or B.DATA).expanduser() / ROOTS[row["root"]]


# --- the dev draw (Phase 1; B1, B2, N3, Q3) -----------------------------------------------------------------------------------

KINDS = {"delay": ("delay",), "reverb": ("reverb",), "tremolo": ("tremolo",), "reverb+delay": ("reverb", "delay")}
DEV_PER_CELL = 2                         # songs a (class, kind) cell: 8 a class, 16 in all (the plan's dev size)
DEV_RULE = ("16 dev songs, 8 clean and 8 crunch; in each class 2 of each kind (delay, reverb, tremolo, reverb plus "
            "delay), one at each level (Q3). Clean from the fold-2 clean pool; crunch only from the reusable brdd-1 "
            "songs (B2). One song a DI file. Each song's block from a factory preset with its kind's effects on, "
            "using those modules only (the other effects stay off), each factory file at most once in dev. Seeded "
            "(SEED_DEV): the candidates shuffled per class, taken in order while their DI file is new; the kinds and "
            "levels shuffled per class; the files drawn per song in draw order")
OOF = {"delay": 2, "reverb": 2}          # N3: out-of-family twins, at zero build renders
OOF_RULE = ("N3 (accepted): 4 out-of-family wet twins, beside FXK, never deciding a cell. For each class, the first dev "
            "song (draw order) of kind delay and of kind reverb: its dry true guitar (the truth guitar file) through "
            "an open-source effect (pedalboard 0.9.24, GPL-3.0: Delay at the in-family block's resolved time, feedback and "
            "mix; Reverb room 0.6, damping 0.5, wet 0.25, dry 0.75, width 0), placed in the song by the build's "
            "place_mix. Zero build renders; their P0 and FXK rows as every form, against the Morgan module of the "
            "nearest settings (OOF_MORGAN)")
OOF_PEDALBOARD = {"reverb": {"room_size": 0.6, "damping": 0.5, "wet_level": 0.25, "dry_level": 0.75, "width": 0.0}}
OOF_MORGAN = {"reverb": {"reverb/reverbMix": "0.25", "reverb/reverbDecay": "2", "reverb/reverbPreDelay": "20",
                         "reverb/reverbLowCut": "100", "reverb/reverbHighCut": "6000"}}


def eligible_files(factory, effects):
    """(Pure.) factory: {file: settings}. -> the files with every effect in `effects` on, sorted."""
    from learn import product_rebuild as PR

    return sorted(f for f, s in factory.items() if all(PR.effect_on(s.get(SWITCH[e])) for e in effects))


def dev_draw(pool, factory, seed=SEED_DEV, per_cell=DEV_PER_CELL):
    """(Pure apart from `random`.) The dev draw (DEV_RULE). pool: pool rows; factory: {file: settings}.
    -> {"songs": [{tag, root, cls, di, session, amp, flag, reuse, kind, effects, level, file}], "oof": [...]}."""
    rng = random.Random(seed)
    kinds = sorted(KINDS)
    songs, used_files = [], set()
    for cls in ("clean", "crunch"):
        cand = [r for r in pool if r["cls"] == cls and (cls == "clean" or r["reuse"])]
        rng.shuffle(cand)
        take, dis = [], set()
        for r in cand:
            if r["di"] in dis:
                continue
            take.append(r)
            dis.add(r["di"])
            if len(take) == per_cell * len(kinds):
                break
        if len(take) < per_cell * len(kinds):
            raise SystemExit(f"dev draw: {len(take)} {cls} songs on distinct DI files, {per_cell * len(kinds)} needed")
        cells = [(k, lv) for k in kinds for lv in LEVELS[:per_cell]] if per_cell <= len(LEVELS) else None
        if cells is None:
            raise SystemExit("dev draw: more songs a cell than levels")
        rng.shuffle(cells)
        for r, (k, lv) in zip(take, cells):
            songs.append({**r, "kind": k, "effects": list(KINDS[k]), "level": lv})
    for s in songs:
        files = [f for f in eligible_files(factory, s["effects"]) if f not in used_files]
        if not files:
            raise SystemExit(f"dev draw: no unused factory file with {s['effects']} on")
        s["file"] = rng.choice(files)
        used_files.add(s["file"])
    oof = []
    for cls in ("clean", "crunch"):
        for e, n in sorted(OOF.items()):
            first = [s for s in songs if s["cls"] == cls and s["kind"] == e][: n // 2]
            oof += [{"tag": s["tag"], "cls": cls, "effect": e} for s in first]
    return {"songs": songs, "oof": oof}


def dev_draw_refusal(d):
    """(Pure.) Why a dev draw breaks DEV_RULE, or None."""
    songs = d.get("songs") or []
    if len(songs) != 2 * DEV_PER_CELL * len(KINDS):
        return f"{len(songs)} songs, not {2 * DEV_PER_CELL * len(KINDS)}"
    if len({s["di"] for s in songs}) != len(songs):
        return "a DI file twice"
    if len({s["file"] for s in songs}) != len(songs):
        return "a factory file twice"
    for cls in ("clean", "crunch"):
        for k in KINDS:
            cell = [s for s in songs if s["cls"] == cls and s["kind"] == k]
            if sorted(s["level"] for s in cell) != sorted(LEVELS[:DEV_PER_CELL]):
                return f"{cls} {k}: levels {[s['level'] for s in cell]}"
    if any(s["cls"] == "crunch" and not s["reuse"] for s in songs):
        return "a crunch dev song without a sealed product run to reuse (B2)"
    if len(d.get("oof") or []) != sum(OOF.values()):
        return "the out-of-family twins are not 4"
    return None


def wet_tag(s, seed=SEED_DEV):
    """A wet twin's public tag (`board.tag` of its source, kind, level and file)."""
    return B.tag(f"fx-wet|{s['root']}|{s['tag']}|{s['kind']}|{s['level']}|{s['file']}", seed)


def oof_tag(o, seed=SEED_DEV):
    return B.tag(f"fx-oof|{o['tag']}|{o['effect']}", seed)


# --- the page draw and its size (Phase 3; B7, N4, N5, N8) -----------------------------------------------------------------------

PAGE_BASE = 24
DRY_SHARE, DRY_SHARE_LOW = 1 / 3, 1 / 5   # N4: a 1:4 dry fraction when dev's false-on rate is low
LOW_FALSE_ON = 0.10                      # fx_d1.MAX_FALSE_ON, reused (no new bar)
BRDD1_TWO_LETTER = 13                    # brdd-1's deciding two-letter cards: the target the size is set for
ONE_LETTER_MAX = 3                       # N8: at most 3 one-letter cards on the page (consistency checks)
PAGE_RULE = ("from the fold-2 pool less dev's DI files (B7, N5: one form a DI file, never a song's wet and dry forms "
             "together; the 4 backing sessions are shared with dev: a limit, read in the by-session row), the page's "
             "blocks from factory files dev never used (B7), whole blocks as shipped (every one "
             "of reverb, delay and tremolo the file has on; files with none on are left out), half of each class's wet "
             "songs at the reduced level (Q3). The dry share 1/3 (1/5 when dev's false-on rate is at most 0.10, N4); "
             "dry crunch controls only from the reusable brdd-1 songs (B2). Classes as even as the pool allows. "
             "Seeded (SEED_PAGE). The draw, its blocks and the frozen setter's hash are sealed before any page song "
             "is built (KEY_PAGE_DRAW)")
SIZE_RULE = ("the page holds n songs: n = max(24, ceil(13 / r)), r = wet share x dev's catch rate + dry share x dev's "
             "false-on rate (the expected two-letter share), capped by the pool; 13 is brdd-1's two-letter count. The "
             "hand-back states the power at the share dev implies (board.power)")


def dry_share(false_on):
    return DRY_SHARE_LOW if false_on is not None and false_on <= LOW_FALSE_ON else DRY_SHARE


def page_size(catch, false_on, cap, base=PAGE_BASE, target=BRDD1_TWO_LETTER):
    """(Pure.) SIZE_RULE. catch: dev's share of wet effects set (any effect on where the truth has one); false_on: dev's
    share of dry forms given an effect. -> (n, the expected two-letter share)."""
    ds = dry_share(false_on)
    r = (1 - ds) * float(catch or 0.0) + ds * float(false_on or 0.0)
    n = base if r <= 0 else max(base, math.ceil(target / r))
    return min(n, cap), r


CATCH_RULE = ("pinned 2026-12-09 (the dev audit's correction 6; phase_board_fx_dev_outcome): SIZE_RULE's catch rate is "
              "per wet form, the share of dev's wet forms on which the frozen setter set any effect (page_size: 'any "
              "effect on where the truth has one'; r is the expected two-letter share, and a card is two-letter when "
              "the setter changes anything on its song), not per effect instance; the false-on rate is per dry form, "
              "the share of dev's dry forms given any effect. Both from set-dev.json's rows (dev_page_rates)")


def dev_page_rates(plan, rows):
    """(Pure.) CATCH_RULE: (catch, false_on) per form from set-dev.json's rows ({form, set}) and the plan's forms."""
    of = {f["form"]: f["of"] for f in plan["forms"]}
    wet = [r for r in rows if of.get(r["form"]) == "wet"]
    dry = [r for r in rows if of.get(r["form"]) == "dry"]
    if not wet or not dry:
        raise SystemExit("the page size needs dev's wet and dry forms")
    return (sum(1 for r in wet if r["set"]) / len(wet), sum(1 for r in dry if r["set"]) / len(dry))


def page_draw(pool, dev, factory, n, false_on=None, seed=SEED_PAGE):
    """(Pure apart from `random`.) The page's songs (PAGE_RULE). -> {"songs": [...], "short": why or None}."""
    rng = random.Random(seed)
    dev_dis = {s["di"] for s in dev["songs"]}
    dev_files = {s["file"] for s in dev["songs"]}
    files = [f for f in sorted(factory) if f not in dev_files and effects_on_any(factory[f])]
    left = [r for r in pool if r["di"] not in dev_dis]
    rng.shuffle(left)
    n_dry = round(n * dry_share(false_on))
    n_wet = n - n_dry
    out, dis, short = [], set(), []

    def take(rows, k, form):
        got = []
        for r in rows:
            if len(got) == k:
                break
            if r["di"] in dis or r["tag"] in {s["tag"] for s in out}:
                continue
            got.append({**r, "form": form})
            dis.add(r["di"])
        return got

    dry_rows = {"crunch": [r for r in left if r["cls"] == "crunch" and r["reuse"]],
                "clean": [r for r in left if r["cls"] == "clean"]}
    wet_rows = {c: [r for r in left if r["cls"] == c] for c in ("clean", "crunch")}
    for form, rows, want in (("dry", dry_rows, {"clean": n_dry - n_dry // 2, "crunch": n_dry // 2}),
                             ("wet", wet_rows, {"clean": n_wet // 2, "crunch": n_wet - n_wet // 2})):
        for cls in ("crunch", "clean") if form == "dry" else ("clean", "crunch"):
            out += take(rows[cls], want[cls], form)
        need = sum(want.values()) - sum(1 for s in out if s["form"] == form)
        if need > 0:                                       # classes as even as the pool allows: the other class fills
            out += take(rows["crunch"] + rows["clean"], need, form)
            got = sum(1 for s in out if s["form"] == form)
            if got < sum(want.values()):
                short.append(f"{form}: {got} of {sum(want.values())}")
    wet = [s for s in out if s["form"] == "wet"]
    for cls in ("clean", "crunch"):
        ws = [s for s in wet if s["cls"] == cls]
        lv = [LEVELS[i % 2] for i in range(len(ws))]
        rng.shuffle(lv)
        for s, v in zip(ws, lv):
            s["level"] = v
    pick = list(files)
    rng.shuffle(pick)
    if len(pick) < len(wet):
        short.append(f"factory files: {len(pick)} for {len(wet)} wet songs")
    for s, f in zip(wet, pick):
        s["file"] = f
        s["effects"] = effects_on(factory[f])
    return {"songs": out, "short": "; ".join(short) or None, "n": n, "n_dry": n_dry, "n_wet": n_wet}


def effects_on_any(settings):
    return bool(effects_on(settings))


def page_draw_refusal(page, dev):
    """(Pure.) Why a page draw breaks B7 or N5, or None."""
    dis = [s["di"] for s in page["songs"]]
    if len(set(dis)) != len(dis):
        return "a DI file twice on the page (N5)"
    if set(dis) & {s["di"] for s in dev["songs"]}:
        return "a page DI file is a dev DI file (B7)"
    if {s.get("file") for s in page["songs"] if s.get("file")} & {s["file"] for s in dev["songs"]}:
        return "a page block's factory file is a dev file (B7)"
    if any(s["form"] == "dry" and s["cls"] == "crunch" and not s["reuse"] for s in page["songs"]):
        return "a dry crunch control without a reusable sealed run (B2)"
    return None


# --- FXK: the readability check (B1; Phase 1's coded stop) --------------------------------------------------------------------

FXK_BAR = 0.10                           # score-trust-by-ear: J0 matches the ear at gaps of about 0.1
FEATURE = {"reverb": "late_early", "delay": "cep_h", "tremolo": "mod_p"}   # fx_t0.FEATURES, each up with its effect
PAIR_SHARE, AUC_BAR, MIN_SONGS = 0.75, 0.75, 3
J0_EFFECTS = ("reverb", "delay")         # the plan: tremolo is read by its feature (J0 is frame-aligned, phase-sensitive)
FXK_RULE = {
    "renders": ("per dev song and form (wet twin, dry song): P0 (brd-model's preset from the product's model path on that "
                "form, the search's own start) and P0 with each of the song's true effect modules (the block's keys of "
                "that effect alone), each rendered fresh, primed and prerolled (r1_ear.pre_s) through the form's "
                "carrier (the product's rebuild and carrier stage, the class's levelling), J0 against the form's stem "
                "blanked outside half A at lag 0 (board_search_run.j0_judge: the search's own judge). 2 renders each"),
    "j0": ("per song and effect e: g(form) = ln(J0 of P0+e / J0 of P0) against that form's stem; the separation s = "
           "g(dry) - g(wet). e is readable by J0 (reverb and delay only) when the mean of s over e's dev songs is at "
           f"least {FXK_BAR} and the mean of g(wet) is below 0 (the judge prefers the effect where it is present); "
           "mean-only, a lenient gate (the dear error here is a wrong stop); the 90% delete-one-song interval beside"),
    "feature": (f"each effect's declared fx_t0 feature ({FEATURE}) on the stem: e is readable by its feature when, over "
                f"at least {MIN_SONGS} of e's dev songs, it is higher on the wet stem than on its dry twin's stem on at "
                f"least {PAIR_SHARE:.0%} of them, and its AUC (e's wet stems against every dev stem without e: the dry "
                f"forms and the wet forms of other kinds) is at least {AUC_BAR}"),
    "beside": ("the same features on the true guitar (does the feature see the effect at all) and on the carrier (does "
               "the rebuilt guitar carry it: a blind loop), the out-of-family twins' rows (N3), the 90% intervals, "
               "D1's delay reader on every dev stem (B3's baseline)"),
    "drops": ("a form whose carrier check fails (the product falls back) or whose model path left no preset is dropped "
              "with its song from FXK and counted (the product would ship brd-model's preset there: no setter runs)"),
}
FXK_EFFECT_TABLE = (
    {"code": "FXK-thin", "match": {"songs_ok": False},
     "when": f"fewer than {MIN_SONGS} of the effect's dev songs left after drops",
     "then": "the effect stays off in v1, a named gap; it is not read", "best": UNCHANGED},
    {"code": "FXK-loop", "match": {"songs_ok": True, "j0": True},
     "when": "the judge separates the effect, wet against dry, by J0 (FXK_RULE j0; reverb and delay only)",
     "then": "the effect gets the loop setter (grid points rendered through the carrier, kept by J0's gain)",
     "best": UNCHANGED},
    {"code": "FXK-direct", "match": {"songs_ok": True, "j0": False, "feature": True},
     "when": "not by J0, but its feature separates wet stems from dry ones (FXK_RULE feature)",
     "then": "the effect gets a direct feature read (on by the stem's feature; settings from the grid point whose render "
             "carries the stem's feature)", "best": UNCHANGED},
    {"code": "FXK-off", "match": {"songs_ok": True, "j0": False, "feature": False},
     "when": "neither", "then": "the effect stays off in v1, a named gap; its next route is a stem that keeps tails",
     "best": UNCHANGED},
)
FXK_RUN_TABLE = (
    {"code": "FXK-stopped", "match": {"stopped": True},
     "when": "a technical stop of Phase 1 (the X tail check, a twin's repeat not bit-exact, the render path)",
     "then": "nothing proceeds; to the orchestrator with stop.json (phase_board_fx_stop); BRDE-stopped",
     "best": UNCHANGED},
    {"code": "FXK-none", "match": {"stopped": False, "any": False},
     "when": "no effect is FXK-loop or FXK-direct",
     "then": ("stop: no product search, no page (BRDE-stopped). Report which effects are unreadable, with FXK's rows "
              "and the next route (a stem that keeps tails)"), "best": UNCHANGED},
    {"code": "FXK-go", "match": {"stopped": False, "any": True},
     "when": "at least one effect is FXK-loop or FXK-direct",
     "then": ("the product searches run on the dev songs carrying a passing effect (wet forms; clean dry forms the "
              "false-on calibration needs; crunch dry forms reused, B2), sealed first as phase_board_fx_dev; then "
              "FXW and the setter's dev run"), "best": UNCHANGED},
)


def fxk_effect_states():
    return [{"songs_ok": False}] + [{"songs_ok": True, "j0": a, "feature": b} for a in (True, False)
                                    for b in (True, False)]


def fxk_run_states():
    return [{"stopped": True}, {"stopped": False, "any": True}, {"stopped": False, "any": False}]


def fxk_table_problems():
    return (B.table_problems(FXK_EFFECT_TABLE, (UNCHANGED,), fxk_effect_states())
            + B.table_problems(FXK_RUN_TABLE, (UNCHANGED,), fxk_run_states()))


def auc(pos, neg):
    """(Pure.) The share of (positive, negative) pairs with the positive higher, ties half; None if either is empty."""
    if not pos or not neg:
        return None
    s = sum(1.0 if p > q else 0.5 if p == q else 0.0 for p in pos for q in neg)
    return s / (len(pos) * len(neg))


NON_FINITE = "non-finite J0"            # review binding 3: a render fault never passes FXK


def j0_bad(song):
    """(Pure.) Does any of a song's FXK J0 values (either form, any preset) fail to be finite and positive? Such a song
    is dropped from FXK, counted (`non_finite_j0`), never read as a separation."""
    vals = [v for form in ("wet", "dry") for v in ((song.get("j0") or {}).get(form) or {}).values()]
    return not vals or any(not isinstance(v, (int, float)) or not math.isfinite(v) or v <= 0 for v in vals)


def fxk_effect_row(e, songs):
    """(Pure apart from the interval helpers.) One effect's FXK row. songs: the dev songs, each {"tag", "effects":
    [...], "dropped": bool, "j0": {"wet": {"base": J0, e: J0}, "dry": {...}}, "feat": {"wet": {"stem": {e: v}},
    "dry": {...}}}. -> {"code", "songs", "j0": {...}, "feature": {...}}."""
    from learn import board_search as S

    bad = [s for s in songs if not s.get("dropped") and j0_bad(s)]
    live = [s for s in songs if not s.get("dropped") and not j0_bad(s)]
    pos = [s for s in live if e in s["effects"]]
    row = {"effect": e, "songs": len(pos), "dropped": sum(1 for s in songs if s.get("dropped") and e in s["effects"]),
           "non_finite_j0": sum(1 for s in songs if e in s["effects"] and (s.get("why") == NON_FINITE or s in bad))}
    pairs, gw, gd = [], [], []
    for s in pos:
        w, d = s["j0"]["wet"], s["j0"]["dry"]
        g_w, g_d = math.log(w[e] / w["base"]), math.log(d[e] / d["base"])
        gw.append(g_w)
        gd.append(g_d)
        pairs.append((s["tag"], g_d - g_w))
    jr = S.jk_row(pairs)
    j0_ok = bool(e in J0_EFFECTS and jr and jr["mean"] >= FXK_BAR - 1e-12 and gw and sum(gw) / len(gw) < 0)
    row["j0"] = {"separation": jr, "g_wet_mean": (sum(gw) / len(gw)) if gw else None,
                 "g_wet": S.jk_row([(s["tag"], g) for s, g in zip(pos, gw)]),
                 "g_dry_mean": (sum(gd) / len(gd)) if gd else None, "passes": j0_ok,
                 "allowed": e in J0_EFFECTS}
    f = FEATURE[e]
    up = [s["feat"]["wet"]["stem"][f] > s["feat"]["dry"]["stem"][f] for s in pos]
    p_vals = [s["feat"]["wet"]["stem"][f] for s in pos]
    n_vals = [s["feat"]["dry"]["stem"][f] for s in live] + [s["feat"]["wet"]["stem"][f] for s in live
                                                            if e not in s["effects"]]
    a = auc(p_vals, n_vals)
    share = (sum(up) / len(up)) if up else None
    f_ok = bool(len(pos) >= MIN_SONGS and share is not None and share >= PAIR_SHARE and a is not None and a >= AUC_BAR)
    row["feature"] = {"name": f, "paired_up": sum(up), "paired_share": share, "auc": a, "passes": f_ok}
    state = {"songs_ok": len(pos) >= MIN_SONGS}
    if state["songs_ok"]:
        state.update({"j0": j0_ok, "feature": f_ok})
    row["state"] = state
    row["code"] = B.table_code(state, FXK_EFFECT_TABLE)
    return row


def fxk_outcome(songs, stopped=None):
    """(Pure apart from the interval helpers.) Phase 1's cells: each effect's row and the run's cell."""
    if stopped:
        state = {"stopped": True}
        return {"code": B.table_code(state, FXK_RUN_TABLE), "state": state, "effects": {}, "stop": stopped}
    rows = {e: fxk_effect_row(e, songs) for e in EFFECTS}
    passing = sorted(e for e, r in rows.items() if r["code"] in ("FXK-loop", "FXK-direct"))
    state = {"stopped": False, "any": bool(passing)}
    code = B.table_code(state, FXK_RUN_TABLE)
    cell = next(c for c in FXK_RUN_TABLE if c["code"] == code)
    return {"code": code, "state": state, "then": cell["then"], "effects": rows, "passing": passing,
            "modes": {e: {"FXK-loop": "loop", "FXK-direct": "direct"}.get(r["code"], "off") for e, r in rows.items()}}


# --- FXW: does a wet song push the dry search? (a diagnostic; N9) ---------------------------------------------------------------

FXW_RULE = ("on the dev songs whose wet and dry forms both took the product's rebuild route (B2: no run is added for "
            "FXW, N9): the product's preset from the wet form and from its dry twin, each through the song's true DI "
            "(board.render_preset, 2 renders) against the dry true guitar on half B; d = ln(J0 wet-form preset / J0 "
            "dry-form preset), one song one cluster, 90% delete-one-song. A settings tally beside (EQ bands at +-12 "
            "dB, the HPF, the compressor, the gate). A diagnostic: it never moves the board")
FXW_TABLE = (
    {"code": "FXW-thin", "match": {"thin": True}, "when": f"fewer than {MIN_SONGS} songs with both forms searched",
     "then": "not read (N9: dropped rather than add runs)", "best": UNCHANGED},
    {"code": "FXW-pushes", "match": {"thin": False, "pushes": True},
     "when": "d decided above zero with the mean at +0.10 or beyond (the wet song's search lands farther from the dry "
             "truth)",
     "then": "a later amendment holds the set effects on during the dry search (its own declaration)",
     "best": UNCHANGED},
    {"code": "FXW-none", "match": {"thin": False, "pushes": False}, "when": "otherwise",
     "then": "the setter stays after the dry search", "best": UNCHANGED},
)


def fxw_table_problems():
    return B.table_problems(FXW_TABLE, (UNCHANGED,), [{"thin": True}, {"thin": False, "pushes": True},
                                                         {"thin": False, "pushes": False}])


def fxw_outcome(pairs, tally=None):
    """(Pure apart from the interval helpers.) pairs: [(tag, d)]. -> FXW's cell and row."""
    from learn import board_search as S

    row = S.jk_row(pairs)
    thin = len(pairs) < MIN_SONGS
    state = {"thin": thin} if thin else {"thin": False, "pushes": bool(
        row and row["lo90"] is not None and row["lo90"] > 0 and row["mean"] >= FXK_BAR - 1e-12)}
    code = B.table_code(state, FXW_TABLE)
    return {"code": code, "state": state, "row": row, "tally": tally}


def tally(settings, amp):
    """(Pure.) FXW's settings tally on one preset: EQ bands at +-12 dB, band 1 at -11 dB or lower, the HPF, the
    compressor, the gate."""
    from learn import product_rebuild as PR

    eq = f"{amp}EQ/{amp}EQ"
    bands = [float(settings.get(f"{eq}Band{i}", 0) or 0) for i in range(1, 10)]
    return {"bands_at_12": sum(1 for b in bands if abs(b) >= 12 - 1e-9), "band1_le_minus11": bands[0] <= -11 + 1e-9,
            "hpf_hz": float(settings.get(f"{eq}Hpf", 0) or 0), "compressor": PR.effect_on(
                settings.get("compressor/compressorActive")), "gate": PR.effect_on(settings.get("parameters/gateActive"))}


# --- the setter's declared parts (U3; Phase 2) ------------------------------------------------------------------------------

GRID = {"reverb": {"reverb/reverbMix": (0.12, 0.17, 0.29, 0.34), "reverb/reverbDecay": (1.16, 2.59, 3.03)},
        "delay": {"delay/delayMix": (0.09, 0.17, 0.29, 0.41), "delay/delayFeedback": (0.19, 0.32)},
        "tremolo": {"tremolo/tremoloDepth": (0.23, 0.33, 0.52, 0.66)}}
GRID_RULE = ("each amount key's grid is the 25th, 50th and 75th percentiles of the test population (the factory blocks "
             "with the effect on, the amount at shipped and at half in equal share: Q3), and a fourth point at the "
             "75th percentile of the amounts as shipped (the code review's non-binding 10: the page's blocks are whole "
             "and as shipped, so the loudest point reaches them), rounded to 2 decimals; the decay the 25th, 50th and "
             "75th on the factory blocks; the delay feedback the 25th and 75th only; a test recomputes them from the "
             "installed factory folder (B7: a declared population prior)")
CANDIDATE_RULE = ("zero renders: the delay time is 2^cep_lag ms of the stem (fx_t0.features; fx_reader's cepstral peak "
                  "in 60 to 800 ms), the tremolo rate 2^mod_f Hz of the stem (fx_t0's modulation peak in 0.8 to 12 Hz), "
                  "folded into the tremolo range 1 to 10 Hz; every other key of a set effect is the product preset's "
                  "own (brd-model's, after product_rebuild's inert reset), with FIXED (N2)")
SET_RULE = {
    "base": ("the product's preset P (brd-prod: route.json's settings with scripts/model_preset.canonical_gate; on a "
             "model-route fallback brd-model's preset.json); it must have every time effect off, else the stage "
             "refuses (N7: the setter runs after product_rebuild's time_effects check, never feeding the search)"),
    "evaluate": ("each grid point is P plus that one effect, rendered fresh, primed and prerolled (r1_ear.pre_s) through "
                 "the form's carrier, J0 against the stem blanked outside half A (half B is never read by the setter); "
                 "P itself once the same way; 2 renders each"),
    "loop": ("an FXK-loop effect: its gain is the lowest ln(J0 point / J0 P) over its grid; on when -gain is at least "
             "its frozen threshold, at its best point"),
    "direct": ("an FXK-direct effect: on when the stem's feature (FEATURE) is at least its frozen threshold; its point the "
               "grid point whose render's feature is nearest the stem's"),
    "combine": ("when two loop effects are on, P with both is rendered once; if its ln is above the better single "
                "gain, only the better single effect stays on. Direct effects are added after, unchecked by J0"),
    "thresholds": ("frozen on dev (Phase 2): per effect, the value that maximises true-ons minus false-ons over dev's "
                   "forms (a form is 'true' when its truth has the effect on), ties to the higher threshold (fewer "
                   "false-ons); the whole curve reported; sealed with the setter's code sha256 as phase_board_fx_freeze "
                   "before any page song is built"),
    "output": ("brd-fx's settings: P's keys exactly (product_rebuild's settings shape), each set effect's switch on, its "
               "gridded keys, its candidate time or rate and FIXED; nothing else changes"),
    "renders": ("P 1, reverb 12, delay 8, tremolo 4, the combination at most 1: at most 26 evaluations, 52 renders a "
                "form"),
    "freeze": ("the code review's binding 1: thresholds.json is written once; the dev score records its sha256; the "
               "freeze refuses unless set-dev.json is sealed (phase_board_fx_dev_outcome), its cell is SET-lean and its "
               "thresholds and their sha256 are thresholds.json's. Non-binding 6: an effect whose own dev row has its "
               "mean at or above 0 (or no row) is frozen off (never), with the reason recorded"),
    "frozen_files": ("binding 2: freeze.json records the sha256 of every file the setter runs through (FROZEN_FILES); "
                     "every later stage that applies the setter refuses on any difference (freeze_refusal)"),
    "non_finite": ("binding 3: a form whose P has a non-finite or non-positive J0 is dropped and counted; a grid point "
                   "with one is never chosen; a dev score pair with one is left out and counted"),
    "d1_beside": ("B3 (non-binding 3): D1's delay reader's catch and false-on rates on the same dev forms, beside the "
                  "setter's delay rates, at zero renders"),
}
SET_TABLE = (
    {"code": "SET-none", "match": {"lean": False},
     "when": ("on dev, no effect leans better: for every set effect, brd-fx against brd-prod through the true DI "
              "against the wet truth on half B has its mean above 0 (in-sample, said so)"),
     "then": "no page (BRDE-stopped); iterate the reader on evidence or report", "best": UNCHANGED},
    {"code": "SET-lean", "match": {"lean": True},
     "when": "some effect's mean is below 0 on dev (in-sample)",
     "then": "freeze the setter (phase_board_fx_freeze), then the page draw", "best": UNCHANGED},
)


def set_table_problems():
    return B.table_problems(SET_TABLE, (UNCHANGED,), [{"lean": True}, {"lean": False}])


def set_outcome(by_effect):
    """(Pure.) Phase 2's cell. by_effect: {effect: jk row of ln(J0 brd-fx / J0 brd-prod) on half B through the true DI
    against the wet truth, over dev forms where the setter set that effect} (None: never set)."""
    lean = any(r and r.get("mean") is not None and r["mean"] < 0 for r in by_effect.values())
    state = {"lean": lean}
    return {"code": B.table_code(state, SET_TABLE), "state": state, "rows": by_effect, "note": "in-sample on dev"}


# --- brde-1: the read (B4, B5, N8) ----------------------------------------------------------------------------------------------

HOLD_RULE = ("by the score, before the page: ln(J0 brd-fx / J0 brd-prod) on half B (each preset through the song's true "
             "DI, J0 against the wet truth) over the page's two-letter songs, the tremolo-flagged songs left out (B5); "
             "a hold (the 90% interval wholly above 0 and the mean at +0.10 or beyond) goes to the user with F47 and "
             "F70 and the advice to sit the page anyway; it is not a result (BRDE-held)")
HOLD_MEAN = 0.10


def preroll_refusal(pairs):
    """(Pure.) The one-preroll rule (phase_board_fx_tail_amend): pairs {tag: (brd-fx's preroll_s, brd-prod's)}. Why the
    two letters of some song sit at different prerolls (or one is not recorded), or None."""
    bad = sorted(t for t, (a, b) in pairs.items() if a is None or b is None or float(a) != float(b))
    if bad:
        return (f"brd-fx and brd-prod at different or unrecorded prerolls on {bad}: X's output depends on the "
                f"preroll, so every compared render uses one ({PRE_COMPARE_S:g} s)")
    return None


def hold_rule(fx_scores, prod_scores, tags, flagged=()):
    """(Pure apart from the interval helpers.) B5's hold: board_search.hold_rule's row on the two-letter songs without
    the tremolo-flagged ones. fx_scores, prod_scores: score.json "songs", each song's record carrying its preroll_s
    (refused when the two letters' differ: phase_board_fx_tail_amend)."""
    from learn import board_search as S

    use = [t for t in tags if t not in set(flagged)]
    why = preroll_refusal({t: ((fx_scores.get(t) or {}).get("preroll_s"), (prod_scores.get(t) or {}).get("preroll_s"))
                           for t in use})
    if why:
        raise SystemExit(f"the hold: {why}")
    out = S.hold_rule(fx_scores, prod_scores, use)
    out.update({"flagged_out": sorted(set(tags) & set(flagged)), "rule": HOLD_RULE, "cites": list(B.BRDE_HOLD_CITES)})
    return out


def one_letter_keep(tags, seed=SEED_PAGE, k=ONE_LETTER_MAX):
    """(Pure apart from `random`.) N8: the no-change songs kept on the page as one-letter consistency cards (at most k,
    seeded); the rest leave the page and count as ties in the all-songs row."""
    t = sorted(tags)
    random.Random(seed).shuffle(t)
    return sorted(t[:k])


def all_songs_row(cards, no_change, first=FX, second=PROD):
    """(Pure apart from the interval helpers.) Beside: the two-letter first hearings plus every no-change song as a
    tie (0.5), one song one cluster."""
    from learn import ladder_ear as LE

    use = [c for c in cards if not c.get("repeat") and c.get("heard") and not LE.same_letter(c["item"], first, second)]
    pr = [(c["tag"], LE.pref(c["heard"], first, second)) for c in use] + [(t, 0.5) for t in sorted(set(no_change))]
    iv = LE.mean_interval(pr) if pr else None
    return {"songs": len(pr), "no_change": len(set(no_change)), "share": (iv or {}).get("mean"),
            "lo90": (iv or {}).get("lo"), "hi90": (iv or {}).get("hi")}


def brde_outcome(cards, n_first, stopped=False, held=False, forms=None, sessions=None, tremolo=(), no_change=(),
                 sim_draws=B.POWER_DRAWS, alone=None):
    """(Pure apart from the interval helpers and the power simulation.) brde-1's coded cell (BRDE_TABLE) and its rows.
    cards: board_page.read_cards' cards (first and second: brd-fx over brd-prod); forms: {tag: "wet" | "dry"};
    sessions: {tag: backing session}; tremolo: the flagged tags; no_change: tags where brd-fx set nothing (one letter
    or left off the page). The deciding row is the pooled two-letter cards; beside, never deciding (B4): wet, dry, by
    class, clustered by backing session, the all-songs row with the no-change songs as ties, the class counts, and
    (B6) the cards where the alone aid was used against those where it was not (alone: {card id: True},
    `board_page.alone_used`)."""
    from learn import board_rebuild2 as R2

    if stopped or held:
        state = {"stopped": True} if stopped else {"stopped": False, "held": True}
        code = B.table_code(state, BRDE_TABLE)
        cell = next(c for c in BRDE_TABLE if c["code"] == code)
        return {"code": code, "state": state, "then": cell["then"], "best_cell": cell["best"]}
    got, need = B.answered(cards), B.min_read(n_first)
    rows = B.read_rows(cards, FX, PROD)
    row = rows["all"]
    state = {"stopped": False, "held": False, "read": got >= need, "thin": ((row or {}).get("cards") or 0) < B.BRDE_THIN,
             "reading": (row or {}).get("reading") or B.NOT_KNOWN}
    code = B.table_code(state, BRDE_TABLE)
    cell = next(c for c in BRDE_TABLE if c["code"] == code)
    out = {"code": code, "state": state, "then": cell["then"], "best_cell": cell["best"], "answered": got,
           "min_read": need, "first_hearings": n_first, "cant_judge": B.cant_judge(cards),
           "unanswered": B.unanswered(cards), "rows": rows, "interval": "90%"}
    beside = {}
    for form in ("wet", "dry"):
        sub = [c for c in cards if (forms or {}).get(c["tag"]) == form]
        beside[form] = B.read_rows(sub, FX, PROD)["all"] if sub else None
    if sessions:
        beside["clustered_by_session"] = R2.cluster_row(cards, sessions, PAIR)
    beside["tremolo_flagged"] = sorted(tremolo)
    beside["all_songs"] = all_songs_row(cards, no_change)
    if alone is not None:
        used = [c for c in cards if alone.get(c["item"]["id"])]
        rest = [c for c in cards if not alone.get(c["item"]["id"])]
        beside["alone_used"] = B.read_rows(used, FX, PROD)["all"] if used else None
        beside["alone_not_used"] = B.read_rows(rest, FX, PROD)["all"] if rest else None
    beside["class_counts"] = {c: ((rows.get(c) or {}).get("cards") or 0) for c in ("clean", "crunch")}
    beside["class_note"] = CLASS_NOTE
    out["beside"] = beside
    out["transfer_limits"] = TRANSFER_LIMITS
    if state["read"] and not state["thin"] and state["reading"] == B.NOT_KNOWN and sim_draws:
        out["power"] = B.not_heard_power(row, draws=sim_draws)
    return out


CLASS_NOTE = ("BRDE-above moves both built slots on the pooled row; the outcome and the user update give the class "
              "counts and say when the clean slot moves on few clean two-letter cards (the page leans crunch)")
TRANSFER_LIMITS = ("B8: the wet truths use Morgan's own reverb, delay and tremolo, so the setter's grid can reproduce "
                   "them exactly; records use other units", "the factory prior may be lusher than records",
                   "the read is against off, not against song research",
                   "dev and the page share the 4 backing sessions (DI and factory files are disjoint, sessions are not)",
                   "where only some effects pass FXK, the passing effect's thresholds never see the failing kinds' "
                   "wet songs as negatives (searching them would add product searches; the code review's "
                   "non-binding 7, named as a limit)",
                   "a BRDE-above is 'current best for built songs with in-plugin effects'; released songs stay unjudged "
                   "until the Phase 4 live A/B")


# --- renders, phases (N6: a fresh evaluation counts 2) ------------------------------------------------------------------------

RENDERS = {"tail check on X": 10, "dev builds": "32 (16 x 2) and 4 repeats on the first two", "oof builds": 0,
           "dev model path (P0), own forms": "about 12 a form: 16 wet + 8 clean dry + 4 oof = 28 forms, about 336",
           "FXK": "per song (P0 + each module) x 2 forms x 2: 12 one-effect songs x 8 + 4 two-effect songs x 12 = 144; "
                  "oof 4 x 4 = 16",
           "dev product searches": "only for songs carrying a passing effect: about 265 a form (measured 253 to 267), "
                                   "at most 24 own forms (16 wet + 8 clean dry), at most about 6.4k",
           "FXW": "2 a preset, at most 64", "dev setter": "at most 52 a form, at most 32 forms: 1,664",
           "dev score beside": "2 a preset, 2 presets a form: at most 128",
           "page": "builds 2 a wet song; product runs about 265 a form; setter at most 52 a form; cards 2 a preset",
           "rate": "the product search measured 0.85 to 1.3 s a render (product-parity-crunch); fresh-process "
                   "prerolled renders unmeasured on X: the first shard reports it"}


# --- the declaration -------------------------------------------------------------------------------------------------------------

GATE = {
    "board_entry": "brd-fx = the product's preset at 0.7.133 plus reverb, delay and tremolo set from the song; opponent "
                   "brd-prod (the shipped preset, every time effect off on every board song); page brde-1",
    "product_change": "on BRDE-above, the product sets time effects from the song (song reading beats research; on a "
                      "conflict the product asks the user: the user, 2026-12-08); Phase 4, a separate plan",
    "cheapest": "wet twins of built songs that already exist; the readability check FXK (about 250 renders with P0 "
                "and the twins) gates every product search (B1); crunch dry forms reuse sealed runs (B2)",
    "next": "FXK: none -> stop, no page; go -> the searches, FXW and the setter (SET); SET-none -> stop; SET-lean -> "
            "freeze, page draw, brde-1 coded by BRDE_TABLE (stopped, held, void, thin, above, unknown, below)",
    "end_to_end": "brde-1 by ear in the song, paired, ties allowed; J0 beside; FXK and FXW are diagnostics (FXK uses "
                  "the true block: an oracle row that only gates the spend)",
}
DRIFT_SIGNALS = ("FXK uses the true effect block (an oracle row): it only chooses which setter to build and gates the "
                 "spend, never adoption", "FXW reads the dry settings against the dry true guitar (a true-DI row)",
                 "the dev score beside is in-sample")
REVIEW = {"verdict": "PASS WITH AMENDMENTS (B1 to B8 binding, N1 to N9 non-binding; the orchestrator accepted all, N2 "
                     "as 'fixed off')",
          "B1": "the readability check first, with a coded stop (FXK_RULE, FXK_EFFECT_TABLE, FXK_RUN_TABLE)",
          "B2": "crunch dev songs and the page's dry crunch controls only from brdd-1's songs with a sealed "
                "product-parity-crunch rebuild run, their inputs checked; clean dry forms only as the false-on "
                "calibration needs (8 on dev: every clean dev song's dry form)",
          "B3": "the user's go before any Phase 1 render (given 2026-12-08); D1's delay reader as a zero-render "
                "baseline on dev, beside",
          "B4": "BRDE_TABLE with every 'when': 90%, BRDE-thin under 8, the void at 85%, the hold, the stop; the deciding "
                "row the pooled two-letter cards; beside wet, dry, by class, clustered by backing session",
          "B5": "the hold without the tremolo-flagged cards, citing F47 and F70, recommending the page be sat",
          "B6": "the guitar-alone switch is an aid only: the in-song rank is the card's answer; a card's use of the aid "
                "is recorded (board_page) and read as a separate diagnostic split, never as an answer; headphones asked",
          "B7": "the page's DI files and factory files disjoint from dev's; the page draw, its blocks and the frozen "
                "setter's hash sealed before any page song is built",
          "B8": "the transfer limits in every outcome (TRANSFER_LIMITS) and the BRDE-above wording",
          "N1": "synced times from the backing's tempo (SYNC_RULE)", "N2": "ping-pong and width fixed off (FIXED)",
          "N3": "4 out-of-family twins (OOF_RULE)", "N4": "the pool, class split and power stated; a 1:4 dry share "
                                                         "when dev's false-on rate is low (dry_share)",
          "N5": "one form a DI file on the page", "N6": "a fresh evaluation counts 2 renders (RENDERS)",
          "N7": "brd-fx's settings are made after product_rebuild's time_effects check and never pass through it "
                "(tested)", "N8": "at most 3 one-letter cards (ONE_LETTER_MAX)",
          "N9": "FXW only where both forms ran; FXW-thin otherwise"}
USER = {"Q1": "song reading wins over research; on a conflict the product asks the user (Phase 4's design)",
        "Q2": "the doubler, width and the amp's spring are out of v1",
        "Q3": "test effects half factory blocks as shipped, half at a reduced level (LEVEL_RULE: x0.5 on the amount)",
        "Q4": ("not put to the user: the orchestrator included the guitar-alone switch as an aid only (B6); it is "
               "built into brde-1's page (board_page.build_brde_page)"),
        "Q5": "GO (2026-12-08)"}
IMPLEMENTER_CALLS = [
    "the 3 bleed-flagged songs stay in the pool, flagged (both letters share the product's dry search, so the bleed "
    "cannot favour one letter); the flag is printed beside",
    "the grid is recomputed on the test population Q3 made (shipped and halved amounts in equal share), so it reaches "
    "the reduced blocks: reverb mix 0.12/0.17/0.29, delay mix 0.09/0.17/0.29, tremolo depth 0.23/0.33/0.52 (the plan's "
    "were the shipped quartiles); decay 1.16/2.59/3.03 and feedback 0.19/0.32 from the factory folder as installed",
    "every FXK and setter evaluation is prerolled, effects on or off, so the two letters of a comparison sit at the "
    "same process position",
    "FXK's J0 rule is mean-only at 0.10 (with the wet mean below 0); its feature rule needs 75% of pairs up and an AUC of "
    "0.75 over at least 3 songs; tremolo is never read by J0 (the plan)",
    "the X tail check (10 renders): r1_ear's probe (planned, 6-s padded, the tail alone), a 12-s padded render and a "
    "repeat of the 6-s one; it passes when the 6-s and 12-s kept renders differ by at most -60 dB of the clip and the "
    "repeat is bit-exact (else a technical stop)",
    "the reduced level is x0.5 on the amount key only (Q3's scale, for the reviewer to check)",
]


AMEND = {
    "verdict": "the code review of the U0-U4 PR (2026-12-08): PASS WITH FIXES, 3 binding and 12 non-binding",
    "binding": {
        "1": ("SET-none is a coded stop at the freeze: thresholds.json written once; the dev score records its sha256; "
              "the freeze refuses unless set-dev.json is sealed at phase_board_fx_dev_outcome, its cell is SET-lean "
              "and its thresholds and their sha256 are thresholds.json's (board_fx_set.freeze_doc, tested)"),
        "2": ("freeze.json records the sha256 of every file the setter runs through (board_fx_set.FROZEN_FILES); "
              "freeze_refusal refuses any later stage on a difference (tested)"),
        "3": ("a non-finite or non-positive J0 in any of a song's FXK records drops the song, counted as 'non-finite "
              "J0' (board_fx.j0_bad, board_fx_run.fxk_songs); in the setter it drops the form, never a chosen point, "
              "and the dev score leaves such a pair out, counted (tested)"),
    },
    "non_binding_done": {
        "1": "every stage refuses unless the product code is 0.7.133's (board_fx_run.require_pin)",
        "2": "FXK's features read on half A of the trimmed stem, carrier and truth, like the setter; whole values beside",
        "3": "D1's delay catch and false-on rates beside the setter's in set-dev.json (zero renders)",
        "4": "brde_outcome takes the alone split (board_page.alone_used) as a beside row; the class counts beside",
        "5": "build_brde_page refuses when more than ONE_LETTER_MAX songs play on one letter, counted where made",
        "6": "the freeze sets an effect whose own dev row's mean is at or above 0 (or has no row) to never, with why",
        "8": "the 4 shared backing sessions named in PAGE_RULE and TRANSFER_LIMITS",
        "9": ("the reused crunch form's answer sha256 is recorded in plan.json (the parity outcome records no per-song "
              "answer, so there is nothing sealed to check it against)"),
        "10": "a fourth grid point per amount key at the shipped 75th percentile (0.34, 0.41, 0.66 as installed)",
        "11": "draw.json records how many drawn delay blocks lie outside 60 to 800 ms",
        "12": "the hold test's skip removed",
        "FXK wet mean": "the wet mean's interval reported beside (j0.g_wet)",
    },
    "non_binding_not_done": {
        "7": ("not searched: the failing kinds' wet songs would add about 1.1k product-search renders; named as a "
              "limit in TRANSFER_LIMITS"),
    },
    "renders": 0,
}


PRE_COMPARE_S = 0.0                      # the one preroll of every compared brd-fx render, after one silent prime
TAIL_AMEND = {
    "decided_by": ("the orchestrator (technical decisions, 2026-12-08): amend, no stop; then, after the silent-prime "
                   "check, option 1: a silent prime and 0 s of preroll everywhere"),
    "why": ("the declared X tail check (dev/tail.json, 10 renders) missed: the 6-s and 12-s kept renders differ by "
            "-1.6 dB of the clip (bar -60), while the priming render's tail alone is silent (-70 LUFS every second) "
            "and the 6-s repeat is bit-exact. X carries nothing over between renders; its output depends on the "
            "process's history (how much audio ran before the kept render, and in how many calls), even with every "
            "time effect off, so no preroll can pass that bar"),
    "render": ("every compared render of brd-fx is board_fx_build.silent_render: a fresh process, exactly one silent "
               "prime of the DI's length with the same settings (discarded; it turns X's host run loop for its "
               "first-render bug and leaves no tail by construction), then the kept render at 0 s of preroll. The "
               "structure is asserted in code (render_doc and render_full refuse any other preroll). On X it is "
               "bit-exact to board.render_preset's DI-primed 0-s render, the sealed reads' convention, so brd-prod "
               "stays on it"),
    "process_structure_caveat": ("X's kept render depends on the process's history, not only on the preroll: one "
                                 "silent prime against two gives -1.4 dB (J0 1.90 / 2.21); one prime of the DI's "
                                 "length against two half-length ones (the same total) -10.9 dB; one double-length "
                                 "prime against two full ones -35.9 dB. So every compared render keeps one structure: "
                                 "a fresh process, one prime of the DI's length, the kept render"),
    "pass": ("the tail check as amended (10 renders): the probe through its clean stock DI, effects on: the "
             "silent-primed kept render, its repeat and the DI-primed kept render (audibility_measure.fresh_render, "
             "0 s); effects off: silent and DI-primed. It passes when the repeat is bit-exact and the silent and DI "
             "primes give the bit-exact same kept render, on and off (the prime's content leaves nothing: no tail). "
             "A miss stays a technical stop"),
    "silent_prime_check": {
        "note": "scratch, 13 renders: a fresh process, one silent prime of the DI's length, the kept render at 0 s",
        "rows": {"(a) repeat": "bit-exact",
                 "(b) effects on: one silent prime vs two": "not equal: -1.4 dB, J0 1.90 / 2.21 (the process's "
                                                             "history, not a tail)",
                 "(c) effects off: silent prime vs the old DI prime at 0 s": "bit-exact",
                 "(d) effects on: silent prime vs the old DI prime at 0 s": "bit-exact (no tail)"},
        "history_check": {"one silent prime vs two half-length (same total), effects on": -10.9,
                          "one double-length prime vs two full (same total), effects on": -35.9},
    },
    "six_s_findings": {
        "note": ("the first amendment, built and then replaced (local side branch board-fx-run-6s-wip, 58871b33, "
                 "never a PR): one 6-s preroll everywhere. Its measurements stand, in scratch, 44 renders: the "
                 "probe kept at 6 s and 12 s of preroll; dB of the output; J0 between the two renders, halves A / B"),
        "rows": {"delay + reverb (the probe)": {"6_vs_12_db": -1.6, "0_vs_6_db": -1.7, "j0": [1.92, 2.19]},
                 "reverb only": {"6_vs_12_db": -2.0, "0_vs_6_db": -1.9, "j0": [1.92, 2.20]},
                 "delay only": {"6_vs_12_db": -12.5, "0_vs_6_db": -11.7, "j0": [0.75, 0.71]},
                 "every time effect off": {"6_vs_12_db": -23.3, "0_vs_6_db": -23.4, "j0": [0.38, 0.50]}},
        "scale": "the probe against the same probe at half the delay and reverb mix, both at 6 s: J0 3.23 / 3.76",
        "effects_off": ("silence in gives silence out (-208 dBFS or below); the gate changes nothing; the difference "
                        "follows the signal (about -43 dBFS in loud parts, -49 in quiet ones, against -18 out); "
                        "cross-correlation lag 0: not a time shift"),
        "block_check": {"note": ("12 renders, effects off: prerolls in samples against 0 samples, dB of the output "
                                 "and J0 A / B; not block alignment (it grows with the offset and is full by about "
                                 "4096 samples), so no block-multiple preroll"),
                        "rows": {"1": [-86.6, 0.0002, 0.0003], "512": [-38.6, 0.0725, 0.0942],
                                 "4096": [-23.3, 0.3806, 0.46], "286720 (70 x 4096)": [-23.1, 0.407, 0.4991],
                                 "288000 (6 s)": [-23.4, 0.3856, 0.4777]}},
    },
    "preroll_scan": ("zero renders: every stored card and score record of the board's reads (608 records, 111 songs: "
                     "board, board-screen, board-clean3, board-dyn, board-realamp) sits at 0 s with no time effect on "
                     "and no song mixes prerolls; cards and scores share board.render_preset (and board_realamp_run's "
                     "and product_parity_crunch's copies of it), so no sealed read compared renders at different "
                     "prerolls; the stored truths are at 0 s too"),
    "one_preroll": ("every compared render of brd-fx is at 0 s after one silent prime: the wet twins' truths, FXK, the "
                    "setter, the dev score beside (brd-fx and brd-prod), FXW; the hold refuses unless both letters' "
                    "records carry the same preroll_s, and the page unless both entries' clip records do (brd-prod's "
                    "clips from board.render_preset at 0 s; brd-fx's must be rendered at 0 s too, not at "
                    "board.render_preset's 6 s for a time effect). Two identical presets so render bit-exact and the "
                    "page's one-letter equality holds; the wet twins' truths sit at 0 s like the stored dry truths"),
    "tail_json": "the first dev/tail.json is moved aside (tail.pre-amend.json, its sha256 recorded) and re-recorded",
    "renders": ("zero in the code; 89 in scratch for the diagnosis (none under board-fx); 10 to re-record the tail "
                "check"),
}


def tail_amend_doc():
    """The code-built part of `phase_board_fx_tail_amend` (the ledger holds it; a test holds them equal)."""
    return json.loads(json.dumps({"amends": [KEY, KEY_AMEND], "this": KEY_TAIL_AMEND, **TAIL_AMEND,
                                  "pre_compare_s": PRE_COMPARE_S}))


# --- the FXK audit's amendment (2026-12-09): wording on the sealed outcome, and the dev stage's beside rows ----------------

ONE_SONG = "f8de47665a08"                # the FXK audit: this song alone carries both J0 passes
LUSH_REVERB_MIX = 0.3                    # the audit's split: a block is lush when its reverb mix is at least 0.3 ...
LUSH_REVERB_DECAY_S = 5.0                # ... or its reverb decay at least 5 s (as resolved, at the block's level)
AMOUNT_KEY = {"reverb": "reverb/reverbMix", "delay": "delay/delayMix", "tremolo": "tremolo/tremoloDepth"}  # REDUCE's
FXK_AUDIT = {
    "audit": ("CONFIRMED WITH CORRECTIONS (2026-12-09, brd-fx-fxk-audit.md): every number of fxk-outcome.json "
              "recomputes from the per-form records and every code follows the declared rules; the corrections are "
              "wording only; fxk-outcome.json is sealed as written, no value changes"),
    "corrections": {
        "1": ("one song carries both J0 passes: f8de47665a08 alone decides them. Without it reverb's separation is "
              "0.065 with g_wet +0.010 (both conditions fail) and delay's 0.086 (under the 0.10 bar); without any other "
              "single song both pass (reverb 0.103 to 0.159, delay 0.114 to 0.149). Reverb's 'g_wet below 0' rests on "
              "f8de47665a08 alone. The reverb and delay passes are not independent evidence: the 3 reverb+delay songs "
              "count in both"),
        "2": ("p_above is the one-sided jackknife-t p of the mean (null: mean at or below 0), a p-value, not a "
              "probability; the hand-back's 'P(<=0)' column reads 'one-sided jackknife-t p (mean <= 0)'"),
        "3": ("tremolo's J0 is not read (declared: J0 never reads tremolo, J0_EFFECTS); its 'passes: false' means not "
              "read, and its separation is a row beside only"),
        "4": ("renders: FXK's 140 include the 4 out-of-family forms' 16; the 14 live songs take 124 (11 single-effect "
              "songs x 8, 3 reverb+delay songs x 12); the 2 dropped songs cost 0 (the declared 160 less 20); with the "
              "builds' 36 and the model's 336, 512 in the run. The other songs' base J0 levels are 2.9 to 6.3 (not "
              "'about 3 to 5')"),
        "5": ("out-of-family rows: on 9d7395b47233's crunch delay the out-of-family wet form takes almost none of the "
              "dry form's penalty (+0.016 against +0.184), the same least-harm signal; on the other three, out-of-family "
              "and dry cannot be told apart (0.009 against 0.023, 0.024 against 0.028, 0.031 against 0.029)"),
        "6": ("the features are blind on the true guitar too: late_early is higher on the wet truth than on the dry "
              "truth in only 3 of 7 reverb songs (inverted on f8de47665a08, -4.25 against +7.42), cep_h in 3 of 7; so "
              "reverb's and delay's features fail because the reader is blind, not only because the stem loses the "
              "tail (if these effects stop later, the next route is a better reader as well as a stem that keeps "
              "tails); mod_p is higher on the truth in 3 of 3, so the tremolo reader sees it"),
        "7": ("a gap in the page draw: 135c131bd235's drawn tremolo runs free at 15 Hz, outside TREMOLO_RANGE_HZ (it was "
              "dropped, so nothing here changes); the setter's candidate rate folds into 1 to 10 Hz and can never match "
              "such a block; the page draw counts free-running tremolo rates outside 1 to 10 Hz "
              "(tremolo_out_of_range), as delay_out_of_range does for the delay"),
    },
    "reading": ("FXK-go follows the declared rule, a lenient spend gate; the dev stage goes ahead as declared. FXK-loop "
                "is not evidence that J0 can set reverb from the song: delay is the sturdier (every song positive, its "
                "interval above 0); reverb's pass is one song. J0 penalises an effect added where there is none more "
                "than it rewards the right one (g_dry about +0.11, g_wet's interval includes 0 on every effect), so the "
                "loop setter will likely be a least-harm chooser with negative thresholds and margins of 0.005 to 0.02 "
                "in ln J0, at the grid's lowest amount; read on the dev stage directly, not a gap study"),
    "dev_beside": {
        "rule": ("reporting rows beside SET_TABLE's cell in set-dev.json (board_fx_set.beside_doc), never rules: no "
                 "threshold, cell, freeze or page changes with them"),
        "a_thresholds": ("each effect's threshold: its value and sign (negative, zero, positive, never) and units (ln "
                         "J0 for a loop effect, the stem's feature for a direct one); the margin between the last "
                         "true-on (the lowest score of a true form switched on) and the first false-on (the highest "
                         "score of a false form), negative when a false form is on; the gap from the threshold down "
                         "to the next score below it"),
        "b_on_calls": ("for each on-call (the setter's decision, combine rule included): its gain (the chosen point's "
                       "ln(J0 point / J0 P)) and whether J0 rewards it (gain below 0) or only penalises it less (gain "
                       "at or above 0)"),
        "c_amounts": ("for each on-call on a form whose truth has the effect: the chosen grid point against the "
                      "truth's amounts (the same keys), the grid point nearest the truth's amount, and whether the "
                      "chosen amount is the grid's lowest"),
        "d_splits": ("the setter's catch and false-on rates and the dev score's row (ln J0 brd-fx / brd-prod, half B) "
                     "by split: lush blocks (reverb mix at least LUSH_REVERB_MIX or reverb decay at least "
                     "LUSH_REVERB_DECAY_S, at the block's level) against modest ones (every other block, songs "
                     "without reverb included), shipped against reduced, clean against crunch; a dry form takes its "
                     "song's group"),
        "e_one_song": ("every row above twice: on every measured dev form, and without ONE_SONG's two forms, at the same "
                       "thresholds (not refitted)"),
        "lush_reverb_mix": LUSH_REVERB_MIX, "lush_reverb_decay_s": LUSH_REVERB_DECAY_S, "one_song": ONE_SONG,
        "amount_key": AMOUNT_KEY,
    },
    "page_draw": ("the page draw records tremolo_out_of_range beside delay_out_of_range: the drawn blocks whose "
                  "tremolo rate lies outside 1 to 10 Hz (a synced rate is already folded; a free-running one keeps its "
                  "shipped rate). Reported, not excluded"),
    "renders": 0,
}


def fxk_audit_doc():
    """The code-built part of `phase_board_fx_fxk_audit_amend` (the ledger holds it; a test holds them equal)."""
    return json.loads(json.dumps({"amends": KEY_FXK_OUT, "this": KEY_FXK_AUDIT, **FXK_AUDIT}))


def _cells(table):
    return {c["code"]: {k: c[k] for k in ("match", "when", "then", "best")} for c in table}


def declaration():
    """The code-built part of the declaration as amended (`phase_board_fx_amend`, after the code review; the ledger
    holds it, a test holds them equal). `phase_board_fx` stays as first declared (append-only)."""
    d = {"keys": {"this": KEY_AMEND, "amends": KEY, "declared_for_later": list(FX_KEYS[2:]), "read_from": SEALS_FROM},
         "amendment": AMEND,
         "names": {"entry": FX, "opponent": PROD, "read": READ, "pair": list(PAIR), "data_folder": f"<data>/{DATA_DIR}",
                   "parts": list(PARTS), "grepped_free": list(NAMES_GREPPED),
                   "code": ["learn/board_fx.py", "learn/board_fx_build.py", "learn/board_fx_run.py",
                            "learn/board_fx_set.py", "learn/board.py (BRDE_TABLE)", "learn/board_page.py (the aid)"]},
         "gate": GATE, "drift_signals": list(DRIFT_SIGNALS), "review": REVIEW, "user": USER,
         "implementer_calls": IMPLEMENTER_CALLS,
         "effects": {"in_scope": list(EFFECTS), "out_of_scope": list(OUT_OF_SCOPE), "factory": FACTORY_RULE,
                     "levels": list(LEVELS), "reduce": REDUCE, "level_rule": LEVEL_RULE, "fixed": FIXED,
                     "sync": SYNC_RULE, "delay_range_ms": list(DELAY_RANGE_MS),
                     "tremolo_range_hz": list(TREMOLO_RANGE_HZ)},
         "pool": POOL_RULE,
         "dev": {"rule": DEV_RULE, "kinds": {k: list(v) for k, v in KINDS.items()}, "per_cell": DEV_PER_CELL,
                 "seed": SEED_DEV, "oof": OOF_RULE, "oof_pedalboard": OOF_PEDALBOARD, "oof_morgan": OOF_MORGAN},
         "fxk": {"rule": FXK_RULE, "bar": FXK_BAR, "feature": FEATURE, "pair_share": PAIR_SHARE, "auc_bar": AUC_BAR,
                 "min_songs": MIN_SONGS, "j0_effects": list(J0_EFFECTS),
                 "effect_table": {"order": [c["code"] for c in FXK_EFFECT_TABLE], "cells": _cells(FXK_EFFECT_TABLE)},
                 "run_table": {"order": [c["code"] for c in FXK_RUN_TABLE], "cells": _cells(FXK_RUN_TABLE)}},
         "fxw": {"rule": FXW_RULE, "table": {"order": [c["code"] for c in FXW_TABLE], "cells": _cells(FXW_TABLE)}},
         "setter": {"grid": {e: {k: list(v) for k, v in g.items()} for e, g in GRID.items()}, "grid_rule": GRID_RULE,
                    "candidates": CANDIDATE_RULE, "rule": SET_RULE,
                    "table": {"order": [c["code"] for c in SET_TABLE], "cells": _cells(SET_TABLE)}},
         "page": {"rule": PAGE_RULE, "size": SIZE_RULE, "base": PAGE_BASE, "dry_share": [1, 3],
                  "dry_share_low": [1, 5], "low_false_on": LOW_FALSE_ON, "target_two_letter": BRDD1_TWO_LETTER,
                  "one_letter_max": ONE_LETTER_MAX, "seed": SEED_PAGE, "hold": HOLD_RULE, "thin": B.BRDE_THIN,
                  "table": {"order": [c["code"] for c in BRDE_TABLE], "cells": _cells(BRDE_TABLE)},
                  "slots": [list(s) for s in B.READ_SLOTS[READ]],
                  "prod_of": {f"{k[0]} {k[1]}": v for k, v in B.PROD_OF.items()},
                  "transfer_limits": list(TRANSFER_LIMITS)},
         "renders": RENDERS, "schemas": SCHEMAS, "runner": runner_doc()}
    return json.loads(json.dumps(d))


RUN_ORDER = ("board_fx draw (sealed: phase_board_fx_draw)", "board_fx_build tail (10 renders)",
             "board_fx_build build (2 a twin; the first two repeated)", "board_fx_build oof (zero renders)",
             "board_fx_run plan", "separate", "rebuild", "model (P0)", "carriers", "fxk", "features (and D1 beside)",
             "fxk-outcome (sealed: phase_board_fx_fxk_outcome)", "dev (FXK-go only; sealed: phase_board_fx_dev)",
             "search", "fxw", "board_fx_set measure", "thresholds", "score (SET_TABLE; sealed: "
             "phase_board_fx_dev_outcome)", "freeze (sealed: phase_board_fx_freeze)",
             "the page draw (sealed: phase_board_fx_page_draw), its builds, product runs and setter, the entries, "
             "the hold, the page: their commands come with the page draw's PR")


def runner_doc():
    """(Stdlib.) The runner's pin and stage order (`board_fx_run`)."""
    from learn import board_fx_run as RUN

    return {"product_commit": RUN.PRODUCT_COMMIT, "pinned": list(RUN.PINNED), "order": list(RUN_ORDER),
            "reuse": "crunch dry forms: product-parity-crunch's sealed folders (phase_product_crunch_route_parity_plan)"}


# --- the command line (zero renders) ----------------------------------------------------------------------------------------

def load_factory():
    """{file relative to FACTORY: {"module/key": str}} over FACTORY_RULE's files."""
    from packs.loader import load_pack

    from learn import r1_ear as R1

    root = pathlib.Path(FACTORY)
    files = sorted(list((root / "Artists").rglob("*.xml")) + list((root / "Neural DSP").rglob("*.xml"))
                   + [root / "Default.xml"])
    pack = load_pack("morgan")
    out = {}
    for f in files:
        _, ed = R1.parse_preset(f, pack)
        out[str(f.relative_to(root))] = {f"{m}/{k}": str(v) for (m, k), v in ed.items()}
    return out


def grid_from(factory):
    """GRID_RULE on a factory set (numpy). -> GRID's shape."""
    import numpy as np

    out = {}
    for e, keys in GRID.items():
        on = [s for s in factory.values() if effects_on(s) and e in effects_on(s)]
        out[e] = {}
        for k, vals in keys.items():
            shipped = np.array([float(s[k]) for s in on])
            v = np.concatenate([shipped, shipped * REDUCE[k]]) if k in REDUCE else shipped
            qs = (25, 75) if k == "delay/delayFeedback" else (25, 50, 75)
            out[e][k] = tuple(round(float(np.percentile(v, q)), 2) for q in qs)
            if k in REDUCE:                                  # the shipped upper quartile (non-binding 10)
                out[e][k] += (round(float(np.percentile(shipped, 75)), 2),)
    return out


def tempo_of(backing):
    """N1: the backing's tempo (analysis.features.tempo on its mean channel), or None."""
    import numpy as np

    from analysis import features as F

    b = np.asarray(backing, np.float64)
    return F.tempo(b.mean(1) if b.ndim == 2 else b, B.CARRIER_SR)


def resolved_blocks(draw, factory, data=None):
    """Each drawn song's block resolved (N1's tempo read from its stored backing; numpy): adds "tempo" and "block"."""
    import numpy as np

    for s in draw["songs"]:
        bk = np.load(B.song_dir(s["tag"], song_root(s, data)) / B.SONG_FILES["backing"])
        s["tempo"] = tempo_of(bk)
        s["block"] = block_settings(factory[s["file"]], s["effects"], s["level"], s["tempo"])
        s["wet"] = wet_tag(s)
    for o in draw["oof"]:
        o["oof"] = oof_tag(o)
    return draw


def cmd_table(_args):
    for name, table, why in (("FXK_EFFECT_TABLE", FXK_EFFECT_TABLE, fxk_table_problems()),
                             ("FXK_RUN_TABLE", FXK_RUN_TABLE, []), ("FXW_TABLE", FXW_TABLE, fxw_table_problems()),
                             ("SET_TABLE", SET_TABLE, set_table_problems()),
                             ("BRDE_TABLE", BRDE_TABLE, B.brde_table_problems())):
        print(f"{name}: {[c['code'] for c in table]}; guard: {why or 'passes'}")


def cmd_declare(_args):
    print(json.dumps(declaration(), indent=1))


def delay_out_of_range(songs):
    """(Pure.) The code review's non-binding 11: how many drawn blocks hold a delay time outside 60 to 800 ms (a
    non-synced factory delay keeps its shipped time; the setter's candidate folds into the range)."""
    lo, hi = DELAY_RANGE_MS
    bad = [s["tag"] for s in songs if "delay" in s.get("effects", ())
           and not lo <= float((s.get("block") or {}).get("delay/delayTime", lo)) <= hi]
    return {"count": len(bad), "tags": bad, "range_ms": list(DELAY_RANGE_MS)}


def tremolo_out_of_range(songs):
    """(Pure.) The FXK audit's correction 7: how many drawn blocks hold a tremolo rate outside 1 to 10 Hz (a synced rate
    is folded by block_settings; a free-running one keeps its shipped rate, which the setter's folded candidate can
    never match). For the page draw, beside delay_out_of_range."""
    lo, hi = TREMOLO_RANGE_HZ
    bad = [s["tag"] for s in songs if "tremolo" in s.get("effects", ())
           and not lo <= float((s.get("block") or {}).get("tremolo/tremoloRate", lo)) <= hi]
    return {"count": len(bad), "tags": bad, "range_hz": list(TREMOLO_RANGE_HZ)}


def cmd_draw(a):
    pool = load_pool(a.data_dir)
    factory = load_factory()
    d = dev_draw(pool, factory)
    why = dev_draw_refusal(d)
    if why:
        raise SystemExit(f"the dev draw breaks its rule: {why}")
    d = resolved_blocks(d, factory, a.data_dir)
    grid = grid_from(factory)
    doc = {"schema": SCHEMAS["draw"], "seed": SEED_DEV, "rule": DEV_RULE, "pool": len(pool),
           "pool_counts": {c: sum(1 for r in pool if r["cls"] == c) for c in ("clean", "crunch")},
           "factory_files": len(factory), "grid_now": {e: {k: list(v) for k, v in g.items()} for e, g in grid.items()},
           "grid_equal": {e: {k: list(v) for k, v in g.items()} for e, g in grid.items()} == {
               e: {k: list(v) for k, v in g.items()} for e, g in GRID.items()}, **d}
    doc["delay_out_of_range"] = delay_out_of_range(doc["songs"])
    for s in doc["songs"]:
        print(f"{s['cls']:6} {s['tag']} -> {s['wet']} {s['kind']:12} {s['level']:8} tempo "
              f"{s['tempo'] if s['tempo'] is None else round(s['tempo'], 1)} file {s['file']}")
    print(f"pool {len(pool)} ({doc['pool_counts']}); {len(factory)} factory files; grid equal to GRID: "
          f"{doc['grid_equal']}")
    if a.dry_run:
        return
    p = part_root("dev", a.data_dir) / "draw.json"
    if p.exists():
        raise SystemExit(f"{p} exists: drawn once")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=1, default=float) + "\n")
    print(f"for the ledger's {KEY_DRAW}: draw.json sha256 {B.file_sha(p)}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_fx", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("table").set_defaults(fn=cmd_table)
    sub.add_parser("declare").set_defaults(fn=cmd_declare)
    p = sub.add_parser("draw")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_draw)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
