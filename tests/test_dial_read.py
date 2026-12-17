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


def test_the_machine_check_still_refuses_a_second_fit_shard_under_the_same_launcher(monkeypatch):
    """The guard fix's review (b5f4fcca, PASS; its optional case): the own tree is this process's ancestors and
    descendants only, so a sibling fit shard started by the same launcher shell is another MPS job and still refuses."""
    me, parent, launcher, sib_parent, sib = 500, 400, 300, 410, 510
    cmd = "/x/tools/msst-venv/bin/python -u -m learn.dial_read fit --data-dir /d"
    ps = [(launcher, "/bin/zsh fit.sh"), (parent, "/bin/zsh -c wrapper"), (me, cmd + " --shard 1/2"),
          (501, "caffeinate -i " + cmd + " --shard 1/2"), (sib_parent, "/bin/zsh -c wrapper"),
          (sib, cmd + " --shard 2/2"), (511, "caffeinate -i " + cmd + " --shard 2/2")]
    parents = {launcher: 1, parent: launcher, me: parent, 501: me, sib_parent: launcher, sib: sib_parent, 511: sib}
    own = R.own_tree(me, parents)
    assert launcher in own and not {sib_parent, sib, 511} & own
    from learn import board_model as BM
    from learn import ks_extend as KS

    monkeypatch.setattr(KS, "_ps", lambda: ps)
    monkeypatch.setattr(BM, "held_slots", lambda: [])
    monkeypatch.setattr(R, "parent_map", lambda: parents)
    monkeypatch.setattr(R.os, "getpid", lambda: me)
    monkeypatch.setattr(R.os, "getppid", lambda: parent)
    assert sorted(p for p, _ in R.blockers()) == [sib, 511]                          # the sibling shard refuses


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
    assert p["scale"] == D.PILOT_EXAMPLES / 300 and p["seeds"] == 3 == p["seeds_as_coded"]   # 1 x 10 x 64 x 5: 53 h
    assert R.pilot_seeds([dict(got[0], fit=3000)])["seeds"] == 5
    q = R.pilot_seeds(got, [600] * 8)                       # C1: like for like on the pilot's crossed cells
    assert q["seeds_as_coded"] == 3 and q["rate_minutes_an_example_fit"] == 1.0 / 300
    assert q["example_fits_a_seed"] == 600 * 0.9 * 8 * 3.25 and q["seeds"] == 5 and q["like_for_like_hours"] < 24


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


# --- U4: the pilot's read on made-up fans ----------------------------------------------------------------------------------------

def _draws(n_windows=16, k=4, seed=0):
    rng = random.Random(seed)
    ex = []
    for w in range(n_windows):
        g = D.GROUPS[w % 2]
        for j in range(k):
            amp = D.AMPS[(w + j) % 3]
            cap = rng.randrange(8)
            wide = rng.random() < 0.2
            p = {"amp": amp, "centre": f"cap/{cap:02d}#{amp}|{amp}", "cls": None if wide else D.CLASSES[cap % 2]}
            alt = dict(p, cls=D.CLASSES[cap % 2])
            ex.append({"id": f"x{w:02d}{j}", "group": g, "window": f"w{w:02d}", "di": f"goat/d{w % 6}", "j": j, **p,
                       "alternates": [alt, alt, alt]})
    return [{"part": "pilot", "examples": ex}]


def test_the_example_table_takes_the_rendered_alternate_and_the_folds_by_capture():
    d = _draws()
    ex = d[0]["examples"]
    ren = {e["id"]: {"alt": 0, "lufs": -30.0} for e in ex}
    ren[ex[0]["id"]] = {"alt": 2, "lufs": -55.0}
    ren[ex[1]["id"]] = {"refused_all": True}
    feats = {e["id"] for e in ex} - {ex[2]["id"]}
    t = R.example_table(d, ren, feats)
    assert len(t) == len(ex) - 2 and t[0]["cls"] == d[0]["examples"][0]["alternates"][1]["cls"]
    assert t[0]["render_lufs"] == -55.0
    rows = R.fold_rows(t)
    caps = {}
    for r in rows:
        if r["centre"]:
            caps.setdefault(D.capture_base(r["centre"]), set()).add(r["fold"])
        else:
            assert r["label"] == f"wide:{r['id']}" and r["fold"] == D.wide_fold(r["id"])
    assert all(len(v) == 1 for v in caps.values())                                           # C4
    assert set(R.crossed_tested_once(rows).values()) == {1}


