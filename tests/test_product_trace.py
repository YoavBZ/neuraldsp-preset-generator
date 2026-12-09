"""The any-Mac plan's U0 trace (`learn/product_trace.py`): the hook logs what a process opens, lists and starts, in
every child; the classes; the plan's data rows; the stage-hash comparison; the starved run's table (every state one
cell) and B2's leak cell; the declaration in the ledger and public-safe. Standard library only, apart from the
soundfile part of the hook test (skipped where soundfile is absent: CI)."""

import ast
import itertools
import json
import os
import pathlib
import subprocess
import sys

import pytest

from learn import product_trace as T

REPO = pathlib.Path(__file__).resolve().parents[1]


# --- the hook ------------------------------------------------------------------------------------------------------------

def _traced(tmp_path, code, env_extra=None):
    hook = T.write_hook(tmp_path / "trace")
    env = {**os.environ, "PYTHONPATH": str(hook), T.TRACE_ENV: str(tmp_path / "trace" / T.LOG_DIR), **(env_extra or {})}
    subprocess.run([sys.executable, "-c", code], env=env, check=True, cwd=tmp_path)
    return T.read_logs(tmp_path / "trace" / T.LOG_DIR)


def test_the_hook_logs_opens_lists_globs_children_and_forks(tmp_path):
    f = tmp_path / "data" / "a.json"
    f.parent.mkdir()
    f.write_text("{}")
    code = (f"import os, glob, json, pathlib, subprocess, sys\n"
            f"json.load(open({str(f)!r}))\n"
            f"open({str(tmp_path / 'w.txt')!r}, 'w').write('x')\n"
            f"os.listdir({str(f.parent)!r}); glob.glob({str(f.parent / '*.json')!r})\n"
            f"list(pathlib.Path({str(f.parent)!r}).iterdir())\n"
            f"subprocess.run([sys.executable, '-c', {f'open({str(f)!r}).read()'!r}], check=True)\n"
            f"pid = os.fork()\n"
            f"if pid == 0:\n    open({str(f)!r}).read(); os._exit(0)\n"
            f"os.waitpid(pid, 0)\n")
    procs, recs = _traced(tmp_path, code)
    assert len(procs) == 3                                   # the parent, the child process, the fork
    io = {(r["e"], r["p"], r["m"]) for r in recs if r["k"] == "io"}
    assert ("open", str(f), "r") in io and ("open", str(tmp_path / "w.txt"), "w") in io
    assert ("os.listdir", str(f.parent), "r") in io and ("glob.glob", str(f.parent / "*.json"), "r") in io
    assert any(e in ("os.scandir", "os.listdir") and p == str(f.parent) for e, p, _ in io)
    assert sum(1 for r in recs if r["k"] == "io" and r["p"] == str(f) and r["e"] == "open") == 3   # once a process
    assert any(r["k"] == "spawn" and r["e"] == "subprocess.Popen" for r in recs)
    assert all(h["prefix"] == sys.prefix for h in procs.values())


def test_the_hook_skips_names_relative_to_an_open_folder(tmp_path):
    """A tree removal unlinks by name relative to an open folder (dir_fd): such a name is not resolved against the
    working folder (U0's first logs placed a renderer's temp files in the plugin tree that way)."""
    d = tmp_path / "tmpdir"
    d.mkdir()
    (d / "server.log").write_text("x")
    _, recs = _traced(tmp_path, f"import shutil\nshutil.rmtree({str(d)!r})\n")
    paths = {r["p"] for r in recs if r["k"] == "io"}
    assert str(tmp_path / "server.log") not in paths and not d.exists()


def test_the_hook_does_nothing_without_its_variable(tmp_path):
    hook = T.write_hook(tmp_path / "trace")
    env = {k: v for k, v in os.environ.items() if k != T.TRACE_ENV}
    subprocess.run([sys.executable, "-c", "open(__import__('os').devnull).read()"], check=True,
                   env={**env, "PYTHONPATH": str(hook)})
    assert not list((tmp_path / "trace" / T.LOG_DIR).iterdir())


def test_the_hook_logs_soundfile_opens(tmp_path):
    r = subprocess.run([sys.executable, "-c", "import soundfile, numpy"], capture_output=True)
    if r.returncode:
        pytest.skip("soundfile or numpy absent (CI)")
    w = tmp_path / "x.wav"
    code = (f"import numpy as np, soundfile as sf\n"
            f"sf.write({str(w)!r}, np.zeros(64, np.float32), 48000)\nsf.read({str(w)!r}); sf.info({str(w)!r})\n")
    _, recs = _traced(tmp_path, code)
    io = {(r["e"], r["p"], r["m"]) for r in recs if r["k"] == "io"}
    assert ("soundfile", str(w), "w") in io and ("soundfile", str(w), "r") in io


