"""brd-search's stock dry guitars and its real-label band (unit U2 of the brd-search plan; ledger `board`
`phase_board_search`; the interface in `learn/board_search.py`'s docstring). Zero renders.

    $MAIN -m learn.board_carriers pool --data-dir ~/ndsp-presets      # the stock list, once (search/pool.json)
    $MAIN -m learn.board_carriers band --data-dir ~/ndsp-presets      # the label band, once (search/band.json)
    $MAIN -m learn.board_carriers carriers --stem FILE --cls clean|crunch --data-dir ~/ndsp-presets

Run order (the plan's runs, step 1): `board_screen draw` first (both `pool` and `band` read the screen's draw.json:
the pool prints its overlap with every screen song, and the band leaves the screen's truths out, the orchestrator's
call), then `pool`, then `band`; their sha256 go into `phase_board_search_screen_draw` with the screen's draw.json.

**pool** (`POOL_RULE`): the clean-DI library's sections that `prior_probe hours` counts as trusted (`library_rules`,
the same rules: training_ok, clean, disjoint, library split, no left-out or held band, no held-out file, no reserve DI,
no user DI mark, no hum superset, no route-3 from-scratch draw section), then, each counted by name (`POOL_FILTERS`):
the library's own gain tag (`CLASS_TAGS`); the listener's bad-DI sections (`loudness_step.EXCLUDE_DI`, "only a single
note"); a DI file with a unit on a sealed list (route 3's fresh draw, the reserve, sitting 2; V-real and NS by band
and session); a DI file, session or player of any board song (drawn, spare or dropped; a real song's artist as a
player) or screen song (printed: expected zero); Silent Waves and Drowning. Each kept section's descriptors
(`CARRIER_DESCRIPTORS`): the library's stored onset rate, and the median pitch and its spread from one
autocorrelation estimator (`pitch_stats`). Refuses (writes nothing) under `POOL_MIN` in either class, printing the
counts by the library's gain tag, for the orchestrator.

**band** (`BAND_RULE`): every stored C2 and C2r label (`ladder_ear.labels`, 665; each unit read from C2's and C2r's own
records, `label_units`, since the board inventory holds only C3r's read units) of a class; labels of units the user's
scope pages dropped left out first (trusted data; counted), then `board_search.label_exclusions` with all 16
drawn board songs, the units on a sealed list and the screen's songs; `band_leaks` must be empty; then
`board_search.band_of` per (class, amp) over the searched continuous dims (`band_specs`). Counts per cell printed.

**carriers**: a song's `matched-4` (`song_carriers`: the stem's descriptors by the same functions, then
`board_search.match_carriers` on the class's pool rows), `fixed-2` (`fixed_rows`, a1/plan.json's pair as shipped).
`carrier_audio` loads a carrier as the product loads its stock DIs (the section with its 0.25-s lead-in, then
`song_bank.measure`). `join` and `split` are the joined one-process path (amendment 4): the carriers end to end with
`JOIN_GAP_S` of silence between them, one render, cut back into each carrier's segment (U4 proves a segment equals a
separate primed render; the screen renders the same path).

Pure parts are tested in tests/test_board_carriers.py; no numpy at import.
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

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_search as S  # noqa: E402

SR = 48000
SEC_S, LEAD_S = 10.0, 0.25             # `pretrain_set.SEC_S`, `TRIM_S`: a carrier is 10.25 s, its lead-in first
CLASS_TAGS = {"clean": ("clean", "crunch"), "crunch": ("clean", "crunch")}   # the library's gain tags per class
CLASS_TAGS_CALL = {
    "call": "option (a): crunch songs draw carriers from the clean- and crunch-tagged sections together (one pool for "
            "both classes: 206 sections on 15 DI files, counted dry 2026-12-01)",
    "by": "the orchestrator, technical call, 2026-12-01",
    "why": "the library's gain tag describes the source song's amp, not the dry playing; matching is by the stem's onset "
           "rate and pitch",
    "instead_of": "the plan's rule, each class by its own tag: crunch was 1 section on 1 DI file, under POOL_MIN",
}
BAD_DI = ("lib-7c49adcae77c", "lib-46bffb8cc749", "lib-7e57b8e2aa3b")   # `loudness_step.EXCLUDE_DI` (tested equal)
POOL_FILTERS = ("not trusted by prior_probe hours' rules", "gain tag not the class's",
                "a listener's bad-DI section", "a DI file with a unit on a sealed list",
                "a board song's DI file", "a board song's session", "a board song's player",
                "a screen song's DI file", "a screen song's session", "a screen song's player",
                "Silent Waves or Drowning")
OVERLAP_FILTERS = POOL_FILTERS[4:10]   # printed: expected zero (the library holds no GOAT, BKS or panel file)
BAND_ROW_DROPS = ("a label of no unit record", "a label of no class", "a label of a unit not kept on a scope page",
                  "a label of Silent Waves or Drowning (by band or DI path)")
OUT_WORDS = tuple(" ".join(b.lower().split()) for b in B.OUT_BANDS)   # "silent waves", "drowning"
OUT_KEYS = ("band", "player", "cluster", "di", "di_file", "path", "unit")
PITCH = {"fmin": 70.0, "fmax": 1000.0, "frame_s": 0.064, "hop_s": 0.016, "voiced": 0.6, "play_db": 30.0,
         "near_best": 0.85}
JOIN_GAP_S = 1.0                       # the silence between joined carriers (amendment 4; U4's test states it)
POOL_SCHEMA, BAND_SCHEMA = S.SCHEMAS["pool"], S.SCHEMAS["band"]


# --- paths -----------------------------------------------------------------------------------------------------------------

def pool_path(data=None):
    return S.search_root(data) / "pool.json"


def band_path(data=None):
    return S.search_root(data) / "band.json"


def screen_draw_path(data=None):
    return S.screen_root(data) / "draw.json"


def save_once(p, obj):
    p = pathlib.Path(p)
    if p.exists():
        raise SystemExit(f"{p} exists: it is written once")
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=str) + "\n")
    tmp.replace(p)


# --- the pool (pure parts) -------------------------------------------------------------------------------------------------

def names_out_band(x, keys=OUT_KEYS, words=OUT_WORDS):
    """(Pure apart from `board_screen.out_band`.) Silent Waves or Drowning, out by the trusted-data rule, named in a
    record's band OR any of its DI paths (`keys`), case-insensitive, with "_", "-" and "." read as spaces (and the
    spaces squeezed out too: "SilentWaves"). The panel stores these titles in the DI file's path, not in its band field,
    so a band-only check misses them. The screen's own path check (`board_screen.out_band`) is applied as well."""
    from learn import board_screen as SC

    if SC.out_band(x):
        return True
    for k in keys:
        v = str(x.get(k) or "").lower()
        spaced = " ".join(v.replace("_", " ").replace("-", " ").replace(".", " ").split())
        if any(w in spaced or w.replace(" ", "") in v.replace(" ", "") for w in words):
            return True
    return False


