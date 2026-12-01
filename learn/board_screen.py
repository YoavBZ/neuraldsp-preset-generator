"""brd-search's screen and transfer check (U3 and U6 of the brd-search plan; their interfaces in `learn/board_search.py`'s
docstring; ledger `board` `phase_board_search`). Zero board files are read or written but the board's draw.json (read
only, under its seal, for the exclusions); the screen lives under its own root `board_search.screen_root(data)`
(<data>/board-screen/), in the board's layout (draw.json, songs/<tag>/, truth/<tag>/, controls/<tag>.json) plus
screen/ and transfer/.

The screen (`BRDS_SCREEN_TABLE`; zero ears):

    $MAIN -m learn.board_screen draw --data-dir ~/ndsp-presets             # 20 new built songs, written once
    $MAIN -m learn.board_screen ladder-check --data-dir ~/ndsp-presets     # zero renders: every unit's stored mix rebuilt
      ... then U2's `board_carriers pool` and `band` (which read this draw), `tone_stats fit-weights`, and the commit of
      phase_board_search_screen_draw: {draw_sha256, pool_sha256, band_sha256, weights_sha256} (`DRAW_FIELDS`)
    $MAIN -u -m learn.board_screen build --shard k/3 --data-dir ...        # per song 2 renders (the truth) + 4 (its control)
    $MAIN -u -m learn.board_screen separate --data-dir ...                 # 20 separations (MSST_PY, MPS), never beside
                                                                           # renders
    $MAIN -u -m learn.board_screen answers --data-dir ...                  # the model's answers (TORCH_PY; zero renders)
    $MAIN -m learn.board_screen carriers --data-dir ...                    # matched-4 (U2) and fixed-2 (zero renders)
    $MAIN -u -m learn.board_screen render --shard k/3 --data-dir ...       # per song 13 candidates x 3 paths, the features
    $MAIN -m learn.board_screen features --data-dir ...                    # ts-embed-oof's features (zero renders)
    $MAIN -m learn.board_screen records --data-dir ...                     # records.json's sha256 -> _screen_records
    $MAIN -m learn.board_screen read --data-dir ...                        # zero renders: every row, the code

The transfer check (`BRDS_TRANSFER_TABLE`, amendment 2; only after `phase_board_search_screen_outcome` holds
BRDS-screen-pass or -other on origin/board; the 20 screen songs, never a board song):

    $MAIN -m learn.board_screen transfer-start --data-dir ...              # the model path's render and stock-DI pick
    $MAIN -u -m learn.board_screen transfer --shard k/3 --data-dir ...     # step 1 at budget 100, then the J0 scores
    $MAIN -m learn.board_screen transfer-records --data-dir ...            # its sha256 -> phase_board_search_transfer
    $MAIN -m learn.board_screen transfer-read --data-dir ...               # zero renders: the BRDS-transfer code

**The draw** (`screen_draw`, `SCREEN_DRAW_RULE`): the board's draw filters (`board.draw_pool` on `board.inventory`), less
every unit on a DI file of any of the board's 16 drawn songs; one song a DI file, 10 clean and 10 crunch; the rarer
player's units first in the order (GOAT player 2's), then a seeded order (`SCREEN_SEED`); no lender section twice; each
true preset a stored label of the song's class from another DI file and player (`board.label_fits`), kept by
`board_search.label_exclusions` against the board's 16 (no board truth label, none of a truth's cluster, none of a board
song's unit or DI file, no sealed unit, no out-band), no label twice, none of another screen song's unit or DI file,
the amps as even as the pool allows (each pick the class's least-used amp first). Then per song the seven label
candidates: `label_exclusions` with the screen's songs too (the orchestrator's call), the truth's amp and class, drawn
with SCREEN_SEED in tag order. A class that cannot fill refuses with its shortfall (to the orchestrator).

**The candidates** (`SCREEN_CANDIDATES`, then a repeat): the truth; Cen; the model's own answer on the truth's amp
(answers.json); the points a third and two thirds of the way from it to the truth (`board_search.between` over the
continuous dims of `full_controls.c1a_space` and C1b's rooms on the truth: `path_specs`); the seven labels; then
`REPEAT` (the model's answer again: the repeat renders that set the start tolerances, `start_tol_from_repeats`).

**The renders** (`render`): each candidate fresh and primed through the song's true DI (`board.render_preset`, J0 by
`board.judge_truth` on both halves; the deciding true closeness is half B's, the board's own score) and through
matched-4 and fixed-2 by the joined one-process path (`tone_stats.render_joined`, amendment 4, the search's path). Per
carrier segment its model-level half-A mel (uint8), LUFS, peak and sha256 are stored, and its ts-embed features from
the feature process (one a render shard, 2 torch threads). The targets: the stem (X-LANCE's, from the model path's
window) and the true guitar (the truth render levelled into the song, `board_build.mix_candidate`), both at the mix's
gain (`tone_stats.stem_mel`).

**The read** (`read`, zero renders; refuses before `phase_board_search_screen_records` holds records.json's sha256 on
origin/board, and refuses a second read): every row of `SCREEN_ROWS` through `board_search.screen_read`, its one
BRDS-screen code; beside, never deciding: 1 to 3 carriers, J0 on half A, the primary with the band's penalty added, the
path points alone and the start direction, by lender session and by player; the band's weight (`band_weight` on the
carrying row's objective over the seven labels), the start tolerances, ts-both's scales: the configuration the
transfer check and the board run take.

**The transfer check** (`transfer`): per screen song the start is the product's model path with its stock-DI pick
(model/preset.json, `transfer-start`); step 1 only (`scratch_search.step1_search`, pinned) at `TRANSFER["budget"]`
from `full_controls.c1a_start` of it (its raw form when that changes what sounds), the value the screen's carrying
configuration (`tone_stats.Evaluator`: the objective, the carriers, the band with its frozen weight) on one persistent
renderer as run_part's step 1 (primed with the start), the start check against a fresh joined render of the start (a
miss inside the objective's declared start tolerance retries once with the in-search value: amendment 4's tolerance,
since the pinned start check is fixed at 0.005); the 50- and 100-evaluation incumbents (`step1_choice`); the start and
both incumbents through the true DI (`board.render_preset`, `judge_truth`), J0 on half B. `transfer-read` codes it
(`transfer_read`). A song that refuses is reported with its reason and leaves the read (never dropped silently).

Pure parts are tested in tests/test_board_screen.py; no numpy at import.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pathlib
import random
import subprocess
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_search as S  # noqa: E402  (stdlib at import)

TOOLS = pathlib.Path("~/ndsp-presets/tools").expanduser()
MSST_PY = pathlib.Path(os.environ.get("NDSP_MSST_PY", TOOLS / "msst-venv/bin/python"))
TORCH_PY = pathlib.Path(os.environ.get("NDSP_TORCH_PY", TOOLS / "demucs-venv/bin/python"))

SCREEN_SUB, TRANSFER_SUB = "screen", "transfer"
DRAW_FIELDS = ("draw_sha256", "pool_sha256", "band_sha256", "weights_sha256")   # phase_board_search_screen_draw
REPEAT = "repeat"                       # the model's answer rendered again: the repeat renders
REPEAT_OF = "model"
CANDIDATES = S.SCREEN_CANDIDATES + (REPEAT,)
N_CAND = len(S.SCREEN_CANDIDATES)       # 12: the read's candidates; index 12 is the repeat
SLOTS = {S.MATCHED: (0, 1, 2, 3), S.FIXED: (4, 5)}   # carrier slots in the stored arrays: matched-4 nearest first
N_SLOTS = 6
TARGETS = (S.STEM, S.GUITAR)
J0_HALF = B.HELD_HALF                   # "B": the deciding true closeness (the board's own score)
BESIDE_HALF = "A"
LABELS = S.SCREEN_LABELS
DRAW_TRIES = 2000
RENDER_SCHEMA = "board-screen-song-1"
TRANSFER_SONG_SCHEMA = "board-search-transfer-song-1"


# --- paths ----------------------------------------------------------------------------------------------------------------------

def root_of(data=None):
    return S.screen_root(data)


def work_dir(tag, root):
    return pathlib.Path(root) / SCREEN_SUB / tag


def model_dir(tag, root):
    return work_dir(tag, root) / "model"


def carriers_path(tag, root):
    return work_dir(tag, root) / "carriers.json"


def record_path(tag, root):
    return work_dir(tag, root) / "record.json"            # written last: the render's resume marker


def arrays_path(tag, root):
    return work_dir(tag, root) / "arrays.npz"


def oof_path(tag, root):
    return work_dir(tag, root) / "oof.npz"


def records_path(root):
    return pathlib.Path(root) / SCREEN_SUB / "records.json"


def read_path(root):
    return pathlib.Path(root) / SCREEN_SUB / "read.json"


def transfer_dir(tag, root):
    return pathlib.Path(root) / TRANSFER_SUB / tag


def transfer_record(tag, root):
    return transfer_dir(tag, root) / "record.json"


def transfer_records_path(root):
    return pathlib.Path(root) / TRANSFER_SUB / "records.json"


def transfer_read_path(root):
    return pathlib.Path(root) / TRANSFER_SUB / "read.json"


def save_once(p, obj):
    p = pathlib.Path(p)
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, default=float) + "\n")


def save(p, obj):
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, default=float) + "\n")


# --- the draw (pure) --------------------------------------------------------------------------------------------------------------

class ScreenShort(SystemExit):
    """The pool can't fill the screen's draw: the shortfall, for the orchestrator. The draw never relaxes a filter."""


def _lab_key(lb):
    return (lb["unit"], lb["amp"])


def out_band(x):
    """(Pure.) Silent Waves or Drowning by path: the panel stores these titles in the DI file's path, not in the band
    field `board.OUT_BANDS` is compared with (so `board.unit_out`, `label_rows` and `label_exclusions` miss them)."""
    parts = str(x.get("cluster") or "").split("/") + str(x.get("unit") or "").split("@")[0].split("/")
    return x.get("band") in B.OUT_BANDS or any(o in parts for o in B.OUT_BANDS)


def trusted_labels(labels):
    """(Pure.) The labels less Silent Waves and Drowning by path (`out_band`). -> (kept, dropped)."""
    kept = [lb for lb in labels if not out_band(lb)]
    return kept, len(labels) - len(kept)


def screen_pool(units, board_songs):
    """(Pure.) `board.draw_pool`'s eligible units less every unit on a DI file of the board's drawn songs (all 16) and
    every unit of Silent Waves or Drowning by path (`out_band`). -> (pool, {reason: count})."""
    files = {s["cluster"] for s in board_songs}
    pool = [u for u in units if u["cluster"] not in files]
    left = {"on a drawn board song's DI file": len(units) - len(pool)}
    n = len(pool)
    pool = [u for u in pool if not out_band(u)]
    left["Silent Waves or Drowning (by path)"] = n - len(pool)
    return pool, left


def truth_labels(labels, board_songs, sealed_units=()):
    """(Pure.) The labels a screen truth may be: `label_exclusions` against the board's 16. -> (kept, counts)."""
    return S.label_exclusions(labels, board_songs, sealed_units)


