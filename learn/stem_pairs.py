"""brd-rebuild-2's training pairs (U1 of the rebuild-retrain plan; ledger `board` `phase_board_retrain`, its pure rules in
`learn/board_retrain.py`). A pair's input is the X-LANCE stem of a self-built mix; its target is the levelled DI window
(the board's DI form). Every exclusion and every P1-P4 check is a tested function (tests/test_stem_pairs.py).

    MAIN=$HOME/projects/neuraldsp-preset-generator/.venv/bin/python
    MSST=~/ndsp-presets/tools/msst-venv/bin/python
    $MAIN -m learn.stem_pairs pool   [--root R] [--smoke N]   # zero renders: windows, labels, backing sections
    $MAIN -m learn.stem_pairs plan   [--root R]               # zero renders: plan.json and leak.json (seeded)
    $MAIN -m learn.stem_pairs verify --stage pairs            # P1 (then seal phase_board_retrain_pairs)
    $MAIN -m learn.stem_pairs windows                         # zero renders: DI sections, levelled targets
    $MAIN -m learn.stem_pairs bank                            # zero renders: the backing sections' stems
    $MAIN -m learn.stem_pairs verify --stage inputs           # P2
    $MAIN -u -m learn.stem_pairs render --shard k/3           # renders: one render a pair, a render slot held
    $MAIN -m learn.stem_pairs verify --stage renders          # P3 (6 fresh re-renders)
    $MSST -u -m learn.stem_pairs build --device mps --order asc [--ready FILE]      # the first worker (R1)
    $MSST -u -m learn.stem_pairs build --device cpu --order desc --siblings FILE    # the sibling worker (R1)
    $MSST -m learn.stem_pairs verify --stage stems            # P4 (3 product-path checks) -> data.json

Every step is resumable (an item with its row is done) and writes its record last. A failed check writes STOPPED.json
and exits 2; every step refuses while it stands. `render` refuses unless origin/board's ledger holds
phase_board_retrain_pairs with plan.json's and leak.json's sha256 (the smoke root skips the seal and says so).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pathlib
import random
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_retrain as T  # noqa: E402  (stdlib at import)

SR = 48000
SEC_S, TRIM_S = 10.0, 0.25
N_SEC = int(SEC_S * SR)                       # 480,000: a render, a stem, a target
N_DI = int((SEC_S + TRIM_S) * SR)             # 492,000: the measured DI section (the render's input)
TRIM = int(TRIM_S * SR)
BANK_ACTIVE = B.ACTIVE                        # a backing section's halves both at least this active (no silent half)
SECTION_HOP_S = 10.0                          # backing sections on the session's 10-s grid
SMOKE_PAIRS_PER_WINDOW = 2                    # the smoke run: 2 pairs a window (6 windows -> 12 renders, 12 stems)
VOCAL_WORDS = ("vox", "vocal", "voc", "voice", "choir", "harm", "sing", "talk")
GUITAR_WORDS = ("gtr", "guitar", "elecg", "acg")
STEP_SCHEMA = {"pool": T.SCHEMAS["pool"], "plan": T.SCHEMAS["plan"], "leak": T.SCHEMAS["leak"]}
K3_JSON = "board-rebuild/d0/k3.json"          # D0's record of the October folds' bands (read, never written)
K3_EXTRA = ("Guitar-TECHS",)                  # the band outside K3 that trained every October fold


# --- small helpers (pure) ----------------------------------------------------------------------------------------------

def h12(key):
    """(Pure.) A 12-hex id of a private key (window or pair)."""
    return hashlib.sha256(str(key).encode()).hexdigest()[:12]


def sha_json(doc):
    """(Pure.) The sha256 of a JSON body as written (sorted keys, indent 1)."""
    return hashlib.sha256(dumps(doc).encode()).hexdigest()


def dumps(doc):
    return json.dumps(doc, indent=1, sort_keys=True, default=float) + "\n"


def parse_shard(s):
    """(Pure.) 'k/n' -> (k, n), 0 <= k < n."""
    k, n = (int(x) for x in str(s).split("/"))
    if not 0 <= k < n:
        raise SystemExit(f"shard {s}: need 0 <= k < n")
    return k, n


def mine(items, k, n):
    """(Pure.) Shard k of n: every n-th item from k, in order."""
    return [x for i, x in enumerate(items) if i % n == k]


def is_vocal(name):
    low = pathlib.PurePosixPath(name).stem.lower()
    return any(w in low for w in VOCAL_WORDS)


def is_guitar(name):
    low = pathlib.PurePosixPath(name).stem.lower()
    return any(w in low for w in GUITAR_WORDS)


def backing_stems(scan_row, non_musical):
    """(Pure.) A session's backing stems: the stem scan's passing non-guitar tracks, less vocals (by the scan's class
    and by name), guitars by name and non-musical tracks (click, talkback). scan_row: `cc_build.scan_rows_raw()`'s row.
    non_musical: a compiled regex (`verify_tracks.NON_MUSICAL`)."""
    out = []
    for f, v in sorted((scan_row or {}).get("stems", {}).items()):
        if not v.get("pass") or v.get("class") in ("vocal", "guitar"):
            continue
        if is_vocal(f) or is_guitar(f) or non_musical.search(f):
            continue
        out.append(f)
    return out


def session_key(source, key):
    """(Pure.) A session's key in the board's form ('<source>/<session folder>')."""
    return f"{source}/{key}"


# --- the stop record and the guards ------------------------------------------------------------------------------------

class Stopped(SystemExit):
    pass


def stopped_path(root):
    return pathlib.Path(root) / "STOPPED.json"


def refuse_if_stopped(root):
    p = stopped_path(root)
    if p.exists():
        raise SystemExit(f"{p} stands ({json.loads(p.read_text()).get('reason')}): every step refuses")


def stop(root, stage, reason, numbers):
    """Write STOPPED.json once (BRDT-stopped's pairs reason) and exit 2."""
    p = stopped_path(root)
    rec = {"schema": T.SCHEMAS["stop"], "code": T.STOP_CODE, "reason": T.STOP_REASONS[0], "stage": stage,
           "check": reason, "numbers": numbers, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    if not p.exists():
        write_atomic(p, dumps(rec))
    print(f"STOPPED ({stage}): {reason}", flush=True)
    raise Stopped(2)


def write_atomic(path, text):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".tmp{os.getpid()}")
    tmp.write_text(text)
    tmp.replace(path)


def save_array(path, a):
    """An array written atomically (numpy's own format; a temp name, then rename)."""
    import numpy as np

    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".tmp{os.getpid()}.npy")
    np.save(tmp, a)
    tmp.replace(path)


def disk_guard(root, stage):
    from learn import pretrain_set as PS

    if PS.free_gb() < B.DISK_GUARD_GB:
        print(f"DISK GUARD: free disk {PS.free_gb():.1f} GB, under {B.DISK_GUARD_GB:.0f} GB ({stage}); nothing deleted",
              flush=True)
        raise Stopped(3)


def load(path):
    return json.loads(pathlib.Path(path).read_text())


def rows_of(root, prefix):
    """Every JSON line of rows/<prefix>*.jsonl, by item id (a later line replaces an earlier one)."""
    out = {}
    for p in sorted((pathlib.Path(root) / "rows").glob(f"{prefix}*.jsonl")):
        for line in p.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                out[r["id"]] = r
    return out


def append_row(root, name, row):
    p = pathlib.Path(root) / "rows" / f"{name}.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f:
        f.write(json.dumps(row, sort_keys=True, default=float) + "\n")
        f.flush()
        os.fsync(f.fileno())


def paths(root):
    r = pathlib.Path(root)
    return {"pool": r / "pool.json", "plan": r / "plan.json", "leak": r / "leak.json", "measures": r / "measures.json",
            "windows": r / "windows", "bank": r / "bank", "renders": r / "renders", "stems": r / "stems",
            "claims": r / "claims", "checks": r / "checks", "data": r / "data.json",
            "calibration": r / "calibration.json", "windows_rec": r / "windows.json", "bank_rec": r / "bank.json",
            "p3_drops": r / "p3-drops.json"}


