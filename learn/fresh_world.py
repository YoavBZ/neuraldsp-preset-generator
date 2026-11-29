"""Route 3's fresh evaluation parts (`docs/scratch-fresh-plan.md`; ledger `preset-ladder` `phase_scratch_fresh`, then
`phase_scratch_fresh_draw` and `phase_scratch_fresh_units`): the sealed fresh world the fine-tuned LOUDAR prior is
read on, built in the shape the shared search steps already read, so `learn/scratch_fresh.py` scores it with
unchanged code.

    $MAIN -m learn.fresh_world inventory               # zero renders: the lists, T0's A1-A6, overlaps, the power print
    $MAIN -m learn.fresh_world page                    # zero renders: the scope cards ("too low or metal-style")
    $MAIN -m learn.fresh_world scope-answers --store F # the sitting's export -> scope/verdicts.json
    $MAIN -m learn.fresh_world draw                    # zero renders: draw.json + refused-for-training.json
    # draw.json's sha256 (and the export's) committed to the route branch as phase_scratch_fresh_draw, with the
    # training manifest's, before any training step
    $MAIN -m learn.fresh_world records                 # zero renders: the capture plan (`cap` parts' DI sections)
    $NAM -I ~/ndsp-presets/tools/nam-tools/nam_notk.py learn/fresh_world.py nam-records PLAN OUT   # the captures
    $MAIN -m learn.fresh_world units                   # renders (S for the lag, Cen once): units.json, cen-judge.json
    $MSST -m learn.fresh_world sep --device mps        # the stems (never beside a render)
    $MAIN -m learn.fresh_world check --mode stored|fresh   # the two adapter proofs on two of the 47 (renders)
    # units.json's and stems.json's sha256 committed to the route branch as phase_scratch_fresh_units before any
    # LOUDAR run, search or score opens a fresh part

**The draw rule (F0, pure).** The fresh set is built in this order until it holds `TARGET_CLUSTERS` (31) DI-file
clusters after the scope answers: (1) every clean/crunch-pool file whose DI was heard clean (`pool_files`); (2) the
small library bands (`SMALL_BANDS`, under 0.05 h each, not catalogue metal), in seeded order, moved whole from training
to test; (3) only if still short, Strobe's and MekaPhil's T0-admitted files, in seeded order (they need a section
screen first: without one the draw stops). `NEVER_MOVED` bands never move; `METAL_BANDS` are out of both sides with no
card. No minimum: `power` prints what the realised count can read.

**Units.** One part a DI file; a second part (another clean section) to files with two or more, in seeded order, up to
`MAX_PARTS`. Amps rotate over the files from a seeded offset (BKS's rule). Kind `real`: the file's own amp track passes
T0's A1-A6 by measurement on the part's section (anything that would go to the ear counts as not passed); kind `cap`:
any other file takes a seeded capture from batch 3's 27 heard "amp" (outside cap1 and n12), at most `CAPTURE_PARTS` (2)
parts a capture, the capture classes balancing clean against crunch. Partners among the fresh parts only
(`scratch_search.with_partners`). The lender is a ladder-lent example of the part's class from another band and no
fresh band (`lender_pool`). Cards: `CARDS` (16), one a DI file, at most 2 a band, class and kind in proportion
(largest remainder), seeded.

**The export the training side refuses** (`refused-for-training.json`, beside draw.json; `learn/prior_tune.py` reads
it): {"draw_sha256", "bands", "di_files", "paths", "sessions"}; `training_refusal` is its pure reader.

**The look-alike.** `FreshStored` holds `units[(set, unit, amp)]["prt"]` (di_path, start_s, sd, track, ...) and
`cen_judge(k)` -> {A, B} in `note_replay.Stored`'s shape, so `scratch_search.run_part` and `score_row_part` run
unchanged; `load_ref_blank` is `scratch_search.load_ref_blank` for the fresh stems. Both are proven on two of the 47
(`check`: stored mode reproduces row (c)'s first 10 evaluations and score; fresh mode recomputes lag and class from
scratch, Cen from `ladder/centres.json`, no `start_ref`, and repeats a fixed setting's search-half distance within
0.005).

Every command refuses unless this checkout runs the route branch's code (this module and `PINNED`) and keys (the
`phase_scratch_fresh*` keys), and the route branch holds the keys it reads (`ROUTE_BRANCH`: seals are commits pushed
there before the guarded step). The pure parts are tested in tests/test_fresh_world.py on the light CI runner.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import random
import statistics
import sys
import time

LEDGER_ID = "preset-ladder"
PLAN = "docs/scratch-fresh-plan.md"
ROUTE_BRANCH = "route3-loudar"            # the guards read the ledger and the code from origin/<this>
KEY_PREFIX = "phase_scratch_fresh"
PHASE = KEY_PREFIX                        # the declaration
PHASE_DRAW = f"{KEY_PREFIX}_draw"         # draw.json's and the export's sha256: before any training step
PHASE_UNITS = f"{KEY_PREFIX}_units"       # units.json's and stems.json's sha256: before any fresh part is opened
MODULE = "learn/fresh_world.py"
PINNED = ("learn/scratch_search.py", "learn/scratch_notes.py", "learn/scratch_exact.py", "learn/note_replay.py",
          "learn/preset_ladder.py", "learn/pipeline_fix.py", "learn/verify_tracks.py", "learn/trusted_data.py",
          "learn/cc_pool.py", "learn/capture_labels.py", "learn/capture_units.py", "learn/prior_probe.py",
          "learn/di_scope.py", "learn/scope_page.py", "learn/clean_di.py", "learn/pretrain_set.py",
          "learn/route_guard.py")
CODE_FILES = (MODULE,) + PINNED

SEED = 20261901                           # the draw: band order, late order, second parts, sections, amps, halves
CAPTURE_SEED = 20261902                   # the captures' assignment
LEND_SEED = 20261903                      # the lenders
CARD_SEED = 20261904                      # the 16 listening cards
SCOPE_SEED = 20261905                     # the scope page's card order and ids
SET = "fresh"                             # every fresh part's `set` (one set: partners never reach the 47)
AMPS = ("ac20", "pr12", "sw50r")          # scratch_search.AMPS: the rotation order
PARTS_PER_FILE = 2
TARGET_CLUSTERS = 31
MAX_PARTS = 47                            # holds the spend near 40k renders
CAPTURE_PARTS = 2                         # fix 3: at most this many parts a capture
CARDS = 16
CARDS_PER_BAND = 2
CLASSES = ("clean", "crunch")
KINDS = ("real", "cap")
SMALL_BAND_HOURS = 0.05

# The draw's lists (revision 2's counts; `inventory` recomputes each from the stored files and stops on a difference)
POOL_OUT_BANDS = ("BKS", "The Maybe Next Years", "Fytakyte")   # the dev set, NS, BKS's re-host
SMALL_BANDS = ("Dark Ride", "John Morgan Kimock", "Starnes And Shah", "Swatkins", "The Long Wait",
               "The Travelling Band", "Timo And The Timezone")          # 16 files, 0.144 h
NEVER_MOVED = ("Ale Lak", "Dom McLennon", "Doom Flamingo", "Eggy")
METAL_BANDS = ("Cnoc An Tursa", "Death Of A Romantic", "Hollow Ground", "Renesans", "Storm Of Particles")
LATE_BANDS = ("MekaPhil", "Strobe")
EXPECTED = {"pool_files": 18, "pool_bands": 7, "small_files": 16, "late_files": 13, "captures": 27}
STEPS = ("pool", "small", "late")

# Scope cards (the question only: too low or metal-style; every other stored ear verdict is reused)
SCOPE_VERDICTS = (("keep", "Keep", "K"), ("heavy", "Drop: too low or too metal", "D"),
                  ("processed", "Drop: processed", "P"), ("unsure", "Not sure", "N"))   # di_scope's four, its order
PROCESSED = "processed"                   # an untrusted DI on both sides: never a fresh part, never a training file
# Declared corrections of stored scope answers, by build and card id, with the user's words and date. Build
# 54f287e91ad6 had no "processed" button: the user's 9 "Drop: too low or too metal" there were processed DIs.
SCOPE_CORRECTIONS = {
    "54f287e91ad6": {"from": "heavy", "to": PROCESSED, "date": "2026-11-29",
                     "words": ("the user (2026-11-29, relayed by the orchestrator): on the scope page build "
                               "54f287e91ad6 the 9 files marked 'Drop: too low or too metal' were really processed; "
                               "the page had no 'processed' button"),
                     "cards": ("f0e8ab65532", "f3137fea87f", "f3741a557f4", "f513d555bbb", "fa39569fdca",
                               "fbe9b48a701", "fe7f03dbffe", "ff415daeb92", "ff9a1c33515")}}
SCOPE_INTRO = ("dry guitar recordings (DIs), each on its own, looping. Keep one if it fits the clean and crunch guitar "
               "parts the test should hold. Drop it if it is tuned too low or played too metal for that, or if it "
               "sounds processed (not a plain DI). Only Keep stays in, so Not sure counts as dropped. All are set to "
               "the same loudness. ")
SCOPE_WINDOW_S = 10.0
LEAK_WORDS = ("cambridge", "telefunken", "ElecGtr", "DI.wav", "Gtr", "fresh", "pool")

# Power (fix 2): the stored analogues of the deciding figures and the planning table's cluster counts
POWER_CLUSTERS = (12, 18, 24, 31)
POWER_EFFECTS = (-0.15, -0.20, -0.25)
POWER_SEEN = {"G_tuned": 0.270, "D_rel": 0.115, "G_true": 0.186}   # revision 2's SDs, to 3 places
BIG = 0.10                                # scratch_search.BIG: "better" needs the mean at -0.10 or beyond


# --- small pure helpers ----------------------------------------------------------------------------------------------

def tag(s):
    """(Pure.) A name's public 12-hex tag (git gets titles only: no paths, part keys or files)."""
    return hashlib.sha256(str(s).encode()).hexdigest()[:12]


def seeded(xs, seed):
    """(Pure.) The sorted items in a seeded order."""
    out = sorted(xs)
    random.Random(str(seed)).shuffle(out)
    return out


def session_of(di):
    """(Pure.) 'set/Session_Full/file.wav' -> 'set/Session_Full' (`preset_ladder.session_of_di`'s rule)."""
    return di.rsplit("/", 1)[0]


def pkey(di, start_s, amp):
    """(Pure.) A fresh part's key: the DI file, its section start and the amp."""
    return f"{SET}__{di}@{float(start_s):.1f}|{amp}"


# --- F0: the exclusions and the lists (pure) ---------------------------------------------------------------------------

def out_reason(band, held=(), vreal=(), left_out=()):
    """(Pure.) Why a band never gives a fresh part, or None: catalogue metal (out of both sides), the dev set, NS and
    BKS's re-host, a held band (`capture_labels.HELD_BANDS`: V-real, the known answers, the reserve's bands), V-real or
    an untrusted band."""
    if band in METAL_BANDS:
        return "catalogue metal: out of both sides, no card"
    if band in POOL_OUT_BANDS:
        return "the dev set, NS or BKS's re-host"
    if band in held:
        return "a held band"
    if band in vreal:
        return "a V-real band"
    if band in left_out:
        return "untrusted (left out)"
    return None


def pool_files(sections, verdicts, held=(), vreal=(), left_out=()):
    """(Pure.) Step 1's candidates: the pool's clean, disjoint sections on files whose DI was heard clean (the pool's
    2026-10-30 ear pages; "processed", "hum" or never heard is out), bands not excluded. sections: sections.json's
    rows; verdicts: cc/verdicts.json's `dis`. -> {di: {band, path, sections: [start_s], step}}."""
    out = {}
    for s in sections:
        if not (s.get("clean") and s.get("disjoint")):
            continue
        b = s.get("band")
        if out_reason(b, held, vreal, left_out):
            continue
        v = verdicts.get(s["di"]) or {}
        if v.get("ear") != "clean":
            continue
        r = out.setdefault(s["di"], {"band": b, "path": s["path"], "sections": [], "step": "pool"})
        r["sections"].append(float(s["start_s"]))
    for r in out.values():
        r["sections"] = sorted(set(r["sections"]))
    return out


