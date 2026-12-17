"""brd-dial's fan chain (`learn/dial_fans_chain.zsh`, U3/U4): a dry run (CHAIN_FAKE) of each stage in order, the idle
assertion right before every separation and training step (one MPS job, never beside a render), the render and
feature shards, a failing step stopping the chain with STOPPED.json, a stop refusing every relaunch, the PID file, and
the launcher's form (no_bg_nice, braced variables, no caffeinate in front of a python)."""

import json
import os
import pathlib
import re
import shutil
import subprocess

import pytest

REPO = pathlib.Path(__file__).resolve().parents[1]
CHAIN = REPO / "learn" / "dial_fans_chain.zsh"
ZSH = shutil.which("zsh")
pytestmark = pytest.mark.skipif(ZSH is None, reason="zsh is not installed")


def _run(root, stage, part="pilot", fail=None):
    env = dict(os.environ, CHAIN_FAKE="1", CHAIN_MAIN="/made/up/python", CHAIN_MSST="/made/up/msst")
    env.pop("CHAIN_FAIL", None)
    if fail:
        env["CHAIN_FAIL"] = fail
    return subprocess.run([ZSH, str(CHAIN), stage, "--part", part, "--data", str(root / "data"),
                           "--pids", str(root / "pids.txt")], capture_output=True, text=True, env=env, cwd=REPO,
                          timeout=60)


def _steps(out):
    return re.findall(r"\] start ([\w-]+):", out)




def test_each_stage_runs_its_steps_in_order(tmp_path):
    r = _run(tmp_path, "fans")
    assert r.returncode == 0, r.stdout + r.stderr
    assert _steps(r.stdout) == ["verify-draw", "bank", "render-0", "render-1", "render-2", "verify-renders",
                                "idle-separate", "separate", "features-0", "features-1", "features-2", "verify-stems"]
    assert "/made/up/msst -u -m learn.dial_fans separate --part pilot" in r.stdout
    assert "/made/up/python -u -m learn.dial_fans render --part pilot" in r.stdout and "--shard 2/3" in r.stdout
    assert (tmp_path / "data" / "board-dial" / "pilot" / "fans.DONE").exists()
    r = _run(tmp_path, "train")
    assert r.returncode == 0, r.stdout + r.stderr
    assert _steps(r.stdout) == ["idle-train", "gradcheck", "fit", "read"]
    assert "pilot-fit --upto pilot" in r.stdout and "pilot-read --upto pilot" in r.stdout
    r = _run(tmp_path, "train", part="batch1")
    assert _steps(r.stdout) == ["idle-train", "fit", "read"]                                 # the gradient check once
    r = _run(tmp_path, "smoke")
    assert r.returncode == 0, r.stdout + r.stderr
    assert _steps(r.stdout) == ["bank", "render", "verify-renders", "idle-separate", "separate", "features",
                                "verify-stems"]
    assert all("--smoke" in line for line in r.stdout.splitlines() if "learn.dial_fans " in line
               and " idle " not in line)
    assert (tmp_path / "data" / "board-dial" / "pilot-smoke" / "smoke.DONE").exists()


def test_idle_is_asserted_right_before_every_separation_and_training_step(tmp_path):
    for stage in ("fans", "train", "smoke"):
        s = _steps(_run(tmp_path / stage, stage).stdout)
        for step in ("separate", "gradcheck", "fit"):
            if step in s:
                i = s.index(step)
                assert s[i - 1].startswith("idle-") or s[i - 1] == "gradcheck", (stage, s)
        assert not any(x.startswith("render") for x in s[s.index(next(x for x in s if x.startswith("idle-"))):])


def test_a_failing_step_stops_the_chain_and_every_relaunch(tmp_path):
    r = _run(tmp_path, "fans", fail="idle-separate")
    assert r.returncode == 2 and "separate" not in _steps(r.stdout)[-1:]
    stop = json.loads((tmp_path / "data" / "board-dial" / "pilot" / "STOPPED.json").read_text())
    assert stop["step"] == "idle-separate" and stop["by"] == "the chain"
    r2 = _run(tmp_path, "fans")
    assert r2.returncode == 2 and _steps(r2.stdout) == [] and "a stop stands" in r2.stdout
    r3 = _run(tmp_path, "train")
    assert r3.returncode == 2 and _steps(r3.stdout) == []


def test_a_failing_shard_names_its_siblings(tmp_path):
    r = _run(tmp_path, "fans", fail="render-1")
    assert r.returncode == 2
    stop = json.loads((tmp_path / "data" / "board-dial" / "pilot" / "STOPPED.json").read_text())
    assert stop["step"] == "render-1" and isinstance(stop["still_running"], list)
    assert "verify-renders" not in _steps(r.stdout)


def test_the_pid_file_holds_the_chain_and_every_step(tmp_path):
    _run(tmp_path, "fans")
    names = [line.split()[1] for line in (tmp_path / "pids.txt").read_text().splitlines()]
    assert names[0] == "chain" and {"render-0", "render-1", "render-2", "separate", "idle-separate"} <= set(names)


def test_the_launcher_form():
    text = CHAIN.read_text()
    assert "setopt no_bg_nice" in text and "caffeinate -i -w $$ &" in text
    code = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
    assert not re.search(r"caffeinate[^\n]*(python|MAIN|MSST)", code)
    assert not re.search(r"\$[A-Za-z_]+:", text)                                              # braced before a colon
    assert "rm -rf" not in code and not re.search(r"\bkill (?!-0 )", code)                     # liveness checks only


def test_the_refit_stage_runs_once_into_its_own_folder(tmp_path):
    r = _run(tmp_path, "refit")
    assert r.returncode == 0, r.stdout + r.stderr
    assert _steps(r.stdout) == ["idle-refit", "fit", "read"]
    assert "pilot-fit --upto pilot --refit" in r.stdout and "pilot-read --upto pilot --refit" in r.stdout
    done = tmp_path / "data" / "board-dial" / "reads" / "pilot-cap200" / "report.json"
    done.parent.mkdir(parents=True)
    done.write_text("{}\n")
    r = _run(tmp_path, "refit")
    assert r.returncode == 2 and _steps(r.stdout) == [] and "no second re-fit" in r.stdout
