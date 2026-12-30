"""brd-clear's stop test, unit U1: the inputs (zero renders, no net, no separation, CPU).

    $MAIN -m learn.clear_inputs --data-dir ~/ndsp-presets timing     # each second guitar's delay, both halves
    $MAIN -m learn.clear_inputs --data-dir ~/ndsp-presets sums       # true.npy, sum.npy, guitars.json
    $MAIN -m learn.clear_inputs --data-dir ~/ndsp-presets folders    # the stored searches' folders
    $MAIN -m learn.clear_inputs --data-dir ~/ndsp-presets check      # every known answer; check.json with "ok"

The names, song lists and file layout are `learn/board_clear.py`'s. Everything is written under
`<data>/board-clear/inputs/`; every stored file is read only. A file already there must be the same, else it refuses.

- **timing**: a second guitar is an amp track of the song's own backing (or the one the made songs added) that sounds in
  the 10-s window. Its delay behind its own dry recording is read by the census's waveform test (GCC-PHAT, 80 Hz to
  4 kHz, the peak of the curve's envelope: `gcc_window`, a port of the pairing tool's) on each judged half of the
  window and on all of it. Accepted when no two of the three readings are more than `board_clear.TIMING_TOL` samples
  apart; the whole window's reading is the one used. The amp track lags the dry recording by `raw` samples; a render
  lags its input by `LATENCY`, so the dry recording is moved by `raw - LATENCY`, as the target's own stored delay is.
- **sums**: `true.npy` is the stored truth DI moved by the song's stored delay, its 10 s (the audit's `true_di`). Each
  second dry recording is levelled once (the stored songs' own step for its set), moved by its own delay, and scaled so
  that its loudness against the target's dry guitar equals its amp track's loudness against the target's amp track in
  the mix (LUFS of the mono mix, where the stem comes from). `sum.npy` is the target plus the scaled seconds; no
  loudness step here (the carrier check takes it once).
- **folders**: each stored search's folder in the product's own file names, every file checked against its stored hash.
- **check**: the known answers, each with its number; check.json's `ok` is true only when all hold.

Standard library at import. Song tags only: no path, track name, setting or score is kept here or printed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pathlib
import re
import shutil
import sys

from learn import board_clear as BC

SR, N = BC.SR, BC.SAMPLES
LEAD = 12000                       # the DI form's 0.25-s lead-in (board_dyn.LEAD; a test holds them equal)
LATENCY = 52                       # Morgan's render latency (pretrain_set.LATENCY; a test holds them equal)
GCC_BAND, GCC_MAXLAG_S = (80, 4000), 0.2          # the pairing tool's band and search range
GCC_SIDE_S = 0.002                 # a side peak is at least this far from the main one
SILENT_LUFS = -69.9                # song_aug.lufs's floor: the track does not sound in the window
RECORD_SECOND_DB = -3.0            # the made songs' added guitar against the target (mixes.py's G_DB, mono-mix LUFS)
RULE, LUFS_ONLY = "rule", "lufs"   # board_dyn.level_step's names
CONTROL_SHIFT_S = 5.0              # the envelope check's control: the amp track moved by this much
RESIDUAL_DB = -100.0               # "equal": the residual's power against the signal's
SCALE_TOL_DB = 0.01
SONG_LEVEL_TOL_DB = 1.0            # a second guitar's level fitted from the song file itself (its master compresses)
DISK_GB = 15.0

SCHEMA = {k: f"board-clear-{k}-1" for k in ("timing", "guitars", "folder", "check")}


# --- small parts --------------------------------------------------------------------------------------------------------

def file_sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def disk_guard(free_gb=None):
    free = shutil.disk_usage(pathlib.Path.home()).free / 1e9 if free_gb is None else free_gb
    if free < DISK_GB:
        raise SystemExit(f"DISK GUARD: {free:.1f} GB free, below {DISK_GB:.0f}: stop")


def _inside(p, data):
    root = BC.inputs_dir(data).resolve()
    if root not in pathlib.Path(p).resolve().parents:
        raise SystemExit(f"{p} is outside {root}: refused")


def _put(p, blob, data, replace=False):
    """Write bytes once under inputs/: a file already there must hold the same bytes."""
    p = pathlib.Path(p)
    _inside(p, data)
    if p.exists() and not replace:
        if p.read_bytes() != blob:
            raise SystemExit(f"{p} exists and differs: never overwritten")
        return p
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(p.name + f".{os.getpid()}.tmp")
    tmp.write_bytes(blob)
    tmp.replace(p)
    return p


def put_json(p, obj, data, replace=False):
    return _put(p, (json.dumps(obj, indent=1, ensure_ascii=False, default=float) + "\n").encode(), data, replace)


def put_npy(p, x, data):
    import io

    import numpy as np

    b = io.BytesIO()
    np.save(b, np.asarray(x, np.float32))
    return _put(p, b.getvalue(), data)


def lufs(x):
    import numpy as np

    from learn import song_aug as SA

    return float(SA.lufs(np.asarray(x, np.float64)))


def residual_db(a, b):
    """(numpy.) The power of a - b against b's, dB (-400 when equal)."""
    import numpy as np

    a, b = np.asarray(a, np.float64), np.asarray(b, np.float64)
    e = float(np.sum((a - b) ** 2))
    return -400.0 if e == 0 else 10 * math.log10(e / max(float(np.sum(b ** 2)), 1e-300))


# --- the waveform test (the census's, one window at a time) -------------------------------------------------------------

def band_limit(x):
    from scipy import signal

    return signal.sosfilt(signal.butter(4, list(GCC_BAND), btype="bandpass", fs=SR, output="sos"), x)