def band_hours(sections):
    """(Pure.) {band: {hours, files}} of counted sections."""
    out = {}
    for s in sections:
        r = out.setdefault(s["band"], {"hours": 0.0, "files": set()})
        r["hours"] += (float(s["end_s"]) - float(s["start_s"])) / 3600
        r["files"].add(s["di"])
    return {b: {"hours": v["hours"], "files": len(v["files"])} for b, v in sorted(out.items())}


def small_bands(hours, limit=SMALL_BAND_HOURS):
    """(Pure.) The library bands step 2 may move: under `limit` hours, not catalogue metal, never one of NEVER_MOVED.
    hours: `band_hours` of the library's counted sections."""
    return tuple(sorted(b for b, v in hours.items() if v["hours"] < limit and b not in METAL_BANDS
                        and b not in NEVER_MOVED))


def small_files(sections, bands=SMALL_BANDS):
    """(Pure.) Step 2's candidates: the counted library sections of `bands`. -> {di: {band, path, sections, step}}."""
    out = {}
    for s in sections:
        if s["band"] in bands:
            r = out.setdefault(s["di"], {"band": s["band"], "path": s["path"], "sections": [], "step": "small"})
            r["sections"].append(float(s["start_s"]))
    for r in out.values():
        r["sections"] = sorted(set(r["sections"]))
    return out


def late_files(admitted, intake_dis, paths=None):
    """(Pure.) Step 3's candidates: T0's admitted intake DIs of LATE_BANDS (no section screen stored: sections None;
    the scope card plays the window the ear heard). admitted: verified.json's `intake_admitted`; intake_dis: its
    `intake_dis`; paths: {di: path} from the intakes' inventory rows."""
    out = {}
    for di in admitted:
        rec = intake_dis.get(di) or {}
        if rec.get("band") in LATE_BANDS:
            heard = rec.get("heard") or []
            out[di] = {"band": rec["band"], "path": (paths or {}).get(di), "sections": None, "step": "late",
                       "heard_at": float(heard[0][0]) if heard and heard[0] else 0.0}
    return out


def late_sections(cands, tune_inv):
    """(Pure.) The late files' sections from the training side's section screen (`prior_tune inventory`:
    PF/fs/tune/inventory.json `strobe_meka.sections`, {di: [start_s]}). Refuses a missing, dry or unscreened training
    inventory; a late file the screen gives no clean section keeps [] (it gives no part). -> cands, updated."""
    if not isinstance(tune_inv, dict):
        raise SystemExit("no training inventory (PF/fs/tune/inventory.json): `prior_tune inventory` runs first")
    if tune_inv.get("dry"):
        raise SystemExit("the training inventory is a dry record: its section screen did not run")
    secs = (tune_inv.get("strobe_meka") or {}).get("sections")
    if not isinstance(secs, dict):
        raise SystemExit("the training inventory carries no Strobe/MekaPhil section screen (strobe_meka.sections)")
    out = dict(cands)
    for di, c in cands.items():
        if c["step"] == "late":
            out[di] = dict(c, sections=sorted({float(s) for s in (secs.get(di) or [])}))
    return out


def list_refusal(got, expected=EXPECTED):
    """(Pure.) Why the recomputed lists are not revision 2's counts, or None. got: {name: count}."""
    bad = {k: (got.get(k), v) for k, v in expected.items() if got.get(k) != v}
    return f"the lists do not reproduce revision 2's counts (got, expected): {bad}" if bad else None


# --- F0: the draw rule (pure) ------------------------------------------------------------------------------------------

def scope_kept(di, scope):
    """(Pure.) Only Keep stays in; an unheard card refuses the draw (`draw_files` reports it)."""
    return (scope or {}).get(di) == "keep"


def draw_files(cands, scope, seed=SEED, target=TARGET_CLUSTERS, small=SMALL_BANDS):
    """(Pure.) The three-step rule. cands: {di: {band, step, sections}}; scope: {di: verdict}. Step 1 takes every pool
    file kept; step 2 moves small bands whole, in seeded order, while the kept files number under `target` (a moved
    band's every file leaves training, its dropped ones too); step 3, still short, takes late files in seeded order
    while under `target`. A file a step would read with no scope answer stops the draw (`unheard`); a late file with
    no section screen stops it (`unscreened`). -> {files, moved_bands, late_used, clusters, short, unheard,
    unscreened, dropped}."""
    files, moved, late_used, unheard, unscreened, dropped = [], [], [], [], [], []

    def take(di):
        if di not in (scope or {}):
            unheard.append(di)
        elif scope_kept(di, scope):
            files.append(di)
        else:
            dropped.append(di)
    for di in sorted(d for d, c in cands.items() if c["step"] == "pool"):
        take(di)
    for b in seeded([x for x in small if x not in NEVER_MOVED and x not in METAL_BANDS], f"{seed}|bands"):
        if len(files) >= target:
            break
        moved.append(b)
        for di in sorted(d for d, c in cands.items() if c["step"] == "small" and c["band"] == b):
            take(di)
    if len(files) < target:
        for di in seeded([d for d, c in cands.items() if c["step"] == "late"], f"{seed}|late"):
            if len(files) >= target:
                break
            if cands[di].get("sections") is None:
                unscreened.append(di)
                continue
            if not cands[di]["sections"]:                  # screened, no clean section: no part, no cluster
                continue
            late_used.append(di)
            take(di)
    return {"files": files, "moved_bands": moved, "late_used": late_used, "clusters": len(files),
            "short": len(files) < target, "unheard": sorted(unheard), "unscreened": sorted(unscreened),
            "dropped": sorted(dropped)}


def usable_sections(c):
    """(Pure.) A file's sections a part may take: for `real`, those its passing amp track passed A1-A6 on; for `cap`,
    every clean section."""
    return sorted(c.get("real_sections") or []) if c.get("kind") == "real" else sorted(c.get("sections") or [])


def assign_parts(files, cands, seed=SEED, per_file=PARTS_PER_FILE, max_parts=MAX_PARTS, amps=AMPS):
    """(Pure.) One part a file; a second part to files with two or more usable sections, in seeded order, up to
    `max_parts`. Each file's sections are a seeded sample; its amps rotate from a seeded offset (file j, part i:
    amps[(off + 2j + i) % 3], BKS's rule in `scratch_search.subset`); its search half seeded per part.
    -> [{pkey, di, band, kind, start_s, amp, search, held, part_no, track}]."""
    rng = random.Random(f"{seed}|parts")
    off = rng.randrange(len(amps))
    fs = sorted(files)
    want = {di: 1 for di in fs}
    for di in seeded([d for d in fs if len(usable_sections(cands[d])) >= per_file], f"{seed}|second"):
        if sum(want.values()) >= max_parts:
            break
        want[di] = per_file
    out = []
    for j, di in enumerate(fs):
        c = cands[di]
        secs = usable_sections(c)
        if not secs:
            continue
        r = random.Random(f"{seed}|sections|{di}")
        picked = r.sample(secs, min(want[di], len(secs)))
        for i, st in enumerate(picked):
            amp = amps[(off + per_file * j + i) % len(amps)]
            search = random.Random(f"{seed}|half|{di}|{st}").choice(("A", "B"))
            out.append({"pkey": pkey(di, st, amp), "di": di, "band": c["band"], "kind": c.get("kind", "cap"),
                        "start_s": st, "amp": amp, "search": search, "held": "B" if search == "A" else "A",
                        "part_no": i, "track": c.get("track") if c.get("kind") == "real" else None,
                        "cls": (c.get("classes") or {}).get(str(st)) if c.get("kind") == "real" else None})
    return out[:max_parts]


def assign_captures(parts, captures, seed=CAPTURE_SEED, cap=CAPTURE_PARTS):
    """(Pure.) Each `cap` part's capture, in seeded order: the class now fewer across the parts (the real parts' own
    classes counted) is taken (a tie by the seed), then among that class's captures under `cap` uses and not already on
    the part's DI file, the least used, seeded; the other class when that one is spent. A part left with none is
    refused. captures: {id: cls}. -> (parts with capture and cls, refused [pkey])."""
    count = {c: sum(p.get("cls") == c for p in parts if p["kind"] == "real") for c in CLASSES}
    uses = {k: 0 for k in captures}
    on_file = {}
    out, refused = {p["pkey"]: dict(p) for p in parts}, []
    rng = random.Random(f"{seed}|ties")
    for k in seeded([p["pkey"] for p in parts if p["kind"] == "cap"], f"{seed}|order"):
        p = out[k]
        lo = min(CLASSES, key=lambda c: (count[c], rng.random()))
        got = None
        for cls in (lo, next(c for c in CLASSES if c != lo)):
            free = [q for q in sorted(captures) if captures[q] == cls and uses[q] < cap
                    and q not in on_file.get(p["di"], ())]
            if free:
                least = min(uses[q] for q in free)
                got = seeded([q for q in free if uses[q] == least], f"{seed}|{k}")[0]
                break
        if got is None:
            refused.append(k)
            continue
        uses[got] += 1
        on_file.setdefault(p["di"], set()).add(got)
        p["capture"], p["cls"] = got, captures[got]
        count[captures[got]] += 1
    kept = [out[p["pkey"]] for p in parts if p["pkey"] not in refused]
    return kept, sorted(refused)


def ids_and_rig(p):
    """(Pure.) A fresh part's identities and rig for `scratch_search.eligible`: the DI file, and a capture's id; the rig
    is the capture or the session's own amp track."""
    ids = [["di", p["di"]]] + ([["capture", p["capture"]]] if p.get("capture") else [])
    rig = f"cap/{p['capture']}" if p.get("capture") else f"{session_of(p['di'])}/{p.get('track')}"
    return sorted(ids), rig


def lender_pool(lent, part_band):
    """(Pure.) The lender pool for a part: the ladder's lent examples (`lends.json`'s units) by class and section, from
    any band but the part's own (the plan's rule; `phase_scratch_fresh_draw_rules`). A lender may be a fresh band: it
    gives only the noG mix's backing (no other guitar, never a DI), so no fresh DI is exposed; today's lent examples
    are almost all fresh bands, and with them barred no clean lender is left. A catalogue-metal band never lends
    (`phase_scratch_fresh_lender_metal`): the user's scope is clean/crunch, so a heavy backing under a crunch part is
    out of scope. lent: [{cls, section, lend, band}]. -> ({cls: {section: [i]}}, {section: session})."""
    pool, sess = {}, {}
    for u in lent:
        if u["band"] == part_band or u["band"] in METAL_BANDS:
            continue
        pool.setdefault(u["cls"], {}).setdefault(u["section"], set()).add(u["lend"])
        sess[u["section"]] = u["section"].split("@", 1)[0].rsplit("/", 1)[0]
    return {c: {s: sorted(v) for s, v in sorted(d.items())} for c, d in sorted(pool.items())}, sess


LENT_FIELDS = ("cls", "section", "lend", "band")


def lent_refusal(lent):
    """(Pure.) Why the ladder's lent examples cannot feed `lender_pool`, or None: every unit carries LENT_FIELDS."""
    bad = [i for i, u in enumerate(lent or []) if not isinstance(u, dict) or any(u.get(f) is None for f in LENT_FIELDS)]
    if not lent or bad:
        return f"lends.json's units lack {list(LENT_FIELDS)} ({len(bad)} of {len(lent or [])}): the draw stops"
    return None


def draw_lender(unit, cls, pool, seed=LEND_SEED):
    """(Pure.) A unit's lender: a section of its class's pool, seeded by the unit, then an example of it (the ladder's
    `draw_lender` with the band rule applied to the pool). -> (section, example id) or None."""
    secs = sorted(pool.get(cls, {}))
    if not secs:
        return None
    rng = random.Random(f"{seed}|fresh-lend|{unit}")
    s = rng.choice(secs)
    return s, rng.choice(pool[cls][s])


