"""brd-rebuild's run: the folds, the rebuilt DIs, the carriers, the plan, the search and the entry (unit U1 of the
brd-rebuild plan; ledger `board` `phase_board_rebuild`, `_plan`, `_stop`, `phase_board_entry_brd-rebuild`; the rules in
`learn/board_rebuild.py`).

    $MAIN -m learn.board_rebuild_run folds --data-dir ~/ndsp-presets                    # zero renders, once
    OMP_NUM_THREADS=2 $TORCH_PY -m learn.board_rebuild_run rebuild-di --data-dir ~/ndsp-presets   # the demucs venv, CPU
    $MAIN -m learn.board_rebuild_run carriers --data-dir ~/ndsp-presets                 # zero renders: the gate
    $MAIN -m learn.board_rebuild_run plan --data-dir ~/ndsp-presets                     # zero renders, once
    $MAIN -u -m learn.board_rebuild_run search --shard 0/1 --first 2 --data-dir ~/ndsp-presets   # the first two
    $MAIN -u -m learn.board_rebuild_run search --shard k/3 --data-dir ~/ndsp-presets    # k = 0, 1, 2; `--rerun`
    $MAIN -m learn.board_rebuild_run answers --data-dir ~/ndsp-presets                  # zero renders: the entry, once

Every file lives under <board root>/rebuild/ (`board_rebuild.rebuild_root`) and is written once:
- **folds** (main venv, zero renders): folds.json from D0's leak table and saved rebuilds (their sha256 pinned,
  `board_rebuild.D0_HASHES`): the preferred fold, then amendment 1 (`board_rebuild.fold_choice`) where fold 0 is
  preferred, the carrier rule run on D0's fold-0 and fold-2 rebuilds. Refuses unless the counts are the declared ones
  and the flagged song's fold-0 carrier is the review's (`PREVIEW_FOLD0_FAIL`, within 0.01); a difference is a stop.
- **rebuild-di** (the demucs venv, CPU, OMP_NUM_THREADS=2; refused otherwise): each live built song's X-LANCE stem
  (brd-model's sealed run window) through its fold's net (sha256 pinned; any other refuses), then the recipe's re-EQ
  (fold 2) and level step -> di/<tag>.npy; rebuild.json holds every hash, the torch version, and each rebuild's largest
  difference from D0's saved file of the same fold (the review's amendment 2).
- **carriers** (main venv, zero renders): `board_build.carrier_checks(silence + rebuild, silence + stem)`, unchanged;
  compared with the review's preview (`board_rebuild.carrier_stop`): any difference, or 3 or more open songs failing,
  writes stop.json (BRDR-stopped) and nothing else; else carriers/<tag>.npy (float32) and carriers.json.
- **plan** (zero renders, once): refuses unless origin/board holds `phase_board_rebuild` equal to the code's
  declaration, brd-model's entry is sealed, and the code is frozen (`board_search_run.code_refusal`). Per song its
  inputs, brd-model's class, amp and sealed preset (the start, by sha256), its run folder tied to that preset
  (`board_search_run.folder_refusal`), the stem's, the rebuild's and the carrier's sha256, the fold; and the hashes of
  folds.json, rebuild.json, carriers.json, D0's records, the nets and the average. Its sha256 goes into
  `phase_board_rebuild_plan` before any search render.
- **search** (renders): refuses unless `phase_board_rebuild_plan` names plan.json's sha256, at the plan's commit, with
  no stop standing. Per song (`search_song`): the start (`board_search_run.choose_start`), its reference rendered once
  in a fresh primed process with the lag estimate beside (`estimate_lag`, never used), then `board_search_run.stage`
  with the J0 judge (`j0_judge(carrier, the stem blanked outside half A, 0, "A")`), START_TOL, budget 200. The first
  two open songs run alone (`--first 2`); a first-two lag estimate beyond +-96 samples writes stop.json; the rest waits
  for their start checks. A technical refusal reruns once (`--rerun`).
- **answers** (zero renders, once): every song searched or fallen back; 3 or more open songs falling back writes
  stop.json; else `board.write_entry` (scope built, a product candidate, rebuilds_di cprime-xlance), then entry.json
  with `fallbacks`, `flagged`, `folds` and `lag_samples` beside; the hashes printed for `phase_board_entry_brd-rebuild`.

The run reads `entry_inputs`, brd-model's sealed entry and run folders, D0's records, the nets and the average: never
truth/, a board carrier, draw.json or a board score (tests/test_board_rebuild_run.py runs the whole path with those
readers patched to raise). No numpy or torch at import.
"""

from __future__ import annotations

import argparse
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
from learn import board_search_run as BSR  # noqa: E402
from learn import carrier_placement as CP  # noqa: E402

PLAN_DOC = "the brd-rebuild plan (handover plans/brd-rebuild-plan.md; docs/board-plan.md, T4b)"
ABOUT = ("brd-rebuild: brd-ceil's search (C2's staging, the J0 judge on half A, lag 0) through a dry guitar rebuilt from "
         "the song's own X-LANCE stem by a stored C′ net (recipe cprime-xlance), levelled and checked as every board "
         "carrier, against that stem, from brd-model's preset on brd-model's amp; the output gain as the search leaves "
         "it; dry (time effects off); built songs only. A song that falls back keeps brd-model's preset (fallbacks)")
COMPARE_FIELDS = BSR.COMPARE_FIELDS
REFUSED_KEYS = {"start_changes_what_sounds": RB.FALLBACK_REASONS[1], "start": RB.FALLBACK_REASONS[2]}
TECHNICAL = ("start",)                    # a technical refusal reruns once before the answers
FIRST = 2


# --- paths -----------------------------------------------------------------------------------------------------------------

def root(data=None):
    return RB.rebuild_root(data)


def data_root(data=None):
    return pathlib.Path(data).expanduser() if data else B.DATA


