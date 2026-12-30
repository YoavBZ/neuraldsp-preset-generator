"""brd-dial's entry runner (N2 of the brd-dial next plan, 2026-12-17; its rules sealed in the ledger `board`
`phase_board_dial_growth_end`: RUN_RULE, CONTROL_RULE_RUN, DKS_RUN_RULE, RELEASED_RULE in `learn/board_dial.py`): the
product's own stage (`product_rebuild.do_search`, imported, never copied) on a product folder per song whose
preset.json is the frozen entry's preset, so the dial preset is the search's start, the trim-back's reference, the gate
and the fallback.

    $MAIN -m learn.board_dial_run plan --data-dir ~/ndsp-presets                     # zero renders: plan.json, once
    $MAIN -m learn.board_dial_run prepare --data-dir ~/ndsp-presets                  # zero renders: folders, carriers
    $MAIN -u -m learn.board_dial_run control --data-dir ~/ndsp-presets               # brd-tame's steps on 2 songs
    $MAIN -u -m learn.board_dial_run built --shard k/3 --data-dir ~/ndsp-presets     # DKS: the search, then the score
    $MAIN -m learn.board_dial_run records --data-dir ~/ndsp-presets                  # zero renders: records.json, once
    $MAIN -m learn.board_dial_run summary --data-dir ~/ndsp-presets                  # zero renders: the raw numbers
    ... records.json's sha256 sealed as phase_board_dial_built on origin/main, the audit, then:
    $MAIN -m learn.board_dial_run read --data-dir ~/ndsp-presets                     # zero renders: read.json, once
    $MAIN -u -m learn.board_dial_run released --shard k/3 --data-dir ~/ndsp-presets  # Phase 5: the dial on the 11
    $MAIN -m learn.board_dial_run released-count --data-dir ~/ndsp-presets           # zero renders: released.json

Every step refuses unless origin/main's ledger holds `phase_board_dial_growth_end` equal to `board_dial.growth_end()`
and `phase_board_dial_freeze` equal to the pilot read's freeze.json's sha256, and HEAD is on origin/main with nothing
uncommitted under learn/ or scripts/; every step after `plan` also needs HEAD to be plan.json's commit. Render steps
check the decided render path (`board_tame_run.path_gate`), the stock and model data and each song's stored files
against plan.json, the disk guard (15 GB) and the machine check (no separation beside, a render slot, at most 3 render
servers). Writes go under <data>/board-dial/run/ only, each record once; the stored runs are read only.

**prepare** (zero renders): per song a dial folder (`run/dial/<set>/<tag>/product/`) and, for the two control songs, a
control folder (`run/control/...`), each with the stored window, its preset.json, the stored rebuilt DI and rebuild.json,
then the product's carrier (`product_rebuild.do_carrier`, levelled by the preset's class). With the class used equal to
the stored run's, the carrier must be the stored run's bit-exact, else a coded stop (a class clash is counted beside).
So its place is read as the stored run read it (`carrier_placement.reading_of`; the built sets: ENVELOPE).

**control**: CONTROL_RULE_RUN (the stored search record copied in, zero search renders; brd-tame's steps; the output
byte-equal to the sealed brd-tame preset). Every dial step after it refuses unless control.json passed.

**built** (DKS_RUN_RULE): the dial folder's `do_search`, then both rows through the true DI. **released**: the dial
folder's `do_search` on each of brdu-1's 11 songs; `released-count` counts the songs whose two letters differ by
SAME_SOUND_RULE and says whether a page may be built (at least MIN_DIFF_CARDS).

Standard library at import.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import pathlib
import shutil
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board_dial as D  # noqa: E402  (stdlib at import)
from learn import carrier_placement as CP  # noqa: E402  (stdlib at import)

SCHEMA = {k: f"board-dial-run-{k}-1" for k in ("plan", "prepare", "control", "score", "records", "read",
                                               "released", "count", "stop", "preset")}
RUN_DIR = "run"
BUILT = ("brda-1", "brdd-1")
BUILT_CLS = {"brda-1": "clean", "brdd-1": "crunch"}
KINDS = ("dial", "control")
DIAL_ROW, TAME_ROW = D.DIAL, D.TAME                 # the two rows scored on a built song
TMK_RUNG = "trim-0.05"                              # brd-tame's built preset: board_tame.rung_row(EPS), what 0.7.140 ships
STOPS = ("prepare: a folder's carrier is not the stored run's carrier at the stored class",
         "control: the runner's output is not the sealed brd-tame preset",
         "score: a J0 that is not finite or not positive",
         "a stored or sealed input is not what the plan recorded")
STORED_BUILT = ("window.npz", "window.json", "preset.json", "rebuilt.npy", "search.json")
STORED_RELEASED = ("window.npz", "window.json", "preset.json", "rebuilt.npy", "rebuild.json", "search.json",
                   "search-rerun.json", "carrier.json")
FOLDER_COPY = ("window.npz", "window.json", "rebuilt.npy")


def read(p):
    p = pathlib.Path(p)
    return json.loads(p.read_text()) if p.exists() else None


def file_sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def doc_sha(doc):
    """sha256 of a board preset doc (`board.preset_bytes` of `board.preset_doc(select, settings)`)."""
    from learn import board as B

    return hashlib.sha256(B.preset_bytes(B.preset_doc(int(doc["select"]), doc["settings"]))).hexdigest()


def bare(doc):
    from learn import board as B

    return B.preset_doc(int(doc["select"]), doc["settings"])


# --- the paths and the write guard ----------------------------------------------------------------------------------------

def run_root(data=None):
    return D.root(data) / RUN_DIR


def plan_path(data=None):
    return run_root(data) / "plan.json"


def prepare_path(data=None):
    return run_root(data) / "prepare.json"


def control_path(data=None):
    return run_root(data) / "control.json"


def stop_path(data=None):
    return run_root(data) / "stop.json"


def records_path(data=None):
    return run_root(data) / "records.json"


def read_path(data=None):
    return run_root(data) / "read.json"


def count_path(data=None):
    return run_root(data) / "released.json"


def song_key(s, t):
    return f"{s}/{t}"


def song_dir(kind, s, t, data=None):
    return run_root(data) / kind / s / t


def folder(kind, s, t, data=None):
    """The song's product folder (`product_rebuild.FILES`)."""
    return song_dir(kind, s, t, data) / "product"