def gcc_window(amp, di, sr=SR, maxlag=None):
    """The pairing tool's one-window reading (`gcc.gcc_window`): -> (samples the amp track lags the dry recording, the
    peak over the largest side peak, polarity). Polarity-blind: the peak of the GCC curve's envelope."""
    import numpy as np
    from scipy import signal

    maxlag = int(GCC_MAXLAG_S * sr) if maxlag is None else maxlag
    size = 1 << int(np.ceil(np.log2(len(amp) + len(di))))
    x = np.fft.rfft(amp, size) * np.conj(np.fft.rfft(di, size))
    x /= np.abs(x) + 1e-12
    f = np.fft.rfftfreq(size, 1 / sr)
    x[(f < GCC_BAND[0]) | (f > GCC_BAND[1])] = 0
    c = np.fft.irfft(x, size)
    lags = np.arange(-maxlag, maxlag + 1)
    cur = c[lags % size]
    env = np.abs(signal.hilbert(cur))
    i = int(np.argmax(env))
    far = np.abs(lags - lags[i]) > int(GCC_SIDE_S * sr)
    return int(lags[i]), float(env[i] / max(float(env[far].max()), 1e-12)), 1 if cur[i] >= 0 else -1


def halves():
    from learn import rescore as R

    return dict(R.HALVES)


def read_delay(amp, di):
    """The delay of an amp track behind its dry recording on each judged half and on the whole window. -> {"A", "B",
    "all": {"raw", "peak"}} (None where either is silent)."""
    import numpy as np

    ab, db = band_limit(np.asarray(amp, np.float64)), band_limit(np.asarray(di, np.float64))
    out = {}
    for h, (a, b) in {**halves(), "all": (0.0, N / SR)}.items():
        s = slice(int(a * SR), int(b * SR))
        if not (np.any(amp[s]) and np.any(di[s])):
            out[h] = None
            continue
        lag, peak, pol = gcc_window(ab[s], db[s])
        out[h] = {"raw": lag, "peak": round(peak, 3), "polarity": pol}
    return out


def verdict(reading, tol=BC.TIMING_TOL):
    """(Pure.) -> (accepted, why or None, the raw delay used or None)."""
    if any(reading.get(h) is None for h in ("A", "B", "all")):
        return False, "silent in a half of the window: no delay to read", None
    a, b, w = (reading[h]["raw"] for h in ("A", "B", "all"))
    if abs(a - b) > tol:
        return False, f"the halves' delays are {abs(a - b)} samples apart (limit {tol})", None
    if max(abs(w - a), abs(w - b)) > tol:
        return False, f"the whole window reads {w}, the halves {a} and {b}", None
    return True, None, w


# --- which tracks are guitars, and whose dry recording is whose (pure) --------------------------------------------------

def guitar_of(name):
    """(Pure.) The guitar an electric-guitar amp track belongs to, by the libraries' names ('10_ElecGtr2.wav' ->
    'elecgtr2'; 'GTR 2 Amp M80.wav' -> 'gtr2'; 'GTR Amp_M80.wav' -> 'gtr'), or None for any other track."""
    s = str(name).rsplit("/", 1)[-1].rsplit(".", 1)[0]
    m = re.fullmatch(r"\d+_(ElecGtr\d+(?:DT)?)(?:Mic\d+)?", s)
    if m:
        return m.group(1).lower()
    m = re.match(r"GTR(?: (\d+))? (?:Amp\b|Amp_|M80|TF11|TF51)", s)
    return f"gtr{m.group(1) or ''}" if m else None


def dry_of(guitar, names):
    """(Pure.) The dry recording of a guitar among a session folder's names; None when there is none, refused when
    more than one fits."""
    out = []
    for n in names:
        s = str(n).rsplit(".", 1)[0]
        m = re.fullmatch(r"\d+_(ElecGtr\d+(?:DT)?)DI", s)
        t = re.match(r"GTR(?: (\d+))? DI(?:\b|_)", s)
        if (m and m.group(1).lower() == guitar) or (t and f"gtr{t.group(1) or ''}" == guitar):
            out.append(n)
    if len(out) > 1:
        raise SystemExit(f"{guitar}: {len(out)} dry recordings fit")
    return out[0] if out else None


# --- the stored songs (read only) ---------------------------------------------------------------------------------------

def realamp(data=None):
    return BC.data_root(data) / "board-realamp"


def made(data=None):
    return BC.data_root(data) / "runs" / "flow-audit" / "whole-known" / "songs"


def record_root(tag, data=None):
    """An R3 song's stored song and truth: the real sessions' board, or the plugin-made one."""
    return realamp(data) if tag in BC.SONGS else BC.data_root(data) / "board-dyn" / "crunch"


def intake(data=None):
    return BC.read_json(realamp(data) / "intake.json")["songs"]


def place_of(tag, root):
    return BC.read_json(root / "songs" / tag / "place.json")


def truth_di(tag, root):
    """The stored truth DI (lead-in and 10 s), its file the one place.json names."""
    import numpy as np

    p = root / "truth" / tag / "di.npy"
    if file_sha(p) != place_of(tag, root)["files"]["truth/di"]:
        raise SystemExit(f"{tag}: the truth DI is not the build's")
    return np.load(p)


def moved(di, lag):
    """The audit's `true_di`: a DI with its lead-in moved by `lag` samples, its 10 s only."""
    import numpy as np

    return np.roll(np.asarray(di, np.float64), int(lag))[LEAD:LEAD + N]


def dry_section(path, start_s):
    """A dry recording's section as every DI is read (the 0.25-s lead-in, then the 10 s)."""
    import numpy as np

    from learn import pretrain_set as PS

    return np.asarray(PS.section_audio(path, start_s), np.float64)


