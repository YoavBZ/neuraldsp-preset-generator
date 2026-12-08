"""brd-fx's runner, unit U2 (`docs/board-plan.md`, section "brd-fx"; ledger `board` `phase_board_fx`): Phase 1 in B1's
order. The readability check (FXK) runs first, on brd-model's preset alone; the product's searches run only for the
effects it passes, under their own seal.

Every dev song has two forms: its wet twin (`board_fx_build`) and its dry source song; the 4 out-of-family twins (N3)
are forms too, beside. A form is a product work folder (`product_rebuild`'s files) under <data>/board-fx/dev/run/work/
<form>/. A crunch song's dry form is reused (B2): product-parity-crunch's sealed 0.7.133 folder for that song (its
inputs recomputed equal to the sealed parity plan's, its route the rebuild route), read only, never run again.

    $MAIN -m learn.board_fx_run plan --data-dir D                       # zero renders: the forms, the reuse checks
    $MAIN -u -m learn.board_fx_run separate --data-dir D                # MSST_PY separations, never beside a render
    $TORCH_PY -u -m learn.board_fx_run rebuild --data-dir D             # C' fold 2 (OMP_NUM_THREADS=2), zero renders
    $MAIN -u -m learn.board_fx_run model [--shard k/3] --data-dir D     # brd-model's P0: about 12 renders a form
    $MAIN -m learn.board_fx_run carriers --data-dir D                   # the class's levelling, zero renders
    $MAIN -u -m learn.board_fx_run fxk [--shard k/3] --data-dir D       # FXK: P0 and P0 + each true module, 2 renders each
    $MAIN -m learn.board_fx_run features --data-dir D                   # fx_t0 features and D1's reader, zero renders
    $MAIN -m learn.board_fx_run fxk-outcome --data-dir D                # the cells (FXK_RUN_TABLE): sealed next
    $MAIN -m learn.board_fx_run dev --data-dir D                        # FXK-go only: the search list, sealed next
    $MAIN -u -m learn.board_fx_run search [--shard k/3] --data-dir D    # the product's stage on the sealed list
    $MAIN -u -m learn.board_fx_run fxw --data-dir D                     # FXW: 2 renders a preset (a diagnostic)
    $MAIN -m learn.board_fx_run stop --why TEXT --data-dir D            # a technical stop -> stop.json (to be sealed)

Every stage refuses on a missing or unsealed input with a named reason; none is silent. The product code the stages
call is pinned to 0.7.133's blobs (`pinned_refusal`). Standard library at import.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import subprocess
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_fx as F  # noqa: E402  (stdlib at import)

PRODUCT_COMMIT = "861f819c"              # product 0.7.133 (#682): the stage brd-prod and brd-fx run
PINNED = ("learn/product_rebuild.py", "learn/product_path.py", "learn/product_parity.py", "scripts/model_preset.py",
          "learn/board_search_run.py", "learn/board_rebuild.py", "learn/board_rebuild_run.py")
FORMS = ("wet", "dry", "oof")
RUN_DIR = "run"


# --- folders --------------------------------------------------------------------------------------------------------------------

def run_root(data=None):
    return F.part_root("dev", data) / RUN_DIR


def work(form, data=None):
    return run_root(data) / "work" / form


def reuse_dir(t, data=None):
    """B2: product-parity-crunch's sealed folder for a brdd-1 crunch song."""
    from learn import product_parity_crunch as PPC

    return PPC.work(t, data)


def form_dir(f, data=None):
    """A form's product folder: its own, or the reused one (read only)."""
    return reuse_dir(f["tag"], data) if f.get("reuse") else work(f["form"], data)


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


# --- the pin and the seals ------------------------------------------------------------------------------------------------------

def blob(ref_path, git=None):
    git = git or B.git
    r = git("rev-parse", ref_path)
    return r.stdout.strip() if r.returncode == 0 else None


def pinned_refusal(git=None):
    """Why the product code here is not 0.7.133's (each PINNED file's blob at HEAD's work tree against PRODUCT_COMMIT's),
    or None."""
    git = git or B.git
    bad = []
    for p in PINNED:
        want = blob(f"{PRODUCT_COMMIT}:{p}", git)
        r = git("hash-object", str(PLUGIN_ROOT / p))
        got = r.stdout.strip() if r.returncode == 0 else None
        if not want or want != got:
            bad.append(p)
    return f"the product code differs from {PRODUCT_COMMIT}'s on {bad}: FXK-stopped" if bad else None