def _fan_features(np, rows, t=160, seed=0):
    from learn import full_space as F

    rng = np.random.default_rng(seed)
    out = {}
    for r in rows:
        z = {f"{ch}_{h}": rng.integers(0, 255, (96, t), dtype=np.uint8) for ch in ("stem", "mix") for h in ("A", "B")}
        z.update({f"lag_{h}": rng.random((8, 48)).astype(np.float32) for h in ("A", "B")})
        out[r["id"]] = {**z, "lufs": np.full((2, 2), -18.0, np.float32), "c": rng.random(len(F.CONT)).astype(np.float32),
                        "cm": np.ones(len(F.CONT), np.float32), "s": (rng.random(len(F.SW)) > 0.5).astype(np.float32),
                        "sm": np.ones(len(F.SW), np.float32), "k": np.zeros(len(F.CAT), np.int64),
                        "km": np.ones(len(F.CAT), np.float32), "a": np.int64(D.AMPS.index(r["amp"])),
                        "cls": np.int64(-1 if r["cls"] is None else int(r["cls"] == "crunch")),
                        "render_lufs": np.float32(r["render_lufs"])}
    return out


def test_the_pilot_fits_picks_and_reads_end_to_end_on_made_up_fans(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    pytest.importorskip("torch")
    pytest.importorskip("scipy")
    from learn import dial_fans as DF
    from learn import dial_net as N

    d = _draws()
    ren = {e["id"]: {"alt": 0, "lufs": -30.0 if i % 5 else -60.0} for i, e in enumerate(d[0]["examples"])}
    rows = R.fold_rows(R.example_table(d, ren, set(ren)))
    feats = _fan_features(np, rows)
    cents = {}
    for r in rows:
        if r["centre"]:
            z = feats[r["id"]]
            cents[r["centre"]] = {"amp": r["amp"], **DF.encode_named(z["c"], z["cm"], z["s"], z["sm"], z["k"], z["km"])}
    monkeypatch.setattr(R, "fan_inputs", lambda upto, data=None, entry=None: (rows, lambda i: feats[i], cents))
    monkeypatch.setattr(R, "read_class_counts", lambda upto, data=None, entry=None: {"made-up": True})
    monkeypatch.setattr(R, "pilot_guard", lambda data=None, entry=None: None)
    monkeypatch.setattr(R, "machine_check", lambda: None)
    monkeypatch.setattr(R, "disk_guard", lambda: None)
    monkeypatch.setattr(D, "SEEDS_MAX", 1)
    monkeypatch.setattr(D, "SEEDS_MIN", 1)
    monkeypatch.setattr(R, "READ_BOOT", 40)
    real = N.train
    monkeypatch.setattr(N, "train", lambda *a, **k: real(*a, **dict(k, epochs=1, patience=1)))
    R.write_once(R.paths(tmp_path)["report"], {"fits": [{"arm": "main", "minutes": 1.0, "fit": 1000}]})
    rp = R.read_paths("pilot", tmp_path)
    R.write_once(rp["gradcheck"], {"device": "cpu", "mps": False, "check": None})
    R.pilot_fit("pilot", tmp_path, log=lambda *_: None)
    fits = R.rows_of(rp["fits"])
    assert len(fits) == 8 * (len(D.NETS) + 3)                                                # both nets, then the curve
    pick = json.loads(rp["pick"].read_text())
    assert pick["net"] in D.NETS and {r["point"] for r in fits if r["net"] == pick["net"]} == {c[0] for c in D.CURVE}
    seeds = json.loads(rp["seeds"].read_text())
    assert seeds["seeds"] == 1 and seeds["by"] == D.CORRECTIONS_BY and seeds["seeds_as_coded"] is not None
    R.pilot_fit("pilot", tmp_path, log=lambda *_: None)                                       # resumable
    assert len(R.rows_of(rp["fits"])) == len(fits)
    doc = R.pilot_read("pilot", tmp_path, log=lambda *_: None)
    assert doc["checks_ok"] and doc["code"] in {c["code"] for c in D.DHR_TABLE} | {D.DHR_CAPPED}
    assert set(doc["gates"]) == set(R.named_heads()) and "quiet_left_out" in doc["beside"]
    assert set(doc["curve"]) == {c[0] for c in D.CURVE} and set(doc["beside"]["by_group"]) == set(D.GROUPS)
    assert doc["checks"]["capped_fits"] == [] and set(doc["every_head"]["p_one_sided"]) == set(R.all_heads())
    q = doc["beside"]["quiet_left_out"][D.INPUT_GAIN]
    assert q is None or q["n"] < doc["gates"][D.INPUT_GAIN]["n"]                             # C3: the quiet rows out
    ev = doc["every_head"]
    assert all((p is None) == (not (ev["gates"][h] or {}).get("ships")) for h, p in ev["p_one_sided"].items())
    assert ev["holm_preview"]["family"] == sum(1 for g in ev["gates"].values() if g)
    assert set(doc["rising_beside"]["capped_fits_by_point"]) == {c[0] for c in D.CURVE}
    assert doc["dhr"]["code"] == doc["code"]
    assert set(doc["effects_beside"]["effects"]) == set(D.EFFECT_SWITCHES)                   # the audit's calls, beside
    assert doc["class_counts"]["parts"] == {"made-up": True}
    with pytest.raises(SystemExit):
        R.pilot_read("pilot", tmp_path, log=lambda *_: None)                                  # written once


def _pilot_world(tmp_path, monkeypatch, np):
    from learn import dial_fans as DF
    from learn import dial_net as N

    d = _draws()
    ren = {e["id"]: {"alt": 0, "lufs": -30.0} for e in d[0]["examples"]}
    rows = R.fold_rows(R.example_table(d, ren, set(ren)))
    feats = _fan_features(np, rows)
    cents = {}
    for r in rows:
        if r["centre"]:
            z = feats[r["id"]]
            cents[r["centre"]] = {"amp": r["amp"], **DF.encode_named(z["c"], z["cm"], z["s"], z["sm"], z["k"], z["km"])}
    monkeypatch.setattr(R, "fan_inputs", lambda upto, data=None, entry=None: (rows, lambda i: feats[i], cents))
    monkeypatch.setattr(R, "read_class_counts", lambda upto, data=None, entry=None: {"made-up": True})
    monkeypatch.setattr(R, "pilot_guard", lambda data=None, entry=None: None)
    monkeypatch.setattr(R, "machine_check", lambda: None)
    monkeypatch.setattr(R, "disk_guard", lambda: None)
    monkeypatch.setattr(D, "SEEDS_MAX", 1)
    monkeypatch.setattr(D, "SEEDS_MIN", 1)
    monkeypatch.setattr(D, "HOLM_BOOT", 50)
    monkeypatch.setattr(R, "READ_BOOT", 40)
    real = N.train
    monkeypatch.setattr(N, "train", lambda *a, **k: real(*a, **dict(k, epochs=1, patience=1)))
    R.write_once(R.paths(tmp_path)["report"], {"fits": [{"arm": "main", "minutes": 1.0, "fit": 1000}]})
    R.write_once(R.read_paths("pilot", tmp_path)["gradcheck"], {"device": "cpu", "mps": False, "check": None})


def test_dhr_capped_refits_once_then_the_outcome_and_the_f4_guards(tmp_path, monkeypatch):
    np = pytest.importorskip("numpy")
    pytest.importorskip("torch")
    pytest.importorskip("scipy")
    from learn import board as B

    _pilot_world(tmp_path, monkeypatch, np)
    monkeypatch.setattr(D, "PILOT_EPOCHS", 1)                                                  # every fit runs to its cap
    monkeypatch.setattr(D, "CAP_REFIT", 2)
    quiet = lambda *_: None                                                                    # noqa: E731
    R.pilot_fit("pilot", tmp_path, log=quiet)
    rp0 = R.read_paths("pilot", tmp_path)
    doc = R.pilot_read("pilot", tmp_path, log=quiet)
    assert doc["code"] == D.DHR_CAPPED and "cap 2" in doc["dhr"]["then"] and doc["checks"]["capped_fits"]
    with pytest.raises(SystemExit, match="merge the seal first"):
        R.pilot_outcome(tmp_path, entry={})
    with pytest.raises(SystemExit, match="check stop"):
        R.pilot_outcome(tmp_path, entry={D.KEY_PILOT: {"sha256": B.file_sha(rp0["report"])}})
    with pytest.raises(SystemExit, match="no read to re-fit"):
        R.refit_source("batch1", tmp_path)
    fits0 = R.rows_of(rp0["fits"])                                                             # one fit made uncapped:
    rp0["fits"].write_text("".join(json.dumps(dict(r, cap=5) if (r["cell"], r["seed"]) == ("one|0", 0) else r) + "\n"
                                   for r in fits0))                                             # it is copied, not refit
    R.pilot_fit("pilot", tmp_path, refit=True, log=quiet)
    rp = R.read_paths("pilot", tmp_path, refit=True)
    assert rp["root"].name == "pilot-cap2" and json.loads(rp["seeds"].read_text()) == json.loads(rp0["seeds"].read_text())
    fits = R.rows_of(rp["fits"])
    copied = [r for r in fits if r.get("copied_from") == "pilot"]
    assert copied and all((r["cell"], r["seed"]) == ("one|0", 0) for r in copied)
    for r in copied:
        a = rp0["nets"] / r["net"] / r["point"] / "one-0-s0.pt"
        assert B.file_sha(a) == B.file_sha(rp["nets"] / r["net"] / r["point"] / "one-0-s0.pt")
    assert all(r["cap"] == 2 and not r["capped"] for r in fits if not r.get("copied_from"))
    doc2 = R.pilot_read("pilot", tmp_path, refit=True, log=quiet)
    assert doc2["refit"] and doc2["code"] in {c["code"] for c in D.DHR_TABLE} and not doc2["checks"]["capped_fits"]
    with pytest.raises(SystemExit):
        R.pilot_read("pilot", tmp_path, refit=True, log=quiet)                               # once
    e = {D.KEY_PILOT: {"sha256": B.file_sha(rp["report"])}}
    out = R.pilot_outcome(tmp_path, refit=True, entry=e)
    assert out["code"] == doc2["code"] and out["refit"]
    e[D.KEY_PILOT_OUT] = {"sha256": B.file_sha(rp["outcome"]), "code": "DHR-none" if out["code"] != "DHR-none"
                          else "DHR-fx"}
    with pytest.raises(SystemExit, match="code is not"):
        R.pilot_result("freeze", tmp_path, e)
    e[D.KEY_PILOT_OUT]["code"] = out["code"]
    for step in ("batch", "freeze"):
        why = D.pilot_gate(step, out["code"], None)
        if why:
            with pytest.raises(SystemExit):
                R.pilot_result(step, tmp_path, e)
        else:
            assert R.pilot_result(step, tmp_path, e)["paths"]["root"] == rp["root"]
    p = R.drt_path(tmp_path)
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps({"code": "DRT-transfers", "removed": [D.INPUT_GAIN]}) + "\n")
    e[D.KEY_REALAMP] = {"sha256": B.file_sha(p)}                     # the report alone is not DRT's cell (F6)
    if out["code"] in D.FREEZE_CELLS and out["code"] not in D.NO_DRT_CELLS:
        with pytest.raises(SystemExit, match="phase_board_dial_realamp_outcome"):
            R.pilot_result("freeze", tmp_path, e)
    o = R.drt_outcome_path(tmp_path)
    o.write_text(json.dumps({"code": "DRT-transfers", "removed": [D.INPUT_GAIN], "report_sha256": "0" * 64}) + "\n")
    with pytest.raises(SystemExit, match="merge the seal first"):
        R.pilot_result("freeze", tmp_path, dict(e, **{D.KEY_REALAMP_OUT: {"sha256": ""}}))
    e[D.KEY_REALAMP_OUT] = {"sha256": B.file_sha(o), "code": "DRT-transfers"}
    with pytest.raises(SystemExit, match="not the sealed report's outcome"):
        R.pilot_result("freeze", tmp_path, e)
    o.write_text(json.dumps({"code": "DRT-transfers", "removed": [D.INPUT_GAIN], "report_sha256": B.file_sha(p)}) + "\n")
    e[D.KEY_REALAMP_OUT] = {"sha256": B.file_sha(o), "code": "DRT-na"}
    with pytest.raises(SystemExit, match="code is not"):
        R.pilot_result("freeze", tmp_path, e)
    e[D.KEY_REALAMP_OUT]["code"] = "DRT-transfers"
    why = D.pilot_gate("freeze", out["code"], "DRT-transfers")
    if why:
        with pytest.raises(SystemExit):
            R.pilot_result("freeze", tmp_path, e)
    else:
        got = R.pilot_result("freeze", tmp_path, e)
        assert got["drt"] is None if out["code"] in D.NO_DRT_CELLS else got["drt"]["removed"] == [D.INPUT_GAIN]
    with pytest.raises(SystemExit, match="no pilot report"):
        R.sealed_pilot(tmp_path, {D.KEY_PILOT: {"sha256": "0" * 64}})