def merge_calibration(root, stage, numbers):
    p = paths(root)["calibration"]
    doc = load(p) if p.exists() else {"schema": T.SCHEMAS["calibration"], "stages": {}}
    doc["stages"][stage] = {**numbers, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    write_atomic(p, dumps(doc))


# --- the pool (zero renders) -------------------------------------------------------------------------------------------

def sealed_lists():
    """The sealed lists as `board.inventory` builds them (its code, unchanged), for DIs outside the board's pool too."""
    from learn import capture_labels as CL
    from learn import pipeline_fix as P
    from learn import pretrain_set as PS

    pf = P.out_dir()
    plan = load(pf / "ladder" / "ear" / "plan.json")
    sit2 = {p["unit"] for p in plan["sittings"]["2"]}
    fdraw = load(pf / "fs" / "fresh" / "draw.json")
    funits = load(pf / "fs" / "fresh" / "units.json")
    fresh = set(fdraw["rule"]["files"]) | set(fdraw.get("di_files") or []) | \
        {p["di"] for p in fdraw.get("parts") or [] if p.get("di")} | {u["di"] for u in funits["units"].values()}
    inv = load(PS.INVENTORY)
    if not {"Adam Buckley", "The Maybe Next Years"} <= set(CL.HELD_BANDS):
        raise SystemExit("NS's bands are no longer capture_labels.HELD_BANDS': the NS list is stale")
    return {"ladder-ear sitting 2": sit2, "route-3 fresh draw": fresh, "V-real": set(P.VREAL_BANDS),
            "reserve": set(PS.stage_f_dis(inv)),
            "NS": {"bands": {"Adam Buckley", "The Maybe Next Years"}, "sessions": set(P.NS_SESSIONS)}}


def unit_di(unit):
    """(Pure.) A unit key's DI file ('<DI>@<start>#<amp track>' -> '<DI>')."""
    return str(unit).split("@", 1)[0]


def exclusion_sets(pool_units, lists, lender_sessions, sealed_pool=()):
    """(Pure.) `board_retrain.di_out`'s sets. pool_units: `board.draw_pool`'s eligible units; lists: `sealed_lists()`;
    lender_sessions: every lender session of the board's pool, the board's draw and the screen's draw; sealed_pool: the
    board inventory's units on a sealed list. A sealed unit's DI file is sealed whole (a unit on ladder-ear sitting 2
    included), as the N2 count read it."""
    return {"eligible": {u["cluster"] for u in pool_units},
            "sealed_dis": set(lists["route-3 fresh draw"]) | set(lists["reserve"]) |
            {u["di"] for u in sealed_pool} | {unit_di(u) for u in lists["ladder-ear sitting 2"]},
            "sealed_units": set(lists["ladder-ear sitting 2"]),
            "sealed_bands": set(lists["V-real"]) | set(lists["NS"]["bands"]),
            "sealed_sessions": set(lists["NS"]["sessions"]),
            "lender_sessions": set(lender_sessions)}


def board_lenders(drawn, units, lends):
    """(Pure.) The lender sessions every training DI and backing stays clear of (every stored lender, the heavy ones
    included), and the bands of the lenders the board can use (the drawn songs' and the eligible units'), which must
    be LENDER_BANDS. -> (sessions, bands)."""
    sessions = {s["lender"]["session"] for s in drawn} | {ld["session"] for ld in lends.values()}
    bands = {s["lender"]["band"] for s in drawn} | {u["lender"]["band"] for u in units}
    return sessions, bands


def draws(data=None):
    """The board's and the screen's draw.json songs (read only: DI files, players, lenders, truth labels)."""
    from learn import board_search as S

    out = []
    for root, which in ((B.board_root(data), "board"), (S.screen_root(data), "screen")):
        d = load(pathlib.Path(root) / "draw.json")
        out += [dict(s, which=which) for s in d["songs"]]
    return out


def goat_measures(cache_path, items=None):
    """Each GOAT item's DI measures (`clean_di.measure_di` on its own mains vote, as `pipeline_fix.cmd_goat_sections`
    measures one), read from the local GOAT zip in place; cached by item (resumable). -> {item: {player, tuning,
    track, rows}}."""
    import io
    import zipfile

    import soundfile as sf

    from learn import clean_di as CD
    from learn import pipeline_fix as P

    cache = load(cache_path) if pathlib.Path(cache_path).exists() else {}
    with zipfile.ZipFile(P.GOAT_ZIP) as z:
        meta = P.goat_items_from(z)
        todo = [m for m in meta if m["item"] not in cache and (items is None or m["item"] in items)]
        for j, m in enumerate(todo):
            x, sr = sf.read(io.BytesIO(z.read(P.goat_member(m["item"], m["di_audio_path"]))), dtype="float64",
                            always_2d=True)
            x = x.mean(1)
            f, fs = CD.floor_spectrum(CD.resample(x, sr, CD.SR))
            votes = {k: [v] for k, v in ({mm: CD.line_count(f, fs, mm) for mm in CD.MAINS} if fs is not None
                                         else {}).items()}
            track, rows = CD.measure_di(x, sr, CD.session_mains(votes))
            cache[m["item"]] = {"player": m["player"], "tuning": m["tuning_class"], "track": track, "rows": rows,
                                "native_sr": sr}
            if j % 20 == 19:
                write_atomic(cache_path, json.dumps(cache))
        write_atomic(cache_path, json.dumps(cache))
    return cache, {m["item"]: m for m in meta}


def goat_windows(measures, meta, excl, flags):
    """(Pure apart from `flags`.) Every GOAT item's passing windows by group, and the out reasons. -> ({group: {di:
    {"item", "player", "band", "session", "starts"}}}, {reason: count})."""
    groups = {g: {} for g in T.GOAT_GROUPS}
    left = {}
    for item, rec in sorted(measures.items()):
        player = rec["player"]
        g = next((k for k, v in T.GOAT_GROUPS.items() if player in v), None)
        di = f"goat/{item}"
        why = "player 3 (one item, near full scale)" if g is None else \
            T.goat_item_out({"tuning_class": rec["tuning"], "player": player}, rec["track"], di, excl)
        starts = [] if why else T.passing_windows(rec["rows"], rec["track"], flags)
        dur = rec["track"]["seconds"]
        starts = [s for s in starts if s - TRIM_S >= 0 and s + SEC_S <= dur]
        if not why and not starts:
            why = "no passing window"
        if why:
            left[why] = left.get(why, 0) + 1
            continue
        groups[g][di] = {"item": item, "player": f"GOAT {player}", "band": f"GOAT {player}", "session": di,
                         "starts": starts, "kind": "goat"}
    return groups, dict(sorted(left.items()))


def cc_windows(verdicts, candidates, excl, di_scope):
    """(Pure.) Group two's non-GOAT DIs (CC_RULE): D_CC's training DIs (verdict trains True) less every exclusion; their
    windows are `cc_build.candidates`' sections with no reason against them. verdicts: {di: verdict}; candidates:
    {section id: row}; di_scope: {di: verdict} of the DI-scope page (a DI not kept refuses). -> ({di: rec}, left)."""
    out, left = {}, {}
    for di, v in sorted(verdicts.items()):
        if not v.get("trains"):
            continue
        band = v["band"]
        session = di.rsplit("/", 1)[0]
        why = T.di_out(di, band, session, excl)
        if why is None and di_scope.get(di) not in (None, "keep"):
            why = "DI scope not kept"
        starts = sorted(float(sid.rsplit("@", 1)[1]) for sid, r in candidates.items()
                        if r["di"] == di and r["why"] is None)
        if why is None and not starts:
            why = "no candidate section"
        if why:
            left[why] = left.get(why, 0) + 1
            continue
        out[di] = {"item": None, "player": None, "band": band, "session": session, "starts": starts, "kind": "cc",
                   "path": v["path"]}
    return out, dict(sorted(left.items()))


def window_list(groups, seed=T.PAIR_SEED, smoke=None):
    """(Pure.) Every window as a record, group one capped (`board_retrain.cap_windows`), in id order; with `smoke`, a
    seeded pick of that many windows, half from each group. -> [{"id", "group", "di", "start_s", ...}]."""
    out = []
    for g, dis in sorted(groups.items()):
        by = {di: r["starts"] for di, r in dis.items()}
        if g == "one":
            by = T.cap_windows(by, T.GROUP_ONE_PER_ITEM, T.GROUP_ONE_MAX, seed)
        for di, starts in sorted(by.items()):
            r = dis[di]
            for s in starts:
                key = f"{g}|{di}@{float(s):.1f}"
                out.append({"id": h12(key), "key": key, "group": g, "di": di, "start_s": float(s),
                            **{k: r[k] for k in ("item", "player", "band", "session", "kind")},
                            **({"path": r["path"]} if r.get("path") else {})})
    out.sort(key=lambda w: (w["group"], w["id"]))
    if smoke:
        pick = []
        for g in sorted(groups):
            ws = [w for w in out if w["group"] == g]
            pick += random.Random(f"{seed}|smoke|{g}").sample(ws, min(len(ws), (smoke + 1) // 2 if g == "one"
                                                                     else smoke // 2))
        out = sorted(pick, key=lambda w: (w["group"], w["id"]))
    return out


def label_pool(lab, info, board_keys, sealed_units, board_dis=frozenset()):
    """(Pure apart from `board.time_effects_on`.) The training presets (LABEL_RULE): stored labels the board can never
    draw as truths, of a known class, on the board's amps, no time effect, not of a unit on a sealed list. lab:
    `ladder_ear.labels`; info: {unit: pool record}; board_keys: the board's drawable (unit, amp) keys. -> ([label], left)."""
    out, left = [], {}
    for (u, amp), lb in sorted(lab.items()):
        i = info.get(u)
        rec = {"unit": u, "amp": amp, "settings": lb["settings"], "cls": (i or {}).get("cls")}
        why = T.label_out(rec, i, board_keys)
        if why is None and i is not None and i.get("set") in B.SETS and not (rec["cls"] == "crunch" and
                                                                           not i.get("mild")):
            why = "neither a capture set's label nor a crunch label above its set's median drive"
        if why is None and u in sealed_units:
            why = "a label of a unit on a sealed list"
        if why is None and ((i or {}).get("band") in T.BOARD_WHOLE or (i or {}).get("who") in T.BOARD_WHOLE):
            why = "a label of a board band (review A, A2)"
        if why is None and (i or {}).get("set") in B.SETS and ((i or {}).get("cluster") in board_dis or
                                                               unit_di(u) in board_dis):
            why = "a GOAT, BKS or panel label on a board DI file (review A, A2, as scoped)"   # capture labels stay
        if why is None and (i or {}).get("cluster") is None:
            why = "no DI file recorded"
        if why:
            left[why] = left.get(why, 0) + 1
            continue
        out.append({"unit": u, "amp": amp, "cls": rec["cls"], "cluster": i["cluster"], "key": lb["output_key"],
                    "sha": lb["sha"], "source": "c2r" if lb["which"] else "c2"})
    return out, dict(sorted(left.items()))


def section_activity(tracks_mono, active=BANK_ACTIVE):
    """A backing section's half activity (`ear_vreal.activity` on the summed mono). tracks_mono: [n] arrays."""
    import numpy as np

    from learn import ear_vreal as E

    mid = np.sum(np.stack(tracks_mono, 0), 0) if tracks_mono else np.zeros(N_SEC)
    if not np.any(mid):
        return {"A": 0.0, "B": 0.0}
    return E.activity(np.asarray(mid, np.float64))


def backing_sections(group, sessions, scan_rows, non_musical, k3_bands):
    """Each group's backing sessions (BACKING_RULE) and their active 10-s sections (zero renders: the stems read).
    -> ({session key: {"band", "dir", "stems", "sections": [start_s]}}, left)."""
    import soundfile as sf

    from learn import cc_pool as CP
    from learn import sep_s0 as S0

    out, left = {}, {}
    for band in T.BACKING_BANDS[group]:
        if band in k3_bands:
            raise SystemExit(f"backing band {band} trained an October fold: the backing rule is broken")
        keys = [k for k, (src, b, _, _) in CP.RELEASED.items() if b == band]
        if not keys:
            left[f"{band}: no released session"] = 1
            continue
        for k in keys:
            src, _, _, tdir = CP.RELEASED[k]
            sd = CP.REFS / tdir
            stems = backing_stems(scan_rows.get(str(sd)), non_musical)
            if not stems:
                left[f"{band}: no passing non-vocal stem"] = left.get(f"{band}: no passing non-vocal stem", 0) + 1
                continue
            dur = min(sf.info(str(sd / f)).duration for f in stems)
            secs = []
            s = 0.0
            sk = session_key(src, k)
            while s + SEC_S <= dur:
                arr, _ = bank_section({"sid": h12(f"{sk}@{s:.1f}"), "dir": str(sd), "stems": stems, "start_s": s})
                act = bank_activity(arr)                  # the bank's own panned mix (the orchestrator's call)
                if min(act["A"], act["B"]) >= BANK_ACTIVE:
                    secs.append(s)
                s += SECTION_HOP_S
            if not secs:
                left[f"{band}: no active section"] = 1
                continue
            out[session_key(src, k)] = {"band": band, "dir": str(sd), "stems": stems, "sections": secs}
    return out, left


def k3_bands(data=None):
    d = load(pathlib.Path(data or B.DATA).expanduser() / K3_JSON)
    return set(d["fold_of_band"]) | set(K3_EXTRA)


def cmd_pool(args):
    """The pool (zero renders): GOAT's windows (measured from the zip, cached), group two's non-GOAT DIs, the labels and
    the backing sections, every exclusion counted. -> pool.json."""
    import argparse as AP

    from learn import cc_build as CB
    from learn import clean_di as CD
    from learn import full_controls_c3r as R
    from learn import ladder_ear as LE
    from learn import pipeline_fix as P
    from learn import preset_ladder as L
    from learn import verify_tracks as V

    root = pathlib.Path(args.root)
    refuse_if_stopped(root)
    root.mkdir(parents=True, exist_ok=True)
    pth = paths(root)
    pool, labels, lends, info = B.inventory()
    units, _, _ = B.draw_pool(pool, labels, lends)
    lists = sealed_lists()
    dr = draws(args.data)
    lenders, lender_bands = board_lenders(dr, units, lends)
    extra = sorted(b for b in lender_bands if b not in T.LENDER_BANDS)
    if extra:
        raise SystemExit(f"lender bands {extra} are not board_retrain.LENDER_BANDS': the declaration is stale")
    excl = exclusion_sets(units, lists, lenders, [u for u in pool if u["sealed"]])
    songs_di = {s["cluster"] for s in dr}
    if not songs_di <= excl["eligible"]:
        raise SystemExit(f"drawn songs outside the eligible pool: {len(songs_di - excl['eligible'])} (the superset "
                         "claim fails)")
    meas, meta = goat_measures(pth["measures"])
    groups, goat_left = goat_windows(meas, meta, excl, CD.section_flags)
    a = AP.Namespace(out=None, smoke=False)
    ver = CB._ver(a)
    _, _, _, _, cands = CB.candidates(a)
    dv = load(P.out_dir() / "di-scope" / "verdicts.json")["verdicts"]
    cc, cc_left = cc_windows(ver, cands, excl, dv)
    groups["two"].update(cc)
    st = R.state()
    lab = LE.labels(st)
    pinfo = {u["unit"]: u for u in pool}
    board_keys = {(lb["unit"], lb["amp"]) for lb in labels}
    sealed_units = {u["unit"] for u in pool if u["sealed"]}
    labs, lab_left = label_pool(lab, pinfo, board_keys, sealed_units, excl["eligible"] | songs_di)
    scan = CB.scan_rows_raw()
    k3 = k3_bands(args.data)
    backs, back_left = {}, {}
    for g in T.GOAT_GROUPS:
        backs[g], back_left[g] = backing_sections(g, None, scan, V.NON_MUSICAL, k3)
    wins = window_list(groups, smoke=args.smoke)
    measure_windows(root, wins)                                 # the level screen at the pool step
    wins, level_dropped = level_drops(wins, rows_of(root, "windows"))
    doc = {"schema": T.SCHEMAS["pool"], "seed": T.PAIR_SEED, "smoke": args.smoke, "bank_check": BANK_CHECK,
           "counts": {"windows": {g: sum(w["group"] == g for w in wins) for g in T.GOAT_GROUPS},
                      "windows_uncapped": {g: sum(len(r["starts"]) for r in groups[g].values()) for g in groups},
                      "dis": {g: len(groups[g]) for g in groups}, "labels": len(labs),
                      "labels_by": {f"{c}|{amp}": sum(lb["cls"] == c and lb["amp"] == amp for lb in labs)
                                    for c in B.CLASSES for amp in B.AMPS},
                      "backing_sessions": {g: len(backs[g]) for g in backs},
                      "backing_sections": {g: sum(len(v["sections"]) for v in backs[g].values()) for g in backs}},
           "left_out": {"goat": goat_left, "cc": cc_left, "labels": lab_left, "backings": back_left,
                        "window_level": {g: sum(d["group"] == g for d in level_dropped) for g in T.GOAT_GROUPS}},
           "dropped_windows": level_dropped,
           "exclusions": {k: sorted(v) for k, v in excl.items()}, "k3_bands": sorted(k3),
           "windows": wins, "labels": labs, "backings": backs, "inventory_c3r_sha256": info["c3r_sha256"],
           "measures_sha256": B.file_sha(pth["measures"]), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    write_atomic(pth["pool"], dumps(doc))
    print(f"POOL DONE: {json.dumps(doc['counts'])}", flush=True)


# --- the plan and the leak table (zero renders) -------------------------------------------------------------------------

def pair_draws(w, k, labels, sections, per_window, seed=T.PAIR_SEED):
    """(Pure.) One window's pairs: amps cycled a third each over the window's pairs (seeded order), the class crunch at
    LABEL_SHARES (seeded per pair), a label of that class and amp from another DI file, a backing section not of the
    window's own session or band (amendment 6), the mix draws (MIX). labels: [label]; sections: [{"sid", "session",
    "band", "start_s"}]. -> [pair] (k of them)."""
    rng_w = random.Random(f"{seed}|amps|{w['id']}")
    amps = [B.AMPS[i % len(B.AMPS)] for i in range(per_window)]
    rng_w.shuffle(amps)
    out = []
    for j in range(k):
        pid = h12(f"{w['key']}#{j}")
        rng = random.Random(f"{seed}|pair|{pid}")
        cls = "crunch" if rng.random() < T.LABEL_SHARES["crunch"] else "clean"
        amp = amps[j % len(amps)]
        fit = [lb for lb in labels if lb["cls"] == cls and lb["amp"] == amp and lb["cluster"] != w["di"]]
        if not fit:
            cls = "clean" if cls == "crunch" else "crunch"
            fit = [lb for lb in labels if lb["cls"] == cls and lb["amp"] == amp and lb["cluster"] != w["di"]]
        if not fit:
            raise SystemExit(f"no label of {amp} for window {w['id']}")
        lb = rng.choice(fit)
        secs = [s for s in sections if T.backing_out(w, s) is None]
        if not secs:
            raise SystemExit(f"no backing section outside window {w['id']}'s own session")
        sec = rng.choice(secs)
        out.append({"id": pid, "window": w["id"], "group": w["group"],
                    "net": next(n for n, v in T.GROUP_OF_NET.items() if v["trains_on"] == w["group"]),
                    "label": {k_: lb[k_] for k_ in ("unit", "amp", "cls", "key", "sha", "cluster")},
                    "backing": {k_: sec[k_] for k_ in ("sid", "session", "band", "start_s")},
                    "g2r_db": rng.uniform(*T.MIX["g2r_db"]), "mid_lufs": rng.uniform(*T.MIX["mid_lufs"]),
                    "mastered": rng.random() < T.MIX["master_p"], "pan": rng.uniform(*T.MIX["pan"])})
    return out


def section_list(backs):
    """(Pure.) {group: [{"sid", "session", "band", "start_s"}]} from pool.json's backings."""
    out = {}
    for g, ss in backs.items():
        out[g] = [{"sid": h12(f"{sk}@{s:.1f}"), "session": sk, "band": r["band"], "start_s": float(s)}
                  for sk, r in sorted(ss.items()) for s in r["sections"]]
    return out


def make_plan(pool):
    """(Pure apart from the seeded draws.) plan.json's body from pool.json: every window's pairs (PER_WINDOW, or the
    smoke run's 2), seeded."""
    secs = section_list(pool["backings"])
    pairs = []
    for w in pool["windows"]:
        per = T.PER_WINDOW[w["group"]]
        k = SMOKE_PAIRS_PER_WINDOW if pool.get("smoke") else per
        pairs += pair_draws(w, k, pool["labels"], secs[w["group"]], per)
    return {"schema": T.SCHEMAS["plan"], "seed": T.PAIR_SEED, "smoke": pool.get("smoke"),
            "pool_sha256": sha_json(pool), "windows": pool["windows"],
            "sections": {s["sid"]: {**s, "group": g, "dir": pool["backings"][g][s["session"]]["dir"],
                                    "stems": pool["backings"][g][s["session"]]["stems"]}
                         for g, ss in secs.items() for s in ss},
            "pairs": pairs, "counts": {"pairs": {g: sum(p["group"] == g for p in pairs) for g in T.GOAT_GROUPS},
                                       "windows": {g: sum(w["group"] == g for w in pool["windows"])
                                                   for g in T.GOAT_GROUPS}}}


def song_rows(drawn, pool_units):
    """(Pure.) The leak table's songs: the board's and the screen's drawn songs and every eligible-pool unit, each with
    the net that rebuilds it (ASSIGN_RULE)."""
    out = []
    for s in drawn:
        player = s["group"] if str(s["group"]).startswith("GOAT ") else None
        out.append({"tag": s["tag"], "which": s["which"], "net": T.net_for(player), "di": s["cluster"],
                    "session": s["group"] if player is None else s["cluster"], "player": player,
                    "lender_session": s["lender"]["session"], "label": s["label"]["key"]})
    for u in pool_units:
        player = u["group"] if str(u["group"]).startswith("GOAT ") else None
        out.append({"tag": h12(u["unit"]), "which": "eligible pool", "net": T.net_for(player), "di": u["cluster"],
                    "session": u["group"] if player is None else u["cluster"], "player": player,
                    "lender_session": (u.get("lender") or {}).get("session"), "label": None})
    return out


def train_rows(plan):
    """(Pure.) The leak table's training rows, one per pair."""
    wins = {w["id"]: w for w in plan["windows"]}
    out = []
    for p in plan["pairs"]:
        w = wins[p["window"]]
        out.append({"pair": p["id"], "net": p["net"], "di": w["di"], "session": w["session"], "player": w["player"],
                    "band": w["band"], "label": p["label"]["key"], "backing_session": p["backing"]["session"],
                    "backing_band": p["backing"]["band"]})
    return out


def leak_doc(plan, songs):
    """(Pure.) leak.json's body: the hits (any stops the run), the selection rows (stated), the counts."""
    rows = train_rows(plan)
    hits = T.leak_hits(songs, rows)
    return {"schema": T.SCHEMAS["leak"], "plan_pairs": len(rows), "songs": len(songs),
            "songs_by": {w: sum(s["which"] == w for s in songs) for w in ("board", "screen", "eligible pool")},
            "nets_by_song": {n: sum(s["net"] == n for s in songs if s["which"] != "eligible pool") for n in T.NETS},
            "hits": hits, "selection": T.selection_rows(), "kinds": list(T.LEAK_KINDS), "rule": T.LEAK_RULE}


def cmd_plan(args):
    root = pathlib.Path(args.root)
    refuse_if_stopped(root)
    pth = paths(root)
    pool = load(pth["pool"])
    plan = make_plan(pool)
    poolu, labels, lends, _ = B.inventory()
    units, _, _ = B.draw_pool(poolu, labels, lends)
    songs = song_rows(draws(args.data), units)
    leak = leak_doc(plan, songs)
    write_atomic(pth["plan"], dumps(plan))
    write_atomic(pth["leak"], dumps(leak))
    print(f"PLAN DONE: {json.dumps(plan['counts'])}; leak hits {len(leak['hits'])}; plan {B.file_sha(pth['plan'])[:12]}, "
          f"leak {B.file_sha(pth['leak'])[:12]}", flush=True)


# --- P1 ---------------------------------------------------------------------------------------------------------------

def p1_problems(pool, plan, leak, replan_sha, plan_sha, smoke=False):
    """(Pure.) P1's failures (the plan's section 4 with the review's amendments): the window minimums (not on the smoke
    run), the labels (at least 150, crunch reachable on every amp), at least 3 backing sessions a group, the leak table
    clear (selection rows aside), the plan re-derived to the same sha256."""
    out = []
    c = pool["counts"]
    if not smoke:
        for g, m in T.MIN_WINDOWS.items():
            if c["windows"][g] < m:
                out.append(f"group {g}: {c['windows'][g]} windows, under {m}")
    if c["labels"] < T.MIN_LABELS:
        out.append(f"{c['labels']} labels, under {T.MIN_LABELS}")
    for amp in B.AMPS:
        if not c["labels_by"].get(f"crunch|{amp}"):
            out.append(f"no crunch label on {amp}")
    for g, n in c["backing_sessions"].items():
        if n < T.MIN_BACKING_SESSIONS:
            out.append(f"group {g}: {n} backing sessions, under {T.MIN_BACKING_SESSIONS}")
    if leak["hits"]:
        out.append(f"leak table: {len(leak['hits'])} hits ({sorted({h['kind'] for h in leak['hits']})})")
    if replan_sha != plan_sha:
        out.append(f"plan.json re-derives to {replan_sha[:12]}, not {plan_sha[:12]}")
    return out


# --- the windows and the bank (zero renders) ---------------------------------------------------------------------------

def cut_goat(x, sr, start_s):
    """(Pure apart from the resampler.) A GOAT DI section as cmd_goat_sections cuts one: start - 0.25 s to start + 10 s
    at the native rate, resampled to 48 kHz, N_DI samples."""
    from learn import clean_di as CD

    lo, hi = max(0, int(round((start_s - TRIM_S) * sr))), int(round((start_s + SEC_S) * sr))
    d = CD.resample(x[lo:hi], sr, SR)[:N_DI]
    if len(d) < N_DI:
        raise SystemExit(f"the window at {start_s} runs past the DI's end")
    return d


def window_target_problems(di32, lufs):
    """(Pure.) P2 on one window: finite, N_DI samples, -22.9 LUFS within 0.1 on the measured section."""
    import numpy as np

    out = []
    if len(di32) != N_DI:
        out.append(f"{len(di32)} samples, not {N_DI}")
    if not np.isfinite(di32).all():
        out.append("not finite")
    if not (isinstance(lufs, float) and abs(lufs - T.P2["lufs"]) <= T.P2["lufs_tol"] + 1e-9):
        out.append(f"{lufs} LUFS, not {T.P2['lufs']} +- {T.P2['lufs_tol']}")
    return out


def cmd_windows(args):
    """Each window's DI section cut and levelled (song_bank.measure, the board's DI form) -> windows/<id> arrays and
    rows; windows.json last."""
    import io
    import zipfile

    import numpy as np
    import soundfile as sf

    from learn import pipeline_fix as P
    from learn import pretrain_set as PS
    from learn import song_aug as SA
    from learn import song_bank as SB

    root = pathlib.Path(args.root)
    refuse_if_stopped(root)
    pth = paths(root)
    plan = load(pth["plan"])
    measure_windows(root, plan["windows"])
    rows = rows_of(root, "windows")
    write_atomic(pth["windows_rec"], dumps({"schema": T.SCHEMAS["windows"], "rows": rows,
                                            "time": time.strftime("%Y-%m-%d %H:%M:%S")}))
    print(f"WINDOWS DONE: {len(rows)} of {len(plan['windows'])}", flush=True)


def measure_windows(root, wins):
    """Each window's DI section cut and levelled (song_bank.measure, the board's DI form) -> windows/<id> arrays and
    rows (resumable: a window with a row is done). The pool step runs it on its windows so the level misses leave the
    pool before the plan (the orchestrator's call, 2026-12-02); `windows` then finds every row done."""
    import io
    import zipfile

    import numpy as np
    import soundfile as sf

    from learn import pipeline_fix as P
    from learn import pretrain_set as PS
    from learn import song_aug as SA
    from learn import song_bank as SB

    pth = paths(root)
    done = rows_of(root, "windows")
    todo = [w for w in wins if w["id"] not in done]
    zf = zipfile.ZipFile(P.GOAT_ZIP) if any(w["kind"] == "goat" for w in todo) else None
    meta = {m["item"]: m for m in P.goat_items_from(zf)} if zf else {}
    cache = {}
    for w in todo:
        disk_guard(root, "windows")
        wav = pth["windows"] / f"{w['id']}.wav"
        if w["kind"] == "goat":
            if w["item"] not in cache:
                cache.clear()
                x, sr = sf.read(io.BytesIO(zf.read(P.goat_member(w["item"], meta[w["item"]]["di_audio_path"]))),
                                dtype="float64", always_2d=True)
                cache[w["item"]] = (x.mean(1), sr)
            x, sr = cache[w["item"]]
            d = cut_goat(x, sr, w["start_s"])
            wav.parent.mkdir(parents=True, exist_ok=True)
            sf.write(str(wav), d.astype(np.float32), SR, subtype="FLOAT")
            sec = PS.section_audio(str(wav), TRIM_S)                       # the board's read of a cut section
        else:
            sec = PS.section_audio(w["path"], w["start_s"])
        di32 = np.asarray(SB.measure(sec), np.float32)
        lufs = float(SA.lufs(np.asarray(di32, np.float64)))
        save_array(pth["windows"] / f"{w['id']}.npy", di32)
        append_row(root, "windows", {"id": w["id"], "lufs": lufs, "lufs_trimmed": float(SA.lufs(
            np.asarray(di32[TRIM:TRIM + N_SEC], np.float64))), "sha256": B.file_sha(pth["windows"] / f"{w['id']}.npy"),
            "problems": window_target_problems(di32, lufs)})


def level_drops(wins, rows):
    """(Pure.) The pool's level screen (the orchestrator's call, 2026-12-02): a window whose measured section misses
    P2's -22.9 LUFS +- 0.1 (`window_target_problems`, the rule as declared) leaves the pool and is counted; the likely
    cause is song_bank.measure's +-15 dB clip (the measure-step clip fault). rows: {id: windows row}.
    -> (kept windows, [{"id", "group", "lufs", "problems"}])."""
    kept, dropped = [], []
    for w in wins:
        r = rows.get(w["id"])
        if r is None:
            raise SystemExit(f"window {w['id']} has no measured row: the pool's level screen is incomplete")
        if r["problems"]:
            dropped.append({"id": w["id"], "group": w["group"], "lufs": r["lufs"], "problems": r["problems"]})
        else:
            kept.append(w)
    return kept, dropped


# How a backing section's activity is read (the flow audit's D2). BANK_ACTIVITY, `ear_vreal.activity` alone, counts the
# frames within 25 dB of the crop's own loudest one, so digital silence reads as all active. BANK_SOUNDING reads a crop
# whose loudest frame is under BANK_FLOOR_DB as not active at all (the stored sections: silence, or -26 dBFS and over).
# A new pool.json or draw.json names its check; one that names none was made under BANK_ACTIVITY and keeps it.
BANK_ACTIVITY, BANK_SOUNDING = "activity", "sounding"
BANK_CHECK = BANK_SOUNDING
BANK_FLOOR_DB = -70.0


def bank_check_of(doc):
    """(Pure.) The bank check a pool.json or draw.json names."""
    v = doc.get("bank_check", BANK_ACTIVITY)
    if v not in (BANK_ACTIVITY, BANK_SOUNDING):
        raise SystemExit(f"{v!r} is not a bank check")
    return v


def bank_activity(arr, check=BANK_CHECK):
    """A backing section's half activity on its mid, exactly as `bank` checks it (`ear_vreal.activity`, by `check`)."""
    import numpy as np

    from learn import ear_vreal as E

    a = np.asarray(arr, np.float64)
    mid = (a[:, 0] + a[:, 1]) / 2
    act = E.activity(mid)
    if check == BANK_SOUNDING:
        fr = int(0.1 * SR)                                                  # `activity`'s frames
        rms = [float(np.sqrt(np.mean(mid[i:i + fr] ** 2))) for i in range(0, len(mid) - fr, fr)]
        if max(rms) < 10 ** (BANK_FLOOR_DB / 20):
            return {h: 0.0 for h in act}
    return act


def bank_problems(arr, stems, act):
    """(Pure.) P2 on one backing section: finite, N_SEC x 2, both halves active, no guitar or vocal stem by name."""
    import numpy as np

    out = []
    if arr.shape != (N_SEC, 2):
        out.append(f"shape {arr.shape}")
    if not np.isfinite(arr).all():
        out.append("not finite")
    if min(act.get("A", 0.0), act.get("B", 0.0)) < BANK_ACTIVE:
        out.append(f"a half under {BANK_ACTIVE} active ({act})")
    bad = [s for s in stems if is_vocal(s) or is_guitar(s)]
    if bad:
        out.append(f"a guitar or vocal stem: {bad}")
    return out


def bank_section(sec, rng_seed=T.PAIR_SEED):
    """One backing section's stereo stems (`preset_ladder.assemble` with no target: each mono stem panned by
    `sep_s0.backing_pan`, seeded by the section). -> ([N_SEC, 2] float64, pans)."""
    import numpy as np

    from learn import preset_ladder as L
    from learn import sep_s0 as S0

    sd = pathlib.Path(sec["dir"])
    tracks = [(f, *S0.load_track(sd / f, sec["start_s"], SR)) for f in sec["stems"]]
    z = np.zeros(N_SEC)
    parts = L.assemble(z, z, tracks, set(), {"target": [0.0], "others": 0.0},
                       random.Random(f"{rng_seed}|bank|{sec['sid']}"), N_SEC)
    return np.stack([parts["s"][0], parts["s"][1]], 1), parts["pans"]


def cmd_bank(args):
    import numpy as np

    from learn import ear_vreal as E

    root = pathlib.Path(args.root)
    refuse_if_stopped(root)
    pth = paths(root)
    plan, check = load(pth["plan"]), bank_check_of(load(pth["pool"]))
    used = sorted({p["backing"]["sid"] for p in plan["pairs"]})
    done = rows_of(root, "bank")
    for sid in used:
        if sid in done:
            continue
        disk_guard(root, "bank")
        sec = plan["sections"][sid]
        arr, pans = bank_section(sec)
        act = bank_activity(arr, check)
        save_array(pth["bank"] / f"{sid}.npy", arr.astype(np.float32))
        append_row(root, "bank", {"id": sid, "activity": act, "pans": pans,
                                  "sha256": B.file_sha(pth["bank"] / f"{sid}.npy"),
                                  "problems": bank_problems(arr, sec["stems"], act)})
    rows = rows_of(root, "bank")
    write_atomic(pth["bank_rec"], dumps({"schema": T.SCHEMAS["bank"], "rows": rows,
                                         "time": time.strftime("%Y-%m-%d %H:%M:%S")}))
    print(f"BANK DONE: {len(rows)} of {len(used)} sections", flush=True)


def p2_problems(plan, win_rows, bank_rows):
    """(Pure.) P2: every window and every used backing section done and clean."""
    out = []
    for w in plan["windows"]:
        r = win_rows.get(w["id"])
        if r is None:
            out.append(f"window {w['id']}: not done")
        elif r["problems"]:
            out.append(f"window {w['id']}: {r['problems']}")
    for sid in sorted({p["backing"]["sid"] for p in plan["pairs"]}):
        r = bank_rows.get(sid)
        if r is None:
            out.append(f"section {sid}: not done")
        elif r["problems"]:
            out.append(f"section {sid}: {r['problems']}")
    return out


# --- the renders ---------------------------------------------------------------------------------------------------------

def render_refusal(doc):
    """(Pure apart from `board.time_effects_on`.) A label with a time effect on refuses (RENDER_RULE)."""
    on = B.time_effects_on(doc["settings"])
    return f"a time effect on: {on}" if on else None


def labels_by_key():
    from learn import full_controls_c3r as R
    from learn import ladder_ear as LE

    return {lb["output_key"]: lb for lb in LE.labels(R.state()).values()}


def seal_check(root, smoke):
    """`render` refuses unless origin/board's ledger holds phase_board_retrain_pairs with plan.json's and leak.json's
    sha256 (the smoke root skips it and says so)."""
    pth = paths(root)
    if smoke:
        print("SEAL: the smoke root is not sealed (the review's amendment 3: a scratch root)", flush=True)
        return
    e = B.require_seal(T.KEY_PAIRS, pth["plan"], field="plan_sha256")
    why = B.seal_refusal(e, T.KEY_PAIRS, B.file_sha(pth["leak"]), field="leak_sha256")
    if why:
        raise SystemExit(why)


def cmd_render(args):
    """One shard of the renders: each pair's preset through its window's measured DI section (`board.render_preset`,
    fresh and primed in its own process), a render slot held (`local_objective._wait_cap`)."""
    import numpy as np

    from learn import local_objective as LO

    root = pathlib.Path(args.root)
    refuse_if_stopped(root)
    pth = paths(root)
    plan = load(pth["plan"])
    seal_check(root, plan.get("smoke"))
    k, n = parse_shard(args.shard)
    done = rows_of(root, "render")
    todo = [p for p in mine(plan["pairs"], k, n) if p["id"] not in done]
    if not todo:
        print(f"RENDER {k}/{n}: nothing to do", flush=True)
        return
    labs = labels_by_key()
    LO._wait_cap()
    t0 = time.time()
    for j, p in enumerate(todo):
        disk_guard(root, "render")
        lb = labs.get(p["label"]["key"])
        row = {"id": p["id"], "shard": f"{k}/{n}"}
        if lb is None or lb["sha"] != p["label"]["sha"]:
            row["refused"] = "the label is not the planned one (key or sha changed)"
        else:
            doc = B.preset_doc(lb["select"], lb["settings"])
            why = render_refusal(doc)
            if why:
                row["refused"] = why
            else:
                di32 = np.load(pth["windows"] / f"{p['window']}.npy")
                y, pre = B.render_preset(di32, doc)
                if len(y) != N_SEC or not np.isfinite(y).all() or not np.any(y):
                    row["refused"] = f"the render is not {N_SEC} finite, non-silent samples"
                else:
                    save_array(pth["renders"] / f"{p['id']}.npy", np.asarray(y, np.float32))
                    row.update({"sha256": B.file_sha(pth["renders"] / f"{p['id']}.npy"), "preroll_s": pre})
        append_row(root, f"render-{k}of{n}", row)
        if j % 25 == 0:
            print(f"render {k}/{n}: {j + 1}/{len(todo)} ({time.time() - t0:.0f} s)", flush=True)
    print(f"RENDER {k}/{n} DONE: {len(todo)} in {time.time() - t0:.0f} s", flush=True)


def di_lags(x, di, rm, estimate_lag):
    """A signal's two lags against its DI: (GCC-PHAT below 2 kHz, the checked one; the cross-correlation, beside).
    A ValueError gives None (out)."""
    out = []
    for f in (lambda: rm.gcc_lag(x, di, below_hz=2000), lambda: estimate_lag(x, [di])):
        try:
            out.append(int(f()))
        except ValueError:
            out.append(None)
    return tuple(out)


def seeded_pick(items, n, tag, seed=T.PAIR_SEED):
    """(Pure.) A seeded pick of n items (all when fewer), in id order."""
    xs = sorted(items)
    return sorted(random.Random(f"{seed}|{tag}").sample(xs, min(n, len(xs))))


def p3_problems(plan, rows, lags, rer_db, smoke=False):
    """(Pure.) P3's checks as reports (amendment 2's thresholds; the user's rule, the orchestrator's call: no stop on a
    count or a tolerance): refusals over 10%, re-renders over -60 dB, the lag rule's ratio. -> [report]."""
    out = []
    refused = sum(1 for r in rows.values() if r.get("refused"))
    if rows and not T.refused_ok(len(rows) - refused, refused):
        out.append(f"{refused} of {len(rows)} refused, over 10%")
    bad = {k: v for k, v in rer_db.items() if not (v is not None and v <= T.P3["rerender_db"])}
    if bad:
        out.append(f"re-renders over {T.P3['rerender_db']} dB: {bad}")
    ok, num = T.render_lag_check(list(lags.values()))      # the calibrated rule (phase_board_retrain_calibration)
    if not ok:
        out.append(f"render lag {num}")
    return out


def p3_faults(plan, rows):
    """(Pure.) P3's stops (real faults only): a planned pair neither rendered nor refused (a crashed shard)."""
    miss = [p["id"] for p in plan["pairs"] if p["id"] not in rows]
    return [f"{len(miss)} pairs neither rendered nor refused"] if miss else []


def render_lag_drops(lags, band=None):
    """(Pure.) P3's per-item screen: a render whose GCC-PHAT lag against its DI is outside the band (or unmeasured) is
    dropped and counted. -> sorted ids."""
    lo, hi = band or T.CALIBRATED["render_lag_band"]
    return sorted(i for i, x in lags.items() if not (isinstance(x, int) and not isinstance(x, bool) and lo <= x <= hi))


def p3_dropped(root):
    """The ids P3 dropped (p3-drops.json), or an empty set before P3."""
    p = pathlib.Path(root) / "p3-drops.json"
    return set(load(p)["dropped"]) if p.exists() else set()


def cmd_verify(args):
    """P1-P4 by stage; a failure writes STOPPED.json and exits 2. The measured quantities go to calibration.json."""
    root = pathlib.Path(args.root)
    refuse_if_stopped(root)
    {"pairs": verify_pairs, "inputs": verify_inputs, "renders": verify_renders, "stems": verify_stems}[args.stage](
        root, args)


def verify_pairs(root, args):
    pth = paths(root)
    pool, plan, leak = load(pth["pool"]), load(pth["plan"]), load(pth["leak"])
    replan = make_plan(pool)
    probs = p1_problems(pool, plan, leak, sha_json(replan), sha_json(plan), smoke=bool(pool.get("smoke")))
    if probs:
        stop(root, "P1", "; ".join(probs), {"counts": pool["counts"]})
    print(f"P1 PASSES: plan {B.file_sha(pth['plan'])} leak {B.file_sha(pth['leak'])}; {json.dumps(plan['counts'])}",
          flush=True)


def verify_inputs(root, args):
    pth = paths(root)
    plan = load(pth["plan"])
    win, bank = rows_of(root, "windows"), rows_of(root, "bank")
    probs = p2_problems(plan, win, bank)
    lufs = [r["lufs"] for r in win.values()]
    trimmed = [r["lufs_trimmed"] for r in win.values()]
    merge_calibration(root, "P2", {"window_lufs": [min(lufs), max(lufs)] if lufs else None,
                                   "window_lufs_trimmed": [min(trimmed), max(trimmed)] if trimmed else None,
                                   "bank_activity_min": min((min(r["activity"].values()) for r in bank.values()),
                                                            default=None)})
    if probs:
        stop(root, "P2", "; ".join(probs[:10]), {"problems": len(probs)})
    print(f"P2 PASSES: {len(win)} windows, {len(bank)} sections", flush=True)


def verify_renders(root, args):
    import numpy as np

    from analysis.aligned import estimate_lag

    pth = paths(root)
    plan = load(pth["plan"])
    rows = rows_of(root, "render")
    ok = sorted(i for i, r in rows.items() if not r.get("refused"))
    byid = {p["id"]: p for p in plan["pairs"]}
    smoke = bool(plan.get("smoke"))
    faults = p3_faults(plan, rows)
    if faults:
        stop(root, "P3", "; ".join(faults), {"rows": len(rows)})
    lag_ids = set(seeded_pick(ok, T.CALIBRATED["render_lag_pairs"], "p3-lag"))
    from learn import rank_margin as RM

    all_lags, xlags = {}, {}
    for i in ok:                                          # every render: a render outside the band is dropped
        y = np.load(pth["renders"] / f"{i}.npy").astype(np.float64)
        di = np.load(pth["windows"] / f"{byid[i]['window']}.npy").astype(np.float64)[TRIM:TRIM + N_SEC]
        if i in lag_ids:
            all_lags[i], xlags[i] = di_lags(y, di, RM, estimate_lag)
        else:
            try:
                all_lags[i] = int(RM.gcc_lag(y, di, below_hz=2000))
            except ValueError:
                all_lags[i] = None
    lags = {i: all_lags[i] for i in sorted(lag_ids)}
    dropped = render_lag_drops(all_lags)
    write_atomic(pth["p3_drops"], dumps({"dropped": dropped, "lags": {i: all_lags[i] for i in dropped},
                                         "band": T.CALIBRATED["render_lag_band"], "measured": len(all_lags),
                                         "refused": sorted(i for i, r in rows.items() if r.get("refused"))}))
    rer = {}
    labs = labels_by_key()
    from learn import local_objective as LO

    LO._wait_cap()                                        # the re-renders hold a render slot too
    for i in seeded_pick(ok, T.P3["rerenders"], "p3-rerender"):
        p = byid[i]
        lb = labs[p["label"]["key"]]
        di32 = np.load(pth["windows"] / f"{p['window']}.npy")
        y, _ = B.render_preset(di32, B.preset_doc(lb["select"], lb["settings"]))
        old = np.load(pth["renders"] / f"{i}.npy").astype(np.float64)
        rer[i] = T.db_diff(float(np.sqrt(np.mean(old ** 2))), float(np.sqrt(np.mean((np.asarray(y) - old) ** 2))))
    vals = sorted(x for x in all_lags.values() if x is not None)
    reports = p3_problems(plan, rows, lags, rer, smoke)
    merge_calibration(root, "P3", {"lags_gcc_phat": lags, "lags_xcorr": xlags, "rerender_db": rer,
                                   "refused": sum(bool(r.get("refused")) for r in rows.values()), "rendered": len(ok),
                                   "all_gcc_phat": {"n": len(all_lags), "min": vals[0] if vals else None,
                                                    "max": vals[-1] if vals else None,
                                                    "median": vals[len(vals) // 2] if vals else None},
                                   "dropped_lag": len(dropped), "reports": reports})
    print(f"P3 DONE: {len(ok)} rendered, {len(rows) - len(ok)} refused, {len(dropped)} dropped by the lag band "
          f"(GCC-PHAT {vals[0] if vals else None}-{vals[-1] if vals else None}); re-renders "
          f"{ {k: round(v, 1) for k, v in rer.items()} }; reports (never a stop): {reports or 'none'}", flush=True)


# --- the mixes and the stems (MPS and CPU workers) ---------------------------------------------------------------------

def mix_of(render, bank, p):
    """(Pure apart from numpy and the board's mix helpers.) One pair's mix (MIX_RULE): the render panned into the
    backing at the drawn guitar-to-rest ratio (the board's target_to_rest_db), the mid at the drawn level, mastered on
    the pair's own seeded chain when drawn, the mono mid as float32. -> (mid float32, {gb, ga, g2r, mid_lufs})."""
    import numpy as np

    from learn import preset_ladder as L
    from learn import song_aug as SA

    g = np.asarray(render, np.float64)[:N_SEC]
    bk = np.asarray(bank, np.float64)[:N_SEC]
    tL, tR = L.place(g, p["pan"])
    z = (np.zeros(N_SEC), np.zeros(N_SEC))
    parts = {"t": (tL, tR), "o": z, "a": z, "s": (bk[:, 0], bk[:, 1])}
    lg, lb = float(SA.lufs((tL + tR) / 2)), float(SA.lufs((bk[:, 0] + bk[:, 1]) / 2))
    gb = lg - lb - p["g2r_db"]
    m0 = L.mixdown(parts, gb, 0.0, with_others=False)
    ga = p["mid_lufs"] - float(SA.lufs((m0["L"] + m0["R"]) / 2))
    m = L.mixdown(parts, gb, ga, with_others=False)
    m = L.master(m, p["mastered"], random.Random(f"{T.PAIR_SEED}|master|{p['id']}"), SR)
    mid = np.asarray((m["L"] + m["R"]) / 2, np.float32)
    got = float(SA.lufs(np.asarray(m["target"], np.float64))) - float(SA.lufs(np.asarray(mid, np.float64) -
                                                                              np.asarray(m["target"], np.float64)))
    return mid, {"gb_db": gb, "ga_db": ga, "target_to_rest_db": got, "mid_lufs": float(SA.lufs(mid.astype(np.float64)))}


def mid_sha(mid32):
    import numpy as np

    return hashlib.sha256(np.asarray(mid32, np.float32).tobytes()).hexdigest()


def stem_problems(stem):
    """(Pure.) P4 on one stem: finite, N_SEC samples, not silent."""
    import numpy as np

    out = []
    if len(stem) != N_SEC:
        out.append(f"{len(stem)} samples")
    if not np.isfinite(stem).all():
        out.append("not finite")
    elif not np.any(stem) or float(np.sqrt(np.mean(np.asarray(stem, np.float64) ** 2))) < 1e-6:
        out.append("silent")
    return out


def done_marker(claims_dir, pid):
    """The pair's done marker (claims/<pid>.done), written after its build row: no worker claims it again."""
    return pathlib.Path(claims_dir) / f"{pid}.done"


def claim(claims_dir, pid, me):
    """Claim one pair for this worker (an exclusive create). A pair with a done marker is never claimed (2026-12-02: a
    finished worker's claims looked stale once it exited, and the sibling rebuilt 384 finished pairs); a stale claim
    (its worker gone, no done marker) is taken over. -> bool."""
    d = pathlib.Path(claims_dir)
    d.mkdir(parents=True, exist_ok=True)
    if done_marker(d, pid).exists():
        return False
    f = d / pid
    try:
        fd = os.open(f, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        os.write(fd, str(me).encode())
        os.close(fd)
        return True
    except FileExistsError:
        try:
            owner = int(f.read_text().strip() or 0)
        except (OSError, ValueError):
            return False
        if owner == me:
            return True
        if owner and not pid_alive(owner):
            f.write_text(str(me))
            return True
        return False


def pid_alive(pid):
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True


def sibling_pids(path):
    """The stage's recorded build-worker PIDs (one integer a line; R1)."""
    p = pathlib.Path(path) if path else None
    if not p or not p.exists():
        return set()
    return {int(x.split()[0]) for x in p.read_text().splitlines() if x.strip() and x.split()[0].isdigit()}


def render_busy(ps, held, own, patterns):
    """(Pure.) R1: what a build worker waits on between pairs: other renders only (`board_model.render_blockers`), the
    stage's worker PIDs as its own (siblings never count)."""
    from learn import board_model as BM

    return BM.render_blockers(ps, held, own, patterns)


def wait_renders_only(own, log=print, poll=30):
    """R1, the sibling worker: wait while another process renders (never on MPS jobs). -> seconds waited."""
    from learn import board_model as BM
    from learn import ks_extend as KS
    from learn import local_objective as LO

    pats = tuple(LO.RENDERS) + BM.BOARD_RENDERS
    t0, said = time.time(), 0.0
    while True:
        busy = render_busy(KS._ps(), BM.held_slots(), own, pats)
        if not busy:
            return round(time.time() - t0)
        if time.time() - said > 600:
            log(f"waiting for renders to finish: {busy[:4]}")
            said = time.time()
        time.sleep(poll)


def build_order(pairs, order):
    ids = [p["id"] for p in pairs]
    return ids if order == "asc" else list(reversed(ids))


def cmd_build(args):
    """The mixes and the stems. The first worker (`--ready FILE`) waits on renders and MPS jobs once
    (`board_model.wait_renders`), then writes FILE; a sibling (`--siblings FILE`) waits on renders only, the recorded
    worker PIDs as its own (R1). Between pairs both wait while another process renders. Pairs are claimed one at a
    time (the two workers meet in the middle)."""
    import numpy as np

    from learn import board_model as BM
    from learn import direct_stems as DS
    from learn import trusted_data as TD

    root = pathlib.Path(args.root)
    refuse_if_stopped(root)
    pth = paths(root)
    plan = load(pth["plan"])
    rendered = {i for i, r in rows_of(root, "render").items() if not r.get("refused")} - p3_dropped(root)
    me = os.getpid()
    own = {me, os.getppid()} | sibling_pids(args.siblings)
    if args.ready:
        BM.wait_renders(print)
        write_atomic(pathlib.Path(args.ready), f"{me}\n")
    else:
        wait_renders_only(own)
    sep = DS.stem_separator(TD.SEP, args.device)
    byid = {p["id"]: p for p in plan["pairs"]}
    done = set(rows_of(root, "build"))
    t0 = time.time()

    def before():
        disk_guard(root, "build")
        wait_renders_only({me, os.getppid()} | sibling_pids(args.siblings))

    def one(pid):
        p = byid[pid]
        render = np.load(pth["renders"] / f"{pid}.npy")
        bank = np.load(pth["bank"] / f"{p['backing']['sid']}.npy")
        mid, gains = mix_of(render, bank, p)
        stem = np.asarray(sep(np.asarray(mid, np.float64)), np.float32)
        save_array(pth["stems"] / f"{pid}.npy", stem)
        append_row(root, f"build-{args.device}", {"id": pid, "device": args.device, "mix_sha256": mid_sha(mid),
                                                  "stem_sha256": B.file_sha(pth["stems"] / f"{pid}.npy"),
                                                  "problems": stem_problems(stem), **gains})

    ids = build_order([p for p in plan["pairs"] if p["id"] in rendered], args.order)
    k = worker_loop(ids, lambda i: i in done or done_marker(pth["claims"], i).exists(), pth["claims"], me, one,
                    before,   # done = its build row (A3) or a sibling's done marker (live)
                    lambda n: print(f"build {args.device}: {n} stems ({time.time() - t0:.0f} s)", flush=True))
    print(f"BUILD {args.device} DONE: {k} stems in {time.time() - t0:.0f} s", flush=True)


def worker_loop(ids, is_done, claims_dir, me, one, before=lambda: None, report=lambda n: None, every=25):
    """One build worker's loop (R1): each pair not done is claimed (`claim`; the two workers, from opposite ends, meet
    in the middle), then `before()` (the disk guard and the render wait), then `one(pid)`. -> pairs this worker built."""
    k = 0
    for pid in ids:
        if is_done(pid) or not claim(claims_dir, pid, me):
            continue
        before()
        one(pid)
        done_marker(claims_dir, pid).write_text(str(me))       # after the row: the pair is finished for every worker
        k += 1
        if k % every == 1:
            report(k)
    return k


def reconcile_choice(file_sha, candidates):
    """(Pure.) The build row that describes the stem on disk: among a pair's rows (every worker's), the one whose
    stem_sha256 equals the file's (the last such, if the same stem was written twice); None when no row matches (the
    stem must be rebuilt)."""
    match = [r for r in candidates if r.get("stem_sha256") == file_sha]
    return match[-1] if match else None


def build_row_lines(root):
    """{pair id: [every build row, in file order]} over rows/build-<device>.jsonl (the reconciled file left out)."""
    out = {}
    for p in sorted((pathlib.Path(root) / "rows").glob("build-*.jsonl")):
        if p.name == "build-reconciled.jsonl":
            continue
        for line in p.read_text().splitlines():
            if line.strip():
                r = json.loads(line)
                out.setdefault(r["id"], []).append(r)
    return out


def cmd_reconcile(args):
    """One consistent build record a pair (2026-12-02, after two workers both built 384 pairs): for every kept rendered
    pair, the row whose stem_sha256 equals the stem file on disk goes to rows/build-reconciled.jsonl (read last, so it
    stands); a pair whose file is missing or matches no row is rebuilt on `--device` (one worker, the build's own
    path). Every pair then holds a done marker. Zero renders."""
    import numpy as np

    root = pathlib.Path(args.root)
    pth = paths(root)
    plan = load(pth["plan"])
    keep = sorted(i for i, r in rows_of(root, "render").items() if not r.get("refused"))
    keep = [i for i in keep if i not in p3_dropped(root)]
    lines = build_row_lines(root)
    chosen, rebuild, twice = {}, [], 0
    for i in keep:
        f = pth["stems"] / f"{i}.npy"
        rs = lines.get(i, [])
        twice += len({r["device"] for r in rs}) > 1
        r = reconcile_choice(B.file_sha(f), rs) if f.exists() else None
        if r is None:
            rebuild.append(i)
        else:
            chosen[i] = r
    if rebuild:
        from learn import direct_stems as DS
        from learn import trusted_data as TD

        sep = DS.stem_separator(TD.SEP, args.device)
        byid = {p["id"]: p for p in plan["pairs"]}
        for i in rebuild:
            p = byid[i]
            mid, gains = mix_of(np.load(pth["renders"] / f"{i}.npy"), np.load(pth["bank"] / f"{p['backing']['sid']}.npy"),
                                p)
            stem = np.asarray(sep(np.asarray(mid, np.float64)), np.float32)
            save_array(pth["stems"] / f"{i}.npy", stem)
            chosen[i] = {"id": i, "device": args.device, "mix_sha256": mid_sha(mid),
                         "stem_sha256": B.file_sha(pth["stems"] / f"{i}.npy"), "problems": stem_problems(stem), **gains}
    out = pathlib.Path(root) / "rows" / "build-reconciled.jsonl"
    write_atomic(out, "".join(json.dumps({**chosen[i], "reconciled": True}, sort_keys=True, default=float) + "\n"
                              for i in keep))
    pth["claims"].mkdir(parents=True, exist_ok=True)
    for i in keep:
        done_marker(pth["claims"], i).write_text("reconciled")
    devs = {d: sum(r["device"] == d for r in chosen.values()) for d in ("mps", "cpu")}
    print(f"RECONCILED: {len(keep)} pairs, one row each ({devs}); built on both devices {twice}; rebuilt {len(rebuild)}",
          flush=True)


def p4_faults(rendered, build_rows):
    """(Pure.) P4's stops (real faults only): a kept rendered pair never built (a crashed worker); a broken stem
    (non-finite, silent, wrong length)."""
    out = []
    miss = sorted(set(rendered) - set(build_rows))
    if miss:
        out.append(f"{len(miss)} rendered pairs not built")
    bad = {i: r["problems"] for i, r in build_rows.items() if r["problems"]}
    if bad:
        out.append(f"{len(bad)} stems broken: {dict(list(bad.items())[:5])}")
    return out


def p4_problems(plan, rendered, build_rows, lag_ok, rebuild_equal, product_db, smoke=False):
    """(Pure.) P4's faults (`p4_faults`) and its reports (the user's rule, the orchestrator's call: never a stop): the
    stem-vs-render share under 95% (each misaligned pair is dropped and counted, A1), mixes that do not rebuild to their
    sha256, product-path checks over -60 dB. -> (faults, reports)."""
    out = []
    n = len(lag_ok)
    share = sum(lag_ok.values()) / n if n else 0.0
    if share < T.CALIBRATED["stem_lag_min_share"] - 1e-12:
        out.append(f"the stem-vs-render lag holds on {share:.3f} of pairs, under {T.CALIBRATED['stem_lag_min_share']}")
    neq = sorted(i for i, e in rebuild_equal.items() if not e)
    if neq:
        out.append(f"mixes that do not rebuild to their sha256: {neq}")
    far = {i: v for i, v in product_db.items() if not (v is not None and v <= T.P4["product_db"])}
    if far:
        out.append(f"product-path checks over {T.P4['product_db']} dB: {far}")
    return p4_faults(rendered, build_rows), out


def product_check(mid32, device, work):
    """`product_path separate --start 0` on a float32 WAV of the mix, on `device` (amendment 2), in its own process.
    -> the product's stem (float32)."""
    import subprocess

    import numpy as np
    import soundfile as sf

    work = pathlib.Path(work)
    work.mkdir(parents=True, exist_ok=True)
    wav = work / "mix.wav"
    sf.write(str(wav), np.asarray(mid32, np.float32), SR, subtype="FLOAT")
    r = subprocess.run([sys.executable, "-m", "learn.product_path", "separate", str(wav), "--out", str(work),
                        "--start", "0", "--device", device], cwd=PLUGIN_ROOT, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"product_path separate failed: {r.stderr[-2000:]}")
    return np.load(work / "window.npz")["stem"]


def verify_stems(root, args):
    import numpy as np

    from analysis.aligned import estimate_lag

    pth = paths(root)
    plan = load(pth["plan"])
    smoke = bool(plan.get("smoke"))
    p3d = p3_dropped(root)
    rendered = sorted(i for i, r in rows_of(root, "render").items() if not r.get("refused") and i not in p3d)
    build = rows_of(root, "build")
    faults = p4_faults(rendered, build)
    if faults:
        stop(root, "P4", "; ".join(faults), {"built": len(build)})
    byid = {p["id"]: p for p in plan["pairs"]}
    from learn import rank_margin as RM

    lags, dl, lag_ok = {}, {}, {}
    for i in sorted(build):
        st = np.load(pth["stems"] / f"{i}.npy").astype(np.float64)
        y = np.load(pth["renders"] / f"{i}.npy").astype(np.float64)
        di = np.load(pth["windows"] / f"{byid[i]['window']}.npy").astype(np.float64)[TRIM:TRIM + N_SEC]
        try:
            lags[i] = int(estimate_lag(st, [y]))              # the stem against its own render: the checked lag
        except ValueError:
            lags[i] = None
        g, x = di_lags(st, di, RM, estimate_lag)              # beside: the stem's DI lags (diagnostics)
        dl[i] = {"gcc_phat": g, "xcorr": x}
        lag_ok[i] = T.stem_lag_ok2(lags[i])                   # the calibrated rule (review A, A1)
    eq = {}
    for i in seeded_pick(sorted(build), T.P4["rebuilds"], "p4-rebuild"):
        p = byid[i]
        mid, _ = mix_of(np.load(pth["renders"] / f"{i}.npy"), np.load(pth["bank"] / f"{p['backing']['sid']}.npy"), p)
        eq[i] = mid_sha(mid) == build[i]["mix_sha256"]
    prod = {}
    for i in seeded_pick(sorted(build), T.P4["product_checks"], "p4-product"):
        p = byid[i]
        mid, _ = mix_of(np.load(pth["renders"] / f"{i}.npy"), np.load(pth["bank"] / f"{p['backing']['sid']}.npy"), p)
        got = product_check(mid, build[i]["device"], pth["checks"] / i).astype(np.float64)
        old = np.load(pth["stems"] / f"{i}.npy").astype(np.float64)
        prod[i] = T.db_diff(float(np.sqrt(np.mean(old ** 2))), float(np.sqrt(np.mean((got - old) ** 2))))
    merge_calibration(root, "P4", {"stem_vs_render": lags, "stem_di_lags": dl, "lag_ok_share": (sum(lag_ok.values()) / len(lag_ok)) if lag_ok
                                   else None, "rebuild_equal": eq, "product_db": prod,
                                   "devices": {d: sum(r["device"] == d for r in build.values()) for d in ("mps", "cpu")}})
    faults, reports = p4_problems(plan, rendered, build, lag_ok, eq, prod, smoke)
    if faults:
        stop(root, "P4", "; ".join(faults), {"lags": lags, "product_db": prod})
    merge_calibration(root, "P4-reports", {"reports": reports})
    wins = {w["id"]: w for w in plan["windows"]}
    wrows = rows_of(root, "windows")
    keep = [i for i in sorted(build) if lag_ok[i]]
    data = {"schema": T.SCHEMAS["data"], "plan_sha256": B.file_sha(pth["plan"]),
            "leak_sha256": B.file_sha(pth["leak"]), "smoke": plan.get("smoke"),
            "dropped_lag": sorted(set(build) - set(keep)),
            "dropped": {"refused": sum(bool(r.get("refused")) for r in rows_of(root, "render").values()),
                        "p3_render_lag": len(p3d), "p4_stem_vs_render": len(set(build) - set(keep))},
            "reports": reports,
            "target": {"from": "windows/<window id> (the measured DI section)", "slice": [TRIM, TRIM + N_SEC]},
            "pairs": [{"id": i, "group": byid[i]["group"], "net": byid[i]["net"], "window": byid[i]["window"],
                       "player": wins[byid[i]["window"]]["player"], "cls": byid[i]["label"]["cls"],
                       "amp": byid[i]["label"]["amp"], "device": build[i]["device"],
                       "stem_sha256": build[i]["stem_sha256"],
                       "window_sha256": wrows[byid[i]["window"]]["sha256"], "stem_vs_render": lags[i],
                       "di_lags": dl[i]}
                      for i in keep],
            "counts": {g: sum(byid[i]["group"] == g for i in keep) for g in T.GOAT_GROUPS},
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    write_atomic(pth["data"], dumps(data))
    print(f"P4 DONE: {len(keep)} pairs ({data['counts']}), dropped {data['dropped']}; reports (never a stop): "
          f"{reports or 'none'}; "
          f"product {({k: round(v, 1) for k, v in prod.items()})}; data.json {B.file_sha(pth['data'])[:12]}",
          flush=True)


# --- the seal (phase_board_retrain_pairs) ----------------------------------------------------------------------------------

def pairs_seal_record(plan_sha, leak_sha, pool, plan, leak, commit, when):
    """(Pure.) phase_board_retrain_pairs' record: plan.json's and leak.json's sha256, the counts, the commit."""
    return {"sealed": f"{when}, before any render (P1 passed)", "plan_sha256": plan_sha, "leak_sha256": leak_sha,
            "commit": commit, "pool_sha256": plan["pool_sha256"], "smoke": plan.get("smoke"),
            "windows": pool["counts"]["windows"], "windows_uncapped": pool["counts"].get("windows_uncapped"),
            "pairs": plan["counts"]["pairs"], "labels": pool["counts"]["labels"],
            "backing_sessions": pool["counts"]["backing_sessions"],
            "backing_sections": pool["counts"].get("backing_sections"),
            "leak": {"hits": len(leak["hits"]), "selection_rows": len(leak["selection"]),
                     "songs": leak["songs_by"], "nets_by_song": leak["nets_by_song"]},
            "left_out": {k: v for k, v in pool["left_out"].items() if k != "backings"}}


def cmd_seal(args):
    """Print phase_board_retrain_pairs' record; with --write, append it to the repo's ledger (refused when the key is
    there already, on a smoke root, or before P1 passes). Commit and push it before `render`."""
    import subprocess

    root = pathlib.Path(args.root)
    refuse_if_stopped(root)
    pth = paths(root)
    pool, plan, leak = load(pth["pool"]), load(pth["plan"]), load(pth["leak"])
    probs = p1_problems(pool, plan, leak, sha_json(make_plan(pool)), sha_json(plan), smoke=bool(pool.get("smoke")))
    if probs:
        raise SystemExit(f"P1 does not pass: {probs}")
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=PLUGIN_ROOT, capture_output=True, text=True).stdout.strip()
    rec = pairs_seal_record(B.file_sha(pth["plan"]), B.file_sha(pth["leak"]), pool, plan, leak, commit,
                            time.strftime("%Y-%m-%d"))
    print(json.dumps(rec, indent=1))
    if not args.write:
        return
    if plan.get("smoke"):
        raise SystemExit("a smoke root is never sealed")
    import collections

    led = PLUGIN_ROOT / B.LEDGER_PATH
    doc = json.loads(led.read_text(), object_pairs_hook=collections.OrderedDict)
    e = next(t for t in doc["tests"] if t["test_id"] == B.LEDGER_ID)
    if T.KEY_PAIRS in e:
        raise SystemExit(f"{T.KEY_PAIRS} is in the ledger already")
    if T.KEY not in e:
        raise SystemExit(f"{T.KEY} is not in the ledger: the declaration first")
    e[T.KEY_PAIRS] = rec
    led.write_text(json.dumps(doc, indent=1, ensure_ascii=False) + "\n")
    print(f"SEAL WRITTEN: {T.KEY_PAIRS} in {B.LEDGER_PATH}; commit and push it to origin/board before `render`")


# --- the command line ------------------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.stem_pairs", description=__doc__.split("\n\n")[0])
    ap.add_argument("--data", default=None, help="the data root (default ~/ndsp-presets; pass it in a worktree)")
    ap.add_argument("--root", default=None, help="the pairs root (default <data>/learn/stem-pairs)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("pool")
    p.add_argument("--smoke", type=int, default=None, help="the smoke run: this many windows, half a group")
    p.set_defaults(fn=cmd_pool)
    sub.add_parser("plan").set_defaults(fn=cmd_plan)
    sub.add_parser("windows").set_defaults(fn=cmd_windows)
    sub.add_parser("bank").set_defaults(fn=cmd_bank)
    p = sub.add_parser("render")
    p.add_argument("--shard", required=True)
    p.set_defaults(fn=cmd_render)
    p = sub.add_parser("build")
    p.add_argument("--device", choices=("mps", "cpu"), required=True)
    p.add_argument("--order", choices=("asc", "desc"), default="asc")
    p.add_argument("--ready", default=None, help="the first worker: write this file after waiting (R1)")
    p.add_argument("--siblings", default=None, help="the stage's worker PID file (R1)")
    p.set_defaults(fn=cmd_build)
    p = sub.add_parser("reconcile")
    p.add_argument("--device", choices=("mps", "cpu"), default="mps")
    p.set_defaults(fn=cmd_reconcile)
    p = sub.add_parser("seal")
    p.add_argument("--write", action="store_true")
    p.set_defaults(fn=cmd_seal)
    p = sub.add_parser("verify")
    p.add_argument("--stage", choices=("pairs", "inputs", "renders", "stems"), required=True)
    p.set_defaults(fn=cmd_verify)
    a = ap.parse_args(argv)
    a.root = str(pathlib.Path(a.root).expanduser()) if a.root else str(T.pairs_root(a.data))
    a.fn(a)


if __name__ == "__main__":
    main()
