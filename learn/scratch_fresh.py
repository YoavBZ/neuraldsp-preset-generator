"""Route 3's evaluation on the sealed fresh parts (`docs/scratch-fresh-plan.md`; ledger `preset-ladder`
`phase_scratch_fresh`, then `_dry`, `_answers`, `_outcome`, `_page` and `_ear`): does a search driven by a dry guitar
that a fine-tuned LOUDAR rebuilds from the song's stem beat keeping the starting preset by a heard size?

Three rows, build 2's search (`fs-own`'s mechanics) on the fresh world of `learn/fresh_world.py`, the reference
`xlnoG@-3` blanked outside the search half, each answer scored through the true DI on the held half:

| Row | Dry guitar | Role |
|---|---|---|
| `fr-tuned` | the fine-tuned LOUDAR from the stem's search half, measured and placed | the candidate |
| `fr-rel` | the released LOUDAR from the same clip, same setting and seeds | the paired comparator |
| `fr-true` | the true DI | the control and ceiling |

    $MAIN -m learn.scratch_fresh prep                         # zero renders: the stems' search halves -> in/fr-stem
    $LV learn/tuned_run.py run --inp PF/fs/fresh/in/fr-stem --out PF/fs/fresh/out/fr-rel --sets fresh \\
        --seed-slot 0 --prior released --models ... --code ...
    $LV learn/tuned_run.py run --inp PF/fs/fresh/in/fr-stem --out PF/fs/fresh/out/fr-tuned --sets fresh \\
        --seed-slot 0 --prior PF/fs/tune/ck/ema-<n>.pt --prior-sha <phase_scratch_tune_model's> --models ... --code ...
    $MAIN -m learn.scratch_fresh guitars                      # zero renders: build.json -> phase_scratch_fresh_dry
    $MAIN -m learn.scratch_fresh search --row fr-tuned --shard k/3 [--rerun]
    $MAIN -m learn.scratch_fresh answers --row fr-tuned       # zero renders -> phase_scratch_fresh_answers
    $MAIN -m learn.scratch_fresh score --row fr-tuned --shard k/3 [--rerun]
    $MAIN -m learn.scratch_fresh read                         # zero renders, once: XD_TABLE's code
    $MAIN -m learn.scratch_fresh page                         # the 16 cards (128 renders) -> phase_scratch_fresh_page
    $MAIN -m learn.scratch_fresh ear --store FILE             # the sitting's export, the ear table -> _ear

**Mechanics, unchanged code.** As `scratch_own`'s `fs-own`: `scratch_notes.start_reference`, then
`scratch_search.search_row_part` with `dry_sha256`; `answer_parts`, `deciding_stop`, `score_row_part`; the same
200-evaluation step 1 and step 2. Only the world differs: the parts are units.json's (fresh partners, all-labels Cen),
the look-alike `fresh_world.FreshStored` stands in for `note_replay.Stored`, and the stem is `fresh_world`'s (a
fake-world test holds that the row hands the shared steps what `fs-own` hands them).

**The numbers** (per part, paired; DI-file and band clusters, `pipeline_fix.clustered`): G_tuned = G(fr-tuned) against
Cen; D_rel = G(fr-tuned) - G(fr-rel); G_true = G(fr-true); each read by `scratch_notes.paired_reading`, co-decided over
both clusterings by direction (fix 1, `co_reading`): "better" or "matches" only when both clusterings read it, "worse"
when either does. `XD_TABLE`, the first that holds. Band level binds the power (fix 2).

The pure parts (`XD_TABLE`, `xd_code`, the co-decided readings, the labels, `EAR_TABLE`, the sign test, the guards) are
tested in tests/test_scratch_fresh.py on the light CI runner; the commands behind fakes.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import random
import time

from learn import fresh_world as FW
from learn import scratch_notes as SN
from learn import scratch_search as S

LEDGER_ID = FW.LEDGER_ID
PLAN = FW.PLAN
ROUTE_BRANCH = FW.ROUTE_BRANCH
KEY_PREFIX = FW.KEY_PREFIX
PHASE = FW.PHASE
PHASE_DRY = f"{KEY_PREFIX}_dry"           # build.json's sha256: before any search
PHASE_ANSWERS = f"{KEY_PREFIX}_answers"   # {row: answers sha256}: before any score of that row
PHASE_OUTCOME = f"{KEY_PREFIX}_outcome"   # the audited read
PHASE_PAGE = f"{KEY_PREFIX}_page"         # the listening page's key sha256: before the sitting
PHASE_EAR = f"{KEY_PREFIX}_ear"           # the sitting's answers sha256 and the ear table's line
KEYS_TO_COME = (FW.PHASE_DRAW, FW.PHASE_UNITS, PHASE_DRY, PHASE_ANSWERS, PHASE_OUTCOME, PHASE_PAGE, PHASE_EAR)
AMENDMENTS = (f"{KEY_PREFIX}_review_fixes",    # the branch review's fixes (2026-11-28), before anything runs
              f"{KEY_PREFIX}_draw_rules",      # the scope merge, the lender rule, crunch's amp (2026-11-29)
              f"{KEY_PREFIX}_lender_metal",    # no catalogue-metal band lends (2026-11-29)
              f"{KEY_PREFIX}_cap_class")       # a cap part keeps its drawn class; class-sensitive beside (2026-11-29)
MODULE = "learn/scratch_fresh.py"
PINNED = FW.CODE_FILES + ("learn/scratch_loudar.py", "learn/scratch_codec.py", "learn/loudar_run.py",
                          "learn/rederive_rows.py", "learn/ladder_ear.py", "learn/ear_vreal.py", "learn/song_bank.py")
CODE_FILES = (MODULE,) + PINNED

# The training side's go (`learn/prior_tune.py`'s PT read): no LOUDAR run, search or score opens a fresh part before it
TUNE_OUTCOME = "phase_scratch_tune_outcome"    # prior_tune.KEY_OUTCOME: {"code": "PT-go", ...}
TUNE_MODEL = "phase_scratch_tune_model"        # prior_tune.KEY_MODEL: {"sha256": the chosen checkpoint's}
TUNE_GO = "PT-go"

TUNED, REL, TRUE = "fr-tuned", "fr-rel", "fr-true"
ROWS = (TUNED, REL, TRUE)
LOUDAR_ROWS = (TUNED, REL)                # LOUDAR's outputs, measured and placed (`scratch_loudar`'s build)
IN_NAME = "fr-stem"                       # LOUDAR's input: the stem's search half (in/fr-stem/<pkey>.npy)
REF = "xlnoG"
MAX_SHARDS = 3
SMALL, BIG = S.SMALL, S.BIG
CLUSTERINGS = ("di_file", "band")
ARMS = {"answer": "G", "shrunk": "G_shrunk", "cp50": "G_cp50", "cp100": "G_cp100", "cp200": "G_cp200"}
DECIDING_ARM = "answer"
FIGURES = ("G_tuned", "minus_G_tuned", "D_rel", "G_true", "tuned_less_true")
SHRUNK_SENSITIVE, BAND_SENSITIVE, KIND_SENSITIVE = "shrunk-sensitive", "band-sensitive", "kind-sensitive"
REFUSAL_SENSITIVE = S.REFUSAL_SENSITIVE
LABELS = (BAND_SENSITIVE, KIND_SENSITIVE, SHRUNK_SENSITIVE, REFUSAL_SENSITIVE)
KIND_MIN_CLUSTERS = 6                     # a kind left out is read only when this many DI files remain

# --- the outcome table (pure) -----------------------------------------------------------------------------------------

AUDIT_WORDS = "stop; audit; to the user"
XD_TABLE = (    # (code, when, then); the first that holds; every reading `paired_reading`, co-decided by direction
    ("XD-anomaly", "a check fails, a figure has no usable interval under either clustering, or G_true reads worse "
     "under either clustering", "stop; audit; nothing said before the audit"),
    ("XD-no-room", "G_true does not read better under both clusterings",
     "to the user; the test has no room and says nothing about the route; any G_tuned or D_rel reading worse is "
     "carried and audited as XD-worse is"),
    ("XD-worse", "G_tuned or D_rel reads worse under either clustering", AUDIT_WORDS),
    ("XD-wins", "G_tuned and D_rel read better under both clusterings", "the listening table, then the product step"),
    ("XD-prior-level", "G_tuned reads better under both clusterings",
     "the route works; the fine-tune is not shown to matter; the user picks the weights"),
    ("XD-relative", "D_rel reads better under both clusterings", "iterate the fine-tune; the product is unchanged"),
    ("XD-level", "-G_tuned reads matches under both clusterings",
     "to the user: a heard-size gain is ruled out, by the score; the route as built does not pay"),
    ("XD-undecided", "anything else", "to the user with the intervals; undecided is not failed"),
)
XD_CODES = tuple(c for c, *_ in XD_TABLE)
XD_DECLARED = ("XD-anomaly", "XD-no-room", "XD-worse", "XD-wins", "XD-prior-level", "XD-relative", "XD-level",
               "XD-undecided")
CHECKS = ("checks_passed", "scoring_controls", "adapter_proofs")


def reading(iv):
    """(Pure.) `scratch_notes.paired_reading`'s word for a usable interval, else None."""
    if not isinstance(iv, dict):
        return None
    try:
        m, lo, hi = (float(iv[q]) for q in ("mean", "lo90", "hi90"))
    except (KeyError, TypeError, ValueError):
        return None
    if not all(math.isfinite(v) for v in (m, lo, hi)) or not lo <= m <= hi:
        return None
    return (SN.paired_reading({"mean": m, "lo90": lo, "hi90": hi}) or {}).get("reading")


