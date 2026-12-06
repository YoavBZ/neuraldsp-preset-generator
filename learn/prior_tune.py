"""Route 3's fine-tune of LOUDAR's DI prior, the training side (`docs/prior-tune-plan.md`; ledger `preset-ladder`
`phase_scratch_tune`, then the seals `phase_scratch_tune_set`, `_kept`, `_model` and the read `_outcome`): units T0 to
T4. The fresh evaluation side is `learn/fresh_world.py` and `learn/scratch_fresh.py`; LOUDAR with a pinned prior is
`learn/tuned_run.py` (T5). Nothing runs at declaration; nothing ships.

    $MAIN -m learn.prior_tune inventory [--dry]     # T1: counts under the coded rules, the screens, the cards
    $MAIN -m learn.prior_tune page                  # T1: the training side's scope page (the scope question only)
    $MAIN -m learn.prior_tune answers --store FILE  # T1: the page's stored answers -> scope.json
    $MAIN -m learn.prior_tune set                   # T1: the training manifest (its sha256 -> phase_scratch_tune_set)
    learn/prior_tune_run.zsh cache                  # T2 ($LV, MPS): latents of every crop, source-tagged
    learn/prior_tune_run.zsh equiv                  # T3 ($LV, MPS): the cached step against LOUDAR's own; 200 steps
    learn/prior_tune_run.zsh train [--to N]         # T4 ($LV, MPS): blocks to the stop rule, checkpoints, val, CPU check
    learn/prior_tune_run.zsh val --ck N             # T4: a checkpoint's validation loss again (the record stays)
    learn/prior_tune_run.zsh screen --ck N          # T4 ($LV, CPU): LOUDAR on the 23 dev stems, seed slots 0 and 1
    $MAIN -m learn.prior_tune floors --released --shard k/3   # T4: ld-stem's and ld-stem-b's floors, once (fix 4)
    $MAIN -m learn.prior_tune floors --ck N --shard k/3       # T4: a kept checkpoint's floors
    $MAIN -m learn.prior_tune read                  # the PT code, once

**The route branch.** Every guard reads the ledger and the code identity from the pushed route branch
(`ROUTE_BRANCH`, `origin/route3-loudar`), not main: this checkout's `learn/prior_tune.py`, `learn/tuned_run.py`,
`learn/prior_probe.py`, `learn/loudar_run.py` (and, for the floors, the render modules) must equal the branch's, and its
`phase_scratch_tune*` keys must equal the branch's. Each seal (the training manifest, the kept checkpoints, the model)
is a commit pushed to that branch before the step it guards.

**The sets (T1).** Training never uses a fresh, dev or sealed band.
- The clean-DI library: the prior probe's trusted sections (`prior_probe.section_reasons`: training_ok, clean,
  disjoint, split library, less untrusted, Silent Waves and Drowning, the held bands, `refuse_held_out`, the reserve's
  stage-F DIs, the user's DI marks, the hum superset, the fs draw's sections), less the catalogue-metal bands
  (`METAL_BANDS`), less every band of the fresh draw, less every DI file without a scope "keep" (stored ear verdicts
  are reused; a file never heard gets a card; the small bands are carded by the fresh side).
- Strobe and MekaPhil: T0's 13 admitted DI files, after the library's section screen (`clean_di.screen_session`, the
  library's manifest rule) and the scope question.
- EGDB: the library's screens on all 240 files (`inventory` runs them and reports them). Out of run 1
  (`phase_scratch_tune_egdb_out`, the orchestrator's call): one clean section in 240 files, so the trusted-data rule
  excludes it, as EGFxSet is excluded; `set` adds no EGDB row and asks no EGDB card.
- GOAT: replay against forgetting, standard and drop D by tuning metadata only (D3), less item_5, the fs draw's 24
  items, items with no 5C window and items near full scale; sections by 5C's screen rule.
- The fresh draw is read from `PF/fs/fresh/draw.json` (`FRESH_DRAW_SUB`, written and sealed by `learn/fresh_world.py`);
  `set` refuses if it is missing or carries no `bands` list. Every band it names, and every band of any of its parts,
  leaves training whole.

**The training (T2-T4).** Prior only: LOUDAR's own `Trainer.train_step` and `update_ema` (pinned by `prior_probe`'s
source hashes) run unbound on a stub; `transform_fwd` is the identity on the instance, fed cached latents (218,624
samples, 48 kHz, LOUDAR's own -18 dB gated RMS, encoded once on MPS). Start from the released EMA weights (safe
loader); fresh AdamW at the released settings but lr 3e-5 after a 500-step linear warm-up; batch 2; clip 1; EMA on the
rate branch at 0.999. Batches are drawn by source (`MIX`: GOAT's replay share `GOAT_SHARE`, the library with Strobe and
MekaPhil the rest; the ratio a dev lever), then DI file, then crop, seeded by step. Checkpoints at 1k, 2k, 4k and doubling. Each: EMA weights saved, validation loss at fixed draws (dev bands' true
DIs, the fs draw's 24 GOAT items, a training sample), one fixed batch on MPS against the CPU at the probe's tolerances,
the disk rule. **The stop rule** (amendment 2, revision 2 section 3): training goes on while the dev-band loss still
falls (paired per segment against the checkpoint before, the 90% interval below zero) and stops at the first doubling
that does not fall. **Kept:** the lowest dev-band loss and the last trained. **Floors** on the kept: LOUDAR on the 23
dev stems at seed slots 0 and 1, measured and placed as `ld-stem` was, row (b)'s answer rendered through each, J0 on
the search half (the clip's half) with the true DI as the judge's DI; each read against the released prior's
(`ld-stem`, `ld-stem-b`, priced once at 46 floors; fix 4), paired per part, clustered by DI file; "decidedly lower" is
`paired_reading` "better". `PT_TABLE` gives the code.

The pure parts are tested in tests/test_prior_tune.py with no numpy or torch at import; the top-level imports are the
standard library, `loudar_run` and `prior_probe` (both stdlib-only at their tops), so `$LV learn/prior_tune.py` runs as
a script. Git gets 12-hex tags only; part keys, DI ids and paths stay under `PF/fs/tune/`.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pathlib
import random
import statistics
import subprocess
import sys
import time

try:
    from learn import loudar_run as LR
    from learn import prior_probe as PP
    from learn import route_guard as RG
except ImportError:                    # run as a script ($LV learn/prior_tune.py): learn/ is sys.path[0]
    import loudar_run as LR
    import prior_probe as PP
    import route_guard as RG

REPO = pathlib.Path(__file__).resolve().parents[1]
LEDGER = REPO / "docs" / "dev-test-ledger.json"
LEDGER_ID = "preset-ladder"
KEY = "phase_scratch_tune"             # the declaration
KEY_SET = KEY + "_set"                 # seal: the training manifest's and the fresh draw's sha256
KEY_KEPT = KEY + "_kept"               # seal: the kept checkpoints' sha256 (after the stop rule)
KEY_MODEL = KEY + "_model"             # seal: the chosen checkpoint's sha256 (on PT-go only)
KEY_OUTCOME = KEY + "_outcome"
ROUTE_BRANCH = RG.ROUTE_BRANCH         # "route3-loudar": the guards read this pushed branch (the user's process)
ROUTE_REF = RG.ROUTE_REF
PLAN = "docs/prior-tune-plan.md"
DATA = pathlib.Path("~/ndsp-presets").expanduser()
PF_SUB = PP.PF_SUB                     # learn/trusted-data/pipeline-fix
OUT_SUB = "fs/tune"                    # PF/fs/tune/
FRESH_DRAW_SUB = "fs/fresh/draw.json"  # learn/fresh_world.py's sealed draw; `set` reads its band list
FRESH_DRAW_FIELDS = ("bands",)         # required: every band of the fresh side (pool sessions, moved library bands)
FRESH_EXPORT_SUB = "fs/fresh/refused-for-training.json"   # fresh_world's export beside the draw (a second check)
FRESH_SEAL = "phase_scratch_fresh_draw"   # fresh_world.PHASE_DRAW: {"sha256": draw.json's, "export_sha256"}
CODE_DEFAULT = PP.CODE_DEFAULT
MODELS_DEFAULT = PP.MODELS_DEFAULT
GUARDED_FILES = ("learn/prior_tune.py", "learn/tuned_run.py", "learn/prior_tune_run.zsh", "learn/prior_probe.py",
                 "learn/loudar_run.py", "learn/route_guard.py")
RENDER_FILES = ("learn/scratch_loudar.py", "learn/scratch_search.py", "learn/note_replay.py",
                "learn/audibility_measure.py", "learn/scratch_exact.py", "learn/song_bank.py", "learn/cc_build.py")

SR = 48000
CROP = LR.pad_len(LR.CLIP)             # 218,624: the inference length (216,000 padded as LOUDAR pads it)
SEC_N = 480000                         # a 10-s trusted section at 48 kHz
TRIM_N = 12000                         # pretrain_set.section_audio's 0.25 s before the section
PART_N = 492000                        # a draw part's DI section (TRIM_N + SEC_N)
CROPS_PER_SECTION = 4                  # training: evenly spaced over a section's 10 s
VAL_CROPS_PER_PART = 3                 # validation: evenly spaced over a part's 492,000 samples
VAL_DRAWS = 4                          # fixed (t, noise) draws a validation crop
VAL_TRAIN_N = 48                       # the training sample read beside (crops, seeded)
VAL_REPEAT = 6                         # T3: dev crops read twice by val_loss (identical and finite)
BATCH = PP.BATCH                       # 2, as the released training
LR_PEAK = 3e-5
WARMUP = 500
EMA_RATE = 0.999                       # on update_ema's rate branch (it from RELEASED_STEPS)
MAX_NORM = PP.MAX_NORM
FIRST_CK = 1000                        # checkpoints at 1k, 2k, 4k and doubling
RMS_DB = PP.RMS_DB                     # LOUDAR's own gated RMS rule, -18 dB
SEED = 20265001                        # above the prior probe's range (20264001 to 20264301) and every seed on main
GOAT_SHARE = 0.5                       # GOAT's replay share of the batches (phase_scratch_tune_egdb_out): equal by source,
#                                        as the plan's thirds were; about 2.3 h of GOAT against about 0.67 h of new data, so
#                                        the ratio is a dev lever
MIX = {"library": 1 - GOAT_SHARE, "goat": GOAT_SHARE}   # sampling by source; Strobe and MekaPhil count as library intake;
#                                                        EGDB is out of run 1 (one clean section in 240 files)
SOURCES = tuple(sorted(MIX))
SETTING = "released"                   # the LOUDAR gate's chosen operator and sampler setting, ld-stem's
SLOTS = (0, 1)                         # ld-stem's and ld-stem-b's seed slots (loudar_run.seeds)
DEV_SETS = ("bks", "panel")            # the 23 dev parts (selection only)
SMALL, BIG = 0.05, 0.10                # the user's rule (scratch_search.SMALL, BIG)
PROJECTION = (0.23, 0.44)              # search per unit of floor (amendment 3): the projected D_rel's range
DISK_GUARD_GB = 31.0
CK_GB = 0.271                          # one EMA copy
RESUME_GB = 1.084                      # network, EMA and two AdamW moments
MAX_EMA_CKPTS = 3
CHUNK = 1024                           # crops a latent chunk file
EGDB_CARDS, EGDB_LOWEST = 24, 6        # D2's sample: 24 cards, the 6 lowest-pitched among them
EGDB_MARKS_TO_USER = 3                 # 3 or more marks on the sample go to the user
PITCH_BAND = (60.0, 1000.0)            # the low-pitch measure's search band (Hz)
PITCH_PCT = 10                         # the clip's low pitch: the 10th percentile of its playing frames' f0
GOAT_KEEP_TUNINGS = ("standard", "dropd")   # D3: GOAT by tuning metadata (downtuned and other tunings are out)
GOAT_MIN_START_S = 1.0                 # 5C's rule (pipeline_fix.goat_window)

# The library's bands after the probe's exclusions (16): revision 2's classes. A band outside them refuses.
METAL_BANDS = ("Cnoc An Tursa", "Death Of A Romantic", "Hollow Ground", "Renesans", "Storm Of Particles")
NEVER_MOVED = ("Ale Lak", "Dom McLennon", "Doom Flamingo", "Eggy")
SMALL_BANDS = ("Dark Ride", "John Morgan Kimock", "Starnes And Shah", "Swatkins", "The Long Wait",
               "The Travelling Band", "Timo And The Timezone")
STROBE_MEKA = ("MekaPhil", "Strobe")
EGDB_BAND = "EGDB"                     # one rig: wholly training
GOAT_BAND = "GOAT"
LEFT_OUT_BANDS = PP.LEFT_OUT_BANDS     # Silent Waves, Drowning (untrusted)
# capture_labels.HELD_BANDS (V-real, NS, the panel, the reserve, BKS), copied so $LV needs no learn import (a test holds
# the two equal)
HELD_BANDS = ("Atlantis Bound", "Diesel13", "Eat The Feeder", "Magician's Nephew", "Szymon Skiba", "Wall Of Death",
              "Zeno", "Adam Buckley", "The Maybe Next Years", "Aimee Norwich", "Big Troubles", "Blue Manic",
              "Dahka Band", "Guitar-TECHS P3", "Jen Hartswick & Nick Cassarino", "Little Tybee", "Port St Willow",
              "Sonnet & Alcohol", "The Laminar Flow", "BKS")
# cc_pool's released sessions' bands and its spent band (the fresh side's source; a test holds them equal)
POOL_BANDS = ("BKS", "Boogie Snakes", "Chris Durban", "Dunning Kruger", "Forkupines", "Hannes Keseberg", "Hazael",
              "Lights Off Clarity", "Peter White", "Ronnie Jones", "Saturn Syndicate", "Silona", "The Maybe Next Years",
              "Tim Taler")
POOL_SPENT = ("Fytakyte",)
STATIC_FORBIDDEN = tuple(sorted(set(METAL_BANDS + LEFT_OUT_BANDS + HELD_BANDS + POOL_BANDS + POOL_SPENT)))
KEEP_VERDICT = "keep"                  # di_scope's VERDICTS: only Keep stays in
SCOPE_DIR = "scope"
EGDB_STATUS = ("out of run 1 (phase_scratch_tune_egdb_out): one clean section in 240 files under the library's screens; "
               "excluded, as EGFxSet is")
SCOPE_LEAK_WORDS = ("egdb", "EGDB", "Strobe", "MekaPhil", "Mekaphil", "GOAT")

# --- the codes ------------------------------------------------------------------------------------------------------
PT_TABLE = (    # (code, when, then): the first that holds
    ("PT-anomaly", "a pin, hash, file rule, gradient check (MPS against the CPU) or the non-finite stop fails",
     "stop, audit"),
    ("PT-worse", "the dev row's D_dev (paired per part against stored ld-stem, stem against stem) reads worse",
     "stop, to the user"),
    ("PT-flat", "no kept checkpoint's floor reads better than the released prior's (paired_reading)",
     "hand back with the curves and the levers; the fresh parts stay untouched"),
    ("PT-go", "otherwise: the chosen checkpoint's floor reads better and D_dev does not read worse",
     "seal the model (phase_scratch_tune_model); open the fresh parts"),
)
PT_CODES = tuple(c for c, _, _ in PT_TABLE)
LEVERS = ("learning rate 1e-4", "the GOAT replay share (GOAT_SHARE, the sampling mix)", "EGFxSet", "mild augmentation",
          "the operator's paper setting (loudar_run.PAPER_FIT)")
T_95 = {1: 6.3138, 2: 2.92, 3: 2.3534, 4: 2.1318, 5: 2.015, 6: 1.9432, 7: 1.8946, 8: 1.8595, 9: 1.8331, 10: 1.8125,
        11: 1.7959, 12: 1.7823, 13: 1.7709, 14: 1.7613, 15: 1.7531, 16: 1.7459, 17: 1.7396, 18: 1.7341,
        19: 1.7291, 20: 1.7247, 21: 1.7207, 22: 1.7171, 23: 1.7139, 24: 1.7109, 25: 1.7081, 26: 1.7056,
        27: 1.7033, 28: 1.7011, 29: 1.6991, 30: 1.6973}   # pipeline_fix.T_95 (a test holds them equal)
TERMS = dict(PP.TERMS, use="research use only; the fine-tuned weights stay local (D4: shipping is the user's call)",
             derived=("the fine-tuned checkpoint derives from weights trained on GOAT (CC BY-NC) and adds Cambridge-MT "
                      "and Telefunken DIs, whose terms are not verified for distribution (EGDB is out of run 1)"))


# --- the pure rules ---------------------------------------------------------------------------------------------------

def tag(s):
    """(Pure.) A name's public 12-hex tag."""
    return PP.tag(s)


