"""The any-Mac plan's U3 (2026-12-09; declared in ledger `board` `phase_product_anymac_bundle`, seals later in
`phase_product_anymac_plan` and `_outcome`): the starved run's runner and the candidate lock.

    $MAIN -m learn.product_parity_anymac lock [--data-dir D]                  # the candidate lock from U0's trace (B6)
    $MAIN -m learn.product_parity_anymac stages [--env PY] [--data-dir D]     # zero renders: separate, answers,
                                                                              # rebuild, carrier against the sealed runs
    $MAIN -m learn.product_parity_anymac plan [--data-dir D]                  # zero renders; once: the references
    $MAIN -m learn.product_parity_anymac compare --work TAG=W --xml TAG=X --trace T --home H --plugin P [--data-dir D]
    $MAIN -u -m learn.product_parity_anymac cards [--data-dir D]              # 2 renders a song whose preset differs
    $MAIN -m learn.product_parity_anymac outcome [--data-dir D]               # PCF_TABLE; once
    $TORCH -m learn.product_parity_anymac starved-answers WORK --sealed A     # U1's check, traced, on the CPU

The two songs are U0's (`product_trace.PARITY_SONGS`): one sealed product run per class (clean `product-parity`,
crunch `product-parity-crunch`), whose presets were heard as entries (brda-1, brdd-1). The reference of each is its
sealed work folder, its parity plan, its sealed card and the XML 0.7.133 writes from it (`--write-only` on a copy).
Once the stock swap is adopted (`product_stock.KEY_ADOPTED`), the reference is S5's two runs on these songs and
`plan` refuses until their reader is coded (B4: one stock per run; `stock_now` recorded at plan time and checked at
compare).

`stages` checks the torch and numpy stages in an environment at zero renders, each on the sealed inputs (one stage at
a time, so a difference names its stage): the separation (stem), the answers (answers.json's fields), the rebuild (the
DI) and the carrier, against the sealed run's hashes. With no `--env`, this Mac's three venvs (model_preset's roles):
a self-check. `compare` reads the starved run (U5): the stage hashes and the written XML against the plan, the route
and amp, the trace's leak (B2: `product_trace.leak`) and its reads, where a read classed unclassed, plugin_untracked or
not_portable, or a data-root read the bundle cannot place (`product_bundle.disposition`), stops the run (the U0 code
review's carry-forward). `cards` renders the scratch preset through the true DI as the song's sealed card was rendered
(clean brda-1's card, crunch brdd-1's), only where the preset differs. `outcome` codes `product_trace.PCF_TABLE`.

This runner never calls git and never reads origin/board: seals are read from the plugin tree's tracked ledger. The
records stay under <data>/product-parity-anymac/run/; git gets codes, hashes and counts. Standard library at import.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
import time

from learn import product_stock as PS
from learn import product_trace as PT

KEY_PLAN = "phase_product_anymac_plan"
KEY_OUTCOME = "phase_product_anymac_outcome"
STOCK_ADOPTED_KEY = PS.KEY_ADOPTED                 # the stock swap's adoption (its own key, not named here)
SCHEMA = {k: f"product-anymac-{k}-1" for k in ("plan", "stages", "compare", "cards", "outcome", "lock")}
RUN_DIR = "product-parity-anymac/run"
SONGS = dict(PT.PARITY_SONGS)                     # {cls: tag}
LEVELLING = {"clean": "rule", "crunch": "lufs"}   # `product_rebuild.LEVELLING` (a test holds it)
ANSWER_FIELDS = ("cls", "gain_db", "model_lufs", "answers", "stem_feat")
REF_FILES = ("preset.json", "window.json", "route.json")     # --write-only reads these (U0's references)
SEED_FILES = {"answers": ("window.npz", "window.json"), "di": ("window.npz", "window.json"),
              "carrier": ("window.npz", "window.json", "rebuilt.npy", "rebuild.json")}
STOP_CLASSES = ("unclassed", "plugin_untracked", "not_portable")
CARD_RENDERS = 2
STAGE_ORDER = ("stem", "answers", "di", "carrier")
# B6: the lock starts from the main venv's numpy and scipy, with torch 2.14.0
LOCK_BASE = {"numpy": "2.5.1", "scipy": "1.18.0", "torch": "2.14.0"}
PLUGIN = pathlib.Path(__file__).resolve().parents[1]


def data_root(data=None) -> pathlib.Path:
    return pathlib.Path(data or "~/ndsp-presets").expanduser()


def run_root(data=None) -> pathlib.Path:
    return data_root(data) / RUN_DIR


def file_sha(p) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def read(p):
    p = pathlib.Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def save_once(p, obj):
    p = pathlib.Path(p)
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, default=float) + "\n")
    return obj


def local_entry():
    """The `board` entry of the plugin tree's tracked ledger (no git, no origin/board)."""
    led = json.loads((PLUGIN / "docs" / "dev-test-ledger.json").read_text())
    return next(t for t in led["tests"] if t["test_id"] == "board")


# --- the sealed references ------------------------------------------------------------------------------------------------