def test_a_capped_pilot_fit_never_reads_as_none():
    gates = {h: {"kind": "cont", "mean": 0.0, "lo90": -0.1, "hi90": 0.1, "ships": False} for h in R.named_heads()}
    gates[D.CLASS_HEAD] = {"kind": "class", "auc": 0.5, "mean": None, "lo90": 0.4, "hi90": 0.6, "ships": False}
    fits = [{"net": "dial-p", "point": "p100", "cell": "one|0", "seed": 0, "epochs": 100, "best_epoch": 99}]
    capped = set(R.named_heads()) if any(D.capped(f) and f["point"] == "p100" for f in fits) else set()
    assert D.dhr_read(gates, {}, capped)["code"] == D.DHR_CAPPED
    assert R.fit_rows_pilot(fits + [dict(fits[0], epochs=3)])[0]["epochs"] == 3


def test_the_freezes_window_calls_on_a_stored_window_shape():
    np = pytest.importorskip("numpy")
    torch = pytest.importorskip("torch")
    pytest.importorskip("scipy")
    from learn import dial_net as N
    from learn import full_space as F

    rng = np.random.default_rng(0)
    stem = rng.standard_normal(480000) * 0.05
    mix = stem + rng.standard_normal(480000) * 0.02
    x, lu, lag = R.window_inputs(stem, mix)
    assert x.dtype == np.uint8 and x.shape[:2] == (2, 2) and lu.shape == (2, 2) and lag.shape == (2, 8, 48)
    for use_lag in (False, True):
        torch.manual_seed(0)
        nets = [N.load(N.build_net(use_lag).state_dict(), use_lag) for _ in range(2)]
        c = R.window_calls(nets, use_lag, stem, mix)
        assert 0.0 <= c["cls_p"] <= 1.0 and set(c["sw_mean"]) == set(D.EFFECT_SWITCHES)
        assert set(c["by_amp"]) == set(D.AMPS) and all(set(v["sw"]) == set(F.SW) and set(v["cont"]) == set(F.CONT)
                                                       and set(v["cat"]) == set(F.CAT) for v in c["by_amp"].values())
        assert c["cls_spread"] < 1e-5                                                          # the class reads the audio only
    assert set(D.EFFECT_SWITCHES) <= set(F.SW)


