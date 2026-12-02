"""brd-rebuild-2's trainer (T4d; `~/ndsp-presets/handover/2026-12-02/plans/rebuild-retrain-plan.md` 3.5, P5, P6, U2):
fine-tune C′ (October fold 0) on X-LANCE stem pairs, one net per held-out player group, then seal both nets.

    MSST=~/ndsp-presets/tools/msst-venv/bin/python          # the one training interpreter (torch 2.14)
    $MSST -m learn.direc_stem train --net stemfit-no1 --device cpu --data-dir ~/ndsp-presets
    $MSST -m learn.direc_stem train --net stemfit-no24 --device cpu --data-dir ~/ndsp-presets
    $MSST -m learn.direc_stem eval --net stemfit-no1 --device cpu --data-dir ~/ndsp-presets   # P6, diagnostic only
    $MSST -m learn.direc_stem nets --data-dir ~/ndsp-presets                                   # nets.json

The device is the CPU (ledger phase_board_retrain_trainer_cpu, the orchestrator's call after the smoke run: on real
batches the MPS gradient was off the CPU's beyond P5's limit; a CPU step measured as fast as October's MPS rate), with
6 torch threads. P5's two MPS-against-CPU checks are then recorded as not run; step 0 must still beat the input-as-DI
baseline. The CPU trainer waits until no render and no separation runs (it never trains beside them). `--device mps`
remains for the smoke root only, where P5's MPS checks run as declared.

The recipe is C′'s (`learn/direc.py`, imported, never edited): `direc.build_model()`'s architecture loaded from fold 0,
the loss `direc.training_loss` (100·L1 + MR-STFT, the STFT on the CPU whatever the device: the MPS gradient bug), the
input's tilt and bell, noise on half the batches, no imitated bleed, each 3-s crop at std 0.1. The target is the pair's
levelled DI window as stored (song_bank.measure: already at the average balance, so no re-EQ), on the DI's own timeline.
The kept net is the best validation step by the 0.2% rule, step 0 included, declared in train.json before the first step
and never chosen on board songs. Every number is U0's declaration (`learn/board_retrain.py`: TRAIN, KEEP_REL, EARLY,
STOPS, P5; ledger `phase_board_retrain`).

Files (board_retrain.LAYOUT, under <data>/learn/stem-pairs or the smoke root): reads data.json (U1's: every pair's stem
and target with their sha256, each checked on load) and leak.json; writes train/<net>/ (train.json, best.pt, last.pt,
step-NNNN.pt, eval.json, DONE), nets.json, and STOPPED.json on a coded stop (a P5 failure; a kept step 0 = BRDT-stopped,
R4). Output under learn/direc-sep/ or learn/rebuild-gap/ refuses, and fold0.pt's sha256 is checked before and after
(R7). On MPS (smoke root only), `train` and `eval` refuse while another MPS job runs (real_song_exam.mps_jobs, which
also sees this trainer, an msst venv python, so separations wait for it). Exit codes: 0 done; 2 a P5 stop or an early
stop (non-finite, DISK GUARD, a signal; with kept step 0 that is "stopped early before any gain", never R4, and `nets`
refuses it); 3 a finished run (cap, early stop, divergence) that kept step 0 (R4; review B's A2).

The smoke run (the review's amendment 3): `--smoke` reads and writes learn/stem-pairs-smoke; `--steps` and
`--val-every` exist there only; a kept step 0 there is flagged, not stopped, so the smoke can write nets.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pathlib
import signal
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board_retrain as T  # noqa: E402  (stdlib at import)

SR = 48000
CROP = int(T.TRAIN["crop_s"] * SR)  # C′'s training crop (direc.CROP), 144,000 samples
DATA = pathlib.Path(T.B.DATA).expanduser()

# --- the recipe: U0's declaration (board_retrain.TRAIN, KEEP_REL, EARLY, STOPS, P5) under module names tests can patch ---
NETS = T.NETS
START_PATH = T.START_NET                                       # under the data root; read only
START_SHA = T.START_SHA
PARAMS = 9783105                                               # direc.build_model() defaults (TRAIN["arch"])
BATCH = T.TRAIN["batch"]
LR, LR_END, WARMUP, CAP = T.TRAIN["lr_peak"], T.TRAIN["lr_end"], T.TRAIN["warmup_steps"], T.TRAIN["max_steps"]
WEIGHT_DECAY = 1e-5                                            # direc.fit's AdamW
CLIP_NORM = 5.0                                                # direc.fit's hand clip (clip_grad_norm_ is NaN on MPS)
VAL_EVERY, VAL_CROPS = T.TRAIN["val_every"], T.TRAIN["val_crops"]
GAIN = T.KEEP_REL                                              # the 0.2% rule
PATIENCE, MIN_STEPS = T.EARLY["patience"], T.EARLY["min_steps"]
LAST_EVERY, NUMBERED_EVERY = 250, 500                          # TRAIN["checkpoints"]
_NF, _DV = T.STOPS["nonfinite"], T.STOPS["divergence"]
STREAK, WINDOW, WINDOW_SHARE, MAX_RELOADS = _NF["run"], _NF["window"], _NF["share"], _NF["max_reloads"]
DIVERGE_FACTOR, DIVERGE_AFTER, DIVERGE_CHECKS = _DV["factor"], _DV["after_step"], _DV["checks"]
DISK_GUARD_GB = T.STOPS["disk"]["guard_gb"]
SEED = T.TRAIN["seed"]
VAL_SEED = T.TRAIN["val_seed"]                                 # its own stream: the training stream is untouched
VAL_TOL = T.P5["mps_cpu_val_rel"]                              # P5: step-0 validation, the device against the CPU
GRAD_REL_L2, GRAD_COS = T.P5["grad_rel_l2"], T.P5["grad_cos"]  # R2: the first batch's whole flattened gradient
KEPT_RULE = T.TRAIN["keep"]
SCHEMAS = {"train": T.SCHEMAS["train"], "nets": T.SCHEMAS["nets"], "eval": "stemfit-eval-1"}
TRAIN_DIR = "train"                                            # <pairs root>/train/<net>/ (board_retrain.LAYOUT)
TRAIN_DEVICE = T.TRAINER_CPU["device"]                         # the amendment phase_board_retrain_trainer_cpu: the CPU
THREADS = T.TRAINER_CPU["threads"]
P5_CPU_NOTE = ("not run: the trainer runs on the CPU (phase_board_retrain_trainer_cpu); the MPS-against-CPU checks do "
               "not apply there")
EXIT_STOPPED, EXIT_STEP0 = 2, 3                                # a coded stop; a kept step 0 (R4: BRDT-stopped)
# The cap is soft (ledger phase_board_retrain_soft_cap, the orchestrator applying the user's rule "no arbitrary predefined
# limits; follow the evidence"): past CAP a run goes on, at LR_END, until the early-stop rule ends it (or a real fault).
# CAP_HARD is the smoke root's --steps only.
CAP_HARD = False
CAP_RULE = T.SOFT_CAP["rule"]


# --- pure rules -----------------------------------------------------------------------------------------------------------

def lr_at(step):
    """(Pure.) The learning rate for optimiser step `step` (0-based): a linear warm-up to LR over WARMUP steps, then a
    cosine to LR_END at CAP (direc.fit's warm-up and cosine forms)."""
    if step < WARMUP:
        return LR * (step + 1) / WARMUP
    frac = min(1.0, (step - WARMUP) / max(1, CAP - WARMUP))
    return LR_END + 0.5 * (LR - LR_END) * (1 + math.cos(math.pi * frac))


def output_refusal(out, data=None):
    """(Pure.) R7: why `out` may not hold trainer output, or None. Anything under learn/direc-sep/ or learn/rebuild-gap/
    of the data root (or of the default root) refuses: C′'s only surviving copies live there."""
    for d in sorted({pathlib.Path(data or DATA).expanduser().resolve(), DATA.resolve()}):
        why = T.output_refusal(out, d)
        if why:
            return f"refused: {why} (R7: the trainer never writes there)"
    return None


def improved(value, best):
    """(Pure.) The 0.2% rule (board_retrain.keeps): `value` replaces `best` only when lower by more than GAIN of it."""
    return T.keeps(best, value, GAIN)


def early_stop(step, best_step):
    """(Pure.) No gain for PATIENCE steps, after at least MIN_STEPS."""
    return step >= MIN_STEPS and step - best_step >= PATIENCE


def diverged(curve):
    """(Pure.) Validation above DIVERGE_FACTOR × its step-0 value at DIVERGE_CHECKS checks in a row after step
    DIVERGE_AFTER. curve: [{"step", "val"}] in order, step 0 first."""
    if not curve or curve[0]["step"] != 0:
        return False
    v0 = curve[0]["val"]
    late = [c for c in curve if c["step"] > DIVERGE_AFTER]
    if len(late) < DIVERGE_CHECKS:
        return False
    return all((not math.isfinite(c["val"])) or c["val"] > DIVERGE_FACTOR * v0 for c in late[-DIVERGE_CHECKS:])


def kept(curve):
    """(Pure.) The declared kept step: the curve in order, a step kept only on a 0.2% gain over the best so far, step 0
    included. -> (step, val)."""
    best_step, best = curve[0]["step"], curve[0]["val"]
    for c in curve[1:]:
        if improved(c["val"], best):
            best_step, best = c["step"], c["val"]
    return best_step, best


class NonFinite:
    """Section 5's rule: a non-finite gradient skips the step; STREAK in a row, or more than WINDOW_SHARE of the last
    WINDOW steps, asks for a reload of the last good checkpoint with a fresh optimiser; after MAX_RELOADS reloads, the
    next such failure stops (direc.fit's form: "recoveries > 20" raised on the 21st)."""

    def __init__(self):
        self.streak, self.window, self.reloads, self.skipped = 0, [], 0, 0

    def see(self, finite):
        """-> "ok", "skip", "reload" or "stop"."""
        self.window.append(not finite)
        if len(self.window) > WINDOW:
            self.window.pop(0)
        scattered = len(self.window) == WINDOW and sum(self.window) > WINDOW_SHARE * WINDOW
        if finite and not scattered:
            self.streak = 0
            return "ok"
        if not finite:
            self.skipped += 1
            self.streak += 1
        if self.streak >= STREAK or scattered:       # direc.fit's rule: a scattered window forces the reload too
            self.streak, self.window = 0, []
            if self.reloads >= MAX_RELOADS:
                return "stop"
            self.reloads += 1
            return "reload"
        return "skip"


def grad_check(cpu, dev):
    """(Pure.) R2's P5 check of the whole flattened gradient (1-D arrays): the relative L2 error against the CPU's and
    the cosine. -> {"rel_l2", "cos", "pass"}."""
    import numpy as np

    a = np.asarray(cpu, np.float64).ravel()
    b = np.asarray(dev, np.float64).ravel()
    if not (np.isfinite(a).all() and np.isfinite(b).all()):
        return {"rel_l2": None, "cos": None, "pass": False}
    na, nb = float(np.linalg.norm(a)), float(np.linalg.norm(b))
    rel = float(np.linalg.norm(a - b) / (na + 1e-30))
    cos = float(a @ b / (na * nb + 1e-30))
    return {"rel_l2": rel, "cos": cos, "pass": T.grad_check(rel, cos, GRAD_REL_L2, GRAD_COS)}


def val_check(cpu, dev):
    """(Pure.) P5: the step-0 validation on the device within VAL_TOL of the CPU's."""
    rel = abs(dev - cpu) / abs(cpu) if cpu and math.isfinite(dev) else math.inf
    return {"cpu": cpu, "device": dev, "rel": rel, "pass": rel <= VAL_TOL}


def p5_refusal(p5):
    """(Pure.) P5's checks before training, or None: step 0 beats the input-as-DI baseline, and on a device other than
    the CPU its step-0 validation is within VAL_TOL of the CPU's (the gradient check runs on the first batch)."""
    if not p5.get("beats_input", {}).get("pass"):
        b = p5.get("beats_input", {})
        return f"step 0's validation {b.get('val')} does not beat the input-as-DI baseline {b.get('base')}"
    if "val0" in p5 and not p5["val0"]["pass"]:
        return f"step 0's validation on the device is {p5['val0']['rel']:.2e} off the CPU's (limit {VAL_TOL})"
    return None


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def state_sha(state):
    """sha256 over a state dict's names and tensor bytes (independent of the file's pickling)."""
    h = hashlib.sha256()
    for k in sorted(state):
        h.update(k.encode())
        h.update(state[k].detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()


def atomic_json(path, obj):
    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n")
    tmp.replace(path)


def atomic_save(state, path):
    """torch.save through a temporary file in the same folder, then a rename: a kill never leaves a torn file."""
    import torch

    path = pathlib.Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + f".{os.getpid()}.tmp")
    torch.save(state, tmp)
    tmp.replace(path)


def free_gb(path):
    import shutil

    p = pathlib.Path(path)
    while not p.exists():
        p = p.parent
    return shutil.disk_usage(p).free / 1e9


# --- batches -------------------------------------------------------------------------------------------------------------

def augment(x, rng, noise):
    """C′'s training-input augmentation (direc.fit's `make`, train branch) without the imitated bleed: a random tilt
    (±3 dB over ±3.3 octaves around 1 kHz) and bell (200 Hz-6 kHz, ±4 dB, 0.5 octave), zero-phase over the whole pair,
    then, when `noise` (drawn once a batch: the declaration's "noise on half the batches"), noise 45-75 dB under the
    input at C′'s level draw."""
    import numpy as np

    n = len(x)
    f = np.fft.rfftfreq(n, 1 / SR)
    lf = np.log2(np.maximum(f, 20) / 1000)
    tilt = rng.uniform(-3, 3) * np.clip(lf / 3.3, -1, 1)
    fc, gb = rng.uniform(np.log2(200), np.log2(6000)), rng.uniform(-4, 4)
    bell = gb * np.exp(-0.5 * ((np.log2(np.maximum(f, 20)) - fc) / 0.5) ** 2)
    x = np.fft.irfft(np.fft.rfft(x) * 10 ** ((tilt + bell) / 20), n).astype(np.float32)
    if noise:
        x = x + rng.standard_normal(n).astype(np.float32) * x.std() * 10 ** (-rng.uniform(45, 75) / 20)
    return x


def make_batch(pairs, idx, dev, rng=None, offsets=None):
    """(input, target) tensors (batch, 1, CROP) on `dev`. Training (`rng`): augmented, a random crop; validation
    (`offsets`): the fixed crop, unaugmented. Each crop at std 0.1, as C′ trained."""
    import numpy as np
    import torch

    xs, ys = [], []
    noise = rng is not None and rng.random() < 0.5
    for k, i in enumerate(idx):
        x, y = pairs.x(i), pairs.y(i)
        n = min(len(x), len(y))
        x, y = np.asarray(x[:n], np.float32), np.asarray(y[:n], np.float32)
        if rng is not None:
            x = augment(x, rng, noise)
            a = int(rng.integers(0, n - CROP))
        else:
            a = int(offsets[k])
        x, y = x[a:a + CROP], y[a:a + CROP]
        xs.append(x / (x.std() + 1e-9) * 0.1)
        ys.append(y / (y.std() + 1e-9) * 0.1)
    return (torch.tensor(np.stack(xs), device=dev).unsqueeze(1),
            torch.tensor(np.stack(ys), device=dev).unsqueeze(1))


def val_crops(pairs):
    """VAL_CROPS fixed (row, offset) crops of the validation rows, from their own seeded stream (VAL_SEED): rows drawn
    without replacement while there are enough, offsets uniform over each pair."""
    import numpy as np

    vr = np.random.default_rng(VAL_SEED)
    val = np.asarray(sorted(pairs.val))
    rows = vr.choice(val, VAL_CROPS, replace=len(val) < VAL_CROPS)
    offs = [int(vr.integers(0, pairs.length(int(i)) - CROP + 1)) for i in rows]
    return [int(i) for i in rows], offs


def validate(net, pairs, crops, dev):
    """C′'s validation measure on the fixed crops: the mean over batches of BATCH of 100·L1 + MR-STFT (the STFT on the
    CPU), with the input-as-DI baseline and dec.0's gate. -> {"val", "base", "gate"}."""
    import torch

    from learn import direc as D

    rows, offs = crops
    was = net.training
    net.eval()
    vl = base = 0.0
    nb = 0
    with torch.no_grad():
        for s in range(0, len(rows), BATCH):
            vx, vy = make_batch(pairs, rows[s:s + BATCH], dev, offsets=offs[s:s + BATCH])
            vp = net(vx)
            vl += float(100 * (vp - vy).abs().mean() + D.mrstft(vp.squeeze(1), vy.squeeze(1)))
            base += float(100 * (vx - vy).abs().mean() + D.mrstft(vx.squeeze(1), vy.squeeze(1)))
            nb += 1
        gate = D.gate_open(net, vx)
    net.train(was)
    return {"val": vl / nb, "base": base / nb, "gate": gate}


def flat_grad(net):
    import torch

    return torch.cat([(q.grad if q.grad is not None else torch.zeros_like(q)).detach().float().cpu().flatten()
                      for q in net.parameters()]).numpy()


# --- training ------------------------------------------------------------------------------------------------------------

DONE_REASONS = ("cap", "early stop", "divergence")      # a normal end: the kept step is the declared one
STOP_REASONS = ("non-finite", "DISK GUARD", "signal", "P5")


def start_checked(start):
    """The start file's sha256, or a refusal (R7: read only, pinned)."""
    got = sha256_file(start)
    if got != START_SHA:
        raise SystemExit(f"refused: {start} sha256 {got}, not October fold 0's {START_SHA}")
    return got


def run_train(pairs, out, device, start, data=None, extra=None, log=print, hook=None):
    """One net's fine-tune (plan 3.5; section 5's stop rules). `pairs`: the net's pairs (`Pairs`); `out`: its folder;
    `start`: fold0.pt (sha-checked before and after). Writes train.json (declared before step 0, rewritten at each
    validation), best.pt (step 0's weights first, then each 0.2% gain), last.pt every LAST_EVERY steps and
    step-NNNN.pt every NUMBERED_EVERY, all atomically, as plain state dicts that `direc.load_model` reads. SIGTERM and
    SIGINT save last.pt and return. `hook(step)`: tests only. -> the final record."""
    import numpy as np
    import torch

    from learn import direc as D

    out = pathlib.Path(out).expanduser()
    why = output_refusal(out, data)
    if why:
        raise SystemExit(why)
    rp = out / "train.json"
    if rp.exists():
        prev = json.loads(rp.read_text())
        raise SystemExit(f"refused: {rp} exists (status {prev.get('status')!r}); move the folder aside to train again")
    start = pathlib.Path(start).expanduser()
    sha_before = start_checked(start)
    overlap = set(map(int, pairs.train)) & set(map(int, pairs.val))
    if overlap:
        raise SystemExit(f"refused: {len(overlap)} validation rows are also training rows")
    if not len(pairs.train) or not len(pairs.val):
        raise SystemExit(f"refused: {len(pairs.train)} training rows, {len(pairs.val)} validation rows")
    small = len(pairs.train) < BATCH          # the smoke root's few pairs only: batches drawn with replacement

    torch.manual_seed(SEED)
    rng = np.random.default_rng(SEED)
    dev = torch.device(device)
    net = D.load_model(start, "cpu")
    n_par = sum(q.numel() for q in net.parameters())
    if n_par != PARAMS:
        raise SystemExit(f"refused: {n_par} parameters, not C′'s {PARAMS}")
    net = net.to(dev).train()
    crops = val_crops(pairs)
    rec = {"schema": SCHEMAS["train"], "net": pairs.net, "status": "running", "reason": None,
           "declared": {"kept": KEPT_RULE, "batch": BATCH, "lr": LR, "lr_end": LR_END, "warmup": WARMUP, "cap": CAP,
                        "cap_rule": "hard (the smoke root's --steps)" if CAP_HARD else
                        f"soft ({T.KEY_SOFT_CAP}): {CAP_RULE}",
                        "val_every": VAL_EVERY, "val_crops": VAL_CROPS, "gain": GAIN, "patience": PATIENCE,
                        "min_steps": MIN_STEPS, "seed": SEED, "val_seed": VAL_SEED, "clip": CLIP_NORM,
                        "weight_decay": WEIGHT_DECAY, "streak": STREAK, "window": [WINDOW, WINDOW_SHARE],
                        "max_reloads": MAX_RELOADS, "diverge": [DIVERGE_FACTOR, DIVERGE_AFTER, DIVERGE_CHECKS],
                        "disk_guard_gb": DISK_GUARD_GB, "loss": "direc.training_loss (default; MR-STFT on the CPU)",
                        "augment": "C′'s tilt and bell on every input; noise on half the batches (one draw a batch, "
                                   "C′'s level draw per input); no imitated bleed"},
           "start": {"path": str(start), "sha256_before": sha_before, "sha256_after": None},
           "data": dict(pairs.info), "rows": {"train": len(pairs.train), "val": len(pairs.val),
                                               "batches_with_replacement": small},
           "val_crops_sha256": hashlib.sha256(json.dumps(crops).encode()).hexdigest(),
           "device": str(dev), "torch": torch.__version__, "python": sys.executable, "pid": os.getpid(),
           "started": time.strftime("%Y-%m-%d %H:%M:%S"), "p5": {}, "curve": [], "kept_step": None,
           "files": {}, **(extra or {})}
    atomic_json(rp, rec)                                    # the kept rule is declared before the first step
    log(f"{pairs.net}: train {len(pairs.train)} val {len(pairs.val)} on {dev}; {n_par} parameters; start "
        f"{sha_before[:12]}")

    t0 = time.time()
    v = validate(net, pairs, crops, dev)
    rec["curve"].append({"step": 0, **v, "min": 0.0})
    if dev.type != "cpu":                                   # P5: the step-0 validation, the device against the CPU
        twin = D.load_model(start, "cpu").train()
        rec["p5"]["val0"] = val_check(validate(twin, pairs, crops, torch.device("cpu"))["val"], v["val"])
    else:
        rec["p5"]["mps_checks"] = P5_CPU_NOTE
    rec["p5"]["beats_input"] = {"val": v["val"], "base": v["base"], "pass": v["val"] < v["base"]}
    atomic_save(net.state_dict(), out / "best.pt")
    best_step, best = 0, v["val"]
    log(f"{pairs.net} step 0 val {v['val']:.3f} (input-as-DI {v['base']:.3f}) gate {v['gate']:.2f}"
        + (f"; CPU {rec['p5']['val0']['cpu']:.3f} (rel {rec['p5']['val0']['rel']:.2e})" if "val0" in rec["p5"] else ""))
    reason = None
    why = p5_refusal(rec["p5"])
    if why:
        log(f"{pairs.net}: P5 refused before training: {why}")
        rec["p5"]["refused"] = why
        reason = "P5"

    flag = {"sig": None}

    def on_signal(signum, _frame):
        flag["sig"] = signum

    old = {s: signal.signal(s, on_signal) for s in (signal.SIGTERM, signal.SIGINT)}

    def optimiser():
        return torch.optim.AdamW(net.parameters(), lr=LR, weight_decay=WEIGHT_DECAY)

    def save_last(step):
        atomic_save(net.state_dict(), out / "last.pt")
        rec["files"]["last"] = {"step": step}

    opt = optimiser()
    nf, step, loss = NonFinite(), 0, None
    grad_checked = dev.type == "cpu"
    try:
        while reason is None:
            if flag["sig"] is not None:
                reason = "signal"
                break
            if step >= CAP and CAP_HARD:          # the smoke's --steps only; the real cap is soft (SOFT_CAP)
                reason = "cap"
                break
            for g in opt.param_groups:
                g["lr"] = lr_at(step)
            idx = rng.choice(np.asarray(pairs.train), BATCH, replace=small)
            x, y = make_batch(pairs, idx, dev, rng=rng)
            p = net(x)
            loss = D.training_loss(p, y)
            opt.zero_grad()
            loss.backward()
            if not grad_checked:                            # P5 (R2): the first batch's gradient against the CPU's
                grad_checked = True
                twin = D.load_model(start, "cpu").train()
                D.training_loss(twin(x.cpu()), y.cpu()).backward()
                rec["p5"]["grad"] = grad_check(flat_grad(twin), flat_grad(net))
                g = rec["p5"]["grad"]
                log(f"{pairs.net} P5 gradient: rel L2 {g['rel_l2']}, cosine {g['cos']} -> "
                    f"{'pass' if g['pass'] else 'FAIL'}")
                del twin
                if not g["pass"]:
                    rec["p5"]["refused"] = (f"the first batch's gradient: relative L2 {g['rel_l2']} (limit "
                                            f"{GRAD_REL_L2}), cosine {g['cos']} (limit {GRAD_COS})")
                    reason = "P5"
                    break
            grads = [q.grad for q in net.parameters() if q.grad is not None]
            total = torch.sqrt(sum((g.detach() ** 2).sum() for g in grads))
            act = nf.see(bool(torch.isfinite(total)))
            if act == "skip":
                continue
            if act in ("reload", "stop"):
                if act == "stop":
                    reason = "non-finite"
                    break
                src = out / "last.pt" if (out / "last.pt").exists() else start
                net.load_state_dict(torch.load(src, map_location=dev))
                step = rec["files"]["last"]["step"] if src != start else 0
                opt = optimiser()
                rec.setdefault("reloads", []).append({"at": step, "from": src.name, "skipped": nf.skipped})
                log(f"{pairs.net} reload {nf.reloads} from {src.name} (step {step}); skipped {nf.skipped}")
                continue
            if total > CLIP_NORM:
                for g in grads:
                    g.mul_(CLIP_NORM / total)
            opt.step()
            step += 1
            if hook:
                hook(step)
            if step % 50 == 0:
                el = time.time() - t0
                log(f"{pairs.net} step {step} {el / 60:.1f} min ({step / el:.2f} it/s) train {float(loss.detach()):.3f}"
                    f" lr {lr_at(step - 1):.2e} skipped {nf.skipped}")
            if step % VAL_EVERY == 0:
                v = validate(net, pairs, crops, dev)
                rec["curve"].append({"step": step, **v, "min": round((time.time() - t0) / 60, 2)})
                if improved(v["val"], best):
                    best_step, best = step, v["val"]
                    atomic_save(net.state_dict(), out / "best.pt")
                    rec["files"]["best"] = {"step": step, "sha256": sha256_file(out / "best.pt")}
                    rec.update(kept_step=best_step, kept_val=best)
                    atomic_json(rp, rec)
                el = time.time() - t0
                log(f"{pairs.net} step {step} {el / 60:.1f} min ({step / el:.2f} it/s) val {v['val']:.3f} "
                    f"(input-as-DI {v['base']:.3f}) best {best:.3f} at {best_step} gate {v['gate']:.2f} "
                    f"skipped {nf.skipped}")
                if diverged(rec["curve"]):
                    reason = "divergence"
                elif early_stop(step, best_step):
                    reason = "early stop"
            if step % LAST_EVERY == 0:
                if free_gb(out) < DISK_GUARD_GB:
                    log(f"DISK GUARD: free disk below {DISK_GUARD_GB:.0f} GB at step {step}; stopping cleanly")
                    reason = "DISK GUARD"
                save_last(step)
                if step % NUMBERED_EVERY == 0 and reason != "DISK GUARD":
                    atomic_save(net.state_dict(), out / f"step-{step:04d}.pt")
                rec.update(status="running", steps=step, skipped=nf.skipped, kept_step=best_step)
                atomic_json(rp, rec)
    finally:
        for s, h in old.items():
            signal.signal(s, h)
    if reason == "signal":
        log(f"{pairs.net}: signal {flag['sig']} at step {step}; saving last.pt and stopping")
    if reason != "P5":
        save_last(step)
    el = time.time() - t0
    ks, kv = kept(rec["curve"])
    assert ks == best_step, (ks, best_step)
    sha_after = sha256_file(start)
    rec["start"]["sha256_after"] = sha_after
    rec.update(status="done" if reason in DONE_REASONS else "stopped", reason=reason, steps=step,
               skipped=nf.skipped, kept_step=best_step, kept_val=best, elapsed_s=round(el, 1),
               steps_per_s=round(step / el, 3) if step else None, ended=time.strftime("%Y-%m-%d %H:%M:%S"),
               last_train_loss=float(loss.detach()) if loss is not None else None)
    best_state = torch.load(out / "best.pt", map_location="cpu")
    rec["files"]["best"] = {"step": best_step, "sha256": sha256_file(out / "best.pt"), "state_sha256": state_sha(best_state)}
    if best_step == 0 and rec["status"] == "done":
        rec["r4"] = "kept step 0: BRDT-stopped (R4); record it in phase_board_retrain_stop; no board run follows"
    elif best_step == 0:
        rec["note"] = f"stopped early ({reason}) before any gain: not the R4 stop (review B, A2); nets refuses it"
    atomic_json(rp, rec)
    if sha_after != sha_before:
        raise SystemExit(f"fold0.pt changed during training: {sha_before} -> {sha_after} (R7)")
    log(f"{pairs.net}: {rec['status']} ({reason}) at step {step}; kept step {best_step} (val {best:.3f}); "
        f"{el / 60:.1f} min")
    return rec


# --- nets.json ---------------------------------------------------------------------------------------------------------------

def net_refusal(name, rec, best_sha, hashes, smoke=False):
    """(Pure.) Why net `name`'s kept weights may not be sealed, or None. rec: its train.json (None when absent);
    best_sha: best.pt's sha256 now (None when absent); hashes: the current {"data_sha256", "leak_sha256"} (from the
    pair files and, where sealed, the ledger). Refuses: no record or no best.pt; a run still going, or refused before
    training (P5); best.pt not the file the run recorded; the data or leak hash the net trained on not today's; the
    start file changed; a kept step 0 (R4: BRDT-stopped; in the smoke root only flagged, so the smoke writes nets.json)."""
    if rec is None:
        return f"{name}: no train.json"
    if rec.get("schema") != SCHEMAS["train"] or rec.get("net") != name:
        return f"{name}: train.json is not this net's ({rec.get('schema')}, {rec.get('net')})"
    if rec.get("status") not in ("done", "stopped") or rec.get("reason") == "P5":
        return f"{name}: status {rec.get('status')!r} ({rec.get('reason')}), not a finished run"
    if best_sha is None:
        return f"{name}: no best.pt"
    if best_sha != (rec.get("files", {}).get("best") or {}).get("sha256"):
        return f"{name}: best.pt sha256 {best_sha[:12]} is not the run's recorded {str(rec['files'].get('best'))[:80]}"
    for k in ("data_sha256", "leak_sha256"):
        got, want = (rec.get("data") or {}).get(k), hashes.get(k)
        if not want or got != want:
            return f"{name}: trained on {k} {got}, but the pairs now hash {want}: refused"
    st = rec.get("start") or {}
    if not (st.get("sha256_before") == st.get("sha256_after") == START_SHA):
        return f"{name}: the start file's sha256 was not October fold 0's before and after ({st})"
    if rec.get("kept_step") == 0 and rec.get("status") == "stopped":
        return f"{name}: stopped early ({rec.get('reason')}) before any gain (kept step 0 of a run cut short: not R4)"
    if rec.get("kept_step") == 0 and not smoke:
        return f"{name}: kept step 0: BRDT-stopped (R4); record it in phase_board_retrain_stop; no board run follows"
    return None


def net_entry(name, rec, best_sha, rel_path, train_sha):
    """(Pure.) One net's nets.json row; a run that stopped early (non-finite, DISK GUARD, a signal) is flagged."""
    flags = [f"stopped early: {rec['reason']}"] if rec["status"] == "stopped" else []
    return {"path": rel_path, "sha256": best_sha, "state_sha256": rec["files"]["best"]["state_sha256"],
            "kept_step": rec["kept_step"], "kept_val": rec["kept_val"], "val_step0": rec["curve"][0]["val"],
            "base_step0": rec["curve"][0]["base"], "steps": rec["steps"], "status": rec["status"],
            "reason": rec["reason"], "flags": flags, "device": rec["device"], "torch": rec["torch"],
            "p5": rec.get("p5"), "start_sha256": rec["start"]["sha256_before"], "train_json_sha256": train_sha}


def write_nets(root, data=None, ledger_entry=None, smoke=False, log=print):
    """nets.json from both nets' best.pt (plan P6; board_retrain.LAYOUT). Refuses (SystemExit) on any net_refusal: the
    data or leak hash a net trained on must be the pair files' today, and (outside the smoke root) leak.json's must be
    origin/board's phase_board_retrain_pairs seal. A kept step 0 writes STOPPED.json (board_retrain.kept_step_stop:
    BRDT-stopped, R4) and refuses. -> nets.json's sha256."""
    root = pathlib.Path(root).expanduser()
    why = output_refusal(root / "nets.json", data)
    if why:
        raise SystemExit(why)
    stop_refusal(root)
    hashes = pair_hashes(root)
    if not smoke:
        e = T.B.branch_entry() if ledger_entry is None else ledger_entry
        why = T.B.seal_refusal(e, T.KEY_PAIRS, hashes["leak_sha256"], field="leak_sha256")
        if why:
            raise SystemExit(f"refused: {why}")
    recs, rows, kept_steps = {}, {}, {}
    for name in NETS:
        d = root / TRAIN_DIR / name
        rec = json.loads((d / "train.json").read_text()) if (d / "train.json").exists() else None
        best = sha256_file(d / "best.pt") if (d / "best.pt").exists() else None
        if rec is not None and rec.get("kept_step") is not None and rec.get("status") == "done":
            kept_steps[name] = rec["kept_step"]
        recs[name] = (rec, best)
    stop = T.kept_step_stop(kept_steps) if kept_steps else None
    if stop is not None and not smoke:
        write_stop(root, stop)
        raise SystemExit(f"refused: {stop['reason']} ({stop['numbers']}): BRDT-stopped; STOPPED.json written")
    for name, (rec, best) in recs.items():
        why = net_refusal(name, rec, best, hashes, smoke)
        if why:
            raise SystemExit(f"refused: {why}")
        d = root / TRAIN_DIR / name
        dr = pathlib.Path(data or DATA).expanduser().resolve()
        bp = (d / "best.pt").resolve()
        rows[name] = net_entry(name, rec, best, str(bp.relative_to(dr)) if dr in bp.parents else str(bp),
                               sha256_file(d / "train.json"))
        if smoke and rec["kept_step"] == 0:
            rows[name]["flags"].append("kept step 0 (smoke root: a real run is BRDT-stopped here, R4)")
    doc = {"schema": SCHEMAS["nets"], "nets": rows, "data_sha256": hashes["data_sha256"],
           "leak_sha256": hashes["leak_sha256"], "start": {"path": START_PATH, "sha256": start_checked(
               pathlib.Path(data or DATA).expanduser() / START_PATH) if not smoke else START_SHA},
           "kept_rule": KEPT_RULE, "smoke": bool(smoke), "selection": T.SELECTION_NOTE,
           "written": time.strftime("%Y-%m-%d %H:%M:%S")}
    atomic_json(root / "nets.json", doc)
    sha = sha256_file(root / "nets.json")
    for name, r in rows.items():
        log(f"{name}: kept step {r['kept_step']} (val {r['kept_val']:.3f}, step 0 {r['val_step0']:.3f}); {r['status']} "
            f"({r['reason']}); best.pt {r['sha256'][:12]}" + (f"; FLAGGED {r['flags']}" if r["flags"] else ""))
    log(f"nets.json {sha}")
    return sha


# --- the pairs (data.json, U1's output: the trainer's only input) -------------------------------------------------------------

def stop_refusal(root):
    """Every later step refuses while a stop record stands (board_retrain.STOP_RULE)."""
    p = pathlib.Path(root) / "STOPPED.json"
    if p.exists():
        raise SystemExit(f"refused: {p} stands ({json.loads(p.read_text()).get('reason')}): BRDT-stopped")


def write_stop(root, record):
    """STOPPED.json, written once by the step that stops (board_retrain.STOP_RULE)."""
    p = pathlib.Path(root) / "STOPPED.json"
    if not p.exists():
        atomic_json(p, {**record, "written": time.strftime("%Y-%m-%d %H:%M:%S")})


def pair_hashes(root):
    root = pathlib.Path(root)
    out = {}
    for k, f in (("data_sha256", "data.json"), ("leak_sha256", "leak.json")):
        if not (root / f).exists():
            raise SystemExit(f"refused: no {root / f}")
        out[k] = sha256_file(root / f)
    return out


def read_array(path):
    """A float32 mono array, memory-mapped."""
    import numpy as np

    a = np.load(path, mmap_mode="r")
    if a.ndim != 1 or a.dtype != np.float32:
        raise SystemExit(f"{path}: {a.dtype} {a.shape}, not float32 mono")
    return a


class Pairs:
    """One net's view of data.json (U1's `stem_pairs` output, schema stem-pairs-data-1): its training rows (GROUP_OF_NET's
    trains_on group, each row's `net` this net's) and validation rows (validates_on). A row's input is stems/<id>.npy
    (`stem_sha256`); its target is windows/<window>.npy (`window_sha256`: the measured DI section, 492,000 samples) cut to
    data.json's `target.slice` (12,000 to 492,000: the render's 10 s on the DI's own timeline). Every file is
    hash-checked once on load (`check`), and data.json's leak_sha256 must be leak.json's."""

    def __init__(self, root, net, check=True):
        if net not in NETS:
            raise SystemExit(f"--net in {NETS}")
        self.root, self.net = pathlib.Path(root), net
        doc = json.loads((self.root / "data.json").read_text())
        if doc.get("schema") != T.SCHEMAS["data"]:
            raise SystemExit(f"data.json schema {doc.get('schema')!r}, not {T.SCHEMAS['data']!r}")
        hashes = pair_hashes(self.root)
        if doc.get("leak_sha256") != hashes["leak_sha256"]:
            raise SystemExit(f"refused: data.json names leak.json {str(doc.get('leak_sha256'))[:12]}, but leak.json "
                             f"hashes {hashes['leak_sha256'][:12]}")
        a, b = doc["target"]["slice"]
        self.slice = (int(a), int(b))
        self.rows = sorted(doc["pairs"], key=lambda r: r["id"])
        g = T.GROUP_OF_NET[net]
        self.train = [i for i, r in enumerate(self.rows) if r["group"] == g["trains_on"]]
        self.val = [i for i, r in enumerate(self.rows) if r["group"] == g["validates_on"]]
        wrong = [self.rows[i]["id"] for i in self.train if self.rows[i].get("net", net) != net]
        if wrong:
            raise SystemExit(f"refused: training rows of another net: {wrong[:5]}")
        self.info = {**hashes, "pairs": len(self.rows), "trains_on": g["trains_on"], "validates_on": g["validates_on"],
                     "plan_sha256": doc.get("plan_sha256")}
        self._paths = [(self.root / "stems" / f"{r['id']}.npy", self.root / "windows" / f"{r['window']}.npy")
                       for r in self.rows]
        self._shas = [(r["stem_sha256"], r["window_sha256"]) for r in self.rows]
        self._seen = set()
        if check:
            for i in range(len(self.rows)):
                for p, s in zip(self._paths[i], self._shas[i]):
                    self._verify(p, s)

    def _verify(self, path, sha):
        if path not in self._seen:
            got = sha256_file(path)
            if got != sha:
                raise SystemExit(f"refused: {path} sha256 {got[:12]}, not data.json's {str(sha)[:12]}")
            self._seen.add(path)

    def x(self, i):
        return read_array(self._paths[i][0])

    def y(self, i):
        a, b = self.slice
        return read_array(self._paths[i][1])[a:b]

    def length(self, i):
        return min(len(self.x(i)), self.slice[1] - self.slice[0])

    def cls(self, i):
        return self.rows[i].get("cls")


# --- P6: the diagnostic comparison (never picks a branch: R4) ------------------------------------------------------------------

def per_row(net, pairs, rows, dev):
    """C′'s validation measure per row on each pair's centre crop (direc.fit's validation crop), with the input-as-DI
    baseline and the predictions for fine_metrics. -> (vals, bases, preds, trues)."""
    import numpy as np
    import torch

    from learn import direc as D

    net.eval()
    vals, bases, preds, trues = [], [], [], []
    with torch.no_grad():
        for s in range(0, len(rows), BATCH):
            chunk = rows[s:s + BATCH]
            offs = [(pairs.length(i) - CROP) // 2 for i in chunk]
            vx, vy = make_batch(pairs, chunk, dev, offsets=offs)
            vp = net(vx)
            for k in range(len(chunk)):
                p, y, x = vp[k:k + 1], vy[k:k + 1], vx[k:k + 1]
                vals.append(float(100 * (p - y).abs().mean() + D.mrstft(p.squeeze(1), y.squeeze(1))))
                bases.append(float(100 * (x - y).abs().mean() + D.mrstft(x.squeeze(1), y.squeeze(1))))
            preds.append(vp[:, 0].cpu().numpy())
            trues.append(vy[:, 0].cpu().numpy())
    return np.array(vals), np.array(bases), np.concatenate(preds), np.concatenate(trues)


def run_eval(root, net_name, device, data=None, log=print):
    """P6 (diagnostic only): the kept net against October folds 0 and 2 on the net's held-out pairs (its validation
    group, every pair, centre crops), C′'s validation measure and direc.fine_metrics, all and by class. Writes
    <pairs root>/train/<net>/eval.json. Never picks a section-7 branch, never skips the board (R4)."""
    import numpy as np
    import torch

    from learn import direc as D

    root = pathlib.Path(root).expanduser()
    d = root / TRAIN_DIR / net_name
    why = output_refusal(d / "eval.json", data)
    if why:
        raise SystemExit(why)
    rec = json.loads((d / "train.json").read_text())
    dr = pathlib.Path(data or DATA).expanduser()
    models = {"kept": (d / "best.pt", rec["files"]["best"]["sha256"]),
              "october-f0": (dr / START_PATH, START_SHA),
              "october-f2": (dr / T.R.NET_PATH.format(f=2), T.R.NETS[2])}
    pairs = Pairs(root, net_name)
    rows = sorted(pairs.val)
    dev = torch.device(device)
    out = {"schema": SCHEMAS["eval"], "net": net_name, "diagnostic": "P6: diagnostic only; never picks a branch (R4)",
           "rows": len(rows), "crop": "centre 3 s", "models": {}, "by_class": {}}
    classes = sorted({pairs.cls(i) for i in rows if pairs.cls(i)})
    for name, (path, sha) in models.items():
        if sha256_file(path) != sha:
            raise SystemExit(f"refused: {path} is not {name}'s {sha[:12]}")
        net = D.load_model(path, "cpu").to(dev)
        v, b, p, y = per_row(net, pairs, rows, dev)
        out["models"][name] = {"path": str(path), "sha256": sha, "val": float(v.mean()), "base": float(b.mean()),
                               "fine": D.fine_metrics(p, y)}
        for c in classes:
            m = np.array([pairs.cls(i) == c for i in rows])
            out["by_class"].setdefault(c, {})[name] = {"n": int(m.sum()), "val": float(v[m].mean()),
                                                       "base": float(b[m].mean()), "fine": D.fine_metrics(p[m], y[m])}
        log(f"{net_name} eval {name}: val {v.mean():.3f} (input-as-DI {b.mean():.3f}) on {len(rows)} held-out pairs")
        del net
    atomic_json(d / "eval.json", out)
    return out


# --- the commands -----------------------------------------------------------------------------------------------------------

def ancestors(parent_of, pid):
    """(Pure.) `pid` and every ancestor of it. parent_of: {pid: ppid}."""
    out, p = set(), pid
    while p and p not in out:
        out.add(p)
        p = parent_of.get(p)
    return out


def mps_busy():
    """Other MPS jobs (real_song_exam.mps_jobs), this process and its ancestors aside: a launcher shell whose command
    line names the msst venv's python (`zsh -c '... msst-venv/bin/python -m learn.direc_stem train ...'`) is this job."""
    import subprocess

    from learn import ks_extend as KS
    from learn import real_song_exam as X

    s = subprocess.run(["ps", "-axo", "pid=,ppid="], capture_output=True, text=True).stdout
    parent_of = {int(a): int(b) for a, b in (ln.split() for ln in s.splitlines() if len(ln.split()) == 2)}
    return X.mps_jobs([(p, c) for p, c in KS._ps() if KS._is_python(c)], ancestors(parent_of, os.getpid()))


def beside_busy():
    """What the CPU trainer never runs beside (phase_board_retrain_trainer_cpu): every render (a render slot holder, a
    render server, a board render: board_model.render_blockers) and every separation (an msst venv python program, the
    CPU worker included: real_song_exam.mps_jobs on python programs only, review B's A1: a watcher shell whose command
    text names the msst python is not a separation), this process and its launcher shells aside. -> [(pid, why)]."""
    import subprocess

    from learn import board_model as BM
    from learn import ks_extend as KS
    from learn import local_objective as LO
    from learn import real_song_exam as X

    s = subprocess.run(["ps", "-axo", "pid=,ppid="], capture_output=True, text=True).stdout
    parent_of = {int(a): int(b) for a, b in (ln.split() for ln in s.splitlines() if len(ln.split()) == 2)}
    own, ps = ancestors(parent_of, os.getpid()), KS._ps()
    py = [(p, c) for p, c in ps if KS._is_python(c)]
    return BM.render_blockers(ps, BM.held_slots(), own, tuple(LO.RENDERS) + BM.BOARD_RENDERS) + X.mps_jobs(py, own)


WAIT_POLL_S, WAIT_LOG_S = 30, 600


def wait_clear(log=print):
    """Wait until nothing in beside_busy runs (a line every WAIT_LOG_S). -> seconds waited."""
    t0, said = time.time(), -math.inf
    while True:
        busy = beside_busy()
        if not busy:
            return round(time.time() - t0)
        if time.time() - said > WAIT_LOG_S:
            log(f"waiting: the CPU trainer never runs beside a render or a separation: {busy[:4]}")
            said = time.time()
        time.sleep(WAIT_POLL_S)


def cmd_train(args):
    root = T.pairs_root(args.data_dir, args.smoke)
    stop_refusal(root)
    if args.device != TRAIN_DEVICE and not args.smoke:
        raise SystemExit(f"refused: the trainer runs on the {TRAIN_DEVICE} ({T.KEY_TRAINER_CPU}); --device "
                         f"{args.device} only in the smoke root")
    waited = 0
    if args.device == "mps":
        busy = mps_busy()
        if busy:
            raise SystemExit(f"refused: another MPS job runs (one at a time): {busy[:3]}")
    else:
        import torch

        torch.set_num_threads(THREADS)
        waited = wait_clear(lambda m: print(m, flush=True))
    if free_gb(root) < DISK_GUARD_GB:
        raise SystemExit(f"DISK GUARD: free disk below {DISK_GUARD_GB:.0f} GB")
    if (args.steps is not None or args.val_every is not None) and not args.smoke:
        raise SystemExit("--steps and --val-every are for the smoke root only (the recipe is the declaration's)")
    global CAP, CAP_HARD, VAL_EVERY, LAST_EVERY, NUMBERED_EVERY
    if args.steps is not None:
        CAP, CAP_HARD = args.steps, True
    if args.val_every is not None:
        VAL_EVERY, LAST_EVERY, NUMBERED_EVERY = args.val_every, args.val_every, 2 * args.val_every
    data = pathlib.Path(args.data_dir).expanduser()
    out = root / TRAIN_DIR / args.net
    why = output_refusal(out, data)
    if why:
        raise SystemExit(why)
    pairs = Pairs(root, args.net)
    rec = run_train(pairs, out, args.device, data / START_PATH, data=data,
                    extra={"smoke": bool(args.smoke), "cap": CAP, "val_every": VAL_EVERY, "argv": sys.argv,
                           "amendment": T.KEY_TRAINER_CPU, "waited_s": waited,
                           "threads": THREADS if args.device == "cpu" else None})
    if rec["reason"] == "P5":
        write_stop(root, T.stop_record(T.STOP_REASONS[2], {"net": args.net, "p5": rec["p5"]}, "train"))
        raise SystemExit(EXIT_STOPPED)
    if rec["status"] == "stopped":       # cut short (non-finite, DISK GUARD, a signal): never the R4 stop (review B, A2)
        if rec["kept_step"] == 0:
            print(f"{args.net}: stopped early ({rec['reason']}) before any gain; not R4", flush=True)
        raise SystemExit(EXIT_STOPPED)
    if rec["kept_step"] == 0 and args.smoke:
        print(f"{args.net}: kept step 0 (smoke root: recorded, no STOPPED.json; a real run stops here, R4)", flush=True)
    elif rec["kept_step"] == 0:          # a finished run (cap, early stop, divergence) kept step 0: R4
        stop = T.kept_step_stop({args.net: 0})
        stop["numbers"]["curve"] = [[c["step"], round(c["val"], 4)] for c in rec["curve"]]   # reported with its curve
        stop["numbers"]["note"] = T.SOFT_CAP["kept_step_0"]
        write_stop(root, stop)
        print(f"{args.net}: curve " + ", ".join(f"{c['step']}: {c['val']:.3f}" for c in rec["curve"]), flush=True)
        print(f"{args.net}: kept step 0: BRDT-stopped (R4); STOPPED.json written", flush=True)
        raise SystemExit(EXIT_STEP0)
    (out / "DONE").write_text(time.strftime("%Y-%m-%d %H:%M:%S\n"))


def cmd_eval(args):
    if args.device == "mps":
        busy = mps_busy()
        if busy:
            raise SystemExit(f"refused: another MPS job runs (one at a time): {busy[:3]}")
    root = T.pairs_root(args.data_dir, args.smoke)
    for n in ([args.net] if args.net else NETS):
        run_eval(root, n, args.device, data=args.data_dir)


def cmd_nets(args):
    write_nets(T.pairs_root(args.data_dir, args.smoke), data=args.data_dir, smoke=args.smoke)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("train", "eval", "nets"):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(DATA))
        p.add_argument("--smoke", action="store_true", help="the smoke run's scratch root (learn/stem-pairs-smoke)")
        if name in ("train", "eval"):
            p.add_argument("--net", choices=NETS, required=name == "train")
            p.add_argument("--device", choices=("mps", "cpu"), default=TRAIN_DEVICE)
        if name == "train":
            p.add_argument("--steps", type=int, help="the smoke run's step cap (--smoke only)")
            p.add_argument("--val-every", type=int, help="the smoke run's validation and last.pt period (--smoke only)")
    args = ap.parse_args(argv)
    {"train": cmd_train, "eval": cmd_eval, "nets": cmd_nets}[args.cmd](args)


if __name__ == "__main__":
    main()
