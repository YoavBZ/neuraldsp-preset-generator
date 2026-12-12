"""The board on Morgan Amps Suite X: every sealed entry's presets re-rendered on X against their sealed scores (ledger
`board` `phase_board_x_parity`). Sealed records stay `render_path` "original"; this is the evidence that they carry
over to X, the plugin the user keeps (2026-12-05).

The historical run phase requires both editions. It refuses before reading songs or rendering
because new Morgan renders support only X. Existing records still support these commands:

    $MAIN -m learn.board_x_parity seal --data-dir D                 # zero renders: <board>/x-parity.json, once
    $MAIN -m learn.board_x_parity recipe --data-dir D               # no render: part C's recipe for X, once

The original run compared every sealed preset on X with the stored score. It also rendered the
brd-model preset on the original Morgan for a direct comparison. That comparison cannot use X
for both sides.

Stored rows live in <board>/x-parity/rows-<k>.json. `seal` merges them with the side
measurements kept in <board>/x-parity/ (time effects, the change warmup, the preset folders) into x-parity.json.
No title or path goes to git. No numpy at import.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import statistics
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)

ENTRIES = ("brd-model", "brd-ceil", "brd-rebuild", "brd-rebuild-2", "brd-now")
DIRECT = "brd-model"                # also rendered on the original, for the direct comparison
SR = 48000
THIRD_OCTAVES_HZ = tuple(25 * 2 ** (i / 3) for i in range(30))     # 25 Hz .. 12.7 kHz
BAND_FLOOR_DB = 60.0                # bands within this of the loudest are compared
SIDE_FILES = ("time-effects.json", "warmup.json", "folders.json")
SCHEMA = "board-x-parity-1"


def out_dir(root=None):
    return B._r(root) / "x-parity"


def parity_path(root=None):
    return B._r(root) / "x-parity.json"


def jobs(root=None):
    """(Zero renders.) [(entry, tag)] for every sealed entry's scored song that has a stored truth, in a fixed order."""
    out = []
    for e in ENTRIES:
        score = json.loads((B.entry_dir(e, root) / "score.json").read_text())["songs"]
        out += [(e, t) for t in sorted(score) if B.truth_dir(t, root).exists()]
    return out


def shard_of(items, k, n):
    """(Pure.) Every n-th item from the k-th, so entries spread across shards."""
    return items[k::n]


def file_sha(path):
    return hashlib.sha256(pathlib.Path(path).read_bytes()).hexdigest()


def db(x):
    return 20 * math.log10(max(float(x), 1e-12))


def compare(ref, y):
    """Level, difference and third-octave bands of `y` against `ref` (mono 48 kHz)."""
    import numpy as np
    from scipy import signal

    from analysis import io

    def rms(a):
        return float(np.sqrt(np.mean(np.square(a))))

    def lufs(a):
        return float(io.loudness_lufs(io.from_samples(np.asarray(a, np.float64).reshape(-1, 1), SR)))

    def bands(a):
        f, p = signal.welch(a, SR, nperseg=8192)
        return np.array([10 * math.log10(max(float(p[(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))].sum()), 1e-20))
                         for c in THIRD_OCTAVES_HZ])

    n = min(len(ref), len(y))
    ref, y = np.asarray(ref[:n], np.float64), np.asarray(y[:n], np.float64)
    c = signal.correlate(y, ref, mode="full", method="fft")[n - 1 - 2000:n + 2000]
    bo, bx = bands(ref), bands(y)
    keep = bo > bo.max() - BAND_FLOOR_DB
    d = (bx - bo)[keep]
    return {"lag_samples": int(np.argmax(c) - 2000), "bit_exact": bool(np.array_equal(ref, y)),
            "d_lufs": lufs(y) - lufs(ref), "d_rms_db": db(rms(y)) - db(rms(ref)),
            "rel_diff_db": db(rms(y - ref) / max(rms(ref), 1e-12)),
            "third_octave_mean_abs_db": float(np.mean(np.abs(d))), "third_octave_max_abs_db": float(np.max(np.abs(d)))}


def render(doc, di, edition_name):
    """`board.render_preset` on one edition: the board's render, its renderer made here without the recipe check
    (this run is what the X recipe cites)."""
    from learn import cc_build as CB
    from learn import direct_stems as DS
    from learn import knob_ceiling as K

    def make():
        DS.wait_render_slot()
        return K.Renderer(edition_name)

    saved = CB.new_renderer
    CB.new_renderer = make
    try:
        return B.render_preset(di, doc)
    finally:
        CB.new_renderer = saved


def require_original():
    """The historical comparison needs a genuine original render, even on an X-only Mac."""
    from learn import morgan_edition as ME

    if ME.ORIGINAL not in ME.EDITIONS:
        raise SystemExit("The parity run requires the retired original Morgan edition. "
                         "Use the sealed x-parity.json for the historical comparison.")