def folds_path(data=None):
    return root(data) / "folds.json"


def rebuild_json(data=None):
    return root(data) / "rebuild.json"


def di_path(t, data=None):
    return root(data) / "di" / f"{t}.npy"


def carriers_json(data=None):
    return root(data) / "carriers.json"


def carrier_path(t, data=None):
    return root(data) / "carriers" / f"{t}.npy"


def plan_path(data=None):
    return root(data) / "plan.json"


def run_dir(t, data=None):
    return root(data) / "runs" / t


def start_path(t, data=None):
    return run_dir(t, data) / "start.json"


def search_path(t, data=None):
    return run_dir(t, data) / "search.json"


def rerun_path(t, data=None):
    return run_dir(t, data) / "search-rerun.json"


def answers_path(data=None):
    return root(data) / "answers.json"


def stop_path(data=None):
    return root(data) / "stop.json"


def d0_dir(data=None):
    return data_root(data) / RB.D0_DIR


def net_path(f, data=None):
    return data_root(data) / RB.NET_PATH.format(f=f)


def average_path(data=None):
    return data_root(data) / RB.AVERAGE_PATH


def window_path(t, broot):
    return BSR.model_folder(t, broot) / "work" / "window.npz"


save_once, read_json = BSR.save_once, BSR.read_json


# --- the context ------------------------------------------------------------------------------------------------------------

class Ctx(BSR.Ctx):
    """brd-search's run context (the ledger, the renderer, the mic lists, the code and machine checks) with this run's
    injectables: `recipe(fold, stem, data)` (the rebuild; default: torch in the demucs venv) and `carrier_checks`
    (default: `board_build.carrier_checks` with `placement`'s reading). Nothing here reads truth/, draw.json, a board
    carrier or a board score."""

    def __init__(self, *a, recipe=None, carrier_checks=None, **k):
        super().__init__(*a, **k)
        self._recipe = recipe
        self._carrier_checks = carrier_checks

    def recipe(self, fold, stem):
        if self._recipe is None:
            self._recipe = torch_recipe(self.data)
        return self._recipe(fold, stem)

    def carrier_checks(self, x, gin):
        if self._carrier_checks is not None:
            return self._carrier_checks(x, gin)
        from learn import board_build as BB

        return BB.carrier_checks(x, gin, placement=self.placement())

    def placement(self):
        """The reading of a carrier's place (`carrier_placement`): brdr-1 and the card check, this context's own runs,
        were sealed under the boards' earlier one. A new run on this context overrides it (page runs: `Page2`)."""
        return CP.ENVELOPE


def torch_recipe(data, net_check=None):
    """The recipe in the demucs venv (CPU, 2 threads; OMP_NUM_THREADS must be 2): each fold's net loaded once from its
    pinned path (sha256 checked by `net_check`, default `net_checked`: folds 0 and 2; brda-1 passes
    `net_checked_pinned`, which takes folds 1 and 3 too), fold 2's average pinned. -> recipe(fold, stem) -> float64
    rebuild."""
    import numpy as np
    import torch

    from learn import direc as D
    from learn.direc_check import eq_to, to_lufs

    if os.environ.get("OMP_NUM_THREADS") != str(RB.TORCH["threads"]):
        raise SystemExit(f"rebuild-di runs with OMP_NUM_THREADS={RB.TORCH['threads']} (got "
                         f"{os.environ.get('OMP_NUM_THREADS')!r})")
    torch.set_num_threads(RB.TORCH["threads"])
    avg = average_checked(data)
    nets = {}

    def recipe(fold, stem):
        if fold not in nets:
            nets[fold] = D.load_model((net_check or net_checked)(fold, data)).eval()
        x = D.rebuild(nets[fold], np.asarray(stem, np.float32), device=torch.device("cpu")).astype(np.float64)
        if fold == 2:
            return to_lufs(eq_to(x, avg - avg))               # the recipe's re-EQ: fold 2's average less its own
        return to_lufs(x)                                     # fold 0: its average was not kept (O1)
    recipe.versions = {"torch": torch.__version__, "numpy": np.__version__, "threads": torch.get_num_threads(),
                       "omp_num_threads": os.environ.get("OMP_NUM_THREADS"), "device": "cpu",
                       "python": sys.executable}
    return recipe


def net_checked(fold, data=None):
    """A fold's net path, refused unless its sha256 is the pinned one (`board_rebuild.NETS`)."""
    if fold not in RB.NETS:
        raise SystemExit(f"fold {fold} has no pinned net")
    p = net_path(fold, data)
    if not p.exists() or B.file_sha(p) != RB.NETS[fold]:
        raise SystemExit(f"fold {fold}'s net is missing or not the pinned one ({RB.NETS[fold][:12]})")
    return p


def net_checked_pinned(fold, data=None):
    """A fold's net path, refused unless its sha256 is the pinned one (`board_rebuild.pinned_net`: NETS, then the next
    tracks' NETS_REAL for folds 1 and 3, amendment 6). brda-1's path; the built pages keep `net_checked`."""
    want = RB.pinned_net(fold)
    if want is None:
        raise SystemExit(f"fold {fold} has no pinned net")
    p = net_path(fold, data)
    if not p.exists() or B.file_sha(p) != want:
        raise SystemExit(f"fold {fold}'s net is missing or not the pinned one ({want[:12]})")
    return p


def average_checked(data=None):
    """Fold 2's average (numpy), refused unless its sha256 is AVERAGE_SHA."""
    import numpy as np

    p = average_path(data)
    if not p.exists() or B.file_sha(p) != RB.AVERAGE_SHA:
        raise SystemExit(f"fold 2's average is missing or not the pinned one ({RB.AVERAGE_SHA[:12]})")
    return np.load(p)


# --- the stop ---------------------------------------------------------------------------------------------------------------

