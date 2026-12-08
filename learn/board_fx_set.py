"""brd-fx's setter, unit U3 (`docs/board-plan.md`, section "brd-fx"; the declared rules are `board_fx.SET_RULE`,
`GRID`, `CANDIDATE_RULE`): after the product's stage, set reverb, delay and tremolo from the song, on top of the
product's preset P (brd-prod).

The setter never feeds the product's search (N7): it starts from P as the product writes it (route.json's settings
with `scripts/model_preset.canonical_gate`, or brd-model's preset on a model-route fallback), refuses a P with a time
effect on, and returns P's keys exactly with the set effects' keys changed. Measurement and decision are apart:
`measure_form` renders (each grid point fresh, primed and prerolled through the form's carrier, J0 on half A against the
blanked stem; the direct read's features on half A), `decide` applies thresholds (frozen on dev by `choose_threshold`).

    $MAIN -u -m learn.board_fx_set measure [--shard k/3] --data-dir D     # at most 40 renders a form (dev, after search)
    $MAIN -m learn.board_fx_set thresholds --data-dir D                   # zero renders: the curves and the thresholds
    $MAIN -u -m learn.board_fx_set score --data-dir D                     # the dev score beside (in-sample): 4 a form
    $MAIN -m learn.board_fx_set freeze --data-dir D                       # freeze.json: thresholds + this code's sha256

Standard library at import.
"""

from __future__ import annotations

import argparse
import itertools
import json
import math
import pathlib
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_fx as F  # noqa: E402  (stdlib at import)

NEVER = math.inf                         # a threshold no score reaches: the effect stays off


# --- P: the product's preset (N7) -----------------------------------------------------------------------------------------------

def model_preset_module():
    """The shipped `scripts/model_preset.py` (its canonical_gate and route_refusal, not a copy)."""
    p = str(PLUGIN_ROOT / "scripts")
    if p not in sys.path:
        sys.path.insert(0, p)
    import model_preset as M

    return M


def prod_doc(route, pre):
    """brd-prod's preset for one form, as the product writes it: on the rebuild route route.json's settings with the
    canonical gate (`model_preset.choose_preset`'s path, route_refusal first), else brd-model's preset. Refuses a
    preset with any time effect on (the setter runs after the stage's time_effects check). -> board doc with "amp"."""
    M = model_preset_module()
    if route is None:
        raise SystemExit("no route.json: the product's stage has not run")
    why = M.route_refusal(route, pre)
    if why:
        raise SystemExit(f"route.json: {why}")
    if route["route"] == "rebuild":
        settings, _ = M.canonical_gate(route["settings"], pre["settings"], pre["cls"])
        doc = B.preset_doc(int(route["select"]), settings)
    else:
        doc = B.preset_doc(int(pre["select"]), pre["settings"])
    on = B.time_effects_on(doc["settings"])
    if on:
        raise SystemExit(f"the product's preset has time effects on ({on}): the setter refuses (N7)")
    return {**doc, "amp": pre["amp"]}


# --- candidates, grid, settings (pure) ----------------------------------------------------------------------------------------

def candidates(stem_feats):
    """(Pure.) CANDIDATE_RULE: the delay time and the tremolo rate from the stem's fx_t0 features."""
    return {"delay/delayTime": F.fmt(F.fold(2 ** float(stem_feats["cep_lag"]), *F.DELAY_RANGE_MS)),
            "tremolo/tremoloRate": F.fmt(F.fold(2 ** float(stem_feats["mod_f"]), *F.TREMOLO_RANGE_HZ))}


def grid_points(e):
    """(Pure.) GRID's points for one effect, in a fixed order: [{key: value}]."""
    keys = sorted(F.GRID[e])
    return [dict(zip(keys, vals)) for vals in itertools.product(*(F.GRID[e][k] for k in keys))]


def effect_keys(e, point, cand):
    """(Pure.) One set effect's keys: its switch on, the grid point, its candidate time or rate, FIXED."""
    out = {F.SWITCH[e]: "true", **{k: F.fmt(v) for k, v in point.items()}, **F.FIXED[e]}
    for k, v in cand.items():
        if k.startswith(e + "/"):
            out[k] = v
    return out


def apply(settings, chosen, cand):
    """(Pure.) SET_RULE output: P's settings with each chosen effect's keys ({e: point}); P's key set exactly (a key P
    lacks refuses). -> settings."""
    out = dict(settings)
    for e, point in sorted(chosen.items()):
        for k, v in effect_keys(e, point, cand).items():
            if k not in settings:
                raise SystemExit(f"the setter would add {k}, a key the product's preset lacks")
            out[k] = v
    if chosen:
        if F.SECTION_KEY not in settings:
            raise SystemExit(f"the product's preset lacks {F.SECTION_KEY}")
        out[F.SECTION_KEY] = "true"
    return out


