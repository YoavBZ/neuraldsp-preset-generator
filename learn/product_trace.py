"""The any-Mac plan's U0 (2026-12-09; ledger `board` `phase_product_anymac`): which files does the song-file path
read, and where does each one come from on another Mac?

    $MAIN -m learn.product_trace hook TRACE_DIR                  # writes TRACE_DIR/hook/sitecustomize.py, makes logs/
    PYTHONPATH=TRACE_DIR/hook NDSP_TRACE_DIR=TRACE_DIR/logs python scripts/model_preset.py --song S --cls C ...
    $MAIN -m learn.product_trace carrier WORK --levelling lufs   # the search's first step alone (zero renders)
    $MAIN -m learn.product_trace report TRACE_DIR --plugin P --tracked LIST --work W [--input SONG] [--out X]
    $MAIN -m learn.product_trace hashes WORK --sealed SEALED_WORK [--plan-row JSON] [--out F]
    $MAIN -m learn.product_trace declaration                     # the ledger row, printed

The hook is a `sitecustomize.py` that every Python process started with it on `PYTHONPATH` loads (the stages run in
three environments; the children inherit the variable). It installs an audit hook (`sys.addaudithook`) that writes one
log per process: a header (interpreter, prefixes, argv) and each distinct file opened, listed, globbed, made, renamed
or removed (not a name relative to an open folder, as a tree removal makes), each library loaded (`ctypes.dlopen`)
and each child started. `soundfile` opens its files in C, so the hook wraps `soundfile.SoundFile` at import to log those too. It sees Python's own opens only: not the plugin's, not
the Swift server's, not an extension module's dlopen and not `os.stat` (a file only tested for existence). The
starved run (U5) is the proof; this trace is the list.

`report` merges the logs and gives each path one location class (`CLASSES`, in this order): the trace's own files,
the run's work folders and its input song, the interpreters' environments, bytecode and build caches, the plugin's
tracked files, the plugin's untracked files, the data root, temp, the places not on every Mac, the system. A bytecode
file is classed by its source (with a valid .pyc the import system opens only the bytecode). A data-root path also gets the plan's
row (`DATA_ROWS`, "How it gets to another Mac"); one with no row is listed as unlisted. Anything else is unclassed.

`hashes` gives a work folder's stage hashes (stem, start, DI, carrier, answer) as the parity checks compute them, beside
the sealed product run's and the board's sealed plan row.

The outcome table for the starved run (`PCF_TABLE`, U5) is declared here, with B2's leak cell, and coded
(`pcf_code`, `leak`). This module never calls git or reads origin/board; the tracked-file list is an input.
Standard library at import.
"""

from __future__ import annotations

import argparse
import json
import os
import pathlib
import sys
import tempfile

KEY = "phase_product_anymac"
SCHEMA = {k: f"product-anymac-{k}-1" for k in ("report", "hashes")}
PLAN_SHA = "d2bee77dd880f30aaa865085c757496e9cfea03f048cd793bc8ce7d5b31da939"   # any-mac-plan.md, decisions appended
REVIEW = "PASS WITH AMENDMENTS (B1-B6 binding, all accepted; N1 adopted)"
PARITY_SONGS = {"clean": "635f78ef5f20", "crunch": "63058735d1d4"}   # one sealed parity song per class (the plan)
TRACE_ENV = "NDSP_TRACE_DIR"
HOOK_DIR, LOG_DIR = "hook", "logs"

# --- the classes ---------------------------------------------------------------------------------------------------------

CLASSES = ("trace", "work", "input", "environment", "cache", "plugin_tracked", "plugin_untracked", "data_root",
           "temp", "not_portable", "system", "unclassed")
CLASS_TEXT = {
    "trace": "this trace's own hook and logs",
    "work": "the run's work folders and its preset (written by the run)",
    "input": "the song file (the user's)",
    "environment": "an interpreter's prefix: the venvs and the base CPython (site-packages, stdlib)",
    "cache": "bytecode whose source is in an environment, and the Swift build cache: made at run time (any other "
             "bytecode file takes its source's class)",
    "plugin_tracked": "the plugin tree, a tracked file (or a folder holding one): a GitHub install has it",
    "plugin_untracked": "the plugin tree, not tracked: an install lacks it",
    "data_root": "the data root (the plan's table: DATA_ROWS)",
    "temp": "the temp folders",
    "not_portable": "Homebrew, /usr/local and /Applications: not on every Mac",
    "system": "macOS, the developer tools, and the user's plugin and its factory folder under /Library; /proc, "
              "Linux's, probed by libraries and absent on every Mac",
    "unclassed": "none of the above: stops the bundle",
}
SYSTEM_ROOTS = ("/System", "/Library", "/usr", "/bin", "/sbin", "/dev", "/etc", "/private/etc", "/var/db",
                "/private/var/db", "/Volumes/Preboot", "/cores",
                "/proc")       # /proc: Linux's, absent on macOS; libraries probe it (an open that fails)
