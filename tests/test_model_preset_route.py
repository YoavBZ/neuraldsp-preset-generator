"""The song-file route in `scripts/model_preset.py` (clean-route plan U3, 2026-12-07; crunch-route plan U3, 0.7.133):
both classes take the rebuild route (`learn/product_rebuild.py`, run as subprocesses; brd-rebuild for clean, brd-dyn
for crunch); every stop gives brd-model's preset with the route named; the gate follows `GATE_FROM` per class; the
canary is beside. Stages are stubbed: nothing renders, no numpy."""

from __future__ import annotations

import ast
import json
import pathlib
import subprocess
import sys

import pytest

REPO_ROOT = pathlib.Path(__file__).parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import model_preset as M  # noqa: E402
import route_canary as RC  # noqa: E402
from format.parser import parse_file  # noqa: E402
from format.structured import build  # noqa: E402

EXAMPLE = REPO_ROOT / "samples" / "Example_Clean_PR12.xml"
MODEL_SETTINGS = {"parameters/outputGain": "7.3", "parameters/gateActive": "true",
                  "parameters/gateThreshold": "-62.5", "pr12Amp/pr12Volume": "0.4", "pr12Amp/pr12Treble": "0.5"}
ANSWER_SETTINGS = {"parameters/outputGain": "7.3", "parameters/gateActive": "false",
                   "parameters/gateThreshold": "-80", "pr12Amp/pr12Volume": "0.61", "pr12Amp/pr12Treble": "0.5"}


def values(path):
    return {"/".join(k): p.value for k, p in build(parse_file(str(path))).by_path.items()}


def model_pre(cls="clean"):
    return {"amp": "pr12", "cls": cls, "select": 1, "settings": dict(MODEL_SETTINGS),
            "distances": {"pr12": 0.1, "sw50r": 0.2, "ac20": 0.3},
            "output_gain": {"from": 5.0, "to": 7.3, "wanted": 2.3, "shortfall": 0.0}}


def route_rec(route="rebuild", cls="clean", **kw):
    body = {"schema": M.ROUTE_SCHEMA, "route": route, "cls": cls, "amp": "pr12", "select": 1,
            "settings": dict(ANSWER_SETTINGS if route == "rebuild" else MODEL_SETTINGS), "renders": 255,
            "fallback": None, "reason": None}
    body.update(kw)
    return body


def work_dir(tmp_path, cls="clean", version="stem", route=None, done=True):
    work = tmp_path / "w"
    work.mkdir()
    song = (tmp_path / "s.wav").resolve()
    window = {"song": str(song), "start_s": 30.0, "part_s": [30.0, 60.0], "part_from": "the user",
              "chosen_by": "selector: the medoid tone of the windows steady and present"}
    if version is not None:
        window["version"] = version
    (work / "window.json").write_text(json.dumps(window))
    if done:
        (work / "answers.json").write_text(json.dumps({"cls": cls}))
        (work / "renders.json").write_text("{}")
        (work / "preset.json").write_text(json.dumps(model_pre(cls)))
    if route is not None:
        (work / "route.json").write_text(json.dumps(route))
    return work, song


class Stages:
    """subprocess.run stand-in: records each command; `behave[stage]` -> (exit code, file to write or None)."""

    def __init__(self, work, behave=None):
        self.work, self.behave, self.calls = work, behave or {}, []

    def __call__(self, cmd, cwd=None, env=None, **kw):
        stage = "canary" if cmd[1].endswith("route_canary.py") else cmd[3]
        self.calls.append((stage, list(cmd), env))
        code, write = self.behave.get(stage, (0, None))
        if write is not None:
            name, body = write
            (self.work / name).write_text(json.dumps(body))
        return subprocess.CompletedProcess(cmd, code)


def patch_stages(monkeypatch, st):
    """The stub for every child: the canary through subprocess.run, the route's stages through run_child."""
    monkeypatch.setattr(M.subprocess, "run", st)
    monkeypatch.setattr(M, "run_child", lambda cmd, env=None: st(cmd, env=env).returncode)


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(M, "ADOPTED", EXAMPLE)                      # the model's data is present
    monkeypatch.setattr(M, "template_for", lambda amp, cls: EXAMPLE)
    monkeypatch.setattr(M, "interpreters", lambda: {"msst": EXAMPLE, "torch": EXAMPLE, "main": EXAMPLE})
    return tmp_path


def run(work, song, out, *extra, cls="clean"):
    M.run(M.build_parser().parse_args(["--song", str(song), "--cls", cls, "--work", str(work), "--out", str(out),
                                       "--part", "30", "60", "--part-from", "the user", *extra]))


CANARY = {"schema": RC.SCHEMA, "render_sha256": "c" * 64, "render_path": "X|1.0.0|s", "plugin": "X",
          "plugin_version": "1.0.0", "same_as_release": None}


# --- the pure parts ---------------------------------------------------------------------------------------------------

def test_the_route_table_is_the_stages_own():
    from learn import product_rebuild as PR

    assert M.ROUTES == PR.ROUTES and M.ROUTE_CHOICES == PR.ROUTE_CHOICES and M.HEARD_VERSION == PR.HEARD_VERSION
    assert M.ROUTE_SCHEMA == PR.SCHEMA and M.REBUILD_THREADS == PR.OMP_THREADS and M.LEVELLING == PR.LEVELLING
    assert M.ROUTES == {"clean": "rebuild", "crunch": "rebuild"}          # crunch-route plan U3: brd-dyn for crunch
    assert set(M.GATE_FROM) == set(M.ROUTES) and set(M.GATE_FROM.values()) <= {"model", "heard"}
    assert M.GATE_FROM == {"clean": "model", "crunch": "model"}           # crunch: ML's D3 by the score (PCG-acts)
    assert M.GATE_FROM == PR.GATE_FROM and M.GATE_KEYS == PR.GATE_KEYS    # the level step renders the gate as written
    assert M.level_note({"to": -24.0, "shortfall": -3.0}) == "; output gain clamped at -24.0 dB, 3.0 dB too loud"
    assert M.level_note({"to": 24.0, "shortfall": 3.0}) == "; output gain clamped at +24.0 dB, +3.0 dB short"
    for lv in (None, {"to": 8.5, "shortfall": 0.0}, {"to": 24.0, "shortfall": 21.34}, {"to": -24.0, "shortfall": -3.0}):
        assert M.level_note(lv) == PR.level_note(lv)
        assert M.route_line("rebuild", "clean", level=lv) == PR.route_line("rebuild", "clean", level=lv)