# --- measurement (renders) ---------------------------------------------------------------------------------------------------------

def half_a(y):
    """The judge's trimmed section's half A of a full-length render or stem."""
    import numpy as np

    from learn import pretrain_set as PS

    t = np.asarray(y, np.float64)[int(PS.TRIM_S * PS.SR):int((PS.TRIM_S + PS.SEC_S) * PS.SR)]
    return t[PS.half_slices()["A"]]


def measure_form(p_doc, x32, stem, modes, make, pre, judge, render=None, feats=None):
    """The setter's renders on one form (2 a preset): P once; per loop effect every grid point (gain = the lowest
    ln(J0 point / J0 P), the score -gain, its best point); per direct effect the stem's feature on half A (the score) and
    every grid point's render feature (the point nearest the stem's); with reverb and delay both in loop mode, P with
    both best points once. modes: {effect: "loop" | "direct" | "off"}. -> the record (no decision)."""
    from learn import board_fx_run as RUN

    render = render or RUN.render_full
    feats = feats or RUN.feature_row
    st = p_doc["settings"]
    sf = feats(half_a(stem))
    cand = candidates(sf)
    evals = []

    def ev(name, settings):
        doc = B.preset_doc(p_doc["select"], settings)
        y = render(make, x32, doc, pre)
        v, _, sha = judge(y)
        evals.append({"name": name, "j0": float(v), "sha256": sha})
        return float(v), y

    base, _ = ev("P", st)
    rec = {"base": base, "candidates": cand, "stem_features": {k: sf[k] for k in F.FEATURE.values()}, "effects": {}}
    for e in F.EFFECTS:
        mode = modes.get(e, "off")
        if mode == "off":
            continue
        pts = []
        for i, pt in enumerate(grid_points(e)):
            v, y = ev(f"{e}:{i}", apply(st, {e: pt}, cand))
            row = {"point": pt, "j0": v, "ln": math.log(v / base) if base > 0 and v > 0 else math.inf}
            if mode == "direct":
                row["feature"] = feats(half_a(y))[F.FEATURE[e]]
            pts.append(row)
        if mode == "loop":
            best = min(pts, key=lambda r: r["ln"])
            rec["effects"][e] = {"mode": "loop", "score": -best["ln"], "point": best["point"], "points": pts}
        else:
            s = sf[F.FEATURE[e]]
            best = min(pts, key=lambda r: abs(r["feature"] - s))
            rec["effects"][e] = {"mode": "direct", "score": s, "point": best["point"], "points": pts}
    loops = [e for e, r in rec["effects"].items() if r["mode"] == "loop"]
    if len(loops) == 2:
        v, _ = ev("+".join(loops), apply(st, {e: rec["effects"][e]["point"] for e in loops}, cand))
        rec["combined"] = {"effects": loops, "j0": v, "ln": math.log(v / base) if base > 0 and v > 0 else math.inf}
    rec["evals"] = evals
    rec["renders"] = 2 * len(evals)
    return rec


# --- the decision (pure) -----------------------------------------------------------------------------------------------------------

def decide(rec, thresholds):
    """(Pure.) The effects set on one form from its measurement and the thresholds: each effect on when its score
    reaches its threshold; two loop effects on whose combination is worse than the better single keep the better
    one alone (SET_RULE combine). -> {effect: point}."""
    on = {e: r for e, r in rec["effects"].items()
          if r["score"] is not None and math.isfinite(r["score"]) and r["score"] >= thresholds.get(e, NEVER)}
    loops = sorted(e for e, r in on.items() if r["mode"] == "loop")
    if len(loops) == 2 and rec.get("combined"):
        better = max(loops, key=lambda e: on[e]["score"])
        if rec["combined"]["ln"] > -on[better]["score"]:
            on = {e: r for e, r in on.items() if e == better or r["mode"] != "loop"}
    return {e: r["point"] for e, r in on.items()}


def choose_threshold(scores, truths):
    """(Pure.) SET_RULE thresholds: over the candidate thresholds (each score, and NEVER), the one that maximises
    true-ons minus false-ons; ties to the higher (fewer false-ons). -> (threshold, curve [{t, tp, fp, net}])."""
    if len(scores) != len(truths):
        raise ValueError("one truth a score")
    pts = sorted({float(s) for s in scores if s is not None and math.isfinite(s)}) + [NEVER]
    curve = []
    for t in pts:
        on = [s is not None and math.isfinite(s) and s >= t for s in scores]
        tp = sum(1 for o, y in zip(on, truths) if o and y)
        fp = sum(1 for o, y in zip(on, truths) if o and not y)
        curve.append({"t": t, "tp": tp, "fp": fp, "net": tp - fp})
    best = max(curve, key=lambda c: (c["net"], c["t"]))
    return best["t"], curve


