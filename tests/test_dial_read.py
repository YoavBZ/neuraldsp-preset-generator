"""brd-dial's Phase 0 runner (`learn/dial_read.py`, unit U2): the guards, the crossed folds (each pair tested once), the
early-stopping split by DI file, the class-given and class-blind constants, the pure read and its DBK cell (reads, none,
fault: a failed positive control), the drive tertiles, and a tiny end to end (fit, then read) on a made-up bank with torch.
The pure parts are standard library; the end to end is behind importorskip (CI has no numpy or torch)."""

import ast
import json
import pathlib
import random

import pytest

from learn import board_dial as D
from learn import dial_read as R

REPO = pathlib.Path(__file__).resolve().parents[1]


def test_the_module_imports_only_the_standard_library_at_module_level():
    tree = ast.parse((REPO / "learn" / "dial_read.py").read_text())
    mods = set()
    for node in tree.body:
        if isinstance(node, ast.Import):
            mods |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            mods.add(node.module.split(".")[0])
    assert mods <= {"__future__", "argparse", "json", "math", "os", "pathlib", "random", "sys", "time", "learn"}


def test_the_guard_needs_the_declaration_on_main():
    assert "no phase_board_dial" in R.declared_refusal({})
    assert "moved" in R.declared_refusal({D.KEY: {"declared": "else"}})
    assert R.declared_refusal({D.KEY: D.declaration()}) is None
    assert R.census_refusal({D.KEY_CENSUS: {"sha256": "a" * 64}}, "b" * 64)
    assert R.census_refusal({D.KEY_CENSUS: {"sha256": "a" * 64}}, "a" * 64) is None


def test_the_machine_check_skips_its_own_tree_but_not_another_job(monkeypatch):
    """The first Phase 0 launch (2026-12-16) refused itself: `caffeinate -i <msst python> -m learn.dial_read fit` ran as
    the fit's child and named the same command."""
    me, parent, launcher = 500, 400, 300
    cmd = "/x/tools/msst-venv/bin/python -u -m learn.dial_read fit --data-dir /d"
    ps = [(launcher, "/bin/zsh fit.sh"), (parent, "/bin/zsh -c wrapper"), (me, cmd), (501, "caffeinate -i " + cmd),
          (900, "/x/tools/msst-venv/bin/python -m msst separate")]
    parents = {launcher: 1, parent: launcher, me: parent, 501: me, 900: 1}
    assert R.own_tree(me, parents) == {me, parent, launcher, 1, 501}
    from learn import board_model as BM
    from learn import ks_extend as KS

    monkeypatch.setattr(KS, "_ps", lambda: ps)
    monkeypatch.setattr(BM, "held_slots", lambda: [])
    monkeypatch.setattr(R, "parent_map", lambda: parents)
    monkeypatch.setattr(R.os, "getpid", lambda: me)
    monkeypatch.setattr(R.os, "getppid", lambda: parent)
    assert [p for p, _ in R.blockers()] == [900]                                       # the separation still refuses
    ps.pop()
    assert R.blockers() == []                                                          # the own caffeinate does not


# --- the folds ---------------------------------------------------------------------------------------------------------------