def levelled(x, how):
    """One levelling step (`board_dyn.level_step`), as float32 (the stored truth DIs' form)."""
    import numpy as np

    from learn import board_dyn as D
    from learn import product_rebuild as PR

    if how == RULE:
        why = PR.average_refusal()
        if why:
            raise SystemExit(why)
    return np.asarray(D.level_step(how)(np.asarray(x, np.float64)), np.float32)


def backing_parts(s, place):
    """The song's backing assembled from the session as the build did, whole and per guitar. -> (the backing [n, 2],
    {guitar: its mono-mix part before the backing's gain})."""
    import numpy as np

    from learn import board_realamp as RA
    from learn import preset_ladder as L
    from learn import pretrain_set as PS
    from learn import sep_s0 as S0

    sd = pathlib.Path(s["session_dir"])
    tracks = [(name, *S0.load_track(sd / name, s["start_s"], PS.SR)) for name in s["backing_tracks"]]

    def build(keep):
        ts = [(n, x if keep(n) else np.zeros_like(x), ch) for n, x, ch in tracks]
        p = L.assemble(np.zeros(N), np.zeros(N), ts, set(), RA.LAYOUT, L.backing_rng(s["tag"], seed=RA.REALAMP_SEED), N)
        if p["pans"] != place["pans"]:
            raise SystemExit(f"{s['tag']}: the backing's pans are not the build's")
        return p["s"]
    whole = build(lambda n: True)
    names = sorted({guitar_of(n) for n in s["backing_tracks"]} - {None})
    return np.stack(whole, 1), {g: L.mid(build(lambda n, g=g: guitar_of(n) == g)) for g in names}


def seconds_of(tag, data=None):
    """An R1/R2 song's second guitars: [{"guitar", "amp" (its part of the mono mix, before mastering's gain), "di" (its
    dry section), "source"}], those that sound in the window; the count must be the declared one."""
    s, root = intake(data)[tag], realamp(data)
    place = place_of(tag, root)
    whole, parts = backing_parts(s, place)
    gb = 10 ** (place["gains_db"]["gb"] / 20)
    sd = pathlib.Path(s["session_dir"])
    files = sorted(os.listdir(sd))
    out = []
    for g, amp in parts.items():
        if lufs(amp) <= SILENT_LUFS:
            continue
        d = dry_of(g, files)
        if d is None:
            raise SystemExit(f"{tag}: {g} sounds in the window and has no dry recording")
        out.append({"guitar": g, "amp": amp * gb, "di": dry_section(sd / d, s["start_s"]), "path": sd / d})
    if len(out) != BC.SECONDS.get(tag, 0):
        raise SystemExit(f"{tag}: {len(out)} second guitars sound, the plan says {BC.SECONDS.get(tag, 0)}")
    return out, whole


def session_dir(tag, data=None):
    """The session folder of an R3 song: the intake's, or the made song's lender's (found by its name)."""
    if tag in BC.SONGS:
        return pathlib.Path(intake(data)[tag]["session_dir"])
    name = place_of(tag, record_root(tag, data))["lender"]["session"].rsplit("/", 1)[-1]
    hits = [p for p in sorted((BC.data_root(data) / "references").glob(f"*/*/{name}")) if p.is_dir()]
    if len(hits) != 1:
        raise SystemExit(f"{tag}: {len(hits)} session folders named as the lender's")
    return hits[0]


def added_second(tag, data=None):
    """The guitar the made song added (its record's track and window), as a one-item `seconds_of` list. Its amp track
    is at its own level: only the declared difference to the target (`RECORD_SECOND_DB`) is used."""
    from learn import sep_s0 as S0

    g = BC.read_json(made(data) / tag / BC.RECORD_STEM[BC.TWOG][tag] / "mix.json")["second_guitar"]
    sd = session_dir(tag, data)
    d = dry_of(guitar_of(g["track"]), sorted(os.listdir(sd)))
    if d is None:
        raise SystemExit(f"{tag}: the added guitar has no dry recording")
    amp = S0.load_track(sd / g["track"], g["start_s"], SR)[0][:N].mean(1)
    return [{"guitar": guitar_of(g["track"]), "amp": amp, "di": dry_section(sd / d, g["start_s"]), "path": sd / d}]


def rule_of(tag, data=None):
    """The one levelling step a second dry recording gets: the product's for the song's set (LEVELLING)."""
    from learn import product_rebuild as PR

    return PR.LEVELLING[place_of(tag, record_root(tag, data))["cls"]]


# --- timing -------------------------------------------------------------------------------------------------------------

def timing_path(data=None):
    return BC.inputs_dir(data) / "timing.json"


def timing_row(seconds):
    rows = []
    for g in seconds:
        r = read_delay(g["amp"], g["di"][LEAD:])
        ok, why, raw = verdict(r)
        rows.append({"guitar": g["guitar"], "source_sha256": file_sha(g["path"]), "reading": r, "accepted": ok,
                     "why": why, "raw": raw, "delay": None if raw is None else raw - LATENCY})
    return {"seconds": rows, "usable": all(r["accepted"] for r in rows),
            "why": "; ".join(f"{r['guitar']}: {r['why']}" for r in rows if not r["accepted"]) or None}