def _order(rng, pool):
    """The rarer group first (GOAT player 2's units), then a seeded order within each group."""
    count = {}
    for u in pool:
        count[u["group"]] = count.get(u["group"], 0) + 1
    order = list(pool)
    rng.shuffle(order)
    return sorted(order, key=lambda u: count[u["group"]])


def _cand_room(kept, cls):
    """{amp: leak-free labels of the class} before the screen's own exclusions (a ceiling on a song's candidates)."""
    return {a: sum(lb["cls"] == cls and lb["amp"] == a for lb in kept) for a in B.AMPS}


def _screen_attempt(rng, pool, keep, need, room=None):
    """One seeded attempt. Each pick takes the class's least-used amp first among the amps whose leak-free labels can
    still give LABELS candidates (`room`; an amp without that room only when no other fits): the amps as even as the
    pool allows."""
    order = _order(rng, pool)
    songs, files, sections, labs = [], set(), set(), set()
    for c in rng.sample(B.CLASSES, len(B.CLASSES)):
        amps = {a: 0 for a in B.AMPS}
        for _ in range(need[c]):
            pick = None
            for u in order:
                if u["cls"] != c or u["cluster"] in files or u["lender"]["section"] in sections:
                    continue
                fit = [lb for lb in u["fit"] if _lab_key(lb) in keep and _lab_key(lb) not in labs]
                if not fit:
                    continue
                rng.shuffle(fit)
                fit.sort(key=lambda lb: (room is not None and room[c][lb["amp"]] <= LABELS, amps[lb["amp"]]))
                pick = (u, fit[0])
                break
            if pick is None:
                return None
            u, lb = pick
            files.add(u["cluster"])
            sections.add(u["lender"]["section"])
            labs.add(_lab_key(lb))
            amps[lb["amp"]] += 1
            ld = u["lender"]
            songs.append({
                "tag": B.tag(u["unit"], S.SCREEN_SEED), "role": "screen", "unit": u["unit"], "set": u["set"], "cls": c,
                "cluster": u["cluster"], "group": u["group"], "who": u["who"], "amp": lb["amp"],
                "label": {k: lb[k] for k in ("unit", "amp", "source", "key", "sha", "cluster", "who")},
                "lender": {k: ld.get(k) for k in ("example", "section", "session", "band")},
                "seen_by": {"models": list(u["models"]), "lender_session": ld["session"],
                            "label_source": f"{lb['source']} label {lb['key']}", "carrier_recipe": B.CARRIER_TRUE}})
    return songs


def max_fill(pool, keep, cls):
    """(Pure.) The most songs one class can hold with one song a DI file and no true preset twice, before the lender
    sections and the amps: a maximum matching of DI files to their units' fitting labels (augmenting paths)."""
    files = {}
    for u in pool:
        if u["cls"] == cls:
            files.setdefault(u["cluster"], set()).update(_lab_key(lb) for lb in u["fit"] if _lab_key(lb) in keep)
    match = {}

    def aug(f, seen):
        for lab in sorted(files[f]):
            if lab in seen:
                continue
            seen.add(lab)
            if lab not in match or aug(match[lab], seen):
                match[lab] = f
                return True
        return False
    return sum(aug(f, set()) for f in sorted(files))


def screen_shortfall(pool, keep, need):
    lines = []
    for c in B.CLASSES:
        mine = [u for u in pool if u["cls"] == c]
        lines.append(f"{c}: {len(mine)} units for {need[c]} songs on {len({u['cluster'] for u in mine})} DI files, "
                     f"{len({u['lender']['section'] for u in mine})} lender sections; fitting labels "
                     f"{len({_lab_key(lb) for u in mine for lb in u['fit'] if _lab_key(lb) in keep})}; at most "
                     f"{max_fill(pool, keep, c)} songs with one a DI file and no true preset twice")
    return "; ".join(lines)


CANDIDATE_SCOPES = ("screen", "song")   # the label candidates' exclusions: every screen song's (the default, the
#                                         orchestrator's call), or only the song's own (its unit, DI file, truth, cluster)


def label_candidates(songs, labels, board_songs, sealed_units=(), seed=S.SCREEN_SEED, k=LABELS, scope="screen"):
    """(Pure.) Per screen song (tag order) its k label candidates: `label_exclusions` with the board's 16 and the
    screen's songs (scope "screen"; scope "song": that song alone), the truth's amp and class, drawn with `seed`.
    -> ({tag: [label]}, {tag: available}, exclusion counts). Refuses (ScreenShort) a song with fewer than k."""
    if scope not in CANDIDATE_SCOPES:
        raise SystemExit(f"candidate scope {scope!r}: one of {CANDIDATE_SCOPES}")
    kept, counts = S.label_exclusions(labels, board_songs, sealed_units, screen=songs)
    rng = random.Random(seed)
    out, avail = {}, {}
    for s in sorted(songs, key=lambda x: x["tag"]):
        if scope == "song":
            kept, _ = S.label_exclusions(labels, board_songs, sealed_units, screen=[s])
        pool = sorted((lb for lb in kept if lb["cls"] == s["cls"] and lb["amp"] == s["amp"]), key=_lab_key)
        avail[s["tag"]] = len(pool)
        if len(pool) < k:
            raise ScreenShort(f"{s['tag']} ({s['cls']}, {s['amp']}): {len(pool)} leak-free labels, under {k}")
        out[s["tag"]] = [{f: lb[f] for f in ("unit", "amp", "source", "key", "sha", "cluster", "who")}
                         for lb in rng.sample(pool, k)]
    return out, avail, counts


def screen_overlap(songs, board_songs):
    """(Pure.) What the screen shares with the board's drawn songs (every count must be zero): DI files, units, true
    presets that are a board truth label or of a truth label's cluster, label candidates likewise."""
    bf, bu = {s["cluster"] for s in board_songs}, {s["unit"] for s in board_songs}
    tl, tc = {_lab_key(s["label"]) for s in board_songs}, {s["label"]["cluster"] for s in board_songs}
    cands = [lb for s in songs for lb in s.get("label_candidates") or ()]
    return {"di_files": sum(s["cluster"] in bf for s in songs), "units": sum(s["unit"] in bu for s in songs),
            "truth_is_a_board_truth": sum(_lab_key(s["label"]) in tl for s in songs),
            "truth_of_a_board_truth_cluster": sum(s["label"]["cluster"] in tc for s in songs),
            "candidate_is_a_board_truth": sum(_lab_key(lb) in tl for lb in cands),
            "candidate_of_a_board_truth_cluster": sum(lb["cluster"] in tc for lb in cands)}


def screen_draw(units, board_songs, labels, sealed_units=(), seed=S.SCREEN_SEED, need=None, tries=DRAW_TRIES,
                scope="screen"):
    """(Pure.) The screen's draw body (`SCREEN_DRAW_RULE`). units: `board.draw_pool`'s eligible units (with "lender" and
    "fit"); board_songs: the board's draw.json songs (all 16); labels: `board.label_rows`' rows; need: songs per class
    (default the declared `SCREEN_SONGS`); scope: the label candidates' (`label_candidates`). Refuses (ScreenShort)."""
    need = dict(need or S.SCREEN_SONGS)
    if len(board_songs) != S.DRAWN:
        raise SystemExit(f"the screen's exclusions name every drawn board song: {S.DRAWN}, not {len(board_songs)}")
    pool, left = screen_pool(units, board_songs)
    labels, n_out = trusted_labels(labels)
    kept, tcounts = truth_labels(labels, board_songs, sealed_units)
    tcounts = {"a label of Silent Waves or Drowning (by path)": n_out, **tcounts}
    keep = {_lab_key(lb) for lb in kept}
    for c in B.CLASSES:
        if max_fill(pool, keep, c) < need[c]:
            raise ScreenShort(f"the screen's draw is short: {screen_shortfall(pool, keep, need)}")
    room = {c: _cand_room(kept, c) for c in B.CLASSES}
    rng = random.Random(seed)
    short = None
    for t in range(1, tries + 1):
        songs = _screen_attempt(rng, pool, keep, need, room)
        if songs is None:
            continue
        try:
            cands, avail, ccounts = label_candidates(songs, labels, board_songs, sealed_units, seed, scope=scope)
        except ScreenShort as e:                       # a song's amp left too few candidates: another attempt
            short = str(e)
            continue
        for s in songs:
            s["label_candidates"] = cands[s["tag"]]
        spread = {"amps": {}, "groups": {}, "lender_sessions": {}, "classes": {}}
        for s in songs:
            for k, v in (("amps", f"{s['cls']}|{s['amp']}"), ("groups", s["group"]),
                         ("lender_sessions", s["lender"]["session"]), ("classes", s["cls"])):
                spread[k][v] = spread[k].get(v, 0) + 1
        return {"schema": S.SCHEMAS["screen_draw"], "seed": seed, "attempts": t, "rule": S.SCREEN_DRAW_RULE,
                "need": need, "candidate_scope": scope,
                "departures": {k: v for k, v in (("need", need), ("candidate_scope", scope))
                               if v != {"need": S.SCREEN_SONGS, "candidate_scope": "screen"}[k]},
                "pool": {"eligible": len(units), "screen_pool": len(pool),
                         "by_class": {c: sum(u["cls"] == c for u in pool) for c in B.CLASSES},
                         "di_files": {c: len({u["cluster"] for u in pool if u["cls"] == c}) for c in B.CLASSES}},
                "left_out": left, "truth_label_exclusions": tcounts, "candidate_label_exclusions": ccounts,
                "candidates_available": avail, "songs": sorted(songs, key=lambda s: (s["cls"], s["tag"])),
                "spread": {k: dict(sorted(v.items())) for k, v in spread.items()},
                "board_overlap": screen_overlap(songs, board_songs)}
    raise ScreenShort(f"the screen's draw is short: no draw in {tries} attempts; {screen_shortfall(pool, keep, need)}"
                      f"{'; last candidate shortfall: ' + short if short else ''}")