def song_row(entry, tag, root=None, truth_done=frozenset()):
    """One entry's preset on one song: X against the sealed score (and the original, for DIRECT); the song's true
    preset on X once per shard. -> the row."""
    if entry == DIRECT:
        require_original()
    score = json.loads((B.entry_dir(entry, root) / "score.json").read_text())["songs"][tag]
    path = B.preset_path(entry, tag, root)
    if file_sha(path) != json.loads((B.entry_dir(entry, root) / "entry.json").read_text())["presets"][tag]:
        raise SystemExit(f"{entry} {tag}: the preset file is not the one entry.json hashed")
    doc = B.load_preset(path)
    if hashlib.sha256(B.preset_bytes(doc)).hexdigest() != score["preset_sha256"]:
        raise SystemExit(f"{entry} {tag}: the preset is not the one score.json scored")
    parts = B.song_parts(tag, root)
    di, truth = parts["di"], parts["truth"]
    yx, pre = render(doc, di, "x")
    row = {"entry": entry, "tag": tag, "preset_sha256": score["preset_sha256"], "preroll_s": pre,
           "time_effects": B.time_effects_on(doc["settings"]),
           "j0_sealed": score["j0_by_half"], "j0_x": B.judge_truth(truth, yx, di),
           "ln_vs_cen_sealed": score["ln_vs_cen"],
           "ln_vs_cen_x": {h: math.log(B.judge_truth(truth, yx, di)[h] / score["cen_j0"][h]) for h in ("A", "B")}}
    if entry == DIRECT:
        yo, _ = render(doc, di, "original")
        row["j0_original"] = B.judge_truth(truth, yo, di)
        row["x_vs_original"] = compare(yo, yx)
        row["j0_x_vs_original"] = B.judge_truth(yo, yx, di)
    if tag not in truth_done:
        tp = parts["truth_preset"]
        yt, _ = render(B.preset_doc(tp["select"], tp["settings"]), di, "x")
        row["truth_x_vs_stored"] = compare(truth, yt)
        row["j0_truth_x_vs_stored"] = B.judge_truth(truth, yt, di)
    return row


def cmd_run(args):
    # All shards belong to one comparison. Refuse before accessing a single song.
    require_original()
    k, n = (int(x) for x in args.shard.split("/"))
    root = args.data_dir
    todo = shard_of(jobs(root), k, n)
    d = out_dir(root)
    d.mkdir(parents=True, exist_ok=True)
    rows_path = d / f"rows-{k}.json"
    rows = json.loads(rows_path.read_text())["rows"] if rows_path.exists() else []
    done = {(r["entry"], r["tag"]) for r in rows}
    truth_done = {r["tag"] for r in rows if "truth_x_vs_stored" in r}
    t0 = time.time()
    for e, t in todo:
        if (e, t) in done:
            continue
        r = song_row(e, t, root, frozenset(truth_done))
        truth_done.add(t)
        rows.append(r)
        rows_path.write_text(json.dumps({"schema": SCHEMA, "shard": args.shard, "rows": rows}, indent=1))
        print(e, t, f"J0 X {r['j0_x']['B']:.4f} sealed {r['j0_sealed']['B']:.4f}", f"{time.time() - t0:.0f}s",
              flush=True)
    print(f"SHARD DONE {args.shard}", flush=True)


def _stats(xs):
    xs = list(xs)
    return {"n": len(xs), "mean": statistics.mean(xs), "median": statistics.median(xs), "min": min(xs),
            "max": max(xs)} if xs else {"n": 0}


def summary(rows):
    """(Pure.) Per entry: the J0 shift on X against the sealed score per half, and the entry's mean ln against Cen,
    sealed and on X; brd-model's direct comparison; the true presets on X against the stored truths."""
    out = {}
    for e in ENTRIES:
        rs = [r for r in rows if r["entry"] == e]
        if not rs:
            continue
        s = {"songs": len(rs), "time_effects_on": sum(bool(r["time_effects"]) for r in rs)}
        for h in ("A", "B"):
            s[f"j0_shift_{h}"] = _stats(r["j0_x"][h] - r["j0_sealed"][h] for r in rs)
            s[f"mean_ln_vs_cen_{h}"] = {"sealed": statistics.mean(r["ln_vs_cen_sealed"][h] for r in rs),
                                        "x": statistics.mean(r["ln_vs_cen_x"][h] for r in rs)}
        if e == DIRECT:
            s["original_reproduces_sealed"] = sum(all(abs(r["j0_original"][h] - r["j0_sealed"][h]) < 1e-12
                                                      for h in ("A", "B")) for r in rs)
            c = [r["x_vs_original"] for r in rs]
            s["x_vs_original"] = {"lag_nonzero": sum(x["lag_samples"] != 0 for x in c),
                                  "d_lufs": _stats(x["d_lufs"] for x in c),
                                  "rel_diff_db": _stats(x["rel_diff_db"] for x in c),
                                  "third_octave_mean_abs_db": _stats(x["third_octave_mean_abs_db"] for x in c),
                                  "third_octave_max_abs_db": _stats(x["third_octave_max_abs_db"] for x in c),
                                  "j0_B": _stats(r["j0_x_vs_original"]["B"] for r in rs)}
        out[e] = s
    t = [r for r in rows if "truth_x_vs_stored" in r]
    out["truths"] = {"songs": len(t), "rel_diff_db": _stats(r["truth_x_vs_stored"]["rel_diff_db"] for r in t),
                     "d_lufs": _stats(r["truth_x_vs_stored"]["d_lufs"] for r in t),
                     "j0_B": _stats(r["j0_truth_x_vs_stored"]["B"] for r in t)}
    return out