NOT_PORTABLE_ROOTS = ("/opt/homebrew", "/usr/local", "/Applications")   # checked before SYSTEM_ROOTS (/usr)
TEMP_ROOTS = ("/tmp", "/private/tmp", "/var/folders", "/private/var/folders")
CACHE_HOME = ("Library/Caches/neuraldsp-preset-generator",)      # scripts/_swift.py's build cache, under HOME

# The plan's table "What the shipped chain reads", by path under the data root (the first match wins). The row says how
# the file gets to another Mac. Paths here are relative, never a home path.
PF = "learn/trusted-data/pipeline-fix/"
DATA_ROWS = (
    ("tools/xlance/weights/", "separate: X-LANCE weights, fetched upstream (D10)"),
    ("tools/xlance/", "separate: X-LANCE manifest and code, a subset in our asset"),
    (PF + "adopted-model.json", "answers, pick: our asset, byte-equal"),
    (PF + "runs/C3r-all-", "answers, pick: the settings model's runs, our asset, byte-equal"),
    (PF + "model-input-lufs.json", "answers: our asset, its sources' paths removed"),
    (PF + "c2/", "the hold: replaced by a sealed record (c3/trained-union.json)"),
    (PF + "goat/search-c2/", "the hold: replaced by a sealed record (c3/trained-union.json)"),
    (PF + "real/search-c2/", "the hold: replaced by a sealed record (c3/trained-union.json)"),
    ("learn/song-settings/armB/menu-S.json", "answers: derived at setup from the user's factory XML (B3)"),
    (PF + "a1/plan.json", "render: the stock list, written by setup"),
    (PF + "captures2/sections/", "render: the stock DIs (D2: a CC BY swap, its own plan)"),
    ("learn/pretrain-set/recipe-x.json", "render, search, canary: the recipe, re-sealed without its home path"),
    ("learn/direc/cache/average-fold2.npy", "render, search, canary: the average, our asset, byte-equal"),
    (PF + "ls/s-table.json", "pick: our asset, byte-equal"),
    ("learn/direc-sep/models-ctl-f2/fold2.pt", "rebuild: C' fold 2, our asset, byte-equal"),
    (PF + "goat/units.json", "search: mic lists, replaced by a sealed record (goat/mic-lists.json)"),
    (PF + "goat/ear.json", "search: mic lists, replaced by a sealed record (goat/mic-lists.json)"),
    (PF + "goat/heavy", "search: mic lists, replaced by a sealed record (goat/mic-lists.json)"),
    (PF + "goat/lags/", "search: mic lists, replaced by a sealed record (goat/mic-lists.json)"),
    (PF + "goat/search/", "search: mic lists, replaced by a sealed record (goat/mic-lists.json)"),
    ("references/datasets-set3/_tools/", "search: mic lists, replaced by a sealed record (goat/mic-lists.json): "
                                         "goat_labels imports classify from here (the code review's fix 2)"),
    ("learn/render-slots/", "all renders: created at run time"),
)


def under(p, root) -> bool:
    """(Pure.) Is path `p` at or under `root` (both absolute, compared as given)?"""
    p, root = str(p).rstrip("/") or "/", str(root).rstrip("/") or "/"
    return p == root or p.startswith(root + "/") or root == "/"


def data_row(rel):
    """(Pure.) The plan's row for a path relative to the data root, or None (unlisted)."""
    rel = str(rel)
    for prefix, row in DATA_ROWS:
        if rel == prefix.rstrip("/") or rel.startswith(prefix):
            return row
    return None


def tracked_dirs(tracked) -> set:
    """(Pure.) Every folder holding a tracked file, relative to the plugin root ("" the root)."""
    out = {""}
    for f in tracked:
        parts = f.split("/")[:-1]
        out.update("/".join(parts[:i]) for i in range(1, len(parts) + 1))
    return out


class Places:
    """Where things are for one report. Paths absolute; `tracked` relative to the plugin root."""

    def __init__(self, plugin, data, home, tracked=(), work=(), inputs=(), trace=(), env=(), temp=()):
        self.plugin = str(plugin)
        self.data = str(data)
        self.home = str(home)
        self.tracked = set(tracked)
        self.dirs = tracked_dirs(self.tracked)
        self.work = tuple(str(w) for w in work)
        self.inputs = tuple(str(i) for i in inputs)
        self.trace = tuple(str(t) for t in trace)
        self.env = tuple(str(e) for e in env)
        self.temp = tuple(str(t) for t in temp) + TEMP_ROOTS


def source_of(path):
    """(Pure.) A bytecode file's source: `.../__pycache__/NAME.cpython-NN[.opt-N].pyc` -> `.../NAME.py`; else None.
    With a valid .pyc the import system opens only the bytecode, so the read is the source's (the code review's fix 1:
    a data-root module once hid as "cache")."""
    parts = str(path).split("/")
    if len(parts) < 2 or parts[-2] != "__pycache__" or not parts[-1].endswith(".pyc"):
        return None
    return "/".join(parts[:-2] + [parts[-1].split(".")[0] + ".py"])