def draw_refusal(draw, board_songs):
    """(Pure.) Why a screen draw breaks its rule, or None."""
    songs = draw["songs"]
    need = draw.get("need") or S.SCREEN_SONGS
    for c in B.CLASSES:
        if sum(s["cls"] == c for s in songs) != need[c]:
            return f"{c}: not {need[c]} songs"
    if sum(need.values()) < S.SCREEN_MIN_BUILT:
        return f"{sum(need.values())} songs drawn, under the screen's {S.SCREEN_MIN_BUILT}"
    for field, what in (("cluster", "DI file"), ("tag", "tag")):
        v = [s[field] for s in songs]
        if len(set(v)) != len(v):
            return f"a {what} twice"
    if len({s["lender"]["section"] for s in songs}) != len(songs):
        return "a lender section twice"
    if len({_lab_key(s["label"]) for s in songs}) != len(songs):
        return "a true preset twice"
    files, units = {s["cluster"] for s in songs}, {s["unit"] for s in songs}
    for s in songs:
        lb = s["label"]
        if lb["cluster"] == s["cluster"] or lb["who"] == s["who"] or lb["unit"] == s["unit"] or lb["amp"] != s["amp"]:
            return f"{s['tag']}: its true preset is from its own DI file or player, or on another amp"
        if out_band(lb) or out_band(s) or any(out_band(x) for x in s.get("label_candidates") or ()):
            return f"{s['tag']}: Silent Waves or Drowning"
        cs = s.get("label_candidates") or []
        if len(cs) != LABELS or len({_lab_key(x) for x in cs}) != LABELS:
            return f"{s['tag']}: not {LABELS} distinct label candidates"
        own = (files, units) if draw.get("candidate_scope", "screen") == "screen" else ({s["cluster"]}, {s["unit"]})
        if any(x["amp"] != s["amp"] or x["cluster"] in own[0] or x["unit"] in own[1] or
               x["cluster"] == lb["cluster"] for x in cs):
            return f"{s['tag']}: a label candidate off the truth's amp, of a screen song's DI file or of its truth's file"
    bad = {k: v for k, v in screen_overlap(songs, board_songs).items() if v}
    return f"the screen shares with the board: {bad}" if bad else None


# --- the candidates ------------------------------------------------------------------------------------------------------------

def path_specs(amp, settings):
    """The continuous dims the path points move: `full_controls.c1a_space` and C1b's rooms on `settings` (dim_spec form)."""
    from learn import full_controls as F
    from learn import full_controls_c1b as C
    from learn import local_objective as LO
    from learn import scratch_search as SS

    t = LO.tdict(settings)
    seen, out = set(), []
    for d in list(F.c1a_space(amp, t)) + list(C.rooms_dims(t)):
        if d.kind in ("cont", "log") and d.name not in seen:
            seen.add(d.name)
            out.append(SS.dim_spec(d))
    return out


def candidate_docs(truth, cen, model, labels, specs):
    """(Pure apart from `between`.) The 13 candidates in CANDIDATES' order as board presets {"select", "settings"}:
    truth, Cen, the model's answer, the two path points, the seven labels, the repeat (the model's answer again).
    Every candidate on the truth's amp (one select)."""
    sel = int(truth["select"])
    if int(model["select"]) != sel or int(cen["select"]) != sel or any(int(lb["select"]) != sel for lb in labels):
        raise SystemExit("a screen candidate is on another amp than the truth")
    if len(labels) != LABELS:
        raise SystemExit(f"{len(labels)} label candidates, not {LABELS}")
    docs = [truth, cen, model]
    docs += [{"select": sel, "settings": S.between(model["settings"], truth["settings"], specs, t)}
             for t in S.PATH_POINTS.values()]
    docs += list(labels) + [model]
    return [B.preset_doc(sel, d["settings"]) for d in docs]


# --- the read (pure on stored numbers) ---------------------------------------------------------------------------------------------

def _norm(v):
    s = math.sqrt(sum(x * x for x in v))
    return [x / s for x in v] if s else None


def cos_dist(a, b):
    """1 - cosine (`product_path.cosine_distance`), from pre-normalised vectors (None: a missing render)."""
    if a is None or b is None:
        return math.inf
    return 1.0 - sum(x * y for x, y in zip(a, b))


def embed_values(cands, target, slots):
    """ts-embed for each candidate: the cosine to the target averaged over `slots`. cands: [per candidate [per slot
    normalised features or None]]; target: normalised features."""
    out = []
    for c in cands:
        ds = [cos_dist(c[j], target) for j in slots]
        out.append(sum(ds) / len(ds) if all(math.isfinite(d) for d in ds) else math.inf)
    return out


def hand_values(cands, target, slots, weights):
    """ts-hand for each candidate (`tone_stats.ts_hand`). cands: [per candidate [per slot hand vector or None]]."""
    from learn import tone_stats as T

    return [T.ts_hand(target, [c[j] for j in slots], weights) for c in cands]


def both_values(embed, hand, scales):
    from learn import tone_stats as T

    return [T.ts_both(e, h, scales) for e, h in zip(embed, hand)]


def song_values(song, other, objective, carriers, target, weights, scales, slots=None):
    """One song's candidate values against `other`'s target (other is song itself for the own row).
    song: {"embed": [13][6] normalised, "hand": [13][6], "oof": [13][6] normalised (fold k(song)) or None};
    other: {"target": {target: {"embed": normalised, "hand": vector}}, "oof_target": {fold: {target: normalised}}};
    song["fold"] picks other's oof target. -> 13 values (the repeat last)."""
    sl = slots if slots is not None else SLOTS[carriers]
    tg = other["target"][target]
    if objective == S.TS_EMBED:
        return embed_values(song["embed"], tg["embed"], sl)
    if objective == S.TS_EMBED_OOF:
        if song.get("oof") is None or song.get("fold") is None:
            return None
        t = ((other.get("oof_target") or {}).get(str(song["fold"])) or {}).get(target)
        return embed_values(song["oof"], t, sl) if t is not None else None
    if objective == S.TS_HAND:
        return hand_values(song["hand"], tg["hand"], sl, weights)
    if objective == S.TS_BOTH:
        sc = scales[carriers] if carriers in scales else scales
        return both_values(embed_values(song["embed"], tg["embed"], sl), hand_values(song["hand"], tg["hand"], sl,
                                                                                    weights), sc)
    raise SystemExit(f"unknown objective {objective!r}")


def parse_row(row):
    o, c, t = row.split("|")
    return o, c, t


def wrong_drops(s, q):
    """(Pure.) The amendment's fix 1: song s's candidates (of the 12) that are song q's truth label or a label of q's
    truth's cluster, dropped from the (s, q) wrong pair. s["cand_ids"]: per candidate {"unit", "amp", "cluster"} or
    None (Cen, the model's answer, the path points); q["truth_id"]: the same of q's truth."""
    t = q.get("truth_id")
    if not t:
        return []
    return [i for i, c in enumerate((s.get("cand_ids") or [])[:N_CAND])
            if c and ((c["unit"], c["amp"]) == (t["unit"], t["amp"]) or c["cluster"] == t["cluster"])]


def _pair_fields(s, songs):
    others = [q for q in songs if q["tag"] != s["tag"] and q["cls"] == s["cls"]]
    drop = {q["tag"]: wrong_drops(s, q) for q in others}
    return {"amp": s.get("amp"), "wrong_amp": {q["tag"]: q.get("amp") for q in others},
            "drop": {k: v for k, v in drop.items() if v}}


def row_records(songs, row, weights, scales, half=J0_HALF, slots=None, extra=None):
    """(Pure.) One row's per-song records for `screen_row` and its picks: own values and the wrong values against every
    other song of the class, the 12 candidates' true J0 on `half`. extra: {tag: [13 values]} added to every value
    (the band's penalty times its weight, beside). -> (recs, picks)."""
    o, c, t = parse_row(row)
    recs, picks = [], []
    for s in songs:
        own = song_values(s, s, o, c, t, weights, scales, slots)
        if own is None:
            continue
        add = (extra or {}).get(s["tag"])
        if add:
            own = [v + a for v, a in zip(own, add)]
        wrong = {}
        for q in songs:
            if q["tag"] == s["tag"] or q["cls"] != s["cls"]:
                continue
            w = song_values(s, q, o, c, t, weights, scales, slots)
            if w is not None:
                wrong[q["tag"]] = [v + a for v, a in zip(w, add)][:N_CAND] if add else w[:N_CAND]
        j0 = s["j0"][half][:N_CAND]
        recs.append({"song": s["tag"], "cls": s["cls"], "own": own[:N_CAND], "wrong": wrong, "j0": j0,
                     **_pair_fields(s, songs)})
        picks.append({"song": s["tag"], "cls": s["cls"], "values": own[:N_CAND], "j0": j0})
    return recs, picks


