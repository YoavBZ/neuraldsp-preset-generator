"""brd-rebuild-2's trainer (`learn/direc_stem.py`; the rebuild-retrain plan's U2, 3.5, P5, section 5, R4, R7).

Torch runs on the CPU with C′'s architecture on short synthetic pairs (a couple of seconds each). The MPS gradient
check itself is `tests/test_direc_mps_gradient.py` (run with MPS idle)."""

from __future__ import annotations

import hashlib
import json
import os
import pathlib
import signal

import pytest

torch = pytest.importorskip("torch")
np = pytest.importorskip("numpy")

from learn import direc as D  # noqa: E402
from learn import direc_stem as S  # noqa: E402

DIREC_SHA = "d9b1119922b182ef3fbaaa4fcef6df985992d47644db9b9dd8eda9fc122b08e5"   # learn/direc.py, never edited
N = 16384                                                                       # a tiny pair's length
REAL_WAIT = S.wait_clear                                                        # before the fixture patches it


class Tiny:
    """A synthetic pair set with C′'s interface for the trainer: rows 0-7 train, 8-11 validate."""

    def __init__(self, net="stemfit-no1", seed=5):
        rng = np.random.default_rng(seed)
        t = np.arange(N) / 48000
        self.X, self.Y = [], []
        for i in range(12):
            di = np.sin(2 * np.pi * (90 + 30 * i) * t) * np.exp(-((t * 5) % 1) * 3) + 0.03 * rng.standard_normal(N)
            self.Y.append(di.astype(np.float32))
            self.X.append(np.tanh(3 * np.roll(di, 52)).astype(np.float32))
        self.net = net
        self.train = list(range(8))
        self.val = list(range(8, 12))
        self.info = {"data_sha256": "d" * 64, "leak_sha256": "e" * 64}

    def x(self, i):
        return self.X[i]

    def y(self, i):
        return self.Y[i]

    def length(self, i):
        return N


@pytest.fixture
def tiny(monkeypatch, tmp_path):
    """A small recipe and a start file standing in for fold 0 (its sha256 pinned in place of October's)."""
    torch.set_num_threads(1)
    for k, v in {"CROP": 8192, "BATCH": 2, "VAL_CROPS": 4, "VAL_EVERY": 2, "LAST_EVERY": 2, "NUMBERED_EVERY": 4,
                 "CAP": 6, "WARMUP": 2, "MIN_STEPS": 4, "PATIENCE": 4, "DIVERGE_AFTER": 2, "STREAK": 3,
                 "WINDOW": 10, "MAX_RELOADS": 2, "CAP_HARD": True, "DATA": tmp_path / "data"}.items():
        monkeypatch.setattr(S, k, v)
    torch.manual_seed(7)
    start = tmp_path / "start.pt"
    torch.save(D.build_model().state_dict(), start)
    monkeypatch.setattr(S, "START_SHA", S.sha256_file(start))
    monkeypatch.setattr(S, "free_gb", lambda p: 100.0)
    monkeypatch.setattr(S, "wait_clear", lambda log: 0)    # the machine's own renders never hold a unit test
    real = S.p5_refusal
    monkeypatch.setattr(S, "p5_refusal", lambda p5: None)  # an untrained start can't beat the input; tested below
    return tmp_path, start, real


def run(tmp, start, name="a", pairs=None, **kw):
    return S.run_train(pairs or Tiny(), tmp / name, "cpu", start, data=tmp / "data", log=lambda *_: None, **kw)


def best_sha(out):
    return S.state_sha(torch.load(out / "best.pt", map_location="cpu"))


# --- the recipe's pure rules -------------------------------------------------------------------------------------------

def test_schedule_is_warmup_then_cosine():
    assert S.lr_at(0) == pytest.approx(S.LR / S.WARMUP)
    assert S.lr_at(S.WARMUP - 1) == pytest.approx(S.LR)
    assert S.lr_at(S.WARMUP) == pytest.approx(S.LR)
    assert S.lr_at(S.CAP) == pytest.approx(S.LR_END)
    mid = S.WARMUP + (S.CAP - S.WARMUP) // 2
    assert S.lr_at(mid) == pytest.approx((S.LR + S.LR_END) / 2, rel=1e-3)


def test_recipe_is_the_plans():
    assert (S.BATCH, S.LR, S.LR_END, S.WARMUP, S.CAP) == (12, 1e-4, 2e-5, 200, 4500)
    assert (S.VAL_EVERY, S.VAL_CROPS, S.GAIN, S.PATIENCE, S.MIN_STEPS) == (250, 192, 0.002, 1500, 1500)
    assert (S.LAST_EVERY, S.NUMBERED_EVERY, S.DISK_GUARD_GB, S.SEED) == (250, 500, 15.0, 0)
    assert (S.STREAK, S.WINDOW, S.WINDOW_SHARE, S.MAX_RELOADS) == (25, 200, 0.2, 5)
    assert (S.DIVERGE_FACTOR, S.DIVERGE_AFTER, S.DIVERGE_CHECKS) == (1.15, 500, 2)
    assert (S.GRAD_REL_L2, S.GRAD_COS) == (0.01, 0.999)
    assert S.START_SHA.startswith("103f9a30") and S.START_SHA.endswith("668e")
    assert S.CROP == D.CROP