# --- the dev stages ----------------------------------------------------------------------------------------------------------------

def set_root(data=None):
    from learn import board_fx_run as RUN

    return RUN.run_root(data) / "set"


def dev_forms(plan, dev):
    """The forms the setter measures on dev: the wet and dry forms of dev.json's songs (searched or reused)."""
    want = set(dev["search"]) | set(dev["reused"])
    return [f for f in plan["forms"] if f["form"] in want]


def do_measure(plan, shard=(0, 1), data=None, log=print, make=None, entry=None):
    import numpy as np

    from learn import board_ceil as BCE
    from learn import board_fx_build as FB
    from learn import board_fx_run as RUN
    from learn import board_rebuild as RB
    from learn import board_search_run as BSR
    from learn import product_parity as PP
    from learn import product_rebuild as PR

    why = RUN.pinned_refusal()
    if why:
        raise SystemExit(why)
    dev = RUN.sealed(RUN.run_root(data) / "dev.json", F.KEY_DEV, entry)
    make = make or PP.gate_for(plan)
    pre = FB.preroll()
    k, n = shard
    renders = 0
    for i, f in enumerate(dev_forms(plan, dev)):
        if i % n != k:
            continue
        p = set_root(data) / "measure" / f"{f['form']}.json"
        if p.exists():
            continue
        d = RUN.form_dir(f, data)
        route = RUN.read(d / "route.json")
        rec = {"form": f["form"], "route": (route or {}).get("route"), "reason": (route or {}).get("reason")}
        if RUN.drop_reason(d) or route is None:
            rec.update({"dropped": RUN.drop_reason(d) or "no route.json", "renders": 0})
        else:
            p_doc = prod_doc(route, PR.model_preset(d))
            x32 = np.load(d / "carrier.npy").astype(np.float32)
            stem = PR.stem_of(d)
            judge = BSR.j0_judge(x32, BCE.blank_truth(stem), RB.LAG, B.SEARCH_HALF)
            PP.disk_guard()
            PP.machine_check()
            rec.update(measure_form(p_doc, x32, stem, dev["modes"], make, pre, judge))
            rec["p_sha256"] = PR.preset_sha(B.preset_doc(p_doc["select"], p_doc["settings"]))
            renders += rec["renders"]
        RUN.save_once(p, {"schema": F.SCHEMAS["set"], **rec, "time": time.strftime("%Y-%m-%d %H:%M:%S")})
        scores = ", ".join(f"{e} {r['score']:.3f}" for e, r in (rec.get("effects") or {}).items())
        log(f"{f['form']}: {rec.get('dropped') or scores}")
    return renders


def thresholds_doc(plan, recs):
    """(Pure.) Per effect in a loop or direct mode: its threshold and curve over the dev forms measured (truth: the
    form's truth has the effect on, i.e. a wet form whose kind carries it)."""
    by = {f["form"]: f for f in plan["forms"]}
    out = {}
    effects = sorted({e for r in recs.values() for e in (r.get("effects") or {})})
    for e in effects:
        rows = [(r["effects"][e]["score"], by[k]["of"] == "wet" and e in by[k]["effects"])
                for k, r in sorted(recs.items()) if e in (r.get("effects") or {})]
        t, curve = choose_threshold([s for s, _ in rows], [y for _, y in rows])
        out[e] = {"threshold": t, "curve": curve, "forms": len(rows), "true": sum(1 for _, y in rows if y)}
    return out


def score_pairs(rows):
    """(Pure.) rows: [{form, set: [effects], fx: J0, prod: J0}] -> {effect: [(form, ln(fx / prod))]} over the forms
    where the setter set that effect."""
    out = {}
    for r in rows:
        if not r["set"] or not (r["fx"] > 0 and r["prod"] > 0):
            continue
        for e in r["set"]:
            out.setdefault(e, []).append((r["form"], math.log(r["fx"] / r["prod"])))
    return out


