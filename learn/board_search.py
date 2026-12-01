"""brd-search (T4): the pure core and the declaration (`docs/board-plan.md`, section "T4: brd-search"; ledger `board`
`phase_board_search`). Unit U0 of the planner's plan (handover plans/brd-search-plan.md, its independent review's ten
binding amendments applied).

brd-search is a song-only search over every dry setting. Candidate presets are rendered through stock dry guitars
(other players' DI sections, never the song's) and compared with the song's separated guitar (X-LANCE's stem, as the
product separates it) by a statistic that pools over time (`ts-embed`, the shipped amp pick's feature), plus a soft
pull toward real labels (the band). It starts from brd-model's sealed preset on brd-model's amp. A no-ears screen on 20
new built songs decides whether any objective reads the song (`BRDS_SCREEN_TABLE`); a transfer check on the same songs
decides whether a search guided by it lowers the true distance (`BRDS_TRANSFER_TABLE`); only then the board run and the
read `brds-1` against brd-model (`BRDS_TABLE`).

    $MAIN -m learn.board_search table     # the three tables and their guards (zero renders)
    $MAIN -m learn.board_search power     # the screen's power table, recomputed (numpy; zero renders)
    $MAIN -m learn.board_search declare   # phase_board_search's code-built part, as JSON

Nothing here renders, separates, reads a judge file or a board file. No numpy at import (the power simulation imports it
inside). Tested in tests/test_board_search.py.

# Names, keys, seeds
- Entry `SEARCH = "brd-search"`; read `READ_SEARCH = "brds-1"`, the pair `SEARCH_PAIR` (brd-search over brd-model),
  2 letters, built songs only. `SEARCH`, `SEARCH_PAIR`, `SEARCH_BESTS` and `BRDS_TABLE` are defined in `learn/board.py`
  (so `board.READ_TABLES` holds the pair's table without an import cycle) and re-exported here.
- Ledger keys, in run order (`SEARCH_KEYS`): `phase_board_search` (this declaration), `_screen_draw` (the screen's
  draw.json, the stock pool and the band's sha256, before any screen render), `_screen_records` (the screen's stored
  features and scores, hashed before `read`), `_screen_outcome` (the BRDS-screen code, after the audit),
  `_transfer` (the transfer records' hash, before its read), `_transfer_outcome` (the BRDS-transfer code), `_plan` (the
  run plan: code commit, pool, band, objective configuration, the band's weight, the start tolerances, the model's
  data), `phase_board_entry_brd-search` (the presets' hash, before any board render), `phase_board_read_brds-1` (the
  key, before publishing) and `_outcome`.
- Seeds: `SCREEN_SEED` (the board's seed + 3: the screen's draw and its candidates), `CARRIER_SEED` (+ 4: carrier
  ties); the power simulation uses the board's `SIM_SEED`.

# Folders (every unit takes the data root; in a worktree pass `--data-dir ~/ndsp-presets`)
- `search_root(data)` = <board root>/search/: pool.json, band.json (U2), weights.json (U1), plan.json, runs/<tag>/
  (U4). Outside the board's manifest (`board.SEALED_PARTS`), so `learn.board verify` is unchanged.
- `screen_root(data)` = <data>/board-screen/: the screen's own board root (board.json, draw.json, songs/, truth/ in the
  board's layout, `board_*` helpers called with `root=` it), plus screen/ (U3) and transfer/ (U6).

# Interfaces for the parallel units (U0 fixes these names; units add to them, never change them)

**U1, the objectives** (`learn/tone_stats.py`, `learn/tone_embed_server.py`, `tests/test_tone_stats.py`). Every objective
is a distance, lower is closer, computed from one target (the stem, or beside it the true guitar) and the renders of one
candidate through a carrier set:
- `ts-embed` (`TS_EMBED`): `OBJECTIVE_RULES[TS_EMBED]`. The adopted model's body features (`product_path._adopted`,
  `_feats`, as `cmd_answers` and `cmd_pick` call them), time mean and standard deviation, both seeds averaged, inputs
  floored at -90 dB, half A; the stem brought to the model's level by the **mix's** gain (`inference_gain_db(mix)`,
  `step4_half`), each render by its own; cosine distance, averaged over the carriers. Served by a CPU feature process
  (`$TORCH_PY`), torch threads capped at `MACHINE["feature_threads"]`, at most one per render shard.
- `ts-hand` (`TS_HAND`), `ts-both` (`TS_BOTH`), `ts-embed-oof` (`TS_EMBED_OOF`, the fold models `OOF_MODELS`, both
  seeds): `OBJECTIVE_RULES`. ts-hand reads the same model-level log-mel as ts-embed (amendment 3's footing).
- Contract (`INVARIANCE`): unchanged by a gain on the song (mix and stem together) and on any render; a non-finite
  render's value is `math.inf` (the worst; `ranks` treats every non-finite as worst). The primary check is the 1e-6
  reproduction of a stored non-board model-path run's three amp distances.
- `fit-weights` writes weights.json once with its sha256 (A2's stored mels, board units left out).

**U2, carriers and the band** (`learn/board_carriers.py`, `tests/test_board_carriers.py`).
- `pool`: the stock list (`POOL_RULE`), descriptor rows `{"id", "di_file", "session", "player", "cls", "onset_rate",
  "pitch_median", "pitch_spread"}` (`CARRIER_DESCRIPTORS`), the filters counted by name, its sha256; refuses under
  `POOL_MIN` in either class.
- `band`: `label_exclusions(labels, draw_songs, sealed_units, screen_songs=...)` over the C2 and C2r label rows
  (`board.label_rows`' shape), `draw_songs` all 16 of the board's draw.json (refused otherwise: amendment 7);
  `band_counts` printed per class and amp after the exclusions; then `band_of(settings_list, specs)` per (class, amp)
  over the searched continuous dims (`scratch_search.dim_spec` form). band.json holds every cell and its sha256.
- `carriers --stem FILE`: `match_carriers(stem_row, pool_rows_of_class)`, the 4 nearest on 4 DI files, nearest first;
  the screen's 1-, 2- and 3-carrier rows take the first k of these 4. `fixed-2` is `PF/a1/plan.json`'s pair for the
  class, as shipped.

**U3, the screen** (`learn/board_screen.py`, `tests/test_board_screen.py`; root `screen_root`). Draw `SCREEN_SONGS` with
`SCREEN_SEED` by `SCREEN_DRAW_RULE`; per song the 12 `SCREEN_CANDIDATES` in that order (`between` makes the two path
points; `PATH_POINTS`), rendered through the true DI and through `matched-4` and `fixed-2` by the **joined one-process
path** U4 uses (amendment 4). `read` (zero renders) feeds `screen_read`:
- `per_row`: `{row_id: [{"song", "cls", "own": [12 values against the song's own target], "wrong": {other tag of the
  same class: [12 values of this song's candidates against that song's target]}, "j0": [12 true J0]}]}` for every
  row in `SCREEN_ROWS` (the deciding six, `OOF_ROW`, `BLIND_ROW` whose own and wrong are the candidates' band
  penalties, the guitar-target rows); beside rows (1 to 4 carriers, halves, clean and crunch, by lender session and
  player) through `screen_row` alone.
- `picks`: `{row_id: [{"song", "cls", "values": [12], "j0": [12]}]}` (`pick_gain`).
- `controls`: `{tag: the truth control's share of Cen's distance}` (`board.truth_control`), `n_built`.
- The band's weight: `band_weight([iqr(objective values over the 7 label candidates) per song])`, written to
  `phase_board_search_plan`. `read` refuses before `phase_board_search_screen_records` holds the records' sha256 on
  origin/board, and refuses a second read.

**U4, the search and the entry** (`learn/board_search_run.py`, `tests/test_board_search_run.py`). C2's staging (`SEARCH`
dict): the pinned `scratch_search.step1_search` and `step1_choice` (budget `SEARCH_RULE["step1"]`), then a copy of C1b's
rooms (16) and mics-and-EQ (48) stages taking `within(value, ref, tol)` with `start_tol(objective, plan)` (amendment 4),
the final rendered fresh, C2's peak guard; checkpoints `CHECKPOINTS` kept. The value is `objective + weight *
penalty(settings, band)`. The output gain re-matched by the shipped loudness step on the class's two stock DIs.
- A song that refuses (`FALLBACK_REASONS`) gets brd-model's sealed preset with `fallback_record` (amendment 6);
  entry.json carries `"fallbacks": {tag: fallback_record}` (empty when none; `board.entry_refusal` ignores the extra
  key) beside `B.write_entry`'s fields, and every song's `STAGING_FIELDS` record its own staging fallbacks.
- Per-song records only in the board run, no per-evaluation audio or mel (`MACHINE["records"]`). `search` refuses
  unless `phase_board_search_plan` on origin/board names plan.json's sha256 (`board.seal_refusal`).

**U5, the page and the read** (extends `learn/board_page.py`, `tests/test_board_page.py`; three model-1 corrections in
`learn/board.py`). The read `brds-1` (`READ_SEARCH`, `SEARCH_LETTERS`), built songs only. `hold`: `hold_rule` on the
two entries' score.json songs (half `HOLD_HALF`); `held_state(hold, user_yes)`. `read`/`outcome`: `brds_outcome(cards,
n_first, held, oof=...)` (the `held` key: `entry_outcome` itself matches no BRDS cell, because every BRDS cell carries
`held`; `board_page.void_code` looks for a cell matching exactly `{"read": False}`, so BRDS's void code needs
`void_code_of(BRDS_TABLE)`), with `home_ground_note` in every cell. A fallback song plays on one letter and leaves the
read (`same_letter`).

**U6, the transfer check** (`learn/board_screen_transfer.py`, its test; screen root only, never a board song). Start:
the product's model path (answers, then the stock-DI pick; 6 renders a song). Step 1 only at `TRANSFER["budget"]`,
the configuration that would carry the board run. The start and the 50- and 100-evaluation incumbents scored by
`board.judge_truth` (root = the screen root) on half B. `transfer_read(per_song)` codes `BRDS_TRANSFER_TABLE`; the
records' sha256 goes into `phase_board_search_transfer` before the read.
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

# --- names, keys, seeds ----------------------------------------------------------------------------------------------------

SEARCH, SEARCH_PAIR, SEARCH_BESTS, BRDS_TABLE = B.SEARCH, B.SEARCH_PAIR, B.SEARCH_BESTS, B.BRDS_TABLE
READ_SEARCH = "brds-1"                 # brd-search over brd-model, the 12 open built songs
SEARCH_LETTERS = 2
# The plan's two seeds, written as the board's seed plus an offset: tests/test_board.py keeps the board's seed family's
# literal digits to board.py alone. The values are the plan's (the ledger's `seeds` holds them as numbers).
SCREEN_SEED = B.BOARD_SEED + 3         # the screen's draw and its candidates
CARRIER_SEED = B.BOARD_SEED + 4        # carrier ties
SIM_SEED = B.SIM_SEED                  # the screen's power simulation (the board's power seed)

KEY_SEARCH = "phase_board_search"
KEY_SCREEN_DRAW = KEY_SEARCH + "_screen_draw"
KEY_SCREEN_RECORDS = KEY_SEARCH + "_screen_records"
KEY_SCREEN_OUT = KEY_SEARCH + "_screen_outcome"
KEY_TRANSFER = KEY_SEARCH + "_transfer"
KEY_TRANSFER_OUT = KEY_SEARCH + "_transfer_outcome"
KEY_PLAN = KEY_SEARCH + "_plan"
KEY_ENTRY = B.ENTRY_KEY_PREFIX + SEARCH
KEY_READ = B.READ_KEY_PREFIX + READ_SEARCH
KEY_READ_OUT = KEY_READ + "_outcome"
SEARCH_KEYS = (KEY_SEARCH, KEY_SCREEN_DRAW, KEY_SCREEN_RECORDS, KEY_SCREEN_OUT, KEY_TRANSFER, KEY_TRANSFER_OUT,
               KEY_PLAN, KEY_ENTRY, KEY_READ, KEY_READ_OUT)

SCHEMAS = {"pool": "board-search-pool-1", "band": "board-search-band-1", "weights": "board-search-weights-1",
           "screen_draw": "board-screen-draw-1", "screen_read": "board-screen-read-1",
           "transfer": "board-search-transfer-1", "plan": "board-search-plan-1", "run": "board-search-run-1"}

SEARCH_DIR = "search"                  # under the board root
SCREEN_DIR = "board-screen"            # under the data root: the screen's own board root


def search_root(data=None):
    return B.board_root(data) / SEARCH_DIR


def screen_root(data=None):
    return (pathlib.Path(data).expanduser() if data else B.DATA) / SCREEN_DIR


# --- the objectives (plan 3.2; amendments 3 and 10) ---------------------------------------------------------------------------

TS_EMBED, TS_HAND, TS_BOTH, TS_EMBED_OOF = "ts-embed", "ts-hand", "ts-both", "ts-embed-oof"
OBJECTIVES = (TS_EMBED, TS_HAND, TS_BOTH)          # the declared objectives, all on the same renders
OOF_MODELS = tuple(f"C3r-all-k{k}" for k in range(B.C3R_FOLDS))   # both seeds of each
OOF_NOTE = ("C3r-all-k0 to k3 each held their own fold's units out of training, both seeds averaged; their "
            "initialisation saw every DI in pretraining, so they are only partly out of fold")
OBJECTIVE_RULES = {
    TS_EMBED: ("primary: the shipped amp pick's statistic, unchanged (product_path.cmd_answers, cmd_pick): the adopted "
               "model's body features, their time mean and standard deviation, both seeds averaged, on inputs floored at "
               "-90 dB, on half A; the stem brought to the model's input level by the mix's gain (inference_gain_db of "
               "the mix, then step4_half), each render by its own gain; cosine distance, averaged over the carriers"),
    TS_HAND: ("beside: a fixed vector on the same model-level log-mel as ts-embed (60 Hz to 8 kHz, active frames only): "
              "the broad spectral envelope (band means, each signal's own mean level removed, first 13 cosine-transform "
              "terms); dynamics (10th to 90th percentile spread of frame level in the low, middle and high thirds, and "
              "the 95th-less-50th spread overall); clutter (spectral flatness of 1 to 6 kHz, median and 90th "
              "percentile); decay (median fall in dB a second after level peaks). Averaged over the carriers, then a "
              "weighted Euclidean distance; each weight the feature's share of variance from the preset rather than "
              "the carrier, fitted once on A2's stored stock-DI mels (board units left out), else on the screen's label "
              "candidates before any truth is read"),
    TS_BOTH: "beside: ts-embed and ts-hand, each divided by its median spread over a song's candidates, then summed",
    TS_EMBED_OOF: "beside, never deciding: ts-embed with the fold models (" + ", ".join(OOF_MODELS) + ") in place of "
                  "the adopted model; " + OOF_NOTE,
}
INVARIANCE = ("every objective is unchanged by a gain on the song (mix and stem together) and by a gain on any render "
              "(amendment 3: the stem is levelled by the mix's gain, so a gain on the stem alone may change ts-embed); "
              "a non-finite render scores the worst value (inf); the primary check is ts-embed reproducing a stored "
              "non-board model-path run's three amp distances to 1e-6")

MATCHED, FIXED = "matched-4", "fixed-2"            # the carrier sets
CARRIER_SETS = {MATCHED: 4, FIXED: 2}
STEM, GUITAR = "stem", "guitar"                    # the target: X-LANCE's stem of the mix (the product's), or the true
#                                                    clean guitar (beside: what the stem costs)
BLIND = "band-prior"                               # the song-blind ranker: each candidate's band penalty, no song input


def row_id(objective, carriers=MATCHED, target=STEM):
    return f"{objective}|{carriers}|{target}"


PRIMARY = row_id(TS_EMBED)
HOLM_ROWS = (row_id(TS_HAND), row_id(TS_BOTH), row_id(TS_EMBED, FIXED), row_id(TS_HAND, FIXED),
             row_id(TS_BOTH, FIXED))               # the five beside rows Holm covers, on d (amendment 1)
DECIDING_ROWS = (PRIMARY,) + HOLM_ROWS
OOF_ROW = row_id(TS_EMBED_OOF)
BLIND_ROW = BLIND
GUITAR_ROWS = tuple(row_id(o, c, GUITAR) for c in CARRIER_SETS for o in OBJECTIVES)
SCREEN_ROWS = DECIDING_ROWS + (OOF_ROW, BLIND_ROW) + GUITAR_ROWS


# --- the stock dry guitars (plan 3.3) -----------------------------------------------------------------------------------------

CARRIER_DESCRIPTORS = ("onset_rate", "pitch_median", "pitch_spread")   # z-scored over the class's pool, equal weights
POOL_MIN = {"sections": 12, "files": 4}            # per class, after the filters; under it U2 stops for the orchestrator
POOL_RULE = {
    "source": "the clean-DI library's trusted 10-s sections (its manifest; prior_probe's hours selection, 320 sections "
              "counted 2026-11-28)",
    "filters": ["gain class clean or crunch by the library's own tag",
                "no file a user DI check marked heavy or dropped",
                "no DI file with a unit on a sealed list (V-real, the reserve, NS, route 3's fresh draw, sitting 2)",
                "no DI file, session or player of any board song (drawn, spare or dropped) or screen song: printed, "
                "expected zero",
                "Silent Waves and Drowning out"],
    "hash": "the list written once with its sha256, into phase_board_search_screen_draw",
    "matched": "per song the 4 sections on 4 different DI files nearest the stem by the z-scored onset rate, median "
               "pitch and pitch spread (one autocorrelation estimator on the stem and on every section); ties by "
               f"CARRIER_SEED's order ({CARRIER_SEED}); the stem alone decides",
    "fixed": "the shipped pick's two stock DIs for the class (a1/plan.json), as shipped; used as carriers only",
}


def _z_params(rows, keys):
    out = {}
    for k in keys:
        v = [r[k] for r in rows]
        m = sum(v) / len(v)
        sd = math.sqrt(sum((x - m) ** 2 for x in v) / len(v))
        out[k] = (m, sd)
    return out


def _finite(x):
    try:
        return math.isfinite(float(x))
    except (TypeError, ValueError):
        return False


def _pos(x):
    return _finite(x) and float(x) > 0


def match_carriers(stem, rows, k=CARRIER_SETS[MATCHED], seed=CARRIER_SEED, keys=CARRIER_DESCRIPTORS):
    """(Pure.) A song's carriers: the k pool sections on k different DI files nearest the stem's descriptors, each
    descriptor z-scored over the pool (`rows`, the song's class only; population sd), equal weights, Euclidean. Pool
    rows with a non-finite descriptor leave the pool; a descriptor the stem lacks (non-finite) or with no spread leaves
    the distance; both are reported. Ties break by a seeded order of the section ids. stem: {descriptor: value}; rows:
    [{"id", "di_file", descriptor: value}]. -> {"carriers": [{"id", "di_file", "distance"}] nearest first, "used",
    "dropped_rows", "dropped_keys"}. Refuses (SystemExit) under k distinct DI files."""
    use = [r for r in rows if all(_finite(r.get(c)) for c in keys)]
    zp = _z_params(use, keys) if use else {}
    on = [c for c in keys if _finite(stem.get(c)) and zp.get(c, (0, 0))[1] > 0]
    order = sorted(r["id"] for r in use)
    random.Random(seed).shuffle(order)
    pos = {i: n for n, i in enumerate(order)}

    def dist(r):
        return math.sqrt(sum(((float(r[c]) - float(stem[c])) / zp[c][1]) ** 2 for c in on))

    ranked = sorted(use, key=lambda r: (dist(r), pos[r["id"]]))
    out, files = [], set()
    for r in ranked:
        if r["di_file"] in files:
            continue
        files.add(r["di_file"])
        out.append({"id": r["id"], "di_file": r["di_file"], "distance": dist(r)})
        if len(out) == k:
            break
    if len(out) < k:
        raise SystemExit(f"the pool holds {len(files)} DI files with finite descriptors, under {k}")
    return {"carriers": out, "used": on, "dropped_rows": len(rows) - len(use),
            "dropped_keys": [c for c in keys if c not in on]}


# --- the real-label band (plan 3.4; amendment 7) -------------------------------------------------------------------------------

BAND_PCT = (0.05, 0.95)
BAND_MIN_LABELS = 20                    # a cell under this uses its smallest-to-largest range, and says so
BAND_MIN_HALF = 0.025                   # a floor on a control's half-width, in its unit space (implementer call)
BAND_RULE = {
    "source": "every stored search label (C2 and C2r) of the song's class on the searched amp",
    "out": ["each drawn built song's truth label and every label of that label's cluster (its DI file) on any amp: all "
            "16 drawn (12 open, 3 spare, 1 dropped; amendment 7)",
            "every label of a drawn song's own unit or DI file",
            "labels of units on a sealed list; Silent Waves and Drowning"],
    "band": "per searched continuous control, in its unit space: the labels' median and the half-width of their 5th "
            "to 95th percentile (linear interpolation); under 20 labels the smallest-to-largest range, said so; the "
            f"half-width floored at {BAND_MIN_HALF}",
    "penalty": "free inside the band; outside it the squared excess in half-widths, averaged over the controls",
    "weight": "one number set on the screen and frozen: a penalty of 1 (every control one half-width outside) costs the "
              "median, over screen songs, of the interquartile spread of the objective across the seven label "
              "candidates",
    "use": "a soft pull only; never a menu: no whole label is ever a candidate in the board run",
    "counts": "printed per class and amp after the exclusions",
}
EXCLUSION_REASONS = ("a label of Silent Waves or Drowning", "a label of a unit on a sealed list",
                     "a drawn song's truth label or its cluster", "a label of a drawn song's unit or DI file",
                     "a screen song's truth label or its cluster", "a label of a screen song's unit or DI file")
DRAWN = sum(B.KEPT.values()) + sum(B.SPARES.values())   # 16: every drawn built song, open, spare or dropped


def label_exclusions(labels, drawn, sealed_units=(), screen=(), out_bands=B.OUT_BANDS):
    """(Pure.) The band's labels after the exclusions (amendment 7). labels: `board.label_rows`' rows ({unit, amp, cls,
    cluster: its DI file, band, ...}); drawn: the board draw.json's songs, all 16 ({unit, cluster, label: {unit, amp,
    cluster}}); sealed_units: units on a sealed list; screen: the screen's drawn songs in the same shape (optional).
    -> (kept rows, {reason: count} in EXCLUSION_REASONS' order). Refuses (SystemExit) unless all 16 drawn are given."""
    if len(drawn) != DRAWN or len({s["unit"] for s in drawn}) != DRAWN:
        raise SystemExit(f"the band's exclusions name every drawn built song: {DRAWN} distinct, not {len(drawn)}")
    sealed = set(sealed_units)

    def sets(songs):
        return ({s["label"]["cluster"] for s in songs}, {(s["label"]["unit"], s["label"]["amp"]) for s in songs},
                {s["unit"] for s in songs}, {s["cluster"] for s in songs})

    groups = ((sets(drawn), EXCLUSION_REASONS[2:4]), (sets(screen), EXCLUSION_REASONS[4:6]))
    kept, left = [], {r: 0 for r in EXCLUSION_REASONS}
    for lb in labels:
        why = None
        if lb.get("band") in out_bands:
            why = EXCLUSION_REASONS[0]
        elif lb["unit"] in sealed:
            why = EXCLUSION_REASONS[1]
        else:
            for (tcl, tlab, units, files), (truth_why, own_why) in groups:
                if lb["cluster"] in tcl or (lb["unit"], lb["amp"]) in tlab:
                    why = truth_why
                elif lb["unit"] in units or lb["cluster"] in files:
                    why = own_why
                if why:
                    break
        if why:
            left[why] += 1
        else:
            kept.append(lb)
    return kept, left


def band_counts(labels, classes=B.CLASSES, amps=B.AMPS):
    """(Pure.) Labels per (class, amp) cell: {"clean|pr12": n, ...}."""
    return {f"{c}|{a}": sum(lb["cls"] == c and lb["amp"] == a for lb in labels) for c in classes for a in amps}


def percentile(xs, q):
    """(Pure.) The q-quantile (0..1) by linear interpolation between order statistics (numpy's default)."""
    v = sorted(xs)
    if not v:
        return None
    p = (len(v) - 1) * q
    lo = math.floor(p)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (p - lo)


def _dim(spec):
    from learn import scratch_search as SS   # pinned: imported, never edited; stdlib at import

    return SS.dim_of(spec)


def band_of(settings, specs, min_labels=BAND_MIN_LABELS, min_half=BAND_MIN_HALF):
    """(Pure.) One (class, amp) cell's band. settings: the cell's labels as [{"module/key": stored}]; specs: the searched
    dims (`scratch_search.dim_spec` form); switches and categorical dims are skipped. -> {"labels": n, "rule":
    "p5-p95" | "range", "controls": {name: {"median", "half", "n"}}, "missing": [names no label holds]}."""
    rule = "p5-p95" if len(settings) >= min_labels else "range"
    out = {"labels": len(settings), "rule": rule, "controls": {}, "missing": []}
    for s in specs:
        d = _dim(s)
        if d.kind not in ("cont", "log"):
            continue
        u = [d.to_unit(float(x[d.name])) for x in settings if _finite(x.get(d.name))]
        if not u:
            out["missing"].append(d.name)
            continue
        lo, hi = (percentile(u, BAND_PCT[0]), percentile(u, BAND_PCT[1])) if rule == "p5-p95" else (min(u), max(u))
        out["controls"][d.name] = {"median": percentile(u, 0.5), "half": max((hi - lo) / 2, min_half), "n": len(u),
                                   "kind": d.kind, "lo": d.lo, "hi": d.hi}
    return out


def _unit_of(c, v):
    from learn.knob_ceiling import Dim

    return Dim("m", "k", c["kind"], c["lo"], c["hi"]).to_unit(float(v))


def penalty(settings, band):
    """(Pure.) The band's soft penalty for one preset: per banded control, the excess of |u - median| over the
    half-width, in half-widths, squared; zero inside; averaged over the banded controls the preset holds. -> float
    (0.0 with no banded control)."""
    vals = []
    for name, c in band["controls"].items():
        if not _finite(settings.get(name)):
            continue
        e = (abs(_unit_of(c, settings[name]) - c["median"]) - c["half"]) / c["half"]
        vals.append(max(e, 0.0) ** 2)
    return sum(vals) / len(vals) if vals else 0.0


def iqr(values):
    """(Pure.) The interquartile spread of the finite values, or None under 2."""
    v = [float(x) for x in values if _finite(x)]
    return percentile(v, 0.75) - percentile(v, 0.25) if len(v) >= 2 else None


def band_weight(iqrs):
    """(Pure.) The band's weight, by rule: the median over screen songs of the objective's interquartile spread across
    the seven label candidates (`iqr` per song). -> float, or None with none."""
    v = [x for x in iqrs if x is not None]
    return percentile(v, 0.5) if v else None


def between(a, b, specs, t):
    """(Pure.) A preset part-way from a to b (the screen's path points, t 1/3 and 2/3): every continuous dim in `specs`
    at t of the way in its unit space (`knob_ceiling.fmt`); every other key (switches, categorical dims, keys outside
    `specs`) the nearer end's, a's below t 0.5, else b's (a key only one end holds: that end's). a, b: {"module/key":
    stored}, on the same amp."""
    from learn import knob_ceiling as K

    if not 0.0 <= t <= 1.0:
        raise ValueError(f"t {t} outside 0..1")
    near, far = (a, b) if t < 0.5 else (b, a)
    out = {k: near.get(k, far.get(k)) for k in sorted(set(a) | set(b))}
    for s in specs:
        d = _dim(s)
        if d.kind not in ("cont", "log") or d.name not in a or d.name not in b:
            continue
        ua, ub = d.to_unit(float(a[d.name])), d.to_unit(float(b[d.name]))
        out[d.name] = K.fmt(d.from_unit(ua + t * (ub - ua)))
    return out


# --- the search (plan 3.5; amendments 4, 6, 8) --------------------------------------------------------------------------------

SEARCH_RULE = {
    "staging": "C2's, as scratch_search.run_part runs it: step 1 (the pinned step1_search and step1_choice over "
               "full_controls.c1a_space), then a copy of C1b's rooms stage and mics-and-EQ stage, the final rendered "
               "fresh, C2's peak guard; the evaluator injected; a test proves the copy equals run_part's record (step1, "
               "step2, final_fresh, fallback, answer, renders) with one carrier and the J0 judge on a stub renderer",
    "step1": 200, "rooms": 16, "mics_eq": 48,
    "value": "the objective (stem against the carriers' renders) plus the band's weight times its penalty",
    "start": "brd-model's sealed preset for the song (equal by hash before the song is searched); the raw form when "
             "c1a_start would change what sounds",
    "amp": "brd-model's (the stock-DI pick); one amp (F73)",
    "carriers": "matched-4, joined with silence in one render process, each keeping its lead-in (amendment 4: the screen "
                "renders the same joined path; the silence length is stated in phase_board_search_plan)",
    "output_gain": "held during the search (the objective is level-free); then the shipped loudness step on the "
                   "class's two stock DIs (4 renders)",
    "effects": "dry only: time effects stay off",
    "inputs": "entry_inputs and brd-model's sealed run folder for the song only; never truth/, a carrier of the board, "
              "or a board score (a test runs the path with truth_dir, song_parts and the carrier readers patched to "
              "raise)",
}
CHECKPOINTS = (50, 100)                 # step 1's incumbents kept and scored beside
EVALS = SEARCH_RULE["step1"] + SEARCH_RULE["rooms"] + SEARCH_RULE["mics_eq"]   # 264 searched evaluations a song
START_TOL = 0.005                       # `full_controls.START_TOL`: |ln(first evaluation / fresh reference)|
START_TOLS = {o: START_TOL for o in OBJECTIVES}   # amendment 4: until the screen's repeat renders say otherwise
START_TOL_RULE = ("each objective's start tolerance, for step 1's start check and step 2's within: START_TOL (0.005 in "
                  "ln) if the screen's repeat renders are bit-exact on that objective; else the larger of START_TOL "
                  "and twice the largest |ln(repeat / first)| over the screen's repeat renders of that objective, "
                  "written into phase_board_search_plan before the board run (implementer call: the factor 2)")


def start_tol_from_repeats(pairs, base=START_TOL):
    """(Pure.) START_TOL_RULE on one objective: pairs [(first value, repeat value)] from the screen's repeat renders.
    -> (tolerance, bit_exact). A non-finite or non-positive value refuses (SystemExit)."""
    worst = 0.0
    for a, b in pairs:
        if not (_pos(a) and _pos(b)):
            raise SystemExit(f"a repeat render's value is not finite and positive: {a}, {b}")
        worst = max(worst, abs(math.log(float(b) / float(a))))
    exact = all(float(a) == float(b) for a, b in pairs)
    return (base if exact else max(base, 2 * worst)), exact


def start_tol(objective, plan=None):
    """The start tolerance in force: phase_board_search_plan's `start_tols` when given, else START_TOLS."""
    tols = (plan or {}).get("start_tols") or START_TOLS
    return float(tols[objective])


def within(value, ref, tol):
    """(Pure.) `full_controls.within` with the tolerance a parameter (amendment 4: run_part's is fixed to J0's)."""
    return isinstance(value, (int, float)) and _pos(value) and _pos(ref) and abs(math.log(value / ref)) <= tol


FALLBACK = "start"
FALLBACK_REASONS = ("both start forms change what sounds", "the start check missed", "the feature process failed")
FALLBACK_RULE = ("a song that refuses (FALLBACK_REASONS) gets brd-model's sealed preset, flagged fallback 'start' in "
                 "entry.json's fallbacks; its two clips are identical, so it plays on one letter and leaves the read "
                 "(same_letter); the report counts it (amendment 6)")
STAGING_FIELDS = ("step1", "step2", "final_fresh", "fallback", "answer", "renders", "checkpoints")   # per song


def fallback_record(reason, start_sha256, reasons=FALLBACK_REASONS):
    """(Pure.) entry.json's fallbacks[tag] for a refused song: brd-model's preset, by its sha256. `reasons`: the
    entry's declared reasons (brd-search's by default; brd-rebuild passes its own, `board_rebuild.FALLBACK_REASONS`)."""
    if reason not in reasons:
        raise SystemExit(f"{reason!r} is not one of {tuple(reasons)}")
    if not B.SHA.match(str(start_sha256)):
        raise SystemExit("the start's sha256 is not 64 hex")
    return {"fallback": FALLBACK, "reason": reason, "preset_sha256": start_sha256}


MACHINE = {   # amendment 8
    "disk_guard_gb": 31.0, "disk_units": "decimal GB: pretrain_set.free_gb is bytes / 1e9",
    "free_at_review_gb": 33.2, "blocked": False,
    "pytest": "-o tmp_path_retention_count=1 -o tmp_path_retention_policy=failed (mandatory)",
    "records": {"board_run": "per-song records only: no per-evaluation audio or mel",
                "screen_and_transfer": "u8 mels may be kept (well under 1 GB)"},
    "df_reported": "at the first-2 check",
    "cores": 8, "feature_threads": 2, "feature_processes": "at most one per render shard, torch at 1 or 2 threads",
    "render_processes": 3, "separations": "never beside renders; one MPS job at a time",
    "feature_time": "measured on the screen's roughly 1,820 feature calls; the board run's time re-estimated from it "
                    "before launch",
}


# --- the screen (plan 3.6; amendment 1) ----------------------------------------------------------------------------------------

SCREEN_SONGS = {"clean": 10, "crunch": 10}
SCREEN_MIN_BUILT = 18                   # under this many songs built, the screen is void
SCREEN_LABELS = 7
SCREEN_CANDIDATES = ("truth", "cen", "model", "path-1/3", "path-2/3") + tuple(f"label-{i}" for i in
                                                                              range(1, SCREEN_LABELS + 1))
PATH_POINTS = {"path-1/3": 1 / 3, "path-2/3": 2 / 3}   # between(the model's answer, the truth, specs, t)
TRUTH_AT, MODEL_AT = SCREEN_CANDIDATES.index("truth"), SCREEN_CANDIDATES.index("model")
SCREEN_DRAW_RULE = {
    "root": "its own board root (board-screen under the data root): no board file is read or written",
    "pool": "the eligible units (the board's draw filters) whose DI file is on no drawn board song: 50 counted "
            "2026-12-01 (30 clean, 20 crunch; 42 DI files); one song a DI file, 10 clean and 10 crunch, the true "
            "presets' amps as even as the pool allows; GOAT player 2's files taken first",
    "truth": "a stored label of another DI file and another player, never a board truth label nor one of a truth "
             "label's cluster",
    "backings": "the board's 3 lender sessions",
    "not_used": "the board's 3 spares (still promotable); the 47 from-scratch parts; sealed sets",
    "shortfall": "the crunch side may not fill 10 distinct DI files: the shortfall goes to the orchestrator",
    "candidates": "per song, on the truth's amp: the truth; Cen; the model's own answer on that amp; the points a "
                  "third and two thirds of the way from the model's answer to the truth (between); seven leak-free "
                  "labels of other units, same amp and class (drawn with SCREEN_SEED)",
    "renders": "each candidate through the song's true DI (the true J0, the board's score) and through matched-4 and "
               "fixed-2 by the joined one-process path; the mix separated once by X-LANCE",
}
HOLM_ALPHA = 0.05                       # one-sided: the 90% two-sided interval's tail
D_PLACES = 12                           # d is rounded here: float noise must not lift a song-blind ranker above zero
SCORE_SMALL = 0.05                      # an interval inside +-0.05: not readable by the score (house rules)


def ranks(xs):
    """(Pure.) Average ranks, 1 = the lowest (the closest); every non-finite value counts as the worst (inf)."""
    v = [float(x) if _finite(x) else math.inf for x in xs]
    order = sorted(range(len(v)), key=lambda i: v[i])
    r = [0.0] * len(v)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and v[order[j + 1]] == v[order[i]]:
            j += 1
        for k in range(i, j + 1):
            r[order[k]] = (i + j) / 2 + 1
        i = j + 1
    return r


def pearson(x, y):
    """(Pure.) Pearson's r, or None under 3 points or with no spread."""
    if len(x) != len(y) or len(x) < 3:
        return None
    mx, my = sum(x) / len(x), sum(y) / len(y)
    sx = math.sqrt(sum((a - mx) ** 2 for a in x))
    sy = math.sqrt(sum((b - my) ** 2 for b in y))
    if sx == 0 or sy == 0:
        return None
    return sum((a - mx) * (b - my) for a, b in zip(x, y)) / (sx * sy)


def spearman(x, y):
    """(Pure.) Spearman's rho (Pearson on average ranks; non-finite values worst), or None under 3 or with no spread.
    Both an objective and J0 are distances, so a positive rho is an objective that orders like the truth."""
    if len(x) != len(y):
        raise ValueError("spearman: lengths differ")
    return pearson(ranks(x), ranks(y))


def jk_row(pairs):
    """(Pure apart from the interval helpers.) The mean of (song, value) with its 90% delete-one-song jackknife t
    interval (the board's interval, `ladder_ear.mean_interval`) and the one-sided p of the mean above zero
    (`score_ear.jackknife_t`, null 0). None values are left out. -> {"mean", "lo90", "hi90", "songs", "p_above"} or
    None."""
    from learn import ladder_ear as LE
    from learn import score_ear as SE

    pairs = [(c, float(v)) for c, v in pairs if v is not None]
    if not pairs:
        return None
    iv = LE.mean_interval(pairs)
    jt = SE.jackknife_t(pairs, null=0.0) if len(pairs) >= 2 else {"p": None}
    return {"mean": iv["mean"], "lo90": iv.get("lo"), "hi90": iv.get("hi"), "songs": iv["clusters"],
            "p_above": jt.get("p")}


def above(row):
    return bool(row) and row.get("lo90") is not None and row["lo90"] > 0


def holm(ps, alpha=HOLM_ALPHA):
    """(Pure.) Holm's step-down over the p-values (None: not rejected). -> [rejected] in the input order."""
    idx = sorted((i for i, p in enumerate(ps) if p is not None), key=lambda i: ps[i])
    out = [False] * len(ps)
    m = len(idx)
    for n, i in enumerate(idx):
        if ps[i] > alpha / (m - n):
            break
        out[i] = True
    return out


def _kept(values, drop):
    return [v for i, v in enumerate(values) if i not in drop]


def song_rhos(rec, same_class=None, same_amp=False):
    """(Pure.) One song's (rho_own, rho_wrong): rho_own = spearman(own values, J0); rho_wrong = the mean over the other
    songs of its class (rec["wrong"]'s keys, or `same_class` when given) of spearman(this song's candidates against that
    song's target, J0). Either is None when undefined.

    The amendment (`phase_board_search_amendment`, the code review's fix 1): in each wrong pair the candidates listed
    in rec["drop"][that song] (that song's truth, or a label of its truth's cluster) leave both lists before Spearman.
    With same_amp (fix 2's `d_amp`) only the wrong songs on this song's amp count (rec["amp"], rec["wrong_amp"])."""
    own = spearman(rec["own"], rec["j0"])
    keys = [k for k in (same_class if same_class is not None else rec.get("wrong") or {}) if k != rec["song"]]
    if same_amp:
        keys = [k for k in keys if (rec.get("wrong_amp") or {}).get(k) == rec.get("amp")]
    drops = rec.get("drop") or {}
    w = [spearman(_kept(rec["wrong"][k], set(drops.get(k, ()))), _kept(rec["j0"], set(drops.get(k, ()))))
         for k in keys if k in (rec.get("wrong") or {})]
    w = [x for x in w if x is not None]
    return own, (sum(w) / len(w) if w else None)


def screen_row(recs):
    """(Pure apart from the interval helpers.) One row over the songs (amendment 1): plain rho (rho_own), rho_wrong and
    d = rho_own - rho_wrong, each the mean over songs with its 90% jackknife interval; "reads_song" when both d's and
    rho's intervals lie wholly above zero; clean and crunch apart (beside). recs: the row's per-song records (see the
    module docstring)."""
    per = []
    for r in recs:
        own, wrong = song_rhos(r)
        _, wamp = song_rhos(r, same_amp=True)
        per.append({"song": r["song"], "cls": r["cls"], "rho_own": own, "rho_wrong": wrong,   # d to 12 places: a
                    "d": None if own is None or wrong is None else round(own - wrong, D_PLACES),   # blind ranker
                    "rho_wrong_amp": wamp,                                                        # reads 0
                    "d_amp": None if own is None or wamp is None else round(own - wamp, D_PLACES),
                    "dropped": sum(len(v) for v in (r.get("drop") or {}).values())})

    def rows_of(sub):
        return {k: jk_row([(p["song"], p[k]) for p in sub]) for k in ("rho_own", "rho_wrong", "d")}

    out = rows_of(per)
    out["reads_song"] = above(out["d"]) and above(out["rho_own"])
    out["by_class"] = {c: rows_of([p for p in per if p["cls"] == c]) for c in B.CLASSES}
    out["rho_wrong_amp"] = jk_row([(p["song"], p["rho_wrong_amp"]) for p in per])
    out["d_amp"] = jk_row([(p["song"], p["d_amp"]) for p in per])      # beside: same-class, same-amp wrongs only
    out["dropped"] = sum(p["dropped"] for p in per)                     # candidate values dropped from wrong pairs
    out["per_song"] = per
    out["undefined"] = sum(p["rho_own"] is None for p in per)
    return out


def screen_rows(per_row):
    """(Pure apart from the interval helpers.) Every row's `screen_row`, then Holm on d over HOLM_ROWS (the rows
    present): a Holm row reads the song when Holm rejects on its d and its rho interval lies wholly above zero. The
    primary reads the song on its own intervals. -> {row: row} with "holm" on the Holm rows."""
    rows = {k: screen_row(v) for k, v in per_row.items()}
    hr = [k for k in HOLM_ROWS if k in rows]
    rej = holm([(rows[k]["d"] or {}).get("p_above") for k in hr])
    for k, r in zip(hr, rej):
        rows[k]["holm"] = r
        rows[k]["reads_song_holm"] = bool(r) and above(rows[k]["rho_own"])
    return rows


def carrying_row(rows):
    """(Pure.) The row that would carry the board run: the primary when it reads the song; else, among the Holm rows
    that read the song after Holm, the largest mean d (ties: HOLM_ROWS' order); else None. -> (row, "primary" |
    "other" | None)."""
    if (rows.get(PRIMARY) or {}).get("reads_song"):
        return PRIMARY, "primary"
    ok = [k for k in HOLM_ROWS if (rows.get(k) or {}).get("reads_song_holm")]
    if not ok:
        return None, None
    best = max(ok, key=lambda k: (rows[k]["d"]["mean"], -HOLM_ROWS.index(k)))
    return best, "other"


def pick_gain(songs, truth_at=TRUTH_AT, model_at=MODEL_AT):
    """(Pure apart from the interval helpers.) The pick: per song the objective's best candidate among the eleven that
    are not the truth (the lowest finite value; earliest on ties), as ln(its true J0 / the model answer's), the mean
    over songs with its 90% interval; "decided_worse" when the interval lies wholly above zero and is readable (not
    inside +-0.05). Also the truth's rank by the objective (chance 6.5 of 12). songs: [{"song", "cls", "values",
    "j0"}]."""
    per = []
    for s in songs:
        cands = [i for i, v in enumerate(s["values"]) if i != truth_at and _finite(v)]
        if not cands:
            per.append({"song": s["song"], "pick": None, "gain": None, "truth_rank": None})
            continue
        i = min(cands, key=lambda k: (float(s["values"][k]), k))
        ok = _pos(s["j0"][i]) and _pos(s["j0"][model_at])
        g = math.log(float(s["j0"][i]) / float(s["j0"][model_at])) if ok else None
        per.append({"song": s["song"], "pick": SCREEN_CANDIDATES[i] if len(s["values"]) == len(SCREEN_CANDIDATES)
                    else i, "gain": g, "truth_rank": ranks(s["values"])[truth_at]})
    row = jk_row([(p["song"], p["gain"]) for p in per])
    tr = [p["truth_rank"] for p in per if p["truth_rank"] is not None]
    return {"gain": row, "decided_worse": decided_worse(row), "per_song": per,
            "truth_rank_mean": sum(tr) / len(tr) if tr else None, "truth_rank_chance": (len(SCREEN_CANDIDATES) + 1) / 2}


def decided_worse(row):
    """(Pure.) By the score: the interval wholly above zero and not inside +-0.05 (house rules: else not readable)."""
    return above(row) and row["hi90"] > SCORE_SMALL


def screen_void(n_built, controls):
    """(Pure.) Why the screen is void, or None: under SCREEN_MIN_BUILT songs built, or a truth control over 1% of Cen's
    distance (or missing). controls: {tag: share}."""
    if n_built < SCREEN_MIN_BUILT:
        return f"{n_built} songs built, under {SCREEN_MIN_BUILT}"
    bad = sorted(t for t, v in controls.items() if not _finite(v) or float(v) > B.CONTROL_SHARE)
    if bad:
        return f"{len(bad)} truth controls over {B.CONTROL_SHARE:.0%} of Cen's distance (or not finite)"
    if len(controls) < n_built:
        return f"{n_built - len(controls)} built songs have no truth control"
    return None


BRDS_SCREEN_TABLE_V1 = (   # as declared in phase_board_search

    {"code": "BRDS-screen-void", "match": {"void": True},
     "when": "a control fails: a truth re-rendered through its true DI scores over 1% of Cen's distance, or under 18 "
             "songs build",
     "then": "fix and rerun the screen; nothing is read", "proceeds": False},
    {"code": "BRDS-screen-inverted", "match": {"void": False, "inverted": True},
     "when": "the primary row's plain rho interval lies wholly below zero",
     "then": "stop; audit the code. Nothing proceeds", "proceeds": False},
    {"code": "BRDS-screen-conflict", "match": {"void": False, "inverted": False, "carrier": ("primary", "other"),
                                               "conflict": True},
     "when": "the row that would carry the board run reads the song, but its pick reads decided worse than the model's "
             "answer by the score",
     "then": "stop, to the orchestrator: the ranking is carried by outliers", "proceeds": False},
    {"code": "BRDS-screen-pass", "match": {"void": False, "inverted": False, "carrier": "primary", "conflict": False},
     "when": "the primary row (ts-embed, matched-4, the X-LANCE stem) reads the song: the 90% interval of mean d "
             "(rho_own less rho_wrong) and that of plain rho both lie wholly above zero",
     "then": "the transfer check with that configuration (BRDS_TRANSFER_TABLE); on BRDS-transfer-go the board run",
     "proceeds": True},
    {"code": "BRDS-screen-other", "match": {"void": False, "inverted": False, "carrier": "other", "conflict": False},
     "when": "the primary row does not read the song, and a beside row does after Holm's correction on d over the five "
             "beside rows (its plain rho interval also wholly above zero)",
     "then": "the transfer check with the best such row (the largest mean d), flagged as chosen on the screen; on "
             "BRDS-transfer-go the board run", "proceeds": True},
    {"code": "BRDS-screen-chance", "match": {"void": False, "inverted": False, "carrier": None},
     "when": "no row reads the song",
     "then": ("no board run. Every row's plain rho and d with their intervals are reported: 'not shown to read the song "
              "at this size'. Option 2 is next and reads its learned measure on these stored renders at zero renders; "
              "if a clean-guitar row reads the song where the stem does not, the stem is named as the limit instead"),
     "proceeds": False},
)
# The amended table (phase_board_search_amendment; the orchestrator's binding call on the code review's fix 2): the
# state gains "amp", True when the row that would carry the board run reads the song but its d_amp (same-class,
# same-amp wrong stems only) has a mean at or below zero, or none: the amp may carry d. Then BRDS-screen-amp: no transfer
# check, no board run; the review's option 2 is next. Every other cell is V1's with "amp": False where a row carries.
AMP_CELL = {"code": "BRDS-screen-amp",
            "match": {"void": False, "inverted": False, "carrier": ("primary", "other"), "amp": True},
            "when": "the row that would carry the board run reads the song, but its d_amp (rho_own less the mean rho "
                    "over same-class, same-amp wrong stems only) has a mean at or below zero (or none): the amp may "
                    "carry d",
            "then": "stop: no transfer check and no board run; the review's option 2 is next", "proceeds": False}


def _amended(cell):
    m = cell["match"]
    if m.get("carrier") in ("primary", "other", ("primary", "other")) and m.get("void") is False:
        return {**cell, "match": {**m, "amp": False}}
    return cell


BRDS_SCREEN_TABLE = tuple(_amended(c) for c in BRDS_SCREEN_TABLE_V1[:2]) + (AMP_CELL,) + \
    tuple(_amended(c) for c in BRDS_SCREEN_TABLE_V1[2:])
CARRIERS_STATE = ("primary", "other", None)


def screen_states_v1():
    """Every (void, inverted, carrier, conflict) state of the declared table: 24."""
    return [{"void": v, "inverted": i, "carrier": c, "conflict": f} for v in (True, False) for i in (True, False)
            for c in CARRIERS_STATE for f in (True, False)]


def screen_states():
    """Every (void, inverted, carrier, conflict, amp) state of the amended table: 48."""
    return [{**st, "amp": a} for st in screen_states_v1() for a in (True, False)]


def guard(table, states, bests=None):
    """(Pure.) A table's guard: every state hits exactly one cell, every cell is reached, codes unique, and (with
    `bests`) every cell's current best one of them. -> [why]."""
    out = []
    codes = [c["code"] for c in table]
    if len(set(codes)) != len(codes):
        out.append("a code twice")
    hit = set()
    for s in states:
        got = B.cells_of(s, table)
        if len(got) != 1:
            out.append(f"{s} hits {got or 'no cell'}")
        hit.update(got)
    out += [f"{c} is never reached" for c in codes if c not in hit]
    if bests is not None:
        out += [f"{c['code']}: the current best is {c.get('best')!r}" for c in table if c.get("best") not in bests]
    return out


def screen_table_problems(table=BRDS_SCREEN_TABLE):
    return guard(table, screen_states())


def amp_carries(row):
    """(Pure.) The amended table's "amp": a row's d_amp mean at or below zero, or no d_amp at all."""
    d = (row or {}).get("d_amp")
    return not d or d.get("mean") is None or d["mean"] <= 0


def screen_state(rows, picks, n_built, controls):
    """(Pure.) The screen's state from its rows (`screen_rows`), the picks ({row: `pick_gain`}), the songs built and the
    truth controls; "amp" on the carrying row (`amp_carries`), False with none."""
    void = screen_void(n_built, controls) is not None
    p = (rows.get(PRIMARY) or {}).get("rho_own")
    inverted = bool(p) and p.get("hi90") is not None and p["hi90"] < 0
    row, carrier = carrying_row(rows)
    conflict = bool(carrier) and bool((picks.get(row) or {}).get("decided_worse"))
    return {"void": void, "inverted": inverted, "carrier": carrier, "conflict": conflict,
            "amp": bool(carrier) and amp_carries(rows.get(row))}


def table_code(state, table):
    return B.table_code(state, table)


def screen_read(per_row, picks_by_row, n_built, controls):
    """(Pure apart from the interval helpers.) The screen's read: every row, the Holm rows, the picks, the state and its
    one BRDS-screen code, the row carrying the board run, and the first line (amendment 10: "home ground carries the
    screen" when ts-embed reads the song and ts-embed-oof does not). picks_by_row: {row: [song records for
    `pick_gain`]}."""
    rows = screen_rows(per_row)
    picks = {k: pick_gain(v) for k, v in picks_by_row.items()}
    state = screen_state(rows, picks, n_built, controls)
    code = table_code(state, BRDS_SCREEN_TABLE)
    cell = next(c for c in BRDS_SCREEN_TABLE if c["code"] == code)
    row, _ = carrying_row(rows)
    emb, oof = (rows.get(PRIMARY) or {}).get("reads_song"), (rows.get(OOF_ROW) or {}).get("reads_song")
    first = ("home ground carries the screen: ts-embed reads the song and ts-embed-oof does not" if emb and
             OOF_ROW in rows and not oof else None)
    return {"code": code, "then": cell["then"], "proceeds": cell["proceeds"], "state": state,
            "void_why": screen_void(n_built, controls), "carrying_row": row if cell["proceeds"] else None,
            "flagged_chosen_on_screen": code == "BRDS-screen-other", "rows": rows, "picks": picks,
            "first_line": first, "oof_note": OOF_NOTE}


# --- the screen's power, stated before the run (numpy) --------------------------------------------------------------------------
#
# A song's candidates (12) have a true closeness y ~ N(0, 1). The objective of song s's candidates against stem t is
# lam_gen * y + u + e_t + [t == s] * lam_song * y, with u ~ N(0, 1) a song-blind part shared by every stem and e_t ~ N(0, 1)
# each stem's own noise. lam_gen is a population preference (it orders s's candidates against any stem); lam_song is
# what reads the song. Songs split evenly into two classes; rho_wrong uses the other songs of the class. Power: the
# share of draws whose plain rho interval (and, for "reads", d's too) lies wholly above zero.

SCREEN_POWER_DRAWS = 4000
SCREEN_POWER_CELLS = ((0.0, 0.0), (0.5, 0.0), (0.0, 0.1), (0.0, 0.2), (0.0, 0.3), (0.5, 0.1), (0.5, 0.2),
                      (0.5, 0.3))
SCREEN_POWER_N = (18, 20)
# (lam_gen, lam_song, songs) -> (P[rho interval above 0], P[reads the song]); recomputed by a test
SCREEN_POWER_FIGURES = {
    (0.0, 0.0, 18): (0.05, 0.017), (0.0, 0.0, 20): (0.057, 0.021),
    (0.0, 0.1, 18): (0.21, 0.143), (0.0, 0.1, 20): (0.226, 0.161),
    (0.0, 0.2, 18): (0.511, 0.458), (0.0, 0.2, 20): (0.565, 0.511),
    (0.0, 0.3, 18): (0.811, 0.794), (0.0, 0.3, 20): (0.849, 0.838),
    (0.5, 0.0, 18): (0.993, 0.056), (0.5, 0.0, 20): (0.997, 0.059),
    (0.5, 0.1, 18): (1.0, 0.283), (0.5, 0.1, 20): (1.0, 0.295),
    (0.5, 0.2, 18): (1.0, 0.635), (0.5, 0.2, 20): (1.0, 0.699),
    (0.5, 0.3, 18): (1.0, 0.902), (0.5, 0.3, 20): (1.0, 0.93),
}
SCREEN_POWER_TOL = 0.0005


def screen_edge(n, k=len(SCREEN_CANDIDATES)):
    """The mean rho at the interval's lower edge under the null: t90(n - 1) * (1 / sqrt(k - 1)) / sqrt(n)."""
    from learn import pretrain_set as PS

    return PS.t90(n - 1) / math.sqrt(k - 1) / math.sqrt(n)


def latent_rho(lam_gen, lam_song):
    """The latent Pearson correlation of the objective with the truth: against the own stem, and against a wrong one."""
    s = lam_gen + lam_song
    return s / math.sqrt(s * s + 2), lam_gen / math.sqrt(lam_gen * lam_gen + 2)


def _sp_rows(x, y):
    """Spearman over the last axis (continuous draws: no ties). x, y: (..., k)."""
    import numpy as np

    k = x.shape[-1]
    rx = x.argsort(-1).argsort(-1).astype(np.float64)
    ry = y.argsort(-1).argsort(-1).astype(np.float64)
    return 1 - 6 * ((rx - ry) ** 2).sum(-1) / (k * (k * k - 1))


def screen_power(n, lam_gen, lam_song, draws=SCREEN_POWER_DRAWS, seed=SIM_SEED, k=len(SCREEN_CANDIDATES),
                 chunk=500, split=None):
    """(numpy.) -> (P[the plain rho interval wholly above zero], P[reads the song: rho's and d's both]) by the model
    above, `draws` draws of n songs (classes n // 2 and n - n // 2, or `split` = (first class's songs, second's))."""
    import numpy as np

    from learn import pretrain_set as PS

    rng = np.random.default_rng(seed)
    a = split[0] if split else n // 2
    if split and sum(split) != n:
        raise ValueError(f"split {split} is not {n} songs")
    classes = [list(range(a)), list(range(a, n))]
    t = PS.t90(n - 1)
    hit_r = hit_d = 0
    done = 0
    while done < draws:
        m = min(chunk, draws - done)
        y = rng.standard_normal((m, n, k))
        u = rng.standard_normal((m, n, k))
        e = rng.standard_normal((m, n, n, k))            # e[:, s, t]: song s's candidates against stem t
        base = lam_gen * y + u
        x = base[:, :, None, :] + e
        idx = np.arange(n)
        x[:, idx, idx, :] += lam_song * y
        rho = _sp_rows(x, np.broadcast_to(y[:, :, None, :], x.shape))   # (m, s, t)
        own = rho[:, idx, idx]
        wrong = np.zeros((m, n))
        for cl in classes:
            for s in cl:
                others = [q for q in cl if q != s]
                wrong[:, s] = rho[:, s, others].mean(-1)
        d = own - wrong

        def lo(v):
            return v.mean(1) - t * v.std(1, ddof=1) / math.sqrt(n)

        ar = lo(own) > 0
        hit_r += int(ar.sum())
        hit_d += int((ar & (lo(d) > 0)).sum())
        done += m
    return hit_r / draws, hit_d / draws


def screen_power_table(draws=SCREEN_POWER_DRAWS, seed=SIM_SEED):
    return {(g, s, n): tuple(round(p, 3) for p in screen_power(n, g, s, draws, seed))
            for n in SCREEN_POWER_N for g, s in SCREEN_POWER_CELLS}


# --- the transfer check (amendment 2) -------------------------------------------------------------------------------------------

TRANSFER = {
    "when": "only after BRDS-screen-pass or -other, on the 20 screen songs, never on a board song",
    "start": "the product's model path as the board run uses it: the answers, then the stock-DI pick (product_path's "
             "render and pick, 6 renders a song)",
    "search": "step 1 only, through the new module, from that start, the configuration that would carry the board run "
              "(the objective, the carriers, the band with its frozen weight)",
    "budget": 100, "checkpoints": [50, 100],
    "score": "the start and both incumbents through the true DI by the board's score path (judge_truth, root the "
             "screen root), J0 on half B, whose notes the stem's half A never showed",
    "renders": "about 20 x 410 + 120 + 60: about 8,400 (about 1.3 hours at 6,407 an hour); the feature time measured "
               "on the screen",
    "deciding": "the 90% jackknife interval of ln(J0 of the 100-evaluation incumbent / J0 of the start) over songs",
    "beside": ["the 50-evaluation incumbent", "clean and crunch apart",
               "row (c)'s r: the per-song Pearson correlation between the fall in search value (start less incumbent) "
               "and the fall in J0 (ln start over incumbent)"],
    "ledger": "the records' sha256 into phase_board_search_transfer before the read; the code into "
              "phase_board_search_transfer_outcome after the audit",
}
BRDS_TRANSFER_TABLE = (
    {"code": "BRDS-transfer-fooled", "match": {"fooled": True},
     "when": "the 90% jackknife interval of ln(J0 of the 100-evaluation incumbent / J0 of the start), half B, lies "
             "wholly above zero",
     "then": "no board run; the objective is dropped with its effect size; option 2 is next and reuses these records",
     "proceeds": False},
    {"code": "BRDS-transfer-go", "match": {"fooled": False},
     "when": "any other result",
     "then": "the board run goes ahead, reported with the effect size, both checkpoints, clean and crunch apart, and "
             "row (c)'s r", "proceeds": True},
)


def transfer_states():
    return [{"fooled": True}, {"fooled": False}]


def transfer_table_problems(table=BRDS_TRANSFER_TABLE):
    return guard(table, transfer_states())


def transfer_read(per_song):
    """(Pure apart from the interval helpers.) The transfer check's read. per_song: [{"song", "cls", "j0_start",
    "j0_cp50", "j0_cp100" (J0 on half B), "value_start", "value_cp50", "value_cp100" (the search value)}]. -> {"code",
    "then", "proceeds", "rows": {"cp100" (deciding), "cp50", "clean", "crunch"}, "r_value_j0"}."""
    def lr(p, cp):
        ok = _pos(p.get(f"j0_{cp}")) and _pos(p.get("j0_start"))
        return math.log(float(p[f"j0_{cp}"]) / float(p["j0_start"])) if ok else None

    rows = {cp: jk_row([(p["song"], lr(p, cp)) for p in per_song]) for cp in ("cp100", "cp50")}
    for c in B.CLASSES:
        rows[c] = jk_row([(p["song"], lr(p, "cp100")) for p in per_song if p["cls"] == c])
    fv, fj = [], []
    for p in per_song:
        if _finite(p.get("value_start")) and _finite(p.get("value_cp100")) and lr(p, "cp100") is not None:
            fv.append(float(p["value_start"]) - float(p["value_cp100"]))
            fj.append(-lr(p, "cp100"))
    state = {"fooled": above(rows["cp100"])}
    code = table_code(state, BRDS_TRANSFER_TABLE)
    cell = next(c for c in BRDS_TRANSFER_TABLE if c["code"] == code)
    return {"code": code, "then": cell["then"], "proceeds": cell["proceeds"], "state": state, "rows": rows,
            "r_value_j0": pearson(fv, fj), "r_songs": len(fv)}


# --- the board read (plan 3.7; amendments 5 and 10) ----------------------------------------------------------------------------

HOLD_HALF = "B"                         # the half the search never matched
HOLD_MEAN = 0.10                        # decided worse at the size where the score has matched the ear
HOLD_RULE = ("by the score, before the page: on the 12 open built songs, ln(J0 of brd-search / J0 of brd-model) on half "
             "B; if its 90% jackknife interval lies wholly above zero and its mean is +0.10 or beyond, the page is not "
             "built by default (BRDS-held unless the user asks to hear it). The score never promotes an entry; here it "
             "only spares a sitting")
HOME_GROUND_NOTE = ("brd-search starts from brd-model's preset, ts-embed is the model's own feature, the band's labels "
                    "are the population the built truths were drawn from, and the screen's songs share the board's "
                    "players and lender backings: a built-song win says the search adds to the model at home. It says "
                    "nothing yet about real records")
READ_RULE = {
    "page": "brds-1: the 12 open built songs as first hearings and 2 repeats (one clean, one crunch), 2 letters, blind; "
            "the board's declared read unchanged; brd-search over brd-model; no real card (the real row reads 'no real "
            "songs')",
    "deciding_row": "all (on this page, the built songs)",
    "real": "real songs are searched and sealed, but get no card on this read; BRDS-above records 'real-path check to "
            "be planned'",
    "beside": ["clean and crunch", "by lender session", "the repeats", "the device",
               "the score on the built songs (ln J0 brd-search over brd-model, halves apart; half A is the half the "
               "search matched)", "how far each preset moved from its start and its share outside the band",
               "the amp against the truth's (built songs split by 'picked amp is the truth's')",
               "the 50- and 100-evaluation incumbents by the score", "the fallback songs (same letter, out of the read)"],
    "power": "on 12 songs a true 0.80 share reads heard above about 0.79 to 0.85 of the time, 0.75 about 0.65 to 0.69",
}


def hold_rule(first, second, tags, half=HOLD_HALF):
    """(Pure apart from the interval helpers.) The hold check: first, second: the two entries' score.json "songs"
    ({tag: {"j0_by_half": {"A", "B"}}}), brd-search first; tags: the page's built songs. -> {"hold", "row", "half",
    "songs", "missing"}."""
    pairs, missing = [], []
    for t in tags:
        a = ((first.get(t) or {}).get("j0_by_half") or {}).get(half)
        b = ((second.get(t) or {}).get("j0_by_half") or {}).get(half)
        if not (_pos(a) and _pos(b)):
            missing.append(t)
            continue
        pairs.append((t, math.log(float(a) / float(b))))
    row = jk_row(pairs)
    hold = above(row) and row["mean"] >= HOLD_MEAN
    return {"hold": hold, "row": row, "half": half, "songs": len(pairs), "missing": missing, "rule": HOLD_RULE}


def held_state(hold, user_yes=False):
    """(Pure.) The `held` key: the score holds the page and the user has not asked to hear it."""
    return bool((hold or {}).get("hold")) and not user_yes


def brds_states():
    """Every reachable state of BRDS_TABLE: {"held": True}, and the 24 (read, reading, real) states with held False."""
    return [{"held": True}] + [{"held": False, **s} for s in B.model_states()]


def brds_table_problems(table=BRDS_TABLE):
    """(Pure.) BRDS_TABLE's guard over the 25 states, the current bests brd-search and brd-model."""
    return guard(table, brds_states(), SEARCH_BESTS)


def void_code_of(table):
    """(Pure.) A table's code for a page under 85% answered: the cell whose match holds read False."""
    return next((c["code"] for c in table if isinstance(c["match"], dict) and c["match"].get("read") is False), "void")


def _unheld(match):
    if isinstance(match, (list, tuple)):
        return tuple(_unheld(m) for m in match)
    return {k: v for k, v in match.items() if k != "held"}


def home_ground_note(oof=None, embed=None):
    """(Pure.) The home-ground note printed with every BRDS cell (amendment 10): the note, and the screen's ts-embed and
    ts-embed-oof rows (plain rho and d) when given."""
    def brief(r):
        return None if r is None else {k: r.get(k) for k in ("rho_own", "d", "reads_song")}

    return {"says": HOME_GROUND_NOTE, "ts_embed": brief(embed), "ts_embed_oof": brief(oof), "oof_note": OOF_NOTE}


def held_outcome(table, pair, cards, n_first, held=False, hold=None, sim_draws=B.POWER_DRAWS):
    """(Pure apart from the interval helpers and the power simulation.) A held read's coded outcome on any table with
    the `held` key (BRDS_TABLE, BRDR_TABLE): held True gives the held cell, no cards read (the hold record beside).
    Else `board.entry_outcome` on the table's read cells (their `held` key dropped), the state given `held` False and
    re-coded on the full table (the two must agree). `brds_outcome` is this on BRDS_TABLE plus its home-ground note."""
    if held:
        state = {"held": True}
        code = table_code(state, table)
        cell = next(c for c in table if c["code"] == code)
        return {"code": code, "then": cell["then"], "best": cell["best"], "state": state, "hold": hold}
    view = tuple({**c, "match": _unheld(c["match"])} for c in table if c["match"] != {"held": True})
    out = B.entry_outcome(cards, n_first, *pair, view, sim_draws=sim_draws)
    out["state"] = {"held": False, **out["state"]}
    code = table_code(out["state"], table)
    if code != out["code"]:
        raise SystemExit(f"the table codes {out['state']} {code}, the read view {out['code']}")
    out["hold"] = hold
    return out


def brds_outcome(cards, n_first, held=False, hold=None, oof=None, embed=None, sim_draws=B.POWER_DRAWS):
    """(Pure apart from the interval helpers and the power simulation.) brds-1's coded outcome: `held_outcome` on
    BRDS_TABLE (held True: BRDS-held, no cards read). Every cell carries the home-ground note."""
    out = held_outcome(BRDS_TABLE, SEARCH_PAIR, cards, n_first, held, hold, sim_draws)
    out["home_ground"] = home_ground_note(oof, embed)
    return out


# --- the declaration -------------------------------------------------------------------------------------------------------

COUNTS = {
    "screen": {"songs": 20, "classes": SCREEN_SONGS, "renders": 1860,
               "renders_split": {"truth_builds": 40, "true_di": 260, "matched_4": 1040, "fixed_2": 520},
               "separations": 20, "rate": "about 18 minutes at the measured 6,407 renders an hour"},
    "transfer": {"songs": 20, "renders": 8400, "rate": "about 1.3 hours at 6,407 an hour"},
    "board_run": {"songs": 20, "built_open": 12, "built_spare": 3, "real": 5, "renders_per_song": 1076,
                  "renders": 21500, "rate": "about 3.4 hours at the measured rate; the feature time measured on the "
                                            "screen first"},
    "board_clips": 30, "page": {"cards": 14, "first_hearings": 12, "repeats": B.REPEATS},
    "total_renders": {"on_go": 31790, "on_screen_stop": 1860},
    "training_downloads_agent_credits": 0,
}


def _cells(table, keys=("match", "when", "then")):
    return {c["code"]: {k: c[k] for k in keys + tuple(x for x in ("best", "proceeds") if x in c)} for c in table}


def search_declaration():
    """`phase_board_search`'s code-built part (the ledger holds it; a test holds them equal)."""
    d = {"keys": {"this": KEY_SEARCH, "declared_for_later": list(SEARCH_KEYS[1:]), "read_from": B.BOARD_REF},
         "names": {"entry": SEARCH, "read": READ_SEARCH, "pair": list(SEARCH_PAIR), "bests": list(SEARCH_BESTS),
                   "letters": SEARCH_LETTERS, "objectives": list(OBJECTIVES), "oof": TS_EMBED_OOF,
                   "carrier_sets": CARRIER_SETS, "targets": [STEM, GUITAR], "blind": BLIND,
                   "folders": {"search": f"<board root>/{SEARCH_DIR}", "screen": f"<data root>/{SCREEN_DIR}"}},
         "seeds": {"screen": SCREEN_SEED, "carriers": CARRIER_SEED, "power": SIM_SEED},
         "objectives": OBJECTIVE_RULES, "invariance": INVARIANCE, "oof_models": list(OOF_MODELS),
         "carriers": {**POOL_RULE, "descriptors": list(CARRIER_DESCRIPTORS), "pool_min": POOL_MIN},
         "band": {**BAND_RULE, "pct": list(BAND_PCT), "min_labels": BAND_MIN_LABELS, "min_half": BAND_MIN_HALF,
                  "exclusion_reasons": list(EXCLUSION_REASONS), "drawn": DRAWN},
         "search": {**SEARCH_RULE, "evals": EVALS, "checkpoints": list(CHECKPOINTS), "start_tols": START_TOLS,
                    "start_tol_rule": START_TOL_RULE, "fallback": FALLBACK, "fallback_reasons": list(FALLBACK_REASONS),
                    "fallback_rule": FALLBACK_RULE, "staging_fields": list(STAGING_FIELDS)},
         "screen": {"draw": SCREEN_DRAW_RULE, "songs": SCREEN_SONGS, "min_built": SCREEN_MIN_BUILT,
                    "candidates": list(SCREEN_CANDIDATES), "path_points": PATH_POINTS,
                    "statistic": "per song Spearman over the 12 candidates between the objective and the true J0 "
                                 "(rho_own); rho_wrong the mean over the other screen songs of its class of Spearman("
                                 "this song's candidates against that song's stem, this song's J0); d = rho_own - "
                                 "rho_wrong; per row the mean over songs with its 90% delete-one-song jackknife t "
                                 "interval; a row reads the song when both d's and rho's intervals lie wholly above "
                                 "zero (amendment 1)",
                    "rows": {"primary": PRIMARY, "holm": list(HOLM_ROWS), "oof": OOF_ROW, "blind": BLIND_ROW,
                             "guitar": list(GUITAR_ROWS)},
                    "holm": {"on": "d", "alpha_one_sided": HOLM_ALPHA, "rows": len(HOLM_ROWS)},
                    "pick": "the objective's best candidate among the eleven that are not the truth, as ln(its true J0 "
                            "/ the model answer's), the same interval; decided worse when wholly above zero and not "
                            "inside +-0.05",
                    "other_choice": "the Holm row reading the song with the largest mean d (ties: the Holm rows' "
                                    "order)",
                    "beside": ["the truth's rank by the objective (chance 6.5 of 12)", "the three path points alone",
                               "the ranking with the band's penalty added", "ts-embed-oof with d (amendment 10)",
                               "the song-blind ranker (band-prior) with its rho (amendment 1)",
                               "the same objective against the true guitar", "1 to 4 carriers", "clean and crunch",
                               "halves A and B", "by lender session and by player (2 and 3 clusters: printed, too few "
                               "to decide)", "the start-direction concordance"],
                    "oof_first_line": "if ts-embed reads the song and ts-embed-oof does not, the screen hand-back says "
                                      "so in its first line: home ground carries the screen",
                    "table": {"order": [c["code"] for c in BRDS_SCREEN_TABLE_V1],
                              "cells": _cells(BRDS_SCREEN_TABLE_V1),
                              "guard": "screen_table_problems over the 24 (void, inverted, carrier, conflict) states: "
                                       "each hits exactly one cell, every cell reached, codes unique; tested to fail on "
                                       "a removed cell or a doubled code"},
                    "power": {"model": "objective of song s's candidates against stem t = lam_gen * y + u + e_t + "
                                       "[t = s] * lam_song * y; y, u, e_t standard normal over 12 candidates; classes "
                                       "split evenly; the plain t interval (one value a song)",
                              "draws": SCREEN_POWER_DRAWS, "seed": SIM_SEED,
                              "edge_20": round(screen_edge(20), 3),
                              "figures": [{"lam_gen": g, "lam_song": s, "songs": n,
                                           "latent_own": round(latent_rho(g, s)[0], 3),
                                           "latent_wrong": round(latent_rho(g, s)[1], 3),
                                           "rho_above": v[0], "reads_song": v[1]}
                                          for (g, s, n), v in sorted(SCREEN_POWER_FIGURES.items())]},
                    "does_not_show": "that a search guided by the objective transfers: the transfer check asks that"},
         "transfer": {**TRANSFER, "table": {"order": [c["code"] for c in BRDS_TRANSFER_TABLE],
                                            "cells": _cells(BRDS_TRANSFER_TABLE),
                                            "guard": "transfer_table_problems over the 2 states"}},
         "read": {**READ_RULE, "hold": {"half": HOLD_HALF, "mean": HOLD_MEAN, "rule": HOLD_RULE},
                  "home_ground": HOME_GROUND_NOTE,
                  "table": {"order": [c["code"] for c in BRDS_TABLE], "cells": _cells(BRDS_TABLE),
                            "bests": list(SEARCH_BESTS),
                            "guard": "brds_table_problems over 25 states ({held: True}, and the 24 (page read?, the all "
                                     "row's reading, the real row's reading or 'no real songs') states with held "
                                     "False): each hits exactly one cell, every cell reached, codes unique, every "
                                     "current best brd-search or brd-model; tested to fail on a removed cell or a "
                                     "doubled code"}},
         "machine": MACHINE, "counts": COUNTS, "schemas": SCHEMAS}
    return json.loads(json.dumps(d))


# --- the amendment (phase_board_search_amendment, 2026-12-01; after the code review, before any screen render) -----------------

KEY_AMEND = KEY_SEARCH + "_amendment"
SCREEN_SPLIT = {"clean": 12, "crunch": 8}            # the orchestrator's call: crunch holds at most 8 songs
SCREEN_POWER_FIGURES_12_8 = {                         # screen_power(20, g, s, split=(12, 8)), 4,000 draws, SIM_SEED
    (0.0, 0.0): (0.057, 0.021), (0.5, 0.0): (0.997, 0.059), (0.0, 0.1): (0.226, 0.161), (0.0, 0.2): (0.565, 0.509),
    (0.0, 0.3): (0.849, 0.838), (0.5, 0.1): (1.0, 0.3), (0.5, 0.2): (1.0, 0.698), (0.5, 0.3): (1.0, 0.931)}
AMEND_COUNTS = {
    "screen": {"render_calls": 1560, "carrier_segments_10s": 3640, "plugin_renders_build": 120, "separations": 20,
               "basis": "20 songs x 13 candidates (the 12 and a repeat of the model's answer) x (true DI, matched-4 "
                        "joined, fixed-2 joined), each fresh and primed (2 calls); segments count each carrier's 10 s; "
                        "the declared 1,860 counted neither priming nor the repeat"},
    "transfer": {"carrier_segments_10s": 8600, "render_calls": 2180,
                 "basis": "20 songs x (the start's fresh reference, one priming, 100 evaluations through matched-4, 3 "
                          "true-DI scores) plus the model path's render (12 calls a song)"},
    "board_run": {"renders": 23000, "basis": "the code review's count (the declared 21,500)"}}
AMEND_RULE = {
    "fix_1": ("rho_wrong: in each (song, other song) wrong pair, the song's candidates that are the other song's truth "
              "label or a label of its truth's cluster leave both lists before Spearman (board_screen.wrong_drops, "
              "song_rhos' drop); the count dropped is printed and in read.json. Why: with the per-song candidate scope a "
              "song's label candidates may be another screen song's truth, which an objective that recognises a truth "
              "ranks first against that song's stem, lowering rho_wrong and lifting d"),
    "fix_2": ("d_amp, beside every row: rho_own less the mean rho over same-class, same-amp wrong stems only. The "
              "orchestrator's binding call (before any read): when the row that would carry the board run reads the "
              "song but its d_amp's mean is at or below zero (or none), the screen codes BRDS-screen-amp: no transfer "
              "check, no board run; the review's option 2 is next. The state gains the key amp; 48 states"),
    "fix_3": ("privacy: the reproduction test reads its stored runs from BRDS_REPRO_DIRS, never a song path in the repo; "
              "the earlier pushed path is not rewritten (the user is told)"),
}
AMEND_CALLS = {
    "screen_draw": {"need": SCREEN_SPLIT, "candidate_scope": "song",
                    "why": "crunch holds at most 8 songs with one a DI file and no true preset twice (a maximum "
                           "matching on 2026-12-01's inventory); the screen-wide candidate exclusion left crunch pr12 3 "
                           "candidates of 7; per song, a song's candidates exclude the board's 16, its own unit, DI file, "
                           "truth and truth's cluster",
                    "command": "board_screen draw --need clean=12,crunch=8 --candidate-scope song"},
    "crunch_carriers": "both classes draw carriers from the clean- and crunch-tagged library sections together "
                       "(board_carriers.CLASS_TAGS_CALL)",
    "out_bands_by_path": "Silent Waves and Drowning are out by band or by DI path (the panel keeps the titles in the "
                         "path, not the band field): board_screen.out_band, board_carriers.names_out_band",
    "by": "the orchestrator, technical calls, 2026-12-01",
}


def amendment_declaration():
    """`phase_board_search_amendment`'s code-built part (the ledger holds it; a test holds them equal)."""
    d = {"key": KEY_AMEND, "amends": KEY_SEARCH, "rule": AMEND_RULE, "calls": AMEND_CALLS,
         "screen_table": {"order": [c["code"] for c in BRDS_SCREEN_TABLE], "cells": _cells(BRDS_SCREEN_TABLE),
                          "guard": "screen_table_problems over the 48 (void, inverted, carrier, conflict, amp) states: "
                                   "each hits exactly one cell, every cell reached, codes unique",
                          "declared_v1": [c["code"] for c in BRDS_SCREEN_TABLE_V1]},
         "counts": AMEND_COUNTS,
         "power_12_8": [{"lam_gen": g, "lam_song": sg, "songs": 20, "split": [12, 8], "rho_above": v[0],
                         "reads_song": v[1], "declared_10_10": list(SCREEN_POWER_FIGURES[(g, sg, 20)])}
                        for (g, sg), v in sorted(SCREEN_POWER_FIGURES_12_8.items())]}
    return json.loads(json.dumps(d))


# --- the command line (zero renders) ------------------------------------------------------------------------------------------

def cmd_table(_args):
    for name, table, probs in (("BRDS_SCREEN_TABLE", BRDS_SCREEN_TABLE, screen_table_problems()),
                               ("BRDS_TRANSFER_TABLE", BRDS_TRANSFER_TABLE, transfer_table_problems()),
                               ("BRDS_TABLE", BRDS_TABLE, brds_table_problems())):
        print(f"{name}: {[c['code'] for c in table]}; guard: {probs or 'passes'}")


def cmd_power(args):
    for (g, s, n), v in sorted(screen_power_table(args.draws).items()):
        print(f"lam_gen {g} lam_song {s} songs {n}: latent own {latent_rho(g, s)[0]:.3f} wrong "
              f"{latent_rho(g, s)[1]:.3f}; rho above {v[0]:.3f}, reads the song {v[1]:.3f}")
    print(f"the null edge at 20 songs: {screen_edge(20):.3f}")


def cmd_declare(_args):
    print(json.dumps(search_declaration(), indent=1))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_search", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("table").set_defaults(fn=cmd_table)
    p = sub.add_parser("power")
    p.add_argument("--draws", type=int, default=SCREEN_POWER_DRAWS)
    p.set_defaults(fn=cmd_power)
    sub.add_parser("declare").set_defaults(fn=cmd_declare)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