def do_timing(data=None, log=print):
    """Every second guitar's delay on each half (timing.json): the songs of R1 and R2, then R3's two added ones."""
    disk_guard()
    doc = {"schema": SCHEMA["timing"], "tolerance": BC.TIMING_TOL, "latency": LATENCY, "halves": halves(),
           "songs": {}, "record": {}}
    for kind, tags, get in (("songs", BC.SONGS, lambda t: seconds_of(t, data)[0]),
                            ("record", BC.ADDED, lambda t: added_second(t, data))):
        for t in tags:
            row = doc[kind][t] = timing_row(get(t))
            log(f"{kind[:6]} {t}: {'in time' if row['usable'] else 'LEFT OUT: ' + row['why']}; "
                + (", ".join(f"{r['guitar']} " + "/".join(str((r['reading'][h] or {}).get('raw')) for h in
                                                          ("A", "B", "all")) for r in row["seconds"]) or "one guitar"))
    put_json(timing_path(data), doc, data)
    return doc


# --- sums ---------------------------------------------------------------------------------------------------------------

def dry_sum(true, target_amp_lufs, seconds, how):
    """The target plus each second dry recording, moved and scaled. seconds: [{"di" (lead-in and 10 s), "delay",
    "amp_lufs"}]. -> (sum float32, [{"dry_lufs", "wanted_db", "scale_db", "scale"}], [the scaled seconds])."""
    import numpy as np

    out, rows, parts = np.asarray(true, np.float64).copy(), [], []
    base = lufs(true)
    for g in seconds:
        x = moved(levelled(g["di"], how), g["delay"])
        dl, want = lufs(x), g["amp_lufs"] - target_amp_lufs
        db = want - (dl - base)
        y = x * 10 ** (db / 20)
        out += y
        parts.append(y)
        rows.append({"dry_lufs": dl, "wanted_db": want, "scale_db": db, "scale": 10 ** (db / 20)})
    return out.astype(np.float32), rows, parts


def target_row(tag, root, lag, true):
    import numpy as np

    place = place_of(tag, root)
    r = read_delay(np.load(root / "truth" / tag / "guitar.npy")[:N], truth_di(tag, root)[LEAD:LEAD + N])
    return {"role": "target", "source_sha256": place["files"]["truth/di"],
            "delay_by_half": {h: None if r[h] is None else r[h]["raw"] - LATENCY for h in ("A", "B")},
            "delay": lag, "delay_from": "stored", "accepted": True, "scale_db": 0.0, "scale": 1.0,
            "dry_lufs": lufs(true), "amp_lufs_in_mix": place["target_lufs"]}


def make_song(tag, trow, data=None, record=False):
    """One song's true.npy, sum.npy and guitars.json. trow: its timing row (None: no second guitar asked for)."""
    root = record_root(tag, data) if record else realamp(data)
    place = place_of(tag, root)
    lag = int(place.get("lag", 0))
    true = moved(truth_di(tag, root), lag).astype("float32")
    rows, files = [target_row(tag, root, lag, true)], {}
    usable, why, total = True, None, true if trow is not None and not trow["seconds"] else None
    if trow is not None and trow["seconds"]:
        usable, why = trow["usable"], trow["why"]
        gs = added_second(tag, data) if record else seconds_of(tag, data)[0]
        how = rule_of(tag, data)
        amp = [place["target_lufs"] + RECORD_SECOND_DB if record else lufs(g["amp"]) for g in gs]
        scaled = [None] * len(gs)
        if usable:
            total, scaled, _ = dry_sum(true, place["target_lufs"], [
                {"di": g["di"], "delay": r["delay"], "amp_lufs": a} for g, r, a in zip(gs, trow["seconds"], amp)], how)
        for g, r, a, sc in zip(gs, trow["seconds"], amp, scaled):
            if file_sha(g["path"]) != r["source_sha256"] or g["guitar"] != r["guitar"]:
                raise SystemExit(f"{tag}: the dry recording is not the one timed")
            rows.append({"role": "second", "guitar": g["guitar"], "source_sha256": r["source_sha256"],
                         "delay_by_half": {h: None if r["reading"][h] is None else r["reading"][h]["raw"] - LATENCY
                                           for h in ("A", "B")},
                         "delay": r["delay"], "delay_from": "the waveform test, less the render latency",
                         "accepted": r["accepted"], "why": r["why"], "levelling": how, "amp_lufs_in_mix": a,
                         **(sc or {})})
    d = (BC.record_dir if record else BC.song_dir)(tag, data)
    put_npy(d / "true.npy", true, data)
    files["true_sha256"] = file_sha(d / "true.npy")
    files["sum_sha256"] = None
    if total is not None and usable:
        put_npy(d / "sum.npy", total, data)
        files["sum_sha256"] = file_sha(d / "sum.npy")
    doc = {"schema": SCHEMA["guitars"], "tag": tag, "usable": usable, "why": why, "guitars": rows, **files,
           "loudness": "LUFS of the mono mix for amp tracks, of the moved 10 s for dry guitars"}
    if record and tag in BC.ADDED:
        doc["not_added"] = "the made second take of the target (the doubling): a technical call"
    put_json(d / "guitars.json", doc, data)
    return doc


def do_sums(data=None, log=print):
    tm = BC.read_json(timing_path(data))
    if tm is None:
        raise SystemExit("no timing.json: run `timing` first")
    out = {}
    for t in BC.SONGS:
        disk_guard()
        out[t] = make_song(t, tm["songs"][t], data)
    for t in BC.RECORD_SONGS:
        disk_guard()
        if t in BC.RECORD_TWOG and t not in BC.ADDED:                      # the session's own second guitar: R2's sum
            d, r = BC.song_dir(t, data), BC.record_dir(t, data)
            for f in ("true.npy", "sum.npy"):
                if (d / f).exists():
                    _put(r / f, (d / f).read_bytes(), data)
            put_json(r / "guitars.json", {**out[t], "from": "the song's own R1/R2 files"}, data)
            out["record " + t] = out[t]
        else:
            out["record " + t] = make_song(t, tm["record"].get(t), data, record=True)
    for t, d in out.items():
        log(f"{t}: {'usable' if d['usable'] else 'NOT USABLE: ' + str(d['why'])}; " + ", ".join(
            f"{g['role']} delay {g['delay']} scale {g.get('scale_db', float('nan')):+.2f} dB" for g in d["guitars"]))
    return out


