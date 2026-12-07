"""brd-stemfit-lufs's chain (`learn/board_stemfit_chain.zsh`, U1; Phase A's cell stage): a dry run (CHAIN_FAKE) in
order, A8's preflight (`pgrep -fl` and the 15 GB disk guard) before every rendering launch and every shard, the disk
guard stopping the chain before the launch, a failing step stopping the chain with STOPPED.json and nothing later
starting, a stop (the chain's or the cell's own) refusing every relaunch, the PID file holding the chain and every step
it started, a failing shard naming its still-running siblings without killing them, and the launcher's form
(no_bg_nice, braced variables, no caffeinate in front of a python, nothing killed or deleted)."""

import json
import os
import pathlib
import re
import shutil
import subprocess

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
CHAIN = REPO / "learn" / "board_stemfit_chain.zsh"
ZSH = shutil.which("zsh")
pytestmark = pytest.mark.skipif(ZSH is None, reason="zsh is not installed")

RENDERING = ["repro", "first", "search-0", "search-1", "search-2", "rerun", "score-0", "score-1", "score-2"]
STEPS = [*RENDERING, "outcome"]


def _run(root, stage="cell", fail=None, slow=None, free=200):
    env = dict(os.environ, CHAIN_FAKE="1", CHAIN_MAIN="/made/up/python", CHAIN_FREE_GB=str(free))
    for k in ("CHAIN_FAIL", "CHAIN_SLOW"):
        env.pop(k, None)
    if fail:
        env["CHAIN_FAIL"] = fail
    if slow is not None:
        env["CHAIN_SLOW"] = str(slow)
    return subprocess.run([ZSH, str(CHAIN), stage, "--data", str(root / "data"), "--root", str(root / "sfl"),
                           "--pids", str(root / "pids.txt")], capture_output=True, text=True, env=env, cwd=REPO,
                          timeout=60)


def _steps(out):
    return re.findall(r"\] start ([\w-]+):", out)


def _preflights(out):
    return re.findall(r"\] preflight ([\w-]+): \d+ GB free", out)


def _pid_names(root):
    return [line.split()[1] for line in (root / "pids.txt").read_text().splitlines()]


def test_the_cell_stage_runs_in_order_with_a_preflight_before_every_rendering_launch(tmp_path):
    r = _run(tmp_path)
    assert r.returncode == 0, r.stdout + r.stderr
    assert _steps(r.stdout) == STEPS
    assert _preflights(r.stdout) == RENDERING                               # A8: every shard, every rendering step
    lines = r.stdout.splitlines()
    for name in RENDERING:                                                  # each preflight right before its launch
        pf = max(i for i, x in enumerate(lines) if f"] preflight {name}: " in x and "GB free" in x)
        st = next(i for i, x in enumerate(lines) if f"] start {name}:" in x)
        assert pf < st and "pgrep -fl" in lines[min(i for i, x in enumerate(lines) if f"] preflight {name}: " in x)]
    assert "learn.board_stemfit_check repro" in r.stdout
    assert "search --shard 0/1 --first 2" in r.stdout and "search --data-dir" in r.stdout and "--shard 2/3" in r.stdout
    assert "search --shard 0/1 --rerun" in r.stdout and "score --data-dir" in r.stdout and "outcome --data-dir" in r.stdout
    assert (tmp_path / "sfl" / "cell.DONE").exists() and not (tmp_path / "sfl" / "STOPPED.json").exists()
    assert _pid_names(tmp_path) == ["chain", *STEPS]                        # every step's PID
    assert all(line.split()[0].isdigit() for line in (tmp_path / "pids.txt").read_text().splitlines())
    r2 = _run(tmp_path)
    assert r2.returncode == 2 and "done" in r2.stdout                     # once