def test_kept_rule_takes_only_a_point_two_percent_gain():
    c = [{"step": 0, "val": 100.0}, {"step": 250, "val": 99.9}, {"step": 500, "val": 99.7}, {"step": 750, "val": 99.6}]
    assert S.kept(c) == (500, 99.7)
    assert S.kept(c[:2]) == (0, 100.0)
    assert not S.improved(float("nan"), 1.0)


def test_early_stop_needs_both_the_minimum_and_the_patience():
    assert not S.early_stop(1250, 0)
    assert S.early_stop(1500, 0)
    assert not S.early_stop(2000, 750)
    assert S.early_stop(2250, 750)


def test_divergence_is_two_checks_in_a_row_after_500():
    c = [{"step": 0, "val": 10.0}, {"step": 250, "val": 12.0}, {"step": 500, "val": 12.0}]
    assert not S.diverged(c)
    c.append({"step": 750, "val": 11.6})
    assert not S.diverged(c)
    c.append({"step": 1000, "val": 11.6})
    assert S.diverged(c)
    c.append({"step": 1250, "val": 11.0})
    assert not S.diverged(c)


def test_nonfinite_rule_streak_window_and_stop():
    nf = S.NonFinite()
    assert [nf.see(False) for _ in range(24)] == ["skip"] * 24
    assert nf.see(False) == "reload"
    assert nf.see(True) == "ok"
    nf = S.NonFinite()                                       # scattered: more than 20% of the last 200
    acts = [nf.see(i % 4 != 0) for i in range(200)]
    assert "reload" in acts
    nf = S.NonFinite()
    acts = []
    for _ in range(S.MAX_RELOADS + 1):                       # "after 5 reloads, stop": the sixth failure stops
        acts += [nf.see(False) for _ in range(S.STREAK)]
    assert acts.count("reload") == S.MAX_RELOADS and acts[-1] == "stop" and acts.count("stop") == 1


def test_gradient_and_validation_checks():
    a = np.random.default_rng(0).standard_normal(1000)
    assert S.grad_check(a, a * 1.001)["pass"]
    assert not S.grad_check(a, a * 1.05)["pass"]                       # 5% off in size
    b = a.copy()
    b[:10] = -b[:10]
    r = S.grad_check(a, b)
    assert not r["pass"] and r["cos"] < S.GRAD_COS
    assert not S.grad_check(a, np.r_[a[:-1], np.nan])["pass"]
    assert S.val_check(100.0, 100.4)["pass"] and not S.val_check(100.0, 100.6)["pass"]


def test_output_under_cprime_folders_refuses(tmp_path):
    for p in ("learn/direc-sep", "learn/direc-sep/x/y", "learn/rebuild-gap/models"):
        assert S.output_refusal(tmp_path / p, tmp_path) is not None
    assert S.output_refusal(tmp_path / "learn/stem-pairs/nets/stemfit-no1", tmp_path) is None
    assert S.output_refusal(S.DATA / "learn/direc-sep/models-ctl-f0") is not None


def test_direc_is_unchanged():
    assert hashlib.sha256((pathlib.Path(D.__file__)).read_bytes()).hexdigest() == DIREC_SHA


def test_the_train_command_is_seen_as_an_mps_job():
    from learn import real_song_exam as X

    for py in ("/Users/u/ndsp-presets/tools/msst-venv/bin/python", "/Users/u/ndsp-presets/tools/demucs-venv/bin/python"):
        cmd = f"{py} -m learn.direc_stem train --net stemfit-no1 --device mps --data-dir /Users/u/ndsp-presets"
        assert X.mps_jobs([(42, cmd)]) == [(42, cmd[:160])]


# --- tiny CPU runs --------------------------------------------------------------------------------------------------------

def test_tiny_run_is_deterministic_and_declared_before_training(tiny):
    tmp, start, _ = tiny
    a = run(tmp, start, "a")
    b = run(tmp, start, "b")
    assert best_sha(tmp / "a") == best_sha(tmp / "b")
    assert S.state_sha(torch.load(tmp / "a" / "last.pt")) == S.state_sha(torch.load(tmp / "b" / "last.pt"))
    assert [c["val"] for c in a["curve"]] == [c["val"] for c in b["curve"]]
    assert a["status"] == "done" and a["reason"] == "cap" and a["steps"] == S.CAP
    assert [c["step"] for c in a["curve"]] == [0, 2, 4, 6]
    assert a["declared"]["kept"] == S.KEPT_RULE
    assert a["start"]["sha256_before"] == a["start"]["sha256_after"] == S.START_SHA
    assert sorted(p.name for p in (tmp / "a").iterdir()) == ["best.pt", "last.pt", "step-0004.pt", "train.json"]
    D.load_model(tmp / "a" / "best.pt")                                 # plain state dicts direc reads
    D.load_model(tmp / "a" / "step-0004.pt")


def test_a_second_train_into_the_same_folder_refuses(tiny):
    tmp, start, _ = tiny
    run(tmp, start, "a")
    with pytest.raises(SystemExit, match="exists"):
        run(tmp, start, "a")