def _pairs(n_labels=24, per_label=5, seed=0):
    rng = random.Random(seed)
    labels = [(f"L{j:02d}", D.AMPS[j % 3], D.CLASSES[(j // 3) % 2]) for j in range(n_labels)]
    out = []
    for j, (key, amp, cls) in enumerate(labels):
        for i in range(per_label):
            g = D.GROUPS[rng.randrange(2)]
            out.append({"id": f"p{j:02d}{i}", "group": g, "di": f"{g}-di{rng.randrange(6)}", "label": key,
                        "amp": amp, "cls": cls})
    return out, labels


def test_label_folds_are_stratified_balanced_and_seeded():
    _, labels = _pairs()
    f = R.label_folds(labels)
    assert f == R.label_folds(list(reversed(labels))) and set(f.values()) == {0, 1, 2, 3}
    sizes = [sum(v == k for v in f.values()) for k in range(4)]
    assert max(sizes) - min(sizes) <= 1
    for amp in D.AMPS:                                                                # each stratum spread
        for cls in D.CLASSES:
            ks = [x[0] for x in labels if x[1:] == (amp, cls)]
            assert len({f[k] for k in ks}) == min(4, len(ks))
    with pytest.raises(SystemExit):
        R.label_folds(labels + [labels[0]])


def test_the_crossed_cells_hold_out_the_player_group_and_the_label():
    pairs, labels = _pairs()
    f = R.label_folds(labels)
    for g, k in D.PHASE0_CELLS:
        tr, te = R.cell_split(pairs, f, g, k)
        by = {p["id"]: p for p in pairs}
        assert all(by[i]["group"] == g and f[by[i]["label"]] != k for i in tr)
        assert all(by[i]["group"] != g and f[by[i]["label"]] == k for i in te)
        assert not {by[i]["label"] for i in tr} & {by[i]["label"] for i in te}
    assert set(R.tested_once(pairs, f).values()) == {1}


def test_the_early_stopping_split_takes_whole_di_files():
    pairs, labels = _pairs()
    ids = [p["id"] for p in pairs if p["group"] == "one"]
    fit, es = R.es_split(pairs, ids, tag="one|0")
    di = {p["id"]: p["di"] for p in pairs}
    assert es and not {di[i] for i in fit} & {di[i] for i in es} and sorted(fit + es) == sorted(ids)
    assert (fit, es) == R.es_split(pairs, ids, tag="one|0")


# --- the pure read ------------------------------------------------------------------------------------------------------------

def _rows(pairs, rng):
    """Test rows with the named heads' labels: input gain depends on the class and on a per-label value."""
    out = []
    for p in pairs:
        base = 0.3 if p["cls"] == "clean" else 0.6
        lab = (int(p["label"][1:]) % 5) * 0.05
        out.append({"id": p["id"], "di": p["di"], "amp": p["amp"], "cls": p["cls"], "label": p["label"],
                    "cont": {h: (base + lab if h == D.INPUT_GAIN else 0.5) for h in D.DRIVE_KNOBS},
                    "sw": {h: int(p["cls"] == "crunch" and h == "drive1/drive1Active") for h in D.DRIVE_SWITCHES}})
    return out


def _world(model_err, cls_auc_good=True, control_good=True, seed=0, control_err=0.005):
    rng = random.Random(seed)
    pairs, labels = _pairs(n_labels=36, per_label=6, seed=seed)
    f = R.label_folds(labels)
    units = {r["id"]: r for r in _rows(pairs, rng)}
    cells = {}
    for g, k in D.PHASE0_CELLS:
        tr, te = R.cell_split(pairs, f, g, k)
        cells[f"{g}|{k}"] = {"test": [dict(units[i], drive_t=rng.randrange(3)) for i in te],
                             "consts": R.constants([units[i] for i in tr])}

    def pred(r, good, err):
        y = r["cont"][D.INPUT_GAIN]
        cont = {h: (y + rng.uniform(-err, err) if h == D.INPUT_GAIN else 0.5) for h in D.DRIVE_KNOBS}
        sw = {h: 0.2 for h in D.DRIVE_SWITCHES}
        p = (0.8 if r["cls"] == "crunch" else 0.2) if good else rng.random()
        return {"cont": cont, "sw": sw, "cls_p": p + rng.uniform(-0.1, 0.1),
                "seeds": [{"cont": cont, "sw": sw, "cls_p": p}] * 2}
    preds = {i: pred(r, cls_auc_good, model_err) for i, r in units.items()}
    cpreds = {i: pred(r, control_good, control_err) for i, r in units.items()}
    return cells, preds, cpreds


CHECKS = {"every_cell_and_seed_trained": True, "each_pair_tested_once": True}


def test_dbk_reads_when_a_drive_head_beats_the_class_given_constant():
    cells, preds, cpreds = _world(model_err=0.005)
    doc = R.read_doc(cells, preds, cpreds, CHECKS, n=200)
    assert doc["code"] == D.DBK_READS and doc["drive"][D.INPUT_GAIN]["given"]["ships"]
    assert doc["control"]["passes"] and doc["control"]["class"]["ships"] and doc["class"]["pooled"]["ships"]
    assert doc["control"]["drive"][D.INPUT_GAIN]["decided_better"]
    assert doc["multiplicity"]["expected_by_chance"] == D.expected_by_chance(len(D.DRIVE_HEADS))
    assert D.INPUT_GAIN in doc["multiplicity"]["decided_better"]
    g = doc["drive"][D.INPUT_GAIN]["given"]
    assert g["by_label"] is not None and g["interval_by"] in ("di_file", "label")             # finding 3
    assert set(doc["class"]["by_drive_tertile"]) == {0, 1, 2} and len(doc["drive"][D.INPUT_GAIN]["seeds"]) == 2
    assert set(doc["drive"][D.INPUT_GAIN]["by_cls"]) == set(D.CLASSES)


def test_dbk_none_when_only_the_class_reads():
    cells, preds, cpreds = _world(model_err=0.3)                                       # worse than the constant
    doc = R.read_doc(cells, preds, cpreds, CHECKS, n=200)
    assert doc["code"] == D.DBK_NONE and doc["class"]["pooled"]["ships"]              # A2: the class alone never reads
    assert doc["drive"][D.INPUT_GAIN]["blind"]["mean"] < doc["drive"][D.INPUT_GAIN]["given"]["mean"]


def test_dbk_fault_on_a_failed_control_or_a_failed_check():
    cells, preds, cpreds = _world(model_err=0.005, control_good=False)
    assert R.read_doc(cells, preds, cpreds, CHECKS, n=200)["code"] == D.DBK_FAULT
    cells, preds, cpreds = _world(model_err=0.005, control_err=0.3)                    # finding 2: class alone fails
    doc = R.read_doc(cells, preds, cpreds, CHECKS, n=200)
    assert doc["control"]["class"]["ships"] and not doc["control"]["passes"] and doc["code"] == D.DBK_FAULT
    cells, preds, cpreds = _world(model_err=0.005)
    assert R.read_doc(cells, preds, cpreds, dict(CHECKS, each_pair_tested_once=False), n=200)["code"] == D.DBK_FAULT
    assert R.read_doc(cells, preds, {}, CHECKS, n=200)["code"] == D.DBK_FAULT


def test_the_constants_and_head_rows():
    rows = [{"amp": "pr12", "cls": "clean", "cont": {D.INPUT_GAIN: 0.2}, "sw": {"drive1/drive1Active": 0}},
            {"amp": "pr12", "cls": "crunch", "cont": {D.INPUT_GAIN: 0.8}, "sw": {"drive1/drive1Active": 1}},
            {"amp": "pr12", "cls": "crunch", "cont": {D.INPUT_GAIN: 0.6}, "sw": {"drive1/drive1Active": 1}}]
    c = R.constants(rows)
    assert c["given"]["cells"]["pr12|crunch"]["cont"][D.INPUT_GAIN] == 0.7
    assert c["blind"]["pr12"]["cont"][D.INPUT_GAIN] == 0.6 and c["blind"]["pr12"]["sw"]["drive1/drive1Active"] == 1
    test = [{"id": "t", "di": "d", "label": "L9", "amp": "pr12", "cls": "clean", "cont": {D.INPUT_GAIN: 0.25},
             "sw": {"drive1/drive1Active": None}}]
    preds = {"t": {"cont": {D.INPUT_GAIN: 0.3}, "sw": {"drive1/drive1Active": 0.9}}}
    assert R.head_rows(test, preds, c, D.INPUT_GAIN)[0]["base"] == 0.2
    assert R.head_rows(test, preds, c, D.INPUT_GAIN, "blind")[0]["base"] == 0.6
    assert R.head_rows(test, preds, c, D.INPUT_GAIN, cls_of={"t": "crunch"})[0]["base"] == 0.7   # a predicted class
    assert R.head_rows(test, preds, c, "drive1/drive1Active") == []                               # not sounding
    dup = rows + [dict(rows[1], label="Lk")] * 4                                                    # finding 8
    rows_l = [dict(r, label=f"L{i}") for i, r in enumerate(rows)] + [dict(rows[0], label="L0")] * 6
    assert R.constants(rows_l)["given"]["cells"]["pr12|clean"]["n"] == 1
    assert R.constants(dup)["blind"]["pr12"]["n"] == len(D.by_label(dup))


def test_fit_rows_keep_the_last_and_the_pilots_seeds():
    rows = [{"arm": "main", "cell": "one|0", "seed": 0, "minutes": 9.0, "fit": 300},
            {"arm": "main", "cell": "one|0", "seed": 0, "minutes": 1.0, "fit": 300},
            {"arm": "control", "cell": "one|0", "seed": 0, "minutes": 50.0, "fit": 300}]
    got = R.fit_rows(rows)
    assert len(got) == 2 and next(r for r in got if r["arm"] == "main")["minutes"] == 1.0
    p = R.pilot_seeds(got)
    assert p["scale"] == D.PILOT_EXAMPLES / 300 and p["seeds"] == 3                    # 1 min x 10 x 64 x 5: 53 h
    assert R.pilot_seeds([dict(got[0], fit=3000)])["seeds"] == 5


def test_drive_tertiles_within_each_amp():
    rows = [{"id": f"r{i}", "label": f"L{i}", "amp": "pr12", "cont": {D.GAIN_KNOB["pr12"]: i / 10}} for i in range(9)]
    rows.append({"id": "x", "label": "Lx", "amp": "ac20", "cont": {D.GAIN_KNOB["ac20"]: None}})
    t = R.drive_tertiles(rows)
    assert [t[f"r{i}"] for i in range(9)] == [0, 0, 0, 1, 1, 1, 2, 2, 2] and t["x"] is None


def test_avg_of_readouts():
    a = {"cont": {"k": 0.2}, "sw": {"s": 0.4}, "cls_p": 0.1}
    b = {"cont": {"k": 0.4}, "sw": {"s": 0.8}, "cls_p": 0.3}
    got = R.avg([a, b])
    assert abs(got["cont"]["k"] - 0.3) < 1e-12 and abs(got["sw"]["s"] - 0.6) < 1e-12 and abs(got["cls_p"] - 0.2) < 1e-12


# --- a tiny end to end (torch) -------------------------------------------------------------------------------------------------

def _fake_bank(np, pairs, t=16, seed=0):
    from learn import full_space as F

    rng = np.random.default_rng(seed)
    out = {}
    for p in pairs:
        c = rng.random(len(F.CONT)).astype(np.float32)
        z = {f"{ch}_{h}": rng.integers(0, 255, (96, t), dtype=np.uint8) for ch in ("stem", "mix", "ren")
             for h in ("A", "B")}
        out[p["id"]] = {**z, "lufs": np.full((3, 2), -18.0, np.float32), "c": c,
                        "cm": np.ones(len(F.CONT), np.float32), "s": (rng.random(len(F.SW)) > 0.5).astype(np.float32),
                        "sm": np.ones(len(F.SW), np.float32), "k": np.zeros(len(F.CAT), np.int64),
                        "km": np.ones(len(F.CAT), np.float32), "a": np.int64(D.AMPS.index(p["amp"]))}
    return out


def test_fit_then_read_end_to_end_on_a_made_up_bank(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    torch = pytest.importorskip("torch")
    pytest.importorskip("scipy")
    from learn import dial_net as N

    pairs, _ = _pairs(n_labels=12, per_label=4)
    feats = _fake_bank(np, pairs, t=160)
    fdir = R.paths(tmp_path)["features"]
    fdir.mkdir(parents=True)
    for i, z in feats.items():
        np.savez(fdir / f"{i}.npz", **z)
    cen = {"phase0_pairs": [p["id"] for p in pairs], "counts": {"phase0": {"pairs": len(pairs)}}}
    monkeypatch.setattr(R, "guard", lambda data=None, entry=None: cen)
    monkeypatch.setattr(R, "pair_table", lambda c, data=None: pairs)
    monkeypatch.setattr(R, "machine_check", lambda: None)
    monkeypatch.setattr(R, "disk_guard", lambda: None)
    monkeypatch.setattr(D, "PHASE0_SEEDS", 1)
    real = N.train
    monkeypatch.setattr(N, "train", lambda *a, **k: real(*a, epochs=1, patience=1, **k))
    R.write_once(R.paths(tmp_path)["gradcheck"], {"device": "cpu", "mps": False, "check": None})
    for p in pairs:
        R.append_row(R.paths(tmp_path)["rows"] / "prep-0of1.jsonl", {"id": p["id"], "mix_ok": True})
    R.fit(tmp_path, log=lambda *_: None)
    assert len(list((R.paths(tmp_path)["nets"] / "main").glob("*.pt"))) == 8
    assert len(R.rows_of(R.paths(tmp_path)["fits"])) == 16
    R.fit(tmp_path, log=lambda *_: None)                                              # resumable: nothing retrained
    assert len(R.rows_of(R.paths(tmp_path)["fits"])) == 16
    doc = R.read(tmp_path, log=lambda *_: None)
    assert doc["code"] in (D.DBK_READS, D.DBK_NONE, D.DBK_FAULT) and doc["checks"]["each_pair_tested_once"]
    assert doc["checks"]["every_pair_predicted"] and doc["checks"]["pairs_match_the_census"]
    assert doc["renders"] == 0 and doc["pilot"]["seeds"] in (3, 5)
    with pytest.raises(SystemExit):
        R.read(tmp_path, log=lambda *_: None)                                         # written once
    del torch


def test_bank_batches_mask_half_a_and_carry_no_class_input():
    np = pytest.importorskip("numpy")
    pytest.importorskip("torch")
    from learn import dial_net as N
    from learn import pretrain_set as PS

    pairs, _ = _pairs(n_labels=3, per_label=2)
    feats = _fake_bank(np, pairs, t=120)
    bk = R.Bank([p["id"] for p in pairs], arm="main", loader=lambda i: feats[i])
    bk.set_classes({p["id"]: p["cls"] for p in pairs})
    b = bk.batch([0, 1], [0, 1])
    assert b[0].shape == (2, 2, 96, 120) and b[1].shape == (2, N.COND) and b[2] is None
    assert float(b[0][0, :, :, :PS.MASK_A_FRAMES].abs().sum()) == 0.0               # half A's first second masked
    assert float(b[0][1, :, :, :PS.MASK_A_FRAMES].abs().sum()) > 0.0
    ctl = R.Bank([p["id"] for p in pairs], arm="control", loader=lambda i: feats[i])
    assert (ctl.X[:, :, 0] == ctl.X[:, :, 1]).all()                                    # the render in both channels
