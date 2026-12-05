"""brd-dyn's chain (`learn/board_dyn_chain.zsh`, U6's premise stage): a dry run (CHAIN_FAKE) in order, the second row
only on DYNP's call (need-level's exit 0, not on 10), a failing step stopping the chain with STOPPED.json and nothing
later starting, a stop refusing every relaunch, the PID file holding the chain and every step it started (the code
review's amendment 3), a failing shard naming its still-running siblings without killing them, and the launcher's form
(no_bg_nice, braced variables, no caffeinate in front of a python)."""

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


def _run(root, stage="premise", fail=None, level=None, slow=None):
    env = dict(os.environ, CHAIN_FAKE="1", CHAIN_MAIN="/made/up/python")
    for k in ("CHAIN_FAIL", "CHAIN_LEVEL", "CHAIN_SLOW"):
        env.pop(k, None)
    if fail:
        env["CHAIN_FAIL"] = fail
    if level is not None:
        env["CHAIN_LEVEL"] = str(level)
    if slow is not None:
        env["CHAIN_SLOW"] = str(slow)
    return subprocess.run([ZSH, str(CHAIN), stage, "--data", str(root / "data"), "--root", str(root / "dyn"),
                           "--pids", str(root / "pids.txt")], capture_output=True, text=True, env=env, cwd=REPO,
                          timeout=60)


def _steps(out):
    return re.findall(r"\] (?:step|start) ([\w-]+):", out)


def _pid_names(root):
    return [line.split()[1] for line in (root / "pids.txt").read_text().splitlines()]


ROW = ["first-{r}", "search-{r}-0", "search-{r}-1", "search-{r}-2", "rerun-{r}", "score-{r}-0", "score-{r}-1",
       "score-{r}-2"]


def _row(r):
    return [s.format(r=r) for s in ROW]


def test_the_premise_stage_runs_the_level_row_on_dynps_call(tmp_path):
    r = _run(tmp_path, level=0)
    assert r.returncode == 0, r.stdout + r.stderr
    steps = ["repro", *_row("di"), "need-level", *_row("level"), "outcome"]
    assert _steps(r.stdout) == steps
    assert "search --row dyn-true-di --shard 0/1 --first 2" in r.stdout and "--shard 2/3" in r.stdout
    assert "search --row dyn-true-level --shard 0/1 --rerun" in r.stdout and "outcome --phase premise" in r.stdout
    assert "dyn-raw-di" not in r.stdout                                    # the offered row is never the chain's
    assert (tmp_path / "dyn" / "premise.DONE").exists() and not (tmp_path / "dyn" / "STOPPED.json").exists()
    assert _pid_names(tmp_path) == ["chain", *steps]                       # amendment 3: every step's PID
    assert all(line.split()[0].isdigit() for line in (tmp_path / "pids.txt").read_text().splitlines())
    r2 = _run(tmp_path)
    assert r2.returncode == 2 and "done" in r2.stdout                     # once


def test_without_dynps_call_the_level_row_does_not_run(tmp_path):
    r = _run(tmp_path, level=10)
    assert r.returncode == 0, r.stdout + r.stderr
    assert _steps(r.stdout) == ["repro", *_row("di"), "need-level", "outcome"]
    assert "does not call dyn-true-level" in r.stdout and "--row dyn-true-level" not in r.stdout


def test_an_unexpected_need_level_exit_stops(tmp_path):
    r = _run(tmp_path, level=1)
    assert r.returncode == 2 and json.loads((tmp_path / "dyn" / "STOPPED.json").read_text())["step"] == "need-level"


@pytest.mark.parametrize("fail", ["repro", "first-di", "search-di-1", "score-di-2", "rerun-di", "outcome"])
def test_a_failing_step_stops_the_chain_and_every_relaunch(tmp_path, fail):
    r = _run(tmp_path, fail=fail)
    assert r.returncode == 2
    steps = _steps(r.stdout)
    assert fail in steps and "outcome" not in steps[:-1] and not (tmp_path / "dyn" / "premise.DONE").exists()
    stop = json.loads((tmp_path / "dyn" / "STOPPED.json").read_text())
    assert stop["step"] == fail and stop["code"] == "DYNP-stopped" and stop["by"] == "the chain"
    assert fail in _pid_names(tmp_path)
    r2 = _run(tmp_path)
    assert r2.returncode == 2 and "every stage refuses" in r2.stdout


def test_a_failing_shard_names_its_running_siblings_and_kills_nothing(tmp_path):
    import time

    t0 = time.monotonic()
    r = _run(tmp_path, fail="search-di-0", slow=3)
    took = time.monotonic() - t0
    assert r.returncode == 2
    stop = json.loads((tmp_path / "dyn" / "STOPPED.json").read_text())
    lines = {line.split()[1]: int(line.split()[0]) for line in (tmp_path / "pids.txt").read_text().splitlines()}
    assert stop["step"] == "search-di-0"
    assert sorted(stop["still_running"]) == sorted([lines["search-di-1"], lines["search-di-2"]])
    # not killed: the siblings hold the output pipe open until they end on their own, after the chain has exited
    assert took >= 3.0 and "not killed" in r.stdout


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
    assert 'record "$$" "chain"' in src and 'record "$!" "caffeinate"' in src
    assert not re.search(r"caffeinate[^\n]*\$\{?MAIN", src)               # never caffeinate in front of a python
    assert not re.search(r"\$[A-Za-z_]+:", src)                           # braced variables before a colon
    assert "brd-dyn-pids.txt" in src and "learn.board_dyn_check" in src
    assert not re.search(r"\bkill\s+(-[0-9A-Z]+\s+)?\"?\$", src.replace("kill -0", ""))   # the chain kills nothing