def sources():
    """{cls: (parity module, source or None)}: where each song's sealed run lives."""
    from learn import product_parity as PP
    from learn import product_parity_crunch as PC

    return {"clean": (PP, None), "crunch": (PP, PC.CRUNCH)}


def sealed_work(cls, data=None) -> pathlib.Path:
    PP, src = sources()[cls]
    return PP.work(SONGS[cls], data, src)


def song_file(cls, data=None) -> pathlib.Path:
    PP, src = sources()[cls]
    return PP.song_path(SONGS[cls], data, src)


def parity_plan_path(cls, data=None) -> pathlib.Path:
    PP, src = sources()[cls]
    return PP.plan_path(data, src)


def parity_key(cls) -> str:
    PP, src = sources()[cls]
    return (src or PP.CLEAN).key_plan


def cards_path(cls, data=None) -> pathlib.Path:
    PP, src = sources()[cls]
    return PP.root(data, src) / "cards.json"


def stock_reference_refusal(entry) -> str | None:
    """(Pure.) Before the stock swap's adoption the references are the parity runs; after it, S5's two runs on these
    songs, whose reader is coded when `_adopted` is sealed."""
    if isinstance(entry, dict) and entry.get(STOCK_ADOPTED_KEY):
        return (f"the stock is adopted ({STOCK_ADOPTED_KEY}): the references are S5's two runs on the Any-Mac songs; "
                f"code their reader before `plan`")
    return None


def seal_refusal(entry, key, got) -> str | None:
    rec = (entry or {}).get(key)
    if not isinstance(rec, dict) or not rec.get("sha256"):
        return f"the tracked ledger has no {key} sha256"
    return None if rec["sha256"] == got else f"{key}: the file's sha256 {got[:12]} is not the seal {rec['sha256'][:12]}"


def preset_sha(d):
    from learn import product_parity as PP

    return PP.product_doc(pathlib.Path(d))[1]


def card_refusal(card, sealed_preset_sha, render_path) -> str | None:
    """(Pure.) The sealed card must be the sealed product preset's, on the parity plan's render path, with J0 on B."""
    if not isinstance(card, dict):
        return "the sealed product preset has no card"
    if card.get("preset_sha256") != sealed_preset_sha:
        return "the sealed card is not the sealed product preset's"
    if card.get("render_path") != render_path:
        return "the sealed card was rendered on another path"
    if not isinstance(card.get("j0_B"), (int, float)):
        return "the sealed card has no J0 on half B"
    return None


def sealed_hashes(d) -> dict:
    """A work folder's stage hashes for the comparison: `product_trace.stage_hashes` plus the answers' fields."""
    out = PT.stage_hashes(d)
    a = read(pathlib.Path(d) / "answers.json") or {}
    out["answers"] = {k: a.get(k) for k in ANSWER_FIELDS} if a else None
    return out


def route_summary(d) -> dict:
    r = read(pathlib.Path(d) / "route.json") or {}
    return {"route": r.get("route"), "select": r.get("select"), "fallback": r.get("fallback"),
            "answer_sha256": r.get("answer_sha256")}


def reference_xml(work, cls, out_dir, main_py=None, log=print) -> str:
    """The XML 0.7.133 writes from a sealed work folder (`model_preset.py --write-only` on a copy of REF_FILES;
    zero renders). -> its sha256."""
    w = pathlib.Path(out_dir) / f"ref-{cls}"
    w.mkdir(parents=True, exist_ok=True)
    for f in REF_FILES:
        shutil.copy2(pathlib.Path(work) / f, w / f)
    x = pathlib.Path(out_dir) / f"ref-{cls}.xml"
    cmd = [str(main_py or sys.executable), str(PLUGIN / "scripts" / "model_preset.py"), "--work", str(w), "--out",
           str(x), "--write-only", "--force"]
    r = subprocess.run(cmd, cwd=str(PLUGIN), capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"--write-only on {cls}'s sealed folder stopped: {r.stderr[-600:]}")
    log(f"{cls}: reference XML {file_sha(x)[:12]}")
    return file_sha(x)


