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


def pilot_seeds(fits):
    """(Pure.) The pilot's seed count (`board_dial.seeds_for`) from Phase 0's main-arm fits: the median minutes a fit,
    scaled by the pilot's examples over Phase 0's median training examples a fit."""
    main = [r for r in fits if r["arm"] == "main"]
    minutes = D.median([r["minutes"] for r in main])
    size = D.median([r["fit"] for r in main])
    scale = D.PILOT_EXAMPLES / size if size else 1.0
    return {"minutes_a_fit": minutes, "scale": scale, "projected_hours":
            None if minutes is None else D.projected_hours(minutes, scale), "seeds": D.seeds_for(minutes, scale)}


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


def main(argv=None):
    from learn import stem_pairs as SP

    ap = argparse.ArgumentParser(prog="learn.dial_read", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("prep", "gradcheck", "fit", "read", "outcome"):
        p = sub.add_parser(c)
        p.add_argument("--data-dir", default=None)
        if c == "prep":
            p.add_argument("--shard", default="0/1")
    a = ap.parse_args(argv)
    if a.cmd == "prep":
        prep(a.data_dir, SP.parse_shard(a.shard))
    else:
        {"gradcheck": gradcheck, "fit": fit, "read": read, "outcome": outcome}[a.cmd](a.data_dir)


if __name__ == "__main__":
    main()