# --- folders ------------------------------------------------------------------------------------------------------------

def _copy(src, dst, data):
    return _put(dst, pathlib.Path(src).read_bytes(), data)


def finish_folder(d, stored, about, data):
    """folder.json: every file's sha256, what it was checked against, and `matched`. stored: {file: (what the file must
    equal, where that is kept, how it is read)}; every file of the layout must be named."""
    if set(stored) != set(BC.FOLDER_FILES):
        raise SystemExit(f"{d}: the folder's files are not the layout's")
    rows = {f: {"found": found, "stored": want, "from": src, "matched": bool(want is not None and found == want)}
            for f, (found, want, src) in stored.items()}
    doc = {"schema": SCHEMA["folder"], "files": {f: file_sha(d / f) for f in BC.FOLDER_FILES},
           "matched": all(r["matched"] for r in rows.values()), "stored": rows, **about}
    put_json(d / "folder.json", doc, data)
    if not doc["matched"]:
        raise SystemExit(f"{d}: not the stored search's folder: {[f for f, r in rows.items() if not r['matched']]}")
    return doc


def seeds():
    """The search's fixed seeds (the stored records keep none; `check` replays each stored search with these)."""
    from learn import full_controls as F
    from learn import full_controls_c1b as C

    return {"step1": F.SEED, "rooms": C.SEED, "mics_eq": C.SEED + 1}


def stem_lufs(d):
    from learn import product_rebuild as PR

    return round(lufs(PR.stem_of(d)), 2)


def realamp_folder(tag, data=None):
    """The folder of an R1/R2 song's stored search: its run's own files under the product's names. rebuild.json and
    carrier.json are written here from the run's records (the run kept one record for all songs)."""
    import numpy as np

    from learn import product_rebuild as PR
    from learn import scratch_search as SS

    r, d = realamp(data), BC.folder(tag, data)
    plan = BC.read_json(r / "work" / "plan.json")
    p, plan_sha = plan["songs"][tag], file_sha(r / "work" / "plan.json")
    rb = BC.read_json(r / "work" / "rebuild.json")
    row, car = rb["songs"][tag], BC.read_json(r / "work" / "carriers.json")["songs"][tag]
    m, run = r / "screen" / tag / "model", r / "work" / "runs" / tag
    for src, name in ((m / "window.npz", "window.npz"), (m / "window.json", "window.json"),
                      (m / "preset.json", "preset.json"), (r / "work" / "di" / f"{tag}.npy", "rebuilt.npy"),
                      (r / "work" / "carriers" / f"{tag}.npy", "carrier.npy"), (run / "start.json", "start.json"),
                      (run / "search.json", "search.json")):
        _copy(src, d / name, data)
    made_here = "written here from the run's record"
    put_json(d / "rebuild.json", {"schema": PR.SCHEMA_REBUILD, "fold": row["fold"], "net_sha256": row["net_sha256"],
                                  "average_sha256": rb["average_sha256"], "stem_sha256": row["stem_sha256"],
                                  "recipe": rb["recipe"], "fallback": None, "di_sha256": row["di_sha256"],
                                  "from": made_here}, data)
    put_json(d / "carrier.json", {"schema": PR.SCHEMA_CARRIER, "rebuild_sha256": file_sha(d / "rebuild.json"),
                                  "levelling": RULE, "fallback": None, "check": car["check"],
                                  "carrier_sha256": car["carrier_sha256"], "from": made_here}, data)
    rec, st = BC.read_json(d / "search.json"), BC.read_json(d / "start.json")
    sealed = BC.read_json(BC.data_root(data) / "board-tame" / "trim" / "plan.json")["sets"]["brda-1"]["songs"][tag]
    stem_sha = SS.npy_sha(PR.stem_of(d))
    car_sha = SS.npy_sha(np.load(d / "carrier.npy"))
    stored = {
        "window.npz": ((file_sha(d / "window.npz"), stem_sha), (p["files"]["window.npz"], p["stem_sha256"]),
                       "the search plan (the file and its stem)"),
        "window.json": (stem_lufs(d), round(BC.read_json(d / "window.json")["lufs"]["stem"], 2),
                        "no hash was kept: the stem's loudness it records"),
        "preset.json": (file_sha(d / "preset.json"), sealed["files"]["model_preset"], "the trim plan"),
        "rebuilt.npy": (file_sha(d / "rebuilt.npy"), p["di_sha256"], "the search plan"),
        "rebuild.json": ((row["di_sha256"], row["stem_sha256"]), (p["di_sha256"], p["stem_sha256"]),
                         "the search plan (the record's own hashes)"),
        "carrier.npy": (car_sha, p["carrier"]["sha256"], "the search plan"),
        "carrier.json": (car["carrier_sha256"], rec["carrier_sha256"], "the stored search"),
        "start.json": ((st["plan_sha256"], st["input_sha256"]), (plan_sha, p["carrier"]["sha256"]),
                       "no hash was kept: the plan and the guitar it names"),
        "search.json": (file_sha(d / "search.json"), sealed["files"]["search.json"], "the trim plan")}
    return finish_folder(d, stored, {"tag": tag, "stored_search": "the board's (searched 2026-12-06)",
                                     "budgets": plan["budgets"], "seeds": seeds(),
                                     "start_value": st["value"], "part": tag}, data)


