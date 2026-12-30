"""brd-dial's fans (`learn/board_dial.py`; ledger `board` `phase_board_dial`, `phase_board_dial_pilot_amend`). Unit U1:
the census, at zero renders and zero separations. Unit U3: the fan builder (draw, bank, render, separate, features,
verify; `board_dial.FAN_DRAW_RULE`, `FAN_BUILD_RULE`, `FAN_CHECK_RULE`), run by `learn/dial_fans_chain.zsh`.

    $MAIN -m learn.dial_fans census --data-dir ~/ndsp-presets      # -> <data>/board-dial/census.json (once)
    $MAIN -m learn.dial_fans draw --part pilot --data-dir D         # -> <data>/board-dial/pilot/draw.json (once, 0 renders)
    # (draw.json's sha256 merged as phase_board_dial_pilot_draw before anything below)
    $MAIN -m learn.dial_fans bank|render [--shard k/3]|features [--shard k/n] --part pilot [--smoke] --data-dir D
    $MSST -m learn.dial_fans separate --part pilot [--smoke] --data-dir D    # MPS; never beside a render
    $MSST -m learn.dial_fans verify --stage draw|renders|stems --part pilot [--smoke] --data-dir D
    $MAIN -m learn.dial_fans idle --data-dir D                      # exit 0 only with no render and no MPS job

Every fan step refuses unless origin/main's ledger holds phase_board_dial (the declaration), the census's sha256 and
phase_board_dial_pilot_amend equal to this code's, and the part's draw.json sealed under its draw key. The smoke run
(`--smoke`, 12 examples: the sealed draw's first 6 windows, 2 examples each) writes under <part>-smoke/. The stem-pairs
bank's measured windows are read only, never written.

The census (`board_dial.census_rules`):
- the DI pool: the stem-pairs bank's pool.json (stem_pairs' pool rule with board_retrain's exclusions), read only, its
  sha256 recorded;
- the protected songs: Phase 3's 32 built songs (brda-1's 19, brdd-1's 13), the 28 held-out effect songs (brd-fx's page
  draw: DI files and sessions only) and the brdi-1 songs (brdu-1's 11; released-3 is empty until the user's new songs),
  their bands from the data-side table <data>/board-dial/bands.json (never parsed from file names; the census refuses
  while a song has no entry);
- brd-dial's leak rule (`board_dial.leak_hits`): every hit dropped from the pool and counted, and the table on what is
  kept must come out empty, else the census refuses;
- the counts: windows by group, player and DI file; backing sessions; the centre label pool by amp and class; the
  Phase 0 pairs (the bank's usable pairs whose window, backing session and label are kept); the factory effect files
  left after the held-out split; each Phase 3 truth's distance to its amp's nearest centre against sigma (minor 10); the
  home-ground players (named, never a hit).

Standard library at import; numpy and the board's modules are imported where used. Tests: tests/test_dial_fans.py.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import random
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board_dial as D  # noqa: E402  (stdlib at import)

SCHEMA = "dial-census-1"
CENSUS_FILE = "census.json"
SIGMA = 0.1                                        # full_space.SIGMA: the draw's jitter in unit space (a test holds it)


def census_path(data=None):
    return D.root(data) / CENSUS_FILE


def dumps(doc):
    return json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False, default=float) + "\n"


def sha_text(text):
    return hashlib.sha256(text.encode()).hexdigest()


# --- the pool side (pure) ----------------------------------------------------------------------------------------------------

def pool_side(pool):
    """(Pure.) The bank's pool.json in comparable names. -> {"windows": [{"id", "group", "di", "session", "band",
    "player", "raw_di"}], "backings": [{"session", "band", "group", "raw", "sections"}], "labels": [{"key", "unit", "amp",
    "cls", "cluster"}]}."""
    wins = []
    for w in pool["windows"]:
        di = D.norm_di(w["di"])
        wins.append({"id": w["id"], "group": w["group"], "di": di,
                     "session": di if di.startswith("goat/") else D.norm_session(w["session"]),
                     "band": D.norm_band(w.get("band")), "player": w.get("player") or w.get("band"), "raw_di": w["di"]})
    backs = []
    for g, ss in sorted(pool["backings"].items()):
        for sk, r in sorted(ss.items()):
            backs.append({"session": D.norm_session(sk), "band": D.norm_band(r.get("band")), "group": g, "raw": sk,
                          "sections": len(r.get("sections") or [])})
    labs = [{"key": lb["key"], "unit": lb["unit"], "amp": lb["amp"], "cls": lb["cls"],
             "cluster": D.norm_di(lb.get("cluster"))} for lb in pool["labels"]]
    return {"windows": wins, "backings": backs, "labels": labs}


def keep_after(side, hits):
    """(Pure.) The pool side less every hit's window, backing session and label. -> (kept side, dropped counts)."""
    drop = {"window": set(), "backing": set(), "label": set()}
    for h in hits:
        drop[h["what"]].add(h["pool"])
    kept = {"windows": [w for w in side["windows"] if w["id"] not in drop["window"]],
            "backings": [b for b in side["backings"] if b["session"] not in drop["backing"]],
            "labels": [lb for lb in side["labels"] if lb["key"] not in drop["label"]]}
    return kept, {"windows": len(drop["window"]), "backings": sorted(drop["backing"]), "labels": sorted(drop["label"])}


def phase0_pairs(plan_pairs, usable, kept):
    """(Pure.) The bank pairs Phase 0 reads: usable (data.json), its window, backing session and label kept.
    plan_pairs: plan.json's pairs; usable: the usable ids. -> [pair id], sorted."""
    wins = {w["id"] for w in kept["windows"]}
    backs = {b["session"] for b in kept["backings"]}
    labs = {lb["key"] for lb in kept["labels"]}
    return sorted(p["id"] for p in plan_pairs if p["id"] in usable and p["window"] in wins
                  and D.norm_session(p["backing"]["session"]) in backs and p["label"]["key"] in labs)


def counts_of(kept, pairs_by_id, phase0):
    """(Pure.) The census counts on the kept pool."""
    def tally(xs, key):
        out = {}
        for x in xs:
            k = key(x)
            out[k] = out.get(k, 0) + 1
        return dict(sorted(out.items()))
    w = kept["windows"]
    pp = [pairs_by_id[i] for i in phase0]
    return {"windows": {"all": len(w), "by_group": tally(w, lambda x: x["group"]),
                        "by_player": tally(w, lambda x: x["player"] or "?"), "di_files": len({x["di"] for x in w}),
                        "by_di": tally(w, lambda x: x["raw_di"])},
            "backings": {"sessions": len(kept["backings"]), "by_group": tally(kept["backings"], lambda x: x["group"]),
                         "sections": sum(b["sections"] for b in kept["backings"])},
            "labels": {"all": len(kept["labels"]), "by_amp_cls": tally(kept["labels"], lambda x: f"{x['amp']}|{x['cls']}")},
            "phase0": {"pairs": len(pp), "by_group": tally(pp, lambda p: p["group"]),
                       "by_amp_cls": tally(pp, lambda p: f"{p['label']['amp']}|{p['label']['cls']}"),
                       "labels": len({p["label"]["key"] for p in pp}), "windows": len({p["window"] for p in pp})}}


# --- the protected songs (comparable names) ---------------------------------------------------------------------------------------

def brda1_song(tag, rec):
    """(Pure.) A brda-1 song (board-realamp intake.json's record): a real-amp session; its backing is its own session."""
    sess = pathlib.PurePosixPath(str(rec.get("session_dir") or rec.get("session") or "")).name
    s = D.norm_session(sess)
    return {"tag": tag, "which": "brda-1", "di": D.norm_di((rec.get("files") or {}).get("di"), session=sess),
            "session": s, "backing": s, "label": None, "band": D.norm_band(rec.get("band")), "player": None,
            "cls": rec.get("cls")}


def brdd1_song(rec):
    """(Pure.) A brdd-1 song (board-dyn/crunch draw.json's record): its DI file, its lender's session, its truth label."""
    di = D.norm_di(rec["cluster"])
    who = rec.get("who") or rec.get("group")
    goat = di.startswith("goat/")
    return {"tag": rec["tag"], "which": "brdd-1", "di": di,
            "session": di if goat else D.norm_session(str(rec["cluster"]).rsplit("/", 1)[0]),
            "backing": D.norm_session((rec.get("lender") or {}).get("session")),
            "label": (rec.get("label") or {}).get("key"), "band": None if goat else D.norm_band(who),
            "player": who, "cls": rec.get("cls"), "amp": rec.get("amp")}


def fx_song(rec, i):
    """(Pure.) A held-out effect song (brd-fx's page draw): its DI file, the DI's recording session and the backing
    session only (B1 of brd-delay). As `brdd1_song` does (the PR review's finding 4): a GOAT DI's session is its unit; any
    other DI's session comes from its path and its band from `who`."""
    di = D.norm_di(rec["di"])
    goat = di.startswith("goat/")
    who = rec.get("who")
    return {"tag": rec.get("page_tag") or rec.get("tag") or f"fx-{i:02d}", "which": "effects-28", "di": di,
            "session": di if goat else D.norm_session(str(rec["di"]).split("@")[0].rsplit("/", 1)[0]),
            "backing": D.norm_session(rec.get("session")), "label": None,
            "band": None if goat else (D.norm_band(who) or None), "player": who, "cls": rec.get("cls")}


