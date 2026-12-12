"""brd-open: the stock-DI swap (the stock-DI swap plan, 2026-12-09, its review PASS WITH 8 BINDING AMENDMENTS B1-B8 and
N3; ledger `board` `phase_product_stock`, later `_sets`, `_answers`, `_outcome` and `_adopted`). The product's model
path renders each amp's answer through the class's two stock DIs to pick the amp and the output gain
(`product_path.cmd_render`, `cmd_pick`). Those four sections are Cambridge-MT's. The user's D2 (c), 2026-12-09: swap
them for CC BY 4.0 sections (Guitar-TECHS P1/P2, EGFxSet), with its own check. The swap is data only: `a1/plan.json`'s
`stock` and `ls/s-table.json` under `pipeline_fix.out_dir()`; `learn/product_path.py`, `learn/product_rebuild.py` and
`scripts/model_preset.py` stay byte-unchanged. This module runs the check on the 26 sealed parity songs (8 clean, 18
crunch) against brd-prod (0.7.133), never touching a sealed folder (B5) and never writing under pipeline-fix/ before S5.

    S1 (zero renders; the torch venv: pYIN and the measure step)
    $TORCH -m learn.product_stock plan --data-dir ~/ndsp-presets            # the 26 songs, sealed inputs, B5 manifest
    $TORCH -m learn.product_stock candidates --set open-m|open-r --data-dir ~/ndsp-presets   # cut / copy the sections
    $TORCH -m learn.product_stock check-sets --data-dir ~/ndsp-presets      # licence, hum, held-out, activity, clip,
                                                                            # length, B8; seal line for _sets
    $TORCH -m learn.product_stock repick --data-dir ~/ndsp-presets          # zero renders: the 26 sealed picks
    S2 (renders: 48 control, 336 a set; live first: table --set live, render --set live --anymac, pick --set live,
        then control; then per set table, render shards, pick; then answers)
    $MAIN -u -m learn.product_stock table --set live|open-m|open-r --data-dir ~/ndsp-presets      # 24 renders
    $MAIN -u -m learn.product_stock render --set S [--anymac] [--shard k/3] --data-dir ~/ndsp-presets   # 12 a song
    $TORCH -m learn.product_stock pick --set S --data-dir ~/ndsp-presets
    $MAIN -m learn.product_stock control --data-dir ~/ndsp-presets          # the controls read (zero renders)
    $MAIN -m learn.product_stock answers --data-dir ~/ndsp-presets          # per song, the set chosen; seal _answers
    S3 (renders: B3's check, the searches, the cards; the chosen set, or --set for the other one after SDS-worse)
    $MAIN -m learn.product_stock peak-check --data-dir ~/ndsp-presets       # B3 (b), zero renders
    $MAIN -u -m learn.product_stock gain-check --data-dir ~/ndsp-presets    # B3 (a), 2 same-amp songs a class
    $MAIN -u -m learn.product_stock search --first 2 | --shard k/3 --data-dir ~/ndsp-presets
    $MAIN -m learn.product_stock write --data-dir ~/ndsp-presets            # model_preset --write-only on our copies
    $MAIN -u -m learn.product_stock cards [--shard k/3] --data-dir ~/ndsp-presets
    $MAIN -m learn.product_stock outcome --data-dir ~/ndsp-presets          # SDS, SDL, B1 rows, N3; seal _outcome
    S5 (after the audited outcome and the orchestrator's go; nothing live; once each)
    $MAIN -m learn.product_stock adopt-check --data-dir ~/ndsp-presets      # zero renders, no write: the checks and
                                                                            # the restore line (adopt/check.json)
    $MAIN -m learn.product_stock adopt --data-dir ~/ndsp-presets            # zero renders: the switch (adoption.json)
    $MAIN -u -m learn.product_stock adopt-runs --data-dir ~/ndsp-presets    # two real model_preset runs and a card
                                                                            # each; seal line for _adopted
    Any time (zero renders): `live-check` (B4: no product-path or board run live), `manifest-check` (B5), `table`,
    `declare`.

Every number is by the score (J0) unless heard. Records stay under <data>/product-stock/; git gets set names, dataset
file names, start seconds, sha256, counts and codes. Standard library at import.

B4 for the other runners (the delay page's runner, Any-Mac U3/U5): call `stock_now(data)` at plan time and per song,
keep it in the records, and refuse with `stock_refusal(planned, now)` on a change and `mixed_stock_refusal(records)`
on a page that would mix stocks; hold a `run_marker(name, data)` while running so S5's `live_refusal` sees the run.
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import json
import math
import os
import pathlib
import re
import shlex
import statistics
import sys
import time

from learn import product_parity as PP
from learn import product_parity_crunch as PC

# --- names (grepped free in docs, learn, scripts, tests and the ledger before use) ----------------------------------------

PHASE = "phase_product_stock"
KEY_SETS, KEY_ANSWERS = PHASE + "_sets", PHASE + "_answers"
KEY_OUTCOME, KEY_ADOPTED = PHASE + "_outcome", PHASE + "_adopted"
ENTRY, OPPONENT, PAGE = "brd-open", "brd-prod", "brdo-1"
ROOT_DIR = "product-stock"
SETS = ("open-m", "open-r")          # the two candidate sets (the plan's), in the declared order
LIVE = "live"                        # the stock in use today (Cambridge-MT), the controls' set
TIE_SET = "open-r"                   # the choice rule's tie
CLASSES = ("clean", "crunch")
AMPS = ("pr12", "sw50r", "ac20")     # `product_path.AMPS` (a test holds it)
ANYMAC_SONGS = {"clean": "635f78ef5f20", "crunch": "63058735d1d4"}   # Any-Mac's two parity songs (the control)
CONTROL_SONGS = tuple(ANYMAC_SONGS.values())   # S3's card-path control: the parity's sealed preset rendered again
LIVE_FILES = {"stock_dis": "a1/plan.json", "s_table": "ls/s-table.json"}   # under pipeline_fix.out_dir()
SEALED_ROOTS = (PP.ROOT_DIR, PC.ROOT_DIR)                                   # B5: read only, a manifest before and after
SCHEMA = {k: f"product-stock-{k}-1" for k in ("plan", "set", "checks", "table", "control", "answers", "b3a", "b3b",
                                               "cards", "outcome", "manifest", "repick", "marker", "adopt")}

# the reads (the house's)
WITHIN_LN = PP.WITHIN_LN             # an interval inside +-0.05 is "not readable by the score"
SONG_LN = PP.SONG_LN                 # songs beyond +-0.10 each way are counted
PASS_LN = -0.10                      # "passes" only at -0.10 or beyond
# the controls and the checks
TABLE_TOL_DB = 0.05                  # the runner's s-table against the live one (S2 control 1)
GAIN_STEP_DB = 0.1                   # `loudness_step.STEP_DB`: one step of the plugin's output gain
B3_REL = 1e-3                        # B3 (a): J0 at the old and the new gain agree within this, relative
B3_PEAK_DB = 0.1                     # B3 (a): the peak moves by the gain change within this
CONTROL_REL = 1e-3                   # an old card's J0 against the sealed J0 of the same preset (the card path)
B3_PER_CLASS = 2                     # B3 (a): same-amp routed songs a class
B3A_RENDERS = 8                      # B3 (a) a song: two presets through the carrier and the true DI, each fresh+primed
SDL_WORSE_DB = 1.0                   # SDL-worse: the paired median gap to S grows by more than 1 dB
SDL_BANDS_DB = (1.0, 2.0)            # beside: counts within 1 dB and 2 dB
CLIP_BAND_HZ = (80.0, 8000.0)        # B8: the band the measure step's wanted correction is read on (r1_di.FMIN up)
MEASURE_CLIP_DB = 15.0               # B8: `direc_check.eq_to`'s clip
DUAL_MONO_CORR, DUAL_MONO_DB = 0.999, 0.1   # B8: a stereo source is dual-mono at r >= 0.999 and RMS within 0.1 dB

# the candidate rule (S1)
SECTION_S, LEAD_S, HOP_S = 10.0, 0.25, 0.5   # `pretrain_set.SEC_S`, `TRIM_S`; the 0.5-s hop of `r1_di`
GT_DIRS = ("guitar-techs/P1-downloads/P1_scales", "guitar-techs/P1-downloads/P1_chords",
           "guitar-techs/P2-downloads/P2_scales", "guitar-techs/P2-downloads/P2_chords")   # each /audio/directinput
GT_BANDS = {"guitar-techs/P1-downloads": "Guitar-TECHS P1", "guitar-techs/P2-downloads": "Guitar-TECHS P2"}
LICENCES = {"guitar-techs/P1-downloads": ("cc-by-4.0", 14963133), "guitar-techs/P2-downloads": ("cc-by-4.0", 14963133),
            "egfxset": ("cc-by-4.0", 7044411)}     # record.json: metadata.license.id and id
RIFF_SOURCES = {"guitar-techs": "guitar-techs/P1-downloads", "egfxset": "egfxset"}   # riffs.json's `source`
OPEN_R = {"clean": ("chords", "line-mid"), "crunch": ("line", "chords-high")}        # the shipped riffs (the plan's)
RIFF_MIN_S = 9.9                     # a riff plays at least this much of the section (they are 9.945 to 10.0 s)

CANDIDATE_RULE = {
    "open-m": "four 10.25-s sections (0.25 s lead-in, then 10 s) cut from Guitar-TECHS P1 and P2 direct-input scales "
              "and chords (48 kHz, 24-bit FLAC): for each stock DI in use (clean 1, clean 2, crunch 1, crunch 2), the "
              "nearest 10-s window by `r1_di.distance` (pYIN register, texture and density, `r1_di.track` on each "
              "file, `r1_di.seg_features` on the window, at least 80% active), on a 0.5-s hop, each on a distinct file; "
              "assigned greedily, the smallest distance first. Out: P3 (never used), the single-note and technique "
              "files, `pretrain_set.HUM_SUSPECT`, anything `clean_di.refuse_held_out` refuses, a file the user "
              "dropped (D-a), any window that clips or fails B8 (the next nearest is taken)",
    "open-r": "the shipped riffs, nothing new ships: clean `chords` and `line-mid`, crunch `line` and `chords-high` "
              "(samples/riffs, riffs.json's sha256), copied bit-exact; start 0, so the 0.25-s lead-in is silence. "
              "The clean `chords` riff is synthetic (EGFxSet single notes retuned, denoised above 3 kHz, assembled): "
              "the user is told at D-a",
    "checks": "zero renders, every section: the source's licence record reads cc-by-4.0 with its Zenodo id; not P3, "
              "not on the hum list, not held out, not dropped by the user; at least 80% active (r1_di); no clipping "
              "(`clean_di.clip_runs`: one flat top near full scale, else three); the length (open-m 10.25 s, a riff "
              "at least 9.9 s); B8 (the orchestrator's call on the code review, 2026-12-09): the measure step's own "
              "consequence decides, the section after `song_bank.measure` against the average guitar, each level-free, "
              "mean |dB| over 80 Hz - 8 kHz, at or under the worst stock section in use (3.5 dB today; the 2026-11-22 "
              "clip is a known fault of the current stock too); beside, its max dB and the share of the band's bins "
              "whose wanted correction lies beyond +-15 dB; a stereo source dual-mono over the cut span (r >= 0.999, "
              "RMS within 0.1 dB) or its left channel taken and declared",
    "unfit": "a set failing a check is SDS-unfit: open-m is recut by the same rule without the failing file; open-r "
             "has no recut and is out",
}
CHOICE_RULE = ("declared before any render: the set with fewer amp changes on the 26 songs against the sealed picks; a "
               "tie goes to open-r; a set that is SDS-unfit is out; never by score. The count is in-sample (the set is "
               "chosen on these songs): a lower bound on other songs (N1)")

# --- the tables ------------------------------------------------------------------------------------------------------------

SDS_TABLE = (
    {"code": "SDS-stopped", "when": "a control fails (the s-table, the Any-Mac songs' pick, the 26 repicks, an old card "
                                    "off its sealed J0), a sealed file is missing or changed (B5), the model's data "
                                    "changed mid-run (B4), or a technical stop",
     "then": "fix, rerun; nothing is read"},
    {"code": "SDS-unfit", "when": "a set fails a zero-render check (licence record, hum list, held out, activity, "
                                  "clipping, length, B8, the user's drop)",
     "then": "open-m: recut by the same rule, rerun step 3 for it; open-r: out"},
    {"code": "SDS-same", "when": "no amp differs on the 26 and every song's kind is 'gain' (B3 held: no song "
                                 "searched)",
     "then": "adopt (with SDL); report the gain changes"},
    {"code": "SDS-worse", "when": "the pooled 90% interval of ln(J0 new / J0 old) on half B lies wholly above 0, or "
                                  "the changed-amp songs' interval does (B1)",
     "then": "this set is out; step 4 once on the other set; both worse: the user, D-c (D2 (a) or (d))"},
    {"code": "SDS-level", "when": "the pooled interval lies inside +-0.05",
     "then": "adopt (with SDL); say 'not readable by the score on 26 songs (inside +-0.05); not shown worse; F changed "
             "amp; n beyond +-0.10 each way' (B2), never 'equal'"},
    {"code": "SDS-better", "when": "the pooled interval lies wholly below 0",
     "then": "adopt (with SDL); 'decided better by the score' (passes only at a mean of -0.10 or beyond); not a heard "
             "claim"},
    {"code": "SDS-open", "when": "anything else: the score can't settle it",
     "then": "D-b: page brdo-1 (its own amendment first), or adopt as 'not shown worse by the score', allowed only if "
             "neither the pooled nor the changed-amp interval lies wholly above 0 (B1)"},
)
SDS_CODES = tuple(c["code"] for c in SDS_TABLE)
ADOPTING = ("SDS-same", "SDS-level", "SDS-better")

SDL_TABLE = (
    {"code": "SDL-stopped", "when": "a song's loudness row is missing (its old or new preset, or S on its amp, through "
                                    "the true DI)",
     "then": "fix, rerun; no adoption reads SDL"},
    {"code": "SDL-worse", "when": "the paired median over the 26 songs of (|new - S| - |old - S|), each preset's LUFS "
                                  "against the factory start S on its own amp through the song's true DI, is more "
                                  "than +1 dB",
     "then": "adoption waits for the user's word (D-e), in every adopting cell and on D-b's adopt"},
    {"code": "SDL-ok", "when": "otherwise",
     "then": "no loudness hold"},
)
SDL_CODES = tuple(c["code"] for c in SDL_TABLE)

USER_DECISIONS = (
    {"id": "D-a", "question": "listen to the candidate sections (at most 8 clips of 10 s) and keep or drop each, or "
                              "waive; told that open-r's chords riff is synthetic",
     "when": "S1, beside S2"},
    {"id": "D-b", "question": "SDS-open: sit page brdo-1 on the changed-amp songs, or adopt as 'not shown worse by "
                              "the score' (only if neither interval lies wholly above 0)",
     "when": "after S3's audited outcome"},
    {"id": "D-c", "question": "both sets SDS-worse: D2 (a) ship Cambridge-MT's with attribution, or (d) ask "
                              "Cambridge-MT",
     "when": "after the second set's outcome"},
    {"id": "D-d", "question": "decided by D2 (c), reported as a fact: this Mac's product switches too at adoption "
                              "(0.7.134)",
     "when": "decided"},
    {"id": "D-e", "question": "SDL-worse: adopt anyway, or not",
     "when": "after S3's audited outcome, on an adopting cell or D-b's adopt"},
)


# --- the pure parts: the reads ---------------------------------------------------------------------------------------------

def t90(df):
    return PP.t90(df)


def interval(lns, tq=None):
    """(Pure, given the t quantile.) {n, mean, lo90, hi90, beyond_plus, beyond_minus} of per-song ln ratios: a 90%
    t interval by song; n=1 gives an infinite half-width; n=0 or a non-finite value gives Nones."""
    lns = [float(v) for v in lns]
    n = len(lns)
    if n == 0 or not all(math.isfinite(v) for v in lns):
        return {"n": n, "mean": None, "lo90": None, "hi90": None, "beyond_plus": None, "beyond_minus": None}
    mean = sum(lns) / n
    if n > 1:
        sd = math.sqrt(sum((v - mean) ** 2 for v in lns) / (n - 1))
        h = (tq or t90)(n - 1) * sd / math.sqrt(n)
    else:
        h = math.inf
    return {"n": n, "mean": mean, "lo90": mean - h, "hi90": mean + h,
            "beyond_plus": sum(v > SONG_LN for v in lns), "beyond_minus": sum(v < -SONG_LN for v in lns)}


def place(read):
    """(Pure.) Where an interval lies: {above: wholly above 0, inside: inside +-WITHIN_LN, below: wholly below 0}.
    A missing read is none of them."""
    lo, hi = (read or {}).get("lo90"), (read or {}).get("hi90")
    if lo is None or hi is None:
        return {"above": False, "inside": False, "below": False}
    return {"above": lo > 0, "inside": -WITHIN_LN < lo and hi < WITHIN_LN, "below": hi < 0}


def cluster_interval(lns, clusters, tq=None):
    """(Pure.) Beside only: the interval over cluster means ({tag: ln}, {tag: cluster}; a tag with no cluster is its
    own)."""
    by = {}
    for t, v in lns.items():
        by.setdefault(clusters.get(t, t), []).append(v)
    out = interval([sum(v) / len(v) for v in by.values()], tq)
    out["clusters"] = len(by)
    return out


def sds_code(stopped, unfit, changed, all_gain, pooled, changed_read):
    """(Pure.) The one SDS_TABLE cell (first match wins). changed: the number of songs whose amp differs; all_gain:
    every song's kind is "gain" (no song searched: B3 held); pooled, changed_read: `place` of the pooled and the
    changed-amp intervals. A same-amp set with a song searched (B3 failed) reads its intervals."""
    if stopped:
        return "SDS-stopped"
    if unfit:
        return "SDS-unfit"
    if changed == 0 and all_gain:
        return "SDS-same"
    if pooled["above"] or changed_read["above"]:
        return "SDS-worse"
    if pooled["inside"]:
        return "SDS-level"
    if pooled["below"]:
        return "SDS-better"
    return "SDS-open"


def sds_states():
    """Every (stopped, unfit, changed, all_gain, pooled place, changed place) state the reads can reach (`place`'s
    combinations: inside may sit with above or below; above and below never together; all_gain only with no amp
    changed, since a changed amp is never a "gain" song)."""
    places = [{"above": a, "inside": i, "below": b} for a in (False, True) for i in (False, True)
              for b in (False, True) if not (a and b)]
    return [(s, u, c, g, p, q) for s in (False, True) for u in (False, True) for c in (0, 1, 10)
            for g in (False, True) if not (g and c) for p in places for q in places]


def sds_table_problems():
    """(Pure.) The guard: every state hits one known cell and every cell is hit. -> [problems]."""
    out, hit = [], set()
    for st in sds_states():
        c = sds_code(*st)
        if c not in SDS_CODES:
            out.append(f"{st} -> unknown {c}")
        hit.add(c)
    return out + [f"{c} is never hit" for c in SDS_CODES if c not in hit]


def db_adopt_allowed(pooled, changed_read):
    """(Pure.) B1: D-b's 'adopt as not shown worse' only if neither interval lies wholly above 0."""
    return not (pooled["above"] or changed_read["above"])