def record_source(arm, tag, data=None):
    """The made song's stored search folder an R3 arm starts from: for ONEG-T the stored ONEG search's (the stem without
    the second guitar and the record search's start), for TWOG the record search's own."""
    return made(data) / tag / (BC.ONEG if arm == BC.ONEG_T else BC.RECORD_STEM[arm][tag]) / "work"


def record_folder(arm, tag, data=None):
    import numpy as np

    from learn import board as B
    from learn import product_rebuild as PR
    from learn import scratch_search as SS

    src, d = record_source(arm, tag, data), BC.record_folder(arm, tag, data)
    for f in BC.FOLDER_FILES:
        _copy(src / f, d / f, data)
    route = BC.read_json(src / "route.json")
    if route["route"] != "rebuild":
        raise SystemExit(f"{tag} {arm}: the stored search fell back")
    h, rb, cj = route["hashes"], BC.read_json(d / "rebuild.json"), BC.read_json(d / "carrier.json")
    rec, st = BC.read_json(d / "search.json"), BC.read_json(d / "start.json")
    stem = made(data) / tag / BC.RECORD_STEM[arm][tag] / "work"             # the declared stem
    start = made(data) / tag / BC.RECORD_SEARCH[tag] / "work"               # the record search's start preset
    stored = {
        "window.npz": ((SS.npy_sha(PR.stem_of(d)), file_sha(d / "window.npz")), (h["stem"], file_sha(stem /
                       "window.npz")), "the stored route, and the declared stem's file"),
        "window.json": (stem_lufs(d), round(BC.read_json(d / "window.json")["lufs"]["stem"], 2),
                        "no hash was kept: the stem's loudness it records"),
        "preset.json": ((PR.preset_sha(PR.model_doc(BC.read_json(d / "preset.json"))), file_sha(d / "preset.json")),
                        (h["start"], file_sha(start / "preset.json")),
                        "the stored route, and the record search's file"),
        "rebuilt.npy": (file_sha(d / "rebuilt.npy"), h["di"], "the stored route"),
        "rebuild.json": ((file_sha(d / "rebuild.json"), rb["stem_sha256"]), (cj["rebuild_sha256"], h["stem"]),
                         "carrier.json and the stored route"),
        "carrier.npy": (SS.npy_sha(np.load(d / "carrier.npy")), h["carrier"], "the stored route"),
        "carrier.json": (cj["carrier_sha256"], h["carrier"], "the stored route"),
        "start.json": (st["input_sha256"], h["carrier"], "no hash was kept: the guitar it names"),
        "search.json": ((rec["carrier_sha256"], PR.preset_sha(B.preset_doc(rec["answer"]["select"],
                                                                         rec["answer"]["settings"]))),
                        (h["carrier"], h["answer"]), "no hash was kept: the route's guitar and answer")}
    return finish_folder(d, stored, {"tag": tag, "arm": arm, "stored_search": src.parent.name, "seeds": seeds(),
                                     "start_value": st["value"], "part": st["tag"]}, data)


def do_folders(data=None, log=print):
    out = {}
    for t in BC.SONGS:
        disk_guard()
        out[t] = realamp_folder(t, data)
    for arm, tags in ((BC.ONEG_T, BC.RECORD_ONEG_T), (BC.TWOG, BC.RECORD_TWOG)):
        for t in tags:
            disk_guard()
            out[f"{t} {arm}"] = record_folder(arm, t, data)
    log(f"{len(out)} folders, all matched: {all(d['matched'] for d in out.values())}")
    return out


# --- check --------------------------------------------------------------------------------------------------------------

def envelope(x, hop=4800, floor_db=50.0):
    """(numpy.) 100-ms frame levels, dB, floored under the loudest."""
    import numpy as np

    x = np.asarray(x, np.float64)
    k = len(x) // hop
    d = 10 * np.log10(np.mean(x[:k * hop].reshape(k, hop) ** 2, 1) + 1e-20)
    return np.maximum(d, d.max() - floor_db)


def fit_levels(y, parts):
    """(numpy.) The least-squares gain of each part in a signal, band-limited as the waveform test: dB, a part's own
    level being 0; the first part's gain is taken out of the others. -> [dB of parts 1.. against part 0]."""
    import numpy as np

    g = np.linalg.lstsq(np.stack([band_limit(np.asarray(p, np.float64)) for p in parts], 1),
                        band_limit(np.asarray(y, np.float64)), rcond=None)[0]
    return [20 * math.log10(max(x / g[0], 1e-6)) for x in g[1:]]


def follows(dry, amp):
    """(numpy.) The envelope correlation of a dry guitar and an amp track, and of the same with the amp moved by the
    control shift. -> (own, control)."""
    import numpy as np

    c = lambda a, b: float(np.corrcoef(envelope(a), envelope(b))[0, 1])     # noqa: E731
    return c(dry, amp), c(dry, np.roll(np.asarray(amp, np.float64), int(CONTROL_SHIFT_S * SR)))


def _answer(rows, ok):
    """An answer: its numbers by song and whether all hold."""
    return {"ok": all(ok(v) for v in rows.values()) and bool(rows), "numbers": rows}