def section_id(di, start_s):
    """(Pure.) A library section's id: `capture_labels`' "lib-" + 12 hex of sha256("<di>@<start_s>") (the form
    `loudness_step.EXCLUDE_DI` uses)."""
    return "lib-" + hashlib.sha256(f"{di}@{start_s}".encode()).hexdigest()[:12]


def session_of(di):
    """(Pure.) A DI file's session: its folder."""
    return str(di).rsplit("/", 1)[0]


def _norm(s):
    return " ".join(str(s or "").lower().split())


def song_sets(songs):
    """(Pure.) DI files, sessions and players of songs in draw.json's shape ({cluster, group, who}; a real song's
    {artist}): -> {"di": set, "session": set, "player": set (normalised)}."""
    di, ses, who = set(), set(), set()
    for s in songs:
        if s.get("cluster"):
            di.add(s["cluster"])
            ses.add(session_of(s["cluster"]))
        if s.get("group"):
            ses.add(s["group"])
        for k in ("who", "artist"):
            if s.get(k):
                who.add(_norm(s[k]))
    return {"di": di, "session": ses, "player": who}


def pool_filter(sections, trusted, board_songs, screen_songs, sealed, class_tags=CLASS_TAGS, bad=BAD_DI,
                out_bands=B.OUT_BANDS):
    """(Pure.) The stock list. sections: the library manifest's rows ({di, start_s, band, gain_class, ...});
    trusted(section) -> True when prior_probe hours' rules count it; board_songs, screen_songs: draw.json-shaped songs
    (the board's: all 16 drawn, and its real songs by artist); sealed: {"di": DI files, "bands", "sessions"} of the
    sealed lists. -> (rows [{id, di_file, session, player, cls, start_s, path, source}], {filter: count} in
    POOL_FILTERS order; a section counted under its first filter). A section whose tag `class_tags` gives to several
    classes is one row in each."""
    counts = {f: 0 for f in POOL_FILTERS}
    bs, ss = song_sets(board_songs), song_sets(screen_songs)
    cls_of = {}
    for c, tags in class_tags.items():
        for t in tags:
            cls_of.setdefault(t, []).append(c)
    bad = set(bad)
    rows = []
    for s in sections:
        di, ses, who = s["di"], session_of(s["di"]), _norm(s.get("band"))
        checks = ((not trusted(s), POOL_FILTERS[0]), (s.get("gain_class") not in cls_of, POOL_FILTERS[1]),
                  (section_id(di, s["start_s"]) in bad, POOL_FILTERS[2]),
                  (di in sealed["di"] or s.get("band") in sealed["bands"] or ses in sealed["sessions"],
                   POOL_FILTERS[3]),
                  (di in bs["di"], POOL_FILTERS[4]), (ses in bs["session"], POOL_FILTERS[5]),
                  (who in bs["player"], POOL_FILTERS[6]),
                  (di in ss["di"], POOL_FILTERS[7]), (ses in ss["session"], POOL_FILTERS[8]),
                  (who in ss["player"], POOL_FILTERS[9]),
                  (s.get("band") in out_bands or names_out_band(s), POOL_FILTERS[10]))
        why = next((w for hit, w in checks if hit), None)
        if why:
            counts[why] += 1
            continue
        for c in cls_of[s["gain_class"]]:
            rows.append({"id": section_id(di, s["start_s"]), "di_file": di, "session": ses, "player": s.get("band"),
                         "cls": c, "start_s": float(s["start_s"]), "path": s.get("path"), "source": s.get("source"),
                         "gain_tag": s.get("gain_class")})
    return rows, counts