def blind_records(songs, half=J0_HALF):
    """(Pure.) The song-blind ranker (amendment 1): each candidate's band penalty, own and wrong alike."""
    recs, picks = [], []
    for s in songs:
        p = s["penalty"][:N_CAND]
        wrong = {q["tag"]: p for q in songs if q["tag"] != s["tag"] and q["cls"] == s["cls"]}
        recs.append({"song": s["tag"], "cls": s["cls"], "own": p, "wrong": wrong, "j0": s["j0"][half][:N_CAND],
                     **_pair_fields(s, songs)})
        picks.append({"song": s["tag"], "cls": s["cls"], "values": p, "j0": s["j0"][half][:N_CAND]})
    return recs, picks


def scales_of(songs, weights):
    """ts-both's scales per carrier set: `tone_stats.both_scales` on the own-stem values of ts-embed and ts-hand."""
    from learn import tone_stats as T

    out = {}
    for c in S.CARRIER_SETS:
        vals = {S.TS_EMBED: [], S.TS_HAND: []}
        for s in songs:
            vals[S.TS_EMBED].append([v for v in song_values(s, s, S.TS_EMBED, c, S.STEM, weights, None)[:N_CAND]
                                     if math.isfinite(v)])
            vals[S.TS_HAND].append([v for v in song_values(s, s, S.TS_HAND, c, S.STEM, weights, None)[:N_CAND]
                                    if math.isfinite(v)])
        out[c] = T.both_scales(vals)
    return out


LABEL_AT = tuple(range(S.SCREEN_CANDIDATES.index("label-1"), N_CAND))
PATH_AT = tuple(S.SCREEN_CANDIDATES.index(k) for k in ("model", "path-1/3", "path-2/3", "truth"))


def sub_records(recs, idx):
    """(Pure.) Records cut to the candidates at `idx` (the path points alone)."""
    pos = {i: n for n, i in enumerate(idx)}
    return [{**r, "own": [r["own"][i] for i in idx], "j0": [r["j0"][i] for i in idx],
             "wrong": {k: [v[i] for i in idx] for k, v in r["wrong"].items()},
             "drop": {k: [pos[i] for i in v if i in pos] for k, v in (r.get("drop") or {}).items()}} for r in recs]


def start_direction(recs):
    """(Pure.) The share of songs whose objective puts the first path point below the model's answer (the direction the
    search must move), and the share whose true J0 does."""
    m, p = S.SCREEN_CANDIDATES.index("model"), S.SCREEN_CANDIDATES.index("path-1/3")
    obj = [r["own"][p] < r["own"][m] for r in recs if math.isfinite(r["own"][p]) and math.isfinite(r["own"][m])]
    tru = [r["j0"][p] < r["j0"][m] for r in recs]
    return {"objective_share": sum(obj) / len(obj) if obj else None, "j0_share": sum(tru) / len(tru) if tru else None,
            "songs": len(obj)}


def by_group(row, groups):
    """(Pure.) A row's per-song d and rho_own averaged per group ({tag: group}): printed, too few to decide."""
    out = {}
    for p in row["per_song"]:
        g = groups.get(p["song"])
        if g is None:
            continue
        out.setdefault(g, {"songs": 0, "d": [], "rho_own": []})
        out[g]["songs"] += 1
        for k in ("d", "rho_own"):
            if p[k] is not None:
                out[g][k].append(p[k])
    return {g: {"songs": v["songs"], "mean_d": sum(v["d"]) / len(v["d"]) if v["d"] else None,
                "mean_rho_own": sum(v["rho_own"]) / len(v["rho_own"]) if v["rho_own"] else None}
            for g, v in sorted(out.items())}


def repeat_pairs(songs, objective, carriers, weights, scales):
    """(Pure.) The start tolerance's pairs for one objective: per song (the model's answer's value, its repeat's)."""
    m = CANDIDATES.index(REPEAT_OF)
    out = []
    for s in songs:
        v = song_values(s, s, objective, carriers, S.STEM, weights, scales)
        if v is not None and math.isfinite(v[m]) and math.isfinite(v[-1]):
            out.append((v[m], v[-1]))
    return out


def screen_compute(songs, weights, controls, n_built, bands_ok=True):
    """(Pure apart from the interval helpers.) The whole read from the songs' stored numbers: `board_search.screen_read`
    on every row, then the beside rows, the band's weight, the start tolerances, ts-both's scales and the configuration
    a pass hands on. songs: per song {"tag", "cls", "amp", "session", "player", "fold", "embed", "hand", "oof",
    "target", "oof_target", "j0": {"A", "B"}, "penalty": [13] or None, "settings": [13]}."""
    scales = scales_of(songs, weights)
    per_row, picks = {}, {}
    rows = list(S.DECIDING_ROWS) + [S.OOF_ROW] + list(S.GUITAR_ROWS)
    for r in rows:
        per_row[r], picks[r] = row_records(songs, r, weights, scales)
    have_band = bands_ok and all(s.get("penalty") is not None for s in songs)
    if have_band:
        per_row[S.BLIND_ROW], picks[S.BLIND_ROW] = blind_records(songs)
    read = S.screen_read(per_row, picks, n_built, controls)
    carry = read["carrying_row"] or S.PRIMARY
    o, c, _ = parse_row(carry)
    # the band's weight: the carrying row's objective's spread over the seven labels (median over songs)
    iq = []
    for s in songs:
        v = song_values(s, s, o, c, S.STEM, weights, scales)
        iq.append(S.iqr([v[i] for i in LABEL_AT]) if v is not None else None)
    weight = S.band_weight(iq)
    tols = {}
    for obj in S.OBJECTIVES:
        pairs = repeat_pairs(songs, obj, c, weights, scales)
        tol, exact = S.start_tol_from_repeats(pairs) if pairs else (S.START_TOL, None)
        tols[obj] = {"tol": tol, "bit_exact": exact, "pairs": len(pairs)}
    beside = {"carriers_k": {}, "j0_half_A": {}, "path_points": {}, "start_direction": {}}
    for k in (1, 2, 3):
        for obj in S.OBJECTIVES:
            rid = S.row_id(obj)
            recs, _ = row_records(songs, rid, weights, scales, slots=SLOTS[S.MATCHED][:k])
            beside["carriers_k"][f"{obj}|{k}"] = S.screen_row(recs)
    for r in S.DECIDING_ROWS:
        recs, _ = row_records(songs, r, weights, scales, half=BESIDE_HALF)
        beside["j0_half_A"][r] = S.screen_row(recs)
        own = per_row[r]
        beside["path_points"][r] = S.screen_row(sub_records(own, PATH_AT))
        beside["start_direction"][r] = start_direction(own)
    if have_band and weight is not None:
        extra = {s["tag"]: [weight * p for p in s["penalty"]] for s in songs}
        recs, pk = row_records(songs, carry, weights, scales, extra=extra)
        beside["with_band_penalty"] = {"row": carry, "weight": weight, "screen_row": S.screen_row(recs),
                                       "pick": S.pick_gain(pk)}
    beside["d_amp"] = {r: read["rows"][r].get("d_amp") for r in S.DECIDING_ROWS if r in read["rows"]}
    beside["amp_lines"] = [f"{r}: d reads the song but d_amp's mean is at or below zero: the amp may carry d"
                           for r in S.DECIDING_ROWS if (read["rows"].get(r) or {}).get("reads_song") and
                           S.amp_carries(read["rows"][r])]
    beside["dropped_from_wrong_pairs"] = read["rows"][S.PRIMARY]["dropped"] if S.PRIMARY in read["rows"] else None
    prim = read["rows"].get(S.PRIMARY)
    if prim:
        beside["by_lender_session"] = by_group(prim, {s["tag"]: s["session"] for s in songs})
        beside["by_player"] = by_group(prim, {s["tag"]: s["player"] for s in songs})
    config = {"row": read["carrying_row"], "objective": o if read["carrying_row"] else None,
              "carriers": c if read["carrying_row"] else None, "band_weight": weight, "start_tols": tols,
              "scales": scales[c] if read["carrying_row"] else None, "weights_rule": "tone_stats.HAND_RULE"}
    # phase_board_search_screen_outcome's fields as U4 reads them (`board_search_run.SCREEN_FIELDS`, `config_of`); the
    # orchestrator adds read_sha256 after the audit
    outcome = {"code": read["code"], "carrying_row": read["carrying_row"], "band_weight": weight,
               "start_tols": {k: v["tol"] for k, v in tols.items()},
               "both_scales": scales[c] if read["carrying_row"] and o == S.TS_BOTH else None}
    return {**read, "beside": beside, "configuration": config, "outcome_fields": outcome, "scales": scales,
            "songs": len(songs),
            "band_rows": have_band}


# --- the stored numbers (numpy) -------------------------------------------------------------------------------------------------


def load_song(s, root, weights, band_cells):
    """One song's stored numbers for `screen_compute` (zero renders): record.json, arrays.npz, oof.npz; hand features
    from the stored mels. band_cells: {(cls, amp): band cell} or None."""
    import numpy as np

    from learn import tone_stats as T

    t = s["tag"]
    rec = json.loads(record_path(t, root).read_text())
    z = np.load(arrays_path(t, root))
    emb, mel, ok = z["embed"], z["mel"], z["ok"]
    hand = [[T.hand_features(mel[i, j]) if ok[i, j] else None for j in range(N_SLOTS)] for i in range(len(CANDIDATES))]
    embed = [[_norm([float(v) for v in emb[i, j]]) if ok[i, j] else None for j in range(N_SLOTS)]
             for i in range(len(CANDIDATES))]
    target = {tg: {"embed": _norm([float(v) for v in z["target_embed"][k]]), "hand": T.hand_features(z["target_mel"][k])}
              for k, tg in enumerate(TARGETS)}
    oof, oof_target, fold = None, {}, rec.get("fold")
    if oof_path(t, root).exists():
        q = np.load(oof_path(t, root))
        oof = [[_norm([float(v) for v in q["embed"][i, j]]) if ok[i, j] else None for j in range(N_SLOTS)]
               for i in range(len(CANDIDATES))]
        for k, f in enumerate(q["folds"]):
            oof_target[str(int(f))] = {tg: _norm([float(v) for v in q["target"][k, m]]) for m, tg in enumerate(TARGETS)}
        fold = int(q["fold"])
    pen = None
    if band_cells is not None:
        cell = band_cells.get((s["cls"], s["amp"]))
        pen = [S.penalty(c["settings"], cell) for c in rec["candidates"]] if cell else None
    return {"tag": t, "cls": s["cls"], "amp": s["amp"], "session": s["lender"]["session"], "player": s["group"],
            "fold": fold, "embed": embed, "hand": hand, "oof": oof, "target": target, "oof_target": oof_target,
            "j0": {h: [c["j0"][h] for c in rec["candidates"]] for h in ("A", "B")}, "penalty": pen,
            "settings": [c["settings"] for c in rec["candidates"]], **candidate_ids(s)}