def do_score(plan, recs, thresholds, data=None, log=print, make=None, entry=None):
    """The dev score beside (in-sample, said so): on each measured form where the thresholds set an effect, brd-fx and
    brd-prod through the form's true DI against its truth (the wet twin's or the dry song's) on half B (2 renders each);
    SET_TABLE's cell. -> set-dev.json."""
    from learn import board_fx_build as FB
    from learn import board_fx_run as RUN
    from learn import board_search as S
    from learn import product_parity as PP
    from learn import product_rebuild as PR

    RUN.sealed(RUN.run_root(data) / "dev.json", F.KEY_DEV, entry)
    make = make or PP.gate_for(plan)
    pre = FB.preroll()
    by = {f["form"]: f for f in plan["forms"]}
    rows = []
    for k, rec in sorted(recs.items()):
        f = by[k]
        chosen = decide(rec, thresholds)
        if not chosen:
            rows.append({"form": k, "set": [], "fx": None, "prod": None})
            continue
        d = RUN.form_dir(f, data)
        p_doc = prod_doc(RUN.read(d / "route.json"), PR.model_preset(d))
        fx = B.preset_doc(p_doc["select"], apply(p_doc["settings"], chosen, rec["candidates"]))
        troot = F.song_root(f, data) if f["of"] == "dry" else F.part_root("dev", data)
        parts = B.song_parts(f["tag"] if f["of"] == "dry" else f["form"], troot)
        got = {}
        for name, doc, p in (("fx", fx, pre), ("prod", B.preset_doc(p_doc["select"], p_doc["settings"]), 0.0)):
            PP.disk_guard()
            PP.machine_check()
            y = FB.render_doc(make, parts["di"], doc, p)
            got[name] = B.judge_truth(parts["truth"], y, parts["di"])[B.HELD_HALF]
        rows.append({"form": k, "of": f["of"], "set": sorted(chosen), **got})
        log(f"{k} ({f['of']}): set {sorted(chosen)}; fx {got['fx']:.4f} prod {got['prod']:.4f}")
    pairs = score_pairs(rows)
    out = F.set_outcome({e: S.jk_row(pairs[e]) if pairs.get(e) else None for e in F.EFFECTS})
    doc = {"schema": F.SCHEMAS["set"], **out, "rows": rows, "thresholds": thresholds,
           "renders": 4 * sum(1 for r in rows if r["set"]), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    RUN.save_once(set_root(data) / "set-dev.json", json.loads(json.dumps(doc, default=str)))
    return doc


def code_sha():
    return B.file_sha(pathlib.Path(__file__))


def cmd(a):
    from learn import board_fx_run as RUN

    plan = RUN.load_plan(a.data_dir)
    if a.cmd == "measure":
        print(f"setter renders {do_measure(plan, a.shard or (0, 1), a.data_dir)}")
        return
    recs = {p.stem: json.loads(p.read_text()) for p in sorted((set_root(a.data_dir) / "measure").glob("*.json"))}
    recs = {k: r for k, r in recs.items() if not r.get("dropped")}
    if a.cmd == "thresholds":
        doc = {"schema": F.SCHEMAS["set"], "thresholds": thresholds_doc(plan, recs), "forms": sorted(recs),
               "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        (set_root(a.data_dir)).mkdir(parents=True, exist_ok=True)
        (set_root(a.data_dir) / "thresholds.json").write_text(json.dumps(doc, indent=1, default=str) + "\n")
        for e, r in doc["thresholds"].items():
            print(f"{e}: threshold {r['threshold']} over {r['forms']} forms ({r['true']} true)")
    elif a.cmd == "freeze":
        th = json.loads((set_root(a.data_dir) / "thresholds.json").read_text())
        doc = {"schema": F.SCHEMAS["freeze"], "thresholds": {e: r["threshold"] for e, r in th["thresholds"].items()},
               "code_sha256": code_sha(), "thresholds_sha256": B.file_sha(set_root(a.data_dir) / "thresholds.json"),
               "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        p = set_root(a.data_dir) / "freeze.json"
        RUN.save_once(p, json.loads(json.dumps(doc, default=str)))
        print(f"for the ledger's {F.KEY_FREEZE}: freeze.json sha256 {B.file_sha(p)}")
    elif a.cmd == "score":
        th = json.loads((set_root(a.data_dir) / "thresholds.json").read_text())
        doc = do_score(plan, recs, {e: float(r["threshold"]) for e, r in th["thresholds"].items()}, a.data_dir)
        print(f"SET: {doc['code']} (in-sample on dev)")


def main(argv=None):
    from learn import board_build as BB

    ap = argparse.ArgumentParser(prog="learn.board_fx_set", description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=("measure", "thresholds", "score", "freeze"))
    ap.add_argument("--data-dir", default=None)
    ap.add_argument("--shard", type=BB.shard, default=None)
    cmd(ap.parse_args(argv))


if __name__ == "__main__":
    main()