def overlap_report(sections, board_songs, screen_songs):
    """(Pure.) Every library section's overlap with a board or screen song, before any other filter, by DI file,
    session and player (what the acceptance prints; expected zero). -> {filter: count} over OVERLAP_FILTERS."""
    bs, ss = song_sets(board_songs), song_sets(screen_songs)
    out = {f: 0 for f in OVERLAP_FILTERS}
    for s in sections:
        di, ses, who = s["di"], session_of(s["di"]), _norm(s.get("band"))
        for f, hit in zip(OVERLAP_FILTERS, (di in bs["di"], ses in bs["session"], who in bs["player"],
                                            di in ss["di"], ses in ss["session"], who in ss["player"])):
            out[f] += bool(hit)
    return out


def class_counts(rows, classes=B.CLASSES):
    """(Pure.) {cls: {"sections", "files"}}."""
    return {c: {"sections": sum(r["cls"] == c for r in rows), "files": len({r["di_file"] for r in rows if r["cls"] == c})}
            for c in classes}


def pool_short(counts, need=S.POOL_MIN):
    """(Pure.) The classes under POOL_MIN: [why]."""
    return [f"{c}: {v['sections']} sections on {v['files']} DI files, under {need['sections']} on {need['files']}"
            for c, v in counts.items() if v["sections"] < need["sections"] or v["files"] < need["files"]]


def tag_counts(sections, trusted):
    """(Pure.) The trusted sections by the library's gain tag (printed with a short pool): {tag: {sections, files}}."""
    out = {}
    for s in sections:
        if not trusted(s):
            continue
        k = str(s.get("gain_class"))
        out.setdefault(k, {"sections": 0, "files": set()})
        out[k]["sections"] += 1
        out[k]["files"].add(s["di"])
    return {k: {"sections": v["sections"], "files": len(v["files"])} for k, v in sorted(out.items())}


def class_rows(pool, cls):
    """(Pure.) The pool's rows of one class."""
    return [r for r in pool["rows"] if r["cls"] == cls]


# --- the descriptors (numpy) -----------------------------------------------------------------------------------------------

def pitch_track(x, sr=SR, fmin=PITCH["fmin"], fmax=PITCH["fmax"], frame_s=PITCH["frame_s"], hop_s=PITCH["hop_s"],
                voiced=PITCH["voiced"], play_db=PITCH["play_db"], near_best=PITCH["near_best"]):
    """(numpy.) One autocorrelation pitch estimator, the same on a stem and on every pool section: per frame (64 ms,
    16-ms hop) the normalised autocorrelation over lags sr/fmax to sr/fmin; the frame is voiced when its level is
    within `play_db` of the loudest frame and its best peak reaches `voiced`; its period is the shortest local maximum
    at `near_best` of the best (against octave-down errors). -> the voiced frames' pitches in MIDI semitones."""
    import numpy as np

    x = np.asarray(x, np.float64)
    n, h = int(round(frame_s * sr)), int(round(hop_s * sr))
    if len(x) < n:
        return np.zeros(0)
    idx = np.arange(0, len(x) - n + 1, h)
    fr = np.stack([x[i:i + n] for i in idx])
    fr = fr - fr.mean(1, keepdims=True)
    e = (fr ** 2).sum(1)
    lvl = 10 * np.log10(e + 1e-20)
    play = lvl >= lvl.max() - play_db
    nfft = 1 << int(math.ceil(math.log2(2 * n)))
    sp = np.fft.rfft(fr, nfft)
    ac = np.fft.irfft(sp * np.conj(sp), nfft)[:, :n]
    lo, hi = max(2, int(sr / fmax)), min(n - 2, int(math.ceil(sr / fmin)))
    r = ac[:, lo - 1:hi + 2] / np.maximum(ac[:, :1], 1e-20)       # one lag either side, for the local maxima
    mid = r[:, 1:-1]
    best = mid.max(1)
    peak = (mid >= r[:, :-2]) & (mid >= r[:, 2:]) & (mid >= near_best * best[:, None])
    ok = play & (e > 0) & (best >= voiced) & peak.any(1)
    lag = lo + peak.argmax(1)                                      # the shortest such lag
    return 69.0 + 12.0 * np.log2(sr / lag[ok] / 440.0)