def test_validation_rows_never_train(tiny):
    tmp, start, _ = tiny
    p = Tiny()
    p.train = p.train + [9]
    with pytest.raises(SystemExit, match="validation rows are also training rows"):
        run(tmp, start, pairs=p)
    seen = []
    p = Tiny()
    real = S.make_batch

    def spy(pairs, idx, dev, rng=None, offsets=None):
        if rng is not None:
            seen.extend(int(i) for i in idx)
        return real(pairs, idx, dev, rng=rng, offsets=offsets)

    S.make_batch, saved = spy, S.make_batch
    try:
        run(tmp, start, "spy", pairs=p)
    finally:
        S.make_batch = saved
    assert seen and set(seen) <= set(p.train)
    rows, _ = S.val_crops(p)
    assert set(rows) <= set(p.val)


def test_step_zero_is_validated_and_can_be_kept(tiny, monkeypatch):
    tmp, start, _ = tiny
    monkeypatch.setattr(S, "LR", 0.0)
    monkeypatch.setattr(S, "LR_END", 0.0)
    rec = run(tmp, start)
    assert rec["curve"][0]["step"] == 0 and rec["kept_step"] == 0
    assert "BRDT-stopped" in rec["r4"]
    start_state = torch.load(start, map_location="cpu")
    assert best_sha(tmp / "a") == S.state_sha(start_state)


def test_planted_nans_reload_then_stop(tiny, monkeypatch):
    tmp, start, _ = tiny
    real = D.training_loss
    calls = {"n": 0}

    def bad(p, y, *a, **k):
        calls["n"] += 1
        loss = real(p, y, *a, **k)
        return loss * float("nan") if calls["n"] > 3 else loss

    monkeypatch.setattr(D, "training_loss", bad)
    rec = run(tmp, start)
    assert rec["status"] == "stopped" and rec["reason"] == "non-finite"
    assert len(rec["reloads"]) == S.MAX_RELOADS
    assert rec["reloads"][0] == {"at": 2, "from": "last.pt", "skipped": 3}
    D.load_model(tmp / "a" / "best.pt")


def test_rising_validation_stops_as_divergence(tiny, monkeypatch):
    tmp, start, _ = tiny
    vals = iter([10.0, 10.5, 12.0, 12.0, 12.0])
    monkeypatch.setattr(S, "validate", lambda *a, **k: {"val": next(vals), "base": 50.0, "gate": 1.0})
    monkeypatch.setattr(S, "CAP", 100)
    monkeypatch.setattr(S, "PATIENCE", 50)
    rec = run(tmp, start)
    assert rec["status"] == "done" and rec["reason"] == "divergence" and rec["steps"] == 6
    assert rec["kept_step"] == 0


def test_low_disk_stops_cleanly(tiny, monkeypatch):
    tmp, start, _ = tiny
    monkeypatch.setattr(S, "free_gb", lambda p: 14.9)
    rec = run(tmp, start)
    assert rec["status"] == "stopped" and rec["reason"] == "DISK GUARD" and rec["steps"] == 2
    D.load_model(tmp / "a" / "last.pt")


def test_sigterm_leaves_a_loadable_last(tiny):
    tmp, start, _ = tiny
    rec = run(tmp, start, hook=lambda step: os.kill(os.getpid(), signal.SIGTERM) if step == 3 else None)
    assert rec["status"] == "stopped" and rec["reason"] == "signal" and rec["steps"] == 3
    assert rec["files"]["last"]["step"] == 3
    D.load_model(tmp / "a" / "last.pt")
    assert signal.getsignal(signal.SIGTERM) is not None


def test_start_hash_is_checked_before_and_after(tiny, monkeypatch):
    tmp, start, _ = tiny
    bad = tmp / "other.pt"
    bad.write_bytes(start.read_bytes() + b"x")
    with pytest.raises(SystemExit, match="not October fold 0"):
        run(tmp, bad)

    def touch(step):
        if step == 1:
            with open(start, "ab") as fh:
                fh.write(b"x")

    with pytest.raises(SystemExit, match="fold0.pt changed"):
        run(tmp, start, "b", hook=touch)


def test_trainer_refuses_cprime_folders(tiny):
    tmp, start, _ = tiny
    with pytest.raises(SystemExit, match="R7"):
        S.run_train(Tiny(), tmp / "data/learn/direc-sep/new", "cpu", start, data=tmp / "data", log=lambda *_: None)
    with pytest.raises(SystemExit, match="R7"):
        S.run_train(Tiny(), tmp / "data/learn/rebuild-gap", "cpu", start, data=tmp / "data", log=lambda *_: None)
    assert not (tmp / "data").exists()


def test_p5_refuses_a_start_that_does_not_beat_the_input(tiny, monkeypatch):
    tmp, start, real = tiny
    monkeypatch.setattr(S, "p5_refusal", real)
    assert real({"beats_input": {"pass": True, "val": 1, "base": 2}}) is None
    assert "off the CPU" in real({"beats_input": {"pass": True}, "val0": S.val_check(100.0, 101.0)})
    rec = run(tmp, start)                                    # an untrained net loses to the input on these pairs
    assert rec["status"] == "stopped" and rec["reason"] == "P5" and rec["steps"] == 0
    assert "input-as-DI" in rec["p5"]["refused"] and not (tmp / "a" / "last.pt").exists()


