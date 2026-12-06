"""The board's real songs: R1's seven as board records (`docs/board-plan.md` section 1; the user's yes, 2026-11-29).

    $MAIN -m learn.board_real check [--file SLUG=PATH ...]          # zero renders: each stored window against its file
    $MAIN -m learn.board_real write [--file SLUG=PATH ...]          # -> <board>/real.json, written once
    # T3 (board version 2; `board.EXCERPT_RULE`, `MOISES_RULE`; the layout in `learn/board.py`'s docstring, "U2"):
    $MSST -m learn.board_real excerpts --data-dir D          # MPS, one song at a time: -> real-v2/excerpts.json, once
    $MAIN -m learn.board_real moises-check --data-dir D      # only if board/moises.json exists: -> moises-check.json
    $MAIN -m learn.board_real final --answers FILE --data-dir D   # scope-v2/verdicts.json -> board/real-v2.json, once

Each song's part span and its 10-s excerpt are R1's stored ones: the span is research's (`r1/<slug>/research.json`,
`part_s`), the excerpt the stored window (`r1/<slug>/window.json`, `start_s`, 10 s; the user's picks of 2026-11-14).
Before a record is written, the stored window's mix (`window.npz`, `mix`: the file's (L+R)/2 at 48 kHz) is checked
against the excerpt re-read from the song's file by the same reader (`pretrain_set.load_mono`): equal to float
precision where the file is the one R1 read (its sha256 the R1 plan's), else, for a file given with `--file` (Hotel
California: R1's 40-s cut is gone, so the full file is given), the cut's place in the file is found by normalised
cross-correlation over the whole file, and the excerpt re-read there must correlate `MATCH_R` (0.999, the exam's rule)
or more with the stored window. The spans then move by that offset. A miss stops, for the user.

**Hotel California has two lead guitars** (the user, 2026-11-29: keep them explicitly distinct in research, separation
and cards). Each lead is its own record with its own `guitar`, tag and card, never merged. R1's research names Don
Felder's opening outro solo (solo 1 of 3) as the part, timed from the file's ~1.2-1.4 s to ~27.3 s (album ~4:21-4:47),
with Joe Walsh's answer (solo 2) from ~27 s; its note about a Walsh window describes the earlier window (30-40 s of the
cut), which the stored window (0-10 s, the user's pick) replaced. So the stored window holds Felder's lead only, and
the record names him (`GUITAR`).

Real songs have no carrier yet (amendment 5): `carrier` is None and `seen_by.carrier_recipe` None. No stored model
trained on these songs (R1 ran the model on them, inference only), so `seen_by.models` is empty.

real.json (day one seals the self-built songs only: these songs stay pending here, open, outside board.json and the
manifest; `board_build draft` writes each song's songs/<tag>/source.json from `sources`; brd-now runs on them through
`board.with_pending`; they join at T3 as version 2 with re-chosen excerpts, `board add-songs`; nothing here is public
but the titles):
    {"schema": "board-real-1", "time", "r1_plan_sha256", "songs": [board.json real-song records],
     "sources": {tag: {"path", "sha256"}}, "checks": {tag: check}, "notes": {tag: a known fault in R1's research}}
    check: {"slug", "file_sha256", "r1_file_sha256", "same_file": bool, "offset_s", "max_abs", "corr", "gain",
            "window_sha256", "passes": bool}

Only titles go to git: no path, audio or excerpt of a song is written here or in the tests.

## T3: the re-chosen excerpts, the Moises check and the final records (zero renders)

**`excerpts`** (`board.EXCERPT_RULE`; `$MSST` is `~/ndsp-presets/tools/msst-venv/bin/python`). Per real song of
real.json, one at a time, the MPS free (`real_song_exam.wait_mps`) and no render beside (`board_loudar.renders_running`),
the disk guard before each: the song file's sha256 checked against its songs/<tag>/source.json; its span (the record's,
unchanged) read as the mono mix with the carrier's 0.25-s lead-in before it (clamped at the file's start) and separated
once by X-LANCE gtr_mss (`direct_stems.stem_separator(trusted_data.SEP)`); the 10-s windows on a 0.5-s hop wholly inside
the span; kept when steady (`product_path.steady_whole`), then when active on both halves (`ear_vreal.activity` >=
`board.ACTIVE`), each filter falling back to the pool before it and saying so; ranked by exposure (the stem's LUFS less
the mix's), the earliest on a tie. **The second candidate (the orchestrator's call, 2026-11-30, technical):** the
best-ranked window starting at least `PREFER_GAP_S` (10 s) from the first, so the two never overlap; if the span allows
none, the best at least `board.EXCERPT_GAP_S` (5 s) away; if none of either, no second candidate (`SECOND_CALL`,
recorded in excerpts.json's rule). Per candidate it stages real-v2/<tag>/<cand>/ref.npy (the Song: the excerpt, mono
48 kHz, float32) and real-v2/<tag>/<cand>/loudar-xlance/ (guitar_in.npy: the stem with the lead-in, 492,000 samples;
stem.npy: the stem over the excerpt; backing.npy: ref less stem, so the Song is backing plus stem to float precision;
source.json: every file's sha256, ref's, the song file's), and records the mono fold's loss (the mid's K-weighted
loudness less the channels' mean). Each song's real-v2/<tag>/excerpt.json is written last (the resume marker);
excerpts.json (`board.MODEL_SCHEMAS["excerpts"]`) is written once when every song is done; its sha256 goes into
`phase_board_real_excerpts` before the real scope page is built.

**`moises-check`** (`board.MOISES_RULE`, amendment 6). board/moises.json (the orchestrator writes it) names per song
the lead-guitar stem and the backtrack. A song uses Moises only with both, WAV, their sha256 moises.json's
(`board.moises_files_refusal`). Per candidate: (stem + backtrack) read around the excerpt; the lag is its
cross-correlation peak against ref.npy within +-100 ms; the gain its least-squares gain onto ref.npy; the correlation
after both; `board.moises_numbers_refusal` passes or names the miss. On a pass the guitar (the stem with that lag and
gain, with the lead-in) and the backing (ref less it) are staged in real-v2/<tag>/<cand>/loudar-moises/. Every miss is
reported with its numbers and that candidate uses X-LANCE; nothing falls back silently. -> real-v2/moises-check.json
(`board.MODEL_SCHEMAS["moises_check"]`), once.

**`final --answers FILE`** (FILE: the real scope page's verdicts, `board_page scope-answers --real`'s
scope-v2/verdicts.json). Each song takes its first Keep in rank order whose carrier passes (`board_build stage-real`'s
place.json, `board.carrier_refusal` None), with the Moises recipe where that candidate's Moises carrier passes, else
X-LANCE's; a Moises pass with no staged Moises carrier yet stops (run LOUDAR and stage-real for it first). A changed
span is refused. -> board/real-v2.json (board-real-1, `board add-songs`' input): the kept songs' records with the final
excerpt and `carrier` and `seen_by.carrier_recipe` set to the recipe, their sources, `chosen` and `left_out`.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)

SCHEMA = "board-real-1"
SR = 48000
WINDOW_S = B.SONG_SECONDS
MATCH_R = 0.999                       # the exam's rule (`real_song_exam.MATCH_R`)
EQUAL_TOL = 1e-6                      # the same file: the stored window and the re-read excerpt equal to float precision
ADDED_IN = 1
# slug -> (artist, title, part, guitar or None, lead guitars in the song). Titles are public; the part names one lead.
R1_SONGS = {
    "autumn-leaves": ("Eric Clapton", "Autumn Leaves", "outro lead", None, 1),
    "how-long": ("Eagles", "How Long", "main part", None, 1),
    "long-road-out-of-eden": ("Eagles", "Long Road Out of Eden", "solo", None, 1),
    "cut-it-out": ("Gary Moore", "Cut It Out", "main part", None, 1),
    "frail-grasp": ("Eagles", "Frail Grasp on the Big Picture", "solo", None, 1),
    "hotel-california": ("Eagles", "Hotel California", "outro solo 1", "Don Felder", 2),
    "still-got-the-blues": ("Gary Moore", "Still Got the Blues", "solo 1", None, 1),
}
GUITAR = {s: v[3] for s, v in R1_SONGS.items() if v[3]}
# Known faults in R1's stored research, recorded in real.json beside the records (the orchestrator, 2026-11-29)
NOTES = {
    "hotel-california": (
        "Known fault in R1's research.json: its `assumptions` line naming the window as Walsh's Telecaster section is "
        "stale. It was written for the 2026-11-13 window (30-40 s of the cut, album 4:50-5:00); the window was "
        "replaced by the user's pick (0-10 s of the cut, album 4:20-4:30; `part_changed`). By research's own timings "
        "(Felder's solo 1 at ~1.2-27.3 s of the cut) the stored window is Don Felder's lead (his 1959 Les Paul), with "
        "about 1.3 s of the last chorus and vocal tail before his first note; the user confirmed 2026-11-29 that "
        "Felder plays first in the outro and Walsh second on a Telecaster. This record is Felder's part only; Walsh's "
        "section is a distinct part and is not on the board."),
}


def real_json(root=None):
    return B.real_json(root)


def r1_dir(data=None):
    from learn import pipeline_fix as P

    return P.out_dir(data) / "r1" if data else P.out_dir() / "r1"


# --- the pure parts (tests/test_board_real.py) ---------------------------------------------------------------------

def seen_by_real():
    return {"models": [], "lender_session": None, "label_source": None, "carrier_recipe": None}


def record(slug, research, window, offset_s=0.0):
    """One board.json real-song record from R1's stored research and window (pure): the span research's part_s and the
    excerpt the stored window, both moved by `offset_s` (the cut's place in a full file)."""
    if slug not in R1_SONGS:
        raise SystemExit(f"{slug}: not one of R1's songs")
    artist, title, part, guitar, leads = R1_SONGS[slug]
    cls = research.get("cls")
    if cls not in B.CLASSES:
        raise SystemExit(f"{slug}: research's class {cls!r} is not clean or crunch")
    ps = research.get("part_s")
    if not (isinstance(ps, list) and len(ps) == 2):
        raise SystemExit(f"{slug}: research has no part_s")
    a = float(window["start_s"])
    rec = {"tag": B.tag(B.real_key(artist, title, part, guitar)), "kind": "real", "title": title, "artist": artist,
           "part": part, "leads": leads, "guitar": guitar, "class": cls,
           "span": [round(float(ps[0]) + offset_s, 6), round(float(ps[1]) + offset_s, 6)],
           "excerpt": [round(a + offset_s, 6), round(a + offset_s + WINDOW_S, 6)],
           "carrier": None, "seen_by": seen_by_real(), "added_in": ADDED_IN, "status": "open"}
    why = B.song_refusal(rec)
    if why:
        raise SystemExit(f"{slug}: {why}")
    return rec


def compare(stored, reread):
    """The stored window against the re-read excerpt (numpy): max |difference|, Pearson r, and the least-squares gain
    stored / re-read."""
    import numpy as np

    a, b = np.asarray(stored, np.float64), np.asarray(reread, np.float64)
    if a.shape != b.shape:
        raise SystemExit(f"the stored window has {a.shape} samples, the re-read {b.shape}")
    r = float(np.corrcoef(a, b)[0, 1]) if a.std() > 0 and b.std() > 0 else 0.0
    g = float(a @ b / (b @ b)) if (b @ b) > 0 else 0.0
    return {"max_abs": float(np.max(np.abs(a - b))), "corr": r, "gain": g}


def find_offset(stored, whole, sr=SR):
    """Where in `whole` the stored window sits (numpy, scipy): the lag of the largest normalised cross-correlation, in
    seconds, and that correlation."""
    import numpy as np
    from scipy.signal import fftconvolve

    m, x = np.asarray(stored, np.float64), np.asarray(whole, np.float64)
    if len(x) < len(m):
        raise SystemExit("the file is shorter than the stored window")
    c = fftconvolve(x, m[::-1], mode="valid")
    e = np.sqrt(np.maximum(fftconvolve(x ** 2, np.ones(len(m)), mode="valid"), 0.0)) * np.sqrt((m ** 2).sum())
    r = c / np.maximum(e, 1e-12)
    k = int(np.argmax(r))
    return k / sr, float(r[k])


def check_passes(chk):
    """(Pure.) The same file: equal to float precision at unity gain; a given file: correlation MATCH_R or more."""
    if chk["same_file"]:
        return chk["max_abs"] <= EQUAL_TOL
    return chk["corr"] >= MATCH_R


def overrides(pairs):
    out = {}
    for p in pairs or ():
        slug, sep, path = p.partition("=")
        if not sep or slug not in R1_SONGS:
            raise SystemExit(f"--file {p!r}: SLUG=PATH, SLUG one of {sorted(R1_SONGS)}")
        out[slug] = pathlib.Path(path).expanduser()
    return out


# --- the stage (zero renders) ---------------------------------------------------------------------------------------

def check_song(slug, r1, files, plan_sha):
    """One song's check (module docstring). -> (record, source, check)."""
    import numpy as np

    from learn import pretrain_set as PS

    d = r1 / slug
    research = json.loads((d / "research.json").read_text())
    window = json.loads((d / "window.json").read_text())
    stored = np.load(d / "window.npz")["mix"]
    f = files.get(slug) or pathlib.Path(window["song"])
    if not f.exists():
        raise SystemExit(f"{slug}: its file is not on disk; give it with --file {slug}=PATH")
    sha = B.file_sha(f)
    same = sha == plan_sha.get(slug)
    if slug not in files and not same:
        raise SystemExit(f"{slug}: the file's sha256 {sha[:12]} is not R1's {str(plan_sha.get(slug))[:12]}")
    n = int(round(WINDOW_S * SR))
    if same:
        offset = 0.0
    else:
        offset, r0 = find_offset(stored, PS.load_mono(str(f), SR))
        offset = round(offset, 6)
        print(f"{slug}: the stored window sits at {offset:.4f} s of the given file (normalised correlation {r0:.6f})")
    a = float(window["start_s"]) + offset
    x = np.asarray(PS.load_mono(str(f), SR, a, WINDOW_S), np.float64)
    x = np.pad(x, (0, max(0, n - len(x))))[:n]
    chk = {"slug": slug, "file_sha256": sha, "r1_file_sha256": plan_sha.get(slug), "same_file": same,
           "offset_s": offset, **compare(stored, x), "window_sha256": B.file_sha(d / "window.npz")}
    chk["passes"] = check_passes(chk)
    return record(slug, research, window, offset), {"path": str(f), "sha256": sha}, chk


def build(data=None, files=None):
    r1 = r1_dir(data)
    plan = json.loads((r1 / "plan.json").read_text())
    plan_sha = {s["song"]: s["file_sha256"] for s in plan["songs"]}
    if set(plan_sha) != set(R1_SONGS):
        raise SystemExit(f"R1's plan holds {sorted(plan_sha)}, not R1_SONGS")
    songs, sources, checks = [], {}, {}
    for slug in R1_SONGS:
        rec, src, chk = check_song(slug, r1, files or {}, plan_sha)
        songs.append(rec)
        sources[rec["tag"]] = src
        checks[rec["tag"]] = chk
        print(f"{slug:24s} {rec['tag']} {rec['class']:6s} span {rec['span']} excerpt {rec['excerpt']} "
              f"{'same file' if chk['same_file'] else 'given file'}: max|d| {chk['max_abs']:.2e} r {chk['corr']:.6f} "
              f"gain {chk['gain']:.6f} -> {'passes' if chk['passes'] else 'MISSES'}")
    bad = [c["slug"] for c in checks.values() if not c["passes"]]
    probe = {"schema": B.SCHEMAS["board"], "version": 1, "sealed": False,
             "seeds": {"draw": B.BOARD_SEED, "pages": B.PAGE_SEED, "sim": B.SIM_SEED}, "songs": songs}
    problems = B.board_problems(probe)
    tag_of = {c["slug"]: t for t, c in checks.items()}
    notes = {tag_of[s]: n for s, n in NOTES.items()}
    return {"schema": SCHEMA, "r1_plan_sha256": B.file_sha(r1 / "plan.json"), "songs": songs, "sources": sources,
            "checks": checks, "notes": notes}, bad, problems


def cmd_check(args):
    _, bad, problems = build(args.data_dir, overrides(args.file))
    if problems:
        raise SystemExit(f"the records are not valid board songs: {problems}")
    if bad:
        raise SystemExit(f"BOARD-REAL CHECK MISSES on {bad}: stop, to the user")
    print("BOARD-REAL CHECK PASSES: every stored window is the excerpt re-read from its file")


def cmd_write(args):
    out = real_json(B.board_root(args.data_dir) if args.out is None else args.out)
    if out.exists():
        raise SystemExit(f"{out} exists: the real songs are written once; a new song is a new version")
    doc, bad, problems = build(args.data_dir, overrides(args.file))
    if problems or bad:
        raise SystemExit(f"nothing written: problems {problems}, windows missed {bad}")
    doc["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1) + "\n")
    print(f"BOARD-REAL WRITE DONE: {len(doc['songs'])} songs -> {out} (sha256 {B.file_sha(out)})")


# --- T3: the re-chosen excerpts (board.EXCERPT_RULE), the Moises check (board.MOISES_RULE), the final records ----------

REAL_V2 = "real-v2"
EXCERPT_JSON = "excerpt.json"          # real-v2/<tag>/excerpt.json: one song's record, written last (the resume marker)
PREFER_GAP_S = 10.0                    # the second candidate: at least 10 s from the first (no overlap), where it can
SECOND_GAPS = (PREFER_GAP_S, B.EXCERPT_GAP_S)
SECOND_CALL = {
    "by": "the orchestrator, technical (2026-11-30), recorded here and in excerpts.json's rule",
    "rule": ("the second candidate is the best-ranked window starting at least 10 s from the first, so the two never "
             "overlap; if the span allows none, the best at least 5 s away (board.EXCERPT_GAP_S, the declared gap); "
             "if none of either, there is no second candidate"),
    "gaps_s": list(SECOND_GAPS),
    "why": "a 5-s gap shares half the audio, so a singing or buried drop often repeats (the review's non-binding note 1)",
}
SAME_TOL = 1e-6                        # the Song equals backing plus stem to float precision (float32)
MOISES_MARGIN_S = B.MOISES_LAG_MS / 1000.0
LEAD_N = int(round(B.LEAD_IN_S * SR))
N = int(round(WINDOW_S * SR))
FINAL_SCHEMA = B.MODEL_SCHEMAS["real_v2"]
SCOPE_V2 = "scope-v2"


def real_v2_dir(root=None):
    return B._r(root) / REAL_V2


def excerpts_path(root=None):
    return real_v2_dir(root) / "excerpts.json"


def moises_json(root=None):
    return B._r(root) / "moises.json"


def moises_check_path(root=None):
    return real_v2_dir(root) / "moises-check.json"


def real_v2_json(root=None):
    return B._r(root) / "real-v2.json"


def cand_dir(t, c, root=None):
    return real_v2_dir(root) / t / c


def recipe_dir(t, c, recipe, root=None):
    if recipe not in B.REAL_CARRIERS:
        raise ValueError(f"{recipe!r} is not a real carrier recipe")
    return cand_dir(t, c, root) / recipe


def window_starts(span, hop=B.EXCERPT_HOP_S, seconds=WINDOW_S):
    """(Pure.) The 10-s windows on a `hop` grid from the span's start, each wholly inside the span. -> [start s]."""
    a, e = float(span[0]), float(span[1])
    if e - a < seconds - 1e-9:
        return []
    k = int((e - a - seconds) / hop + 1e-9)
    return [round(a + i * hop, 6) for i in range(k + 1)]


def _active(act):
    return all(isinstance((act or {}).get(h), (int, float)) and act[h] >= B.ACTIVE for h in ("A", "B"))


def excerpt_choice(span, rows, gaps=SECOND_GAPS):
    """(Pure.) The excerpt rule (`board.EXCERPT_RULE`) on one song's windows. rows: [{"start", "steady": bool,
    "steady_low_db", "exposure_db", "activity": {"A", "B"}}], one a window of `window_starts(span)`. Steady first (if
    none, all, said), then active on both halves (if none, the steady pool, said); ranked by exposure, highest first,
    the earliest on a tie; c1 the first; c2 the best-ranked at least gaps[0] from c1, else gaps[1], else none.
    -> {"span", "windows", "steady", "active", "fallback", "pool", "second_gap_s", "candidates"}."""
    starts = window_starts(span)
    if not starts:
        raise SystemExit(f"the span {span} holds no 10-s window")
    got = sorted(round(float(r["start"]), 6) for r in rows)
    if got != starts:
        raise SystemExit(f"the windows {got[:3]}... are not the span's 10-s windows on a {B.EXCERPT_HOP_S:g}-s hop")
    steady = [r for r in rows if r["steady"]]
    pool = steady or list(rows)
    active = [r for r in pool if _active(r["activity"])]
    pool2 = active or pool
    ranked = sorted(pool2, key=lambda r: (-float(r["exposure_db"]), float(r["start"])))
    first = ranked[0]
    second, used = None, None
    for g in gaps:
        second = next((r for r in ranked[1:] if abs(float(r["start"]) - float(first["start"])) >= g - 1e-9), None)
        if second is not None:
            used = g
            break
    cands = []
    for cid, r in zip(B.EXCERPT_IDS, [first] + ([second] if second else [])):
        s0 = round(float(r["start"]), 6)
        cands.append({"id": cid, "excerpt": [s0, round(s0 + WINDOW_S, 6)], "rank": ranked.index(r) + 1,
                      "exposure_db": float(r["exposure_db"]), "steady": bool(r["steady"]),
                      "steady_low_db": r.get("steady_low_db"), "activity": dict(r["activity"]),
                      "active": _active(r["activity"])})
    return {"span": [float(span[0]), float(span[1])], "windows": len(rows), "steady": len(steady),
            "active": len(active), "fallback": {"steady": not steady, "active": not active},
            "pool": len(pool2), "second_gap_s": used, "candidates": cands}


def inside_span(excerpt, span):
    """(Pure.) The excerpt lies wholly inside the span."""
    return float(span[0]) - 1e-9 <= float(excerpt[0]) and float(excerpt[1]) <= float(span[1]) + 1e-9


def span_refusal(record_span, excerpts_span):
    """(Pure.) The excerpts must come from the record's span, unchanged: why not, or None."""
    if [round(float(v), 6) for v in record_span] != [round(float(v), 6) for v in excerpts_span]:
        return f"the span {excerpts_span} is not the record's {record_span}: a changed span is refused"
    return None


def song_of_parts(ref, backing, stem, tol=SAME_TOL):
    """(numpy.) The Song equals backing plus stem to float precision: (max |difference|, passes)."""
    import numpy as np

    d = float(np.max(np.abs(np.asarray(backing, np.float64) + np.asarray(stem, np.float64)
                            - np.asarray(ref, np.float64))))
    return d, d <= tol


def fold_loss_db(left, right):
    """The mono fold's loss: the mid's K-weighted loudness less the channels' mean loudness (0 for a centred mono source,
    about -3 dB for uncorrelated channels). numpy, pyloudnorm."""
    import numpy as np

    from learn import song_aug as SA

    L, R = np.asarray(left, np.float64), np.asarray(right, np.float64)
    ch = 10 * np.log10((10 ** (SA.lufs(L) / 10) + 10 ** (SA.lufs(R) / 10)) / 2)
    return float(SA.lufs((L + R) / 2) - ch)


def read_stereo(path, start_s, dur_s, sr=SR):
    """[n, 2] at sr from start_s (zeros before the file's start), read and resampled as `pretrain_set.load_mono` does."""
    import numpy as np
    import soundfile as sf
    from scipy.signal import resample_poly

    info = sf.info(str(path))
    a = max(0.0, start_s)
    x, fs = sf.read(str(path), dtype="float32", always_2d=True, start=int(round(a * info.samplerate)),
                    frames=int(round((dur_s - (a - start_s)) * info.samplerate)))
    if x.shape[1] == 1:
        x = np.repeat(x, 2, 1)
    x = x[:, :2]
    if fs != sr:
        g = math.gcd(sr, fs)
        x = np.stack([resample_poly(x[:, k], sr // g, fs // g) for k in range(2)], 1).astype(np.float32)
    if start_s < 0:
        x = np.concatenate([np.zeros((int(round(-start_s * sr)), 2), np.float32), x])
    n = int(round(dur_s * sr))
    return np.pad(x, ((0, max(0, n - len(x))), (0, 0)))[:n]


def read_mono(path, start_s, dur_s, sr=SR):
    """The mono mix (`pretrain_set.load_mono`) from start_s for dur_s, zeros before the file's start and after its end."""
    import numpy as np

    from learn import pretrain_set as PS

    a = max(0.0, start_s)
    x = np.asarray(PS.load_mono(str(path), sr, a, dur_s - (a - start_s)), np.float32)
    if start_s < 0:
        x = np.concatenate([np.zeros(int(round(-start_s * sr)), np.float32), x])
    n = int(round(dur_s * sr))
    return np.pad(x, (0, max(0, n - len(x))))[:n]


def _save_npy(p, y):
    import numpy as np

    if p.exists():
        raise SystemExit(f"{p} exists: never overwritten")
    p.parent.mkdir(parents=True, exist_ok=True)
    np.save(p, np.asarray(y, np.float32))
    return B.file_sha(p)


def stage_recipe(t, c, recipe, ref_sha, guitar_in, ref, song_sha, root, extra=None):
    """One candidate's recipe folder: guitar_in.npy (the guitar with the lead-in), stem.npy (over the excerpt), backing.npy
    (ref less stem, float32), source.json (written last). The Song equals backing plus stem to float precision, else
    stop. -> source.json's body."""
    import numpy as np

    d = recipe_dir(t, c, recipe, root)
    if d.exists() and any(d.iterdir()):
        raise SystemExit(f"{d} holds files already: never overwritten (move it aside)")
    gin = np.asarray(guitar_in, np.float32)
    if len(gin) != B.CARRIER_SAMPLES:
        raise SystemExit(f"{t} {c} {recipe}: the guitar with its lead-in has {len(gin)} samples, not {B.CARRIER_SAMPLES}")
    stem = gin[LEAD_N:]
    backing = (np.asarray(ref, np.float32) - stem).astype(np.float32)
    dmax, ok = song_of_parts(ref, backing, stem)
    if not ok:
        raise SystemExit(f"{t} {c} {recipe}: backing plus stem is {dmax:.2e} off the Song: stop")
    files = {"ref": ref_sha}
    for name, y in (("guitar_in", gin), ("stem", stem), ("backing", backing)):
        files[name] = _save_npy(d / f"{name}.npy", y)
    body = {"tag": t, "candidate": c, "recipe": recipe, "files": files, "song_sha256": song_sha,
            "song_equals_backing_plus_stem_max_abs": dmax, **(extra or {}),
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    (d / "source.json").write_text(json.dumps(body, indent=1, default=float) + "\n")
    return body


def staged_refusal(d, source):
    """Why a staged recipe folder's files are not the ones its source.json names, or None (zero renders)."""
    bad = []
    for name, sha in (source.get("files") or {}).items():
        f = (d.parent if name == "ref" else d) / f"{name}.npy"
        if not f.exists() or B.file_sha(f) != sha:
            bad.append(name)
    return f"{d}: files differ from source.json: {bad}" if bad else None


def real_records(root):
    """real.json's records and sources (refused unless valid)."""
    p = B.real_json(root)
    if not p.exists():
        raise SystemExit(f"{p}: no real songs")
    doc = json.loads(p.read_text())
    bad = [w for s in doc["songs"] for w in [B.song_refusal(s)] if w]
    if bad:
        raise SystemExit(f"real.json is not valid: {bad[:3]}")
    return doc


def source_of(t, root):
    p = B.song_dir(t, root) / B.SONG_FILES["source"]
    if not p.exists():
        raise SystemExit(f"{t}: no songs/{t}/source.json (`board_build draft` writes it)")
    return json.loads(p.read_text())


def excerpt_song(rec, root, sep, log=print):
    """One song's excerpt rule and staging (one separation of the span). -> its excerpts.json record."""
    import numpy as np

    from learn import ear_vreal as E
    from learn import product_path as PP
    from learn import song_aug as SA

    t = rec["tag"]
    src = source_of(t, root)
    path = pathlib.Path(src["path"]).expanduser()
    if not path.exists():
        raise SystemExit(f"{t}: the song's file is not on disk")
    sha = B.file_sha(path)
    if sha != src["sha256"]:
        raise SystemExit(f"{t}: the song file's sha256 {sha[:12]} is not source.json's {src['sha256'][:12]}")
    s0, s1 = float(rec["span"][0]), float(rec["span"][1])
    a0 = max(0.0, s0 - B.LEAD_IN_S)
    mix = read_mono(path, a0, s1 - a0).astype(np.float64)
    t0 = time.time()
    stem = np.asarray(sep(mix), np.float64)
    sep_s = time.time() - t0
    if len(stem) != len(mix) or not np.isfinite(stem).all():
        raise SystemExit(f"{t}: the separation returned {len(stem)} samples for {len(mix)}, or a non-finite one")

    def at(start):
        return int(round((start - a0) * SR))

    rows = []
    for st0 in window_starts(rec["span"]):
        k = at(st0)
        st, mx = stem[k:k + N], mix[k:k + N]
        if len(st) < N:
            raise SystemExit(f"{t}: the window at {st0} runs past the read span")
        ok, low = PP.steady_whole(st, SR)
        rows.append({"start": st0, "steady": bool(ok), "steady_low_db": float(low),
                     "exposure_db": float(SA.lufs(st)) - float(SA.lufs(mx)), "activity": E.activity(st)})
    ch = excerpt_choice(rec["span"], rows)
    for c in ch["candidates"]:
        if not inside_span(c["excerpt"], rec["span"]):
            raise SystemExit(f"{t} {c['id']}: {c['excerpt']} is not inside the span")
        k = at(c["excerpt"][0])
        ref = mix[k:k + N].astype(np.float32)
        lo = k - LEAD_N
        gin = stem[max(0, lo):k + N]
        if lo < 0:
            gin = np.concatenate([np.zeros(-lo), gin])
        ref_sha = _save_npy(cand_dir(t, c["id"], root) / B.SONG_FILES["ref"], ref)
        body = stage_recipe(t, c["id"], B.CARRIER_XLANCE, ref_sha, gin, ref, sha, root,
                            {"separator": "X-LANCE gtr_mss (direct_stems.stem_separator, trusted_data.SEP), the span "
                                          "read once with the lead-in"})
        lr = read_stereo(path, c["excerpt"][0], WINDOW_S)
        c["mono_fold_loss_db"] = fold_loss_db(lr[:, 0], lr[:, 1])
        c["song_equals_backing_plus_stem_max_abs"] = body["song_equals_backing_plus_stem_max_abs"]
        c["files"] = body["files"]
    out = {**ch, "song_sha256": sha, "read": {"from_s": a0, "to_s": s1, "lead_in_s": s0 - a0},
           "separation_seconds": sep_s, "rows": rows, "title": rec["title"], "part": rec["part"],
           "guitar": rec.get("guitar"), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    (real_v2_dir(root) / t / EXCERPT_JSON).write_text(json.dumps(out, indent=1, default=float) + "\n")
    fb = "".join(f" ({k} fallback)" for k, v in ch["fallback"].items() if v)
    log(f"{t} {rec['title']}: {ch['windows']} windows, {ch['steady']} steady, {ch['active']} active{fb}; candidates "
        f"{[(c['id'], c['excerpt'], round(c['exposure_db'], 1)) for c in ch['candidates']]} (second gap "
        f"{ch['second_gap_s']}); separation {sep_s:.0f} s")
    return out


def cmd_excerpts(args):
    """The excerpt rule on every real song (one X-LANCE separation a song, MPS): real-v2/, then excerpts.json once."""
    from learn import board_loudar as BL
    from learn import direct_stems as DS
    from learn import ks_extend as X
    from learn import pretrain_set as PS
    from learn import real_song_exam as RSE
    from learn import trusted_data as T

    root = B.board_root(args.data_dir)
    out = excerpts_path(root)
    if out.exists():
        raise SystemExit(f"{out} exists: the excerpts are chosen once")
    doc = real_records(root)
    own = {os.getpid(), os.getppid()}
    songs, sep = {}, None
    for rec in sorted(doc["songs"], key=lambda s: s["tag"]):
        t = rec["tag"]
        done = real_v2_dir(root) / t / EXCERPT_JSON
        if done.exists():
            songs[t] = json.loads(done.read_text())
            why = span_refusal(rec["span"], songs[t]["span"])
            if why:
                raise SystemExit(f"{t}: {why}")
            print(f"{t}: done already (its excerpt.json)", flush=True)
            continue
        if (real_v2_dir(root) / t).exists():
            raise SystemExit(f"{real_v2_dir(root) / t} holds a partial song (no excerpt.json): move it aside first")
        if PS.free_gb() < B.DISK_GUARD_GB:
            raise SystemExit(f"DISK GUARD: free disk below {B.DISK_GUARD_GB:.0f} GB")
        busy = BL.renders_running(X._ps(), own)
        if busy:
            raise SystemExit(f"a render is running ({busy}): a separation never runs beside one")
        RSE.wait_mps()
        if sep is None:
            sep = DS.stem_separator(T.SEP, args.device)
        songs[t] = excerpt_song(rec, root, sep, lambda m: print(m, flush=True))
    body = {"schema": B.MODEL_SCHEMAS["excerpts"], "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "rule": {**B.EXCERPT_RULE, "second_call": SECOND_CALL}, "real_json_sha256": B.file_sha(B.real_json(root)),
            "songs": {t: {k: v for k, v in s.items() if k != "rows"} for t, s in sorted(songs.items())}}
    out.write_text(json.dumps(body, indent=1, default=float) + "\n")
    n = sum(len(s["candidates"]) for s in songs.values())
    print(f"BOARD REAL EXCERPTS DONE: {len(songs)} songs, {n} candidates -> {out}; for the ledger's "
          f"{B.KEY_REAL_EXCERPTS}, before the real scope page: sha256 {B.file_sha(out)}", flush=True)


def load_excerpts(root):
    p = excerpts_path(root)
    if not p.exists():
        raise SystemExit(f"{p}: run `learn.board_real excerpts` first")
    return json.loads(p.read_text()), B.file_sha(p)


# --- the Moises check (amendment 6) ---

def moises_numbers(ref, ext, margin):
    """(numpy, scipy.) (stem + backtrack) against the excerpt. ext: (stem + backtrack) read from the excerpt's start less
    `margin` samples, len(ref) + 2 margin long. The lag: the cross-correlation peak within +-margin (positive: Moises
    late); the least-squares gain of the aligned sum onto ref (dB); the correlation after both.
    -> ({"lag_ms", "gain_db", "corr"}, lag samples, linear gain)."""
    import numpy as np
    from scipy.signal import fftconvolve

    x, s = np.asarray(ref, np.float64), np.asarray(ext, np.float64)
    n = len(x)
    if len(s) != n + 2 * margin:
        raise SystemExit(f"the Moises read has {len(s)} samples, not {n + 2 * margin}")
    c = fftconvolve(s, x[::-1], mode="valid")
    d = int(np.argmax(c)) - margin
    al = s[margin + d:margin + d + n]
    ss = float(al @ al)
    g = float(x @ al) / ss if ss > 0 else 0.0
    r = float(np.corrcoef(x, al)[0, 1]) if x.std() > 0 and al.std() > 0 else 0.0
    gdb = 20 * math.log10(g) if g > 0 else float("nan")
    return {"lag_ms": d / SR * 1000.0, "gain_db": gdb, "corr": r}, d, g


def moises_candidate(t, c, files, root):
    """One candidate's Moises numbers and, on a pass, its staged loudar-moises folder. -> {numbers, why, staged}."""
    import numpy as np

    cd = cand_dir(t, c["id"], root)
    xsrc = json.loads((cd / B.CARRIER_XLANCE / "source.json").read_text())
    ref_p = cd / B.SONG_FILES["ref"]
    if B.file_sha(ref_p) != xsrc["files"]["ref"]:
        raise SystemExit(f"{t} {c['id']}: ref.npy is not the file the excerpt staged")
    ref = np.load(ref_p).astype(np.float64)
    m = int(round(MOISES_MARGIN_S * SR))
    a = float(c["excerpt"][0]) - B.LEAD_IN_S - MOISES_MARGIN_S
    dur = B.LEAD_IN_S + WINDOW_S + 2 * MOISES_MARGIN_S
    stem = read_mono(files["stem"]["path"], a, dur).astype(np.float64)
    back = read_mono(files["backtrack"]["path"], a, dur).astype(np.float64)
    nums, d, g = moises_numbers(ref, (stem + back)[LEAD_N:], m)
    why = B.moises_numbers_refusal(nums)
    out = {"numbers": nums, "why": why, "staged": False}
    if why is None:
        gin = g * stem[m + d:m + d + LEAD_N + N]
        stage_recipe(t, c["id"], B.CARRIER_MOISES, xsrc["files"]["ref"], gin, ref.astype(np.float32),
                     xsrc["song_sha256"], root,
                     {"moises": {**nums, "lag_samples": d, "gain": g,
                                 "files": {k: files[k]["sha256"] for k in B.MOISES_PARTS}}})
        out["staged"] = True
    return out


def moises_song_refusal(files, src_sha):
    """One song's moises.json record against the files on disk: why it uses X-LANCE, or None (reads the files)."""
    why = B.moises_files_refusal(files)
    if why:
        return why
    for part in B.MOISES_PARTS:
        p = pathlib.Path(files[part]["path"]).expanduser()
        if not p.exists():
            return f"the Moises {part} is not on disk: X-LANCE"
        if B.file_sha(p) != files[part]["sha256"]:
            return f"the Moises {part}'s sha256 is not moises.json's: X-LANCE"
    made = files.get("made_from")
    if B.SHA.match(str(made or "")) and made != src_sha:
        return "made from another file than the board's (made_from is not source.json's sha256): X-LANCE"
    return None


def cmd_moises_check(args):
    root = B.board_root(args.data_dir)
    mj = moises_json(root)
    if not mj.exists():
        raise SystemExit(f"{mj}: no Moises files listed: every real song uses X-LANCE")
    outp = moises_check_path(root)
    if outp.exists():
        raise SystemExit(f"{outp} exists: the Moises check runs once")
    mdoc = json.loads(mj.read_text())
    ex, ex_sha = load_excerpts(root)
    real = {s["tag"]: s for s in real_records(root)["songs"]}
    res = {}
    for t, files in sorted((mdoc.get("songs") or {}).items()):
        if t not in real or t not in ex["songs"]:
            raise SystemExit(f"moises.json names {t}: not a real song with excerpts")
        why = moises_song_refusal(files or {}, source_of(t, root)["sha256"])
        rec = {"title": real[t]["title"], "made_from": (files or {}).get("made_from"), "files_why": why,
               "candidates": {}}
        if why is None:
            fx = {k: {"path": str(pathlib.Path(files[k]["path"]).expanduser()), "sha256": files[k]["sha256"]}
                  for k in B.MOISES_PARTS}
            for c in ex["songs"][t]["candidates"]:
                rec["candidates"][c["id"]] = moises_candidate(t, c, fx, root)
        rec["uses"] = {c["id"]: (B.CARRIER_MOISES if (rec["candidates"].get(c["id"]) or {}).get("why", "x") is None
                                 else B.CARRIER_XLANCE) for c in ex["songs"][t]["candidates"]}
        res[t] = rec
        nums = {k: (v["numbers"], v["why"]) for k, v in rec["candidates"].items()}
        print(f"{t} {real[t]['title']}: {why or 'files pass'}; {json.dumps(nums, default=float)}; uses {rec['uses']}",
              flush=True)
    body = {"schema": B.MODEL_SCHEMAS["moises_check"], "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "rule": B.MOISES_RULE, "moises_sha256": B.file_sha(mj), "excerpts_sha256": ex_sha, "songs": res}
    outp.parent.mkdir(parents=True, exist_ok=True)
    outp.write_text(json.dumps(body, indent=1, default=float) + "\n")
    staged = sum(v["staged"] for r in res.values() for v in r["candidates"].values())
    print(f"BOARD MOISES CHECK DONE: {len(res)} songs listed, {staged} Moises candidates staged -> {outp}; next: LOUDAR "
          "(--recipe loudar-moises) and stage-real for them")


# --- the final records (version 2's real songs) ---

def place_of(t, c, recipe, root):
    p = recipe_dir(t, c, recipe, root) / B.SONG_FILES["place"]
    return json.loads(p.read_text()) if p.exists() else None


def passing_recipes(places):
    """(Pure.) The recipes whose staged carrier passes: places {recipe: place.json or None}."""
    return [r for r in B.REAL_CARRIERS if places.get(r) and (places[r].get("carrier") or {}).get("why", "x") is None]


def final_choice(cands, verdicts, recipes_ok, moises_pass):
    """(Pure.) One song's version-2 card: its first Keep in rank order whose carrier passes. cands: excerpts.json's
    candidates; verdicts: {cand id: verdict}; recipes_ok: {cand id: [passing recipes]}; moises_pass: {cand id: bool}
    (moises-check passed). The Moises recipe where it passes, else X-LANCE's. -> ({"candidate", "recipe"} or None, why).
    A Moises pass with no passing Moises carrier staged stops (run LOUDAR and stage-real for it first)."""
    for c in sorted(cands, key=lambda x: x["rank"]):
        cid = c["id"]
        if verdicts.get(cid) != B.SCOPE_KEEP:
            continue
        ok = recipes_ok.get(cid) or []
        if moises_pass.get(cid) and B.CARRIER_MOISES not in ok:
            raise SystemExit(f"{cid}: its Moises check passed but no passing Moises carrier is staged: run LOUDAR and "
                             "stage-real for the Moises recipe first (never a silent fallback)")
        if B.CARRIER_MOISES in ok:
            return {"candidate": cid, "recipe": B.CARRIER_MOISES}, None
        if B.CARRIER_XLANCE in ok:
            return {"candidate": cid, "recipe": B.CARRIER_XLANCE}, None
    asked = [c["id"] for c in cands if c["id"] in verdicts]
    if not asked:
        return None, "no candidate was on the real scope page (every carrier failed its checks)"
    return None, f"no Keep among {asked} ({ {k: verdicts[k] for k in asked} })"


def song_notes(notes, t):
    """(Pure.) The listener's scope notes for one song: {"<tag>/<cand>": note} -> {cand: note}."""
    return {k.split("/", 1)[1]: v for k, v in sorted((notes or {}).items()) if k.split("/", 1)[0] == t and v}


def final_record(rec, cand, recipe, notes=None):
    """(Pure.) The version-2 record: the real.json record with the final excerpt and the carrier recipe, and the
    listener's scope notes on its candidates (`scope_notes`, {cand: note}) where there are any."""
    out = json.loads(json.dumps(rec))
    out["excerpt"] = list(cand["excerpt"])
    out["carrier"] = recipe
    out["seen_by"]["carrier_recipe"] = recipe
    if notes:
        out["scope_notes"] = dict(notes)
    why = B.song_refusal(out)
    if why:
        raise SystemExit(why)
    return out


def cmd_final(args):
    root = B.board_root(args.data_dir)
    outp = real_v2_json(root)
    if outp.exists():
        raise SystemExit(f"{outp} exists: version 2's real songs are written once")
    ex, ex_sha = load_excerpts(root)
    real = real_records(root)
    vdoc = json.loads(pathlib.Path(args.answers).read_text())
    kp = B._r(root) / SCOPE_V2 / "key.json"
    if not kp.exists() or vdoc.get("build") != json.loads(kp.read_text()).get("build"):
        raise SystemExit(f"{args.answers}: not the verdicts of the real scope page's build")
    if vdoc.get("excerpts_sha256") != ex_sha:
        raise SystemExit("the verdicts were given on another excerpts.json")
    mc = json.loads(moises_check_path(root).read_text()) if moises_check_path(root).exists() else {"songs": {}}
    songs, chosen, left, notes = [], {}, {}, {}
    for rec in sorted(real["songs"], key=lambda s: s["tag"]):
        t = rec["tag"]
        e = ex["songs"].get(t)
        if e is None:
            raise SystemExit(f"{t}: no excerpts")
        why = span_refusal(rec["span"], e["span"])
        if why:
            raise SystemExit(f"{t}: {why}")
        verdicts = {k.split("/", 1)[1]: v for k, v in (vdoc.get("verdicts") or {}).items() if k.split("/", 1)[0] == t}
        ok = {c["id"]: passing_recipes({r: place_of(t, c["id"], r, root) for r in B.REAL_CARRIERS})
              for c in e["candidates"]}
        mp = {k: v.get("why", "x") is None for k, v in ((mc["songs"].get(t) or {}).get("candidates") or {}).items()}
        pick, why = final_choice(e["candidates"], verdicts, ok, mp)
        nts = song_notes(vdoc.get("notes"), t)
        if nts:
            notes[t] = nts
        if pick is None:
            left[t] = why
            print(f"{t} {rec['title']}: left out ({why}){' notes ' + json.dumps(nts) if nts else ''}")
            continue
        cand = next(c for c in e["candidates"] if c["id"] == pick["candidate"])
        songs.append(final_record(rec, cand, pick["recipe"], nts))
        chosen[t] = pick
        print(f"{t} {rec['title']}: {pick['candidate']} {cand['excerpt']} {pick['recipe']}")
    body = {"schema": FINAL_SCHEMA, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "songs": songs,
            "sources": {s["tag"]: real["sources"][s["tag"]] for s in songs}, "chosen": chosen, "left_out": left,
            "scope_notes": notes,
            "excerpts_sha256": ex_sha, "verdicts_sha256": B.file_sha(args.answers),
            "real_json_sha256": B.file_sha(B.real_json(root)),
            "moises_check_sha256": B.file_sha(moises_check_path(root)) if moises_check_path(root).exists() else None}
    outp.write_text(json.dumps(body, indent=1) + "\n")
    print(f"BOARD REAL FINAL: {len(songs)} kept, {len(left)} left out -> {outp} (sha256 {B.file_sha(outp)}); next "
          "`board_build build-real`, then `board add-songs --songs` this file")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_real", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("check", cmd_check), ("write", cmd_write)):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        p.add_argument("--file", action="append", default=[], help="SLUG=PATH: a song's file where R1's is gone")
        if name == "write":
            p.add_argument("--out", default=None, help="the board folder (default: the data root's board)")
        p.set_defaults(fn=fn)
    p = sub.add_parser("excerpts")
    p.add_argument("--data-dir", default=None)
    p.add_argument("--device", default="mps", choices=("mps", "cpu"))
    p.set_defaults(fn=cmd_excerpts)
    p = sub.add_parser("moises-check")
    p.add_argument("--data-dir", default=None)
    p.set_defaults(fn=cmd_moises_check)
    p = sub.add_parser("final")
    p.add_argument("--data-dir", default=None)
    p.add_argument("--answers", required=True, help="the real scope page's verdicts (scope-v2/verdicts.json)")
    p.set_defaults(fn=cmd_final)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main(sys.argv[1:])