def sds_line(code, pooled, changed_n, n_songs):
    """(Pure.) The cell's wording (B2: never 'equal'; every number by the score)."""
    if code == "SDS-level":
        return (f"not readable by the score on {n_songs} songs (inside +-{WITHIN_LN}); not shown worse; {changed_n} "
                f"changed amp; {pooled.get('beyond_plus')} beyond +{SONG_LN} and {pooled.get('beyond_minus')} beyond "
                f"-{SONG_LN}")
    if code == "SDS-better":
        m = pooled.get("mean")
        return ("decided better by the score" + (" (passes: mean at -0.10 or beyond)" if m is not None and m <= PASS_LN
                                                  else " (does not pass: mean above -0.10)") + "; not a heard claim")
    if code == "SDS-same":
        return "no amp changed on the 26 songs; only the output gain moves"
    return next(c["then"] for c in SDS_TABLE if c["code"] == code)


def sdl_rows(rows):
    """(Pure.) The loudness rows' read. rows: {tag: {old, new, s_old, s_new (LUFS through the true DI), peak_old,
    peak_new (dBFS), clamp_old, clamp_new (bool)}}; a None value marks a missing row. -> {code, median_delta, ...}."""
    complete = bool(rows) and all(all(r.get(k) is not None for k in ("old", "new", "s_old", "s_new"))
                                  for r in rows.values())
    if not complete:
        return {"code": "SDL-stopped", "missing": sorted(t for t, r in rows.items()
                                                          if any(r.get(k) is None for k in ("old", "new", "s_old",
                                                                                           "s_new")))}
    gap_old = {t: abs(r["old"] - r["s_old"]) for t, r in rows.items()}
    gap_new = {t: abs(r["new"] - r["s_new"]) for t, r in rows.items()}
    delta = [gap_new[t] - gap_old[t] for t in rows]
    med = statistics.median(delta)
    beside = {f"within_{b:g}_db": {"old": sum(g <= b for g in gap_old.values()),
                                   "new": sum(g <= b for g in gap_new.values())} for b in SDL_BANDS_DB}
    beside["clamped"] = {"old": sum(bool(r.get("clamp_old")) for r in rows.values()),
                         "new": sum(bool(r.get("clamp_new")) for r in rows.values())}
    beside["over_0_dbfs"] = {"old": sum((r.get("peak_old") or -math.inf) > 0 for r in rows.values()),
                             "new": sum((r.get("peak_new") or -math.inf) > 0 for r in rows.values())}
    beside["median_gap_db"] = {"old": statistics.median(gap_old.values()), "new": statistics.median(gap_new.values())}
    return {"code": "SDL-worse" if med > SDL_WORSE_DB else "SDL-ok", "median_delta_db": med, "songs": len(rows),
            "beside": beside}


def sdl_table_problems():
    """(Pure.) The SDL guard: a missing row stops, a median growth over 1 dB is worse, else ok; every cell hit."""
    base = {"old": -20.0, "new": -20.0, "s_old": -20.0, "s_new": -20.0}
    cases = {"SDL-stopped": {"a": {**base, "new": None}}, "SDL-worse": {"a": {**base, "new": -18.5}},
             "SDL-ok": {"a": {**base, "new": -19.5}}}
    out = [f"{want}: got {sdl_rows(rows)['code']}" for want, rows in cases.items() if sdl_rows(rows)["code"] != want]
    if sdl_rows({})["code"] != "SDL-stopped":
        out.append("no rows must stop")
    return out


def next_step(sds, sdl, db_allowed):
    """(Pure.) What follows the outcome: the SDS cell's then, with SDL's hold (B7) on every adopting path."""
    if sds in ("SDS-stopped", "SDS-unfit", "SDS-worse"):
        return next(c["then"] for c in SDS_TABLE if c["code"] == sds)
    hold = " SDL-stopped: fix the loudness rows first." if sdl == "SDL-stopped" else (
        " SDL-worse: adoption waits for the user's word (D-e)." if sdl == "SDL-worse" else "")
    if sds in ADOPTING:
        return "adopt at S5 after the audit and the orchestrator's go." + hold
    return ("D-b: page brdo-1, or adopt as 'not shown worse by the score'" +
            ("" if db_allowed else " (not allowed: an interval lies wholly above 0)") + "." + hold)


# --- the pure parts: the set, the answers, the kinds -------------------------------------------------------------------

def choose_set(changes, unfit=()):
    """(Pure.) CHOICE_RULE: {set: amp changes} -> the set with fewer changes; a tie to TIE_SET; unfit sets out. None
    when no set is left."""
    left = {s: n for s, n in changes.items() if s not in set(unfit)}
    if not left:
        return None
    best = min(left.values())
    tied = sorted(s for s, n in left.items() if n == best)
    return TIE_SET if TIE_SET in tied else tied[0]


def answer_row(old_pre, new_pre, route_old):
    """(Pure.) One song's answer on a set: the sealed pick (old) against the set's (new), and the sealed route.
    -> {amp_old, amp_new, changed, gain_old, gain_new, delta_db, route_old, reason_old, clamp_old, clamp_new}."""
    g0, g1 = float(old_pre["output_gain"]["to"]), float(new_pre["output_gain"]["to"])
    return {"amp_old": old_pre["amp"], "amp_new": new_pre["amp"], "changed": old_pre["amp"] != new_pre["amp"],
            "gain_old": g0, "gain_new": g1, "delta_db": round(g1 - g0, 6),
            "route_old": (route_old or {}).get("route"), "reason_old": (route_old or {}).get("reason"),
            "clamp_old": bool(old_pre["output_gain"].get("shortfall")),
            "clamp_new": bool(new_pre["output_gain"].get("shortfall"))}


START_FREE_FALLBACKS = ("carrier", "rebuild")   # fallbacks decided before the start preset is read


def kind_of(row, b3a_ok, b3b_ok):
    """(Pure.) How a song's new product preset is made: "gain" (the sealed product preset with the new output gain:
    same amp, and a routed song only when B3 (a) passed for its class and B3 (b) for it); "search" (the real search
    from the new start: a changed amp on a routed song, or a same-amp routed song that failed B3); "model" (a fallback
    whose reason is decided before the start, so it falls back again: brd-model's new preset). A fallback for another
    reason is searched (its reason depends on the start)."""
    routed = row["route_old"] == "rebuild"
    if not routed and row["reason_old"] not in START_FREE_FALLBACKS:
        return "search"
    if not row["changed"]:
        return "gain" if (not routed or (b3a_ok and b3b_ok)) else "search"
    return "search" if routed else "model"


def b3a_pick(rows, cls_of, n=B3_PER_CLASS):
    """(Pure.) B3 (a)'s songs: in each class the n same-amp routed songs with the largest |gain change| (ties in
    plan order). rows: {tag: answer_row} in plan order. -> {cls: [tags]}."""
    out = {}
    for c in CLASSES:
        cand = [(i, t) for i, t in enumerate(rows) if cls_of[t] == c and rows[t]["route_old"] == "rebuild"
                and not rows[t]["changed"]]
        cand.sort(key=lambda it: (-abs(rows[it[1]]["delta_db"]), it[0]))
        out[c] = [t for _, t in cand[:n]]
    return out


def b3a_ok_row(r, delta):
    """(Pure.) One B3 (a) song: J0 through the carrier (the search half) and through the true DI (both halves) at the
    old and the new gain agree within B3_REL, and each peak moves by delta within B3_PEAK_DB. -> [problems]."""
    out = []

    def rel(a, b):
        return abs(a / b - 1) if (isinstance(a, (int, float)) and isinstance(b, (int, float)) and b
                                  and math.isfinite(a) and math.isfinite(b)) else math.inf
    if rel(r["carrier"]["new"]["value"], r["carrier"]["old"]["value"]) > B3_REL:
        out.append("carrier J0")
    for h in ("A", "B"):
        if rel(r["true"]["new"]["j0"][h], r["true"]["old"]["j0"][h]) > B3_REL:
            out.append(f"true-DI J0 {h}")
    for k in ("carrier", "true"):
        pk0, pk1 = r[k]["old"]["peak"], r[k]["new"]["peak"]
        if not (isinstance(pk0, (int, float)) and isinstance(pk1, (int, float))) or abs(pk1 - pk0 - delta) > B3_PEAK_DB:
            out.append(f"{k} peak")
    return out


def search_evals(rec):
    """(Pure.) Every evaluation a search record holds, in order: step 1's trials, step 2's trace, the final fresh
    render: [(where, value, peak)]."""
    out = [("step1", e.get("value"), e.get("peak_dbfs")) for e in (rec.get("step1") or {}).get("trials") or []]
    out += [("step2", e.get("value"), e.get("peak_dbfs")) for e in (rec.get("step2") or {}).get("trace") or []]
    ff = rec.get("final_fresh") or {}
    if ff:
        out.append(("final", ff.get("value"), ff.get("peak_dbfs")))
    return out


def peak_check(rec, delta):
    """(Pure apart from the declared bound.) B3 (b): with every peak in a sealed search shifted by `delta` dB (the
    output gain's change), the search's peak bound (`full_controls_c2.peak_bound` of the start's peak) and every
    evaluation's `scratch_search.usable` stand as sealed. Stricter than the review's (start and final only): every
    choice the search made reads the same. -> {ok, changed: [(where, index)], bound_old, bound_new}."""
    from learn import full_controls_c2 as C2
    from learn import scratch_search as SS

    trials = (rec.get("step1") or {}).get("trials") or []
    if not trials:
        return {"ok": False, "why": "no step-1 trials in the record", "changed": []}
    p0 = trials[0].get("peak_dbfs")
    b0 = C2.peak_bound(p0)
    if rec["step1"].get("bound") is not None and abs(rec["step1"]["bound"] - b0) > 1e-9:
        return {"ok": False, "why": "the record's bound is not its start's", "changed": []}
    b1 = C2.peak_bound(None if p0 is None else p0 + delta)
    changed = []
    for i, (where, v, pk) in enumerate(search_evals(rec)):
        s0 = SS.usable(v, pk, b0) is None
        s1 = SS.usable(v, None if pk is None else pk + delta, b1) is None
        if s0 != s1:
            changed.append((where, i))
    return {"ok": not changed, "changed": changed, "bound_old": b0, "bound_new": b1}


def ampfit_screen(rows):
    """(Pure.) N3, beside only: on each changed-amp searched song, the amp whose final search value (carrier against
    the stem) is lower against the amp that is better through the true DI (lower J0 on half B). rows: {tag: {value_old,
    value_new, j0_old, j0_new}}. -> {n, agree, songs}."""
    use = {t: r for t, r in rows.items() if all(isinstance(r.get(k), (int, float)) and math.isfinite(r[k])
                                                for k in ("value_old", "value_new", "j0_old", "j0_new"))}
    agree = {t: (r["value_new"] < r["value_old"]) == (r["j0_new"] < r["j0_old"]) for t, r in use.items()}
    return {"n": len(use), "agree": sum(agree.values()), "songs": agree,
            "note": "beside only; the first screen of brd-ampfit (the amp picked on the song's own rebuilt DI), a "
                    "later entry with its own gate"}


def true_amp_rows(truth_amp, old_amp, new_amp):
    """(Pure.) Beside, crunch only (the clean songs' truths are real amps): how often the picked amp is the true amp,
    old against new. Dicts by tag."""
    tags = [t for t in truth_amp if t in old_amp and t in new_amp]
    return {"n": len(tags), "old": sum(old_amp[t] == truth_amp[t] for t in tags),
            "new": sum(new_amp[t] == truth_amp[t] for t in tags)}


# --- the pure parts: the candidate cut --------------------------------------------------------------------------------------

def windows(dur_s, lead=LEAD_S, sec=SECTION_S, hop=HOP_S):
    """(Pure.) The 10-s windows' starts in a file of dur_s seconds: from the lead-in on, on the hop, each ending
    inside the file."""
    out, k = [], 0
    while True:
        a = round(lead + k * hop, 6)
        if a + sec > dur_s + 1e-9:
            return out
        out.append(a)
        k += 1


def assign(targets, cands, ok=None):
    """(Pure, given `ok`.) CANDIDATE_RULE's assignment: targets {key: features}, cands [{file, start, ...features}]
    -> {key: cand + distance}, each on a distinct file, the smallest distance first (greedy), ties by key, file,
    start. `ok(cand)` (the window's clipping and B8 checks) is asked only of a pair the greedy would take; a window
    it refuses is never taken (the same as dropping it and assigning again)."""
    from learn import r1_di as R

    pairs = sorted(((R.distance(f, c), k, c["file"], c["start"], j) for k, f in targets.items()
                    for j, c in enumerate(cands)), key=lambda p: (p[0], p[1], p[2], p[3]))
    out, used, seen = {}, set(), {}
    for d, k, f, _, j in pairs:
        if k in out or f in used:
            continue
        if ok is not None:
            if j not in seen:
                seen[j] = bool(ok(cands[j]))
            if not seen[j]:
                continue
        out[k] = {**cands[j], "distance": d}
        used.add(f)
        if len(out) == len(targets):
            break
    return out


def set_doc(name, stock, extra=None):
    """(Pure.) A set's plan.json: `a1/plan.json`'s `stock` block (the four entries: unit, di, cls, di_path, start_s)
    for `amp_di_compare.a1_dir` to point at in process, and its records beside."""
    return {"schema": SCHEMA["set"], "phase": KEY_SETS, "set": name, "stock": stock, **(extra or {})}


def stock_problems(stock):
    """(Pure.) A stock block has the two classes, two entries each, every field, distinct files and dis."""
    out = []
    if sorted(stock) != sorted(CLASSES):
        return [f"classes {sorted(stock)}"]
    dis = []
    for c in CLASSES:
        if len(stock[c]) != 2:
            out.append(f"{c}: {len(stock[c])} entries")
        for s in stock[c]:
            miss = [k for k in ("unit", "di", "cls", "di_path", "start_s") if k not in s]
            if miss or s.get("cls") != c:
                out.append(f"{c}: an entry lacks {miss} or is another class")
            dis.append(s.get("di"))
    paths = [s.get("di_path") for c in CLASSES for s in stock[c]]
    if len(set(dis)) != len(dis) or len(set(paths)) != len(paths):
        out.append("two entries share a DI or a file")
    return out


def checks_problems(row):
    """(Pure.) One section's zero-render check row -> [failed checks]. row: {licence_ok, held_ok, hum_ok, dropped,
    active, clip_flagged, length_ok, measure_balance_off_db {mean, max}, b8_ref_db, dual_mono (None, True or False),
    channel}. B8 decides on the measured balance's mean; the bin share (measure_clip_share) is beside only."""
    out = []
    if not row.get("licence_ok"):
        out.append("licence")
    if not row.get("held_ok"):
        out.append("held out")
    if not row.get("hum_ok"):
        out.append("hum list")
    if row.get("dropped"):
        out.append("the user's drop")
    if not (isinstance(row.get("active"), (int, float)) and row["active"] >= 0.8):
        out.append("activity")
    if row.get("clip_flagged"):
        out.append("clipping")
    if not row.get("length_ok"):
        out.append("length")
    s, ref = (row.get("measure_balance_off_db") or {}).get("mean"), row.get("b8_ref_db")
    if not (isinstance(s, (int, float)) and isinstance(ref, (int, float)) and s <= ref + 1e-9):
        out.append("B8 measured balance")
    if row.get("dual_mono") is False and row.get("channel") is None:
        out.append("B8 stereo: not dual-mono and no channel declared")
    if row.get("dual_mono") is True and row.get("channel") is not None:
        out.append("B8 stereo: dual-mono but cut from one channel")
    return out


def dual_mono(chs):
    """(Pure, numpy.) Whether the channels (n x samples) are one signal: every channel against the first at r >=
    DUAL_MONO_CORR and RMS within DUAL_MONO_DB."""
    import numpy as np

    x = np.asarray(chs, np.float64)
    if x.ndim == 1 or x.shape[0] == 1:
        return True
    r0 = math.sqrt(float(np.mean(x[0] ** 2))) or 1e-30
    for c in x[1:]:
        r = float(np.corrcoef(x[0], c)[0, 1]) if np.std(c) > 0 and np.std(x[0]) > 0 else 0.0
        rc = math.sqrt(float(np.mean(c ** 2))) or 1e-30
        if r < DUAL_MONO_CORR or abs(20 * math.log10(rc / r0)) > DUAL_MONO_DB:
            return False
    return True