# --- the pair files, the commands, nets.json -------------------------------------------------------------------------------

def make_root(tmp, start, smoke=False):
    """A data root holding fold 0's stand-in at its real path and a pairs root in the pairs step's layout (data.json,
    leak.json, stems/<id>.npy, windows/<window>.npy cut by data.json's target slice): 8 group-one and 8 group-two
    pairs, two windows shared by four pairs each per group."""
    from learn import board_retrain as T

    data = tmp / "data"
    f0 = data / S.START_PATH
    f0.parent.mkdir(parents=True, exist_ok=True)
    f0.write_bytes(start.read_bytes())
    root = T.pairs_root(data, smoke)
    (root / "leak.json").parent.mkdir(parents=True, exist_ok=True)
    (root / "leak.json").write_text(json.dumps({"schema": T.SCHEMAS["leak"], "rows": []}))
    t = Tiny()
    rows = []
    for g, base, net in (("one", 0, "stemfit-no24"), ("two", 6, "stemfit-no1")):
        for j in range(8):
            w = base + j // 4
            win = root / f"windows/w{w}.npy"
            stem = root / f"stems/{g}{j}.npy"
            for p, a in ((win, np.r_[np.zeros(OFF), t.Y[w], np.zeros(OFF)]), (stem, t.X[w] * (1 + 0.1 * j))):
                p.parent.mkdir(parents=True, exist_ok=True)
                if not p.exists():
                    np.save(p, a.astype(np.float32))
            rows.append({"id": f"{g}{j}", "group": g, "net": net, "cls": "clean" if j % 2 else "crunch",
                         "stem_sha256": S.sha256_file(stem), "window": f"w{w}", "window_sha256": S.sha256_file(win)})
    (root / "data.json").write_text(json.dumps({"schema": T.SCHEMAS["data"], "pairs": rows,
                                                "leak_sha256": S.sha256_file(root / "leak.json"),
                                                "target": {"slice": [OFF, OFF + N]}}))
    return data, root


OFF = 300                                                    # the windows' lead-in before the target slice


def test_pairs_split_by_group_and_hash_checked(tiny):
    tmp, start, _ = tiny
    data, root = make_root(tmp, start)
    p = S.Pairs(root, "stemfit-no1")                         # trains on group two, validates on group one
    assert [p.rows[i]["group"] for i in p.train] == ["two"] * 8
    assert [p.rows[i]["group"] for i in p.val] == ["one"] * 8
    assert not set(p.train) & set(p.val)
    q = S.Pairs(root, "stemfit-no24")
    assert q.train == p.val and q.val == p.train
    assert p.length(0) == N and p.cls(1) == "clean" and p.x(0).dtype == np.float32
    assert np.array_equal(p.y(0), Tiny().Y[0])                # the window cut to the target slice
    assert p.rows[0]["id"] == "one0" and p.info["data_sha256"] == S.sha256_file(root / "data.json")
    with pytest.raises(SystemExit, match="--net"):
        S.Pairs(root, "stemfit-no3")
    doc = json.loads((root / "data.json").read_text())
    bad = json.loads(json.dumps(doc))
    bad["pairs"][8]["net"] = "stemfit-no24"                   # a group-two row naming the other net
    (root / "data.json").write_text(json.dumps(bad))
    with pytest.raises(SystemExit, match="another net"):
        S.Pairs(root, "stemfit-no1")
    (root / "data.json").write_text(json.dumps({**doc, "leak_sha256": "0" * 64}))
    with pytest.raises(SystemExit, match="leak.json"):
        S.Pairs(root, "stemfit-no1")
    (root / "data.json").write_text(json.dumps(doc))
    np.save(root / "stems/two3.npy", np.zeros(N, np.float32))
    with pytest.raises(SystemExit, match="not data.json's"):
        S.Pairs(root, "stemfit-no1")


def test_commands_train_both_nets_then_seal(tiny, monkeypatch):
    from learn import board_retrain as T

    tmp, start, _ = tiny
    data, root = make_root(tmp, start)
    for net in S.NETS:
        S.main(["train", "--net", net, "--device", "cpu", "--data-dir", str(data)])
        assert (root / "train" / net / "DONE").exists()
    hashes = S.pair_hashes(root)
    entry = {T.KEY_PAIRS: {"leak_sha256": hashes["leak_sha256"]}}
    for net in S.NETS:                                       # the tiny real runs gain (no scripted validation here)
        assert json.loads((root / f"train/{net}/train.json").read_text())["kept_step"] == S.CAP
    sha = S.write_nets(root, data=data, ledger_entry=entry, log=lambda *_: None)
    doc = json.loads((root / "nets.json").read_text())
    assert sha == S.sha256_file(root / "nets.json") and doc["schema"] == T.SCHEMAS["nets"]
    assert set(doc["nets"]) == set(S.NETS) and doc["data_sha256"] == hashes["data_sha256"]
    for net, r in doc["nets"].items():
        assert r["path"] == f"learn/stem-pairs/train/{net}/best.pt" and r["kept_step"] > 0
        assert r["sha256"] == S.sha256_file(data / r["path"])