def pitch_stats(x, sr=SR):
    """(numpy.) The median pitch (MIDI semitones) and its spread (the interquartile range, semitones) of the voiced
    frames; both NaN with fewer than 3 voiced frames (the row then leaves the pool's matching)."""
    import numpy as np

    p = pitch_track(x, sr)
    if len(p) < 3:
        return math.nan, math.nan
    q1, q2, q3 = np.percentile(p, [25, 50, 75])
    return float(q2), float(q3 - q1)


def descriptors(x, sr=SR, onset=None):
    """(numpy.) A signal's CARRIER_DESCRIPTORS: the onset rate (`clean_di.onset_rate`, the library's own function, or
    the stored value when given) and `pitch_stats`."""
    from learn import clean_di as CD

    pm, ps = pitch_stats(x, sr)
    rate = float(onset) if onset is not None else float(round(CD.onset_rate(x, sr), 3))
    return {"onset_rate": rate, "pitch_median": pm, "pitch_spread": ps}


# --- carriers ----------------------------------------------------------------------------------------------------------------

def song_carriers(stem_desc, cls, pool, k=S.CARRIER_SETS[S.MATCHED]):
    """(Pure.) A song's matched carriers from its stem's descriptors: `board_search.match_carriers` on the class's pool
    rows, nearest first, each carrier's whole pool row joined in. -> {"set", "carriers": [row + distance], "used",
    "dropped_rows", "dropped_keys", "stem": stem_desc}."""
    rows = class_rows(pool, cls)
    m = S.match_carriers(stem_desc, rows, k=k)
    by = {r["id"]: r for r in rows}
    return {"set": S.MATCHED, "cls": cls, "carriers": [{**by[c["id"]], "distance": c["distance"]} for c in m["carriers"]],
            "used": m["used"], "dropped_rows": m["dropped_rows"], "dropped_keys": m["dropped_keys"], "stem": stem_desc}


def first_k(matched, k):
    """(Pure.) The screen's 1-, 2- and 3-carrier rows: the first k of the matched 4."""
    if not 1 <= k <= len(matched["carriers"]):
        raise ValueError(f"k {k} outside 1..{len(matched['carriers'])}")
    return {**matched, "set": f"matched-{k}", "carriers": matched["carriers"][:k]}


def fixed_rows(cls, a1_plan):
    """(Pure.) fixed-2: a1/plan.json's stock pair for the class, as shipped (`product_path.cmd_render`)."""
    out = []
    for s in a1_plan["stock"][cls]:
        out.append({"id": s["unit"], "di_file": s["di"], "session": session_of(s["di"]), "player": None, "cls": cls,
                    "path": s["di_path"], "start_s": float(s["start_s"]), "source": "a1-stock"})
    if len(out) != S.CARRIER_SETS[S.FIXED]:
        raise SystemExit(f"a1/plan.json holds {len(out)} stock DIs for {cls}, not {S.CARRIER_SETS[S.FIXED]}")
    return {"set": S.FIXED, "cls": cls, "carriers": out}


def a1_plan():
    from learn import amp_di_compare as A1

    return json.loads((A1.a1_dir() / "plan.json").read_text())


def carrier_audio(row):
    """(numpy; reads audio.) A carrier as the product loads its stock DIs: the 10-s section with its 0.25-s lead-in
    (`pretrain_set.section_audio`), then the measure-DI treatment (`song_bank.measure`), float32, 492,000 samples."""
    import numpy as np

    from learn import pretrain_set as PS
    from learn import song_bank as SB

    return SB.measure(PS.section_audio(row["path"], row["start_s"])).astype(np.float32)


def section_body(row):
    """(numpy; reads audio.) A pool section's 10 s, no lead-in (its descriptors' input)."""
    from learn import pretrain_set as PS

    return PS.section_audio(row["path"], row["start_s"])[int(round(LEAD_S * SR)):]


# --- the joined one-process path (amendment 4) ------------------------------------------------------------------------------