def derive_seed(kind, *parts):
    """(Pure.) A torch seed for one use, from SEED and its parts (a sha256, so no two uses share one and none meets a
    seed on main). -> int below 2**63."""
    h = hashlib.sha256("|".join([str(SEED), kind] + [str(p) for p in parts]).encode()).hexdigest()
    return int(h[:15], 16)


def t95(df):
    return T_95.get(df, 1.6449) if df >= 1 else None


def mean_interval(values):
    """(Pure.) The mean and its 90% t interval (df = n - 1) of a list. -> {mean, lo90, hi90, n} (None ends for n < 2)."""
    v = [float(x) for x in values]
    if not v or not all(math.isfinite(x) for x in v):
        return {"mean": None, "lo90": None, "hi90": None, "n": len(v)}
    m = statistics.fmean(v)
    if len(v) < 2:
        return {"mean": m, "lo90": None, "hi90": None, "n": 1}
    h = t95(len(v) - 1) * statistics.stdev(v) / math.sqrt(len(v))
    return {"mean": m, "lo90": m - h, "hi90": m + h, "n": len(v)}


def clustered(rows):
    """(Pure.) `pipeline_fix.clustered`'s rule: rows [(cluster, part, value)] -> parts averaged within a cluster, the
    mean of cluster means and its 90% cluster t interval (df = clusters - 1). -> {mean, lo90, hi90, clusters, parts,
    per_cluster}."""
    by_c = {}
    parts = {}
    for c, p, v in rows:
        parts.setdefault((c, p), []).append(float(v))
    for (c, _), vs in parts.items():
        by_c.setdefault(c, []).append(statistics.fmean(vs))
    if not by_c:
        return {"mean": None, "lo90": None, "hi90": None, "clusters": 0, "parts": 0, "per_cluster": {}}
    means = {c: statistics.fmean(v) for c, v in by_c.items()}
    iv = mean_interval(list(means.values()))
    return {"mean": iv["mean"], "lo90": iv["lo90"], "hi90": iv["hi90"], "clusters": len(means), "parts": len(parts),
            "per_cluster": dict(sorted(means.items()))}


def paired_reading(iv, small=SMALL, big=BIG):
    """(Pure.) `scratch_notes.paired_reading` (a test holds the two equal): "better" (the whole 90% interval below
    zero, the mean at -big or beyond); "matches" (the upper end under +big and the mean under +small); "worse" (the
    whole interval above zero, the mean at +big or beyond); "undecided" otherwise. -> {reading, level_not_readable} or
    None without an interval."""
    if not iv or any(iv.get(k) is None for k in ("mean", "lo90", "hi90")):
        return None
    m, lo, hi = iv["mean"], iv["lo90"], iv["hi90"]
    if hi < 0 and m <= -big:
        r = "better"
    elif hi < big and m < small:
        r = "matches"
    elif lo > 0 and m >= big:
        r = "worse"
    else:
        r = "undecided"
    return {"reading": r, "level_not_readable": lo >= -small and hi <= small}


def _r(x):
    return (x or {}).get("reading")


# the stop rule and the keep rule (amendment 2; revision 2 section 3)

def checkpoint_after(steps):
    """(Pure.) The next checkpoint: 1,000 after the start, then doubling (2k, 4k, 8k, ...)."""
    return FIRST_CK if steps <= 0 else 2 * steps


def checkpoints_to(n):
    """(Pure.) The checkpoints up to n steps."""
    out, s = [], 0
    while True:
        s = checkpoint_after(s)
        if s > n:
            return out
        out.append(s)


def falls(prev, cur):
    """(Pure.) The dev-band loss at `cur` against `prev`, paired per segment (the same crops and fixed draws, in the
    same order): falls when the 90% t interval of cur - prev lies below zero. -> {falls, interval, n}."""
    if len(prev) != len(cur) or not prev:
        raise SystemExit(f"the validation losses do not pair ({len(prev)} and {len(cur)} segments)")
    iv = mean_interval([c - p for p, c in zip(prev, cur)])
    return {"falls": bool(iv["hi90"] is not None and iv["hi90"] < 0), "interval": iv, "n": iv["n"]}


def stop_state(records):
    """(Pure.) The stop rule on the checkpoint records in step order. records: [{"steps", "dev": [loss per segment]}],
    the first the released prior (steps 0). Training goes on while each checkpoint's dev-band loss falls against the one
    before; it stops at the first doubling that does not fall. -> {"stop", "next", "why", "reads": [...]}."""
    if not records or records[0].get("steps") != 0:
        raise SystemExit("the stop rule needs the released prior's validation record first (steps 0)")
    steps = [r["steps"] for r in records]
    want = [0] + checkpoints_to(steps[-1])
    if steps != want:
        raise SystemExit(f"the checkpoint records are {steps}, not the schedule {want}")
    reads = []
    for a, b in zip(records, records[1:]):
        f = falls(a["dev"], b["dev"])
        reads.append({"steps": b["steps"], "against": a["steps"], **f})
        if not f["falls"]:
            return {"stop": True, "next": None, "reads": reads,
                    "why": f"the dev-band loss at {b['steps']} steps does not fall against {a['steps']} (paired 90% "
                           f"interval upper end {f['interval']['hi90']})"}
    return {"stop": False, "next": checkpoint_after(steps[-1]), "reads": reads,
            "why": "the dev-band loss still falls" if reads else "only the released prior is read"}


def kept(records):
    """(Pure.) The kept checkpoints (trained only, steps > 0): the lowest mean dev-band loss (ties to fewer steps) and
    the last trained. -> sorted list of steps (one or two)."""
    tr = [r for r in records if r["steps"] > 0]
    if not tr:
        return []
    best = min(tr, key=lambda r: (statistics.fmean(r["dev"]), r["steps"]))["steps"]
    return sorted({best, tr[-1]["steps"]})


def retained(records):
    """(Pure.) The EMA checkpoints training keeps on disk after a checkpoint: the best so far by mean dev-band loss and
    the latest (the only two that can still be kept). -> sorted steps."""
    return kept(records)


def floor_rows(values, parts):
    """(Pure.) A floor's per-part value: the mean over the seed slots of ln d (row (b)'s answer through the guitar, the
    search half). values {pkey: {slot: d}}; parts {pkey: cluster}. -> {pkey: mean ln d}; a part missing a slot or with
    a non-finite or non-positive d is left out (a refusal, reported)."""
    out = {}
    for pk in parts:
        v = values.get(pk) or {}
        ds = [v.get(str(s), v.get(s)) for s in SLOTS]
        if all(isinstance(d, (int, float)) and math.isfinite(d) and d > 0 for d in ds):
            out[pk] = statistics.fmean(math.log(d) for d in ds)
    return out


def floor_difference(ck, rel, parts):
    """(Pure.) A checkpoint's floor against the released prior's, paired per part, clustered by DI file. ck, rel:
    `floor_rows` outputs; parts {pkey: cluster}. The clusters and parts are keyed by their 12-hex tags, so the record
    (read.json's `per_cluster`) holds no DI path or band name. -> {"interval", "reading", "parts", "refused"}."""
    both = sorted(k for k in parts if k in ck and k in rel)
    iv = clustered([(tag(parts[k]), tag(k), ck[k] - rel[k]) for k in both])
    return {"interval": iv, "reading": _r(paired_reading(iv)), "parts": len(both),
            "refused": sorted(tag(k) for k in parts if k not in both)}


def chosen(diffs):
    """(Pure.) The chosen checkpoint among the kept. diffs {steps: floor_difference}. Among those whose floor reads
    better, the lower mean floor difference; within SMALL (0.05, not readable by the score) of it, the fewer steps.
    With none better, the same rule over all (for the record). -> steps or None."""
    if not diffs:
        return None
    pool = {s: d for s, d in diffs.items() if d["reading"] == "better"} or diffs
    finite = {s: d["interval"]["mean"] for s, d in pool.items() if d["interval"]["mean"] is not None}
    if not finite:
        return None
    low = min(finite.values())
    return min(s for s, m in finite.items() if m - low <= SMALL)


def projected(iv, scale=PROJECTION):
    """(Pure.) The projected D_rel from a floor difference (amendment 3): the floor's interval times 0.23 to 0.44."""
    if not iv or iv.get("mean") is None:
        return None
    return {"at_" + str(f): {k: (None if iv.get(k) is None else f * iv[k]) for k in ("mean", "lo90", "hi90")}
            for f in scale}


def pt_code(anomaly, diffs, d_dev):
    """(Pure.) PT_TABLE's code, the first that holds. anomaly: reasons; diffs {steps: floor_difference} on the kept
    checkpoints; d_dev: the dev row's paired_reading label, or None before it runs (it runs only once a kept floor reads
    better). -> {"code", "why", "chosen"} or {"code": None, "why": "the dev row has not run"}."""
    if anomaly:
        return {"code": "PT-anomaly", "why": list(anomaly), "chosen": None}
    ch = chosen(diffs)
    if d_dev == "worse":
        return {"code": "PT-worse", "why": ["D_dev reads worse"], "chosen": ch}
    if ch is None or (diffs.get(ch) or {}).get("reading") != "better":
        return {"code": "PT-flat", "why": ["no kept checkpoint's floor reads better than the released prior's"],
                "chosen": ch}
    if d_dev is None:
        return {"code": None, "why": "the dev row has not run (it runs on the chosen checkpoint)", "chosen": ch}
    return {"code": "PT-go", "why": [], "chosen": ch}


def table_guard():
    """(Pure.) PT_CODES and pt_code agree: every code reachable, in the declared order."""
    if len(set(PT_CODES)) != len(PT_CODES):
        raise SystemExit("PT_TABLE repeats a code")
    good = {1000: {"reading": "better", "interval": {"mean": -0.2}}}
    flat = {1000: {"reading": "undecided", "interval": {"mean": -0.02}}}
    hits = [pt_code(["a"], good, None)["code"], pt_code([], good, "worse")["code"], pt_code([], flat, None)["code"],
            pt_code([], good, "matches")["code"]]
    if tuple(hits) != PT_CODES:
        raise SystemExit(f"pt_code's order {hits} is not PT_CODES")
    if pt_code([], good, None)["code"] is not None:
        raise SystemExit("pt_code gives a code before the dev row")


# the sets (T1)

def band_key(b):
    return " ".join(str(b or "").split()).casefold()


def fresh_bands(draw):
    """(Pure.) The fresh draw's bands: its `bands` list (required) and every part's `band`. Refuses a draw without the
    list. -> sorted list."""
    if not isinstance(draw, dict):
        raise SystemExit(f"no fresh draw (PF/{FRESH_DRAW_SUB}): learn/fresh_world.py's draw comes first")
    for f in FRESH_DRAW_FIELDS:
        v = draw.get(f)
        if not isinstance(v, list) or not v or not all(isinstance(b, str) and b.strip() for b in v):
            raise SystemExit(f"the fresh draw carries no {f!r} list of band names: refused (fresh_world writes it)")
    out = set(draw["bands"])
    for p in draw.get("parts") or []:
        if isinstance(p, dict) and p.get("band"):
            out.add(p["band"])
    return sorted(out)


def fresh_seal_refusal(entry, draw_sha, export_sha):
    """(Pure.) The fresh draw and its export must be the route branch's phase_scratch_fresh_draw (fresh_world's seal:
    {"sha256": draw.json's, "export_sha256": refused-for-training.json's}). -> why, or None."""
    got = (entry or {}).get(FRESH_SEAL)
    if not isinstance(got, dict):
        return f"{ROUTE_REF} holds no {FRESH_SEAL}: the fresh draw is sealed before the training manifest"
    if not draw_sha or got.get("sha256") != draw_sha:
        return f"draw.json's sha256 is not {FRESH_SEAL}'s on {ROUTE_REF}"
    if not export_sha or got.get("export_sha256") != export_sha:
        return f"refused-for-training.json's sha256 is not {FRESH_SEAL}'s on {ROUTE_REF}"
    return None


def export_refusal(export, draw, draw_sha):
    """(Pure.) The second check: the export names this draw.json (its sha256) and the same bands and DI files the draw
    carries. -> why, or None."""
    if not isinstance(export, dict):
        return "no refused-for-training.json beside the fresh draw"
    if export.get("draw_sha256") != draw_sha:
        return "refused-for-training.json names another draw.json"
    for f in ("bands", "di_files"):
        if not isinstance(export.get(f), list):
            return f"refused-for-training.json carries no {f!r} list"
        if f in (draw or {}) and set(export[f]) != set(draw[f]):
            return f"refused-for-training.json's {f} are not the draw's"
    return None


def export_hits(rows, export):
    """(Pure.) The manifest rows the export refuses by band, DI file or path (fresh_world's session rule is applied in
    `set` beside). -> sorted row ids."""
    bands = {band_key(b) for b in export.get("bands") or ()}
    dis, paths = set(export.get("di_files") or ()), set(export.get("paths") or ())
    return sorted(str(r.get("id")) for r in rows if band_key(r.get("band")) in bands or r.get("di") in dis
                  or str(r.get("path")) in paths)