def classify(path, pl: Places) -> str:
    """(Pure.) One path's location class (`CLASSES`, first match in that order). A bytecode file takes its source's
    class (`source_of`), but for an environment's, which is "cache"."""
    p = str(path)
    src = source_of(p)
    if src is not None:
        cls = classify(src, pl)
        return "cache" if cls == "environment" else cls
    if any(under(p, t) for t in pl.trace):
        return "trace"
    if any(under(p, w) for w in pl.work):
        return "work"
    if p in pl.inputs:
        return "input"
    if any(under(p, e) for e in pl.env):
        return "environment"
    if any(under(p, f"{pl.home}/{c}") for c in CACHE_HOME):
        return "cache"
    if under(p, pl.plugin):
        rel = p[len(pl.plugin):].lstrip("/")
        return "plugin_tracked" if rel in pl.tracked or rel in pl.dirs else "plugin_untracked"
    if under(p, pl.data):
        return "data_root"
    if any(under(p, t) for t in pl.temp):
        return "temp"
    if any(under(p, s) for s in NOT_PORTABLE_ROOTS):
        return "not_portable"
    if p == "/" or any(under(p, s) for s in SYSTEM_ROOTS):
        return "system"
    return "unclassed"


# --- the hook (written to TRACE_DIR/hook/sitecustomize.py; standard library only, any Python 3.10+) ---------------------

HOOK_SOURCE = r'''"""Written by learn/product_trace.py (the any-Mac plan's U0). Logs the files this process opens, lists and loads,
one JSON line each, to $NDSP_TRACE_DIR/trace-<pid>.jsonl. Does nothing when NDSP_TRACE_DIR is unset."""
import os as _os
import sys as _sys


def _install():
    d = _os.environ.get("NDSP_TRACE_DIR")
    if not d:
        return
    import json
    import threading

    local = threading.local()
    st = {"pid": None, "fd": None, "seen": set(), "lock": threading.Lock()}
    wflags = _os.O_WRONLY | _os.O_RDWR | _os.O_CREAT | _os.O_APPEND | _os.O_TRUNC
    envkeys = ("HOME", "PYTHONPATH", "VIRTUAL_ENV", "NDSP_MSST_PY", "NDSP_TORCH_PY", "NDSP_MAIN_PY",
               "OMP_NUM_THREADS", "NDSP_SWIFT_CACHE")

    def path(p, base=None):
        if p is None or isinstance(p, int):
            return None
        try:
            p = _os.fsdecode(_os.fspath(p))
        except TypeError:
            return None
        if not _os.path.isabs(p):
            try:
                p = _os.path.join(base or _os.getcwd(), p)
            except OSError:
                return p
        return _os.path.normpath(p)

    def emit(rec):
        with st["lock"]:
            pid = _os.getpid()
            if st["pid"] != pid:
                st["pid"], st["seen"] = pid, set()
                st["fd"] = _os.open(_os.path.join(d, "trace-%d.jsonl" % pid),
                                    _os.O_WRONLY | _os.O_CREAT | _os.O_APPEND, 0o644)
                try:
                    cwd = _os.getcwd()
                except OSError:
                    cwd = None
                head = {"k": "proc", "pid": pid, "ppid": _os.getppid(), "exe": _sys.executable,
                        "argv": list(getattr(_sys, "orig_argv", _sys.argv)), "prefix": _sys.prefix,
                        "base_prefix": _sys.base_prefix, "cwd": cwd,
                        "env": {k: _os.environ[k] for k in envkeys if k in _os.environ}}
                _os.write(st["fd"], (json.dumps(head) + "\n").encode())
            key = json.dumps(rec, sort_keys=True)
            if key in st["seen"]:
                return
            st["seen"].add(key)
            _os.write(st["fd"], (key + "\n").encode())

    def io(ev, p, m):
        p = path(p)
        if p is not None:
            emit({"k": "io", "e": ev, "p": p, "m": m})

    def hook(ev, args):
        if getattr(local, "busy", False):
            return
        local.busy = True
        try:
            if ev == "open":
                mode = args[1] if len(args) > 1 else None
                flags = args[2] if len(args) > 2 else 0
                if isinstance(mode, str):
                    m = "w" if any(c in mode for c in "wax+") else "r"
                else:
                    m = "w" if isinstance(flags, int) and flags & wflags else "r"
                io("open", args[0], m)
            elif ev in ("os.listdir", "os.scandir"):
                io(ev, args[0] if args and args[0] is not None else ".", "r")
            elif ev == "glob.glob":
                io(ev, args[0], "r")
            elif ev == "glob.glob/2":
                root = path(args[2]) if len(args) > 2 and args[2] is not None else None
                p = path(args[0], root)
                if p is not None:
                    emit({"k": "io", "e": "glob.glob", "p": p, "m": "r"})
            elif ev in ("os.mkdir", "os.remove", "os.rmdir"):
                if args[-1] is None:                 # dir_fd: a name relative to an open folder is skipped
                    io(ev, args[0], "w")
            elif ev == "os.rename":
                if args[2] is None and args[3] is None:
                    io(ev, args[0], "w")
                    io(ev, args[1], "w")
            elif ev == "shutil.copyfile":
                io(ev, args[0], "r")
                io(ev, args[1], "w")
            elif ev == "ctypes.dlopen":
                if args and isinstance(args[0], (str, bytes)):
                    emit({"k": "lib", "e": ev, "p": _os.fsdecode(args[0])})
            elif ev in ("subprocess.Popen", "os.posix_spawn", "os.exec"):
                argv = args[1]
                argv = [_os.fsdecode(a) if isinstance(a, (str, bytes)) else str(a) for a in
                        ([argv] if isinstance(argv, (str, bytes)) else list(argv or ()))]
                exe = args[0]
                emit({"k": "spawn", "e": ev, "exe": _os.fsdecode(exe) if isinstance(exe, (str, bytes)) else None,
                      "argv": argv})
        except BaseException:
            pass
        finally:
            local.busy = False

    def after_fork():
        st["lock"] = threading.Lock()
        st["pid"] = None

    class _SoundfileFinder:
        """soundfile opens its files in C: wrap SoundFile.__init__ once the module has run."""

        def find_spec(self, name, p=None, target=None):
            if name != "soundfile":
                return None
            import importlib.machinery

            spec = importlib.machinery.PathFinder.find_spec(name, p)
            if spec is None or spec.loader is None or not hasattr(spec.loader, "exec_module"):
                return spec
            run = spec.loader.exec_module

            def exec_module(mod):
                run(mod)
                init = mod.SoundFile.__init__

                def logged(self, file, mode="r", *a, **k):
                    if not getattr(local, "busy", False) and not isinstance(file, int):
                        local.busy = True
                        try:
                            m = "w" if any(c in str(mode) for c in "wx+") else "r"
                            io("soundfile", file, m) if isinstance(file, (str, bytes, _os.PathLike)) else None
                        except BaseException:
                            pass
                        finally:
                            local.busy = False
                    return init(self, file, mode, *a, **k)

                mod.SoundFile.__init__ = logged

            spec.loader.exec_module = exec_module
            return spec

    _os.register_at_fork(after_in_child=after_fork)
    _sys.meta_path.insert(0, _SoundfileFinder())
    _sys.addaudithook(hook)


_install()
del _install
'''