def score_path(s, t, data=None):
    return song_dir("dial", s, t, data) / "score.json"


def preset_path(s, t, row, data=None):
    return song_dir("dial", s, t, data) / "presets" / f"{row}.json"


def write_refusal(p, data=None):
    """(Pure on paths.) Writes go under <data>/board-dial/run/ only."""
    try:
        pathlib.Path(p).resolve().relative_to(run_root(data).resolve())
    except ValueError:
        return f"{p} is outside {run_root(data)}: refused"
    return None


def save_once(p, obj, data=None):
    why = write_refusal(p, data)
    if why:
        raise SystemExit(why)
    p = pathlib.Path(p)
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1, ensure_ascii=False, default=float) + "\n")
    tmp.replace(p)
    return p


def save_same(p, doc, data=None):
    """A preset file written once, or left as it is when it already holds the same preset (a resumed run)."""
    p = pathlib.Path(p)
    if p.exists():
        if doc_sha(read(p)) != doc_sha(doc):
            raise SystemExit(f"{p} holds another preset: refused")
        return p
    return save_once(p, doc, data)


def copy_once(src, dst, sha, data=None):
    """A stored file copied into a folder once, its sha256 the plan's (both sides checked)."""
    why = write_refusal(dst, data)
    if why:
        raise SystemExit(why)
    dst = pathlib.Path(dst)
    if not dst.exists():
        if file_sha(src) != sha:
            stop(STOPS[3], f"{src} is not the planned file", data)
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dst)
    if file_sha(dst) != sha:
        stop(STOPS[3], f"{dst} is not the planned file", data)
    return dst


def stop(reason, detail=None, data=None):
    """A coded stop: stop.json (once) and SystemExit; every later step halts."""
    if not stop_path(data).exists():
        save_once(stop_path(data), {"schema": SCHEMA["stop"], "reason": reason, "detail": detail,
                                    "time": time.strftime("%Y-%m-%d %H:%M:%S")}, data)
    raise SystemExit(f"STOP: {reason}: {detail}")


def halt_if_stopped(data=None):
    s = read(stop_path(data))
    if s is not None:
        raise SystemExit(f"stopped earlier: {s['reason']}: {s.get('detail')}")


# --- the frozen entry and the stored runs (read only) ----------------------------------------------------------------------

def freeze_paths(data=None):
    """The pilot read's freeze.json and freeze-pick/ (phase_board_dial_growth_end: the freeze reads the pilot)."""
    from learn import dial_read as R

    rp = R.read_paths(D.PILOT_PART, data)
    return rp["freeze"], rp["fpick"]


def pick_kind(s):
    return "dcl" if s in BUILT else "released"


def dial_source(s, t, data=None):
    """The frozen entry's preset for song t: the freeze pick's product_path pick output (FREEZE_PICK_RULE)."""
    return freeze_paths(data)[1] / f"{pick_kind(s)}-{t}" / "preset.json"


def built_songs(data=None):
    from learn import board_tame_built as TB

    return [[s, t] for s in BUILT for t in TB.set_songs(s, data)]


def released_songs():
    from learn import board_one as O

    out = [[s, t] for s in O.RELEASED_SETS for t in sorted(O.released_songs().get(s, {}))]
    if len(out) != D.RELEASED_N:
        raise SystemExit(f"{len(out)} released songs, not brdu-1's {D.RELEASED_N}")
    return out


def stored_files(s, t, data=None):
    """{name: path} of song t's stored run (read only)."""
    from learn import board_one_check as OC
    from learn import board_tame as T
    from learn import board_tame_built as TB

    if s in BUILT:
        md = TB.model_preset_path(s, t, data).parent
        return {"window.npz": md / "window.npz", "window.json": md / "window.json", "preset.json": md / "preset.json",
                "rebuilt.npy": T.data_root(data) / T.BUILT_SETS[s]["work"] / "di" / f"{t}.npy",
                "search.json": TB.record_path(s, t, data)}
    d = OC.stored_dir(s, t, data)
    return {n: d / n for n in STORED_RELEASED if (d / n).exists()}


def tame_source(s, t, data=None):
    """brd-tame's sealed preset for song t: TMK's trim-0.05 preset (built) or the brd-tame preset brdu-1 heard."""
    from learn import board_tame as T
    from learn import board_tame_built as TB

    if s in BUILT:
        return TB.preset_path(s, t, TMK_RUNG, data)
    return T.root(data) / s / t / "presets" / f"{T.TAME}.json"