def fresh_scope(draw):
    """(Pure.) The fresh side's scope answers it carries for library files left in training ({di id: verdict}),
    optional."""
    v = (draw or {}).get("scope") or {}
    return {k: x for k, x in v.items() if isinstance(k, str) and isinstance(x, str)}


def forbidden_bands(fresh):
    """(Pure.) Every band training refuses: the static list (metal, untrusted, held: dev and sealed, the pool's
    released and spent bands) and the fresh draw's. -> frozenset of band keys."""
    return frozenset(band_key(b) for b in tuple(STATIC_FORBIDDEN) + tuple(fresh))


def band_class(band):
    """(Pure.) A library band's class in revision 2's lists; None for a band outside them."""
    for name, bands in (("metal", METAL_BANDS), ("never-moved", NEVER_MOVED), ("small", SMALL_BANDS)):
        if band in bands:
            return name
    return None


def library_reasons(sec, probe_reasons, forbidden, keep):
    """(Pure.) Why a library section does not train, every reason that holds: the probe's reasons (`section_reasons`),
    catalogue-metal, a forbidden band (fresh, dev, sealed, pool), no scope keep for its DI file. keep: {di: verdict}."""
    out = list(probe_reasons)
    if sec.get("band") in METAL_BANDS:
        out.append("catalogue-metal")
    if band_key(sec.get("band")) in forbidden:
        out.append("forbidden band")
    if keep.get(sec.get("di")) != KEEP_VERDICT:
        out.append("no scope keep")
    return out


def disjoint_starts(starts, sec_s=10.0):
    """(Pure.) `clean_di.disjoint` in seconds: the greedy non-overlapping starts."""
    out, end = [], -1.0
    for s in sorted(float(x) for x in starts):
        if s >= end - 1e-9:
            out.append(s)
            end = s + sec_s
    return out


def goat_sections(rows, min_start=GOAT_MIN_START_S):
    """(Pure.) 5C's screen rule on one GOAT item's 10-s grid rows (`clean_di.measure_di`, with `flags` from
    `section_flags`): passing activity, from 1 s on, no clip run, drop-out or hard cut, no flag; then disjoint.
    -> starts in seconds."""
    ok = [r["start_s"] for r in rows if r.get("passes_activity") and r["start_s"] >= min_start
          and not (r.get("clip_runs") or r.get("dropouts") or r.get("hard_cuts")) and not r.get("flags")]
    return disjoint_starts(ok)


def goat_keep(items, drawn, ruled_out=PP.GOAT_RULED_OUT, tunings=GOAT_KEEP_TUNINGS):
    """(Pure.) The GOAT items that train (D3): standard and drop D by tuning, less item_5, the fs draw's items, and 5C's
    no-window and near-full-scale items. items {item: {tuning, out?}}. -> (kept items, {item: reason})."""
    keep, why = [], {}
    for it in sorted(items):
        r = items[it]
        w = ("ruled out" if it in ruled_out else "draw item" if it in drawn else
             "5C: no screened window" if r.get("out") == "no window" else
             "5C: DI near full scale" if r.get("out") == "DI near full scale" else
             "tuning " + str(r.get("tuning")) if r.get("tuning") not in tunings else None)
        if w:
            why[it] = w
        else:
            keep.append(it)
    return keep, why


def egdb_sample(pitch, n=EGDB_CARDS, lowest=EGDB_LOWEST, seed=SEED):
    """(Pure.) D2's sample: the `lowest` files by low pitch (ties by name), then the rest seeded, n in all. pitch
    {file: Hz or None}; a file with no measure is never "lowest" but may be drawn. -> sorted list."""
    named = sorted(pitch)
    measured = sorted((f for f in named if isinstance(pitch[f], (int, float)) and math.isfinite(pitch[f])),
                      key=lambda f: (pitch[f], f))
    low = measured[:lowest]
    rest = [f for f in named if f not in low]
    random.Random(f"{seed}|egdb-sample").shuffle(rest)
    return sorted(low + rest[:max(0, n - len(low))])


def egdb_rule(sample, verdicts, to_user=EGDB_MARKS_TO_USER):
    """(Pure.) The EGDB sample rule: a marked file (any answer but keep) is dropped; 3 or more marks go to the user.
    -> {"dropped", "marks", "to_user", "unanswered"}."""
    marks = sorted(f for f in sample if f in verdicts and verdicts[f] != KEEP_VERDICT)
    return {"dropped": marks, "marks": len(marks), "to_user": len(marks) >= to_user,
            "unanswered": sorted(f for f in sample if f not in verdicts)}


def crop_offsets(n, k, crop=CROP):
    """(Pure.) k crop starts evenly spaced over n samples (the first at 0, the last at n - crop)."""
    if n < crop:
        raise SystemExit(f"{n} samples: shorter than one crop ({crop})")
    if k == 1:
        return [0]
    return [int(round(i * (n - crop) / (k - 1))) for i in range(k)]


def batch_picks(step, groups, mix=None, seed=SEED, batch=BATCH):
    """(Pure.) A step's batch: for each item, a source by the mix weights, then a DI file uniformly, then one of its
    crops uniformly; seeded by step and item, so training resumes on the same batches. groups {source: {di_tag:
    [crop index]}}. -> [crop index]."""
    mix = MIX if mix is None else mix
    srcs = [s for s in sorted(mix) if mix[s] > 0 and groups.get(s)]
    if not srcs:
        raise SystemExit("no source with crops and weight")
    tot = sum(mix[s] for s in srcs)
    out = []
    for j in range(batch):
        rnd = random.Random(f"{seed}|batch|{step}|{j}")
        u, acc, src = rnd.random() * tot, 0.0, srcs[-1]
        for s in srcs:
            acc += mix[s]
            if u < acc:
                src = s
                break
        di = rnd.choice(sorted(groups[src]))
        out.append(rnd.choice(sorted(groups[src][di])))
    return out


def val_repeat_verdict(first, second, restored, n):
    """(Pure.) T3's check of the fixed-draw validation (the review's item 7): the same dev crops read twice give
    identical, finite losses, and the Recorder's `sample_time_training` is restored after each read. -> the row."""
    finite = all(isinstance(v, float) and math.isfinite(v) for v in list(first) + list(second))
    same = list(first) == list(second)
    ok = bool(n > 0 and len(first) == len(second) == n and finite and same and restored)
    return {"crops": n, "identical": same, "finite": finite, "restored": bool(restored), "pass": ok,
            "first": list(first)}


def lr_at(step, peak=LR_PEAK, warmup=WARMUP):
    """(Pure.) The learning rate at a 0-based training step: linear from peak/warmup to peak over the warm-up, then
    constant."""
    return peak * min(1.0, (step + 1) / warmup)


def disk_refusal(free_gb, need_gb, guard=DISK_GUARD_GB):
    """(Pure.) Stop when free space less what the step writes would fall under the 31-GB guard."""
    if free_gb - need_gb < guard:
        return f"DISK GUARD: {free_gb:.1f} GB free, {need_gb:.2f} GB to write, guard {guard} GB"
    return None


def manifest_refusal(rows, forbidden):
    """(Pure.) The training manifest's rows against the forbidden bands (fresh, dev, sealed, pool, metal, untrusted)
    and the sources. -> the offending rows' tags."""
    bad = []
    for r in rows:
        if band_key(r.get("band")) in forbidden or r.get("source") not in SOURCES:
            bad.append(r.get("id"))
    return sorted(str(b) for b in bad)


def keys_refusal(local, branch, prefix=KEY):
    """(Pure.) This checkout's `phase_scratch_tune*` keys must equal the route branch's, and the branch must hold the
    declaration. -> why, or None."""
    a = {k: v for k, v in (local or {}).items() if k.startswith(prefix)}
    b = {k: v for k, v in (branch or {}).items() if k.startswith(prefix)}
    if prefix not in b:
        return f"{ROUTE_REF}'s {LEDGER_ID} entry has no {prefix}: push the declaration first"
    diff = sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))
    return f"this checkout's {', '.join(diff)} differ from {ROUTE_REF}'s: pull the route branch" if diff else None


def seal_refusal(entry, key, want):
    """(Pure.) A seal on the route branch: entry[key] must exist and hold every field of `want` equal. -> why, or
    None."""
    got = (entry or {}).get(key)
    if not isinstance(got, dict):
        return f"{ROUTE_REF} holds no {key}: push the seal commit first"
    bad = sorted(k for k, v in want.items() if got.get(k) != v)
    return f"{key} on {ROUTE_REF} differs in {bad}" if bad else None


def kept_shas(entry):
    """(Pure.) The kept checkpoints' sha256 sealed on the route branch ({steps: sha256})."""
    k = (entry or {}).get(KEY_KEPT) or {}
    return {int(s): v["sha256"] for s, v in (k.get("checkpoints") or {}).items()}


def set_seal_value(manifest_sha, draw_sha, export_sha):
    """(Pure.) phase_scratch_tune_set's value: the manifest's, the fresh draw's and its export's sha256."""
    return {"manifest_sha256": manifest_sha, "fresh_draw_sha256": draw_sha, "fresh_export_sha256": export_sha}


def kept_seal_value(stop, stop_sha):
    """(Pure.) phase_scratch_tune_kept's value from train/stop.json: {"checkpoints": {steps: {"sha256"}},
    "stop_sha256"} (`kept_shas` and tuned_run read it)."""
    return {"checkpoints": {str(int(s)): {"sha256": v["sha256"]} for s, v in sorted(stop["kept"].items(),
                                                                                   key=lambda x: int(x[0]))},
            "stop_sha256": stop_sha}


def outcome_seal_value(read, read_sha):
    """(Pure.) phase_scratch_tune_outcome's value from read.json: `code` a plain string ("PT-go", ...), as
    scratch_fresh.tune_gate reads it; the chosen checkpoint and the read's sha256 beside."""
    code = (read.get("code") or {}).get("code")
    if not isinstance(code, str) or code not in PT_CODES:
        raise SystemExit(f"the read holds no PT code ({code!r})")
    return {"code": code, "chosen": (read.get("code") or {}).get("chosen"), "read_sha256": read_sha}


def model_seal_value(read, read_sha, kept_entry):
    """(Pure.) phase_scratch_tune_model's value, on PT-go only: the chosen checkpoint's sha256 (sealed among the
    kept), its steps and the read's sha256 (tuned_run and scratch_fresh read `sha256`). -> dict, or None on any other
    code."""
    code = read.get("code") or {}
    if code.get("code") != "PT-go":
        return None
    ch = code["chosen"]
    sha = kept_shas(kept_entry).get(int(ch))
    if not sha:
        raise SystemExit(f"the chosen checkpoint {ch} is not sealed among the kept")
    return {"sha256": sha, "steps": int(ch), "read_sha256": read_sha}


def tune_event_class(path, mode, flags, home, read_roots, write_root, models, data_root, ck_dir):
    """(Pure.) `prior_probe.open_event_class`, except that a weights file may be written under the tune folder's
    `ck/` (the EMA checkpoints and the resume state) and nowhere else."""
    k = PP.open_event_class(path, mode, flags, home, read_roots, write_root, models, data_root)
    if k == "weights-write" and isinstance(path, str):
        p, r = os.path.normpath(path), os.path.normpath(ck_dir)
        if p.startswith(r.rstrip(os.sep) + os.sep):
            return None
    return k


def tune_files_refusal(files):
    """(Pure.) The tune folder's files (relative paths): JSON anywhere; .npy under cache/, screen-ld/ and dev-row/rt/
    (T6's placed guitars); .pt under ck/; the scope page's HTML and audio under scope/; the launcher's logs and PID
    files under logs/. -> the offending files."""
    def ok(f):
        if f.startswith("logs/"):
            return f.endswith((".log", ".txt", ".pid"))
        if f.endswith(".json"):
            return True
        if f.endswith(".npy"):
            return f.startswith(("cache/", "screen-ld/", "dev-row/rt/"))
        if f.endswith(".pt"):
            return f.startswith("ck/")
        return f.startswith(SCOPE_DIR + "/")
    return sorted(f for f in files if not ok(f))


def hps_f0(power, freqs, band=PITCH_BAND, harmonics=3):
    """(Pure on lists.) One frame's f0 by the harmonic product spectrum over `harmonics`, searched in `band`. power and
    freqs: equal-length sequences (an rfft frame). -> Hz or None."""
    n = len(power)
    best, f0 = None, None
    for i in range(1, n // harmonics):
        f = freqs[i]
        if f < band[0] or f > band[1]:
            continue
        v = 1.0
        for h in range(1, harmonics + 1):
            v *= power[i * h] + 1e-30
        if best is None or v > best:
            best, f0 = v, f
    return f0


def percentile(values, pct):
    v = sorted(values)
    if not v:
        return None
    k = (len(v) - 1) * pct / 100.0
    lo, hi = int(math.floor(k)), int(math.ceil(k))
    return v[lo] + (v[hi] - v[lo]) * (k - lo)


# --- paths, JSON, the route guard (stdlib) ------------------------------------------------------------------------------

def pf_dir(data_dir=None):
    return pathlib.Path(data_dir or DATA).expanduser() / PF_SUB


def tune_dir(data_dir=None):
    return pf_dir(data_dir) / OUT_SUB


def ck_dir(data_dir=None):
    return tune_dir(data_dir) / "ck"


def fresh_draw_path(data_dir=None):
    return pf_dir(data_dir) / FRESH_DRAW_SUB


def fresh_export_path(data_dir=None):
    return pf_dir(data_dir) / FRESH_EXPORT_SUB


def write_json(path, obj):
    """A new JSON record, never overwritten."""
    return PP.write_json(path, obj)


def file_sha(path):
    return LR.file_sha(path)


def main_entry(text):
    return PP.main_entry(text)


def local_entry():
    return main_entry(LEDGER.read_text())


def git(*a):
    return subprocess.run(["git", "-C", str(REPO), *a], capture_output=True, text=True)


def on_route(files=GUARDED_FILES):
    """The route branch's `preset-ladder` entry (origin/route3-loudar after a fetch), refused unless `route_guard.check`
    holds on `files` (the pinned declaration, the pinned blobs, the sealed values unchanged), this checkout's guarded
    files are the branch's and its phase_scratch_tune* keys equal the branch's. Stdlib only (git)."""
    git("fetch", "-q", "origin", ROUTE_BRANCH)
    RG.check(files, fetch=False)
    led = git("show", f"{ROUTE_REF}:docs/dev-test-ledger.json")
    if led.returncode:
        raise SystemExit(f"{ROUTE_REF}'s ledger is not readable: {led.stderr.strip()}")
    m = main_entry(led.stdout)
    if git("diff", "--quiet", ROUTE_REF, "--", *files).returncode:
        raise SystemExit(f"this checkout's {', '.join(files)} differ from {ROUTE_REF}'s: run the pushed code")
    why = keys_refusal(local_entry(), m)
    if why:
        raise SystemExit(why)
    return m


def require_route(files=GUARDED_FILES):
    table_guard()
    return on_route(files)


def main_python():
    """The main checkout's .venv interpreter (the stream's), found from the git common dir."""
    r = git("rev-parse", "--path-format=absolute", "--git-common-dir")
    root = pathlib.Path(r.stdout.strip()).parent if r.returncode == 0 and r.stdout.strip() else REPO
    return root / ".venv" / "bin" / "python"


def free_gb(path=None):
    st = os.statvfs(str(path or pathlib.Path.home()))
    return st.f_bavail * st.f_frsize / 1e9


# --- T1: inventory, page, answers, set (main .venv; zero renders) ---------------------------------------------------------

def library_rules(data_dir):
    """The prior probe's library rules, rebuilt as `prior_probe.cmd_hours` builds them. -> (sections, rules, inputs)."""
    from learn import capture_labels as CL
    from learn import clean_di as CD
    from learn import pretrain_set as PS
    from learn import window_count as WC

    ins = PP.hours_inputs(data_dir)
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
             "held_out": held_out, "reserve": set(PS.stage_f_dis(inv)), "marked": marked,
             "hum": set(PS.HUM_SUSPECT),
             "draw": {(p["section"].rsplit("@", 1)[0], float(p["section"].rsplit("@", 1)[1])) for p in draw}}
    return secs, rules, ins