def largest_remainder(counts, n):
    """(Pure.) n seats split over {stratum: count} in proportion, largest remainder (ties by stratum name)."""
    tot = sum(counts.values())
    if tot == 0 or n <= 0:
        return {k: 0 for k in counts}
    raw = {k: n * v / tot for k, v in counts.items()}
    seats = {k: int(math.floor(x)) for k, x in raw.items()}
    for k in sorted(counts, key=lambda k: (-(raw[k] - seats[k]), k))[:n - sum(seats.values())]:
        seats[k] += 1
    return seats


def draw_cards(parts, seed=CARD_SEED, n=CARDS, per_band=CARDS_PER_BAND):
    """(Pure.) The listening cards: one a DI file (its first part), at most `per_band` a band, (class, kind) strata in
    proportion to the draw's files (largest remainder), files seeded within a stratum; a stratum the band cap leaves
    short is filled from the others in seeded order (reported). -> (cards [pkey], short strata {stratum: seats})."""
    first = {}
    for p in sorted(parts, key=lambda p: (p["di"], p["part_no"])):
        first.setdefault(p["di"], p)
    strata = {}
    for p in first.values():
        strata.setdefault(f"{p['cls']}|{p['kind']}", []).append(p)
    seats = largest_remainder({k: len(v) for k, v in strata.items()}, min(n, len(first)))
    band_n, cards, short = {}, [], {}
    order = {k: seeded([p["pkey"] for p in v], f"{seed}|{k}") for k, v in strata.items()}
    by = {p["pkey"]: p for p in first.values()}
    for k in sorted(strata):
        got = 0
        for q in order[k]:
            if got >= seats[k]:
                break
            if band_n.get(by[q]["band"], 0) < per_band:
                cards.append(q)
                band_n[by[q]["band"]] = band_n.get(by[q]["band"], 0) + 1
                got += 1
        if got < seats[k]:
            short[k] = seats[k] - got
    for q in seeded([q for v in order.values() for q in v], f"{seed}|fill"):
        if len(cards) >= min(n, len(first)):
            break
        if q not in cards and band_n.get(by[q]["band"], 0) < per_band:
            cards.append(q)
            band_n[by[q]["band"]] = band_n.get(by[q]["band"], 0) + 1
    return sorted(cards), short


def refused_for_training(draw):
    """(Pure.) The export `learn/prior_tune.py` reads: every band and DI file of the fresh draw (each band with a fresh
    file, and each moved band whole), their paths and sessions."""
    bands = sorted({p["band"] for p in draw["parts"]} | set(draw.get("moved_bands") or []))
    dis = sorted({p["di"] for p in draw["parts"]})
    return {"plan": PLAN, "ledger": f"{LEDGER_ID} {PHASE}", "draw_sha256": draw.get("sha256_of_parts"),
            "bands": bands, "di_files": dis, "paths": sorted({p["path"] for p in draw["parts"] if p.get("path")}),
            "sessions": sorted({session_of(d) for d in dis}),
            "untrusted_di_files": untrusted_dis(draw.get("scope") or {})}


def untrusted_dis(scope):
    """(Pure.) The DI files heard processed: untrusted on both sides (never a fresh part, never a training file)."""
    return sorted(d for d, v in (scope or {}).items() if v == PROCESSED)


def training_refusal(band=None, di=None, path=None, export=None):
    """(Pure.) Why the training side must refuse a band, DI file or path, or None. export: refused-for-training.json."""
    e = export or {}
    if di is not None and di in (e.get("untrusted_di_files") or ()):
        return "a DI heard processed: untrusted on both sides"
    if band is not None and band in (e.get("bands") or ()):
        return f"band {band!r} is in the fresh draw"
    if di is not None and (di in (e.get("di_files") or ()) or session_of(di) in (e.get("sessions") or ())):
        return "a DI file of the fresh draw's sessions"
    if path is not None and str(path) in (e.get("paths") or ()):
        return "a path of the fresh draw"
    return None


def partnered(parts):
    """(Pure.) Partners among the fresh parts only (`scratch_search.with_partners`). -> (parts, refused)."""
    from learn import scratch_search as S

    return S.with_partners(parts)


# --- F1: the power print (pure) ----------------------------------------------------------------------------------------

T90 = {1: 6.314, 2: 2.920, 3: 2.353, 4: 2.132, 5: 2.015, 6: 1.943, 7: 1.895, 8: 1.860, 9: 1.833, 10: 1.812,
       11: 1.796, 12: 1.782, 13: 1.771, 14: 1.761, 15: 1.753, 16: 1.746, 17: 1.740, 18: 1.734, 19: 1.729, 20: 1.725,
       21: 1.721, 22: 1.717, 23: 1.714, 24: 1.711, 25: 1.708, 26: 1.706, 27: 1.703, 28: 1.701, 29: 1.699, 30: 1.697,
       40: 1.684, 60: 1.671, 120: 1.658}   # `pretrain_set.T90`


def t90(df):
    return T90[max(k for k in T90 if k <= df)]


def cluster_sd(values, cluster_of):
    """(Pure.) The SD of cluster means. -> (clusters, sd or None)."""
    by = {}
    for k, v in values.items():
        if v is not None and k in cluster_of:
            by.setdefault(cluster_of[k], []).append(v)
    means = [statistics.fmean(v) for v in by.values()]
    return len(means), (statistics.stdev(means) if len(means) > 1 else None)


def _phi(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def chance_better(true, sd, n, big=BIG):
    """(Pure.) The chance `paired_reading` reads "better" for a true mean `true` (normal approximation): the mean below
    both -half-width and -big. -> (half-width, chance)."""
    hw = t90(n - 1) * sd / math.sqrt(n)
    thr = min(-hw, -big)
    return hw, _phi((thr - true) / (sd / math.sqrt(n)))


def power_table(sds, clusters=POWER_CLUSTERS, effects=POWER_EFFECTS):
    """(Pure.) Fix 2: the chance each figure reads better at each cluster count and true effect, DI-file SDs; the band
    level read uses the DI-file SD as a stand-in (mildly optimistic: the stored rows had mostly 2-part clusters; the
    real band SD is unknown and likely larger). D_rel's SD is the floor case (the stored pair shares one prior)."""
    out = {}
    for name, sd in sds.items():
        out[name] = {str(n): {"half_width": round(chance_better(-0.2, sd, n)[0], 3),
                              **{f"{e:+.2f}": round(chance_better(e, sd, n)[1], 2) for e in effects}}
                     for n in clusters} if sd else None
    return out


# --- the route branch's guards ----------------------------------------------------------------------------------------

def own_keys(entry):
    return {k: v for k, v in (entry or {}).items() if k.startswith(KEY_PREFIX)}


def keys_refusal(local, route):
    a, b = own_keys(local), own_keys(route)
    if a != b:
        return (f"this checkout's {sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))} differ from "
                f"{ROUTE_BRANCH}'s: pull the route branch")
    return None


def _git(*a):
    import subprocess

    root = pathlib.Path(__file__).resolve().parents[1]
    return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True)


def on_route(code_files=CODE_FILES, keys=own_keys):
    """The route branch's `preset-ladder` entry (origin/ROUTE_BRANCH after a fetch), and why this step may not run, or
    None: `route_guard.check` on `code_files` (the reviewed declaration pinned, the branch's blobs the pin's, every
    sealed `phase_scratch_*` value unchanged), then this checkout's `code_files` the branch's and its
    `phase_scratch_fresh*` keys the branch's. -> (entry or None, refusal or None)."""
    from learn import note_replay as NR
    from learn import route_guard as RG

    ref = f"origin/{ROUTE_BRANCH}"
    _git("fetch", "-q", "origin", ROUTE_BRANCH)
    try:
        RG.check(list(code_files), fetch=False)
    except SystemExit as e:
        return None, f"route_guard refuses: {e}"
    led = _git("show", f"{ref}:docs/dev-test-ledger.json")
    if led.returncode:
        return None, f"{ROUTE_BRANCH}'s ledger is not readable: {led.stderr.strip()}"
    m = NR.main_entry(led.stdout)
    bad = [f for f in code_files if _git("diff", "--quiet", ref, "--", f).returncode]
    if bad:
        return m, f"this checkout's {bad} differ from {ROUTE_BRANCH}'s: run from the pushed route branch"
    a, b = keys(NR.ledger_entry()), keys(m)
    if a != b:
        return m, (f"this checkout's {sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))} differ from "
                   f"{ROUTE_BRANCH}'s: pull the route branch")
    return m, None


def require_route(*phases):
    """Refuse unless this checkout runs the route branch's code and keys and its entry holds the declaration and
    `phases`. -> the route branch's entry."""
    m, why = on_route()
    if why:
        raise SystemExit(why)
    for k in (PHASE,) + phases:
        if not m or k not in m:
            raise SystemExit(f"{ROUTE_BRANCH}'s {LEDGER_ID} entry has no {k}: commit and push it to the route branch "
                             "first")
    return m


def hash_refusal(entry, phase, field, sha):
    """(Pure.) Why `sha` is not the route entry's `phase` `field`, or None."""
    rec = (entry or {}).get(phase)
    if not isinstance(rec, dict) or rec.get(field) != sha:
        return f"the file's sha256 {str(sha)[:12]} is not {ROUTE_BRANCH}'s {phase} {field}"
    return None


# --- paths ------------------------------------------------------------------------------------------------------------

def fresh_dir():
    from learn import scratch_search as S

    return S.fs_dir() / "fresh"


def inventory_path():
    return fresh_dir() / "inventory.json"


def scope_dir():
    return fresh_dir() / "scope"


def draw_path():
    return fresh_dir() / "draw.json"


def tune_inventory_path():
    """The training side's inventory (`prior_tune inventory`: PF/fs/tune/inventory.json), its section screen."""
    from learn import scratch_search as S

    return S.fs_dir() / "tune" / "inventory.json"


def tune_scope_path():
    """The training side's scope answers (`learn/prior_tune.py` `answers`: PF/fs/tune/scope/scope.json)."""
    from learn import scratch_search as S

    return S.fs_dir() / "tune" / "scope" / "scope.json"


def export_path():
    """The declared export the training side refuses (refused-for-training.json, beside draw.json)."""
    return fresh_dir() / "refused-for-training.json"


def records_dir():
    return fresh_dir() / "records"


def sections_dir():
    return fresh_dir() / "sections"


def units_path():
    return fresh_dir() / "units.json"


def cen_judge_path():
    """Cen's held-half judges (the scoring control's stored values): the search never opens it."""
    return fresh_dir() / "cen-judge.json"


def stems_path():
    return fresh_dir() / "stems.json"


def stem_path(ukey):
    return fresh_dir() / "stems" / f"{ukey.replace('/', '__')}.npy"


def check_dir(mode):
    if mode not in ("stored", "fresh", "cap"):
        raise ValueError(mode)
    return fresh_dir() / "checks" / mode


def file_sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def never_overwrite(path):
    if pathlib.Path(path).exists():
        raise SystemExit(f"{path} exists: never overwritten")


def save(path, obj):
    from learn import pipeline_fix as P

    P.save(path, obj)


# --- the look-alike ---------------------------------------------------------------------------------------------------

class FreshStored:
    """`note_replay.Stored`'s shape for the parts the shared search steps read: `units[(set, unit, amp)]["prt"]` and
    `cen_judge(k)` -> {"A", "B"}. units: {pkey: unit record}; cen: {pkey: {"A", "B"}} or None (the search holds none)."""

    def __init__(self, units, cen=None):
        self.st = {"sha256": None}
        self.units = {(SET, u["unit"], u["amp"]): {"prt": u["prt"], "lag": u["lag"], "cluster": u["cluster"],
                                                   "set": SET, "unit": u["unit"], "amp": u["amp"]}
                      for u in units.values()}
        self._cen = {(SET, u["unit"], u["amp"]): (cen or {}).get(k) for k, u in units.items()}

    def cen_judge(self, k):
        v = self._cen.get(k)
        if v is None:
            raise SystemExit("Cen's held judges are not open here")
        return v