def join(xs, gap_s=JOIN_GAP_S, sr=SR):
    """(numpy.) The carriers end to end, `gap_s` of digital silence between them (none after the last), one input for
    one render. -> (joined float32, layout [(start sample, length)] one a carrier)."""
    import numpy as np

    gap = int(round(gap_s * sr))
    parts, layout, at = [], [], 0
    for i, x in enumerate(xs):
        x = np.asarray(x, np.float32)
        if i:
            parts.append(np.zeros(gap, np.float32))
            at += gap
        layout.append((at, len(x)))
        parts.append(x)
        at += len(x)
    return np.concatenate(parts) if parts else np.zeros(0, np.float32), layout


def split(y, layout, trim=True, sr=SR):
    """(numpy.) A joined render cut back into each carrier's segment; with `trim` each segment's 10 s after its
    lead-in (`product_path.cmd_render`'s trim). -> [float64 arrays]."""
    import numpy as np

    y = np.asarray(y, np.float64)
    a, b = int(round(LEAD_S * sr)), int(round((LEAD_S + SEC_S) * sr))
    out = []
    for at, n in layout:
        seg = y[at:at + n]
        out.append(seg[a:b] if trim else seg)
    return out


# --- the band (pure parts) -------------------------------------------------------------------------------------------------

def label_units(records):
    """(Pure apart from `board.group_who`.) Every C2 and C2r record's unit as the band reads it: {unit: {unit, set, cls,
    cluster, di, band, group, who}} from the records' own fields (the board inventory holds only C3r's read units, so
    it lacks about a third of the labels' units). records: C2's and C2r's records."""
    out = {}
    for r in records:
        prt = r.get("prt") or {}
        group, who = B.group_who(r["set"], prt)
        out.setdefault(r["unit"], {"unit": r["unit"], "set": r["set"], "cls": r.get("cls"), "cluster": r["cluster"],
                                   "di": prt.get("di", r["cluster"]), "band": prt.get("band"), "group": group,
                                   "who": who})
    return out


def band_label_rows(lab, info_of, classes=B.CLASSES):
    """(Pure.) Every stored C2 and C2r label ({(unit, amp): `ladder_ear.labels`' record}) as band rows ({unit, amp,
    cls, cluster: its DI file, band, who, source, key, settings}), all sets; dropped first, counted
    (BAND_ROW_DROPS): no unit record, no class, Silent Waves or Drowning by band or DI path (`names_out_band`: the
    panel holds these titles in the path only), a unit the user's scope pages did not keep. info_of: {unit:
    `label_units`' record with its "scope" verdict}. -> (rows, {why: count})."""
    rows, left = [], {w: 0 for w in BAND_ROW_DROPS}
    for (u, amp), lb in sorted(lab.items()):
        info = info_of.get(u)
        why = (BAND_ROW_DROPS[0] if info is None else BAND_ROW_DROPS[1] if info.get("cls") not in classes else
               BAND_ROW_DROPS[3] if names_out_band({**info, "unit": u}) else
               BAND_ROW_DROPS[2] if info.get("scope") == "drop" else None)
        if why:
            left[why] += 1
            continue
        rows.append({"unit": u, "amp": amp, "cls": info["cls"], "cluster": info["cluster"], "band": info.get("band"),
                     "who": info.get("who"), "set": info.get("set"),
                     "source": "c2r" if lb.get("which") else "c2", "key": lb.get("output_key"),
                     "settings": lb["settings"]})
    return rows, left


def band_leaks(kept, drawn, screen=()):
    """(Pure.) Kept band labels that are a drawn or screen song's truth label, of a truth label's cluster, or of a
    song's unit or DI file (must be empty). -> [label key]."""
    bad = []
    for songs in (drawn, screen):
        tl = {(s["label"]["unit"], s["label"]["amp"]) for s in songs}
        tc = {s["label"]["cluster"] for s in songs}
        su = {s["unit"] for s in songs}
        sf = {s["cluster"] for s in songs}
        bad += [lb.get("key") or f"{lb['unit']}|{lb['amp']}" for lb in kept
                if (lb["unit"], lb["amp"]) in tl or lb["cluster"] in tc or lb["unit"] in su or lb["cluster"] in sf]
    return sorted(set(bad))


def band_specs(amp):
    """The searched continuous dims of one amp in `scratch_search.dim_spec` form: step 1's (`full_controls.c1a_space`)
    and stage A's rooms with both cabs on (`full_controls_c1b.rooms_dims`); stage B's EQ is step 1's. Mic types and
    switches are left to `band_of`, which skips them."""
    from learn import full_controls as F
    from learn import full_controls_c1b as C
    from learn import scratch_search as SS

    dims, seen = [], set()
    for d in list(F.c1a_space(amp, {})) + list(C.rooms_dims({("cabParameters", "rightCabActive"): "true"})):
        if d.name not in seen and d.kind in ("cont", "log"):
            seen.add(d.name)
            dims.append(SS.dim_spec(d))
    return dims