def library_candidates(secs, rules):
    """The library's sections the probe counts, by band, with each band's class; refuses a band outside revision 2's
    lists. -> {band: {"class", "sections": [...], "files": [...], "hours"}}."""
    out = {}
    for s in secs:
        if PP.section_reasons(s, rules):
            continue
        b = out.setdefault(s["band"], {"class": band_class(s["band"]), "sections": [], "files": set(), "hours": 0.0})
        b["sections"].append(s)
        b["files"].add(s["di"])
        b["hours"] += (float(s["end_s"]) - float(s["start_s"])) / 3600
    bad = sorted(b for b, v in out.items() if v["class"] is None)
    if bad:
        raise SystemExit(f"library bands outside revision 2's lists: {bad} (the library changed: stop, to the "
                         "orchestrator)")
    for v in out.values():
        v["files"] = sorted(v["files"])
    return out


def stored_scope():
    """The stored DI-scope verdicts (di_scope's page): {di: verdict}."""
    from learn import di_scope as DS

    v = DS.verdicts()
    return dict((v or {}).get("verdicts") or {})


def strobe_meka_rows(data_dir):
    """T0's admitted Strobe and MekaPhil DI files as clean_di inventory rows (id, path, band, session_dir, own)."""
    data = pathlib.Path(data_dir).expanduser()
    v = json.loads((data / "learn/trusted-data/t0/verified.json").read_text())
    rows = []
    for d in sorted(v["intake_admitted"]):
        rec = v["intake_dis"][d]
        if rec.get("band") not in STROBE_MEKA:
            continue
        src, rest = d.split("/", 1)
        if src != "cambridge-new":
            raise SystemExit(f"{tag(d)}: an admitted {rec['band']} DI outside cambridge-new")
        path = data / "references/datasets-cambridge-new" / rest
        rows.append({"id": d, "path": str(path), "band": rec["band"], "source": "cambridge-new",
                     "session_dir": str(path.parent), "own": [], "split": "library", "training_ok": True,
                     "heard": rec.get("heard")})
    return rows


def egdb_rows(data_dir):
    data = pathlib.Path(data_dir).expanduser()
    man = json.loads((data / "references/datasets-egdb/manifest.json").read_text())
    return [{"id": f"egdb/{f}", "path": str(data / "references/datasets-egdb/audio_DI" / f), "band": EGDB_BAND,
             "source": "egdb", "session_dir": None, "own": [], "split": "library", "training_ok": True,
             "sha256": man["files"][f]["sha256"], "seconds": man["files"][f]["seconds"]} for f in sorted(man["files"])]


def screened(rows, sdir, dry):
    """clean_di's section screen (`screen_session`, the library's own) on the rows into `sdir` (skipped under --dry),
    then the library's manifest rule (`manifest_rows`: clean, disjoint). -> ({di: [start_s of clean disjoint]},
    {di: screen file sha256})."""
    from learn import clean_di as CD

    if dry:
        return None, None
    sdir.mkdir(parents=True, exist_ok=True)
    done = {p.stem for p in sdir.glob("*.json") if json.loads(p.read_text()).get("schema") == CD.SCREEN_SCHEMA}
    groups = {}
    for r in rows:
        groups.setdefault(r.get("session_dir") or r["id"], []).append(r)
    for k in sorted(groups):
        CD.screen_session(groups[k], done, out_dir=sdir)
    screens, shas = {}, {}
    for r in rows:
        p = sdir / f"{CD._key(r)}.json"
        d = json.loads(p.read_text())
        if d["track"].get("hum_amendment") != CD.HUM_AMENDMENT:
            raise SystemExit(f"{p.name}: not under amendment 3's hum rule")
        screens[r["path"]] = d
        shas[r["id"]] = file_sha(p)
    secs = CD.manifest_rows({"dis": rows}, screens)
    out = {r["id"]: [] for r in rows}
    for s in secs:
        if s["clean"] and s["disjoint"]:
            out[s["di"]].append(float(s["start_s"]))
    return {k: sorted(v) for k, v in out.items()}, shas


def low_pitch(path):
    """A file's low pitch: its playing frames' HPS f0 (4,096-sample frames at 48 kHz, hop 2,048), the 10th
    percentile. -> Hz or None."""
    import numpy as np

    from learn import clean_di as CD

    x, sr = CD.load_native(path)
    y = CD.resample(x, sr, SR)
    n, hop = 4096, 2048
    if len(y) < n:
        return None
    frames = np.lib.stride_tricks.sliding_window_view(y, n)[::hop]
    w = np.hanning(n)
    rms = np.sqrt((frames ** 2).mean(1)) + 1e-12
    db = 20 * np.log10(rms)
    play = db >= db.max() - CD.PLAY_DB
    freqs = np.fft.rfftfreq(n, 1 / SR)
    f0s = []
    for fr in frames[play]:
        pw = np.abs(np.fft.rfft(fr * w)) ** 2
        f = hps_f0(pw.tolist(), freqs.tolist())
        if f is not None:
            f0s.append(f)
    return percentile(f0s, PITCH_PCT)


def goat_screen(data_dir, items):
    """5C's measure on each kept GOAT item (`clean_di.measure_di` with `section_flags`), from the zip. -> {item:
    {"rows", "seconds", "member_sha256"}}."""
    import io
    import zipfile

    import soundfile as sf

    from learn import clean_di as CD
    from learn import pipeline_fix as P

    zp = pathlib.Path(data_dir).expanduser() / "references/datasets-goat/_zips/GOAT.zip"
    out = {}
    with zipfile.ZipFile(zp) as z:
        meta = {m["item"]: m for m in P.goat_items_from(z)}
        for it in items:
            raw = z.read(P.goat_member(it, meta[it]["di_audio_path"]))
            x, sr = sf.read(io.BytesIO(raw), dtype="float64", always_2d=True)
            x = x.mean(1)
            f, fs = CD.floor_spectrum(CD.resample(x, sr, CD.SR))
            votes = {k: [v] for k, v in ({mm: CD.line_count(f, fs, mm) for mm in CD.MAINS} if fs is not None
                                         else {}).items()}
            track, rows = CD.measure_di(x, sr, CD.session_mains(votes))
            keep = []
            for r in rows:
                rr = {k: r.get(k) for k in ("start_s", "passes_activity", "clip_runs", "dropouts", "hard_cuts")}
                rr["flags"] = CD.section_flags(r, track)[0] if r.get("passes_activity") else []
                keep.append(rr)
            out[it] = {"rows": keep, "seconds": track["seconds"], "member": P.goat_member(it, meta[it]["di_audio_path"]),
                       "member_sha256": PP.sha256_bytes(raw), "sr": sr}
    return out