def measure_clip_share(x, band=CLIP_BAND_HZ, clip=MEASURE_CLIP_DB):
    """(numpy.) B8: the share of the band's bins whose wanted correction in `song_bank.measure` (avg - (own -
    own.mean()), before `direc_check.eq_to`'s clip) lies beyond +-clip dB, with the largest |correction|."""
    import numpy as np

    from learn import confirm_run as CR
    from learn.di_robustness import smoothed_spectrum
    from learn.direc import SPEC_N

    avg = np.load(CR.AVERAGE)
    own = smoothed_spectrum(np.asarray(x, np.float64))
    g = avg - (own - own.mean())
    f = np.fft.rfftfreq(SPEC_N, 1 / 48000)
    m = (f >= band[0]) & (f <= band[1])
    return float(np.mean(np.abs(g[m]) > clip)), float(np.max(np.abs(g[m])))


def measure_balance_off(x, band=CLIP_BAND_HZ):
    """(numpy.) B8's deciding measure: after `song_bank.measure`, the section's smoothed spectrum against the
    average guitar's, each level-free over the band: (mean |difference| dB, max |difference| dB). The fault's own
    consequence, in its own unit."""
    import numpy as np

    from learn import confirm_run as CR
    from learn import song_bank as SB
    from learn.di_robustness import smoothed_spectrum
    from learn.direc import SPEC_N

    avg = np.load(CR.AVERAGE)
    own = smoothed_spectrum(SB.measure(np.asarray(x, np.float64)))
    f = np.fft.rfftfreq(SPEC_N, 1 / 48000)
    m = (f >= band[0]) & (f <= band[1])
    d = (own - own[m].mean()) - (avg - avg[m].mean())
    return float(np.mean(np.abs(d[m]))), float(np.max(np.abs(d[m])))


def b8_ref():
    """B8's reference over the stock sections in use: {"balance_off_db": the largest mean (`measure_balance_off`;
    deciding), "share": the largest bin share (`measure_clip_share`; beside)}."""
    from learn import pretrain_set as PS

    xs = [PS.section_audio(s["di_path"], s["start_s"]) for c in CLASSES for s in live_stock()[c]]
    return {"balance_off_db": max(measure_balance_off(x)[0] for x in xs),
            "share": max(measure_clip_share(x)[0] for x in xs)}


# --- the pure parts: B4, B5, B6 --------------------------------------------------------------------------------------------

def stock_refusal(planned, now):
    """(Pure.) B4: why the stock and model data a run reads now differ from what it recorded, or None. Both
    {"model_data": {key: sha256}, "stock_audio": {cls: [sha256]}} (`stock_now`)."""
    if not isinstance(planned, dict) or not isinstance(now, dict):
        return "no stock record"
    bad = []
    for part in ("model_data", "stock_audio"):
        a, b = planned.get(part) or {}, now.get(part) or {}
        if sorted(a) != sorted(b):
            bad.append(f"{part} keys")
            continue
        bad += [f"{part}.{k}" for k in sorted(a) if a[k] != b[k]]
    return f"the stock or the model's data changed since the run's record ({bad}): stop (B4)" if bad else None


def mixed_stock_refusal(records, declared=None):
    """(Pure.) B4: a page or a set of runs must sit wholly on one stock: why not, or None. records: {name: stock
    record}; a song reusing a sealed 0.7.133 preset carries `old_stock_record()` as its record. declared: the page's
    declared base (e.g. `old_stock_record()`), when given every record must equal it."""
    keys = {json.dumps(r, sort_keys=True) for r in records.values() if r is not None}
    if any(r is None for r in records.values()):
        return f"runs without a stock record: {sorted(n for n, r in records.items() if r is None)} (B4)"
    if len(keys) > 1:
        return f"the runs sit on {len(keys)} stocks: one only (B4)"
    if declared is not None and keys and keys != {json.dumps(declared, sort_keys=True)}:
        return "the runs' stock is not the page's declared base (B4)"
    return None


RUN_PATTERNS = (r"learn\.product_(?!stock\b)\w+", r"learn\.board_\w+",
                r"learn\.loudness_step\b", r"learn\.amp_di_compare\b", r"model_preset\.py", r"route_canary\.py",
                r"learn\.product_stock\s+(table|render|pick|gain-check|search|cards|candidates|check-sets|repick)\b")


def live_from_ps(ps, own=(), markers=()):
    """(Pure.) B4: the product-path and board runs live now, from `ps` [(pid, command)] (RUN_PATTERNS) and run
    markers [{pid, name, ended}] whose pid is in ps and that have not ended. `own`: pids to leave out (this process
    and its parent). -> sorted [(pid, what)]."""
    alive = {p for p, _ in ps}
    out = set()
    for p, cmd in ps:
        if p in set(own):
            continue
        if any(re.search(rx, cmd) for rx in RUN_PATTERNS):
            out.add((p, cmd[:160]))
    for m in markers:
        if m.get("pid") in alive and not m.get("ended") and m.get("pid") not in set(own):
            out.add((m["pid"], f"marker {m.get('name')}"))
    return sorted(out)


def live_refusal(ps, own=(), markers=()):
    """(Pure.) S5 adopts only when nothing is live (B4): why not, or None."""
    got = live_from_ps(ps, own, markers)
    return f"runs live: {got}: S5 waits (B4)" if got else None


def manifest_refusal(before, now):
    """(Pure.) B5: the sealed folders' manifest now against the one taken before S2: why not equal, or None."""
    if before is None:
        return "no sealed-folder manifest taken (`plan` first)"
    a, b = before.get("files") or {}, now.get("files") or {}
    bad = sorted(set(a) ^ set(b)) + sorted(k for k in set(a) & set(b) if a[k] != b[k])
    return f"sealed folders changed ({len(bad)} files, first {bad[:5]}): SDS-stopped (B5)" if bad else None


def adopted_plan(old, stock):
    """(Pure.) B6: the new `a1/plan.json`: the old one with `stock` alone replaced (`units`, `phase`, `time` kept)."""
    return {**old, "stock": stock}


def plan_equality_problems(old, new):
    """(Pure.) B6: the new plan equals the old except `stock`, whose block is well formed."""
    out = []
    if sorted(old) != sorted(new):
        out.append(f"keys {sorted(set(old) ^ set(new))}")
    out += [f"{k} changed" for k in sorted(set(old) & set(new)) if k != "stock" and old[k] != new[k]]
    return out + stock_problems(new.get("stock") or {})


def table_names_problems(table_doc, plan_doc):
    """(Pure.) B6: the s-table's `stock` names equal plan.json's `di` names, class by class, in order."""
    want = {c: [s["di"] for s in ss] for c, ss in (plan_doc.get("stock") or {}).items()}
    got = table_doc.get("stock") or {}
    out = [] if sorted(want) == sorted(got) else [f"classes {sorted(want)} vs {sorted(got)}"]
    out += [f"{c}: {got.get(c)} vs {want[c]}" for c in sorted(want) if got.get(c) != want[c]]
    tab = table_doc.get("table") or {}
    for a in AMPS:
        for c in want:
            if len(((tab.get(a) or {}).get(c)) or []) != len(want[c]):
                out.append(f"table {a} {c}: not one value a DI")
    return out


def adoption_moves(set_name):
    """(Pure.) S5's moves under pipeline-fix/ (B6): each live file -> its Cambridge copy beside it, then the set's
    file written at the live path. -> [(live, aside)] relative paths."""
    return [(rel, str(pathlib.PurePosixPath(rel).with_suffix(f".cambridge{pathlib.PurePosixPath(rel).suffix}")))
            for rel in LIVE_FILES.values()]


def restore_moves(set_name, moves=None):
    """(Pure.) The restore's four moves, in order: per live file, the set's file aside as `<name>.<set>.json`, then
    the Cambridge copy back. -> [(source, target)]."""
    out = []
    for live, aside in moves or adoption_moves(set_name):
        mine = str(pathlib.PurePosixPath(live).with_suffix(f".{set_name}{pathlib.PurePosixPath(live).suffix}"))
        out += [(live, mine), (aside, live)]
    return out


def restore_checks(moves):
    """(Pure.) The restore's existence checks, all run before any move (the S0 re-check's carry-forward: no
    half-restore). Each move's source must exist and its target must not, as the chain will find them: a target that
    an earlier move frees (the live file, moved aside just before its Cambridge copy comes back) is checked as that
    earlier move's source instead. -> [(path, must_exist)], each path once."""
    freed, made, out = set(), set(), []
    for a, b in moves:
        if a not in made and (a, True) not in out:
            out.append((a, True))
        if b not in freed and (b, False) not in out:
            out.append((b, False))
        freed.add(a)
        made.add(b)
    return out


def restore_line(set_name, moves=None):
    """(Pure.) B6: the one-line restore for the ledger, relative to "$PF" (pipeline-fix/): the set's files moved aside
    (never deleted), the Cambridge files moved back. Every existence check runs first (`restore_checks`: the four
    sources exist, the two `.<set>` targets do not; the live targets are freed by the move before them), so a missing
    or present file stops the chain, non-zero, before any move: nothing is overwritten and nothing is half-restored.
    Each move keeps its own guard too (`mv -n` alone skips an existing target with exit 0)."""
    moves = restore_moves(set_name, moves)
    parts = ['cd "$PF"']
    parts += [f"[ -e {shlex.quote(p)} ]" if must else f"[ ! -e {shlex.quote(p)} ]"
              for p, must in restore_checks(moves)]
    for a, b in moves:
        qa, qb = shlex.quote(a), shlex.quote(b)
        parts += [f"[ -e {qa} ]", f"[ ! -e {qb} ]", f"mv -n {qa} {qb}"]
    return " && ".join(parts)


# --- paths, records, seals --------------------------------------------------------------------------------------------------

def data_root(data=None):
    return pathlib.Path(data or "~/ndsp-presets").expanduser()


def root(data=None):
    return data_root(data) / ROOT_DIR


def set_dir(name, data=None):
    return root(data) / "sets" / name


def work_root(name, data=None):
    return root(data) / "work" / name


def work(name, t, data=None):
    return work_root(name, data) / t


def plan_path(data=None):
    return root(data) / "plan.json"


def manifest_path(data=None):
    return root(data) / "sealed-manifest.json"


def pf_dir():
    from learn import pipeline_fix as P

    return P.out_dir()


def write_refusal(p, data=None):
    """(Pure on paths.) Nothing here writes under pipeline-fix/ (before S5) or in a sealed folder (B5), only under
    <data>/product-stock/: why not, or None."""
    p = pathlib.Path(p).expanduser().resolve()
    mine = root(data).resolve()
    if p != mine and mine not in p.parents:
        return f"{p}: writes go under {mine} only"
    return None


def _guard(p, data=None):
    why = write_refusal(p, data)
    if why:
        raise SystemExit(why)
    for r in SEALED_ROOTS:
        if (data_root(data) / r).resolve() in pathlib.Path(p).resolve().parents:
            raise SystemExit(f"{p}: a sealed folder (B5)")


def save_once(p, obj, data=None):
    _guard(p, data)
    p = pathlib.Path(p)
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=float) + "\n")
    tmp.replace(p)
    return obj


def save(p, obj, data=None):
    """A rewritable record beside (resume state, diagnostics)."""
    _guard(p, data)
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, default=float) + "\n")
    return obj


def read(p):
    p = pathlib.Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def file_sha(p):
    return PP.file_sha(p)


def sealed_doc(p, key, entry=None, field="sha256"):
    """The record at p, refused unless its sha256 is origin/main's ledger `key`'s `field`."""
    p = pathlib.Path(p)
    if not p.exists():
        raise SystemExit(f"{p}: missing")
    rec = ((PP.main_entry() if entry is None else entry) or {}).get(key) or {}
    want = rec.get(field) if field else rec.get("sha256")
    if not want:
        raise SystemExit(f"origin/main's ledger has no {key} {field}: merge the seal first")
    if want != file_sha(p):
        raise SystemExit(f"{p.name}'s sha256 {file_sha(p)[:12]} is not {key}'s {want[:12]}")
    return json.loads(p.read_text())


def stock_audio(stock):
    """{cls: [sha256 of each stock section's file]} of a stock block."""
    return {c: [file_sha(s["di_path"]) for s in ss] for c, ss in sorted(stock.items())}


def stock_now(data=None):
    """B4: the model's data as the product's stages read it (`board_model.model_data_now`: adopted-model.json, the
    s-table, a1/plan.json, the input level, the nets, the hold state) and the live stock sections' audio sha256.
    Other runners record it at plan time and per song (the delay page, Any-Mac U3/U5). It reads this Mac's live
    pipeline-fix/ files only (`data` is not used): an installed bundle elsewhere (Any-Mac U5's scratch install) is
    covered by U2's manifest hashes, not by this record."""
    from learn import board_model as BM

    md = BM.model_data_now()
    stock = json.loads((pf_dir() / LIVE_FILES["stock_dis"]).read_text())["stock"]
    return {"model_data": md, "stock_audio": stock_audio(stock)}


def old_stock_record(data=None, entry=None):
    """B4: the 0.7.133 (Cambridge) stock record, for runs that reuse sealed 0.7.133 presets without a product run
    (the delay page's 28 reused brd-prod presets): product-stock's plan.json `stock`, recorded by `plan` before any
    set exists and sealed in KEY_SETS before S5 can move the live files. Pass it as each reused song's record and as
    `mixed_stock_refusal`'s declared base. Refuses when `plan` has not run, and when plan.json is not the sealed one
    (KEY_SETS' `plan_sha256` on origin/main, or in `entry` when given: the S0 re-check's carry-forward)."""
    doc = read(plan_path(data))
    if not doc or not (doc.get("stock") or {}).get("model_data"):
        raise SystemExit("no product-stock plan.json with a stock record: run `plan` first (B4's old-stock base)")
    doc = sealed_doc(plan_path(data), KEY_SETS, entry, "plan_sha256")
    return json.loads(json.dumps(doc["stock"]))


def reused_records(tags, data=None, entry=None):
    """B4: {tag: the old-stock record} for songs whose sealed 0.7.133 presets are reused (`old_stock_record`)."""
    rec = old_stock_record(data, entry)
    return {t: json.loads(json.dumps(rec)) for t in tags}


def check_stock(planned, data=None):
    why = stock_refusal(planned, stock_now(data))
    if why:
        raise SystemExit(why + ": SDS-stopped")


@contextlib.contextmanager
def run_marker(name, data=None):
    """B4: a run marker under <data>/product-stock/live/<pid>.json for the run's life; at its end the marker is
    rewritten with `ended` (never deleted). S5's `live_refusal` reads the markers whose pid is alive and not ended."""
    p = root(data) / "live" / f"{os.getpid()}.json"
    body = {"schema": SCHEMA["marker"], "pid": os.getpid(), "name": name, "argv": sys.argv[1:4],
            "started": time.strftime("%Y-%m-%d %H:%M:%S"), "ended": None}
    save(p, body, data)
    try:
        yield p
    finally:
        save(p, {**body, "ended": time.strftime("%Y-%m-%d %H:%M:%S")}, data)


def markers(data=None):
    d = root(data) / "live"
    return [json.loads(f.read_text()) for f in sorted(d.glob("*.json"))] if d.is_dir() else []


def ps_now():
    from learn import ks_extend as X

    return X._ps()


def manifest_now(data=None):
    """B5: {relative path: sha256} of every file in the sealed parity work folders."""
    files = {}
    for r in SEALED_ROOTS:
        base = data_root(data) / r / "work"
        for f in sorted(base.rglob("*")) if base.is_dir() else []:
            if f.is_file():
                files[f.relative_to(data_root(data)).as_posix()] = file_sha(f)
    return {"schema": SCHEMA["manifest"], "roots": [f"{r}/work" for r in SEALED_ROOTS], "files": files}


def manifest_check(data=None):
    why = manifest_refusal(read(manifest_path(data)), manifest_now(data))
    if why:
        raise SystemExit(why)


# --- the songs (zero renders) -------------------------------------------------------------------------------------------------

def sources():
    """(clean, CLEAN source, its tags), (crunch, CRUNCH, its tags): the 26 sealed parity songs."""
    return (("clean", PP.CLEAN, tuple(PP.PARITY_TAGS)), ("crunch", PC.CRUNCH, tuple(PC.ORDER)))


def song_list():
    return [(t, c, s) for c, s, tags in sources() for t in tags]


def src_of(cls):
    return PP.CLEAN if cls == "clean" else PC.CRUNCH


def sealed_work(t, cls, data=None):
    return PP.work(t, data, src_of(cls))


SEALED_FILES = ("answers.json", "renders.json", "renders.npz", "preset.json", "route.json", "window.json", "window.npz",
                "rebuild.json", "rebuilt.npy", "carrier.json", "carrier.npy", "search.json", "search-rerun.json",
                "start.json")
COPY_FILES = ("answers.json", "window.json", "window.npz", "rebuild.json", "rebuilt.npy", "carrier.json",
              "carrier.npy")      # what a set's work folder takes from the sealed one (B5: copies, hashes checked)


def known_j0(cls, data=None):
    """{preset sha256: J0 on half B} sealed for the parity songs' presets (the parity plans' answers, the parity
    cards, crunch's gate rows): the control of the card path."""
    src = src_of(cls)
    plan = read(PP.plan_path(data, src)) or {}
    out = {}
    for t, s in (plan.get("songs") or {}).items():
        b = s.get("sealed_j0_B")
        if b is None:
            b = (s.get("sealed_j0") or {}).get("B")
        if s.get("answer_sha256") and b is not None:
            out[s["answer_sha256"]] = b
    for name in ("cards.json", "gate.json"):
        for t, c in ((read(PP.root(data, src) / name) or {}).get("songs") or {}).items():
            b = c.get("j0_B", (c.get("j0") or {}).get("B"))
            if c.get("preset_sha256") and b is not None:
                out[c["preset_sha256"]] = b
    return out