def test_a_batch_fit_and_the_freeze_refuse_without_the_pilots_sealed_result(tmp_path, monkeypatch):
    from learn import product_parity as PP

    monkeypatch.setattr(PP, "main_entry", lambda *a, **k: {})
    monkeypatch.setattr(R, "pilot_guard", lambda data=None, entry=None: None)
    for call in (lambda: R.pilot_fit("batch1", tmp_path, log=lambda *_: None),
                 lambda: R.pilot_read("batch1", tmp_path, log=lambda *_: None)):
        with pytest.raises(SystemExit, match="no phase_board_dial_pilot"):
            call()
    with pytest.raises(SystemExit, match="waits on the later PR"):                                 # R1, on every cell
        R.pilot_freeze("pilot", tmp_path, log=lambda *_: None)
    with pytest.raises(SystemExit, match="not this code's"):                                     # the seal is the code's
        R.freeze_waits(tmp_path, {D.KEY_FREEZE_AMEND: {"sha256": "x"}})
    monkeypatch.setattr(PP, "main_entry", lambda *a, **k: {D.KEY_FREEZE_AMEND: D.freeze_amend()})
    for stage in (R.pilot_freeze, R.pilot_freeze_pick, R.pilot_freeze_write):
        with pytest.raises(SystemExit, match="no phase_board_dial_pilot"):                       # then F4's guard
            stage("pilot", tmp_path, log=lambda *_: None)
    assert R.freeze_waits(tmp_path, {D.KEY_FREEZE_AMEND: D.freeze_amend()}) is None
    assert D.KEY_FREEZE_AMEND == "phase_board_dial_freeze_amend" and D.KEY_FREEZE_AMEND not in D.KEYS
    rpb = R.read_paths("batch1", tmp_path)
    R.write_once(rpb["report"], {"code": "DHR-none"})
    with pytest.raises(SystemExit, match="DHR-capped read only"):
        R.refit_source("batch1", tmp_path)