def band_cells(kept, specs_by_amp, classes=B.CLASSES, amps=B.AMPS):
    """(Pure apart from `board_search.band_of`.) {"<cls>|<amp>": band_of(the cell's labels' settings, the amp's
    specs)}."""
    return {f"{c}|{a}": S.band_of([lb["settings"] for lb in kept if lb["cls"] == c and lb["amp"] == a], specs_by_amp[a])
            for c in classes for a in amps}


def band_of_song(band_doc, cls, amp):
    """(Pure.) A song's band: its (class, amp) cell."""
    return band_doc["cells"][f"{cls}|{amp}"]


# --- the inputs (reads stored files; zero renders) ------------------------------------------------------------------------

def require_declared():
    """Refuse unless `phase_board_search` is on origin/board. -> the branch entry."""
    e = B.branch_entry()
    if not e or S.KEY_SEARCH not in e:
        raise SystemExit(f"{B.BOARD_REF}'s {B.LEDGER_ID} entry has no {S.KEY_SEARCH}: the declaration first")
    return e


def board_songs(data=None):
    """All 16 drawn built songs (draw.json) and the board's real songs (board.json, by artist), with draw.json's
    sha256."""
    root = B.board_root(data)
    d = json.loads(B.draw_json(root).read_text())
    drawn = d["songs"]
    if len(drawn) != S.DRAWN:
        raise SystemExit(f"the board's draw.json holds {len(drawn)} songs, not {S.DRAWN}")
    board = json.loads(B.board_json(root).read_text())
    real = [{"artist": s.get("artist")} for s in board.get("songs") or [] if s.get("kind") == "real"]
    return drawn, real, B.file_sha(B.draw_json(root))


def screen_songs(data=None):
    """The screen's drawn songs (its own draw.json, in the board's draw shape) and that file's sha256. Refused before
    `board_screen draw` has written it (run order)."""
    p = screen_draw_path(data)
    if not p.exists():
        raise SystemExit(f"{p} is missing: `learn.board_screen draw` runs first (the pool and the band read the "
                         "screen's songs)")
    return json.loads(p.read_text())["songs"], B.file_sha(p)


def library_rules(data):
    """prior_probe hours' trusted-section rules (`prior_probe.cmd_hours`, rebuilt the same way) and the manifest.
    -> (sections, rules, inputs {name: sha256})."""
    from learn import capture_labels as CL
    from learn import clean_di as CD
    from learn import pretrain_set as PS
    from learn import prior_probe as PP
    from learn import window_count as WC

    ins = PP.hours_inputs(data)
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
    shas = {k: B.file_sha(v) for k, v in ins.items() if k in ("library_manifest", "library_inventory",
                                                               "di_scope_verdicts", "batch3_marks", "draw")}
    return secs, rules, shas


NS_BANDS = ("Adam Buckley", "The Maybe Next Years")   # `board.inventory`'s NS bands


def sealed_lists():
    """The sealed lists exactly as `board.inventory` builds them for `board.sealed_of`: {"ladder-ear sitting 2": units,
    "route-3 fresh draw": DI files, "V-real": bands, "reserve": DI files, "NS": {"bands", "sessions"}}."""
    from learn import capture_labels as CL
    from learn import pipeline_fix as P
    from learn import pretrain_set as PS

    pf = P.out_dir()
    plan = json.loads((pf / "ladder" / "ear" / "plan.json").read_text())
    sit2 = {p["unit"] for p in plan["sittings"]["2"]}
    fdraw = json.loads((pf / "fs" / "fresh" / "draw.json").read_text())
    funits = json.loads((pf / "fs" / "fresh" / "units.json").read_text())
    fresh = set(fdraw["rule"]["files"]) | set(fdraw.get("di_files") or []) | \
        {p["di"] for p in fdraw.get("parts") or [] if p.get("di")} | {u["di"] for u in funits["units"].values()}
    inv = json.loads(PS.INVENTORY.read_text())
    if not set(NS_BANDS) <= set(CL.HELD_BANDS):
        raise SystemExit("NS's bands are no longer capture_labels.HELD_BANDS': the sealed list is stale")
    return {"ladder-ear sitting 2": sit2, "route-3 fresh draw": fresh, "V-real": set(P.VREAL_BANDS),
            "reserve": set(PS.stage_f_dis(inv)), "NS": {"bands": set(NS_BANDS), "sessions": set(P.NS_SESSIONS)}}