def tame_refusal(s, t, sha, entry, records=None, records_sha=None):
    """(Pure.) Why brd-tame's preset file (its sha256 `sha`) is not the sealed one (the review's amendment 9), or None.
    Built: phase_board_tame_trim_records holds records.json's sha256 (`records_sha`) and records.json names this file's
    sha256. Released: phase_board_tame_released(_2)'s Phase 2 records name it."""
    from learn import board_tame as T

    if s in BUILT:
        want = ((entry or {}).get(T.KEY_TRIM_RECORDS) or {}).get("sha256")
        if not want or want != records_sha:
            return f"records.json is not {T.KEY_TRIM_RECORDS}'s"
        got = ((records or {}).get("files") or {}).get(f"{s}/{t}/presets/{TMK_RUNG}.json")
        return None if got == sha else f"{s}/{t}: the {TMK_RUNG} preset is not the sealed one"
    key = T.SONG_SETS[s]["key"]
    seal = (entry or {}).get(key) or {}
    got = ((seal.get("phase2_records") or {}).get(t) or {}).get(f"presets/{T.TAME}.json")
    return None if got == sha else f"{s}/{t}: the brd-tame preset is not {key}'s"


def heard_refusal(s, entry, key_sha, match_sha):
    """(Pure.) A released set's key.json and match.json are the ones brdu-1 sealed (what the user heard), or why not."""
    from learn import board_tame as T

    seal = (entry or {}).get(T.SONG_SETS[s]["key"]) or {}
    if seal.get("key_sha256") != key_sha or seal.get("match_sha256") != match_sha:
        return f"{s}: key.json or match.json is not {T.SONG_SETS[s]['key']}'s"
    return None


def control_songs(built, released, cls_of):
    """(Pure.) CONTROL_RULE_RUN: the first brda-1 song in brd-tame Phase 1's order (clean) and the first released song in
    tag order whose stored class (`cls_of(set, tag)`) is the other class, so both classes are covered by rule."""
    b = next([s, t] for s, t in built if s == "brda-1")
    other = next(c for c in D.CLASSES if c != BUILT_CLS["brda-1"])
    r = next(([s, t] for s, t in sorted(released, key=lambda x: x[1]) if cls_of(s, t) == other), None)
    if r is None:
        raise SystemExit(f"no released song of class {other}: the control cannot cover both classes")
    return [b, r]


# --- the guards --------------------------------------------------------------------------------------------------------------

def freeze_refusal(entry, sha):
    """(Pure.) origin/main's phase_board_dial_freeze holds freeze.json's sha256 (`sha`), or why not."""
    rec = (entry or {}).get(D.KEY_FREEZE)
    if not isinstance(rec, dict) or not rec.get("sha256"):
        return f"origin/main's ledger has no {D.KEY_FREEZE}: seal freeze.json first"
    return None if rec["sha256"] == sha else f"freeze.json is not {D.KEY_FREEZE}'s"


def guard(data=None, entry=None, code=None):
    """The declaration (growth_end), the freeze's and brd-multi's draw's seals (one hash PR, before any board render)
    and the code. -> (entry, head)."""
    from learn import board_multi as M
    from learn import board_tame_run as TR
    from learn import product_parity as PP

    e = PP.main_entry() if entry is None else entry
    if not D.growth_end_state(e):
        raise SystemExit(f"origin/main's ledger has no {D.KEY_GROWTH_END}: the declaration PR merges first")
    fz = freeze_paths(data)[0]
    why = freeze_refusal(e, file_sha(fz) if fz.exists() else "none")
    if why:
        raise SystemExit(why)
    dp = M.draw_path(data)
    why = M.draw_refusal(e, file_sha(dp) if dp.exists() else "none")
    if why:
        raise SystemExit(why)
    on, dirty, head = TR.code_state() if code is None else code
    why = TR.code_refusal(on, dirty)
    if why:
        raise SystemExit(why)
    return e, head


def run_guard(data=None, entry=None, code=None):
    """`guard`, the plan's commit, no earlier stop. -> (entry, plan)."""
    e, head = guard(data, entry, code)
    plan = the_plan(data)
    if plan.get("commit") != head:
        raise SystemExit(f"HEAD {str(head)[:12]} is not plan.json's commit {str(plan.get('commit'))[:12]}")
    halt_if_stopped(data)
    return e, plan


# --- the plan (zero renders) -------------------------------------------------------------------------------------------------

def song_plan(s, t, data, entry, freeze, records, records_sha):
    """One song's plan row: the stored files' sha256, the dial preset (the freeze pick's, checked against freeze.json),
    brd-tame's sealed preset, the stored carrier and class."""
    from learn import board_tame_built as TB

    files = {n: file_sha(p) for n, p in stored_files(s, t, data).items()}
    src = dial_source(s, t, data)
    if not src.exists():
        raise SystemExit(f"{s}/{t}: no freeze pick preset ({src})")
    pick = (freeze.get("picks") or {}).get(f"{pick_kind(s)}-{t}") or {}
    sha = file_sha(src)
    if pick.get("sha256") != sha:
        raise SystemExit(f"{s}/{t}: the freeze pick's preset is not the one freeze.json names")
    dial = read(src)
    tp = tame_source(s, t, data)
    tsha = file_sha(tp)
    why = tame_refusal(s, t, tsha, entry, records, records_sha)
    if why:
        raise SystemExit(why)
    tame = read(tp)
    model = read(stored_files(s, t, data)["preset.json"])
    if s in BUILT:
        sp = read(TB.stored_plan_path(s, data))["songs"][t]
        stored_cls, fold, carrier = BUILT_CLS[s], int(sp["fold"]), read(TB.record_path(s, t, data))["carrier_sha256"]
        stem = sp["stem_sha256"]
    else:
        stored_cls, fold = model["cls"], None
        carrier = read(stored_files(s, t, data)["carrier.json"])["carrier_sha256"]
        stem = None
    return {"set": s, "tag": t, "files": files, "stored_cls": stored_cls, "fold": fold, "stem_sha256": stem,
            "stored_carrier_sha256": carrier,
            "dial": {"amp": dial["amp"], "cls": dial["cls"], "sha256": sha, "select": int(dial["select"])},
            "tame": {"path": str(tp.relative_to(D.data_root(data))), "sha256": tsha, "preset_sha256": doc_sha(tame),
                     "amp": tame.get("amp"), "cls": tame.get("cls"), "fallback": tame.get("fallback")},
            "model": {"amp": model["amp"], "cls": model["cls"], "sha256": files["preset.json"]}}


