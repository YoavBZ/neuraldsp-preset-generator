"""The runner of the read behind "match tries every active control": its rule, its caps, and one run on the synthetic chain."""

from __future__ import annotations

import json
import math
import pathlib
import shutil
import sqlite3
import subprocess
import sys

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


def test_the_steps_add_up_to_the_agreed_caps():
    caps = R.STEP_CAP
    assert R.GATE_CHECKS + caps["smoke"] + caps["read"] == R.TOTAL_CAP == 4280
    assert R.TOTAL_CAP + caps["extension"] == R.EXTENDED_CAP == 8520
    assert 3 * R.PAIR_CAP <= caps["smoke"] and 3 * R.PAIR_CAP <= caps["read"] and 6 * R.PAIR_CAP <= caps["extension"]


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
    ledger.write_text('{"phase": "abc123"}')
    assert R.seal_refusal("abc123", ledger) is None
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


def test_a_step_that_could_pass_its_cap_does_not_start():
    assert R.render_refusal(2 * 706, 706, 2120, "x") is None
    assert "are needed" in R.render_refusal(2 * 706 + 3, 706, 2120, "x")


def test_a_running_command_is_stopped_at_the_cap(tmp_path, monkeypatch):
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


def test_the_extension_needs_its_flag_and_the_rules_word():
    six_more = {"outcome": {"code": "MXC-six-more"}}
    assert "--allow-8520" in R.extension_refusal(False, six_more)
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
            "coverage": {"a/b": {"status": "searched"}, "name": {"status": "not tried", "reason": "a name"}}}
    return {"search": {**base, **search}}


def test_the_checks_pass_a_run_whose_books_balance():
    assert R.arm_problems(finished(), 40, ["a/b", "/name"]) == []
    as_list = [{"path": "a/b", "status": "searched"}, {"path": "name", "status": "not tried", "reason": "a name"}]
    assert R.arm_problems(finished(coverage=as_list), 40, ["a/b", "/name"]) == []
    assert R.arm_problems({"search": {"budget": 300, "accounting": {"renders": 9, "cache_hits": 0}}}, 9) == []


@pytest.mark.parametrize("search, rows, says", [
    ({}, 41, "its store gained 41"),
    ({"budget": 89}, 40, "a budget of 89"),
    ({"stages": []}, 40, "no stages"),
    ({"stages": [{"renders": 40}]}, 40, "sum to 40, not the 90"),
    ({"coverage": {"a/b": {"status": "searched"}}}, 40, "1 controls have no coverage row"),
    ({"coverage": {"a/b": {}, "name": {}, "x": {}}}, 40, "1 coverage rows name no control"),
    ({"coverage": {"a/b": {}, "name": {"status": "Not tried"}}}, 40, "no reason is given"),
    ({"coverage": [{"path": "a/b"}, {"path": "a/b"}, {"path": "name"}]}, 40, "two coverage rows"),
])
def test_the_checks_name_what_is_wrong(search, rows, says):
    problems = R.arm_problems(finished(**search), rows, ["a/b", "/name"])
    assert len(problems) == 1 and says in problems[0]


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
            "start_over_now": 0.1, "stages": [{"stage": "stage-1", "name": "today", "score": stage}], "renders": 700,
            "mono_blind_moved": ["delay/delayWidth"], "spatial": {}, "changes": {"tried": 3, "kept": 1},
            "same_sound_as": {}, "arms": {a: {"seconds": 9.0} for a in R.ARMS}, **more}


def test_the_results_carry_the_rule_only_at_six_and_twelve():
    reads = [read_doc(i, 0.2) for i in range(6)]
    assert R.results_of(reads[:3], "s", "c")["outcome"] is None
    six = R.results_of(reads, "s", "c")
    assert six["outcome"]["code"] == "MXC-six-more"
    assert six["stop_after"] == [{"stop_after": "stage-1", "name": "today", "mean": 0.0, "interval_90": [0.0, 0.0],
                                  "confirmed": False}]
    assert R.results_of([read_doc(i, -0.2) for i in range(6)], "s", "c")["stop_after"] == []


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
    fake = {"ran": [], "score": 0.05, "renders": 700, "problems": []}

    def run_pair(ctx, pair, cap=None):
        folder = ctx.folder(pair)
        if R.finished(ctx, pair):
            return json.loads((folder / "arms.json").read_text())
        fake["ran"].append(pair["id"])
        fill(R.Ledger(folder).store, fake["renders"])
        arms = {"code": ctx.code, **{a: {"renders": 1, "seconds": 1.0} for a in R.ARMS}}
        (folder / "arms.json").write_text(json.dumps(arms))
        return arms

    monkeypatch.setattr(R, "seal_refusal", lambda sha: None)
    monkeypatch.setattr(R, "run_pair", run_pair)
    monkeypatch.setattr(R, "pair_problems", lambda ctx, p: [] if R.finished(ctx, p) and not fake["problems"]
                        else fake["problems"] or [f"{p['id']}: not finished"])
    monkeypatch.setattr(R, "read_pair", lambda ctx, p, cap=None: read_doc(0, fake["score"], id=p["id"], step=p["step"]))

    def go(*argv):
        monkeypatch.setattr(sys, "argv", ["x", argv[0], "--out", str(tmp_path), *argv[1:]])
        R.main()
    return fake, go, tmp_path