def neg(iv):
    """(Pure.) The interval of -x, or None unless usable."""
    if reading(iv) is None:
        return None
    return {"mean": -float(iv["mean"]), "lo90": -float(iv["hi90"]), "hi90": -float(iv["lo90"])}


def co_reading(by):
    """(Pure.) Fix 1: one figure's reading co-decided over both clusterings, by direction. by: {clustering: interval}.
    None when either has no usable reading; "worse" when either reads worse; "better" or "matches" only when both read
    it; else "undecided"."""
    rs = [reading((by or {}).get(c)) for c in CLUSTERINGS]
    if None in rs:
        return None
    if "worse" in rs:
        return "worse"
    if rs[0] == rs[1] and rs[0] in ("better", "matches"):
        return rs[0]
    return "undecided"


def either(by, word):
    """(Pure.) Whether either clustering reads `word` (the anomaly and audit triggers fire under either)."""
    return any(reading((by or {}).get(c)) == word for c in CLUSTERINGS)


def with_minus(ivs):
    """(Pure.) The figures with -G_tuned added per clustering."""
    out = dict(ivs or {})
    out["minus_G_tuned"] = {c: neg(((ivs or {}).get("G_tuned") or {}).get(c)) for c in CLUSTERINGS}
    return out


def xd_code(ivs, checks):
    """(Pure.) XD_TABLE's one code, the first that holds. ivs: {G_tuned, D_rel, G_true, tuned_less_true: {di_file,
    band: interval}}; checks: {name: bool}. -> {code, when, then, readings, carried_worse, audit, audit_hold, anomaly}."""
    ivs = with_minus(ivs)
    co = {f: co_reading(ivs.get(f)) for f in FIGURES}
    why = next((f"the check {c} does not hold" for c in CHECKS if (checks or {}).get(c) is not True), None)
    if why is None:
        miss = [f for f in ("G_tuned", "minus_G_tuned", "D_rel", "G_true") if co[f] is None]
        if miss:
            why = f"{', '.join(miss)} has no usable interval under both clusterings"
        elif either(ivs.get("G_true"), "worse"):
            why = "G_true reads worse"
    carried = [f for f in ("G_tuned", "D_rel") if co[f] == "worse"]
    if why:
        code = "XD-anomaly"
    elif co["G_true"] != "better":
        code = "XD-no-room"
    elif carried:
        code = "XD-worse"
    elif co["G_tuned"] == "better" and co["D_rel"] == "better":
        code = "XD-wins"
    elif co["G_tuned"] == "better":
        code = "XD-prior-level"
    elif co["D_rel"] == "better":
        code = "XD-relative"
    elif co["minus_G_tuned"] == "matches":
        code = "XD-level"
    else:
        code = "XD-undecided"
    row = next(r for r in XD_TABLE if r[0] == code)
    hold = either(ivs.get("tuned_less_true"), "better")
    return {"code": code, "when": row[1], "then": row[2], "readings": co,
            "by_clustering": {f: {c: reading((ivs.get(f) or {}).get(c)) for c in CLUSTERINGS} for f in FIGURES},
            "carried_worse": carried, "audit": code in ("XD-anomaly", "XD-worse") or bool(carried) or hold,
            "audit_hold": hold, "anomaly": why}


def di_file_only(ivs):
    """(Pure.) The figures with the DI-file read standing for both clusterings (`band-sensitive`'s comparison)."""
    return {f: {c: (v or {}).get("di_file") for c in CLUSTERINGS} for f, v in (ivs or {}).items()}


def labels(code, ivs, checks, shrunk_ivs=None, kind_ivs=None, passing_ivs=None):
    """(Pure.) The labels that never change the code: band-sensitive (the DI-file read alone gives another code),
    kind-sensitive (a kind left out gives another code; a kind is left out only when KIND_MIN_CLUSTERS DI files
    remain), shrunk-sensitive (the shrunk arm's code differs), refusal-sensitive (the passing-only code differs).
    -> {label: bool, codes beside}."""
    beside = {"di_file_only": xd_code(di_file_only(ivs), checks)["code"]}
    out = {BAND_SENSITIVE: beside["di_file_only"] != code}
    kc = {k: xd_code(v, checks)["code"] for k, v in (kind_ivs or {}).items() if v is not None}
    beside["kind_left_out"] = kc
    out[KIND_SENSITIVE] = any(c != code for c in kc.values())
    if shrunk_ivs is not None:
        beside["shrunk"] = xd_code(shrunk_ivs, checks)["code"]
    out[SHRUNK_SENSITIVE] = shrunk_ivs is not None and beside["shrunk"] != code
    if passing_ivs is not None:
        beside["passing_only"] = xd_code(passing_ivs, checks)["code"]
    out[REFUSAL_SENSITIVE] = passing_ivs is not None and beside["passing_only"] != code
    return {"labels": [k for k in LABELS if out[k]], "beside": beside}