def kept_run(tmp, start, monkeypatch, smoke=False):
    """Both nets trained through the commands with a scripted validation that gains at step 2 (kept step 2)."""
    data, root = make_root(tmp, start, smoke)
    for net in S.NETS:
        vals = iter([10.0, 9.0, 9.5, 9.6])
        monkeypatch.setattr(S, "validate", lambda *a, **k: {"val": next(vals), "base": 50.0, "gate": 1.0})
        S.main(["train", "--net", net, "--device", "cpu", "--data-dir", str(data)] + (["--smoke"] if smoke else []))
    return data, root


def test_nets_refuses_on_a_data_or_leak_hash_mismatch(tiny, monkeypatch):
    from learn import board_retrain as T

    tmp, start, _ = tiny
    data, root = kept_run(tmp, start, monkeypatch)
    good = S.pair_hashes(root)
    with pytest.raises(SystemExit, match="phase_board_retrain_pairs"):
        S.write_nets(root, data=data, ledger_entry={T.KEY_PAIRS: {"leak_sha256": "0" * 64}}, log=lambda *_: None)
    with pytest.raises(SystemExit, match="phase_board_retrain_pairs"):
        S.write_nets(root, data=data, ledger_entry={}, log=lambda *_: None)
    entry = {T.KEY_PAIRS: {"leak_sha256": good["leak_sha256"]}}
    S.write_nets(root, data=data, ledger_entry=entry, log=lambda *_: None)
    doc = json.loads((root / "data.json").read_text())
    doc["pairs"] = doc["pairs"][:-1]
    (root / "data.json").write_text(json.dumps(doc))
    with pytest.raises(SystemExit, match="trained on data_sha256"):
        S.write_nets(root, data=data, ledger_entry=entry, log=lambda *_: None)
    (root / "leak.json").write_text("{}")
    entry = {T.KEY_PAIRS: {"leak_sha256": S.sha256_file(root / "leak.json")}}
    with pytest.raises(SystemExit, match="trained on (data|leak)_sha256"):
        S.write_nets(root, data=data, ledger_entry=entry, log=lambda *_: None)


def test_nets_refuses_a_swapped_best_and_an_unfinished_run(tiny, monkeypatch):
    from learn import board_retrain as T

    tmp, start, _ = tiny
    data, root = kept_run(tmp, start, monkeypatch)
    entry = {T.KEY_PAIRS: {"leak_sha256": S.sha256_file(root / "leak.json")}}
    best = root / "train/stemfit-no24/best.pt"
    best.write_bytes((root / "train/stemfit-no24/last.pt").read_bytes() + b"")
    if S.sha256_file(best) != json.loads((root / "train/stemfit-no24/train.json").read_text())["files"]["best"]["sha256"]:
        with pytest.raises(SystemExit, match="best.pt sha256"):
            S.write_nets(root, data=data, ledger_entry=entry, log=lambda *_: None)
    rec = json.loads((root / "train/stemfit-no1/train.json").read_text())
    assert S.net_refusal("stemfit-no1", {**rec, "status": "running"}, rec["files"]["best"]["sha256"],
                         S.pair_hashes(root)).endswith("not a finished run")
    assert "stopped early" in S.net_entry("stemfit-no1", {**rec, "status": "stopped", "reason": "signal"},
                                          "a" * 64, "x", "b" * 64)["flags"][0]


def test_kept_step_zero_is_brdt_stopped(tiny, monkeypatch):
    tmp, start, _ = tiny
    data, root = make_root(tmp, start)
    monkeypatch.setattr(S, "validate", lambda *a, **k: {"val": 10.0, "base": 50.0, "gate": 1.0})
    with pytest.raises(SystemExit) as e:
        S.main(["train", "--net", "stemfit-no1", "--device", "cpu", "--data-dir", str(data)])
    assert e.value.code == S.EXIT_STEP0
    stop = json.loads((root / "STOPPED.json").read_text())
    assert stop["code"] == "BRDT-stopped" and stop["numbers"]["step_0"] == ["stemfit-no1"]
    with pytest.raises(SystemExit, match="STOPPED.json"):
        S.main(["train", "--net", "stemfit-no24", "--device", "cpu", "--data-dir", str(data)])
    with pytest.raises(SystemExit, match="STOPPED.json"):
        S.write_nets(root, data=data, ledger_entry={}, log=lambda *_: None)