def candidate_ids(s):
    """(Pure.) A drawn song's candidate identities for the amendment's fix 1: {"cand_ids": [13: {"unit", "amp",
    "cluster"} for the truth and the seven labels, else None], "truth_id": the truth's}."""
    def ident(lb):
        return {"unit": lb["unit"], "amp": lb["amp"], "cluster": lb["cluster"]}

    ids = [None] * len(CANDIDATES)
    ids[S.TRUTH_AT] = ident(s["label"])
    for k, lb in enumerate(s["label_candidates"]):
        ids[S.SCREEN_CANDIDATES.index(f"label-{k + 1}")] = ident(lb)
    return {"cand_ids": ids, "truth_id": ident(s["label"])}


# --- the commands: the draw and the build ---------------------------------------------------------------------------------------

def board_draw_songs(data):
    """The board's draw.json songs (read only), under `phase_board_draw`'s seal."""
    p = B.draw_json(B.board_root(data))
    B.require_seal(B.KEY_DRAW, p)
    return json.loads(p.read_text())["songs"]


def screen_draw_doc(root, entry=None, field="draw_sha256"):
    """The screen's draw.json, refused unless its sha256 is `phase_board_search_screen_draw`'s on origin/board."""
    p = B.draw_json(root)
    if not p.exists():
        raise SystemExit(f"{p}: no screen draw yet (`learn.board_screen draw`)")
    e = B.branch_entry() if entry is None else entry
    why = B.seal_refusal(e, S.KEY_SCREEN_DRAW, B.file_sha(p), field)
    if why:
        raise SystemExit(why)
    return json.loads(p.read_text()), e


def parse_need(text):
    """(Pure.) "clean=12,crunch=8" -> {"clean": 12, "crunch": 8}."""
    out = {}
    for part in text.split(","):
        k, v = part.split("=")
        if k.strip() not in B.CLASSES:
            raise SystemExit(f"--need: {k!r} is not a class")
        out[k.strip()] = int(v)
    return out


