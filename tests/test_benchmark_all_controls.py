"""The runner of the read behind "match tries every active control": its rule, its caps, and one run on the synthetic chain."""

from __future__ import annotations

import fcntl
import json
import math
import os
import pathlib
import shutil
import signal
import sqlite3
import subprocess
import sys
import time

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from research import benchmark_all_controls as R

SAMPLE = ROOT / "samples" / "SW50R_Atlas_Topology.xml"


def scores(*values):
    return {f"p{i}": v for i, v in enumerate(values)}


# --- the declared rule ---------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("values, code", [
    ((-0.2, -0.1, -0.1, -0.05, 0.0, 0.02), "MXC-ships"),
    ((0.0,) * 6, "MXC-ships"),
    ((0.1, 0.2, -0.3, 0.05, -0.05, 0.0), "MXC-six-more"),          # mean 0, two pairs further
    ((0.2, -0.3, 0.05, 0.05, 0.05, -0.05), "MXC-ships"),           # mean exactly 0 (1e-17 as floats), one further
    ((0.10, -0.05, -0.05, -0.05, -0.05, -0.05), "MXC-ships"),      # one pair further by exactly 0.10
    ((0.10, 0.10, -0.2, -0.2, -0.2, -0.2), "MXC-six-more"),        # two pairs further by exactly 0.10
    ((0.0999, 0.0999, -0.2, -0.2, -0.2, -0.2), "MXC-ships"),
    ((0.001,) * 6, "MXC-six-more"),                                # any mean above 0
])
def test_the_rule_at_six_pairs(values, code):
    got = R.outcome(scores(*values))
    assert got["code"] == code
    assert got["ship"] is (True if code == "MXC-ships" else None)


@pytest.mark.parametrize("values, code", [
    ((-0.3,) * 6 + (-0.2,) * 6, "MXC-level"),
    ((0.0,) * 12, "MXC-level"),
    ((0.05,) * 12, "MXC-not-as-is"),
    ((0.35, -0.25) * 6, "MXC-not-as-is"),                          # mean exactly 0.05, interval across 0
    ((0.34, -0.25) * 6, "MXC-level"),                              # mean 0.045, interval across 0
    ((0.02, 0.03) * 6, "MXC-not-as-is"),                           # mean under 0.05, interval wholly above 0
    ((0.5, 0.5, 0.5) + (-0.3,) * 9, "MXC-level"),                  # pairs further by 0.10 decide at 6 only
])
def test_the_rule_at_twelve_pairs(values, code):
    got = R.outcome(scores(*values))
    assert got["code"] == code
    assert got["ship"] is (code == "MXC-level")


def test_an_unscored_pair_gives_no_decision_and_any_other_count_is_refused():
    got = R.outcome(scores(-0.5, -0.5, -0.5, -0.5, -0.5, None))
    assert (got["code"], got["ship"], got["unscored"]) == ("MXC-unscored", None, ["p5"])
    for n in (3, 5, 7, 11):
        with pytest.raises(ValueError, match="6 or 12"):
            R.outcome(scores(*[-0.1] * n))


def test_the_interval_is_students_t_at_90_percent():
    stats = pytest.importorskip("scipy.stats")
    for df, t in R.T_95.items():
        assert t == pytest.approx(stats.t.ppf(0.95, df), abs=1e-6)
    xs = [0.1, -0.2, 0.05, -0.3, 0.0, -0.1]
    low, high = stats.t.interval(0.90, 5, loc=sum(xs) / 6, scale=stats.sem(xs))
    assert R.interval(xs) == pytest.approx((sum(xs) / 6, low, high), abs=1e-6)


def judged(all_line, now_line, all_high, now_high):
    def d(x):
        return {"distance": x, "reason": None if x is not None else "refused"}
    return {"line": {"all-ctl": d(all_line), "now-300": d(now_line)},
            "chords-high": {"all-ctl": d(all_high), "now-300": d(now_high)}}


def test_a_pairs_score_is_the_mean_log_ratio_of_the_two_riffs():
    assert R.pair_score(judged(1.0, 2.0, 3.0, 3.0)) == pytest.approx(math.log(0.5) / 2)
    assert R.pair_score(judged(0.0, 0.0, 1.0, 1.0)) == 0
    assert R.pair_score(judged(None, 2.0, 1.0, 1.0)) is None      # never the other riff alone
    assert R.pair_score(judged(0.0, 2.0, 1.0, 1.0)) is None       # ln of 0


PLAN = {"parts": {"start point": 1, "weak knobs": 100}, "automatic_least": 580, "automatic_most": 700}