def plan_doc(data=None, entry=None, head=None, stock=None, path_id=None):
    from learn import board_tame as T
    from learn import board_tame_built as TB
    from learn import product_parity as PP
    from learn import product_stock as S

    fz = freeze_paths(data)[0]
    freeze = read(fz)
    rpath = TB.records_path(data)
    records, rsha = read(rpath), (file_sha(rpath) if rpath.exists() else None)
    built, rel = built_songs(data), released_songs()
    heard = {}
    for s in sorted({x for x, _ in rel}):
        kp, mp = T.root(data) / s / "page" / "key.json", T.root(data) / s / "page" / "match.json"
        why = heard_refusal(s, entry, file_sha(kp), file_sha(mp))
        if why:
            raise SystemExit(why)
        heard[s] = {"key_sha256": file_sha(kp), "match_sha256": file_sha(mp)}
    songs = {song_key(s, t): song_plan(s, t, data, entry, freeze, records, rsha) for s, t in built + rel}
    return {"schema": SCHEMA["plan"], "key": D.KEY_GROWTH_END, "freeze_sha256": file_sha(fz),
            "ship_list": freeze.get("ship_list"), "dcl": (freeze.get("dcl") or {}).get("code"),
            "built": built, "released": rel,
            "control": control_songs(built, rel, lambda s, t: songs[song_key(s, t)]["stored_cls"]), "songs": songs,
            "tmk_records_sha256": rsha, "heard": heard,
            "render_path": PP.wanted_path(entry) if path_id is None else path_id,
            "stock": S.stock_now(data) if stock is None else stock, "commit": head,
            "rules": {"run": D.RUN_RULE, "control": D.CONTROL_RULE_RUN, "dks": D.DKS_RUN_RULE,
                      "released": D.RELEASED_RULE, "same_sound": D.SAME_SOUND_RULE},
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}


def do_plan(data=None, entry=None, code=None):
    entry, head = guard(data, entry, code)
    doc = plan_doc(data, entry, head)
    save_once(plan_path(data), doc, data)
    return doc, file_sha(plan_path(data))


def the_plan(data=None):
    p = read(plan_path(data))
    if p is None:
        raise SystemExit(f"{plan_path(data)}: no plan (`plan` first)")
    return p


# --- the folders (zero renders) ------------------------------------------------------------------------------------------------

def carrier_check(cls_used, stored_cls, got, stored):
    """(Pure.) RUN_RULE's carrier check. -> {"same_class", "same_carrier", "refusal"}: a refusal only when the class
    used is the stored class and the carrier differs (a clash levels by its own class and is counted)."""
    same_cls = cls_used == stored_cls
    same = got is not None and got == stored
    why = None
    if same_cls and not same:
        why = f"the carrier {str(got)[:12]} is not the stored {str(stored)[:12]} at the stored class {stored_cls}"
    return {"same_class": same_cls, "same_carrier": same, "refusal": why}


def built_rebuild_doc(sp, d):
    """rebuild.json for a built song's stored C' DI (OCL's form: the stored fold's pinned net, not rebuilt here)."""
    import numpy as np

    from learn import board_rebuild as RB
    from learn import product_rebuild as PR
    from learn import scratch_search as SS

    fold = int(sp["fold"])
    net = RB.pinned_net(fold)
    if net is None:
        raise SystemExit(f"{sp['tag']}: fold {fold} has no pinned C' net")
    stem = np.asarray(np.load(d / "window.npz")["stem"], np.float64)
    if SS.npy_sha(stem) != sp["stem_sha256"]:
        raise SystemExit(f"{sp['tag']}: the stored window's stem is not the one the stored run rebuilt")
    reeq = {"re_eq_folds_0_1_3": RB.NETS_REAL_REEQ} if fold in RB.NETS_REAL else {}
    return {"schema": PR.SCHEMA_REBUILD, "fold": fold, "net_sha256": net, **reeq, "average_sha256": RB.AVERAGE_SHA,
            "stem_sha256": SS.npy_sha(stem), "recipe": RB.RECIPE_RULE, "fallback": None,
            "di_sha256": file_sha(d / "rebuilt.npy"),
            "source": "the built set's stored October C' rebuild, its fold the stored plan's; not rebuilt here"}