# --- the freeze's amendment: the effects beside, the growth's end, the amp pick's presets -----------------------------------------

def test_effects_beside_reads_each_effect_switch():
    cells, preds = {}, {}
    for c in range(4):
        test = []
        for i in range(30):
            rid = f"c{c}e{i}"
            on = int(i % 3 == 0)
            test.append({"id": rid, "di": f"d{i % 6}", "label": f"L{c}{i}", "sw": {e: on for e in D.EFFECT_SWITCHES}})
            preds[rid] = {"sw": {e: (0.8 if on else 0.3) if e.startswith("delay") else 0.6 for e in D.EFFECT_SWITCHES}}
        cells[f"one|{c}"] = {"test": test}
    got = R.effects_beside(cells, preds, n=200)
    d, r = got["delay/delayActive"], got["reverb/reverbActive"]
    assert d["auc"] == 1.0 and d["on_calls"] == 40 and d["on_right"] == 40 and d["truly_on"] == 40 and d["n"] == 120
    assert r["auc"] == 0.5 and r["on_calls"] == 120 and r["on_right"] == 40


def test_the_freeze_reads_the_growths_end(tmp_path):
    res = {"outcome": {"code": "DHR-drive-grow"}}
    with pytest.raises(SystemExit, match="Phase 2 first"):
        R.freeze_growth(res, "pilot", tmp_path, entry={})
    with pytest.raises(SystemExit, match="no grow.json"):
        R.freeze_growth(res, "batch1", tmp_path, entry={})
    R.write_once(R.read_paths("batch1", tmp_path)["grow"], {"grow": True})
    with pytest.raises(SystemExit, match="has not ended"):
        R.freeze_growth(res, "batch1", tmp_path, entry={})
    R.write_once(R.read_paths("batch2", tmp_path)["grow"], {"grow": False})
    assert R.freeze_growth(res, "batch2", tmp_path, entry={}) == ({"grow": False}, False)
    assert R.freeze_growth({"outcome": {"code": "DHR-drive-freeze"}}, "pilot", tmp_path, entry={}) == (None, False)