def require_pin(git=None):
    """Every stage's first step (the code review's non-binding 1): refuse unless the product code is 0.7.133's."""
    why = pinned_refusal(git)
    if why:
        raise SystemExit(why)


def sealed(path, key, entry=None):
    """A record refused unless its sha256 is origin/main's `key`. -> the record."""
    from learn import product_parity as PP

    path = pathlib.Path(path)
    if not path.exists():
        raise SystemExit(f"{path}: missing")
    why = PP.seal_refusal(PP.main_entry() if entry is None else entry, key, B.file_sha(path))
    if why:
        raise SystemExit(why)
    return json.loads(path.read_text())


# --- the plan (zero renders) ------------------------------------------------------------------------------------------------------

def plan_forms(draw):
    """(Pure.) The forms from the resolved dev draw: per song its wet twin and its dry song, then the out-of-family twins.
    -> [{form, kind of form, tag, cls, effects, reuse, part root}]."""
    out = []
    for s in draw["songs"]:
        base = {"tag": s["tag"], "root": s["root"], "cls": s["cls"], "effects": list(s["effects"]), "kind": s["kind"],
                "level": s["level"]}
        out.append({**base, "form": s["wet"], "of": "wet", "reuse": False})
        out.append({**base, "form": s["tag"], "of": "dry", "reuse": bool(s["cls"] == "crunch" and s.get("reuse"))})
    by = {s["tag"]: s for s in draw["songs"]}
    for o in draw["oof"]:
        s = by[o["tag"]]
        out.append({"tag": o["tag"], "root": s["root"], "cls": o["cls"], "effects": [o["effect"]], "kind": "oof",
                    "level": None, "form": o["oof"], "of": "oof", "reuse": False})
    return out


def reuse_refusal(t, sealed_row, got, route):
    """(Pure.) Why a crunch song's reused folder is not the sealed 0.7.133 run (B2), or None."""
    from learn import product_parity as PP

    if sealed_row is None:
        return f"{t}: not in product-parity-crunch's sealed plan"
    eq = PP.input_equal(sealed_row, got)
    if not all(eq.values()):
        return f"{t}: the reused folder's inputs differ from the sealed plan's: {sorted(k for k, v in eq.items() if not v)}"
    if (route or {}).get("route") != "rebuild":
        return f"{t}: the reused run did not take the rebuild route"
    return None


def song_path(f, data=None):
    """The song.wav a form runs from: the twin's under the dev root, a dry song's in its board root."""
    if f["of"] == "dry":
        return B.song_dir(f["tag"], F.song_root({"root": f["root"]}, data)) / B.SONG_FILES["song"]
    return B.song_dir(f["form"], F.part_root("dev", data)) / B.SONG_FILES["song"]