def band_of_file(song_path):
    """(Pure.) A released song's band from its file name ('Band - Title.wav' -> 'Band'); None without ' - '."""
    stem = pathlib.PurePosixPath(str(song_path or "")).stem
    return stem.split(" - ", 1)[0].strip() if " - " in stem else None


def bands_path(data=None):
    return D.root(data) / BANDS_FILE


def released_bands(songs, table, parsed=None):
    """(Pure.) The PR review's finding 7: each brdi-1 song's band from the data-side table (`bands.json`, written by
    hand from the song's research, never parsed), the file-name parse beside. songs: [(tag, title)]; table: {tag: band
    or None (no band: stated)}; parsed: {tag: the file name's guess}. Refuses when a song has no entry."""
    missing = [t for t, _ in songs if t not in table]
    if missing:
        raise SystemExit(f"{BANDS_FILE} has no band for {missing} (the file names say "
                         f"{ {t: (parsed or {}).get(t) for t in missing} }): add them before the census")
    out = []
    for t, title in songs:
        s = released_song(t, title, table[t])
        s["band_parsed"] = (parsed or {}).get(t)
        out.append(s)
    return out


def released_song(tag, title, band):
    return {"tag": tag, "which": READ_SET, "di": None, "session": None, "backing": None, "label": None,
            "band": D.norm_band(band) or None, "player": None, "title": title, "band_raw": band}


READ_SET = "brdi-1"
BANDS_FILE = "bands.json"                          # <data>/board-dial/bands.json: {"songs": {tag: band}} (finding 7)


# --- minor 10: each Phase 3 truth's distance to its amp's nearest centre ----------------------------------------------------------

def unit_distance(a, am, b, bm):
    """(Pure.) The RMS unit-space distance over the continuous dims sounding in both (lists); None with none shared."""
    d = [(x - y) ** 2 for x, xm, y, ym in zip(a, am, b, bm) if xm and ym]
    return math.sqrt(sum(d) / len(d)) if d else None


def nearest(truth, centres):
    """(Pure.) truth: {"amp", "c", "cm"}; centres: [{"key", "amp", "cls", "c", "cm"}]. -> {"key", "cls", "d",
    "d_over_sigma"} of the same amp's nearest centre, or None."""
    best = None
    for z in centres:
        if z["amp"] != truth["amp"]:
            continue
        d = unit_distance(truth["c"], truth["cm"], z["c"], z["cm"])
        if d is not None and (best is None or d < best["d"]):
            best = {"key": z["key"], "cls": z["cls"], "d": d, "d_over_sigma": d / SIGMA}
    return best


# --- the factory effect files ---------------------------------------------------------------------------------------------------

def factory_counts(factory, held_files):
    """Per effect, the factory files with it on, less the held-out page's files; for delay, also board_delay_twins'
    factory_split halves (the twins' and the parked fresh page's)."""
    from learn import board_delay_twins as TW
    from learn import board_fx as F

    held = set(held_files)
    out = {e: sorted(f for f, s in factory.items() if e in F.effects_on(s) and f not in held) for e in D.EFFECTS}
    tw, page = TW.factory_split(factory, sorted(held))
    return {"by_effect": {e: len(v) for e, v in out.items()}, "held_out_files": len(held),
            "delay_split": {"twins": len(tw), "fresh_page": len(page)}, "files": out}


# --- the core (pure) -------------------------------------------------------------------------------------------------------------

def census_doc(pool, pool_sha, plan_pairs, usable, songs, factory=None, distances=None, released_note=None):
    """(Pure apart from the leak helpers.) census.json's body. -> the doc; refuses when the table on what is kept is
    not empty."""
    side = pool_side(pool)
    hits = D.leak_hits(songs, side)
    kept, dropped = keep_after(side, hits)
    after = D.leak_hits(songs, kept)
    if after:
        raise SystemExit(f"the leak table on the kept pool is not empty: {after[:5]}")
    by_id = {p["id"]: p for p in plan_pairs}
    p0 = phase0_pairs(plan_pairs, set(usable), kept)
    players = {w["player"] for w in kept["windows"] if w["player"]}
    return {"schema": SCHEMA, "key": D.KEY_CENSUS, "pool_sha256": pool_sha,
            "protected": {w: sum(s["which"] == w for s in songs) for w in ("brda-1", "brdd-1", "effects-28", READ_SET)},
            "leak": {"rule": D.LEAK_RULE, "hits_dropped": hits, "dropped": dropped, "hits_after": after,
                     "by_kind": {k: sum(h["kind"] == k for h in hits) for k in D.LEAK_KINDS}},
            "home_ground": D.home_ground(songs, players),
            "counts": counts_of(kept, by_id, p0), "phase0_pairs": p0,
            "windows": [w["id"] for w in kept["windows"]], "labels": [lb["key"] for lb in kept["labels"]],
            "backings": [b["raw"] for b in kept["backings"]],
            "songs": [{k: s.get(k) for k in ("tag", "which", "cls", "title", "band_raw", "band_parsed")
                       if s.get(k) is not None}
                      for s in songs],
            "factory": factory, "distances": distances, "released_note": released_note,
            "renders": 0, "separations": 0}


# --- the loaders (zero renders; read only) ---------------------------------------------------------------------------------------

def bank_files(data=None):
    """The bank's pool.json (and its sha256), plan.json's pairs and data.json's usable ids, read only."""
    from learn import board_retrain as T
    from learn import stem_pairs as SP

    pth = SP.paths(T.pairs_root(data))
    pool_text = pth["pool"].read_text()
    return (json.loads(pool_text), sha_text(pool_text), SP.load(pth["plan"])["pairs"],
            [p["id"] for p in SP.load(pth["data"])["pairs"]])


def built_songs(data=None):
    from learn import board_tame as T
    from learn import board_tame_built as TB

    out = []
    intake = json.loads((T.data_root(data) / T.BUILT_SETS["brda-1"]["root"] / "intake.json").read_text())["songs"]
    for t in TB.set_songs("brda-1", data):
        out.append(brda1_song(t, intake[t]))
    draw = {s["tag"]: s for s in
            json.loads((T.data_root(data) / T.BUILT_SETS["brdd-1"]["root"] / "draw.json").read_text())["songs"]}
    for t in TB.set_songs("brdd-1", data):
        out.append(brdd1_song(draw[t]))
    return out


def fx_songs(data=None):
    from learn import board_fx as F

    d = json.loads((F.part_root("page", data) / "draw.json").read_text())
    return [fx_song({k: s.get(k) for k in ("page_tag", "tag", "di", "session", "who", "cls")}, i)
            for i, s in enumerate(d["songs"])]


def released(data=None):
    """The brdi-1 songs with their bands from `bands.json` (finding 7); the file-name parse beside."""
    from learn import board_one as O
    from learn import board_tame as T

    songs, parsed = [], {}
    for s, group in O.released_songs().items():
        rel = (T.SONG_SETS.get(s) or {}).get("dir")
        for tag, title in sorted(group.items()):
            w = T.data_root(data) / rel / tag / "window.json" if rel else None
            parsed[tag] = band_of_file(json.loads(w.read_text()).get("song")) if w and w.exists() else None
            songs.append((tag, title))
    bp = bands_path(data)
    table = (json.loads(bp.read_text()).get("songs") or {}) if bp.exists() else {}
    return released_bands(songs, table, parsed)


def truth_distances(songs, centre_keys, data=None):
    """Minor 10 (numpy): each protected song with a truth label (brdd-1's) against the kept centres of its amp."""
    from learn import full_space as F
    from learn import local_objective as LO
    from learn import stem_pairs as SP

    if F.SIGMA != SIGMA:
        raise SystemExit("full_space.SIGMA moved")
    labs = SP.labels_by_key()

    def enc(key, amp):
        c, cm = F.encode(LO.tdict(labs[key]["settings"]), amp)[:2]
        return [float(v) for v in c], [float(v) for v in cm]
    cents = []
    for key, amp, cls in centre_keys:
        c, cm = enc(key, amp)
        cents.append({"key": key, "amp": amp, "cls": cls, "c": c, "cm": cm})
    out = []
    for s in songs:
        if not s.get("label"):
            out.append({"song": s["tag"], "which": s["which"], "truth": None,
                        "note": "no preset truth (real-amp) or not read (B1)"})
            continue
        amp = s["label"].rsplit("|", 1)[-1]
        c, cm = enc(s["label"], amp)
        out.append({"song": s["tag"], "which": s["which"], "amp": amp, "nearest": nearest({"amp": amp, "c": c, "cm": cm},
                                                                                         cents)})
    return out