def test_the_growth_end_record_lets_the_freeze_read_the_pilot_on_drive_grow_only(tmp_path):
    """phase_board_dial_growth_end (the user's route call of 2026-12-17): with origin/main holding it equal to the
    code, DHR-drive-grow freezes at pilot size and refuses a batch; without it the sealed rule stands; a record off the
    code refuses; other cells keep the sealed rule."""
    ge = {D.KEY_GROWTH_END: D.growth_end()}
    grow = {"outcome": {"code": "DHR-drive-grow"}}
    assert R.freeze_growth(grow, "pilot", tmp_path, entry=ge) == (None, True)
    with pytest.raises(SystemExit, match="reads the pilot, not batch1"):
        R.freeze_growth(grow, "batch1", tmp_path, entry=ge)
    with pytest.raises(SystemExit, match="Phase 2 first"):
        R.freeze_growth(grow, "pilot", tmp_path, entry={})
    with pytest.raises(SystemExit, match="not this code's"):
        R.freeze_growth(grow, "pilot", tmp_path, entry={D.KEY_GROWTH_END: {"declared": "x"}})
    with pytest.raises(SystemExit, match="Phase 2 first"):                                 # DHR-wide: not overridden
        R.freeze_growth({"outcome": {"code": "DHR-wide"}}, "pilot", tmp_path, entry=ge)
    assert R.freeze_growth({"outcome": {"code": "DHR-drive-freeze"}}, "pilot", tmp_path, entry=ge) == (None, False)


def test_the_freeze_windows_never_open_the_28_under_the_growth_end(tmp_path, monkeypatch):
    """The 28 held-out effect songs stay unopened (a path that raises on open), the released set is brdu-1's 11."""
    from learn import board_fx as BF
    from learn import board_one as O
    from learn import board_one_check as OC
    from learn import board_tame_built as TB

    def boom(*a, **k):
        raise AssertionError("the 28 held-out effect songs were opened")
    monkeypatch.setattr(BF, "part_root", boom)
    monkeypatch.setattr(TB, "set_songs", lambda s, data=None: [f"{s}-t{i}" for i in range(2)])
    monkeypatch.setattr(OC, "stored_dir", lambda s, t, data=None: tmp_path / s / t)
    rel = {"released": {f"r{i}": "x" for i in range(5)}, "released-2": {f"q{i}": "x" for i in range(6)}}
    monkeypatch.setattr(O, "released_songs", lambda: rel)
    w = R.freeze_windows(tmp_path, growth_end=True)
    assert w["dfx"] == [] and len(w["released"]) == D.RELEASED_N == 11 and len(w["dcl"]) == 4
    with pytest.raises(AssertionError, match="opened"):
        R.freeze_windows(tmp_path)                                                         # the sealed path opens them
    monkeypatch.setattr(O, "released_songs", lambda: {"released": {"r0": "x"}})
    with pytest.raises(SystemExit, match="not brdu-1's 11"):
        R.freeze_windows(tmp_path, growth_end=True)


def test_the_pick_presets_are_dry_with_cen_off_the_list(tmp_path, monkeypatch):
    calls = {"by_amp": {a: {"cont": {D.INPUT_GAIN: 0.9, "x": 0.9}, "sw": {"delay/delayActive": 0.9,
                                                                         "drive1/drive1Active": 0.9}, "cat": {}}
                        for a in D.AMPS}}
    cen = {"given": {"cells": {f"{a}|{c}": {"cont": {D.INPUT_GAIN: 0.1 if c == "clean" else 0.2, "x": 0.3},
                                            "sw": {"delay/delayActive": 1, "drive1/drive1Active": 0}, "cat": {}}
                               for a in D.AMPS for c in D.CLASSES}}}
    got = R.pick_presets(calls, cen, [D.INPUT_GAIN], "crunch")
    for a in D.AMPS:
        w = got[a]
        assert w["cont"] == {D.INPUT_GAIN: 0.9, "x": 0.3} and w["sw"] == {"delay/delayActive": 0,
                                                                          "drive1/drive1Active": 0}
    d = tmp_path / "s"
    d.mkdir()
    (d / "answers.json").write_text(json.dumps({"cls": "crunch", "answers": {"pr12": "model"}}))
    monkeypatch.setattr(R, "settings_of", lambda amp, cls, w: (1, {"k": w["cont"][D.INPUT_GAIN], "cls": cls}))
    song = {"cls": "crunch", "presets": got}
    R._patch_answers(d, song)
    a = json.loads((d / "answers.json").read_text())
    assert a["model_answers"] == {"pr12": "model"} and set(a["answers"]) == set(D.AMPS) and R._patched(d)
    assert a["answers"]["ac20"]["settings"] == {"k": 0.9, "cls": "crunch"}
    R._patch_answers(d, song)                                                                  # once
    assert json.loads((d / "answers.json").read_text()) == a
    with pytest.raises(SystemExit, match="class is not the freeze's"):
        (d / "answers.json").write_text(json.dumps({"cls": "clean", "answers": {}}))
        R._patch_answers(d, song)