def test_what_a_pair_takes_comes_from_the_budget_match_prints():
    around = 1 + R.OUTSIDE_BOUND + 2 * R.READ_SPECS
    assert R.pair_cost(PLAN) == {"expected": 645 + around + 14, "most": 700 + around + 29}
    assert (R.RENDER_TOTAL, R.USED_BEFORE) == (5100, 97)


def test_a_pair_is_refused_only_when_its_need_does_not_fit():
    assert R.render_refusal(751, 751, "x") is None
    assert R.render_refusal(752, 751, "x") == "x: up to 752 renders are needed and 751 are left"


# --- the draw ------------------------------------------------------------------------------------------------------------

def test_no_user_key_or_private_preset_is_ever_listed(tmp_path):
    for name in ("Artists/A/one.xml", "Neural DSP/two.xml", "User/three.xml", "Artists/MonKey.xml",
                 "Neural DSP/my-private.xml", "Artists/Private/four.xml", "Default.xml"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("x")
    assert [n for n, _ in R.factory_files(tmp_path)] == ["Artists/A/one.xml", "Neural DSP/two.xml"]


def test_pairs_are_disjoint_seeded_and_cut_into_steps():
    presets = {a: [{"name": f"{a}{i:02}", "sha256": str(i)} for i in range(11)] for a in R.AMPS}
    pairs = R.cut_pairs(presets)
    used = [p[side]["name"] for p in pairs for side in ("target", "start")]
    assert len(used) == len(set(used)) == 30
    assert all(p[side]["name"].startswith(p["amp"]) for p in pairs for side in ("target", "start"))
    assert [sum(p["step"] == s for p in pairs) for s in (*R.STEPS, "spare")] == [3, 3, 6, 3]
    assert pairs == R.cut_pairs({a: list(reversed(v)) for a, v in presets.items()}) != R.cut_pairs(presets, seed=1)


def test_nothing_renders_before_the_pair_list_is_in_the_ledger(tmp_path):
    ledger = tmp_path / "ledger.json"
    ledger.write_text(json.dumps({"schema": "x", "a": {"pair_list_sha256": "abc123", "render_total": 5100},
                                  "b": {"pair_list_sha256": "abc999", "render_total": 4280}}))
    assert R.seal_refusal("abc123", ledger) is None
    assert "render total of 5100" in R.seal_refusal("abc999", ledger)
    assert "declare it" in R.seal_refusal("def456", ledger)


# --- the guards ----------------------------------------------------------------------------------------------------------

def test_the_port_limit_is_the_render_jobs_own():
    source = (ROOT / "learn/render_job.py").read_text()
    assert f'"--max-ports", type=int, default={R.MAX_PORTS})' in source


def test_ports_refuse_above_the_limit_and_on_the_growth_they_would_add():
    assert R.port_refusal((1, 10_000), 2.36, 706) is None
    assert "restart" in R.port_refusal((1, 235_001), 0, 0)
    assert "would pass" in R.port_refusal((1, 234_000), 2.36, 706)
    assert "cannot be read" in R.port_refusal((None, None), 2.36, 1)


def test_the_measured_growth_replaces_the_first_estimate():
    readings = iter([(7, 100_000), (7, 100_000 + 40 * 706), (8, 1_000)])
    ports = R.Ports(lambda: next(readings))
    ports.check(706)
    ports.renders = 706
    with pytest.raises(R.Stop, match="40.00 each would pass"):
        ports.check(3000)
    with pytest.raises(R.Stop, match="daemon restarted"):
        ports.check(1)


def fill(store, trials, silent=0):
    store.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(store)
    db.execute("CREATE TABLE IF NOT EXISTS trials (silent INTEGER)")
    db.executemany("INSERT INTO trials VALUES (?)", [(1 if i < silent else 0,) for i in range(trials)])
    db.commit()
    db.close()


def test_every_render_is_counted_and_a_cut_off_command_at_its_most(tmp_path):
    ledger = R.Ledger(tmp_path)
    assert ledger.spent() == 0
    ledger.add(event="start", n=0, what="reference", silent=0)
    ledger.add(event="end", n=0, what="reference", renders=1)
    fill(ledger.store, 300)
    ledger.add(event="start", n=2, what="now-300", silent=0)
    ledger.add(event="end", n=2, what="now-300", renders=5)
    assert ledger.spent() == 306
    ledger.add(event="start", n=4, what="all-ctl", silent=0)
    fill(ledger.store, 100, silent=3)
    assert ledger.spent() == 306 + 100 + R.OUTSIDE_BOUND + 6
    ledger.add(event="render", n=5, what="line target", renders=1)
    assert ledger.spent() == 306 + 100 + R.OUTSIDE_BOUND + 6 + 1


def test_a_running_command_is_stopped_at_the_total(tmp_path, monkeypatch):
    monkeypatch.setattr(R, "WATCH_S", 0.05)
    ctx = R.Context(tmp_path, renderer="synthetic")
    asked = iter([None, None, "the step has spent its renders"])
    slow = tmp_path / "slow.py"
    slow.write_text("import time\ntime.sleep(60)\n")
    with pytest.raises(R.Stop, match="spent its renders"):
        ctx.child([slow], tmp_path / "log", lambda: next(asked))
    assert "KeyboardInterrupt" in (tmp_path / "log").read_text()
    with pytest.raises(R.Stop, match="ended with 1"):
        ctx.child(["-c", "raise SystemExit(1)"], tmp_path / "log")


# A render server that is a real process and no plugin: ready at once, never done with a render, gone when told to quit.
# Nobody waits for it for longer than the alarm.
SERVER = """#!{python}
import json, os, pathlib, signal, sys, time
note = pathlib.Path({note!r})
signal.alarm(20)
print(json.dumps({{"ready": True, "xml_state": True, "version": "1.0.0"}}), flush=True)
for line in sys.stdin:
    if "out" in json.loads(line):
        note.write_text(str(os.getpid()))
    if "quit" in json.loads(line):
        time.sleep({closing})
        break
"""
# `match_preset.py` itself, with that server where the compiled one goes.
MATCH = """
import pathlib, sys
sys.path[:0] = [{root!r}, {root!r} + "/scripts"]
import _cli, match_preset
from match import renderer_au
def build(self, source, output):
    output.write_text(pathlib.Path({server!r}).read_text())
    output.chmod(0o755)
renderer_au.AudioUnitRenderer._compile = build
_cli.guarded(match_preset.main)
"""
RUNNER = """
import pathlib, signal, sys
sys.path[:0] = [{root!r}, {root!r} + "/scripts"]
from research import benchmark_all_controls as R
print("ignored at the start:", signal.getsignal(signal.SIGINT) is signal.SIG_IGN, flush=True)
R.WATCH_S = 0.05
out, note = pathlib.Path({out!r}), pathlib.Path({note!r})
try:
    R.Context(out, renderer="synthetic").child(sys.argv[1:], out / "log",
                                               lambda: "the renders are used up" if note.exists() else None)
except R.Stop as stop:
    print("stopped:", stop)
"""


# The runner's own `main`, its lock and all, with one command in the place of `cost`.
LOCKED_RUNNER = """
import sys
sys.path[:0] = [{root!r}, {root!r} + "/scripts"]
import _cli
from research import benchmark_all_controls as R
match = sys.argv[1:]
R.do_cost = lambda args: R.Context(args.out, renderer="synthetic").child(match, args.out / "log")
sys.argv = ["runner", "cost", "--out", {out!r}]
_cli.guarded(R.main)
"""


def match_on_a_stand_in(tmp_path, closing=0.0):
    """The three scripts above, and the arguments that run `match_preset.py` on that server."""
    np, sf = pytest.importorskip("numpy"), pytest.importorskip("soundfile")
    pytest.importorskip("scipy"), pytest.importorskip("pyloudnorm")
    t = np.arange(96000)
    sf.write(str(tmp_path / "di.wav"), 0.5 * np.exp(-(t % 12000) / 4000.0) * np.cos(t * 0.05), 48000)
    names = dict(python=sys.executable, root=str(ROOT), note=str(tmp_path / "server.pid"),
                 server=str(tmp_path / "server.py"), out=str(tmp_path / "out"), closing=closing)
    for name, text in (("server.py", SERVER), ("match.py", MATCH), ("runner.py", RUNNER), ("locked.py", LOCKED_RUNNER)):
        (tmp_path / name).write_text(text.format(**names))
    return [str(a) for a in (
            tmp_path / "match.py", "--template", SAMPLE, "--reference", tmp_path / "di.wav", "--reference-mode",
             "isolated_stem", "--probe-di", tmp_path / "di.wav", "--renderer", "swift", "--no-invert",
             "--out-dir", tmp_path / "run")]


IN_THE_BACKGROUND = ["sh", "-c", '"$@" & wait $!', "sh", sys.executable]


def there(pid):
    try:
        os.kill(pid, 0)                                                  # signal 0 only asks
    except ProcessLookupError:
        return False
    return True


def test_a_script_s_background_job_still_stops_match_and_its_server(tmp_path):
    """A script's `&` job ignores SIGINT and hands that on. The stop at the total has to reach `match` all the same."""
    match = match_on_a_stand_in(tmp_path)
    done = subprocess.run([*IN_THE_BACKGROUND, str(tmp_path / "runner.py"), *match],
                          capture_output=True, text=True, timeout=120, cwd=ROOT)
    log = (tmp_path / "out/log").read_text()
    assert "ignored at the start: True" in done.stdout, done.stdout + done.stderr
    assert "stopped: the renders are used up" in done.stdout, done.stdout + done.stderr + log
    assert "stopped." in log and "Traceback" not in log                  # match's own words when it is interrupted
    assert not there(int((tmp_path / "server.pid").read_text()))


@pytest.mark.parametrize("number", [signal.SIGTERM, signal.SIGHUP, signal.SIGINT])
def test_a_stopped_runner_takes_match_and_its_server_with_it_and_keeps_the_lock_till_then(tmp_path, number):
    """`kill` of a background runner, twice, and a server that takes a second to close."""
    match, out = match_on_a_stand_in(tmp_path, closing=1.0), tmp_path / "out"
    shell = subprocess.Popen([*IN_THE_BACKGROUND, str(tmp_path / "locked.py"), *match], cwd=ROOT,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    until = time.monotonic() + 60
    while not ((tmp_path / "server.pid").exists() and (tmp_path / "server.pid").read_text()):
        assert time.monotonic() < until and shell.poll() is None, (out / "log").read_text()
        time.sleep(0.02)
    server = int((tmp_path / "server.pid").read_text())
    pids = json.loads((out / "pids.jsonl").read_text())
    assert there(server) and there(pids["child"])
    os.kill(pids["runner"], number)
    time.sleep(0.2)
    os.kill(pids["runner"], number)
    with (out / "lock").open("a") as lock:
        held = 0
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                held += 1
                assert time.monotonic() < until
                time.sleep(0.01)
        assert not there(server) and not there(pids["child"])
        assert held                                                      # it was still taken after the signals
    shell.communicate(timeout=30)
    log = (out / "log").read_text()
    assert "stopped." in log and "Traceback" not in log


def test_the_extension_needs_its_flag_and_the_rules_word():
    six_more = {"outcome": {"code": "MXC-six-more"}}
    assert "user's own yes" in R.extension_refusal(False, six_more)
    assert "only when" in R.extension_refusal(True, {"outcome": {"code": "MXC-ships"}})
    assert "only when" in R.extension_refusal(True, None)
    assert R.extension_refusal(True, six_more) is None


def test_pairs_from_other_code_do_not_count(tmp_path):
    assert R.same_code({"a": "1", "b": "1"}, "1") is None
    assert "b ran on other code" in R.same_code({"a": "1", "b": "2"}, "1")
    for name in R.CODE:
        path = tmp_path / name
        (path.parent if path.suffix else path).mkdir(parents=True, exist_ok=True)
    (tmp_path / "research/benchmark_all_controls.py").write_text("a")
    (tmp_path / "match/search.py").write_text("a")
    first = R.code_id(tmp_path)
    (tmp_path / "match/notes.md").write_text("words")
    assert R.code_id(tmp_path) == first
    (tmp_path / "match/search.py").write_text("b")
    assert R.code_id(tmp_path) != first


# --- the smoke's checks --------------------------------------------------------------------------------------------------

def finished(**search):
    base = {"budget": 100, "accounting": {"renders": 40, "cache_hits": 50},
            "stages": [{"name": "today", "renders": 60}, {"name": "sweep", "renders": 30}],
            "snapshots": [{"stop_after_pass": 0, "stage": "today"}, {"stop_after_pass": 1, "stage": "sweep"}],
            "coverage": {"a/b": {"status": "searched", "kept": None},
                         "name": {"status": "not tried", "kept": False, "reason": "a name"}}}
    return {"search": {**base, **search}}


def test_the_checks_pass_a_run_whose_books_balance():
    assert R.arm_problems(finished(), 40, ["a/b", "/name"]) == []
    as_list = [{"path": "a/b", "status": "searched"}, {"path": "name", "status": "not tried", "reason": "a name"}]
    assert R.arm_problems(finished(coverage=as_list), 40, ["a/b", "/name"]) == []
    assert R.arm_problems({"search": {"budget": 300, "accounting": {"renders": 9, "cache_hits": 0}}}, 9) == []


@pytest.mark.parametrize("search, rows, says", [
    ({}, 41, "its store gained 41"),
    ({"budget": 89}, 40, "a budget of 89"),
    ({"stages": [], "snapshots": []}, 40, "no stages"),
    ({"stages": [{"name": "today", "renders": 40}, {"name": "sweep", "renders": 0}]}, 40, "sum to 40, not the 90"),
    ({"coverage": {"a/b": {"status": "searched"}}}, 40, "1 controls have no coverage row"),
    ({"coverage": {k: {"status": "flipped"} for k in ("a/b", "name", "x")}}, 40, "1 coverage rows name no control"),
    ({"coverage": {"a/b": {"status": "flipped"}, "name": {"status": "not tried"}}}, 40, "no reason is given"),
    ({"coverage": {"a/b": {"status": "switched on, echo time not found"}, "name": {"status": "flipped"}}}, 40, "no reason"),
    ({"coverage": {"a/b": {"status": "swept"}, "name": {"status": "flipped"}}}, 40, "not declared: ['swept']"),
    ({"coverage": [{"path": p, "status": "flipped"} for p in ("a/b", "a/b", "name")]}, 40, "two coverage rows"),
    ({"snapshots": [{"stop_after_pass": 0, "stage": "other"}]}, 40, "name no stage of it: ['other']"),
])
def test_the_checks_name_what_is_wrong(search, rows, says):
    problems = R.arm_problems(finished(**search), rows, ["a/b", "/name"])
    assert len(problems) == 1 and says in problems[0]


def test_a_budget_outside_the_range_it_was_planned_at_is_a_fault():
    controls = ["a/b", "/name"]
    assert R.arm_problems(finished(), 40, controls, {"automatic_least": 90, "automatic_most": 100}) == []
    assert "outside the 101 to 120" in R.arm_problems(finished(), 40, controls,
                                                      {"automatic_least": 101, "automatic_most": 120})[0]


def test_no_change_in_the_sound_is_neither_kept_nor_refused():
    rows = {"a": {"status": "tried, no change in the sound", "kept": None}, "b": {"status": "flipped", "kept": True},
            "c": {"status": "searched", "kept": None}, "d": {"status": "flipped", "kept": False}}
    assert R.status_counts({"search": {"coverage": rows}}) == {
        "searched": 1, "flipped": 2, "tried, no change in the sound": 1, "kept": 1, "neither": 2}


def test_a_stage_file_is_paired_by_its_snapshots_stage_not_by_count(tmp_path, monkeypatch):
    """Seven stages and four snapshots, as `match` has them."""
    names = ["screen", "optimiser", "switches and options", "weak knobs", "refinement", "output level", "re-rank"]
    doc = finished(stages=[{"name": n, "renders": 90 if n == "screen" else 0} for n in names], snapshots=[
        {"stop_after_pass": i, "stage": n} for i, n in enumerate(names[1:5])])
    monkeypatch.setattr(R, "all_controls", lambda: ["a/b", "/name"])
    ctx, pair = R.Context(tmp_path, renderer="synthetic"), {"id": "p"}
    for arm in R.ARMS:
        (ctx.folder(pair) / arm).mkdir(parents=True)
        (ctx.folder(pair) / arm / "summary.json").write_text(json.dumps(doc))
    (ctx.folder(pair) / "arms.json").write_text(json.dumps({a: {"store_rows": 40} for a in R.ARMS}))
    for n in range(4):
        (ctx.folder(pair) / "all-ctl" / f"stage-{n}.json").write_text("{}")
    assert R.pair_problems(ctx, pair) == []
    assert R.snapshot_names(doc) == dict(enumerate(names[1:5]))
    (ctx.folder(pair) / "all-ctl/stage-4.json").write_text("{}")
    assert "do not pair" in R.pair_problems(ctx, pair)[0]


def test_every_control_has_one_expected_row_and_the_mono_list_names_real_ones():
    controls = R.all_controls()
    assert len(controls) == len(set(controls)) == 132
    assert set(R.MONO_BLIND) <= set(controls)


# --- the judge on the read's riffs ---------------------------------------------------------------------------------------

def test_the_judge_scores_both_read_riffs_whole_and_reports_a_refusal():
    pytest.importorskip("soundfile")
    for name in R.READ_RIFFS:
        di, _ = R.riff(name)
        got = R.j0(di, di + 0.5 * di ** 3, di)
        assert got["distance"] > 0 and got["reason"] is None
        silent = R.j0(di, di * 0, di)
        assert silent["distance"] is None and silent["reason"]


# --- results -------------------------------------------------------------------------------------------------------------

def read_doc(i, score, stage=0.0, **more):
    d = judged(math.exp(score), 1.0, math.exp(score), 1.0) if score is not None else judged(None, 1.0, 1.0, 1.0)
    return {"id": f"p{i}", "amp": "ac20", "step": "read", "judged": d, "score": score, "unscored": {}, "code": "c",
            "start_over_now": 0.1, "stages": [{"pass": 1, "name": "weak knobs", "score": stage}], "renders": 700,
            "mono_blind_moved": ["delay/delayWidth"], "spatial": {}, "changes": {"tried": 3, "kept": 1}, "coverage": {"flipped": 1},
            "same_sound_as": {}, "arms": {a: {"seconds": 9.0} for a in R.ARMS}, **more}


def test_the_results_carry_the_rule_only_at_six_and_twelve():
    reads = [read_doc(i, 0.2) for i in range(6)]
    assert R.results_of(reads[:3], "s", "c")["outcome"] is None
    six = R.results_of(reads, "s", "c")
    assert six["outcome"]["code"] == "MXC-six-more"
    assert six["stop_after"] == [{"stop_after": 1, "name": "weak knobs", "mean": 0.0, "interval_90": [0.0, 0.0],
                                  "confirmed": False}]
    ships = R.results_of([read_doc(i, -0.2) for i in range(6)], "s", "c")
    assert ships["stop_after"] == [] and ships["synthetic_beside"] == six["synthetic_beside"] == {
        "mean": 0.02, "interval_90": [-0.15, 0.19], "cases": 11, "says": "undecided"}


def test_six_more_says_the_result_the_cost_and_what_it_could_still_show():
    o = R.outcome(scores(0.1, 0.2, -0.3, 0.05, -0.05, 0.06))
    text = "\n".join(R.six_more_text(o, {"expected": 3960, "most": 4612}, 4100))
    assert "user's own yes" in text and "about 3960 renders and at most 4612, on top of the 4100 used of 5100" in text
    assert "+0.010" in text and "average under +0.090" in text
    half = o["interval_90"][1] - o["mean"]                      # the same spread at 12 pairs
    assert f"+-{half:.3f} to about +-{half * 1.795885 / 2.015048 / math.sqrt(2):.3f}" in text


def test_what_is_public_holds_no_setting_and_no_control_name():
    text = json.dumps(R.public_row(read_doc(1, 0.2)))
    assert "delay/" not in text and "/" not in text and ".xml" not in text


def test_only_pairs_a_tenth_apart_are_worth_a_card_and_six_at_most():
    reads = [read_doc(i, s) for i, s in enumerate((0.10, -0.10, 0.0999, None, 0.4, -0.5, 0.2, -0.2, 0.3))]
    assert [r["id"] for r in R.page_pairs(reads)] == ["p5", "p4", "p8", "p6", "p7", "p0"]
    letters = R.page_letters([f"p{i}" for i in range(6)])
    assert sum(v["A"] == "all-ctl" for v in letters.values()) == 3
    assert all(set(v.values()) == set(R.ARMS) for v in letters.values())


def test_the_page_is_the_regular_card_with_a_dry_guitar_button():
    items = [{"id": f"c{n}", "n": n, "letters": {"A": ["all-ctl"], "B": ["now-300"]}} for n in (1, 2)]
    head, cards, js = R.page_parts(items)
    assert cards.count("Target (R)") == cards.count('data-k="di"') == cards.count("Can't judge this one") == 2
    assert "Record" not in cards and '["ref", "di"]' in js and "2 cards" in head
    assert not any(word in head + cards + js for word in R.ARMS)


# --- the commands, with the renders faked --------------------------------------------------------------------------------

@pytest.fixture
def faked(tmp_path, monkeypatch):
    """A sealed draw of 12 pairs, and arms and reads that only write what the commands look at."""
    presets = {a: [{"name": f"{a}{i}", "sha256": "0"} for i in range(8)] for a in R.AMPS}
    draw = {"pairs": R.cut_pairs(presets)}
    (tmp_path / "draw.json").write_text(json.dumps(draw))
    fake = {"ran": [], "score": 0.05, "renders": 700, "problems": [], "most": 700}

    def run_pair(ctx, pair, left=None):
        folder = ctx.folder(pair)
        if R.finished(ctx, pair):
            return json.loads((folder / "arms.json").read_text())
        fake["ran"].append(pair["id"])
        fill(R.Ledger(folder).store, fake["renders"])
        arms = {"code": ctx.code, **{a: {"renders": 1, "seconds": 1.0} for a in R.ARMS}}
        (folder / "arms.json").write_text(json.dumps(arms))
        return arms

    monkeypatch.setattr(R, "seal_refusal", lambda sha: None)
    monkeypatch.setattr(R.Context, "budget", lambda self, pair, settings=None: {
        "parts": {"weak knobs": 0}, "automatic_least": 0, "automatic_most": fake["most"]})
    monkeypatch.setattr(R, "run_pair", run_pair)
    monkeypatch.setattr(R, "pair_problems", lambda ctx, p: [] if R.finished(ctx, p) and not fake["problems"]
                        else fake["problems"] or [f"{p['id']}: not finished"])
    monkeypatch.setattr(R, "read_pair", lambda ctx, p, left=None: read_doc(0, fake["score"], id=p["id"], step=p["step"]))

    def go(*argv):
        monkeypatch.setattr(sys, "argv", ["x", argv[0], "--out", str(tmp_path), *argv[1:]])
        R.main()
    return fake, go, tmp_path


YES = "--user-agreed-to-six-more"


def test_the_commands_in_their_order(faked, capsys):
    fake, go, out = faked
    with pytest.raises(R.Stop, match="run the smoke first"):
        go("read")
    with pytest.raises(R.Stop, match="earlier step failed"):
        go("run", "--step", "read")
    go("run", "--step", "smoke")
    assert sorted(fake["ran"]) == ["ac20-1", "pr12-1", "sw50r-1"]
    with pytest.raises(R.Stop, match="smoke has not been read"):
        go("run", "--step", "read")                             # the stop between the two parts
    go("read")
    assert "3 pairs: the rule needs 6" in capsys.readouterr().out
    with pytest.raises(R.Stop, match="not decided"):
        go("page")
    go("run", "--step", "read")
    with pytest.raises(R.Stop, match="only when"):
        go("run", "--step", "extension", YES)
    go("read")
    text = capsys.readouterr().out
    assert "MXC-six-more stops here" in text and "synthetic chain: +0.020 [-0.15, +0.19], 11 cases, undecided" in text
    assert "at most 4512, on top of the 4297 used of 5100" in text
    with pytest.raises(R.Stop, match="user's own yes"):
        go("run", "--step", "extension")
    go("run", "--step", "extension", YES)
    assert len(fake["ran"]) == len(set(fake["ran"])) == 12
    go("read")                                                  # without the flag the extension is not read
    assert json.loads((out / "results.json").read_text())["pairs"] == 6
    go("read", YES)
    text = capsys.readouterr().out
    assert "MXC-not-as-is" in text and "not confirmed" in text
    assert json.loads((out / "results-6.json").read_text())["outcome"]["code"] == "MXC-six-more"


def test_one_total_for_the_smoke_and_the_read_counted_from_what_was_used(faked):
    """A dear smoke is not refused; the pair that no longer fits in the total is, and stays refused."""
    fake, go, _ = faked
    fake["renders"] = 1000
    go("run", "--step", "smoke")                                # 97 + 3,000 used, and 16 a pair kept back for its reading
    go("read")
    for _ in range(2):
        with pytest.raises(R.Stop, match=r"up to 752 renders are needed and -?\d+ are left"):
            go("run", "--step", "read")
        assert len(fake["ran"]) == 5                            # 3 + 2: 5,097 used


def test_the_renders_of_the_readings_to_come_are_kept_back(faked):
    fake, go, _ = faked
    fake["renders"], fake["most"] = 1700, 1700 - 51             # a pair needs 1,700, and 5,003 are left at the start
    with pytest.raises(R.Stop, match="needed and 1571 are left"):   # 5,003 - 2 x 1,700 - 2 x 16
        go("run", "--step", "smoke")


def test_the_costs_are_printed_before_anything_renders(faked, capsys):
    fake, go, _ = faked
    go("cost")
    text = capsys.readouterr().out
    assert "smoke: about 2211 renders, at most 2256" in text and "at most 4609, of 5100" in text and fake["ran"] == []


def test_a_failed_check_or_changed_code_stops_the_run(faked, monkeypatch):
    fake, go, _ = faked
    go("run", "--step", "smoke")
    go("run", "--step", "smoke")                                # finished pairs are not run again
    go("read")
    assert len(fake["ran"]) == 3
    monkeypatch.setattr(R, "code_id", lambda: "changed")
    with pytest.raises(R.Stop, match="ran on other code"):
        go("run", "--step", "read")
    fake["problems"] = ["ac20-1 all-ctl: it reports no stages"]
    with pytest.raises(R.Stop, match="nothing is read"):
        go("read")


# --- one run on the synthetic chain --------------------------------------------------------------------------------------

@pytest.fixture
def two_pairs(tmp_path):
    """Two (target, start) pairs from samples/: the SW50R sample, and two targets a few controls away from it."""
    pytest.importorskip("numpy")
    pytest.importorskip("soundfile")
    factory = tmp_path / "factory"
    factory.mkdir()
    shutil.copyfile(SAMPLE, factory / "start.xml")
    pairs = []
    for i, change in enumerate(({"sw50rTreble": 80, "sw50rBass": 20}, {"sw50rVolume": 70}), 1):
        spec = tmp_path / f"target-{i}.json"
        spec.write_text(json.dumps({"name": f"target {i}", "parameters": [
            {"module": "sw50rAmp", "key": key, "value": value} for key, value in change.items()]}))
        subprocess.run([sys.executable, str(ROOT / "scripts/apply_spec.py"), "--template", str(SAMPLE), "--spec", str(spec),
                        "--out", str(factory / f"target-{i}.xml")], check=True, capture_output=True, cwd=ROOT)
        pairs.append({"id": f"sw50r-{i}", "amp": "sw50r", "step": "smoke", **{
            side: {"name": name, "sha256": R.file_sha(factory / name)}
            for side, name in (("target", f"target-{i}.xml"), ("start", "start.xml"))}})
    return factory, pairs


# `match_preset.py` with the passes' contract faked on top: `on` searches further than `off` in the same store.
STAND_IN = """
import json, pathlib, sys
sys.path[:0] = [{root!r}, {root!r} + "/scripts"]
import match_preset
argv = sys.argv[1:]
at = argv.index("--passes")
on = argv[at + 1] == "on"
sys.argv = ["match_preset.py"] + argv[:at] + ["--passes", "off"] + argv[at + 2:] + (["--budget", "90"] if on else [])
match_preset.main()
if on:
    from research.benchmark_all_controls import all_controls
    out = pathlib.Path(argv[argv.index("--out-dir") + 1])
    path = out / "summary.json"
    doc = json.loads(path.read_text())
    count = doc["search"]["accounting"]
    doc["search"]["stages"] = [{{"name": "today", "renders": count["renders"] + count["cache_hits"]}}]
    doc["search"]["snapshots"] = [{{"stop_after_pass": 1, "stage": "today"}}]
    doc["search"]["coverage"] = {{c: {{"status": "not tried", "reason": "a stand-in"}} for c in all_controls()}}
    path.write_text(json.dumps(doc))
    (out / "stage-1.json").write_text((out / "match-2.json").read_text())
"""


def test_two_pairs_from_the_reference_to_the_page(two_pairs, tmp_path):
    """The real command, reader, judge and page; only the passes are a stand-in, so that this one is short."""
    factory, pairs = two_pairs
    command = tmp_path / "match_stand_in.py"
    command.write_text(STAND_IN.format(root=str(ROOT)))
    ctx = R.Context(tmp_path / "out", factory, renderer="synthetic", match_command=[str(command)], now_budget="76")
    asked = []

    def budget(pair, settings=None):            # as `match.search.passes_budget` answers
        asked.append(settings)
        return {"parts": {"weak knobs": 40}, "automatic_least": 80, "automatic_most": 90}
    ctx.budget = budget
    reads = []
    for pair in pairs:
        arms = R.run_pair(ctx, pair)
        assert R.pair_problems(ctx, pair) == []
        assert asked[-1][("sw50rAmp", "sw50rVolume")] is not None       # worked out again from the calculated settings
        summaries = {a: json.loads((ctx.folder(pair) / a / "summary.json").read_text()) for a in R.ARMS}
        assert summaries["all-ctl"]["search"]["accounting"]["cache_hits"] > 40      # the first arm's scores, reused
        assert arms["now-300"]["renders"] == summaries["now-300"]["command_accounting"]["total_renders"]
        spent = R.Ledger(ctx.folder(pair)).spent()
        assert spent == 1 + sum(arms[a]["renders"] for a in R.ARMS)
        assert R.run_pair(ctx, pair) == arms and R.Ledger(ctx.folder(pair)).spent() == spent    # resumed: nothing again
        read = R.read_pair(ctx, pair)
        heard = {"start", "now-300", "all-ctl", "stage-1"}
        assert set(read["judged"]["line"]) == set(read["judged"]["chords-high"]) == heard
        assert read["score"] is not None and read["unscored"] == {} and read["judged"]["line"]["start"]["distance"] > 0
        assert read["renders"] == spent + 2 * (1 + len(heard) - len(read["same_sound_as"]))
        assert R.read_pair(ctx, pair) == read
        reads.append(read)
    assert R.results_of(reads, "s", ctx.code)["outcome"] is None                     # two pairs decide nothing
    assert str(tmp_path) not in json.dumps([R.public_row(r) for r in reads])

    if shutil.which("afconvert"):
        for read in reads:                      # a page needs pairs that far apart; these need not be
            read["score"] = 0.2
        got = R.build_page(ctx, reads, {"target-1", "target-2"})
        assert got["cards"] == 2
        assert len(list((ctx.out / "page/clips").glob("*.mp4"))) == 2 * 4
        assert not any(arm in (ctx.out / "page/index.html").read_text() for arm in R.ARMS)
        with pytest.raises(R.Stop, match="built once"):
            R.build_page(ctx, reads)


def test_two_pairs_through_the_real_passes(two_pairs, tmp_path):
    """The contract the runner reads: `--passes on|off`, search.coverage/stages/decisions, and stage-N.json."""
    factory, pairs = two_pairs
    ctx = R.Context(tmp_path / "out", factory, renderer="synthetic")
    for pair in pairs:
        R.run_pair(ctx, pair)
        assert R.pair_problems(ctx, pair) == []
        read = R.read_pair(ctx, pair)
        assert read["score"] is not None and read["stages"] and read["changes"]["tried"] > 0
        assert read["renders"] <= R.pair_cost(ctx.budget(pair))["most"]
        assert [s["name"] for s in read["stages"]] == ["optimiser", "switches and options", "weak knobs", "refinement"]