def write_hook(trace_dir) -> pathlib.Path:
    """TRACE_DIR/hook/sitecustomize.py and TRACE_DIR/logs/. -> the hook's folder (for PYTHONPATH)."""
    t = pathlib.Path(trace_dir)
    (t / HOOK_DIR).mkdir(parents=True, exist_ok=True)
    (t / LOG_DIR).mkdir(parents=True, exist_ok=True)
    (t / HOOK_DIR / "sitecustomize.py").write_text(HOOK_SOURCE)
    return t / HOOK_DIR


# --- reading the logs ------------------------------------------------------------------------------------------------------

def read_logs(log_dir):
    """-> (procs {pid: header}, records [rec with "pid"]). A torn last line (a killed process) is skipped."""
    procs, recs = {}, []
    for f in sorted(pathlib.Path(log_dir).glob("trace-*.jsonl")):
        for line in f.read_text().splitlines():
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("k") == "proc":
                procs[r["pid"]] = r
            else:
                recs.append({**r, "pid": int(f.stem.split("-")[1])})
    return procs, recs


def env_prefixes(procs) -> list:
    """Every interpreter's prefix and base prefix, as given and resolved."""
    out = set()
    for h in procs.values():
        for k in ("prefix", "base_prefix"):
            if h.get(k):
                out.add(h[k])
                out.add(os.path.realpath(h[k]))
    return sorted(out)


def role(h, venvs: dict) -> str:
    """(Pure.) A process's role by its prefix: a named venv, or its executable's name."""
    for name, pre in venvs.items():
        if h.get("prefix") and (h["prefix"] == pre or under(h["prefix"], pre)):
            return name
    return os.path.basename(str(h.get("exe")))