def test_a_torn_last_line_is_skipped(tmp_path):
    d = tmp_path / "logs"
    d.mkdir()
    (d / "trace-7.jsonl").write_text(json.dumps({"k": "proc", "pid": 7, "prefix": "/e"}) + "\n"
                                     + json.dumps({"k": "io", "e": "open", "p": "/a", "m": "r"}) + "\n{\"k\": \"io\", ")
    procs, recs = T.read_logs(d)
    assert list(procs) == [7] and recs == [{"k": "io", "e": "open", "p": "/a", "m": "r", "pid": 7}]


# --- the classes ---------------------------------------------------------------------------------------------------------

def _places(**kw):
    base = dict(plugin="/h/plug", data="/h/data", home="/h", tracked=["learn/a.py", "samples/riffs/x.flac"],
                work=["/h/data/anymac/work"], inputs=["/h/data/songs/s/song.wav"], trace=["/h/data/anymac/trace"],
                env=["/h/data/tools/msst-venv", "/h/.pyenv/versions/3.14.6"], temp=["/private/var/folders/xy"])
    return T.Places(**{**base, **kw})


@pytest.mark.parametrize("path, cls", [
    ("/h/data/anymac/trace/logs/trace-1.jsonl", "trace"),
    ("/h/data/anymac/work/window.json", "work"),
    ("/h/data/songs/s/song.wav", "input"),
    ("/h/data/tools/msst-venv/lib/python3.14/site-packages/torch/__init__.py", "environment"),
    ("/h/.pyenv/versions/3.14.6/lib/python3.14/json/__init__.py", "environment"),
    ("/h/plug/learn/__pycache__/a.cpython-314.pyc", "plugin_tracked"),
    ("/h/plug/learn/__pycache__/b.cpython-314.opt-1.pyc", "plugin_untracked"),
    ("/h/data/references/datasets-set3/_tools/__pycache__/classify.cpython-314.pyc", "data_root"),
    ("/h/data/tools/msst-venv/lib/python3.14/site-packages/x/__pycache__/y.cpython-314.pyc", "cache"),
    ("/h/elsewhere/__pycache__/z.cpython-314.pyc", "unclassed"),
    ("/opt/homebrew/lib/libsndfile.dylib", "not_portable"),
    ("/usr/local/lib/x.dylib", "not_portable"),
    ("/Applications/X.app/Contents/Info.plist", "not_portable"),
    ("/h/Library/Caches/neuraldsp-preset-generator/swift/abc", "cache"),
    ("/h/plug/learn/a.py", "plugin_tracked"),
    ("/h/plug/learn", "plugin_tracked"),
    ("/h/plug/samples/riffs", "plugin_tracked"),
    ("/h/plug", "plugin_tracked"),
    ("/h/plug/learn/b.py", "plugin_untracked"),
    ("/h/plug/observed.json", "plugin_untracked"),
    ("/h/data/learn/pretrain-set/recipe-x.json", "data_root"),
    ("/private/var/folders/xy/T/au-bounded-1/server", "temp"),
    ("/tmp/x", "temp"),
    ("/Library/Audio/Presets/Neural DSP/Morgan Amps Suite X/a.xml", "system"),
    ("/usr/bin/swiftc", "system"),
    ("/dev/null", "system"),
    ("/proc/self/maps", "system"),
    ("/", "system"),
    ("/h/Documents/x", "unclassed"),
    ("/h/plugx/learn/a.py", "unclassed"),
])
def test_each_path_gets_one_class(path, cls):
    assert T.classify(path, _places()) == cls


def test_the_classes_are_declared_in_order():
    assert T.CLASSES[-1] == "unclassed" and set(T.CLASS_TEXT) == set(T.CLASSES)


