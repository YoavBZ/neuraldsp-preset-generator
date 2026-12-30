"""brd-rebuild-2's board run (unit U3 of the rebuild-retrain plan, `~/ndsp-presets/handover/2026-12-02/plans/
rebuild-retrain-plan.md` sections 3.6, P7-P9; ledger `board` `phase_board_retrain_preview`, `_plan`, `_stop`,
`phase_board_entry_brd-rebuild-2`; the names and rules in `learn/board_retrain.py`). brd-rebuild's search, unchanged,
through a dry guitar rebuilt from each song's own X-LANCE stem by the retrained net that never saw its player, on all 35
built songs with true DIs in one run over two roots: the board's 15 live built songs (board root) and brd-search's 20
screen songs (screen root).

    $MAIN -m learn.board_retrain_run assign --data-dir ~/ndsp-presets                       # zero renders, once
    OMP_NUM_THREADS=2 $TORCH_PY -m learn.board_retrain_run preview --smoke --data-dir ~/ndsp-presets   # R3, unsealed
    OMP_NUM_THREADS=2 $TORCH_PY -m learn.board_retrain_run preview --data-dir ~/ndsp-presets   # then seal _preview
    OMP_NUM_THREADS=2 $TORCH_PY -m learn.board_retrain_run rebuild-di --data-dir ~/ndsp-presets
    $MAIN -m learn.board_retrain_run carriers --data-dir ~/ndsp-presets                     # zero renders
    $MAIN -m learn.board_retrain_run plan --data-dir ~/ndsp-presets                         # then seal _plan
    $MAIN -u -m learn.board_retrain_run search --shard 0/1 --first 2 --data-dir ~/ndsp-presets
    $MAIN -u -m learn.board_retrain_run search --shard k/3 --data-dir ~/ndsp-presets        # k = 0, 1, 2; --rerun
    $MAIN -m learn.board_retrain_run answers --data-dir ~/ndsp-presets                      # then seal the entry
    $MAIN -u -m learn.board_retrain_run render --shard k/3 --data-dir ~/ndsp-presets        # 2 renders a song
    $MAIN -m learn.board_retrain_run score --data-dir ~/ndsp-presets
    OMP_NUM_THREADS=2 $TORCH_PY -m learn.board_retrain_run reproduce --data-dir ~/ndsp-presets  # the check, read only

Every file is written once. assign.json and preview.json sit beside nets.json under the pairs root
(`board_retrain.pairs_root`, its LAYOUT); the run-wide records (rebuild.json, carriers.json, plan.json, answers.json,
stop.json) under the board root's retrain/ (`work_root`); each song's own files (di/, carriers/, runs/) under its own
root's retrain/ (`board_retrain.run_root`); the entry under each root's entries/brd-rebuild-2 (scope built: the board's
live built songs; the screen's 20 songs).
- **assign** (main venv, zero renders): the only step that reads a song's player (D0's leak table, its sha256 pinned
  as brd-rebuild pinned it) and it says so. Each song's net by `net_for_player` (GOAT player 1: stemfit-no1, the net
  trained on group two; every other player: stemfit-no24; `board_retrain.net_for`), both nets named in the sealed
  nets.json (`phase_board_retrain_nets`), neither kept at step 0 (R4); the counts must be ASSIGN_RULE's (19 / 16).
  -> assign.json (no player in it).
- **preview** (the demucs venv, CPU, OMP_NUM_THREADS=2, zero renders): every song's stem through its net (each net's
  sha256 checked against nets.json at every load), levelled (`direc_check.to_lufs`; no re-EQ), then D0's broken-output
  list (`broken_checks`) and the board's carrier rule (`board_build.carrier_checks`). A song failing either falls back
  (O4: brd-model's preset, off the page, counted); CARRIER_STOP or more failing writes stop.json (BRDT-stopped).
  -> preview.json; its sha256 goes into `phase_board_retrain_preview` before the plan.
- **preview --smoke [--limit 2]** (R3, review C's fix 1): the smoke root's nets.json, unsealed, no assignment; the first
  songs through both smoke nets by the same recipe and checks; writes only <smoke root>/smoke-preview.json.
- **rebuild-di** (the demucs venv): refuses unless the preview is sealed; every rebuild again, each must have the
  preview's sha256 (any difference writes stop.json and nothing else); then di/<tag>.npy and rebuild.json.
- **carriers** (main venv, zero renders): `carrier_checks(silence + rebuild, silence + stem)` on the stored DIs; each
  must match the preview (pass or fail, placement in whole ms, activity within 0.01): any difference writes stop.json
  and nothing else; else carriers/<tag>.npy (float32) for the songs the preview passed, and carriers.json.
- **plan** (zero renders, once): refuses unless origin/board holds `phase_board_retrain` equal to the code's
  declaration, the nets and the preview are sealed and the code frozen. Per song its root, net, start (brd-model's
  sealed preset on that root, by sha256), the stem's, rebuild's and carrier's sha256. Sealed as `_plan`.
- **search** (renders): brd-rebuild's search unchanged (`board_search_run.stage` with the J0 judge on half A, lag 0,
  START_TOL, 200 / 16 / 48, the start reference through `board_rebuild_run.start_reference`); the first two run alone
  (`--first 2`) and a first-two lag estimate beyond +-96 samples stops the rest; a technical refusal reruns once.
- **answers** (zero renders, once): each root's entry; a song falls back for a failed preview or a start that changes
  what sounds (brd-model's preset, named in entry.json's fallbacks); a technical refusal left after its one rerun writes
  stop.json (P8). The hashes print for `phase_board_entry_brd-rebuild-2` ({"board": ..., "screen": ...}).
- **render**, **score**: after the entry's seal on both roots, its presets through each song's true DI (2 renders a
  song, `board.render_song`) and score.json per root.
- **reproduce** (the demucs venv, read only): the check the plan's U3 names. This run's rebuild path, given October's
  nets (C′ folds 0 and 2 with brd-rebuild's re-EQ, OCTOBER), must rebuild brd-rebuild's stored DIs on both roots
  bit-exact.

Up to the entry, the run reads the nets, nets.json, the song's X-LANCE window, brd-model's sealed entries and run
folders, the screen's sealed draw (its song list and class), and D0's leak table in `assign` only: never truth/, a board
carrier, the board's draw.json or a board score (tests/test_board_retrain_run.py runs the path with those readers
patched to raise). No numpy or torch at import.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_rebuild as RB  # noqa: E402
from learn import board_rebuild2 as R2  # noqa: E402
from learn import board_rebuild2_run as P2  # noqa: E402
from learn import board_rebuild_run as R  # noqa: E402
from learn import board_retrain as BT  # noqa: E402
from learn import board_search_run as BSR  # noqa: E402
from learn import carrier_placement as CP  # noqa: E402

REBUILD2 = BT.REBUILD2
RECIPE = BT.RECIPE
COMPARE_FIELDS = BSR.COMPARE_FIELDS
TECHNICAL = R.TECHNICAL
FIRST = 2
ROOTS = tuple(BT.ROOTS)                    # ("board", "screen")
SCHEMAS = {"assign": BT.SCHEMAS["assign"], "preview": BT.SCHEMAS["preview"], "rebuild": BT.SCHEMAS["rebuild"],
           "carriers": BT.SCHEMAS["carriers"], "plan": BT.SCHEMAS["run_plan"], "run": BT.SCHEMAS["run"],
           "answers": "board-retrain-answers-1", "reproduce": "board-retrain-reproduce-1"}
ABOUT = ("brd-rebuild-2: brd-rebuild's search (C2's staging, the J0 judge on half A, lag 0, 200 / 16 / 48) through a dry "
         "guitar rebuilt from the song's own X-LANCE stem by the retrained net that never trained on its player (recipe "
         "stemfit-xlance: stemfit-no1 or stemfit-no24, levelled, no re-EQ), checked as every board carrier, against that "
         "stem, from brd-model's sealed preset on brd-model's amp; dry; built songs only. A song that falls back keeps "
         "brd-model's preset (fallbacks)")

# --- the net a song takes (plan 3.2, O1) ------------------------------------------------------------------------------------
PLAYER_FIELD = "player"                    # D0's leak table (pinned by sha256: board_rebuild.D0_HASHES["leak.json"])
ASSIGN_COUNTS = dict(BT.ASSIGN_RULE["expected"])   # 19 / 16

# --- the preview's checks (P7: D0's broken-output list, then the carrier rule) -------------------------------------------------
SR = 48000
SAMPLES = 480000
LUFS_TARGET, LUFS_TOL = -22.9, 0.1
TIMING_BELOW_HZ = 2000
TIMING_SAMPLES = (-120, -40)               # the rebuild 40 to 120 samples early below 2 kHz (D0: -51 to -73; review A: truths to 86)
ONSET_FRAMES = 0                           # onsets within 10 ms: the 10-ms onset envelopes' best lag is 0 frames
COPY_R = 0.9                               # |r| of the rebuild with its own stem at lag 0 at or over this: a copy
CARRIER_STOP = BT.CARRIER_STOP              # songs failing the preview: stop (BRDT-stopped)
BROKEN_RULE = {
    "finite": "every sample finite", "length": f"{SAMPLES} samples, the stem's (the rate kept at {SR} Hz)",
    "level": f"integrated loudness {LUFS_TARGET} LUFS within {LUFS_TOL}", "silent": "not silent (some sample non-zero)",
    "copy": f"not a copy of its stem: |r| at lag 0 under {COPY_R}",
    "onsets": "onsets within 10 ms: the 10-ms spectral-flux envelopes' best lag (D0's onset_lag) is 0 frames",
    "timing": f"GCC-PHAT below {TIMING_BELOW_HZ} Hz (rank_margin.gcc_lag): the rebuild {-TIMING_SAMPLES[1]} to "
              f"{-TIMING_SAMPLES[0]} samples early against the stem",
    "calibration": "October's 35 stored brd-rebuild DIs all pass (2026-12-02: -22.9 LUFS; -73 to -52 samples; onset lag "
                   "0; |r| at most 0.36)",
    "timing_band": "widened from 40-80 to 40-120 samples early (review A's note for review C, 2026-12-02): GCC-PHAT "
                   "measured the board truths' delay at 46-86 samples, so 80 would fail a truth at 86",
}
STOP_PREVIEW, STOP_DIFFERS, STOP_LAG, STOP_REFUSALS = BT.STOP_REASONS[3:7]   # the board stage's coded stops
FALLBACK_REASONS = ("the rebuild or its carrier failed the preview", RB.FALLBACK_REASONS[1], RB.FALLBACK_REASONS[2])
REFUSED_KEYS = {"start_changes_what_sounds": FALLBACK_REASONS[1], "start": FALLBACK_REASONS[2]}

# --- the reproduction (U3's check): October's nets through this run's rebuild path ---------------------------------------------
RE_EQ_F2 = "fold2-zero"                    # brd-rebuild's fold-2 re-EQ: direc_check.eq_to(x, average - average)
OCTOBER = {f: {"name": f"cprime-f{f}", "path": RB.NET_PATH.format(f=f), "sha256": RB.NETS[f],
               "re_eq": RE_EQ_F2 if f == 2 else None} for f in RB.NETS}
TORCH_THREADS = RB.TORCH["threads"]


# --- paths --------------------------------------------------------------------------------------------------------------------

def data_root(data=None):
    return pathlib.Path(data).expanduser() if data else B.DATA


def work_root(data=None):
    """The run-wide records (rebuild.json, carriers.json, plan.json, answers.json, stop.json): the board root's
    retrain/ (`board_retrain.run_root`)."""
    return BT.run_root(B.board_root(data))


def _w(name):
    return lambda data=None: work_root(data) / name


def _p(name):
    return lambda data=None: BT.pairs_root(data) / name


assign_path, preview_path, nets_json = _p("assign.json"), _p("preview.json"), _p("nets.json")   # the pairs root's LAYOUT
rebuild_json, carriers_json = _w("rebuild.json"), _w("carriers.json")
plan_path, answers_path, stop_path = _w("plan.json"), _w("answers.json"), _w("stop.json")


def di_path(t, root):
    """A song's own files live under its root's retrain/ (the board root or the screen root): its rebuilt DI."""
    return BT.run_root(root) / "di" / f"{t}.npy"


def carrier_path(t, root):
    return BT.run_root(root) / "carriers" / f"{t}.npy"


def start_path(t, root):
    return BT.run_root(root) / "runs" / t / "start.json"


def search_path(t, root):
    return BT.run_root(root) / "runs" / t / "search.json"


def rerun_path(t, root):
    return BT.run_root(root) / "runs" / t / "search-rerun.json"


save_once, read_json = BSR.save_once, BSR.read_json


def npy_sha(x):
    from learn import scratch_search as SS

    return SS.npy_sha(x)


# --- the context ---------------------------------------------------------------------------------------------------------------

class Ctx(BSR.Ctx):
    """brd-search's run context (the ledger, the renderer, the mic lists, the code and machine checks) with the screen
    root and this run's injectables: `recipe(net, stem)` (net: {"name", "path", "sha256", "re_eq"}; default: torch in
    the demucs venv), `carrier_checks` (default `board_build.carrier_checks`), `broken_checks` (default this module's)."""

    def __init__(self, *a, recipe=None, carrier_checks=None, broken_checks=None, **k):
        super().__init__(*a, **k)
        self.sroot = R2.screen_root(self.data)
        self._recipe = recipe
        self._carrier_checks = carrier_checks
        self._broken_checks = broken_checks

    def recipe(self, net, stem):
        if self._recipe is None:
            self._recipe = torch_recipe(self.data)
        return self._recipe(net, stem)

    def carrier_checks(self, x, gin):
        if self._carrier_checks is not None:
            return self._carrier_checks(x, gin)
        from learn import board_build as BB

        return BB.carrier_checks(x, gin, placement=CP.ENVELOPE)           # brdt-1's reading, as sealed

    def broken_checks(self, x, stem):
        return (self._broken_checks or broken_checks)(x, stem)


def _ctx(args):
    return Ctx(data=args.data_dir, log=lambda m: print(m, flush=True))


# --- the recipe (the demucs venv) ----------------------------------------------------------------------------------------------

def net_file(net, data=None):
    """A net's file, refused unless its sha256 is the one its record names (checked at every load)."""
    p = pathlib.Path(net["path"])
    p = p if p.is_absolute() else data_root(data) / p
    if not p.exists() or B.file_sha(p) != net["sha256"]:
        raise SystemExit(f"{net['name']}: the net file is missing or not the sealed one ({str(net['sha256'])[:12]})")
    return p


def torch_recipe(data):
    """The recipe in the demucs venv (CPU, 2 threads; OMP_NUM_THREADS must be 2): `direc.rebuild` of the stem as float32
    by the named net (its sha256 checked at load), then brd-rebuild's fold-2 re-EQ only where the record names it
    (October's fold 2: the reproduction), then `direc_check.to_lufs`. -> recipe(net, stem) -> float64 rebuild."""
    if os.environ.get("OMP_NUM_THREADS") != str(TORCH_THREADS):
        raise SystemExit(f"the rebuild runs with OMP_NUM_THREADS={TORCH_THREADS} (got "
                         f"{os.environ.get('OMP_NUM_THREADS')!r})")
    import numpy as np
    import torch

    from learn import direc as D
    from learn.direc_check import eq_to, to_lufs

    torch.set_num_threads(TORCH_THREADS)
    nets = {}

    def recipe(net, stem):
        p = net_file(net, data)                            # every load checks the file's sha256
        if net["sha256"] not in nets:
            nets[net["sha256"]] = D.load_model(p).eval()
        x = D.rebuild(nets[net["sha256"]], np.asarray(stem, np.float32), device=torch.device("cpu")).astype(np.float64)
        if net.get("re_eq") == RE_EQ_F2:
            avg = R.average_checked(data)
            return to_lufs(eq_to(x, avg - avg))
        if net.get("re_eq") is not None:
            raise SystemExit(f"{net['name']}: re-EQ {net['re_eq']!r} is not this run's")
        return to_lufs(x)
    recipe.versions = {"torch": torch.__version__, "numpy": np.__version__, "threads": torch.get_num_threads(),
                       "omp_num_threads": os.environ.get("OMP_NUM_THREADS"), "device": "cpu",
                       "python": sys.executable}
    return recipe


# --- D0's broken-output list (P7) ------------------------------------------------------------------------------------------------

def onset_env(x, hop=480, n=1024):
    """D0's spectral-flux onset strength, 10-ms hop (numpy)."""
    import numpy as np

    k = 1 + (len(x) - n) // hop
    idx = np.arange(n)[None, :] + hop * np.arange(k)[:, None]
    s = np.abs(np.fft.rfft(x[idx] * np.hanning(n), axis=1))
    lg = np.log1p(100 * s / (s.max() + 1e-12))
    f = np.maximum(np.diff(lg, axis=0), 0).sum(1)
    return np.concatenate([[0.0], f])


def onset_lag(a, b, maxlag=50):
    """D0's onset lag: 10-ms frames a lags b, by normalised cross-correlation of the onset envelopes; and the peak."""
    import numpy as np

    ea, eb = onset_env(a), onset_env(b)
    ea = (ea - ea.mean()) / (ea.std() + 1e-12)
    eb = (eb - eb.mean()) / (eb.std() + 1e-12)
    n = min(len(ea), len(eb))
    ea, eb = ea[:n], eb[:n]
    best, arg = -9.0, 0
    for lag in range(-maxlag, maxlag + 1):
        c = float(np.dot(ea[lag:], eb[:n - lag]) / (n - lag)) if lag >= 0 else \
            float(np.dot(ea[:n + lag], eb[-lag:]) / (n + lag))
        if c > best:
            best, arg = c, lag
    return arg, best


def broken_checks(x, stem):
    """(numpy.) D0's broken-output list on one rebuild against its stem (BROKEN_RULE). -> {the measures, "why": [the
    checks it fails]}."""
    import numpy as np
    import pyloudnorm

    from learn import rank_margin as RM

    x, stem = np.asarray(x, np.float64), np.asarray(stem, np.float64)
    rec = {"finite": bool(np.isfinite(x).all()), "samples": int(len(x)), "length_kept": len(x) == len(stem) == SAMPLES,
           "silent": not bool(np.any(x)), "lufs": None, "r_stem": None, "timing_samples": None, "onset_frames": None}
    why = [k for k, bad in (("finite", not rec["finite"]), ("length", not rec["length_kept"]),
                            ("silent", rec["silent"])) if bad]
    if not why:
        lu = float(pyloudnorm.Meter(SR).integrated_loudness(x))
        rec["lufs"] = lu if np.isfinite(lu) else None
        r = np.corrcoef(x, stem)[0, 1]
        rec["r_stem"] = float(r) if np.isfinite(r) else None
        rec["timing_samples"] = int(RM.gcc_lag(x, stem, below_hz=TIMING_BELOW_HZ))
        ol, peak = onset_lag(x, stem)
        rec["onset_frames"], rec["onset_peak"] = int(ol), round(float(peak), 4)
        if rec["lufs"] is None or abs(rec["lufs"] - LUFS_TARGET) > LUFS_TOL:
            why.append("level")
        if rec["r_stem"] is None or abs(rec["r_stem"]) >= COPY_R:
            why.append("copy")
        if rec["onset_frames"] != ONSET_FRAMES:
            why.append("onsets")
        if not TIMING_SAMPLES[0] <= rec["timing_samples"] <= TIMING_SAMPLES[1]:
            why.append("timing")
    rec["why"] = why
    return rec


CHECK_KEYS = ("why", "finite", "samples", "activity", "placement_ms")


def carrier_problems(t, got, want, tol=RB.ACTIVITY_TOL):
    """(Pure.) How a song's carrier check differs from the preview's record of it, or []: the same pass or fail, the same
    placement in whole ms, activity within `tol` on both halves."""
    import math

    out = []
    if (got.get("why") is None) != (want.get("why") is None):
        out.append(f"{t}: {'passes' if got.get('why') is None else 'fails'}; the preview "
                   f"{'passes' if want.get('why') is None else 'fails'}")
    p, q = got.get("placement_ms"), want.get("placement_ms")
    ok = lambda v: isinstance(v, (int, float)) and math.isfinite(v)   # noqa: E731
    if (ok(p) or ok(q)) and not (ok(p) and ok(q) and round(p) == round(q)):
        out.append(f"{t}: placed {p} ms; the preview {q} ms (whole ms)")
    for h in ("A", "B"):
        a, b = (got.get("activity") or {}).get(h), (want.get("activity") or {}).get(h)
        if (a is None) != (b is None) or (a is not None and abs(a - b) > tol + 1e-9):
            out.append(f"{t}: half {h} activity {a}; the preview {b} (within {tol})")
    return out


# --- the stop -----------------------------------------------------------------------------------------------------------------

def require_no_stop(data=None):
    s = read_json(stop_path(data))
    if s is not None:
        raise SystemExit(f"{s.get('code')} at {s.get('step')}: {s.get('reason')}; seal it under {BT.KEY_STOP} (sha256 "
                         f"{B.file_sha(stop_path(data))}). {s.get('next')}")


def write_stop(ctx, reason, numbers, step, rec=None):
    """<board root>/retrain/stop.json (`board_retrain.stop_record`, or the record given), written once; then the step
    refuses (SystemExit) with the record's sha256 for phase_board_retrain_stop."""
    rec = {**(rec or BT.stop_record(reason, numbers, step)), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    if rec["reason"] == STOP_LAG:
        rec["lag_note"] = RB.STOP_RULE["lag_note"]
    reason = rec["reason"]
    save_once(stop_path(ctx.data), rec)
    raise SystemExit(f"{BT.STOP_CODE}: {reason} ({step}); for the ledger's {BT.KEY_STOP}: "
                     f"{json.dumps({'code': BT.STOP_CODE, 'reason': reason, 'sha256': B.file_sha(stop_path(ctx.data))})}")


# --- the songs, their roots and sources ---------------------------------------------------------------------------------------

def songs(ctx):
    """The run's songs in run order: the board's live built songs (open, then spares, each in tag order; board root),
    then the screen's 20 songs (tag order; screen root). -> [{"tag", "root", "status", "cls"}]."""
    order, status = R.live(ctx)
    board = ctx.load_board()
    cls = {s["tag"]: s["class"] for s in board["songs"]}
    out = [{"tag": t, "root": "board", "status": status[t], "cls": cls[t]} for t in order]
    draw = P2.screen_draw(ctx)
    out += [{"tag": t, "root": "screen", "status": "screen", "cls": s["cls"]} for t, s in draw.items()]
    tags = [s["tag"] for s in out]
    if len(set(tags)) != len(tags):
        raise SystemExit("a tag is on both roots: stop and audit")
    return out


def root_of(ctx, which):
    return ctx.root if which == "board" else ctx.sroot


def rt(ctx, s):
    """A song's (or a plan row's) own root path."""
    return root_of(ctx, s["root"])


def stem_of(ctx, s):
    """The song's X-LANCE stem (brd-model's window, key 'stem') and the window file's sha256."""
    import numpy as np

    p = R.window_path(s["tag"], ctx.root) if s["root"] == "board" else P2.window_path(s["tag"], ctx.sroot)
    return np.asarray(np.load(p)["stem"], np.float64), B.file_sha(p)


# --- the nets (sealed) ---------------------------------------------------------------------------------------------------------

def nets_of(doc):
    """(Pure.) nets.json's nets -> {name: {"name", "path", "sha256", "kept_step"}} (re-EQ none: this run's recipe)."""
    nets = (doc or {}).get("nets")
    if not isinstance(nets, dict):
        raise SystemExit("nets.json holds no nets")
    out = {}
    for name, r in nets.items():
        path = r.get("path") or r.get("file")
        sha = r.get("sha256")
        if not (isinstance(path, str) and isinstance(sha, str) and B.SHA.match(sha)):
            raise SystemExit(f"nets.json: {name} has no path or sha256")
        out[name] = {"name": name, "path": path, "sha256": sha, "re_eq": None,
                     "kept_step": r.get("kept_step", r.get("best_step"))}
    return out


def kept_step_ok(k):
    """(Pure.) A kept step is a positive integer (review C's note: a missing field must not pass)."""
    return isinstance(k, int) and not isinstance(k, bool) and k > 0


def nets_checked(ctx):
    """nets.json, refused unless its sha256 is `phase_board_retrain_nets`' on origin/board, both nets named and neither
    kept step 0 (R4: that is BRDT-stopped). -> (nets, sha256)."""
    p = nets_json(ctx.data)
    if not p.exists():
        raise SystemExit(f"{p}: no nets.json (the trainer's `nets` first)")
    sha = B.file_sha(p)
    why = B.seal_refusal(ctx.ledger(), BT.KEY_NETS, sha)
    if why:
        raise SystemExit(f"nets.json: {why}")
    nets = nets_of(json.loads(p.read_text()))
    miss = sorted(set(ASSIGN_COUNTS) - set(nets))
    if miss:
        raise SystemExit(f"nets.json names no {miss}")
    zero = sorted(n for n in ASSIGN_COUNTS if nets[n]["kept_step"] == 0)
    if zero:
        raise SystemExit(f"{zero} kept step 0: BRDT-stopped (R4), recorded in {BT.KEY_STOP}; no board run follows")
    bad = sorted(n for n in ASSIGN_COUNTS if not kept_step_ok(nets[n]["kept_step"]))
    if bad:
        raise SystemExit(f"nets.json: {bad} hold no kept step (a positive integer): to the orchestrator")
    return nets, sha


def net_for_player(player):
    """(Pure.) O1 (`board_retrain.net_for`): a GOAT player 1 song takes stemfit-no1; every other song stemfit-no24. A
    song with no player refuses."""
    if not (isinstance(player, str) and player.strip()):
        raise SystemExit(f"no player ({player!r})")
    return BT.net_for(player)


# --- assign ----------------------------------------------------------------------------------------------------------------------

def do_assign(ctx):
    """assign.json (zero renders), once: each song's net from its player. -> (doc, sha256)."""
    require_no_stop(ctx.data)
    ctx.code_check()
    out = assign_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the assignment is written once")
    nets, nsha = nets_checked(ctx)
    order = songs(ctx)
    ctx.log("assign reads each song's player from D0's pinned leak table: the only step of this run that reads it")
    leak = {r["tag"]: r for r in R.d0_checked(ctx, "leak.json")}
    rows = {}
    for s in order:
        row = leak.get(s["tag"])
        if row is None or row.get("which") != s["root"]:
            raise SystemExit(f"{s['tag']}: not in D0's leak table under {s['root']}")
        net = net_for_player(row.get(PLAYER_FIELD))
        if net not in nets:
            raise SystemExit(f"{s['tag']}: {net} is not in the sealed nets.json")
        rows[s["tag"]] = {"root": s["root"], "status": s["status"], "cls": s["cls"], "net": net,
                          "net_sha256": nets[net]["sha256"]}
    counts = {n: sum(r["net"] == n for r in rows.values()) for n in sorted(ASSIGN_COUNTS)}
    if counts != ASSIGN_COUNTS:
        raise SystemExit(f"the nets' counts {counts} are not the declared {ASSIGN_COUNTS}: to the orchestrator")
    doc = {"schema": SCHEMAS["assign"], "rule": BT.ASSIGN_RULE, "nets_sha256": nsha,
           "leak_sha256": RB.D0_HASHES["leak.json"], "order": [s["tag"] for s in order], "songs": rows,
           "counts": counts, "player_read": "here only (D0's leak table, pinned)",
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


def assign_checked(ctx, nsha=None):
    """assign.json and its sha256, refused unless it names every song of the run, in order, and the nets.json given."""
    doc = read_json(assign_path(ctx.data))
    if doc is None:
        raise SystemExit(f"{assign_path(ctx.data)}: no assignment (`assign` first)")
    order = [s["tag"] for s in songs(ctx)]
    if doc.get("order") != order or sorted(doc.get("songs") or {}) != sorted(order):
        raise SystemExit("assign.json does not name this run's songs in order")
    if nsha is not None and doc.get("nets_sha256") != nsha:
        raise SystemExit("assign.json was made from another nets.json")
    return doc, B.file_sha(assign_path(ctx.data))


def song_net(nets, arow):
    """The sealed net a song takes (its assign.json row): refused unless nets.json holds it with that sha256."""
    n = nets.get(arow["net"])
    if n is None or n["sha256"] != arow["net_sha256"]:
        raise SystemExit(f"{arow['net']} is not in the sealed nets.json with the assigned sha256")
    return n


# --- preview (the demucs venv) --------------------------------------------------------------------------------------------------

def silence_plus(x):
    return R.silence_plus(x)


def preview_row(ctx, s, net, x, stem, wsha):
    """(numpy.) One song's preview row from its rebuild: the broken-output checks, then the carrier rule."""
    broken = ctx.broken_checks(x, stem)
    car, chk = ctx.carrier_checks(silence_plus(x), silence_plus(stem))
    carrier = {k: chk.get(k) for k in CHECK_KEYS}
    fails = bool(broken["why"]) or carrier["why"] is not None
    return {"root": s["root"], "status": s["status"], "cls": s["cls"], "net": net["name"], "net_sha256": net["sha256"],
            "window_sha256": wsha, "stem_sha256": npy_sha(stem), "di_sha256": npy_sha(x), "broken": broken,
            "carrier": carrier, "fails": fails,
            "why": (["broken: " + ", ".join(broken["why"])] if broken["why"] else [])
            + ([f"carrier: {carrier['why']}"] if carrier["why"] is not None else [])}


def do_preview(ctx):
    """preview.json (CPU forward passes, zero renders), once. -> (doc, sha256)."""
    import numpy as np

    require_no_stop(ctx.data)
    ctx.code_check()
    out = preview_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the preview is written once")
    nets, nsha = nets_checked(ctx)
    a, asha = assign_checked(ctx, nsha)
    order = songs(ctx)
    for s in order:                                          # every refusal before the first forward pass
        net_file(song_net(nets, a["songs"][s["tag"]]), ctx.data)
    rows = {}
    for s in order:
        ctx.disk_guard()
        net = song_net(nets, a["songs"][s["tag"]])
        stem, wsha = stem_of(ctx, s)
        t0 = time.time()
        x = np.asarray(ctx.recipe(net, stem), np.float64)
        rows[s["tag"]] = {**preview_row(ctx, s, net, x, stem, wsha), "seconds": round(time.time() - t0, 3)}
        ctx.log(f"{s['tag']} {s['root']} {net['name']}: {'FAILS ' + str(rows[s['tag']]['why']) if rows[s['tag']]['fails'] else 'passes'}")
    failing = sorted(t for t, r in rows.items() if r["fails"])
    doc = {"schema": SCHEMAS["preview"], "commit": ctx.commit(), "assign_sha256": asha, "nets_sha256": nsha,
           "broken_rule": BROKEN_RULE, "carrier_rule": RB.CARRIER_RULE["check"], "stop_at": CARRIER_STOP,
           "versions": getattr(ctx._recipe, "versions", None), "order": [s["tag"] for s in order], "songs": rows,
           "fallbacks": failing, "counts": {"songs": len(rows), "failing": len(failing),
                                             "by_net": {n: sum(r["net"] == n for r in rows.values()) for n in nets}},
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    stop = BT.carrier_stop({t: rows[t]["why"] for t in failing}, len(rows))
    if stop:
        write_stop(ctx, None, None, "preview", rec=stop)
    save_once(out, doc)
    return doc, B.file_sha(out)


SMOKE_LIMIT = 2


def smoke_preview_path(data=None):
    return BT.pairs_root(data, smoke=True) / "smoke-preview.json"


def do_preview_smoke(ctx, limit=SMOKE_LIMIT):
    """R3's smoke preview (review C's binding fix 1; zero renders): the smoke root's nets.json (no `_nets` seal, no
    assign.json, no 19 / 16 count; a kept step 0 is flagged, not refused), the first `limit` songs of `songs()` through
    BOTH smoke nets (so no player is read), by the same recipe and preview row as `preview`. Writes only
    <smoke root>/smoke-preview.json: never under the board or screen root, never preview.json or stop.json.
    -> (doc, sha256)."""
    import numpy as np

    p = BT.pairs_root(ctx.data, smoke=True) / "nets.json"
    if not p.exists():
        raise SystemExit(f"{p}: no smoke nets.json (the trainer's `nets --smoke` first)")
    nets = nets_of(json.loads(p.read_text()))
    miss = sorted(set(ASSIGN_COUNTS) - set(nets))
    if miss:
        raise SystemExit(f"the smoke nets.json names no {miss}")
    order = songs(ctx)[:limit]
    for n in sorted(nets):
        net_file(nets[n], ctx.data)                             # every refusal before the first forward pass
    rows = {}
    for s in order:
        stem, wsha = stem_of(ctx, s)
        for n in sorted(nets):
            t0 = time.time()
            x = np.asarray(ctx.recipe(nets[n], stem), np.float64)
            r = {**preview_row(ctx, s, nets[n], x, stem, wsha), "seconds": round(time.time() - t0, 3)}
            rows[f"{s['tag']}|{n}"] = r
            ctx.log(f"SMOKE {s['tag']} {s['root']} {n}: {'FAILS ' + str(r['why']) if r['fails'] else 'passes'}")
    doc = {"schema": SCHEMAS["preview"] + "-smoke", "smoke": True, "nets_sha256": B.file_sha(p), "limit": limit,
           "flags": {n: "kept step 0 (smoke: flagged; a real run is BRDT-stopped)" for n in sorted(nets)
                     if nets[n]["kept_step"] == 0},
           "broken_rule": BROKEN_RULE, "versions": getattr(ctx._recipe, "versions", None), "songs": rows,
           "failing": sorted(k for k, r in rows.items() if r["fails"]), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    out = smoke_preview_path(ctx.data)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(doc, indent=1, default=str) + "\n")
    tmp.replace(out)
    return doc, B.file_sha(out)


def require_preview_seal(ctx):
    """preview.json, refused unless `phase_board_retrain_preview` on origin/board names its sha256. -> (doc, sha)."""
    p = preview_path(ctx.data)
    if not p.exists():
        raise SystemExit(f"{p}: no preview (`preview` first)")
    sha = B.file_sha(p)
    why = B.seal_refusal(ctx.ledger(), BT.KEY_PREVIEW, sha)
    if why:
        raise SystemExit(why)
    return json.loads(p.read_text()), sha


# --- rebuild-di (the demucs venv) -----------------------------------------------------------------------------------------------

def do_rebuild_di(ctx):
    """Every song's rebuilt DI again (CPU, zero renders): each must be the sealed preview's, bit-exact (a difference
    writes stop.json and nothing else); then di/<tag>.npy and rebuild.json. -> (doc, sha256)."""
    import numpy as np

    require_no_stop(ctx.data)
    ctx.code_check()
    out = rebuild_json(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the rebuilds are written once")
    pv, psha = require_preview_seal(ctx)
    nets, nsha = nets_checked(ctx)
    a, asha = assign_checked(ctx, nsha)
    if pv.get("assign_sha256") != asha or pv.get("nets_sha256") != nsha:
        raise SystemExit("the preview was made from another assignment or nets.json")
    order = songs(ctx)
    if any(di_path(s["tag"], rt(ctx, s)).exists() for s in order):
        raise SystemExit("a rebuilt DI exists already: they are written once")
    for s in order:
        net_file(song_net(nets, a["songs"][s["tag"]]), ctx.data)
    xs, rows, diff = {}, {}, {}
    for s in order:
        ctx.disk_guard()
        t = s["tag"]
        net = song_net(nets, a["songs"][t])
        stem, wsha = stem_of(ctx, s)
        t0 = time.time()
        x = np.asarray(ctx.recipe(net, stem), np.float64)
        want = pv["songs"][t]
        got = {"window_sha256": wsha, "stem_sha256": npy_sha(stem), "di_sha256": npy_sha(x), "net": net["name"],
               "net_sha256": net["sha256"]}
        bad = [k for k, v in got.items() if want.get(k) != v]
        if bad:
            diff[t] = bad
        xs[t] = x
        rows[t] = {**got, "samples": int(len(x)), "seconds": round(time.time() - t0, 3), "root": s["root"]}
    if diff:
        write_stop(ctx, STOP_DIFFERS, {"rebuild-di differs": diff}, "rebuild-di")
    roots = {s["tag"]: rt(ctx, s) for s in order}
    for t, x in xs.items():
        p = di_path(t, roots[t])
        p.parent.mkdir(parents=True, exist_ok=True)
        np.save(p, x)
        rows[t]["di_file_sha256"] = B.file_sha(p)
    doc = {"schema": SCHEMAS["rebuild"], "commit": ctx.commit(), "preview_sha256": psha, "assign_sha256": asha,
           "nets_sha256": nsha, "versions": getattr(ctx._recipe, "versions", None), "songs": rows,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


# --- carriers (main venv) --------------------------------------------------------------------------------------------------------

def do_carriers(ctx, offsets=True):
    """The carriers (zero renders), once: each stored rebuild checked by the board's carrier rule and against the
    sealed preview (a difference writes stop.json and nothing else); a carrier kept for each song the preview passed.
    -> (doc, sha256)."""
    import numpy as np

    require_no_stop(ctx.data)
    ctx.code_check()
    out = carriers_json(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the carriers are written once")
    pv, psha = require_preview_seal(ctx)
    rb = read_json(rebuild_json(ctx.data))
    order = songs(ctx)
    if rb is None or rb.get("preview_sha256") != psha or sorted(rb["songs"]) != sorted(s["tag"] for s in order):
        raise SystemExit("rebuild.json is missing, or not made from this preview and these songs (`rebuild-di` first)")
    cars, rows, diff = {}, {}, []
    for s in order:
        t = s["tag"]
        r = rb["songs"][t]
        if B.file_sha(di_path(t, rt(ctx, s))) != r["di_file_sha256"]:
            raise SystemExit(f"{t}: the rebuilt DI is not the one rebuild.json names")
        stem, wsha = stem_of(ctx, s)
        if wsha != r["window_sha256"]:
            raise SystemExit(f"{t}: the window is not the one rebuilt")
        car, chk = ctx.carrier_checks(silence_plus(np.load(di_path(t, rt(ctx, s)))), silence_plus(stem))
        check = {k: chk.get(k) for k in CHECK_KEYS}
        diff += carrier_problems(t, check, pv["songs"][t]["carrier"])
        keep = car is not None and not pv["songs"][t]["fails"]
        cars[t] = car if keep else None
        rows[t] = {"root": s["root"], "status": s["status"], "cls": s["cls"], "net": r["net"], "check": check,
                   "broken": pv["songs"][t]["broken"]["why"], "fallback": None if keep else FALLBACK_REASONS[0],
                   "carrier_sha256": npy_sha(car) if keep else None,
                   "carrier_offset_db": R.balance_offset_db(car) if (offsets and keep) else None}
    if diff:
        write_stop(ctx, STOP_DIFFERS, {"carriers differ": diff}, "carriers")
    roots = {s["tag"]: rt(ctx, s) for s in order}
    for t, car in cars.items():
        if car is not None:
            p = carrier_path(t, roots[t])
            if p.exists():
                raise SystemExit(f"{p} exists: never overwritten")
            p.parent.mkdir(parents=True, exist_ok=True)
            np.save(p, np.asarray(car, np.float32))
            if npy_sha(np.load(p)) != rows[t]["carrier_sha256"]:
                raise SystemExit(f"{t}: the stored carrier is not the checked one")
    doc = {"schema": SCHEMAS["carriers"], "commit": ctx.commit(), "preview_sha256": psha,
           "rebuild_sha256": B.file_sha(rebuild_json(ctx.data)), "songs": rows,
           "fallbacks": sorted(t for t, c in cars.items() if c is None), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


# --- the plan ----------------------------------------------------------------------------------------------------------------------

def declaration_refusal(led):
    """(Pure.) Why the run may not be planned from origin/board's ledger, or None: phase_board_retrain must hold the
    code's declaration."""
    d = (led or {}).get(BT.KEY)
    if not isinstance(d, dict):
        return f"{B.BOARD_REF} has no {BT.KEY}: the declaration first"
    diff = sorted(k for k, v in BT.retrain_declaration().items() if d.get(k) != v)
    if diff:
        return f"{BT.KEY} on {B.BOARD_REF} is not the code's declaration ({diff})"
    return None


def screen_model(ctx):
    """brd-model's sealed screen entry (`phase_board_rebuild_page2_entry`) and brd-rebuild's beside it. -> (entry,
    sha256, docs)."""
    why = P2.entries_seal_refusal(ctx.ledger(), ctx.sroot)
    if why:
        raise SystemExit(f"the screen root's entries: {why}")
    return B.load_entry(B.MODEL, ctx.sroot)


def start_files(ctx, s):
    """{name: sha256} of the files the song's start and stem come from (brd-model's run folder or screen model folder)."""
    t = s["tag"]
    if s["root"] == "board":
        folder = BSR.model_folder(t, ctx.root)
        return {"window.npz": B.file_sha(folder / "work" / "window.npz"), "model.xml": B.file_sha(folder / "model.xml"),
                "run.json": B.file_sha(folder / "run.json")}
    return {"window.npz": B.file_sha(P2.window_path(t, ctx.sroot)),
            "preset.json": B.file_sha(P2.preset_path(t, ctx.sroot))}


def do_plan(ctx):
    """The run plan (zero renders), written once. -> (plan, sha256)."""
    import numpy as np

    from learn import scratch_search as SS

    require_no_stop(ctx.data)
    out = plan_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the run plan is written once (a rerun is a new entry name)")
    why = declaration_refusal(ctx.ledger())
    if why:
        raise SystemExit(why)
    ctx.code_check()
    for w in ROOTS:
        if B.entry_dir(REBUILD2, root_of(ctx, w)).exists():
            raise SystemExit(f"{REBUILD2} exists under the {w} root: an entry is never overwritten")
    order = songs(ctx)
    pv, psha = require_preview_seal(ctx)
    nets, nsha = nets_checked(ctx)
    a, asha = assign_checked(ctx, nsha)
    rb, cj = read_json(rebuild_json(ctx.data)), read_json(carriers_json(ctx.data))
    if rb is None or cj is None:
        raise SystemExit("rebuild.json or carriers.json is missing (`rebuild-di`, then `carriers`)")
    rsha, csha = B.file_sha(rebuild_json(ctx.data)), B.file_sha(carriers_json(ctx.data))
    if pv.get("assign_sha256") != asha or rb.get("preview_sha256") != psha or cj.get("preview_sha256") != psha \
            or cj.get("rebuild_sha256") != rsha:
        raise SystemExit("assign.json, preview.json, rebuild.json and carriers.json are not one chain")
    if rb.get("commit") != ctx.commit() or cj.get("commit") != ctx.commit():
        raise SystemExit("rebuild.json or carriers.json was made at another commit than the plan's")
    for s in order:
        net_file(song_net(nets, a["songs"][s["tag"]]), ctx.data)
    board = ctx.load_board()
    e, docs = BSR.model_entry(ctx)
    mplan = json.loads((B._r(ctx.root) / "model" / "plan.json").read_text())
    em, emsha, mdocs = screen_model(ctx)
    rows = {}
    for s in order:
        t = s["tag"]
        if s["root"] == "board":
            if t not in docs:
                raise SystemExit(f"{t}: brd-model holds no preset for a live built song")
            doc, start_sha = docs[t], e["presets"][t]
            folder = BSR.model_folder(t, ctx.root)
            why = BSR.folder_refusal(t, doc, read_json(folder / "run.json"), mplan, B.file_sha(folder / "model.xml"))
            if why:
                raise SystemExit(why)
            inp = {k: v for k, v in B.entry_inputs(board, t, ctx.root).items() if k != "song"}
        else:
            if t not in mdocs:
                raise SystemExit(f"{t}: brd-model's screen entry holds no preset")
            doc, start_sha = mdocs[t], em["presets"][t]
            pre = P2.model_doc(json.loads(P2.preset_path(t, ctx.sroot).read_text()))
            if hashlib.sha256(B.preset_bytes(pre)).hexdigest() != start_sha:
                raise SystemExit(f"{t}: brd-model's screen preset is not the transfer's start")
            inp = None
        stem, wsha = stem_of(ctx, s)
        r, c = rb["songs"][t], cj["songs"][t]
        if B.file_sha(di_path(t, rt(ctx, s))) != r["di_file_sha256"] or wsha != r["window_sha256"]:
            raise SystemExit(f"{t}: the rebuilt DI or the window changed since rebuild-di")
        car = None
        if c["carrier_sha256"] is not None:
            if SS.npy_sha(np.load(carrier_path(t, rt(ctx, s)))) != c["carrier_sha256"]:
                raise SystemExit(f"{t}: the stored carrier is not the checked one")
            car = {"sha256": c["carrier_sha256"], "check": c["check"]}
        rows[t] = {"root": s["root"], "status": s["status"], "cls": s["cls"], "inputs": inp, "amp": doc["amp"],
                   "select": doc["select"], "start_sha256": start_sha, "files": start_files(ctx, s),
                   "stem_sha256": SS.npy_sha(stem), "net": r["net"], "net_sha256": r["net_sha256"],
                   "di_sha256": r["di_file_sha256"], "carrier": car, "fallback": None if car else FALLBACK_REASONS[0],
                   "preview_why": pv["songs"][t]["why"]}
    tags = [s["tag"] for s in order]
    first = [t for t in tags if rows[t]["carrier"]][:FIRST]
    plan = {"schema": SCHEMAS["plan"], "plan": "brd-rebuild-2 (docs/board-plan.md, T4d)", "commit": ctx.commit(),
            "search_rule": RB.SEARCH_RULE, "budgets": {"step1": RB.SEARCH_RULE["step1"], "rooms": RB.SEARCH_RULE["rooms"],
                                                       "mics_eq": RB.SEARCH_RULE["mics_eq"]},
            "tolerance": SS.START_TOL, "lag": RB.LAG, "lag_flag_samples": RB.LAG_FLAG_SAMPLES, "half": B.SEARCH_HALF,
            "order": tags, "first": first, "songs": rows, "fallbacks": sorted(t for t in tags if not rows[t]["carrier"]),
            "inputs": {"assign": asha, "nets": nsha, "preview": psha, "rebuild": rsha, "carriers": csha,
                       "model_plan": B.file_sha(B._r(ctx.root) / "model" / "plan.json"),
                       "model_entry": B.file_sha(B.entry_json(B.MODEL, ctx.root)), "screen_model_entry": emsha,
                       "screen_draw": B.file_sha(pathlib.Path(ctx.sroot) / "draw.json")},
            "versions": rb.get("versions"), "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "ledger": f"{B.LEDGER_ID} {BT.KEY_PLAN}"}
    save_once(out, plan)
    return plan, B.file_sha(out)


def require_plan_seal(ctx):
    p = plan_path(ctx.data)
    if not p.exists():
        raise SystemExit(f"{p}: no run plan (`plan` first)")
    sha = B.file_sha(p)
    why = B.seal_refusal(ctx.ledger(), BT.KEY_PLAN, sha)
    if why:
        raise SystemExit(why)
    plan = json.loads(p.read_text())
    plan["sha256"] = sha
    return plan, sha


# --- the search -------------------------------------------------------------------------------------------------------------------

def start_doc(ctx, t, sr):
    """brd-model's sealed preset for the song on its root (the start), checked against the plan."""
    if sr["root"] == "board":
        e, docs = BSR.model_entry(ctx)
        sha, doc = e["presets"][t], docs[t]
    else:
        em, _, mdocs = screen_model(ctx)
        sha, doc = em["presets"][t], mdocs[t]
    if sha != sr["start_sha256"]:
        raise SystemExit(f"{t}: brd-model's sealed preset is not the plan's start")
    return doc


def song_inputs(ctx, t, plan):
    """One song's search inputs, every hash checked against plan.json: (part, carrier, the stem blanked outside half A,
    brd-model's preset doc, the stem)."""
    import numpy as np

    from learn import board_ceil as BCE

    sr = plan["songs"][t]
    if not sr.get("carrier"):
        raise SystemExit(f"{t}: no carrier (a fallback): not searched")
    if sr["root"] == "board":
        inp = B.entry_inputs(ctx.load_board(), t, ctx.root)
        if {k: v for k, v in inp.items() if k != "song"} != sr["inputs"]:
            raise SystemExit(f"{t}: entry_inputs changed since the plan")
    doc = start_doc(ctx, t, sr)
    s = {"tag": t, "root": sr["root"]}
    if start_files(ctx, s) != sr["files"]:
        raise SystemExit(f"{t}: brd-model's run folder or window is not the plan's")
    stem, _ = stem_of(ctx, s)
    if npy_sha(stem) != sr["stem_sha256"]:
        raise SystemExit(f"{t}: the stem is not the plan's")
    x32 = np.load(carrier_path(t, rt(ctx, sr))).astype(np.float32)
    if npy_sha(x32) != sr["carrier"]["sha256"]:
        raise SystemExit(f"{t}: the carrier is not the plan's")
    ref = BCE.blank_truth(stem)                              # the stem, blanked outside half A
    why = BCE.blank_refusal(ref)
    if why:
        raise SystemExit(f"{t}: {why}")
    return {"pkey": t, "amp": sr["amp"], "select": sr["select"]}, x32, ref, doc, stem


def search_song(ctx, t, plan, out):
    """One song's search (renders), written once: brd-rebuild's (`board_search_run.stage` with the J0 judge on the
    carrier against the blanked stem, lag 0, START_TOL, budget 200), the start reference by
    `board_rebuild_run.start_reference` at this run's path. -> the record."""
    from learn import scratch_search as SS

    part, x32, ref, sdoc, stem = song_inputs(ctx, t, plan)
    sr = plan["songs"][t]
    base = {"schema": SCHEMAS["run"], "tag": t, "plan_sha256": plan["sha256"], "carrier_sha256": npy_sha(x32),
            "root": sr["root"], "net": sr["net"], "lag": RB.LAG}
    form, start, bad = BSR.choose_start(sdoc["settings"], part["amp"])
    if form is None:
        rec = {**base, "part": t, "refused": {"start_changes_what_sounds": bad}, "renders": 0, "start_renders": 0}
        save_once(out, rec)
        return rec
    judge = BSR.j0_judge(x32, ref, RB.LAG, B.SEARCH_HALF)
    sref, used, lag = R.start_reference(ctx, t, plan, part, x32, judge, start, stem, path=start_path(t, rt(ctx, sr)))
    rec = BSR.stage(part, x32, judge, ctx.renderer(), ctx.lists(), start, sref, SS.START_TOL, log=ctx.log,
                    budget=SS.BUDGET)
    rec = {**base, **rec, "start_form": form, "start_form_changes": bad, "start_renders": used, "lag_estimate": lag,
           "lag_flagged": RB.lag_flag(lag)}
    save_once(out, rec)
    return rec


def record_of(ctx, t, root):
    return BSR.chosen_record(read_json(search_path(t, root)), read_json(rerun_path(t, root)))


def refusal_reason(rec):
    """(Pure.) A song record's fallback reason, or None when it searched."""
    ref = (rec or {}).get("refused") or {}
    for k, why in REFUSED_KEYS.items():
        if k in ref:
            return why
    if ref:
        raise SystemExit(f"an unknown refusal {sorted(ref)}: for the orchestrator")
    return None


def first_lag_stop(ctx, plan):
    bad = {}
    for t in plan["first"]:
        s = read_json(start_path(t, rt(ctx, plan["songs"][t])))
        if s is not None and RB.lag_flag(s.get("lag_estimate")):
            bad[t] = {"lag_estimate": s.get("lag_estimate"), "lag_error": s.get("lag_error")}
    if bad:
        write_stop(ctx, STOP_LAG, bad, "search --first 2")


def do_search(ctx, shard=(0, 1), first=0, rerun=False):
    """One shard of the searches (renders); each record written once. -> (renders, refused tags)."""
    plan, _ = require_plan_seal(ctx)
    ctx.code_check(plan)
    require_no_stop(ctx.data)
    todo = R.mine(plan["order"], shard)
    if first:
        todo = [t for t in plan["first"] if t in todo][:first]
    elif not rerun:
        recs = {t: record_of(ctx, t, rt(ctx, plan["songs"][t]))[0] for t in plan["first"]}
        why = BSR.first_refusal(plan["first"], recs)
        if why:
            raise SystemExit(why)
        first_lag_stop(ctx, plan)
    ctx.machine_check()
    total, refused, t0 = 0, [], time.time()
    for t in todo:
        if not plan["songs"][t].get("carrier"):
            ctx.log(f"{t}: no carrier (falls back to brd-model's preset): not searched")
            continue
        root = rt(ctx, plan["songs"][t])
        out = search_path(t, root)
        if rerun:
            main = read_json(out)
            if main is None or not main.get("refused") or rerun_path(t, root).exists():
                continue
            out = rerun_path(t, root)
        if out.exists():
            continue
        ctx.disk_guard()
        rec = search_song(ctx, t, plan, out)
        n = (rec.get("renders") or 0) + (rec.get("start_renders") or 0)
        total += n
        if rec.get("refused"):
            refused.append(t)
            ctx.log(f"{t}: REFUSED ({refusal_reason(rec)}): {json.dumps(rec['refused'], default=str)[:300]}")
        ctx.log(f"{t}: {n} renders (lag estimate {rec.get('lag_estimate')}{', FLAGGED' if rec.get('lag_flagged') else ''}"
                f"); shard total {total} in {time.time() - t0:.0f} s ({total / max(1.0, time.time() - t0) * 3600:.0f} "
                "an hour)")
    if first:
        first_lag_stop(ctx, plan)
    return total, refused


# --- the entries ---------------------------------------------------------------------------------------------------------------

def refusals_left(records):
    """(Pure.) P8's "no refusals left after one rerun": {tag: (record, "first" | "rerun")} -> the tags whose rerun record
    still holds a technical refusal (the start check missed). A start that changes what sounds is a fallback, not a
    technical refusal (FALLBACK_RULE)."""
    return sorted(t for t, (rec, how) in records.items()
                  if how == "rerun" and any(k in ((rec or {}).get("refused") or {}) for k in TECHNICAL))


def fallback_record(reason, start_sha256):
    from learn import board_search as S

    return S.fallback_record(reason, start_sha256, reasons=FALLBACK_REASONS)


def root_boards(ctx):
    """{root: the board dict its entry is checked against}: the board's own, and the screen's 20 songs."""
    return {"board": ctx.load_board(), "screen": P2.screen_board(P2.screen_draw(ctx))}


def do_answers(ctx):
    """brd-rebuild-2's two entries (zero renders), written once: each root's searched answers, or brd-model's preset
    for a fallback. -> the report (with both entries' hashes)."""
    plan, plan_sha = require_plan_seal(ctx)
    ctx.code_check(plan)
    require_no_stop(ctx.data)
    if answers_path(ctx.data).exists():
        raise SystemExit(f"{answers_path(ctx.data)} exists: the answers are written once")
    order = songs(ctx)
    if [s["tag"] for s in order] != plan["order"]:
        raise SystemExit("the run's songs are not the plan's")
    docs, fallbacks, report, records = {w: {} for w in ROOTS}, {}, {}, {}
    for s in order:
        t = s["tag"]
        sr = plan["songs"][t]
        if sr.get("carrier"):
            rec, how = record_of(ctx, t, rt(ctx, s))
            if rec is None:
                raise SystemExit(f"{t}: not searched")
            if rec.get("plan_sha256") != plan_sha:
                raise SystemExit(f"{t}: searched under another plan")
            if rec.get("refused") and how == "first" and any(k in rec["refused"] for k in TECHNICAL):
                raise SystemExit(f"{t}: a technical refusal not yet rerun once: `search --rerun` first")
            records[t] = (rec, how)
    left = refusals_left(records)
    if left:
        write_stop(ctx, STOP_REFUSALS, {t: records[t][0]["refused"] for t in left}, "answers")
    for s in order:
        t = s["tag"]
        sr = plan["songs"][t]
        start = start_doc(ctx, t, sr)
        rec, how = records.get(t, (None, None))
        why = refusal_reason(rec) if rec else sr["fallback"]
        if why:
            fallbacks[t] = fallback_record(why, sr["start_sha256"])
            doc = B.preset_doc(start["select"], start["settings"])
        else:
            doc = B.preset_doc(rec["answer"]["select"], rec["answer"]["settings"])
        on = B.time_effects_on(doc["settings"])
        if on:
            raise SystemExit(f"{t}: time effects on {on}: stop, for the orchestrator")
        docs[s["root"]][t] = doc
        report[t] = {"root": s["root"], "status": s["status"], "cls": s["cls"], "net": sr["net"], "record": how,
                     "fallback": (fallbacks.get(t) or {}).get("reason"), "staging_fallback": (rec or {}).get("fallback"),
                     "renders": int((rec or {}).get("renders") or 0) + int((rec or {}).get("start_renders") or 0),
                     "start_value": (((rec or {}).get("step1") or {}).get("start") or {}).get("value"),
                     "final": ((rec or {}).get("final_fresh") or {}).get("value"),
                     "lag_estimate": (rec or {}).get("lag_estimate"), "lag_flagged": (rec or {}).get("lag_flagged"),
                     "moved": R.moved(doc["settings"], start["settings"])}
    boards = root_boards(ctx)
    out = {}
    for w in ROOTS:
        root = root_of(ctx, w)
        e, _ = B.write_entry(REBUILD2, docs[w], ABOUT, plan["commit"], "built", True, boards[w], root,
                             rebuilds_di=RECIPE)
        tags = sorted(docs[w])
        full = {**e, "fallbacks": {t: fallbacks[t] for t in tags if t in fallbacks},
                "nets": {t: plan["songs"][t]["net"] for t in tags},
                "lag_samples": {t: report[t]["lag_estimate"] for t in tags}}
        why = B.entry_refusal(full, boards[w])
        if why:
            raise SystemExit(f"the {w} entry with its beside fields: {why}")
        B.entry_json(REBUILD2, root).write_text(json.dumps(full, indent=1) + "\n")
        out[w] = {"presets_sha256": full["presets_sha256"], "sha256": B.file_sha(B.entry_json(REBUILD2, root))}
    rep = {"schema": SCHEMAS["answers"], "plan_sha256": plan_sha, "songs": report,
           "renders": sum(r["renders"] for r in report.values()), "fallbacks": sorted(fallbacks),
           "searched": len(order) - len(fallbacks), "entries": out, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(answers_path(ctx.data), rep)
    return rep


def entry_seal_refusal(led, data=None):
    """(Pure apart from reading the two entry.json files.) Why brd-rebuild-2 may not be rendered or read, or None:
    `phase_board_entry_brd-rebuild-2` holds both roots' presets_sha256 and entry.json sha256."""
    rec = (led or {}).get(BT.KEY_ENTRY)
    if not isinstance(rec, dict):
        return f"{B.BOARD_REF} has no {BT.KEY_ENTRY}: seal the entries first"
    for w, root in (("board", B.board_root(data)), ("screen", R2.screen_root(data))):
        p = B.entry_json(REBUILD2, root)
        if not p.exists():
            return f"{REBUILD2}: no entry.json under the {w} root"
        e = json.loads(p.read_text())
        want = rec.get(w) or {}
        if want.get("presets_sha256") != e.get("presets_sha256") or want.get("sha256") != B.file_sha(p):
            return f"{REBUILD2} under the {w} root is not the one {BT.KEY_ENTRY} seals"
    return None


# --- render, score -------------------------------------------------------------------------------------------------------------

def do_render(ctx, shard=(0, 1)):
    """One shard of brd-rebuild-2's clips (renders): its presets through each song's true DI (`board.render_song`, 2
    renders each) on both roots, after the entries' seal. -> renders."""
    require_no_stop(ctx.data)
    why = entry_seal_refusal(ctx.ledger(), ctx.data)
    if why:
        raise SystemExit(why)
    docs = {w: B.load_entry(REBUILD2, root_of(ctx, w))[2] for w in ROOTS}
    order = songs(ctx)
    ctx.machine_check()
    total, t0 = 0, time.time()
    for s in [x for j, x in enumerate(order) if j % shard[1] == shard[0]]:
        root = root_of(ctx, s["root"])
        if B.clip_paths(REBUILD2, s["tag"], root)[2].exists():
            continue
        ctx.disk_guard()
        rec = B.render_song(REBUILD2, s["tag"], docs[s["root"]][s["tag"]], root)
        total += rec["renders"]
        ctx.log(f"{s['tag']} {s['root']}: J0 A {rec['j0']['A']:.4f} B {rec['j0']['B']:.4f}; renders so far {total}")
    ctx.log(f"BRD-REBUILD-2 RENDER DONE {shard[0]}/{shard[1]}: {total} renders in {time.time() - t0:.0f} s")
    return total


def do_score(ctx):
    """brd-rebuild-2's score.json on each root (zero renders), each written once. -> {root: sha256}."""
    why = entry_seal_refusal(ctx.ledger(), ctx.data)
    if why:
        raise SystemExit(why)
    boards = root_boards(ctx)
    out = {}
    for w in ROOTS:
        root = root_of(ctx, w)
        e, _, _ = B.load_entry(REBUILD2, root)
        p = B.score_json(REBUILD2, root)
        if p.exists():
            raise SystemExit(f"{p} exists: written once")
        recs = {t: json.loads(B.clip_paths(REBUILD2, t, root)[2].read_text()) for t in e["presets"]
                if B.clip_paths(REBUILD2, t, root)[2].exists()}
        miss = sorted(set(e["presets"]) - set(recs))
        if miss:
            raise SystemExit(f"{w}: no clip record for {miss}: render first")
        p.write_text(json.dumps(B.score_doc(e, recs, boards[w]), indent=1, default=float) + "\n")
        out[w] = B.file_sha(p)
    return out


# --- the reproduction (U3's check; the demucs venv; read only) ------------------------------------------------------------------

def reproduce_sources(data=None):
    """brd-rebuild's stored DIs on both roots, each with its fold (folds.json) and stem window. -> [(root name, tag,
    fold, the stored DI's path, the window's path)]."""
    out = []
    for w, wroot, window in (("board", RB.rebuild_root(data), lambda t: R.window_path(t, B.board_root(data))),
                             ("screen", R2.work_root(data), lambda t: P2.window_path(t, R2.screen_root(data)))):
        folds = json.loads((wroot / "folds.json").read_text())["songs"]
        for t in sorted(folds):
            out.append((w, t, folds[t]["fold"], wroot / "di" / f"{t}.npy", window(t)))
    return out


def do_reproduce(ctx):
    """This run's rebuild path (`ctx.recipe`, the same call `preview` and `rebuild-di` make) given October's nets
    (OCTOBER: C′ folds 0 and 2, fold 2 with brd-rebuild's re-EQ) on every song brd-rebuild rebuilt: each output must
    equal the stored DI bit-exact. Reads only. -> {"songs": {tag: {"root", "fold", "equal", "max_abs_diff"}}, ...}."""
    import numpy as np

    rows = {}
    for w, t, f, dip, wp in reproduce_sources(ctx.data):
        stem = np.asarray(np.load(wp)["stem"], np.float64)
        x = np.asarray(ctx.recipe(OCTOBER[f], stem), np.float64)
        y = np.load(dip)
        rows[t] = {"root": w, "fold": f, "equal": bool(x.shape == y.shape and np.array_equal(x, y)),
                   "max_abs_diff": float(np.max(np.abs(x - y))) if x.shape == y.shape else None}
        ctx.log(f"{t} {w} fold {f}: {'bit-exact' if rows[t]['equal'] else 'DIFFERS ' + str(rows[t]['max_abs_diff'])}")
    return {"schema": SCHEMAS["reproduce"], "songs": rows, "equal": sum(r["equal"] for r in rows.values()),
            "count": len(rows), "versions": getattr(ctx._recipe, "versions", None)}


# --- the command line ------------------------------------------------------------------------------------------------------------

def main(argv=None):
    from learn import board_build as BB

    ap = argparse.ArgumentParser(prog="learn.board_retrain_run", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("assign", "preview", "rebuild-di", "carriers", "plan", "search", "answers", "render", "score",
                 "reproduce"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(B.DATA))
        if name in ("search", "render"):
            p.add_argument("--shard", type=BB.shard, default=(0, 1))
        if name == "search":
            p.add_argument("--first", type=int, default=0)
            p.add_argument("--rerun", action="store_true")
        if name == "reproduce":
            p.add_argument("--json", default=None, help="write the record here too")
        if name == "preview":
            p.add_argument("--smoke", action="store_true", help="R3: the smoke nets on the first songs, no seal")
            p.add_argument("--limit", type=int, default=SMOKE_LIMIT, help="--smoke only: songs through both nets")
    a = ap.parse_args(argv)
    ctx = _ctx(a)
    if a.cmd == "assign":
        doc, sha = do_assign(ctx)
        print(f"BRD-REBUILD-2 ASSIGN DONE: {doc['counts']}; assign.json sha256 {sha}")
    elif a.cmd == "preview" and a.smoke:
        doc, sha = do_preview_smoke(ctx, a.limit)
        print(f"BRD-REBUILD-2 SMOKE PREVIEW DONE: {len(doc['songs'])} rebuilds ({doc['limit']} songs x both nets); "
              f"failing {doc['failing']}; flags {doc['flags']}; smoke-preview.json sha256 {sha} (never sealed)")
    elif a.cmd == "preview":
        doc, sha = do_preview(ctx)
        print(f"BRD-REBUILD-2 PREVIEW DONE: {doc['counts']}; fallbacks {doc['fallbacks']}; for {BT.KEY_PREVIEW}: "
              f"sha256 {sha}")
    elif a.cmd == "rebuild-di":
        doc, sha = do_rebuild_di(ctx)
        print(f"BRD-REBUILD-2 REBUILD-DI DONE: {len(doc['songs'])} songs, the preview reproduced bit-exact; "
              f"rebuild.json sha256 {sha}")
    elif a.cmd == "carriers":
        doc, sha = do_carriers(ctx)
        print(f"BRD-REBUILD-2 CARRIERS DONE: the preview matched; fallbacks {doc['fallbacks']}; carriers.json sha256 {sha}")
    elif a.cmd == "plan":
        plan, sha = do_plan(ctx)
        for t in plan["order"]:
            r = plan["songs"][t]
            print(f"{t} {r['root']:6s} {r['status']:6s} {r['cls']:6s} {r['amp']:5s} {r['net']}"
                  f"{' fallback: ' + r['fallback'] if r['fallback'] else ''}")
        print(f"BRD-REBUILD-2 PLAN DONE: {len(plan['songs'])} songs ({len(plan['fallbacks'])} fallbacks), first "
              f"{plan['first']}; for {BT.KEY_PLAN}: sha256 {sha}, commit {plan['commit']}")
    elif a.cmd == "search":
        n, refused = do_search(ctx, a.shard, a.first, a.rerun)
        if a.first:
            from learn import pretrain_set as PS

            print(f"FIRST-{a.first} CHECK: free disk {PS.free_gb():.1f} GB (decimal); refused {refused}", flush=True)
        print(f"BRD-REBUILD-2 SEARCH DONE {a.shard[0]}/{a.shard[1]}: {n} renders; refused {refused}", flush=True)
    elif a.cmd == "answers":
        rep = do_answers(ctx)
        print(f"BRD-REBUILD-2 ANSWERS: {rep['searched']} searched, fallbacks {rep['fallbacks']}, {rep['renders']} renders; "
              f"for {BT.KEY_ENTRY}: {json.dumps({**rep['entries'], 'plan_sha256': rep['plan_sha256']})}")
    elif a.cmd == "render":
        do_render(ctx, a.shard)
    elif a.cmd == "score":
        print(f"BRD-REBUILD-2 SCORE DONE: {do_score(ctx)}")
    elif a.cmd == "reproduce":
        rec = do_reproduce(ctx)
        if a.json:
            pathlib.Path(a.json).write_text(json.dumps(rec, indent=1) + "\n")
        print(f"BRD-REBUILD-2 REPRODUCE: {rec['equal']} of {rec['count']} stored brd-rebuild DIs bit-exact")
        if rec["equal"] != rec["count"]:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