def make_folder(kind, s, t, plan, data=None, carrier=None):
    """A product folder (zero renders), once: the stored window, preset.json (the dial's, or for the control the stored
    brd-model preset), the stored DI and rebuild.json; the control also gets the stored search record(s); then the
    product's carrier. -> {"carrier_sha256", "fallback", "cls", "check"}."""
    from learn import product_rebuild as PR

    sp = plan["songs"][song_key(s, t)]
    files = stored_files(s, t, data)
    d = folder(kind, s, t, data)
    for n in FOLDER_COPY:
        copy_once(files[n], d / n, sp["files"][n], data)
    if kind == "dial":
        copy_once(dial_source(s, t, data), d / "preset.json", sp["dial"]["sha256"], data)
    else:
        copy_once(files["preset.json"], d / "preset.json", sp["files"]["preset.json"], data)
        for n in ("search.json", "search-rerun.json"):
            if n in files:
                copy_once(files[n], d / n, sp["files"][n], data)
    if s in BUILT:
        if not (d / "rebuild.json").exists():
            save_once(d / "rebuild.json", built_rebuild_doc({**sp, "tag": t}, d), data)
    else:
        copy_once(files["rebuild.json"], d / "rebuild.json", sp["files"]["rebuild.json"], data)
    cls = read(d / "preset.json")["cls"]
    stored = read(files["carrier.json"]) if "carrier.json" in files else None
    kw = {"placement": CP.reading_of(stored)} if carrier is None else {}
    cj = (carrier or PR.do_carrier)(d, levelling=PR.LEVELLING[cls], **kw)
    chk = carrier_check(cls, sp["stored_cls"], cj.get("carrier_sha256"), sp["stored_carrier_sha256"])
    return {"carrier_sha256": cj.get("carrier_sha256"), "fallback": cj.get("fallback"), "cls": cls, "check": chk}