def second_checks(gs, doc, sums, true):
    """The numbers that each second guitar's dry recording is the right one, in the right place, at the right level.
    -> ({guitar: numbers}, the residual dB of the sum less the target against the scaled seconds)."""
    import numpy as np

    out = {}
    scaled = np.asarray(sums, np.float64) - np.asarray(true, np.float64)
    rebuilt = np.zeros(N)
    for g, r in zip(gs, [x for x in doc["guitars"] if x["role"] == "second"]):
        y = moved(levelled(g["di"], r["levelling"]), r["delay"]) * r["scale"]
        rebuilt += y
        amp = band_limit(np.asarray(g["amp"], np.float64))
        own, ctl = follows(moved(g["di"], r["delay"] + LATENCY), g["amp"])
        others = [gcc_window(amp, band_limit(x))[1] for x in g["other_dis"] if np.any(x)]
        out[g["guitar"]] = {
            "envelope": own, "envelope_moved_5s": ctl,
            "envelope_after_level": follows(np.roll(y, LATENCY), g["amp"])[0],
            "peak_own": gcc_window(amp, band_limit(g["di"][LEAD:]))[1], "peak_best_other": max(others, default=0.0),
            "delay_left": gcc_window(amp, band_limit(np.roll(y, LATENCY)))[0],
            "level_error_db": (lufs(y) - lufs(true)) - r["wanted_db"],
            "raw_peak": float(np.abs(g["di"]).max()), "clipped_share": float(np.mean(np.abs(g["di"]) > 0.999))}
    return out, residual_db(rebuilt, scaled)


def with_other_dis(gs, start_s):
    """The session's other dry guitar recordings at the same window, for the wrong-recording check."""
    for g in gs:
        sd, own = g["path"].parent, g["path"].name
        names = sorted(os.listdir(sd))
        dis = {dry_of(k, names) for k in {guitar_of(n) for n in names} - {None}} - {None, own}
        g["other_dis"] = [dry_section(sd / n, start_s)[LEAD:] for n in sorted(dis)]
    return gs


def level_facts(x):
    """Finite, the activity of both halves, and the peak after the loudness step U2 takes."""
    import numpy as np

    from learn import board_dyn as D
    from learn import ear_vreal as E

    x = np.asarray(x, np.float64)
    return {"samples": len(x), "finite": bool(np.isfinite(x).all()), "activity": E.activity(x),
            "lufs": lufs(x), "peak_after_level": float(np.abs(D.level_step(LUFS_ONLY)(x)).max())}