def cmd_draw(args):
    root = root_of(args.data_dir)
    e = B.branch_entry()
    if not e or S.KEY_SEARCH not in e:
        raise SystemExit(f"{B.BOARD_REF}'s {B.LEDGER_ID} entry has no {S.KEY_SEARCH}: the declaration first")
    p = B.draw_json(root)
    if p.exists():
        raise SystemExit(f"{p} exists: the screen is drawn once")
    board_songs = board_draw_songs(args.data_dir)
    need = dict(S.SCREEN_SONGS, **parse_need(args.need)) if args.need else dict(S.SCREEN_SONGS)
    pool, labels, lends, info = B.inventory()
    units, left, sealed = B.draw_pool(pool, labels, lends)
    sealed_units = {u["unit"] for u in pool if u["sealed"]}
    d = screen_draw(units, board_songs, labels, sealed_units, need=need, scope=args.candidate_scope)
    if d["departures"]:
        print(f"DEPARTURES FROM THE DECLARED DRAW (the orchestrator's call, recorded in draw.json): {d['departures']}")
    why = draw_refusal(d, board_songs)
    if why:
        raise SystemExit(f"the screen's draw breaks its rule: {why}")
    over = B.drawn_overlap(d["songs"], pool, {u["unit"]: u["sealed"] for u in pool})
    if any(over.values()):
        raise SystemExit(f"a screen unit is on a sealed list: {over}")
    d.update({"inventory": info, "board_left_out": left, "drawn_on_sealed_lists": over,
              "ledger": f"{B.LEDGER_ID} {S.KEY_SCREEN_DRAW}", "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(d, indent=1) + "\n")
    for k, v in d["board_overlap"].items():
        print(f"shared with the board's drawn songs, {k}: {v}")
    print(f"on sealed lists: {over}; leak-free label candidates available per song: {d['candidates_available']}")
    print(f"spread: {json.dumps(d['spread'])}")
    print(f"SCREEN DRAW DONE: {len(d['songs'])} songs ({d['pool']['by_class']} in the pool) in {d['attempts']} attempts; "
          f"{p}; draw_sha256 {B.file_sha(p)} (with pool, band and weights into {S.KEY_SCREEN_DRAW})")


def screen_inputs(draw):
    from learn import board_build as BB

    return BB.stored_inputs(draw)


def cmd_ladder_check(args):
    """Every screen song's stored ladder mix rebuilt from its parts (zero renders; writes nothing)."""
    from learn import board_build as BB

    root = root_of(args.data_dir)
    draw, _ = screen_draw_doc(root)
    units, _, lends = screen_inputs(draw)
    recipe = BB.Recipe()
    for s in sorted(draw["songs"], key=lambda x: (x["lender"]["section"], x["tag"])):
        BB.ladder_parts(s, units[s["unit"]], lends[s["unit"]], recipe)
        print(f"{s['tag']}: ladder check equal", flush=True)
    print(f"SCREEN LADDER CHECK PASSES: {len(draw['songs'])} songs, zero renders")


def cmd_build(args):
    """One shard of the screen's songs (2 renders: the truth) and each song's truth control (4 renders), under the
    screen draw's seal; place.json is the song's resume marker, controls/<tag>.json the control's."""
    from learn import board_build as BB
    from learn import local_objective as LO
    from learn import note_replay as NR
    from learn import pretrain_set as PS
    from learn import trusted_data as TD

    root = root_of(args.data_dir)
    draw, _ = screen_draw_doc(root)
    NR.no_separation_beside()
    units, lab, lends = screen_inputs(draw)
    recipe = BB.Recipe()
    k, n = args.shard
    todo = BB.mine(draw["songs"], k, n)
    LO._wait_cap()
    renders, t0, failed = 0, time.time(), []
    for s in todo:
        if PS.free_gb() < TD.DISK_GUARD_GB:
            raise SystemExit(f"DISK GUARD: free disk below {TD.DISK_GUARD_GB:.0f} GB")
        t = s["tag"]
        if not BB.place_path(t, root).exists():
            place = BB.build_song(s, units, lab, lends, recipe, root)
            renders += place["renders"]
        had = B.control_path(t, root).exists()
        ctl = B.truth_control(t, B.song_parts(t, root), root)
        renders += 0 if had else 4
        if not ctl["passed"]:
            failed.append(t)
        print(f"{t} {s['cls']} {s['amp']}: built; truth control {'passes' if ctl['passed'] else 'FAILS: ' + ctl['why']}; "
              f"renders so far {renders}, {time.time() - t0:.0f} s", flush=True)
    print(f"SCREEN BUILD DONE {k}/{n}: {len(todo)} songs, {renders} renders; truth controls failed: {failed or 'none'}",
          flush=True)


def _run(cmd, log):
    t0 = time.time()
    r = subprocess.run([str(c) for c in cmd], cwd=str(PLUGIN_ROOT))
    log(f"  {' '.join(str(c) for c in cmd[1:4])} ... exit {r.returncode}, {time.time() - t0:.0f} s")
    if r.returncode != 0:
        raise SystemExit(f"{cmd[2:4]} failed (exit {r.returncode})")


def cmd_separate(args):
    """Each built song's window separated by X-LANCE as the product does (`product_path separate --start 0`: a built
    song is exactly 10 s), one at a time, never beside renders (`board_model.wait_renders`: waits while any render or
    MPS job runs). Run under $MAIN; the stage itself runs under MSST_PY."""
    from learn import board_build as BB
    from learn import board_model as BM

    root = root_of(args.data_dir)
    draw, _ = screen_draw_doc(root)
    done = 0
    for s in sorted(draw["songs"], key=lambda x: x["tag"]):
        t = s["tag"]
        if BB.song_files_refusal(t, root):
            print(f"{t}: not built; skipped")
            continue
        md = model_dir(t, root)
        if (md / "window.json").exists():
            continue
        md.mkdir(parents=True, exist_ok=True)
        BM.wait_renders(print)
        _run([MSST_PY, "-m", "learn.product_path", "separate", B.song_dir(t, root) / B.SONG_FILES["song"], "--out", md,
              "--start", "0"], print)
        done += 1
    print(f"SCREEN SEPARATE DONE: {done} songs separated")


def cmd_answers(args):
    """Each separated song's model answers (`product_path answers`, the adopted model, zero renders) under TORCH_PY."""
    root = root_of(args.data_dir)
    draw, _ = screen_draw_doc(root)
    done = 0
    for s in sorted(draw["songs"], key=lambda x: x["tag"]):
        md = model_dir(s["tag"], root)
        if not (md / "window.json").exists() or (md / "answers.json").exists():
            continue
        _run([TORCH_PY, "-m", "learn.product_path", "answers", md, "--cls", s["cls"]], print)
        done += 1
    print(f"SCREEN ANSWERS DONE: {done} songs")


# --- U2's stores (learn/board_carriers.py): the pool, the band, the carriers -------------------------------------------------------

def sealed_store(path, entry, field):
    """A U2 or U1 store (pool.json, band.json, weights.json) refused unless its sha256 is
    `phase_board_search_screen_draw`'s `field` on origin/board. -> its body."""
    p = pathlib.Path(path)
    if not p.exists():
        raise SystemExit(f"{p}: not written yet")
    why = B.seal_refusal(entry, S.KEY_SCREEN_DRAW, B.file_sha(p), field)
    if why:
        raise SystemExit(why)
    return json.loads(p.read_text())


def carrier_sets(stem, cls, pool):
    """A song's two carrier sets (zero renders): matched-4 by the stem's descriptors (`board_carriers.descriptors`,
    `song_carriers`) and fixed-2 as shipped (`fixed_rows`). -> {"matched-4": [rows], "fixed-2": [rows], "match": {...}}."""
    from learn import board_carriers as BC

    m = BC.song_carriers(BC.descriptors(stem), cls, pool)
    f = BC.fixed_rows(cls, BC.a1_plan())
    return {S.MATCHED: m["carriers"], S.FIXED: f["carriers"],
            "match": {k: m[k] for k in ("used", "dropped_rows", "dropped_keys", "stem")}}


def band_cells(data, entry):
    """{(cls, amp): band cell} from U2's band.json under its seal (`board_carriers.band_of_song`)."""
    from learn import board_carriers as BC

    doc = sealed_store(BC.band_path(data), entry, "band_sha256")
    return {(c, a): BC.band_of_song(doc, c, a) for c in B.CLASSES for a in B.AMPS}


def cmd_carriers(args):
    """Each separated song's matched-4 and fixed-2 (zero renders) -> screen/<tag>/carriers.json."""
    import numpy as np

    from learn import board_carriers as BC

    root = root_of(args.data_dir)
    draw, e = screen_draw_doc(root)
    pool = sealed_store(BC.pool_path(args.data_dir), e, "pool_sha256")
    done = 0
    for s in sorted(draw["songs"], key=lambda x: x["tag"]):
        t = s["tag"]
        md = model_dir(t, root)
        if not (md / "window.npz").exists() or carriers_path(t, root).exists():
            continue
        stem = np.asarray(np.load(md / "window.npz")["stem"], np.float64)
        sets = carrier_sets(stem, s["cls"], pool)
        if [len(sets[c]) for c in S.CARRIER_SETS] != [S.CARRIER_SETS[c] for c in S.CARRIER_SETS]:
            raise SystemExit(f"{t}: carrier sets {[len(sets[c]) for c in S.CARRIER_SETS]}, not {S.CARRIER_SETS}")
        save_once(carriers_path(t, root), {"tag": t, "cls": s["cls"], **sets,
                                           "pool_sha256": B.file_sha(BC.pool_path(args.data_dir))})
        done += 1
    print(f"SCREEN CARRIERS DONE: {done} songs")


# --- the render ------------------------------------------------------------------------------------------------------------

def joined_of(carriers):
    """A carrier set's one render input and its layout (`tone_stats.joined_set`: U2's joined path)."""
    from learn import tone_stats as T

    return T.joined_set(carriers)


def targets_of(t, root, parts):
    """The song's two targets as model-level half-A mels: the stem (the model path's window) and the true guitar levelled
    into the song (`board_build.mix_candidate`), both at the window mix's gain (`tone_stats.stem_mel`)."""
    import numpy as np

    from learn import board_build as BB
    from learn import tone_stats as T

    w = np.load(model_dir(t, root) / "window.npz")
    mix = np.asarray(w["mix"], np.float64)
    _, gtr = BB.mix_candidate(parts["truth"], parts["place"], parts["backing"])
    n = len(mix)
    g = np.pad(np.asarray(gtr, np.float64), (0, max(0, n - len(gtr))))[:n]
    return [T.stem_mel(mix, w["stem"]), T.stem_mel(mix, g)]


def render_one_song(s, root, client, lab, cand_specs=None):
    """One screen song (zero board files): 13 candidates through the true DI and both joined carrier sets; the stored
    arrays, then record.json (the resume marker). -> the record."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import board_carriers as BC
    from learn import tone_stats as T

    t = s["tag"]
    parts = B.song_parts(t, root)
    ctl = json.loads(B.control_path(t, root).read_text())
    ans = json.loads((model_dir(t, root) / "answers.json").read_text())
    car = json.loads(carriers_path(t, root).read_text())
    tp = parts["truth_preset"]
    amp = s["amp"]
    if tp["amp"] != amp:
        raise SystemExit(f"{t}: the truth's amp is not the draw's")
    labels = []
    for lb in s["label_candidates"]:
        x = lab.get((lb["unit"], lb["amp"]))
        if x is None or x["sha"] != lb["sha"] or x["output_key"] != lb["key"]:
            raise SystemExit(f"{t}: a label candidate is not the drawn label any more")
        labels.append({"select": x["select"], "settings": x["settings"]})
    model = ans["answers"][amp]
    specs = cand_specs or path_specs(amp, tp["settings"])
    docs = candidate_docs({"select": tp["select"], "settings": tp["settings"]}, B.cen_preset(amp, s["cls"]),
                          {"select": model["select"], "settings": model["settings"]}, labels, specs)
    for d in docs:
        why = T.dry_refusal(d["settings"])
        if why:
            raise SystemExit(f"{t}: a candidate is not dry ({why}): the joined path renders dry presets only")
    joined = {c: joined_of(car[c]) for c in S.CARRIER_SETS}
    model_lufs = client.model_lufs
    if model_lufs is None or abs(model_lufs - ans["model_lufs"]) > 1e-9:
        raise SystemExit(f"{t}: the feature process's model level {model_lufs} is not answers.json's")
    tg = targets_of(t, root, parts)
    tfe = client.feats([(T.ADOPTED, s["cls"], lu, m8) for m8, lu in tg])
    n = len(docs)
    mel = np.zeros((n, N_SLOTS) + tuple(tg[0][0].shape), np.uint8)
    lufs = np.full((n, N_SLOTS), np.nan)
    ok = np.zeros((n, N_SLOTS), bool)
    peak = np.full((n, N_SLOTS), np.nan)
    emb = None
    cands, renders, seg10, t0 = [], 0, 0, time.time()
    for i, d in enumerate(docs):
        y, pre = B.render_preset(parts["di"], d)
        renders, seg10 = renders + 2, seg10 + 2
        j0 = B.judge_truth(parts["truth"], y, parts["di"])
        segs, shas = [], []
        for c in S.CARRIER_SETS:
            segs += T.render_joined(d["select"], d["settings"], *joined[c])
            renders, seg10 = renders + 2, seg10 + 2 * S.CARRIER_SETS[c]
        items, where = [], []
        for j, y2 in enumerate(segs):
            r = T.segment_record(y2, model_lufs)
            shas.append(r["sha256"])
            peak[i, j] = r["peak_dbfs"] if r["peak_dbfs"] is not None else np.nan
            if r["mel"]["A"] is not None:
                mel[i, j], lufs[i, j], ok[i, j] = r["mel"]["A"], r["lufs"]["A"], True
                items.append((T.ADOPTED, s["cls"], r["lufs"]["A"], r["mel"]["A"]))
                where.append(j)
        fs = client.feats(items)
        if emb is None and fs:
            emb = np.full((n, N_SLOTS, len(fs[0])), np.nan)
        for j, f in zip(where, fs):
            emb[i, j] = f
        cands.append({"name": CANDIDATES[i], "select": d["select"], "settings": d["settings"],
                      "preset_sha256": hashlib.sha256(B.preset_bytes(d)).hexdigest(), "j0": j0, "preroll_s": pre,
                      "true_render_sha256": AM.audio_sha(y), "segment_sha256": shas})
    if emb is None:
        raise SystemExit(f"{t}: no carrier render was finite: nothing to read")
    np.savez_compressed(arrays_path(t, root), mel=mel, lufs=lufs, ok=ok, peak=peak, embed=emb,
                        target_mel=np.stack([m for m, _ in tg]), target_lufs=np.array([lu for _, lu in tg]),
                        target_embed=np.asarray(tfe, np.float64))
    rec = {"schema": RENDER_SCHEMA, "tag": t, "cls": s["cls"], "amp": amp, "candidates": cands,
           "carriers": {c: [{k: x.get(k) for k in ("id", "di_file")} for x in car[c]] for c in S.CARRIER_SETS},
           "slots": {c: list(v) for c, v in SLOTS.items()}, "join_gap_s": BC.JOIN_GAP_S, "join_rule": T.JOIN_RULE,
           "control": {h: ctl["truth"][h] / ctl["cen"][h] for h in ("A", "B")}, "model_lufs": model_lufs,
           "path_specs": specs, "renders": renders, "carrier_renders_10s": seg10,
           "seconds": round(time.time() - t0, 1),
           "arrays_sha256": B.file_sha(arrays_path(t, root)), "j0_half": J0_HALF, "code_commit": B.head_commit(),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save(record_path(t, root), rec)
    return rec


def cmd_render(args):
    """One shard of the screen's renders (per song 13 candidates: through the true DI and through both joined carrier
    sets), refused unless the screen draw's seal is on origin/board; the disk guard before every song; record.json is
    the resume marker. The feature process (one, 2 threads) runs beside the renders and its time is reported."""
    from learn import board_build as BB
    from learn import local_objective as LO
    from learn import note_replay as NR
    from learn import pretrain_set as PS
    from learn import tone_stats as T
    from learn import trusted_data as TD

    root = root_of(args.data_dir)
    draw, _ = screen_draw_doc(root)
    NR.no_separation_beside()
    _, lab, _ = screen_inputs(draw)
    k, n = args.shard
    todo = [s for s in BB.mine(draw["songs"], k, n) if not record_path(s["tag"], root).exists()]
    ready = [s for s in todo if (model_dir(s["tag"], root) / "answers.json").exists() and
             carriers_path(s["tag"], root).exists() and B.control_path(s["tag"], root).exists()]
    for s in todo:
        if s not in ready:
            print(f"{s['tag']}: not ready (built, separated, answered and carriers picked first); skipped")
    LO._wait_cap()
    renders, t0 = 0, time.time()
    with T.EmbedClient(threads=T.FEATURE_THREADS) as client:
        print(f"feature process PID {client.pid} (2 threads)", flush=True)
        for s in ready:
            if PS.free_gb() < TD.DISK_GUARD_GB:
                raise SystemExit(f"DISK GUARD: free disk below {TD.DISK_GUARD_GB:.0f} GB")
            rec = render_one_song(s, root, client, lab)
            renders += rec["renders"]
            print(f"{s['tag']} {s['cls']} {s['amp']}: {rec['renders']} renders in {rec['seconds']:.0f} s; features "
                  f"{json.dumps(client.timing())}; renders so far {renders}", flush=True)
        timing = client.timing()
    print(f"SCREEN RENDER DONE {k}/{n}: {len(ready)} songs, {renders} renders, {time.time() - t0:.0f} s; feature time "
          f"{json.dumps(timing)}", flush=True)


def cmd_features(args):
    """ts-embed-oof's features (zero renders): each song's candidates by the fold model that held its unit out, and
    every song's two targets by all four fold models (rho_wrong reads them) -> screen/<tag>/oof.npz."""
    import numpy as np

    from learn import full_controls_c3r as R
    from learn import pipeline_fix as P
    from learn import tone_stats as T

    root = root_of(args.data_dir)
    draw, _ = screen_draw_doc(root)
    base = R.base_of("all")
    names = [P.ft_name(k, base=base) for k in range(B.C3R_FOLDS)]
    if tuple(names) != S.OOF_MODELS:
        raise SystemExit(f"the fold models are {names}, not the declared {S.OOF_MODELS}")
    folds = {}
    for ru in R.read_units(R.state()):
        folds.setdefault(ru["unit"], ru.get("fold"))
    done = 0
    with T.EmbedClient(models=names, threads=T.FEATURE_THREADS) as client:
        for s in sorted(draw["songs"], key=lambda x: x["tag"]):
            t = s["tag"]
            if not record_path(t, root).exists() or oof_path(t, root).exists():
                continue
            f = folds.get(s["unit"])
            if f is None:
                print(f"{t}: no held-out fold; ts-embed-oof leaves it out")
                continue
            z = np.load(arrays_path(t, root))
            emb = np.full(z["embed"].shape, np.nan)
            items, where = [], []
            for i in range(z["mel"].shape[0]):
                for j in range(N_SLOTS):
                    if z["ok"][i, j]:
                        items.append((names[f], s["cls"], float(z["lufs"][i, j]), z["mel"][i, j]))
                        where.append((i, j))
            for (i, j), v in zip(where, client.feats(items)):
                emb[i, j] = v
            tgt = np.stack([np.asarray(client.feats([(nm, s["cls"], float(z["target_lufs"][m]), z["target_mel"][m])
                                                     for m in range(len(TARGETS))]), np.float64) for nm in names])
            np.savez_compressed(oof_path(t, root), embed=emb, target=tgt, folds=np.arange(len(names)), fold=f)
            done += 1
        timing = client.timing()
    print(f"SCREEN FEATURES DONE: {done} songs (ts-embed-oof, {names}); {json.dumps(timing)}")


def records_doc(draw, root):
    """(Reads files.) records.json's body: every song's record.json, arrays.npz and oof.npz sha256, the draw's."""
    out = {}
    for s in sorted(draw["songs"], key=lambda x: x["tag"]):
        t = s["tag"]
        if not record_path(t, root).exists():
            continue
        out[t] = {"record": B.file_sha(record_path(t, root)), "arrays": B.file_sha(arrays_path(t, root)),
                  "oof": B.file_sha(oof_path(t, root)) if oof_path(t, root).exists() else None}
    return {"schema": "board-screen-records-1", "draw_sha256": B.file_sha(B.draw_json(root)), "songs": out,
            "built": len(out)}


def cmd_records(args):
    root = root_of(args.data_dir)
    draw, _ = screen_draw_doc(root)
    doc = records_doc(draw, root)
    p = records_path(root)
    save_once(p, doc)
    print(f"SCREEN RECORDS: {doc['built']} songs; {p}; sha256 {B.file_sha(p)} (into {S.KEY_SCREEN_RECORDS} on "
          f"{B.BOARD_REF} before the read)")


def read_refusal(entry, records_sha, read_exists):
    """(Pure.) Why the screen may not be read, or None: the records' sha256 must be phase_board_search_screen_records'
    on origin/board, and the read is done once."""
    if read_exists:
        return "the screen is read once: read.json exists"
    return B.seal_refusal(entry, S.KEY_SCREEN_RECORDS, records_sha)


def cmd_read(args):
    from learn import tone_stats as T

    root = root_of(args.data_dir)
    draw, e = screen_draw_doc(root)
    rp = records_path(root)
    if not rp.exists():
        raise SystemExit(f"{rp}: `records` first")
    why = read_refusal(e, B.file_sha(rp), read_path(root).exists())
    if why:
        raise SystemExit(why)
    recs = json.loads(rp.read_text())
    if recs != records_doc(draw, root):
        raise SystemExit("a stored record changed since records.json")
    weights = sealed_store(T.weights_path(args.data_dir), e, "weights_sha256")
    cells = band_cells(args.data_dir, e)
    songs = [load_song(s, root, weights, cells) for s in sorted(draw["songs"], key=lambda x: x["tag"])
             if s["tag"] in recs["songs"]]
    controls = {s["tag"]: max(json.loads(record_path(s["tag"], root).read_text())["control"].values()) for s in songs}
    out = screen_compute(songs, weights, controls, len(songs))
    out.update({"schema": S.SCHEMAS["screen_read"], "records_sha256": B.file_sha(rp), "code_commit": B.head_commit(),
                "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    save_once(read_path(root), out)
    first = out["first_line"]
    for r in S.DECIDING_ROWS + (S.OOF_ROW, S.BLIND_ROW):
        x = out["rows"].get(r)
        if x:
            f = {k: (None if x.get(k) is None else {q: (None if x[k][q] is None else round(x[k][q], 4))
                                                    for q in ("mean", "lo90", "hi90")})
                 for k in ("rho_own", "d", "d_amp")}
            print(f"  {r}: rho {f['rho_own']}; d {f['d']}; d_amp {f['d_amp']}; reads the song {x['reads_song']}"
                  f"{'; Holm ' + str(x.get('reads_song_holm')) if 'holm' in x else ''}; dropped {x.get('dropped')}")
    for line in out["beside"].get("amp_lines") or ():
        print(f"  {line}")
    print(f"configuration: {json.dumps(out['configuration'], default=str)}")
    print(f"for {S.KEY_SCREEN_OUT} (after the audit; add read_sha256): {json.dumps(out['outcome_fields'])}")
    if first:
        print(f"FIRST LINE: {first}")
    print(f"SCREEN READ: {out['code']} ({out['then']}); {read_path(root)} sha256 {B.file_sha(read_path(root))}")


# --- U6: the transfer check (amendment 2) -------------------------------------------------------------------------------------

def transfer_refusal(entry, read_sha, read_doc):
    """(Pure.) Why the transfer check may not run, or None: phase_board_search_screen_outcome on origin/board must hold
    the screen's read.json sha256 (read_sha256) and a code that proceeds (BRDS-screen-pass or -other)."""
    rec = (entry or {}).get(S.KEY_SCREEN_OUT)
    if not isinstance(rec, dict):
        return f"{B.BOARD_REF}'s {B.LEDGER_ID} entry has no {S.KEY_SCREEN_OUT}: the screen's audited outcome first"
    if rec.get("read_sha256") != read_sha:
        return f"the screen's read.json is not {S.KEY_SCREEN_OUT}'s"
    cell = next((c for c in S.BRDS_SCREEN_TABLE if c["code"] == rec.get("code")), None)
    if cell is None or not cell["proceeds"] or read_doc.get("code") != rec.get("code"):
        return f"the screen's code {rec.get('code')!r} does not proceed to the transfer check"
    if not (read_doc.get("configuration") or {}).get("row"):
        return "the screen's read names no carrying row"
    return None


def start_form(settings, amp):
    """step 1's start from a model-path preset (`SEARCH_RULE["start"]`): `full_controls.c1a_start` when it changes
    nothing that sounds (`audible_change`, nothing declared: the start is the product's preset, not a stored label),
    else the raw settings. -> (x, form, the keys c1a_start would change)."""
    from learn import full_controls as F
    from learn import local_objective as LO

    x = F.c1a_start(settings, amp)
    bad = F.audible_change(x, settings, amp, declared=())
    if bad:
        return LO.tdict(settings), "raw", bad
    return x, "canonical", []


def transfer_song(s, root, cfg, client, weights, cell):
    """One screen song's transfer check (renders): the start's fresh reference, step 1 at TRANSFER['budget'] on one
    persistent renderer, the start and the 50- and 100-evaluation incumbents through the true DI. -> the record."""
    import numpy as np

    from learn import cc_build as CB
    from learn import full_controls as F
    from learn import local_objective as LO
    from learn import scratch_search as SS
    from learn import tone_stats as T

    t = s["tag"]
    md = model_dir(t, root)
    pre = json.loads((md / "preset.json").read_text())
    amp, sel, cls = pre["amp"], int(pre["select"]), s["cls"]
    car = json.loads(carriers_path(t, root).read_text())[cfg["carriers"]]
    xj, offs = joined_of(car)
    z = np.load(arrays_path(t, root))
    target = {"embed": [float(v) for v in z["target_embed"][0]], "hand": T.hand_features(z["target_mel"][0])}
    ev = T.Evaluator(cfg["objective"], target, cls, client, client.model_lufs, weights, cfg.get("scales"), cell,
                     cfg["band_weight"] or 0.0)
    tol = S.start_tol(cfg["objective"], {"start_tols": {o: v["tol"] for o, v in cfg["start_tols"].items()}})
    x0, form, changed = start_form(pre["settings"], amp)

    def sx1(x):
        return LO.tdict(LO.sdict(x))

    renders = [0]
    st0 = LO.sdict(sx1(F.make_canon(amp)(x0)))          # exactly what step 1's first evaluation renders
    ref, _, ref_sha, _ = ev.value(T.render_joined(sel, st0, xj, offs), st0)
    renders[0] += 2
    rec = {"schema": TRANSFER_SONG_SCHEMA, "tag": t, "cls": cls, "amp": amp, "start_form": form,
           "c1a_start_would_change": changed, "objective":
           cfg["objective"], "carriers": cfg["carriers"], "band_weight": cfg["band_weight"], "start_tol": tol,
           "start_ref": {"value": ref, "sha256": ref_sha}, "budget": S.TRANSFER["budget"], "start_preset": pre}

    def search(start_ref):
        rr = CB.new_renderer()
        try:
            rr.render(xj, sel, sx1(x0))
            renders[0] += 1

            def evaluate(x):
                renders[0] += 1
                xs = sx1(x)
                v, pk, sha, _ = ev.value(T.split_joined(rr.render(xj, sel, xs), offs), LO.sdict(xs))
                return v, pk, sha
            return SS.step1_search(amp, x0, evaluate, start_ref, budget=S.TRANSFER["budget"])
        finally:
            rr.close()

    try:
        evals, names, _ = search(ref)
    except SS.StartRefused as e:
        got = e.args[0]
        v = got.get("value")
        if "why" in got or not S.within(v, ref, tol):
            rec.update({"refused": {"start": got}, "renders": renders[0]})
            return rec
        rec["start_retry"] = {"first": v, "ref": ref, "tol": tol}
        try:
            evals, names, _ = search(v)
        except SS.StartRefused as e2:
            rec.update({"refused": {"start": e2.args[0]}, "renders": renders[0]})
            return rec
    bound, i1, cps = SS.step1_choice(evals, S.TRANSFER["budget"])
    parts = B.song_parts(t, root)
    picks = {"start": 0, **{f"cp{c}": (cps.get(c) if cps.get(c) is not None else 0) for c in S.TRANSFER["checkpoints"]}}
    scored = {}
    for name, i in picks.items():
        st = LO.sdict(sx1(evals[i]["x"]))
        y, _ = B.render_preset(parts["di"], B.preset_doc(sel, st))
        renders[0] += 2
        scored[name] = {"index": i, "value": evals[i]["value"], "j0": B.judge_truth(parts["truth"], y, parts["di"]),
                        "settings": st}
    rec.update({"evaluations": len(evals), "curve": [e["value"] for e in evals], "bound": bound, "best_index": i1,
                "checkpoints": {str(c): cps.get(c) for c in S.TRANSFER["checkpoints"]}, "scored": scored,
                "searched_keys": names, "renders": renders[0], "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    return rec


def transfer_config(root, entry):
    rp = read_path(root)
    if not rp.exists():
        raise SystemExit(f"{rp}: the screen is not read")
    doc = json.loads(rp.read_text())
    why = transfer_refusal(entry, B.file_sha(rp), doc)
    if why:
        raise SystemExit(why)
    return doc["configuration"]


def cmd_transfer_start(args):
    """The product's model path to its stock-DI pick on each screen song (`product_path render`, then `pick` under
    TORCH_PY): model/renders.npz and model/preset.json, the transfer check's start."""
    root = root_of(args.data_dir)
    draw, e = screen_draw_doc(root)
    transfer_config(root, e)
    done = 0
    for s in sorted(draw["songs"], key=lambda x: x["tag"]):
        md = model_dir(s["tag"], root)
        if not (md / "answers.json").exists() or (md / "preset.json").exists():
            continue
        if not (md / "renders.json").exists():
            _run([sys.executable, "-m", "learn.product_path", "render", md], print)
        _run([TORCH_PY, "-m", "learn.product_path", "pick", md], print)
        done += 1
    print(f"TRANSFER START DONE: {done} songs picked")


def cmd_transfer(args):
    """One shard of the transfer check (renders), refused unless the screen's audited outcome proceeds; the disk guard
    before every song; record.json the resume marker; a refused song is recorded with its reason."""
    from learn import board_build as BB
    from learn import local_objective as LO
    from learn import note_replay as NR
    from learn import pretrain_set as PS
    from learn import tone_stats as T
    from learn import trusted_data as TD

    root = root_of(args.data_dir)
    draw, e = screen_draw_doc(root)
    cfg = transfer_config(root, e)
    NR.no_separation_beside()
    weights = sealed_store(T.weights_path(args.data_dir), e, "weights_sha256")
    cells = band_cells(args.data_dir, e)
    k, n = args.shard
    todo = [s for s in BB.mine(draw["songs"], k, n) if not transfer_record(s["tag"], root).exists() and
            (model_dir(s["tag"], root) / "preset.json").exists()]
    LO._wait_cap()
    renders, t0 = 0, time.time()
    with T.EmbedClient(threads=T.FEATURE_THREADS) as client:
        print(f"feature process PID {client.pid} (2 threads)", flush=True)
        for s in todo:
            if PS.free_gb() < TD.DISK_GUARD_GB:
                raise SystemExit(f"DISK GUARD: free disk below {TD.DISK_GUARD_GB:.0f} GB")
            pre = json.loads((model_dir(s["tag"], root) / "preset.json").read_text())
            rec = transfer_song(s, root, cfg, client, weights, cells.get((s["cls"], pre["amp"])))
            rec["feature_time"] = client.timing()
            save(transfer_record(s["tag"], root), rec)
            renders += rec["renders"]
            if "refused" in rec:
                print(f"{s['tag']}: REFUSED {json.dumps(rec['refused'], default=str)}", flush=True)
            else:
                j = {k2: round(v["j0"]["B"], 4) for k2, v in rec["scored"].items()}
                print(f"{s['tag']} {s['cls']} {rec['amp']}: J0 half B {j}; renders so far {renders}", flush=True)
    print(f"TRANSFER DONE {k}/{n}: {len(todo)} songs, {renders} renders, {time.time() - t0:.0f} s", flush=True)


def transfer_rows(recs):
    """(Pure.) `transfer_read`'s per-song rows from the transfer records (refused songs left out, counted)."""
    rows, refused = [], []
    for r in recs:
        if "refused" in r:
            refused.append(r["tag"])
            continue
        sc = r["scored"]
        rows.append({"song": r["tag"], "cls": r["cls"], "j0_start": sc["start"]["j0"]["B"],
                     "j0_cp50": sc["cp50"]["j0"]["B"], "j0_cp100": sc["cp100"]["j0"]["B"],
                     "value_start": sc["start"]["value"], "value_cp50": sc["cp50"]["value"],
                     "value_cp100": sc["cp100"]["value"]})
    return rows, refused


def cmd_transfer_records(args):
    root = root_of(args.data_dir)
    draw, _ = screen_draw_doc(root)
    songs = {s["tag"]: B.file_sha(transfer_record(s["tag"], root)) for s in sorted(draw["songs"], key=lambda x: x["tag"])
             if transfer_record(s["tag"], root).exists()}
    p = transfer_records_path(root)
    save_once(p, {"schema": S.SCHEMAS["transfer"], "screen_read_sha256": B.file_sha(read_path(root)), "songs": songs})
    print(f"TRANSFER RECORDS: {len(songs)} songs; {p}; sha256 {B.file_sha(p)} (into {S.KEY_TRANSFER} on {B.BOARD_REF} "
          "before the read)")


def cmd_transfer_read(args):
    root = root_of(args.data_dir)
    draw, e = screen_draw_doc(root)
    p = transfer_records_path(root)
    if not p.exists():
        raise SystemExit(f"{p}: `transfer-records` first")
    if transfer_read_path(root).exists():
        raise SystemExit("the transfer check is read once: read.json exists")
    why = B.seal_refusal(e, S.KEY_TRANSFER, B.file_sha(p))
    if why:
        raise SystemExit(why)
    idx = json.loads(p.read_text())["songs"]
    recs = []
    for t, sha in sorted(idx.items()):
        if B.file_sha(transfer_record(t, root)) != sha:
            raise SystemExit(f"{t}: its transfer record changed since records.json")
        recs.append(json.loads(transfer_record(t, root).read_text()))
    rows, refused = transfer_rows(recs)
    out = S.transfer_read(rows)
    out.update({"schema": S.SCHEMAS["transfer"], "refused": refused, "songs": len(rows),
                "records_sha256": B.file_sha(p), "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    save_once(transfer_read_path(root), out)
    r = out["rows"]["cp100"] or {}
    print(f"  ln(J0 cp100 / J0 start), half B: mean {r.get('mean')}, 90% {r.get('lo90')} to {r.get('hi90')}; cp50 "
          f"{json.dumps(out['rows']['cp50'], default=str)}; row (c)'s r {out['r_value_j0']} on {out['r_songs']} songs; "
          f"refused {refused or 'none'}")
    print(f"TRANSFER READ: {out['code']} ({out['then']}); {transfer_read_path(root)} sha256 "
          f"{B.file_sha(transfer_read_path(root))}")


# --- the command line ---------------------------------------------------------------------------------------------------------

def main(argv=None):
    from learn import board_build as BB

    ap = argparse.ArgumentParser(prog="learn.board_screen", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn, shard in (("draw", cmd_draw, False), ("ladder-check", cmd_ladder_check, False),
                            ("build", cmd_build, True), ("separate", cmd_separate, False),
                            ("answers", cmd_answers, False), ("carriers", cmd_carriers, False),
                            ("render", cmd_render, True), ("features", cmd_features, False),
                            ("records", cmd_records, False), ("read", cmd_read, False),
                            ("transfer-start", cmd_transfer_start, False), ("transfer", cmd_transfer, True),
                            ("transfer-records", cmd_transfer_records, False),
                            ("transfer-read", cmd_transfer_read, False)):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None, help="the data root (in a worktree: ~/ndsp-presets)")
        if shard:
            p.add_argument("--shard", type=BB.shard, required=True, help="k/n")
        if name == "draw":
            p.add_argument("--need", default=None, help="songs per class, e.g. clean=12,crunch=8 (default: the "
                                                         "declared 10 and 10; any other value is the orchestrator's call)")
            p.add_argument("--candidate-scope", choices=CANDIDATE_SCOPES, default="screen",
                           help="the label candidates' exclusions: every screen song's (default) or the song's own")
        p.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
