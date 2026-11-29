"""brd-model's runner: the existing settings model as it is, one preset a live board song (T3, unit U1 of the brd-model
plan; ledger `board` `phase_board_model`, its interface in `learn/board.py`'s docstring, section "T3").

    $MAIN -m learn.board_model plan [--data-dir D]              # zero runs: every live song's argv and class, once
    $MAIN -u -m learn.board_model run --first 2 [--data-dir D]  # one built song and one real song, then their check
    $MAIN -u -m learn.board_model run [--data-dir D]            # the other songs, one at a time
    $MAIN -m learn.board_model collect [--data-dir D]           # the presets -> entries/brd-model/, the ledger's hashes

- **The entry** is `scripts/model_preset.py`, the shipped script, run once a song from a frozen detached worktree at the
  run commit (`MODEL_RECIPE`). Its files and every module they import, found statically (`import_closure`, every
  import statement at any depth), and the plugin's version file equal `origin/main` at `B.MODEL_MAIN_COMMIT`
  (`files_refusal`). `phase_board_model` must be on `origin/board` and the run commit must be pushed there.
- **The argv** (`song_argv`, plan section 2): the main venv's python, the script, `--song` (`entry_inputs`' song),
  `--cls`, `--work`, `--out`; a built song `--start 0` (its file is exactly 10 s); a real song `--part S E
  --part-from "the user"` (amendment 4). `--version` and the delay reader stay at their defaults. `entry_inputs` is the
  only source of the song and the span.
- **The class:** a built song's `class_answer`; a real song's is brd-now's sealed research run's `result.gain_class`
  (brd-now's run/collect.json, its chosen run tied to the sealed preset by the XML's sha256). `plan` refuses a class
  outside clean and crunch, a research spec holding an effect (`B.spec_effects`: the model path adds research's effects
  afterwards, and research set none), and a brd-now preset with a time effect on.
- **The model's data** (amendment 5): plan.json holds the sha256 of `adopted-model.json`, each seed's best net,
  `ls/s-table.json` and `a1/plan.json`; every run records them at its start and its end, and `collect` refuses if any
  changed (`B.model_data_refusal`).
- **One run a song.** A song's folder is model/<tag>/ (work/, model.xml, attempts.json, run.json written last on
  success). A failed attempt is resumed once with the same command (the script's own rule: a stage whose output exists
  is not run again); a song that fails twice stops the runner, for the orchestrator. Nothing is picked among runs.
- **Before each attempt:** the disk guard (`trusted_data.DISK_GUARD_GB`; it stops the runner and counts no attempt), the
  user's file's sha256 (a real song), the argv re-derived and equal to plan.json's, and the MPS free
  (`real_song_exam.wait_mps`). The render stage holds one of the machine's 3 render slots itself
  (`local_objective._wait_cap`).
- **The first two** (`--first 2`): the first built and the first real song in tag order. Their check
  (`first_check`, model/first-check.json, written once): exit 0, the XML written, no time effect on, the class as
  planned, a built song's window "given" at 0 s, a real song's window chosen inside its span from "the user". The rest
  refuse until it passes.
- **Logs** (for the executor): logs/model-pids.txt (the runner's PID at launch, appended) and logs/model-run.log (one
  line a song: tag, kind, start, end, exit, seconds, attempt).
- **collect** refuses a missing or failed song, a second run folder for a song, a folder no song planned, a time effect
  on, a class other than planned, changed model data, and an existing entry (never overwritten); then
  `B.write_entry(MODEL, ..., "all", True, with_pending(board))` (rebuilds no DI) and prints the three hashes for
  `phase_board_entry_brd-model`: presets_sha256, entry.json's sha256 and plan.json's sha256.

Pure parts are tested in tests/test_board_model.py; no numpy at import.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)

SCRIPT = "scripts/model_preset.py"
VERSION_FILE = ".claude-plugin/plugin.json"   # the plugin's version, compared with main's beside the code
FIRST = 2                              # the first two: one built song, one real song
MAX_ATTEMPTS = 2                       # a song that fails twice stops the runner, for the orchestrator
RUN_SCHEMA = B.MODEL_SCHEMAS["model_run"]
PLAN_SCHEMA = B.MODEL_SCHEMAS["model_plan"]
CHECK_SCHEMA = "board-model-first-check-1"
ABOUT = ("the existing settings model as it is: scripts/model_preset.py (the model path behind generate's flag, "
         f"plugin {B.MODEL_PLUGIN_VERSION}, the adopted model), one run a board song; a built song's class from the "
         "class line a user gives, a real song's from brd-now's sealed research run; dry (research set no effect)")


def X():
    from learn import real_song_exam as RSE

    return RSE


# --- paths ---------------------------------------------------------------------------------------------------------------

def model_root(root=None):
    return B._r(root) / "model"


def plan_path(root=None):
    return model_root(root) / "plan.json"


def check_path(root=None):
    return model_root(root) / "first-check.json"


def collect_path(root=None):
    return model_root(root) / "collect.json"


def song_root(t, root=None):
    if not B.HEX12.match(t or ""):
        raise ValueError(f"{t!r} is not a song tag")
    return model_root(root) / t


def work_dir(t, root=None):
    return song_root(t, root) / "work"


def xml_path(t, root=None):
    return song_root(t, root) / "model.xml"


def run_json(t, root=None):
    return song_root(t, root) / "run.json"


def attempts_path(t, root=None):
    return song_root(t, root) / "attempts.json"


def logs_dir(root=None):
    return B._r(root) / "logs"


def save(p, obj):
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, default=str) + "\n")
    tmp.replace(p)


def save_once(p, obj):
    if pathlib.Path(p).exists():
        raise SystemExit(f"{p} exists: it is written once")
    save(p, obj)


# --- the pure parts (tests/test_board_model.py) ----------------------------------------------------------------------------

def song_argv(inp, cls, python, script, work, out):
    """(Pure.) The product's command for one song (plan section 2, amendment 4), from `entry_inputs`' record only (the
    song and its span) and the class. A built song reads its whole 10-s file from 0 s; a real song names its span as the
    user's, and the script's own selector picks the window inside it. --version and the delay reader stay at their
    defaults (`B.MODEL_VERSION`, none)."""
    if cls not in B.CLASSES:
        raise SystemExit(f"{inp.get('tag')}: class {cls!r} is not clean or crunch")
    argv = [str(python), str(script), "--song", str(inp["song"]), "--cls", cls, "--work", str(work), "--out", str(out)]
    if inp["kind"] == "built":
        return argv + list(B.MODEL_BUILT_WINDOW)
    a, b = inp["span"]
    return argv + ["--part", f"{float(a):.6f}", f"{float(b):.6f}", "--part-from", B.MODEL_PART_FROM]


def now_research(collect, t):
    """(Pure.) brd-now's sealed research run for one song: its chosen run's id, research class (lower case), spec and
    preset. -> dict; refuses a song brd-now has no chosen run for."""
    run = (collect.get("chosen") or {}).get(t)
    row = (collect.get("runs") or {}).get(run) if run else None
    if not row or row.get("excluded") or not row.get("result") or not row.get("preset"):
        raise SystemExit(f"{t}: brd-now's collect.json holds no usable chosen run")
    res = row["result"]
    return {"run": run, "cls": str(res.get("gain_class") or "").strip().lower(), "spec": res.get("spec") or {},
            "preset_class": row["preset"].get("class"), "xml_sha256": row["preset"].get("xml_sha256"),
            "amp": row["preset"].get("amp")}


def plan_song(inp, research, now_preset, python, script, work, out):
    """(Pure apart from `B.time_effects_on`.) One song's plan.json record, refused on (plan U1's accept line): a
    research class outside clean and crunch, a research spec holding an effect (`B.spec_effects`), and a brd-now preset
    with a time effect on. A real song's sealed brd-now preset must be its research run's (the XML's sha256)."""
    t = inp["tag"]
    if research["cls"] not in B.CLASSES:
        raise SystemExit(f"{t}: brd-now's research class {research['cls']!r} is not clean or crunch: stop, for the "
                         "orchestrator")
    fx = B.spec_effects(research["spec"])
    if fx:
        raise SystemExit(f"{t}: brd-now's research spec holds effects {fx}: the model path would add them (the runner "
                         "stops, for the orchestrator)")
    on = B.time_effects_on((now_preset or {}).get("settings") or {})
    if on:
        raise SystemExit(f"{t}: brd-now's preset has time effects on {on}: stop, for the orchestrator")
    if (now_preset or {}).get("xml_sha256") != research["xml_sha256"]:
        raise SystemExit(f"{t}: brd-now's sealed preset is not its chosen research run's")
    if inp["kind"] == "built":
        cls, frm = inp["class_answer"], "class_answer"
    else:
        cls, frm = research["cls"], f"brd-now research run {research['run']}"
    rec = {"kind": inp["kind"], "argv": song_argv(inp, cls, python, script, work, out), "cls": cls, "cls_from": frm,
           "research_cls": research["cls"], "span": list(inp["span"]), "spec_effects": fx,
           "now_run": research["run"], "now_amp": research["amp"]}
    if inp["kind"] == "real":
        rec["song_sha256"] = inp["sha256"]
    return rec


def module_files(name, here, repo):
    """The repo files a dotted module name may be (the module, or its package's __init__), looked up from the repo
    root and from the importing file's own folder (a script's folder is on its path)."""
    out = []
    for base in (pathlib.Path(repo), pathlib.Path(here)):
        p = base.joinpath(*name.split("."))
        out += [c for c in (p.with_suffix(".py"), p / "__init__.py") if c.is_file()]
    return out


def imported_names(text, pkg=""):
    """(Pure.) Every module an import statement names anywhere in a file (at any depth, so the lazy imports inside
    functions count), with each `from M import N` also as M.N (N may be a module) and relative imports resolved
    against `pkg` (the file's package, dotted)."""
    out = []
    for n in ast.walk(ast.parse(text)):
        if isinstance(n, ast.Import):
            out += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            mod = n.module or ""
            if n.level:
                parts = pkg.split(".") if pkg else []
                parts = parts[:len(parts) - (n.level - 1)] if n.level > 1 else parts
                mod = ".".join([*parts, mod] if mod else parts)
            if mod:
                out.append(mod)
                out += [f"{mod}.{a.name}" for a in n.names if a.name != "*"]
    return out


def import_closure(repo, roots=B.MODEL_FILES):
    """The model path's files: `roots` and every repo file they import, transitively, with each package's __init__.
    Over-inclusion only makes the check stricter. -> sorted relative paths."""
    repo = pathlib.Path(repo)
    seen, todo = set(), [repo / r for r in roots]
    while todo:
        f = todo.pop()
        rel = f.relative_to(repo).as_posix()
        if rel in seen:
            continue
        seen.add(rel)
        pkg = ".".join(f.relative_to(repo).parent.parts)
        for nm in imported_names(f.read_text(), pkg):
            parts = nm.split(".")
            for k in range(1, len(parts) + 1):
                todo += module_files(".".join(parts[:k]), f.parent, repo)
    return sorted(seen)


def files_refusal(here, main):
    """(Pure.) Why the run commit's model-path files are not origin/main's, or None. here, main: {path: sha256 or None
    (missing)}."""
    if not here:
        return "no model-path file found"
    missing = sorted(p for p in here if here[p] is None)
    if missing:
        return f"missing here: {missing[:5]}"
    gone = sorted(p for p in here if main.get(p) is None)
    if gone:
        return f"not on origin/main {B.MODEL_MAIN_COMMIT[:12]}: {gone[:5]}"
    diff = sorted(p for p in here if here[p] != main[p])
    if diff:
        return f"differ from origin/main {B.MODEL_MAIN_COMMIT[:12]}: {diff[:5]}" + (" ..." if len(diff) > 5 else "")
    return None


def declared_refusal(entry):
    """(Pure.) Why brd-model may not run: origin/board's `board` entry must hold `phase_board_model` with this code's
    recipe and model-data rule (the declaration reviewed before any run)."""
    rec = (entry or {}).get(B.KEY_MODEL)
    if not isinstance(rec, dict):
        return f"{B.BOARD_REF}'s {B.LEDGER_ID} entry has no {B.KEY_MODEL}: the declaration is not pushed"
    d = B.model_declaration()
    for k in ("entry", "model_data"):
        if B.canon(rec.get(k)) != B.canon(d[k]):
            return f"{B.KEY_MODEL}'s {k!r} is not this code's"
    return None


def first_two(plan):
    """(Pure.) The first check's songs: the first built song and the first real song in tag order."""
    songs = plan["songs"]
    out = [next((t for t in sorted(songs) if songs[t]["kind"] == k), None) for k in B.KINDS]
    if None in out:
        raise SystemExit("the first check needs one built and one real song")
    return out


def run_order(plan):
    """(Pure.) The first two, then every other planned song in tag order."""
    a = first_two(plan)
    return a + [t for t in sorted(plan["songs"]) if t not in a]


def song_state(attempts, rec):
    """(Pure.) "done" (run.json exit 0), "failed" (MAX_ATTEMPTS failed attempts: stop, for the orchestrator) or
    "todo"."""
    if rec is not None and rec.get("exit") == 0:
        return "done"
    if sum(1 for a in attempts or [] if a.get("exit") != 0) >= MAX_ATTEMPTS:
        return "failed"
    return "todo"


def window_record(w):
    """(Pure.) The script's window line, as run.json keeps it."""
    return {"chosen_by": w.get("chosen_by"), "start_s": w.get("start_s"), "candidates": w.get("candidates"),
            "part_s": w.get("part_s"), "part_from": w.get("part_from"), "version": w.get("version", "stem"),
            "window": w.get("window")}


def window_refusal(kind, span, w):
    """(Pure.) Why a run's window is not section 2's, or None: a built song's is "given" at 0 s; a real song's is the
    selector's, from "the user", inside the span (10 s) and on the default version."""
    if (w or {}).get("version", "stem") != B.MODEL_VERSION:
        return f"version {(w or {}).get('version')!r}, not {B.MODEL_VERSION!r}"
    s = (w or {}).get("start_s")
    if not isinstance(s, (int, float)):
        return "no window start"
    if kind == "built":
        if w.get("chosen_by") != "given" or abs(s) > 1e-9:
            return f"a built song's window is {w.get('chosen_by')!r} at {s} s, not 'given' at 0 s"
        return None
    if w.get("chosen_by") == "given":
        return "a real song's window was given, not chosen by the selector"
    if [float(x) for x in w.get("part_s") or []] != [float(x) for x in span]:
        return f"the window's part {w.get('part_s')} is not the span {span}"
    if w.get("part_from") != B.MODEL_PART_FROM:
        return f"the part came from {w.get('part_from')!r}, not {B.MODEL_PART_FROM!r}"
    if s < span[0] - 1e-6 or s + B.SONG_SECONDS > span[1] + 1e-6:
        return f"the window {s:.2f}-{s + B.SONG_SECONDS:.2f} s is outside the span {span}"
    return None


def song_check(t, prec, rec, doc, preset_json, window):
    """(Pure apart from `B.time_effects_on`.) One finished song's checks: exit 0, the XML written and read as a whole
    preset, no time effect on, the class as planned (the answers and the pick), and the window. -> {name: why or None}."""
    out = {"exit 0": None if (rec or {}).get("exit") == 0 else f"exit {(rec or {}).get('exit')}",
           "xml written": None if doc else "no model.xml read as a preset"}
    on = B.time_effects_on((doc or {}).get("settings") or {}) if doc else []
    out["no time effect on"] = f"time effects on: {on}" if on else None
    got = (preset_json or {}).get("cls")
    out["class as planned"] = None if got == prec["cls"] else f"the pick's class {got!r}, planned {prec['cls']!r}"
    out["window"] = window_refusal(prec["kind"], prec["span"], window)
    return out


def first_check(plan, results):
    """(Pure.) The first two songs' check. results: {tag: song_check(...)}. -> model/first-check.json's body."""
    tags = first_two(plan)
    rows = {t: results.get(t) or {"run": "not run"} for t in tags}
    bad = {t: {k: v for k, v in r.items() if v} for t, r in rows.items()}
    return {"schema": CHECK_SCHEMA, "songs": tags, "checks": rows, "passes": not any(bad.values()),
            "why": {t: v for t, v in bad.items() if v}, "time": time.strftime("%Y-%m-%d %H:%M:%S")}


def folder_refusal(names, songs, song_dirs):
    """(Pure.) A second run folder or a folder no song planned, or None. names: model/'s directory names; song_dirs:
    {tag: [directory names under model/<tag>/]} (only work/ is a run's)."""
    extra = sorted(n for n in names if n not in songs)
    if extra:
        return f"model/ holds folders no song planned (a second run folder?): {extra}"
    two = {t: sorted(d for d in ds if d != "work") for t, ds in song_dirs.items() if any(d != "work" for d in ds)}
    if two:
        return f"a second run folder for a song: {two}"
    return None


def collect_refusal(plan, recs, docs, preset_jsons, now_data):
    """(Pure apart from `B.time_effects_on`.) Why brd-model's entry may not be written, or None: every planned song
    done (run.json exit 0, the run commit) with its XML read, no time effect on, the class as planned, and the model's
    data unchanged from plan.json through every run's start and end to now."""
    seeds = sorted(k for k in plan["model_data"] if k.startswith("net_"))
    seeds = [k.removeprefix("net_") for k in seeds]
    missing = sorted(t for t in plan["songs"] if (recs.get(t) or {}).get("exit") != 0 or not docs.get(t))
    if missing:
        return f"no finished run or preset for {missing}"
    for t, prec in sorted(plan["songs"].items()):
        r = recs[t]
        if r.get("commit") != plan["commit"]:
            return f"{t}: run at {str(r.get('commit'))[:12]}, not the plan's commit {plan['commit'][:12]}"
        on = B.time_effects_on(docs[t]["settings"])
        if on:
            return f"{t}: time effects on {on}: stop, for the orchestrator (never dropped silently)"
        got = (preset_jsons.get(t) or {}).get("cls")
        if got != prec["cls"]:
            return f"{t}: the pick's class {got!r}, planned {prec['cls']!r}"
        for when in ("model_data", "model_data_end"):
            why = B.model_data_refusal(plan["model_data"], r.get(when), seeds)
            if why:
                return f"{t} ({when}): {why}"
    why = B.model_data_refusal(plan["model_data"], now_data, seeds)
    return f"now: {why}" if why else None


def preset_record(t, xml_sha, doc, amp):
    """presets/<tag>.json: a board preset with brd-now's extra fields (kept and ignored by the board)."""
    return {**B.preset_doc(doc["select"], doc["settings"]), "entry": B.MODEL, "tag": t, "xml": f"{t}.xml",
            "xml_sha256": xml_sha, "amp": amp}


# --- the environment -----------------------------------------------------------------------------------------------------

def git(*a):
    return subprocess.run(["git", "-C", str(PLUGIN_ROOT), *a], capture_output=True)


def blob_sha(commit, rel):
    r = git("show", f"{commit}:{rel}")
    return hashlib.sha256(r.stdout).hexdigest() if r.returncode == 0 else None


def model_files_now(repo=PLUGIN_ROOT):
    """{path: sha256} of the model path's files here, and of the same paths at origin/main's MODEL_MAIN_COMMIT."""
    if git("cat-file", "-e", B.MODEL_MAIN_COMMIT + "^{commit}").returncode:
        git("fetch", "-q", "origin", "main")
    rels = import_closure(repo) + [VERSION_FILE]
    here = {r: (B.file_sha(pathlib.Path(repo) / r) if (pathlib.Path(repo) / r).is_file() else None) for r in rels}
    return here, {r: blob_sha(B.MODEL_MAIN_COMMIT, r) for r in rels}


def frozen_commit():
    """The run commit: HEAD, with no tracked change, pushed to origin/board. -> 40-hex."""
    head = B.head_commit()
    if git("status", "--porcelain", "--untracked-files=no").stdout.strip():
        raise SystemExit("the worktree has tracked changes: runs go from a frozen worktree at a pushed commit")
    git("fetch", "-q", "origin", B.BOARD_BRANCH)
    if git("merge-base", "--is-ancestor", head, B.BOARD_REF).returncode:
        raise SystemExit(f"HEAD {head[:12]} is not on {B.BOARD_REF}: push it first")
    return head


def model_data_now():
    """{key: sha256} of the model's data as the stages read it (`pipeline_fix.out_dir()`; each seed's best net as
    `product_path._adopted` loads it)."""
    from learn import pipeline_fix as P

    d = P.out_dir()
    out = {k: B.file_sha(d / rel) for k, rel in B.MODEL_DATA.items()}
    a = json.loads((d / B.MODEL_DATA["adopted"]).read_text())
    for sd in P.SEEDS:
        rec = json.loads((d / "runs" / f"{a['model']['base']}-{sd}.json").read_text())
        out[B.MODEL_NET.format(seed=sd)] = B.file_sha(d / "runs" / rec["models"]["best"])
    return out


def data_root_refusal(data):
    """The model path reads its data from the default data root only: --data-dir must be it."""
    from learn import pipeline_review as PR

    got = pathlib.Path(data or B.DATA).expanduser().resolve()
    want = pathlib.Path(PR.DATA).expanduser().resolve()
    return None if got == want else f"--data-dir {got} is not {want}, the root the model path's stages read"


def board_ctx(data):
    """The sealed board (its seal on origin/board) with its pending real songs, and each built song file's sha256
    checked against the manifest."""
    why = data_root_refusal(data)
    if why:
        raise SystemExit(why)
    broot = B.board_root(data)
    board = B.load_board(broot)
    ledger = B.require_board_seal(broot)
    man = B.parse_manifest(B.manifest_path(broot, B.board_version(broot)).read_text())
    for s in board["songs"]:
        if s["kind"] == "built" and s["status"] in B.LIVE:
            rel = f"songs/{s['tag']}/{B.SONG_FILES['song']}"
            if B.file_sha(broot / rel) != man.get(rel):
                raise SystemExit(f"{s['tag']}: the song file is not the manifest's")
    full = B.with_pending(board, broot)
    bad = B.board_problems(full)
    if bad:
        raise SystemExit(f"board.json with real.json's pending songs is not valid: {bad[:3]}")
    return broot, full, ledger


def now_sealed(broot, ledger):
    """brd-now's entry checked against its seal on origin/board, its presets, and its run/collect.json."""
    e, sha, docs = B.load_entry(B.NOW, broot)
    why = B.entry_seal_refusal(ledger, e, sha)
    if why:
        raise SystemExit(f"brd-now: {why}")
    raw = {t: json.loads(B.preset_path(B.NOW, t, broot).read_text()) for t in e["presets"]}
    cp = B.entry_dir(B.NOW, broot) / "run" / "collect.json"
    return raw, json.loads(cp.read_text()), B.file_sha(cp)


def require_run_env(data, plan=None):
    """Every guard a run needs (module docstring). -> (broot, board, ledger, commit, files)."""
    broot, board, ledger = board_ctx(data)
    why = declared_refusal(ledger)
    if why:
        raise SystemExit(why)
    commit = frozen_commit()
    here, main = model_files_now()
    why = files_refusal(here, main)
    if why:
        raise SystemExit(f"refused: the model path's files {why}")
    if plan is not None:
        if plan["commit"] != commit:
            raise SystemExit(f"refused: the plan was made at {plan['commit'][:12]}, this worktree is {commit[:12]}")
        if plan["files"] != here:
            raise SystemExit("refused: the model path's files are not plan.json's")
    return broot, board, ledger, commit, here


def xml_doc(path):
    """A model.xml read as a whole preset (`B.preset_from`'s XML branch: `r1_ear.parse_preset`, Morgan's pack). ->
    (board preset, amp)."""
    from packs.loader import load_pack

    from learn import local_objective as LO
    from learn import r1_ear as R1

    sel, ed = R1.parse_preset(pathlib.Path(path), load_pack("morgan"))
    return B.preset_doc(sel, LO.sdict(ed)), X().SELECT_AMP.get(sel)


def read_json(p):
    p = pathlib.Path(p)
    return json.loads(p.read_text()) if p.exists() else None


# --- the commands --------------------------------------------------------------------------------------------------------

def cmd_plan(args):
    """Zero runs: every live song's argv, class and where it came from, the model-path files and the model's data,
    written once to model/plan.json."""
    if plan_path(B.board_root(args.data_dir)).exists():
        raise SystemExit(f"{plan_path(B.board_root(args.data_dir))} exists: the plan is written once")
    broot, board, ledger, commit, files = require_run_env(args.data_dir)
    raw, collect, collect_sha = now_sealed(broot, ledger)
    from learn import pipeline_fix as P

    py, script = X().main_py(), PLUGIN_ROOT / SCRIPT
    songs = {}
    for t in B.live_tags(board, "all"):
        inp = B.entry_inputs(board, t, broot)
        if inp["kind"] == "real" and B.file_sha(inp["song"]) != inp["sha256"]:
            raise SystemExit(f"{t}: the user's file is not source.json's")
        songs[t] = plan_song(inp, now_research(collect, t), raw.get(t), py, script, work_dir(t, broot),
                             xml_path(t, broot))
    data = model_data_now()
    if sorted(data) != B.model_data_keys(P.SEEDS):
        raise SystemExit(f"the model's data keys {sorted(data)} are not {B.model_data_keys(P.SEEDS)}")
    version = json.loads((PLUGIN_ROOT / VERSION_FILE).read_text())["version"]
    if version != B.MODEL_PLUGIN_VERSION:
        raise SystemExit(f"plugin {version}, not {B.MODEL_PLUGIN_VERSION}")
    doc = {"schema": PLAN_SCHEMA, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "commit": commit,
           "main_commit": B.MODEL_MAIN_COMMIT, "plugin_version": version, "recipe": B.MODEL_RECIPE, "files": files,
           "model_data": data, "now_collect_sha256": collect_sha, "first": None, "songs": songs}
    doc["first"] = first_two(doc)
    save_once(plan_path(broot), doc)
    for t in run_order(doc):
        s = songs[t]
        print(f"{t} {s['kind']:5s} class {s['cls']:6s} from {s['cls_from']:28s} research {s['research_cls']}")
    print(f"BOARD-MODEL PLAN DONE: {len(songs)} songs ({sum(s['kind'] == 'built' for s in songs.values())} built); "
          f"first {doc['first']}; {len(files)} model-path files equal origin/main {B.MODEL_MAIN_COMMIT[:12]}; "
          f"plan.json sha256 {B.file_sha(plan_path(broot))}")


def song_results(plan, broot, tags):
    out = {}
    for t in tags:
        rec = read_json(run_json(t, broot))
        doc = xml_doc(xml_path(t, broot))[0] if xml_path(t, broot).exists() else None
        out[t] = song_check(t, plan["songs"][t], rec, doc, read_json(work_dir(t, broot) / "preset.json"),
                            read_json(work_dir(t, broot) / "window.json"))
    return out


def attempt(t, prec, plan, broot, inp, log):
    """One attempt of one song: the guards, the MPS, the script. -> the attempt's record."""
    from learn import pretrain_set as PS
    from learn import trusted_data as T

    if PS.free_gb() < T.DISK_GUARD_GB:
        raise SystemExit(f"DISK GUARD: free disk {PS.free_gb():.1f} GB, under {T.DISK_GUARD_GB:.0f} GB; {t} not run "
                         "(no attempt counted)")
    if inp["kind"] == "real" and B.file_sha(inp["song"]) != prec["song_sha256"]:
        raise SystemExit(f"{t}: the user's file is not the planned one")
    argv = song_argv(inp, prec["cls"], X().main_py(), PLUGIN_ROOT / SCRIPT, work_dir(t, broot), xml_path(t, broot))
    if argv != prec["argv"]:
        raise SystemExit(f"{t}: the argv re-derived now is not plan.json's: refused")
    waited = X().wait_mps(log)
    work_dir(t, broot).mkdir(parents=True, exist_ok=True)
    started = time.strftime("%Y-%m-%d %H:%M:%S")
    rc, sec = X().run_model_preset(argv, song_root(t, broot) / "run.log", env=X().child_env())
    return {"started": started, "ended": time.strftime("%Y-%m-%d %H:%M:%S"), "exit": rc, "seconds": sec,
            "waited_mps_s": waited}


def cmd_run(args):
    """The planned songs, one at a time (module docstring): --first 2 runs the first built and real song, then their
    check; without it, the rest, refused until that check passed."""
    broot = B.board_root(args.data_dir)
    plan = read_json(plan_path(broot))
    if plan is None:
        raise SystemExit("no plan.json: run `plan` first")
    broot, board, _, commit, _ = require_run_env(args.data_dir, plan)
    first = first_two(plan)
    if args.first is not None:
        if args.first != FIRST:
            raise SystemExit(f"--first takes {FIRST} (one built song, one real song)")
        todo = first
    else:
        chk = read_json(check_path(broot))
        if not chk or chk.get("passes") is not True:
            raise SystemExit("refused: the first two songs' check has not passed (`run --first 2`)")
        todo = run_order(plan)
    logs = logs_dir(broot)
    logs.mkdir(parents=True, exist_ok=True)
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    with open(logs / "model-pids.txt", "a") as f:
        f.write(f"{os.getpid()} board_model run{' --first 2' if args.first else ''} {stamp}\n")

    def log(line):
        with open(logs / "model-run.log", "a") as f:
            f.write(line + "\n")
        print(line, flush=True)

    log(f"# run{' --first 2' if args.first else ''} {stamp}: {len(todo)} songs; pid {os.getpid()}; commit {commit[:12]}")
    ran = 0
    for t in todo:
        prec = plan["songs"][t]
        atts = read_json(attempts_path(t, broot)) or []
        state = song_state(atts, read_json(run_json(t, broot)))
        if state == "done":
            continue
        if state == "failed":
            raise SystemExit(f"{t}: failed {MAX_ATTEMPTS} times: stop, for the orchestrator")
        inp = B.entry_inputs(board, t, broot)
        md0 = model_data_now()
        while True:
            a = attempt(t, prec, plan, broot, inp, log)
            atts.append({"n": len(atts) + 1, **a})
            save(attempts_path(t, broot), atts)
            log(f"{t}\t{prec['kind']}\t{a['started']}\t{a['ended']}\texit {a['exit']}\t{a['seconds']:.0f} s\t"
                f"attempt {len(atts)}")
            if a["exit"] == 0:
                break
            if song_state(atts, None) == "failed":
                raise SystemExit(f"{t}: failed {MAX_ATTEMPTS} times (see {song_root(t, broot) / 'run.log'}): stop, for "
                                 "the orchestrator")
        w = read_json(work_dir(t, broot) / "window.json") or {}
        pj = read_json(work_dir(t, broot) / "preset.json") or {}
        save(run_json(t, broot), {"schema": RUN_SCHEMA, "tag": t, "argv": prec["argv"], "exit": 0,
                                  "seconds": a["seconds"], "started": a["started"], "ended": a["ended"],
                                  "attempts": len(atts), "commit": commit, "window": window_record(w),
                                  "cls": pj.get("cls"), "amp": pj.get("amp"), "model_data": md0,
                                  "model_data_end": model_data_now()})
        ran += 1
    if args.first is not None:
        old = read_json(check_path(broot))
        chk = old or first_check(plan, song_results(plan, broot, first))
        if old is None:
            save(check_path(broot), chk)
        print(json.dumps(chk, indent=1))
        if not chk["passes"]:
            raise SystemExit(f"the first two songs' check did not pass: {chk['why']}: stop, for the orchestrator")
        print(f"BOARD-MODEL FIRST CHECK PASSED: {first}")
        return
    print(f"BOARD-MODEL RUN DONE: {ran} songs run now; {len(plan['songs'])} planned")


def cmd_collect(args):
    """Each song's XML read as a whole preset, every refusal checked (module docstring), then brd-model's entry
    (never overwritten) and the three hashes for `phase_board_entry_brd-model`."""
    broot = B.board_root(args.data_dir)
    plan = read_json(plan_path(broot))
    if plan is None:
        raise SystemExit("no plan.json")
    if B.entry_json(B.MODEL, broot).exists() or B.entry_dir(B.MODEL, broot).exists():
        raise SystemExit(f"{B.entry_dir(B.MODEL, broot)} exists: an entry is never overwritten; a rerun is a new name")
    broot, board, _, _, _ = require_run_env(args.data_dir, plan)
    mr = model_root(broot)
    names = [p.name for p in mr.iterdir() if p.is_dir()]
    why = folder_refusal(names, plan["songs"], {n: [d.name for d in (mr / n).iterdir() if d.is_dir()]
                                               for n in names if n in plan["songs"]})
    if why:
        raise SystemExit(f"refused: {why}")
    if sorted(plan["songs"]) != B.live_tags(board, "all"):
        raise SystemExit("refused: the board's live songs are not plan.json's")
    recs, docs, amps, pjs = {}, {}, {}, {}
    for t in plan["songs"]:
        recs[t] = read_json(run_json(t, broot)) or {}
        pjs[t] = read_json(work_dir(t, broot) / "preset.json")
        if xml_path(t, broot).exists():
            docs[t], amps[t] = xml_doc(xml_path(t, broot))
    why = collect_refusal(plan, recs, docs, pjs, model_data_now())
    if why:
        raise SystemExit(f"refused: {why}")
    for t in plan["songs"]:
        if amps[t] != pjs[t].get("amp"):
            raise SystemExit(f"refused: {t}'s XML plays {amps[t]}, the pick was {pjs[t].get('amp')}")
    full = {t: preset_record(t, B.file_sha(xml_path(t, broot)), docs[t], amps[t]) for t in docs}
    e, sha = B.write_entry(B.MODEL, full, ABOUT, plan["commit"], "all", True, board, broot,
                           rebuilds_di=None, xmls={t: xml_path(t, broot) for t in docs})
    plan_sha = B.file_sha(plan_path(broot))
    save_once(collect_path(broot), {
        "time": time.strftime("%Y-%m-%d %H:%M:%S"), "plan_sha256": plan_sha, "presets_sha256": e["presets_sha256"],
        "entry_sha256": sha, "songs": {t: {"kind": plan["songs"][t]["kind"], "cls": plan["songs"][t]["cls"],
                                           "amp": amps[t], "window": recs[t]["window"], "seconds": recs[t]["seconds"],
                                           "attempts": recs[t]["attempts"]} for t in sorted(docs)}})
    for t in sorted(docs):
        w = recs[t]["window"]
        print(f"{t} {plan['songs'][t]['kind']:5s} {plan['songs'][t]['cls']:6s} amp {amps[t]:5s} window "
              f"{w['start_s']:.1f} s ({w['chosen_by']}) {recs[t]['seconds']:.0f} s, attempt(s) {recs[t]['attempts']}")
    print(f"BOARD-MODEL COLLECT DONE: {len(docs)} presets; for the ledger's {B.KEY_ENTRY_MODEL}: presets_sha256 "
          f"{e['presets_sha256']}, sha256 {sha}, plan_sha256 {plan_sha}, commit {plan['commit']}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_model", description=__doc__.split("\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("plan", cmd_plan), ("run", cmd_run), ("collect", cmd_collect)):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        if name == "run":
            p.add_argument("--first", type=int, default=None, help=f"only the first {FIRST} songs, then their check")
        p.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main(sys.argv[1:])