def test_the_route_is_decided_before_any_stage_and_fails_closed():
    w = {"version": "stem"}
    assert M.decide_route("clean", "auto", w, False) == ("rebuild", None)
    assert M.decide_route("crunch", "auto", w, False) == ("rebuild", None)
    assert M.decide_route("crunch", "rebuild", w, False) == ("rebuild", None)          # no longer refused
    assert M.decide_route("crunch", "auto", {"version": "stem_C"}, False) == ("model", "version")
    assert M.decide_route("crunch", "auto", w, True) == ("model", "delay_reader")
    assert M.decide_route("clean", "model", w, False) == ("model", "forced")
    assert M.decide_route("crunch", "model", w, False) == ("model", "forced")
    assert M.decide_route("clean", "auto", {"version": "stem_C"}, False) == ("model", "version")
    assert M.decide_route("clean", "auto", {}, False) == ("model", "version")          # unrecorded: not heard
    assert M.decide_route("clean", "auto", w, True) == ("model", "delay_reader")
    assert M.decide_route("clean", "rebuild", w, False) == ("rebuild", None)
    with pytest.raises(ValueError):
        M.decide_route("heavy", "auto", w, False)


def test_the_route_line_takes_one_of_three_forms():
    assert M.route_line("rebuild", "clean") == "Route: rebuild and search (clean)"
    assert M.route_line("model", "crunch", "class") == "Route: the model (crunch)"
    assert M.route_line("model", "crunch", "forced") == "Route: the model (fallback: asked for with --route model)"
    assert M.route_line("model", "clean", "forced") == "Route: the model (fallback: asked for with --route model)"
    assert M.route_line("model", "clean", "stopped") == "Route: the model (fallback: the search stopped)"
    assert M.route_line("model", "clean", "start_miss", "the start check missed") == \
        "Route: the model (fallback: the start check missed)"
    for code in M.REASONS:
        assert M.route_line("model", "clean", code).startswith("Route: the model (fallback: ")


def test_the_gate_is_brd_models_and_nothing_else_moves():
    got, changed = M.canonical_gate(ANSWER_SETTINGS, MODEL_SETTINGS)
    assert changed == ["parameters/gateActive", "parameters/gateThreshold"]
    assert {k: got[k] for k in M.GATE_KEYS} == {k: MODEL_SETTINGS[k] for k in M.GATE_KEYS}
    assert {k: v for k, v in got.items() if k not in M.GATE_KEYS} == \
        {k: v for k, v in ANSWER_SETTINGS.items() if k not in M.GATE_KEYS}
    assert M.canonical_gate(MODEL_SETTINGS, MODEL_SETTINGS) == (MODEL_SETTINGS, [])


def test_both_classes_take_brd_models_gate_and_the_table_can_keep_the_searchs(monkeypatch):
    """GATE_FROM: both "model" (crunch by ML's D3, 2026-12-07); a "heard" entry would keep the search's own gate."""
    for cls in ("clean", "crunch"):
        assert M.canonical_gate(ANSWER_SETTINGS, MODEL_SETTINGS, cls)[1] == list(M.GATE_KEYS)
    monkeypatch.setitem(M.GATE_FROM, "crunch", "heard")
    assert M.canonical_gate(ANSWER_SETTINGS, MODEL_SETTINGS, "crunch") == (ANSWER_SETTINGS, [])


def test_every_gate_key_of_the_pack_is_canonicalised():
    from packs.loader import load_pack

    gate = sorted(k for k in load_pack("morgan").parameters if "gate" in k.lower())
    assert gate == sorted(M.GATE_KEYS)


def test_a_route_record_must_fit_the_work_folder():
    pre = model_pre()
    assert M.route_refusal(route_rec(), pre) is None
    assert M.route_refusal(route_rec("model"), pre) is None
    assert M.route_refusal({"schema": "other"}, pre)
    assert M.route_refusal(route_rec(amp="ac20"), pre)
    assert M.route_refusal(route_rec(select=0), pre)
    assert M.route_refusal(route_rec(settings={"parameters/outputGain": "1"}), pre)
    assert M.route_refusal(route_rec(levelling="rule"), pre) is None
    assert "levelled 'lufs'" in M.route_refusal(route_rec(levelling="lufs"), pre)       # another route's folder
    crunch = model_pre("crunch")
    assert M.route_refusal(route_rec(cls="crunch", levelling="lufs"), crunch) is None
    assert M.route_refusal(route_rec(cls="crunch"), crunch)          # no levelling reads "rule": not crunch's
    assert M.route_refusal(route_rec("model", cls="crunch", levelling=None), crunch) is None