def make_plan(data=None, entry=None, log=print, main_py=None) -> dict:
    """plan.json, once (zero renders): per song the sealed work folder's stage hashes and answers' fields, its route,
    its parity plan (sha256 against the tracked ledger's seal) and render path, its sealed card, the reference XML; the
    stock record (B4)."""
    entry = local_entry() if entry is None else entry
    why = stock_reference_refusal(entry)
    if why:
        raise SystemExit(why)
    songs = {}
    tmp = run_root(data) / "plan-ref"
    for cls, t in SONGS.items():
        w, pp = sealed_work(cls, data), parity_plan_path(cls, data)
        why = seal_refusal(entry, parity_key(cls), file_sha(pp))
        if why:
            raise SystemExit(why)
        ppl = json.loads(pp.read_text())
        card = ((read(cards_path(cls, data)) or {}).get("songs") or {}).get(t)
        why = card_refusal(card, preset_sha(w), ppl["render_path"])
        if why:
            raise SystemExit(f"{t}: {why}")
        songs[t] = {"cls": cls, "hashes": sealed_hashes(w), "route": route_summary(w),
                    "song_sha256": file_sha(song_file(cls, data)), "parity_plan_sha256": file_sha(pp),
                    "render_path": ppl["render_path"],
                    "card": {k: card.get(k) for k in ("j0_A", "j0_B", "preset_sha256", "alone_sha256")},
                    "reference_xml_sha256": reference_xml(w, cls, tmp, main_py, log)}
    plan = {"schema": SCHEMA["plan"], "songs": songs, "stock": PS.stock_now(data),
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    return save_once(run_root(data) / "plan.json", plan)


def sealed_plan(data=None, entry=None) -> dict:
    """plan.json, refused unless its sha256 is the tracked ledger's `phase_product_anymac_plan`."""
    p = run_root(data) / "plan.json"
    if not p.exists():
        raise SystemExit(f"{p}: no plan (`plan` first)")
    why = seal_refusal(local_entry() if entry is None else entry, KEY_PLAN, file_sha(p))
    if why:
        raise SystemExit(why)
    return json.loads(p.read_text())


# --- stages (zero renders) ----------------------------------------------------------------------------------------------

def interpreters(env_py=None) -> dict:
    """{role: python}: one environment for every role with --env, else model_preset's three."""
    if env_py:
        return dict.fromkeys(("msst", "torch", "main"), str(env_py))
    tools = data_root() / "tools"
    return {"msst": os.environ.get("NDSP_MSST_PY", str(tools / "msst-venv/bin/python")),
            "torch": os.environ.get("NDSP_TORCH_PY", str(tools / "demucs-venv/bin/python")),
            "main": os.environ.get("NDSP_MAIN_PY", sys.executable)}


def stage_cmds(stage, cls, w, song, py, data=None) -> list:
    """(Pure.) One stage's command, as model_preset runs it."""
    if stage == "stem":
        return [py["msst"], "-m", "learn.product_path", "separate", str(song), "--out", str(w), "--start", "0"]
    if stage == "answers":
        return [py["torch"], "-m", "learn.product_path", "answers", str(w), "--cls", cls]
    if stage == "di":
        return [py["torch"], "-m", "learn.product_rebuild", "rebuild", str(w), "--data-dir", str(data_root(data))]
    if stage == "carrier":
        return [py["main"], "-m", "learn.product_trace", "carrier", str(w), "--levelling", LEVELLING[cls]]
    raise SystemExit(f"no stage {stage!r}")


def stage_got(stage, w):
    """(Zero renders.) The stage's output hash in work folder w."""
    if stage == "stem":
        return PT.stage_hashes(w)["stem"]
    if stage == "answers":
        a = read(pathlib.Path(w) / "answers.json")
        return {k: a.get(k) for k in ANSWER_FIELDS} if a else None
    if stage == "di":
        return (read(pathlib.Path(w) / "rebuild.json") or {}).get("di_sha256")
    return (read(pathlib.Path(w) / "carrier.json") or {}).get("carrier_sha256")


def stage_want(stage, h):
    return {"stem": h.get("stem"), "answers": h.get("answers"), "di": h.get("di"), "carrier": h.get("carrier")}[stage]


def env_versions(py) -> dict:
    code = ("import json,importlib.metadata as m\nout={}\nfor d in ('numpy','scipy','torch','soundfile','librosa'):\n"
            "    try: out[d]=m.version(d)\n    except Exception: out[d]=None\nprint(json.dumps(out))")
    r = subprocess.run([str(py), "-c", code], capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else {"error": r.stderr[-200:]}


def first_differing(rows) -> str | None:
    """(Pure.) The first stage, in STAGE_ORDER, whose output differs from the sealed one (None: all equal or unrun)."""
    for s in STAGE_ORDER:
        if (rows.get(s) or {}).get("equal") is False:
            return s
    return None


def do_stages(env_py=None, data=None, log=print, label=None, run=subprocess.run) -> dict:
    """Each stage of each song on the sealed inputs (SEED_FILES copied from the sealed work folder), in a fresh folder
    under run/stages-LABEL/, against the sealed hashes. The separation waits for zero live renders. -> the doc."""
    from learn import board_model as BM

    py = interpreters(env_py)
    label = label or ("env-" + hashlib.sha256(str(env_py).encode()).hexdigest()[:8] if env_py else "this-mac")
    out_dir = run_root(data) / f"stages-{label}"
    doc = {"schema": SCHEMA["stages"], "env": str(env_py) if env_py else "this Mac's three venvs",
           "versions": {r: env_versions(p) for r, p in py.items()}, "songs": {}}
    for cls, t in SONGS.items():
        sw = sealed_work(cls, data)
        want = sealed_hashes(sw)
        rows = {}
        for stage in STAGE_ORDER:
            w = out_dir / t / stage
            if w.exists():
                raise SystemExit(f"{w} exists: a new --label")
            w.mkdir(parents=True)
            for f in SEED_FILES.get(stage, ()):
                shutil.copy2(sw / f, w / f)
            env = {**os.environ, "OMP_NUM_THREADS": "2"} if stage == "di" else None
            if stage == "stem":
                BM.wait_renders(log)
            t0 = time.time()
            r = run(stage_cmds(stage, cls, w, song_file(cls, data), py, data), cwd=str(PLUGIN), env=env)
            got = stage_got(stage, w)
            ok = False if r.returncode else PRC_same(got, stage_want(stage, want))   # a stopped stage differs
            rows[stage] = {"exit": r.returncode, "equal": ok, "seconds": round(time.time() - t0, 1),
                           "got": got if stage != "answers" else (None if got is None else "answers.json fields")}
            log(f"{t} {stage}: exit {r.returncode}, equal {ok}")
        doc["songs"][t] = {"cls": cls, "stages": rows, "first_differing": first_differing(rows)}
    (out_dir / "stages.json").write_text(json.dumps(doc, indent=1, default=float) + "\n")
    return doc


def PRC_same(a, b) -> bool:
    from learn import product_records as PRC

    return PRC.same_json(a, b)


# --- the candidate lock (B6; zero renders) --------------------------------------------------------------------------------

def site_dist_map(site) -> dict:
    """{top-level import folder or module: (distribution, version)} for one site-packages, from its RECORD files."""
    import importlib.metadata as md

    out = {}
    for d in md.distributions(path=[str(site)]):
        name, ver = d.metadata["Name"], d.version
        for f in d.files or ():
            top = str(f).split("/")[0]
            if top.endswith((".dist-info", ".data")) or top in ("..", "bin", "__pycache__"):
                continue
            out.setdefault(top.removesuffix(".py"), (name, ver))
    return out


def lock_from_reports(reports) -> dict:
    """(Reads each venv's metadata.) The distributions U0's traced runs imported, by venv: from every environment and
    cache read under a site-packages folder. -> {dist: {version per site}}."""
    used, sites = {}, {}
    for rep in reports:
        for r in rep["paths"]:
            if r["class"] not in ("environment", "cache"):
                continue
            p = r.get("source") or r["path"]
            if "/site-packages/" not in p:
                continue
            site, rest = p.split("/site-packages/", 1)
            site += "/site-packages"
            top = rest.split("/")[0].removesuffix(".py")
            if top.endswith((".dist-info", ".pth")) or top == "__pycache__":
                continue
            if site not in sites:
                sites[site] = site_dist_map(site)
            name, ver = sites[site].get(top, (None, None))
            if name:
                used.setdefault(name, {})[site] = ver
    return used


def candidate_lock(used, main_site=None) -> dict:
    """(Pure.) B6's candidate: LOCK_BASE's numpy, scipy and torch; every other distribution at the main venv's version
    when the main venv has it, else the one version all venvs agree on, else listed as a conflict to settle."""
    pins, conflicts = dict(LOCK_BASE), {}
    for name, by_site in sorted(used.items()):
        key = name.lower().replace("_", "-")
        if key in pins:
            continue
        vers = sorted(set(by_site.values()))
        if main_site and main_site in by_site:
            pins[key] = by_site[main_site]
        elif len(vers) == 1:
            pins[key] = vers[0]
        else:
            conflicts[key] = vers
    return {"pins": dict(sorted(pins.items())), "conflicts": conflicts}


def do_lock(data=None) -> dict:
    root = data_root(data) / "product-parity-anymac" / "u0"
    reports = [json.loads((root / f"report-{c}.json").read_text()) for c in SONGS]
    used = lock_from_reports(reports)
    main_site = next((s for s in {s for v in used.values() for s in v} if "/.venv/" in s), None)
    lock = candidate_lock(used, main_site)
    doc = {"schema": SCHEMA["lock"], "base": LOCK_BASE, **lock,
           "used": {k: sorted(set(v.values())) for k, v in sorted(used.items())},
           "venvs": len({s for v in used.values() for s in v})}
    p = run_root(data) / "candidate-lock.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doc, indent=1) + "\n")
    return doc


# --- compare (the starved run, U5) --------------------------------------------------------------------------------------

def song_state(plan_row, work, xml) -> dict:
    """(Zero renders.) One song of the starved run against its plan row: hashes_equal (every stage and the answers'
    fields), xml_equal, final, same_amp, fallback_where_searched, and the first differing stage: the pipeline's in
    order, then `write` (the writer or the factory start) when every stage is equal but the written XML is not (the
    PR #699 review's fix 1)."""
    w = pathlib.Path(work)
    got = sealed_hashes(w)
    want = plan_row["hashes"]
    eq = {s: PRC_same(got.get(s), want.get(s)) for s in ("stem", "start", "answers", "di", "carrier", "answer")}
    route = route_summary(w)
    sealed_route = plan_row["route"]
    xml_ok = xml is not None and pathlib.Path(xml).exists()
    xml_equal = xml_ok and file_sha(xml) == plan_row["reference_xml_sha256"]
    first = next((s for s in ("stem", "answers", "start", "di", "carrier", "answer") if not eq[s]), None)
    if first is None and not xml_equal:
        first = "write"
    return {"hashes": got, "equal": eq, "hashes_equal": all(eq.values()),
            "xml_sha256": file_sha(xml) if xml_ok else None, "xml_equal": xml_equal,
            "final": bool(route["route"]) and xml_ok, "route": route,
            "same_amp": route["select"] is not None and route["select"] == sealed_route["select"],
            "fallback_where_searched": sealed_route["route"] == "rebuild" and route["route"] == "model",
            "first_differing": first}


def trace_stops(report, disposition) -> list:
    """(Pure.) The starved run's reads that stop it: a read classed unclassed, plugin_untracked or not_portable (the
    U0 code review's carry-forward), a data-root read the bundle cannot place, or a read of a replaced source that
    exists in the scratch data root (the run is then not starved; the PR #699 review's item 6)."""
    out = []
    for r in report["paths"]:
        if "r" not in r["modes"]:
            continue
        if r["class"] in STOP_CLASSES:
            out.append(f"{r['class']} read")
        elif r["class"] == "data_root":
            exists = r.get("exists") is not False or r.get("source") is not None
            d = disposition(r.get("rel") or "", exists)
            if d is None:
                out.append("a data-root read the bundle cannot place")
            elif d[0] == "replaced" and r.get("exists") is True:
                out.append("a replaced source present in the scratch")
    return sorted(set(out))


def do_compare(plan, works, xmls, trace_dir, scratch_home, plugin, tracked, base_prefixes=(), data=None,
               label="u5") -> dict:
    """compare-LABEL.json, once (zero renders): per song `song_state`; the trace's leak (B2) with the scratch HOME,
    the exported plugin tree, the trace folder and the product environment's base prefixes allowed, this Mac's three
    venvs forbidden; the trace's stops; the stock record against the plan's (B4)."""
    from learn import product_bundle as PB

    why = PS.stock_refusal(plan["stock"], PS.stock_now(data))
    if why:
        raise SystemExit(why)
    log_dir = pathlib.Path(trace_dir) / PT.LOG_DIR
    procs, recs = PT.read_logs(log_dir)
    paths = sorted({r["p"] for r in recs if r.get("k") == "io"})
    spawns = [r for r in recs if r.get("k") == "spawn"]
    real_home = str(pathlib.Path.home())
    allowed = [str(scratch_home), str(plugin), str(trace_dir), *map(str, base_prefixes)]
    tools = data_root(data) / "tools"
    real_venvs = [str(tools / "msst-venv"), str(tools / "demucs-venv"), str(PLUGIN / ".venv")]
    leak = PT.leak(paths, list(procs.values()), real_home, allowed, real_venvs, spawns)
    places = PT.Places(plugin=plugin, data=pathlib.Path(scratch_home) / "ndsp-presets", home=scratch_home,
                       tracked=list(tracked), work=[str(pathlib.Path(w).resolve()) for w in works.values()],
                       trace=[str(pathlib.Path(trace_dir).resolve())],
                       temp=[os.path.realpath(tempfile.gettempdir()), tempfile.gettempdir()])
    rep = PT.report(log_dir, places)
    stops = trace_stops(rep, PB.disposition)
    songs = {t: song_state(plan["songs"][t], works.get(t), xmls.get(t)) if works.get(t) else None
             for t in plan["songs"]}
    doc = {"schema": SCHEMA["compare"], "songs": songs, "leak": leak, "trace_stops": stops,
           "spawns_unseen": len(rep["python_spawns_unseen"]), "temp_read_not_written": len(rep["temp_read_not_written"]),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    return save_once(run_root(data) / f"compare-{label}.json", doc)


def tracked_list(listing) -> list:
    """The tracked files as listed when the export was made (the PR #699 review's item 5): the `git archive` tar's
    regular files (no --prefix), or a text file of paths, one a line. Files made in the tree during setup or the run
    are then untracked. The tar is opened by explicit mode (plain, then gzip), never by `tarfile.is_tarfile`'s probe of
    every compression: that probe imports lzma, which another test may have stubbed (`separator_screen.lzma_stub`)."""
    import tarfile

    p = pathlib.Path(listing)
    for mode in ("r:", "r:gz"):
        try:
            with tarfile.open(p, mode) as tf:
                return sorted(m.name.removeprefix("./") for m in tf.getmembers() if m.isreg())
        except (tarfile.ReadError, OSError, EOFError):
            continue
    return sorted(ln.strip() for ln in p.read_text().splitlines() if ln.strip())


# --- cards (renders: 2 a song whose preset differs) -----------------------------------------------------------------------

def card_ln(j0_b, sealed_b) -> float:
    """(Pure.) ln(J0 scratch / J0 sealed) on half B; NaN when either is missing or not positive."""
    try:
        a, b = float(j0_b), float(sealed_b)
    except (TypeError, ValueError):
        return float("nan")
    return math.log(a / b) if a > 0 and b > 0 else float("nan")


def render_card(cls, t, doc, plan_row, data=None, make=None, render=None) -> dict:
    """One preset through the song's true DI as its sealed card was rendered (2 renders), on the parity plan's render
    path: clean brda-1's card (`board_realamp_run`), crunch brdd-1's (`product_parity_crunch._render_one`)."""
    from learn import product_parity as PP
    from learn import product_parity_crunch as PC

    if cls == "clean":
        from learn import board_realamp_run as RAR

        PP.disk_guard()
        PP.machine_check()
        gate = make or PP.gate_for({"render_path": plan_row["render_path"]})
        parts = RAR.card_parts(t, RAR.root(data))
        y, _ = RAR.render_card(parts["di"], doc, gate)
        j0 = RAR.judge_amp(parts["amp"], y, parts["di"], parts["place"]["lag"])
        return {"j0_A": j0["A"], "j0_B": j0["B"]}
    import numpy as np

    c = PC._render_one({"render_path": plan_row["render_path"]}, t, doc, data, make, render)
    sealed_alone = PC.root(data) / "cards" / f"{t}-alone.npy"
    if file_sha(sealed_alone) != (plan_row.get("card") or {}).get("alone_sha256"):
        raise SystemExit(f"{t}: the sealed card's alone audio is not its recorded sha256")
    return {"j0_A": c["j0"]["A"], "j0_B": c["j0"]["B"],
            "residual_db_sealed": PC.residual_db(c["alone"], np.load(sealed_alone)),
            "residual_db_heard": PC.residual_db(c["alone"], PC.heard_alone(t, data))}


def do_cards(plan, compare, works, data=None, log=print, make=None, render=None) -> dict:
    """cards.json: each song whose preset differs from the sealed one, its scratch preset through the true DI (2
    renders), ln J0 on half B against the sealed card, under a run marker (B4: S5's live check sees it)."""
    from learn import product_parity as PP

    out_p = run_root(data) / "cards.json"
    have = (read(out_p) or {}).get("songs") or {}
    with PS.run_marker("anymac-cards", data):
        for t, row in plan["songs"].items():
            s = compare["songs"].get(t)
            if t in have or s is None or s["equal"].get("answer"):    # equal answer: nothing a card can hear
                continue
            doc, sh = PP.product_doc(pathlib.Path(works[t]))
            if sh is None:
                continue
            c = render_card(row["cls"], t, doc, row, data, make, render)
            sealed = (row.get("card") or {}).get("j0_B")
            have[t] = {**c, "preset_sha256": sh, "sealed_j0_B": sealed, "ln_B": card_ln(c["j0_B"], sealed),
                       "renders": CARD_RENDERS, "render_path": row["render_path"]}
            log(f"{t}: ln J0 B {have[t]['ln_B']:+.4f} against the sealed card")
            out_p.parent.mkdir(parents=True, exist_ok=True)
            out_p.write_text(json.dumps({"schema": SCHEMA["cards"], "songs": have}, indent=1, default=float) + "\n")
    return have


# --- the outcome ------------------------------------------------------------------------------------------------------------

def pcf_state(compare, cards) -> dict:
    """(Pure.) `product_trace.pcf_code`'s state from compare and cards: the leak; stopped when a trace read stops it;
    per song final, hashes and XML equal, ln_B, the route rows. ln_B is 0 only where both the answer and the written
    XML equal the sealed ones; an equal answer with a different XML has no card (a card renders the work records, not
    the XML, so it cannot hear the writer) and codes PCF-differs, its first differing stage `write` (the PR #699
    review's fix 1)."""
    songs = {}
    for t, s in (compare.get("songs") or {}).items():
        if s is None:
            songs[t] = None
            continue
        if s["equal"].get("answer"):
            ln = 0.0 if s["xml_equal"] else None
        else:
            ln = (cards.get(t) or {}).get("ln_B")
        songs[t] = {"final": s["final"], "hashes_equal": s["hashes_equal"], "xml_equal": s["xml_equal"], "ln_B": ln,
                    "fallback_where_searched": s["fallback_where_searched"], "same_amp": s["same_amp"]}
    return {"leak": bool((compare.get("leak") or {}).get("leak")), "stopped": bool(compare.get("trace_stops")),
            "songs": songs}


def do_outcome(plan, data=None, label="u5") -> dict:
    """outcome.json, once (zero renders): the PCF code, the first differing stage per song, the cards' ln beside."""
    compare = read(run_root(data) / f"compare-{label}.json")
    if compare is None:
        raise SystemExit("no compare record (`compare` first)")
    cards = (read(run_root(data) / "cards.json") or {}).get("songs") or {}
    state = pcf_state(compare, cards)
    code = PT.pcf_code(state)
    doc = {"schema": SCHEMA["outcome"], "code": code, "state": state,
           "first_differing": {t: (s or {}).get("first_differing") for t, s in compare["songs"].items()},
           "cards": cards, "null_rule": {"db": PT.NULL_DB, "ln": PT.NULL_LN, "read": "beside only",
                                         "songs": "crunch only: clean's sealed card (product_parity) kept no alone "
                                                  "audio, so clean has no residual"},
           "wording": "every number by the score; PCF-within reads 'equal by the score'; the null rule is crunch's "
                      "only",
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    return save_once(run_root(data) / "outcome.json", doc)


# --- U1's starved answers check (the U1 code review's note 1) --------------------------------------------------------

SOURCE_MARKS = ("/c2/", "goat/", "search-c2", "datasets-set3")   # the hold's and the mic lists' private sources


def starved_answers(work, sealed, data=None, torch_py=None, tmp=None, trace=True, device="cpu", aside=None,
                    portable=True) -> dict:
    """Zero renders: `product_path answers` on a copy of a sealed work folder under a scratch HOME whose data root holds
    only what answers reads (the adopted model, its runs, the input level), the trained-union record, and menu-S.json
    built by `write_menu_s` from the table and the factory folder: no C2 source, no GOAT source.
    Moved here from `product_records` (U1) so the product path's import closure stays free of the board's modules.
    The U1 code review's note 1: the child runs under U0's trace (`product_trace`'s hook) unless `trace` is false, and
    its reads are checked (none under the real HOME outside the scratch, the plugin tree and the interpreters'
    prefixes, by `product_trace.leak`; none of the private sources' paths); on the CPU by default (`DS_DEVICE`), so it
    never competes with an MPS job; afterwards the scratch moves aside to `aside` (default
    <data>/product-parity-anymac/aside/), never deleted. With `portable` (the default) the input level is the
    bundle's copy (`product_bundle.strip_input_lufs`: no stored answers.json path), checked against its pin.
    -> {equal: per answers.json field, c2_records_in_scratch, goat_units_in_scratch, trace, scratch}."""
    import shutil
    import subprocess
    import tempfile

    from learn import pipeline_fix as P
    from learn import product_records as PRC

    root = PRC.data_root(data)
    a = json.loads((P.out_dir(root) / "adopted-model.json").read_text())
    base = a["model"]["base"]
    need = [f"{PRC.PF}/adopted-model.json", f"{PRC.PF}/model-input-lufs.json", PRC.TRAINED_UNION]
    need += [f"{PRC.PF}/runs/{base}-{sd}{x}" for sd in P.SEEDS for x in (".json", "-final.pt")]
    t = pathlib.Path(tempfile.mkdtemp(prefix="anymac-u1-", dir=tmp))
    home = t / "home"
    for rel in need:
        dst = home / "ndsp-presets" / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(root / rel, dst)
    if portable:
        from learn import product_bundle as PB

        dst = home / "ndsp-presets" / PRC.PF / "model-input-lufs.json"
        dst.write_bytes(PB.strip_input_lufs((root / PRC.PF / "model-input-lufs.json").read_bytes()))
        if PRC.sha(dst.read_bytes()) != PB.INPUT_LUFS_PORTABLE:
            raise SystemExit("the portable input level's sha256 is not its pin")
    PRC.write_menu_s(home / "ndsp-presets" / PRC.MENU_S, root / PRC.MENU_TABLE)
    w = t / "work"
    w.mkdir()
    for f in ("window.npz", "window.json"):
        shutil.copy2(pathlib.Path(work) / f, w / f)
    cls = json.loads(pathlib.Path(sealed).read_text())["cls"]
    plugin = pathlib.Path(__file__).resolve().parents[1]
    env = {"HOME": str(home), "PATH": "/usr/bin:/bin"}
    if device:
        env["DS_DEVICE"] = device
    if trace:
        env["PYTHONPATH"] = str(PT.write_hook(t / "trace"))
        env[PT.TRACE_ENV] = str(t / "trace" / PT.LOG_DIR)
    r = subprocess.run([torch_py or sys.executable, "-m", "learn.product_path", "answers", str(w), "--cls", cls],
                       cwd=plugin, env=env, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit(f"answers stopped under the scratch HOME: {r.stderr[-800:]}")
    got = json.loads((w / "answers.json").read_text())
    want = json.loads(pathlib.Path(sealed).read_text())
    keys = ("cls", "gain_db", "model_lufs", "answers", "stem_feat")
    out = {"equal": {k: PRC.same_json(got.get(k), want.get(k)) for k in keys}, "device": device or "the default",
           "input_lufs": "portable" if portable else "live",
           "c2_records_in_scratch": (home / "ndsp-presets" / PRC.PF / "c2" / "records.json").exists(),
           "goat_units_in_scratch": (home / "ndsp-presets" / PRC.PF / "goat" / "units.json").exists()}
    if trace:
        procs, recs = PT.read_logs(t / "trace" / PT.LOG_DIR)
        paths = sorted({x["p"] for x in recs if x.get("k") == "io"})
        prefixes = PT.env_prefixes(procs)
        lk = PT.leak(paths, list(procs.values()), str(pathlib.Path.home()), [str(t), str(plugin), *prefixes], ())
        out["trace"] = {"processes": len(procs), "paths": len(paths), "leak": lk["leak"],
                        "leak_reads": len(lk["reads"]),
                        "source_paths": sorted({m for p in paths for m in SOURCE_MARKS if m in p})}
    dest = pathlib.Path(aside) if aside else root / "product-parity-anymac" / "aside"
    dest.mkdir(parents=True, exist_ok=True)
    out["scratch"] = str(shutil.move(str(t), str(dest / t.name)))
    return out


# --- the declaration (part of `phase_product_anymac_bundle`) ---------------------------------------------------------------

def declaration_u3():
    return {"code": "learn/product_parity_anymac.py",
            "commands": ["lock", "stages [--env PY]", "plan", "compare", "cards", "outcome", "starved-answers"],
            "starved_answers": "U1's check moved here from product_records (which sits in the product path's import "
                               "closure, kept free of the board's modules): traced, on the CPU by default, with the "
                               "bundle's input level; the scratch moves aside, never deleted (the U1 code review's "
                               "note 1)",
            "seals_named": [KEY_PLAN, KEY_OUTCOME],
            "references": "per song its sealed product run (clean product-parity, crunch product-parity-crunch), its "
                          "parity plan (sha256 against the tracked ledger), its sealed card and the XML 0.7.133 "
                          "writes from it (--write-only on a copy, no --name: the starved run passes none either); "
                          "after the stock swap's adoption, S5's two runs "
                          "(plan refuses until their reader is coded)",
            "stages": "zero renders, each stage on the sealed inputs in a fresh folder (separate, answers, rebuild, "
                      "carrier), against the sealed hashes; the first differing stage names the package to pin",
            "compare": "the stage hashes, the answers' fields and the written XML against the plan; route, amp, "
                       "fallback; B2's leak (product_trace.leak); a read classed unclassed, plugin_untracked or "
                       "not_portable, or a data-root read the bundle cannot place, stops (PCF-stopped)",
            "cards": f"{CARD_RENDERS} renders a song whose preset differs, through the true DI as its sealed card was "
                     "rendered, under a run marker (B4); coded, not run",
            "outcome": "product_trace.PCF_TABLE by pcf_code, the cards' ln on half B beside, the null rule beside "
                       "(crunch only: clean's sealed card kept no alone audio)",
            "review_fixes": "PR #699 review: ln 0 only where the answer and the written XML are both equal, an equal "
                            "answer with a different XML codes PCF-differs at stage `write` (fix 1); a read of a "
                            "replaced source present in the scratch stops U5 (item 6); the tracked list is the "
                            "export's git-archive listing (item 5); the factory-name whitelist scoped to the menu "
                            "table (item 4)",
            "lock": "B6: the distributions U0's traced runs imported, at the main venv's version (numpy 2.5.1, "
                    "scipy 1.18.0) with torch 2.14.0; conflicts listed for the product session's lock",
            "no_git": "no git call and no read of the remote board branch: seals from the plugin tree's tracked "
                      "ledger",
            "stock": "B4: stock_now at plan, stock_refusal at compare; cards hold a run marker"}


# --- the command line -------------------------------------------------------------------------------------------------------

def _pairs(xs):
    out = {}
    for x in xs:
        k, v = x.split("=", 1)
        out[SONGS.get(k, k)] = v
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.product_parity_anymac", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    st = sub.add_parser("starved-answers", help="U1's check: product_path answers under a scratch HOME")
    st.add_argument("work")
    st.add_argument("--sealed", required=True, help="the sealed answers.json")
    st.add_argument("--torch-py", default=None)
    st.add_argument("--data-dir", default=None)
    st.add_argument("--device", default="cpu", help="DS_DEVICE for the child (cpu by default: never beside an MPS job)")
    st.add_argument("--no-trace", action="store_true")
    st.add_argument("--aside", default=None, help="where the scratch moves afterwards (never deleted)")
    for c in ("lock", "stages", "plan", "compare", "cards", "outcome"):
        s = sub.add_parser(c)
        s.add_argument("--data-dir", default=None)
        if c == "stages":
            s.add_argument("--env", default=None, help="one interpreter for every role (a candidate environment)")
            s.add_argument("--label", default=None)
        if c in ("compare", "cards"):
            s.add_argument("--work", action="append", default=[], help="CLS=W or TAG=W: the starved run's work folder")
        if c == "compare":
            s.add_argument("--xml", action="append", default=[], help="CLS=X or TAG=X: the preset it wrote")
            s.add_argument("--trace", required=True)
            s.add_argument("--home", required=True, help="the scratch HOME")
            s.add_argument("--plugin", required=True, help="the exported plugin tree")
            s.add_argument("--export-list", required=True,
                           help="the export's git-archive tar (or a text listing): the tracked files at export time")
            s.add_argument("--base-prefix", action="append", default=[])
    a = ap.parse_args(argv)
    if a.cmd == "starved-answers":
        print(json.dumps(starved_answers(a.work, a.sealed, a.data_dir, a.torch_py, trace=not a.no_trace,
                                         device=a.device or None, aside=a.aside), indent=1))
    elif a.cmd == "lock":
        print(json.dumps(do_lock(a.data_dir), indent=1))
    elif a.cmd == "stages":
        d = do_stages(a.env, a.data_dir, label=a.label)
        print(json.dumps({t: s["first_differing"] for t, s in d["songs"].items()}))
    elif a.cmd == "plan":
        make_plan(a.data_dir)
    elif a.cmd == "compare":
        d = do_compare(sealed_plan(a.data_dir), _pairs(a.work), _pairs(a.xml), a.trace, a.home, a.plugin,
                       tracked_list(a.export_list), a.base_prefix, a.data_dir)
        print(json.dumps({"leak": d["leak"]["leak"], "stops": d["trace_stops"]}))
    elif a.cmd == "cards":
        plan = sealed_plan(a.data_dir)
        compare = read(run_root(a.data_dir) / "compare-u5.json")
        do_cards(plan, compare, _pairs(a.work), a.data_dir)
    elif a.cmd == "outcome":
        print(do_outcome(sealed_plan(a.data_dir), a.data_dir)["code"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