def pool_sealed(lists, sit2_di):
    """(Pure.) The sealed lists as the pool reads them, by DI file: route 3's fresh draw, the reserve and sitting 2's
    units' DI files; by band: V-real and NS; by session: NS. sit2_di: the DI files of sitting 2's units."""
    return {"di": set(lists["route-3 fresh draw"]) | set(lists["reserve"]) | set(sit2_di),
            "bands": set(lists["V-real"]) | set(lists["NS"]["bands"]), "sessions": set(lists["NS"]["sessions"]),
            "counts": {"route-3 fresh draw": len(lists["route-3 fresh draw"]), "reserve": len(lists["reserve"]),
                       "sitting 2 DI files": len(set(sit2_di)), "V-real bands": len(lists["V-real"]),
                       "NS bands": len(lists["NS"]["bands"]), "NS sessions": len(lists["NS"]["sessions"])}}


def c3r_units():
    """C3r's state and every C2 and C2r record's unit (`label_units`)."""
    from learn import full_controls_c3r as R

    st = R.state()
    return st, label_units(list(st["c2"]["records"]) + list(st["c2r"]["records"]))


def scope_verdicts():
    """The user's scope pages: (unit verdicts, unit out list, DI verdicts), as `board.inventory` reads them."""
    from learn import pipeline_fix as P

    pf = P.out_dir()
    sv = json.loads((pf / "scope" / "verdicts.json").read_text())
    dv = json.loads((pf / "di-scope" / "verdicts.json").read_text())
    return sv["verdicts"], set(sv["out"]), dv["verdicts"]


def with_status(units, lists, scope):
    """(Pure apart from the board's helpers.) Each unit's sealed lists (`board.sealed_of`) and scope verdict
    (`board.scope_of`), added in place. -> units."""
    uv, uo, dv = scope
    for u, rec in units.items():
        rec["sealed"] = B.sealed_of(rec, lists)
        rec["scope"] = B.scope_of(u, rec["di"], uv, uo, dv)
    return units


# --- the commands ------------------------------------------------------------------------------------------------------------

def cmd_pool(args):
    """The stock list, once: the filters counted by name, the overlap printed, the descriptors, the sha256."""
    from learn import loudness_step as LS
    from learn import prior_probe as PP

    if set(BAD_DI) != set(LS.EXCLUDE_DI):
        raise SystemExit("loudness_step.EXCLUDE_DI changed: BAD_DI is stale")
    require_declared()
    out = pool_path(args.data_dir)
    if out.exists():
        raise SystemExit(f"{out} exists: the pool is written once")
    drawn, real, draw_sha = board_songs(args.data_dir)
    screen, screen_sha = screen_songs(args.data_dir)
    secs, rules, shas = library_rules(args.data_dir)
    _, units = c3r_units()
    lists = sealed_lists()
    sealed = pool_sealed(lists, {r["di"] for u, r in units.items() if u in lists["ladder-ear sitting 2"]})

    def trusted(s):
        return not PP.section_reasons(s, rules)

    rows, counts = pool_filter(secs, trusted, drawn + real, screen, sealed)
    overlap = overlap_report(secs, drawn + real, screen)
    cc = class_counts(rows)
    print(f"library sections {len(secs)}; trusted by prior_probe hours' rules {sum(map(trusted, secs))}")
    for f, n in counts.items():
        print(f"  {n:5d}  {f}")
    print(f"overlap with every board song and screen song, before any filter (expected zero): {json.dumps(overlap)}")
    print(f"sealed lists read: {json.dumps(sealed['counts'])}")
    short = pool_short(cc)
    if short:
        print(f"trusted sections by the library's gain tag: {json.dumps(tag_counts(secs, trusted))}")
        raise SystemExit("BOARD-CARRIERS POOL SHORT (nothing written; for the orchestrator): " + "; ".join(short))
    t0 = time.time()
    onset = {section_id(s["di"], s["start_s"]): s.get("onset_rate") for s in secs}
    done = {}
    for r in rows:
        if r["id"] not in done:
            done[r["id"]] = descriptors(section_body(r), SR, onset=onset[r["id"]])
        r.update(done[r["id"]])
    doc = {"schema": POOL_SCHEMA, "rule": S.POOL_RULE, "class_tags": CLASS_TAGS, "class_tags_call": CLASS_TAGS_CALL,
           "filters": counts,
           "overlap": overlap, "sealed": sealed["counts"], "pitch": PITCH, "by_class": cc,
           "inputs": {**shas, "board_draw": draw_sha, "screen_draw": screen_sha},
           "unmatched": sum(not all(S._finite(r[k]) for k in S.CARRIER_DESCRIPTORS) for r in rows),
           "rows": rows, "seconds": round(time.time() - t0, 1), "time": time.strftime("%Y-%m-%d %H:%M:%S"),
           "ledger": f"{B.LEDGER_ID} {S.KEY_SCREEN_DRAW}"}
    save_once(out, doc)
    print(f"by class: {json.dumps(cc)}; rows with a non-finite descriptor (left out of matching): {doc['unmatched']}")
    print(f"BOARD-CARRIERS POOL DONE: {len(rows)} sections; for {S.KEY_SCREEN_DRAW}: pool sha256 {B.file_sha(out)}")


