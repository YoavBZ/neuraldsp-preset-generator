"""brd-rebuild-2's chain (`learn/stem_pairs_chain.zsh`, U5 of the rebuild-retrain plan): a dry run (CHAIN_FAKE) of each
stage in order, a failing step stopping the chain with STOPPED.json and nothing later starting, the stage gates, and
the launcher's form (no_bg_nice, braced variables, no caffeinate in front of a python: the review's amendment 1)."""

import json
import os
import pathlib
import re
import shutil
import subprocess

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
CHAIN = REPO / "learn" / "stem_pairs_chain.zsh"
ZSH = shutil.which("zsh")
pytestmark = pytest.mark.skipif(ZSH is None, reason="zsh is not installed")


def _run(stage, root, fail=None, extra=()):
    env = dict(os.environ, CHAIN_FAKE="1", CHAIN_MAIN="/made/up/python", CHAIN_MSST="/made/up/msst-python",
               CHAIN_TORCH="/made/up/torch-python")
    env.pop("CHAIN_FAIL", None)
    if fail:
        env["CHAIN_FAIL"] = fail
    return subprocess.run([ZSH, str(CHAIN), stage, "--data", str(root / "data"), "--root", str(root / "pairs"),
                           *extra], capture_output=True, text=True, env=env, cwd=REPO, timeout=60)


def _steps(out):
    return re.findall(r"\] (?:step|start) ([\w-]+):", out)