def stop_refusal(data=None):
    """Why no step may run, or None: a stop stands (stop.json)."""
    s = read_json(stop_path(data))
    if s is None:
        return None
    return (f"{s.get('code')} at {s.get('step')}: {s.get('reason')}; seal it under {RB.KEY_STOP} (sha256 "
            f"{B.file_sha(stop_path(data))}). {s.get('next')}")


def require_no_stop(data=None):
    why = stop_refusal(data)
    if why:
        raise SystemExit(why)


def write_stop(ctx, reason, numbers, step):
    """stop.json, written once; then the step refuses (SystemExit) with the record's sha256 for phase_board_rebuild_stop."""
    rec = {**RB.stop_record(reason, numbers, step), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(stop_path(ctx.data), rec)
    raise SystemExit(f"{RB.STOP_CODE}: {reason} ({step}); for the ledger's {RB.KEY_STOP}: "
                     f"{json.dumps({'code': RB.STOP_CODE, 'reason': reason, 'sha256': B.file_sha(stop_path(ctx.data))})}")


# --- shared reads -----------------------------------------------------------------------------------------------------------

def live(ctx):
    """The live built songs in run order: the open ones, then the spares, each in tag order. -> (order, {tag: status})."""
    board = ctx.load_board()
    tags = set(B.live_tags(board, RB.SCOPE))
    status = {s["tag"]: s["status"] for s in board.get("songs") or [] if s["tag"] in tags}
    order = sorted(t for t in tags if status[t] == "open") + sorted(t for t in tags if status[t] == "spare")
    return order, status


def stem_of(t, ctx):
    """The song's X-LANCE stem (brd-model's sealed run window, key 'stem') and window.npz's sha256."""
    import numpy as np

    p = window_path(t, ctx.root)
    return np.asarray(np.load(p)["stem"], np.float64), B.file_sha(p)


def silence_plus(x):
    import numpy as np

    return np.concatenate([np.zeros(RB.LEAD), np.asarray(x, np.float64)])


def folds_checked(ctx, order):
    """folds.json and its sha256, refused by `board_rebuild.folds_refusal`."""
    doc = read_json(folds_path(ctx.data))
    if doc is None:
        raise SystemExit(f"{folds_path(ctx.data)}: no folds (`folds` first)")
    why = RB.folds_refusal(doc, order)
    if why:
        raise SystemExit(why)
    return doc, B.file_sha(folds_path(ctx.data))


def d0_checked(ctx, name):
    """One of D0's records, refused unless its sha256 is the pinned one."""
    p = d0_dir(ctx.data) / name
    if not p.exists() or B.file_sha(p) != RB.D0_HASHES[name]:
        raise SystemExit(f"D0's {name} is missing or not the pinned one ({RB.D0_HASHES[name][:12]})")
    return json.loads(p.read_text())


def d0_file(ctx, record, t, fold):
    """D0's saved rebuild of one song and fold (numpy), refused unless it is the file D0's record names."""
    import numpy as np

    p = d0_dir(ctx.data) / "board" / t / RB.D0_FILES[fold]
    want = (((record.get(t) or {}).get("folds") or {}).get(str(fold)) or {}).get("sha256")
    if not p.exists() or B.file_sha(p) != want:
        raise SystemExit(f"{t}: D0's fold-{fold} rebuild is missing or not the one D0's record names")
    return np.load(p)


# --- folds ------------------------------------------------------------------------------------------------------------------

def do_folds(ctx):
    """folds.json (zero renders), once, at a frozen commit (the code review's fix 2). -> (doc, sha256)."""
    require_no_stop(ctx.data)
    ctx.code_check()
    out = folds_path(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the folds are written once")
    order, status = live(ctx)
    leak = {r["tag"]: r for r in d0_checked(ctx, "leak.json") if r.get("which") == "board"}
    rec = {s["tag"]: s for s in d0_checked(ctx, "record.json")["songs"] if s.get("which") == "board"}
    songs, mism = {}, []
    for t in order:
        if t not in leak or t not in rec:
            raise SystemExit(f"{t}: not in D0's leak table or record")
        row = leak[t]
        clean, clean_di = row["folds_clean_di_and_session"], row["folds_clean_di"]
        checks, f0, f2 = {}, None, None
        if RB.preferred_fold(clean) == 0:
            stem, wsha = stem_of(t, ctx)
            if wsha != rec[t].get("stem_npz_sha256"):
                raise SystemExit(f"{t}: brd-model's window is not the one D0 rebuilt")
            for f in (0, 2):
                _, chk = ctx.carrier_checks(silence_plus(d0_file(ctx, rec, t, f)), silence_plus(stem))
                checks[str(f)] = {k: chk.get(k) for k in ("why", "activity", "placement_ms")}
            f0, f2 = checks["0"]["why"], checks["2"]["why"]
        r = RB.fold_choice(clean, clean_di, f0, f2)
        if checks:
            r["d0_checks"] = checks
        if r["flag"]:
            want = RB.PREVIEW_FOLD0_FAIL.get(t)
            got = ((checks.get("0") or {}).get("activity") or {}).get("A")
            if want is None or not isinstance(got, (int, float)) or abs(got - want) > RB.ACTIVITY_TOL + 1e-9:
                mism.append(f"{t}: flagged with fold 0's half-A activity {got}; the review's {want}")
        songs[t] = r
    doc = {"schema": RB.SCHEMAS["folds"], "rule": RB.FOLD_RULE, "leak_sha256": RB.D0_HASHES["leak.json"],
           "d0_record_sha256": RB.D0_HASHES["record.json"], "songs": songs, "status": status}
    doc["counts"] = RB.fold_counts(doc)
    flagged = sorted(t for t, r in songs.items() if r["flag"])
    if sorted(RB.PREVIEW_FOLD0_FAIL) != flagged:
        mism.append(f"flagged {flagged}; the review's {sorted(RB.PREVIEW_FOLD0_FAIL)}")
    if doc["counts"] != RB.FOLD_COUNTS:
        mism.append(f"counts {doc['counts']}; declared {RB.FOLD_COUNTS}")
    why = RB.folds_refusal(doc, order)
    if why:
        raise SystemExit(why)
    if mism:
        write_stop(ctx, RB.STOP_REASONS[0], {"folds": mism}, "folds")
    doc["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    save_once(out, doc)
    return doc, B.file_sha(out)


# --- rebuild-di (the demucs venv) --------------------------------------------------------------------------------------------

def do_rebuild_di(ctx):
    """Every live built song's rebuilt DI (CPU forward passes, zero renders), each written once, then rebuild.json.
    -> (record, sha256)."""
    import numpy as np

    from learn import scratch_search as SS

    require_no_stop(ctx.data)
    ctx.code_check()                                       # the code review's fix 2: the run's own frozen commit
    out = rebuild_json(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the rebuilds are written once")
    order, _ = live(ctx)
    folds, fsha = folds_checked(ctx, order)
    rec = {s["tag"]: s for s in d0_checked(ctx, "record.json")["songs"] if s.get("which") == "board"}
    if any(di_path(t, ctx.data).exists() for t in order):
        raise SystemExit("a rebuilt DI exists already: they are written once")
    for f in sorted({folds["songs"][t]["fold"] for t in order}):   # every refusal before the first write
        net_checked(f, ctx.data)
    average_checked(ctx.data)
    d0s = {t: d0_file(ctx, rec, t, folds["songs"][t]["fold"]) for t in order}
    songs = {}
    for t in order:
        ctx.disk_guard()
        f = folds["songs"][t]["fold"]
        stem, wsha = stem_of(t, ctx)
        if wsha != rec[t].get("stem_npz_sha256"):
            raise SystemExit(f"{t}: brd-model's window is not the one D0 rebuilt")
        t0 = time.time()
        x = np.asarray(ctx.recipe(f, stem), np.float64)
        secs = time.time() - t0
        if len(x) != len(stem) or not np.isfinite(x).all():
            raise SystemExit(f"{t}: the rebuild is not finite or not the stem's length")
        p = di_path(t, ctx.data)
        p.parent.mkdir(parents=True, exist_ok=True)
        np.save(p, x)
        d0 = d0s[t]
        songs[t] = {"fold": f, "net_sha256": RB.NETS[f], "window_sha256": wsha, "stem_sha256": SS.npy_sha(stem),
                    "di_sha256": B.file_sha(p), "samples": int(len(x)), "seconds": round(secs, 3),
                    "d0_file_sha256": B.file_sha(d0_dir(ctx.data) / "board" / t / RB.D0_FILES[f]),
                    "max_abs_diff_d0": float(np.max(np.abs(x - np.asarray(d0, np.float64))))}
        ctx.log(f"{t}: fold {f}; {secs:.3f} s; largest difference from D0's file {songs[t]['max_abs_diff_d0']:.3g}")
    versions = getattr(ctx._recipe, "versions", None)
    doc = {"schema": RB.SCHEMAS["rebuild"], "commit": ctx.commit(), "folds_sha256": fsha, "recipe": RB.RECIPE_RULE,
           "nets": {str(k): v for k, v in RB.NETS.items()}, "average_sha256": RB.AVERAGE_SHA,
           "versions": versions, "songs": songs, "max_abs_diff_d0": max(s["max_abs_diff_d0"] for s in songs.values()),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


# --- carriers (the gate, amendment 2) -------------------------------------------------------------------------------------------

def balance_offset_db(x):
    """(numpy.) O5's beside figure on an array the board's levelling step (`song_bank.measure`) has already treated:
    the carrier out of `carrier_checks`, or a stored true DI (levelled at the build). It is not levelled again (a second
    pass pulls it back onto the average and hides the residual: the code review's fix 1). The in-band (80 Hz to 10 kHz)
    rms in dB of the 1/6-octave smoothed spectrum less fold 2's average, each with its in-band mean removed."""
    import numpy as np

    from learn import confirm_run as CR
    from learn import di_robustness as DR

    y = np.asarray(x, np.float64)                          # already levelled: never measured twice
    own, avg = DR.smoothed_spectrum(y), np.load(CR.AVERAGE)
    f = np.fft.rfftfreq(DR.N_FFT, 1 / DR.SR)
    m = (f >= 80) & (f <= 10000)
    d = (own[m] - own[m].mean()) - (avg[m] - avg[m].mean())
    return float(np.sqrt(np.mean(d ** 2)))


def do_carriers(ctx, offsets=True):
    """The carriers (zero renders), once: each checked by the board's carrier rule and against the review's preview;
    a stop writes stop.json and nothing else. -> (record, sha256)."""
    import numpy as np

    from learn import scratch_search as SS

    require_no_stop(ctx.data)
    ctx.code_check()                                       # the code review's fix 2: the run's own frozen commit
    out = carriers_json(ctx.data)
    if out.exists():
        raise SystemExit(f"{out} exists: the carriers are written once")
    order, status = live(ctx)
    folds, fsha = folds_checked(ctx, order)
    rb = read_json(rebuild_json(ctx.data))
    if rb is None or rb.get("folds_sha256") != fsha or sorted(rb["songs"]) != sorted(order):
        raise SystemExit("rebuild.json is missing, or not made from these folds and songs (`rebuild-di` first)")
    cars, rows = {}, {}
    for t in order:
        r = rb["songs"][t]
        if B.file_sha(di_path(t, ctx.data)) != r["di_sha256"]:
            raise SystemExit(f"{t}: the rebuilt DI is not the one rebuild.json names")
        stem, wsha = stem_of(t, ctx)
        if wsha != r["window_sha256"]:
            raise SystemExit(f"{t}: brd-model's window is not the one rebuilt")
        car, chk = ctx.carrier_checks(silence_plus(np.load(di_path(t, ctx.data))), silence_plus(stem))
        cars[t] = car
        rows[t] = {"fold": r["fold"], "flag": folds["songs"][t]["flag"], "status": status[t],
                   "check": {k: chk.get(k) for k in ("why", "finite", "samples", "activity", "placement_ms")},
                   "preview": RB.preview_problems(t, chk),
                   "carrier_sha256": None if car is None else SS.npy_sha(car),
                   "carrier_offset_db": balance_offset_db(car) if (offsets and car is not None) else None}
    stop = RB.carrier_stop({t: r["check"] for t, r in rows.items()}, status)
    doc = {"schema": RB.SCHEMAS["carriers"], "commit": ctx.commit(), "folds_sha256": fsha,
           "rebuild_sha256": B.file_sha(rebuild_json(ctx.data)), "songs": rows,
           "fallbacks": sorted(t for t, c in cars.items() if c is None), "stop": stop,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    if stop:                                              # nothing kept but the stop: a named rerun starts clean
        write_stop(ctx, stop["reason"], {**stop["numbers"], "checks": {t: r["check"] for t, r in rows.items()},
                                         "folds": {t: r["fold"] for t, r in rows.items()}}, "carriers")
    for t, car in cars.items():
        if car is not None:
            p = carrier_path(t, ctx.data)
            if p.exists():
                raise SystemExit(f"{p} exists: never overwritten")
            p.parent.mkdir(parents=True, exist_ok=True)
            np.save(p, np.asarray(car, np.float32))
            if SS.npy_sha(np.load(p)) != rows[t]["carrier_sha256"]:
                raise SystemExit(f"{t}: the stored carrier is not the checked one")
    save_once(out, doc)
    return doc, B.file_sha(out)


# --- the plan ---------------------------------------------------------------------------------------------------------------

def declaration_refusal(led):
    """(Pure.) Why the run may not be planned from origin/board's ledger entry, or None: phase_board_rebuild must be
    there and hold the code's declaration."""
    d = (led or {}).get(RB.KEY_REBUILD)
    if not isinstance(d, dict):
        return f"{B.BOARD_REF} has no {RB.KEY_REBUILD}: the declaration first"
    diff = sorted(k for k, v in RB.rebuild_declaration().items() if d.get(k) != v)
    if diff:
        return f"{RB.KEY_REBUILD} on {B.BOARD_REF} is not the code's declaration ({diff})"
    return None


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
    if B.entry_dir(RB.REBUILD, ctx.root).exists():
        raise SystemExit(f"{RB.REBUILD} exists on the board: an entry is never overwritten")
    order, status = live(ctx)
    board = ctx.load_board()
    e, docs = BSR.model_entry(ctx)
    mplan = json.loads((B._r(ctx.root) / "model" / "plan.json").read_text())
    folds, fsha = folds_checked(ctx, order)
    rb = read_json(rebuild_json(ctx.data))
    cj = read_json(carriers_json(ctx.data))
    if rb is None or cj is None:
        raise SystemExit("rebuild.json or carriers.json is missing (`rebuild-di`, then `carriers`)")
    rsha, csha = B.file_sha(rebuild_json(ctx.data)), B.file_sha(carriers_json(ctx.data))
    if rb.get("folds_sha256") != fsha or cj.get("folds_sha256") != fsha or cj.get("rebuild_sha256") != rsha:
        raise SystemExit("folds.json, rebuild.json and carriers.json are not one chain")
    if cj.get("stop"):
        raise SystemExit(f"the carriers stopped the run: {cj['stop']['reason']}")
    if rb.get("commit") != ctx.commit() or cj.get("commit") != ctx.commit():   # the code review's fix 2
        raise SystemExit("rebuild.json or carriers.json was made at another commit than the plan's")
    for name in RB.D0_HASHES:
        d0_checked(ctx, name)
    for f in sorted({r["fold"] for r in folds["songs"].values()}):
        net_checked(f, ctx.data)
    average_checked(ctx.data)
    songs = {}
    for t in order:
        if t not in docs:
            raise SystemExit(f"{t}: brd-model holds no preset for a live built song")
        doc = docs[t]
        folder = BSR.model_folder(t, ctx.root)
        why = BSR.folder_refusal(t, doc, read_json(folder / "run.json"), mplan, B.file_sha(folder / "model.xml"))
        if why:
            raise SystemExit(why)
        inp = B.entry_inputs(board, t, ctx.root)
        stem, wsha = stem_of(t, ctx)
        r, c = rb["songs"][t], cj["songs"][t]
        if B.file_sha(di_path(t, ctx.data)) != r["di_sha256"] or wsha != r["window_sha256"]:
            raise SystemExit(f"{t}: the rebuilt DI or brd-model's window changed since rebuild-di")
        car = None
        if c["carrier_sha256"] is not None:
            if SS.npy_sha(np.load(carrier_path(t, ctx.data))) != c["carrier_sha256"]:
                raise SystemExit(f"{t}: the stored carrier is not the checked one")
            car = {"sha256": c["carrier_sha256"], "check": c["check"]}
        songs[t] = {"status": status[t], "inputs": {k: v for k, v in inp.items() if k != "song"},
                    "cls": mplan["songs"][t]["cls"], "amp": doc["amp"], "select": doc["select"],
                    "start_sha256": e["presets"][t],
                    "files": {"window.npz": wsha, "model.xml": B.file_sha(folder / "model.xml"),
                              "run.json": B.file_sha(folder / "run.json")},
                    "stem_sha256": SS.npy_sha(stem), "fold": r["fold"], "flag": folds["songs"][t]["flag"],
                    "why": folds["songs"][t].get("why"), "di_sha256": r["di_sha256"], "carrier": car,
                    "fallback": None if car else RB.FALLBACK_REASONS[0]}
    first = [t for t in order if status[t] == "open" and songs[t]["carrier"]][:FIRST]
    plan = {"schema": RB.SCHEMAS["plan"], "plan": PLAN_DOC, "commit": ctx.commit(), "search_rule": RB.SEARCH_RULE,
            "budgets": {"step1": RB.SEARCH_RULE["step1"], "rooms": RB.SEARCH_RULE["rooms"],
                        "mics_eq": RB.SEARCH_RULE["mics_eq"]},
            "tolerance": SS.START_TOL, "lag": RB.LAG, "lag_flag_samples": RB.LAG_FLAG_SAMPLES, "half": B.SEARCH_HALF,
            "order": order, "first": first, "songs": songs, "fallback_rule": RB.FALLBACK_RULE,
            "inputs": {"folds": fsha, "rebuild": rsha, "carriers": csha, "d0": RB.D0_HASHES,
                       "nets": {str(k): v for k, v in RB.NETS.items()}, "average": RB.AVERAGE_SHA,
                       "model_plan": B.file_sha(B._r(ctx.root) / "model" / "plan.json"),
                       "model_entry": B.file_sha(B.entry_json(B.MODEL, ctx.root))},
            "versions": rb.get("versions"), "time": time.strftime("%Y-%m-%d %H:%M:%S"),
            "ledger": f"{B.LEDGER_ID} {RB.KEY_PLAN}"}
    save_once(out, plan)
    return plan, B.file_sha(out)


def require_plan_seal(ctx):
    """Refuse unless origin/board's `phase_board_rebuild_plan` names plan.json's sha256. -> (plan, sha)."""
    p = plan_path(ctx.data)
    if not p.exists():
        raise SystemExit(f"{p}: no run plan (`plan` first)")
    sha = B.file_sha(p)
    why = B.seal_refusal(ctx.ledger(), RB.KEY_PLAN, sha)
    if why:
        raise SystemExit(why)
    plan = json.loads(p.read_text())
    plan["sha256"] = sha
    return plan, sha


# --- the search -------------------------------------------------------------------------------------------------------------

def song_inputs(ctx, t, plan):
    """One song's search inputs, every hash checked against plan.json: (part, carrier, the blanked stem, brd-model's
    preset doc, the stem). Reads `entry_inputs`, brd-model's sealed preset and run folder, the stored carrier."""
    import numpy as np

    from learn import board_ceil as BCE
    from learn import scratch_search as SS

    sr = plan["songs"][t]
    if not sr.get("carrier"):
        raise SystemExit(f"{t}: no carrier (a fallback): not searched")
    board = ctx.load_board()
    inp = B.entry_inputs(board, t, ctx.root)
    if {k: v for k, v in inp.items() if k != "song"} != sr["inputs"]:
        raise SystemExit(f"{t}: entry_inputs changed since the plan")
    e, docs = BSR.model_entry(ctx)
    if e["presets"][t] != sr["start_sha256"]:
        raise SystemExit(f"{t}: brd-model's sealed preset is not the plan's start")
    folder = BSR.model_folder(t, ctx.root)
    for name, rel in (("window.npz", "work/window.npz"), ("model.xml", "model.xml"), ("run.json", "run.json")):
        if B.file_sha(folder / rel) != sr["files"][name]:
            raise SystemExit(f"{t}: brd-model's {name} is not the plan's")
    stem, _ = stem_of(t, ctx)
    if SS.npy_sha(stem) != sr["stem_sha256"]:
        raise SystemExit(f"{t}: the stem is not the plan's")
    x32 = np.load(carrier_path(t, ctx.data)).astype(np.float32)
    if SS.npy_sha(x32) != sr["carrier"]["sha256"]:
        raise SystemExit(f"{t}: the carrier is not the plan's")
    ref = BCE.blank_truth(stem)                              # the stem, blanked outside half A (the name is brd-ceil's)
    why = BCE.blank_refusal(ref)
    if why:
        raise SystemExit(f"{t}: {why}")
    return {"pkey": t, "amp": sr["amp"], "select": sr["select"]}, x32, ref, docs[t], stem


def start_reference(ctx, t, plan, part, x32, judge, start, stem, path=None):
    """The song's start reference (2 renders), written once: the first evaluation step 1 asks for, rendered in its own
    fresh primed process through the carrier and judged as the search judges; beside it the lag estimate of the stem
    against that render (`estimate_lag`; recorded, never used). path: start.json's place (default this run's
    `start_path`; brd-rebuild-2's run passes its own). -> (value, renders used, lag estimate or None)."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import local_objective as LO
    from learn import pretrain_set as PS
    from learn import scratch_search as SS

    path = start_path(t, ctx.data) if path is None else pathlib.Path(path)
    sha = SS.npy_sha(x32)
    if path.exists():
        rec = json.loads(path.read_text())
        if rec["input_sha256"] != sha or rec["plan_sha256"] != plan["sha256"]:
            raise SystemExit(f"{t}: start.json was made for another carrier or plan")
        return rec["value"], 0, rec.get("lag_estimate")
    xs = BSR.first_evaluation(start, part["amp"])
    if xs != LO.tdict(LO.sdict(start)):
        raise SystemExit(f"{t}: the first evaluation is not the priming sx1(start)")
    y = np.asarray(AM.fresh_render(ctx.renderer(), x32, part["select"], xs, xs), np.float64)
    v, pk, rsha = judge(y, xs)
    trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
    lag, err = None, None
    try:
        from analysis.aligned import estimate_lag

        lag = int(estimate_lag(np.asarray(stem, np.float64), [y[trim[0]:trim[1]]]))
    except Exception as ex:                       # noqa: BLE001  (beside only: an estimate that refuses is flagged)
        err = repr(ex)[:300]
    save_once(path, {"tag": t, "plan_sha256": plan["sha256"], "input_sha256": sha, "value": v, "peak_dbfs": pk,
                     "render_sha256": rsha, "renders": 2, "lag_estimate": lag, "lag_error": err,
                     "lag_flagged": RB.lag_flag(lag), "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    return v, 2, lag


def search_song(ctx, t, plan, out):
    """One song's search (renders), its record written once to `out`: brd-ceil's staging (`board_search_run.stage`
    with the J0 judge) through the song's carrier, against its blanked stem, from brd-model's preset, lag 0, START_TOL,
    budget 200. The record's `renders` are the staging's; the start reference's are `start_renders`. -> the record."""
    from learn import scratch_search as SS

    part, x32, ref, start_doc, stem = song_inputs(ctx, t, plan)
    sr = plan["songs"][t]
    base = {"schema": RB.SCHEMAS["run"], "tag": t, "plan_sha256": plan["sha256"], "carrier_sha256": SS.npy_sha(x32),
            "fold": sr["fold"], "flag": sr["flag"], "lag": RB.LAG}
    form, start, bad = BSR.choose_start(start_doc["settings"], part["amp"])
    if form is None:
        rec = {**base, "part": t, "refused": {"start_changes_what_sounds": bad}, "renders": 0, "start_renders": 0}
        save_once(out, rec)
        return rec
    judge = BSR.j0_judge(x32, ref, RB.LAG, B.SEARCH_HALF)
    sref, used, lag = start_reference(ctx, t, plan, part, x32, judge, start, stem)
    rec = BSR.stage(part, x32, judge, ctx.renderer(), ctx.lists(), start, sref, SS.START_TOL, log=ctx.log,
                    budget=SS.BUDGET)
    rec = {**base, **rec, "start_form": form, "start_form_changes": bad, "start_renders": used, "lag_estimate": lag,
           "lag_flagged": RB.lag_flag(lag)}
    save_once(out, rec)
    return rec


def record_of(ctx, t):
    """A song's record in force (`board_search_run.chosen_record`). -> (record or None, "first" | "rerun")."""
    return BSR.chosen_record(read_json(search_path(t, ctx.data)), read_json(rerun_path(t, ctx.data)))


def refusal_reason(rec):
    """(Pure.) A song record's fallback reason (`board_rebuild.FALLBACK_REASONS`), or None when it searched."""
    ref = (rec or {}).get("refused") or {}
    for k, why in REFUSED_KEYS.items():
        if k in ref:
            return why
    if ref:
        raise SystemExit(f"an unknown refusal {sorted(ref)}: for the orchestrator")
    return None


def first_lag_stop(ctx, plan):
    """The first-two lag check (O3, amendment 4): a first song whose start's lag estimate is beyond +-96 samples (or
    refused) writes stop.json. Songs not yet started are skipped."""
    bad = {}
    for t in plan["first"]:
        s = read_json(start_path(t, ctx.data))
        if s is not None and RB.lag_flag(s.get("lag_estimate")):
            bad[t] = {"lag_estimate": s.get("lag_estimate"), "lag_error": s.get("lag_error")}
    if bad:
        write_stop(ctx, RB.STOP_REASONS[2], bad, "search --first 2")


def mine(order, shard):
    k, n = shard
    return [t for j, t in enumerate(order) if j % n == k]


def do_search(ctx, shard=(0, 1), first=0, rerun=False):
    """One shard of the searches (renders); each record written once. -> (renders, refused tags)."""
    plan, _ = require_plan_seal(ctx)
    ctx.code_check(plan)
    require_no_stop(ctx.data)
    todo = mine(plan["order"], shard)
    if first:
        todo = [t for t in plan["first"] if t in todo][:first]
    elif not rerun:
        recs = {t: record_of(ctx, t)[0] for t in plan["first"]}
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
        out = search_path(t, ctx.data)
        if rerun:
            main = read_json(out)
            if main is None or not main.get("refused") or rerun_path(t, ctx.data).exists():
                continue
            out = rerun_path(t, ctx.data)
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


# --- the entry ----------------------------------------------------------------------------------------------------------------

def moved(answer, start):
    """(Pure.) How many controls the answer holds at another value than brd-model's preset (beside)."""
    keys = set(answer) | set(start)
    return sum(1 for k in keys if str(answer.get(k)) != str(start.get(k)))


def do_answers(ctx):
    """brd-rebuild's entry (zero renders), written once. -> (entry, entry.json's sha256, report)."""
    plan, plan_sha = require_plan_seal(ctx)
    ctx.code_check(plan)
    require_no_stop(ctx.data)
    if answers_path(ctx.data).exists():
        raise SystemExit(f"{answers_path(ctx.data)} exists: the answers are written once")
    board = ctx.load_board()
    order, status = live(ctx)
    if sorted(order) != sorted(plan["songs"]):
        raise SystemExit("the board's live built songs are not the plan's")
    e, docs_model = BSR.model_entry(ctx)
    docs, fallbacks, report, total = {}, {}, {}, 0
    for t in order:
        sr = plan["songs"][t]
        if e["presets"][t] != sr["start_sha256"]:
            raise SystemExit(f"{t}: brd-model's sealed preset is not the plan's start")
        start = docs_model[t]
        rec, how = (None, None)
        if sr.get("carrier"):
            rec, how = record_of(ctx, t)
            if rec is None:
                raise SystemExit(f"{t}: not searched")
            if rec.get("plan_sha256") != plan_sha:
                raise SystemExit(f"{t}: searched under another plan")
            why = refusal_reason(rec)
            if why and how == "first" and any(k in rec["refused"] for k in TECHNICAL):
                raise SystemExit(f"{t}: a technical refusal not yet rerun once: `search --rerun` first")
        else:
            why = sr["fallback"]
        if why:
            fallbacks[t] = RB.fallback_record(why, sr["start_sha256"])
            docs[t] = B.preset_doc(start["select"], start["settings"])
        else:
            docs[t] = B.preset_doc(rec["answer"]["select"], rec["answer"]["settings"])
        on = B.time_effects_on(docs[t]["settings"])
        if on:
            raise SystemExit(f"{t}: time effects on {on}: stop, for the orchestrator")
        n = int((rec or {}).get("renders") or 0) + int((rec or {}).get("start_renders") or 0)
        total += n
        report[t] = {"status": status[t], "record": how, "fallback": (fallbacks.get(t) or {}).get("reason"),
                     "fold": sr["fold"], "flag": sr["flag"], "staging_fallback": (rec or {}).get("fallback"),
                     "renders": n, "start_value": (((rec or {}).get("step1") or {}).get("start") or {}).get("value"),
                     "start_ref": (((rec or {}).get("step1") or {}).get("start") or {}).get("ref_value"),
                     "final": ((rec or {}).get("final_fresh") or {}).get("value"),
                     "checkpoints": {c: (v or {}).get("value") for c, v in ((rec or {}).get("checkpoints") or {}).items()},
                     "lag_estimate": (rec or {}).get("lag_estimate"), "lag_flagged": (rec or {}).get("lag_flagged"),
                     "moved": moved(docs[t]["settings"], start["settings"])}
    stop = RB.entry_stop(fallbacks, status)
    if stop:
        write_stop(ctx, stop["reason"], stop["numbers"], "answers")
    entry, _ = B.write_entry(RB.REBUILD, docs, ABOUT, plan["commit"], RB.SCOPE, True, board, ctx.root,
                             rebuilds_di=RB.RECIPE)
    full = {**entry, "fallbacks": {t: fallbacks[t] for t in sorted(fallbacks)},
            "flagged": {t: plan["songs"][t]["why"] for t in order if plan["songs"][t]["flag"]},
            "folds": {t: plan["songs"][t]["fold"] for t in order},
            "lag_samples": {t: report[t]["lag_estimate"] for t in order}}
    why = B.entry_refusal(full, board)
    if why:
        raise SystemExit(f"the entry with its beside fields: {why}")
    B.entry_json(RB.REBUILD, ctx.root).write_text(json.dumps(full, indent=1) + "\n")
    sha = B.file_sha(B.entry_json(RB.REBUILD, ctx.root))
    rep = {"schema": RB.SCHEMAS["run"], "plan_sha256": plan_sha, "songs": report, "renders": total,
           "fallbacks": len(fallbacks), "searched": len(order) - len(fallbacks),
           "presets_sha256": full["presets_sha256"], "entry_sha256": sha, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(answers_path(ctx.data), rep)
    return full, sha, rep


# --- the command line --------------------------------------------------------------------------------------------------------

def _ctx(args):
    return Ctx(data=args.data_dir, log=lambda m: print(m, flush=True))


def cmd_folds(args):
    doc, sha = do_folds(_ctx(args))
    print(f"BOARD-REBUILD FOLDS DONE: {doc['counts']}; folds.json sha256 {sha} (private; its hash goes into "
          f"{RB.KEY_PLAN} with the plan)")


def cmd_rebuild_di(args):
    doc, sha = do_rebuild_di(_ctx(args))
    print(f"BOARD-REBUILD REBUILD-DI DONE: {len(doc['songs'])} songs, torch {(doc['versions'] or {}).get('torch')}, "
          f"largest difference from D0's files {doc['max_abs_diff_d0']:.3g}; rebuild.json sha256 {sha}")


def cmd_carriers(args):
    doc, sha = do_carriers(_ctx(args))
    print(f"BOARD-REBUILD CARRIERS DONE: {len(doc['songs'])} songs, the preview matched, fallbacks {doc['fallbacks']}; "
          f"carriers.json sha256 {sha}")


def cmd_plan(args):
    plan, sha = do_plan(_ctx(args))
    for t in plan["order"]:
        r = plan["songs"][t]
        print(f"{t} {r['status']:5s} {r['cls']:6s} {r['amp']:5s} fold {r['fold']}{' FLAGGED' if r['flag'] else ''}"
              f"{' fallback: ' + r['fallback'] if r['fallback'] else ''}")
    print(f"BOARD-REBUILD PLAN DONE: {len(plan['songs'])} songs, first {plan['first']}; for {RB.KEY_PLAN}: sha256 {sha}, "
          f"commit {plan['commit']}")


def cmd_search(args):
    n, refused = do_search(_ctx(args), args.shard, args.first, args.rerun)
    if args.first:
        from learn import pretrain_set as PS

        print(f"FIRST-{args.first} CHECK: free disk {PS.free_gb():.1f} GB (decimal); refused {refused}", flush=True)
    print(f"BOARD-REBUILD SEARCH DONE {args.shard[0]}/{args.shard[1]}: {n} renders; refused {refused}", flush=True)


def cmd_answers(args):
    full, sha, rep = do_answers(_ctx(args))
    print(f"BOARD-REBUILD ANSWERS: {len(full['presets'])} presets ({rep['searched']} searched, {rep['fallbacks']} "
          f"fallbacks {sorted(full['fallbacks'])}), {rep['renders']} renders; for {RB.KEY_ENTRY}: presets_sha256 "
          f"{full['presets_sha256']}, sha256 {sha} (entry.json, with its beside fields), plan_sha256 {rep['plan_sha256']}")


def main(argv=None):
    from learn import board_build as BB

    ap = argparse.ArgumentParser(prog="learn.board_rebuild_run", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("folds", cmd_folds), ("rebuild-di", cmd_rebuild_di), ("carriers", cmd_carriers),
                     ("plan", cmd_plan), ("search", cmd_search), ("answers", cmd_answers)):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(B.DATA))
        if name == "search":
            p.add_argument("--shard", type=BB.shard, default=(0, 1))
            p.add_argument("--first", type=int, default=0)
            p.add_argument("--rerun", action="store_true")
        p.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