def test_a_run_cut_short_before_any_gain_is_not_r4(tiny, monkeypatch):
    """Review B's A2: a stop that is not a finished run (here DISK GUARD at step 2, no gain yet) exits 2, writes no R4
    record and no STOPPED.json, and `nets` refuses it as stopped early before any gain."""
    from learn import board_retrain as T

    tmp, start, _ = tiny
    data, root = make_root(tmp, start)
    vals = iter([10.0, 9.0, 9.5, 9.6])                     # stemfit-no1 gains at step 2 and finishes
    monkeypatch.setattr(S, "validate", lambda *a, **k: {"val": next(vals), "base": 50.0, "gate": 1.0})
    S.main(["train", "--net", "stemfit-no1", "--device", "cpu", "--data-dir", str(data)])
    monkeypatch.setattr(S, "validate", lambda *a, **k: {"val": 10.0, "base": 50.0, "gate": 1.0})
    monkeypatch.setattr(S, "free_gb", lambda p: 14.0 if "train" in str(p) else 100.0)
    with pytest.raises(SystemExit) as e:
        S.main(["train", "--net", "stemfit-no24", "--device", "cpu", "--data-dir", str(data)])
    assert e.value.code == S.EXIT_STOPPED
    rec = json.loads((root / "train/stemfit-no24/train.json").read_text())
    assert rec["status"] == "stopped" and rec["reason"] == "DISK GUARD" and rec["kept_step"] == 0
    assert "r4" not in rec and "before any gain" in rec["note"] and not (root / "STOPPED.json").exists()
    entry = {T.KEY_PAIRS: {"leak_sha256": S.sha256_file(root / "leak.json")}}
    with pytest.raises(SystemExit, match="before any gain"):
        S.write_nets(root, data=data, ledger_entry=entry, log=lambda *_: None)
    assert not (root / "STOPPED.json").exists() and not (root / "nets.json").exists()


def test_a_signal_before_any_gain_exits_2_without_r4(tiny, monkeypatch):
    tmp, start, _ = tiny
    data, root = make_root(tmp, start)
    monkeypatch.setattr(S, "validate", lambda *a, **k: {"val": 10.0, "base": 50.0, "gate": 1.0})
    real = S.run_train

    def with_kill(*a, **k):
        return real(*a, **k, hook=lambda step: os.kill(os.getpid(), signal.SIGTERM) if step == 1 else None)

    monkeypatch.setattr(S, "run_train", with_kill)
    with pytest.raises(SystemExit) as e:
        S.main(["train", "--net", "stemfit-no1", "--device", "cpu", "--data-dir", str(data)])
    assert e.value.code == S.EXIT_STOPPED and not (root / "STOPPED.json").exists()
    rec = json.loads((root / "train/stemfit-no1/train.json").read_text())
    assert rec["reason"] == "signal" and rec["kept_step"] == 0 and "r4" not in rec
    assert S.net_refusal("stemfit-no1", rec, rec["files"]["best"]["sha256"], S.pair_hashes(root),
                         smoke=True).endswith("not R4)")


def test_p5_failure_writes_the_stop(tiny, monkeypatch):
    tmp, start, real = tiny
    data, root = make_root(tmp, start)
    monkeypatch.setattr(S, "p5_refusal", real)
    monkeypatch.setattr(S, "validate", lambda *a, **k: {"val": 60.0, "base": 50.0, "gate": 1.0})
    with pytest.raises(SystemExit) as e:
        S.main(["train", "--net", "stemfit-no24", "--device", "cpu", "--data-dir", str(data)])
    assert e.value.code == S.EXIT_STOPPED
    assert json.loads((root / "STOPPED.json").read_text())["reason"] == "training: a P5 check failed"


def test_smoke_flags_a_kept_step_zero_and_writes_nets(tiny, monkeypatch):
    tmp, start, _ = tiny
    data, root = make_root(tmp, start, smoke=True)
    assert root.name == "stem-pairs-smoke"
    monkeypatch.setattr(S, "validate", lambda *a, **k: {"val": 10.0, "base": 50.0, "gate": 1.0})
    for net in S.NETS:
        S.main(["train", "--net", net, "--device", "cpu", "--data-dir", str(data), "--smoke", "--steps", "4",
                "--val-every", "2"])
    assert not (root / "STOPPED.json").exists()
    rec = json.loads((root / "train/stemfit-no1/train.json").read_text())
    assert rec["steps"] == 4 and [c["step"] for c in rec["curve"]] == [0, 2, 4] and rec["smoke"]
    S.main(["nets", "--data-dir", str(data), "--smoke"])
    doc = json.loads((root / "nets.json").read_text())
    assert doc["smoke"] and all("kept step 0" in r["flags"][-1] for r in doc["nets"].values())
    with pytest.raises(SystemExit, match="smoke root only"):
        S.main(["train", "--net", "stemfit-no1", "--device", "cpu", "--data-dir", str(data), "--steps", "4"])


def test_eval_compares_with_october_folds_by_class(tiny, monkeypatch):
    from learn import board_retrain as T

    tmp, start, _ = tiny
    data, root = kept_run(tmp, start, monkeypatch)
    f2 = data / T.R.NET_PATH.format(f=2)
    f2.parent.mkdir(parents=True, exist_ok=True)
    f2.write_bytes(start.read_bytes())
    monkeypatch.setitem(T.R.NETS, 2, S.sha256_file(f2))
    out = S.run_eval(root, "stemfit-no1", "cpu", data=data, log=lambda *_: None)
    assert set(out["models"]) == {"kept", "october-f0", "october-f2"} and out["rows"] == 8
    assert set(out["by_class"]) == {"clean", "crunch"} and out["by_class"]["clean"]["kept"]["n"] == 4
    assert out["models"]["october-f0"]["val"] == out["models"]["october-f2"]["val"]     # the same weights here
    assert "diagnostic only" in out["diagnostic"]
    assert (root / "train/stemfit-no1/eval.json").exists()