def table_guard():
    """Refuse unless XD_TABLE holds its eight declared codes in order, its last row is "anything else", the key prefix
    is new, the labels are the four declared and 0 < SMALL < BIG."""
    if XD_CODES != XD_DECLARED:
        raise SystemExit("XD_TABLE's codes are not the eight declared, in order")
    if XD_TABLE[-1][1] != "anything else":
        raise SystemExit("XD_TABLE's last row is not 'anything else'")
    if not 0 < SMALL < BIG:
        raise SystemExit("the thresholds are not 0 < SMALL < BIG")
    if KEY_PREFIX != "phase_scratch_fresh" or LABELS != ("band-sensitive", "kind-sensitive", "shrunk-sensitive",
                                                         "refusal-sensitive"):
        raise SystemExit("the key prefix or the labels are not the declared")


# --- the ear table (pure) ---------------------------------------------------------------------------------------------

SIGN_ALPHA = 0.05                         # `ladder_ear.SIGN_ALPHA`: exact one-sided sign test, ties dropped
HEARD_BETTER, HEARD_WORSE, NOT_DECIDED = "heard better", "heard worse", "not decided"
EAR_TABLE = (   # (ear, codes or None for any, line, then); the first that holds
    ("invalid", None, "fr-true is not heard above Cen: the page is not valid",
     "no ear verdict and no product change; to the user"),
    (HEARD_WORSE, None, "tuned heard worse than Cen", "no product change, and a judge audit on those cards"),
    (HEARD_BETTER, ("XD-wins", "XD-prior-level"), "confirmed", "the product step (behind the flag)"),
    (HEARD_BETTER, None, "a lead", "to the user; no product change"),
    (NOT_DECIDED, None, "not heard better", "no product change"),
)


def sign_p(k, n):
    """(Pure.) One-sided sign test: P(X >= k), X ~ Binomial(n, 1/2); 1 when n is 0."""
    if n == 0:
        return 1.0
    return sum(math.comb(n, i) for i in range(k, n + 1)) / 2 ** n


def ear_reading(wins, losses, alpha=SIGN_ALPHA):
    """(Pure.) A pair's ear reading from untied cards: heard better (p of the wins at most alpha), heard worse (p of
    the losses at most alpha), else not decided. -> {reading, p_above, p_below, wins, losses}."""
    n = wins + losses
    pa, pb = sign_p(wins, n), sign_p(losses, n)
    r = HEARD_BETTER if pa <= alpha else HEARD_WORSE if pb <= alpha else NOT_DECIDED
    return {"reading": r, "p_above": pa, "p_below": pb, "wins": wins, "losses": losses}


def ear_line(code, tuned_vs_cen, true_vs_cen):
    """(Pure.) EAR_TABLE's line, the first that holds: the page's validity (fr-true heard above Cen by the same test),
    then the ear on tuned against Cen with the score's code."""
    valid = true_vs_cen == HEARD_BETTER
    for ear, codes, line, then in EAR_TABLE:
        if ear == "invalid":
            if not valid:
                return {"ear": "invalid", "line": line, "then": then, "valid": False}
            continue
        if tuned_vs_cen == ear and (codes is None or code in codes):
            return {"ear": ear, "line": line, "then": then, "valid": True}
    raise SystemExit(f"no ear line for {tuned_vs_cen!r}")


def card_prefs(heard, a, b):
    """(Pure.) a over b on one card: 1 above, 0 below, None tied (dropped). heard: {cand: rank}."""
    if heard is None or a not in heard or b not in heard:
        return None
    return 1 if heard[a] < heard[b] else 0 if heard[a] > heard[b] else None


def ear_counts(cards, a, b):
    """(Pure.) Wins and losses of a over b over the cards (ties dropped). cards: [{cand: rank} or None]."""
    ps = [card_prefs(h, a, b) for h in cards]
    return sum(p == 1 for p in ps), sum(p == 0 for p in ps)


def ear_guard():
    lines = [(e, c) for e, c, *_ in EAR_TABLE]
    if lines[0][0] != "invalid" or {e for e, _ in lines} != {"invalid", HEARD_WORSE, HEARD_BETTER, NOT_DECIDED}:
        raise SystemExit("EAR_TABLE is not the declared")


# --- the guards -------------------------------------------------------------------------------------------------------

def own_keys(entry):
    return FW.own_keys(entry)


def tune_gate(entry):
    """(Pure.) The training side's go: the route entry's PT read PT-go and the sealed model's sha256, or why not."""
    t, mo = (entry or {}).get(TUNE_OUTCOME), (entry or {}).get(TUNE_MODEL)
    if not isinstance(t, dict) or t.get("code") != TUNE_GO or not isinstance(mo, dict) or not mo.get("sha256"):
        return None, (f"{ROUTE_BRANCH} holds no {TUNE_OUTCOME} reading {TUNE_GO} with the model sealed in "
                      f"{TUNE_MODEL}: no fresh part is opened before the model's hash")
    return mo["sha256"], None


def require_fresh(*phases, tuned=True):
    """Refuse unless the tables hold, this checkout runs the route branch's code and keys (`fresh_world.on_route` over
    this module and PINNED), the route branch holds the declaration, the draw, the units and `phases`, and (with
    `tuned`) the training side's PT-go. -> the route branch's entry."""
    table_guard()
    ear_guard()
    m, why = FW.on_route(CODE_FILES)
    if why:
        raise SystemExit(why)
    for k in (PHASE, FW.PHASE_DRAW, FW.PHASE_UNITS) + phases:
        if not m or k not in m:
            raise SystemExit(f"{ROUTE_BRANCH}'s {LEDGER_ID} entry has no {k}: commit and push it to the route branch "
                             "first")
    if tuned:
        _, why = tune_gate(m)
        if why:
            raise SystemExit(why)
    return m


def shard_refusal(shard):
    k, n = shard
    if not (1 <= n <= MAX_SHARDS and 0 <= k < n):
        return f"shard {k}/{n}: at most {MAX_SHARDS} shards"
    return None


def row_refusal(row):
    return None if row in ROWS else f"unknown row {row!r} (only {list(ROWS)})"


FORBIDDEN_NAMES = ("answers.json", "rows.json", "report.json", "outcome.json", "cen-judge.json", "ear.json",
                   "key.json")
FORBIDDEN_PREFIXES = ("answers-", "rows-", "report-", "read-", "ear-")
FORBIDDEN_DIRS = ("score", "page", "floors")


