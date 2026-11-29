"""The board's real songs: R1's seven as board records (`docs/board-plan.md` section 1; the user's yes, 2026-11-29).

    $MAIN -m learn.board_real check [--file SLUG=PATH ...]          # zero renders: each stored window against its file
    $MAIN -m learn.board_real write [--file SLUG=PATH ...]          # -> <board>/real.json, written once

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
"""

from __future__ import annotations

import argparse
import json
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
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main(sys.argv[1:])
