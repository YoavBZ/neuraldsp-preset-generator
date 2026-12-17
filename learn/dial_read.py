"""brd-dial's Phase 0: the bank read, at zero renders and zero separations (`learn/board_dial.py`, `phase0_rules`; unit
U2). The stem-pairs bank is read only, never moved or written.

    MAIN=$HOME/projects/neuraldsp-preset-generator/.venv/bin/python
    MSST=~/ndsp-presets/tools/msst-venv/bin/python
    $MAIN -m learn.dial_read prep [--shard k/n] --data-dir ~/ndsp-presets      # CPU: mixes rebuilt, mels, labels
    $MSST -m learn.dial_read gradcheck --data-dir ~/ndsp-presets               # MPS against CPU at the real batch
    $MSST -u -m learn.dial_read fit --data-dir ~/ndsp-presets                  # 8 cells x 3 seeds, then the control's
    $MSST -m learn.dial_read read --data-dir ~/ndsp-presets                    # -> report.json (once), DBK's cell
    $MSST -m learn.dial_read outcome --data-dir ~/ndsp-presets                 # after phase_board_dial_bank's seal

Every step refuses unless origin/main's ledger holds phase_board_dial equal to `board_dial.declaration()` and census.json's
sha256 as phase_board_dial_census. Writes go under <data>/board-dial/phase0/ only. `fit` refuses while a render or another
MPS job (a separation) runs. Standard library at import. Tests: tests/test_dial_read.py.

U4, the pilot (ledger phase_board_dial_pilot_amend; every step also needs phase_board_dial_bank_outcome = DBK-reads):

    $MSST -m learn.dial_read pilot-gradcheck --data-dir D                      # dial-t's first batch, MPS against CPU
    $MSST -u -m learn.dial_read pilot-fit [--upto batch<n>] --data-dir D        # both nets, the pick, the curve
    $MSST -m learn.dial_read pilot-read [--upto batch<n>] --data-dir D          # -> reads/<part>/report.json (DHR)
    $MSST -u -m learn.dial_read pilot-fit --refit --data-dir D                  # DHR-capped only: capped fits at cap 200
    $MSST -m learn.dial_read pilot-read --refit --data-dir D                    # -> reads/pilot-cap200/report.json, once
    $MSST -m learn.dial_read pilot-outcome [--refit] --data-dir D               # after phase_board_dial_pilot's seal
    $MSST -m learn.dial_read pilot-effects --data-dir D                         # the audit's effects beside (report-only)
    $MSST -u -m learn.dial_read pilot-freeze [--upto batch<n>] --data-dir D     # -> freeze-calls.json (zero renders)
    $MAIN -u -m learn.dial_read pilot-freeze-pick [--upto ..] --shard k/3 --data-dir D   # the amp pick (renders)
    $MAIN -m learn.dial_read pilot-freeze-write [--upto ..] --data-dir D        # -> freeze.json (once)

The freeze's three stages refuse until origin/main's ledger holds phase_board_dial_freeze_amend (`board_dial.freeze_amend`:
FREEZE_PICK_RULE, GROWTH_END_RULE) and the growth has ended.

A batch's fits and the freeze refuse unless the pilot's report and outcome are sealed with a cell that leads there and
DRT's record is sealed (but on DHR-fx): `board_dial.PILOT_GATE_RULE`.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import pathlib
import random
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board_dial as D  # noqa: E402  (stdlib at import)

SCHEMA = "dial-phase0-1"
ARMS = ("main", "control")                         # main: [stem, mix]; control: the guitar-alone render in both channels
CHANNELS = {"main": ("stem", "mix"), "control": ("ren", "ren")}
HALVES = ("A", "B")
ES_SHARE = 0.10                                    # early stopping on 10% of the training DI files
DRIVE_KNOBS, DRIVE_SWITCHES = D.DRIVE_KNOBS, D.DRIVE_SWITCHES


def p0_root(data=None):
    return D.root(data) / "phase0"


def paths(data=None):
    r = p0_root(data)
    return {"root": r, "features": r / "features", "rows": r / "rows", "gradcheck": r / "gradcheck.json",
            "nets": r / "nets", "outs": r / "outs", "fits": r / "rows" / "fits.jsonl", "report": r / "report.json",
            "outcome": r / "outcome.json", "stop": r / "stop.json"}


def write_once(p, doc):
    p = pathlib.Path(p)
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    p.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(doc, indent=1, sort_keys=True, default=float) + "\n"
    tmp = p.with_name(p.name + f".tmp{os.getpid()}")
    tmp.write_text(text)
    tmp.replace(p)
    return text


def append_row(p, row):
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as f:
        f.write(json.dumps(row, sort_keys=True, default=float) + "\n")
        f.flush()
        os.fsync(f.fileno())


def rows_of(p):
    p = pathlib.Path(p)
    return [json.loads(x) for x in p.read_text().splitlines() if x.strip()] if p.exists() else []


# --- the guards ------------------------------------------------------------------------------------------------------------------

def declared_refusal(entry):
    """(Pure.) Why the run may not start: origin/main's ledger must hold phase_board_dial equal to the declaration."""
    got = (entry or {}).get(D.KEY)
    if got is None:
        return f"origin/main's ledger has no {D.KEY}: merge the declaration first"
    if got != D.declaration():
        return f"origin/main's {D.KEY} is not this code's declaration: the code moved after the seal"
    return None


def census_refusal(entry, sha):
    from learn import product_parity as PP

    return PP.seal_refusal(entry, D.KEY_CENSUS, sha)


def guard(data=None, entry=None):
    """Refuse unless the declaration and the census are sealed on origin/main and no stop stands. -> the census doc."""
    from learn import board as B
    from learn import dial_fans as DF
    from learn import product_parity as PP

    pth = paths(data)
    if pth["stop"].exists():
        raise SystemExit(f"{pth['stop']} stands: every step refuses")
    e = PP.main_entry() if entry is None else entry
    why = declared_refusal(e)
    cp = DF.census_path(data)
    if why is None:
        why = census_refusal(e, B.file_sha(cp)) if cp.exists() else f"{cp}: no census"
    if why:
        raise SystemExit(why)
    return json.loads(cp.read_text())


def disk_guard():
    from learn import board as B
    from learn import pretrain_set as PS

    if PS.free_gb() < B.DISK_GUARD_GB:
        raise SystemExit(f"DISK GUARD: free disk {PS.free_gb():.1f} GB, under {B.DISK_GUARD_GB:.0f} GB; nothing deleted")


def own_tree(pid, parent_of):
    """(Pure.) This process's own tree: itself, its parent chain and every descendant (a wrapper such as
    `caffeinate -i <python ...>` runs as the python's child and names the same command: it is not another job).
    parent_of: {pid: ppid}."""
    out, p = {pid}, parent_of.get(pid)
    while p and p not in out:
        out.add(p)
        p = parent_of.get(p)
    kids = {}
    for c, q in parent_of.items():
        kids.setdefault(q, []).append(c)
    todo = [pid]
    while todo:
        for c in kids.get(todo.pop(), ()):
            if c not in out:
                out.add(c)
                todo.append(c)
    return out


def parent_map():
    import subprocess

    s = subprocess.run(["ps", "-axo", "pid=,ppid="], capture_output=True, text=True).stdout
    out = {}
    for line in s.splitlines():
        a = line.split()
        if len(a) == 2 and a[0].isdigit() and a[1].isdigit():
            out[int(a[0])] = int(a[1])
    return out


def blockers(own=None):
    """Renders (slot holders, render servers, render commands) and other MPS jobs (a separation: any msst-venv python
    outside this process's own tree, `own_tree`). -> [(pid, why)]."""
    from learn import board_model as BM
    from learn import ks_extend as KS
    from learn import local_objective as LO
    from learn import real_song_exam as RSE

    own = set(own or ()) | {os.getpid(), os.getppid()} | own_tree(os.getpid(), parent_map())
    ps = KS._ps()
    return (BM.render_blockers(ps, BM.held_slots(), own, tuple(LO.RENDERS) + BM.BOARD_RENDERS)
            + RSE.mps_jobs(ps, own))


def machine_check():
    got = blockers()
    if got:
        raise SystemExit(f"training never runs beside a render or another MPS job: {got[:4]}")


# --- the folds (pure) ----------------------------------------------------------------------------------------------------------

def label_folds(labels, k=D.LABEL_FOLDS, seed=D.DIAL_SEED):
    """(Pure.) labels: [(key, amp, cls)], keys unique. Stratified by (amp, class): each stratum shuffled by seed and
    dealt round-robin, the deal running on across strata so the folds stay balanced. -> {key: fold}."""
    keys = [x[0] for x in labels]
    if len(set(keys)) != len(keys):
        raise SystemExit("a label key twice")
    out, i = {}, 0
    for stratum in sorted({(a, c) for _, a, c in labels}):
        ks = sorted(key for key, a, c in labels if (a, c) == stratum)
        random.Random(f"{seed}|folds|{stratum[0]}|{stratum[1]}").shuffle(ks)
        for key in ks:
            out[key] = i % k
            i += 1
    return out


def cell_split(pairs, folds, group, fold):
    """(Pure.) Cell (group, fold): train on `group`'s pairs whose label is outside `fold`; test on the other groups'
    pairs whose label is in `fold`. pairs: [{"id", "group", "label"}]. -> (train ids, test ids)."""
    tr = sorted(p["id"] for p in pairs if p["group"] == group and folds[p["label"]] != fold)
    te = sorted(p["id"] for p in pairs if p["group"] != group and folds[p["label"]] == fold)
    return tr, te


def es_split(pairs, ids, share=ES_SHARE, seed=D.DIAL_SEED, tag=""):
    """(Pure.) The early-stopping part of a cell's training pairs: whole DI files, seeded. -> (fit ids, es ids)."""
    di = {p["id"]: p["di"] for p in pairs}
    files = sorted({di[i] for i in ids})
    random.Random(f"{seed}|es|{tag}").shuffle(files)
    n = max(1, int(math.ceil(share * len(files)))) if len(files) > 1 else 0
    es = set(files[:n])
    return sorted(i for i in ids if di[i] not in es), sorted(i for i in ids if di[i] in es)


def tested_once(pairs, folds, groups=D.GROUPS, k=D.LABEL_FOLDS):
    """(Pure.) Every pair tested exactly once over the cells (two groups: a pair of group g is tested in the other
    group's cell of its label's fold)."""
    seen = {}
    for g in groups:
        for f in range(k):
            for i in cell_split(pairs, folds, g, f)[1]:
                seen[i] = seen.get(i, 0) + 1
    return {p["id"]: seen.get(p["id"], 0) for p in pairs}


def seed_of(arm, cell_index, s):
    return D.DIAL_SEED + 1000 * ARMS.index(arm) + 10 * cell_index + s


# --- the read (pure) -------------------------------------------------------------------------------------------------------------

def constants(rows):
    """(Pure.) A cell's baselines from its training rows ([{"amp", "cls", "cont", "sw", "label"}], the named heads' unit
    values, None where not sounding), each label key once (`board_dial.by_label`; the PR review's finding 8): the
    class-given constant per (amp, class) (`board_dial.centres`) and the class-blind one per amp (the plan's old
    baseline, beside)."""
    rows = D.by_label(rows)
    return {"given": D.centres(rows), "blind": {a: D.centre_of([r for r in rows if r["amp"] == a]) for a in D.AMPS}}


def head_rows(test, preds, consts, head, which="given", cls_of=None):
    """(Pure.) One named head's gate rows on a cell's test rows against a baseline: 'given' (the true class's
    constant), 'blind' (the amp's). test: [{"id", "di", "amp", "cls", "cont", "sw"}]; preds: {id: {"cont", "sw"}}."""
    kind = D.head_kind(head)
    out = []
    for r in test:
        part = "sw" if kind == "switch" else "cont"
        y = r[part].get(head)
        if y is None:
            continue
        cell = consts["given"]["cells"][f"{r['amp']}|{(cls_of or {}).get(r['id'], r['cls'])}"] if which == "given" \
            else consts["blind"][r["amp"]]
        base = cell[part].get(head)
        if base is None:
            continue
        m = preds[r["id"]][part][head]
        out.append({"cluster": r["di"], "label": r["label"], "y": y,
                    **({"p": m, "base_call": base} if kind == "switch" else {"model": m, "base": base}),
                    "cls": r["cls"], "id": r["id"]})
    return out


def class_rows(test, preds):
    return [{"cluster": r["di"], "label": r["label"], "y": int(r["cls"] == "crunch"), "p": preds[r["id"]]["cls_p"],
             "id": r["id"], "drive_t": r.get("drive_t")} for r in test]