def report(log_dir, places: Places, venvs=None, sizes=True) -> dict:
    """The class table, every path with its class and (data root) its plan row, the processes and their children, and
    two flags for U5 (the code review's item 6): a Python child with no process header (its interpreter unseen), and a
    temp path read but never written by the run."""
    procs, recs = read_logs(log_dir)
    places.env = tuple(sorted(set(places.env) | set(env_prefixes(procs))))
    venvs = venvs or {}
    paths = {}
    for r in recs:
        if r.get("k") != "io":
            continue
        p = paths.setdefault(r["p"], {"events": set(), "modes": set(), "roles": set()})
        p["events"].add(r["e"])
        p["modes"].add(r["m"])
        p["roles"].add(role(procs.get(r["pid"], {}), venvs))
    rows, table = [], {c: {"paths": 0, "read": 0, "written_only": 0, "bytes": 0} for c in CLASSES}
    for p in sorted(paths):
        info = paths[p]
        cls = classify(p, places)
        real = os.path.realpath(p)
        if cls in ("unclassed", "plugin_untracked") and real != p:
            alt = classify(real, places)
            if alt not in ("unclassed", "plugin_untracked"):
                cls = alt
        size = None
        if sizes:
            try:
                st = os.stat(p)
                size = st.st_size if os.path.isfile(p) else None
            except OSError:
                size = None
        row = {"path": p, "class": cls, "events": sorted(info["events"]), "modes": sorted(info["modes"]),
               "roles": sorted(info["roles"]), "bytes": size, "exists": os.path.lexists(p) if sizes else None}
        src = source_of(p)
        if src is not None:
            row["source"] = src
        if cls == "data_root":
            row["rel"] = (src or p)[len(places.data):].lstrip("/")
            row["plan_row"] = data_row(row["rel"])
        rows.append(row)
        t = table[cls]
        t["paths"] += 1
        t["read" if "r" in info["modes"] else "written_only"] += 1
        t["bytes"] += size or 0
    spawns = sorted({(role(procs.get(r["pid"], {}), venvs), r.get("exe") or "", " ".join(r.get("argv") or [])[:400])
                     for r in recs if r.get("k") == "spawn"})
    libs = sorted({r["p"] for r in recs if r.get("k") == "lib"})
    headers = {tuple((h.get("argv") or [])[1:]) for h in procs.values()}
    unseen = sorted({(r.get("exe") or "", " ".join(r.get("argv") or [])[:400]) for r in recs
                     if r.get("k") == "spawn" and python_exe(r.get("exe") or (r.get("argv") or [""])[0])
                     and tuple((r.get("argv") or [])[1:]) not in headers})
    data_rows = {}
    for r in rows:
        if r["class"] == "data_root" and "r" in r["modes"]:
            k = r.get("plan_row") or "UNLISTED"
            d = data_rows.setdefault(k, {"paths": 0, "bytes": 0, "examples": []})
            d["paths"] += 1
            d["bytes"] += r["bytes"] or 0
            if len(d["examples"]) < 5:
                d["examples"].append(r["rel"])
    return {"schema": SCHEMA["report"], "classes": {c: CLASS_TEXT[c] for c in CLASSES}, "table": table,
            "unclassed": [r for r in rows if r["class"] == "unclassed"],
            "plugin_untracked": [r for r in rows if r["class"] == "plugin_untracked"],
            "plugin_untracked_read": [r for r in rows if r["class"] == "plugin_untracked" and "r" in r["modes"]],
            "data_unlisted": [r for r in rows if r["class"] == "data_root" and not r.get("plan_row")
                              and "r" in r["modes"]],
            "data_rows": data_rows,
            "python_spawns_unseen": [{"exe": a, "argv": b} for a, b in unseen],
            "temp_read_not_written": [r for r in rows if r["class"] == "temp" and "w" not in r["modes"]],
            "procs": [{"pid": pid, "role": role(h, venvs), "exe": h.get("exe"), "prefix": h.get("prefix"),
                       "argv": (h.get("argv") or [])[:12], "env": h.get("env")} for pid, h in sorted(procs.items())],
            "spawns": [{"role": a, "exe": b, "argv": c} for a, b, c in spawns], "libs": libs, "paths": rows}


def python_exe(exe) -> bool:
    """(Pure.) Does this executable look like a Python interpreter (python, python3, python3.14)?"""
    return os.path.basename(str(exe)).startswith("python")


# --- the stage hashes (main venv: numpy) --------------------------------------------------------------------------------------

STAGES = ("stem", "start", "di", "carrier", "answer")


def _read(p):
    try:
        return json.loads(pathlib.Path(p).read_text())
    except (OSError, ValueError):
        return None


def stage_hashes(d) -> dict:
    """A work folder's stage hashes: the stem's npy_sha and the start's preset_sha computed as `product_parity` does;
    the DI, the carrier and the answer read as recorded in rebuild.json (`di_sha256`, the file sha of rebuilt.npy),
    carrier.json (`carrier_sha256`, npy_sha) and route.json (`answer_sha256`, the board preset before A8's reset), not
    recomputed from the files. A stage not run is None."""
    from learn import product_parity as PP

    d = pathlib.Path(d)
    out = dict.fromkeys(STAGES)
    if (d / "window.npz").exists():
        out["stem"] = PP.stem_hash(d)
    if (d / "preset.json").exists():
        out["start"] = PP.start_hash(d)
    rb = _read(d / "rebuild.json") or {}
    out["di"] = rb.get("di_sha256")
    cj = _read(d / "carrier.json") or {}
    out["carrier"] = cj.get("carrier_sha256")
    r = _read(d / "route.json") or {}
    out["answer"] = r.get("answer_sha256") if r.get("route") == "rebuild" else None
    return out