@pytest.mark.parametrize("rel, row", [
    ("learn/trusted-data/pipeline-fix/adopted-model.json", "answers, pick: our asset"),
    ("learn/trusted-data/pipeline-fix/goat/search-c2/x.json", "the hold"),
    ("learn/trusted-data/pipeline-fix/goat/search/x.json", "search: mic lists"),
    ("learn/trusted-data/pipeline-fix/goat/heavy-key.json", "search: mic lists"),
    ("learn/trusted-data/pipeline-fix/captures2/sections/a.di.wav", "render: the stock DIs"),
    ("tools/xlance/weights/gtr_mss.pth", "separate: X-LANCE weights"),
    ("tools/xlance/code/inference.py", "separate: X-LANCE manifest and code"),
    ("learn/render-slots/slot-0.lock", "all renders"),
    ("learn/render-slots", "all renders"),
    ("references/datasets-set3/_tools/classify.py", "search: mic lists"),
    ("references/datasets-set3/_tools", "search: mic lists"),
    ("learn/trusted-data/pipeline-fix/goat/answers/x.json", None),
    ("learn/trusted-data/pipeline-fix/runs/C3r-all-k0-20261042.json", "answers, pick"),
])
def test_data_rows(rel, row):
    got = T.data_row(rel)
    assert (got is None) if row is None else got.startswith(row)


def test_no_data_row_holds_a_home_path():
    assert not any(p.startswith("/") or "Users" in p for p, _ in T.DATA_ROWS)


def test_the_report_classes_and_counts(tmp_path):
    logs = tmp_path / "logs"
    logs.mkdir()
    head = {"k": "proc", "pid": 1, "exe": "/h/data/tools/msst-venv/bin/python", "prefix": "/h/data/tools/msst-venv",
            "base_prefix": "/h/.pyenv/versions/3.14.6", "argv": ["python", "-m", "learn.product_path"]}
    rows = [{"k": "io", "e": "open", "p": "/h/data/learn/trusted-data/pipeline-fix/adopted-model.json", "m": "r"},
            {"k": "io", "e": "open", "p": "/h/data/learn/other/x.json", "m": "r"},
            {"k": "io", "e": "open", "p": "/h/plug/learn/a.py", "m": "r"},
            {"k": "io", "e": "open", "p": "/h/plug/learn/b.py", "m": "r"},
            {"k": "io", "e": "open", "p": "/h/Documents/x", "m": "r"},
            {"k": "io", "e": "open", "p": "/h/data/anymac/work/answers.json", "m": "w"},
            {"k": "io", "e": "open", "p": "/h/data/references/datasets-set3/_tools/__pycache__/classify.cpython-314.pyc",
             "m": "r"},
            {"k": "io", "e": "open", "p": "/private/var/folders/xy/T/made-by-c.log", "m": "r"},
            {"k": "spawn", "e": "subprocess.Popen", "exe": "/usr/bin/swiftc", "argv": ["swiftc", "-O"]},
            {"k": "spawn", "e": "subprocess.Popen", "exe": "/h/data/tools/msst-venv/bin/python",
             "argv": ["/h/data/tools/msst-venv/bin/python", "-m", "learn.product_path"]},
            {"k": "spawn", "e": "subprocess.Popen", "exe": "/h/plug/.venv/bin/python",
             "argv": ["/h/plug/.venv/bin/python", "-m", "learn.product_rebuild", "search"]}]
    (logs / "trace-1.jsonl").write_text("\n".join(json.dumps(r) for r in [head] + rows) + "\n")
    doc = T.report(logs, _places(), venvs={"msst": "/h/data/tools/msst-venv"}, sizes=False)
    assert doc["table"]["data_root"]["paths"] == 3 and doc["table"]["work"]["written_only"] == 1
    pyc = next(r for r in doc["paths"] if r["path"].endswith(".pyc"))
    assert pyc["rel"] == "references/datasets-set3/_tools/classify.py" and pyc["plan_row"].startswith("search: mic")
    assert [s["argv"] for s in doc["python_spawns_unseen"]] == ["/h/plug/.venv/bin/python -m learn.product_rebuild search"]
    assert [r["path"] for r in doc["temp_read_not_written"]] == ["/private/var/folders/xy/T/made-by-c.log"]
    assert [r["path"] for r in doc["unclassed"]] == ["/h/Documents/x"]
    assert [r["path"] for r in doc["plugin_untracked"]] == ["/h/plug/learn/b.py"]
    assert [r["path"] for r in doc["plugin_untracked_read"]] == ["/h/plug/learn/b.py"]
    assert [r["rel"] for r in doc["data_unlisted"]] == ["learn/other/x.json"]
    assert doc["procs"][0]["role"] == "msst" and "/usr/bin/swiftc" in {s["exe"] for s in doc["spawns"]}
    assert sum(t["paths"] for t in doc["table"].values()) == 8