def sessions_of(data=None):
    """{tag: session} for the beside rows: brda-1's intake sessions (clean), brdd-1's draw session ids (crunch)."""
    from learn import board_dyn_page as PD
    from learn import board_realamp_run as RAR

    out = {}
    intake = read(RAR.root(data) / "intake.json") or {}
    for t, s in (intake.get("songs") or {}).items():
        if s.get("session"):
            out[t] = f"clean:{s['session']}"
    draw = read(PD.root(data) / "draw.json") or {}
    for s in draw.get("songs") or []:
        if s.get("session_id"):
            out[s["tag"]] = f"crunch:{s['session_id']}"
    return out


def plan_doc(data=None, entry=None):
    """The run's plan (zero renders): the 26 songs with their sealed folders' file hashes, their sealed pick, route
    and reason, the sessions and the known J0s beside, the render path (origin/main's), the parity outcomes as sealed,
    and the stock and model data now (B4)."""
    entry = PP.main_entry() if entry is None else entry
    for key, src in ((PP.KEY_OUTCOME, PP.CLEAN), (PC.KEY_OUTCOME, PC.CRUNCH)):
        why = PP.seal_refusal(entry, key, file_sha(PP.root(data, src) / "outcome.json"))
        if why:
            raise SystemExit(f"{why}: SDS-stopped")
    sess, songs = sessions_of(data), {}
    for t, cls, src in song_list():
        d = sealed_work(t, cls, data)
        files = {f: file_sha(d / f) for f in SEALED_FILES if (d / f).exists()}
        for f in ("answers.json", "renders.json", "renders.npz", "preset.json", "route.json", "window.json"):
            if f not in files:
                raise SystemExit(f"{t}: the sealed {f} is missing: SDS-stopped")
        pre, route = read(d / "preset.json"), read(d / "route.json")
        songs[t] = {"cls": cls, "source": src.name, "files": files, "amp": pre["amp"],
                    "gain": float(pre["output_gain"]["to"]), "route": route["route"], "reason": route.get("reason"),
                    "session": sess.get(t)}
    return {"schema": SCHEMA["plan"], "phase": PHASE, "order": [t for t, _, _ in song_list()], "songs": songs,
            "render_path": PP.wanted_path(entry), "anymac": dict(ANYMAC_SONGS),
            "parity_outcomes": {PP.KEY_OUTCOME: entry[PP.KEY_OUTCOME]["sha256"],
                                PC.KEY_OUTCOME: entry[PC.KEY_OUTCOME]["sha256"]},
            "known_j0": {c: known_j0(c, data) for c in CLASSES}, "stock": stock_now(data),
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}


def do_plan(data=None, entry=None):
    """plan.json and the B5 manifest, once each. -> (plan sha256, manifest sha256)."""
    plan = plan_doc(data, entry)
    save_once(plan_path(data), plan, data)
    save_once(manifest_path(data), manifest_now(data), data)
    return file_sha(plan_path(data)), file_sha(manifest_path(data))


def the_plan(data=None, entry=None):
    """plan.json, refused unless sealed under KEY_SETS (`plan_sha256`) on origin/main."""
    return sealed_doc(plan_path(data), KEY_SETS, entry, "plan_sha256")


def prepare(name, t, cls, plan, data=None):
    """A set's work folder for song t: COPY_FILES from the sealed folder, each hash checked against the plan (B5:
    the sealed folder is only read). -> the folder."""
    import shutil

    d, s = work(name, t, data), sealed_work(t, cls, data)
    _guard(d, data)
    d.mkdir(parents=True, exist_ok=True)
    for f in COPY_FILES:
        want = plan["songs"][t]["files"].get(f)
        if want is None:
            continue
        if not (d / f).exists():
            if file_sha(s / f) != want:
                raise SystemExit(f"{t}: the sealed {f} is not the plan's: SDS-stopped")
            shutil.copy2(s / f, d / f)
        if file_sha(d / f) != want:
            raise SystemExit(f"{t}: the copied {f} is not the plan's: SDS-stopped")
    return d


# --- S1: the sets (zero renders; the torch venv) -------------------------------------------------------------------------------

def datasets_root(data=None):
    return data_root(data) / "references" / "datasets"


def licence_ok(rel, data=None):
    """The source's saved Zenodo record reads cc-by-4.0 with the declared id."""
    lic, rid = LICENCES[rel]
    rec = read(datasets_root(data) / rel / "record.json") or {}
    return ((rec.get("metadata") or {}).get("license") or {}).get("id") == lic and rec.get("id") == rid


def gt_files(data=None, dropped=()):
    """open-m's source files (relative to the datasets root): P1/P2 scales and chords direct inputs, less P3, the hum
    list, the held-out and the user's drops."""
    from learn import pretrain_set as PS

    out = []
    for g in GT_DIRS:
        for f in sorted((datasets_root(data) / g / "audio" / "directinput").glob("*.wav")):
            rel = f.relative_to(datasets_root(data)).as_posix()
            if rel in PS.HUM_SUSPECT or rel in set(dropped) or "P3_music" in rel:
                continue
            if held_ok(rel, data):
                out.append(rel)
    return out


def load_channels(path):
    import numpy as np
    import soundfile as sf

    x, sr = sf.read(str(path), dtype="float32", always_2d=True)
    if sr != 48000:
        raise SystemExit(f"{path}: {sr} Hz, the sections are cut at 48 kHz")
    return np.asarray(x.T, np.float32)


def mono_of(chs):
    """(numpy.) B8: a dual-mono source's mean, else its first (left) channel, declared. -> (x, channel or None)."""
    import numpy as np

    if chs.shape[0] == 1 or dual_mono(chs):
        return np.mean(chs, 0).astype(np.float32), None
    return chs[0].astype(np.float32), 0


def section_feats(y, sr=48000):
    """r1_di's features over a whole 10-s section (the targets)."""
    from learn import r1_di as R

    midi, voiced, active, on, hop = R.track(y, sr)
    return R.seg_features(midi, voiced, active, on, 0.0, SECTION_S, hop, min_active=0.0)


def clip_flag(x):
    """`clean_di`'s clipping rule on one section: a flat top near full scale, else three."""
    import numpy as np

    from learn import clean_di as CD

    peak = float(np.max(np.abs(x))) if len(x) else 0.0
    runs = len(CD.clip_runs(x))
    return runs >= (1 if peak >= CD.NEAR_FS else CD.SUBFS_CLIP_RUNS), runs


def live_stock():
    return json.loads((pf_dir() / LIVE_FILES["stock_dis"]).read_text())["stock"]