def drive_gates(cells, preds, n, which="given"):
    """(Pure apart from the bootstrap.) Each named drive head's gate against a baseline over every cell's test rows."""
    out = {}
    for h in D.DRIVE_HEADS:
        rows = [r for c in sorted(cells) for r in head_rows(cells[c]["test"], preds, cells[c]["consts"], h, which)]
        out[h] = D.ship_gate(h, rows, n)
    return out


def read_doc(cells, preds, control_preds, checks, n=1000):
    """(Pure apart from the bootstrap.) Phase 0's report body. cells: {"g|f": {"test": [rows], "consts": constants}};
    preds, control_preds: {id: {"cont", "sw", "cls_p", "seeds": [...]}}; checks: {name: bool}.
    -> {"drive": {head: {"given": gate, "blind": gate, "by_cls": ..., "seeds": [...]}}, "class": ..., "control": ...,
    "state", "code"}. The control passes on its class AUC and a drive head against the class-given constant
    (`board_dial.control_passes`; the PR review's finding 2)."""
    drive = {}
    for h in D.DRIVE_HEADS:
        rows = {"given": [], "blind": []}
        for c in sorted(cells):
            for w in rows:
                rows[w] += head_rows(cells[c]["test"], preds, cells[c]["consts"], h, w)
        g = D.ship_gate(h, rows["given"], n)
        drive[h] = {"given": g, "blind": D.ship_gate(h, rows["blind"], n),
                    "by_cls": {k: D.ship_gate(h, [r for r in rows["given"] if r["cls"] == k], n) for k in D.CLASSES},
                    "seeds": seed_spread(h, cells, preds, n)}
    test = [r for c in sorted(cells) for r in cells[c]["test"]]
    cl = class_rows(test, preds)
    tert = {t: D.ship_gate(D.CLASS_HEAD, [r for r in cl if r["drive_t"] == t], n) for t in (0, 1, 2)}
    ctl = D.ship_gate(D.CLASS_HEAD, class_rows(test, control_preds), n) if control_preds else None
    ctl_drive = drive_gates(cells, control_preds, n) if control_preds else {}
    control_ok = D.control_passes(ctl, ctl_drive)
    checks_ok = all(checks.values()) if checks else False
    state = D.dbk_state(checks_ok, control_ok, {h: v["given"] for h, v in drive.items()})
    return {"drive": drive, "class": {"pooled": D.ship_gate(D.CLASS_HEAD, cl, n), "by_drive_tertile": tert},
            "control": {"class": ctl, "drive": ctl_drive, "passes": control_ok}, "checks": checks,
            "multiplicity": {"heads_read": len(D.DRIVE_HEADS),
                             "expected_by_chance": D.expected_by_chance(len(D.DRIVE_HEADS)),
                             "decided_better": sorted(h for h, v in drive.items() if v["given"]["decided_better"]),
                             "rule": D.MULTIPLICITY_RULE},
            "state": state, "code": D.B_code(state, D.DBK_TABLE)}


def seed_spread(head, cells, preds, n):
    """(Pure.) Minor 13: the head's gate mean against the class-given constant with each seed alone."""
    seeds = sorted({s for p in preds.values() for s in range(len(p.get("seeds") or []))})
    out = []
    for s in seeds:
        one = {i: p["seeds"][s] for i, p in preds.items()}
        rows = [r for c in sorted(cells) for r in head_rows(cells[c]["test"], one, cells[c]["consts"], head)]
        out.append(D.ship_gate(head, rows, n=50)["mean"] if rows else None)
    return out


# --- prep (numpy, the main venv: CPU) --------------------------------------------------------------------------------------------

def bank(data=None):
    from learn import board_retrain as T
    from learn import stem_pairs as SP

    root = T.pairs_root(data)
    pth = SP.paths(root)
    plan = SP.load(pth["plan"])
    return root, pth, plan, {w["id"]: w for w in plan["windows"]}


def named_units(c, cm, s, sm):
    """(numpy arrays.) The named heads' unit values (None where not sounding)."""
    from learn import full_space as F

    cont = {h: (float(c[F.CONT.index(h)]) if cm[F.CONT.index(h)] else None) for h in DRIVE_KNOBS}
    sw = {h: (int(s[F.SW.index(h)]) if sm[F.SW.index(h)] else None) for h in DRIVE_SWITCHES}
    return cont, sw


def prep(data=None, shard=(0, 1), log=print):
    """Each Phase 0 pair's features (CPU): the mix rebuilt by stem_pairs.mix_of and checked against the bank's build row,
    the stem's, the mix's and the render's mel halves (uint8, pretrain_set.halves_mel) and half loudness, the label
    encoded (full_space.encode). Resumable; one row a pair."""
    import numpy as np

    from learn import full_space as F
    from learn import local_objective as LO
    from learn import pretrain_set as PS
    from learn import song_aug as SA
    from learn import stem_pairs as SP

    cen = guard(data)
    root, pth, plan, _ = bank(data)
    pairs = {p["id"]: p for p in plan["pairs"]}
    builds = SP.rows_of(root, "build")
    labs = SP.labels_by_key()
    out = paths(data)
    k, n = shard
    rowp = out["rows"] / f"prep-{k}of{n}.jsonl"
    done = {r["id"] for r in rows_of(rowp)}
    ids = [i for j, i in enumerate(cen["phase0_pairs"]) if j % n == k and i not in done]
    sl = PS.half_slices()
    feat = _mk(out["features"])
    t0 = time.time()
    for j, pid in enumerate(ids):
        if j % 50 == 0:
            disk_guard()
        p = pairs[pid]
        stem = np.load(pth["stems"] / f"{pid}.npy")
        ren = np.load(pth["renders"] / f"{pid}.npy")[:SP.N_SEC]
        mid, _ = SP.mix_of(ren, np.load(pth["bank"] / f"{p['backing']['sid']}.npy"), p)
        got = SP.mid_sha(mid)
        z = {}
        lufs = np.zeros((3, 2), np.float32)
        for ci, (name, y) in enumerate((("stem", stem), ("mix", mid), ("ren", ren))):
            hm = PS.halves_mel(np.asarray(y, np.float64))
            for hi, h in enumerate(HALVES):
                z[f"{name}_{h}"] = hm[h]
                lufs[ci, hi] = SA.lufs(np.asarray(y, np.float64)[sl[h]])
        lab = labs[p["label"]["key"]]
        c, cm, s, sm, kk, km, a = F.encode(LO.tdict(lab["settings"]), p["label"]["amp"])
        np.savez(feat / f"{pid}.npz", lufs=lufs, c=c, cm=cm, s=s, sm=sm, k=kk, km=km, a=a, **z)
        append_row(rowp, {"id": pid, "mix_sha256": got, "mix_ok": got == (builds.get(pid) or {}).get("mix_sha256"),
                          "lufs": lufs.tolist()})
        if j % 200 == 0:
            log(f"prep {k}/{n}: {j + 1}/{len(ids)} ({time.time() - t0:.0f} s)")
    log(f"PREP {k}/{n} DONE ({time.time() - t0:.0f} s)")


def _mk(p):
    p.mkdir(parents=True, exist_ok=True)
    return p


def pair_table(cen, data=None):
    """The Phase 0 pairs as the pure read takes them: [{"id", "group", "di", "label", "amp", "cls"}] (plan.json and its
    windows; read only)."""
    _, _, plan, wins = bank(data)
    by = {p["id"]: p for p in plan["pairs"]}
    out = []
    for i in cen["phase0_pairs"]:
        p = by[i]
        out.append({"id": i, "group": p["group"], "di": wins[p["window"]]["di"], "label": p["label"]["key"],
                    "amp": p["label"]["amp"], "cls": p["label"]["cls"]})
    return out


def prep_rows(data=None):
    out = {}
    for f in sorted(paths(data)["rows"].glob("prep-*.jsonl")):
        for r in rows_of(f):
            out[r["id"]] = r
    return out


# --- the arrays and the batches (numpy and torch, the msst venv) --------------------------------------------------------------------

class Bank:
    """The Phase 0 pairs' features in memory for one arm: X uint8 [N, 2 halves, 2 channels, 96, T], loudness
    [N, 2 halves, 2], the encoded labels, the amp index and the class."""

    def __init__(self, ids, data=None, arm="main", loader=None):
        import numpy as np

        load = loader or (lambda i: np.load(paths(data)["features"] / f"{i}.npz"))
        ch = CHANNELS[arm]
        ci = {"stem": 0, "mix": 1, "ren": 2}
        xs, ls, ys, amp, cls = [], [], {k: [] for k in ("c", "cm", "s", "sm", "k", "km")}, [], []
        for i in ids:
            z = load(i)
            xs.append(np.stack([np.stack([z[f"{c}_{h}"] for c in ch]) for h in HALVES]))
            ls.append(np.stack([[z["lufs"][ci[c], hi] for c in ch] for hi in range(2)]))
            for k in ys:
                ys[k].append(z[k])
            amp.append(int(z["a"]))
        self.ids = list(ids)
        self.index = {i: j for j, i in enumerate(self.ids)}
        self.X = np.stack(xs)
        self.L = np.asarray(ls, np.float32)
        self.Y = {k: np.stack(v) for k, v in ys.items()}
        self.amp = np.asarray(amp, np.int64)
        self.cls = None

    def set_classes(self, cls_of):
        import numpy as np

        self.cls = np.asarray([1 if cls_of[i] == "crunch" else 0 for i in self.ids], np.int64)

    def inputs(self, rows, halves):
        """(numpy.) x [n, 2, 96, T] normalised with half A's first second masked, cond [n, 5]."""
        import numpy as np

        from learn import full_space as F
        from learn import pretrain_set as PS
        from learn import song_model as SM
        from learn import dial_net as N

        x = SM.norm_feat(PS.dequant(self.X[rows, halves]))
        PS.mask_half_a(x, np.asarray(halves) == 0)
        c = np.stack([N.cond_vec(F.AMPS[self.amp[r]], self.L[r, h]) for r, h in zip(rows, halves)])
        return x.astype(np.float32), c

    def batch(self, rows, halves):
        """A batch in dial_net's order (CPU tensors)."""
        import numpy as np
        import torch

        x, c = self.inputs(rows, halves)
        y = [torch.tensor(self.Y[k][rows]) for k in ("c", "cm", "s", "sm", "k", "km")]
        return (torch.tensor(x), torch.tensor(c), None, *y, torch.tensor(self.amp[rows]),
                torch.tensor(self.cls[rows] if self.cls is not None else -np.ones(len(rows), np.int64)))


def epoch_batches(bank_, ids, seed, batch):
    """-> batches(epoch): the ids shuffled and each given one half, both by (seed, epoch)."""
    rows = [bank_.index[i] for i in ids]

    def batches(ep):
        rng = random.Random(f"{seed}|epoch|{ep}")
        order = list(rows)
        rng.shuffle(order)
        halves = [rng.randrange(2) for _ in order]
        for j in range(0, len(order), batch):
            yield bank_.batch(order[j:j + batch], halves[j:j + batch])
    return batches


def fixed_batches(bank_, ids, batch):
    rows = [bank_.index[i] for i in ids]

    def batches():
        for h in (0, 1):
            for j in range(0, len(rows), batch):
                yield bank_.batch(rows[j:j + batch], [h] * len(rows[j:j + batch]))
    return batches


def predict(bank_, ids, states, batch=128):
    """Each id's readout averaged over both halves: the named heads' medians and probabilities, p(crunch), and per seed
    the same (`seeds`). states: [state dict]."""
    from learn import dial_net as N
    from learn import full_space as F

    nets = [N.load(s, False) for s in states]
    rows = [bank_.index[i] for i in ids]
    acc = {i: [] for i in ids}
    for h in (0, 1):
        x, c = bank_.inputs(rows, [h] * len(rows))
        outs = N.run_nets(nets, x, c, None, batch)
        for j, i in enumerate(ids):
            acc[i].append(N.readout([o[j] for o in outs]))
    out = {}
    for i, rs in acc.items():
        def named(r):
            return {"cont": {k: float(r["a2"][F.CONT.index(k)]) for k in DRIVE_KNOBS},
                    "sw": {k: float(r["sw_p"][F.SW.index(k)]) for k in DRIVE_SWITCHES}, "cls_p": float(r["cls_p"])}
        both = [named(r) for r in rs]
        seeds = []
        for s in range(len(states)):
            one = [{"cont": {k: float(r["a1"][s][F.CONT.index(k)]) for k in DRIVE_KNOBS},
                    "sw": {k: float(r["sw_p_seed"][s][F.SW.index(k)]) for k in DRIVE_SWITCHES},
                    "cls_p": float(r["cls_p_seed"][s])} for r in rs]
            seeds.append(avg(one))
        out[i] = {**avg(both), "seeds": seeds}
    return out


