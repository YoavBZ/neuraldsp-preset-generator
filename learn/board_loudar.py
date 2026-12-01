"""The board's real-song carriers: LOUDAR on each staged separated guitar (`docs/board-plan.md`, T3; ledger `board`
`phase_board_model`, the carrier rule `board.CARRIER_RULE`).

Runs in `~/ndsp-presets/tools/loudar-venv` on the CPU and imports nothing from this project but `loudar_run` (the
route-3 runner, imported, never edited); every board constant it needs is copied here and a test holds each copy equal
to `learn/board.py`'s.

    $LV learn/board_loudar.py plan --data-dir ~/ndsp-presets                   # zero runs: the jobs, their seeds
    $LV learn/board_loudar.py run --data-dir ~/ndsp-presets [--recipe loudar-xlance|loudar-moises|all] \\
        [--models ~/ndsp-presets/tools/codec-models] [--code ~/ndsp-presets/tools/loudar]

One job a staged candidate and recipe: `<board>/real-v2/<tag>/<cand>/<recipe>/guitar_in.npy` (the separated guitar with
the DI section's 0.25-s lead-in, 492,000 samples at 48 kHz; its sha256 the one `source.json` names) goes once through
LOUDAR as released (`GuitarFx-175000.pt`, the released setting, CPU, 4 threads; `loudar_run.build`, `run_clip`) with the
seeds `loudar_run.seeds(LOUDAR_SEED_SLOT, j)`, j the candidate's index in the sorted `<tag>/<cand>` keys of
excerpts.json (the same seeds for both recipes of a candidate). It writes `loudar.npy` (float32, the input's length),
then `loudar.json` (written last: the resume marker) with the setting, the checkpoint and its sha256, the seeds, the
seconds, the input's and output's sha256 and whether the output is finite. A non-finite output is kept and recorded:
`board_build stage-real`'s carrier check drops that candidate (amendment 7); only a code error stops the run.

Before each job: the disk guard (the board's, `board.DISK_GUARD_GB`: 15 GB free since 2026-12-01; 31 GB before) and no render beside (`renders_running`: LOUDAR never runs beside a
render). A `loudar.npy` with no `loudar.json` (a crash inside a job) is never overwritten: it stops, for the
orchestrator to move aside.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

try:
    from learn import loudar_run as LR          # imported as a module of the project (the tests)
except ImportError:                             # run as a script from LOUDAR's venv: learn/ is sys.path[0]
    import loudar_run as LR                     # type: ignore[no-redef]

# --- copies of learn/board.py's constants (tests/test_board_loudar.py holds each equal) -----------------------------
SR = 48000
LEAD_IN_S = 0.25
SONG_SECONDS = 10.0
CARRIER_SAMPLES = 492000
RECIPES = ("loudar-xlance", "loudar-moises")    # board.REAL_CARRIERS
LOUDAR_CHECKPOINT = "GuitarFx-175000.pt"
LOUDAR_SETTING = "released"
LOUDAR_THREADS = 4
LOUDAR_SEED_SLOT = 0
DISK_GUARD_GB = 15.0                            # board.DISK_GUARD_GB (the board's guard; 15 GB since 2026-12-01)
REAL_V2 = "real-v2"
EXCERPTS = "excerpts.json"
SOURCE = "source.json"
INPUT, OUTPUT, RECORD = "guitar_in.npy", "loudar.npy", "loudar.json"
DATA = pathlib.Path("~/ndsp-presets").expanduser()
MODELS = DATA / "tools" / "codec-models"
CODE = DATA / "tools" / "loudar"
SCHEMA = "board-loudar-1"
# The processes LOUDAR (and the excerpt separation) never runs beside: plugin renders. The board's own render steps, the
# model path's render stage and its script, the self-built build, and the route-3 render modules (`ks_extend.RENDERS`).
RENDER_MARKERS = (r"-m learn\.board render\b", r"-m learn\.board_build build-built\b", r"-m learn\.board_model run\b",
                  r"\bmodel_preset\.py\b", r"-m learn\.product_path render\b", r"-m learn\.song_relabel (render-new|probe)\b",
                  r"-m learn\.ks_extend run\b")


# --- pure ------------------------------------------------------------------------------------------------------------

def _is_python(cmd):
    first = cmd.split(" ", 1)[0] if cmd else ""
    return "python" in os.path.basename(first).lower()


def renders_running(ps, own=()):
    """(Pure.) The render processes in `ps` ([(pid, command)]) other than `own`: a python running one of RENDER_MARKERS."""
    return [(p, c[:160]) for p, c in ps if p not in own and _is_python(c) and any(re.search(m, c) for m in RENDER_MARKERS)]


def candidate_keys(excerpts):
    """(Pure.) Every candidate of excerpts.json as "<tag>/<cand>", sorted: a key's index is its seed's j."""
    return sorted(f"{t}/{c['id']}" for t, s in (excerpts.get("songs") or {}).items() for c in s.get("candidates") or [])


def jobs(excerpts, staged, recipe="all"):
    """(Pure.) The LOUDAR jobs: one a staged (tag, cand, recipe), in key order, each with its seeds.
    staged: {(tag, cand, recipe): {"input": bool, "output": bool, "record": bool}}. -> [{"tag", "cand", "recipe", "j",
    "seeds", "state": "todo"|"done"|"partial"}]."""
    if recipe != "all" and recipe not in RECIPES:
        raise SystemExit(f"--recipe {recipe!r}: one of {RECIPES} or all")
    keys = candidate_keys(excerpts)
    out = []
    for j, k in enumerate(keys):
        t, c = k.split("/")
        for r in RECIPES:
            if recipe != "all" and r != recipe:
                continue
            st = staged.get((t, c, r))
            if not st or not st.get("input"):
                continue
            state = "done" if st.get("record") else ("partial" if st.get("output") else "todo")
            out.append({"tag": t, "cand": c, "recipe": r, "j": j, "seeds": LR.seeds(LOUDAR_SEED_SLOT, j), "state": state})
    return out


def input_refusal(source, sha, n, finite):
    """(Pure.) Why a staged guitar may not go to LOUDAR, or None: source.json's sha256 for guitar_in, CARRIER_SAMPLES
    samples, all finite."""
    want = ((source or {}).get("files") or {}).get("guitar_in")
    if want != sha:
        return "guitar_in.npy is not the file source.json names"
    if n != CARRIER_SAMPLES:
        return f"guitar_in.npy has {n} samples, not {CARRIER_SAMPLES}"
    if not finite:
        return "guitar_in.npy holds a non-finite sample"
    return None


# --- paths and files -------------------------------------------------------------------------------------------------

def board_root(data=None):
    return pathlib.Path(data or DATA).expanduser() / "board"


def recipe_dir(root, t, c, r):
    return pathlib.Path(root) / REAL_V2 / t / c / r


def file_sha(p):
    return LR.file_sha(p)


def staged_of(root, excerpts):
    out = {}
    for k in candidate_keys(excerpts):
        t, c = k.split("/")
        for r in RECIPES:
            d = recipe_dir(root, t, c, r)
            if (d / INPUT).exists():
                out[(t, c, r)] = {"input": True, "output": (d / OUTPUT).exists(), "record": (d / RECORD).exists()}
    return out


def load_excerpts(root):
    p = pathlib.Path(root) / REAL_V2 / EXCERPTS
    if not p.exists():
        raise SystemExit(f"{p}: run `learn.board_real excerpts` first")
    return json.loads(p.read_text()), file_sha(p)


def _ps():
    s = subprocess.run(["ps", "-axo", "pid=,command="], capture_output=True, text=True).stdout
    out = []
    for line in s.splitlines():
        pid, _, cmd = line.strip().partition(" ")
        if pid.isdigit():
            out.append((int(pid), cmd.strip()))
    return out


def guard():
    """The disk guard, and no render beside: SystemExit on either."""
    free = shutil.disk_usage(pathlib.Path.home()).free / 1e9
    if free < DISK_GUARD_GB:
        raise SystemExit(f"DISK GUARD: free disk {free:.1f} GB, below {DISK_GUARD_GB:.0f} GB")
    busy = renders_running(_ps(), {os.getpid(), os.getppid()})
    if busy:
        raise SystemExit(f"a render is running ({busy}): LOUDAR never runs beside a render")


# --- commands --------------------------------------------------------------------------------------------------------

def cmd_plan(a):
    root = board_root(a.data_dir)
    ex, sha = load_excerpts(root)
    js = jobs(ex, staged_of(root, ex), a.recipe)
    for x in js:
        print(f"{x['tag']} {x['cand']} {x['recipe']:14s} j={x['j']:2d} seeds {x['seeds']} {x['state']}")
    n = {s: sum(x["state"] == s for x in js) for s in ("todo", "done", "partial")}
    print(f"BOARD LOUDAR PLAN: {len(js)} jobs {n}; excerpts.json sha256 {sha}; zero runs")


def cmd_run(a):
    import numpy as np

    root = board_root(a.data_dir)
    ex, ex_sha = load_excerpts(root)
    js = jobs(ex, staged_of(root, ex), a.recipe)
    part = [x for x in js if x["state"] == "partial"]
    if part:
        raise SystemExit(f"{len(part)} jobs hold loudar.npy with no loudar.json ({part[0]['tag']} {part[0]['cand']} "
                         f"{part[0]['recipe']}): never overwritten; move them aside first")
    todo = [x for x in js if x["state"] == "todo"]
    print(f"BOARD LOUDAR: {len(todo)} jobs to run, {len(js) - len(todo)} done", flush=True)
    if not todo:
        return
    guard()
    manifest = json.loads((pathlib.Path(a.models).expanduser() / "manifest.json").read_text())
    m = LR.build(a.code, a.models, LOUDAR_SETTING, manifest)
    if m["checkpoint"].get("sha256") != LR.CHECKPOINT_SHA256 or LR.CHECKPOINT != LOUDAR_CHECKPOINT:
        raise SystemExit("the checkpoint is not the released GuitarFx-175000.pt")
    secs = []
    for x in todo:
        guard()
        d = recipe_dir(root, x["tag"], x["cand"], x["recipe"])
        src = json.loads((d / SOURCE).read_text())
        f = d / INPUT
        xin = np.load(f)
        why = input_refusal(src, file_sha(f), len(xin), bool(np.isfinite(xin).all()))
        if why:
            raise SystemExit(f"{x['tag']} {x['cand']} {x['recipe']}: {why}")
        if (d / OUTPUT).exists() or (d / RECORD).exists():
            raise SystemExit(f"{d}: LOUDAR's output exists: never overwritten")
        t0 = time.time()
        y, loss = LR.run_clip(m, xin, x["seeds"])
        secs.append(time.time() - t0)
        y = np.asarray(y, np.float32)
        np.save(d / OUTPUT, y)
        rec = {"schema": SCHEMA, "tag": x["tag"], "candidate": x["cand"], "recipe": x["recipe"], "j": x["j"],
               "seed_slot": LOUDAR_SEED_SLOT, "seeds": x["seeds"], "setting": LOUDAR_SETTING,
               "tester": LR.tester_args(LOUDAR_SETTING), "checkpoint": {"name": LR.CHECKPOINT, **m["checkpoint"]},
               "commit": LR.LOUDAR_COMMIT, "code_sha256": m["code_sha256"], "versions": LR.versions(),
               "threads": LR.THREADS, "device": "cpu", "env": {k: os.environ.get(k) for k in LR.ENV},
               "input_sha256": file_sha(f), "output_sha256": file_sha(d / OUTPUT), "samples": int(len(y)),
               "finite": bool(np.isfinite(y).all()), "operator_loss": loss, "seconds": secs[-1],
               "excerpts_sha256": ex_sha, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        (d / RECORD).write_text(json.dumps(rec, indent=1, default=float) + "\n")
        print(f"{len(secs)}/{len(todo)} {x['tag']} {x['cand']} {x['recipe']}: {secs[-1]:.0f} s"
              f"{'' if rec['finite'] else ' (NOT FINITE: stage-real drops it)'}", flush=True)
    print(f"BOARD LOUDAR RUN DONE: {len(secs)} runs, {sum(secs) / len(secs):.0f} s a run, {sum(secs):.0f} s in all",
          flush=True)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="board_loudar", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("plan", cmd_plan), ("run", cmd_run)):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        p.add_argument("--recipe", default="all", help=f"one of {RECIPES} or all")
        if name == "run":
            p.add_argument("--models", default=str(MODELS))
            p.add_argument("--code", default=str(CODE))
        p.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main(sys.argv[1:])