def is_forbidden(path):
    """(Pure.) Whether the search may not open `path`: any answers, rows, report, outcome, ear or page key, Cen's held
    judges, anything under a score, page or floor folder (and their -rerun/)."""
    path = pathlib.PurePath(path)
    if path.name in FORBIDDEN_NAMES or path.name.startswith(FORBIDDEN_PREFIXES):
        return True
    for part in path.parent.parts:
        base = part[:-len("-rerun")] if part.endswith("-rerun") else part
        if base in FORBIDDEN_DIRS:
            return True
    return False


def search_open(path):
    if is_forbidden(path):
        raise SystemExit(f"{pathlib.PurePath(path).name}: the search never opens it")
    return pathlib.Path(path)


def tag(pk):
    return FW.tag(pk)


# --- paths ------------------------------------------------------------------------------------------------------------

def fresh_dir():
    return FW.fresh_dir()


def in_dir():
    return fresh_dir() / "in" / IN_NAME


def in_json():
    return fresh_dir() / "in" / "in.json"


def out_dir(row):
    return fresh_dir() / "out" / row


def dry_path(row, pk):
    return fresh_dir() / "dry" / row / f"{pk.replace('/', '__')}.npy"


def build_path():
    return fresh_dir() / "build.json"


def search_path(row, pk):
    return fresh_dir() / "search" / row / f"{pk.replace('/', '__')}.json"


def start_path(row, pk):
    return fresh_dir() / "start-ref" / row / f"{pk.replace('/', '__')}.json"


def answers_path(row):
    return fresh_dir() / f"answers-{row}.json"


def score_path(row, pk):
    return fresh_dir() / "score" / row / f"{pk.replace('/', '__')}.json"


def rows_path():
    return fresh_dir() / "rows.json"


def report_path():
    return fresh_dir() / "report.json"


def page_dir():
    return fresh_dir() / "page"


def ear_path():
    return fresh_dir() / "ear.json"


def mine(parts, shard):
    k, n = shard
    return [p for j, p in enumerate(sorted(parts, key=lambda p: p["pkey"])) if j % n == k]


# --- prep and the dry guitars (zero renders) ---------------------------------------------------------------------------