def cmd_inventory(a):
    """T1's counts under the coded rules (zero renders): the library by band and class, the pool's hours (the fresh
    side's source, never trained), Strobe and MekaPhil and EGDB through the library's section screen, EGDB's low
    pitch and D2's sample, GOAT by tuning (D3) through 5C's screen, and the training side's cards (the scope question
    only). -> PF/fs/tune/inventory.json (printed only with --dry; --dry runs no screen)."""
    require_route() if not a.dry else table_guard()
    d = tune_dir(a.data_dir)
    if not a.dry and (d / "inventory.json").exists():
        raise SystemExit(f"{d / 'inventory.json'} exists: never overwritten")
    secs, rules, ins = library_rules(a.data_dir)
    lib = library_candidates(secs, rules)
    scope = stored_scope()
    pool = json.loads((pathlib.Path(a.data_dir).expanduser() / "learn/clean-crunch-pool/sections.json").read_text())
    pool_clean = [s for s in pool["sections"] if s.get("clean") and s.get("disjoint")]
    pool_h = {}
    for s in pool_clean:
        pool_h[s["band"]] = pool_h.get(s["band"], 0.0) + (float(s["end_s"]) - float(s["start_s"])) / 3600
    sm = strobe_meka_rows(a.data_dir)
    eg = egdb_rows(a.data_dir)
    sm_secs, sm_shas = screened(sm, d / "screen", a.dry)
    eg_secs, eg_shas = screened(eg, d / "screen", a.dry)
    pitch = None if a.dry else {r["id"]: low_pitch(r["path"]) for r in eg}
    sample = None if a.dry else egdb_sample(pitch)
    goat_items = json.loads((pf_dir(a.data_dir) / "goat/units.json").read_text())["items"]
    drawn = set(PP.drawn_goat_items(json.loads(ins["draw"].read_text())["parts"]))
    gkeep, gwhy = goat_keep(goat_items, drawn)
    gscreen = None if a.dry else goat_screen(a.data_dir, gkeep)
    gsecs = None if gscreen is None else {it: goat_sections(v["rows"]) for it, v in gscreen.items()}
    cards = []
    for b in NEVER_MOVED:
        for f in (lib.get(b) or {}).get("files", []):
            if f not in scope:
                st = min(float(s["start_s"]) for s in lib[b]["sections"] if s["di"] == f)
                cards.append({"di": f, "kind": "library", "band": b, "path": next(
                    s["path"] for s in lib[b]["sections"] if s["di"] == f), "start": st})
    if sm_secs is not None:
        for r in sm:
            if sm_secs[r["id"]]:
                cards.append({"di": r["id"], "kind": "strobe-meka", "band": r["band"], "path": r["path"],
                              "start": sm_secs[r["id"]][0]})
    if sample is not None:
        for f in sample:
            r = next(x for x in eg if x["id"] == f)
            if eg_secs[f]:
                cards.append({"di": f, "kind": "egdb", "band": EGDB_BAND, "path": r["path"], "start": eg_secs[f][0]})
    out = {"plan": PLAN, "ledger": f"{LEDGER_ID} {KEY}", "dry": bool(a.dry),
           "library": {b: {"class": v["class"], "files": v["files"], "sections": len(v["sections"]),
                           "hours": v["hours"], "heard": {f: scope.get(f) for f in v["files"]}}
                       for b, v in sorted(lib.items())},
           "pool": {"hours": sum(pool_h.values()), "by_band": pool_h, "sections": len(pool_clean),
                    "status": "the fresh side's source (released sessions); never trained here"},
           "strobe_meka": {"files": [r["id"] for r in sm], "sections": sm_secs, "screen_sha256": sm_shas},
           "egdb": {"files": len(eg), "sections": eg_secs, "screen_sha256": eg_shas, "low_pitch_hz": pitch,
                    "sample": sample, "rule": egdb_sample.__doc__.split(".")[0]},
           "goat": {"kept": gkeep, "excluded": gwhy, "sections": gsecs,
                    "screen": None if gscreen is None else {it: {k: v[k] for k in ("seconds", "member",
                                                                                   "member_sha256", "sr")}
                                                            for it, v in gscreen.items()},
                    "rows": None if gscreen is None else {it: v["rows"] for it, v in gscreen.items()}},
           "cards": cards, "inputs_sha256": {k: file_sha(v) for k, v in ins.items() if v.is_file()},
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    hours = {"library_by_class": {}, "strobe_meka": None, "egdb": None, "goat": None}
    for v in lib.values():
        hours["library_by_class"][v["class"]] = hours["library_by_class"].get(v["class"], 0.0) + v["hours"]
    if sm_secs is not None:
        hours["strobe_meka"] = sum(len(v) for v in sm_secs.values()) * 10 / 3600
        hours["egdb"] = sum(len(v) for v in eg_secs.values()) * 10 / 3600
        hours["goat"] = sum(len(v) for v in gsecs.values()) * 10 / 3600
    out["hours"] = hours
    print(json.dumps({"library": {b: (v["class"], len(v["files"]), round(v["hours"], 3)) for b, v in sorted(lib.items())},
                      "hours": hours, "pool_hours": round(out["pool"]["hours"], 3), "goat_kept": len(gkeep),
                      "cards": len(cards), "unheard_never_moved": sum(c["kind"] == "library" for c in cards)},
                     indent=1, default=str))
    if a.dry:
        print("INVENTORY DRY: nothing written; no screen ran")
        return
    write_json(d / "inventory.json", out)
    print(f"INVENTORY DONE: {d / 'inventory.json'}")


def scope_ids(cards):
    """(Pure.) The training side's scope cards in a seeded order with their ids and build (di_scope's rules, this
    page's seed)."""
    order = sorted(c["di"] for c in cards)
    random.Random(f"{SEED}|scope").shuffle(order)
    ids = ["t" + hashlib.sha256(f"{SEED}|{di}".encode()).hexdigest()[:10] for di in order]
    return order, ids, hashlib.sha256(json.dumps(ids).encode()).hexdigest()[:12]


def cmd_page(a):
    """The training side's scope page (`di_scope.page_html`: Keep, too low or too metal, processed, not sure; only Keep
    stays in), 10 s of each card's DI from its first clean section, levelled -> PF/fs/tune/scope/page.html, key.json.
    Refuses over an existing key."""
    require_route()
    import soundfile as sf

    from learn import build_data_review as BDR
    from learn import clean_di as CD
    from learn import di_scope as DS
    from learn import scope_page as SP

    out = tune_dir(a.data_dir) / SCOPE_DIR
    if (out / "key.json").exists():
        raise SystemExit(f"{out / 'key.json'} exists: a rebuild hides the stored answers")
    inv = json.loads((tune_dir(a.data_dir) / "inventory.json").read_text())
    cards = {c["di"]: c for c in inv["cards"]}
    order, ids, build = scope_ids(inv["cards"])
    out.mkdir(parents=True, exist_ok=True)
    items, clips = [], {}
    for di, cid in zip(order, ids):
        c = cards[di]
        y, sr = sf.read(c["path"], always_2d=True)
        y = y.mean(1)
        if sr != BDR.SR:
            y = CD.resample(y, sr, BDR.SR)
        s0 = int(c["start"] * BDR.SR)
        y = y[s0:s0 + int(10.0 * BDR.SR)]
        y, gain, _, cut = BDR.level_clip(y)
        clips[cid] = SP.encode(y, out / "aac-cache")
        items.append({"id": cid, "di": di, "kind": c["kind"], "band": c["band"], "start": c["start"],
                      "gain_db": gain, "peak_cut_db": cut})
    page = DS.page_html(ids, clips, build)
    head = page.split('<script id="clips"')[0]
    shown = DS.leaks(page) + [w for w in SCOPE_LEAK_WORDS if w in head]
    if shown:
        raise SystemExit(f"the page names {shown}")
    (out / "page.html").write_text(page)
    write_json(out / "key.json", {"page": "tune-scope", "build": build, "seed": SEED, "items": items,
                                  "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    print(f"TUNE SCOPE PAGE {len(items)} cards, build {build} -> {out / 'page.html'}")


def cmd_answers(a):
    """The page's stored answers -> PF/fs/tune/scope/scope.json ({di: verdict}); a later sitting only adds answers."""
    require_route()
    from learn import di_scope as DS
    from learn import ear_eat as EE

    d = tune_dir(a.data_dir) / SCOPE_DIR
    key = json.loads((d / "key.json").read_text())
    ex = EE.stored_answers(pathlib.Path(a.store).read_text())
    if ex.get("build") != key["build"]:
        raise SystemExit(f"{a.store}: build {ex.get('build')}, this page's is {key['build']}")
    got = DS.di_verdicts(ex.get("answers") or {}, key["items"])
    vp = d / "scope.json"
    if vp.exists():
        got = DS.merged_verdicts(json.loads(vp.read_text()), got, key["build"])
        vp.rename(d / f"scope-{time.strftime('%Y%m%d-%H%M%S')}.json")
    write_json(vp, {"page": "tune-scope", "build": key["build"], "verdicts": got, "answered": len(got),
                    "cards": len(key["items"]), "complete": len(got) == len(key["items"]),
                    "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    print(f"TUNE SCOPE ANSWERS: {len(got)} of {len(key['items'])}")


def section_audio_48k(row, cache=None):
    """One manifest row's audio, float32 at 48 kHz: a 10-s training section (wav: `pretrain_set.section_audio` less
    its 0.25 s; GOAT: the zip member resampled by `clean_di.resample`), or a draw part's whole 492,000-sample DI section
    (val)."""
    import io
    import zipfile

    import numpy as np
    import soundfile as sf

    from learn import clean_di as CD
    from learn import pretrain_set as PS

    if row["load"] == "wav":
        x = np.asarray(PS.section_audio(row["path"], row["start_s"]), np.float32)[TRIM_N:TRIM_N + SEC_N]
    elif row["load"] == "part":
        x = np.asarray(PS.section_audio(row["path"], row["start_s"]), np.float32)
    elif row["load"] == "goat":
        cache = {} if cache is None else cache
        if cache.get("item") != row["member"]:
            with zipfile.ZipFile(row["zip"]) as z:
                raw = z.read(row["member"])
            if PP.sha256_bytes(raw) != row["member_sha256"]:
                raise SystemExit(f"{row['id']}: the zip member is not the inventory's")
            y, sr = sf.read(io.BytesIO(raw), dtype="float64", always_2d=True)
            cache.clear()
            cache.update(item=row["member"], y=CD.resample(y.mean(1), sr, SR))
        lo = int(round(row["start_s"] * SR))
        x = np.asarray(cache["y"][lo:lo + SEC_N], np.float32)
    else:
        raise SystemExit(f"{row['id']}: no loader {row['load']!r}")
    want = PART_N if row["load"] == "part" else SEC_N
    if len(x) != want or not np.isfinite(x).all():
        raise SystemExit(f"{row['id']}: {len(x)} samples or non-finite")
    return x


def cmd_set(a):
    """The training manifest (T1): every training section by the coded rules, with the val sets, each row's 48-kHz
    float32 sha256 -> PF/fs/tune/manifest.json; its sha256 and the fresh draw's go to the route branch as
    phase_scratch_tune_set before any training step. Refuses without the fresh draw, a complete scope page, or with
    3 or more EGDB marks (to the user). EGDB is out of run 1 (phase_scratch_tune_egdb_out): no EGDB row, no EGDB
    card asked."""
    m = require_route()
    import numpy as np

    from learn import fresh_world as FW
    from learn import note_replay as NR

    d = tune_dir(a.data_dir)
    if (d / "manifest.json").exists():
        raise SystemExit(f"{d / 'manifest.json'} exists: never overwritten")
    fp, ep = fresh_draw_path(a.data_dir), fresh_export_path(a.data_dir)
    fdraw = json.loads(fp.read_text()) if fp.exists() else None
    export = json.loads(ep.read_text()) if ep.exists() else None
    fb = fresh_bands(fdraw)
    why = fresh_seal_refusal(m, file_sha(fp), file_sha(ep) if ep.exists() else None) or \
        export_refusal(export, fdraw, file_sha(fp))
    if why:
        raise SystemExit(why)
    forbidden = forbidden_bands(fb + list(export["bands"]))
    inv = json.loads((d / "inventory.json").read_text())
    if inv.get("dry"):
        raise SystemExit("inventory.json is a dry record")
    sc = json.loads((d / SCOPE_DIR / "scope.json").read_text())
    if not sc.get("complete"):
        raise SystemExit(f"the scope page holds {sc.get('answered')} of {sc.get('cards')} answers: wait for the sitting")
    heard = dict(stored_scope())
    heard.update(fresh_scope(fdraw))
    heard.update(sc["verdicts"])
    eg = {"status": EGDB_STATUS, "files": inv["egdb"]["files"],
          "clean_sections": sum(len(v) for v in (inv["egdb"]["sections"] or {}).values())}
    secs, rules, ins = library_rules(a.data_dir)
    rows, left = [], {}

    def add(r):
        r["id"] = tag(f"{r['di']}@{r['start_s']:.1f}")
        r["band_tag"], r["di_tag"] = tag(r["band"]), tag(r["di"])
        rows.append(r)
    for s in secs:
        why = library_reasons(s, PP.section_reasons(s, rules), forbidden, heard)
        if why:
            first = why[0]
            left[first] = left.get(first, 0) + 1
            continue
        add({"source": "library", "origin": s["source"], "band": s["band"], "di": s["di"], "path": s["path"],
             "start_s": float(s["start_s"]), "load": "wav"})
    sm = {r["id"]: r for r in strobe_meka_rows(a.data_dir)}
    for di, starts in sorted((inv["strobe_meka"]["sections"] or {}).items()):
        r = sm[di]
        if band_key(r["band"]) in forbidden or heard.get(di) != KEEP_VERDICT:
            left["strobe-meka: forbidden band or no keep"] = left.get("strobe-meka: forbidden band or no keep", 0) + 1
            continue
        for st in starts:
            add({"source": "library", "origin": "strobe-meka", "band": r["band"], "di": di, "path": r["path"],
                 "start_s": float(st), "load": "wav"})
    zp = str(pathlib.Path(a.data_dir).expanduser() / "references/datasets-goat/_zips/GOAT.zip")
    for it, starts in sorted((inv["goat"]["sections"] or {}).items()):
        g = inv["goat"]["screen"][it]
        for st in starts:
            add({"source": "goat", "origin": "goat", "band": GOAT_BAND, "di": f"goat/{it}", "zip": zp,
                 "member": g["member"], "member_sha256": g["member_sha256"], "start_s": float(st), "load": "goat"})
    bad = manifest_refusal(rows, forbidden)
    if bad:
        raise SystemExit(f"{len(bad)} manifest rows in a forbidden band or source: {bad[:5]}")
    hits = export_hits(rows, export) + sorted(str(r["id"]) for r in rows if FW.training_refusal(
        band=r["band"], di=r["di"], path=r.get("path"), export=export))
    if hits:
        raise SystemExit(f"{len(hits)} manifest rows the fresh export refuses: {hits[:5]}")
    draw = json.loads(ins["draw"].read_text())
    sd = NR.Stored()
    val = []
    for p in draw["parts"]:
        kind = "dev" if p["set"] in DEV_SETS else "goat" if p["set"] == "goat" else None
        if kind is None:
            continue
        prt = sd.units[(p["set"], p["unit"], p["amp"])]["prt"]
        key = (prt["di_path"], float(prt["start_s"]))
        if any((v["path"], v["start_s"]) == key for v in val):
            continue
        val.append({"id": tag(f"val|{prt['di_path']}@{float(prt['start_s']):.3f}"), "val": kind, "band": "val",
                    "cluster_tag": tag(p["cluster"]), "path": prt["di_path"], "start_s": float(prt["start_s"]),
                    "load": "part"})
    cache = {}
    for r in rows + val:
        r["sha256"] = PP.sha256_bytes(np.ascontiguousarray(section_audio_48k(r, cache), np.float32).tobytes())
    tr_crops = [(r["id"], k) for r in rows for k in range(CROPS_PER_SECTION)]
    sample = sorted(random.Random(f"{SEED}|val-train").sample(tr_crops, min(VAL_TRAIN_N, len(tr_crops))))
    out = {"plan": PLAN, "ledger": f"{LEDGER_ID} {KEY}", "seed": SEED, "fresh_draw_sha256": file_sha(fp),
           "fresh_export_sha256": file_sha(ep),
           "fresh_bands": [tag(b) for b in fb], "forbidden_keys": sorted(forbidden), "scope_sha256":
           file_sha(d / SCOPE_DIR / "scope.json"), "inventory_sha256": file_sha(d / "inventory.json"),
           "egdb": eg, "left_out": left, "mix": MIX, "crop": CROP, "crops_per_section": CROPS_PER_SECTION,
           "val_crops_per_part": VAL_CROPS_PER_PART, "rows": rows, "val": val, "val_train": sample,
           "counts": {s: {"sections": sum(r["source"] == s for r in rows),
                          "files": len({r["di"] for r in rows if r["source"] == s}),
                          "bands": len({r["band"] for r in rows if r["source"] == s}),
                          "hours": sum(r["source"] == s for r in rows) * 10 / 3600} for s in SOURCES},
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    p = write_json(d / "manifest.json", out)
    print(json.dumps(out["counts"], indent=1))
    print(f"SET DONE: manifest sha256 {file_sha(p)}, fresh draw sha256 {out['fresh_draw_sha256']}, export sha256 "
          f"{out['fresh_export_sha256']} -> push {KEY_SET} on {ROUTE_BRANCH}:")
    print(json.dumps(set_seal_value(file_sha(p), out["fresh_draw_sha256"], out["fresh_export_sha256"])))


def set_seal(data_dir):
    """The route branch's KEY_SET against the manifest and the fresh draw on disk. -> (branch entry, manifest)."""
    m = require_route()
    d = tune_dir(data_dir)
    mp, fp, ep = d / "manifest.json", fresh_draw_path(data_dir), fresh_export_path(data_dir)
    man = json.loads(mp.read_text())
    dsha, esha = file_sha(fp), (file_sha(ep) if ep.exists() else None)
    why = seal_refusal(m, KEY_SET, set_seal_value(file_sha(mp), dsha, esha)) or fresh_seal_refusal(m, dsha, esha)
    if why:
        raise SystemExit(why)
    if man["fresh_draw_sha256"] != dsha or man.get("fresh_export_sha256") != esha:
        raise SystemExit("the fresh draw or its export changed since the manifest")
    fdraw, export = json.loads(fp.read_text()), json.loads(ep.read_text())
    why = export_refusal(export, fdraw, dsha)
    if why:
        raise SystemExit(why)
    bad = manifest_refusal(man["rows"], forbidden_bands(fresh_bands(fdraw) + list(export["bands"])))
    bad += export_hits(man["rows"], export)
    if bad:
        raise SystemExit(f"{len(bad)} manifest rows in a forbidden band or refused by the fresh export: {bad[:5]}")
    return m, man


def cmd_stream(a):
    """(Internal, main .venv.) The sealed manifest's sections to stdout for $LV's cache and equiv: per section a JSON
    header line ({"id", "n", "sha256"}) and its float32 samples; each sha256 checked against the manifest first."""
    import numpy as np

    set_seal(a.data_dir)
    man = json.loads((tune_dir(a.data_dir) / "manifest.json").read_text())
    rows = man["rows"] + man["val"]
    if a.only:
        want = set(a.only.split(","))
        rows = [r for r in rows if r["id"] in want]
    out, cache = sys.stdout.buffer, {}
    sys.stdout = sys.stderr                    # any print below goes to stderr: stdout carries only the frames
    for r in rows:
        x = np.ascontiguousarray(section_audio_48k(r, cache), np.float32)
        b = x.tobytes()
        if PP.sha256_bytes(b) != r["sha256"]:
            raise SystemExit(f"{r['id']}: the audio is not the manifest's")
        out.write((json.dumps({"id": r["id"], "n": len(x), "sha256": r["sha256"]}) + "\n").encode())
        out.write(b)
        out.flush()
    out.write(b'{"end": true}\n')
    out.flush()


# --- T2-T4: LOUDAR ($LV; torch inside) ----------------------------------------------------------------------------------

class TuneAudit(PP.Audit):
    """The probe's file rule for the tune's commands: writes only under PF/fs/tune/, weights only under its ck/."""

    def __init__(self, code, models, out_dir, data_root):
        super().__init__(code, models, out_dir, data_root)
        self.ck = str(pathlib.Path(out_dir).resolve() / "ck")

    def hook(self, event, args):
        if event != "open":
            return
        try:
            path = args[0]
            if isinstance(path, bytes):
                path = path.decode(errors="replace")
            if isinstance(path, str):
                path = os.path.abspath(path)
            k = tune_event_class(path, args[1] if len(args) > 1 else None, args[2] if len(args) > 2 else None,
                                 *self.args, self.ck)
            if k and len(self.events[k]) < 50 and path not in self.events[k]:
                self.events[k].append(path)
        except Exception:
            pass


def stream_sections(a, only=None):
    """The main .venv's `stream` as a child process: yields (id, sha256, float32 array) for each section, each sha256
    checked here again."""
    import numpy as np

    cmd = [str(a.main_python), "-m", "learn.prior_tune", "stream", "--data-dir", str(a.data_dir)]
    if only:
        cmd += ["--only", ",".join(only)]
    pr = subprocess.Popen(cmd, cwd=str(REPO), stdout=subprocess.PIPE)
    try:
        while True:
            line = pr.stdout.readline()
            if not line:
                raise SystemExit("the stream ended without its end line")
            h = json.loads(line)
            if h.get("end"):
                break
            b = pr.stdout.read(4 * h["n"])
            if PP.sha256_bytes(b) != h["sha256"]:
                raise SystemExit(f"{h['id']}: the streamed audio is not the manifest's")
            yield h["id"], h["sha256"], np.frombuffer(b, np.float32).copy()
    finally:
        pr.stdout.close()
        if pr.wait() != 0:
            raise SystemExit(f"the stream exited {pr.returncode}")


def setup_lv(a, need_mps=True):
    """The environment, the pins (prior_probe's LOUDAR_FILES and LOUDAR_FUNCS, the running functions the pinned
    file's), LOUDAR's training config with the tune's settings, the FM instance, the network with the released EMA
    weights (CPU, training mode), Trainer, the Recorder. -> a dict (prior_probe's keys)."""
    import copy

    sys.dont_write_bytecode = True
    if os.environ.get("PYTORCH_ENABLE_MPS_FALLBACK"):
        raise SystemExit("PYTORCH_ENABLE_MPS_FALLBACK is set: unset it")
    d = tune_dir(a.data_dir)
    audit = TuneAudit(a.code, a.models, d, a.data_dir)
    ck_path = PP.checkpoint_path(a.models)
    src = pathlib.Path(a.code).expanduser() / "src"
    fshas, qshas = PP.loudar_shas(src)
    anomaly = [w for w in [PP.checkpoint_refusal(ck_path)] if w] + PP.pin_refusals(fshas, qshas)
    if anomaly:
        raise SystemExit(f"PT-anomaly: {anomaly}")
    LR.set_env(a.models)
    import torch

    import omegaconf
    why = LR.version_refusal(torch.__version__, omegaconf.__version__)
    if why:
        raise SystemExit(why)
    if need_mps and not torch.backends.mps.is_available():
        raise SystemExit("MPS is not available")
    torch.set_num_threads(PP.THREADS)
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))
    import hydra
    from omegaconf import OmegaConf

    args, defaults = PP.compose_args(src)
    why = PP.config_refusal(OmegaConf.to_container(args, resolve=True))
    if why:
        raise SystemExit(why)
    targs = copy.deepcopy(args)
    targs.exp.optimizer.lr = LR_PEAK
    targs.exp.ema_rate = EMA_RATE
    T = PP.import_trainer()
    from diff_params.diffusion_latent import FM, Diffusion
    from utils.normalization import apply_RMS_normalization

    live = {("training/trainer.py", "Trainer.train_step"): T.Trainer.train_step,
            ("training/trainer.py", "Trainer.update_ema"): T.Trainer.update_ema,
            ("training/trainer.py", "Trainer.get_batch"): T.Trainer.get_batch,
            ("diff_params/diffusion_latent.py", "FM.loss_fn"): FM.loss_fn,
            ("diff_params/diffusion_latent.py", "FM.prepare_train_preconditioning"): FM.prepare_train_preconditioning,
            ("diff_params/diffusion_latent.py", "FM.sample_time_training"): FM.sample_time_training,
            ("diff_params/diffusion_latent.py", "FM.sample_prior"): FM.sample_prior,
            ("diff_params/diffusion_latent.py", "FM.transform_fwd"): FM.transform_fwd,
            ("diff_params/diffusion_latent.py", "Diffusion.transform_fwd"): Diffusion.transform_fwd,
            ("utils/normalization.py", "apply_RMS_normalization"): apply_RMS_normalization,
            ("utils/normalization.py", "compute_log_rms_gated_max"):
                sys.modules["utils.normalization"].compute_log_rms_gated_max}
    for (f, q), fn in live.items():
        co = fn.__code__
        want = PP.function_source((src / f).read_text(), q)[1]
        if pathlib.Path(co.co_filename).resolve() != (src / f).resolve() or co.co_firstlineno != want:
            raise SystemExit(f"PT-anomaly: {f} {q}: the running function is not the pinned file's")
    dp = hydra.utils.instantiate(args.diff_params)
    if type(dp) is not FM:
        raise SystemExit(f"diff_params is {type(dp).__name__}, not FM")
    if getattr(dp, "latent_max_std", None) is not None:
        raise SystemExit("diff_params normalises latents (latent_max_std): the cached path assumes it does not")
    net = hydra.utils.instantiate(args.network)
    manifest = json.loads((pathlib.Path(a.models).expanduser() / "manifest.json").read_text())
    ema, ck = LR.load_checkpoint(ck_path, manifest)
    net.load_state_dict(ema)
    del ema
    net = net.to("cpu")
    rec = PP.Recorder(torch, dp, FM)
    rec.install()
    saver = torch.save
    ckd = ck_dir(a.data_dir).resolve()

    def guarded_save(obj, f, *x, **k):
        p = pathlib.Path(f).resolve()
        if not str(p).startswith(str(ckd) + os.sep):
            raise RuntimeError(f"the tune writes weights only under {ckd}")
        return saver(obj, f, *x, **k)
    torch.save = guarded_save
    return {"torch": torch, "hydra": hydra, "args": targs, "released_args": args, "defaults": defaults, "T": T,
            "FM": FM, "dp": dp, "base": net, "rms": apply_RMS_normalization, "rec": rec, "audit": audit,
            "checkpoint": ck, "file_sha256": fshas, "func_sha256": {f"{f} {q}": s for (f, q), s in qshas.items()},
            "dir": d, "save": guarded_save}


def cached_mode(m, on=True):
    """`transform_fwd` as the identity on the FM instance (the batch is already latents), or LOUDAR's own again."""
    m["dp"].__dict__.pop("transform_fwd", None)
    if on:
        m["dp"].transform_fwd = lambda x: x


class NoEncoder:
    """For prior_probe.train_once on cached latents: the encoder is never called (transform_fwd is the identity)."""
    last = None

    def use(self, *_a, **_k):
        self.last = None


def normalise(m, x):
    """LOUDAR's own -18 dB gated RMS on one crop (as GuitarFxIterable)."""
    return m["rms"](x.clone().unsqueeze(0).unsqueeze(0), RMS_norm=RMS_DB, use_gate=True).squeeze().contiguous()


def guard_lv(a):
    """The route branch, the seal, one MPS job. -> (branch entry, manifest)."""
    m, man = set_seal(a.data_dir)
    st = PP.machine_state()
    if st["torch"]:
        raise SystemExit(f"another torch or MPS process runs ({st['pids']['torch']}): never two MPS jobs")
    return m, man, st


def cache_paths(data_dir):
    c = tune_dir(data_dir) / "cache"
    return c, c / "cache.json"


def cmd_cache(a):
    """T2: every crop of the sealed manifest (CROPS_PER_SECTION a section, VAL_CROPS_PER_PART a val part), LOUDAR's
    -18 dB rule, encoded once on MPS (the first batch also on the CPU, within 1e-3), latents in chunk files ->
    PF/fs/tune/cache/ and cache.json (each crop's source tag, section, offset, audio and latent sha256)."""
    _, man, before = guard_lv(a)
    cdir, cj = cache_paths(a.data_dir)
    if cj.exists() or cdir.exists():
        raise SystemExit(f"{cdir} exists: never overwritten")
    m = setup_lv(a)
    torch = m["torch"]
    import copy

    import numpy as np

    ae_cpu = m["dp"].autoencoder
    ae_mps = copy.deepcopy(ae_cpu).to("mps")
    m["dp"].autoencoder = ae_mps
    by_id = {r["id"]: r for r in man["rows"] + man["val"]}
    cdir.mkdir(parents=True)
    crops, buf, chunks, pending = [], [], {}, []
    shape, enc_check = None, None
    done_sections = 0
    t0 = time.time()

    def flush(final=False):
        nonlocal shape
        while len(buf) >= CHUNK or (final and buf):
            part, rest = buf[:CHUNK], buf[CHUNK:]
            arr = np.stack(part).astype(np.float32)
            k = len(chunks)
            name = f"latents-{k:03d}.npy"
            np.save(cdir / name, arr)
            chunks[name] = {"sha256": file_sha(cdir / name), "n": len(part), "shape": list(arr.shape)}
            shape = list(arr.shape[1:])
            buf[:] = rest

    def encode(batch):
        nonlocal enc_check
        xs = torch.stack([b[1] for b in batch])
        with torch.no_grad():
            z = m["dp"].transform_fwd(xs.to("mps")).detach().to("cpu")
            if enc_check is None:
                m["dp"].autoencoder = ae_cpu
                zc = m["dp"].transform_fwd(xs).detach()
                m["dp"].autoencoder = ae_mps
                enc_check = PP.rel(float(torch.linalg.vector_norm((z - zc).double())),
                                   float(torch.linalg.vector_norm(zc.double())))
                if enc_check > PP.TOL["encoder"]:
                    raise SystemExit(f"PT-anomaly: MPS latents {enc_check:.2e} off the CPU's")
        if not torch.isfinite(z).all():
            raise SystemExit("PT-anomaly: a non-finite latent")
        for (meta, _), zi in zip(batch, z):
            meta["latent_sha256"] = PP.sha256_bytes(np.ascontiguousarray(zi.numpy(), np.float32).tobytes())
            meta["i"] = len(crops)
            meta["chunk"], meta["row"] = f"latents-{len(crops) // CHUNK:03d}.npy", len(crops) % CHUNK
            buf.append(zi.numpy())
            crops.append(meta)
            flush()
    for sid, sha, x in stream_sections(a):
        r = by_id[sid]
        k = VAL_CROPS_PER_PART if r.get("val") else CROPS_PER_SECTION
        for j, off in enumerate(crop_offsets(len(x), k)):
            seg = torch.from_numpy(x[off:off + CROP].copy())
            y = normalise(m, seg)
            if not torch.isfinite(y).all():
                raise SystemExit(f"{sid}: a non-finite normalised crop")
            meta = {"section": sid, "k": j, "offset": off,
                    "source": r.get("source") or "val", "val": r.get("val"), "origin": r.get("origin"),
                    "band_tag": r.get("band_tag"), "di_tag": r.get("di_tag") or r.get("cluster_tag"),
                    "audio_sha256": PP.sha256_bytes(np.ascontiguousarray(seg.numpy(), np.float32).tobytes())}
            pending.append((meta, y))
            if len(pending) == 8:
                encode(pending)
                pending = []
        done_sections += 1
        if done_sections % 100 == 0:
            print(f"cache: {done_sections} sections, {len(crops)} crops, {time.time() - t0:.0f} s", flush=True)
    if pending:
        encode(pending)
    flush(final=True)
    anomaly = m["audit"].anomalies()
    files = [str(p.relative_to(m["dir"])) for p in m["dir"].rglob("*") if p.is_file()]
    anomaly += [f"{f}: not an allowed tune file" for f in tune_files_refusal(files)]
    write_json(cj, {"plan": PLAN, "ledger": f"{LEDGER_ID} {KEY}", "manifest_sha256": file_sha(tune_dir(a.data_dir) /
                                                                                              "manifest.json"),
                    "crop": CROP, "latent_shape": shape, "encoder_mps_vs_cpu": enc_check, "chunks": chunks,
                    "crops": crops, "seconds": time.time() - t0, "machine_before": before,
                    "machine_after": PP.machine_state(), "anomaly": anomaly, "file_events": m["audit"].events,
                    "versions": LR.versions(), "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    print(f"CACHE DONE: {len(crops)} crops in {len(chunks)} chunks, {time.time() - t0:.0f} s; anomaly {anomaly}")


def load_cache(a, m):
    """The cache, refused unless cache.json names the sealed manifest and every chunk's sha256 holds. -> (record,
    latents tensor on the CPU [n, C, F])."""
    import numpy as np

    cdir, cj = cache_paths(a.data_dir)
    rec = json.loads(cj.read_text())
    if rec["manifest_sha256"] != file_sha(tune_dir(a.data_dir) / "manifest.json"):
        raise SystemExit("the cache is not the sealed manifest's")
    if rec.get("anomaly"):
        raise SystemExit(f"the cache recorded an anomaly: {rec['anomaly']}")
    arrs = []
    for name in sorted(rec["chunks"]):
        if file_sha(cdir / name) != rec["chunks"][name]["sha256"]:
            raise SystemExit(f"PT-anomaly: {name}'s sha256 is not cache.json's")
        arrs.append(np.load(cdir / name, allow_pickle=False))
    z = m["torch"].from_numpy(np.concatenate(arrs)) if arrs else None
    if z is None or len(z) != len(rec["crops"]):
        raise SystemExit("the cache's crops and latents differ in number")
    return rec, z


def groups_of(crops):
    """(Pure.) The training crops by source and DI file: {source: {di_tag: [crop index]}} (val crops left out)."""
    g = {}
    for c in crops:
        if c.get("val"):
            continue
        g.setdefault(c["source"], {}).setdefault(c["di_tag"], []).append(c["i"])
    return g


def val_sets(crops, man):
    """(Pure.) The three validation sets' crop indices in a fixed order: dev (the dev bands' true DIs), goat (the fs
    draw's 24 GOAT items: forgetting), train (the seeded training sample)."""
    sample = {(s, k) for s, k in man["val_train"]}
    return {"dev": [c["i"] for c in crops if c.get("val") == "dev"],
            "goat": [c["i"] for c in crops if c.get("val") == "goat"],
            "train": [c["i"] for c in crops if not c.get("val") and (c["section"], c["k"]) in sample]}


def val_loss(m, net, z, idx, kind, dev="mps", batch=8):
    """Validation loss at fixed draws: LOUDAR's FM.loss_fn on each crop's latents with VAL_DRAWS fixed (t, noise)
    pairs, drawn on the CPU from the crop's own seed, the network in eval mode under no_grad. -> [loss per segment]
    (the mean over its draws)."""
    import contextlib
    import io

    torch, dp, FM = m["torch"], m["dp"], m["FM"]
    net.eval()
    out = []
    saved = dp.__dict__.get("sample_time_training")
    try:
        with torch.no_grad():
            for i0 in range(0, len(idx), batch):
                chunk = idx[i0:i0 + batch]
                x = z[chunk].to(dev)
                losses = torch.zeros(len(chunk))
                for j in range(VAL_DRAWS):
                    ts, ns = [], []
                    for i in chunk:
                        g = torch.Generator().manual_seed(derive_seed("val", kind, i, j))
                        ts.append(torch.rand(1, generator=g) * (dp.t_max - dp.t_min) + dp.t_min)
                        ns.append(torch.randn(tuple(z.shape[1:]), generator=g))
                    t = torch.cat(ts)
                    dp.sample_time_training = lambda n, t=t: t
                    with contextlib.redirect_stdout(io.StringIO()):
                        err, _ = FM.loss_fn(dp, net, x, n=torch.stack(ns).to(dev))
                    losses += err.mean(dim=(1, 2)).detach().to("cpu")
                out += (losses / VAL_DRAWS).tolist()
    finally:
        dp.__dict__.pop("sample_time_training", None)
        if saved is not None:
            dp.sample_time_training = saved
    return out


def cpu_cross_check(m, net, batch):
    """One fixed batch (cached latents) from the current training network on MPS against the CPU, at the probe's
    tolerances, with its float64 reference (`prior_probe.train_once`, `f64_reference`, `compare_runs`). -> the row
    with "pass"."""
    import copy

    keep = m["base"]
    m["base"] = copy.deepcopy(net).to("cpu").train()
    try:
        enc = NoEncoder()
        r = PP.train_once(m, enc, "mps", batch, "cpu", "native")
        c = PP.train_once(m, enc, "cpu", batch, "cpu", "native")
        ref = PP.f64_reference(m, batch, batch, c["t"], c["z"])
        cmp_ = PP.compare_runs(m, r, c, ref)
    finally:
        m["base"] = keep
    ok = bool(cmp_["same_draws"] and cmp_["pass_network"] and cmp_["pass_clip"])
    cmp_.pop("reference", None)
    return dict({k: v for k, v in cmp_.items() if k in ("loss", "clip", "same_draws", "calibration", "pass_network",
                                                        "pass_clip")},
                grads={k: cmp_["grads"].get(k) for k in ("global_err", "worst_tensor", "worst_err", "failing", "pass")},
                **{"pass": ok})


def make_stub(m, net, it0):
    """prior_probe's stub with the tune's args (lr 3e-5, EMA 0.999), it on the rate branch."""
    s = PP.stub(m, net, "mps", [], it=it0)
    s.dset = None
    return s


def cmd_equiv(a):
    """T3: LOUDAR's own step (the encoder on MPS, from audio) against the cached step (the stored latents of the same
    two crops, transform_fwd the identity), same weights and seed: the latents within 1e-3, the loss within 1e-4, every
    gradient within 1e-3; then 200 cached steps from the released weights with the tune's schedule, all finite, and
    the cached rate. First, `val_loss` reads VAL_REPEAT dev crops twice: identical and finite, the Recorder's
    `sample_time_training` restored (the review's item 7). -> PF/fs/tune/equiv.json."""
    _, man, before = guard_lv(a)
    d = tune_dir(a.data_dir)
    if (d / "equiv.json").exists():
        raise SystemExit("equiv.json exists: never overwritten")
    m = setup_lv(a)
    torch = m["torch"]
    import copy
    import time as _t

    crec, z = load_cache(a, m)
    cached_mode(m, True)
    vnet = copy.deepcopy(m["base"]).to("mps")
    vidx = val_sets(crec["crops"], man)["dev"][:VAL_REPEAT]
    held = m["dp"].__dict__.get("sample_time_training")
    v1 = val_loss(m, vnet, z, vidx, "dev")
    v2 = val_loss(m, vnet, z, vidx, "dev")
    restored = m["dp"].__dict__.get("sample_time_training") is held
    val_twice = val_repeat_verdict(v1, v2, restored, len(vidx))
    del vnet
    tr = [c for c in crec["crops"] if not c.get("val")]
    pick = [tr[0], tr[1]]
    audio = {}
    for sid, _, x in stream_sections(a, only=sorted({c["section"] for c in pick})):
        audio[sid] = x
    xs = torch.stack([normalise(m, torch.from_numpy(audio[c["section"]][c["offset"]:c["offset"] + CROP].copy()))
                      for c in pick])
    lat = z[[c["i"] for c in pick]]
    ae_cpu = m["dp"].autoencoder
    enc = PP.Encoder(m, ae_cpu, copy.deepcopy(ae_cpu).to("mps"))
    cached_mode(m, False)
    own = PP.train_once(m, enc, "mps", xs, "mps", "native", seed=derive_seed("equiv"))
    cached_mode(m, True)
    cac = PP.train_once(m, NoEncoder(), "mps", lat, "cpu", "native", seed=derive_seed("equiv"))
    lat_err = PP.rel(float(torch.linalg.vector_norm((own["lat"] - lat).double())),
                     float(torch.linalg.vector_norm(lat.double())))
    loss = PP.scalar_check(cac["loss"], own["loss"], PP.TOL["loss"])
    grads = PP.tensor_check(PP.norms_rows(m, cac["pre"], own["pre"]), PP.TOL["grad"])
    same = bool(torch.equal(own["t"], cac["t"]) and torch.equal(own["z"], cac["z"]))
    net = copy.deepcopy(m["base"]).to("mps")
    s = make_stub(m, net, PP.RELEASED_STEPS)
    groups = groups_of(crec["crops"])
    secs, losses, norms, bad = [], [], [], []
    for step in range(200):
        for g in s.optimizer.param_groups:
            g["lr"] = lr_at(step)
        b = z[batch_picks(step, groups)].to("mps")
        s.dset = iter([b])
        torch.manual_seed(derive_seed("equiv-steps", step))
        m["rec"].reset()
        torch.mps.synchronize()
        t0 = _t.perf_counter()
        PP.one_step(m, s)
        torch.mps.synchronize()
        secs.append(_t.perf_counter() - t0)
        lo, no = float(m["rec"].error.mean(dim=1).mean()), float(m["rec"].norm)
        losses.append(lo)
        norms.append(no)
        if PP.nonfinite_step(lo, no, PP.params_finite(m, net)):
            bad.append(step + 1)
    rate = PP.block_rate(secs, 20)
    anomaly = m["audit"].anomalies()
    passed = bool(lat_err <= PP.TOL["encoder"] and loss["pass"] and grads["pass"] and same and not bad
                  and val_twice["pass"])
    write_json(d / "equiv.json", {"plan": PLAN, "ledger": f"{LEDGER_ID} {KEY}", "crops": [c["i"] for c in pick],
                                  "latents_err": lat_err, "loss": loss,
                                  "grads": {k: grads.get(k) for k in ("global_err", "worst_tensor", "worst_err",
                                                                      "failing", "pass")},
                                  "same_draws": same, "val_twice": val_twice, "steps": 200, "nonfinite_steps": bad, "losses": losses,
                                  "clip_norms": norms, "seconds": secs, "rate": rate, "pass": passed,
                                  "anomaly": anomaly, "machine_before": before, "machine_after": PP.machine_state(),
                                  "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    print(f"EQUIV {'PASS' if passed else 'FAIL (PT-anomaly)'}: latents {lat_err:.2e}, loss {loss['err']}, grads "
          f"{grads.get('global_err')}, non-finite {bad}, val twice {val_twice['pass']}, rate {rate['rate']} steps/s")


def train_dir(data_dir):
    return tune_dir(data_dir) / "train"


def records_of(data_dir):
    """The validation records in step order (val-0.json, then ck-<n>.json)."""
    d = train_dir(data_dir)
    out = []
    if (d / "val-0.json").exists():
        out.append(json.loads((d / "val-0.json").read_text()))
    for p in sorted(d.glob("ck-*.json"), key=lambda p: int(p.stem.split("-")[1])):
        out.append(json.loads(p.read_text()))
    return out


def ema_path(data_dir, steps):
    return ck_dir(data_dir) / f"ema-{steps}.pt"


def cpu_state(module):
    """A module's state as a plain dict of CPU tensors (so a saved file pickles torch's own globals only)."""
    return {k: v.detach().to("cpu") for k, v in module.state_dict().items()}


def save_ema(m, ema, path):
    """The EMA weights alone, {"ema": state_dict} (pickle globals torch's own; tuned_run loads them weights-only)."""
    tmp = path.with_name(path.name + ".partial.pt")
    m["save"]({"ema": cpu_state(ema)}, str(tmp))
    tmp.rename(path)
    return file_sha(path)


def cmd_train(a):
    """T4: training in blocks to the stop rule (or `--to`), from the resume state if one exists, else from the released
    weights. At each checkpoint: the EMA weights, validation on the three sets, the CPU cross-check, the disk rule, the
    retention (the best and the latest EMA only), the resume state; then the stop rule. -> train/ck-<n>.json,
    train/stop.json, ck/ema-<n>.pt."""
    _, man, before = guard_lv(a)
    d = train_dir(a.data_dir)
    if (d / "stop.json").exists():
        raise SystemExit("training has stopped (train/stop.json): nothing to do")
    eq = json.loads((tune_dir(a.data_dir) / "equiv.json").read_text())
    if not eq.get("pass") or eq.get("anomaly"):
        raise SystemExit("equiv did not pass: no training (PT-anomaly)")
    m = setup_lv(a)
    torch = m["torch"]
    import copy

    ck_dir(a.data_dir).mkdir(parents=True, exist_ok=True)
    crec, z = load_cache(a, m)
    vs = val_sets(crec["crops"], man)
    groups = groups_of(crec["crops"])
    fixed = z[batch_picks(-1, groups)]                 # the cross-check's one fixed batch
    cached_mode(m, True)
    net = copy.deepcopy(m["base"]).to("mps")
    s = make_stub(m, net, PP.RELEASED_STEPS)
    step = 0
    rp, rj = ck_dir(a.data_dir) / "resume.pt", ck_dir(a.data_dir) / "resume.json"
    if rp.exists():
        rr = json.loads(rj.read_text())
        if file_sha(rp) != rr["sha256"]:
            raise SystemExit("PT-anomaly: resume.pt is not resume.json's")
        st = torch.load(str(rp), map_location="cpu", weights_only=True)
        net.load_state_dict(st["network"])
        s.ema.load_state_dict(st["ema"])
        s.optimizer.load_state_dict(st["optimizer"])
        step, s.it = int(st["step"]), PP.RELEASED_STEPS + int(st["step"])
        del st
    d.mkdir(parents=True, exist_ok=True)
    if not (d / "val-0.json").exists():
        e0 = copy.deepcopy(m["base"]).to("mps")
        write_json(d / "val-0.json", {"steps": 0, "prior": "released", **{k: val_loss(m, e0, z, v, k)
                                                                         for k, v in vs.items()}})
        del e0
    recs = records_of(a.data_dir)
    st_rule = stop_state(recs)
    target = st_rule["next"] if not st_rule["stop"] else None
    t_start = time.time()
    while target is not None and (a.to is None or target <= a.to):
        while step < target:
            for g in s.optimizer.param_groups:
                g["lr"] = lr_at(step)
            s.dset = iter([z[batch_picks(step, groups)].to("mps")])
            torch.manual_seed(derive_seed("train", step))
            m["rec"].reset()
            PP.one_step(m, s)
            lo, no = float(m["rec"].error.mean(dim=1).mean()), float(m["rec"].norm)
            if PP.nonfinite_step(lo, no, PP.params_finite(m, net)):
                write_json(d / f"nonfinite-{step + 1}.json", {"step": step + 1, "loss": lo, "clip_norm": no})
                raise SystemExit(f"PT-anomaly: a non-finite step at {step + 1} (loss {lo}, norm {no})")
            step += 1
            if step % 250 == 0:
                print(f"train {step}: loss {lo:.4f} norm {no:.3f} lr {lr_at(step - 1):.2e} "
                      f"{time.time() - t_start:.0f} s", flush=True)
        why = disk_refusal(free_gb(), CK_GB + RESUME_GB)
        if why:
            raise SystemExit(why)
        sha = save_ema(m, s.ema, ema_path(a.data_dir, step))
        val = {k: val_loss(m, s.ema, z, v, k) for k, v in vs.items()}
        cross = cpu_cross_check(m, net, fixed)
        net.train()
        rec = {"steps": step, "ema_sha256": sha, "ema_bytes": ema_path(a.data_dir, step).stat().st_size, **val,
               "cpu_check": cross, "machine": PP.machine_state(), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        write_json(d / f"ck-{step}.json", rec)
        if not cross["pass"]:
            raise SystemExit(f"PT-anomaly: the CPU cross-check failed at {step} steps")
        recs = records_of(a.data_dir)
        keep = set(retained(recs))
        for p in ck_dir(a.data_dir).glob("ema-*.pt"):
            if int(p.stem.split("-")[1]) not in keep:
                p.unlink()
        if len(list(ck_dir(a.data_dir).glob("ema-*.pt"))) > MAX_EMA_CKPTS:
            raise SystemExit("more EMA checkpoints than the disk rule allows")
        tmp = rp.with_name("resume.partial.pt")
        m["save"]({"network": cpu_state(net), "ema": cpu_state(s.ema), "optimizer": s.optimizer.state_dict(),
                   "step": step}, str(tmp))
        tmp.rename(rp)
        if rj.exists():
            rj.unlink()
        write_json(rj, {"steps": step, "sha256": file_sha(rp), "time": time.strftime("%Y-%m-%d %H:%M:%S")})
        st_rule = stop_state(recs)
        print(f"CHECKPOINT {step}: dev {statistics.fmean(val['dev']):.5f}, goat {statistics.fmean(val['goat']):.5f}, "
              f"train {statistics.fmean(val['train']):.5f}; {st_rule['why']}", flush=True)
        target = None if st_rule["stop"] else st_rule["next"]
    anomaly = m["audit"].anomalies()
    files = [str(p.relative_to(m["dir"])) for p in m["dir"].rglob("*") if p.is_file()]
    anomaly += [f"{f}: not an allowed tune file" for f in tune_files_refusal(files)]
    if anomaly:
        raise SystemExit(f"PT-anomaly: {anomaly}")
    if target is None:
        recs = records_of(a.data_dir)
        k = kept(recs)
        write_json(d / "stop.json", {"plan": PLAN, "ledger": f"{LEDGER_ID} {KEY}", "rule": stop_state(recs),
                                     "kept": {str(s_): {"sha256": next(r["ema_sha256"] for r in recs
                                                                       if r["steps"] == s_)} for s_ in k},
                                     "curves": {r["steps"]: {v: statistics.fmean(r[v]) for v in ("dev", "goat",
                                                                                                 "train")}
                                                for r in recs},
                                     "machine_before": before, "file_events": m["audit"].events,
                                     "time": time.strftime("%Y-%m-%d %H:%M:%S")})
        stop = json.loads((d / "stop.json").read_text())
        print(f"TRAIN STOPPED: kept {k} -> push {KEY_KEPT} on {ROUTE_BRANCH} with exactly this value:")
        print(json.dumps(kept_seal_value(stop, file_sha(d / "stop.json"))))
    else:
        print(f"TRAIN PAUSED at {step} (--to {a.to}); the next checkpoint is {target}")


def cmd_val(a):
    """A checkpoint's validation loss again, from its EMA file (sha256 its record's) -> train/val-<n>-<stamp>.json;
    the deciding records stay as training wrote them."""
    _, man, _ = guard_lv(a)
    m = setup_lv(a)
    torch = m["torch"]
    import copy

    crec, z = load_cache(a, m)
    cached_mode(m, True)
    rec = json.loads((train_dir(a.data_dir) / f"ck-{a.ck}.json").read_text())
    p = ema_path(a.data_dir, a.ck)
    if file_sha(p) != rec["ema_sha256"]:
        raise SystemExit("PT-anomaly: the EMA file is not its record's")
    net = copy.deepcopy(m["base"])
    net.load_state_dict(torch.load(str(p), map_location="cpu", weights_only=True)["ema"])
    net = net.to("mps")
    vs = val_sets(crec["crops"], man)
    write_json(train_dir(a.data_dir) / f"val-{a.ck}-{time.strftime('%Y%m%d-%H%M%S')}.json",
               {"steps": a.ck, **{k: val_loss(m, net, z, v, k) for k, v in vs.items()}})


def screen_dir(data_dir, steps, slot):
    return tune_dir(data_dir) / "screen-ld" / f"ck-{steps}" / f"s{slot}"


def cmd_screen_lv(a):
    """T4 ($LV, CPU at 4 threads): LOUDAR (`tuned_run.run`) with a kept checkpoint's EMA weights (sealed in
    phase_scratch_tune_kept) on the 23 dev stems (in/ld-stem, bks and panel), seed slots 0 and 1 as ld-stem and
    ld-stem-b, the gate's setting -> PF/fs/tune/screen-ld/ck-<n>/s<slot>/."""
    m = require_route()
    shas = kept_shas(m)
    if a.ck not in shas:
        raise SystemExit(f"{a.ck} steps is not a kept checkpoint sealed in {KEY_KEPT} on {ROUTE_REF}")
    try:
        from learn import tuned_run as TR
    except ImportError:
        import tuned_run as TR
    loudar = pf_dir(a.data_dir) / "fs" / "loudar"
    audit = TR.RunAudit(a.code, a.models, screen_dir(a.data_dir, a.ck, 0).parent, a.data_dir,
                        [loudar / "in", ck_dir(a.data_dir)])
    for slot in SLOTS:
        TR.run(code=a.code, models=a.models, inp=loudar / "in" / "ld-stem", out=screen_dir(a.data_dir, a.ck, slot),
               sets=list(DEV_SETS), setting=SETTING, slot=slot, prior=str(ema_path(a.data_dir, a.ck)),
               prior_sha=shas[a.ck], entry=m, data_dir=a.data_dir, audit=audit)
    print(f"SCREEN DONE ck-{a.ck}: slots {list(SLOTS)}")


# --- T4: the floors and the read (main .venv; renders) -------------------------------------------------------------------

def floors_dir(data_dir, label):
    return tune_dir(data_dir) / "floors" / label


def floor_guitar(label, p, slot, build, data_dir):
    """The placed dry guitar a floor renders through. released: the stored rt/ld-stem (slot 0) or rt/ld-stem-b (slot
    1), by build.json's sha256. ck-<n>: the screen's clip (its run record's sha256), measured (`song_bank.measure`)
    and placed (`scratch_loudar.place`) as `ld-stem` was built. -> (float32 SECTION samples, its sha256)."""
    import numpy as np

    from learn import scratch_loudar as SL
    from learn import scratch_search as S
    from learn import song_bank as SB

    if label == "released":
        return SL.load_dry("ld-stem" if slot == 0 else "ld-stem-b", p["pkey"], build)
    steps = int(label.split("-")[1])
    od = screen_dir(data_dir, steps, slot)
    runs = {}
    for f in od.glob("run-*.json"):
        runs.update(json.loads(f.read_text())["parts"])
    f = od / f"{p['pkey']}.npy"
    if p["pkey"] not in runs or S.file_sha(f) != runs[p["pkey"]]["sha256"]:
        raise SystemExit(f"{tag(p['pkey'])}: the screen clip is not its run record's")
    clip = np.load(f).astype(np.float64)
    if not np.isfinite(clip).all():
        raise SystemExit(f"{tag(p['pkey'])}: a non-finite clip")
    meas = SB.measure(clip).astype(np.float32)
    if len(meas) != LR.CLIP:
        raise SystemExit(f"{tag(p['pkey'])}: {len(meas)} samples after the measure")
    y = SL.place(meas, p)
    return y, S.npy_sha(y)


def build_proof(draw, build, n=2):
    """Fix 4's proof that a checkpoint's guitars are built as ld-stem's: the stored out/ld-stem clips of the first n
    dev parts, measured and placed here, equal rt/ld-stem's sha256 in build.json. -> [(tag, equal)]."""
    import numpy as np

    from learn import scratch_loudar as SL
    from learn import scratch_search as S
    from learn import song_bank as SB

    out = []
    for p in sorted((q for q in draw["parts"] if q["set"] in DEV_SETS), key=lambda q: q["pkey"])[:n]:
        clip = np.load(SL.out_dir("ld-stem") / f"{p['pkey']}.npy").astype(np.float64)
        y = SL.place(SB.measure(clip).astype(np.float32), p)
        out.append((tag(p["pkey"]), S.npy_sha(y) == build["names"]["ld-stem"][p["pkey"]]["sha256"]))
    return out


def cmd_floors(a):
    """T4's floors (renders): row (b)'s stored answer (answers-fs-stem.json) through each guitar in a fresh primed
    process (`audibility_measure.fresh_render`: 2 renders), J0 on the search half against the clean record with the
    true DI as the judge's DI at the part's lag. --released: ld-stem's and ld-stem-b's stored guitars, once (46 floors,
    92 renders; fix 4), after the build proof on two parts. --ck N: a kept checkpoint's (sealed in
    phase_scratch_tune_kept). -> PF/fs/tune/floors/<label>/<tag>.json, written once."""
    import math as _m

    import numpy as np

    m = require_route(GUARDED_FILES + RENDER_FILES)
    from learn import audibility_measure as AM
    from learn import cc_build as CB
    from learn import local_objective as LO
    from learn import note_replay as R
    from learn import pipeline_fix as P
    from learn import scratch_exact as SE
    from learn import scratch_loudar as SL
    from learn import scratch_search as S

    if a.released == (a.ck is not None):
        raise SystemExit("one of --released or --ck N")
    if a.ck is not None and a.ck not in kept_shas(m):
        raise SystemExit(f"{a.ck} is not a kept checkpoint sealed on {ROUTE_REF}")
    label = "released" if a.released else f"ck-{a.ck}"
    draw = S.require_draw()
    build = S.require_hash(SL.PHASE_DRY, SL.build_path())     # ld-stem's hashed build (phase_scratch_loudar_dry)
    ans = S.require_hash(S.phase_answers("fs-stem"), S.answers_path("fs-stem"))
    sd = R.Stored()
    if label == "released":
        proof = build_proof(draw, build)
        if not all(ok for _, ok in proof):
            raise SystemExit(f"PT-anomaly: the build proof fails {proof}")
    k, n = a.shard
    parts = [p for i, p in enumerate(sorted((q for q in draw["parts"] if q["set"] in DEV_SETS),
                                            key=lambda q: q["pkey"])) if i % n == k]
    out = floors_dir(a.data_dir, label)
    out.mkdir(parents=True, exist_ok=True)
    lo, hi = SE._trim()
    used = 0
    for p in parts:
        f = out / f"{tag(p['pkey'])}.json"
        if f.exists():
            continue
        why = disk_refusal(free_gb(), 0.1)
        if why:
            raise SystemExit(why)
        prt = sd.units[(p["set"], p["unit"], p["amp"])]["prt"]
        di = np.asarray(R.di_section(prt), np.float64)[lo:hi]
        clean = P.real_amp_track(prt["sd"], prt["track"], prt["start_s"])
        ap = ans["parts"][p["pkey"]]
        x = LO.tdict(ap["answer"])
        rec = {"label": label, "part": tag(p["pkey"]), "cluster": tag(p["cluster"]), "half": p["search"],
               "answers_sha256": S.file_sha(S.answers_path("fs-stem")), "slots": {}}
        for slot in SLOTS:
            y32, gsha = floor_guitar(label, p, slot, build, a.data_dir)
            R.no_separation_beside()
            LO._wait_cap()
            y = np.asarray(AM.fresh_render(CB.new_renderer, y32, ap["select"], x, x), np.float64)[lo:hi]
            used += 2
            fin = bool(np.isfinite(y).all())
            dh = R.half_distance(clean, y, di, p["lag"], p["search"]) if fin else _m.inf
            rec["slots"][str(slot)] = {"d": float(dh), "guitar_sha256": gsha, "render_sha256":
                                       AM.audio_sha(np.nan_to_num(y)), "finite": fin}
        write_json(f, rec)
        print(f"floor {label} {tag(p['pkey'])}: {[round(v['d'], 4) for v in rec['slots'].values()]}", flush=True)
    print(f"FLOORS DONE {label} {k}/{n}: {used} renders")


def floor_values(data_dir, label, parts):
    """The stored floors of a label: {pkey: {slot: d}}."""
    out = {}
    for pk in parts:
        f = floors_dir(data_dir, label) / f"{tag(pk)}.json"
        if f.exists():
            out[pk] = {s: v["d"] for s, v in json.loads(f.read_text())["slots"].items()}
    return out


def dev_row_reading(data_dir):
    """The dev row's D_dev label (T6, `ld-tuned`'s short row paired per part against stored ld-stem), or None before
    it runs: PF/fs/tune/dev-row/read.json's `D_dev` interval, read by paired_reading."""
    p = tune_dir(data_dir) / "dev-row" / "read.json"
    if not p.exists():
        return None, None
    iv = json.loads(p.read_text()).get("D_dev")
    return _r(paired_reading(iv)), iv


def floor_state(data_dir, m):
    """The kept checkpoints' floors against the released prior's, and the anomalies, from the stored records (zero
    renders). Refused unless phase_scratch_tune_kept on the route branch is train/stop.json's. -> (stop record, kept
    steps, released floor rows, {steps: floor_difference}, anomaly reasons)."""
    from learn import scratch_search as S

    d = tune_dir(data_dir)
    stop = json.loads((train_dir(data_dir) / "stop.json").read_text())
    k = sorted(int(s) for s in stop["kept"])
    if kept_shas(m) != {int(s): v["sha256"] for s, v in stop["kept"].items()}:
        raise SystemExit(f"{KEY_KEPT} on {ROUTE_REF} is not train/stop.json's")
    draw = S.require_draw()
    parts = {p["pkey"]: p["cluster"] for p in draw["parts"] if p["set"] in DEV_SETS}
    rel = floor_rows(floor_values(data_dir, "released", parts), parts)
    diffs = {s: floor_difference(floor_rows(floor_values(data_dir, f"ck-{s}", parts), parts), rel, parts) for s in k}
    anomaly = []
    for r in records_of(data_dir)[1:]:
        if not (r.get("cpu_check") or {}).get("pass"):
            anomaly.append(f"the CPU cross-check failed at {r['steps']}")
    eq = json.loads((d / "equiv.json").read_text())
    if not eq.get("pass") or eq.get("anomaly"):
        anomaly.append("equiv did not pass")
    t5 = d / "t5-check.json"                   # T5 (tuned_run check): the audit of the first run found it never ran
    if not t5.exists() or not json.loads(t5.read_text()).get("pass"):
        anomaly.append("the T5 check (tuned_run check: byte-equal to stored ld-stem) has not passed")
    return stop, k, rel, diffs, anomaly


def dev_row_refusal(code):
    """(Pure.) The dev row (T6) runs only while `pt_code` waits for it: no anomaly and the chosen checkpoint's floor
    reads better (call 5). code: pt_code's result with d_dev None. -> why, or None."""
    if code.get("code") is not None:
        return f"the floors read {code['code']}: the dev row does not run"
    if code.get("chosen") is None:
        return "no chosen checkpoint"
    return None


def cmd_read(a):
    """The PT read (zero renders), once: the stop rule's reads and curves, the kept checkpoints' floors against the
    released prior's, the chosen checkpoint, D_dev when the dev row has run, the projected D_rel, the code ->
    PF/fs/tune/read.json (tags only)."""
    m = require_route()
    d = tune_dir(a.data_dir)
    if (d / "read.json").exists():
        raise SystemExit("read.json exists: the read is once")
    stop, k, rel, diffs, anomaly = floor_state(a.data_dir, m)
    d_dev, d_iv = dev_row_reading(a.data_dir)
    code = pt_code(anomaly, diffs, d_dev)
    ch = code["chosen"]
    out = {"plan": PLAN, "ledger": f"{LEDGER_ID} {KEY}", "code": code, "order": list(PT_CODES), "kept": k,
           "stop_rule": stop["rule"], "curves": stop["curves"], "floors": diffs,
           "released_floor_parts": len(rel), "D_dev": d_iv, "D_dev_reading": d_dev,
           "projected_D_rel": projected((diffs.get(ch) or {}).get("interval")) if ch else None,
           "levers": list(LEVERS) if code["code"] == "PT-flat" else None, "terms": TERMS,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    if code["code"] is None:
        print(json.dumps(out, indent=1, default=str))
        print("PT READ WAITS: the chosen checkpoint's floor reads better; run the dev row (T6), then read again")
        return
    write_json(d / "read.json", out)
    print(json.dumps({k_: out[k_] for k_ in ("code", "kept", "D_dev_reading", "projected_D_rel")}, indent=1,
                     default=str))
    rsha = file_sha(d / "read.json")
    print(f"push {KEY_OUTCOME} on {ROUTE_BRANCH} with exactly this value:")
    print(json.dumps(outcome_seal_value(out, rsha)))
    mv = model_seal_value(out, rsha, m)
    if mv is not None:
        print(f"push {KEY_MODEL} on {ROUTE_BRANCH} with exactly this value:")
        print(json.dumps(mv))


def parse_shard(s):
    k, n = (int(x) for x in s.split("/"))
    if not (0 <= k < n <= 3):
        raise argparse.ArgumentTypeError("k/n with n at most 3 (render slots)")
    return k, n


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    cmds = {"inventory": cmd_inventory, "page": cmd_page, "answers": cmd_answers, "set": cmd_set,
            "stream": cmd_stream, "cache": cmd_cache, "equiv": cmd_equiv, "train": cmd_train, "val": cmd_val,
            "screen": cmd_screen_lv, "floors": cmd_floors, "read": cmd_read}
    for name in cmds:
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(DATA))
        if name == "inventory":
            p.add_argument("--dry", action="store_true", help="the library and GOAT counts only; nothing written")
        if name == "answers":
            p.add_argument("--store", required=True)
        if name == "stream":
            p.add_argument("--only", default=None)
        if name in ("cache", "equiv", "train", "val", "screen"):
            p.add_argument("--code", default=CODE_DEFAULT)
            p.add_argument("--models", default=MODELS_DEFAULT)
            p.add_argument("--main-python", default=None)
        if name == "train":
            p.add_argument("--to", type=int, default=None, help="pause after the checkpoint at this step")
        if name in ("val", "screen"):
            p.add_argument("--ck", type=int, required=True)
        if name == "floors":
            p.add_argument("--released", action="store_true")
            p.add_argument("--ck", type=int, default=None)
            p.add_argument("--shard", type=parse_shard, default=(0, 1))
    a = ap.parse_args(argv)
    if getattr(a, "main_python", "x") is None:
        a.main_python = main_python()
    if hasattr(a, "code"):
        a.code = str(pathlib.Path(a.code).expanduser())
        a.models = str(pathlib.Path(a.models).expanduser())
    cmds[a.cmd](a)


if __name__ == "__main__":
    main()