def blank_ref(ref, p):
    """(numpy.) `scratch_search.load_ref_blank`'s blank on a loaded reference."""
    import numpy as np

    from analysis.aligned import SAMPLE_RATE

    from learn import knob_ceiling as K
    from learn import scratch_search as S

    ref = np.array(ref, np.float64)
    for lo, hi in S.blank_plan(len(ref), p["search"], K.R.HALVES, SAMPLE_RATE):
        ref[lo:hi] = 0.0
    return ref


def load_stem(p, stems):
    """A fresh part's stored stem, refused unless its file is stems.json's."""
    import numpy as np

    path = stem_path(p["ukey"])
    rec = (stems.get("units") or {}).get(p["ukey"]) or {}
    if not path.exists() or file_sha(path) != rec.get("sha256"):
        raise SystemExit(f"part {tag(p['pkey'])}: not the stem `sep` wrote")
    return np.load(path).astype(np.float64)


def load_ref_blank(p, stems):
    """The part's `xlnoG@-3` blanked outside its search half, as `scratch_search.load_ref_blank` reads the 47's."""
    return blank_ref(load_stem(p, stems), p)


# --- F1: inventory (zero renders) --------------------------------------------------------------------------------------

def library_rules(ins):
    """The probe's library rules (`prior_probe.cmd_hours`), from its stored inputs."""
    from learn import capture_labels as CL
    from learn import clean_di as CD
    from learn import pretrain_set as PS
    from learn import prior_probe as PP
    from learn import window_count as WC

    man = json.loads(ins["library_manifest"].read_text())
    inv = json.loads(ins["library_inventory"].read_text())
    secs = man["sections"]
    draw = json.loads(ins["draw"].read_text())["parts"]
    marked = set(json.loads(ins["di_scope_verdicts"].read_text())["dropped"])
    marked |= set(json.loads(ins["batch3_marks"].read_text())["di_files"])
    held_out = {}
    for s in secs:
        if s["path"] in held_out:
            continue
        try:
            CD.refuse_held_out(s)
        except ValueError as e:
            held_out[s["path"]] = str(e)
    bands = sorted({s["band"] for s in secs})
    rules = {"left_out_bands": set(PP.LEFT_OUT_BANDS),
             "held_bands": {b: WC.held_reasons(b) for b in bands if b in CL.HELD_BANDS},
             "held_out": held_out, "reserve": set(PS.stage_f_dis(inv)), "marked": marked, "hum": set(PS.HUM_SUSPECT),
             "draw": {(p["section"].rsplit("@", 1)[0], float(p["section"].rsplit("@", 1)[1])) for p in draw}}
    kept = [s for s in secs if not PP.section_reasons(s, rules)]
    return kept, inv, rules


def t0_on(di_path, start_s, sd, track, session_dis, bleed):
    """T0's A1-A6 on one DI section against one of its own amp tracks (zero renders; `verify_tracks`' measures, the
    crop's 10 s). bleed: the track's `trusted_data.measure_amp_bleed` reading. -> {status: {A1..A6}, passed}."""
    from learn import trusted_data as T
    from learn import verify_tracks as V

    di = V.mono(di_path, start_s, V.CROP_S)
    ref = V.mono(pathlib.Path(sd) / track, start_s, V.CROP_S)
    a5 = V.same_take(di, ref)
    m = V.measure_pair(di, ref, playing={h: (v["di_play_share"] or 0) >= V.MEASURE_PLAY_MIN for h, v in a5.items()})
    wins = {pathlib.Path(x).name: V.mono(x, start_s, V.CROP_S) for x in session_dis}   # every session DI, its own
    corr = V.max_copy_corr(ref, wins, V.SR) if wins else {}                           # included (T0's _copy_check)
    vals = [v for v in corr.values() if v is not None]
    mc = max(vals) if vals else None
    tsha = V.sha256_file(pathlib.Path(sd) / track)
    same = any(V.sha256_file(x) == tsha for x in session_dis)
    st = V.pair_status(m, max_corr=mc, same_hash=same)
    st["A4"] = V.a4_status(mc, same)
    st["A5"] = V.combine_part([V.a5_half_status(v["di_play_share"], v["chroma"], v["onset"]) for v in a5.values()])
    a6 = T.amp_status(bleed)
    st["A6"] = "pass" if a6 == "pass" else "fail"
    return {"status": st, "passed": all(st.get(a) == "pass" for a in ("A1", "A2", "A3", "A4", "A5", "A6")),
            "a4_max_corr": mc, "a5": a5, "a6_bleed_status": a6}


CLASS_TOOLS = pathlib.Path("~/ndsp-presets/references/datasets-set3/_tools").expanduser()
CLASS_SR, CLASS_TRIM = 48000, 12000       # pretrain_set.SR and TRIM_S's samples


def measure_class(amp, di, sr=CLASS_SR):
    """The pool's classifier on a record against its DI: `classify` on `gainmeasure`, each section's TRIM lead cut,
    the raw record (no pan fold), as 5C's GOAT sections, the panel and the capture walk call it (and so the stored
    classes of the GOAT and capture proof parts). amp, di: the sections with their lead. -> class or None."""
    import numpy as np

    if str(CLASS_TOOLS) not in sys.path:
        sys.path.insert(0, str(CLASS_TOOLS))
    import classify as C
    import gainmeasure as GM

    gm = GM.measures(np.asarray(amp, np.float64)[CLASS_TRIM:], np.asarray(di, np.float64)[CLASS_TRIM:], sr)
    return C.classify(gm)[0] if gm else None


def classify_section(di_path, start_s, sd, track):
    """`measure_class` of a section's own amp track against its DI, both read with their lead. -> class or None."""
    from learn import pretrain_set as PS

    return measure_class(PS.section_audio(pathlib.Path(sd) / track, start_s), PS.section_audio(di_path, start_s))


def batch3_captures():
    """Batch 3's captures heard "amp", outside cap1 and n12 (their capture ids), with their classes. -> ({id: cls},
    overlap ids)."""
    from learn import pipeline_fix as P

    root = P.out_dir()
    units = json.loads((root / "captures3" / "units.json").read_text())["units"]
    ear = json.loads((root / "captures3" / "ear.json").read_text())["verdicts"]     # by capture id
    amp = {c for c, v in ear.items() if (v or {}).get("verdict") == "amp"}
    earlier = set()
    for d in ("captures", "captures2"):
        p = root / d / "units.json"
        if p.exists():
            earlier |= {u.get("capture") for u in json.loads(p.read_text())["units"]}
    caps = {u["capture"]: u["cls"] for u in units if u["capture"] in amp}
    overlap = sorted(c for c in caps if c in earlier)
    return {c: v for c, v in caps.items() if c not in earlier}, overlap


def stored_sds():
    """Fix 2's SDs from the stored per-part rows (zero renders): ld-stem's G50 on BKS+panel, ld-rec less ld-stem on
    BKS+panel, row (b)'s G (answer arm) on the 47's three sets, each by the draw's clusters."""
    from learn import scratch_codec as SC
    from learn import scratch_loudar as SL
    from learn import scratch_search as S

    draw = json.loads(S.draw_path().read_text())
    cl = {p["pkey"]: p["cluster"] for p in draw["parts"]}
    st = {p["pkey"]: p["set"] for p in draw["parts"]}

    def g50(name):
        ans = json.loads(SL.answers_path(name).read_text())
        return SC.codec_g50(draw, ans, S.file_sha(SL.answers_path(name)), lambda k: SL.score_path(name, k))[0]

    def only(vals, sets):
        return {k: v for k, v in vals.items() if st.get(k) in sets}
    a, b = g50("ld-stem"), g50("ld-rec")
    d = {k: b[k] - a[k] for k in a if a.get(k) is not None and b.get(k) is not None}
    rows = json.loads((S.fs_dir() / "rows-fs-stem.json").read_text())["parts"]
    g = {k: (v or {}).get("G") for k, v in rows.items()}
    return {"G_tuned": cluster_sd(only(a, ("bks", "panel")), cl), "D_rel": cluster_sd(only(d, ("bks", "panel")), cl),
            "G_true": cluster_sd(only(g, ("bks", "goat", "panel")), cl)}