def cmd_seal(args):
    root = args.data_dir
    p = parity_path(root)
    if p.exists():
        raise SystemExit(f"{p.name} exists: it is written once")
    d = out_dir(root)
    rows = []
    for f in sorted(d.glob("rows-*.json")):
        rows += json.loads(f.read_text())["rows"]
    want = set(jobs(root))
    got = {(r["entry"], r["tag"]) for r in rows}
    if got != want or len(rows) != len(want):
        raise SystemExit(f"rows cover {len(got)} of {len(want)} jobs (or repeat one): run every shard first")
    side = {}
    for name in SIDE_FILES:
        f = d / name
        if not f.exists():
            raise SystemExit(f"x-parity/{name} is missing")
        side[name] = {"sha256": file_sha(f), "body": json.loads(f.read_text())}
    doc = {"schema": SCHEMA, "time": time.strftime("%Y-%m-%d %H:%M:%S"),
           "commit": B.git("rev-parse", "HEAD").stdout.strip(), "summary": summary(rows), "rows": rows, "side": side}
    p.write_text(json.dumps(doc, indent=1, default=float) + "\n")
    print(p, file_sha(p))
    print(json.dumps(doc["summary"], indent=1, default=float))


def x_recipe(original, plugin_version, original_sha, parity_sha, warmup_s):
    """(Pure.) Part C's recipe re-sealed for X: the original's, on X's plugin version, with where it came from. The
    latency (52 samples) carries over: X reports 1.0833 ms at 48 kHz, and every X render in the parity sat at lag 0
    against the original's."""
    rec = dict(original)
    rec.update({"plugin_version": plugin_version, "edition": "x", "change_warmup_s": warmup_s,
                "carried_from": {"recipe_sha256": original_sha, "plugin_version": original["plugin_version"]},
                "parity": {"x_parity_sha256": parity_sha, "phase": "phase_board_x_parity"}})
    return rec


def cmd_recipe(args):
    """(No render; one plugin start.) Part C's recipe for X, beside the original's, once: <data>/learn/pretrain-set/
    recipe-x.json. The ledger's phase_board_x_recipe then seals its sha256 (direct_stems.check_recipe reads it)."""
    from learn import direct_stems as DS
    from learn import knob_ceiling as K
    from learn import morgan_edition as ME
    from learn import pretrain_set as PS

    out = DS.recipe_path("x")
    if out.exists():
        raise SystemExit(f"{out.name} exists: it is written once")
    p = parity_path(args.data_dir)
    if not p.exists():
        raise SystemExit("x-parity.json is missing: the recipe cites it")
    rr = K.Renderer("x")
    try:
        pv = rr.r.metadata().plugin_version
    finally:
        rr.close()
    if pv != ME.X_PLUGIN_VERSION:
        raise SystemExit(f"Morgan Amps Suite X reports {pv}, not {ME.X_PLUGIN_VERSION}")
    orig = DS.recipe_path("original")
    rec = x_recipe(PS._load(orig), pv, PS.file_sha256(orig), file_sha(p), ME.X_CHANGE_WARMUP_S)
    PS._save(out, rec)
    print(out, PS.file_sha256(out))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_x_parity", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run", help="Historical only. Requires the retired original Morgan edition.")
    r.add_argument("--shard", default="0/1")
    s = sub.add_parser("seal")
    c = sub.add_parser("recipe")
    for x in (r, s, c):
        x.add_argument("--data-dir", type=lambda v: pathlib.Path(v).expanduser() / "board", default=None)
    args = ap.parse_args(argv)
    {"run": cmd_run, "seal": cmd_seal, "recipe": cmd_recipe}[args.cmd](args)


if __name__ == "__main__":
    main()