# --- the stage hashes ------------------------------------------------------------------------------------------------------

def test_compare_names_each_stage_against_both_seals():
    got = {"stem": "a", "start": "b", "di": "c", "carrier": "d", "answer": "e"}
    sealed = {"stem": "a", "start": "b", "di": "c", "carrier": "d", "answer": "x"}
    row = {"stem_sha256": "a", "start_sha256": "b", "di_sha256": "c", "carrier_sha256": "d", "answer_sha256": "y"}
    c = T.compare(got, sealed, row)
    assert set(c) == set(T.STAGES)
    assert c["stem"]["equal_sealed_product"] and c["stem"]["equal_board_plan"]
    assert c["answer"]["equal_sealed_product"] is False and c["answer"]["equal_board_plan"] is False
    c = T.compare({**got, "answer": None}, sealed)
    assert c["answer"]["equal_sealed_product"] is None and c["stem"]["equal_board_plan"] is None


def test_stage_hashes_read_the_records(tmp_path):
    (tmp_path / "rebuild.json").write_text(json.dumps({"di_sha256": "d"}))
    (tmp_path / "carrier.json").write_text(json.dumps({"carrier_sha256": "c"}))
    (tmp_path / "route.json").write_text(json.dumps({"route": "rebuild", "answer_sha256": "a"}))
    assert T.stage_hashes(tmp_path) == {"stem": None, "start": None, "di": "d", "carrier": "c", "answer": "a"}
    (tmp_path / "route.json").write_text(json.dumps({"route": "model", "answer_sha256": None}))
    assert T.stage_hashes(tmp_path)["answer"] is None


# --- the starved run's table (U5, declared now) ----------------------------------------------------------------------------

SONG_STATES = [{"final": True, **s} for s in (
    {"hashes_equal": True, "xml_equal": True},
    {"hashes_equal": True, "xml_equal": False, "ln_B": 0.0, "same_amp": True},
    {"hashes_equal": False, "xml_equal": False, "ln_B": 0.05, "same_amp": True},
    {"hashes_equal": False, "ln_B": -0.10, "same_amp": True},
    {"hashes_equal": False, "ln_B": 0.11, "same_amp": True},
    {"hashes_equal": False, "ln_B": 0.01, "same_amp": False},
    {"hashes_equal": False, "ln_B": 0.01, "same_amp": True, "fallback_where_searched": True},
    {"hashes_equal": False, "ln_B": None, "same_amp": True},
    {"hashes_equal": False, "ln_B": float("nan"), "same_amp": True},
)]
NO_FINAL = [{"final": False, "hashes_equal": True, "xml_equal": True}, {"hashes_equal": True, "xml_equal": True}]
MISSING = object()


def test_every_state_hits_one_cell():
    tags = list(T.PARITY_SONGS.values())
    seen = set()
    rows = SONG_STATES + NO_FINAL + [None, MISSING]
    for leak, stopped, a, b in itertools.product((False, True), (False, True), rows, rows):
        songs = {t: s for t, s in zip(tags, (a, b)) if s is not MISSING}
        code = T.pcf_code({"leak": leak, "stopped": stopped, "songs": songs})
        assert code in T.PCF_CODES
        seen.add(code)
        if leak:
            assert code == "PCF-leak"
        elif stopped or any(s is MISSING or s is None or s.get("final") is not True for s in (a, b)):
            assert code == "PCF-stopped"
        elif all(T.song_exact(s) for s in (a, b)):
            assert code == "PCF-exact"
        elif all(T.song_within(s) for s in (a, b)):
            assert code == "PCF-within"
        else:
            assert code == "PCF-differs"
    assert seen == set(T.PCF_CODES)


def test_within_is_per_song_at_0_10():
    assert T.song_within({"ln_B": 0.10, "same_amp": True}) and not T.song_within({"ln_B": 0.1001, "same_amp": True})
    assert not T.song_within({"ln_B": 0.0, "same_amp": True, "fallback_where_searched": True})
    assert T.SONG_LN == 0.10