def compare(got: dict, sealed: dict, plan_row=None) -> dict:
    """(Pure.) Per stage: this run's hash, the sealed product run's, the board plan row's, and whether each is equal
    (None where either side has no hash)."""
    plan_row = plan_row or {}
    want = {"stem": plan_row.get("stem_sha256"), "start": plan_row.get("start_sha256"),
            "di": plan_row.get("di_sha256"), "carrier": plan_row.get("carrier_sha256"),
            "answer": plan_row.get("answer_sha256")}

    def eq(a, b):
        return None if a is None or b is None else a == b
    return {s: {"got": got.get(s), "sealed_product": sealed.get(s), "board_plan": want[s],
                "equal_sealed_product": eq(got.get(s), sealed.get(s)), "equal_board_plan": eq(got.get(s), want[s])}
            for s in STAGES}


def do_carrier(d, levelling):
    """The search's first step alone (`product_rebuild.do_carrier`), zero renders. -> carrier.json's body."""
    from learn import product_rebuild as PR

    return PR.do_carrier(d, levelling=levelling)


# --- the starved run's outcome (U5), declared now (B2) ---------------------------------------------------------------------

SONG_LN = 0.10          # product_parity.SONG_LN: per song |ln J0| on half B against the sealed product card
NULL_DB, NULL_LN = -40.0, 0.01      # the null rule, beside (the same sound at -40 dB or under with |ln J0| <= 0.01)
PCF_TABLE = (
    {"code": "PCF-leak",
     "when": "the starved run read under the real HOME outside its allowances (the scratch HOME, the exported plugin "
             "tree, the trace's own folder, the base CPython the product environment was made from), each path tested "
             "as logged and resolved, or any process ran on one of this Mac's three venvs (msst-venv, demucs-venv, the "
             "checkout's .venv), by its header's prefix or by the executable any child was started with",
     "then": "the run is void: fix the leak, rerun; no outcome is sealed"},
    {"code": "PCF-stopped",
     "when": "setup or a stage stopped (a missing file, a hash mismatch, the plugin does not render), or a song has no "
             "final preset",
     "then": "the gap names itself; fix the manifest or setup; rerun"},
    {"code": "PCF-exact",
     "when": "on both songs the stem, start, DI, carrier and answer hashes equal the sealed ones, and the written XML "
             "equals the reference XML (--write-only on the sealed folder, 0.7.133)",
     "then": "ship"},
    {"code": "PCF-within",
     "when": "not exact; on each song the scratch preset through the true DI on half B is within SONG_LN in ln J0 of "
             "the sealed product card, with no fallback where the sealed run searched and the same amp",
     "then": "ship; say 'equal by the score', name the first differing stage, report the null rule beside"},
    {"code": "PCF-differs", "when": "anything else", "then": "do not ship; pin the differing stage's packages or "
                                                              "split the environment; rerun"},
)
PCF_CODES = tuple(r["code"] for r in PCF_TABLE)


def song_exact(s) -> bool:
    """(Pure.) Every stage hash and the written XML equal the sealed ones."""
    return bool(s.get("hashes_equal")) and bool(s.get("xml_equal"))


def song_within(s) -> bool:
    """(Pure.) Exact, or within SONG_LN on half B with no new fallback and the same amp."""
    if song_exact(s):
        return True
    ln = s.get("ln_B")
    try:
        ln = float(ln)
    except (TypeError, ValueError):
        return False
    return (ln == ln and abs(ln) <= SONG_LN and not s.get("fallback_where_searched") and bool(s.get("same_amp")))


def pcf_code(state) -> str:
    """(Pure.) The starved run's code. state: {leak, stopped, songs: {tag: {final, hashes_equal, xml_equal, ln_B,
    fallback_where_searched, same_amp}}}. `final` must be true: the song has a final preset (the code review's item 5).
    Precedence: leak, stopped (a song missing, None or without a final preset stops), exact, within, differs."""
    songs = state.get("songs") or {}
    if state.get("leak"):
        return "PCF-leak"
    if state.get("stopped") or any(not isinstance(songs.get(t), dict) or songs[t].get("final") is not True
                                   for t in PARITY_SONGS.values()):
        return "PCF-stopped"
    rows = [songs[t] for t in PARITY_SONGS.values()]
    if all(song_exact(s) for s in rows):
        return "PCF-exact"
    if all(song_within(s) for s in rows):
        return "PCF-within"
    return "PCF-differs"


def resolved_exe(exe) -> str:
    """An executable with its folder resolved but not its own name: a venv's bin/python is a symlink to the base
    interpreter, so resolving the whole path would hide the venv it was started from."""
    exe = str(exe)
    return os.path.join(os.path.realpath(os.path.dirname(exe)), os.path.basename(exe))