def census(data=None, log=print):
    """Write census.json once (zero renders, zero separations). -> (doc, sha256)."""
    from learn import board_delay_twins as TW
    from learn import board_fx as F

    p = census_path(data)
    if p.exists():
        raise SystemExit(f"{p} exists: the census is written once")
    pool, pool_sha, plan_pairs, usable = bank_files(data)
    songs = built_songs(data) + fx_songs(data) + released(data)
    fac = factory_counts(F.load_factory(), TW.held_out_files(data))
    side_labels = {lb["key"]: lb for lb in pool["labels"]}
    doc = census_doc(pool, pool_sha, plan_pairs, usable, songs, fac, None,
                     released_note="released-3 (up to 9 new songs) joins the leak table when the user names them")
    doc["distances"] = truth_distances(songs, [(k, side_labels[k]["amp"], side_labels[k]["cls"])
                                               for k in doc["labels"]], data)
    doc["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    text = dumps(doc)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    sha = sha_text(text)
    log(f"CENSUS DONE: {json.dumps(doc['counts']['phase0'])}; leak hits dropped {len(doc['leak']['hits_dropped'])}; "
        f"for the ledger's {D.KEY_CENSUS}: sha256 {sha}")
    return doc, sha


# =================================================================================================================================
# U3: the fan builder (`board_dial.FAN_DRAW_RULE`, `FAN_BUILD_RULE`, `FAN_CHECK_RULE`; ledger phase_board_dial_pilot_amend)
# =================================================================================================================================

FAN_SCHEMA = {k: f"dial-fans-{k}-1" for k in ("draw", "throughput", "verify", "centres")}
MIX_KEYS = ("g2r_db", "mid_lufs", "mastered", "pan")
SPRING_PATHS = None                                 # full_space.SPRING's level paths (filled on first use)


def part_root(part, data=None, smoke=False):
    """<data>/board-dial/<part>/ (the smoke run: <part>-smoke/, the sealed draw's first examples)."""
    return D.root(data) / (f"{part}-smoke" if smoke else part)


def fan_paths(part, data=None, smoke=False):
    r = part_root(part, data, smoke)
    return {"root": r, "draw": part_root(part, data) / "draw.json", "bank": r / "bank", "mix": r / "mix",
            "stems": r / "stems", "renders": r / "renders", "features": r / "features", "rows": r / "rows",
            "throughput": r / "throughput.json", "verify": r / "verify.json", "centres": r / "centres.json",
            "stop": r / "STOPPED.json", "checks": r / "checks"}


def h12(key):
    return hashlib.sha256(str(key).encode()).hexdigest()[:12]


def fan_rows(path):
    p = pathlib.Path(path)
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


def rows_by_id(rows_dir, prefix):
    """The last row of each id over <rows>/<prefix>*.jsonl."""
    out = {}
    for f in sorted(pathlib.Path(rows_dir).glob(f"{prefix}*.jsonl")):
        for r in fan_rows(f):
            out[r["id"]] = r
    return out


def append_fan_row(path, row):
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f:
        f.write(json.dumps(row, sort_keys=True, default=float) + "\n")
        f.flush()
        import os

        os.fsync(f.fileno())


def write_once_text(p, text):
    p = pathlib.Path(p)
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)
    return text