def cmd_inventory(_args):
    """The lists, T0's A1-A6 on the candidates' own amp tracks, each real candidate's class, the n12 and X-LANCE
    overlaps and the power print (zero renders; CPU). Stops when a list does not reproduce revision 2's counts or the
    SDs not POWER_SEEN to 3 places. -> inventory.json."""
    require_route()
    never_overwrite(inventory_path())
    from learn import capture_labels as CL
    from learn import cc_pool as CC
    from learn import pipeline_fix as P
    from learn import pretrain_set as PS
    from learn import prior_probe as PP
    from learn import trusted_data as T
    from learn import verify_tracks as V

    ok, _ = V.calibration_ok(V.OUT)
    if not ok:
        raise SystemExit("T0's calibration is not OK under today's thresholds: A1-A6 are not read")
    ins = PP.hours_inputs(PS.HOME)
    kept, lib_inv, _rules = library_rules(ins)
    hours = band_hours(kept)
    got_small = small_bands(hours)
    if got_small != SMALL_BANDS:
        raise SystemExit(f"the small bands are {got_small}, not the declared {SMALL_BANDS}")
    secs = json.loads((CC.OUT / "sections.json").read_text())["sections"]
    verd = json.loads((V.OUT / "cc" / "verdicts.json").read_text())["dis"]
    held = set(CL.HELD_BANDS)
    cands = pool_files(secs, verd, held, CC.VREAL_BANDS, PP.LEFT_OUT_BANDS)
    cands.update(small_files(kept))
    t0v = json.loads((V.OUT / "t0" / "verified.json").read_text())
    paths = {r["id"]: r.get("path") for f in sorted(V.OUT.glob("intake-*/inventory-rows.json"))
             for r in json.loads(f.read_text())["rows"]}
    cands.update(late_files(t0v.get("intake_admitted") or [], t0v.get("intake_dis") or {}, paths))
    tip = tune_inventory_path()
    cands = late_sections(cands, json.loads(tip.read_text()) if tip.exists() else None)
    caps, cap_overlap = batch3_captures()
    counts = {"pool_files": sum(c["step"] == "pool" for c in cands.values()),
              "pool_bands": len({c["band"] for c in cands.values() if c["step"] == "pool"}),
              "small_files": sum(c["step"] == "small" for c in cands.values()),
              "late_files": sum(c["step"] == "late" for c in cands.values()), "captures": len(caps)}
    why = list_refusal(counts)
    if why:
        raise SystemExit(why)
    pool_inv = {r["id"]: r for r in json.loads((CC.OUT / "inventory.json").read_text())["dis"]}
    lib_by = {r["id"]: r for r in lib_inv["dis"]} if isinstance(lib_inv.get("dis"), list) else {}
    bleed_cache = {}
    for di, c in sorted(cands.items()):
        if c["step"] == "late":
            c["kind"] = "cap"
            continue
        rec = pool_inv.get(di) or lib_by.get(di) or {}
        sd = rec.get("session_dir") or str(pathlib.Path(c["path"]).parent)
        files = sorted(f.name for f in pathlib.Path(sd).glob("*.wav"))
        tracks = V.own_amp_tracks(rec, files)
        session_dis = [str(pathlib.Path(sd) / f) for f in files if V.is_di_name(f)]
        c["own_tracks"], c["t0"], c["kind"] = tracks, {}, "cap"
        for t in tracks:
            if (sd, t) not in bleed_cache:
                bleed_cache[(sd, t)] = T.measure_amp_bleed(sd, [t])[t]
            passed = []
            for st in c["sections"]:
                r = t0_on(c["path"], st, sd, t, session_dis, bleed_cache[(sd, t)])
                c["t0"][f"{t}@{st:.1f}"] = dict(r["status"], a6_bleed_status=r["a6_bleed_status"],
                                                a4_max_corr=r["a4_max_corr"])
                if r["passed"]:
                    passed.append(st)
            if passed:
                c.update(kind="real", track=t, sd=sd, real_sections=passed,
                         classes={str(st): classify_section(c["path"], st, sd, t) for st in passed})
                c["real_sections"] = [st for st in passed if c["classes"][str(st)] in CLASSES]
                if not c["real_sections"]:
                    c["kind"] = "cap"
                break
        print(f"{tag(di)} {c['band'][:24]:24s} {c['step']:5s} {c['kind']}", flush=True)
    n12 = set()
    for d in ("captures", "captures2"):
        p = P.out_dir() / d / "units.json"
        if p.exists():
            n12 |= {u.get("di") for u in json.loads(p.read_text())["units"]}
    xl_text = " ".join(f.read_text(errors="ignore") for f in (PS.HOME / "learn" / "xlance-screen").glob("*.json"))
    sds = stored_sds()
    seen = {k: (v[1] is not None and round(v[1], 3) == POWER_SEEN[k]) for k, v in sds.items()}
    out = {"plan": PLAN, "ledger": f"{LEDGER_ID} {PHASE}", "renders": 0, "tune_inventory_sha256": file_sha(tip),
           "counts": counts, "small_bands": got_small,
           "band_hours": hours, "candidates": cands, "captures": caps, "capture_overlap_cap1_n12": cap_overlap,
           "kinds": {k: sum(c.get("kind") == k for c in cands.values() if c["step"] != "late") for k in KINDS},
           "n12_cap1_label_overlap": sorted(tag(d) for d in cands if d in n12),
           "xlance_screen_overlap": sorted({c["band"] for di, c in cands.items()
                                            if session_of(di).rsplit("/", 1)[-1] in xl_text}),
           "overlap_note": "both overlaps apply equally to every row",
           "power": {"sds": {k: {"clusters": v[0], "sd": v[1]} for k, v in sds.items()}, "seen_to_3_places": seen,
                     "table": power_table({k: v[1] for k, v in sds.items()})},
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    if not all(seen.values()):
        raise SystemExit(f"the stored SDs do not reproduce revision 2's to 3 places: {sds}")
    save(inventory_path(), out)
    print(f"FRESH INVENTORY: {counts}; kinds {out['kinds']}; captures {len(caps)} (overlap {cap_overlap}); sha256 "
          f"{file_sha(inventory_path())}")


def require_inventory():
    if not inventory_path().exists():
        raise SystemExit("no inventory.json (run `inventory` first)")
    return json.loads(inventory_path().read_text())


# --- F1: the scope page (zero renders) ---------------------------------------------------------------------------------

def merged_scope(own, tune, late):
    """(Pure.) The draw's scope answers: this side's page for the pool and small-band files, the training side's page
    (`learn/prior_tune.py`'s scope.json) for the late files only, which it cards."""
    return dict({d: v for d, v in own.items() if d not in late}, **{d: v for d, v in tune.items() if d in late})


def scope_cards(cands, heard_keep=()):
    """(Pure.) The scope cards: every pool and small-band candidate file not already heard Keep on the DI scope page
    (the late files are the training side's cards), in a seeded order, with seeded ids. -> [{id, di}]."""
    dis = seeded([d for d, c in cands.items() if d not in set(heard_keep) and c.get("step") != "late"],
                 f"{SCOPE_SEED}|order")
    return [{"id": "f" + hashlib.sha256(f"{SCOPE_SEED}|{d}".encode()).hexdigest()[:10], "di": d} for d in dis]


def scope_leaks(page, cards):
    head = page.split('<script id="clips"')[0]
    return [w for w in LEAK_WORDS if w in head] + [c["di"] for c in cards if c["di"] in head]


def scope_page_html(ids, clips, build):
    """`scope_page.page_html` with the scope question's verdicts, title and intro (di_scope's way)."""
    from learn import scope_page as SP

    keep = SP.VERDICTS
    SP.VERDICTS = SCOPE_VERDICTS
    try:
        page = SP.page_html(ids, clips, build)
    finally:
        SP.VERDICTS = keep
    page = page.replace("<title>Keep Or Drop</title>", "<title>Guitar DI Scope</title>").replace(
        "<h1>Keep or drop</h1>", "<h1>Guitar DI scope</h1>")
    i0, i1 = page.index('<p class="intro">'), page.index('<span id="saveline">')
    return page[:i0] + '<p class="intro">' + f"{len(ids)} " + SCOPE_INTRO + page[i1:]


def cmd_page(_args):
    """The scope cards (zero renders): one levelled 10-s window of each candidate file's first clean section (a late
    file's first 10 s of play), the scope question only. -> scope/page.html, scope/key.json."""
    require_route()
    inv = require_inventory()
    key_p = scope_dir() / "key.json"
    never_overwrite(key_p)
    import soundfile as sf

    from learn import build_data_review as BDR
    from learn import di_scope as DS
    from learn import scope_page as SP

    heard = [d for d, v in ((DS.verdicts() or {}).get("verdicts") or {}).items() if v == "keep"]
    cards = scope_cards(inv["candidates"], heard)
    clips, items = {}, []
    out = scope_dir()
    out.mkdir(parents=True, exist_ok=True)
    for c in cards:
        cand = inv["candidates"][c["di"]]
        path = cand["path"]
        if not path:
            raise SystemExit(f"{tag(c['di'])}: no path to play")
        y, sr = sf.read(path, always_2d=True)
        y = y.mean(1)
        st = (cand.get("sections") or [cand.get("heard_at", 0.0)])[0]
        a = int(st * sr)
        y, gain, _, cut = BDR.level_clip(y[a:a + int(SCOPE_WINDOW_S * sr)])
        clips[c["id"]] = SP.encode(y, out / "aac-cache")
        items.append({"id": c["id"], "di": c["di"], "start": st, "gain_db": gain, "peak_cut_db": cut})
    ids = [c["id"] for c in cards]
    build = hashlib.sha256(json.dumps(ids).encode()).hexdigest()[:12]
    page = scope_page_html(ids, clips, build)
    shown = scope_leaks(page, cards)
    if shown:
        raise SystemExit(f"the page names {shown}")
    (out / "page.html").write_text(page)
    save(key_p, {"plan": PLAN, "build": build, "seed": SCOPE_SEED, "items": items, "heard_keep_reused": len(heard),
                 "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    print(f"FRESH SCOPE PAGE: {len(items)} cards, build {build} -> {out / 'page.html'}")


def scope_verdicts(answers, items, build=None, corrections=None):
    """(Pure.) The export's {card id: {"v": verdict}} -> {di: verdict}; refuses an id or verdict the page never
    showed. A declared correction for the build (`SCOPE_CORRECTIONS`) maps its listed cards from its `from` verdict to
    its `to`, and refuses when a listed card is unanswered or holds another verdict (the table and the answers must
    agree)."""
    di_of = {it["id"]: it["di"] for it in items}
    known = {v for v, _, _ in SCOPE_VERDICTS}
    bad = [k for k, a in answers.items() if k not in di_of or (a or {}).get("v") not in known]
    if bad:
        raise SystemExit(f"answers this page never showed: {bad}")
    got = {k: a["v"] for k, a in answers.items()}
    fix = (SCOPE_CORRECTIONS if corrections is None else corrections).get(build)
    if fix:
        off = sorted(c for c in fix["cards"] if got.get(c) != fix["from"])
        if off:
            raise SystemExit(f"the declared correction for build {build} names cards not answered {fix['from']!r}: "
                             f"{off}")
        got.update({c: fix["to"] for c in fix["cards"]})
    return {di_of[k]: v for k, v in got.items()}


def cmd_scope_answers(args):
    """The sitting's export -> scope/verdicts.json (a later sitting adds answers; it never changes one)."""
    require_route()
    from learn import ear_eat as EE

    key = json.loads((scope_dir() / "key.json").read_text())
    ex = EE.stored_answers(pathlib.Path(args.store).read_text())
    if ex.get("build") != key["build"]:
        raise SystemExit(f"build {ex.get('build')}, this page's is {key['build']}")
    got = scope_verdicts(ex.get("answers") or {}, key["items"], key["build"])
    vp = scope_dir() / "verdicts.json"
    if vp.exists():
        old = json.loads(vp.read_text())["verdicts"]
        changed = sorted(tag(d) for d in old if d in got and got[d] != old[d])
        if changed:
            raise SystemExit(f"a stored answer would change ({changed})")
        got = dict(old, **got)
    fix = SCOPE_CORRECTIONS.get(key["build"])
    save(vp, {"plan": PLAN, "build": key["build"], "verdicts": got, "answered": len(got), "cards": len(key["items"]),
              "correction": dict(fix, cards=list(fix["cards"])) if fix else None,
              "processed": sorted(d for d, v in got.items() if v == PROCESSED),
              "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    print(f"FRESH SCOPE ANSWERS: {len(got)} of {len(key['items'])}")


# --- F1: the draw (zero renders) ---------------------------------------------------------------------------------------

CRUNCH_AMP_SEED = 20261906               # the one amp every crunch `cap` part takes (phase_scratch_fresh_draw_rules)


def crunch_on_one_amp(parts, seed=CRUNCH_AMP_SEED, amps=AMPS):
    """(Pure.) Every crunch `cap` part on one seeded amp, its key remade (`phase_scratch_fresh_draw_rules`): batch 3
    holds 3 crunch captures (at most 6 parts), and spread over three amps none finds the 3 same-amp, same-class
    partners the borrowed answer needs. It costs crunch its amp variety. -> (parts, the amp)."""
    amp = random.Random(f"{seed}|crunch-amp").choice(sorted(amps))
    out = []
    for p in parts:
        if p.get("kind") == "cap" and p.get("cls") == "crunch":
            p = dict(p, amp=amp, pkey=pkey(p["di"], p["start_s"], amp))
        out.append(p)
    keys = [p["pkey"] for p in out]
    if len(set(keys)) != len(keys):
        raise SystemExit("two parts share a key after the crunch amp: to the orchestrator")
    return out, amp


def scope_answers(own, stored, tune, cands):
    """(Pure.) The draw's scope answers (`phase_scratch_fresh_draw_rules`): this page's for the files it carded, the
    DI scope page's stored verdicts for candidates it did not card (heard Keep there, so not asked again), and the
    training side's page for the late files only."""
    late = {d for d, c in cands.items() if c["step"] == "late"}
    heard = {d: v for d, v in (stored or {}).items() if d in cands and d not in late and d not in own}
    return merged_scope(dict(heard, **own), tune, late)


def crunch_beside(parts, sds):
    """(Pure.) Crunch's own count and power, beside and never deciding (`phase_scratch_fresh_draw_rules`): its parts,
    DI files, bands and amp, and `power_table` at its DI-file and band counts."""
    cr = [p for p in parts if p.get("cls") == "crunch"]
    nf, nb = len({p["di"] for p in cr}), len({p["band"] for p in cr})
    return {"parts": len(cr), "di_files": nf, "bands": nb, "amps": sorted({p["amp"] for p in cr}),
            "power_di_file": power_table(sds, clusters=(nf,)) if nf > 1 else None,
            "power_band": power_table(sds, clusters=(nb,)) if nb > 1 else None,
            "label": "beside; never deciding"}


def build_draw(inv, scope, lent):
    """(Pure.) The draw from the inventory, the scope answers and the ladder's lent examples: `draw_files`,
    `assign_parts`, `assign_captures`, each part's identities, lender and partners, the cards. -> (draw, refusal)."""
    cands = inv["candidates"]
    res = draw_files(cands, scope)
    if res["unheard"]:
        return None, f"{len(res['unheard'])} files the rule reads have no scope answer: the sitting first"
    if res["unscreened"]:
        return None, (f"step 3 reaches {len(res['unscreened'])} late files with no section screen: to the "
                      "orchestrator (a section screen first)")
    parts = assign_parts(res["files"], cands)
    parts, cap_refused = assign_captures(parts, inv["captures"])
    parts, crunch_amp = crunch_on_one_amp(parts)
    no_lender = []
    for p in parts:
        p["path"] = cands[p["di"]].get("path")
        p["ids"], p["rig"] = ids_and_rig(p)
        p["set"], p["unit"] = SET, f"{p['di']}@{p['start_s']:.1f}#{p.get('capture') or p.get('track')}"
        p["ukey"], p["cluster"] = f"{SET}__{p['unit']}", p["di"]
        pool, _ = lender_pool(lent, p["band"])
        got = draw_lender(p["unit"], p["cls"], pool) if p.get("cls") in CLASSES else None
        if got is None:
            no_lender.append(p["pkey"])
        else:
            p["lend_section"], p["lend"] = got
    parts = [p for p in parts if p["pkey"] not in no_lender]
    parts, refused = partnered(parts)
    cards, short = draw_cards(parts)
    draw = {"plan": PLAN, "ledger": f"{LEDGER_ID} {PHASE}", "seeds": {"draw": SEED, "capture": CAPTURE_SEED,
                                                                       "lend": LEND_SEED, "card": CARD_SEED},
            "rule": res, "moved_bands": res["moved_bands"], "short_of_target": res["short"],
            "clusters": len({p["di"] for p in parts}), "band_count": len({p["band"] for p in parts}),
            "counts": {k: sum(p["kind"] == k for p in parts) for k in KINDS},
            "classes": {c: sum(p["cls"] == c for p in parts) for c in CLASSES},
            "capture_uses": {c: sum(p.get("capture") == c for p in parts) for c in sorted(inv["captures"])},
            "crunch_amp": crunch_amp,
            "refused": {"no_capture": cap_refused, "no_lender": no_lender, "partners": refused},
            "cards": cards, "cards_short": short, "parts": parts}
    draw["sha256_of_parts"] = hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()
    draw["scope"] = dict(sorted(scope.items()))
    ex = refused_for_training(draw)
    # `learn/prior_tune.py` reads these from draw.json itself (FRESH_DRAW_FIELDS: `bands`; `scope` optional: a file
    # not "keep" there, a processed one among them, never trains)
    draw.update(bands=ex["bands"], di_files=ex["di_files"], sessions=ex["sessions"],
                untrusted_di_files=ex["untrusted_di_files"])
    return draw, None


def cmd_draw(_args):
    """The sealed draw (zero renders): `build_draw` on the inventory, the scope verdicts and the ladder's lent examples;
    the export the training side refuses beside it; the power print at the realised count. -> draw.json,
    refused-for-training.json (both sha256s into the route branch's phase_scratch_fresh_draw)."""
    require_route()
    never_overwrite(draw_path())
    never_overwrite(export_path())
    from learn import preset_ladder as L

    inv = require_inventory()
    vp = scope_dir() / "verdicts.json"
    scope = json.loads(vp.read_text())["verdicts"] if vp.exists() else {}
    tp = tune_scope_path()                            # the late files are carded on the training side's page
    late = {d for d, c in inv["candidates"].items() if c["step"] == "late"}
    tune = {d: v for d, v in json.loads(tp.read_text())["verdicts"].items() if d in late} if tp.exists() else {}
    from learn import di_scope as DS

    stored = (DS.verdicts() or {}).get("verdicts") or {}
    lent = list(L.lends()["units"].values())
    why = lent_refusal(lent)
    if why:
        raise SystemExit(why)
    draw, why = build_draw(inv, scope_answers(scope, stored, tune, inv["candidates"]), lent)
    if why:
        raise SystemExit(why)
    draw["inventory_sha256"] = file_sha(inventory_path())
    draw["scope_sha256"] = file_sha(vp) if vp.exists() else None
    draw["tune_scope_sha256"] = file_sha(tp) if tp.exists() else None
    sds = {k: v["sd"] for k, v in inv["power"]["sds"].items()}
    n = draw["clusters"]
    draw["power_at_realised"] = power_table(sds, clusters=(n,)) if n > 1 else None
    nb = draw["band_count"]
    draw["power_band_level"] = power_table(sds, clusters=(nb,)) if nb > 1 else None
    draw["crunch_beside"] = crunch_beside(draw["parts"], sds)
    save(draw_path(), draw)
    save(export_path(), dict(refused_for_training(draw), draw_sha256=file_sha(draw_path())))
    print(f"FRESH DRAW: {len(draw['parts'])} parts on {n} DI files in {nb} bands; kinds {draw['counts']}; "
          f"classes {draw['classes']}; moved {draw['moved_bands']}; short {draw['short_of_target']}; draw sha256 "
          f"{file_sha(draw_path())}; export sha256 {file_sha(export_path())} (both into {PHASE_DRAW})")


def require_draw(m):
    """The draw, refused unless its sha256 and the export's are the route branch's phase_scratch_fresh_draw."""
    if not draw_path().exists():
        raise SystemExit("no draw.json (run `draw` first)")
    why = hash_refusal(m, PHASE_DRAW, "sha256", file_sha(draw_path())) or hash_refusal(
        m, PHASE_DRAW, "export_sha256", file_sha(export_path()) if export_path().exists() else None)
    if why:
        raise SystemExit(why)
    return json.loads(draw_path().read_text())


# --- F2: the capture records (nam-venv) --------------------------------------------------------------------------------

def cmd_records(_args):
    """The `cap` parts' plan (zero renders): each part's DI section (`pretrain_set.section_audio`, the TRIM lead kept)
    written beside its capture's file and level. -> records/plan.json, sections/<ukey>.di.wav."""
    m = require_route(PHASE_DRAW)
    draw = require_draw(m)
    import soundfile as sf

    from learn import pipeline_fix as P
    from learn import pretrain_set as PS

    never_overwrite(records_dir() / "plan.json")
    spec = json.loads((P.out_dir() / "captures3" / "plan.json").read_text())
    by_cap = {c["capture"]: c for c in spec["plan"]}
    sections_dir().mkdir(parents=True, exist_ok=True)
    rows = []
    for p in draw["parts"]:
        if p["kind"] != "cap":
            continue
        dp = sections_dir() / f"{p['ukey'].replace('/', '__')}.di.wav"
        sf.write(dp, PS.section_audio(p["path"], p["start_s"]).astype("float32"), PS.SR, subtype="FLOAT")
        c = by_cap[p["capture"]]
        rows.append({"pkey": p["pkey"], "ukey": p["ukey"], "di_wav": str(dp), "di_sha256": file_sha(dp),
                     "capture": p["capture"], "path": c["path"], "sha256": c["sha256"], "level_dbu": c["level_dbu"],
                     "cls": p["cls"]})
    save(records_dir() / "plan.json", {"plan": PLAN, "draw_sha256": file_sha(draw_path()), "rows": rows})
    print(f"FRESH RECORDS PLAN: {len(rows)} cap parts -> {records_dir() / 'plan.json'}")


def nam_worker(plan_path, out_dir):
    """(nam-venv.) Each `cap` part's DI section through its capture at the level rule (`capture_units.level_gain_db`,
    the walk's play), one capture in memory at a time. -> OUT/renders.npz, OUT/renders.json."""
    import numpy as np
    import soundfile as sf
    import torch

    here = pathlib.Path(__file__).resolve().parent
    sys.path.insert(0, str(here))
    import capture_units as CU
    from nam_load import load

    spec = json.loads(pathlib.Path(plan_path).read_text())
    out, recs, model, name = {}, {}, None, None
    for r in sorted(spec["rows"], key=lambda r: (r["capture"], r["pkey"])):
        if CU.sha256_file(r["di_wav"]) != r["di_sha256"]:
            raise SystemExit(f"{r['di_wav']}: not the plan's DI section")
        if name != r["capture"]:
            model, name = load(CU.checked(r))[0], r["capture"]
        d, _ = sf.read(r["di_wav"], dtype="float32")
        gain, held = CU.level_gain_db(r["level_dbu"], float(np.abs(d).max()))
        with torch.no_grad():
            y = model(torch.tensor(d * 10 ** (gain / 20), dtype=torch.float32), pad_start=True).numpy().ravel()
        out[r["ukey"]] = y.astype(np.float32)
        recs[r["ukey"]] = {"gain_db": gain, "held": held, "capture": r["capture"], "drawn_class": r.get("cls"),
                           "measured_class": measure_class(out[r["ukey"]], d),
                           "sha256": hashlib.sha256(out[r["ukey"]].tobytes()).hexdigest()}
    agree = class_agreement(recs)
    o = pathlib.Path(out_dir)
    o.mkdir(parents=True, exist_ok=True)
    np.savez(o / "renders.npz", **out)
    (o / "renders.json").write_text(json.dumps({"plan_sha256": CU.sha256_file(plan_path), "records": recs,
                                                "class_agreement": agree}, indent=1))
    print(f"FRESH NAM RECORDS: {len(out)}; class agreement {agree['agree']}/{agree['n']} ({agree['rate']}): "
          f"{agree['n'] - agree['agree']} cap parts keep their drawn class (the measured one beside)")


def class_agreement(recs):
    """(Pure.) How many capture records class as their part was drawn (a disagreeing one keeps its drawn class,
    `phase_scratch_fresh_cap_class`, and is left out of the class-sensitive read beside). recs: {ukey: {drawn_class, measured_class}}. -> {agree, n, rate, disagree}."""
    dis = sorted(tag(k) for k, r in recs.items() if r.get("drawn_class") != r.get("measured_class"))
    n = len(recs)
    return {"agree": n - len(dis), "n": n, "rate": round((n - len(dis)) / n, 3) if n else None, "disagree": dis}


# --- F2: the units (renders) -------------------------------------------------------------------------------------------

def unit_prt(p, rec_track=None):
    """(Pure.) A part's `prt` in the shape the shared steps read: a real part reads its session's own amp track; a
    `cap` part its capture render beside its DI section (start TRIM_S: the sections begin with the lead)."""
    if p["kind"] == "real":
        return {"di_path": p["path"], "start_s": p["start_s"], "sd": p["sd"], "track": p["track"], "cls": p["cls"],
                "rig": p["rig"], "di": p["di"], "band": p["band"], "section": f"{p['di']}@{p['start_s']:.1f}"}
    base = str(sections_dir())
    f = p["ukey"].replace("/", "__")
    return {"di_path": f"{base}/{f}.di.wav", "start_s": 0.25, "sd": base, "track": rec_track or f"{f}.wav",
            "cls": p["cls"], "rig": p["rig"], "di": p["di"], "band": p["band"], "section": f"{p['di']}@{p['start_s']:.1f}"}


def lag_and_class(prt, cls):
    """Renders: S of `cls` on the three amps through the DI, the judge lag over the three (`estimate_lag`, as 5C's and
    5B.1's lags), the record classed against its DI. -> (lag or None, class or None, renders)."""
    import numpy as np

    from analysis.aligned import estimate_lag
    from learn import arm_a_levers as AL
    from learn import audibility_measure as AM
    from learn import cc_build as CB
    from learn import local_objective as LO
    from learn import note_replay as NR
    from learn import pipeline_fix as P
    from learn import pretrain_set as PS

    trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
    di32 = NR.di_section(prt)
    ref = P.real_amp_track(prt["sd"], prt["track"], prt["start_s"])
    ms = AL.menu_S()
    ys = []
    for a in AMPS:
        sel, s_ = ms[a][cls]
        xs = LO.tdict(LO.sdict(s_))
        ys.append(np.asarray(AM.fresh_render(CB.new_renderer, di32, sel, xs, xs), np.float64)[trim[0]:trim[1]])
    try:
        lag = int(estimate_lag(ref, ys))
    except ValueError:
        lag = None
    got = classify_section(prt["di_path"], prt["start_s"], prt["sd"], prt["track"])
    return lag, got, 2 * len(AMPS)


def unit_class(p, lag, measured):
    """(Pure.) A unit's class at `units` (`phase_scratch_fresh_cap_class`): a part with no lag is refused; a `cap`
    part keeps the class it was drawn for (its capture's batch-3 class: Cen, its lender and its partners were drawn on
    it, and every row is paired on the same part, so all rows share any mislabel), its measured class kept beside for
    the class-sensitive read; a `real` part is refused when its measured class is not its drawn one, or neither
    clean nor crunch. -> (class or None, refusal or None)."""
    if lag is None:
        return None, "no judge lag"
    if p.get("kind") == "cap":
        return p["cls"], None
    if measured != p["cls"] or measured not in CLASSES:
        return None, f"measured class {measured!r}, drawn {p['cls']!r}"
    return measured, None


def cen_of(centres, amp, cls):
    """(Pure.) Cen for a fresh part: the all-labels centre (`ladder/centres.json` cen[amp][class])."""
    c = centres["centres"]["cen"][amp][cls]
    return {"select": c["select"], "settings": c["settings"]}


def cen_held(prt, cen, lag):
    """Renders: Cen through the true DI, fresh, judged on both halves against the record (the scoring control's stored
    values; `score_row_part`'s own rendering). -> ({A, B}, render sha256)."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import cc_build as CB
    from learn import local_objective as LO
    from learn import note_replay as NR
    from learn import pipeline_fix as P
    from learn import pretrain_set as PS

    trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
    di32 = NR.di_section(prt)
    di = np.asarray(di32, np.float64)[trim[0]:trim[1]]
    clean = P.real_amp_track(prt["sd"], prt["track"], prt["start_s"])
    x = LO.tdict(cen["settings"])
    y = np.asarray(AM.fresh_render(CB.new_renderer, di32, cen["select"], x, x), np.float64)[trim[0]:trim[1]]
    return {h: NR.half_distance(clean, y, di, lag, h) for h in ("A", "B")}, AM.audio_sha(np.nan_to_num(y))


def cmd_units(_args):
    """The fresh units (renders: S on three amps for the lag, Cen once): each part's record (a cap part's capture
    render written as its section), its lag, its class (`unit_class`: a cap part keeps its drawn class, the measured
    one beside), Cen from the all-labels centres, the partners redrawn among the parts kept.
    -> units.json (no held value), cen-judge.json (the scoring control's stored values; the search never opens it)."""
    m = require_route(PHASE_DRAW)
    draw = require_draw(m)
    never_overwrite(units_path())
    never_overwrite(cen_judge_path())
    import numpy as np
    import soundfile as sf

    from learn import note_replay as NR
    from learn import pretrain_set as PS
    from learn import preset_ladder as L
    from learn import scratch_exact as SE

    NR.no_separation_beside()
    inv = require_inventory()
    centres = json.loads((L.ladder_dir() / "centres.json").read_text())
    nam = None
    if any(p["kind"] == "cap" for p in draw["parts"]):
        rj = json.loads((records_dir() / "out" / "renders.json").read_text())
        if rj["plan_sha256"] != file_sha(records_dir() / "plan.json"):
            raise SystemExit("the capture renders were made from another plan")
        nam = (np.load(records_dir() / "out" / "renders.npz"), rj["records"])
        agree = class_agreement(rj["records"])
        print(f"capture class agreement {agree['agree']}/{agree['n']}: {agree['n'] - agree['agree']} cap parts keep "
              "their drawn class, the measured one beside (units.json)", flush=True)
    units, cen, refused, renders = {}, {}, {}, 0
    for p in draw["parts"]:
        SE.disk_guard()
        q = dict(p)
        if p["kind"] == "real":
            q["sd"] = inv["candidates"][p["di"]]["sd"]
        else:
            y = np.asarray(nam[0][p["ukey"]], np.float32)
            if hashlib.sha256(y.tobytes()).hexdigest() != nam[1][p["ukey"]]["sha256"]:
                raise SystemExit(f"part {tag(p['pkey'])}: not the capture render nam-records wrote")
            sf.write(sections_dir() / f"{p['ukey'].replace('/', '__')}.wav", y, PS.SR, subtype="FLOAT")
        prt = unit_prt(q)
        lag, measured, used = lag_and_class(prt, p["cls"])
        renders += used
        cls, why = unit_class(p, lag, measured)
        if why:
            refused[p["pkey"]] = {"why": why, "lag": lag, "measured_class": measured, "drawn_class": p["cls"]}
            continue
        c = cen_of(centres, p["amp"], cls)
        held, sha = cen_held(prt, c, lag)
        renders += 2
        units[p["pkey"]] = dict(p, prt=prt, lag=lag, cls=cls, measured_class=measured, cen=c,
                                cen_render_sha256=sha)
        cen[p["pkey"]] = held
        print(f"part {tag(p['pkey'])}: lag {lag}, {cls}; {renders} renders", flush=True)
    kept, short = partnered([dict(u) for u in units.values()])
    save(cen_judge_path(), {"plan": PLAN, "parts": {k: cen[k] for k in units}})
    save(units_path(), {"plan": PLAN, "ledger": f"{LEDGER_ID} {PHASE}", "draw_sha256": file_sha(draw_path()),
                        "centres_sha256": file_sha(L.ladder_dir() / "centres.json"), "renders": renders,
                        "cen_judge_sha256": file_sha(cen_judge_path()), "refused": refused,
                        "capture_class_agreement": class_agreement(nam[1]) if nam else None,
                        "refused_for_partners": short, "units": {u["pkey"]: u for u in kept},
                        "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    print(f"FRESH UNITS: {len(kept)} kept, {len(refused)} refused, {renders} renders; sha256 {file_sha(units_path())}")


def require_units(m, with_cen=False):
    """units.json (and stems.json) refused unless their sha256 are the route branch's phase_scratch_fresh_units; with
    `with_cen`, Cen's held judges too (the score only). -> (units, stems, FreshStored)."""
    for path, field in ((units_path(), "sha256"), (stems_path(), "stems_sha256")):
        why = hash_refusal(m, PHASE_UNITS, field, file_sha(path) if path.exists() else None)
        if why:
            raise SystemExit(why)
    u = json.loads(units_path().read_text())
    stems = json.loads(stems_path().read_text())
    cen = None
    if with_cen:
        if file_sha(cen_judge_path()) != u["cen_judge_sha256"]:
            raise SystemExit("cen-judge.json is not the one units.json names")
        cen = json.loads(cen_judge_path().read_text())["parts"]
    return u, stems, FreshStored(u["units"], cen)


# --- F2: the stems (msst-venv) -----------------------------------------------------------------------------------------

def cmd_sep(args):
    """The stems (msst-venv, never beside a render): each unit's lender mix at -3 without other guitars
    (`preset_ladder.lender_mix`, its noG), X-LANCE on its mid (`xlnoG@-3`, the 47's construction); SI-SDR on half A
    against the placed target recorded. -> stems/<ukey>.npy, stems.json."""
    m = require_route(PHASE_DRAW)
    require_draw(m)
    never_overwrite(stems_path())
    import argparse as AP
    import os

    from learn import ks_extend as X
    from learn import local_objective as LO
    from learn import preset_ladder as L
    from learn import real_mix_test as RMT

    why = L.sep_blockers(X._ps(), {os.getpid(), os.getppid()}, LO.others_rendering,
                         RMT.mps_users if args.device == "mps" else None)
    if why:
        raise SystemExit("not now: " + "; ".join(why))
    import numpy as np

    from learn import cc_build as CB
    from learn import direct_stems as DS
    from learn import pipeline_fix as P
    from learn import pretrain_set as PS
    from learn import sep_s0 as S0
    from learn import trusted_data as T

    units = json.loads(units_path().read_text())["units"]
    sep = DS.stem_separator(T.SEP, args.device)
    e = P.require("phase_dfix")
    croot, kept, rend, _, _ = P.recipe_inputs(pin=e.get("phase_3_doubles"))
    ctx = CB.ctx_for(AP.Namespace(out=None, smoke=False))
    h = PS.half_slices()["A"]
    out, cache, t0 = {}, {}, time.time()
    for u in sorted(units.values(), key=lambda u: (u["lend_section"], u["ukey"])):
        if PS.free_gb() < T.DISK_GUARD_GB:
            raise SystemExit(f"DISK GUARD: free disk below {T.DISK_GUARD_GB:.0f} GB")
        prt = u["prt"]
        ref = P.real_amp_track(prt["sd"], prt["track"], prt["start_s"])
        lend = {"unit": u["unit"], "lend": u["lend"], "layout": L.draw_layout(u["unit"])}
        mixes, rec = L.lender_mix(ctx, croot, kept, rend, cache, ref, lend, "-3", PS.SR)
        mm = mixes["noG"]
        md = (mm["L"] + mm["R"]) / 2
        stem = np.asarray(sep(md), np.float64)
        if len(stem) != len(md) or not np.isfinite(stem).all():
            raise SystemExit(f"part {tag(u['pkey'])}: a bad stem")
        path = stem_path(u["ukey"])
        path.parent.mkdir(parents=True, exist_ok=True)
        np.save(path, stem.astype(np.float32))
        out[u["ukey"]] = {"sha256": file_sha(path), "si_sdr_A": S0.si_sdr(stem[h], mm["target"][h]),
                          "mix": {k: rec[k] for k in ("lend", "band", "exposure", "gains_db", "vocals")}}
        print(f"sep {len(out)}/{len(units)}: {(time.time() - t0) / len(out):.1f} s each", flush=True)
    save(stems_path(), {"plan": PLAN, "units_sha256": file_sha(units_path()), "ref": "xlnoG@-3", "units": out,
                        "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    print(f"FRESH SEP DONE: {len(out)} stems; stems.json sha256 {file_sha(stems_path())}")


# --- F2: the adapter proofs (renders, once each) -----------------------------------------------------------------------

def stored_lookalike(sd, parts):
    """(Pure but for `sd`.) The 47's stored parts in the look-alike's shape: units by pkey with their stored prt and lag,
    Cen's stored judges. -> FreshStored over (bks|goat, unit, amp) re-keyed to the fresh set."""
    units, cen = {}, {}
    for p in parts:
        k = (p["set"], p["unit"], p["amp"])
        units[p["pkey"]] = {"unit": p["unit"], "amp": p["amp"], "prt": sd.units[k]["prt"], "lag": p["lag"],
                            "cluster": p["cluster"]}
        cen[p["pkey"]] = sd.cen_judge(k)
    return FreshStored(units, cen)


def fresh_mode_verdict(stored, got, tol=0.005, class_gated=None):
    """(Pure.) The fresh-mode (and capture-path) proof: the recomputed lag equals the stored one, the recomputed class
    the stored one where that class came from the same classify call (`class_gated`: those keys; default all), and
    the fixed setting's search-half distance repeats its stored value within `tol` (|ln ratio|). stored, got: {pkey:
    {lag, cls, value}}. -> {passed, mismatches, class_beside}."""
    gated = set(stored) if class_gated is None else set(class_gated)
    bad, beside = [], {}
    for k in sorted(stored):
        a, b = got.get(k) or {}, stored[k]
        if a.get("lag") != b["lag"]:
            bad.append((k, "lag"))
        if k in gated and a.get("cls") != b["cls"]:
            bad.append((k, "class"))
        elif k not in gated:
            beside[tag(k)] = {"stored": b["cls"], "recomputed": a.get("cls")}
        v, w = a.get("value"), b["value"]
        if not (isinstance(v, (int, float)) and isinstance(w, (int, float)) and v > 0 and w > 0
                and abs(math.log(v / w)) <= tol):
            bad.append((k, "value"))
    return {"passed": not bad and set(got) == set(stored), "mismatches": [[tag(k), n] for k, n in bad],
            "class_beside": beside}


# Where each proof part's stored class came from: 5C's GOAT sections and the capture walk call `measure_class`'s
# classify (the raw record against its DI, the lead cut); BKS's stored class is the D_CC recipe's (`kept[i]["cls"]`,
# part A's and T3's gain class on the session's own amp track), not that call: it is read beside, never gating.
CLASS_SOURCE = {"goat": "classify (5C's GOAT sections)", "cap1": "classify (the capture walk)",
                "bks": "the D_CC recipe's cls (not this classify call): beside"}
CLASS_GATED_SETS = ("goat", "cap1")
PROOF_MODES = ("stored", "fresh", "cap")


def partners_fresh_only(parts, others):
    """(Pure.) Partners drawn among `parts` (`partnered`) never name a part outside them (others: the 47's keys)."""
    got, _ = partnered([dict(p, set=SET) for p in parts])
    keys = {p["pkey"] for p in parts}
    return all(q in keys and q not in (set(others) - keys) for p in got for q in p["partners"])


def first_cap1(units):
    """(Pure.) The capture-path proof's part: the first cap1 read unit by (unit, amp), a capture on a GOAT DI section
    with C3r's stored lag, class and Cen judges (no cap1 unit sits on the first GOAT check part's own item)."""
    cap = sorted((u for u in units if u["set"] == "cap1"), key=lambda u: (u["unit"], u["amp"]))
    if not cap:
        raise SystemExit("C3r holds no cap1 read unit: the capture-path proof cannot run")
    return cap[0]


def cmd_check(args):
    """The adapter proofs (renders, once each).
    - stored: on the first BKS and the first GOAT part of the 47 (`scratch_notes.check_parts`), through the
      look-alike, `run_part` with row (c)'s inputs (avg+mild, `xlnoG@-3` blanked, its stored start reference,
      CHECK_BUDGET, step 1 only) must equal row (c)'s stored curve, and `score_row_part` on row (c)'s answers its
      stored score file (`scratch_notes` verdicts).
    - fresh: on the same two, lag and class recomputed from scratch (`lag_and_class`), Cen from the all-labels centres
      beside, no start_ref; the stored Cen through the recomputed unit on the search half within 0.005 of its stored
      judge; the class gates only where the stored class came from the same classify call (GOAT; BKS beside); the
      partners drawn among the fresh parts only (part of `passed`).
    - cap-plan, then the nam worker, then cap: the capture path. The first cap1 unit (`first_cap1`) is rebuilt as a
      `cap` part through `records`' plan format, `nam-records` and `units`' lag, class and Cen: its lag, class and the
      stored Cen's search-half distance must repeat C3r's stored values; the render's sha256 against the stored
      record beside.
    Written once."""
    mode = args.mode
    require_route()
    d = check_dir("cap" if mode == "cap-plan" else mode)
    never_overwrite(d / ("plan.json" if mode == "cap-plan" else "result.json"))
    if mode in ("cap-plan", "cap"):
        return check_cap(mode, d)
    import numpy as np

    from learn import audibility_measure as AM
    from learn import cc_build as CB
    from learn import full_controls_c1b as C
    from learn import local_objective as LO
    from learn import note_replay as NR
    from learn import pipeline_fix as P
    from learn import preset_ladder as L
    from learn import pretrain_set as PS
    from learn import scratch_exact as SE
    from learn import scratch_notes as SN
    from learn import scratch_search as S

    NR.no_separation_beside()
    draw, sd = SE.context()
    keys = SN.check_parts(draw["parts"])
    by = {p["pkey"]: p for p in draw["parts"]}
    look = stored_lookalike(sd, [by[k] for k in keys])
    LO._wait_cap()
    total, res = 0, {"plan": PLAN, "mode": mode, "parts": [tag(k) for k in keys]}
    if mode == "stored":
        blur = json.loads((NR.replay_dir() / "blur.json").read_text())
        rby = {p["pkey"]: p for p in NR.require_draw()["parts"]}
        lists = C.mic_lists()
        ans = SN.comparator_answers()
        new_s, old_s, new_c, old_c = {}, {}, {}, {}
        for k in keys:
            p = by[k]
            lk = (SET, p["unit"], p["amp"])
            prt = look.units[lk]["prt"]
            x32 = NR.load_dry("avg+mild", rby[k], NR.di_section(prt), blur)
            ref_blank = blank_ref(NR.load_stem("xlnoG", p), p)
            q = dict(p, set=SET)
            rec = S.run_part(q, "avg+mild", "xlnoG", x32, ref_blank, CB.new_renderer, lists, budget=SN.CHECK_BUDGET,
                             start_ref=p["start_ref"]["avg+mild"]["xlnoG"],
                             dry_sha256=blur["parts"][k]["sha256"]["avg+mild"], step1_only=True)
            total += rec.get("renders", 0)
            new_s[k], old_s[k] = rec, json.loads(S.search_path("fs-both", k).read_text())
            sc, used = S.score_row_part(q, ans["parts"][k], ans["parts"], "fs-both",
                                        S.file_sha(S.answers_path("fs-both")), look, CB.new_renderer)
            total += used
            new_c[k], old_c[k] = sc, json.loads(S.score_path("fs-both", k).read_text())
        vs, vc = SN.search_check_verdict(new_s, old_s), SN.score_check_verdict(new_c, old_c)
        res.update(search=dict(vs, mismatches=[[tag(a), b] for a, b in vs["mismatches"]]),
                   score=dict(vc, mismatches=[[tag(a), b] for a, b in vc["mismatches"]]),
                   passed=vs["passed"] and vc["passed"])
    else:
        centres = json.loads((L.ladder_dir() / "centres.json").read_text())
        trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
        stored, got = {}, {}
        for k in keys:
            p = by[k]
            prt = sd.units[(p["set"], p["unit"], p["amp"])]["prt"]
            lag, cls, used = lag_and_class(prt, p["cls"])
            total += used
            x = LO.tdict(p["cen"]["settings"])
            di32 = NR.di_section(prt)
            y = np.asarray(AM.fresh_render(CB.new_renderer, di32, p["cen"]["select"], x, x), np.float64)
            total += 2
            clean = P.real_amp_track(prt["sd"], prt["track"], prt["start_s"])
            di = np.asarray(di32, np.float64)[trim[0]:trim[1]]
            v = NR.half_distance(clean, y[trim[0]:trim[1]], di, lag if lag is not None else p["lag"], p["search"])
            stored[k] = {"lag": p["lag"], "cls": p["cls"], "value": sd.cen_judge((p["set"], p["unit"], p["amp"]))[
                p["search"]]}
            got[k] = {"lag": lag, "cls": cls, "value": v,
                      "centres_cen_differs": cen_of(centres, p["amp"], p["cls"])["settings"] != p["cen"]["settings"]}
        verdict = fresh_mode_verdict(stored, got, class_gated=[k for k in keys if by[k]["set"] in CLASS_GATED_SETS])
        fresh_only = partners_fresh_only([by[k] for k in keys], by)
        res.update(verdict=verdict, partners_among_fresh_only=fresh_only, passed=verdict["passed"] and fresh_only,
                   class_source={tag(k): CLASS_SOURCE[by[k]["set"]] for k in keys},
                   centres_cen_differs={tag(k): got[k]["centres_cen_differs"] for k in keys})
    res.update(renders=total, time=time.strftime("%Y-%m-%d %H:%M:%S"))
    save(d / "result.json", res)
    print(f"FRESH CHECK {mode.upper()} {'PASS' if res['passed'] else 'FAIL'}: {total} renders")


def check_cap(mode, d):
    """The capture-path proof's two steps (see `cmd_check`). cap-plan: the cap1 unit's DI section and its capture in
    `records`' plan format (zero renders) -> checks/cap/plan.json; then `nam-records checks/cap/plan.json
    checks/cap/out`. cap: its render written as the part's record, `lag_and_class` and the stored Cen on the search
    half against it (renders) -> checks/cap/result.json."""
    import numpy as np
    import soundfile as sf

    from learn import audibility_measure as AM
    from learn import cc_build as CB
    from learn import full_controls_c3r as R
    from learn import local_objective as LO
    from learn import note_replay as NR
    from learn import pipeline_fix as P
    from learn import preset_ladder as L
    from learn import pretrain_set as PS

    ru = first_cap1(R.read_units(R.state()))
    prt = ru["prt"]
    k = f"cap1__{ru['unit']}|{ru['amp']}"
    f = k.replace("/", "__").replace("|", "__").replace("#", "__")
    if mode == "cap-plan":
        d.mkdir(parents=True, exist_ok=True)
        dp = d / f"{f}.di.wav"
        sf.write(dp, PS.section_audio(prt["di_path"], prt["start_s"]).astype("float32"), PS.SR, subtype="FLOAT")
        plan = {c["capture"]: c for c in json.loads((P.out_dir() / "captures" / "plan.json").read_text())["plan"]}
        c = plan[prt["capture"]]
        save(d / "plan.json", {"plan": PLAN, "proof": "cap", "unit": tag(k), "rows": [
            {"pkey": k, "ukey": f, "di_wav": str(dp), "di_sha256": file_sha(dp), "capture": prt["capture"],
             "path": c["path"], "sha256": c["sha256"], "level_dbu": c["level_dbu"], "cls": prt["cls"]}]})
        print(f"FRESH CHECK CAP-PLAN: {tag(k)} -> {d / 'plan.json'}; next: nam-records {d / 'plan.json'} {d / 'out'}")
        return None
    rj = json.loads((d / "out" / "renders.json").read_text())
    if rj["plan_sha256"] != file_sha(d / "plan.json"):
        raise SystemExit("the proof's render was made from another plan")
    y = np.asarray(np.load(d / "out" / "renders.npz")[f], np.float32)
    sf.write(d / f"{f}.wav", y, PS.SR, subtype="FLOAT")
    new = {"di_path": str(d / f"{f}.di.wav"), "start_s": PS.TRIM_S, "sd": str(d), "track": f"{f}.wav"}
    NR.no_separation_beside()
    LO._wait_cap()
    lag, cls, total = lag_and_class(new, prt["cls"])
    cen = json.loads(L.answers_path("cen").read_text())["answers"]["cap1"][f"{ru['unit']}|{ru['amp']}"][P.ANY_HALF]
    trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
    di32 = NR.di_section(new)
    x = LO.tdict(cen["settings"])
    yc = np.asarray(AM.fresh_render(CB.new_renderer, di32, cen["select"], x, x), np.float64)[trim[0]:trim[1]]
    total += 2
    sh = prt["search"]
    v = NR.half_distance(P.real_amp_track(new["sd"], new["track"], new["start_s"]), yc,
                         np.asarray(di32, np.float64)[trim[0]:trim[1]], lag if lag is not None else ru["lag"], sh)
    stored = {k: {"lag": ru["lag"], "cls": prt["cls"], "value": L.val_row("cen")(ru, sh, sh)}}
    verdict = fresh_mode_verdict(stored, {k: {"lag": lag, "cls": cls, "value": v}})
    res = {"plan": PLAN, "mode": "cap", "parts": [tag(k)], "verdict": verdict, "passed": verdict["passed"],
           "class_source": CLASS_SOURCE["cap1"],
           "render_equal_stored": rj["records"][f]["sha256"] == prt.get("render_sha256"),
           "measured_class_in_worker": rj["records"][f]["measured_class"], "renders": total,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save(d / "result.json", res)
    print(f"FRESH CHECK CAP {'PASS' if res['passed'] else 'FAIL'}: {total} renders; render equal to the stored "
          f"record: {res['render_equal_stored']}")
    return None


def checks_passed():
    """(Reads files.) Why the fresh searches refuse on the adapter proofs, or None."""
    for mode in PROOF_MODES:
        p = check_dir(mode) / "result.json"
        if not p.exists():
            return f"the {mode}-mode adapter proof has not run"
        if not json.loads(p.read_text()).get("passed"):
            return f"the {mode}-mode adapter proof did not pass"
    return None


COMMANDS = {"inventory": cmd_inventory, "page": cmd_page, "scope-answers": cmd_scope_answers, "draw": cmd_draw,
            "records": cmd_records, "units": cmd_units, "sep": cmd_sep, "check": cmd_check}


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["nam-records"]:                   # nam-venv: no project import beyond capture_units
        if len(argv) != 3:
            raise SystemExit("nam-records PLAN OUT")
        return nam_worker(argv[1], argv[2])
    root = pathlib.Path(__file__).resolve().parents[1]
    for p_ in (str(root), str(root / "research")):
        if p_ not in sys.path:
            sys.path.insert(0, p_)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=sorted(COMMANDS))
    ap.add_argument("--store", help="scope-answers: the sitting's export")
    ap.add_argument("--mode", choices=("stored", "fresh", "cap-plan", "cap"), help="check: the adapter proof")
    ap.add_argument("--device", default="mps", help="sep: the separator's device")
    args = ap.parse_args(argv)
    if args.cmd == "scope-answers" and not args.store:
        ap.error("scope-answers takes --store")
    if args.cmd == "check" and not args.mode:
        ap.error("check takes --mode stored|fresh|cap-plan|cap")
    COMMANDS[args.cmd](args)


if __name__ == "__main__":
    main()