def do_prepare(data=None, carrier=None, log=print):
    """Every folder, then prepare.json (once). A carrier off the stored one at the stored class is a coded stop."""
    plan = the_plan(data)
    rows = {}
    for s, t in plan["built"] + plan["released"]:
        rows[f"dial/{s}/{t}"] = make_folder("dial", s, t, plan, data, carrier)
    for s, t in plan["control"]:
        rows[f"control/{s}/{t}"] = make_folder("control", s, t, plan, data, carrier)
    bad = {k: r["check"]["refusal"] for k, r in rows.items() if r["check"]["refusal"]}
    if bad:
        stop(STOPS[0], bad, data)
    clash = sorted(k for k, r in rows.items() if not r["check"]["same_class"])
    doc = {"schema": SCHEMA["prepare"], "plan_sha256": file_sha(plan_path(data)), "folders": rows,
           "class_clash": clash, "renders": 0, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(prepare_path(data), doc, data)
    log(f"PREPARE: {len(rows)} folders; {len(clash)} with the dial's class off the stored class")
    return doc


def prepared(data=None):
    p = read(prepare_path(data))
    if p is None:
        raise SystemExit("no prepare.json (`prepare` first)")
    return p


# --- the stage and the outputs ------------------------------------------------------------------------------------------------

def output_doc(route):
    """(Pure.) The product's output preset from route.json (the p5 parity's form: route.json's select and settings, the
    output level included; the fallback's preset on the model route)."""
    from learn import board as B

    return B.preset_doc(int(route["select"]), route["settings"])


def stage(d, make, lists=None, log=print, search=None):
    """The product's own stage on a folder (`product_rebuild.do_search`; `search` is the tests' seam). -> route.json."""
    from learn import product_rebuild as PR

    return (search or PR.do_search)(d, make=make, lists=lists, log=log)


def control_verdict(rows):
    """(Pure.) CONTROL_RULE_RUN: passes when every row's output equals its sealed brd-tame preset."""
    return bool(rows) and all(r["got"] == r["want"] and r["carrier_same"] for r in rows)


def do_control(data=None, make=None, lists=None, log=print, search=None, entry=None, code=None):
    """CONTROL_RULE_RUN on the two control songs, control.json once; a miss is a coded stop."""
    from learn import board_tame_run as TR

    e, plan = run_guard(data, entry, code)
    if read(control_path(data)) is not None:
        return read(control_path(data))
    prepared(data)
    mk = make or TR.path_gate(plan)
    rows = []
    for s, t in plan["control"]:
        d = folder("control", s, t, data)
        rec = read(d / "search.json")
        cj = read(d / "carrier.json")
        route = stage(d, mk, lists, log, search)
        sp = plan["songs"][song_key(s, t)]
        rows.append({"set": s, "tag": t, "route": route["route"], "reason": route.get("reason"),
                     "got": doc_sha(output_doc(route)), "want": sp["tame"]["preset_sha256"],
                     "carrier_same": rec.get("carrier_sha256") == cj.get("carrier_sha256"),
                     "kept": (route.get("tame") or {}).get("kept"),
                     "renders": int(((route.get("tame") or {}).get("renders")) or 0)})
    ok = control_verdict(rows)
    doc = {"schema": SCHEMA["control"], "ok": ok, "rows": rows, "rule": D.CONTROL_RULE_RUN,
           "renders": sum(r["renders"] for r in rows), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(control_path(data), doc, data)
    if not ok:
        stop(STOPS[1], rows, data)
    log(f"CONTROL: passes on {[(r['set'], r['tag']) for r in rows]}; {doc['renders']} renders")
    return doc


def control_refusal(data=None):
    c = read(control_path(data))
    if c is None or not c.get("ok"):
        return "the control has not passed (`control` first)"
    return None


def song_checks(s, t, plan, data=None):
    """Before a song's renders: the stored files as planned, the stock unchanged, the disk guard, the machine check."""
    from learn import product_parity as PP
    from learn import product_stock as S

    now = {n: file_sha(p) for n, p in stored_files(s, t, data).items()}
    want = plan["songs"][song_key(s, t)]["files"]
    bad = sorted(n for n in set(now) | set(want) if now.get(n) != want.get(n))
    if bad:
        stop(STOPS[3], f"{s}/{t}: {bad}", data)
    why = S.stock_refusal(plan["stock"], S.stock_now(data))
    if why:
        raise SystemExit(why)
    PP.disk_guard()
    PP.machine_check()


def mine(order, shard):
    k, n = shard
    return order[k::n]


# --- DKS on the built songs (renders) -----------------------------------------------------------------------------------------

def score_song(s, t, plan, data=None, make=None, log=print, score_parts=None):
    """DKS_RUN_RULE's rows through the true DI (2 renders a distinct preset), score.json once; the brd-tame row again
    against TMK's stored J0 on half B (SCORE_TOL)."""
    from learn import audibility_measure as AM
    from learn import board_realamp_run as RAR
    from learn import board_tame as T
    from learn import board_tame_built as TB

    out = score_path(s, t, data)
    if out.exists():
        return read(out)
    route = read(folder("dial", s, t, data) / "route.json")
    sp = plan["songs"][song_key(s, t)]
    tame = read(tame_source(s, t, data))
    if file_sha(tame_source(s, t, data)) != sp["tame"]["sha256"]:
        stop(STOPS[3], f"{s}/{t}: brd-tame's preset changed", data)
    docs = {DIAL_ROW: output_doc(route), TAME_ROW: bare(tame)}
    for row, doc in docs.items():
        save_same(preset_path(s, t, row, data), {**doc, "row": row}, data)
    di, judge = TB.scorer(s, t, data) if score_parts is None else score_parts
    by, rows, renders = {}, {}, 0
    for row in (TAME_ROW, DIAL_ROW):
        sha = doc_sha(docs[row])
        if sha not in by:
            y, pre_s = RAR.render_card(di, docs[row], make)
            renders += 2
            j = dict(judge(y))
            if not all(isinstance(v, (int, float)) and math.isfinite(v) and v > 0 for v in j.values()):
                stop(STOPS[2], f"{s}/{t} {row}: {j}", data)
            by[sha] = {"j0": j, "render_sha256": AM.audio_sha(y), "preroll_s": pre_s, "row": row}
        g = by[sha]
        rows[row] = {"preset_sha256": sha, "j0": g["j0"], "render_sha256": g["render_sha256"],
                     "same_as": None if g["row"] == row else g["row"]}
    stored = read(TB.score_path(s, t, data))["rows"][TMK_RUNG]["j0"]
    ln = T.ln_of(rows[TAME_ROW]["j0"]["B"], stored["B"])
    body = {"schema": SCHEMA["score"], "set": s, "tag": t, "cls": BUILT_CLS[s], "rows": rows,
            "control": {"stored": stored, "ln": ln, "ok": abs(ln) <= T.SCORE_TOL},
            "route": {"route": route["route"], "reason": route.get("reason"), "cls": route.get("cls"),
                      "amp": route.get("amp"), "levelling": route.get("levelling"),
                      "sha256": file_sha(folder("dial", s, t, data) / "route.json"),
                      "kept": (route.get("tame") or {}).get("kept")},
            "dial_cls": sp["dial"]["cls"], "dial_amp": sp["dial"]["amp"], "tame_amp": sp["tame"]["amp"],
            "renders": renders, "render_path": make.path() if hasattr(make, "path") else None,
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, body, data)
    log(f"SCORE {s}/{t}: control ln {ln:+.4f}; d {T.ln_of(rows[DIAL_ROW]['j0']['B'], rows[TAME_ROW]['j0']['B']):+.4f}")
    return body


def route_renders(route):
    return int(route.get("renders") or 0) + int(((route.get("tame") or {}).get("renders")) or 0)


def run_song(kind, s, t, plan, data=None, make=None, lists=None, log=print, search=None):
    """One dial folder's stage (renders), route.json once. -> (route, renders this call)."""
    d = folder(kind, s, t, data)
    had = (d / "route.json").exists()
    route = stage(d, make, lists, log, search)
    return route, (0 if had else route_renders(route))


def do_built(plan, shard, data=None, make=None, lists=None, log=print, checks=None, search=None, score_parts=None):
    """DKS's renders on this shard's built songs: the stage, then the score. -> renders."""
    why = control_refusal(data)
    if why:
        raise SystemExit(why)
    total, t0 = 0, time.time()
    for s, t in mine(plan["built"], shard):
        if score_path(s, t, data).exists():
            continue
        halt_if_stopped(data)
        (checks or (lambda: song_checks(s, t, plan, data)))()
        route, n = run_song("dial", s, t, plan, data, make, lists, log, search)
        log(f"STAGE {s}/{t}: {route['route']} ({route.get('reason')}); {n} renders")
        sc = score_song(s, t, plan, data, make, log, score_parts)
        total += n + int(sc["renders"])
        log(f"  shard {shard[0]}/{shard[1]}: {total} renders in {time.time() - t0:.0f} s")
    return total


def do_records(data=None):
    """records.json (once, zero renders): every built song's route, score and presets' sha256, the renders."""
    plan = the_plan(data)
    files, renders, miss = {}, 0, []
    for s, t in plan["built"]:
        sd = song_dir("dial", s, t, data)
        if not score_path(s, t, data).exists():
            miss.append(f"{s}/{t}")
            continue
        for p in sorted([folder("dial", s, t, data) / "route.json", score_path(s, t, data)]
                        + list((sd / "presets").glob("*.json"))):
            files[str(p.relative_to(run_root(data)))] = file_sha(p)
        renders += route_renders(read(folder("dial", s, t, data) / "route.json")) + int(read(score_path(s, t, data))
                                                                                        ["renders"])
    if miss:
        raise SystemExit(f"{len(miss)} built songs not scored yet: {miss[:5]}")
    doc = {"schema": SCHEMA["records"], "plan_sha256": file_sha(plan_path(data)),
           "control_sha256": file_sha(control_path(data)), "files": files, "renders": renders,
           "songs": len(plan["built"]), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(records_path(data), doc, data)
    return doc, file_sha(records_path(data))


def records_checked(data=None):
    """records.json and every file it names, unchanged. -> records.json's body."""
    r = read(records_path(data))
    if r is None:
        raise SystemExit("no records.json (`records` first)")
    bad = [k for k, v in r["files"].items() if file_sha(run_root(data) / k) != v]
    if bad:
        raise SystemExit(f"records changed after records.json: {bad[:5]}")
    return r


def score_rows(plan, data=None):
    """{tag: DKS's per-song row} from the score files (zero renders)."""
    out = {}
    for s, t in plan["built"]:
        sc = read(score_path(s, t, data))
        out[t] = {"set": s, "cls": sc["cls"], "control_ok": sc["control"]["ok"],
                  "j0": {r: v["j0"] for r, v in sc["rows"].items()}, "dial_cls": sc["dial_cls"],
                  "dial_amp": sc["dial_amp"], "tame_amp": sc["tame_amp"], "route": sc["route"]["route"]}
    return out


def dks_read(songs, sessions=None, tq=None):
    """(Pure.) DKS per class (DKS_RUN_RULE): d = ln(J0_B brd-dial / J0_B brd-tame) over the class's songs whose control
    reproduced; `product_stock.interval`; `board_dial.dks_code`; beside: the session-clustered interval, the dropped,
    the class clashes, the dial's fallbacks, the songs on another amp. -> {"classes", "codes", "next"}."""
    from learn import board_tame as T
    from learn import product_stock as S

    out, codes = {}, {}
    for cls in D.CLASSES:
        mine = {t: s for t, s in songs.items() if s["cls"] == cls}
        d = {t: T.ln_of(s["j0"][DIAL_ROW]["B"], s["j0"][TAME_ROW]["B"]) for t, s in sorted(mine.items())
             if s["control_ok"]}
        r = S.interval(list(d.values()), tq)
        codes[cls] = D.dks_code(r)
        out[cls] = {"songs": len(mine), "deciding_songs": len(d), "d": d, "read": r, "code": codes[cls],
                    "by_session": S.cluster_interval(d, sessions or {}, tq) if sessions is not None and d else None,
                    "dropped": sorted(t for t, s in mine.items() if not s["control_ok"]),
                    "class_clash": sorted(t for t, s in mine.items() if s["dial_cls"] != cls),
                    "fallback": sorted(t for t, s in mine.items() if s["route"] != "rebuild"),
                    "other_amp": sorted(t for t, s in mine.items() if s["dial_amp"] != s["tame_amp"])}
    return {"classes": out, "codes": codes, "next": D.dks_next(codes)}


def do_summary(data=None):
    """The raw numbers (zero renders, after records.json; not the read)."""
    records_checked(data)
    return dks_read(score_rows(the_plan(data), data))


def records_refusal(entry, sha):
    """(Pure.) The read waits for phase_board_dial_built to hold records.json's sha256 on origin/main."""
    rec = (entry or {}).get(D.KEY_BUILT)
    if not isinstance(rec, dict) or not rec.get("sha256"):
        return f"origin/main's ledger has no {D.KEY_BUILT}: seal records.json first"
    return None if rec["sha256"] == sha else f"records.json is not {D.KEY_BUILT}'s"


def do_read(data=None, entry=None, sessions=None, tq=None):
    """DKS's read, read.json once (zero renders), after phase_board_dial_built holds records.json's sha256."""
    from learn import product_parity as PP
    from learn import product_stock as S

    e = PP.main_entry() if entry is None else entry
    records_checked(data)
    why = records_refusal(e, file_sha(records_path(data)))
    if why:
        raise SystemExit(why)
    body = dks_read(score_rows(the_plan(data), data), S.sessions_of(data) if sessions is None else sessions, tq)
    doc = {"schema": SCHEMA["read"], "records_sha256": file_sha(records_path(data)), **body,
           "rule": D.DKS_RUN_RULE, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(read_path(data), doc, data)
    return doc, file_sha(read_path(data))


# --- Phase 5: the released songs (renders), and the differing cards (zero renders) ---------------------------------------------

def released_record_path(s, t, data=None):
    return song_dir("dial", s, t, data) / "released.json"


def do_released(plan, shard, data=None, make=None, lists=None, log=print, checks=None, search=None):
    """The dial folder's stage on this shard's released songs, each song's released.json once. -> renders."""
    why = control_refusal(data)
    if why:
        raise SystemExit(why)
    total = 0
    for s, t in mine(plan["released"], shard):
        if released_record_path(s, t, data).exists():
            continue
        halt_if_stopped(data)
        (checks or (lambda: song_checks(s, t, plan, data)))()
        route, n = run_song("dial", s, t, plan, data, make, lists, log, search)
        doc = output_doc(route)
        save_same(preset_path(s, t, DIAL_ROW, data), {**doc, "row": DIAL_ROW}, data)
        tame = read(tame_source(s, t, data))
        if file_sha(tame_source(s, t, data)) != plan["songs"][song_key(s, t)]["tame"]["sha256"]:
            stop(STOPS[3], f"{s}/{t}: brd-tame's preset changed", data)
        save_same(preset_path(s, t, TAME_ROW, data), {**bare(tame), "row": TAME_ROW}, data)
        save_once(released_record_path(s, t, data), {
            "schema": SCHEMA["released"], "set": s, "tag": t, "route": route["route"], "reason": route.get("reason"),
            "dial_sha256": doc_sha(doc), "tame_sha256": doc_sha(tame),
            "same_sound": same_sound(doc, route.get("amp"), tame, tame.get("amp")),
            "same_sound_stored": same_sound_stored(doc, tame),
            "dial": {"amp": route.get("amp"), "cls": route.get("cls")},
            "tame": {"amp": tame.get("amp"), "cls": tame.get("cls")}, "renders": n,
            "route_sha256": file_sha(folder("dial", s, t, data) / "route.json"),
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}, data)
        total += n
        log(f"RELEASED {s}/{t}: {route['route']}; {n} renders")
    return total


def same_sound_stored(a, b):
    """(Pure.) Beside SAME_SOUND_RULE: the stored-value comparison (`board_tame_page.preset_key`, brdu-1's F1)."""
    from learn import board_tame_page as TP

    return TP.preset_key(a) == TP.preset_key(b)


def canon_key(doc, amp, canon=None):
    """(Pure apart from the canonical form.) A preset's key under SAME_SOUND_RULE: amp, select and every setting but the
    output gain after `board_tame_run.canon_of(amp)` (`canon` is the tests' seam)."""
    from learn import board_tame as T

    if canon is None:
        from learn import board_tame_run as TR

        canon = TR.canon_of(amp)
    c = canon(dict(doc["settings"]))
    return json.dumps([amp, int(doc["select"]), sorted((k, v) for k, v in c.items() if k != T.OUTPUT)])


def same_sound(a, amp_a, b, amp_b, canon=None):
    """(Pure apart from the canonical form.) SAME_SOUND_RULE on canonical values: the same amp and select, and identical
    apart from the output gain once inert values are put in the product's canonical form."""
    if amp_a != amp_b or int(a["select"]) != int(b["select"]):
        return False
    return canon_key(a, amp_a, canon) == canon_key(b, amp_b, canon)


def page_refusal(diff_cards):
    """(Pure.) RELEASED_RULE: no page under MIN_DIFF_CARDS differing cards (BRDI-level-thin's reason)."""
    if diff_cards < D.MIN_DIFF_CARDS:
        return (f"{diff_cards} of {D.RELEASED_N} cards differ, under {D.MIN_DIFF_CARDS}: no page "
                f"({D.brdi_reason('BRDI-level-thin', {})})")
    return None


def do_count(data=None):
    """released.json (once, zero renders): per song whether its two letters differ, the count, and whether a page may
    be built."""
    plan = the_plan(data)
    songs, miss = {}, []
    for s, t in plan["released"]:
        r = read(released_record_path(s, t, data))
        if r is None:
            miss.append(f"{s}/{t}")
            continue
        songs[t] = {"set": s, "same_sound": r["same_sound"], "same_sound_stored": r["same_sound_stored"],
                    "route": r["route"], "dial": r["dial"],
                    "tame": r["tame"], "record_sha256": file_sha(released_record_path(s, t, data))}
    if miss:
        raise SystemExit(f"{len(miss)} released songs not run yet: {miss[:5]}")
    n = sum(not v["same_sound"] for v in songs.values())
    stored = sum(not v["same_sound_stored"] for v in songs.values())
    doc = {"schema": SCHEMA["count"], "songs": songs, "diff_cards": n, "diff_cards_stored": stored,
           "inert_only": sorted(t for t, v in songs.items() if v["same_sound"] and not v["same_sound_stored"]),
           "page": page_refusal(n) is None,
           "why": page_refusal(n), "rule": D.SAME_SOUND_RULE, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(count_path(data), doc, data)
    return doc


# --- the command line ---------------------------------------------------------------------------------------------------------

def shard(s):
    a, b = s.split("/")
    return int(a), int(b)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_dial_run", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("plan", "prepare", "control", "built", "records", "summary", "read", "released", "released-count"):
        p = sub.add_parser(c)
        p.add_argument("--data-dir", default=None)
        if c in ("built", "released"):
            p.add_argument("--shard", type=shard, default=(0, 1), help="k/n, at most 3 at once (the render rule)")
    a = ap.parse_args(argv)
    log = lambda m: print(m, flush=True)                                                          # noqa: E731
    if a.cmd == "plan":
        doc, sha = do_plan(a.data_dir)
        print(f"PLAN: {len(doc['songs'])} songs; control {doc['control']}; sha256 {sha}")
    elif a.cmd == "prepare":
        run_guard(a.data_dir)
        do_prepare(a.data_dir, log=log)
    elif a.cmd == "control":
        do_control(a.data_dir, log=log)
    elif a.cmd in ("built", "released"):
        _, plan = run_guard(a.data_dir)
        prepared(a.data_dir)
        from learn import board_tame_run as TR

        t0 = time.time()
        fn = do_built if a.cmd == "built" else do_released
        n = fn(plan, a.shard, a.data_dir, TR.path_gate(plan), log=log)
        log(f"DONE {a.cmd} {a.shard[0]}/{a.shard[1]}: {n} renders, {time.time() - t0:.0f} s")
    elif a.cmd == "records":
        run_guard(a.data_dir)
        doc, sha = do_records(a.data_dir)
        print(f"RECORDS: {len(doc['files'])} files, {doc['renders']} renders; for {D.KEY_BUILT}: sha256 {sha}")
    elif a.cmd == "summary":
        print(json.dumps(do_summary(a.data_dir), indent=1, default=float))
    elif a.cmd == "read":
        doc, sha = do_read(a.data_dir)
        print(json.dumps({"codes": doc["codes"], "next": doc["next"], "sha256": sha}))
    else:
        run_guard(a.data_dir)
        doc = do_count(a.data_dir)
        print(f"RELEASED: {doc['diff_cards']} of {len(doc['songs'])} cards differ; page {doc['page']}")


if __name__ == "__main__":
    main()