def cmd_band(args):
    """The label band, once: the exclusions counted by name, no leak, every (class, amp) cell, the sha256."""
    from learn import ladder_ear as LE

    require_declared()
    out = band_path(args.data_dir)
    if out.exists():
        raise SystemExit(f"{out} exists: the band is written once")
    drawn, _, draw_sha = board_songs(args.data_dir)
    screen, screen_sha = screen_songs(args.data_dir)
    st, units = c3r_units()
    with_status(units, sealed_lists(), scope_verdicts())
    sealed_units = {u for u, r in units.items() if r["sealed"]}
    lab = LE.labels(st)
    rows, dropped = band_label_rows(lab, units)
    kept, left = S.label_exclusions(rows, drawn, sealed_units, screen)
    leaks = band_leaks(kept, drawn, screen)
    outb = [lb["key"] for lb in kept if names_out_band(lb)]
    if outb:
        raise SystemExit(f"the band holds {len(outb)} Silent Waves or Drowning labels: {outb[:3]}")
    if leaks:
        raise SystemExit(f"the band holds {len(leaks)} truth or song labels after the exclusions: {leaks[:3]}")
    specs = {a: band_specs(a) for a in B.AMPS}
    cells = band_cells(kept, specs)
    by_cell = S.band_counts(kept)
    doc = {"schema": BAND_SCHEMA, "rule": S.BAND_RULE, "labels": len(lab), "rows": len(rows), "dropped_first": dropped,
           "exclusions": left, "kept": len(kept), "by_cell": by_cell, "sealed_units": len(sealed_units),
           "by_set": {s: sum(lb.get("set") == s for lb in kept) for s in sorted({lb.get("set") for lb in kept})},
           "kept_keys": sorted(lb["key"] for lb in kept), "specs": specs, "cells": cells,
           "inputs": {"board_draw": draw_sha, "screen_draw": screen_sha, "c3r_sha256": st["sha256"]},
           "time": time.strftime("%Y-%m-%d %H:%M:%S"), "ledger": f"{B.LEDGER_ID} {S.KEY_SCREEN_DRAW}"}
    save_once(out, doc)
    print(f"labels {len(lab)}; band rows {len(rows)}; dropped first {json.dumps(dropped)}")
    for k, v in left.items():
        print(f"  {v:5d}  {k}")
    print(f"truth or song labels left in the band (must be 0): {len(leaks)}")
    for k, c in cells.items():
        under = f" (UNDER {S.BAND_MIN_LABELS} LABELS: the smallest-to-largest range)" if c["rule"] == "range" else ""
        print(f"{k}: {by_cell[k]} labels, rule {c['rule']}{under}, {len(c['controls'])} controls banded, missing "
              f"{c['missing']}")
    print(f"BOARD-CARRIERS BAND DONE: {len(kept)} labels; for {S.KEY_SCREEN_DRAW}: band sha256 {B.file_sha(out)}")


def load_stem(path):
    """A stem from a file: .npz (its "stem", a model-path window), .npy, or audio (mono, 48 kHz)."""
    import numpy as np

    p = pathlib.Path(path)
    if p.suffix == ".npz":
        return np.asarray(np.load(p)["stem"], np.float64)
    if p.suffix == ".npy":
        return np.asarray(np.load(p), np.float64)
    from learn import pretrain_set as PS

    return np.asarray(PS.load_mono(p, SR), np.float64)


def cmd_carriers(args):
    """A song's 4 matched carriers from its stem (zero renders), printed with fixed-2."""
    pool = json.loads(pool_path(args.data_dir).read_text())
    m = song_carriers(descriptors(load_stem(args.stem)), args.cls, pool)
    print(json.dumps({"stem": m["stem"], "used": m["used"], "dropped_keys": m["dropped_keys"]}))
    for c in m["carriers"]:
        print(f"  {c['id']}  {c['di_file']}  distance {c['distance']:.3f}")
    for c in fixed_rows(args.cls, a1_plan())["carriers"]:
        print(f"  fixed-2 {c['id']}  {c['di_file']}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_carriers", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("pool", cmd_pool), ("band", cmd_band)):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(B.DATA))
        p.set_defaults(fn=fn)
    p = sub.add_parser("carriers")
    p.add_argument("--stem", required=True)
    p.add_argument("--cls", required=True, choices=B.CLASSES)
    p.add_argument("--data-dir", default=str(B.DATA))
    p.set_defaults(fn=cmd_carriers)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