def test_mps_commands_refuse_beside_another_mps_job(tiny, monkeypatch):
    tmp, start, _ = tiny
    data, _ = make_root(tmp, start, smoke=True)
    monkeypatch.setattr(S, "mps_busy", lambda: [(99, "msst-venv/bin/python -m learn.stem_pairs build --device mps")])
    with pytest.raises(SystemExit, match="another MPS job"):
        S.main(["train", "--net", "stemfit-no1", "--device", "mps", "--data-dir", str(data), "--smoke"])
    with pytest.raises(SystemExit, match="another MPS job"):
        S.main(["eval", "--net", "stemfit-no1", "--device", "mps", "--data-dir", str(data), "--smoke"])


# --- the amendment phase_board_retrain_trainer_cpu --------------------------------------------------------------------------

def test_the_trainer_runs_on_the_cpu_with_six_threads(tiny, monkeypatch):
    from learn import board_retrain as T

    assert S.TRAIN_DEVICE == T.TRAINER_CPU["device"] == "cpu" and S.THREADS == T.TRAINER_CPU["threads"] == 6
    tmp, start, _ = tiny
    data, root = make_root(tmp, start)
    with pytest.raises(SystemExit, match="phase_board_retrain_trainer_cpu"):
        S.main(["train", "--net", "stemfit-no1", "--device", "mps", "--data-dir", str(data)])
    assert not (root / "train").exists()
    threads = []
    monkeypatch.setattr(torch, "set_num_threads", lambda n: threads.append(n))
    S.main(["train", "--net", "stemfit-no1", "--data-dir", str(data)])          # the default device: the CPU
    rec = json.loads((root / "train/stemfit-no1/train.json").read_text())
    assert threads == [6] and rec["device"] == "cpu" and rec["threads"] == 6
    assert rec["amendment"] == "phase_board_retrain_trainer_cpu"
    assert rec["p5"]["mps_checks"] == S.P5_CPU_NOTE and "val0" not in rec["p5"] and "grad" not in rec["p5"]
    assert rec["p5"]["beats_input"]["val"] == rec["curve"][0]["val"]           # still measured (the refusal is patched)


def test_the_cpu_trainer_waits_for_renders_and_separations(tiny, monkeypatch):
    tmp, start, _ = tiny
    monkeypatch.setattr(S, "wait_clear", REAL_WAIT)
    seq = iter([[(7, "holds a render slot")], [(8, "msst-venv/bin/python -m learn.stem_pairs build --device cpu")], []])
    monkeypatch.setattr(S, "beside_busy", lambda: next(seq))
    monkeypatch.setattr(S, "WAIT_POLL_S", 0)
    said = []
    assert S.wait_clear(said.append) == 0 and len(said) == 1 and "render" in said[0]
    data, root = make_root(tmp, start)
    order = []
    monkeypatch.setattr(S, "wait_clear", lambda log: order.append("wait") or 0)
    real = S.Pairs
    monkeypatch.setattr(S, "Pairs", lambda *a, **k: order.append("pairs") or real(*a, **k))
    S.main(["train", "--net", "stemfit-no24", "--device", "cpu", "--data-dir", str(data)])
    assert order[:2] == ["wait", "pairs"]


def test_beside_busy_sees_renders_and_separations_but_not_its_launchers(monkeypatch):
    from learn import board_model as BM
    from learn import ks_extend as KS

    me = os.getpid()
    ps = [(me, "msst-venv/bin/python -m learn.direc_stem train --net stemfit-no1 --device cpu"),
          (11, "/bin/zsh -c 'setopt no_bg_nice; nohup msst-venv/bin/python -m learn.direc_stem train ...'"),
          (21, "/x/msst-venv/bin/python -u -m learn.stem_pairs build --device cpu --order desc"),
          (22, "/x/.venv/bin/python -m learn.board render --name brd-x"),
          (23, "/usr/bin/vim notes")]
    monkeypatch.setattr(KS, "_ps", lambda: ps)
    monkeypatch.setattr(BM, "held_slots", lambda *a, **k: [31])
    import subprocess

    real_run = subprocess.run
    monkeypatch.setattr(subprocess, "run", lambda argv, **k: type("R", (), {"stdout": f"{me} 11\n11 1\n"})()
                        if argv[:2] == ["ps", "-axo"] and argv[2] == "pid=,ppid=" else real_run(argv, **k))
    got = {pid for pid, _ in S.beside_busy()}
    assert got == {21, 22, 31}
    # Review B's A1: a watcher shell that is not an ancestor and names the msst python in its text never blocks; a real
    # msst python program does.
    ps += [(41, "/bin/zsh -c while pgrep -f 'msst-venv/bin/python -m learn.direc_stem'; do sleep 60; done"),
           (42, "/bin/zsh -c source snap.sh && msst-venv/bin/python -m learn.direc_stem train --net x | grep step"),
           (43, "grep msst-venv/bin/python"), (44, "/x/tools/msst-venv/bin/python -m learn.stem_pairs build --device mps")]
    got = {pid for pid, _ in S.beside_busy()}
    assert got == {21, 22, 31, 44}
    monkeypatch.setattr(BM, "held_slots", lambda *a, **k: [])
    assert {pid for pid, _ in S.mps_busy()} == {21, 44}