def do_candidates(name, data=None, log=print):
    """S1: a set's folder, once: open-m cut by CANDIDATE_RULE, open-r the riffs copied. -> the set doc."""
    import shutil

    import soundfile as sf

    from learn import pretrain_set as PS
    from learn import r1_di as R

    if name not in SETS:
        raise SystemExit(f"no set {name!r}")
    d = set_dir(name, data)
    if (d / "plan.json").exists():
        raise SystemExit(f"{d}/plan.json exists: a recut moves the folder aside first (never deleted)")
    _guard(d, data)
    dropped = (read(root(data) / "sets" / "dropped.json") or {}).get("files") or []
    ref = b8_ref()["balance_off_db"]
    targets = {}
    for c in CLASSES:
        for j, s in enumerate(live_stock()[c]):
            y = PS.section_audio(s["di_path"], s["start_s"])[int(LEAD_S * 48000):]
            targets[f"{c}/{j}"] = section_feats(y)
    stock, srcs = {c: [] for c in CLASSES}, {}
    d.mkdir(parents=True, exist_ok=True)
    if name == "open-m":
        cands = []
        for rel in gt_files(data, dropped):
            x, _ = mono_of(load_channels(datasets_root(data) / rel))      # the whole file for tracking only
            midi, voiced, active, on, hop = R.track(x, 48000)
            for a in windows(len(x) / 48000):
                f = R.seg_features(midi, voiced, active, on, a, a + SECTION_S, hop)
                if f is not None:
                    cands.append({"file": rel, "start": a, **f})
            log(f"{rel}: {sum(c['file'] == rel for c in cands)} windows")
        audio = {}

        def cut_of(c):
            """The window's section and its channel: dual-mono decided over the cut span itself (as `check_row`)."""
            if c["file"] not in audio:
                audio[c["file"]] = load_channels(datasets_root(data) / c["file"])
            a = int(round((c["start"] - LEAD_S) * 48000))
            return mono_of(audio[c["file"]][:, a:a + int(round((SECTION_S + LEAD_S) * 48000))])

        def window_ok(c):
            y = cut_of(c)[0]
            return not clip_flag(y)[0] and measure_balance_off(y)[0] <= ref + 1e-9

        got = assign(targets, cands, window_ok)
        if len(got) != len(targets):
            raise SystemExit(f"open-m: only {sorted(got)} found a window that passes: SDS-unfit")
        for k, c in sorted(got.items()):
            cls, j = k.split("/")
            out = d / f"{cls}-{j}.flac"
            y, ch = cut_of(c)
            sf.write(str(out), y, 48000, subtype="PCM_24")
            di = f"{c['file']}@{c['start']:g}"
            stock[cls].append({"unit": f"{name}/{cls}/{j}", "di": di, "cls": cls, "di_path": str(out),
                               "start_s": LEAD_S})
            srcs[di] = {"file": c["file"], "start_s": c["start"], "channel": ch,
                        "distance": c["distance"], "target": k, "features": {f: c[f] for f in (
                            "median", "p10", "p90", "voiced", "onset_rate", "active")},
                        "licence": "/".join(c["file"].split("/")[:2]), "sha256": file_sha(out)}
        for c in CLASSES:
            stock[c].sort(key=lambda s: s["unit"])
    else:
        repo_riffs = pathlib.Path(__file__).resolve().parents[1] / "samples" / "riffs"
        riffs = json.loads((repo_riffs / "riffs.json").read_text())["riffs"]
        for c in CLASSES:
            for j, r in enumerate(OPEN_R[c]):
                src = repo_riffs / riffs[r]["file"]
                if file_sha(src) != riffs[r]["sha256"]:
                    raise SystemExit(f"{src.name} is not riffs.json's: SDS-unfit")
                out = d / f"{c}-{j}.flac"
                shutil.copy2(src, out)
                di = f"riffs/{riffs[r]['file']}"
                stock[c].append({"unit": f"{name}/{c}/{j}", "di": di, "cls": c, "di_path": str(out), "start_s": 0.0})
                x = PS.section_audio(str(out), 0.0)[int(LEAD_S * 48000):]
                fx = section_feats(x)
                srcs[di] = {"file": f"samples/riffs/{riffs[r]['file']}", "start_s": 0.0, "channel": None,
                            "riff": r, "source": riffs[r]["source"], "licence": RIFF_SOURCES[riffs[r]["source"]],
                            "features": fx, "sha256": file_sha(out), "target": f"{c}/{j}",
                            "distance": R.distance(targets[f"{c}/{j}"], fx)}
    why = stock_problems(stock)
    if why:
        raise SystemExit(f"the set's stock block: {why}")
    doc = set_doc(name, stock, {"sources": srcs, "targets": targets, "rule": CANDIDATE_RULE[name],
                                "dropped": dropped, "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    return save_once(d / "plan.json", doc, data)


def held_ok(rel, data=None):
    """A Guitar-TECHS source passes `clean_di.refuse_held_out` and is not P3; the shipped riffs' sources (P1 direct
    inputs, EGFxSet) are development material already in the product."""
    from learn import clean_di as CD

    if not rel.startswith("guitar-techs/"):
        return True
    if "P3_music" in rel:
        return False
    src = "/".join(rel.split("/")[:2])
    try:
        CD.refuse_held_out({"path": str(datasets_root(data) / rel), "set": "guitar-techs-" + GT_BANDS[src][-2:],
                            "band": GT_BANDS[src]})
    except (ValueError, KeyError):
        return False
    return True


def check_row(entry, source, ref, data=None, dropped=()):
    """S1's zero-render checks on one section (`checks_problems` reads it). B8's stereo check is recomputed from the
    source's channels over the cut span."""
    import soundfile as sf

    from learn import pretrain_set as PS
    from learn import r1_di as R

    x = PS.section_audio(entry["di_path"], entry["start_s"])
    clip, runs = clip_flag(x)
    share, gmax = measure_clip_share(x)
    off, off_max = measure_balance_off(x)
    _, _, active, _, _ = R.track(x[int(LEAD_S * 48000):], 48000)
    info = sf.info(entry["di_path"])
    if entry["start_s"] == 0.0:
        length_ok = info.duration >= RIFF_MIN_S
    else:
        length_ok = abs(info.duration - (SECTION_S + LEAD_S)) <= 1.0 / 48000
    f, dm = source["file"], None
    if f.startswith("guitar-techs/"):
        chs = load_channels(datasets_root(data) / f)
        a = int(round((source["start_s"] - LEAD_S) * 48000))
        dm = dual_mono(chs[:, a:a + int(round((SECTION_S + LEAD_S) * 48000))]) if chs.shape[0] > 1 else None
    sha = file_sha(entry["di_path"])
    return {"di": entry["di"], "licence_ok": licence_ok(source["licence"], data), "held_ok": held_ok(f, data),
            "hum_ok": f not in PS.HUM_SUSPECT, "dropped": f in set(dropped),
            "active": float(sum(active) / len(active)) if len(active) else 0.0,
            "clip_flagged": clip, "clip_runs": runs, "length_ok": length_ok, "duration_s": info.duration,
            "measure_balance_off_db": {"mean": off, "max": off_max}, "b8_ref_db": ref["balance_off_db"],
            "measure_clip_share": share, "measure_clip_max_db": gmax, "measure_clip_ref": ref["share"],
            "dual_mono": dm, "channel": source.get("channel"), "sha256": sha, "sha_ok": sha == source["sha256"]}


def do_check_sets(data=None, log=print):
    """S1's checks on every set present, zero renders: checks.json in each set (rewritten), and the seal line for
    KEY_SETS. B8's reference: the worst stock section in use (`b8_ref`)."""
    ref = b8_ref()
    dropped = (read(root(data) / "sets" / "dropped.json") or {}).get("files") or []
    out = {}
    for name in SETS:
        sd = set_dir(name, data)
        doc = read(sd / "plan.json")
        if doc is None:
            continue
        rows = {}
        for c in CLASSES:
            for s in doc["stock"][c]:
                r = check_row(s, doc["sources"][s["di"]], ref, data, dropped)
                r["problems"] = checks_problems(r) + ([] if r["sha_ok"] else ["the file is not the set's"])
                rows[s["di"]] = r
                log(f"{name} {c}: {s['di']}: {r['problems'] or 'ok'}")
        probs = {k: r["problems"] for k, r in rows.items() if r["problems"]} | (
            {"stock": stock_problems(doc["stock"])} if stock_problems(doc["stock"]) else {})
        body = {"schema": SCHEMA["checks"], "set": name, "rows": rows, "b8_ref": ref,
                "code": "SDS-unfit" if probs else None, "problems": probs,
                "plan_sha256": file_sha(sd / "plan.json"), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        save(sd / "checks.json", body, data)
        out[name] = {"plan_sha256": body["plan_sha256"], "checks_sha256": file_sha(sd / "checks.json"),
                     "unfit": bool(probs), "files": {s["di"]: rows[s["di"]]["sha256"]
                                                     for c in CLASSES for s in doc["stock"][c]}}
    return out


# --- the pick (the torch venv; zero renders) -----------------------------------------------------------------------------------

def pick_body(ans, rec, feats, table):
    """(Pure apart from `loudness_step`.) `product_path.cmd_pick`'s body with the table passed in: the amp by the
    features' cosine (`product_path.pick_amp`), then the matched output gain (`loudness_step.matched_gain`) on the
    class's stock values. feats: {amp: [features per stock DI]}. -> preset.json's body without its time."""
    from learn import loudness_step as L
    from learn import product_path as PPa

    cls = ans["cls"]
    amp, dist = PPa.pick_amp(ans["stem_feat"], feats)
    x = ans["answers"][amp]
    g0 = float(x["settings"][L.OUTPUT])
    gain, want, short = L.matched_gain(g0, table[amp][cls], rec["lufs"][amp])
    return {"amp": amp, "select": x["select"], "settings": L.with_output(x["settings"], gain), "distances": dist,
            "output_gain": {"from": g0, "to": gain, "wanted": want, "shortfall": short}, "cls": cls}


def render_feats(nets, z, n_dis, cls):
    """`product_path.cmd_pick`'s features from stored renders (torch)."""
    import numpy as np

    from learn import direct_stems as DS
    from learn import product_path as PPa

    return {a: [PPa._feats(nets, DS.model_input(np.maximum(z[f"{a}_{j}"], PPa.FLOOR_U8),
                                                 np.maximum(z[f"{a}_{j}"], PPa.FLOOR_U8),
                                                 float(z[f"{a}_{j}_lufs"][0]), float(z[f"{a}_{j}_lufs"][0]),
                                                 PPa.HALF, PPa.EMBED_AMP, cls, "Dstem")[0]) for j in range(n_dis)]
            for a in PPa.AMPS}


def pick_folder(d, table, nets):
    import numpy as np

    d = pathlib.Path(d)
    ans, rec = read(d / "answers.json"), read(d / "renders.json")
    z = np.load(d / "renders.npz")
    return pick_body(ans, rec, render_feats(nets, z, len(rec["stock"]), ans["cls"]), table)


def preset_diff(a, b):
    """(Pure.) The fields of two preset.json bodies that differ (time left out)."""
    keys = sorted((set(a) | set(b)) - {"time"})
    return [k for k in keys if json.dumps(a.get(k), sort_keys=True) != json.dumps(b.get(k), sort_keys=True)]


def do_repick(data=None, log=print):
    """Zero renders (S0's acceptance, S2's third control): each of the 26 sealed folders re-picked from its stored
    renders with the live s-table; every field but the time must equal its sealed preset.json. -> repick doc."""
    from learn import product_path as PPa

    nets, _, _ = PPa._adopted()
    table = json.loads((pf_dir() / LIVE_FILES["s_table"]).read_text())["table"]
    rows = {}
    for t, cls, _ in song_list():
        d = sealed_work(t, cls, data)
        body = pick_folder(d, table, nets)
        diff = preset_diff(body, read(d / "preset.json"))
        rows[t] = {"cls": cls, "amp": body["amp"], "gain": body["output_gain"]["to"], "differs": diff}
        log(f"{t}: {body['amp']} {body['output_gain']['to']:+.1f} dB; {'equal' if not diff else 'DIFFERS ' + str(diff)}")
    doc = {"schema": SCHEMA["repick"], "songs": rows, "equal": sum(not r["differs"] for r in rows.values()),
           "of": len(rows), "s_table_sha256": file_sha(pf_dir() / LIVE_FILES["s_table"]),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    return save(root(data) / "repick.json", doc, data)


def do_pick(name, data=None, log=print):
    """S2: preset.json in each of the set's rendered folders, once (torch, zero renders)."""
    from learn import product_path as PPa

    nets, _, _ = PPa._adopted()
    tab = read(work_root(name, data) / "s-table.json")
    if tab is None:
        raise SystemExit(f"no s-table for {name} (`table --set {name}` first)")
    n = 0
    for t, _, _ in song_list():
        d = work(name, t, data)
        if not (d / "renders.json").exists() or (d / "preset.json").exists():
            continue
        body = pick_body_checked(d, tab, nets)
        save_once(d / "preset.json", {**body, "time": time.strftime("%Y-%m-%d %H:%M:%S")}, data)
        log(f"{name} {t}: {body['amp']} {body['output_gain']['to']:+.1f} dB")
        n += 1
    return n


def pick_body_checked(d, tab, nets):
    rec = read(pathlib.Path(d) / "renders.json")
    if rec["stock"] != tab["stock"][read(pathlib.Path(d) / "answers.json")["cls"]]:
        raise SystemExit(f"{d}: rendered on {rec['stock']}, the table's {tab['stock']}: SDS-stopped")
    return pick_folder(d, tab["table"], nets)


# --- S2: the table and the renders (the main venv) -------------------------------------------------------------------------

def stock_of(name, data=None):
    """A set's stock block: the live one for LIVE (the controls), else the set's plan.json."""
    if name == LIVE:
        return live_stock()
    doc = read(set_dir(name, data) / "plan.json")
    if doc is None:
        raise SystemExit(f"no set {name} (`candidates` first)")
    return doc["stock"]


@contextlib.contextmanager
def a1_at(name, data=None):
    """`amp_di_compare.a1_dir` pointed at the set's folder in this process (the plan's data-only swap; the live
    files untouched); LIVE keeps the live folder."""
    from learn import amp_di_compare as A1

    real = A1.a1_dir
    if name != LIVE:
        A1.a1_dir = lambda: set_dir(name, data)
    try:
        yield
    finally:
        A1.a1_dir = real


def renders_ready(plan, name, data=None):
    """Sets past S1's seal only (the live controls need none)."""
    if name != LIVE:
        seal = (PP.main_entry() or {}).get(KEY_SETS) or {}
        want = ((seal.get("sets") or {}).get(name) or {}).get("plan_sha256")
        if not want or want != file_sha(set_dir(name, data) / "plan.json"):
            raise SystemExit(f"{name} is not sealed under {KEY_SETS} on origin/main")
        if ((seal.get("sets") or {}).get(name) or {}).get("unfit"):
            raise SystemExit(f"{name} is SDS-unfit")


def do_table(name, plan, data=None, log=print):
    """S2: S on each amp and class through the set's stock (`loudness_step`'s render and level, under the plan's
    render path), once -> work/<set>/s-table.json (24 renders)."""
    import numpy as np

    from learn import local_objective as LO
    from learn import loudness_step as L
    from learn import pipeline_fix as P
    from learn import pretrain_set as PS
    from learn import song_bank as B

    out = work_root(name, data) / "s-table.json"
    if out.exists():
        raise SystemExit(f"{out} exists")
    check_stock(plan["stock"], data)
    PP.disk_guard()
    PP.machine_check()
    stock, ms, tab = stock_of(name, data), P.A_menu_S(), {}
    with PC.on_path(plan["render_path"]) as gate:
        for cls in CLASSES:
            dis = [B.measure(PS.section_audio(s["di_path"], s["start_s"])).astype(np.float32) for s in stock[cls]]
            for a in AMPS:
                sel, S = ms[a][cls]
                tab.setdefault(a, {})[cls] = [L._level(L._render(x, sel, LO.sdict(S)))[0] for x in dis]
        path = gate.path()
    doc = {"schema": SCHEMA["table"], "phase": "phase_ls", "set": name, "table": tab,
           "stock": {c: [s["di"] for s in stock[c]] for c in CLASSES}, "render_path": path,
           "renders": 2 * len(AMPS) * sum(len(stock[c]) for c in CLASSES),
           "stock_record_sha256": hashlib.sha256(json.dumps(plan["stock"], sort_keys=True).encode()).hexdigest(),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    log(f"{name}: s-table {json.dumps(tab)}")
    return save_once(out, doc, data)


def do_render(name, plan, tags, data=None, log=print):
    """S2: each song's stored answers through the set's stock DIs (`board_realamp_run.model_render`, i.e.
    `product_path render` unchanged, under the plan's render path, `amp_di_compare.a1_dir` at the set). -> songs."""
    from learn import board_realamp_run as RAR

    n = 0
    PP.disk_guard()
    PP.machine_check()
    for t in tags:
        cls = plan["songs"][t]["cls"]
        d = prepare(name, t, cls, plan, data)
        if (d / "renders.json").exists():
            continue
        check_stock(plan["stock"], data)
        PP.disk_guard()
        with a1_at(name, data):
            RAR.model_render(d, plan["render_path"])
        rec = read(d / "renders.json")
        if rec["stock"] != [s["di"] for s in stock_of(name, data)[cls]]:
            raise SystemExit(f"{t}: rendered on {rec['stock']}, not {name}'s stock: SDS-stopped")
        log(f"{name} {t}: 12 renders")
        n += 1
    return n


def control_doc(plan, live_table, run_table, picks, repick):
    """(Pure.) S2's three controls: (1) the runner's live s-table within TABLE_TOL_DB of the live one; (2) the
    Any-Mac songs' re-rendered picks: the sealed amp and the gain within one step; (3) the 26 repicks equal.
    picks: {tag: (sealed preset, the runner's preset)}. -> {ok, rows}."""
    rows = {}
    diffs = [abs(a - b) for amp in AMPS for c in CLASSES
             for a, b in zip(live_table["table"][amp][c], ((run_table or {}).get("table") or {}).get(amp, {}).get(c)
                             or [math.inf] * 2)]
    rows["s_table"] = {"max_abs_db": max(diffs) if diffs else None,
                       "ok": bool(diffs) and max(diffs) <= TABLE_TOL_DB
                       and (run_table or {}).get("stock") == live_table.get("stock")}
    for t, (old, new) in sorted(picks.items()):
        ok = new is not None and old["amp"] == new["amp"] and abs(
            float(old["output_gain"]["to"]) - float(new["output_gain"]["to"])) <= GAIN_STEP_DB + 1e-9
        rows[f"anymac {t}"] = {"amp": [old["amp"], (new or {}).get("amp")],
                               "gain": [old["output_gain"]["to"], ((new or {}).get("output_gain") or {}).get("to")],
                               "ok": ok}
    rows["repick"] = {"equal": (repick or {}).get("equal"), "of": (repick or {}).get("of"),
                      "ok": bool(repick) and repick.get("equal") == repick.get("of") == len(plan["order"])}
    ok = all(r["ok"] for r in rows.values()) and len(picks) == len(ANYMAC_SONGS)
    return {"schema": SCHEMA["control"], "ok": ok, "code": None if ok else "SDS-stopped", "rows": rows}


def do_control(plan, data=None):
    live = json.loads((pf_dir() / LIVE_FILES["s_table"]).read_text())
    run = read(work_root(LIVE, data) / "s-table.json")
    picks = {t: (read(sealed_work(t, plan["songs"][t]["cls"], data) / "preset.json"),
                 read(work(LIVE, t, data) / "preset.json")) for t in ANYMAC_SONGS.values()}
    doc = control_doc(plan, live, run, picks, read(root(data) / "repick.json"))
    return save(root(data) / "control.json", {**doc, "time": time.strftime("%Y-%m-%d %H:%M:%S")}, data)


def answers_doc(plan, sets_seal, per_set):
    """(Pure.) S2's per-song table and the set chosen (CHOICE_RULE). per_set: {set: {tag: (sealed preset, new
    preset, sealed route)}}. -> {chosen, changes, rows}."""
    rows, changes = {}, {}
    for s, songs in per_set.items():
        rows[s] = {t: answer_row(old, new, route) for t, (old, new, route) in songs.items()}
        changes[s] = sum(r["changed"] for r in rows[s].values())
    unfit = [s for s in SETS if ((sets_seal.get("sets") or {}).get(s) or {}).get("unfit")]
    chosen = choose_set({s: changes[s] for s in rows if len(rows[s]) == len(plan["order"])}, unfit)
    return {"schema": SCHEMA["answers"], "chosen": chosen, "changes": changes, "unfit": unfit,
            "rule": CHOICE_RULE, "rows": rows,
            "gain_moves": {s: {"median_abs_db": statistics.median(abs(r["delta_db"]) for r in rs.values())
                               if rs else None, "over_1_db": sum(abs(r["delta_db"]) > 1 for r in rs.values())}
                           for s, rs in rows.items()}}


def do_answers(plan, data=None, entry=None):
    """S2's sealed table, once: needs the controls passed and each set fully picked."""
    entry = PP.main_entry() if entry is None else entry
    ctl = read(root(data) / "control.json")
    if not (ctl or {}).get("ok"):
        raise SystemExit("the controls have not passed (`control`): SDS-stopped")
    seal = entry.get(KEY_SETS) or {}
    per = {}
    for s in SETS:
        if ((seal.get("sets") or {}).get(s) or {}).get("unfit") or s not in (seal.get("sets") or {}):
            continue
        songs = {}
        for t in plan["order"]:
            new = read(work(s, t, data) / "preset.json")
            if new is None:
                raise SystemExit(f"{s} {t}: no pick (`render` and `pick` first)")
            d = sealed_work(t, plan["songs"][t]["cls"], data)
            songs[t] = (read(d / "preset.json"), new, read(d / "route.json"))
        per[s] = songs
    doc = answers_doc(plan, seal, per)
    doc["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    save_once(root(data) / "answers.json", doc, data)
    return doc, file_sha(root(data) / "answers.json")


def the_answers(data=None, entry=None):
    return sealed_doc(root(data) / "answers.json", KEY_ANSWERS, entry)


# --- S3: B3, the searches, the cards, the outcome (the main venv) -----------------------------------------------------------

def scored_set(answers, chosen=None):
    s = chosen or answers["chosen"]
    if s not in answers["rows"]:
        raise SystemExit(f"no answers for {s}")
    return s


def old_doc(t, cls, data=None):
    """brd-prod's preset for song t, as 0.7.133 writes it (`board_fx_set.prod_doc` on the sealed folder)."""
    from learn import board_fx_set as FS
    from learn import product_rebuild as PR

    d = sealed_work(t, cls, data)
    return FS.prod_doc(read(d / "route.json"), PR.model_preset(d))


def doc_sha(doc):
    from learn import product_rebuild as PR

    return PR.preset_sha(PR.board_doc(doc["select"], doc["settings"]))


def gain_doc(doc, gain):
    """The same preset at another output gain (`loudness_step.with_output`)."""
    from learn import loudness_step as L

    return {**doc, "settings": L.with_output(doc["settings"], gain)}


def new_doc(name, t, cls, kind, row, data=None):
    """The set's product preset for song t: "gain" the sealed one at the new gain (its output gain must be brd-model's,
    finding 3), else the product's own (`prod_doc` on the set's folder after `search`)."""
    from learn import board_fx_set as FS
    from learn import loudness_step as L
    from learn import product_rebuild as PR

    if kind == "gain":
        od = old_doc(t, cls, data)
        if float(od["settings"][L.OUTPUT]) != float(row["gain_old"]):
            raise SystemExit(f"{t}: the sealed preset's output gain is not brd-model's: SDS-stopped")
        return gain_doc(od, row["gain_new"])
    d = work(name, t, data)
    r = read(d / "route.json")
    if r is None:
        raise SystemExit(f"{t}: no route.json in the set's folder (`search` first): SDS-stopped")
    return FS.prod_doc(r, PR.model_preset(d))


def ctl_doc(t, cls, data=None):
    """The card-path control's preset: the parity's own sealed product preset for song t (`product_parity.product_doc`
    on the sealed folder, before 0.7.133's canonical gate and time-effect reset), whose J0 on half B is sealed in the
    parity cards. brd-prod's preset itself (`old_doc`) has no sealed J0: A8's inert time-effect reset (on every
    routed song) and the canonical gate (on some) change its bytes; the 5 crunch fallbacks have none in either form."""
    doc, sha = PP.product_doc(sealed_work(t, cls, data))
    if doc is None or doc_sha(doc) != sha:
        raise SystemExit(f"{t}: no sealed product preset for the control: SDS-stopped")
    return doc


def b3b_doc(name, plan, answers, data=None):
    """B3 (b), zero renders: each same-amp routed song's sealed search with its peaks shifted by the gain change."""
    rows = {}
    for t in plan["order"]:
        r = answers["rows"][name][t]
        if r["route_old"] != "rebuild" or r["changed"]:
            continue
        d = sealed_work(t, plan["songs"][t]["cls"], data)
        rec = read(d / "search-rerun.json") or read(d / "search.json")
        rows[t] = {**peak_check(rec, r["delta_db"]), "delta_db": r["delta_db"]}
    return {"schema": SCHEMA["b3b"], "set": name, "songs": rows, "failed": sorted(t for t, v in rows.items()
                                                                                    if not v["ok"])}


def card(t, cls, doc, want, data=None):
    """One preset through song t's true DI, as its parity cards render it (clean: brda-1's `render_card` and
    `judge_amp`; crunch: `board.render_preset` and `judge_truth` on brdd-1's parts), under the render path.
    -> {j0, lufs, peak, renders}."""
    import numpy as np

    from learn import board as B
    from learn import board_realamp_run as RAR
    from learn import cc_build as CB
    from learn import song_aug as SA

    PP.disk_guard()
    PP.machine_check()
    if cls == "clean":
        parts = RAR.card_parts(t, RAR.root(data))
        y, _ = RAR.render_card(parts["di"], doc, RAR.PathGate(CB.new_renderer, want))
        j0 = RAR.judge_amp(parts["amp"], y, parts["di"], parts["place"]["lag"])
    else:
        parts = B.song_parts(t, PC.dyn_root(data))
        with PC.on_path(want):
            y, _ = B.render_preset(parts["di"], doc)
        j0 = B.judge_truth(parts["truth"], y, parts["di"])
    pk = float(np.max(np.abs(y))) if len(y) else 0.0
    return {"j0": {"A": float(j0["A"]), "B": float(j0["B"])}, "lufs": float(SA.lufs(y)),
            "peak": 20 * math.log10(pk) if pk > 0 else -math.inf, "renders": PP.CARD_RENDERS,
            "preset_sha256": doc_sha(doc)}


def carrier_j0(d, doc, want):
    """B3 (a): one preset through the song's carrier as the search's judge reads it (`board_search_run.j0_judge`, the
    search half, lag 0). -> {value, peak}."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import board as B
    from learn import board_ceil as BCE
    from learn import board_rebuild as RB
    from learn import board_realamp_run as RAR
    from learn import board_search_run as BSR
    from learn import cc_build as CB
    from learn import local_objective as LO
    from learn import product_rebuild as PR

    PP.disk_guard()
    PP.machine_check()
    x32 = np.load(pathlib.Path(d) / "carrier.npy").astype(np.float32)
    judge = BSR.j0_judge(x32, BCE.blank_truth(PR.stem_of(d)), RB.LAG, B.SEARCH_HALF)
    xs = LO.tdict(doc["settings"])
    v, pk, _ = judge(AM.fresh_render(RAR.PathGate(CB.new_renderer, want), x32, doc["select"], xs, xs), xs)
    return {"value": float(v), "peak": pk}


def do_b3a(name, plan, answers, data=None, log=print):
    """B3 (a), renders: B3_PER_CLASS same-amp routed songs a class at the old and the new gain, through the carrier
    and the true DI. -> the doc (rewritten as it goes)."""
    rows_all = answers["rows"][name]
    cls_of = {t: plan["songs"][t]["cls"] for t in plan["order"]}
    picked = b3a_pick({t: rows_all[t] for t in plan["order"]}, cls_of)
    out_p = work_root(name, data) / "b3a.json"
    have = (read(out_p) or {}).get("songs") or {}
    for c in CLASSES:
        for t in picked[c]:
            if t in have:
                continue
            check_stock(plan["stock"], data)
            r = rows_all[t]
            d = prepare(name, t, c, plan, data)
            od = old_doc(t, c, data)
            nd = gain_doc(od, r["gain_new"])
            row = {"delta_db": r["delta_db"], "carrier": {k: carrier_j0(d, doc, plan["render_path"])
                                                          for k, doc in (("old", od), ("new", nd))},
                   "true": {k: card(t, c, doc, plan["render_path"], data) for k, doc in (("old", od), ("new", nd))}}
            row["problems"] = b3a_ok_row(row, r["delta_db"])
            have[t] = row
            log(f"B3a {t}: {row['problems'] or 'ok'}")
            save(out_p, {"schema": SCHEMA["b3a"], "set": name, "picked": picked, "songs": have}, data)
    ok = all(not have[t]["problems"] for c in CLASSES for t in picked[c]) and all(
        t in have for c in CLASSES for t in picked[c])
    return save(out_p, {"schema": SCHEMA["b3a"], "set": name, "picked": picked, "songs": have, "ok": ok,
                        "renders": B3A_RENDERS * len(have)}, data)


def kinds_for(name, plan, answers, data=None):
    """{tag: kind} once B3 has run (`kind_of`)."""
    b3a = read(work_root(name, data) / "b3a.json")
    b3b = read(work_root(name, data) / "b3b.json")
    if b3b is None:
        raise SystemExit("B3 (b) has not run (`peak-check`): SDS-stopped")
    rows = answers["rows"][name]
    need_a = any(r["route_old"] == "rebuild" and not r["changed"] for r in rows.values())
    if need_a and (b3a is None or "ok" not in b3a):
        raise SystemExit("B3 (a) has not finished (`gain-check`): SDS-stopped")
    a_ok = bool((b3a or {}).get("ok")) if need_a else True
    return {t: kind_of(rows[t], a_ok, (b3b["songs"].get(t) or {}).get("ok", True)) for t in plan["order"]}


def _no_render():
    raise SystemExit("a fallback song reached a render: SDS-stopped")


def do_search(name, plan, answers, tags, data=None, log=print):
    """S3: the product's search (`product_rebuild.do_search`, the route as the product runs it) in the set's folder,
    on each "search" song (the plan's render path) and each "model" song (a renderer that refuses: zero renders).
    -> renders."""
    from learn import product_rebuild as PR

    kinds = kinds_for(name, plan, answers, data)
    total = 0
    for t in tags:
        if kinds[t] not in ("search", "model"):
            continue
        d = work(name, t, data)
        if (d / "route.json").exists():
            continue
        check_stock(plan["stock"], data)
        prepare(name, t, plan["songs"][t]["cls"], plan, data)
        if kinds[t] == "model":
            r = PR.do_search(d, make=_no_render, lists=[], log=log)
            if r["route"] != "model":
                raise SystemExit(f"{t}: a start-free fallback searched: SDS-stopped")
        else:
            PP.disk_guard()
            PP.machine_check()
            r = PR.do_search(d, make=PP.gate_for(plan), log=log)
        total += int(r.get("renders") or 0)
        log(f"{name} {t} ({kinds[t]}): {r['route']} ({r.get('reason')}); {r.get('renders')} renders")
    return total


def search_order(plan, answers, name, data=None):
    """The "search" songs in plan order (the first two run first, `--first 2`)."""
    kinds = kinds_for(name, plan, answers, data)
    return [t for t in plan["order"] if kinds[t] in ("search", "model")]


def do_write(name, plan, data=None, log=print):
    """S3: `scripts/model_preset.py --write-only` on each of the set's folders with a route.json (our copies; B5).
    -> XMLs written."""
    import subprocess

    from learn import board as B

    n = 0
    for t in plan["order"]:
        d = work(name, t, data)
        if not (d / "route.json").exists() or (d / "product.xml").exists():
            continue
        _guard(d / "product.xml", data)
        r = subprocess.run([sys.executable, str(B.REPO / "scripts" / "model_preset.py"), "--work", str(d), "--out",
                            str(d / "product.xml"), "--write-only"], cwd=str(B.REPO))
        if r.returncode != 0:
            raise SystemExit(f"{t}: model_preset --write-only exit {r.returncode}: SDS-stopped")
        n += 1
        log(f"{name} {t}: product.xml")
    return n


def s_doc(amp, cls):
    """The factory start S on an amp and class (`pipeline_fix.A_menu_S`) as a board preset (SDL's reference)."""
    from learn import board as B
    from learn import local_objective as LO
    from learn import pipeline_fix as P

    sel, S = P.A_menu_S()[amp][cls]
    return B.preset_doc(sel, LO.sdict(S))


def card_path(name, t, data=None):
    """One song's cards: its own file, written only by the shard that holds the song (`PP.mine` splits the songs), so
    parallel shards never rewrite each other's rows."""
    return work_root(name, data) / "cards" / f"{t}.json"


def load_cards(name, data=None):
    """{tag: {card key: card}}: every song's card file merged (the outcome's input)."""
    d = work_root(name, data) / "cards"
    out = {}
    for f in sorted(d.glob("*.json")) if d.is_dir() else []:
        doc = read(f) or {}
        if doc.get("set") != name or doc.get("tag") != f.stem:
            raise SystemExit(f"{f.name}: not set {name}'s card file for {f.stem}: SDS-stopped")
        out[f.stem] = doc.get("cards") or {}
    return out


def do_cards(name, plan, answers, tags, data=None, log=print):
    """S3's cards: per song the old product preset and S on its amp through the true DI (J0, LUFS, peak); the new
    preset where its kind is not "gain", and S on the new amp where the amp changed. Each song's cards go to its own
    file (`card_path`), rewritten after every card and resumed from it; `load_cards` merges them. -> {tag: cards} for
    the tags given."""
    kinds = kinds_for(name, plan, answers, data)
    have = {}
    for t in tags:
        cls, r = plan["songs"][t]["cls"], answers["rows"][name][t]
        out_p = card_path(name, t, data)
        row = have[t] = (read(out_p) or {}).get("cards") or {}
        jobs = [("old", lambda: old_doc(t, cls, data)), ("s_old", lambda: s_doc(r["amp_old"], cls))]
        if t in CONTROL_SONGS:
            jobs.append(("ctl", lambda: ctl_doc(t, cls, data)))
        if kinds[t] != "gain":
            jobs.append(("new", lambda: new_doc(name, t, cls, kinds[t], r, data)))
        if r["changed"]:
            jobs.append(("s_new", lambda: s_doc(r["amp_new"], cls)))
        for k, mk in jobs:
            if k in row:
                continue
            check_stock(plan["stock"], data)
            row[k] = card(t, cls, mk(), plan["render_path"], data)
            save(out_p, {"schema": SCHEMA["cards"], "set": name, "tag": t, "cards": row,
                         "render_path": plan["render_path"]}, data)
        log(f"{name} {t}: cards {sorted(row)}")
    return have


def outcome_body(plan, answers, name, kinds, cards, b3a, b3b, ampfit, truth_amp, manifest_why, stock_why,
                 searched, tq=None):
    """(Pure, given the t quantile.) S3's outcome: per song ln(J0 new / J0 old) on half B ("gain" songs 0 by
    construction after B3), the pooled read and the changed-amp read (B1), the class and session rows beside, the
    control of the card path, SDS (first match), SDL (B7), D-b's allowance, N3 and the true-amp row beside."""
    rows, lns, stop = answers["rows"][name], {}, []
    if manifest_why:
        stop.append(manifest_why)
    if stock_why:
        stop.append(stock_why)
    known = plan.get("known_j0") or {}
    control = {}
    for t in plan["order"]:
        c = cards.get(t) or {}
        if "old" not in c or "s_old" not in c:
            stop.append(f"{t}: no old card")
            continue
        for key in ("old", "ctl"):
            k = known.get(plan["songs"][t]["cls"], {}).get((c.get(key) or {}).get("preset_sha256"))
            if k is not None:
                control[f"{t}/{key}"] = abs(c[key]["j0"]["B"] / k - 1)
        if t in CONTROL_SONGS and "ctl" not in c:
            stop.append(f"{t}: no control card")
        if kinds[t] == "gain":
            lns[t] = 0.0
        elif "new" not in c:
            stop.append(f"{t}: no new card")
        else:
            lns[t] = math.log(c["new"]["j0"]["B"] / c["old"]["j0"]["B"])
        if kinds[t] in ("search", "model") and t not in searched:
            stop.append(f"{t}: not searched")
    bad_ctl = sorted(t for t, v in control.items() if v > CONTROL_REL)
    if bad_ctl:
        stop.append(f"old cards off their sealed J0 on {bad_ctl}")
    if not control:
        stop.append("no card has a sealed J0 to check the card path")
    changed = [t for t in plan["order"] if rows[t]["changed"]]
    pooled = interval([lns[t] for t in plan["order"] if t in lns], tq)
    ch = interval([lns[t] for t in changed if t in lns], tq)
    stopped = bool(stop) or len(lns) != len(plan["order"])
    all_gain = all(kinds[t] == "gain" for t in plan["order"])
    code = sds_code(stopped, False, len(changed), all_gain, place(pooled), place(ch))
    by_cls = {c: {"pooled": interval([lns[t] for t in plan["order"] if t in lns and plan["songs"][t]["cls"] == c], tq),
                  "changed": interval([lns[t] for t in changed if t in lns and plan["songs"][t]["cls"] == c], tq)}
              for c in CLASSES}
    sess = {t: plan["songs"][t].get("session") or t for t in plan["order"]}
    loud = {}
    for t in plan["order"]:
        c, r = cards.get(t) or {}, rows[t]
        old = (c.get("old") or {}).get("lufs")
        new = (c.get("new") or {}).get("lufs") if kinds[t] != "gain" else (
            None if old is None else old + (r["gain_new"] - r["gain_old"]))
        pk_old = (c.get("old") or {}).get("peak")
        pk_new = (c.get("new") or {}).get("peak") if kinds[t] != "gain" else (
            None if pk_old is None else pk_old + (r["gain_new"] - r["gain_old"]))
        s_old = (c.get("s_old") or {}).get("lufs")
        s_new = (c.get("s_new") or {}).get("lufs") if r["changed"] else s_old
        loud[t] = {"old": old, "new": new, "s_old": s_old, "s_new": s_new, "peak_old": pk_old, "peak_new": pk_new,
                   "clamp_old": r["clamp_old"], "clamp_new": r["clamp_new"]}
    sdl = sdl_rows(loud)
    allowed = db_adopt_allowed(place(pooled), place(ch))
    return {"schema": SCHEMA["outcome"], "set": name, "code": code, "line": sds_line(code, pooled, len(changed),
                                                                                       len(plan["order"])),
            "sdl": sdl["code"], "sdl_read": sdl, "db_adopt_allowed": allowed,
            "then": next_step(code, sdl["code"], allowed), "stops": stop,
            "songs": len(plan["order"]), "changed": changed, "kinds": kinds, "ln_B": lns,
            "pooled": pooled, "changed_read": ch, "by_class": by_cls,
            "by_session": cluster_interval({t: v for t, v in lns.items()}, sess, tq),
            "changed_by_session": cluster_interval({t: lns[t] for t in changed if t in lns}, sess, tq),
            "control": {"songs": len(control), "max_rel": max(control.values()) if control else None,
                        "off": bad_ctl, "tol": CONTROL_REL},
            "b3": {"a_ok": (b3a or {}).get("ok"), "a_songs": (b3a or {}).get("picked"),
                   "b_failed": (b3b or {}).get("failed")},
            "loudness": loud, "ampfit_n3": ampfit, "true_amp_crunch": truth_amp,
            "in_sample_note": "the set was chosen for fewest amp changes on these songs: the change count is a lower "
                              "bound elsewhere (N1)"}


def do_outcome(name, plan, answers, data=None):
    """outcome.json, once (zero renders), with the B5 manifest and the B4 stock checked."""
    from learn import board as B

    kinds = kinds_for(name, plan, answers, data)
    cards = load_cards(name, data)
    save(work_root(name, data) / "cards.json", {"schema": SCHEMA["cards"], "set": name, "songs": cards,
                                                "merged_from": "cards/<tag>.json", "render_path": plan["render_path"]},
         data)
    searched = {t for t in plan["order"] if (work(name, t, data) / "route.json").exists()}
    man = manifest_refusal(read(manifest_path(data)), manifest_now(data))
    stk = stock_refusal(plan["stock"], stock_now(data))
    amp_rows, truth = {}, {}
    for t in plan["order"]:
        r = answers["rows"][name][t]
        rn = read(work(name, t, data) / "route.json") or {}
        if r["changed"] and r["route_old"] == "rebuild" and rn.get("route") == "rebuild":
            ro = read(sealed_work(t, plan["songs"][t]["cls"], data) / "route.json")
            c = cards.get(t) or {}
            amp_rows[t] = {"value_old": ro.get("final_value"), "value_new": rn.get("final_value"),
                           "j0_old": ((c.get("old") or {}).get("j0") or {}).get("B"),
                           "j0_new": ((c.get("new") or {}).get("j0") or {}).get("B")}
        if plan["songs"][t]["cls"] == "crunch":
            tp = read(B.truth_dir(t, PC.dyn_root(data)) / B.TRUTH_FILES["preset"]) or {}
            if tp.get("amp"):
                truth[t] = tp["amp"]
    old_amp = {t: answers["rows"][name][t]["amp_old"] for t in truth}
    new_amp = {t: answers["rows"][name][t]["amp_new"] for t in truth}
    body = outcome_body(plan, answers, name, kinds, cards, read(work_root(name, data) / "b3a.json"),
                        read(work_root(name, data) / "b3b.json"), ampfit_screen(amp_rows),
                        true_amp_rows(truth, old_amp, new_amp), man, stk, searched)
    body["renders"] = {"cards": sum(c.get("renders", 0) for s in cards.values() for c in s.values()),
                       "searches": sum(int((read(work(name, t, data) / "route.json") or {}).get("renders") or 0)
                                       for t in plan["order"]),
                       "b3a": (read(work_root(name, data) / "b3a.json") or {}).get("renders")}
    body["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    save_once(work_root(name, data) / "outcome.json", body, data)
    return body, file_sha(work_root(name, data) / "outcome.json")


# --- S5: the adoption (after the audited outcome and the orchestrator's go) ---------------------------------------------------

STOCK_DIR = "stock-open"         # under pipeline-fix/: the adopted set's sections, byte-equal copies (the plan's)
ADOPT_DIR = "adopt"              # under <data>/product-stock/: S5's records and the two real runs
ADOPT_RUNS = "runs"              # under ADOPT_DIR: one work folder and XML a song
XML_DIRS = ("xml-before", "xml-after")   # under ADOPT_DIR: --write-only on copies of the two sealed folders


def stock_rel(s):
    """(Pure.) A stock entry's adopted file, relative to pipeline-fix/: `stock-open/<the di's file name>`."""
    return f"{STOCK_DIR}/{pathlib.PurePosixPath(s['di']).name}"


def adopted_stock(stock, pf):
    """(Pure.) The set's stock block as the live `a1/plan.json` holds it: each `di_path` at its file under pf's
    STOCK_DIR; unit, di, cls and start_s kept."""
    return {c: [{**s, "di_path": str(pathlib.Path(pf) / stock_rel(s))} for s in ss] for c, ss in stock.items()}


def adoption_targets(stock):
    """(Pure.) Every path S5 creates or moves under pipeline-fix/, relative: the stock files, the two live files
    (written after their move aside) and the two Cambridge copies. -> {"new": [...], "live": [...], "aside": [...]}."""
    return {"new": [stock_rel(s) for c in CLASSES for s in stock[c]],
            "live": [live for live, _ in adoption_moves("")], "aside": [aside for _, aside in adoption_moves("")]}


def adoption_refusal(outcome, chosen, exists, live_why=None, problems=()):
    """(Pure.) S5's preconditions -> [reasons] (empty: adopt). outcome: the sealed `_outcome` ({set, code, sdl});
    chosen: `_answers`' chosen set; exists: {relative path under pipeline-fix/: exists now} over
    `adoption_targets`; live_why: `live_refusal`'s answer; problems: B6's (`plan_equality_problems`,
    `table_names_problems`) and the hash checks."""
    out = []
    if not isinstance(outcome, dict) or outcome.get("code") not in ADOPTING:
        out.append(f"the sealed outcome is {(outcome or {}).get('code')}: not an adopting cell {ADOPTING}")
    if (outcome or {}).get("sdl") != "SDL-ok":
        out.append(f"the loudness row is {(outcome or {}).get('sdl')}: SDL-worse waits on the user (D-e)")
    if (outcome or {}).get("set") != chosen:
        out.append(f"the outcome's set {(outcome or {}).get('set')} is not the chosen {chosen}")
    out += [f"{p}: missing" for p, e in sorted(exists.items()) if p in LIVE_FILES.values() and not e]
    out += [f"{p}: exists (S5 writes it once)" for p, e in sorted(exists.items()) if p not in LIVE_FILES.values() and e]
    if live_why:
        out.append(live_why)
    return out + list(problems)


def runs_agree(row, pre, ln):
    """(Pure.) A real `model_preset` run against the runner (the plan's adoption check): the same amp, the output
    gain within one step (GAIN_STEP_DB) and the product preset within SONG_LN of the runner's by the score (|ln J0|
    on half B). row: `_answers`' row on the adopted set; pre: the run's preset.json. -> [reasons] (empty: agrees)."""
    out = []
    if pre.get("amp") != row["amp_new"]:
        out.append(f"amp {pre.get('amp')} is not the runner's {row['amp_new']}")
    g = float((pre.get("output_gain") or {}).get("to", math.nan))
    if not abs(g - float(row["gain_new"])) <= GAIN_STEP_DB + 1e-9:
        out.append(f"output gain {g} is not within {GAIN_STEP_DB} dB of the runner's {row['gain_new']}")
    if not abs(ln) <= SONG_LN:
        out.append(f"the preset is {ln:+.3f} from the runner's by the score (beyond {SONG_LN})")
    return out


def adopt_root(data=None):
    return root(data) / ADOPT_DIR


def outcome_sealed(data=None, entry=None):
    """The sealed outcome (`_outcome` on origin/main, or `entry`): its record and outcome.json, refused unless the
    file is the seal's."""
    entry = PP.main_entry() if entry is None else entry
    rec = (entry or {}).get(KEY_OUTCOME) or {}
    if not rec.get("set"):
        raise SystemExit(f"origin/main's ledger has no {KEY_OUTCOME}: merge the outcome's seal first")
    return rec, sealed_doc(work_root(rec["set"], data) / "outcome.json", KEY_OUTCOME, entry)


def adoption_inputs(data=None, entry=None, pf=None):
    """(Zero renders, no writes.) Everything S5 needs, read and checked: the sealed outcome and answers, the set's
    sealed plan.json (KEY_SETS) and s-table (`_answers`' `s_tables_sha256`), the new plan (B6: the live one with
    `stock` alone replaced) and the targets' state under pipeline-fix/. -> dict with `refusal` ([] to adopt)."""
    entry = PP.main_entry() if entry is None else entry
    pf = pathlib.Path(pf) if pf is not None else pf_dir()
    rec, _ = outcome_sealed(data, entry)
    answers = the_answers(data, entry)
    name = rec["set"]
    probs = []
    seal = ((entry.get(KEY_SETS) or {}).get("sets") or {}).get(name) or {}
    set_plan = set_dir(name, data) / "plan.json"
    if seal.get("plan_sha256") != file_sha(set_plan):
        probs.append(f"{name}'s plan.json is not {KEY_SETS}' seal")
    stock = json.loads(set_plan.read_text())["stock"]
    table_p = work_root(name, data) / "s-table.json"
    if ((entry.get(KEY_ANSWERS) or {}).get("s_tables_sha256") or {}).get(name) != file_sha(table_p):
        probs.append(f"{name}'s s-table.json is not {KEY_ANSWERS}' seal")
    want = sorted(seal.get("sections_sha256") or [])
    got = sorted(file_sha(s["di_path"]) for c in CLASSES for s in stock[c])
    if want != got:
        probs.append(f"{name}'s sections are not {KEY_SETS}' sections_sha256")
    tg = adoption_targets(stock)
    if len(set(tg["new"])) != len(tg["new"]):
        probs.append(f"two of {name}'s sections share a file name under {STOCK_DIR}/")
    b5 = manifest_refusal(read(manifest_path(data)), manifest_now(data))
    if b5:
        probs.append(b5)
    exists = {p: (pf / p).exists() for p in tg["new"] + tg["live"] + tg["aside"]}
    old = read(pf / LIVE_FILES["stock_dis"]) or {}
    new = adopted_plan(old, adopted_stock(stock, pf)) if old else {}
    if old:
        probs += plan_equality_problems(old, new)
        probs += table_names_problems(json.loads(table_p.read_text()), new)
    return {"set": name, "outcome": rec, "answers": answers, "stock": stock, "old_plan": old, "new_plan": new,
            "table_path": table_p, "pf": pf, "targets": tg, "exists": exists,
            "refusal": adoption_refusal(rec, answers.get("chosen"), exists, None, probs)}


def adopt_check(data=None, entry=None, pf=None, ps=None):
    """`adopt-check` (zero renders, no write under pipeline-fix/): S5's preconditions and the restore line, as the
    adoption would run them, into <data>/product-stock/adopt/check.json (rewritten). -> the doc."""
    inp = adoption_inputs(data, entry, pf)
    live_why = live_refusal(ps_now() if ps is None else ps, {os.getpid(), os.getppid()}, markers(data))
    refusal = inp["refusal"] + ([live_why] if live_why else [])
    doc = {"schema": SCHEMA["adopt"], "set": inp["set"], "outcome": {k: inp["outcome"].get(k) for k in
                                                                     ("set", "code", "sdl", "sha256")},
           "refusal": refusal, "targets": inp["targets"], "exists": inp["exists"],
           "new_stock": {c: [stock_rel(s) for s in ss] for c, ss in inp["stock"].items()},
           "restore_line": restore_line(inp["set"]), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    return save(adopt_root(data) / "check.json", doc, data)


def _link_aside(src, dst):
    """Move src to dst without ever replacing dst: a hard link (refused when dst exists), then src unlinked."""
    os.link(src, dst)
    os.unlink(src)


def _place_new(p, b, done=None):
    """Write bytes to a temp file beside p, then link it into place: p appears whole or not at all, and an existing p
    is never replaced (the link refuses). The temp is recorded in `done` before it is written, so a failure leaves it
    for the undo to move aside."""
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f".{p.name}.{os.getpid()}.tmp")
    if done is not None:
        done.append(("tmp", str(tmp)))
    with open(tmp, "xb") as f:
        f.write(b)
        f.flush()
        os.fsync(f.fileno())
    os.link(tmp, p)
    os.unlink(tmp)


def _aside_path(p, stamp):
    return pathlib.Path(f"{p}.failed-{stamp}")


def undo_switch(pf, data, done, stamp):
    """Undo a switch stopped part-way, newest step first, deleting nothing: a new live file (whole or partial) moved
    aside as `<file>.failed-<stamp>`, then the Cambridge copy linked back to the live path; the stock files and any
    temp moved into `stock-open.failed-<stamp>/`; `adopt/xml-before` moved aside as `xml-before.failed-<stamp>` (so
    a rerun can write it again). -> [(step, "done" or the error)]."""
    pf = pathlib.Path(pf)
    bin_ = pf / f"{STOCK_DIR}.failed-{stamp}"
    out = []
    for ev in reversed(done):
        try:
            if ev[0] in ("new", "tmp", "stock"):
                q = pf / ev[1] if ev[0] != "tmp" else pathlib.Path(ev[1])
                if q.exists():
                    if ev[0] == "new":
                        _link_aside(q, _aside_path(q, stamp))
                    else:
                        bin_.mkdir(parents=True, exist_ok=True)
                        _link_aside(q, bin_ / q.name)
            elif ev[0] == "aside":
                live, aside = pf / ev[1], pf / ev[2]
                if live.exists():
                    _link_aside(live, _aside_path(live, stamp))
                if aside.exists():
                    _link_aside(aside, live)
            elif ev[0] == "xml":
                x = adopt_root(data) / ev[1]
                if x.exists():
                    os.rename(x, _aside_path(x, stamp))
            out.append((list(ev), "done"))
        except OSError as e:
            out.append((list(ev), f"{type(e).__name__}: {e}"))
    return out


def recovery_commands(done, stamp):
    """(Pure.) The shell commands that put this Mac back on the Cambridge files from the state a stopped switch
    reached (`done`), for when the automatic undo itself fails: "$PF" is pipeline-fix/, "$PS" is product-stock/. Each
    command is guarded and moves, never deletes. The restore line (adopt/check.json) serves only the complete
    switched state."""
    q = shlex.quote
    out = []
    for ev in reversed(done):
        if ev[0] == "aside":
            live, aside = ev[1], ev[2]
            out.append(f'cd "$PF" && {{ [ ! -e {q(live)} ] || mv -n {q(live)} {q(live + ".failed-" + stamp)}; }} && '
                       f'[ ! -e {q(live)} ] && [ -e {q(aside)} ] && mv -n {q(aside)} {q(live)}')
        elif ev[0] == "stock":
            out.append(f'cd "$PF" && mkdir -p {q(STOCK_DIR + ".failed-" + stamp)} && [ -e {q(ev[1])} ] && '
                       f'mv -n {q(ev[1])} {q(STOCK_DIR + ".failed-" + stamp + "/")}')
        elif ev[0] == "tmp":
            out.append(f'[ -e {q(ev[1])} ] && mkdir -p "$PF"/{q(STOCK_DIR + ".failed-" + stamp)} && '
                       f'mv -n {q(ev[1])} "$PF"/{q(STOCK_DIR + ".failed-" + stamp + "/")}')
        elif ev[0] == "xml":
            x = f"{ADOPT_DIR}/{ev[1]}"
            out.append(f'cd "$PS" && [ -e {q(x)} ] && mv -n {q(x)} {q(x + ".failed-" + stamp)}')
    return out


def write_only_xmls(data, tag_dir, log=print):
    """`model_preset.py --write-only` on copies of the two Any-Mac songs' sealed folders (zero renders) into
    adopt/<tag_dir>/. -> {tag: XML sha256}. An existing 0.7.133 work folder must write the same bytes after S5."""
    from learn import product_parity_anymac as PA

    out = adopt_root(data) / tag_dir
    if out.exists():
        raise SystemExit(f"{out} exists: written once (after a stopped switch, move it aside: the recovery text)")
    return {PA.SONGS[c]: PA.reference_xml(PA.sealed_work(c, data), c, out, log=log) for c in CLASSES}


def do_adopt(data=None, entry=None, pf=None, ps=None, log=print, xmls=None):
    """S5's switch (zero renders): with nothing live and every check passed, the 0.7.133 XMLs written from copies of
    the two Any-Mac songs' sealed folders (before), the live check run again just before the first write under
    pipeline-fix/, the set's four sections copied byte-equal under pf's STOCK_DIR, each live file moved aside as its
    Cambridge copy (never replaced: a hard link, then the unlink) and the new one placed in its path (written beside
    as a temp, then linked: `a1/plan.json`, the old with `stock` alone replaced, B6; `ls/s-table.json`, the set's
    sealed table, byte-equal). Then read back: B6, the live stock's audio is the set's, the live s-table is the sealed
    one. Any error from the first write to the read-back undoes the switch (`undo_switch`: nothing deleted) and stops
    with the state reached and the exact recovery commands (`recovery_commands`). -> adoption.json (once)."""
    chk = adopt_check(data, entry, pf, ps)
    if chk["refusal"]:
        raise SystemExit("S5 refuses: " + "; ".join(chk["refusal"]))
    if (adopt_root(data) / "adoption.json").exists():
        raise SystemExit("adoption.json exists: S5 switches once")
    inp = adoption_inputs(data, entry, pf)
    pf = inp["pf"]
    stamp = time.strftime("%Y%m%d-%H%M%S")
    done = [("xml", XML_DIRS[0])]
    try:
        xml_before = (xmls or write_only_xmls)(data, XML_DIRS[0], log)
        why = live_refusal(ps_now() if ps is None else ps, {os.getpid(), os.getppid()}, markers(data))
        if why:
            raise RuntimeError(why)
        old_sha = {rel: file_sha(pf / rel) for rel in LIVE_FILES.values()}
        old_audio = stock_audio(inp["old_plan"]["stock"])
        for c in CLASSES:
            for st in inp["stock"][c]:
                _place_new(pf / stock_rel(st), pathlib.Path(st["di_path"]).read_bytes(), done)
                done.append(("stock", stock_rel(st)))
        plan_b = (json.dumps(inp["new_plan"], indent=1) + "\n").encode()
        table_b = inp["table_path"].read_bytes()
        for (live, aside), body in zip(adoption_moves(inp["set"]), (plan_b, table_b)):
            _link_aside(pf / live, pf / aside)
            done.append(("aside", live, aside))
            done.append(("new", live))
            _place_new(pf / live, body, done)
            log(f"{live}: the Cambridge copy aside as {aside}; the {inp['set']} file placed")
        now_plan = json.loads((pf / LIVE_FILES["stock_dis"]).read_text())
        bad = plan_equality_problems(json.loads((pf / adoption_moves('')[0][1]).read_text()), now_plan)
        bad += table_names_problems(json.loads((pf / LIVE_FILES["s_table"]).read_text()), now_plan)
        if stock_audio(now_plan["stock"]) != stock_audio(inp["stock"]):
            bad.append("the live stock's audio is not the set's")
        if file_sha(pf / LIVE_FILES["s_table"]) != file_sha(inp["table_path"]):
            bad.append("the live s-table is not the set's sealed table")
        if bad:
            raise RuntimeError(f"the read-back after the switch: {bad}")
    except BaseException as e:
        undone = undo_switch(pf, data, done, stamp)
        ok = all(r == "done" for _, r in undone)
        cmds = recovery_commands(done, stamp)
        save(adopt_root(data) / f"stopped-{stamp}.json",
             {"schema": SCHEMA["adopt"], "error": f"{type(e).__name__}: {e}", "done": [list(d) for d in done],
              "undo": undone, "recovery": cmds}, data)
        state = ("undone: the live files are the Cambridge ones again; the set's files and xml-before moved aside "
                 f"(*.failed-{stamp})" if ok else "the undo did not finish: run the recovery commands")
        raise SystemExit(f"S5 stopped ({type(e).__name__}: {e}); {state}. Recovery, PF = pipeline-fix/, PS = "
                         f"product-stock/ (adopt/stopped-{stamp}.json):\n  " + "\n  ".join(cmds)) from e
    doc = {"schema": SCHEMA["adopt"], "set": inp["set"], "outcome_sha256": inp["outcome"].get("sha256"),
           "old": {"files_sha256": old_sha, "stock_audio": old_audio},
           "new": {"files_sha256": {rel: file_sha(pf / rel) for rel in LIVE_FILES.values()},
                   "stock_files": {stock_rel(st): file_sha(pf / stock_rel(st)) for c in CLASSES
                                   for st in inp["stock"][c]},
                   "stock_audio": stock_audio(now_plan["stock"])},
           "aside": {aside: file_sha(pf / aside) for _, aside in adoption_moves(inp["set"])},
           "restore_line": restore_line(inp["set"]), "xml_before": xml_before,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    return save_once(adopt_root(data) / "adoption.json", doc, data)


def runner_j0(name, t, kind, data=None):
    """The runner's J0 on half B for song t (S3's cards): the new card, or for a "gain" song the old one (B3 (a):
    the gain moves no J0)."""
    c = (read(card_path(name, t, data)) or {}).get("cards") or {}
    k = "old" if kind == "gain" else "new"
    if k not in c:
        raise SystemExit(f"{t}: no {k} card in S3's cards")
    return float(c[k]["j0"]["B"])


def real_run(cls, t, d, x, data=None, run=None):
    """One real `scripts/model_preset.py` run on song t from its song file (`--cls`, `--start 0`, the default
    route), as the product runs it."""
    import subprocess

    from learn import board as B
    from learn import product_parity_anymac as PA

    cmd = [sys.executable, str(B.REPO / "scripts" / "model_preset.py"), "--song", str(PA.song_file(cls, data)),
           "--cls", cls, "--start", "0", "--work", str(d), "--out", str(x)]
    r = (run or subprocess.run)(cmd, cwd=str(B.REPO))
    if r.returncode != 0:
        raise SystemExit(f"{t}: model_preset exit {r.returncode}")


def do_adopt_runs(data=None, entry=None, log=print, run=None, cards=None, xmls=None):
    """S5's check (renders: two real product runs and a card each): on the Any-Mac songs, the real `model_preset`
    run on the adopted stock against the runner (`runs_agree`), and the 0.7.133 XMLs written again from copies of the
    sealed folders, equal to the ones before. Their stage hashes, routes and XMLs become Any-Mac's references.
    -> runs.json (once)."""
    from learn import board_fx_set as FS
    from learn import product_parity_anymac as PA
    from learn import product_rebuild as PR

    ad = read(adopt_root(data) / "adoption.json")
    if ad is None:
        raise SystemExit("no adoption.json: `adopt` first")
    now = stock_now(data)
    if now["stock_audio"] != ad["new"]["stock_audio"]:
        raise SystemExit("the live stock is not the adopted one (B4)")
    plan, answers = the_plan(data, entry), the_answers(data, entry)
    name = ad["set"]
    kinds = kinds_for(name, plan, answers, data)
    songs, bad = {}, []
    for cls, t in ANYMAC_SONGS.items():
        d, x = adopt_root(data) / ADOPT_RUNS / t, adopt_root(data) / ADOPT_RUNS / f"{t}.xml"
        _guard(d, data)
        if not (d / "route.json").exists():
            d.mkdir(parents=True, exist_ok=True)
            real_run(cls, t, d, x, data, run)
        pre, route = PR.model_preset(d), read(d / "route.json")
        doc = FS.prod_doc(route, pre)
        if stock_refusal(now, stock_now(data)):
            raise SystemExit("the stock changed during the run (B4)")
        cd = (cards or card)(t, cls, doc, plan["render_path"], data)
        ln = math.log(cd["j0"]["B"] / runner_j0(name, t, kinds[t], data))
        why = runs_agree(answers["rows"][name][t], pre, ln)
        bad += [f"{t}: {w}" for w in why]
        songs[t] = {"cls": cls, "agree": not why, "why": why, "ln_B": ln, "card": cd,
                    "hashes": PA.sealed_hashes(d), "route": PA.route_summary(d), "preset_sha256": doc_sha(doc),
                    "xml_sha256": file_sha(x) if x.exists() else None,
                    "song_sha256": file_sha(PA.song_file(cls, data))}
        log(f"{t} ({cls}): {'agrees' if not why else 'DIFFERS: ' + '; '.join(why)} (ln {ln:+.4f})")
    after = (xmls or write_only_xmls)(data, XML_DIRS[1], log)
    if after != ad["xml_before"]:
        bad.append(f"--write-only on a 0.7.133 folder writes other bytes after S5: {after} vs {ad['xml_before']}")
    b5 = manifest_refusal(read(manifest_path(data)), manifest_now(data))
    if b5:
        bad.append(b5)
    doc = {"schema": SCHEMA["adopt"], "set": name, "ok": not bad, "why": bad, "songs": songs,
           "b5": b5 or "the sealed parity folders unchanged",
           "xml_after": after, "stock": now, "adoption_sha256": file_sha(adopt_root(data) / "adoption.json"),
           "renders": sum(s["card"].get("renders", 0) for s in songs.values()),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    return save_once(adopt_root(data) / "runs.json", doc, data)


# --- the declaration --------------------------------------------------------------------------------------------------------

def declaration():
    """The ledger's `phase_product_stock` (declared before any run; a test holds the ledger equal)."""
    return {
        "declared": "2026-12-09, the stock-DI swap plan (planner) with its review PASS WITH AMENDMENTS (B1-B8 binding, "
                    "all accepted; N3 adopted) and the orchestrator's decisions; the user's D2 (c) of 2026-12-09; zero "
                    "renders at declaration",
        "gate": {"board_entry": "brd-open: the product's three routes run on four CC BY 4.0 stock DIs, against brd-prod "
                                "(0.7.133: clean brd-rebuild, crunch brd-dyn, fallback brd-model); a parity entry "
                                "forced by the licence: at best it reads level with the current best (a drift signal "
                                "to name). The swap also makes a changed brd-model (the start and the fallback); the "
                                "sealed brd-model row stays as it is",
                 "product_change": "the stock DIs become open-licence audio, so the amp pick and the output gain of a "
                                   "preset can change (where the amp changes, every searched setting does); Any-Mac "
                                   "can ship them and D2 closes",
                 "cheapest": "data only, zero renders in S0; 336 renders a set to count the amp changes; searches only "
                             "where the amp changed or B3 fails; about 4.1k renders expected",
                 "next": "the SDS table; adopted: Any-Mac U2/U5 take the new files, then the delay detector's page "
                         "(adoption before its Phase 4); both sets worse: the user, D-c",
                 "end_to_end": "song file -> product preset on the new stock, against the 0.7.133 product preset, "
                               "through the true DI on half B by the score, on the 26 sealed parity songs; page brdo-1 "
                               "against the song if the score can't settle (D-b). Released real songs stay unjudged"},
        "entry": ENTRY, "opponent": OPPONENT, "page": PAGE,
        "data_only": {"live_files": dict(LIVE_FILES),
                      "unchanged": ["learn/product_path.py", "learn/product_rebuild.py", "scripts/model_preset.py",
                                    "learn/product_parity.py", "learn/product_parity_crunch.py",
                                    "board_fx_set.FROZEN_FILES", "board_rebuild2.GUARD_FILES"],
                      "how": "`product_path.cmd_render` unchanged with `amp_di_compare.a1_dir` pointed at the set's "
                             "folder in process; the pick as `cmd_pick` with the set's table passed in "
                             "(`product_path._feats`, `pick_amp`, `loudness_step.matched_gain`); the table as "
                             "`loudness_step.cmd_table`'s loop with the stock passed in"},
        "songs": {"clean": list(PP.PARITY_TAGS), "crunch": list(PC.ORDER), "anymac_control": dict(ANYMAC_SONGS)},
        "sets": list(SETS), "candidate_rule": CANDIDATE_RULE, "choice_rule": CHOICE_RULE,
        "steps": {"S1": "zero renders: plan (the 26 songs and the B5 manifest), candidates, check-sets, the 26 "
                        "repicks; seal _sets (each set's plan and checks, plan.json, the manifest) before S2",
                  "S2": "the controls (48 renders: the live s-table within 0.05 dB of the live file, 24; the two "
                        "Any-Mac songs' pick re-rendered: the sealed amp and the gain within one 0.1 dB step, 24; the "
                        "26 repicks exact from stored renders, 0), then per set the table (24) and each song's stored "
                        "answers through the set's DIs (12 a song), its pick; seal _answers (per song the new amp and "
                        "gain, the set chosen) before any search",
                  "S3": "B3, the searches, the cards, the outcome; seal _outcome after an independent audit",
                  "S4": "page brdo-1 only on SDS-open and D-b = page; its own amendment first",
                  "S5": "adoption after the audit and the orchestrator's go: B4's live check, B6's files, two real "
                        "model_preset runs on the Any-Mac songs; seal _adopted"},
        "kinds": {"gain": "same amp: the sealed product preset at the new gain. Routed songs only after B3 (a) passed "
                          "for every class and B3 (b) for the song; ln J0 is 0 by construction (J0 is level-free) and "
                          "the loudness moves by the gain change",
                  "search": "a changed amp on a routed song, or a same-amp routed song failing B3, or a fallback "
                            "whose reason depends on the start, or any fallback code outside (carrier, rebuild) "
                            "(`reference`, `assets`, `average`, the not-routed codes: searched, the safe side; none "
                            "of the 26 has one): `product_rebuild.do_search` from the new start in a copy of the "
                            "sealed folder",
                  "model": "a changed amp on a fallback song whose reason is decided before the start (carrier, "
                           "rebuild): brd-model's new preset (the stage run with a renderer that refuses)",
                  "product_preset": "as 0.7.133 writes it: route.json's settings with brd-model's gate "
                                    "(`board_fx_set.prod_doc`, `model_preset.canonical_gate`)"},
        "b3": {"a": f"{B3_PER_CLASS} same-amp routed songs a class (the largest |gain change|): the sealed product "
                    f"preset at the old and the new gain through the carrier (the search's judge, half A) and the true "
                    f"DI (both halves); J0 within {B3_REL} relative and each peak moving by the gain change within "
                    f"{B3_PEAK_DB} dB; a failure sends every same-amp routed song to the search",
               "b": "zero renders: every evaluation of each same-amp routed song's sealed search (step 1, step 2, "
                    "the final) with its peak shifted by the gain change keeps its usable status under the shifted "
                    "bound (`full_controls_c2.peak_bound`, `scratch_search.usable`); a failing song is searched",
               "replaces": "the plan's two confirmation searches at +-0.10"},
        "read": {"cards": "old and new product presets through the song's true DI as its parity cards render them "
                          "(clean brda-1's card, crunch brdd-1's), J0 on both halves, the render path origin/main's "
                          "`phase_product_render_path`; the old card renders fresh beside the new one",
                 "control": f"the card path: on the two Any-Mac songs the parity's own sealed product preset "
                            f"(before 0.7.133's A8 time-effect reset and canonical gate, which change brd-prod's bytes, "
                            f"so brd-prod's presets have no sealed J0; the crunch fallbacks have none in either form) "
                            f"rendered again (4 renders); every card whose preset has a sealed J0 "
                            f"(the parity plans' answers, cards and gate rows) within {CONTROL_REL} relative on half "
                            f"B, else SDS-stopped",
                 "deciding": "ln(J0 new / J0 old) on half B, a 90% t interval by song over the 26 (pooled) and over "
                             "the changed-amp songs alone (B1)",
                 "beside": "by class (clean 8, crunch 18; pooled and changed), clustered by session (brda-1's intake "
                           "sessions, brdd-1's draw session ids), songs beyond +-0.10 each way, N3, picked amp = true "
                           "amp on crunch (old, new; clean truths are real amps)",
                 "within_ln": WITHIN_LN, "song_ln": SONG_LN, "pass_ln": PASS_LN,
                 "wording": "every number 'by the score'; an interval inside +-0.05 reads 'not readable by the score', "
                            "never 'equal' (B2)"},
        "sds_table": list(SDS_TABLE), "adopting": list(ADOPTING),
        "sdl": {"table": list(SDL_TABLE), "rule": "per song |LUFS(preset) - LUFS(S on its amp)| through the true DI, "
                                                  "old and new; a gain song's new LUFS and peak are its old ones plus "
                                                  "the gain change", "worse_db": SDL_WORSE_DB,
                "beside": ["within 1 dB and 2 dB, old and new", "clamped gains, old and new",
                           "peaks over 0 dBFS, old and new", "median gap, old and new"],
                "applies": "in every adopting cell, SDS-same and SDS-better included, and on D-b's adopt (B7)"},
        "n3": "beside only: on each changed-amp searched song, the amp with the lower final search value (carrier "
              "against the stem) against the amp better through the true DI; brd-ampfit (the amp picked on the "
              "song's own rebuilt DI) is a later entry with its own gate",
        "b4": "every product-path runner records the stock and model data (`stock_now`: `board_model."
              "model_data_now` and the stock sections' audio sha256) at plan time and per song and refuses on a "
              "change (`stock_refusal`); a page refuses mixed stock (`mixed_stock_refusal`, with the page's declared "
              "base when given): the delay page's runner and Any-Mac U3/U5 call them, and the delay page declares its "
              "base (old stock or brd-open) for all its songs; songs reusing sealed 0.7.133 presets (the delay page's "
              "28) carry the explicit old-stock record (`old_stock_record`, `reused_records`: product-stock plan.json's "
              "`stock`, recorded before S5); `stock_now` reads this Mac's live files only, and Any-Mac U5's installed "
              "bundle rests on U2's manifest hashes; S5 adopts only after `live_refusal` (run markers and the process "
              "table, every `learn.product_*` runner but this one's read-only steps) reads nothing live",
        "b5": "new runs write only under <data>/product-stock/ (every write guarded); a sha256 manifest of "
              "product-parity/work and product-parity-crunch/work is taken at `plan`, checked at the outcome, and "
              "must match after S5; the --write-only done test runs on a copy",
        "b6": "the new a1/plan.json equals the old except `stock` (`units`, `phase`, `time` kept); the new s-table's "
              "`stock` names equal plan.json's `di` names in order; the old files move beside as *.cambridge.json "
              "with their sha256 in the ledger; the restore line is tested",
        "b8": "S1 (the orchestrator's call on the code review, 2026-12-09): the measure step's own consequence "
              "decides, the section after `song_bank.measure` against the average guitar (each level-free, mean |dB| "
              "over 80 Hz - 8 kHz, `measure_balance_off`) at or under the worst stock section in use (3.5 dB today); "
              "open-m's cut skips a window that fails it; a riff that fails makes open-r SDS-unfit; beside, its max "
              "dB and the share of bins whose wanted correction lies beyond +-15 dB (the first bar, 0.314 today, "
              "which would have removed three of the four riffs); a stereo source dual-mono over the cut span or its "
              "left channel declared",
        "user_decisions": list(USER_DECISIONS),
        "renders": "S0 none; S1 none; S2 48 + 336 a set; S3 32 for B3 (a) (8 a song, 4 songs) + about 264 a "
                   "searched song + cards about 2 a preset (old, S, new, S new) + 4 for the card-path control; about "
                   "4.1k expected",
        "machine": "every render step holds a render slot (3 render processes machine-wide, no separation beside) "
                   "and stops below the 15 GB disk guard; nothing writes under pipeline-fix/ before S5",
        "seals": "read from origin/main's ledger: _sets (the sets, plan.json, the manifest), _answers, _outcome, "
                 "_adopted",
        "code": "learn/product_stock.py; tests/test_product_stock.py",
    }


# --- the command line -------------------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.product_stock", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("plan", "candidates", "check-sets", "repick", "table", "render", "pick", "control", "answers",
                 "peak-check", "gain-check", "search", "write", "cards", "outcome", "live-check", "manifest-check",
                 "tables", "declare", "adopt-check", "adopt", "adopt-runs"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        if name in ("candidates", "table", "render", "pick"):
            p.add_argument("--set", required=True, choices=SETS if name == "candidates" else (LIVE,) + SETS)
        if name in ("peak-check", "gain-check", "search", "write", "cards", "outcome"):
            p.add_argument("--set", default=None, help="the other set after SDS-worse; default the chosen one")
        if name in ("render", "search", "cards"):
            p.add_argument("--shard", type=PP.parse_shard, default=(0, 1))
        if name == "render":
            p.add_argument("--anymac", action="store_true", help="the two Any-Mac songs only (the control)")
        if name == "search":
            p.add_argument("--first", type=int, default=0)
    a = ap.parse_args(argv)
    log = lambda m: print(m, flush=True)            # noqa: E731
    if a.cmd == "tables":
        print(json.dumps({"sds": SDS_TABLE, "sds_problems": sds_table_problems(), "sdl": SDL_TABLE,
                          "sdl_problems": sdl_table_problems()}, indent=1))
        return
    if a.cmd == "declare":
        print(json.dumps({PHASE: declaration()}, indent=1, ensure_ascii=False))
        return
    if a.cmd == "live-check":
        why = live_refusal(ps_now(), {os.getpid(), os.getppid()}, markers(a.data_dir))
        print(why or "nothing live")
        return 1 if why else 0
    if a.cmd == "manifest-check":
        manifest_check(a.data_dir)
        print("sealed folders unchanged")
        return
    if a.cmd == "plan":
        ps, ms = do_plan(a.data_dir)
        print(f"STOCK PLAN: 26 songs; plan.json {ps[:12]}, manifest {ms[:12]} (both go into {KEY_SETS})")
        return
    if a.cmd == "candidates":
        with run_marker(f"product_stock candidates {a.set}", a.data_dir):
            doc = do_candidates(a.set, a.data_dir, log)
        print(f"STOCK CANDIDATES {a.set}: " + json.dumps({c: [s["di"] for s in doc["stock"][c]] for c in CLASSES}))
        return
    if a.cmd == "check-sets":
        out = do_check_sets(a.data_dir, log)
        seal = {"sets": out, "plan_sha256": file_sha(plan_path(a.data_dir)) if plan_path(a.data_dir).exists() else None,
                "manifest_sha256": file_sha(manifest_path(a.data_dir)) if manifest_path(a.data_dir).exists() else None}
        print(f"for the ledger's {KEY_SETS}: {json.dumps(seal)}")
        return
    if a.cmd == "repick":
        doc = do_repick(a.data_dir, log)
        print(f"REPICK: {doc['equal']} of {doc['of']} sealed picks reproduced")
        return 0 if doc["equal"] == doc["of"] else 1
    if a.cmd == "adopt-check":
        doc = adopt_check(a.data_dir)
        print(f"S5 CHECK {doc['set']}: " + ("ready" if not doc["refusal"] else "refuses: " + "; ".join(doc["refusal"])))
        print(f"restore line (PF = pipeline-fix/): {doc['restore_line']}")
        return 1 if doc["refusal"] else 0
    if a.cmd == "adopt":
        doc = do_adopt(a.data_dir, log=log)
        print(f"S5 ADOPTED {doc['set']}: live files {json.dumps(doc['new']['files_sha256'])}")
        print(f"restore line (PF = pipeline-fix/): {doc['restore_line']}")
        return
    if a.cmd == "adopt-runs":
        with run_marker("product_stock adopt-runs", a.data_dir):
            doc = do_adopt_runs(a.data_dir, log=log)
        print(f"S5 RUNS {doc['set']}: {'agree' if doc['ok'] else 'DIFFER: ' + '; '.join(doc['why'])}")
        sha = file_sha(adopt_root(a.data_dir) / "runs.json")
        print(f"for the ledger's {KEY_ADOPTED}: {json.dumps({'set': doc['set'], 'ok': doc['ok'], 'runs_sha256': sha, 'adoption_sha256': doc['adoption_sha256']})}")
        return 0 if doc["ok"] else 1
    plan = the_plan(a.data_dir)
    if a.cmd == "table":
        renders_ready(plan, a.set, a.data_dir)
        with run_marker(f"product_stock table {a.set}", a.data_dir):
            do_table(a.set, plan, a.data_dir, log)
        return
    if a.cmd == "render":
        renders_ready(plan, a.set, a.data_dir)
        tags = list(ANYMAC_SONGS.values()) if a.anymac or a.set == LIVE else plan["order"]
        with run_marker(f"product_stock render {a.set}", a.data_dir):
            n = do_render(a.set, plan, PP.mine(tags, a.shard), a.data_dir, log)
        print(f"STOCK RENDER {a.set} {a.shard[0]}/{a.shard[1]}: {n} songs")
        return
    if a.cmd == "pick":
        print(f"STOCK PICK {a.set}: {do_pick(a.set, a.data_dir, log)} songs")
        return
    if a.cmd == "control":
        doc = do_control(plan, a.data_dir)
        print(f"STOCK CONTROL: {'passed' if doc['ok'] else 'FAILED (SDS-stopped)'}: {json.dumps(doc['rows'])}")
        return 0 if doc["ok"] else 1
    if a.cmd == "answers":
        doc, sha = do_answers(plan, a.data_dir)
        print(f"STOCK ANSWERS: changes {doc['changes']}, unfit {doc['unfit']}, chosen {doc['chosen']}")
        print(f"for the ledger's {KEY_ANSWERS}: {json.dumps({'sha256': sha, 'chosen': doc['chosen'], 'changes': doc['changes']})}")
        return
    answers = the_answers(a.data_dir)
    name = scored_set(answers, a.set)
    if a.cmd == "peak-check":
        doc = save(work_root(name, a.data_dir) / "b3b.json", b3b_doc(name, plan, answers, a.data_dir), a.data_dir)
        print(f"B3 (b) {name}: {len(doc['songs'])} same-amp routed songs; failed {doc['failed']}")
    elif a.cmd == "gain-check":
        with run_marker(f"product_stock gain-check {name}", a.data_dir):
            doc = do_b3a(name, plan, answers, a.data_dir, log)
        print(f"B3 (a) {name}: {'ok' if doc['ok'] else 'FAILED: every same-amp routed song is searched'}")
    elif a.cmd == "search":
        order = search_order(plan, answers, name, a.data_dir)
        tags = order[:a.first] if a.first else PP.mine(order, a.shard)
        if not a.first:
            for t in order[:2]:
                if not (work(name, t, a.data_dir) / "route.json").exists():
                    raise SystemExit(f"run `search --first 2` first: {t} is not searched")
        with run_marker(f"product_stock search {name}", a.data_dir):
            print(f"STOCK SEARCH {name}: {do_search(name, plan, answers, tags, a.data_dir, log)} renders")
    elif a.cmd == "write":
        print(f"STOCK WRITE {name}: {do_write(name, plan, a.data_dir, log)} XMLs")
    elif a.cmd == "cards":
        with run_marker(f"product_stock cards {name}", a.data_dir):
            have = do_cards(name, plan, answers, PP.mine(plan["order"], a.shard), a.data_dir, log)
        print(f"STOCK CARDS {name}: {len(have)} songs")
    elif a.cmd == "outcome":
        doc, sha = do_outcome(name, plan, answers, a.data_dir)
        print(f"STOCK {doc['code']} / {doc['sdl']} on {name}: {doc['line']}; then: {doc['then']}")
        print(f"for the ledger's {KEY_OUTCOME}: {json.dumps({'set': name, 'code': doc['code'], 'sdl': doc['sdl'], 'sha256': sha})}")


if __name__ == "__main__":
    sys.exit(main())