def test_the_freeze_stages_end_to_end_on_made_up_fans(tmp_path, monkeypatch):
    """pilot-freeze (calls and presets), pilot-freeze-pick (product_path's stages faked) and pilot-freeze-write: the
    picked amp's effect calls feed DFX, Holm and DRT's removals shape the ship list, freeze.json is written once."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("torch")
    pytest.importorskip("scipy")
    import subprocess

    from scripts import model_preset as MP

    _pilot_world(tmp_path, monkeypatch, np)
    quiet = lambda *_: None                                                                    # noqa: E731
    R.pilot_fit("pilot", tmp_path, log=quiet)
    R.pilot_read("pilot", tmp_path, log=quiet)
    rp = R.read_paths("pilot", tmp_path)
    res = {"paths": rp, "outcome": {"code": "DHR-drive-freeze"},
           "drt": {"code": "DRT-transfers", "removed": [D.INPUT_GAIN], "sha256": "x"}}
    monkeypatch.setattr(R, "freeze_guard", lambda upto, data=None, refit=False, entry=None: res)
    rng = np.random.default_rng(0)
    wins = {"dcl": [], "dfx": [], "released": []}
    for kind, n in (("dcl", 2), ("dfx", 2), ("released", 2)):
        for i in range(n):
            d = tmp_path / "win" / f"{kind}{i}"
            d.mkdir(parents=True)
            y = rng.normal(0, 0.05, 480000).astype(np.float32)
            np.savez(d / "window.npz", stem=y, mix=y + rng.normal(0, 0.01, 480000).astype(np.float32))
            (d / "answers.json").write_text(json.dumps({"cls": "clean"}))
            wins[kind].append((f"t{kind}{i}", d) + (("clean",) if kind == "dcl" else (["delay"],) if kind == "dfx"
                                                    else ()))
    monkeypatch.setattr(R, "freeze_windows", lambda data=None, growth_end=False: wins)
    calls = R.pilot_freeze("pilot", tmp_path, log=quiet)
    assert len(calls["songs"]) == 6 and calls["dcl"]["code"] in {c["code"] for c in D.DCL_TABLE}
    assert D.INPUT_GAIN not in calls["pick_ships"] and all(set(s["presets"]) == set(D.AMPS) for s in calls["songs"])
    assert all(s["cls"] == "clean" for s in calls["songs"]) or calls["dcl"]["code"] == "DCL-ships"
    with pytest.raises(SystemExit, match="not picked yet"):
        R.pilot_freeze_write("pilot", tmp_path, log=quiet)
    monkeypatch.setattr(MP, "interpreters", lambda: {"torch": "py-t", "main": "py-m", "msst": "py-s"})
    monkeypatch.setattr(R, "settings_of", lambda amp, cls, w: (0, {"amp": amp}))
    ran = []

    def fake_run(args, cwd=None, capture_output=True, text=True):
        stage, d = args[4], pathlib.Path(args[5])
        ran.append((args[0], stage))
        if stage == "answers":
            (d / "answers.json").write_text(json.dumps({"cls": args[7], "answers": {"pr12": "m"}}))
        elif stage == "render":
            assert json.loads((d / "answers.json").read_text())["answers"]["ac20"]["settings"] == {"amp": "ac20"}
            (d / "renders.json").write_text("{}")
        else:
            (d / "preset.json").write_text(json.dumps({"amp": "ac20", "distances": {"ac20": 0.1}}))
        return subprocess.CompletedProcess(args, 0, "", "")
    monkeypatch.setattr(subprocess, "run", fake_run)
    for k in range(3):
        R.pilot_freeze_pick("pilot", tmp_path, shard=f"{k}/3", log=quiet)
    assert len(ran) == 18 and {r for r in ran if r[1] == "render"} == {("py-m", "render")}
    R.pilot_freeze_pick("pilot", tmp_path, shard="0/1", log=quiet)                             # resumable: nothing reruns
    assert len(ran) == 18
    body = R.pilot_freeze_write("pilot", tmp_path, log=quiet)
    assert D.INPUT_GAIN not in body["ship_list"] and body["drt_removed"] == [D.INPUT_GAIN]
    assert set(body["picks"]) == {f"{k}-t{k}{i}" for k in ("dcl", "dfx", "released") for i in range(2)}
    assert set(body["dfx"]) == set(D.EFFECT_SWITCHES) and body["pick_rule"] == D.FREEZE_PICK_RULE
    assert body["renders"] == {"render_calls": 36, "renders": 72}
    assert all(set(v["per_amp"]["bars"]) == set(D.AMPS) for v in body["dfx_detail"].values())
    with pytest.raises(SystemExit):
        R.pilot_freeze_write("pilot", tmp_path, log=quiet)                                    # written once


def test_the_freeze_stages_under_the_growth_end_read_no_effect_song(tmp_path, monkeypatch):
    """phase_board_dial_growth_end in force: freeze-calls holds the 32 + 11 kinds only (no DFX song), every effect is
    DFX-off-plugin without the 28, the released on-rates per picked amp beside, and a mismatched calls file refuses."""
    np = pytest.importorskip("numpy")
    pytest.importorskip("torch")
    pytest.importorskip("scipy")
    import subprocess

    from scripts import model_preset as MP

    _pilot_world(tmp_path, monkeypatch, np)
    quiet = lambda *_: None                                                                    # noqa: E731
    R.pilot_fit("pilot", tmp_path, log=quiet)
    R.pilot_read("pilot", tmp_path, log=quiet)
    rp = R.read_paths("pilot", tmp_path)
    res = {"paths": rp, "outcome": {"code": "DHR-drive-grow"}, "growth_end": True,
           "drt": {"code": "DRT-transfers", "removed": [D.INPUT_GAIN], "sha256": "x"}}
    monkeypatch.setattr(R, "freeze_guard", lambda upto, data=None, refit=False, entry=None: res)
    rng = np.random.default_rng(1)
    wins, asked = {"dcl": [], "dfx": [], "released": []}, []
    for kind, n in (("dcl", 2), ("released", 2)):
        for i in range(n):
            d = tmp_path / "win" / f"{kind}{i}"
            d.mkdir(parents=True)
            y = rng.normal(0, 0.05, 480000).astype(np.float32)
            np.savez(d / "window.npz", stem=y, mix=y + rng.normal(0, 0.01, 480000).astype(np.float32))
            (d / "answers.json").write_text(json.dumps({"cls": "crunch"}))
            wins[kind].append((f"t{kind}{i}", d) + (("crunch",) if kind == "dcl" else ()))

    def windows(data=None, growth_end=False):
        asked.append(growth_end)
        return wins
    monkeypatch.setattr(R, "freeze_windows", windows)
    calls = R.pilot_freeze("pilot", tmp_path, log=quiet)
    assert asked == [True] and calls["growth_end"] is True and {s["kind"] for s in calls["songs"]} == {"dcl",
                                                                                                         "released"}
    monkeypatch.setattr(MP, "interpreters", lambda: {"torch": "py-t", "main": "py-m", "msst": "py-s"})
    monkeypatch.setattr(R, "settings_of", lambda amp, cls, w: (0, {"amp": amp}))

    def fake_run(args, cwd=None, capture_output=True, text=True):
        stage, d = args[4], pathlib.Path(args[5])
        if stage == "answers":
            (d / "answers.json").write_text(json.dumps({"cls": args[7], "answers": {"pr12": "m"}}))
        elif stage == "render":
            (d / "renders.json").write_text("{}")
        else:
            (d / "preset.json").write_text(json.dumps({"amp": "sw50r", "distances": {"sw50r": 0.1}}))
        return subprocess.CompletedProcess(args, 0, "", "")
    monkeypatch.setattr(subprocess, "run", fake_run)
    R.pilot_freeze_pick("pilot", tmp_path, shard="0/1", log=quiet)
    body = R.pilot_freeze_write("pilot", tmp_path, log=quiet)
    assert body["growth_end"] is True and body["dfx"] == {e: "DFX-off-plugin" for e in D.EFFECT_SWITCHES}
    assert all(v["dfx_songs_opened"] is False for v in body["dfx_detail"].values())
    assert set(body["released_on_rates"]) == set(D.EFFECT_SWITCHES) and body["renders"]["render_calls"] == 24
    assert not any(k.startswith("dfx-") for k in body["picks"])