def test_the_commands_in_their_order(faked, capsys):
    fake, go, out = faked
    with pytest.raises(R.Stop, match="run the smoke first"):
        go("read")
    with pytest.raises(R.Stop, match="earlier step failed"):
        go("run", "--step", "read")
    go("run", "--step", "smoke")
    assert sorted(fake["ran"]) == ["ac20-1", "pr12-1", "sw50r-1"]
    go("read")
    assert "3 pairs: the rule needs 6" in capsys.readouterr().out
    with pytest.raises(R.Stop, match="not decided"):
        go("page")
    go("run", "--step", "read")
    with pytest.raises(R.Stop, match="only when"):
        go("run", "--step", "extension", "--allow-8520")
    go("read")
    assert "MXC-six-more" in capsys.readouterr().out
    with pytest.raises(R.Stop, match="--allow-8520"):
        go("run", "--step", "extension")
    go("run", "--step", "extension", "--allow-8520")
    assert len(fake["ran"]) == len(set(fake["ran"])) == 12
    go("read")                                                  # without the flag the extension is not read
    assert json.loads((out / "results.json").read_text())["pairs"] == 6
    go("read", "--allow-8520")
    text = capsys.readouterr().out
    assert "MXC-not-as-is" in text and "not confirmed" in text
    assert json.loads((out / "results-6.json").read_text())["outcome"]["code"] == "MXC-six-more"


def test_a_pair_that_no_longer_fits_in_its_step_does_not_start(faked):
    fake, go, _ = faked
    fake["renders"] = 710
    for _ in range(2):                                          # and starting the step again changes nothing
        with pytest.raises(R.Stop, match="1420 renders spent of 2120"):
            go("run", "--step", "smoke")
        assert len(fake["ran"]) == 2


def test_a_failed_check_or_changed_code_stops_the_run(faked, monkeypatch):
    fake, go, _ = faked
    go("run", "--step", "smoke")
    go("run", "--step", "smoke")                                # finished pairs are not run again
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
sys.argv = ["match_preset.py"] + argv[:at] + argv[at + 2:] + (["--budget", "90"] if on else [])
match_preset.main()
if on:
    from research.benchmark_all_controls import all_controls
    out = pathlib.Path(argv[argv.index("--out-dir") + 1])
    path = out / "summary.json"
    doc = json.loads(path.read_text())
    count = doc["search"]["accounting"]
    doc["search"]["stages"] = [{{"name": "today", "renders": count["renders"] + count["cache_hits"]}}]
    doc["search"]["coverage"] = {{c: {{"status": "not tried", "reason": "a stand-in"}} for c in all_controls()}}
    path.write_text(json.dumps(doc))
    (out / "stage-1.json").write_text((out / "match-2.json").read_text())
"""


def test_two_pairs_from_the_reference_to_the_page(two_pairs, tmp_path):
    """The real command, reader and judge; only the passes are a stand-in, until `match` has them."""
    factory, pairs = two_pairs
    command = tmp_path / "match_stand_in.py"
    command.write_text(STAND_IN.format(root=str(ROOT)))
    ctx = R.Context(tmp_path / "out", factory, renderer="synthetic", match_command=[str(command)], budget="76")
    reads = []
    for pair in pairs:
        arms = R.run_pair(ctx, pair)
        assert R.pair_problems(ctx, pair) == []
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


def has_passes():
    pytest.importorskip("numpy")
    from match_preset import build_parser
    return any("--passes" in action.option_strings for action in build_parser()._actions)


def test_two_pairs_through_the_real_passes(two_pairs, tmp_path):
    """The contract the runner reads: `--passes on|off`, search.coverage/stages/decisions, and stage-N.json."""
    if not has_passes():
        pytest.skip("waits for match's passes: match_preset.py has no --passes yet (unit A and the command)")
    factory, pairs = two_pairs
    ctx = R.Context(tmp_path / "out", factory, renderer="synthetic")
    for pair in pairs:
        R.run_pair(ctx, pair)
        assert R.pair_problems(ctx, pair) == []
        read = R.read_pair(ctx, pair)
        assert read["score"] is not None and read["stages"] and read["changes"]["tried"] > 0
        assert read["renders"] <= R.PAIR_CAP