def test_the_leak_cell():
    procs = [{"prefix": "/h/scratch/ndsp-presets/tools/product-venv"}, {"prefix": "/h/data/tools/msst-venv"}]
    out = T.leak(["/h/scratch/ndsp-presets/x", "/h/data/learn/a.json", "/h/.pyenv/versions/3.14.6/lib/x.py",
                  "/h/export/learn/a.py", "/usr/lib/x"], procs, "/h",
                 allowed=["/h/scratch", "/h/export", "/h/.pyenv/versions/3.14.6"],
                 real_venvs=["/h/data/tools/msst-venv", "/h/data/tools/demucs-venv", "/h/plug/.venv"])
    assert out == {"reads": ["/h/data/learn/a.json"], "interpreters": ["/h/data/tools/msst-venv"], "leak": True}
    assert not T.leak(["/h/scratch/a"], procs[:1], "/h", ["/h/scratch"], ["/h/data/tools/msst-venv"])["leak"]


def test_the_leak_cell_resolves_symlinks(tmp_path):
    """Fix 3a: a symlink in the scratch HOME into the real data root is a leak (the hook logs normpath)."""
    real = tmp_path / "home"
    (real / "data").mkdir(parents=True)
    (real / "data" / "a.json").write_text("{}")
    scratch = real / "scratch"
    scratch.mkdir()
    (scratch / "a.json").symlink_to(real / "data" / "a.json")
    out = T.leak([str(scratch / "a.json")], [], str(real), allowed=[str(scratch)], real_venvs=[])
    assert out["leak"] and out["reads"] == [str(scratch / "a.json")]


def test_the_leak_cell_sees_every_childs_interpreter(tmp_path):
    """Fix 3b: a child started on a real venv with a stripped environment leaves no header; its executable is seen."""
    venv = tmp_path / "data" / "tools" / "msst-venv"
    (venv / "bin").mkdir(parents=True)
    (venv / "bin" / "python").symlink_to(sys.executable)
    link = tmp_path / "scratch-bin"
    link.symlink_to(venv / "bin")
    spawns = [{"exe": str(venv / "bin" / "python"), "argv": []}, {"exe": None, "argv": [str(link / "python")]},
              {"exe": "/usr/bin/swiftc", "argv": ["swiftc"]}]
    out = T.leak([], [], str(tmp_path), allowed=[], real_venvs=[str(venv)], spawns=spawns)
    assert out["interpreters"] == sorted([str(venv / "bin" / "python"), str(link / "python")]) and out["leak"]
    assert not T.leak([], [], str(tmp_path), [], [str(venv)], spawns=[spawns[2]])["leak"]


def test_the_leak_cell_comes_first():
    assert T.PCF_CODES[0] == "PCF-leak" and T.PCF_CODES[-1] == "PCF-differs"
    assert T.pcf_code({"leak": True, "stopped": True, "songs": {}}) == "PCF-leak"


# --- the declaration and the module ----------------------------------------------------------------------------------------

def _entry():
    led = json.loads((REPO / "docs" / "dev-test-ledger.json").read_text())
    return next(t for t in led["tests"] if t["test_id"] == "board")


def test_the_declaration_is_in_the_ledger():
    e = _entry()
    assert json.loads(json.dumps(e[T.KEY])) == json.loads(json.dumps(T.declaration()))
    assert set(e[T.KEY]["gate"]) == {"board_entry", "product_change", "cheapest", "next", "end_to_end"}
    ks = list(e)
    assert ks.index(T.KEY) > ks.index("phase_product_crunch_route")


def test_the_declaration_is_public_safe():
    text = json.dumps(T.declaration(), ensure_ascii=False)
    assert not any(p in text for p in ("/Users/", "~/", "ndsp-presets", ".wav", "PF/", "yoavbz"))
    assert [r["code"] for r in T.declaration()["starved_run"]["table"]] == list(T.PCF_CODES)


def test_the_hook_source_is_public_safe_and_compiles():
    compile(T.HOOK_SOURCE, "sitecustomize.py", "exec")
    assert "/Users/" not in T.HOOK_SOURCE and "ndsp-presets" not in T.HOOK_SOURCE


def test_standard_library_at_import_and_no_git():
    src = (REPO / "learn" / "product_trace.py").read_text()
    tree = ast.parse(src)
    top = {a.name.split(".")[0] for n in tree.body if isinstance(n, ast.Import) for a in n.names}
    top |= {n.module.split(".")[0] for n in tree.body if isinstance(n, ast.ImportFrom) and n.module}
    assert top <= {"__future__", "argparse", "json", "os", "pathlib", "sys", "tempfile"}
    doc = tree.body[0].value.value
    consts = [s.value for s in ast.walk(tree) if isinstance(s, ast.Constant) and isinstance(s.value, str)
              and s.value != doc]
    assert "git" not in consts and not any("origin/board" in c or "rev-parse" in c for c in consts)