def leak(paths, procs, real_home, allowed, real_venvs, spawns=()) -> dict:
    """B2's leak cell (the code review's fix 3). paths: every traced path; procs: process headers (prefix); spawns: the
    children started (spawn records, or executables); allowed: folders under the real HOME the starved run may read;
    real_venvs: this Mac's venv folders. Each path is tested as logged and resolved (the hook logs normpath, so a
    symlink in the scratch HOME into the real data root would otherwise pass); each interpreter by its header's prefix
    and each child's executable, as given and with its folder resolved (a child started with a stripped environment
    leaves no header). Reads the file system (realpath). -> {reads, interpreters, leak}."""
    def bad(p):
        return under(p, real_home) and not any(under(p, a) for a in allowed)
    reads = sorted(p for p in paths if bad(p) or bad(os.path.realpath(p)))

    def venv(p):
        return any(under(p, v) for v in real_venvs)
    interp = {h.get("prefix") for h in procs if h.get("prefix")
              and (venv(h["prefix"]) or venv(os.path.realpath(h["prefix"])))}
    for s in spawns:
        exe = s.get("exe") or (s.get("argv") or [None])[0] if isinstance(s, dict) else s
        if exe and (venv(exe) or venv(resolved_exe(exe))):
            interp.add(exe)
    interp = sorted(interp)
    return {"reads": reads, "interpreters": interp, "leak": bool(reads or interp)}


# --- the declaration -------------------------------------------------------------------------------------------------------

def declaration():
    """The ledger's `phase_product_anymac` (a test holds the ledger equal)."""
    return {
        "declared": "2026-12-09, the any-Mac plan (planner, sha256 " + PLAN_SHA[:12] + "), its review " + REVIEW
                    + "; the user's D2 (swap the stock DIs to open-licence ones, its own plan; the stock DIs are not "
                      "touched here) and D6 (yes, our nets ship with every training source named); zero renders at "
                      "declaration beyond B1",
        "gate": {"board_entry": "none new: it ships the current best entries (product 0.7.133: clean brd-rebuild, "
                                "crunch brd-dyn, fallback brd-model) to any Apple Silicon Mac, as the user chose on "
                                "2026-12-09. Drift signal named: this milestone passes with no board change; the "
                                "delay detector (brd-delay) is the next entry",
                 "product_change": "generate with a song file gives the same route and preset off this Mac (today it "
                                   "stops for want of the model's data and answers by research); this Mac unchanged",
                 "cheapest": "B1's canary under a scratch HOME first (2 renders), then U0's trace trimmed by N1 "
                             "(the clean song in full, the crunch song by --route model with its rebuild and carrier "
                             "at zero renders), before any record, bundle or setup code",
                 "next": "B1 not rendering: stop, the user's D8 (a second macOS account). Otherwise U0's list fixes "
                         "U1's records and U2's manifest; the starved run (U5) reads PCF_TABLE; PCF-exact or "
                         "PCF-within ship after the user's D9, the rest are fixed and rerun",
                 "end_to_end": "equivalence to the sealed product presets (heard on brda-1 and brdd-1) from the song "
                               "file in a starved HOME: no new quality claim, every number by the score"},
        "b1": {"ran": "2026-12-09, before this declaration (review B1): scripts/route_canary.py from a tracked-files "
                      "export, under env -i with a scratch HOME empty but for part C's two recipe files "
                      "(recipe-x.json and the average, byte-equal: the canary's renderer checks them; the copied "
                      "recipe still carries its unread home path, which U1's re-sealed recipe replaces), the main venv",
               "result": "X rendered: not silent (peak -1.279 dBFS), no refusal, no licence prompt seen by the run; "
                         "kept render sha256 b6e1edc42aaa on Morgan Amps Suite X 1.0.0, server a4bff5118236 (rebuilt "
                         "under the scratch HOME, the same sha256): same_as_release true",
               "renders": 2, "d8": "not needed"},
        "u0": {"code": "learn/product_trace.py: an audit-hook sitecustomize on PYTHONPATH in every stage's process "
                       "(open, os.listdir, os.scandir, glob.glob, mkdir, rename, remove, copyfile, ctypes.dlopen, the "
                       "children started; soundfile's C opens through a wrapper); report merges and classes",
               "songs": dict(PARITY_SONGS),
               "runs": {"clean": "scripts/model_preset.py --cls clean --start 0, the default route (canary 2, "
                                 "brd-model 12, the search as sealed)",
                        "crunch": "scripts/model_preset.py --cls crunch --start 0 --route model (canary 2, brd-model "
                                  "12), then product_rebuild rebuild and the carrier (lufs) alone, zero renders (N1)",
                        "reference": "--write-only on copies of the sealed work folders' preset, window and route "
                                     "records (zero renders)"},
               "classes": dict(CLASS_TEXT),
               "data_rows": {p: r for p, r in DATA_ROWS},
               "acceptance": "no unclassed read and no plugin-untracked read, a bytecode file classed by its source "
                             "(the code review's fix 1: a data-root module, set3's classify, hid as cache); every data-root read in a plan row or "
                             "listed as unlisted for U1/U2; the stage hashes against the sealed product run and the "
                             "board plan rows reported; expect PCF-within-like differences in the search (N1: the "
                             "search is path-dependent at 1e-6)",
               "limits": "Python's opens only: not the plugin's, the Swift server's, extension modules' or os.stat",
               "renders": "about 300: 2 + 12 + the search (about 255-275) clean, 2 + 12 crunch"},
        "starved_run": {"table": list(PCF_TABLE), "precedence": list(PCF_CODES), "song_ln": SONG_LN,
                        "null_rule": {"db": NULL_DB, "ln": NULL_LN, "read": "beside only"},
                        "env": "env -i (no NDSP_*_PY, PYTHONPATH but the trace's, VIRTUAL_ENV), HOME the scratch "
                               "HOME, the plugin a git-archive export outside the checkout, the trace on (B2)",
                        "canary_none": "a canary with no release pin for its server sha256 (same_as_release None) "
                                       "reads the docs' line 'equal by the score'; it is not called drift (B2)",
                        "two_songs": "no interval is declared; the per-song limit carries the read",
                        "one_environment": "one product environment if the starved run reads PCF-exact or "
                                           "PCF-within; otherwise the three version sets are locked separately, as "
                                           "today, and the row is rerun. The lock starts from the main venv's numpy "
                                           "2.5.1 and scipy 1.18.0, with torch 2.14.0 and X-LANCE's dependencies "
                                           "(B6)"},
        "privacy": "records under the data root's product-parity-anymac folder; git gets tags, hashes, counts and "
                   "codes only",
    }