def do_check(data=None, log=print, replays=True):
    """Every known answer, and check.json: `ok` only when all hold and every file is there."""
    import numpy as np

    from learn import board as B

    a, root, songs = {}, realamp(data), intake(data)
    docs = {t: BC.read_json(BC.guitars_path(t, data)) for t in BC.SONGS}
    rdocs = {t: BC.read_json(BC.guitars_path(t, data, record=True)) for t in BC.RECORD_SONGS}
    usable = [t for t in BC.SONGS if docs[t]["usable"]]
    load = lambda p: np.load(p)                                                                     # noqa: E731
    one, own, raw, back, sec, tgt, sib, lev, mix, inn = {}, {}, {}, {}, {}, {}, {}, {}, {}, {}
    sha_of = {file_sha(pathlib.Path(s["session_dir"]) / s["files"]["di"]): t for t, s in songs.items()
              if t in BC.SONGS}
    for t in BC.SONGS:
        s, place = songs[t], place_of(t, root)
        true, di = load(BC.true_path(t, data)), truth_di(t, root)
        lag = int(place["lag"])
        w = N - abs(lag)                                                    # a moved DI wraps its last |lag| samples
        own[t] = residual_db(true[:w], di.astype(np.float64)[LEAD - lag:LEAD - lag + N][:w])
        sd = pathlib.Path(s["session_dir"])
        section = dry_section(sd / s["files"]["di"], s["start_s"])
        raw[t] = residual_db(levelled(section, RULE), di)
        gs, whole = seconds_of(t, data)
        back[t] = float(np.abs(whole.astype(np.float32) - load(root / "songs" / t / "backing.npy")).max())
        amp = load(root / "truth" / t / "guitar.npy").astype(np.float64)
        r = read_delay(amp, section[LEAD:])
        tgt[t] = {"stored": lag, **{h: r[h]["raw"] - LATENCY for h in r}}
        if docs[t]["usable"]:
            total = load(BC.sum_path(t, data))
            lev[t] = {"true": level_facts(true), "sum": level_facts(total)}
            if t in BC.ONE_GUITAR:
                one[t] = residual_db(total, true)
            else:
                sec[t], mix[t] = second_checks(with_other_dis(gs, s["start_s"]), docs[t], total, true)
                rest = whole.mean(1) * 10 ** (place["gains_db"]["gb"] / 20) - sum(g["amp"] for g in gs)
                at = amp * 10 ** ((place["target_lufs"] - lufs(amp)) / 20)
                fit = fit_levels(load(root / "songs" / t / "ref.npy"), [at] + [g["amp"] for g in gs] + [rest])
                inn[t] = {g["guitar"]: v for g, v in zip(gs, fit)}
        for g, row in zip(gs, [x for x in docs[t]["guitars"] if x["role"] == "second"]):
            other = sha_of.get(row["source_sha256"])
            if other:
                sib[f"{t} {g['guitar']}"] = {"target_of": other, "delay": row["delay"],
                                             "stored": int(place_of(other, root)["lag"])}
    a["the dry sum is the true guitar on the one-guitar songs (residual dB)"] = _answer(one, lambda v: v < RESIDUAL_DB)
    a["the true guitar is the stored DI moved by its stored delay (residual dB)"] = _answer(
        own, lambda v: v < RESIDUAL_DB)
    a["the stored DI is the session's dry recording levelled once (residual dB)"] = _answer(
        raw, lambda v: v < RESIDUAL_DB)
    a["the backing rebuilt from the session is the stored one (max difference)"] = _answer(back, lambda v: v == 0.0)
    a["the target's own delay by the waveform test (samples)"] = _answer(
        tgt, lambda v: max(abs(v[h] - v["stored"]) for h in ("A", "B", "all")) <= BC.TIMING_TOL)
    a["a second guitar that is another song's target has that song's stored delay (samples)"] = _answer(
        sib, lambda v: abs(v["delay"] - v["stored"]) <= BC.TIMING_TOL)
    rsec, rtrue = {}, {}
    for t in BC.RECORD_SONGS:
        true = load(BC.true_path(t, data, record=True))
        audit = made(data) / t / "TDI" / "work" / "rebuilt.npy"
        rtrue[t] = residual_db(true, load(audit)) if audit.exists() else None
        if t in BC.ADDED and rdocs[t]["usable"]:
            total = load(BC.sum_path(t, data, record=True))
            lev["record " + t] = {"true": level_facts(true), "sum": level_facts(total)}
            at = BC.read_json(made(data) / t / BC.RECORD_STEM[BC.TWOG][t] / "mix.json")["second_guitar"]["start_s"]
            rsec[t], mix["record " + t] = second_checks(with_other_dis(added_second(t, data), at), rdocs[t], total,
                                                        true)
    a["R3's true guitar is the audit's (residual dB)"] = _answer(rtrue, lambda v: v is not None and v < RESIDUAL_DB)
    both = {**sec, **{"record " + t: v for t, v in rsec.items()}}
    a["the sum holds the target and the scaled second guitars, nothing else (residual dB)"] = _answer(
        mix, lambda v: v < RESIDUAL_DB)
    a["each second guitar sits in the stored song file at the level used (dB)"] = _answer(
        inn, lambda v: all(abs(x) <= SONG_LEVEL_TOL_DB for x in v.values()))
    a["each second dry recording follows its own amp track"] = _answer(both, lambda v: all(
        g["envelope"] > max(0.0, g["envelope_moved_5s"]) and g["peak_own"] > g["peak_best_other"]
        and abs(g["delay_left"]) <= BC.TIMING_TOL and abs(g["level_error_db"]) <= SCALE_TOL_DB for g in v.values()))
    a["every guitar is finite, whole and played on both halves"] = _answer(lev, lambda v: all(
        x["finite"] and x["samples"] == N and min(x["activity"].values()) >= B.ACTIVE for x in v.values()))
    dirs = {t: BC.folder(t, data) for t in BC.SONGS}
    dirs.update({f"{t} {arm}": BC.record_folder(arm, t, data) for arm, ts in (
        (BC.ONEG_T, BC.RECORD_ONEG_T), (BC.TWOG, BC.RECORD_TWOG)) for t in ts})
    fold = {}
    for k, d in dirs.items():
        fj = BC.read_json(BC.folder_json(d)) or {}
        fold[k] = bool(fj.get("matched") and {f: file_sha(d / f) for f in BC.FOLDER_FILES} == fj["files"])
    a["every folder is its stored search's"] = _answer(fold, bool)
    a["the product's own loader takes every folder"] = _answer({k: loads(d) for k, d in dirs.items()}, bool)
    if replays:
        a["every stored search replays with these seeds and gives its stored answer"] = _answer(
            {k: replayed(d) for k, d in dirs.items()}, bool)
    base = BC.inputs_dir(data)
    files = {str(p.relative_to(base)): file_sha(p) for p in sorted(base.rglob("*"))
             if p.is_file() and p != BC.check_path(data) and p.suffix != ".tmp"}
    remain = {"with a second guitar": sum(t in BC.SECOND_DRY for t in usable), "all": len(usable),
              "left out": {t: docs[t]["why"] for t in BC.SONGS if t not in usable},
              "record left out": {t: d["why"] for t, d in rdocs.items() if not d["usable"]}}
    doc = {"schema": SCHEMA["check"], "ok": all(v["ok"] for v in a.values()), "songs": remain, "answers": a,
           "files": files}
    put_json(BC.check_path(data), doc, data, replace=True)
    for k, v in a.items():
        log(f"{'ok  ' if v['ok'] else 'FAIL'} {k}")
    log(f"CHECK {'ok' if doc['ok'] else 'FAILED'}: {remain['with a second guitar']} of {len(BC.SECOND_DRY)} songs with "
        f"a second guitar, {remain['all']} of {len(BC.SONGS)} in all; {len(files)} files")
    return doc


def loads(d):
    """The product's own loader on the folder (every hash it checks), and the stored search's start preset."""
    from learn import board_search_run as BSR
    from learn import product_rebuild as PR

    part, _, _, doc, _, why = PR.search_inputs(d)
    rec = BC.read_json(pathlib.Path(d) / "search.json")
    _, start, _ = BSR.choose_start(doc["settings"], part["amp"])
    return (why is None and rec["select"] == part["select"]
            and {"/".join(k): v for k, v in (start or {}).items()} == rec["start_settings"])


_LISTS = {}


def replayed(d):
    """`board_tame.replay` on the folder's stored search (zero renders): the seeds, the trials and the answer."""
    from learn import board_tame as T
    from learn import full_controls_c1b as C

    if not _LISTS:
        _LISTS["lists"] = C.mic_lists()
    try:
        return T.replay(BC.read_json(pathlib.Path(d) / "search.json"), _LISTS["lists"])["answer_matches"] is not False
    except T.ReplayMismatch:
        return False


# --- the command line ---------------------------------------------------------------------------------------------------

def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.clear_inputs", description=__doc__.split("\n\n")[0])
    ap.add_argument("--data-dir", default=None)
    ap.add_argument("cmd", choices=("timing", "sums", "folders", "check"))
    a = ap.parse_args(argv)
    out = {"timing": do_timing, "sums": do_sums, "folders": do_folders, "check": do_check}[a.cmd](a.data_dir)
    return 0 if a.cmd != "check" or out["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