def cmd_prep(_args):
    """Per fresh part the stem's search half (`fresh_world.load_stem`[a:b], the span `load_ref_blank` keeps) to
    in/fr-stem/, and in/in.json in `loudar_run`'s format (set "fresh"), for both LOUDAR runs."""
    m = require_fresh()
    import numpy as np

    from learn import scratch_loudar as SL

    S.never_overwrite(in_json())
    u, stems, _ = FW.require_units(m)
    parts = {}
    for p in u["units"].values():
        a, b = SL.half_samples(p["search"])
        stem = FW.load_stem(p, stems)
        blank = FW.load_ref_blank(p, stems)
        if not np.array_equal(stem[a:b], blank[a:b]) or np.any(blank[:a]) or np.any(blank[b:]):
            raise SystemExit(f"part {tag(p['pkey'])}: the clip is not the blanked reference's span")
        x = np.asarray(stem[a:b], np.float32)
        out = in_dir() / f"{p['pkey']}.npy"
        S.never_overwrite(out)
        out.parent.mkdir(parents=True, exist_ok=True)
        np.save(out, x)
        parts[p["pkey"]] = {"sha256": S.file_sha(out), "half": p["search"], "set": FW.SET}
    FW.save(in_json(), {"plan": PLAN, "ledger": f"{LEDGER_ID} {PHASE}", "sr": SL.SR, "n": SL.CLIP,
                        "units_sha256": S.file_sha(FW.units_path()), "names": {IN_NAME: {"parts": parts}},
                        "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    print(f"FRESH PREP: {len(parts)} clips -> {in_dir()}")


def run_record(row):
    """A LOUDAR row's run record (out/<row>/run-<row>-fresh.json), its parts by key."""
    p = out_dir(row) / f"run-{row}-{FW.SET}.json"
    if not p.exists():
        raise SystemExit(f"no LOUDAR run for {row} ({p.name})")
    return json.loads(p.read_text()), S.file_sha(p)


def prior_refusal(row, rec, model_sha):
    """(Pure.) Why a LOUDAR run is not the row's prior, or None: fr-rel the released checkpoint, fr-tuned the route
    branch's PT-go model; one setting and seed slot 0 for both."""
    from learn import loudar_run as LR

    got = ((rec or {}).get("checkpoint") or {}).get("sha256")
    want = LR.CHECKPOINT_SHA256 if row == REL else model_sha
    if not got or got != want:
        return f"{row}'s run used prior {str(got)[:12]}, not {str(want)[:12]}"
    if rec.get("seed_slot") != 0:
        return f"{row}'s run is not seed slot 0"
    return None


def cmd_guitars(_args):
    """The three dry guitars (zero renders): fr-true the true DI section (`note_replay.di_section`), as row (b);
    fr-tuned and fr-rel LOUDAR's clips measured (`song_bank.measure`) and placed on the DI's timeline
    (`scratch_loudar.place`), as ld-stem; both runs on one setting; each level checked (`scratch_codec.lufs_beyond`).
    -> dry/<row>/<part>.npy, build.json (its sha256 into the route branch's phase_scratch_fresh_dry)."""
    m = require_fresh()
    model_sha, _ = tune_gate(m)
    import numpy as np
    import pyloudnorm

    from learn import direc_check as DC
    from learn import note_replay as NR
    from learn import scratch_codec as SC
    from learn import scratch_loudar as SL
    from learn import song_bank as SB

    S.never_overwrite(build_path())
    u, _stems, look = FW.require_units(m)
    in_rec = json.loads(in_json().read_text())["names"][IN_NAME]["parts"]
    runs, shas = {}, {}
    for row in LOUDAR_ROWS:
        rec, shas[row] = run_record(row)
        why = prior_refusal(row, rec, model_sha)
        if why:
            raise SystemExit(why)
        runs[row] = rec
    if len({runs[r]["setting"] for r in LOUDAR_ROWS}) != 1:
        raise SystemExit("the two LOUDAR runs used different settings")
    meter = pyloudnorm.Meter(DC.SR)
    held, recs, lufs = {}, {r: {} for r in ROWS}, {r: {} for r in ROWS}
    for p in u["units"].values():
        k = p["pkey"]
        prt = look.units[(FW.SET, p["unit"], p["amp"])]["prt"]
        di = np.asarray(NR.di_section(prt), np.float32)
        held[(TRUE, k)] = di
        lufs[TRUE][k] = float(meter.integrated_loudness(np.asarray(di, np.float64)))
        for row in LOUDAR_ROWS:
            f = out_dir(row) / f"{k}.npy"
            if k not in runs[row]["parts"] or S.file_sha(f) != runs[row]["parts"][k]["sha256"]:
                raise SystemExit(f"part {tag(k)}: not the clip {row}'s run wrote")
            if S.file_sha(in_dir() / f"{k}.npy") != in_rec[k]["sha256"]:
                raise SystemExit(f"part {tag(k)}: not the input prep wrote")
            raw = np.load(f).astype(np.float64)
            meas = SB.measure(raw).astype(np.float32)
            lufs[row][k] = float(meter.integrated_loudness(np.asarray(meas, np.float64)))
            if len(meas) != SL.CLIP or not np.isfinite(meas).all():
                raise SystemExit(f"{row} {tag(k)}: {len(meas)} samples or non-finite")
            held[(row, k)] = SL.place(meas, p)
    off = SC.lufs_beyond(lufs)
    if off:
        raise SystemExit(f"{len(off)} dry guitars more than {SC.LUFS_TOL} LU off {SC.LUFS}: the build stops")
    for (row, k), y in held.items():
        f = dry_path(row, k)
        S.never_overwrite(f)
        f.parent.mkdir(parents=True, exist_ok=True)
        np.save(f, np.asarray(y, np.float32))
        recs[row][k] = {"file_sha256": S.file_sha(f), "audio_sha256": S.npy_sha(y), "lufs": lufs[row][k]}
    FW.save(build_path(), {"plan": PLAN, "ledger": f"{LEDGER_ID} {PHASE}", "units_sha256": S.file_sha(FW.units_path()),
                           "in_json_sha256": S.file_sha(in_json()), "run_records": shas,
                           "setting": runs[REL]["setting"], "model_sha256": model_sha, "rows": recs,
                           "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    print(f"FRESH GUITARS: {', '.join(f'{r} {len(v)}' for r, v in recs.items())}; sha256 {S.file_sha(build_path())} "
          f"(into {PHASE_DRY})")


def require_build(m):
    p = search_open(build_path())
    if not p.exists():
        raise SystemExit("no build.json (run `guitars` first)")
    why = FW.hash_refusal(m, PHASE_DRY, "sha256", S.file_sha(p))
    if why:
        raise SystemExit(why)
    return json.loads(p.read_text())


def guitar_sha(row, pk, b):
    return ((b.get("rows") or {}).get(row) or {}).get(pk, {}).get("audio_sha256")


def load_guitar(row, pk, b):
    """A part's stored dry guitar for a row, refused unless its file and samples are build.json's."""
    import numpy as np

    e = ((b.get("rows") or {}).get(row) or {}).get(pk) or {}
    path = search_open(dry_path(row, pk))
    if not e.get("file_sha256") or not path.exists() or S.file_sha(path) != e["file_sha256"]:
        raise SystemExit(f"part {tag(pk)}: {row}'s file is not the one build.json declares")
    x32 = np.load(path).astype(np.float32)
    if not e.get("audio_sha256") or S.npy_sha(x32) != e["audio_sha256"]:
        raise SystemExit(f"part {tag(pk)}: {row}'s samples are not build.json's audio_sha256")
    return x32


def _guard_shard(args):
    why = shard_refusal(getattr(args, "shard", (0, 1))) or row_refusal(getattr(args, "row", None))
    if why:
        raise SystemExit(why)


# --- the rows: search, answers, score (fs-own's pattern) ----------------------------------------------------------------

def cmd_search(args):
    """One shard of a row's searches (renders), as `scratch_own.cmd_search`: per part (sorted by key, every n-th) the
    stored guitar (its file and samples build.json's), `scratch_notes.start_reference`, then
    `scratch_search.search_row_part` against `xlnoG@-3` blanked outside the search half, with `dry_sha256`. `--rerun`:
    a refused record once more in this fresh process (S1). The disk guard before every part; nothing scored opened."""
    _guard_shard(args)
    row = args.row
    m = require_fresh(PHASE_DRY)
    why = FW.checks_passed()
    if why:
        raise SystemExit(why)
    b = require_build(m)
    from learn import cc_build as CB
    from learn import full_controls_c1b as C
    from learn import local_objective as LO
    from learn import note_replay as R
    from learn import scratch_exact as SE

    R.no_separation_beside()
    u, stems, _look = FW.require_units(m)
    todo = mine(list(u["units"].values()), args.shard)
    lists = C.mic_lists()
    LO._wait_cap()
    rerun = getattr(args, "rerun", False)
    total, t0 = 0, time.time()
    for p in todo:
        pk = p["pkey"]
        out = search_path(row, pk)
        if rerun:
            if not out.exists() or not S.refused_record(json.loads(out.read_text())):
                continue
            out = S.rerun_path(out)
        if out.exists():
            continue
        SE.disk_guard()
        sha = guitar_sha(row, pk, b)
        x32 = load_guitar(row, pk, b)
        ref_blank = FW.load_ref_blank(p, stems)
        spath = start_path(row, pk)
        if rerun:
            spath = S.rerun_path(spath)
        sref, used = SN.start_reference(p, x32, ref_blank, CB.new_renderer, spath, sha)
        rec = S.search_row_part(p, row, REF, x32, ref_blank, CB.new_renderer, lists, out, f"{LEDGER_ID} {PHASE}",
                                start_ref=sref, dry_sha256=sha)
        total += rec.get("renders", 0) + used
        if "refused" in rec:
            print(f"part {tag(pk)}: REFUSED {rec['refused']}", flush=True)
        print(f"{row} shard {args.shard[0]}/{args.shard[1]}: {total} renders in {time.time() - t0:.0f} s", flush=True)
    print(f"FRESH SEARCH DONE {row} {args.shard[0]}/{args.shard[1]}{' (rerun)' if rerun else ''}: {total} renders")


def cmd_answers(args):
    """A row's answers (zero renders), as `scratch_own.cmd_answers`: every record or its passing rerun, each dry guitar
    build.json's; `answer_parts` (partners among the fresh parts) and `deciding_stop`. -> answers-<row>.json; its
    sha256 into the route branch's phase_scratch_fresh_answers[row] before that row's score."""
    _guard_shard(args)
    row = args.row
    m = require_fresh(PHASE_DRY)
    S.never_overwrite(answers_path(row))
    from learn import scratch_exact as SE

    u, _stems, _look = FW.require_units(m)
    world = {"parts": list(u["units"].values())}
    keys = [p["pkey"] for p in world["parts"]]
    for k in keys:
        if not search_path(row, k).exists():
            raise SystemExit(f"part {tag(k)}: not searched")
    recs, used, reruns = S.with_reruns(keys, lambda k: search_path(row, k))
    why = S.rerun_refusal(reruns)
    if why:
        raise SystemExit(why)
    b = require_build(m)
    why = SE.dry_refusal(recs, {k: guitar_sha(row, k, b) for k in keys})
    if why:
        raise SystemExit(why)
    other = sorted(tag(k) for k, r in recs.items() if "refused" not in r and r.get("dry") != row)
    if other:
        raise SystemExit(f"{len(other)} record(s) are not {row}'s search ({other})")
    sets_of = {p["pkey"]: p["set"] for p in world["parts"]}
    parts, refused = S.answer_parts(world, recs, lambda k: S.file_sha(used[k]))
    dec, pan, _stop = SN.deciding_stop(refused, sets_of, deciding=(FW.SET,))
    FW.save(answers_path(row), {"plan": PLAN, "row": row, "units_sha256": S.file_sha(FW.units_path()),
                                "build_sha256": S.file_sha(build_path()), "ref": S.REF_NAME[REF],
                                "time": time.strftime("%Y-%m-%d %H:%M:%S"), "reruns": reruns, "stopped": False,
                                "renders": sum(r.get("renders", 0) for r in recs.values()), "refused": refused,
                                "refused_deciding": dec, "refusal_report": S.refusal_report(refused, sets_of,
                                                                                            [FW.SET]),
                                "parts": parts})
    print(f"FRESH ANSWERS {row}: {len(parts)} parts, {len(refused)} refused; sha256 "
          f"{S.file_sha(answers_path(row))} (into {PHASE_ANSWERS}[{row}] before `score`)")


def require_answers(m, row):
    why = FW.hash_refusal(m, PHASE_ANSWERS, row, S.file_sha(answers_path(row)) if answers_path(row).exists() else None)
    if why:
        raise SystemExit(why)
    return json.loads(answers_path(row).read_text())


def cmd_score(args):
    """One shard of a row's score (renders), from its hashed answers: `scratch_search.score_row_part` through the
    look-alike (Cen, the answer, cp50, cp100, cp200, the shrunk answer and the borrowed answers through the true DI,
    against the record on the held half), the scoring control against Cen's stored held judge; `--rerun` once (S1)."""
    _guard_shard(args)
    row = args.row
    m = require_fresh(PHASE_DRY, PHASE_ANSWERS)
    ans = require_answers(m, row)
    asha = S.file_sha(answers_path(row))
    from learn import cc_build as CB
    from learn import local_objective as LO
    from learn import note_replay as R
    from learn import pipeline_fix as P
    from learn import scratch_exact as SE

    R.no_separation_beside()
    u, _stems, look = FW.require_units(m, with_cen=True)
    LO._wait_cap()
    total, t0 = 0, time.time()
    for p in mine(list(u["units"].values()), args.shard):
        pk = p["pkey"]
        out = score_path(row, pk)
        a = ans["parts"].get(pk)
        if getattr(args, "rerun", False):
            if a is None or not out.exists() or json.loads(out.read_text())["scoring_control_ok"]:
                continue
            out = S.rerun_path(out)
        if a is None or out.exists():
            continue
        SE.disk_guard()
        rec, used = S.score_row_part(p, a, ans["parts"], row, asha, look, CB.new_renderer)
        total += used
        P.save(out, rec)
        print(f"part {tag(pk)}: control {'ok' if rec['scoring_control_ok'] else 'MISS'}; {total} renders, "
              f"{time.time() - t0:.0f} s", flush=True)
    print(f"FRESH SCORE DONE {row} {args.shard[0]}/{args.shard[1]}: {total} renders")


# --- the read (zero renders) --------------------------------------------------------------------------------------------

def read_parts(world, ans, answers_sha, score_file):
    """(Reads files.) A row's per-part numbers, as `scratch_search.read_row_parts` reads them (the S1 rerun, the
    answers' hash, the scoring-control misses as refusals, `nonfinite_rule`, `part_numbers`), without the replay's
    stored label (a fresh part has none). -> (per, refused, replaced, misses)."""
    refused = dict(ans["refused"])
    per, replaced, miss = {}, {}, []
    for p in world["parts"]:
        k = p["pkey"]
        if k not in ans["parts"]:
            per[k] = None
            continue
        sp = score_file(k)
        if not sp.exists():
            raise SystemExit(f"part {tag(k)}: not scored")
        sc = json.loads(sp.read_text())
        if not sc["scoring_control_ok"]:
            if not S.rerun_path(sp).exists():
                raise SystemExit(f"part {tag(k)}: a scoring-control miss not yet rerun once: `score --rerun` first")
            again = json.loads(S.rerun_path(sp).read_text())
            if again["scoring_control_ok"]:
                sc = again
        if sc["answers_sha256"] != answers_sha:
            raise SystemExit(f"part {tag(k)}: scored from other answers")
        if not sc["scoring_control_ok"]:
            refused[k] = {"scoring_control": {"cen": sc["held"]["cen"], "stored": sc["cen_stored"]}}
            miss.append(k)
            per[k] = None
            continue
        held, rep = S.nonfinite_rule(sc["held"])
        if rep:
            replaced[k] = rep
        per[k] = S.part_numbers(held, sc["borrowed"])
        per[k]["moves"] = S.moves(ans["parts"][k]["answer"], p["cen"]["settings"])
    return per, refused, replaced, miss


def interval(values, cluster_of, keys=None):
    """(Pure but for `pipeline_fix.clustered`.) The 90% cluster interval of per-part values. -> {mean, lo90, hi90,
    clusters, parts} or None."""
    from learn import pipeline_fix as P

    rows = [(cluster_of[k], k, v) for k, v in values.items()
            if v is not None and k in cluster_of and (keys is None or k in keys)]
    if not rows:
        return None
    r = P.clustered(rows)
    return {q: r.get(q) for q in ("mean", "lo90", "hi90", "clusters", "parts")}


def paired(new, old, field):
    return SN.paired_values(new, old, field)


def figure_ivs(it, field, parts, keys=None):
    """(Pure but for `interval`.) The deciding figures on one arm, each under both clusterings. it: {row: per-part
    numbers}. -> {G_tuned, D_rel, G_true, tuned_less_true: {di_file, band: interval}}."""
    cl = {"di_file": {p["pkey"]: p["di"] for p in parts}, "band": {p["pkey"]: p["band"] for p in parts}}
    vals = {"G_tuned": {k: (v or {}).get(field) for k, v in it[TUNED].items()},
            "D_rel": paired(it[TUNED], it[REL], field),
            "G_true": {k: (v or {}).get(field) for k, v in it[TRUE].items()},
            "tuned_less_true": paired(it[TUNED], it[TRUE], field)}
    return {f: {c: interval(v, cl[c], keys) for c in CLUSTERINGS} for f, v in vals.items()}


def left_out_keys(parts, field, value, min_clusters=KIND_MIN_CLUSTERS):
    """(Pure.) The parts without those whose `field` is `value`, or None when fewer than `min_clusters` DI files
    remain."""
    keep = {p["pkey"] for p in parts if p.get(field) != value}
    return keep if len({p["di"] for p in parts if p["pkey"] in keep}) >= min_clusters else None


def class_agreeing(parts):
    """(Pure.) The parts whose measured class is their drawn one (`units.json` `measured_class`; a part without one
    counts as agreeing). -> set of pkeys."""
    return {p["pkey"] for p in parts if p.get("measured_class", p.get("cls")) == p.get("cls")}


def beside_reads(it, parts, checks):
    """(Pure but for `interval`.) Beside, never changing the code: cp50, clean and crunch, each band left out, each
    capture left out (fix 3), and the share of the true DI's gain kept."""
    out = {"cp50": xd_code(figure_ivs(it, "G_cp50", parts), checks)["code"]}
    for c in FW.CLASSES:
        ks = {p["pkey"] for p in parts if p["cls"] == c}
        out[c] = xd_code(figure_ivs(it, "G", parts, ks), checks)["code"] if ks else None
    out["band_left_out"] = {b: xd_code(figure_ivs(it, "G", parts, {p["pkey"] for p in parts if p["band"] != b}),
                                       checks)["code"] for b in sorted({p["band"] for p in parts})}
    caps = sorted({p["capture"] for p in parts if p.get("capture")})
    out["capture_left_out"] = {tag(c): xd_code(figure_ivs(it, "G", parts, {p["pkey"] for p in parts
                                                                            if p.get("capture") != c}),
                                               checks)["code"] for c in caps}
    agreeing = class_agreeing(parts)                  # phase_scratch_fresh_cap_class: beside, never deciding
    code = xd_code(figure_ivs(it, "G", parts), checks)["code"]
    ca = xd_code(figure_ivs(it, "G", parts, agreeing), checks)["code"] if agreeing else None
    out["class_agreeing_only"] = {"code": ca, "parts": len(agreeing), "of": len(parts),
                                  "class_sensitive": ca is not None and ca != code,
                                  "label": "beside; never decides (a cap part keeps its drawn class)"}
    g = figure_ivs(it, "G", parts)
    gt, gr = (g["G_tuned"]["di_file"] or {}).get("mean"), (g["G_true"]["di_file"] or {}).get("mean")
    out["share_of_true_gain_kept"] = gt / gr if gt is not None and gr not in (None, 0) else None
    return out


def cmd_read(_args):
    """The read (zero renders), once: per part (S1) the three rows from their hashed answers and score files; G_tuned,
    D_rel, G_true and G_tuned - G_true under both clusterings on every arm; the rows saved before XD_TABLE's code;
    the labels and the beside reads. Part keys appear only as 12-hex tags. -> rows.json, report.json."""
    m = require_fresh(PHASE_DRY, PHASE_ANSWERS)
    for p_ in (rows_path(), report_path()):
        S.never_overwrite(p_)
    u, _stems, _look = FW.require_units(m)
    parts = list(u["units"].values())
    world = {"parts": parts}
    nums, it, pr = {}, {}, {}
    for row in ROWS:
        ans = require_answers(m, row)
        per, refused, replaced, miss = read_parts(world, ans, S.file_sha(answers_path(row)),
                                                  lambda k, r=row: score_path(r, k))
        nums[row] = {"refused": {tag(k): v for k, v in refused.items()}, "replaced": {tag(k): v for k, v in
                                                                                     replaced.items()},
                     "control_misses": sorted(tag(k) for k in miss)}
        it[row], pr[row] = S.itt_per(per, refused, S.G_FIELDS), S.passing_only(per, refused)
    proofs = FW.checks_passed() is None
    checks = {"checks_passed": proofs, "adapter_proofs": proofs,
              "scoring_controls": not any(n["control_misses"] for n in nums.values())}
    arms = {a: figure_ivs(it, f, parts) for a, f in ARMS.items()}
    refused_any = any(n["refused"] for n in nums.values())
    passing = figure_ivs(pr, "G", parts) if refused_any else None
    kinds = {k: (figure_ivs(it, "G", parts, ks) if ks else None)
             for k in FW.KINDS for ks in [left_out_keys(parts, "kind", k)]}
    rows = {"arms": arms, "passing_only": passing, "kind_left_out": kinds,
            "per_part": {f: {tag(k): v for k, v in vals.items()} for f, vals in (
                ("G_tuned", {k: (v or {}).get("G") for k, v in it[TUNED].items()}),
                ("D_rel", paired(it[TUNED], it[REL], "G")),
                ("G_true", {k: (v or {}).get("G") for k, v in it[TRUE].items()}))}}
    body = {"plan": PLAN, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "renders": 0, "checks": checks,
            "answers_sha256": {r: S.file_sha(answers_path(r)) for r in ROWS}, "refusals": nums,
            "parts": len(parts), "clusters": {c: len({p[k] for p in parts}) for c, k in (("di_file", "di"),
                                                                                         ("band", "band"))}}
    FW.save(rows_path(), dict(body, rows=rows))              # the rows are saved before the code is read
    code = xd_code(arms[DECIDING_ARM], checks)
    lab = labels(code["code"], arms[DECIDING_ARM], checks, arms["shrunk"], kinds, passing)
    beside = beside_reads(it, parts, checks)
    FW.save(report_path(), dict(body, rows=rows, xd=code, code=code["code"], labels=lab["labels"],
                                codes_beside=lab["beside"], beside=beside, next=code["then"]))
    print(f"FRESH READ: {code['code']} {lab['labels']}: {code['then']}; readings {code['readings']}; sha256 "
          f"{S.file_sha(report_path())}")


# --- the listening page (renders) ---------------------------------------------------------------------------------------

PAGE_CANDS = ("cen", TUNED, REL, TRUE)
PAGE_SEED = FW.CARD_SEED + 100            # 20262004: each card's seeded order and letters
LETTERS = "ABCD"


def card_letters(key, groups, seed=PAGE_SEED):
    """(Pure.) One card's blind letters: identical presets share a group; the groups' order seeded by the card.
    groups: [[cand]]. -> {letter: [cand]}."""
    order = sorted(map(sorted, groups))
    random.Random(f"{seed}|{key}").shuffle(order)
    return {LETTERS[i]: g for i, g in enumerate(order)}


def preset_groups(shas):
    """(Pure.) Candidates with the same preset sha256 in one group. shas: {cand: sha}."""
    by = {}
    for c in PAGE_CANDS:
        by.setdefault(shas[c], []).append(c)
    return list(by.values())


def cmd_page(_args):
    """The 16 cards (renders: four presets a card through the true DI, fresh): per card the record and the blind
    presets (Cen, fr-tuned, fr-rel, fr-true) on the held half, guitar only, levelled alike (`ear_vreal.level_group`),
    in `ladder_ear`'s regular layout (synced instant switching, ranks with ties, answers saved in the page), the cards
    in a seeded order. -> page/key.json (its sha256 into phase_scratch_fresh_page), page/page.html, the Artifact."""
    m = require_fresh(PHASE_DRY, PHASE_ANSWERS)
    kp = page_dir() / "key.json"
    S.never_overwrite(kp)
    import numpy as np

    from learn import audibility_measure as AM
    from learn import cc_build as CB
    from learn import ear_vreal as E
    from learn import ladder_ear as LE
    from learn import local_objective as LO
    from learn import note_replay as NR
    from learn import pipeline_fix as P
    from learn import pretrain_set as PS

    draw = FW.require_draw(m)
    u, _stems, look = FW.require_units(m)
    ans = {r: require_answers(m, r) for r in ROWS}
    cards = [k for k in FW.seeded([k for k in draw["cards"] if k in u["units"]], f"{PAGE_SEED}|order")]
    trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
    LO._wait_cap()
    items, clips, renders = [], {}, 0
    cache = page_dir() / "aac-cache"
    for n, k in enumerate(cards, 1):
        p = u["units"][k]
        prt = look.units[(FW.SET, p["unit"], p["amp"])]["prt"]
        di32 = NR.di_section(prt)
        a, b = (int(x * PS.SR) for x in held_seconds(p["held"]))
        rec = np.asarray(P.real_amp_track(prt["sd"], prt["track"], prt["start_s"]), np.float64)[a:b]
        sets = {"cen": p["cen"]}
        for r in ROWS:
            pa = ans[r]["parts"].get(k)
            sets[r] = {"select": pa["select"], "settings": pa["answer"]} if pa else p["cen"]
        ys, shas = {}, {}
        for c, s in sets.items():
            x = LO.tdict(s["settings"])
            y = np.asarray(AM.fresh_render(CB.new_renderer, di32, s["select"], x, x), np.float64)[trim[0]:trim[1]]
            renders += 2
            ys[c], shas[c] = y[a:b], hashlib.sha256(json.dumps([s["select"], s["settings"]], sort_keys=True)
                                                    .encode()).hexdigest()
        letters = card_letters(k, preset_groups(shas))
        lev, info = E.level_group(dict({"ref": rec}, **{c: ys[c] for c in PAGE_CANDS}))
        it = {"id": f"i{n}", "n": n, "letters": letters, "key": tag(k), "levels": info}
        clips[f"{it['id']}-ref"] = E.encode(lev["ref"], cache)
        for letter, g in letters.items():
            clips[f"{it['id']}-{letter}"] = E.encode(lev[g[0]], cache)
        items.append(it)
        print(f"card {n}/{len(cards)}: {renders} renders", flush=True)
    build = hashlib.sha256(f"{json.dumps([i['letters'] for i in items])}{time.time_ns()}".encode()).hexdigest()[:12]
    page, css, js = LE.page_html(items, clips, build, len(items))
    shown = [w for w in ("fr-", "Cen", "LOUDAR", "fresh", "tuned") if w in page.split('<script id="clips"')[0]]
    if shown:
        raise SystemExit(f"the page names {shown}")
    page_dir().mkdir(parents=True, exist_ok=True)
    (page_dir() / "page.html").write_text(page)
    (page_dir() / "artifact.html").write_text(LE.artifact_page(page, css, js, 1).replace("Five Presets Check",
                                                                                          "Four Presets Check"))
    FW.save(kp, {"plan": PLAN, "build": build, "seed": PAGE_SEED, "renders": renders, "items": items,
                 "draw_sha256": S.file_sha(FW.draw_path()), "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    print(f"FRESH PAGE: {len(items)} cards, build {build}, {renders} renders; key sha256 {S.file_sha(kp)} "
          f"(into {PHASE_PAGE} before the sitting)")


def held_seconds(h):
    """(Pure.) The held half's seconds on the record (`scratch_loudar.HALVES`, = `pretrain_set.HALVES`)."""
    from learn import scratch_loudar as SL

    return SL.HALVES[h]


def cmd_ear(args):
    """The sitting (zero renders): the export unblinded per card (`ladder_ear.unblind`, ties allowed), the exact
    one-sided sign tests (ties dropped) of fr-true against Cen (the page's validity) and fr-tuned against Cen (the
    ear figure; fr-tuned against fr-rel beside), then EAR_TABLE's line with the audited XD code. -> ear.json."""
    m = require_fresh(PHASE_DRY, PHASE_ANSWERS, PHASE_OUTCOME, PHASE_PAGE)
    S.never_overwrite(ear_path())
    from learn import ear_eat as EE
    from learn import ladder_ear as LE

    kp = page_dir() / "key.json"
    why = FW.hash_refusal(m, PHASE_PAGE, "sha256", S.file_sha(kp))
    if why:
        raise SystemExit(why)
    key = json.loads(kp.read_text())
    text = pathlib.Path(args.store).read_text()
    ex = EE.stored_answers(text)
    if ex.get("build") != key["build"]:
        raise SystemExit(f"build {ex.get('build')}, the page's is {key['build']}")
    heard = []
    for it in key["items"]:
        h = LE.unblind(dict(it, letters={k: tuple(v) for k, v in it["letters"].items()}),
                       (ex.get("answers") or {}).get(it["id"]))
        heard.append({c: v["rank"] for c, v in h.items()} if h else None)
    true_r = ear_reading(*ear_counts(heard, TRUE, "cen"))
    tuned_r = ear_reading(*ear_counts(heard, TUNED, "cen"))
    rel_r = ear_reading(*ear_counts(heard, TUNED, REL))
    code = (m.get(PHASE_OUTCOME) or {}).get("code")
    line = ear_line(code, tuned_r["reading"], true_r["reading"])
    FW.save(ear_path(), {"plan": PLAN, "build": key["build"], "answers_sha256": hashlib.sha256(text.encode())
                         .hexdigest(), "code": code, "true_vs_cen": true_r, "tuned_vs_cen": tuned_r,
                         "tuned_vs_rel": rel_r, "line": line, "cards_ranked": sum(h is not None for h in heard),
                         "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    print(f"FRESH EAR: {line['line']} ({tuned_r['wins']}-{tuned_r['losses']} against Cen; fr-true "
          f"{true_r['wins']}-{true_r['losses']}); then {line['then']}; sha256 {S.file_sha(ear_path())}")


COMMANDS = {"prep": cmd_prep, "guitars": cmd_guitars, "search": cmd_search, "answers": cmd_answers,
            "score": cmd_score, "read": cmd_read, "page": cmd_page, "ear": cmd_ear}
ROW_COMMANDS = ("search", "answers", "score")


def main(argv=None):
    import sys

    root = pathlib.Path(__file__).resolve().parents[1]
    for p_ in (str(root), str(root / "research")):
        if p_ not in sys.path:
            sys.path.insert(0, p_)
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=sorted(COMMANDS))
    ap.add_argument("--row", choices=ROWS)
    ap.add_argument("--shard", type=S._shard, default=(0, 1))
    ap.add_argument("--rerun", action="store_true", help="search or score again, once, only the refused parts (S1)")
    ap.add_argument("--store", help="ear: the sitting's export")
    args = ap.parse_args(argv)
    if args.cmd in ROW_COMMANDS and not args.row:
        ap.error(f"{args.cmd} takes --row")
    if args.cmd not in ROW_COMMANDS and args.row:
        ap.error(f"{args.cmd} takes no --row")
    if args.cmd not in ("search", "score") and (args.shard != (0, 1) or args.rerun):
        ap.error(f"{args.cmd} takes no --shard or --rerun")
    if args.cmd == "ear" and not args.store:
        ap.error("ear takes --store")
    COMMANDS[args.cmd](args)


if __name__ == "__main__":
    main()