def test_the_disk_guard_stops_before_the_launch_and_deletes_nothing(tmp_path):
    keep = tmp_path / "data" / "made-up-keep.txt"
    keep.parent.mkdir(parents=True)
    keep.write_text("kept")
    r = _run(tmp_path, free=14)
    assert r.returncode == 2 and _steps(r.stdout) == []                   # repro is never launched
    assert "DISK GUARD: 14 GB free, under 15 GB" in r.stdout and "nothing is deleted" in r.stdout
    stop = json.loads((tmp_path / "sfl" / "STOPPED.json").read_text())
    assert stop["step"] == "repro" and stop["exit"] == 75 and stop["code"] == "SFL-stopped"
    assert keep.read_text() == "kept"
    r2 = _run(tmp_path)
    assert r2.returncode == 2 and "every stage refuses" in r2.stdout


def test_at_the_guard_the_chain_runs(tmp_path):
    r = _run(tmp_path, free=15)
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.parametrize("fail", ["repro", "first", "search-1", "rerun", "score-2", "outcome"])
def test_a_failing_step_stops_the_chain_and_every_relaunch(tmp_path, fail):
    r = _run(tmp_path, fail=fail)
    assert r.returncode == 2
    steps = _steps(r.stdout)
    assert fail in steps and "outcome" not in steps[:-1] and not (tmp_path / "sfl" / "cell.DONE").exists()
    assert steps == STEPS[:STEPS.index(fail) + 1] or fail.startswith(("search-", "score-"))
    stop = json.loads((tmp_path / "sfl" / "STOPPED.json").read_text())
    assert stop["step"] == fail and stop["code"] == "SFL-stopped" and stop["by"] == "the chain"
    assert fail in _pid_names(tmp_path)
    r2 = _run(tmp_path)
    assert r2.returncode == 2 and "every stage refuses" in r2.stdout


def test_a_failing_shard_names_its_running_siblings_and_kills_nothing(tmp_path):
    import time

    t0 = time.monotonic()
    r = _run(tmp_path, fail="search-0", slow=3)
    took = time.monotonic() - t0
    assert r.returncode == 2
    stop = json.loads((tmp_path / "sfl" / "STOPPED.json").read_text())
    lines = {line.split()[1]: int(line.split()[0]) for line in (tmp_path / "pids.txt").read_text().splitlines()}
    assert stop["step"] == "search-0"
    assert sorted(stop["still_running"]) == sorted([lines["search-1"], lines["search-2"]])
    assert took >= 3.0 and "not killed" in r.stdout


def test_the_cells_own_stop_refuses_the_launch(tmp_path):
    (tmp_path / "sfl" / "cell").mkdir(parents=True)
    (tmp_path / "sfl" / "cell" / "stop.json").write_text("{}")
    r = _run(tmp_path)
    assert r.returncode == 2 and "every stage refuses" in r.stdout and _steps(r.stdout) == []


def test_only_the_cell_stage_exists(tmp_path):
    r = _run(tmp_path, stage="pages")
    assert r.returncode == 64 and "only 'cell'" in r.stdout


def test_the_launchers_form():
    src = CHAIN.read_text()
    assert "setopt no_bg_nice" in src and "caffeinate -i -w $$" in src
    assert 'record "$$" "chain"' in src and 'record "$!" "caffeinate"' in src
    assert not re.search(r"caffeinate[^\n]*\$\{?MAIN", src)               # never caffeinate in front of a python
    assert not re.search(r"\$[A-Za-z_]+:", src)                           # braced variables before a colon
    assert "stemfit-lufs-pids.txt" in src and "learn.board_stemfit_check" in src
    assert "pgrep -fl" in src and "GUARD_GB=15" in src                    # A8
    assert not re.search(r"\bkill\s+(-[0-9A-Z]+\s+)?\"?\$", src.replace("kill -0", ""))   # the chain kills nothing
    code = "\n".join(x for x in src.splitlines() if not x.lstrip().startswith("#"))
    assert not re.search(r"\brm\s|\brmdir\b|\bunlink\b|launchctl|PACE|pkill|killall", code)