def test_the_script_never_imports_the_stage():
    """The stage runs as a subprocess (the U1 review's N2): importing it would put the board's modules in brd-model's
    frozen closure (tests/test_board_model.py)."""
    names = set()
    for n in ast.walk(ast.parse((REPO_ROOT / "scripts/model_preset.py").read_text())):
        if isinstance(n, ast.Import):
            names |= {a.name for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            names |= {n.module or ""} | {f"{n.module}.{a.name}" for a in n.names}
    assert not any("product_rebuild" in x or "board" in x for x in names)


# --- the runs, stubbed ------------------------------------------------------------------------------------------------

def test_clean_runs_the_rebuild_route_and_writes_its_preset_with_brd_models_gate(env, monkeypatch, capsys):
    work, song = work_dir(env)
    st = Stages(work, {"rebuild": (0, ("rebuild.json", {"fallback": None})), "search": (0, ("route.json", route_rec())),
                       "canary": (0, ("canary.json", CANARY))})
    patch_stages(monkeypatch, st)
    out = env / "o.xml"
    run(work, song, out)
    assert [c[0] for c in st.calls] == ["canary", "rebuild", "search"]
    v = values(out)
    assert v["pr12Amp/pr12Volume"] == "0.61"                                  # the search's answer
    assert v["parameters/gateActive"] == "true" and v["parameters/gateThreshold"] == "-62.5"   # brd-model's gate
    said = capsys.readouterr().out
    assert "Route: rebuild and search (clean)" in said and "Canary: cccccccccccc" in said
    log = json.loads((work / "run.json").read_text())
    assert log["route"] == "rebuild" and set(log["stages_s"]) >= {"separate", "rebuild", "search", "canary"}
    assert log["canary"]["render_sha256"] == "c" * 64 and log["gate_from_model"] == list(M.GATE_KEYS)


def test_the_rebuild_runs_on_two_cpu_threads_with_the_data_root(env, monkeypatch):
    work, song = work_dir(env)
    st = Stages(work, {"search": (0, ("route.json", route_rec()))})
    patch_stages(monkeypatch, st)
    run(work, song, env / "o.xml")
    (_, rb, rb_env), = [c for c in st.calls if c[0] == "rebuild"]
    (_, se, se_env), = [c for c in st.calls if c[0] == "search"]
    assert rb_env["OMP_NUM_THREADS"] == "2" and se_env is None
    assert rb[1:4] == ["-m", "learn.product_rebuild", "rebuild"] and rb[4] == str(work)
    assert rb[-2:] == ["--data-dir", str(M.DATA)] and "--route" not in se


@pytest.mark.parametrize("behave,said", [
    ({"search": (1, None)}, "fallback: the search stopped"),                       # a non-zero exit
    ({"rebuild": (1, None)}, "fallback: the rebuild stage stopped"),
    ({}, "fallback: the search stopped"),                                           # exit 0, no route.json
    ({"search": (0, ("route.json", route_rec("model", reason="carrier", fallback="the carrier failed its checks")))},
     "fallback: the rebuilt guitar could not be used: the reason was not recorded"),     # a declared fallback
    ({"search": (0, ("route.json", route_rec(amp="ac20")))},
     "fallback: the search's record is not readable, or is another route's; use a new --work to run the route)"),
])
def test_every_stop_gives_brd_models_preset_and_names_the_route(env, monkeypatch, capsys, behave, said):
    work, song = work_dir(env)
    patch_stages(monkeypatch, Stages(work, behave))
    out = env / "o.xml"
    run(work, song, out)
    v = values(out)
    assert v["pr12Amp/pr12Volume"] == "0.4" and v["parameters/gateThreshold"] == "-62.5"
    assert said in capsys.readouterr().out


def test_crunch_runs_the_rebuild_route_with_brd_models_gate(env, monkeypatch, capsys):
    work, song = work_dir(env, cls="crunch")
    st = Stages(work, {"rebuild": (0, ("rebuild.json", {"fallback": None})),
                       "search": (0, ("route.json", route_rec(cls="crunch", levelling="lufs", entry="brd-dyn")))})
    patch_stages(monkeypatch, st)
    out = env / "o.xml"
    run(work, song, out, cls="crunch")
    assert [c[0] for c in st.calls] == ["canary", "rebuild", "search"]
    v = values(out)
    assert v["pr12Amp/pr12Volume"] == "0.61"                                  # the search's answer
    assert v["parameters/gateActive"] == "true" and v["parameters/gateThreshold"] == "-62.5"   # brd-model's gate
    said = capsys.readouterr().out
    assert said.count("Route:") == 1 and "Route: rebuild and search (crunch)" in said
    assert "the noise gate is the model's" in said
    assert json.loads((work / "run.json").read_text())["gate_from_model"] == list(M.GATE_KEYS)


def test_a_crunch_fallback_gives_brd_models_preset_and_names_it(env, monkeypatch, capsys):
    work, song = work_dir(env, cls="crunch")
    rec = route_rec("model", cls="crunch", reason="carrier", fallback="the carrier failed its checks", levelling="lufs")
    patch_stages(monkeypatch, Stages(work, {"search": (0, ("route.json", rec))}))
    out = env / "o.xml"
    run(work, song, out, cls="crunch")
    assert values(out)["pr12Amp/pr12Volume"] == "0.4" and values(out)["parameters/gateThreshold"] == "-62.5"
    assert "Route: the model (fallback: the rebuilt guitar could not be used: the reason was not recorded)" in \
        capsys.readouterr().out                                                # no carrier.json here


def test_the_stages_near_silent_warning_is_said_and_logged(env, monkeypatch, capsys):
    work, song = work_dir(env, cls="crunch")
    words = "the separator found almost no guitar in this part (stem rms -61.0 dB, under -50 dB): try another part"
    rec = route_rec("model", cls="crunch", reason="rebuild", fallback="the rebuild is not finite", warning=words)
    patch_stages(monkeypatch, Stages(work, {"search": (0, ("route.json", rec))}))
    run(work, song, env / "o.xml", cls="crunch")
    assert f"Warning: {words}" in capsys.readouterr().out
    assert json.loads((work / "run.json").read_text())["warning"] == words


def test_crunch_forced_to_the_model_runs_no_route_stage(env, monkeypatch, capsys):
    work, song = work_dir(env, cls="crunch")
    st = Stages(work)
    patch_stages(monkeypatch, st)
    run(work, song, env / "o.xml", "--route", "model", cls="crunch")
    assert [c[0] for c in st.calls] == ["canary"]
    assert "Route: the model (fallback: asked for with --route model)" in capsys.readouterr().out


def test_route_model_forces_brd_models_preset(env, monkeypatch, capsys):
    work, song = work_dir(env, route=route_rec())
    st = Stages(work)
    patch_stages(monkeypatch, st)
    out = env / "o.xml"
    run(work, song, out, "--route", "model")
    assert [c[0] for c in st.calls] == ["canary"] and values(out)["pr12Amp/pr12Volume"] == "0.4"
    assert "Route: the model (fallback: asked for with --route model)" in capsys.readouterr().out


def test_route_rebuild_on_crunch_is_no_longer_refused(env, monkeypatch, capsys):
    work, song = work_dir(env, cls="crunch")
    st = Stages(work, {"search": (0, ("route.json", route_rec(cls="crunch", levelling="lufs")))})
    patch_stages(monkeypatch, st)
    run(work, song, env / "o.xml", "--route", "rebuild", cls="crunch")
    assert "--route" in [c for c in st.calls if c[0] == "search"][0][1]
    assert "Route: rebuild and search (crunch)" in capsys.readouterr().out


@pytest.mark.parametrize("extra", [["--version", "stem_C"], ["--delay-reader"]])
def test_route_rebuild_is_refused_off_the_heard_version_or_with_the_delay_reader(env, monkeypatch, extra):
    work, song = work_dir(env)
    monkeypatch.setattr(M, "run_stages", lambda a: pytest.fail("the stages ran"))
    with pytest.raises(SystemExit):
        run(work, song, env / "o.xml", "--route", "rebuild", *extra)


def test_a_delay_file_or_an_unrecorded_version_takes_the_model_route(env, monkeypatch, capsys):
    work, song = work_dir(env, version=None)
    st = Stages(work)
    patch_stages(monkeypatch, st)
    run(work, song, env / "o.xml")
    assert "rebuild" not in [c[0] for c in st.calls]
    assert "fallback: the rebuild route was tested by ear only with the default --version (stem)" in \
        capsys.readouterr().out
    work2 = env / "v"
    work2.mkdir()
    for f in ("window.json", "answers.json", "renders.json", "preset.json"):
        (work2 / f).write_text((work / f).read_text().replace('"start_s"', '"version": "stem", "start_s"'))
    (work2 / "delay.json").write_text("{}")
    assert M.choose_preset(M.build_parser().parse_args(["--work", str(work2), "--out", "x.xml"]), model_pre(),
                           {"version": "stem"}, False, {})["reason"] == "delay_reader"


def test_a_resumed_run_runs_no_finished_stage(env, monkeypatch, capsys):
    work, song = work_dir(env, route=route_rec())
    (work / "rebuild.json").write_text("{}")
    (work / "canary.json").write_text(json.dumps(CANARY))
    monkeypatch.setattr(M.subprocess, "run", lambda *a, **k: pytest.fail("a stage ran"))
    monkeypatch.setattr(M, "run_stage", lambda *a, **k: pytest.fail("a stage ran"))
    monkeypatch.setattr(M, "run_child", lambda *a, **k: pytest.fail("a stage ran"))
    out = env / "o.xml"
    run(work, song, out)
    assert values(out)["pr12Amp/pr12Volume"] == "0.61"
    log = json.loads((work / "run.json").read_text())
    assert log["stages_s"]["search"] == log["stages_s"]["rebuild"] == log["stages_s"]["canary"] == "done before"


def test_a_failed_canary_does_not_stop_the_run(env, monkeypatch, capsys):
    work, song = work_dir(env)
    patch_stages(monkeypatch, Stages(work, {"canary": (1, None), "search": (0, ("route.json", route_rec()))}))
    out = env / "o.xml"
    run(work, song, out)
    said = capsys.readouterr()
    assert out.exists() and "Canary: not rendered (exit 1)" in said.out and "canary render failed" in said.err


def test_write_only_writes_route_jsons_preset_or_says_the_search_has_not_run(env, monkeypatch, capsys):
    work, song = work_dir(env, route=route_rec())
    monkeypatch.setattr(M.subprocess, "run", lambda *a, **k: pytest.fail("a stage ran"))
    monkeypatch.setattr(M, "run_stage", lambda *a, **k: pytest.fail("a stage ran"))
    monkeypatch.setattr(M, "run_child", lambda *a, **k: pytest.fail("a stage ran"))
    out = env / "o.xml"
    M.run(M.build_parser().parse_args(["--work", str(work), "--out", str(out), "--write-only"]))
    assert values(out)["pr12Amp/pr12Volume"] == "0.61" and not (work / "run.json").exists()
    (work / "route.json").unlink()
    M.run(M.build_parser().parse_args(["--work", str(work), "--out", str(env / "p.xml"), "--write-only"]))
    assert values(env / "p.xml")["pr12Amp/pr12Volume"] == "0.4"
    assert "fallback: the search has not run (--write-only)" in capsys.readouterr().out


LEVEL = {"from": 7.3, "to": 13.1, "wanted": 5.8, "shortfall": 0.0, "renders": 4}
CLAMPED = {"from": 7.3, "to": 24.0, "wanted": 38.0, "shortfall": 21.3, "renders": 4}


@pytest.mark.parametrize("cls", ["clean", "crunch"])
def test_the_rebuild_routes_level_is_written_and_said(env, monkeypatch, capsys, cls):
    """B1 (0.7.139): route.json's levelled output gain is what the preset holds, and the Output gain line is its."""
    rec = route_rec(cls=cls, settings=dict(ANSWER_SETTINGS, **{"parameters/outputGain": "13.1"}), output_gain=LEVEL,
                    levelling=M.LEVELLING[cls])
    work, song = work_dir(env, cls=cls, route=rec)
    monkeypatch.setattr(M.subprocess, "run", lambda *a, **k: pytest.fail("a stage ran"))
    monkeypatch.setattr(M, "run_stage", lambda *a, **k: pytest.fail("a stage ran"))
    monkeypatch.setattr(M, "run_child", lambda *a, **k: pytest.fail("a stage ran"))
    out = env / "o.xml"
    M.run(M.build_parser().parse_args(["--work", str(work), "--out", str(out), "--write-only"]))
    v = values(out)
    assert v["parameters/outputGain"] == "13.1" and v["pr12Amp/pr12Volume"] == "0.61"
    said = capsys.readouterr().out
    assert f"Route: rebuild and search ({cls})\n" in said and "Output gain: +7.3 -> +13.1 dB\n" in said
    assert M.OLD_ROUTE_LEVEL not in said


def test_a_clamped_level_names_its_shortfall_on_the_route_line(env, monkeypatch, capsys):
    rec = route_rec(settings=dict(ANSWER_SETTINGS, **{"parameters/outputGain": "24.0"}), output_gain=CLAMPED)
    work, song = work_dir(env, route=rec)
    monkeypatch.setattr(M, "run_child", lambda *a, **k: pytest.fail("a stage ran"))
    M.run(M.build_parser().parse_args(["--work", str(work), "--out", str(env / "o.xml"), "--write-only"]))
    assert values(env / "o.xml")["parameters/outputGain"] == "24.0"
    said = capsys.readouterr().out
    assert "Route: rebuild and search (clean); output gain clamped at +24.0 dB, +21.3 dB short\n" in said
    assert "Output gain: +7.3 -> +24.0 dB (clamped, +21.3 dB short)" in said and M.OLD_ROUTE_LEVEL not in said


def test_a_resume_on_a_route_record_before_the_level_step_says_so(env, monkeypatch, capsys):
    """Review of #722, note 3: a route.json without output_gain gets one line saying the gain is brd-model's."""
    work, song = work_dir(env, route=route_rec())
    monkeypatch.setattr(M, "run_child", lambda *a, **k: pytest.fail("a stage ran"))
    M.run(M.build_parser().parse_args(["--work", str(work), "--out", str(env / "o.xml"), "--write-only"]))
    said = capsys.readouterr().out
    assert "Route: rebuild and search (clean)\n" in said and "Output gain: +5.0 -> +7.3 dB\n" in said
    assert said.count(M.OLD_ROUTE_LEVEL) == 1 and "predates 0.7.139" in M.OLD_ROUTE_LEVEL
    (work / "route.json").unlink()
    M.run(M.build_parser().parse_args(["--work", str(work), "--out", str(env / "p.xml"), "--write-only"]))
    assert M.OLD_ROUTE_LEVEL not in capsys.readouterr().out                    # the model route: no such line


def test_a_route_record_made_before_the_level_step_says_brd_models_gain_as_before(env, monkeypatch, capsys):
    """A 0.7.138-or-earlier route.json holds no output_gain: the preset and the lines are as that version wrote them."""
    work, song = work_dir(env, route=route_rec())
    monkeypatch.setattr(M, "run_child", lambda *a, **k: pytest.fail("a stage ran"))
    pre = model_pre()
    chosen = M.choose_preset(M.build_parser().parse_args(["--work", str(work), "--out", "x.xml", "--write-only"]), pre,
                             {"version": "stem"}, False, {})
    assert chosen["line"] == "Route: rebuild and search (clean)" and chosen["level"] is None
    assert chosen["result"]["output_gain"] == pre["output_gain"]
    assert chosen["result"]["settings"]["parameters/outputGain"] == "7.3"


def test_a_route_record_made_before_brd_tame_says_it_is_not_trimmed(env, monkeypatch, capsys):
    """brd-tame (0.7.140): a rebuild route.json without `tame` (0.7.139 or earlier) gets one Note line; a record with
    it, and the model route, get none."""
    monkeypatch.setattr(M, "run_child", lambda *a, **k: pytest.fail("a stage ran"))
    level = {"from": 7.3, "to": 13.1, "wanted": 5.8, "shortfall": 0.0, "renders": 4}
    for name, rec, notes in (("a", route_rec(output_gain=level), 1),
                             ("b", route_rec(output_gain=level, tame={"eps": 0.05, "kept": "trim"}), 0),
                             ("c", route_rec(route="model", reason="tame_level", fallback="x"), 0)):
        d = env / name
        d.mkdir()
        work, song = work_dir(d, route=rec)
        M.run(M.build_parser().parse_args(["--work", str(work), "--out", str(d / "o.xml"), "--write-only"]))
        said = capsys.readouterr().out
        assert said.count(M.OLD_ROUTE_TAME) == notes, name
    assert "predates 0.7.140" in M.OLD_ROUTE_TAME


# --- a refused rebuilt guitar: why, in a user's words, and the folder the older check refused ---------------------------

INTERNAL = ("brd-", "carrier", "pinned", "stem's", "not heard", "assets", "_")   # words a user is not shown
SAMPLES = 492000                                                     # learn/board.CARRIER_SAMPLES (held equal below)
OLD = {"finite": True, "samples": SAMPLES, "activity": {"A": 1.0, "B": 1.0}, "placement_ms": -4.0}    # no `reading`
NEW = {**OLD, "placement_ms": 5.25, "reading": "phase", "delay_samples": 200, "peak_height": 20.0}
CARRIER_RECORDS = {              # name: (carrier.json's check before its `why`, what the user reads, the older check's?)
    "not finite": ({**OLD, "finite": False, "activity": None, "placement_ms": None},
                   "its audio is broken (some of its samples are not numbers)", False),
    "length": ({**OLD, "samples": 480000, "placement_ms": None}, "it has the wrong length", False),
    "first half": ({**NEW, "activity": {"A": 28 / 45, "B": 1.0}},
                   "it sounds for too little of the first half of the window (62% of the time, at least 80% is needed)"
                   + M.ANOTHER_PART, False),
    "second half": ({**NEW, "activity": {"A": 1.0, "B": 35 / 44}},                                      # 79.5%: not "80%"
                    "it sounds for too little of the second half of the window (79% of the time, at least 80% is needed)"
                    + M.ANOTHER_PART, False),
    "both halves": ({**OLD, "activity": {"A": 0.5, "B": 0.25}},             # an older record, not refused for its place
                    "it sounds for too little of both halves of the window (50% and 25% of the time, at least 80% is "
                    "needed)" + M.ANOTHER_PART, False),
    "activity unread": ({**OLD, "activity": None}, "it sounds for too little of both halves of the window" + M.ANOTHER_PART,
                        False),
    "not measured": ({**OLD, "placement_ms": None}, "its place against the separated guitar was not measured", False),
    "no match": ({**NEW, "peak_height": 5.2, "placement_ms": None},
                 "it does not match the separated one at any delay (the best match stands 5.2 times over "
                 "the rest, a clear one at least 9)", False),
    "late": (NEW, "it sits 5.2 ms too late against the separated one (at most 1 ms)", False),
    "early": ({**NEW, "delay_samples": -200},
              "it sits 3.1 ms too early against the separated one (at most 1 ms)", False),
    "older, early": (OLD, "the older check of its place read it 4 ms too early against the separated guitar (at most 2 "
                          "ms)", True),
    "older, late": ({**OLD, "placement_ms": 12.0}, "the older check of its place read it 12 ms too late against the "
                                                   "separated guitar (at most 2 ms)", True),
}


def refused(check):
    """carrier.json as `learn/product_rebuild.do_carrier` writes a refusal."""
    return {"schema": "product-carrier-1", "levelling": "rule", "fallback": "carrier", "check": check,
            "carrier_sha256": None}


@pytest.mark.parametrize("name", CARRIER_RECORDS)
def test_every_refusal_of_the_rebuilt_guitar_reads_as_plain_words(name):
    """`why` is the learning code's own (`board.carrier_refusal`), so a reworded reason fails here."""
    from learn import board as B

    rec, words, old = CARRIER_RECORDS[name]
    assert B.CARRIER_SAMPLES == SAMPLES
    why = B.carrier_refusal(rec)
    assert why and M.carrier_words(refused({**rec, "why": why})) == (words, old)
    assert not any(x in words for x in ("{", "None", "nan", "finite", "+-", "active", "the rebuilt guitar", *INTERNAL))


def test_the_two_codes_the_checks_write_themselves_are_put_into_words():
    np = pytest.importorskip("numpy")
    from learn import board_build as BB
    from learn import board_dyn as D

    for x, why, words in ((np.zeros(SAMPLES), "silent", "it is silent" + M.ANOTHER_PART),
                          (np.full(SAMPLES, np.nan), "not finite", CARRIER_RECORDS["not finite"][1])):
        for car, rec in (BB.carrier_checks(x, x), D.carrier_check(x, x, "lufs")):
            assert car is None and rec["why"] == why and M.carrier_words(refused(rec)) == (words, False)


@pytest.mark.parametrize("cj", [None, [], "x", {}, {"check": None}, {"check": "x"}, refused({}), refused({"why": None}),
                                refused({"why": ""}), refused({"why": "  "}), refused({"why": 3})])
def test_a_missing_or_empty_reason_is_said_as_such(cj):
    assert M.carrier_words(cj) == ("the reason was not recorded", False)


def test_a_reason_not_known_here_passes_as_it_is_and_an_unreadable_old_place_is_said():
    assert M.carrier_words(refused({"why": "it is out of\n tune"})) == ("it is out of tune", False)
    for ms in ("None", "nan"):
        assert M.carrier_words(refused({"why": f"placed {ms} ms off, outside +-2 ms"})) == \
            ("the older check could not read its place against the separated guitar", True)
    for v in (float("nan"), float("inf"), -1, 1.5, 10 ** 400, "x", None):                          # no share of a time: not said
        odd = {**OLD, "activity": {"A": v, "B": 1.0}, "why": "half A under 0.8 active ({'A': nan, 'B': 1.0})"}
        assert M.carrier_words(refused(odd)) == \
            ("it sounds for too little of the first half of the window" + M.ANOTHER_PART, False)
    for why in ("the rebuilt guitar is out of tune", "the rebuilt guitar's file is gone"):        # not known: as it is
        assert M.carrier_words(refused({"why": why})) == (why, False)
    assert M.carrier_words(refused({**NEW, "why": "placed oddly"})) == ("placed oddly", False)     # a named reading: not old


def carrier_folder(tmp_path, cj, reason="carrier", cls="clean"):
    rec = route_rec("model", cls=cls, reason=reason, fallback="the carrier failed its checks", levelling=M.LEVELLING[cls])
    work, song = work_dir(tmp_path, cls=cls, route=rec)
    (work / "rebuild.json").write_text("{}")
    if cj is not None:
        (work / "carrier.json").write_text(cj if isinstance(cj, str) else json.dumps(cj))
    return work, song


@pytest.mark.parametrize("cls", ["clean", "crunch"])
@pytest.mark.parametrize("name", ["older, early", "late", "no match", "first half", "both halves", "missing", "broken"])
def test_a_song_run_again_in_its_folder_says_why_and_only_the_older_check_gets_the_note(env, monkeypatch, capsys, name,
                                                                                        cls):
    from learn import board as B

    if name in CARRIER_RECORDS:
        rec, words, old = CARRIER_RECORDS[name]
        cj = refused({**rec, "why": B.carrier_refusal(rec)})
    else:
        cj, words, old = {"missing": None, "broken": "{"}[name], "the reason was not recorded", False
    work, song = carrier_folder(env, cj, cls=cls)
    patch_stages(monkeypatch, Stages(work))
    monkeypatch.setattr(M, "run_child", lambda *a, **k: pytest.fail("a route stage ran"))
    run(work, song, env / "o.xml", cls=cls)
    line = f"Route: the model (fallback: the rebuilt guitar could not be used: {words})"
    said = capsys.readouterr().out
    assert f"\n{line}\n" in said and "failed its checks" not in said
    assert said.count("Note: this folder's rebuilt guitar was refused by the older check of its place (use a new --work "
                      "to try the route again)\n") == said.count("older check of its place (use") == int(old)
    assert values(env / "o.xml")["pr12Amp/pr12Volume"] == "0.4"                         # brd-model's preset, as before
    assert json.loads((work / "run.json").read_text())["line"] == line


def test_the_note_needs_the_rebuilt_guitars_own_refusal(env, monkeypatch, capsys):
    """An older place refusal in carrier.json says nothing where the route fell back for another reason, or was not
    asked for."""
    cj = refused({**OLD, "why": "placed -4.0 ms off, outside +-2 ms"})
    for name, reason, extra, words in (("a", "average", [], M.FALLBACK_WORDS["average"]),
                                       ("b", "carrier", ["--route", "model"], "asked for with --route model")):
        (env / name).mkdir()
        work, song = carrier_folder(env / name, cj, reason=reason)
        M.run(M.build_parser().parse_args(["--work", str(work), "--out", str(env / f"{name}.xml"), "--write-only",
                                           *extra]))
        said = capsys.readouterr().out
        assert f"Route: the model (fallback: {words})\n" in said and "older check" not in said


# --- route.json's other reasons, in a user's words --------------------------------------------------------------------

# learn/product_rebuild's own texts, as this script's wording was made from them: a reworded or new reason there fails
# here until the script's words are looked at again.
LEARNING_TEXTS = {
    "assets": "the rebuild's assets are missing or not the pinned ones",
    "rebuild": "the rebuild is not finite or not the stem's length",
    "average": "the carrier's average guitar is not the pinned one",
    "carrier": "the carrier failed its checks",
    "reference": "the stem's search half is blank",
    "start_forms": "both start forms change what sounds",
    "start_score": "the start's score is not finite",
    "start_miss": "the start check missed",
    "time_effects": "time effects are on in the answer",
    "tame_replay": "the search's record does not replay for the trim-back",
    "tame_reference": "the answer did not render back within the start tolerance (twice)",
    "tame_level": "the trimmed preset cannot reach brd-model's level with the output gain",
}
ACTS = {"assets": ("songfile_setup.py", "new --work"), "average": ("songfile_setup.py", "new --work"),
        "rebuild": ("another part",), "reference": ("another part",),
        "version": ("new --work without --version",), "delay_reader": ("new --work without --delay-reader",)}


def test_every_reason_the_stage_can_write_has_its_words():
    from learn import product_rebuild as PR

    assert PR.FALLBACKS == LEARNING_TEXTS
    assert set(M.FALLBACK_WORDS) == set(PR.FALLBACKS) - {"carrier"}             # carrier.json words that one
    assert set(PR.NOT_ROUTED) - set(M.REASONS) == {"class"}                     # which prints `Route: the model (<class>)`
    assert not set(M.FALLBACK_WORDS) & set(M.REASONS)


def test_the_steps_named_to_a_user_exist():
    """FILE_FIX's command is setup's own, and it re-hashes the two files those reasons are about."""
    import songfile_setup as S

    from learn import board_rebuild as RB

    pins = {f["path"]: f.get("sha256") for f in json.loads(
        (REPO_ROOT / "scripts/songfile_manifest.json").read_text())["files"]}
    assert pins[RB.AVERAGE_PATH] == RB.AVERAGE_SHA                # a file `verify` passes is the one the rebuild takes
    assert pins[RB.NET_PATH.format(f=2)] == RB.pinned_net(2) == RB.NETS[2]
    assert M.SETUP in M.FILE_FIX and "verify --no-canary" in M.FILE_FIX and "verify [--no-canary]" in S.__doc__
    skill = (REPO_ROOT / "skills/generate/SKILL.md").read_text()
    assert "nothing downloads without the user's yes" in skill
    assert "If it names `verify`, run that command" in skill                  # not `status`: it misses a same-size wrong file
    assert "on exit 0 run the script again with a new `--work`" in skill      # the same folder would keep its fallback
    assert ("If a listed file has `another sha256`, don't go to `plan`: `install` never overwrites a file. Say that the user "
            "has to move that file aside first, and move nothing yourself.") in skill
    src = (REPO_ROOT / "scripts/songfile_setup.py").read_text()
    assert ": another sha256 (" in src and "setup never overwrites one" in src                    # setup's own two texts


@pytest.mark.parametrize("code", [*sorted(set(LEARNING_TEXTS) - {"carrier"}), "forced", "version", "delay_reader"])
def test_a_reason_in_route_json_reads_as_plain_words(env, monkeypatch, capsys, code):
    """route.json as the stage writes it (`route_doc`), read back by a rerun of the song in its folder."""
    from learn import product_rebuild as PR

    doc = PR.route_doc("model", "clean", model_pre(), code)
    work, song = work_dir(env, route=doc)
    monkeypatch.setattr(M, "run_child", lambda *a, **k: pytest.fail("a stage ran"))
    M.run(M.build_parser().parse_args(["--work", str(work), "--out", str(env / "o.xml"), "--write-only"]))
    words = M.FALLBACK_WORDS.get(code) or M.REASONS[code]
    said = capsys.readouterr().out
    assert f"\nRoute: the model (fallback: {words})\n" in said and "Note:" not in said
    plain = words.replace(M.SETUP, "songfile_setup.py")                         # the command's own path is not wording
    assert not any(x in plain.replace("songfile_setup.py", "") for x in INTERNAL)
    assert all(x in plain for x in ACTS.get(code, ()))
    if code not in ACTS:                                       # nothing the user can do: no advice
        assert not any(x in words for x in ("another part", "new --work", "songfile_setup"))


@pytest.mark.parametrize("reason", [["carrier"], {"a": 1}, 3, None])
def test_a_reason_no_code_writes_still_gives_the_models_preset(env, monkeypatch, capsys, reason):
    work, _ = work_dir(env, route=route_rec("model", reason=reason, fallback="a later version's reason"))
    M.run(M.build_parser().parse_args(["--work", str(work), "--out", str(env / "o.xml"), "--write-only"]))
    assert values(env / "o.xml")["pr12Amp/pr12Volume"] == "0.4"
    assert "Route: the model" in capsys.readouterr().out


def test_no_printed_line_names_a_board_entry(env, monkeypatch, capsys):
    """The two old-folder notes, the `Search:` line and the two warnings: "the model's", as in the reasons."""
    said = {}
    for name, route, behave in (("old", route_rec(), {}), ("stopped", None, {"search": (1, None)}),
                                ("no rebuild", None, {"rebuild": (1, None)}), ("other", route_rec(amp="ac20"), {})):
        (env / name).mkdir()
        work, song = work_dir(env / name, route=route)
        patch_stages(monkeypatch, Stages(work, behave))
        run(work, song, env / f"{name}.xml")
        got = capsys.readouterr()
        said[name] = got.out + got.err
        assert "brd-" not in "\n".join(x for x in said[name].splitlines() if not x.startswith("[")), name   # but the commands
    assert M.OLD_ROUTE_LEVEL in said["old"] and M.OLD_ROUTE_TAME in said["old"]
    assert "setting(s) moved from the model's preset; the noise gate is the model's (" in said["old"]
    assert "the search stage stopped (exit 1); the preset is the model's. Run the same command" in said["stopped"]
    assert "the rebuild stage stopped (exit 1); the preset is the model's." in said["no rebuild"]
    assert "the model's preset is clean pr12; the preset is the model's." in said["other"]


def test_a_reason_not_known_here_is_shown_as_route_json_has_it(env, capsys):
    for i, (rec, words) in enumerate(((route_rec("model", reason="novel", fallback="a new cause, in its words"),
                                       "a new cause, in its words"), (route_rec("model", reason="novel"), "novel"))):
        (env / str(i)).mkdir()
        work, song = work_dir(env / str(i), route=rec)
        M.run(M.build_parser().parse_args(["--work", str(work), "--out", str(env / f"{i}.xml"), "--write-only"]))
        assert f"\nRoute: the model (fallback: {words})\n" in capsys.readouterr().out


def test_a_work_folder_of_another_class_is_refused(env, monkeypatch):
    work, song = work_dir(env, cls="crunch")
    (work / "answers.json").write_text(json.dumps({"cls": "clean"}))     # past run_stages' own check
    patch_stages(monkeypatch, Stages(work))
    with pytest.raises(SystemExit):
        run(work, song, env / "o.xml")


def test_a_stages_own_route_line_is_dropped_and_the_rest_streams(capfd):
    """The run prints one `Route:` line: the stage's own is dropped from its streamed stdout; its exit code is kept."""
    code = M.run_child([sys.executable, "-c", "import sys; print('step 1'); print('Route: rebuild and search (clean)');"
                        "print('step 2'); sys.exit(3)"])
    out = capfd.readouterr().out
    assert code == 3 and "step 1" in out and "step 2" in out and "Route:" not in out


def test_the_whole_run_prints_one_route_line(env, monkeypatch, capsys):
    """Through the real run_child: each route stage is a child that prints its own `Route:` line (as
    learn.product_rebuild does); the run's output holds one, the script's."""
    work, song = work_dir(env)
    real_popen = subprocess.Popen

    def popen(cmd, **kw):
        if cmd[3] == "search":
            (work / "route.json").write_text(json.dumps(route_rec()))
        return real_popen([sys.executable, "-c", f"print('{cmd[3]} working'); print('Route: rebuild and search (clean)')"],
                          **kw)

    monkeypatch.setattr(M.subprocess, "run", Stages(work))            # the canary
    monkeypatch.setattr(M.subprocess, "Popen", popen)
    run(work, song, env / "o.xml")
    out = capsys.readouterr().out
    assert out.count("Route:") == 1 and "search working" in out and "rebuild working" in out


# --- the canary's fixed inputs (no render) ----------------------------------------------------------------------------

def test_the_canarys_inputs_are_shipped_and_its_switches_are_the_packs():
    from packs.loader import load_pack

    params = load_pack("morgan").parameters
    assert all(f"{m}/{k}" in params for m, k in RC.TIME_EFFECTS_OFF) and set(RC.TIME_EFFECTS_OFF.values()) == {"false"}
    assert RC.PRESET.exists() and RC.DI.exists()
    assert RC.file_sha(RC.DI) == json.loads(RC.RIFFS.read_text())["riffs"]["chords"]["sha256"]


def test_the_canary_compares_with_the_release_pin_per_render_path(monkeypatch):
    key = RC.path_key({"bundle": "Morgan Amps Suite X.component", "version": "1.0.0", "server_sha256": "s"})
    assert key == "Morgan Amps Suite X.component|1.0.0|s"
    monkeypatch.setattr(RC, "RELEASE_PINS", {key: "a" * 64})
    assert RC.same_as_release(key, "a" * 64) is True and RC.same_as_release(key, "b" * 64) is False
    assert RC.same_as_release("other|path|x", "a" * 64) is None
    assert "drifted" in M.canary_line({**CANARY, "same_as_release": False})


# --- the interpreters (any-Mac plan U4): product-venv when setup marked it ready, else 0.7.133's choice ----------------

def interpreters_0_7_133(TOOLS, main_python):
    """0.7.133's `interpreters()` (861f819c), verbatim but for its two module names passed in."""
    import os

    return {"msst": pathlib.Path(os.environ.get("NDSP_MSST_PY", TOOLS / "msst-venv/bin/python")),
            "torch": pathlib.Path(os.environ.get("NDSP_TORCH_PY", TOOLS / "demucs-venv/bin/python")),
            "main": pathlib.Path(os.environ["NDSP_MAIN_PY"]) if "NDSP_MAIN_PY" in os.environ else main_python()}


VARS = ("NDSP_MSST_PY", "NDSP_TORCH_PY", "NDSP_MAIN_PY")


@pytest.fixture
def tools(tmp_path, monkeypatch):
    """A data root's tools folder of our own; the main venv found by a stub that counts its calls."""
    t = tmp_path / "tools"
    t.mkdir()
    monkeypatch.setattr(M, "TOOLS", t)
    monkeypatch.setattr(M, "PRODUCT_VENV", t / "product-venv")
    monkeypatch.setattr(M, "PRODUCT_READY", t / "product-venv" / "songfile-ready.json")
    calls = []
    monkeypatch.setattr(M, "main_python", lambda: calls.append(1) or pathlib.Path("/repo/.venv/bin/python"))
    for v in VARS:
        monkeypatch.delenv(v, raising=False)
    return t, calls


def every_override():
    for mask in range(8):
        yield {v: f"/set/{v.lower()}" for i, v in enumerate(VARS) if mask >> i & 1}


@pytest.mark.parametrize("venv", ["none", "unmarked"])
def test_with_no_ready_product_venv_the_choice_is_0_7_133s(tools, monkeypatch, venv):
    t, calls = tools
    if venv == "unmarked":                      # a half-made environment (setup stopped before its last step)
        (t / "product-venv" / "bin").mkdir(parents=True)
        (t / "product-venv" / "bin" / "python").write_text("")
    for env in every_override():
        for v in VARS:
            monkeypatch.delenv(v, raising=False)
        for k, val in env.items():
            monkeypatch.setenv(k, val)
        calls.clear()
        got = M.interpreters()
        n = len(calls)
        calls.clear()
        assert got == interpreters_0_7_133(t, M.main_python) and n == len(calls), env    # main_python as lazily


def test_the_reference_is_0_7_133s_own_text():
    """The reference above against 861f819c's file, where history is at hand (the PR's version guard needs it too)."""
    done = subprocess.run(["git", "-C", str(REPO_ROOT), "show", "861f819c:scripts/model_preset.py"],
                          capture_output=True, text=True)
    if done.returncode != 0:
        pytest.skip("no history for 861f819c")
    old = done.stdout
    body = old[old.index("def interpreters() -> dict:"):old.index("def stage_args(")]
    lines = [ln.strip() for ln in body.splitlines()[1:] if ln.strip()]
    ref = __import__("inspect").getsource(interpreters_0_7_133)
    assert lines == [ln.strip() for ln in ref.splitlines() if ln.strip()][-3:]


def test_a_ready_product_venv_serves_every_role_and_the_variables_still_override(tools, monkeypatch):
    t, calls = tools
    py = t / "product-venv" / "bin" / "python"
    py.parent.mkdir(parents=True)
    py.write_text("")
    (t / "product-venv" / "songfile-ready.json").write_text(json.dumps({"lock_sha256": M.file_sha(M.PRODUCT_LOCK)}))
    assert M.interpreters() == {"msst": py, "torch": py, "main": py} and calls == []   # no repository .venv needed
    monkeypatch.setenv("NDSP_TORCH_PY", "/set/torch")
    assert M.interpreters() == {"msst": py, "torch": pathlib.Path("/set/torch"), "main": py}
    for v in VARS:
        monkeypatch.setenv(v, f"/set/{v}")
    assert M.interpreters() == {r: pathlib.Path(f"/set/{v}") for r, v in zip(("msst", "torch", "main"), VARS)}


@pytest.mark.parametrize("marker", ['{"lock_sha256": "%s"}' % ("0" * 64), "{}", "[]", "not json", ""])
def test_an_environment_made_from_another_lock_is_refused_and_names_setup(tools, monkeypatch, capsys, marker):
    """RO-3: after an update that changes the lock the stages would run in the old environment. A marker with no lock (no
    release has written one) reads as another lock, as `songfile_setup.env_problem` reads it."""
    import songfile_setup as S

    t, calls = tools
    py = t / "product-venv" / "bin" / "python"
    py.parent.mkdir(parents=True)
    py.write_text("")
    py.chmod(0o755)
    (t / "product-venv" / "songfile-ready.json").write_text(marker)
    assert "made from another lock" in S.env_problem(S.load_manifest(), t.parent)      # `status` then sends the user to `plan`
    with pytest.raises(SystemExit):
        M.interpreters()
    said = capsys.readouterr().err
    assert M.SETUP in said and "answer by research" in said and "verify" not in said and calls == []
    for v in VARS:
        monkeypatch.setenv(v, f"/set/{v}")
    assert M.interpreters() == {r: pathlib.Path(f"/set/{v}") for r, v in zip(("msst", "torch", "main"), VARS)}   # not used


def test_the_ready_marker_is_the_one_setup_writes():
    import songfile_setup as S

    m = S.load_manifest()
    assert M.PRODUCT_VENV == M.DATA / m["environment"]["path"]
    assert M.PRODUCT_READY == M.PRODUCT_VENV / m["environment"]["ready"]
    assert M.PRODUCT_LOCK == S.lock_path(m) and M.file_sha(M.PRODUCT_LOCK) == S.file_sha(S.lock_path(m))
    assert M.DATA == S.DATA


def test_the_missing_data_message_names_setup(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(M, "ADOPTED", tmp_path / "absent.json")
    monkeypatch.setattr(M, "run_stages", lambda a: pytest.fail("the stages ran"))
    with pytest.raises(SystemExit):
        M.run(M.build_parser().parse_args(["--song", "s.wav", "--cls", "clean", "--work", str(tmp_path / "w"),
                                           "--out", str(tmp_path / "o.xml")]))
    err = capsys.readouterr().err
    assert "songfile_setup.py" in err and "status" in err and "answer by research" in err
    assert err.startswith("error: Audio matching needs")   # the user-facing name (0.7.142)


def test_a_missing_interpreter_names_setup(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(M, "interpreters", lambda: {"msst": tmp_path / "none", "torch": EXAMPLE, "main": EXAMPLE})
    a = M.build_parser().parse_args(["--song", "s.wav", "--cls", "clean", "--work", str(tmp_path), "--out", "o.xml"])
    with pytest.raises(SystemExit):
        M.run_stages(a)
    assert "songfile_setup.py" in capsys.readouterr().err