def test_a_clean_dry_run_walks_every_stage_in_order(tmp_path):
    r = _run("pairs", tmp_path, extra=("--smoke", "6"))
    assert r.returncode == 0, r.stdout + r.stderr
    assert _steps(r.stdout) == ["pool", "plan", "verify-pairs", "windows", "bank", "verify-inputs"]
    assert "--smoke 6" in r.stdout and (tmp_path / "pairs" / "pairs.DONE").exists()
    r = _run("data", tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert _steps(r.stdout) == ["render-0", "render-1", "render-2", "verify-renders", "build-mps", "build-cpu",
                                "verify-stems"]
    assert "build --device mps --order asc --ready" in r.stdout and "--device cpu --order desc --siblings" in r.stdout
    assert (tmp_path / "pairs" / "data.DONE").exists() and not (tmp_path / "pairs" / "STOPPED.json").exists()
    pids = (tmp_path / "pairs" / "pids.txt").read_text()
    assert all(f" {n} " in pids for n in ("render-0", "render-1", "render-2", "build-mps", "build-cpu"))
    bp = (tmp_path / "pairs" / "build-pids.txt").read_text().split()
    assert "build-mps" in bp and "build-cpu" in bp
    r = _run("train", tmp_path)
    assert r.returncode == 0 and _steps(r.stdout) == ["train-no1", "train-no24", "nets", "p6"]
    pids = (tmp_path / "pairs" / "pids.txt").read_text()               # each trainer's pid in the PID file
    assert " train-no1 (stage train" in pids and " train-no24 (stage train" in pids
    assert "eval --device cpu --data-dir" in r.stdout                   # P6 after nets, diagnostic only
    assert "learn.direc_stem train --net stemfit-no1 --device cpu --data-dir" in r.stdout and "--smoke" not in r.stdout
    assert "learn.direc_stem train --net stemfit-no24 --device cpu --data-dir" in r.stdout and "--device mps" not in \
        r.stdout.split("train-no1")[-1]                                     # phase_board_retrain_trainer_cpu
    assert "OMP_NUM_THREADS=6" in r.stdout


def test_a_failing_trainer_stops_the_train_stage(tmp_path):
    assert _run("pairs", tmp_path).returncode == 0 and _run("data", tmp_path).returncode == 0
    r = _run("train", tmp_path, fail="train-no1")
    assert r.returncode == 2 and _steps(r.stdout) == ["train-no1"]
    stop = json.loads((tmp_path / "pairs" / "STOPPED.json").read_text())
    assert stop["step"] == "train-no1" and not (tmp_path / "pairs" / "train.DONE").exists()


def test_the_train_smoke_flag_reaches_the_trainer(tmp_path):
    assert _run("pairs", tmp_path).returncode == 0 and _run("data", tmp_path).returncode == 0
    r = _run("train", tmp_path, extra=("--train-smoke", "20"))
    assert r.returncode == 0 and r.stdout.count("--smoke --steps 20") == 2 and "nets --data-dir" in r.stdout


def _through_train(root):
    for st in ("pairs", "data", "train"):
        assert _run(st, root).returncode == 0, st


def test_the_board_stage_stops_at_each_of_its_four_seals(tmp_path):
    _through_train(tmp_path)
    pr = tmp_path / "pairs"
    segments = [("preview", ["assign", "preview"], "phase_board_retrain_preview", 1),
                ("plan", ["rebuild-di", "carriers", "board-plan"], "phase_board_retrain_plan", 1),
                ("entry", ["search-first", "search-0", "search-1", "search-2", "answers"],
                 "phase_board_entry_brd-rebuild-2", 2),
                ("key", ["board-render-0", "board-render-1", "board-render-2", "score", "hold", "page"],
                 "phase_board_read_brdt-1", 1)]
    for name, steps, key, files in segments:
        r = _run("board", tmp_path)
        assert r.returncode == 0, r.stdout + r.stderr
        assert _steps(r.stdout) == steps, name
        marker = (pr / f"board-seal-{name}.txt").read_text().splitlines()
        assert key in marker[0] and "commit and push" in marker[0] and len(marker) == 1 + files
        assert f"SEAL STOP ({name})" in r.stdout
    r = _run("board", tmp_path)
    assert r.returncode == 0 and _steps(r.stdout) == [] and "every board seal stop is passed" in r.stdout
    assert (pr / "board.DONE").exists() and not (pr / "STOPPED.json").exists()


def test_a_failing_board_step_stops_with_stopped_json(tmp_path):
    _through_train(tmp_path)
    assert _run("board", tmp_path).returncode == 0                       # the preview segment
    r = _run("board", tmp_path, fail="carriers")
    assert r.returncode == 2 and _steps(r.stdout) == ["rebuild-di", "carriers"]
    assert json.loads((tmp_path / "pairs" / "STOPPED.json").read_text())["step"] == "carriers"
    assert not (tmp_path / "pairs" / "board-seal-plan.txt").exists()


@pytest.mark.parametrize("stage,fail,before", [
    ("pairs", "plan", ["pool", "plan"]),
    ("pairs", "verify-inputs", ["pool", "plan", "verify-pairs", "windows", "bank", "verify-inputs"]),
])
def test_a_failing_step_stops_the_chain_and_writes_stopped_json(tmp_path, stage, fail, before):
    r = _run(stage, tmp_path, fail=fail)
    assert r.returncode == 2
    assert _steps(r.stdout) == before                      # nothing after the failing step starts
    doc = json.loads((tmp_path / "pairs" / "STOPPED.json").read_text())
    assert doc["step"] == fail and doc["code"] == "BRDT-stopped" and doc["by"] == "the chain"
    assert not (tmp_path / "pairs" / "pairs.DONE").exists()
    r = _run("pairs", tmp_path)                            # every later launch refuses while STOPPED.json stands
    assert r.returncode == 2 and "every stage refuses" in r.stdout and _steps(r.stdout) == []


def test_a_failing_render_shard_stops_before_the_stems(tmp_path):
    assert _run("pairs", tmp_path).returncode == 0
    r = _run("data", tmp_path, fail="render-1")
    assert r.returncode == 2 and "verify-renders" not in _steps(r.stdout) and "build-mps" not in _steps(r.stdout)
    assert json.loads((tmp_path / "pairs" / "STOPPED.json").read_text())["step"] == "render-1"


def test_a_failing_build_worker_stops_before_p4(tmp_path):
    assert _run("pairs", tmp_path).returncode == 0
    r = _run("data", tmp_path, fail="build-cpu")
    assert r.returncode == 2 and "verify-stems" not in _steps(r.stdout)
    assert not (tmp_path / "pairs" / "data.DONE").exists()


def test_each_stage_waits_for_the_one_before():
    import tempfile

    with tempfile.TemporaryDirectory() as d:
        p = pathlib.Path(d)
        for stage, need in (("data", "pairs"), ("train", "data"), ("board", "train")):
            r = _run(stage, p)
            assert r.returncode == 2 and f"the {need} stage is not done" in r.stdout, stage
        assert _run("made-up", p).returncode == 64


def test_the_launcher_form():
    text = CHAIN.read_text()
    assert re.search(r"^setopt no_bg_nice", text, re.M)
    assert not re.search(r"\$[A-Za-z_]\w*:", text)          # braced variables only (the zsh colon-modifier trap)
    assert not re.search(r"caffeinate[^\n]*python", text)    # no caffeinate in front of a python (amendment 1)
    assert "caffeinate -i -w $$" in text
    assert not re.search(r"git\s+(-C\s+\S+\s+)?(push|commit|add|reset|checkout)", text)   # no script pushes a seal
    assert "env OMP_NUM_THREADS=2" in text and "demucs-venv" in text   # preview and rebuild-di in the demucs venv