def avg(xs):
    """(Pure.) The mean of readouts ({"cont", "sw", "cls_p"})."""
    return {"cont": {k: sum(x["cont"][k] for x in xs) / len(xs) for k in xs[0]["cont"]},
            "sw": {k: sum(x["sw"][k] for x in xs) / len(xs) for k in xs[0]["sw"]},
            "cls_p": sum(x["cls_p"] for x in xs) / len(xs)}


# --- gradcheck, fit, read, outcome (the msst venv) ----------------------------------------------------------------------------------

def folds_of(pairs):
    return label_folds(sorted({(p["label"], p["amp"], p["cls"]) for p in pairs}))


def gradcheck(data=None, log=print):
    """MPS against CPU on the first real batch of cell (one, 0), seed 0, the main arm. -> gradcheck.json (once)."""
    import torch

    from learn import dial_net as N

    cen = guard(data)
    machine_check()
    pth = paths(data)
    pairs = pair_table(cen, data)
    folds = folds_of(pairs)
    tr, _ = cell_split(pairs, folds, *D.PHASE0_CELLS[0])
    fit, _ = es_split(pairs, tr, tag="one|0")
    bk = Bank(fit[:N.BATCH], data, "main")
    bk.set_classes({p["id"]: p["cls"] for p in pairs})
    b = next(epoch_batches(bk, fit[:N.BATCH], seed_of("main", 0, 0), N.BATCH)(0))
    if not torch.backends.mps.is_available():
        rec = {"device": "cpu", "mps": False, "check": None}
    else:
        chk = N.grad_check(False, b, "mps", seed=seed_of("main", 0, 0))
        rec = {"device": "mps" if chk["pass"] else "cpu", "mps": True, "check": chk,
               "batch": list(b[0].shape), "rule": D.phase0_rules()["gradcheck"]}
    write_once(pth["gradcheck"], {**rec, "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    log(f"GRADCHECK: {json.dumps(rec)}")
    return rec


def fit(data=None, arms=ARMS, log=print):
    """Every cell and seed of each arm (resumable by its state file), then each cell's test readout (outs/)."""
    import torch

    from learn import dial_net as N

    cen = guard(data)
    pth = paths(data)
    if not pth["gradcheck"].exists():
        raise SystemExit("gradcheck first")
    device = json.loads(pth["gradcheck"].read_text())["device"]
    if device == "cpu":
        torch.set_num_threads(6)
    pairs = pair_table(cen, data)
    folds = folds_of(pairs)
    cls_of = {p["id"]: p["cls"] for p in pairs}
    for arm in arms:
        bk = Bank([p["id"] for p in pairs], data, arm)
        bk.set_classes(cls_of)
        for ci, (g, f) in enumerate(D.PHASE0_CELLS):
            tr, te = cell_split(pairs, folds, g, f)
            fit_ids, es_ids = es_split(pairs, tr, tag=f"{g}|{f}")
            states = []
            for s in range(D.PHASE0_SEEDS):
                sp = pth["nets"] / arm / f"{g}-{f}-s{s}.pt"
                if sp.exists():
                    states.append(torch.load(sp))
                    continue
                machine_check()
                disk_guard()
                t0 = time.time()
                sd = seed_of(arm, ci, s)
                state, ep, rec = N.train(False, epoch_batches(bk, fit_ids, sd, N.BATCH), fixed_batches(bk, es_ids, 128),
                                         sd, device)
                _mk(sp.parent)
                tmp = sp.with_name(sp.name + f".tmp{os.getpid()}")
                torch.save(state, tmp)                 # the state, then its row, then the state's name (finding 11):
                append_row(pth["fits"], {"arm": arm, "cell": f"{g}|{f}", "seed": s, "best_epoch": ep,
                                         "epochs": len(rec), "es": rec[-1]["es"], "minutes": (time.time() - t0) / 60,
                                         "fit": len(fit_ids), "es_n": len(es_ids), "test": len(te), "device": device})
                tmp.replace(sp)                        # a crash before this retrains; `fit_rows` keeps the last row
                states.append(state)
                log(f"FIT {arm} {g}|{f} seed {s}: best epoch {ep}, {(time.time() - t0) / 60:.1f} min")
            op = pth["outs"] / arm / f"{g}-{f}.json"
            if not op.exists():
                write_once(op, predict(bk, te, states))
    log("FIT DONE")


def test_rows(pairs, ids, data=None, loader=None):
    """The test rows the pure read takes (labels' named unit values; the label's drive tertile within its amp)."""
    import numpy as np

    load = loader or (lambda i: np.load(paths(data)["features"] / f"{i}.npz"))
    by = {p["id"]: p for p in pairs}
    out = []
    for i in ids:
        z = load(i)
        cont, sw = named_units(z["c"], z["cm"], z["s"], z["sm"])
        p = by[i]
        out.append({"id": i, "di": p["di"], "amp": p["amp"], "cls": p["cls"], "label": p["label"], "cont": cont,
                    "sw": sw})
    return out


def drive_tertiles(rows):
    """(Pure.) Each row's label drive tertile (descriptive, never deciding): the amp's gain knob over the distinct labels
    of that amp (settled by the PR review). rows: [{"label", "amp", "cont"}] -> {id: 0, 1, 2 or None}."""
    edges = {}
    for a in D.AMPS:
        vals = {r["label"]: r["cont"].get(D.GAIN_KNOB[a]) for r in rows if r["amp"] == a}
        edges[a] = D.tertile_edges([v for v in vals.values() if v is not None])
    return {r["id"]: D.tertile_of(r["cont"].get(D.GAIN_KNOB[r["amp"]]), edges[r["amp"]])
            if r["cont"].get(D.GAIN_KNOB[r["amp"]]) is not None else None for r in rows}


def fit_rows(rows):
    """(Pure.) fits.jsonl with one row a (arm, cell, seed): the last (a fit that crashed before its state was named is
    retrained and its row written again)."""
    last = {}
    for r in rows:
        last[(r["arm"], r["cell"], r["seed"])] = r
    return [last[k] for k in sorted(last)]


def pilot_seeds(fits, cell_train_sizes=None):
    """(Pure.) The pilot's seed count. As coded for Phase 0 (kept for the record): the median minutes a fit, scaled by
    the pilot's examples over Phase 0's median training examples a fit, times 64 fits a seed. Like for like (C1, the
    orchestrator's audit corrections 2026-12-17): Phase 0's minutes an example-fit times the pilot's example-fits a
    seed (`board_dial.pilot_example_fits` on the pilot's crossed cells' training sizes), `board_dial.seeds_for`."""
    main = [r for r in fits if r["arm"] == "main"]
    minutes = D.median([r["minutes"] for r in main])
    size = D.median([r["fit"] for r in main])
    scale = D.PILOT_EXAMPLES / size if size else 1.0
    old = None if minutes is None else D.projected_hours_as_coded(minutes, scale)
    out = {"minutes_a_fit": minutes, "scale": scale, "projected_hours": old,
           "seeds_as_coded": D.SEEDS_MIN if old is not None and old > D.SEEDS_HOURS else D.SEEDS_MAX}
    rate = D.phase0_rate(fits)
    if cell_train_sizes is None:
        out["seeds"] = out["seeds_as_coded"]
        return out
    ef = D.pilot_example_fits(cell_train_sizes)
    out.update({"rate_minutes_an_example_fit": rate, "example_fits_a_seed": ef,
                "like_for_like_hours": None if rate is None else D.like_hours(rate, ef),
                "seeds": D.seeds_for(rate, ef)})
    return out


def read(data=None, log=print):
    """report.json (once): DBK's cell with its beside rows and checks."""
    from learn import board as B

    cen = guard(data)
    pth = paths(data)
    pairs = pair_table(cen, data)
    folds = folds_of(pairs)
    fits = fit_rows(rows_of(pth["fits"]))
    prows = prep_rows(data)
    cells, preds, cpreds, trained = {}, {}, {}, {}
    units = {r["id"]: r for r in test_rows(pairs, [p["id"] for p in pairs], data)}
    for g, f in D.PHASE0_CELLS:
        tr, te = cell_split(pairs, folds, g, f)
        cells[f"{g}|{f}"] = {"test": [dict(units[i]) for i in te], "consts": constants([units[i] for i in tr])}
        for arm, dst in (("main", preds), ("control", cpreds)):
            op = pth["outs"] / arm / f"{g}-{f}.json"
            if op.exists():
                dst.update(json.loads(op.read_text()))
            trained[f"{arm}|{g}|{f}"] = sum(1 for r in fits if r["arm"] == arm and r["cell"] == f"{g}|{f}"
                                            and r["es"] is not None and math.isfinite(r["es"]))
    alltest = [r for c in cells.values() for r in c["test"]]
    tert = drive_tertiles(alltest)
    for c in cells.values():
        for r in c["test"]:
            r["drive_t"] = tert[r["id"]]
    once = tested_once(pairs, folds)
    checks = {"every_cell_and_seed_trained": all(v >= D.PHASE0_SEEDS for v in trained.values()),
              "each_pair_tested_once": all(v == 1 for v in once.values()),
              "pairs_match_the_census": len(pairs) == cen["counts"]["phase0"]["pairs"],
              "every_pair_predicted": set(preds) == set(once) and set(cpreds) == set(once),
              "every_mix_rebuilt_exactly": all((prows.get(p["id"]) or {}).get("mix_ok") for p in pairs)}
    doc = read_doc(cells, preds, cpreds, checks)
    doc.update({"schema": SCHEMA, "key": D.KEY_BANK, "pairs": len(pairs), "folds": {"labels": len(folds)},
                "fits": fits, "gradcheck": json.loads(pth["gradcheck"].read_text()),
                "pilot": pilot_seeds(fits),
                "renders": 0, "separations": 0, "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    write_once(pth["report"], doc)
    log(f"READ: {doc['code']}; for the ledger's {D.KEY_BANK}: sha256 {B.file_sha(pth['report'])}")
    return doc


def outcome(data=None, entry=None, log=print):
    """outcome.json (once), after report.json's sha256 is phase_board_dial_bank's on origin/main."""
    from learn import board as B
    from learn import product_parity as PP

    guard(data, entry)
    pth = paths(data)
    e = PP.main_entry() if entry is None else entry
    why = PP.seal_refusal(e, D.KEY_BANK, B.file_sha(pth["report"]))
    if why:
        raise SystemExit(why)
    rep = json.loads(pth["report"].read_text())
    cell = next(c for c in D.DBK_TABLE if c["code"] == rep["code"])
    doc = {"code": rep["code"], "then": cell["then"], "report_sha256": B.file_sha(pth["report"]),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    write_once(pth["outcome"], doc)
    log(f"OUTCOME: {rep['code']}")
    return doc


# =================================================================================================================================
# U4: the pilot's fits and read (DHR), Phase 2's batches and the freeze (ledger phase_board_dial_pilot_amend)
# =================================================================================================================================

PILOT_SCHEMA = {k: f"dial-pilot-{k}-1" for k in ("seeds", "pick", "report", "grow", "freeze", "outcome")}
READ_BOOT = 1000                                   # the bootstrap's resamples in the pilot's reads (A1's, as Phase 0)


def read_root(upto, data=None, refit=False):
    """<data>/board-dial/reads/<the last part read> (the pilot: reads/pilot; Phase 2: reads/batch<n>); DHR-capped's
    re-fit read: reads/<part>-cap200."""
    return D.root(data) / "reads" / (f"{upto}-cap{D.CAP_REFIT}" if refit else upto)


def read_paths(upto, data=None, refit=False):
    r = read_root(upto, data, refit)
    return {"root": r, "nets": r / "nets", "outs": r / "outs", "fits": r / "fits.jsonl", "seeds": r / "seeds.json",
            "pick": r / "pick.json", "gradcheck": r / "gradcheck.json", "report": r / "report.json",
            "grow": r / "grow.json", "freeze": r / "freeze.json", "fnets": r / "freeze-nets",
            "outcome": r / "outcome.json", "fcalls": r / "freeze-calls.json", "fpick": r / "freeze-pick"}


def drt_path(data=None):
    """DRT's report (A4, `learn/dial_drt.py`): <data>/board-dial/realamp/drt.json, {"code": a DRT cell, "removed":
    [heads], ...}, sealed as phase_board_dial_realamp."""
    return D.root(data) / "realamp" / "drt.json"


def drt_outcome_path(data=None):
    """DRT's outcome (DRT_OUTCOME_RULE, the PR #745 review's F6): <data>/board-dial/realamp/outcome.json, {"code",
    "removed", "report_sha256"}, sealed as phase_board_dial_realamp_outcome after the report's audit."""
    return D.root(data) / "realamp" / "outcome.json"


def sealed_pilot(data=None, entry=None):
    """The pilot's read folder whose report.json is origin/main's phase_board_dial_pilot (reads/pilot, or the re-fit
    folder when DHR-capped sent the read there). -> read_paths."""
    from learn import board as B
    from learn import product_parity as PP

    e = PP.main_entry() if entry is None else entry
    rec = (e or {}).get(D.KEY_PILOT) or {}
    if not rec.get("sha256"):
        raise SystemExit(f"origin/main's ledger has no {D.KEY_PILOT}: seal the pilot's report first")
    for refit in (False, True):
        rp = read_paths(D.PILOT_PART, data, refit)
        if rp["report"].exists() and B.file_sha(rp["report"]) == rec["sha256"]:
            return rp
    raise SystemExit(f"no pilot report on this machine is the sealed {D.KEY_PILOT}")


def pilot_result(step, data=None, entry=None):
    """PILOT_GATE_RULE (the PR #739 review's F4): Phase 2's fits ('batch') and the freeze ('freeze') refuse unless the
    pilot's report and outcome are sealed with a cell that leads there, and DRT's record is sealed (but on DHR-fx).
    -> {"paths", "outcome", "drt"}."""
    from learn import board as B
    from learn import product_parity as PP

    e = PP.main_entry() if entry is None else entry
    rp = sealed_pilot(data, e)
    why = PP.seal_refusal(e, D.KEY_PILOT_OUT, B.file_sha(rp["outcome"]) if rp["outcome"].exists() else "none")
    if why:
        raise SystemExit(why)
    out = json.loads(rp["outcome"].read_text())
    if e[D.KEY_PILOT_OUT].get("code") != out["code"]:
        raise SystemExit(f"{D.KEY_PILOT_OUT}'s code is not outcome.json's")
    drt = None
    if e.get(D.KEY_REALAMP_OUT):                         # DRT_OUTCOME_RULE (F6): the cell from the sealed outcome only
        for key, path in ((D.KEY_REALAMP, drt_path(data)), (D.KEY_REALAMP_OUT, drt_outcome_path(data))):
            why = PP.seal_refusal(e, key, B.file_sha(path) if path.exists() else "none")
            if why:
                raise SystemExit(why)
        drt = {**json.loads(drt_outcome_path(data).read_text()), "sha256": B.file_sha(drt_outcome_path(data))}
        if drt.get("report_sha256") != e[D.KEY_REALAMP]["sha256"]:
            raise SystemExit(f"{drt_outcome_path(data)} is not the sealed report's outcome")
        if e[D.KEY_REALAMP_OUT].get("code") != drt.get("code"):
            raise SystemExit(f"{D.KEY_REALAMP_OUT}'s code is not outcome.json's")
        if not isinstance(drt.get("removed"), list):
            raise SystemExit(f"{drt_outcome_path(data)}: no 'removed' list")
    why = D.pilot_gate(step, out["code"], drt and drt.get("code"))
    if why:
        raise SystemExit(why)
    return {"paths": rp, "outcome": out, "drt": None if out["code"] in D.NO_DRT_CELLS else drt}


def parts_upto(upto):
    """(Pure.) The parts a read trains on: the pilot, then each batch up to `upto`."""
    out = []
    for n in range(0, 1000):
        out.append(D.part_name(n))
        if out[-1] == upto:
            return out
    raise SystemExit(f"no part {upto!r}")


# --- the example table and the folds (pure) ---------------------------------------------------------------------------------------

def example_table(draws, render_rows, feature_ids):
    """(Pure.) The examples a read takes: drawn, rendered (or its alternate), with features. draws: [draw.json];
    render_rows: {id: render row}; feature_ids: set. -> [{"id", "part", "group", "window", "di", "centre", "cls",
    "amp", "render_lufs"}]: the preset as rendered (its alternate when C3 refused the first)."""
    out = []
    for d in draws:
        for e in d["examples"]:
            r = render_rows.get(e["id"])
            if r is None or r.get("refused_all") or e["id"] not in feature_ids:
                continue
            p = e if not r["alt"] else e["alternates"][r["alt"] - 1]
            out.append({"id": e["id"], "part": d["part"], "group": e["group"], "window": e["window"], "di": e["di"],
                        "centre": p["centre"] if p["cls"] is not None else None, "centre_any": p["centre"],
                        "cls": p["cls"], "amp": p["amp"], "render_lufs": r["lufs"]})
    return out


def fold_rows(table, k=D.LABEL_FOLDS, seed=D.DIAL_SEED):
    """(Pure.) C4: each example's fold, by its centre's capture (jitter draws) or its own id (wide draws). -> the rows
    with "fold" and "label" (the gate's label clustering: the centre key; a wide draw is its own)."""
    labels = sorted({(r["centre"], r["amp"], r["cls"]) for r in table if r["centre"]})
    seen, uniq = set(), []
    for key, amp, cls in labels:
        if key not in seen:
            seen.add(key)
            uniq.append((key, amp, cls))
    folds = D.capture_folds(uniq, k, seed)
    return [dict(r, fold=D.example_fold(r, folds), label=r["centre"] or f"wide:{r['id']}") for r in table]


def crossed_tested_once(rows):
    """(Pure.) Every example tested exactly once over A5's crossed cells."""
    seen = {}
    for g, f in D.PHASE0_CELLS:
        for i in D.pilot_split(rows, g, f)[1]:
            seen[i] = seen.get(i, 0) + 1
    return {r["id"]: seen.get(r["id"], 0) for r in rows}


def cen_rows(rows, ids, centres):
    """(Pure.) Cen's rows for a cell: each training jitter draw's centre once, its own label values (centres.json)
    with the centre's class. -> [{"label", "amp", "cls", "cont", "sw", "cat"}]."""
    by = {r["id"]: r for r in rows}
    seen, out = set(), []
    for i in sorted(ids):
        r = by[i]
        if not r["centre"] or r["centre"] in seen:
            continue
        seen.add(r["centre"])
        c = centres[r["centre"]]
        out.append({"label": r["centre"], "amp": c["amp"], "cls": r["cls"], "cont": c["cont"], "sw": c["sw"],
                    "cat": c["cat"]})
    return out


def cell_consts(crows):
    """(Pure.) A cell's baselines: Cen per (amp, class) (`board_dial.centres`) with the mics' mode, and per amp the
    class-blind centre (beside)."""
    cen = D.centres(crows)
    for key in cen["cells"]:
        a, c = key.split("|")
        mine = [r for r in crows if r["amp"] == a and r["cls"] == c] or [r for r in crows if r["amp"] == a]
        cen["cells"][key]["cat"] = D.centre_cat(mine)
    blind = {a: D.centre_of([r for r in crows if r["amp"] == a]) for a in D.AMPS}
    return {"given": cen, "blind": blind}


def truth_rows(rows, units):
    """(Pure.) rows joined with each example's truth (units: {id: {"cont", "sw", "cat"}} from encode_named)."""
    return [dict(r, **units[r["id"]]) for r in rows]


def head_gate_rows(test, preds, consts, head, part, which="cen"):
    """(Pure.) One head's gate rows on a cell's test rows. which: 'cen' (A1: Cen at the predicted class), 'given' (the
    true class's centre; wide draws left out) or 'blind' (the amp's centre). part: 'cont', 'sw' or 'cat'."""
    out = []
    for r in test:
        y = r[part].get(head)
        if y is None:
            continue
        p = preds[r["id"]]
        if which == "blind":
            cell = consts["blind"][r["amp"]]
        else:
            cls = ("crunch" if p["cls_p"] > 0.5 else "clean") if which == "cen" else r["cls"]
            if cls is None:
                continue
            cell = consts["given"]["cells"][f"{r['amp']}|{cls}"]
        base = cell.get(part, {}).get(head)
        if base is None:
            continue
        m = p[part][head]
        row = {"cluster": r["di"], "label": r["label"], "y": y, "id": r["id"], "group": r["group"],
               "quiet": D.quiet(r["render_lufs"]), "cls": r["cls"]}
        if part == "cont":
            row.update(model=m, base=base)
        elif part == "sw":
            row.update(p=m, base_call=base)
        else:
            row.update(k=m, base=base)
        out.append(row)
    return out


def class_gate_rows(test, preds):
    return [{"cluster": r["di"], "label": r["label"], "y": int(r["cls"] == "crunch"), "p": preds[r["id"]]["cls_p"],
             "id": r["id"], "group": r["group"], "quiet": D.quiet(r["render_lufs"])} for r in test if r["cls"]]


def effect_auc_rows(cells, preds, e):
    """(Pure.) EFFECTS_BESIDE_RULE's rows for one effect switch over every cell's test rows: the truth (on 1) and the
    ensemble p, clustered by DI file and by label."""
    return [{"cluster": r["di"], "label": r["label"], "y": int(r["sw"][e]), "p": preds[r["id"]]["sw"][e]}
            for c in cells.values() for r in c["test"] if r["sw"].get(e) is not None and r["id"] in preds]


def effects_beside(cells, preds, n=1000):
    """EFFECTS_BESIDE_RULE (the pilot audit's call, report-only): each effect switch's threshold-free AUC with its 90%
    interval (the wider clustering) and its on-calls (p above 0.5: all, right, truly on)."""
    out = {}
    for e in D.EFFECT_SWITCHES:
        rows = effect_auc_rows(cells, preds, e)
        g = D.gate_class(rows, n)
        on = [r for r in rows if r["p"] > 0.5]
        out[e] = {"auc": g["auc"], "lo90": g["lo90"], "hi90": g["hi90"], "n": len(rows),
                  "on_calls": len(on), "on_right": sum(r["y"] for r in on), "truly_on": sum(r["y"] for r in rows)}
    return out


def read_class_counts(upto, data=None, entry=None):
    """CLASS_COUNTS_RULE for a read: every part's draw as drawn and as rendered (its render rows' alternates)."""
    from learn import dial_fans as DF

    out = {}
    for part in parts_upto(upto):
        d = DF.sealed_draw(part, data, entry)
        r = DF.rows_by_id(DF.fan_paths(part, data)["rows"], "render")
        out[part] = D.class_counts(d["examples"], {i: x.get("alt") or 0 for i, x in r.items()
                                                   if not x.get("refused_all")})
    return out


def part_of(head):
    from learn import full_space as F

    return "cont" if head in F.CONT else "sw" if head in F.SW else "cat"


def head_gate(head, rows, n=1000):
    """(Pure apart from the bootstrap.) A1's gate on rows, read by the head's part, so every switch of the full space
    (not only the named ones `board_dial.head_kind` knows) is read as a switch: the class head by its AUC
    (`board_dial.ship_gate`), a switch by `gate_switch`, a knob by `gate_cont`, the mics by `gate_cat`."""
    if head == D.CLASS_HEAD:
        return D.ship_gate(head, rows, n)
    part = part_of(head)
    if part == "cat":
        g = D.gate_cat(rows, n)
        kind = "cat"
    elif part == "sw":
        g = D.gate_switch(rows, n)
        kind = "switch"
    else:
        g = D.gate_cont(rows, n)
        kind = "cont"
    return {"head": head, "kind": kind, **g, "ships": g["decided_better"]}


def gate_set(cells, preds, heads, n=1000, which="cen", keep=None):
    """(Pure apart from the bootstrap.) Each head's gate over every crossed cell's test rows. keep: a row filter (C3's
    beside cut, a player group). -> {head: gate}."""
    out = {}
    for h in heads:
        if h == D.CLASS_HEAD:
            rows = [r for c in sorted(cells) for r in class_gate_rows(cells[c]["test"], preds)]
        else:
            rows = [r for c in sorted(cells) for r in head_gate_rows(cells[c]["test"], preds, cells[c]["consts"], h,
                                                                       part_of(h), which)]
        if keep is not None:
            rows = [r for r in rows if keep(r)]
        out[h] = head_gate(h, rows, n) if rows else None
    return out


def gate_rows_of(cells, preds, head, which="cen"):
    if head == D.CLASS_HEAD:
        return [r for c in sorted(cells) for r in class_gate_rows(cells[c]["test"], preds)]
    return [r for c in sorted(cells) for r in head_gate_rows(cells[c]["test"], preds, cells[c]["consts"], head,
                                                               part_of(head), which)]


def paired_rows(cells, preds_t, preds_p, head):
    """(Pure.) dial-t against dial-p on the same test rows: rows with dial-t as the model and dial-p as the base."""
    part = part_of(head)
    out = []
    for c in sorted(cells):
        for r in cells[c]["test"]:
            y = r[part].get(head)
            if y is None:
                continue
            row = {"cluster": r["di"], "label": r["label"], "y": y, "group": r["group"]}
            if part == "cont":
                row.update(model=preds_t[r["id"]]["cont"][head], base=preds_p[r["id"]]["cont"][head])
            elif part == "sw":
                row.update(p=preds_t[r["id"]]["sw"][head], base_call=int(preds_p[r["id"]]["sw"][head] > 0.5))
            else:
                continue
            out.append(row)
    return out


def worse(g):
    """(Pure.) dial-t decided worse than dial-p on a paired gate."""
    if g is None or g.get("lo90") is None:
        return False
    return g["lo90"] > 0 if g["kind"] == "cont" else g["hi90"] < 0


def named_heads():
    return (D.CLASS_HEAD,) + D.DRIVE_HEADS + D.EFFECT_SWITCHES


def all_heads():
    from learn import full_space as F

    return (D.CLASS_HEAD,) + tuple(F.CONT) + tuple(F.SW) + tuple(F.CAT)


def pick_doc(cells, preds_by_net, n=1000):
    """(Pure apart from the bootstrap.) NET_PICK_RULE on the crossed cells at full size. preds_by_net: {net: preds}."""
    from learn import full_space as F

    t, p = preds_by_net[D.NETS[1]], preds_by_net[D.NETS[0]]
    timed = [h for h in list(F.CONT) + list(F.SW) if D.time_effect_head(h)]
    better, rows_better = [], {}
    for h in timed:
        rows = paired_rows(cells, t, p, h)
        if not rows:
            continue
        g = head_gate(h, rows, n)
        rows_better[h] = g
        if g["decided_better"]:
            better.append(h)
    worse_by = {}
    for grp in D.GROUPS:
        worse_by[grp] = []
        for h in D.DRIVE_HEADS + D.EFFECT_SWITCHES:
            rows = [r for r in paired_rows(cells, t, p, h) if r["group"] == grp]
            if rows and worse(head_gate(h, rows, n)):
                worse_by[grp].append(h)
        cl_t = [{"cluster": r["cluster"], "label": r["label"], "y": r["y"], "p": t[r["id"]]["cls_p"]}
                for c in sorted(cells) for r in class_gate_rows(cells[c]["test"], t) if r["group"] == grp]
        cl_p = [{"cluster": r["cluster"], "label": r["label"], "y": r["y"], "p": p[r["id"]]["cls_p"]}
                for c in sorted(cells) for r in class_gate_rows(cells[c]["test"], p) if r["group"] == grp]
        if cl_t and cl_p:
            at, ap = D.gate_class(cl_t, n), D.gate_class(cl_p, n)
            if at["hi90"] is not None and ap["lo90"] is not None and at["hi90"] < ap["lo90"]:
                worse_by[grp].append(D.CLASS_HEAD)
    net, why = D.net_pick(better, worse_by)
    return {"schema": PILOT_SCHEMA["pick"], "net": net, "why": why, "better": sorted(better), "worse_by_group": worse_by,
            "time_effect_gates": rows_better, "rule": D.NET_PICK_RULE}


def dhr_doc(cells, preds, curve_preds, fits, n=1000):
    """(Pure apart from the bootstrap.) The pilot's read: the named heads' gates (A1, Cen at the predicted class), the
    true-class and class-blind constants beside, C3's beside rows (renders under -50 LUFS left out, never deciding),
    each held-out player group beside, the curve, C2's capped rows, DHR's cell, the multiplicity line; every head's gate
    and one-sided p (for the freeze's ship list)."""
    named = named_heads()
    gates = gate_set(cells, preds, named, n)
    beside = {"true_class": gate_set(cells, preds, named[1:], n, "given"),
              "class_blind": gate_set(cells, preds, named[1:], n, "blind"),
              "quiet_left_out": gate_set(cells, preds, named, n, keep=lambda r: not r["quiet"]),
              "by_group": {g: gate_set(cells, preds, named, n, keep=lambda r, g=g: r["group"] == g) for g in D.GROUPS}}
    curve = {pt: gate_set(cells, cp, named, n) for pt, cp in sorted(curve_preds.items())}
    curve["p100"] = gates
    rising = {h: D.curve_rising({pt: curve.get(pt, {}).get(h) for pt in ("p25", "p50", "p100")})
              for h in D.EFFECT_SWITCHES}
    capped_fits = [f for f in fits if D.capped(f)]
    capped_heads = set(named) if any(f["point"] == "p100" for f in capped_fits) else set()
    dhr = D.dhr_read({h: g for h, g in gates.items() if g is not None}, rising, capped_heads)
    every = gate_set(cells, preds, all_heads(), n)
    ps = {h: (D.one_sided_p(gate_rows_of(cells, preds, h), g, D.HOLM_BOOT) if g and g["ships"] else None)
          for h, g in every.items()}
    shipped = sorted(h for h, g in gates.items() if g and g["ships"])
    by_point = {pt: sorted(f"{f['cell']} s{f['seed']}" for f in capped_fits if f["point"] == pt)
                for pt in [c[0] for c in D.CURVE]}
    return {"gates": gates, "beside": beside, "curve": curve, "rising": rising,
            "rising_beside": {"capped_fits_by_point": by_point,
                              "note": ("a curve fit cut by the cap can flatten a rising effect curve (DHR-drive-grow "
                                       "to DHR-drive-freeze): the capped fits at each curve point, beside")},
            "checks": {"capped_fits": [{k: f[k] for k in ("net", "point", "cell", "seed", "epochs", "best_epoch")}
                                       for f in capped_fits],
                       "cut_by_cap": sum(D.cut_by_cap(f) for f in fits), "fits": len(fits),
                       "capped_heads": sorted(capped_heads)},
            "dhr": dhr, "code": dhr["code"],
            "multiplicity": {"heads_read": len(named), "expected_by_chance": D.expected_by_chance(len(named)),
                             "decided_better": shipped, "rule": D.MULTIPLICITY_RULE,
                             "p_one_sided": {h: ps.get(h) for h in named}},
            "every_head": {"gates": every, "p_one_sided": ps, "p_rule": D.HOLM_RULE,
                           "holm_preview": D.holm_ship(every, ps)}}


# --- the fan bank (numpy and torch, the msst venv) ----------------------------------------------------------------------------------

class FanBank(Bank):
    """The examples' features in memory (the main arm: stem and mix), with dial-t's lag input [N, 2 halves, 8, 48] and
    the class (-1: a wide draw)."""

    def __init__(self, ids, loader):
        import numpy as np

        xs, ls, gs, ys, amp, cls = [], [], [], {k: [] for k in ("c", "cm", "s", "sm", "k", "km")}, [], []
        for i in ids:
            z = loader(i)
            xs.append(np.stack([np.stack([z[f"{c}_{h}"] for c in ("stem", "mix")]) for h in HALVES]))
            ls.append(np.stack([[z["lufs"][ci, hi] for ci in range(2)] for hi in range(2)]))
            gs.append(np.stack([z[f"lag_{h}"] for h in HALVES]))
            for k in ys:
                ys[k].append(z[k])
            amp.append(int(z["a"]))
            cls.append(int(z["cls"]))
        self.ids = list(ids)
        self.index = {i: j for j, i in enumerate(self.ids)}
        self.X = np.stack(xs)
        self.L = np.asarray(ls, np.float32)
        self.G = np.stack(gs).astype(np.float32)
        self.Y = {k: np.stack(v) for k, v in ys.items()}
        self.amp = np.asarray(amp, np.int64)
        self.cls = np.asarray(cls, np.int64)
        self.lag = False

    def batch(self, rows, halves):
        import torch

        b = list(super().batch(rows, halves))
        b[2] = torch.tensor(self.G[rows, halves]) if self.lag else None
        return tuple(b)


def predict_fan(bank_, ids, states, lag, batch=128):
    """Each id's readout over both halves and every seed (`dial_net.readout` on 2 x seeds outputs): every head's value
    in full_space's order (cont medians, switch probabilities, mic picks), p(crunch), and per seed the named heads."""
    from learn import dial_net as N
    from learn import full_space as F

    nets = [N.load(s, lag) for s in states]
    rows = [bank_.index[i] for i in ids]
    per = {i: [[] for _ in states] for i in ids}
    for h in (0, 1):
        x, c = bank_.inputs(rows, [h] * len(rows))
        g = bank_.G[rows, h] if lag else None
        outs = N.run_nets(nets, x, c, g, batch)
        for s in range(len(states)):
            for j, i in enumerate(ids):
                per[i][s].append(outs[s][j])
    out = {}
    for i, by_seed in per.items():
        r = N.readout([o for os_ in by_seed for o in os_])
        out[i] = {"cont": {k: float(v) for k, v in zip(F.CONT, r["a2"])},
                  "sw": {k: float(v) for k, v in zip(F.SW, r["sw_p"])},
                  "cat": {k: int(v) for k, v in zip(F.CAT, r["mics"])}, "cls_p": float(r["cls_p"]),
                  "seeds": []}
        for os_ in by_seed:
            q = N.readout(os_)
            out[i]["seeds"].append({"cont": {k: float(q["a2"][F.CONT.index(k)]) for k in D.DRIVE_KNOBS},
                                    "sw": {k: float(q["sw_p"][F.SW.index(k)])
                                           for k in D.DRIVE_SWITCHES + D.EFFECT_SWITCHES},
                                    "cls_p": float(q["cls_p"])})
    return out


# --- the loaders (read only) --------------------------------------------------------------------------------------------------------

def fan_inputs(upto, data=None, entry=None):
    """The parts' sealed draws, render rows, feature ids and centres; -> (table rows with folds, loader, centres)."""
    import numpy as np

    from learn import dial_fans as DF

    draws, ren, feats, cents, roots = [], {}, set(), {}, {}
    for part in parts_upto(upto):
        d = DF.sealed_draw(part, data, entry)
        pth = DF.fan_paths(part, data)
        draws.append(d)
        r = DF.rows_by_id(pth["rows"], "render")
        ren.update(r)
        f = set(DF.rows_by_id(pth["rows"], "features"))
        feats |= f
        for i in f:
            roots[i] = pth["features"]
        if not pth["centres"].exists():
            raise SystemExit(f"{pth['centres']}: no centres (the features step writes them)")
        cents.update(json.loads(pth["centres"].read_text())["centres"])
    rows = fold_rows(example_table(draws, ren, feats))
    return rows, (lambda i: np.load(roots[i] / f"{i}.npz")), cents


def truth_units(rows, loader):
    from learn import dial_fans as DF

    out = {}
    for r in rows:
        z = loader(r["id"])
        out[r["id"]] = DF.encode_named(z["c"], z["cm"], z["s"], z["sm"], z["k"], z["km"])
    return out


def pilot_guard(data=None, entry=None):
    from learn import dial_fans as DF

    return DF.guard_amend(data, entry)


# --- the commands (the msst venv) ----------------------------------------------------------------------------------------------------

def pilot_gradcheck(upto=D.PILOT_PART, data=None, log=print):
    """MPS against CPU on dial-t's first real batch (the lag branch's; dial-p's body is the same) -> gradcheck.json."""
    import torch

    from learn import dial_net as N

    pilot_guard(data)
    machine_check()
    rp = read_paths(upto, data)
    rows, loader, _ = fan_inputs(upto, data)
    tr, _ = D.pilot_split(rows, *D.PHASE0_CELLS[0])
    fit_ids, _ = es_split(rows, tr, tag="pilot|one|0")
    bk = FanBank(fit_ids[:N.BATCH], loader)
    bk.lag = True
    b = next(epoch_batches(bk, fit_ids[:N.BATCH], D.DIAL_SEED, N.BATCH)(0))
    if not torch.backends.mps.is_available():
        rec = {"device": "cpu", "mps": False, "check": None}
    else:
        chk = N.grad_check(True, b, "mps", seed=D.DIAL_SEED)
        rec = {"device": "mps" if chk["pass"] else "cpu", "mps": True, "check": chk, "batch": list(b[0].shape)}
    write_once(rp["gradcheck"], {**rec, "net": D.NETS[1], "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    log(f"GRADCHECK: {json.dumps(rec)}")
    return rec


def fan_seed(net, point, ci, s):
    return D.DIAL_SEED + 100000 + 10000 * D.NETS.index(net) + 1000 * [c[0] for c in D.CURVE].index(point) + 10 * ci + s


def pilot_cells(rows, units, cents):
    cells = {}
    for ci, (g, f) in enumerate(D.PHASE0_CELLS):
        tr, te = D.pilot_split(rows, g, f)
        by = {r["id"]: r for r in rows}
        cells[f"{g}|{f}"] = {"train": tr, "test": truth_rows([by[i] for i in te], units),
                             "consts": cell_consts(cen_rows(rows, tr, cents)), "ci": ci, "g": g, "f": f}
    return cells


def fit_paths(upto, data=None, refit=False, entry=None):
    """(rp, pp): this read's folder and the pilot's (its gradient check, seeds and net pick). The pilot's own read: the
    same folder. A batch: the sealed pilot folder, after PILOT_GATE_RULE's 'batch' check (F4)."""
    rp = read_paths(upto, data, refit)
    if upto == D.PILOT_PART:
        return rp, rp
    return rp, pilot_result("batch", data, entry)["paths"]


def refit_source(upto, data=None):
    """DHR-capped's re-fit (DHR_CAPPED_THEN): the original read must be DHR-capped, and the re-fit runs once. -> the
    original folder's last fit row per (net, point, cell, seed)."""
    rp0 = read_paths(upto, data)
    if not rp0["report"].exists():
        raise SystemExit(f"{rp0['report']}: no read to re-fit")
    if json.loads(rp0["report"].read_text())["code"] != D.DHR_CAPPED:
        raise SystemExit("the re-fit follows a DHR-capped read only")
    return rp0, {(r["net"], r["point"], r["cell"], r["seed"]): r for r in fit_rows_pilot(rows_of(rp0["fits"]))}


def pilot_fit(upto=D.PILOT_PART, data=None, refit=False, log=print):
    """The pilot's fits (PILOT_FIT_ORDER; resumable by state file): seeds.json once (C1), both nets at full size in
    every crossed cell and seed, the net pick (pick.json once), the picked net's curve points; each cell's test
    readout in outs/<net>/<point>/. Phase 2's reads (upto a batch; F4's guard) fit the pilot's picked net at full size
    only. refit (DHR_CAPPED_THEN): into reads/<part>-cap200, each fit the DHR-capped read ran to the cap re-fitted at
    the cap 200 with its own seed, every other fit's state and row copied unchanged."""
    import shutil

    pilot_guard(data)
    rp, pp = fit_paths(upto, data, refit)                 # a batch: F4's guard, before anything heavy
    import torch

    from learn import dial_net as N

    src = None
    if refit:
        rp0, src = refit_source(upto, data)
        for k in ("gradcheck", "seeds"):
            if not rp[k].exists() and rp0[k].exists():
                _mk(rp[k].parent)
                shutil.copyfile(rp0[k], rp[k])
    if not pp["gradcheck"].exists():
        raise SystemExit("pilot-gradcheck first")
    device = json.loads(pp["gradcheck"].read_text())["device"]
    if device == "cpu":
        torch.set_num_threads(6)
    rows, loader, cents = fan_inputs(upto, data)
    by = {r["id"]: r for r in rows}
    cells = pilot_cells(rows, truth_units(rows, loader), cents)
    if not pp["seeds"].exists():
        p0 = json.loads(paths(data)["report"].read_text())["fits"]
        sizes = [len(c["train"]) for c in cells.values()]
        write_once(pp["seeds"], {"schema": PILOT_SCHEMA["seeds"], **pilot_seeds(p0, sizes),
                                 "by": D.CORRECTIONS_BY, "rule": D.CORRECTIONS["C1"]})
    seeds = json.loads(pp["seeds"].read_text())["seeds"]
    bk = FanBank([r["id"] for r in rows], loader)

    def run(net, point):
        bk.lag = net == D.NETS[1]
        for c in cells.values():
            tr = D.curve_subset(by, c["train"], point, tag=f"{c['g']}|{c['f']}")
            fit_ids, es_ids = es_split(rows, tr, tag=f"pilot|{c['g']}|{c['f']}|{point}")
            states = []
            for s in range(seeds):
                sp = rp["nets"] / net / point / f"{c['g']}-{c['f']}-s{s}.pt"
                if sp.exists():
                    states.append(torch.load(sp))
                    continue
                old = (src or {}).get((net, point, f"{c['g']}|{c['f']}", s))
                if old is not None and not D.capped(old):          # the re-fit copies every uncapped fit unchanged
                    _mk(sp.parent)
                    sp0 = rp0["nets"] / net / point / sp.name
                    shutil.copyfile(sp0, sp)
                    append_row(rp["fits"], {**old, "copied_from": rp0["root"].name})
                    states.append(torch.load(sp))
                    continue
                machine_check()
                disk_guard()
                t0 = time.time()
                sd = fan_seed(net, point, c["ci"], s)
                cap = D.CAP_REFIT if refit else D.PILOT_EPOCHS
                state, ep, rec = N.train(bk.lag, epoch_batches(bk, fit_ids, sd, N.BATCH),
                                         fixed_batches(bk, es_ids, 128), sd, device, epochs=cap)
                _mk(sp.parent)
                tmp = sp.with_name(sp.name + f".tmp{os.getpid()}")
                torch.save(state, tmp)
                row = {"net": net, "point": point, "cell": f"{c['g']}|{c['f']}", "seed": s, "best_epoch": ep,
                       "epochs": len(rec), "cap": cap, "es": rec[-1]["es"], "minutes": (time.time() - t0) / 60,
                       "fit": len(fit_ids), "es_n": len(es_ids), "test": len(c["test"]), "device": device}
                row.update(capped=D.capped(row), cut_by_cap=D.cut_by_cap(row))
                append_row(rp["fits"], row)
                tmp.replace(sp)
                states.append(state)
                log(f"FIT {net} {point} {c['g']}|{c['f']} seed {s}: best epoch {ep} of {len(rec)}"
                    f"{' (CAPPED)' if row['capped'] else ''}, {row['minutes']:.1f} min")
            op = rp["outs"] / net / point / f"{c['g']}-{c['f']}.json"
            if not op.exists():
                write_once(op, predict_fan(bk, [r["id"] for r in c["test"]], states, bk.lag))
    if upto == D.PILOT_PART:
        for net in D.NETS:
            run(net, "p100")
        if not rp["pick"].exists():
            pb = {net: outs_of(rp, net, "p100", cells) for net in D.NETS}
            write_once(rp["pick"], pick_doc(cells, pb, READ_BOOT))
        net = json.loads(rp["pick"].read_text())["net"]
        for point in [c[0] for c in D.CURVE if c[0] != "p100"]:
            run(net, point)
    else:
        if not pp["pick"].exists():
            raise SystemExit("the pilot's net pick is missing: Phase 2 follows the pilot's read")
        run(json.loads(pp["pick"].read_text())["net"], "p100")
    log("PILOT FIT DONE")


def outs_of(rp, net, point, cells):
    out = {}
    for c in cells.values():
        p = rp["outs"] / net / point / f"{c['g']}-{c['f']}.json"
        if p.exists():
            out.update(json.loads(p.read_text()))
    return out


def pilot_read(upto=D.PILOT_PART, data=None, refit=False, log=print):
    """report.json (once): the picked net's crossed read (`dhr_doc`) with its checks; on Phase 2 reads, the same at
    full size, and grow.json against the previous read (GROW_RULE with the disk rule). refit: DHR-capped's re-fit
    folder's read (DHR_CAPPED_THEN), once."""
    from learn import board as B
    from learn import dial_fans as DF
    from learn import pretrain_set as PS

    pilot_guard(data)
    rp, pp = fit_paths(upto, data, refit)
    if refit:
        refit_source(upto, data)
    rows, loader, cents = fan_inputs(upto, data)
    cells = pilot_cells(rows, truth_units(rows, loader), cents)
    pick = json.loads(pp["pick"].read_text())
    net = pick["net"]
    fits = fit_rows_pilot(rows_of(rp["fits"]))
    preds = outs_of(rp, net, "p100", cells)
    curve = {pt: outs_of(rp, net, pt, cells) for pt in [c[0] for c in D.CURVE if c[0] != "p100"]} \
        if upto == D.PILOT_PART else {}
    once = crossed_tested_once(rows)
    seeds = json.loads(pp["seeds"].read_text())["seeds"]
    want = {(net, "p100")} | ({(n_, "p100") for n_ in D.NETS} | {(net, pt) for pt in curve}
                              if upto == D.PILOT_PART else set())
    trained = {k: sum(1 for f in fits if (f["net"], f["point"]) == k and f["es"] is not None
                      and math.isfinite(f["es"])) for k in want}
    checks = {"every_cell_and_seed_trained": all(v >= seeds * len(D.PHASE0_CELLS) for v in trained.values()),
              "each_example_tested_once": all(v == 1 for v in once.values()),
              "every_example_predicted": set(preds) == set(once)}
    doc = dhr_doc(cells, preds, curve, [f for f in fits if f["net"] == net], READ_BOOT)
    doc["effects_beside"] = {"rule": D.EFFECTS_BESIDE_RULE, "by": D.AUDIT_CALLS_BY,
                             "effects": effects_beside(cells, preds, READ_BOOT)}
    doc["class_counts"] = {"rule": D.CLASS_COUNTS_RULE, "by": D.AUDIT_CALLS_BY,
                           "parts": read_class_counts(upto, data)}
    if not all(checks.values()):
        doc["code"] = DHR_FAULT
        doc["dhr"] = {**doc["dhr"], "code": DHR_FAULT, "cell_before_the_fault": doc["dhr"]["code"],
                      "then": "fix, rerun once"}
    doc.update({"schema": PILOT_SCHEMA["report"], "key": D.KEY_PILOT if upto == D.PILOT_PART else
                f"{D.KEY}_{upto}", "upto": upto, "parts": parts_upto(upto), "net": net, "pick": pick,
                "examples": len(rows), "by_group": {g: sum(r["group"] == g for r in rows) for g in D.GROUPS},
                "seeds": seeds, "checks_ok": all(checks.values()), "checks_list": checks, "fits": fits,
                "refit": bool(refit), "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    write_once(rp["report"], doc)
    log(f"PILOT READ {upto}: {doc['code']}; report.json sha256 {B.file_sha(rp['report'])}")
    if upto != D.PILOT_PART:
        prev = parts_upto(upto)[-2]
        prev_rp = pp if prev == D.PILOT_PART else read_paths(prev, data)
        before = json.loads(prev_rp["report"].read_text())["gates"]
        mb = json.loads(DF.fan_paths(upto, data)["verify"].read_text())["stems"]["mb_an_example"]
        g = D.grow_step(before, doc["gates"], PS.free_gb(), mb)
        fx_before = previous_effects(prev, prev_rp, net, data)
        flat = D.effects_flat(fx_before, doc["effects_beside"]["effects"], g["grow"])
        write_once(rp["grow"], {"schema": PILOT_SCHEMA["grow"], **g, "before": prev, "after": upto,
                                "effects_beside": {"before": fx_before, "after": doc["effects_beside"]["effects"],
                                                   **flat, "rule": D.EFFECTS_BESIDE_RULE, "report_only": True},
                                "time": time.strftime("%Y-%m-%d %H:%M:%S")})
        log(f"GROW: {g['why']}" + ("; EFFECTS FLAT (report-only)" if flat["flat"] else ""))
    return doc


def previous_effects(prev, prev_rp, net, data=None):
    """The previous read's effects beside: its report's, or (the pilot's report predates the audit's call) recomputed
    from its stored full-size outputs on its own cells."""
    rep_ = json.loads(prev_rp["report"].read_text())
    if rep_.get("effects_beside"):
        return rep_["effects_beside"]["effects"]
    rows, loader, cents = fan_inputs(prev, data)
    cells = pilot_cells(rows, truth_units(rows, loader), cents)
    return effects_beside(cells, outs_of(prev_rp, net, "p100", cells), READ_BOOT)


def pilot_effects(upto=D.PILOT_PART, data=None, log=print):
    """EFFECTS_BESIDE_RULE on a read already written (report-only; writes effects.json beside, never the report): the
    pilot's, whose report predates the audit's call."""
    pilot_guard(data)
    rp, pp = fit_paths(upto, data)
    net = json.loads(pp["pick"].read_text())["net"]
    rows, loader, cents = fan_inputs(upto, data)
    cells = pilot_cells(rows, truth_units(rows, loader), cents)
    doc = {"rule": D.EFFECTS_BESIDE_RULE, "by": D.AUDIT_CALLS_BY, "report_only": True,
           "effects": effects_beside(cells, outs_of(rp, net, "p100", cells), READ_BOOT),
           "class_counts": read_class_counts(upto, data), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    (rp["root"] / "effects.json").write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    log(f"EFFECTS {upto}: {json.dumps(doc['effects'])}")
    return doc


DHR_FAULT = "DHR-fault"                              # a failed check (a fit missing, an example not tested once)


def pilot_outcome(data=None, refit=False, entry=None, log=print):
    """outcome.json (once) in the pilot's read folder, after its report.json's sha256 is origin/main's
    phase_board_dial_pilot: the DHR cell and its then. A DHR-fault or DHR-capped report has no outcome (a check stop,
    not a cell). Its sha256 and code are sealed as phase_board_dial_pilot_outcome."""
    from learn import board as B
    from learn import product_parity as PP

    pilot_guard(data, entry)
    e = PP.main_entry() if entry is None else entry
    rp = read_paths(D.PILOT_PART, data, refit)
    why = PP.seal_refusal(e, D.KEY_PILOT, B.file_sha(rp["report"]) if rp["report"].exists() else "none")
    if why:
        raise SystemExit(why)
    rep_ = json.loads(rp["report"].read_text())
    cell = next((c for c in D.DHR_TABLE if c["code"] == rep_["code"]), None)
    if cell is None:
        raise SystemExit(f"{rep_['code']} is a check stop, not a cell: no outcome "
                         f"({D.DHR_CAPPED_THEN if rep_['code'] == D.DHR_CAPPED else 'fix, rerun once'})")
    doc = {"schema": PILOT_SCHEMA["outcome"], "code": rep_["code"], "then": cell["then"],
           "report_sha256": B.file_sha(rp["report"]), "refit": bool(refit),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    write_once(rp["outcome"], doc)
    log(f"PILOT OUTCOME: {doc['code']}; for the ledger's {D.KEY_PILOT_OUT}: {{\"sha256\": "
        f"\"{B.file_sha(rp['outcome'])}\", \"code\": \"{doc['code']}\"}}")
    return doc


def fit_rows_pilot(rows):
    """(Pure.) fits.jsonl with one row a (net, point, cell, seed): the last."""
    last = {}
    for r in rows:
        last[(r["net"], r["point"], r["cell"], r["seed"])] = r
    return [last[k] for k in sorted(last)]


# --- the freeze (the msst venv; zero renders) ----------------------------------------------------------------------------------------

def window_inputs(stem, mix):
    """(numpy.) A stored product window's net inputs on both halves, as the fans' features: x [2, 2, 96, T] uint8,
    loudness [2, 2], lag [2, 8, 48]."""
    import numpy as np

    from learn import dial_net as N
    from learn import pretrain_set as PS
    from learn import song_aug as SA

    sl = PS.half_slices()
    hs = {n: PS.halves_mel(np.asarray(y, np.float64)) for n, y in (("stem", stem), ("mix", mix))}
    x = np.stack([np.stack([hs[n][h] for n in ("stem", "mix")]) for h in HALVES])
    lu = np.asarray([[SA.lufs(np.asarray(y, np.float64)[sl[h]]) for y in (stem, mix)] for h in HALVES], np.float32)
    lag = np.stack([N.lag_features(PS.dequant(hs["stem"][h])) for h in HALVES]).astype(np.float32)
    return x, lu, lag


def input_calls(nets, lag, x, lu, lg, amps=D.AMPS):
    """The nets' readout on one window's inputs (window_inputs'), per amp over both halves and the seeds: every head
    (cont medians, switch probabilities, mic picks) and p(crunch). -> ({amp: readout}, every output)."""
    import numpy as np

    from learn import dial_net as N
    from learn import full_space as F
    from learn import pretrain_set as PS
    from learn import song_model as SM

    outs, by_amp = [], {}
    for amp in amps:
        xs = SM.norm_feat(PS.dequant(x))
        PS.mask_half_a(xs, np.asarray([True, False]))
        c = np.stack([N.cond_vec(amp, lu[h]) for h in range(2)])
        res = N.run_nets(nets, xs.astype(np.float32), c, lg if lag else None)
        mine = [o for per in res for o in per]
        r = N.readout(mine)
        by_amp[amp] = {"cls_p": float(r["cls_p"]),
                       "cont": {k: float(v) for k, v in zip(F.CONT, r["a2"])},
                       "sw": {k: float(v) for k, v in zip(F.SW, r["sw_p"])},
                       "cat": {k: int(v) for k, v in zip(F.CAT, r["mics"])}}
        outs += mine
    return by_amp, outs


def window_calls(nets, lag, stem, mix):
    """The frozen nets' readout on one stored window, over both halves and the seeds, per amp (every head:
    FREEZE_PICK_RULE writes each amp's preset and reads the picked amp's effect calls) with the three amps' mean
    beside. The class head reads the audio alone, so its call is the same on every amp (the spread is recorded as a
    check)."""
    from learn import dial_net as N
    from learn import full_space as F

    x, lu, lg = window_inputs(stem, mix)
    by_amp, outs = input_calls(nets, lag, x, lu, lg)
    r = N.readout(outs)
    cl = [v["cls_p"] for v in by_amp.values()]
    return {"cls_p": float(r["cls_p"]), "cls_spread": max(cl) - min(cl), "by_amp": by_amp,
            "sw_mean": {e: float(r["sw_p"][F.SW.index(e)]) for e in D.EFFECT_SWITCHES}}


def freeze_windows(data=None, growth_end=False):
    """The freeze's zero-render reads' windows (read only): DCL's 32 built songs (their stored product windows, the
    class known by set), DFX's 28 held-out effect songs (brd-fx's page forms, the truth's effects) and the brdi-1
    songs' stored windows. -> {"dcl": [(tag, dir, cls)], "dfx": [(tag, dir, effects)], "released": [(tag, dir)]}.
    growth_end (phase_board_dial_growth_end in force): the 28 are not opened (brd-fx's plan is never read), "dfx" is
    empty and the released set must be brdu-1's 11."""
    from learn import board_one as O
    from learn import board_one_check as OC
    from learn import board_tame_built as TB

    known = {"brda-1": "clean", "brdd-1": "crunch"}
    dcl = [(t, OC.stored_dir(s, t, data), known[s]) for s in ("brda-1", "brdd-1") for t in TB.set_songs(s, data)]
    rel = [(t, OC.stored_dir(s, t, data)) for s in O.RELEASED_SETS for t in sorted(O.released_songs().get(s, {}))]
    if growth_end:
        if len(rel) != D.RELEASED_N:
            raise SystemExit(f"{len(rel)} released songs, not brdu-1's {D.RELEASED_N} ({D.KEY_GROWTH_END})")
        return {"dcl": dcl, "dfx": [], "released": rel}
    from learn import board_fx as BF
    from learn import board_fx_run as FR

    plan = json.loads((BF.part_root("page", data) / FR.RUN_DIR / "plan.json").read_text())
    dfx = [(f["form"], (FR.reuse_dir(f["tag"], data) if f.get("reuse") else
                        BF.part_root("page", data) / FR.RUN_DIR / "work" / f["form"]), list(f.get("effects") or []))
           for f in plan["forms"]]
    return {"dcl": dcl, "dfx": dfx, "released": rel}


def freeze_waits(data=None, entry=None):
    """FREEZE_WAITS_RULE (the PR #739 re-check's R1): refuse until origin/main's ledger holds
    phase_board_dial_freeze_amend (the later PR: the freeze's amp pick, DRT, the growth's end)."""
    from learn import product_parity as PP

    e = PP.main_entry() if entry is None else entry
    if not (e or {}).get(D.KEY_FREEZE_AMEND):
        raise SystemExit(f"the freeze waits on the later PR: origin/main's ledger has no {D.KEY_FREEZE_AMEND} (the "
                         f"freeze's amp pick, DRT and the growth's end)")
    if e[D.KEY_FREEZE_AMEND] != D.freeze_amend():
        raise SystemExit(f"origin/main's {D.KEY_FREEZE_AMEND} is not this code's: the code moved after the seal")


def freeze_growth(res, upto, data=None, refit=False, entry=None):
    """GROWTH_END_RULE: refuse unless the growth has ended at `upto` (its grow.json says grow false) on a Phase 2 cell,
    or `upto` is the pilot on DHR-drive-freeze; with phase_board_dial_growth_end on origin/main (equal to the code),
    the pilot on DHR-drive-grow (`board_dial.growth_end_refusal`). -> (grow.json or None, the record in force)."""
    from learn import product_parity as PP

    e = PP.main_entry() if entry is None else entry
    sealed = D.growth_end_state(e)
    rp = read_paths(upto, data, refit)
    grow = json.loads(rp["grow"].read_text()) if upto != D.PILOT_PART and rp["grow"].exists() else None
    why = D.growth_end_refusal(res["outcome"]["code"], upto, grow, sealed)
    if why:
        raise SystemExit(why)
    return grow, bool(sealed and res["outcome"]["code"] == D.GROWTH_END_CELL)


def freeze_guard(upto, data=None, refit=False, entry=None):
    """Every freeze stage: the pilot's amendment, the freeze's amendment (R1), the pilot's result (F4) and the growth's
    end (with phase_board_dial_growth_end where it applies). -> pilot_result's, with "growth_end": the record in
    force."""
    pilot_guard(data, entry)
    freeze_waits(data, entry)                             # R1: the later PR's amendment first
    res = pilot_result("freeze", data, entry)             # F4's guard, before anything heavy
    _, ge = freeze_growth(res, upto, data, refit, entry)
    return {**res, "growth_end": ge}


def pick_presets(calls, cen, ships, cls):
    """(Pure.) FREEZE_PICK_RULE's three dry per-amp answers for one window, unit space: the model's value on each pick
    ship (`board_dial.pick_ships`), Cen's at `cls` elsewhere, the effects off. -> {amp: written}."""
    return {a: D.written(calls["by_amp"][a], cen["given"]["cells"][f"{a}|{cls}"], set(ships)) for a in D.AMPS}


def pilot_freeze(upto, data=None, refit=False, log=print):
    """The freeze's first stage (the msst venv, zero renders): freeze-calls.json (once): the picked net on every example
    of the parts read (FREEZE_RULE), each state's sha256, Cen over every centre label, DCL on the 32 built songs, and
    every window's per-amp readout with the class FREEZE_PICK_RULE uses and its three dry presets for the amp pick.
    Next: `pilot-freeze-pick` (renders), then `pilot-freeze-write` (freeze.json)."""
    res = freeze_guard(upto, data, refit)
    import numpy as np
    import torch

    from learn import board as B
    from learn import dial_net as N

    pp = res["paths"]
    rp = pp if upto == D.PILOT_PART else read_paths(upto, data, refit)
    rep = json.loads(rp["report"].read_text())
    if rep["code"] in (DHR_FAULT, D.DHR_CAPPED):
        raise SystemExit(f"{rp['report']} is {rep['code']}: no freeze on a check stop")
    net = rep["net"]
    lag = net == D.NETS[1]
    seeds = json.loads(pp["seeds"].read_text())["seeds"]
    device = json.loads(pp["gradcheck"].read_text())["device"]
    rows, loader, cents = fan_inputs(upto, data)
    bk = FanBank([r["id"] for r in rows], loader)
    bk.lag = lag
    fit_ids, es_ids = es_split(rows, [r["id"] for r in rows], tag=f"freeze|{upto}")
    states, recs = [], []
    for s in range(seeds):
        sp = rp["fnets"] / f"s{s}.pt"
        if not sp.exists():
            machine_check()
            disk_guard()
            sd = D.DIAL_SEED + 900000 + s
            state, ep, rec = N.train(lag, epoch_batches(bk, fit_ids, sd, N.BATCH), fixed_batches(bk, es_ids, 128), sd,
                                     device, epochs=D.PILOT_EPOCHS)                     # 100; a capped one is recorded
            _mk(sp.parent)
            torch.save(state, sp)
            recs.append({"seed": s, "best_epoch": ep, "epochs": len(rec), "capped": len(rec) >= D.PILOT_EPOCHS})
        states.append({"seed": s, "sha256": B.file_sha(sp), "state": torch.load(sp)})
    nets = [N.load(s["state"], lag) for s in states]
    allc = cell_consts(cen_rows(rows, [r["id"] for r in rows], cents))
    gates = {h: g for h, g in rep["every_head"]["gates"].items() if g}
    pre = D.freeze_record(net, [], gates, rep["every_head"]["p_one_sided"], None, res["drt"])
    ge = bool(res.get("growth_end"))
    if ge:                                                # the 28 stay unopened: no effect switch may ship
        D.growth_end_dfx([h for h in pre["holm"]["ships"] if h not in set(pre["drt_removed"])])
    win = freeze_windows(data, growth_end=ge)

    def calls(d):
        w = np.load(pathlib.Path(d) / "window.npz")
        return window_calls(nets, lag, w["stem"], w["mix"])
    dcl_calls = {t: calls(d) for t, d, _ in win["dcl"]}
    dcl = D.dcl_read({t: ("crunch" if c["cls_p"] > 0.5 else "clean") for t, c in dcl_calls.items()},
                     {t: k for t, _, k in win["dcl"]})
    dcl["code"] = D.B_code(dcl["state"], D.DCL_TABLE)
    ships = D.pick_ships([h for h in pre["holm"]["ships"] if h not in set(pre["drt_removed"])])
    songs = []
    for kind, items in (("dcl", win["dcl"]), ("dfx", win["dfx"]), ("released", win["released"])):
        for it in items:
            t, d = it[0], it[1]
            c = dcl_calls[t] if kind == "dcl" else calls(d)
            stored = json.loads((pathlib.Path(d) / "answers.json").read_text())["cls"]
            cls = D.pick_class(dcl["code"], "crunch" if c["cls_p"] > 0.5 else "clean", stored)
            songs.append({"kind": kind, "tag": t, "dir": str(d), "calls": c, "stored_cls": stored, "cls": cls,
                          "truth": it[2] if kind != "released" else None,
                          "presets": pick_presets(c, allc, ships, cls)})
    body = {"schema": "dial-freeze-calls-1", "net": net, "upto": upto, "report_sha256": B.file_sha(rp["report"]),
            "states": [{"seed": s["seed"], "sha256": s["sha256"]} for s in states], "fits": recs,
            "centres": allc, "dcl": dcl, "pick_ships": ships, "songs": songs, "pick_rule": D.FREEZE_PICK_RULE,
            "dcl_class_spread_max": max((c["cls_spread"] for c in dcl_calls.values()), default=None),
            "growth_end": ge, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    write_once(rp["fcalls"], body)
    log(f"FREEZE CALLS {upto}: {len(songs)} songs, DCL {dcl['code']}, pick ships {ships}; next: pilot-freeze-pick")
    return body


PICK_STAGES = (("answers", "torch", "answers.json"), ("render", "main", "renders.json"), ("pick", "torch", "preset.json"))


def settings_of(amp, cls, w):
    """A written unit-space answer on amp as the plugin's settings (FREEZE_PICK_RULE): full_space.answer_settings on top
    of the class's S. -> (select, {"module/key": value})."""
    from learn import full_space as F
    from learn import local_objective as LO
    from learn import pipeline_fix as P

    sel, S = P.A_menu_S()[amp][cls]
    st = F.answer_settings(amp, S, [w["cont"].get(n, float("nan")) if w["cont"].get(n) is not None else float("nan")
                                    for n in F.CONT],
                           [w["sw"].get(n) for n in F.SW], [(w.get("cat") or {}).get(n) for n in F.CAT])
    return sel, LO.sdict(st)


def pick_dir(rp, song):
    return rp["fpick"] / f"{song['kind']}-{song['tag']}"


def pilot_freeze_pick(upto, data=None, refit=False, shard="0/1", log=print):
    """The freeze's second stage (the main venv drives; renders): FREEZE_PICK_RULE per song in this shard: the stored
    window copied, product_path's answers stage (the adopted model's stem features and input level; its own answers
    kept as model_answers), the dial's three dry presets put in their place, product_path's render stage (6 render
    calls) and its pick stage. Resumable: each stage runs once per song. At most 3 shards at once (the render rule)."""
    import shutil
    import subprocess

    from learn import stem_pairs as SP
    from scripts import model_preset as MP

    freeze_guard(upto, data, refit)
    rp = read_paths(upto, data, refit)
    if not rp["fcalls"].exists():
        raise SystemExit(f"{rp['fcalls']}: run pilot-freeze first")
    doc = json.loads(rp["fcalls"].read_text())
    k, n = SP.parse_shard(shard)
    py = MP.interpreters()
    root = pathlib.Path(__file__).resolve().parent.parent
    mine = [s for i, s in enumerate(doc["songs"]) if i % n == k]
    for s in mine:
        d = pick_dir(rp, s)
        _mk(d)
        if not (d / "window.npz").exists():
            shutil.copyfile(pathlib.Path(s["dir"]) / "window.npz", d / "window.npz")
        for stage, role, done in PICK_STAGES:
            if stage != "answers" and not _patched(d):
                raise SystemExit(f"{d}: answers.json not patched with the dial's presets")
            if not (d / done).exists():
                if stage == "render":
                    disk_guard()
                args = [str(py[role]), "-u", "-m", "learn.product_path", stage, str(d)] + \
                    (["--cls", s["cls"]] if stage == "answers" else [])
                r = subprocess.run(args, cwd=root, capture_output=True, text=True)
                if r.returncode:
                    raise SystemExit(f"{s['kind']}-{s['tag']} {stage}: {r.stderr[-2000:]}")
            if stage == "answers":
                _patch_answers(d, s)
        p = json.loads((d / "preset.json").read_text())
        log(f"PICK {s['kind']}-{s['tag']}: {p['amp']}")
    log(f"FREEZE PICK {upto} shard {shard}: {len(mine)} songs")


def _patched(d):
    return "model_answers" in json.loads((d / "answers.json").read_text())


def _patch_answers(d, song):
    """answers.json: the adopted model's answers kept as model_answers; the dial's dry presets as answers."""
    a = json.loads((d / "answers.json").read_text())
    if "model_answers" in a:
        return
    if a["cls"] != song["cls"]:
        raise SystemExit(f"{d}: answers.json's class is not the freeze's")
    dial = {}
    for amp in D.AMPS:
        sel, st = settings_of(amp, song["cls"], song["presets"][amp])
        dial[amp] = {"select": sel, "settings": st, "from": "brd-dial (FREEZE_PICK_RULE)"}
    a["model_answers"], a["answers"] = a["answers"], dial
    (d / "answers.json").write_text(json.dumps(a, indent=1, sort_keys=True) + "\n")


def pilot_freeze_write(upto, data=None, refit=False, log=print):
    """The freeze's last stage (zero renders): freeze.json (once) from freeze-calls.json and every song's pick: the ship
    list (Holm, DRT's removals, DCL, DFX), DFX and the brdi-1 on-rates on each song's picked amp
    (`board_dial.dfx_picked`; every amp's beside). Its sha256 is sealed as phase_board_dial_freeze before any board
    render."""
    from learn import board as B

    res = freeze_guard(upto, data, refit)
    rp = read_paths(upto, data, refit)
    doc = json.loads(rp["fcalls"].read_text())
    rep = json.loads(rp["report"].read_text())
    if doc["report_sha256"] != B.file_sha(rp["report"]):
        raise SystemExit("freeze-calls.json is not this read's")
    picks, miss = {}, []
    for s in doc["songs"]:
        p = pick_dir(rp, s) / "preset.json"
        if not p.exists():
            miss.append(f"{s['kind']}-{s['tag']}")
            continue
        q = json.loads(p.read_text())
        picks[(s["kind"], s["tag"])] = {"amp": q["amp"], "distances": q["distances"], "sha256": B.file_sha(p)}
    if miss:
        raise SystemExit(f"{len(miss)} songs not picked yet: {miss[:5]}")
    gates = {h: g for h, g in rep["every_head"]["gates"].items() if g}
    ships = {h for h, g in rep["every_head"]["gates"].items() if g and g["ships"]}
    by = {k: {s["tag"]: s for s in doc["songs"] if s["kind"] == k} for k in ("dcl", "dfx", "released")}
    fx_calls = {t: s["calls"] for t, s in by["dfx"].items()}
    rel_calls = {t: s["calls"] for t, s in by["released"].items()}
    dfx, rates, detail = {}, {}, {}
    ge = bool(res.get("growth_end"))
    if ge != bool(doc.get("growth_end")):
        raise SystemExit("freeze-calls.json was made under another growth-end state")
    if ge:                                                # phase_board_dial_growth_end: decided without the 28
        pre = D.freeze_record(doc["net"], [], gates, rep["every_head"]["p_one_sided"], None, res["drt"])
        dfx = D.growth_end_dfx([h for h in pre["holm"]["ships"] if h not in set(pre["drt_removed"])])
        for e in D.EFFECT_SWITCHES:
            rel = {t: c["by_amp"][picks[("released", t)]["amp"]]["sw"][e] > 0.5 for t, c in rel_calls.items()}
            rates[e] = sum(rel.values()) / len(rel) if rel else None
            detail[e] = {"code": dfx[e], "released_rate": rates[e], "released_most": D.released_most(rel),
                         "dfx_songs_opened": False, "rule": D.GROWTH_END_CHANGES["effects"]}
    for e in (() if ge else D.EFFECT_SWITCHES):
        mod = e.split("/", 1)[0]
        got = D.dfx_picked(e, fx_calls, {t: mod in s["truth"] for t, s in by["dfx"].items()}, rel_calls, ships,
                           {t: picks[("dfx", t)]["amp"] for t in by["dfx"]} |
                           {t: picks[("released", t)]["amp"] for t in by["released"]})
        dfx[e], rates[e], detail[e] = got["code"], got["released_rate"], got
    body = D.freeze_record(doc["net"], doc["states"], gates, rep["every_head"]["p_one_sided"], doc["centres"],
                           res["drt"], doc["dcl"], dfx, rates, parts_upto(upto))
    body.update({"schema": PILOT_SCHEMA["freeze"], "report_sha256": doc["report_sha256"], "fits": doc["fits"],
                 "calls_sha256": B.file_sha(rp["fcalls"]), "pilot_outcome": res["outcome"],
                 "pick_rule": D.FREEZE_PICK_RULE, "dfx_detail": detail,
                 "picks": {f"{k}-{t}": v for (k, t), v in sorted(picks.items())}, "growth_end": ge,
                 "renders": {"render_calls": 6 * len(picks), "renders": 12 * len(picks)},
                 "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    write_once(rp["freeze"], body)
    log(f"FREEZE {upto}: ship list {body['ship_list']}; for the ledger's {D.KEY_FREEZE}: sha256 "
        f"{B.file_sha(rp['freeze'])}")
    return body


def main(argv=None):
    from learn import stem_pairs as SP

    ap = argparse.ArgumentParser(prog="learn.dial_read", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("prep", "gradcheck", "fit", "read", "outcome", "pilot-gradcheck", "pilot-fit", "pilot-read",
              "pilot-outcome", "pilot-effects", "pilot-freeze", "pilot-freeze-pick", "pilot-freeze-write"):
        p = sub.add_parser(c)
        p.add_argument("--data-dir", default=None)
        if c == "prep":
            p.add_argument("--shard", default="0/1")
        if c.startswith("pilot-") and c != "pilot-outcome":
            p.add_argument("--upto", default=D.PILOT_PART)
        if c == "pilot-freeze-pick":
            p.add_argument("--shard", default="0/1", help="k/n, at most 3 at once (the render rule)")
        if c in ("pilot-fit", "pilot-read", "pilot-outcome", "pilot-freeze", "pilot-freeze-pick", "pilot-freeze-write"):
            p.add_argument("--refit", action="store_true",
                           help=f"DHR-capped's re-fit folder (reads/<part>-cap{D.CAP_REFIT})")
    a = ap.parse_args(argv)
    if a.cmd == "prep":
        prep(a.data_dir, SP.parse_shard(a.shard))
    elif a.cmd == "pilot-gradcheck":
        pilot_gradcheck(a.upto, a.data_dir)
    elif a.cmd == "pilot-outcome":
        pilot_outcome(a.data_dir, a.refit)
    elif a.cmd == "pilot-effects":
        pilot_effects(a.upto, a.data_dir)
    elif a.cmd == "pilot-freeze-pick":
        pilot_freeze_pick(a.upto, a.data_dir, a.refit, a.shard)
    elif a.cmd == "pilot-freeze-write":
        pilot_freeze_write(a.upto, a.data_dir, a.refit)
    elif a.cmd.startswith("pilot-"):
        {"pilot-fit": pilot_fit, "pilot-read": pilot_read, "pilot-freeze": pilot_freeze}[a.cmd](a.upto, a.data_dir,
                                                                                                a.refit)
    else:
        {"gradcheck": gradcheck, "fit": fit, "read": read, "outcome": outcome}[a.cmd](a.data_dir)


if __name__ == "__main__":
    main()
