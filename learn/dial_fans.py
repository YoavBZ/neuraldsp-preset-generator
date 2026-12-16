"""brd-dial's fans (`learn/board_dial.py`; ledger `board` `phase_board_dial`). Unit U1: the census, at zero renders and zero
separations. The fan builder (draw, render, separate, features, verify) is U3's and joins this file later.

    $MAIN -m learn.dial_fans census --data-dir ~/ndsp-presets      # -> <data>/board-dial/census.json (once)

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


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.dial_fans", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("census")
    c.add_argument("--data-dir", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "census":
        census(a.data_dir)


if __name__ == "__main__":
    main()
