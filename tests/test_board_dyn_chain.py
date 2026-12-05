"""brd-dyn's chain (`learn/board_dyn_chain.zsh`, U6's premise stage): a dry run (CHAIN_FAKE) in order, the second row
only on DYNP's call (need-level's exit 0, not on 10), a failing step stopping the chain with STOPPED.json and nothing
later starting, a stop refusing every relaunch, and the launcher's form (no_bg_nice, braced variables, no caffeinate in
front of a python, PIDs to the PID file)."""

import json
import os
import pathlib
import re
import shutil
import subprocess

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
CHAIN = REPO / "learn" / "board_dyn_chain.zsh"
ZSH = shutil.which("zsh")
pytestmark = pytest.mark.skipif(ZSH is None, reason="zsh is not installed")


def _run(root, stage="premise", fail=None, level=None):
    env = dict(os.environ, CHAIN_FAKE="1", CHAIN_MAIN="/made/up/python")
    for k in ("CHAIN_FAIL", "CHAIN_LEVEL"):
        env.pop(k, None)
    if fail:
        env["CHAIN_FAIL"] = fail
    if level is not None:
        env["CHAIN_LEVEL"] = str(level)
    return subprocess.run([ZSH, str(CHAIN), stage, "--data", str(root / "data"), "--root", str(root / "dyn"),
                           "--pids", str(root / "pids.txt")], capture_output=True, text=True, env=env, cwd=REPO,
                          timeout=60)


def _steps(out):
    return re.findall(r"\] (?:step|start) ([\w-]+):", out)


ROW = ["first-{r}", "search-{r}-0", "search-{r}-1", "search-{r}-2", "rerun-{r}", "score-{r}-0", "score-{r}-1",
       "score-{r}-2"]


def _row(r):
    return [s.format(r=r) for s in ROW]


def test_the_premise_stage_runs_the_level_row_on_dynps_call(tmp_path):
    r = _run(tmp_path, level=0)
    assert r.returncode == 0, r.stdout + r.stderr
    assert _steps(r.stdout) == ["repro", *_row("di"), "need-level", *_row("level"), "outcome"]
    assert "search --row dyn-true-di --shard 0/1 --first 2" in r.stdout and "--shard 2/3" in r.stdout
    assert "search --row dyn-true-level --shard 0/1 --rerun" in r.stdout and "outcome --phase premise" in r.stdout
    assert (tmp_path / "dyn" / "premise.DONE").exists() and not (tmp_path / "dyn" / "STOPPED.json").exists()
    pids = (tmp_path / "pids.txt").read_text()
    assert all(f" {n} (stage premise" in pids for n in ("search-di-0", "score-di-2", "search-level-1"))
    r2 = _run(tmp_path)
    assert r2.returncode == 2 and "done" in r2.stdout                     # once


def test_without_dynps_call_the_level_row_does_not_run(tmp_path):
    r = _run(tmp_path, level=10)
    assert r.returncode == 0, r.stdout + r.stderr
    assert _steps(r.stdout) == ["repro", *_row("di"), "need-level", "outcome"]
    assert "dyn-true-level" not in r.stdout.split("need-level")[-1].split("outcome")[0].replace(
        "does not call dyn-true-level", "")


def test_an_unexpected_need_level_exit_stops(tmp_path):
    r = _run(tmp_path, level=1)
    assert r.returncode == 2 and json.loads((tmp_path / "dyn" / "STOPPED.json").read_text())["step"] == "need-level"


@pytest.mark.parametrize("fail", ["repro", "first-di", "search-di-1", "score-di-2", "outcome"])
def test_a_failing_step_stops_the_chain_and_every_relaunch(tmp_path, fail):
    r = _run(tmp_path, fail=fail)
    assert r.returncode == 2
    steps = _steps(r.stdout)
    assert fail in steps and "outcome" not in steps[:-1] and not (tmp_path / "dyn" / "premise.DONE").exists()
    stop = json.loads((tmp_path / "dyn" / "STOPPED.json").read_text())
    assert stop["step"] == fail and stop["code"] == "DYNP-stopped" and stop["by"] == "the chain"
    r2 = _run(tmp_path)
    assert r2.returncode == 2 and "every stage refuses" in r2.stdout


def test_a_coded_stop_refuses_the_launch(tmp_path):
    (tmp_path / "dyn" / "premise").mkdir(parents=True)
    (tmp_path / "dyn" / "premise" / "stop.json").write_text("{}")
    r = _run(tmp_path)
    assert r.returncode == 2 and "every stage refuses" in r.stdout and _steps(r.stdout) == []


def test_only_the_premise_stage_exists(tmp_path):
    r = _run(tmp_path, stage="fit")
    assert r.returncode == 64 and "only 'premise'" in r.stdout


def test_the_launchers_form():
    src = CHAIN.read_text()
    assert "setopt no_bg_nice" in src and "caffeinate -i -w $$" in src
    assert not re.search(r"caffeinate[^\n]*\$\{?MAIN", src)               # never caffeinate in front of a python
    assert not re.search(r"\$[A-Za-z_]+:", src)                           # braced variables before a colon
    assert "brd-dyn-pids.txt" in src and "learn.board_dyn_check" in src