# --- the command line ------------------------------------------------------------------------------------------------------

def _places(a) -> Places:
    tracked = [ln for ln in pathlib.Path(a.tracked).read_text().splitlines() if ln] if a.tracked else []
    data = pathlib.Path(a.data_dir).expanduser() if a.data_dir else pathlib.Path.home() / "ndsp-presets"
    trace = pathlib.Path(a.trace_dir).resolve()
    return Places(plugin=pathlib.Path(a.plugin).resolve(), data=data, home=pathlib.Path(a.home or pathlib.Path.home()),
                  tracked=tracked, work=[str(pathlib.Path(w).resolve()) for w in a.work],
                  inputs=[str(pathlib.Path(i).resolve()) for i in a.input], trace=[str(trace)],
                  temp=[os.path.realpath(tempfile.gettempdir()), tempfile.gettempdir()])


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.product_trace", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    h = sub.add_parser("hook")
    h.add_argument("trace_dir")
    c = sub.add_parser("carrier")
    c.add_argument("work")
    c.add_argument("--levelling", choices=("rule", "lufs"), required=True)
    r = sub.add_parser("report")
    r.add_argument("trace_dir")
    r.add_argument("--plugin", required=True)
    r.add_argument("--tracked", help="a file: `git ls-files` of the plugin tree, one path a line")
    r.add_argument("--work", action="append", default=[])
    r.add_argument("--input", action="append", default=[])
    r.add_argument("--venv", action="append", default=[], help="NAME=PREFIX, a role for processes on that prefix")
    r.add_argument("--data-dir", default=None)
    r.add_argument("--home", default=None)
    r.add_argument("--out", default=None)
    s = sub.add_parser("hashes")
    s.add_argument("work")
    s.add_argument("--sealed", required=True, help="the sealed product run's work folder")
    s.add_argument("--plan-row", default=None, help="the board's sealed plan row, as JSON")
    s.add_argument("--out", default=None)
    sub.add_parser("declaration")
    a = ap.parse_args(argv)
    if a.cmd == "hook":
        print(write_hook(a.trace_dir))
    elif a.cmd == "carrier":
        cj = do_carrier(a.work, a.levelling)
        print(json.dumps({k: cj.get(k) for k in ("levelling", "fallback", "carrier_sha256")}))
    elif a.cmd == "report":
        venvs = dict(v.split("=", 1) for v in a.venv)
        doc = report(pathlib.Path(a.trace_dir) / LOG_DIR, _places(a), venvs)
        text = json.dumps(doc, indent=1) + "\n"
        if a.out:
            pathlib.Path(a.out).write_text(text)
        print(json.dumps({"table": doc["table"], "unclassed": len(doc["unclassed"]),
                          "plugin_untracked": len(doc["plugin_untracked"]),
                          "plugin_untracked_read": len(doc["plugin_untracked_read"]),
                          "data_unlisted": len(doc["data_unlisted"])}, indent=1))
    elif a.cmd == "hashes":
        got, sealed = stage_hashes(a.work), stage_hashes(a.sealed)
        doc = {"schema": SCHEMA["hashes"], "compare": compare(got, sealed, json.loads(a.plan_row) if a.plan_row
                                                                else None)}
        text = json.dumps(doc, indent=1) + "\n"
        if a.out:
            pathlib.Path(a.out).write_text(text)
        print(text, end="")
    elif a.cmd == "declaration":
        print(json.dumps({KEY: declaration()}, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