def make_plan(data=None, entry=None):
    """dev/run/plan.json, once: the forms, each song file's sha256, the reuse checks. -> (plan, sha256)."""
    from learn import board_build as BB
    from learn import board_fx_build as FB
    from learn import product_parity as PP
    from learn import product_parity_crunch as PPC

    entry = PP.main_entry() if entry is None else entry
    draw = FB.sealed_draw(data, entry)
    tail = read(F.part_root("dev", data) / "tail.json")
    if not (tail or {}).get("passes"):
        raise SystemExit("the X tail check has not passed: FXK-stopped")
    forms = plan_forms(draw)
    for f in forms:
        if f["of"] in ("wet", "oof"):
            why = BB.song_files_refusal(f["form"], F.part_root("dev", data))
            if why:
                raise SystemExit(f"twin {why}")
    cplan = PP.sealed_plan(data, entry, src=PPC.CRUNCH) if any(f["reuse"] for f in forms) else {"songs": {}}
    for f in forms:
        if f["reuse"]:
            d = reuse_dir(f["tag"], data)
            why = reuse_refusal(f["tag"], cplan["songs"].get(f["tag"]), PP.file_inputs(f["tag"], data, PPC.CRUNCH),
                                read(d / "route.json"))
            if why:
                raise SystemExit(why)
        f["song_sha256"] = B.file_sha(song_path(f, data))
        if f["reuse"]:                                     # the outcome records no per-song answer: recorded here
            f["reused_answer_sha256"] = PP.product_doc(reuse_dir(f["tag"], data))[1]
    plan = {"schema": F.SCHEMAS["plan"], "forms": forms, "draw_sha256": B.file_sha(F.part_root("dev", data) /
                                                                                   "draw.json"),
            "tail_sha256": B.file_sha(F.part_root("dev", data) / "tail.json"), "render_path": PP.wanted_path(entry),
            "product_commit": PRODUCT_COMMIT, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    p = run_root(data) / "plan.json"
    save_once(p, plan)
    return plan, B.file_sha(p)


def load_plan(data=None):
    p = run_root(data) / "plan.json"
    if not p.exists():
        raise SystemExit(f"{p}: no plan (`plan` first)")
    plan = json.loads(p.read_text())
    if plan["draw_sha256"] != B.file_sha(F.part_root("dev", data) / "draw.json"):
        raise SystemExit("the plan is not about the draw on disk")
    return plan


def own(plan, shard=(0, 1)):
    """The forms run here (not reused), the shard's."""
    k, n = shard
    return [f for i, f in enumerate([f for f in plan["forms"] if not f["reuse"]]) if i % n == k]


# --- the product's stages (separate, rebuild, model, carriers) -----------------------------------------------------------------

def do_separate(plan, data=None, log=print, run=None):
    require_pin()                                          # every stage (review NB 1)
    from learn import board_model as BM
    from learn import board_screen as SC
    from learn import product_parity as PP

    run = run or PP._run
    done = 0
    for f in own(plan):
        d = work(f["form"], data)
        if (d / "window.json").exists():
            continue
        if B.file_sha(song_path(f, data)) != f["song_sha256"]:
            raise SystemExit(f"{f['form']}: song.wav is not the plan's: FXK-stopped")
        d.mkdir(parents=True, exist_ok=True)
        BM.wait_renders(log)
        run([SC.MSST_PY, "-m", "learn.product_path", "separate", song_path(f, data), "--out", d, "--start", "0"], log)
        done += 1
    return done


def do_rebuild(plan, data=None, log=print, rebuild=None):
    require_pin()                                          # every stage (review NB 1)
    from learn import product_rebuild as PR

    rebuild = rebuild or PR.do_rebuild
    out = {}
    for f in own(plan):
        d = work(f["form"], data)
        if not (d / "window.json").exists():
            raise SystemExit(f"{f['form']}: not separated")
        out[f["form"]] = rebuild(d, data)
        log(f"{f['form']}: rebuild {'fallback ' + out[f['form']]['fallback'] if out[f['form']].get('fallback') else 'done'}")
    return out


def do_model(plan, shard=(0, 1), data=None, log=print, run=None):
    """brd-model's preset (P0) on each own form: answers (TORCH_PY, --cls the form's class), the 12 renders through the
    render-path gate (`board_realamp_run model-render`, its child takes its own slot), pick. -> forms done."""
    require_pin()                                          # every stage (review NB 1)
    from learn import board_screen as SC
    from learn import product_parity as PP

    run = run or PP._run
    done = 0
    for f in own(plan, shard):
        d = work(f["form"], data)
        if (d / "preset.json").exists():
            continue
        if not (d / "window.json").exists():
            raise SystemExit(f"{f['form']}: not separated")
        PP.disk_guard()
        if not (d / "answers.json").exists():
            run([SC.TORCH_PY, "-m", "learn.product_path", "answers", d, "--cls", f["cls"]], log)
        if not (d / "renders.json").exists():
            PP.model_check()
            run([sys.executable, "-m", "learn.board_realamp_run", "model-render", d, "--path", plan["render_path"]], log)
        run([SC.TORCH_PY, "-m", "learn.product_path", "pick", d], log)
        done += 1
    return done


def do_carriers(plan, data=None, log=print, carrier=None):
    """Each own form's carrier (the class's levelling, `product_rebuild.LEVELLING`), zero renders. A failed carrier is
    recorded, never raised (the form is dropped from FXK)."""
    require_pin()                                          # every stage (review NB 1)
    from learn import product_rebuild as PR

    carrier = carrier or PR.do_carrier
    out = {}
    for f in own(plan):
        d = work(f["form"], data)
        rb = read(d / "rebuild.json")
        if rb is None:
            raise SystemExit(f"{f['form']}: no rebuild")
        if rb.get("fallback"):
            out[f["form"]] = {"fallback": "rebuild"}
        else:
            out[f["form"]] = carrier(d, levelling=PR.LEVELLING[f["cls"]])
        log(f"{f['form']}: carrier {out[f['form']].get('fallback') or 'done'}")
    return out


def drop_reason(d):
    """(Zero renders.) Why a form is dropped from FXK (the product would ship brd-model's preset: no setter), or None."""
    if read(pathlib.Path(d) / "preset.json") is None:
        return "no brd-model preset"
    rb = read(pathlib.Path(d) / "rebuild.json")
    if rb is None or rb.get("fallback"):
        return "the rebuild fell back"
    cj = read(pathlib.Path(d) / "carrier.json")
    if cj is None or cj.get("fallback") or not cj.get("carrier_sha256"):
        return "the carrier fell back"
    return None


# --- FXK (renders) -------------------------------------------------------------------------------------------------------------------

def render_full(make, x32, doc, pre=0.0, silent=None):
    """One compared render of a board preset through the whole carrier (`board_fx_build.silent_render`: a fresh
    process, one silent prime of the carrier's length, then the carrier at 0 s; phase_board_fx_tail_amend), untrimmed
    (the J0 judge trims), mono. pre must be the one preroll, 0 s."""
    import numpy as np

    from learn import board_fx_build as FB
    from learn import local_objective as LO

    if pre != F.PRE_COMPARE_S:
        raise ValueError(f"every compared render is at {F.PRE_COMPARE_S:g} s of preroll (phase_board_fx_tail_amend)")
    silent = silent or FB.silent_render
    y = np.asarray(silent(make, np.asarray(x32, np.float32), doc["select"], LO.tdict(doc["settings"])), np.float64)
    return np.mean(y, 1) if y.ndim == 2 else y


def module_of(block, e):
    """(Pure.) One effect's true module from a block: its keys alone."""
    return {k: v for k, v in block.items() if k.startswith(e + "/")}


def fxk_docs(p0, f, block):
    """(Pure.) FXK's presets for one form: {"base": P0, e: P0 with e's true module} (an out-of-family form: P0 with
    OOF_MORGAN's module, under its effect)."""
    from learn import board_fx_build as FB

    docs = {"base": B.preset_doc(p0["select"], p0["settings"])}
    for e in f["effects"]:
        mod = FB.oof_morgan(e, block) if f["of"] == "oof" else module_of(block, e)
        st = {**p0["settings"], **mod, F.SECTION_KEY: "true"}
        docs[e] = B.preset_doc(p0["select"], st)
    return docs


def fxk_form(f, d, block, make, pre, judge_of=None, render=None):
    """FXK's renders on one form (2 renders a preset): each `fxk_docs` preset through the form's carrier, J0 against its
    stem blanked outside half A at lag 0. -> {form, j0: {name: value}, shas, renders, preroll}."""
    import numpy as np

    from learn import board_ceil as BCE
    from learn import board_rebuild as RB
    from learn import board_search_run as BSR
    from learn import product_rebuild as PR
    from learn import scratch_search as SS

    d = pathlib.Path(d)
    cj = read(d / "carrier.json")
    x32 = np.load(d / "carrier.npy").astype(np.float32)
    if SS.npy_sha(x32) != cj["carrier_sha256"]:
        raise SystemExit(f"{f['form']}: the carrier is not the one carrier.json names")
    ref = BCE.blank_truth(PR.stem_of(d))
    judge = (judge_of or BSR.j0_judge)(x32, ref, RB.LAG, B.SEARCH_HALF)
    render = render or render_full
    docs = fxk_docs(PR.model_preset(d), f, block)
    j0, shas = {}, {}
    for name, doc in docs.items():
        v, _, sha = judge(render(make, x32, doc, pre))
        j0[name], shas[name] = float(v), sha
    return {"form": f["form"], "of": f["of"], "j0": j0, "shas": shas, "renders": 2 * len(docs), "preroll_s": pre,
            "carrier_sha256": cj["carrier_sha256"], "p0_sha256": PR.preset_sha(docs["base"])}


def blocks_of(draw):
    """{tag: block} from the resolved dev draw (the dry form takes its wet twin's block)."""
    return {s["tag"]: s["block"] for s in draw["songs"]}


def do_fxk(plan, shard=(0, 1), data=None, log=print, make=None, entry=None):
    require_pin()                                          # every stage (review NB 1)
    from learn import board_fx_build as FB
    from learn import product_parity as PP

    draw = FB.sealed_draw(data, entry)
    blocks = blocks_of(draw)
    pre = FB.preroll()
    make = make or PP.gate_for(plan)
    k, n = shard
    renders = 0
    for i, f in enumerate(plan["forms"]):
        if i % n != k:
            continue
        p = run_root(data) / "fxk" / f"{f['form']}.json"
        if p.exists():
            continue
        d = form_dir(f, data)
        why = drop_reason(d)
        if why:
            save_once(p, {"schema": F.SCHEMAS["fxk"], "form": f["form"], "dropped": why, "renders": 0})
            log(f"{f['form']}: dropped ({why})")
            continue
        PP.disk_guard()
        PP.machine_check()
        rec = fxk_form(f, d, blocks[f["tag"]], make, pre)
        save_once(p, {"schema": F.SCHEMAS["fxk"], **rec, "time": time.strftime("%Y-%m-%d %H:%M:%S")})
        renders += rec["renders"]
        log(f"{f['form']} ({f['of']} {f['cls']} {f['kind']}): {rec['renders']} renders; "
            + ", ".join(f"{k_} {v:.3f}" for k_, v in rec["j0"].items()))
    return renders


# --- the features and D1 (zero renders) -----------------------------------------------------------------------------------------------

def half_a(y):
    """The judge's trimmed section's half A of a full-length render, stem or carrier."""
    import numpy as np

    from learn import pretrain_set as PS

    t = np.asarray(y, np.float64)[int(PS.TRIM_S * PS.SR):int((PS.TRIM_S + PS.SEC_S) * PS.SR)]
    return t[PS.half_slices()["A"]]


def truth_half_a(y):
    """Half A of a stored true guitar (already the trimmed section)."""
    import numpy as np

    from learn import pretrain_set as PS

    return np.asarray(y, np.float64)[PS.half_slices()["A"]]


def feature_row(y):
    """fx_t0's features of one recording -> {name: value} (the declared ones and the rest beside)."""
    from learn import fx_t0 as T0

    return dict(zip(T0.FEATURES, (float(v) for v in T0.features(y))))


def form_features(f, d, data=None, feats=None):
    """The features of a form's stem, carrier and true guitar (the wet twin's or the dry song's truth/guitar.npy), read
    on half A like the setter's (the code review's non-binding 2); the stem's and carrier's whole values beside."""
    import numpy as np

    from learn import product_rebuild as PR

    feats = feats or feature_row
    d = pathlib.Path(d)
    out = {}
    if (d / "window.npz").exists():
        stem = PR.stem_of(d)
        out["stem"], out["stem_whole"] = feats(half_a(stem)), feats(stem)
    if (d / "carrier.npy").exists():
        c = np.load(d / "carrier.npy").astype(np.float64)
        out["carrier"], out["carrier_whole"] = feats(half_a(c)), feats(c)
    troot = F.song_root({"root": f["root"]}, data) if f["of"] == "dry" else F.part_root("dev", data)
    tag = f["tag"] if f["of"] == "dry" else f["form"]
    out["truth"] = feats(truth_half_a(np.load(B.truth_dir(tag, troot) / B.TRUTH_FILES["guitar"])))
    out["half"] = "A"
    return out


def d1_read(d, out_dir, cmd_delay=None):
    """D1's delay reader (product_path delay, the shipped defaults) on a form's stem, written under the fx folder
    (`out_dir`/delay.json), never DIR/delay.json: the reader reads copies of window.npz and preset.json. -> the record."""
    import shutil

    from learn import product_path as PPATH

    cmd_delay = cmd_delay or PPATH.cmd_delay
    d, out_dir = pathlib.Path(d), pathlib.Path(out_dir)
    if (out_dir / "delay.json").exists():
        return json.loads((out_dir / "delay.json").read_text())
    out_dir.mkdir(parents=True, exist_ok=True)
    for n in ("window.npz", "preset.json"):
        if not (out_dir / n).exists():
            shutil.copyfile(d / n, out_dir / n)
    before = (d / "delay.json").exists()
    cmd_delay(argparse.Namespace(dir=str(out_dir), mix=None, feedback=None, source=None))
    if (d / "delay.json").exists() != before:
        raise SystemExit(f"{d}: D1 wrote the product folder's delay.json")
    return json.loads((out_dir / "delay.json").read_text())


def do_features(plan, data=None, log=print):
    require_pin()                                          # D1 is the product's reader (review NB 1)
    for f in plan["forms"]:
        p = run_root(data) / "features" / f"{f['form']}.json"
        if p.exists():
            continue
        d = form_dir(f, data)
        rec = {"schema": F.SCHEMAS["features"], "form": f["form"], "features": form_features(f, d, data)}
        if (d / "window.npz").exists() and (d / "preset.json").exists():
            rec["d1"] = d1_read(d, run_root(data) / "d1" / f["form"])
        save_once(p, rec)
        log(f"{f['form']}: features" + (f", D1 {'on' if rec.get('d1', {}).get('on') else 'off'}" if "d1" in rec
                                        else ""))


# --- the FXK outcome (zero renders) ---------------------------------------------------------------------------------------------------

def fxk_songs(plan, fxk, feats):
    """(Pure.) FXK's song rows (`board_fx.fxk_effect_row`'s input) from the plan and the per-form records. A song is
    dropped when either form is. -> (songs, oof rows)."""
    by = {}
    for f in plan["forms"]:
        by.setdefault((f["tag"], f["of"] if f["of"] != "oof" else f"oof-{f['effects'][0]}"), f)
    songs, oof = [], []
    for w in (f for f in plan["forms"] if f["of"] == "wet"):
        d = by[(w["tag"], "dry")]
        rw, rd = fxk.get(w["form"]) or {}, fxk.get(d["form"]) or {}
        dropped = bool(rw.get("dropped") or rd.get("dropped") or not rw or not rd)
        row = {"tag": w["tag"], "cls": w["cls"], "kind": w["kind"], "effects": w["effects"], "dropped": dropped,
               "why": rw.get("dropped") or rd.get("dropped") or (None if rw and rd else "no FXK record")}
        if not dropped:
            row["j0"] = {"wet": rw["j0"], "dry": rd["j0"]}
            row["feat"] = {"wet": feats[w["form"]]["features"], "dry": feats[d["form"]]["features"]}
            if F.j0_bad(row):                               # review binding 3: dropped, counted, never a pass
                row.update({"dropped": True, "why": F.NON_FINITE})
        songs.append(row)
    for f in plan["forms"]:
        if f["of"] != "oof":
            continue
        r, d = fxk.get(f["form"]) or {}, by.get((f["tag"], "dry"))
        rd = fxk.get(d["form"]) if d else None
        e = f["effects"][0]
        row = {"tag": f["tag"], "form": f["form"], "effect": e, "cls": f["cls"]}
        if r.get("j0") and (rd or {}).get("j0"):
            if F.j0_bad({"j0": {"wet": r["j0"], "dry": rd["j0"]}}):
                row["why"] = F.NON_FINITE                    # binding 3: beside only, still never a value
            else:
                row["g_oof"] = math.log(r["j0"][e] / r["j0"]["base"])
        if f["form"] in feats and d and d["form"] in feats:
            fe = F.FEATURE[e]
            row["feature"] = {"name": fe, "oof_stem": feats[f["form"]]["features"]["stem"][fe],
                              "dry_stem": feats[d["form"]]["features"]["stem"][fe]}
        oof.append(row)
    return songs, oof


def do_fxk_outcome(plan, data=None, log=print):
    """fxk-outcome.json, once: FXK's cells (board_fx.fxk_outcome) from the per-form records; a stop.json makes it
    FXK-stopped. Its sha256 goes to the ledger's phase_board_fx_fxk_outcome."""
    rr = run_root(data)
    stop = read(rr / "stop.json")
    fxk = {f["form"]: read(rr / "fxk" / f"{f['form']}.json") for f in plan["forms"]}
    feats = {f["form"]: read(rr / "features" / f"{f['form']}.json") for f in plan["forms"]}
    if not stop:
        miss = sorted(k for k, v in fxk.items() if v is None) + sorted(k for k, v in feats.items() if v is None)
        if miss:
            raise SystemExit(f"FXK or features missing on {miss}")
    songs, oof = fxk_songs(plan, fxk, feats) if not stop else ([], [])
    out = F.fxk_outcome(songs, stop["why"] if stop else None)
    doc = {"schema": F.SCHEMAS["fxk-outcome"], **out, "songs": songs, "oof": oof,
           "d1": {f["form"]: (feats.get(f["form"]) or {}).get("d1", {}).get("on") for f in plan["forms"]},
           "renders": sum(int((v or {}).get("renders") or 0) for v in fxk.values()),
           "plan_sha256": B.file_sha(rr / "plan.json"), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    p = rr / "fxk-outcome.json"
    save_once(p, doc)
    log(f"FXK: {doc['code']}; " + ", ".join(f"{e} {r['code']}" for e, r in (out.get("effects") or {}).items())
        + f"; for the ledger's {F.KEY_FXK_OUT}: sha256 {B.file_sha(p)}")
    return doc


# --- the dev searches (FXK-go only) -----------------------------------------------------------------------------------------------------

def dev_doc(plan, outcome):
    """(Pure.) The search list after FXK-go: every own form of a dev song carrying a passing effect (its wet twin and its
    clean dry song; a crunch dry song is reused, B2). Refuses unless FXK-go."""
    if outcome.get("code") != "FXK-go":
        raise SystemExit(f"FXK is {outcome.get('code')}: no product search (B1)")
    passing = set(outcome["passing"])
    keep = {s["tag"] for s in outcome["songs"] if not s["dropped"] and passing & set(s["effects"])}
    forms = [f for f in plan["forms"] if f["of"] in ("wet", "dry") and f["tag"] in keep]
    return {"schema": F.SCHEMAS["dev"], "passing": sorted(passing), "modes": outcome["modes"],
            "search": [f["form"] for f in forms if not f["reuse"]],
            "reused": [f["form"] for f in forms if f["reuse"]], "songs": sorted(keep)}


def make_dev(plan, data=None, entry=None):
    out = sealed(run_root(data) / "fxk-outcome.json", F.KEY_FXK_OUT, entry)
    doc = {**dev_doc(plan, out), "fxk_outcome_sha256": B.file_sha(run_root(data) / "fxk-outcome.json"),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    p = run_root(data) / "dev.json"
    save_once(p, doc)
    return doc, B.file_sha(p)


def do_search(plan, shard=(0, 1), data=None, log=print, make=None, entry=None, stage=None):
    """The product's stage (`product_rebuild.do_search`, --route auto as shipped) on the sealed list's own forms, under
    the render-path gate. -> renders."""
    require_pin()                                          # every stage (review NB 1)
    from learn import product_parity as PP
    from learn import product_rebuild as PR

    dev = sealed(run_root(data) / "dev.json", F.KEY_DEV, entry)
    stage = stage or PR.do_search
    want = set(dev["search"])
    k, n = shard
    todo = [f for f in plan["forms"] if f["form"] in want]
    total = 0
    for i, f in enumerate(todo):
        if i % n != k:
            continue
        d = work(f["form"], data)
        if read(d / "route.json") is not None:
            continue
        PP.disk_guard()
        PP.machine_check()
        r = stage(d, make=make or PP.gate_for(plan), log=log)
        total += int(r.get("renders") or 0)
        log(f"{f['form']} ({f['of']} {f['cls']}): {r['line']}")
    return total


# --- FXW (renders; a diagnostic) ----------------------------------------------------------------------------------------------------

def fxw_pairs(rows):
    """(Pure.) rows: {tag: {"wet": J0 on half B, "dry": J0}} -> [(tag, ln(wet / dry))] where both are finite."""
    out = []
    for t, r in sorted(rows.items()):
        if r.get("wet") and r.get("dry") and all(math.isfinite(r[k]) and r[k] > 0 for k in ("wet", "dry")):
            out.append((t, math.log(r["wet"] / r["dry"])))
    return out


def do_fxw(plan, data=None, log=print, make=None, entry=None):
    """FXW (board_fx.FXW_RULE): on the songs whose two forms took the rebuild route, the shipped preset of each form
    (board_fx_set.prod_settings) through the song's true DI against the dry true guitar on half B. -> fxw.json."""
    require_pin()                                          # every stage (review NB 1)
    from learn import board_fx_build as FB
    from learn import board_fx_set as FS
    from learn import product_parity as PP

    dev = sealed(run_root(data) / "dev.json", F.KEY_DEV, entry)
    make = make or PP.gate_for(plan)
    rows, tallies, renders = {}, {}, 0
    for t in dev["songs"]:
        w = next(f for f in plan["forms"] if f["tag"] == t and f["of"] == "wet")
        dr = next(f for f in plan["forms"] if f["tag"] == t and f["of"] == "dry")
        rw, rd = read(form_dir(w, data) / "route.json"), read(form_dir(dr, data) / "route.json")
        if (rw or {}).get("route") != "rebuild" or (rd or {}).get("route") != "rebuild":
            continue
        parts = B.song_parts(t, F.song_root({"root": w["root"]}, data))
        rows[t], tallies[t] = {}, {}
        for name, f, r in (("wet", w, rw), ("dry", dr, rd)):
            doc = FS.prod_doc(r, read(form_dir(f, data) / "preset.json"))
            PP.disk_guard()
            PP.machine_check()
            y = FB.render_doc(make, parts["di"], doc, 0.0)
            rows[t][name] = B.judge_truth(parts["truth"], y, parts["di"])[B.HELD_HALF]
            tallies[t][name] = F.tally(doc["settings"], r["amp"])
            renders += 2
        log(f"{t}: FXW wet {rows[t]['wet']:.4f} dry {rows[t]['dry']:.4f}")
    out = F.fxw_outcome(fxw_pairs(rows), tallies)
    doc = {"schema": F.SCHEMAS["fxw"], **out, "rows": rows, "renders": renders,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(run_root(data) / "fxw.json", doc)
    return doc


# --- the command line -------------------------------------------------------------------------------------------------------------

def cmd(a):
    shard = a.shard or (0, 1)
    if a.cmd == "plan":
        plan, sha = make_plan(a.data_dir)
        print(f"plan: {len(plan['forms'])} forms ({sum(1 for f in plan['forms'] if f['reuse'])} reused); sha256 {sha}")
        return
    if a.cmd == "stop":
        p = run_root(a.data_dir) / "stop.json"
        save_once(p, {"schema": F.SCHEMAS["stop"], "why": a.why, "time": time.strftime("%Y-%m-%d %H:%M:%S")})
        print(f"for the ledger's {F.KEY_STOP}: stop.json sha256 {B.file_sha(p)}")
        return
    plan = load_plan(a.data_dir)
    if a.cmd == "separate":
        print(f"separated {do_separate(plan, a.data_dir)}")
    elif a.cmd == "rebuild":
        do_rebuild(plan, a.data_dir)
    elif a.cmd == "model":
        print(f"modelled {do_model(plan, shard, a.data_dir)}")
    elif a.cmd == "carriers":
        do_carriers(plan, a.data_dir)
    elif a.cmd == "fxk":
        print(f"FXK renders {do_fxk(plan, shard, a.data_dir)}")
    elif a.cmd == "features":
        do_features(plan, a.data_dir)
    elif a.cmd == "fxk-outcome":
        do_fxk_outcome(plan, a.data_dir)
    elif a.cmd == "dev":
        doc, sha = make_dev(plan, a.data_dir)
        print(f"dev: {len(doc['search'])} searches, {len(doc['reused'])} reused; for the ledger's {F.KEY_DEV}: {sha}")
    elif a.cmd == "search":
        print(f"search renders {do_search(plan, shard, a.data_dir)}")
    elif a.cmd == "fxw":
        print(f"FXW: {do_fxw(plan, a.data_dir)['code']}")


def main(argv=None):
    from learn import board_build as BB

    ap = argparse.ArgumentParser(prog="learn.board_fx_run", description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=("plan", "separate", "rebuild", "model", "carriers", "fxk", "features",
                                    "fxk-outcome", "dev", "search", "fxw", "stop"))
    ap.add_argument("--data-dir", default=None)
    ap.add_argument("--shard", type=BB.shard, default=None)
    ap.add_argument("--why", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "stop" and not a.why:
        raise SystemExit("stop needs --why")
    cmd(a)


if __name__ == "__main__":
    main()