@pytest.mark.skipif(not (os.environ.get("RUN_MPS_TESTS") and torch.backends.mps.is_available()),
                    reason="set RUN_MPS_TESTS=1 with MPS free")
def test_tiny_mps_run_records_p5_against_the_cpu(tiny, monkeypatch):
    """On MPS the trainer measures P5 itself: the step-0 validation against the CPU's and the first batch's gradient
    against the CPU's (the review's amendment 2). The real-length gradient check is test_direc_mps_gradient.py."""
    tmp, start, real = tiny
    monkeypatch.setattr(S, "p5_refusal", lambda p5: None)
    rec = S.run_train(Tiny(), tmp / "m", "mps", start, data=tmp / "data", log=lambda *_: None)
    assert rec["device"] == "mps" and rec["status"] == "done"
    assert rec["p5"]["val0"]["pass"], rec["p5"]
    assert rec["p5"]["grad"]["pass"], rec["p5"]


SMOKE = pathlib.Path("~/ndsp-presets/learn/stem-pairs-smoke").expanduser()


@pytest.mark.skipif(not (SMOKE / "data.json").exists(), reason="no smoke pairs on this machine")
def test_the_smoke_pairs_load_as_the_trainer_reads_them():
    """The review's amendment 3: the trainer's reader on the real smoke data (every file hash-checked)."""
    for net in S.NETS:
        p = S.Pairs(SMOKE, net)
        assert p.train and p.val and not set(p.train) & set(p.val)
        for i in (p.train[0], p.val[0]):
            assert len(p.x(i)) == 480000 and len(p.y(i)) == 480000 and p.cls(i) in ("clean", "crunch")
            assert np.isfinite(p.x(i)).all() and np.isfinite(p.y(i)).all()


def test_the_mps_guard_ignores_its_own_launcher_shells():
    assert S.ancestors({10: 5, 5: 2, 2: 1, 1: 0}, 10) == {10, 5, 2, 1}
    assert S.ancestors({10: 10}, 10) == {10}
    assert S.mps_busy() == [] or all(pid != os.getpid() for pid, _ in S.mps_busy())


# --- the amendment phase_board_retrain_soft_cap (the user's rule: no arbitrary predefined limits) ---------------------------

def scripted(monkeypatch, vals):
    it = iter(vals)
    monkeypatch.setattr(S, "validate", lambda *a, **k: {"val": next(it), "base": 50.0, "gate": 1.0})


def test_the_cap_is_soft_a_run_still_improving_goes_on(tiny, monkeypatch):
    tmp, start, _ = tiny
    monkeypatch.setattr(S, "CAP_HARD", False)
    scripted(monkeypatch, [10.0, 9.0, 8.0, 7.0, 6.0, 6.0, 6.0, 6.0])  # gains at 2, 4, 6 (the cap) and 8; flat after
    lrs = []
    rec = run(tmp, start, hook=lambda step: lrs.append(S.lr_at(step - 1)))
    assert rec["status"] == "done" and rec["reason"] == "early stop"
    assert rec["kept_step"] == 8 and rec["steps"] == 12 > S.CAP              # past the cap while it improved
    assert lrs[S.CAP:] == [S.LR_END] * (12 - S.CAP)                          # the cosine's end rate after the cap
    assert rec["declared"]["cap_rule"].startswith("soft (phase_board_retrain_soft_cap)")


def test_the_soft_cap_ends_a_run_that_stopped_improving(tiny, monkeypatch):
    tmp, start, _ = tiny
    monkeypatch.setattr(S, "CAP_HARD", False)
    scripted(monkeypatch, [10.0, 9.0, 9.0, 9.0, 9.0])                   # one gain at 2: the early stop holds at 6
    rec = run(tmp, start)
    assert rec["reason"] == "early stop" and rec["steps"] == 6 and rec["kept_step"] == 2


def test_the_smoke_steps_stay_a_hard_stop(tiny, monkeypatch):
    tmp, start, _ = tiny
    data, root = make_root(tmp, start, smoke=True)
    monkeypatch.setattr(S, "CAP_HARD", False)
    scripted(monkeypatch, [10.0, 9.0, 8.0, 7.0])
    S.main(["train", "--net", "stemfit-no1", "--device", "cpu", "--data-dir", str(data), "--smoke", "--steps", "6",
            "--val-every", "2"])
    rec = json.loads((root / "train/stemfit-no1/train.json").read_text())
    assert rec["reason"] == "cap" and rec["steps"] == 6 and rec["declared"]["cap_rule"].startswith("hard")


def test_a_kept_step_zero_stop_carries_its_curve(tiny, monkeypatch):
    tmp, start, _ = tiny
    data, root = make_root(tmp, start)
    scripted(monkeypatch, [10.0, 10.5, 10.1])                          # no gain: the early stop at 4 (a finished run)
    with pytest.raises(SystemExit) as e:
        S.main(["train", "--net", "stemfit-no24", "--device", "cpu", "--data-dir", str(data)])
    assert e.value.code == S.EXIT_STEP0
    stop = json.loads((root / "STOPPED.json").read_text())
    assert stop["numbers"]["curve"] == [[0, 10.0], [2, 10.5], [4, 10.1]]
    assert "not read as the route's end" in stop["numbers"]["note"]