def stop_fans(pth, stage, reason, numbers=None):
    """A coded stop: STOPPED.json (once), then SystemExit(2); every later step of the part refuses."""
    doc = {"stage": stage, "reason": reason, "numbers": numbers or {}, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    if not pth["stop"].exists():
        write_once_text(pth["stop"], dumps(doc))
    print(f"STOPPED ({stage}): {reason}", flush=True)
    raise SystemExit(2)


def refuse_if_stopped(pth):
    if pth["stop"].exists():
        raise SystemExit(f"{pth['stop']} stands: every step of this part refuses")


# --- the draw (pure) ---------------------------------------------------------------------------------------------------------------

def pick_windows(windows, n, used, seed, part):
    """(Pure.) n windows, half from each player group, unused first (Phase 2's 'new windows first'), seeded. windows:
    [{"id", "group"}]; used: {id: times drawn before}. -> ids in draw order."""
    out = []
    per = {g: n // len(D.GROUPS) + (1 if j < n % len(D.GROUPS) else 0) for j, g in enumerate(D.GROUPS)}
    for g in D.GROUPS:
        ids = sorted(w["id"] for w in windows if w["group"] == g)
        rng = random.Random(f"{seed}|windows|{part}|{g}")
        rng.shuffle(ids)
        ids.sort(key=lambda i: used.get(i, 0))              # stable: unused first, the shuffle within each count
        if len(ids) < per[g]:
            raise SystemExit(f"group {g}: {len(ids)} windows for {per[g]}")
        out += ids[:per[g]]
    return out


def unit_draw(rng, mode, centre, dims, gate_u, springs, spring_min, sigma, keep_p, mics, neutral=None):
    """(Pure.) Every learned control around the centre (full_space.draw_once's rule on all controls, not only the new
    ones): continuous jittered in unit space by sigma or uniform (wide; the gate threshold under gate_u); switches kept
    with keep_p else a fair coin (wide: a coin); the mics kept with keep_p else uniform; a spring's level on when the
    centre's is above 0 (wide: a coin), jittered above its least level or uniform. dims: {path: Dim}; centre: {path:
    stored}. -> {path: stored}."""
    from learn import knob_ceiling as K

    neutral = neutral or {}

    def at(p, d):
        v = centre.get(p, neutral.get(p))
        return v if v is not None else d.from_unit(0.5 if d.kind in ("cont", "log") else 0.0)
    out = {}
    for p in sorted(dims):
        d = dims[p]
        if p in springs:
            if mode == "wide":
                on = rng.random() < 0.5
                u = 1.0 - rng.random() if on else 0.0
            else:
                lv = d.to_unit(centre.get(p, neutral.get(p, d.from_unit(0.0))))
                on = lv > 0
                u = min(1.0, max(d.to_unit(spring_min), lv + rng.gauss(0, sigma))) if on else 0.0
            out[p] = K.fmt(max(spring_min, d.from_unit(u))) if on else "0"
        elif d.kind in ("cont", "log"):
            if mode == "wide":
                u = rng.random() * (gate_u if p == ("parameters", "gateThreshold") else 1.0)
            else:
                u = min(1.0, max(0.0, d.to_unit(at(p, d)) + rng.gauss(0, sigma)))
            out[p] = K.fmt(d.from_unit(u))
        else:
            vals = tuple(d.values) or tuple(mics)
            v = str(centre.get(p, neutral.get(p, "")))
            v = v.lower() if d.kind == "switch" else v
            if mode == "wide" or rng.random() > keep_p or v not in vals:
                v = rng.choice(vals)
            out[p] = v
    return out


def uniform_block(rng, e, dims):
    """(Pure.) An effect's uniform on-block: its module's learned controls uniform in unit space (the delay's feedback
    uniform under 0.6, so the cap never redraws a block and the factory/uniform split stays half and half; switches a
    coin), then board_fx.FIXED (sync off, ping-pong off, width 0) and the switch on. -> {"module/key": stored}."""
    from learn import board_fx as BF
    from learn import knob_ceiling as K

    out = {}
    for p in sorted(dims):
        if p[0] != e or p == (e, f"{e}Active"):
            continue
        d = dims[p]
        top = d.to_unit(D.FEEDBACK_MAX) if f"{p[0]}/{p[1]}" == D.FEEDBACK_KEY else 1.0   # never above 0.6: no redraw
        out[f"{p[0]}/{p[1]}"] = K.fmt(d.from_unit(rng.random() * top)) if d.kind in ("cont", "log") else \
            rng.choice(tuple(d.values) or ("false", "true"))
    out.update(BF.FIXED[e])
    out[BF.SWITCH[e]] = "true"
    return out


def cap_feedback(block):
    """(Pure.) The PR #739 review's point 3 (the orchestrator's call): a block's delay feedback above 0.6 is set to
    0.6, the file's time and mix kept. -> (block, capped: bool)."""
    from learn import knob_ceiling as K

    v = block.get(D.FEEDBACK_KEY)
    try:
        over = v is not None and float(v) > D.FEEDBACK_MAX + 1e-12
    except (TypeError, ValueError):
        return block, False
    return (dict(block, **{D.FEEDBACK_KEY: K.fmt(D.FEEDBACK_MAX)}), True) if over else (block, False)


def factory_block(rng, e, files, factory):
    """(Pure apart from the pack's enums.) An effect's factory on-block: a file with it on (seeded), as shipped or
    reduced (a coin), board_fx.block_settings at the file's own tempo, the delay feedback capped at 0.6 (`cap_feedback`).
    -> ({"module/key": stored}, file, level, capped)."""
    from learn import board_fx as BF

    f = rng.choice(sorted(files))
    level = rng.choice(BF.LEVELS)
    blk, capped = cap_feedback(BF.block_settings(factory[f], [e], level))
    return blk, f, level, capped


def feedback_ok(settings):
    """The guard on a delay on-block: its feedback at most 0.6. A delay that is off is not heard, so its feedback is
    not checked (checking it redrew wide draws with the delay off and pushed the delay's on-rate above 1/3)."""
    if str(settings.get("delay/delayActive", "false")).strip().lower() not in ("true", "1"):
        return True
    v = settings.get(D.FEEDBACK_KEY)
    try:
        return v is None or float(v) <= D.FEEDBACK_MAX + 1e-12
    except (TypeError, ValueError):
        return False


def preset_draw(rng, amp, centres_of_amp, ctx):
    """(Pure apart from the helpers above.) One preset (FAN_DRAW_RULE). centres_of_amp: [label dicts {"key", "cls",
    "select", "settings": {"module/key": stored}}] already filtered to the amp and the window's DI rule; ctx: {"dims",
    "gate_u", "springs", "spring_min", "sigma", "keep_p", "mics", "free", "factory", "fx_files", "sections",
    "section_members"}. Redrawn while both cabs are off or a delay feedback is above 0.6. -> the preset dict."""
    lb = rng.choice(centres_of_amp)
    mode = "jitter" if rng.random() < D.JITTER_SHARE else "wide"
    base = {tuple(k.rsplit("/", 1)): v for k, v in lb["settings"].items()}
    for sec in ctx["sections"]:                           # full_space.sections_on: a section off switches its features off
        if str(base.get((sec, "sectionActive"), "true")).strip().lower() not in ("true", "1"):
            for p in ctx["section_members"].get(sec, ()):
                base[p] = "false"
        base[(sec, "sectionActive")] = "true"
    for t in range(1, D.DRAW_TRIES + 1):
        x = dict(base)
        x.update(unit_draw(rng, "wide" if mode == "wide" else "jitter", base, ctx["dims"], ctx["gate_u"],
                           ctx["springs"], ctx["spring_min"], ctx["sigma"], ctx["keep_p"], ctx["mics"],
                           ctx.get("neutral")))
        x.update(ctx["free"])
        x[("parameters", "doublerActive")] = "false"
        s = {f"{a}/{b}": v for (a, b), v in sorted(x.items())}
        fx = {}
        for e in D.EFFECTS:
            if rng.random() < D.EFFECT_ON_P:
                if rng.random() < D.FACTORY_SHARE and ctx["fx_files"].get(e):
                    blk, f, level, capped = factory_block(rng, e, ctx["fx_files"][e], ctx["factory"])
                    fx[e] = {"on": True, "kind": "factory", "file": f, "level": level}
                    if capped:
                        fx[e]["feedback_capped"] = True
                else:
                    blk = uniform_block(rng, e, ctx["dims"])
                    fx[e] = {"on": True, "kind": "uniform"}
                s.update(blk)
            else:
                s[f"{e}/{e}Active"] = "false"
                fx[e] = {"on": False}
        cabs = [str(s.get(f"cabParameters/{c}CabActive", "true")).strip().lower() in ("true", "1")
                for c in ("left", "right")]
        if any(cabs) and feedback_ok(s):
            return {"amp": amp, "select": lb["select"], "mode": mode, "centre": lb["key"],
                    "cls": lb["cls"] if mode == "jitter" else None, "settings": s, "fx": fx, "tries": t}
    raise SystemExit(f"no valid draw in {D.DRAW_TRIES} tries around {lb['key']}")


def example_draw(part, w, j, centres, sections, ctx, seed=D.DIAL_SEED):
    """(Pure.) One example: its preset (the amp uniform; a centre of that amp from another DI file than the window's),
    its alternates (C3), its backing section (never its window's own session or band) and its mix. w: a pool window;
    centres: [label dicts with "amp", "cluster"]; sections: its group's [{"sid", "session", "band", "start_s"}]."""
    from learn import board_retrain as T

    eid = h12(f"dial|{part}|{w['key']}#{j}")
    rng = random.Random(f"{seed}|fan|{eid}")

    def preset(r):
        amp = r.choice(D.AMPS)
        fit = [c for c in centres if c["amp"] == amp and c["cluster"] != w["di"]]
        if not fit:
            raise SystemExit(f"no centre of {amp} outside window {w['id']}'s DI")
        return preset_draw(r, amp, fit, ctx)
    first = preset(rng)
    secs = [s for s in sections if T.backing_out(w, s) is None]
    if not secs:
        raise SystemExit(f"no backing section outside window {w['id']}'s own session or band")
    sec = rng.choice(secs)
    mix = {"g2r_db": rng.uniform(*T.MIX["g2r_db"]), "mid_lufs": rng.uniform(*T.MIX["mid_lufs"]),
           "mastered": rng.random() < T.MIX["master_p"], "pan": rng.uniform(*T.MIX["pan"])}
    alts = [preset(random.Random(f"{seed}|fan|{eid}|alt|{a}")) for a in range(1, D.ALTERNATES + 1)]
    return {"id": eid, "part": part, "window": w["id"], "group": w["group"], "di": w["di"], "j": j, **first,
            "backing": {k: sec[k] for k in ("sid", "session", "band", "start_s")}, **mix, "alternates": alts}


def draw_doc(part, windows_all, census_doc_, centres, sections, ctx, used=None, n_windows=None, k=None,
             seed=D.DIAL_SEED):
    """(Pure apart from the helpers.) draw.json's body for a part: its windows (`pick_windows`), K examples a window.
    windows_all: the pool's windows (dicts); census_doc_: the census (its kept windows, labels and backings)."""
    keep_w = set(census_doc_["windows"])
    keep_l = set(census_doc_["labels"])
    keep_b = set(census_doc_["backings"])
    wins = [w for w in windows_all if w["id"] in keep_w]
    cents = [c for c in centres if c["key"] in keep_l]
    n_windows = n_windows or D.PILOT_WINDOWS
    k = k or D.PILOT_K
    by_id = {w["id"]: w for w in wins}
    ids = pick_windows(wins, n_windows, used or {}, seed, part)
    secs = {g: [s for s in ss if s["session"] in keep_b] for g, ss in sections.items()}
    ex = []
    for wid in ids:
        w = by_id[wid]
        for j in range(k):
            ex.append(example_draw(part, w, j, cents, secs[w["group"]], ctx, seed))
    if len({e["id"] for e in ex}) != len(ex):
        raise SystemExit("an example id twice")
    return {"schema": FAN_SCHEMA["draw"], "part": part, "seed": seed, "k": k, "windows": ids,
            "gate_u": ctx["gate_u"], "fx_files": {e: len(v) for e, v in ctx["fx_files"].items()},
            "feedback_capped_files": ctx.get("feedback_capped_files"),
            "examples": ex, "counts": draw_counts(ex), "rule": D.FAN_DRAW_RULE}


def draw_counts(ex):
    """(Pure.) The draw's counts: examples by group, amp, mode and class; effects on; tries above 1."""
    def tally(f):
        out = {}
        for e in ex:
            k = f(e)
            out[k] = out.get(k, 0) + 1
        return dict(sorted(out.items()))
    return {"examples": len(ex), "by_group": tally(lambda e: e["group"]), "by_amp": tally(lambda e: e["amp"]),
            "by_mode": tally(lambda e: e["mode"]), "by_cls": tally(lambda e: e["cls"] or "none"),
            "fx_on": {x: sum(e["fx"][x]["on"] for e in ex) for x in D.EFFECTS},
            "fx_factory": {x: sum(e["fx"][x].get("kind") == "factory" for e in ex) for x in D.EFFECTS},
            "feedback_capped": sum(bool(e["fx"]["delay"].get("feedback_capped")) for e in ex),
            "redrawn": sum(e["tries"] > 1 for e in ex), "windows": len({e["window"] for e in ex})}


def smoke_examples(draw):
    """(Pure.) The smoke run: the sealed draw's first SMOKE_WINDOWS windows (half a group, in draw order), their first
    SMOKE_K examples."""
    per = D.SMOKE_WINDOWS // len(D.GROUPS)
    wins = []
    for g in D.GROUPS:
        wins += [w for w in draw["windows"] if any(e["window"] == w and e["group"] == g for e in draw["examples"])][:per]
    return [e for e in draw["examples"] if e["window"] in set(wins) and e["j"] < D.SMOKE_K]


def draw_problems(draw, census_doc_, pool_windows):
    """(Pure.) verify draw: every window, backing session and centre in the census's kept sets (no leak hit); K
    examples a window; each draw within its tries; the class only on jitter draws; ids unique. -> [problem]."""
    out = []
    keep_w, keep_l, keep_b = set(census_doc_["windows"]), set(census_doc_["labels"]), set(census_doc_["backings"])
    di = {w["id"]: w["di"] for w in pool_windows}
    per = {}
    for e in draw["examples"]:
        per[e["window"]] = per.get(e["window"], 0) + 1
        for p in [e] + e["alternates"]:
            if p["centre"] not in keep_l:
                out.append(f"{e['id']}: centre {p['centre']} not kept by the census")
            if (p["mode"] == "wide") != (p["cls"] is None):
                out.append(f"{e['id']}: the class label does not follow the mode")
            if not (1 <= p["tries"] <= D.DRAW_TRIES):
                out.append(f"{e['id']}: tries {p['tries']}")
            if not feedback_ok(p["settings"]):
                out.append(f"{e['id']}: feedback above {D.FEEDBACK_MAX}")
            if p["settings"].get("parameters/doublerActive") != "false":
                out.append(f"{e['id']}: the doubler is not off")
        if e["window"] not in keep_w:
            out.append(f"{e['id']}: window {e['window']} not kept by the census")
        if e["backing"]["session"] not in keep_b:
            out.append(f"{e['id']}: backing session not kept by the census")
        if di.get(e["window"]) != e["di"]:
            out.append(f"{e['id']}: the window's DI moved")
    bad = {w: n for w, n in per.items() if n != draw["k"]}
    if bad:
        out.append(f"windows without K examples: {len(bad)}")
    if len({e["id"] for e in draw["examples"]}) != len(draw["examples"]):
        out.append("an example id twice")
    return out


# --- the loaders and the context (zero renders) -------------------------------------------------------------------------------------

def draw_context(factory, held_files):
    """The draw's context from full_space (imported, never edited): the learned dims and the springs, the gate cap from
    the factory thresholds, the effects' eligible factory files (the census rule: held-out files excluded)."""
    from learn import board_fx as BF
    from learn import full_space as F

    from learn import every_control as EC

    dims = dict(F.dims())
    missing = [p for p in F.SPRING.values() if p not in dims]
    if missing:
        raise SystemExit(f"full_space.dims() lacks the springs {missing}")
    thr = [float(s["parameters/gateThreshold"]) for s in factory.values() if "parameters/gateThreshold" in s]
    gate_u, _ = F.gate_cap_u(thr)
    held = set(held_files)
    files = {e: sorted(f for f, s in factory.items() if e in BF.effects_on(s) and f not in held) for e in D.EFFECTS}
    capped = sorted(f for f in files["delay"] if cap_feedback(BF.block_settings(factory[f], ["delay"], "shipped"))[1])
    return {"feedback_capped_files": len(capped), "dims": dims, "gate_u": gate_u, "springs": set(F.SPRING.values()), "spring_min": F.SPRING_MIN,
            "sigma": F.SIGMA, "keep_p": F.KEEP_P, "mics": list(F.MICS), "free": dict(F.FREE), "factory": factory,
            "fx_files": files, "sections": list(F.SECTIONS), "section_members": dict(F.SECTION_MEMBERS),
            "neutral": {c.path: c.neutral for c in EC.table(F.PACK) if c.path in dims}}


def centre_labels(pool, keep):
    """The census's kept labels with their stored settings (stem_pairs.labels_by_key, read only): [{"key", "amp", "cls",
    "cluster", "select", "settings", "sha"}]."""
    from learn import stem_pairs as SP

    labs = SP.labels_by_key()
    out = []
    for lb in pool["labels"]:
        if lb["key"] not in set(keep):
            continue
        got = labs.get(lb["key"])
        if got is None or got.get("sha") != lb["sha"]:
            raise SystemExit(f"label {lb['key']}: not the pool's (key or sha changed)")
        out.append({"key": lb["key"], "amp": lb["amp"], "cls": lb["cls"], "cluster": lb["cluster"],
                    "select": int(got["select"]), "settings": dict(got["settings"]), "sha": lb["sha"]})
    return out


def used_windows(data=None, before=None):
    """{window id: times drawn} over the parts already drawn (Phase 2: new windows first)."""
    out = {}
    for n in range(0, 1000):
        part = D.part_name(n)
        if part == before:
            break
        p = part_root(part, data) / "draw.json"
        if not p.exists():
            break
        for e in json.loads(p.read_text())["examples"]:
            out[e["window"]] = out.get(e["window"], 0) + 1
    return out


def guard_amend(data=None, entry=None):
    """Refuse unless origin/main's ledger holds phase_board_dial == the declaration, the census's sha256 and
    phase_board_dial_pilot_amend == `board_dial.pilot_amend()`. -> (the ledger entry, the census doc)."""
    from learn import dial_read as R
    from learn import product_parity as PP

    e = PP.main_entry() if entry is None else entry
    cen = R.guard(data, e)
    got = (e or {}).get(D.KEY_PILOT_AMEND)
    if got is None:
        raise SystemExit(f"origin/main's ledger has no {D.KEY_PILOT_AMEND}: merge the pilot's amendment first")
    if got != D.pilot_amend():
        raise SystemExit(f"origin/main's {D.KEY_PILOT_AMEND} is not this code's: the code moved after the seal")
    why = bank_outcome_refusal(e, R.paths(data)["outcome"])
    if why:
        raise SystemExit(why)
    return e, cen


def bank_outcome_refusal(entry, outcome_path):
    """The PR #739 review's F3: the pilot needs Phase 0's sealed outcome: origin/main's phase_board_dial_bank_outcome
    with the code DBK-reads, its sha256 that of outcome.json, and outcome.json's own code DBK-reads. -> why, or None."""
    from learn import board as B

    rec = (entry or {}).get(D.KEY_BANK_OUT)
    if not rec:
        return (f"origin/main's ledger has no {D.KEY_BANK_OUT}: run `dial_read outcome` and seal it on main first "
                f"(the pilot's draw needs it, so the draw key is sealed after it)")
    if rec.get("code") != D.DBK_READS:
        return f"{D.KEY_BANK_OUT} is {rec.get('code')!r}, not {D.DBK_READS}: the pilot does not run"
    p = pathlib.Path(outcome_path)
    if not p.exists():
        return f"{p}: no Phase 0 outcome on this machine"
    if rec.get("sha256") != B.file_sha(p):
        return f"{p} is not the sealed {D.KEY_BANK_OUT} (sha256 differs)"
    if json.loads(p.read_text()).get("code") != D.DBK_READS:
        return f"{p}: its code is not {D.DBK_READS}"
    return None


def batch_guard(part, data=None, entry=None):
    """BATCH_GUARD_RULE (the PR #745 review's F2): a batch's draw, renders and separations refuse unless the pilot's
    sealed result leads to a batch and DRT's sealed outcome allows it (`dial_read.pilot_result('batch')`); the pilot
    and its smoke run pass."""
    if part == D.PILOT_PART:
        return None
    from learn import dial_read as R

    return R.pilot_result("batch", data, entry)


def sealed_draw(part, data=None, entry=None):
    """The part's draw.json, refused unless its sha256 is origin/main's draw key (`board_dial.draw_key`)."""
    from learn import board as B
    from learn import product_parity as PP

    e, _ = guard_amend(data, entry)
    p = part_root(part, data) / "draw.json"
    if not p.exists():
        raise SystemExit(f"{p}: no draw (`dial_fans draw --part {part}` first)")
    why = PP.seal_refusal(e, D.draw_key(part), B.file_sha(p))
    if why:
        raise SystemExit(why)
    return json.loads(p.read_text())


def examples_of(part, data=None, smoke=False, entry=None):
    """The sealed draw and its examples for the spend steps (bank, renders, separations, features, verify): a batch's
    also pass BATCH_GUARD_RULE (F2)."""
    d = sealed_draw(part, data, entry)
    batch_guard(part, data, entry)
    return d, (smoke_examples(d) if smoke else d["examples"])


def cmd_draw(a):
    """draw.json (once, zero renders): its sha256 is printed for the ledger's draw key."""
    from learn import board as B
    from learn import board_delay_twins as TW
    from learn import board_fx as BF
    from learn import stem_pairs as SP

    _, cen = guard_amend(a.data_dir)
    batch_guard(a.part, a.data_dir)                                     # F2: a batch's spend waits on DRT
    p = part_root(a.part, a.data_dir) / "draw.json"
    if p.exists():
        raise SystemExit(f"{p} exists: a draw is written once")
    pool, _, _, _ = bank_files(a.data_dir)
    ctx = draw_context(BF.load_factory(), TW.held_out_files(a.data_dir))
    secs = SP.section_list(pool["backings"])
    doc = draw_doc(a.part, pool["windows"], cen, centre_labels(pool, cen["labels"]), secs, ctx,
                   used=used_windows(a.data_dir, before=a.part))
    doc["census_sha256"] = B.file_sha(census_path(a.data_dir))
    doc["sections"] = {s["sid"]: {**s, "group": g, "dir": pool["backings"][g][s["session"]]["dir"],
                                  "stems": pool["backings"][g][s["session"]]["stems"]}
                       for g, ss in secs.items() for s in ss
                       if any(e["backing"]["sid"] == s["sid"] for e in doc["examples"])}
    doc["bank_check"] = SP.BANK_CHECK
    doc["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    probs = draw_problems(doc, cen, pool["windows"])
    if probs:
        raise SystemExit(f"the draw has problems: {probs[:5]}")
    text = dumps(doc)
    write_once_text(p, text)
    print(f"DRAW {a.part} DONE: {json.dumps(doc['counts'])}; for the ledger's {D.draw_key(a.part)}: sha256 "
          f"{sha_text(text)}", flush=True)


# --- the backing sections (CPU) -----------------------------------------------------------------------------------------------------

def cmd_bank(a):
    """Each used backing section as stem_pairs.bank_section builds it -> bank/<sid>.npy and its row (resumable). A
    section with a problem stops the part when its draw names a check; a stored draw names none and only records it."""
    import numpy as np

    from learn import board as B
    from learn import stem_pairs as SP

    draw, ex = examples_of(a.part, a.data_dir, a.smoke)
    pth = fan_paths(a.part, a.data_dir, a.smoke)
    refuse_if_stopped(pth)
    check = SP.bank_check_of(draw)
    done = rows_by_id(pth["rows"], "bank")
    for sid in sorted({e["backing"]["sid"] for e in ex}):
        if sid in done:
            continue
        disk_guard()
        sec = draw["sections"][sid]
        arr, pans = SP.bank_section(sec)
        act = SP.bank_activity(arr, check)
        probs = SP.bank_problems(arr, sec["stems"], act)
        SP.save_array(pth["bank"] / f"{sid}.npy", arr.astype(np.float32))
        append_fan_row(pth["rows"] / "bank.jsonl", {"id": sid, "activity": act, "pans": pans,
                                                     "sha256": B.file_sha(pth["bank"] / f"{sid}.npy"),
                                                     "problems": probs})
        if probs and "bank_check" in draw:
            stop_fans(pth, "bank", f"section {sid}: {'; '.join(probs)}", act)
    print(f"BANK {a.part}{' smoke' if a.smoke else ''} DONE", flush=True)


def disk_guard():
    from learn import product_parity as PP

    PP.disk_guard()


# --- the renders and the mixes (the main venv; at most 3 render processes) ---------------------------------------------------------

def render_lufs(y):
    """The render's integrated loudness and its two halves' (song_aug.lufs; pretrain_set.half_slices)."""
    import numpy as np

    from learn import pretrain_set as PS
    from learn import song_aug as SA

    y = np.asarray(y, np.float64)
    return float(SA.lufs(y)), [float(SA.lufs(y[s])) for s in PS.half_slices().values()]


def flac_write(path, y):
    """y as 24-bit FLAC, scaled under full scale when its peak passes it. -> (the decoded float32 times the scale, the
    scale)."""
    import numpy as np
    import soundfile as sf

    from learn import stem_pairs as SP

    y = np.asarray(y, np.float64)
    peak = float(np.max(np.abs(y))) if len(y) else 0.0
    scale = max(1.0, peak / 0.999) if math.isfinite(peak) else 1.0
    p = pathlib.Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.stem + ".tmp.flac")
    sf.write(str(tmp), (y / scale).astype(np.float32), SP.SR, subtype="PCM_24", format="FLAC")
    tmp.replace(p)
    return flac_read(p, scale), scale


def flac_read(path, scale=1.0):
    import numpy as np
    import soundfile as sf

    x, _ = sf.read(str(path), dtype="float32")
    return (np.asarray(x, np.float32) * np.float32(scale)).astype(np.float32)


def kept_render_ids(ids, smoke=False, seed=D.DIAL_SEED, eligible=None):
    """(Pure.) The renders kept as files: every smoke example, else KEEP_RENDERS seeded ids (drawn from `eligible`
    when given: the examples the lag rule can read, board_dial.LAG_RULE_2026_12_17) and the first REPEAT_FIRST."""
    ids = list(ids)
    if smoke:
        return set(ids)
    pool = sorted(ids) if eligible is None else sorted(set(ids) & set(eligible))
    pick = random.Random(f"{seed}|keep-renders").sample(pool, min(D.KEEP_RENDERS, len(pool)))
    return set(pick) | set(ids[:D.REPEAT_FIRST])


def lag_split(lags, rendered_settings):
    """(Pure.) LAG_RULE_2026_12_17: the kept renders' lags split into those the rule reads (the rendered preset
    `board_dial.lag_eligible`) and those recorded beside. -> (rule {id: lag}, beside {id: lag})."""
    rule = {i: v for i, v in lags.items() if D.lag_eligible(rendered_settings[i])}
    return rule, {i: v for i, v in lags.items() if i not in rule}


def mix_and_keep(pth, e, y, keep):
    """One render's mix (stem_pairs.mix_of on its backing) stored as FLAC and, when kept, the render itself stored as
    float64: the very samples `render_sha256` hashes, so verify rebuilds the mix to `mix_float_sha256` (a float32 copy
    did not: the smoke stop of 2026-12-17). -> the row's fields {render_sha256, mix_sha256, mix_scale,
    mix_float_sha256, gains}."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import stem_pairs as SP

    y = np.asarray(y, np.float64)
    mid, gains = SP.mix_of(y, np.load(pth["bank"] / f"{e['backing']['sid']}.npy"),
                           {"id": e["id"], **{m: e[m] for m in MIX_KEYS}})
    dec, scale = flac_write(pth["mix"] / f"{e['id']}.flac", mid)
    if keep:
        SP.save_array(pth["renders"] / f"{e['id']}.npy", y)
    return {"render_sha256": AM.audio_sha(y), "mix_sha256": SP.mid_sha(dec), "mix_scale": scale,
            "mix_float_sha256": SP.mid_sha(mid), "gains": gains}


def load_render(pth, i):
    """A kept render as stored (float64). -> y float64."""
    import numpy as np

    return np.load(pth["renders"] / f"{i}.npy").astype(np.float64)


def rebuilt_mix_sha(pth, e, y):
    """The mix rebuilt from a render and the example's backing, hashed as `mix_float_sha256` is. -> sha256."""
    import numpy as np

    from learn import stem_pairs as SP

    mid, _ = SP.mix_of(np.asarray(y, np.float64), np.load(pth["bank"] / f"{e['backing']['sid']}.npy"),
                       {"id": e["id"], **{m: e[m] for m in MIX_KEYS}})
    return SP.mid_sha(mid)


def render_one(make, di32, p):
    """One preset through a DI section (board_fx_build.render_doc: a fresh process, one silent prime, 0 s of preroll).
    -> (y float64, lufs, halves, why refused or None)."""
    import numpy as np

    from learn import board as B
    from learn import board_fx_build as FB
    from learn import stem_pairs as SP

    y = np.asarray(FB.render_doc(make, di32, B.preset_doc(p["select"], p["settings"])), np.float64)
    if len(y) != SP.N_SEC or not np.isfinite(y).all():
        return y, None, [None, None], f"the render is not {SP.N_SEC} finite samples"
    lu, halves = render_lufs(y)
    return y, lu, halves, D.lufs_refusal(lu, halves)


def cmd_render(a):
    """One shard of the renders: each example (or, C3, its next alternate) through its window's measured DI section;
    the loudness recorded; the mix made and stored as FLAC; the render kept only where `kept_render_ids` says. The
    first REPEAT_FIRST examples render twice: bit-exact, else a stop."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import board as B
    from learn import board_fx_build as FB
    from learn import board_retrain as T
    from learn import product_parity as PP
    from learn import stem_pairs as SP

    draw, ex = examples_of(a.part, a.data_dir, a.smoke)
    pth = fan_paths(a.part, a.data_dir, a.smoke)
    refuse_if_stopped(pth)
    k, n = SP.parse_shard(a.shard)
    done = rows_by_id(pth["rows"], "render")
    mine = [e for e in SP.mine(ex, k, n) if e["id"] not in done]
    if not mine:
        print(f"RENDER {a.part} {k}/{n}: nothing to do", flush=True)
        return
    wroot = SP.paths(T.pairs_root(a.data_dir))
    wrows = SP.rows_of(T.pairs_root(a.data_dir), "windows")
    keep = kept_render_ids([e["id"] for e in ex], a.smoke,
                           eligible={e["id"] for e in ex if D.lag_eligible(e["settings"])})
    first = {e["id"] for e in ex[:D.REPEAT_FIRST]}
    PP.machine_check()
    make = FB.gate()
    t0 = time.time()
    for j, e in enumerate(mine):
        disk_guard()
        wf = wroot["windows"] / f"{e['window']}.npy"
        if B.file_sha(wf) != (wrows.get(e["window"]) or {}).get("sha256"):
            stop_fans(pth, "render", f"window {e['window']}: its file is not the bank's measured section")
        di32 = np.load(wf)
        row = {"id": e["id"], "shard": f"{k}/{n}", "tried": []}
        for alt, p in enumerate([e] + e["alternates"]):
            y, lu, halves, why = render_one(make, di32, p)
            row["tried"].append({"alt": alt, "lufs": lu, "lufs_halves": halves, "refused": why})
            if why is None:
                break
        else:
            row["refused_all"] = True
            append_fan_row(pth["rows"] / f"render-{k}of{n}.jsonl", row)
            continue
        if e["id"] in first:
            y2, _, _, _ = render_one(make, di32, p)
            row["repeat"] = {"first": AM.audio_sha(y), "second": AM.audio_sha(y2),
                             "equal": AM.audio_sha(y) == AM.audio_sha(y2)}
            if not row["repeat"]["equal"]:
                append_fan_row(pth["rows"] / f"render-{k}of{n}.jsonl", row)
                stop_fans(pth, "render", f"{e['id']}: the repeat render is not bit-exact", row["repeat"])
        row.update({"alt": alt, "lufs": lu, "lufs_halves": halves, **mix_and_keep(pth, e, y, e["id"] in keep),
                    "kept_render": e["id"] in keep})
        append_fan_row(pth["rows"] / f"render-{k}of{n}.jsonl", row)
        if j % 25 == 0:
            print(f"render {a.part} {k}/{n}: {j + 1}/{len(mine)} ({time.time() - t0:.0f} s)", flush=True)
    print(f"RENDER {a.part} {k}/{n} DONE: {len(mine)} in {time.time() - t0:.0f} s", flush=True)


# --- the separations (the msst venv, MPS; one MPS job; never beside a render) -------------------------------------------------------

def separate_batch(sep, mids):
    """X-LANCE on several 10-s mids in one forward pass (`direct_stems.XLanceG`'s steps: two equal channels at 44.1 kHz,
    one chunk, the mean of the output channels, back to 48 kHz); batch 1 is the product's own call, `sep(mid)`."""
    import numpy as np

    from learn import direct_stems as DS
    from learn import separator_screen as SCR

    if len(mids) == 1:
        return [np.asarray(sep(np.asarray(mids[0], np.float64)), np.float32)]
    import torch

    ys = [SCR.to44(np.asarray(m, np.float64)) for m in mids]
    n = len(ys[0])
    if any(len(y) != n for y in ys) or n != DS.XL_CHUNK:
        raise ValueError(f"a batch needs one {DS.XL_CHUNK}-sample chunk each")
    x = torch.from_numpy(np.stack([np.stack([y, y]) for y in ys]).astype(np.float32)).to(sep.device)
    with torch.no_grad():
        out = sep.model(x).float().cpu().numpy()
    res = []
    for i, m in enumerate(mids):
        o = np.zeros((2, n))
        z = out[i].reshape(2, -1)
        k = min(n, z.shape[-1])
        o[:, :k] = z[:, :k]
        res.append(np.asarray(SCR.to48(o.mean(0), len(m)), np.float32))
    return res


def match_db(a, b):
    """dB of the difference against the reference's level (board_retrain.db_diff)."""
    import numpy as np

    from learn import board_retrain as T

    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    return T.db_diff(float(np.sqrt(np.mean(a ** 2))), float(np.sqrt(np.mean((a - b) ** 2))))


def throughput_choice(rec, bound=D.SEP_MATCH_DB):
    """(Pure.) The batch the separations run at: the fastest (seconds a stem) of those whose stems all match the
    unbatched ones within `bound` dB and ran without an error; batch 1 when none does. rec: {"1": {"s_a_stem",
    "worst_db", "error"}, "2": ...}."""
    ok = [b for b, r in rec.items() if str(b) == "1" or (not r.get("error") and r.get("worst_db") is not None
                                                         and r["worst_db"] <= bound)]
    return int(min(ok, key=lambda b: (rec[b]["s_a_stem"], int(b))))


def sep_machine_check():
    """Separations never beside a render, and one MPS job: refuse while a render or another MPS job runs
    (`dial_read.blockers`, this process's own tree left out)."""
    from learn import dial_read as R

    got = R.blockers()
    if got:
        raise SystemExit(f"separations never run beside a render or another MPS job: {got[:4]}")


def cmd_separate(a):
    """The throughput check first (THROUGHPUT_MIXES mixes at batch 1, 2 and 4; throughput.json once), then each
    rendered mix through X-LANCE at the chosen batch, the stem stored as FLAC (resumable)."""
    import numpy as np

    from learn import board as B
    from learn import direct_stems as DS
    from learn import stem_pairs as SP
    from learn import trusted_data as TD

    _, ex = examples_of(a.part, a.data_dir, a.smoke)
    pth = fan_paths(a.part, a.data_dir, a.smoke)
    refuse_if_stopped(pth)
    sep_machine_check()
    ren = rows_by_id(pth["rows"], "render")
    ids = [e["id"] for e in ex if e["id"] in ren and not ren[e["id"]].get("refused_all")]
    miss = [e["id"] for e in ex if e["id"] not in ren]
    if miss:
        raise SystemExit(f"{len(miss)} examples not rendered yet: the renders finish first")
    sep = DS.stem_separator(TD.SEP, a.device)
    done = rows_by_id(pth["rows"], "sep")

    def mid_of(i):
        return flac_read(pth["mix"] / f"{i}.flac", ren[i]["mix_scale"])

    def store(i, stem, batch, secs):
        stem = np.asarray(stem, np.float32)
        dec, scale = flac_write(pth["stems"] / f"{i}.flac", stem)
        append_fan_row(pth["rows"] / f"sep-{a.device}.jsonl",
                       {"id": i, "batch": batch, "seconds": secs, "stem_sha256": SP.mid_sha(dec), "stem_scale": scale,
                        "problems": SP.stem_problems(dec), "mix_sha256": SP.mid_sha(mid_of(i))})
    batch = 1
    if not a.smoke:
        if not pth["throughput"].exists():
            first = ids[:D.THROUGHPUT_MIXES]
            rec, ref = {}, {}
            for b in D.SEP_BATCHES:
                t0 = time.time()
                outs, worst, err = {}, None, None
                try:
                    for j in range(0, len(first), b):
                        grp = first[j:j + b]
                        for i, s in zip(grp, separate_batch(sep, [mid_of(i) for i in grp])):
                            outs[i] = s
                except (ValueError, RuntimeError) as x:
                    err = str(x)[:300]
                secs = time.time() - t0
                if b == 1:
                    ref = outs
                    for i in first:
                        if i not in done:
                            store(i, outs[i], 1, secs / len(first))
                elif not err:
                    worst = max(match_db(ref[i], outs[i]) for i in first)
                rec[str(b)] = {"s_a_stem": secs / max(1, len(first)), "worst_db": worst if b > 1 else None,
                               "error": err, "n": len(first)}
            choice = throughput_choice(rec)
            write_once_text(pth["throughput"], dumps({"schema": FAN_SCHEMA["throughput"], "by_batch": rec,
                                                      "batch": choice, "bound_db": D.SEP_MATCH_DB,
                                                      "time": time.strftime("%Y-%m-%d %H:%M:%S")}))
            done = rows_by_id(pth["rows"], "sep")
        batch = json.loads(pth["throughput"].read_text())["batch"]
    todo = [i for i in ids if i not in done]
    t0 = time.time()
    for j in range(0, len(todo), batch):
        disk_guard()
        if j % (25 * batch) == 0:
            sep_machine_check()
        grp = todo[j:j + batch]
        s0 = time.time()
        for i, s in zip(grp, separate_batch(sep, [mid_of(i) for i in grp])):
            store(i, s, batch, (time.time() - s0) / len(grp))
        if j % (100 * batch) == 0:
            print(f"separate {a.part}: {j + len(grp)}/{len(todo)} ({time.time() - t0:.0f} s)", flush=True)
    print(f"SEPARATE {a.part}{' smoke' if a.smoke else ''} DONE: {len(todo)} at batch {batch} in "
          f"{time.time() - t0:.0f} s", flush=True)


# --- the features (CPU) -----------------------------------------------------------------------------------------------------------

def encode_named(c, cm, s, sm, k, km):
    """(numpy arrays.) Every head's unit value where it sounds (None elsewhere): {"cont": {name}, "sw": {name}, "cat":
    {name}}."""
    from learn import full_space as F

    return {"cont": {n: (float(c[j]) if cm[j] else None) for j, n in enumerate(F.CONT)},
            "sw": {n: (int(s[j]) if sm[j] else None) for j, n in enumerate(F.SW)},
            "cat": {n: (int(k[j]) if km[j] else None) for j, n in enumerate(F.CAT)}}


def preset_of(e, alt):
    return e if not alt else e["alternates"][alt - 1]


def cmd_features(a):
    """Each separated example's features (CPU, resumable): the stem's and the mix's uint8 mel halves and half loudness,
    the stem's lag features, the label (full_space.encode of the rendered preset) and the class; centres.json once."""
    import numpy as np

    from learn import dial_net as N
    from learn import full_space as F
    from learn import local_objective as LO
    from learn import pretrain_set as PS
    from learn import song_aug as SA
    from learn import stem_pairs as SP

    _, ex = examples_of(a.part, a.data_dir, a.smoke)
    pth = fan_paths(a.part, a.data_dir, a.smoke)
    refuse_if_stopped(pth)
    k, n = SP.parse_shard(a.shard)
    ren, sep = rows_by_id(pth["rows"], "render"), rows_by_id(pth["rows"], "sep")
    done = rows_by_id(pth["rows"], "features")
    sl = PS.half_slices()
    pth["features"].mkdir(parents=True, exist_ok=True)
    todo = [e for e in SP.mine(ex, k, n) if e["id"] in sep and e["id"] not in done]
    for e in todo:
        disk_guard()
        r = ren[e["id"]]
        stem = flac_read(pth["stems"] / f"{e['id']}.flac", sep[e["id"]]["stem_scale"]).astype(np.float64)
        mix = flac_read(pth["mix"] / f"{e['id']}.flac", r["mix_scale"]).astype(np.float64)
        z, lufs = {}, np.zeros((2, 2), np.float32)
        for ci, (name, y) in enumerate((("stem", stem), ("mix", mix))):
            hm = PS.halves_mel(y)
            for hi, h in enumerate(("A", "B")):
                z[f"{name}_{h}"] = hm[h]
                lufs[ci, hi] = SA.lufs(y[sl[h]])
                if name == "stem":
                    z[f"lag_{h}"] = N.lag_features(PS.dequant(hm[h]))
        p = preset_of(e, r["alt"])
        c, cm, s, sm, kk, km, amp = F.encode(LO.tdict(p["settings"]), p["amp"])
        cls = -1 if p["cls"] is None else int(p["cls"] == "crunch")
        np.savez(pth["features"] / f"{e['id']}.npz", lufs=lufs, c=c, cm=cm, s=s, sm=sm, k=kk, km=km, a=amp,
                 cls=np.int64(cls), render_lufs=np.float32(r["lufs"]), **z)
        append_fan_row(pth["rows"] / f"features-{k}of{n}.jsonl", {"id": e["id"], "alt": r["alt"]})
    if k == 0 and not pth["centres"].exists():
        write_centres(pth, ex)
    print(f"FEATURES {a.part}{' smoke' if a.smoke else ''} {k}/{n} DONE: {len(todo)}", flush=True)


def write_centres(pth, ex):
    """centres.json (once): every centre label's encoding as the read's Cen takes it (each label key once)."""
    from learn import full_space as F
    from learn import local_objective as LO
    from learn import stem_pairs as SP

    labs = SP.labels_by_key()
    keys = sorted({p["centre"] for e in ex for p in [e] + e["alternates"]})
    out = {}
    for key in keys:
        amp = key.rsplit("|", 1)[-1]
        c, cm, s, sm, kk, km, _ = F.encode(LO.tdict(labs[key]["settings"]), amp)
        out[key] = {"amp": amp, **encode_named(c, cm, s, sm, kk, km)}
    write_once_text(pth["centres"], dumps({"schema": FAN_SCHEMA["centres"], "centres": out}))


# --- the checks ---------------------------------------------------------------------------------------------------------------------

def render_check(ex, rows):
    """(Pure.) verify renders: every example rendered or refused with every alternate; the counts of the refusals and
    of the alternates taken; the repeats; the quiet renders (C3's beside cut). -> (faults, numbers)."""
    miss = [e["id"] for e in ex if e["id"] not in rows]
    faults = [f"{len(miss)} examples neither rendered nor refused"] if miss else []
    rep = [r["repeat"] for r in rows.values() if r.get("repeat")]
    if any(not x["equal"] for x in rep):
        faults.append("a repeat render is not bit-exact")
    ok = [r for r in rows.values() if not r.get("refused_all")]
    calls = sum(len(r["tried"]) for r in rows.values()) + len(rep)
    nums = {"examples": len(ex), "rendered": len(ok), "refused_all": sum(bool(r.get("refused_all")) for r in rows.values()),
            "alternates_taken": sum(1 for r in ok if r.get("alt")), "render_calls": calls,
            "renders": 2 * calls,                          # each call: one silent prime and the kept render
            "refusals": sum(1 for r in rows.values() for t in r["tried"] if t["refused"]),
            "quiet": sum(1 for r in ok if D.quiet(r.get("lufs"))), "repeats": len(rep)}
    nums["class_counts"] = D.class_counts(ex, {i: r.get("alt") or 0 for i, r in rows.items()      # the audit's call
                                               if not r.get("refused_all")})
    stop = D.refused_stop(ex, rows)
    nums["refused_stop"] = stop
    if stop:
        faults.append(stop)
    return faults, nums


def stem_check(ids, sep_rows):
    """(Pure.) verify stems: every rendered example separated, each stem without problems. -> faults."""
    miss = [i for i in ids if i not in sep_rows]
    bad = [i for i in ids if i in sep_rows and sep_rows[i]["problems"]]
    return ([f"{len(miss)} rendered examples not separated"] if miss else []) + \
        ([f"stems with problems: {bad[:5]}"] if bad else [])


def merge_verify(pth, stage, numbers):
    p = pth["verify"]
    doc = json.loads(p.read_text()) if p.exists() else {"schema": FAN_SCHEMA["verify"]}
    doc[stage] = {**numbers, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(dumps(doc))


def cmd_verify(a):
    """verify --stage draw|renders|stems (FAN_CHECK_RULE): a fault writes STOPPED.json and exits 2; the numbers go to
    verify.json."""
    import numpy as np

    from analysis.aligned import estimate_lag

    from learn import audibility_measure as AM
    from learn import board_retrain as T
    from learn import rank_margin as RM
    from learn import stem_pairs as SP

    draw, ex = examples_of(a.part, a.data_dir, a.smoke)
    pth = fan_paths(a.part, a.data_dir, a.smoke)
    refuse_if_stopped(pth)
    if a.stage == "draw":
        pool, _, _, _ = bank_files(a.data_dir)
        cen = json.loads(census_path(a.data_dir).read_text())
        probs = draw_problems(draw, cen, pool["windows"])
        if probs:
            stop_fans(pth, "draw", "; ".join(probs[:5]), {"problems": len(probs)})
        merge_verify(pth, "draw", {"counts": draw["counts"]})
        print(f"VERIFY DRAW PASSES: {json.dumps(draw['counts'])}", flush=True)
        return
    rows = rows_by_id(pth["rows"], "render")
    wroot = SP.paths(T.pairs_root(a.data_dir))
    byid = {e["id"]: e for e in ex}
    if a.stage == "renders":
        faults, nums = render_check(ex, rows)
        if faults:
            stop_fans(pth, "renders", "; ".join(faults), nums)
        lags = {}
        for i, r in rows.items():
            if r.get("kept_render"):
                y = load_render(pth, i)
                di = np.load(wroot["windows"] / f"{byid[i]['window']}.npy").astype(np.float64)[SP.TRIM:SP.TRIM + SP.N_SEC]
                try:
                    lags[i] = int(RM.gcc_lag(y, di, below_hz=2000))
                except ValueError:
                    lags[i] = None
        rule, beside = lag_split(lags, {i: preset_of(byid[i], rows[i].get("alt") or 0)["settings"] for i in lags})
        ok, lag_nums = T.render_lag_check(list(rule.values()))
        nums.update({"render_lag": lag_nums, "render_lag_ok": ok, "lags": rule, "lags_beside": beside,
                     "lag_rule": "board_dial.LAG_RULE_2026_12_17"})
        merge_verify(pth, "renders", nums)
        print(f"VERIFY RENDERS: {json.dumps({k: v for k, v in nums.items() if k not in ('lags', 'lags_beside')})}",
              flush=True)
        if not ok:
            stop_fans(pth, "renders", f"the render lag rule fails: {lag_nums}", nums)
        return
    sep = rows_by_id(pth["rows"], "sep")
    ids = sorted(i for i, r in rows.items() if not r.get("refused_all"))
    faults = stem_check(ids, sep)
    if faults:
        stop_fans(pth, "stems", "; ".join(faults))
    lag_ok, lags, eq, stored = {}, {}, {}, {}
    for i in sorted(i for i in ids if rows[i].get("kept_render")):
        st = flac_read(pth["stems"] / f"{i}.flac", sep[i]["stem_scale"]).astype(np.float64)
        y = load_render(pth, i)
        stored[i] = AM.audio_sha(y) == rows[i]["render_sha256"]
        try:
            lags[i] = int(estimate_lag(st, [y]))
        except ValueError:
            lags[i] = None
        lag_ok[i] = T.stem_lag_ok2(lags[i])
        eq[i] = rebuilt_mix_sha(pth, byid[i], y) == rows[i]["mix_float_sha256"]
    prod = {}
    sep_machine_check()                                   # the review's S2: an MPS step; no render or other MPS job beside
    for i in SP.seeded_pick(ids, T.P4["product_checks"], "dial-product"):
        got = SP.product_check(flac_read(pth["mix"] / f"{i}.flac", rows[i]["mix_scale"]), "mps",
                               pth["checks"] / i).astype(np.float64)
        prod[i] = match_db(flac_read(pth["stems"] / f"{i}.flac", sep[i]["stem_scale"]), got)
    first = ids[:D.DISK_RATE_FIRST]
    mb = sum((pth["mix"] / f"{i}.flac").stat().st_size + (pth["stems"] / f"{i}.flac").stat().st_size
             + ((pth["features"] / f"{i}.npz").stat().st_size if (pth["features"] / f"{i}.npz").exists() else 0)
             for i in first) / max(1, len(first)) / 2 ** 20
    share = sum(lag_ok.values()) / len(lag_ok) if lag_ok else None
    nums = {"stems": len(ids), "stem_vs_render": lags, "stem_lag_ok_share": share, "mix_rebuilt_equal": eq,
            "render_stored_equal": stored,
            "product_db": prod, "mb_an_example": mb, "batch": sep[ids[0]]["batch"] if ids else None}
    merge_verify(pth, "stems", nums)
    reports = []
    if share is not None and share < T.CALIBRATED["stem_lag_min_share"] - 1e-12:
        reports.append(f"the stem-vs-render lag holds on {share:.3f}")
    if not all(eq.values()):
        reports.append(f"mixes that do not rebuild: {sorted(i for i, v in eq.items() if not v)}")
    far = {i: v for i, v in prod.items() if not (v is not None and v <= T.P4["product_db"])}
    if far:
        reports.append(f"product-path checks over {T.P4['product_db']} dB: {far}")
    print(f"VERIFY STEMS: {len(ids)} stems, lag share {share}, rebuilt {sum(eq.values())}/{len(eq)}, product "
          f"{ {k: round(v, 1) for k, v in prod.items()} }, {mb:.2f} MB an example; reports: {reports or 'none'}",
          flush=True)
    if reports:
        stop_fans(pth, "stems", "; ".join(reports), {k: v for k, v in nums.items() if k != "stem_vs_render"})


def cmd_idle(a):
    """Exit 0 only when no render and no other MPS job runs (the chain's assertion before a separation or a fit)."""
    sep_machine_check()
    print("IDLE: no render and no other MPS job", flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.dial_fans", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("census")
    c.add_argument("--data-dir", default=None)
    for name, fn in (("draw", cmd_draw), ("bank", cmd_bank), ("render", cmd_render), ("separate", cmd_separate),
                     ("features", cmd_features), ("verify", cmd_verify), ("idle", cmd_idle)):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        p.set_defaults(fn=fn)
        if name == "idle":
            continue
        p.add_argument("--part", default=D.PILOT_PART)
        if name != "draw":
            p.add_argument("--smoke", action="store_true")
        if name in ("render", "features"):
            p.add_argument("--shard", default="0/1")
        if name == "separate":
            p.add_argument("--device", default="mps", choices=("mps", "cpu"))
        if name == "verify":
            p.add_argument("--stage", required=True, choices=("draw", "renders", "stems"))
    a = ap.parse_args(argv)
    if a.cmd == "census":
        census(a.data_dir)
    else:
        if a.cmd == "draw":
            a.smoke = False
        a.fn(a)


if __name__ == "__main__":
    main()
