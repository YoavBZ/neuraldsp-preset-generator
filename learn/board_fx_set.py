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
    """The judge's trimmed section's half A of a full-length render or stem (`board_fx_run.half_a`)."""
    from learn import board_fx_run as RUN

    return RUN.half_a(y)


def finite_j0(v):
    """(Pure.) A J0 the setter may read: finite and positive (the code review's binding 3)."""
    return isinstance(v, (int, float)) and math.isfinite(v) and v > 0


def ln_ratio(v, base):
    """(Pure.) ln(v / base), or inf when either is not a readable J0 (never chosen, never a gain)."""
    return math.log(v / base) if finite_j0(v) and finite_j0(base) else math.inf


def measure_form(p_doc, x32, stem, modes, make, pre, judge, render=None, feats=None):
    """The setter's renders on one form (2 a preset): P once; per loop effect every grid point (gain = the lowest
    ln(J0 point / J0 P), the score -gain, its best point); per direct effect the stem's feature on half A (the score) and
    every grid point's render feature (the point nearest the stem's); with reverb and delay both in loop mode, P with
    both best points once. modes: {effect: "loop" | "direct" | "off"}. A P whose J0 is not finite and positive drops the
    form (binding 3: counted, no grid point rendered). -> the record (no decision)."""
    from learn import board_fx_run as RUN

    render = render or RUN.render_full
    feats = feats or RUN.feature_row
    st = p_doc["settings"]
    sf = feats(RUN.half_a(stem))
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
    if not finite_j0(base):
        rec.update({"dropped": F.NON_FINITE, "evals": evals, "renders": 2 * len(evals)})
        return rec
    for e in F.EFFECTS:
        mode = modes.get(e, "off")
        if mode == "off":
            continue
        pts = []
        for i, pt in enumerate(grid_points(e)):
            v, y = ev(f"{e}:{i}", apply(st, {e: pt}, cand))
            row = {"point": pt, "j0": v, "ln": ln_ratio(v, base)}
            if mode == "direct":
                row["feature"] = feats(RUN.half_a(y))[F.FEATURE[e]] if finite_j0(v) else None
            pts.append(row)
        if mode == "loop":
            best = min(pts, key=lambda r: r["ln"])
            score = -best["ln"] if math.isfinite(best["ln"]) else None
            rec["effects"][e] = {"mode": "loop", "score": score, "point": best["point"], "points": pts,
                                 "non_finite_points": sum(1 for r in pts if not finite_j0(r["j0"]))}
        else:
            s = sf[F.FEATURE[e]]
            ok = [r for r in pts if r["feature"] is not None]
            best = min(ok, key=lambda r: abs(r["feature"] - s)) if ok else None
            rec["effects"][e] = {"mode": "direct", "score": s if best else None,
                                 "point": best["point"] if best else None, "points": pts,
                                 "non_finite_points": len(pts) - len(ok)}
    loops = [e for e, r in rec["effects"].items() if r["mode"] == "loop" and r["score"] is not None]
    if len(loops) == 2:
        v, _ = ev("+".join(loops), apply(st, {e: rec["effects"][e]["point"] for e in loops}, cand))
        rec["combined"] = {"effects": loops, "j0": v, "ln": ln_ratio(v, base)}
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


def th_out(t):
    """(Pure.) A threshold as written: NEVER as "never" (standard JSON)."""
    return "never" if t == NEVER else float(t)


def th_in(v):
    return NEVER if v == "never" else float(v)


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

    RUN.require_pin()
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
        scores = ", ".join(f"{e} {r['score']}" for e, r in (rec.get("effects") or {}).items())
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
        out[e] = {"threshold": th_out(t), "curve": [{**c, "t": th_out(c["t"])} for c in curve], "forms": len(rows),
                  "true": sum(1 for _, y in rows if y)}
    return out


def score_pairs(rows):
    """(Pure.) rows: [{form, set: [effects], fx: J0, prod: J0}] -> ({effect: [(form, ln(fx / prod))]} over the forms
    where the setter set that effect, the forms left out for a J0 that is not finite and positive)."""
    out, bad = {}, []
    for r in rows:
        if not r["set"]:
            continue
        if not (finite_j0(r["fx"]) and finite_j0(r["prod"])):
            bad.append(r["form"])
            continue
        for e in r["set"]:
            out.setdefault(e, []).append((r["form"], math.log(r["fx"] / r["prod"])))
    return out, bad


def rates(rows, truths, on_of):
    """(Pure.) Catch and false-on rates over forms. rows: forms; truths: {form: effect on in its truth}; on_of(form) ->
    on? (None: not read). -> {catch, false_on, true, false, read}."""
    read = [f for f in rows if on_of(f) is not None]
    t = [f for f in read if truths[f]]
    n = [f for f in read if not truths[f]]
    return {"catch": (sum(1 for f in t if on_of(f)) / len(t)) if t else None,
            "false_on": (sum(1 for f in n if on_of(f)) / len(n)) if n else None, "true": len(t), "false": len(n),
            "read": len(read)}


def d1_beside(plan, recs, thresholds, d1):
    """(Pure.) B3 (the code review's non-binding 3): the delay's catch and false-on rates on the measured dev forms, by
    the setter (its decision at the thresholds) and by D1's reader (d1: {form: on?}), at zero renders."""
    by = {f["form"]: f for f in plan["forms"]}
    forms = sorted(recs)
    truths = {k: by[k]["of"] == "wet" and "delay" in by[k]["effects"] for k in forms}
    return {"setter": rates(forms, truths, lambda k: "delay" in decide(recs[k], thresholds)),
            "d1": rates(forms, truths, lambda k: d1.get(k)), "note": "in-sample on dev; D1's reader is unchanged"}


def form_truth(f, e):
    """(Pure.) Does the form's truth have effect e on (a wet form whose kind carries it)?"""
    return f.get("of") == "wet" and e in (f.get("effects") or ())


def lush(block):
    """(Pure.) The FXK audit's split: a block is lush when its reverb mix is at least LUSH_REVERB_MIX or its reverb decay
    at least LUSH_REVERB_DECAY_S (as resolved, at its level); any other block, one without reverb included, is modest.
    None when the block is not known."""
    if not block:
        return None
    mix = float(block.get("reverb/reverbMix", 0) or 0)
    decay = float(block.get("reverb/reverbDecay", 0) or 0)
    return mix >= F.LUSH_REVERB_MIX - 1e-12 or decay >= F.LUSH_REVERB_DECAY_S - 1e-12


def threshold_rows(plan, recs, thresholds, forms):
    """(Pure.) FXK audit row (a): each effect's threshold, its sign and units, the margin between the last true-on and
    the first false-on, and the gap from the threshold down to the next score below it."""
    by = {f["form"]: f for f in plan["forms"]}
    out = {}
    for e in sorted({e for k in forms for e in (recs[k].get("effects") or {})}):
        t = thresholds.get(e, NEVER)
        sc = [(recs[k]["effects"][e]["score"], form_truth(by[k], e)) for k in forms
              if e in (recs[k].get("effects") or {}) and recs[k]["effects"][e]["score"] is not None
              and math.isfinite(recs[k]["effects"][e]["score"])]
        mode = next(recs[k]["effects"][e]["mode"] for k in forms if e in (recs[k].get("effects") or {}))
        true_on = [s for s, y in sc if y and s >= t]
        false = [s for s, y in sc if not y]
        below = [s for s, _ in sc if s < t]
        last, first = (min(true_on) if true_on else None), (max(false) if false else None)
        sign = "never" if t == NEVER else "negative" if t < 0 else "zero" if t == 0 else "positive"
        out[e] = {"threshold": th_out(t), "sign": sign, "mode": mode,
                  "units": "ln J0 (-gain)" if mode == "loop" else f"the stem's {F.FEATURE[e]}",
                  "scored": len(sc), "true": sum(1 for _, y in sc if y), "true_on": len(true_on),
                  "false_on": sum(1 for s in false if s >= t), "last_true_on": last, "first_false": first,
                  "margin": (last - first) if last is not None and first is not None else None,
                  "gap_below": (t - max(below)) if below and t != NEVER else None}
    return out


def on_calls(plan, recs, thresholds, forms, blocks):
    """(Pure.) FXK audit rows (b) and (c): every on-call of the setter (decide, combine rule included) with its gain
    (the chosen point's ln(J0 point / J0 P)), whether J0 rewards it (gain below 0) or only penalises it less, and on a
    form whose truth has the effect the chosen point against the truth's amounts. blocks: {tag: the truth's block}."""
    by = {f["form"]: f for f in plan["forms"]}
    rows = []
    for k in forms:
        f, rec = by[k], recs[k]
        for e, point in sorted(decide(rec, thresholds).items()):
            r = rec["effects"][e]
            hit = [p for p in r.get("points") or () if p.get("point") == point]
            gain = hit[0]["ln"] if hit and hit[0].get("ln") is not None else (
                -r["score"] if r["mode"] == "loop" else None)
            key = F.AMOUNT_KEY[e]
            row = {"form": k, "tag": f.get("tag"), "of": f.get("of"), "cls": f.get("cls"), "level": f.get("level"),
                   "effect": e, "mode": r["mode"], "truth_on": form_truth(f, e), "gain": gain,
                   "j0": None if gain is None or not math.isfinite(gain) else (
                       "rewards" if gain < 0 else "smaller penalty"),
                   "point": point, "at_lowest_amount": float(point.get(key, math.nan)) == min(F.GRID[e][key])}
            block = blocks.get(f.get("tag")) or {}
            if row["truth_on"] and block:
                truth = {kk: float(block[kk]) for kk in point if kk in block}
                row["truth"] = truth
                row["nearest_grid"] = {kk: min(F.GRID[e][kk], key=lambda g, v=v: abs(g - v)) for kk, v in truth.items()}
                row["chosen_is_nearest"] = all(float(point[kk]) == v for kk, v in row["nearest_grid"].items())
            rows.append(row)
    return rows


def call_counts(calls):
    """(Pure.) Per effect: on-calls, true and false, rewards against smaller penalties, at the lowest amount."""
    out = {}
    for c in calls:
        d = out.setdefault(c["effect"], {"on": 0, "true_on": 0, "false_on": 0, "rewards": 0, "smaller_penalty": 0,
                                         "at_lowest_amount": 0, "chosen_is_nearest": 0})
        d["on"] += 1
        d["true_on" if c["truth_on"] else "false_on"] += 1
        d["rewards"] += c["j0"] == "rewards"
        d["smaller_penalty"] += c["j0"] == "smaller penalty"
        d["at_lowest_amount"] += bool(c["at_lowest_amount"])
        d["chosen_is_nearest"] += bool(c.get("chosen_is_nearest"))
    return out


def split_of(f, blocks):
    """(Pure.) A form's groups for row (d): its song's block (lush or modest), level and class."""
    lu = lush(blocks.get(f.get("tag")))
    return {"block": None if lu is None else ("lush" if lu else "modest"), "level": f.get("level"),
            "class": f.get("cls")}


def score_row(pairs):
    """The dev score's row on some pairs (board_search.jk_row), None when there are none."""
    from learn import board_search as S

    return S.jk_row(pairs) if pairs else None


def dev_beside(plan, recs, thresholds, rows, blocks, exclude=()):
    """(Pure apart from the interval helpers.) The FXK audit's rows (a) to (d) on the measured dev forms, less the songs
    in `exclude`: thresholds, on-calls, their counts, the splits and the SET cell beside. rows: do_score's rows."""
    by = {f["form"]: f for f in plan["forms"]}
    forms = [k for k in sorted(recs) if by[k].get("tag") not in set(exclude)]
    calls = on_calls(plan, recs, thresholds, forms, blocks)
    keep = set(forms)
    pairs, _ = score_pairs([r for r in rows if r["form"] in keep])
    splits = {}
    for name in ("block", "level", "class"):
        groups = {}
        for k in forms:
            groups.setdefault(str(split_of(by[k], blocks)[name]), []).append(k)
        splits[name] = {}
        for g, ks in sorted(groups.items()):
            gp, _ = score_pairs([r for r in rows if r["form"] in set(ks)])
            cell = {}
            for e in sorted({e for k in ks for e in (recs[k].get("effects") or {})}):
                read = [k for k in ks if e in (recs[k].get("effects") or {})]
                cell[e] = {"rates": rates(read, {k: form_truth(by[k], e) for k in read},
                                          lambda k, e=e: e in decide(recs[k], thresholds)),
                           "score": score_row(gp.get(e))}
            splits[name][g] = {"forms": len(ks), "effects": cell}
    cell = F.set_outcome({e: score_row(pairs.get(e)) for e in F.EFFECTS})
    return {"forms": len(forms), "excluded": sorted(exclude), "thresholds": threshold_rows(plan, recs, thresholds, forms),
            "on_calls": calls, "counts": call_counts(calls), "splits": splits,
            "set": {"code": cell["code"], "rows": cell["rows"]}}


def beside_doc(plan, recs, thresholds, rows, blocks):
    """(Pure apart from the interval helpers.) set-dev.json's beside rows (phase_board_fx_fxk_audit_amend's dev_beside):
    every row on all measured dev forms and without ONE_SONG. Reporting, never a rule."""
    return {"rule": F.FXK_AUDIT["dev_beside"]["rule"], "all": dev_beside(plan, recs, thresholds, rows, blocks),
            f"without_{F.ONE_SONG}": dev_beside(plan, recs, thresholds, rows, blocks, exclude=(F.ONE_SONG,)),
            "blocks_known": len(blocks)}


def freeze_thresholds(thresholds, set_rows):
    """(Pure.) The code review's non-binding 6: an effect whose own dev row (set-dev.json's rows) has its mean at or
    above 0, or no row, is frozen off (NEVER). -> ({effect: threshold}, {effect: why off})."""
    out, off = {}, {}
    for e, t in thresholds.items():
        r = (set_rows or {}).get(e)
        if r is None or r.get("mean") is None:
            out[e], off[e] = NEVER, "no dev row: never set on dev"
        elif r["mean"] >= 0:
            out[e], off[e] = NEVER, f"its dev row leans worse (mean {r['mean']:+.3f}, in-sample)"
        else:
            out[e] = t
    return out, off


def do_score(plan, recs, thresholds_path, data=None, log=print, make=None, entry=None, dropped=None):
    """The dev score beside (in-sample, said so): on each measured form where the thresholds set an effect, brd-fx and
    brd-prod through the form's true DI against its truth (the wet twin's or the dry song's) on half B (2 renders each);
    SET_TABLE's cell, with the thresholds' sha256 (binding 1) and D1 beside (B3). -> set-dev.json."""
    from learn import board_fx_build as FB
    from learn import board_fx_run as RUN
    from learn import board_search as S
    from learn import product_parity as PP
    from learn import product_rebuild as PR

    RUN.require_pin()
    RUN.sealed(RUN.run_root(data) / "dev.json", F.KEY_DEV, entry)
    th = json.loads(pathlib.Path(thresholds_path).read_text())
    thresholds = {e: th_in(r["threshold"]) for e, r in th["thresholds"].items()}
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
        for name, doc, p in (("fx", fx, pre), ("prod", B.preset_doc(p_doc["select"], p_doc["settings"]), pre)):
            # one preroll for both letters (phase_board_fx_tail_amend): X's output depends on it
            PP.disk_guard()
            PP.machine_check()
            y = FB.render_doc(make, parts["di"], doc, p)
            got[name] = B.judge_truth(parts["truth"], y, parts["di"])[B.HELD_HALF]
        rows.append({"form": k, "of": f["of"], "set": sorted(chosen), **got, "preroll_s": pre})
        log(f"{k} ({f['of']}): set {sorted(chosen)}; fx {got['fx']} prod {got['prod']}")
    pairs, bad = score_pairs(rows)
    out = F.set_outcome({e: S.jk_row(pairs[e]) if pairs.get(e) else None for e in F.EFFECTS})
    d1 = {k: ((RUN.read(RUN.run_root(data) / "features" / f"{k}.json") or {}).get("d1") or {}).get("on") for k in recs}
    draw = RUN.read(F.part_root("dev", data) / "draw.json") or {}            # the truths' blocks (sealed draw), beside only
    blocks = {s["tag"]: s.get("block") or {} for s in draw.get("songs") or ()}
    doc = {"schema": F.SCHEMAS["set"], **{k: v for k, v in out.items() if k != "rows"}, "effect_rows": out["rows"],
           "rows": rows, "non_finite_j0": bad, "dropped_forms": dict(dropped or {}),
           "thresholds": {e: th_out(t) for e, t in thresholds.items()},
           "thresholds_sha256": B.file_sha(thresholds_path), "d1_beside": d1_beside(plan, recs, thresholds, d1),
           "beside_rows": beside_doc(plan, recs, thresholds, rows, blocks),
           "renders": 4 * sum(1 for r in rows if r["set"]), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    RUN.save_once(set_root(data) / "set-dev.json", json.loads(json.dumps(doc, default=str)))
    return doc


# --- the freeze (binding 1 and 2) ---------------------------------------------------------------------------------------------

FROZEN_FILES = ("learn/board_fx_set.py", "learn/board_fx.py", "learn/board_fx_run.py", "learn/board_fx_build.py",
                "learn/fx_t0.py", "learn/fx_reader.py", "learn/r1_ear.py", "learn/audibility_measure.py",
                "learn/board_search_run.py", "learn/board_ceil.py", "learn/board_rebuild.py", "learn/pretrain_set.py",
                "learn/note_replay.py", "learn/local_objective.py", "analysis/aligned.py", "learn/knob_ceiling.py")
# analysis/aligned.py is J0 itself (aligned_distance) and learn/knob_ceiling.py its halves' judge: both added before any
# freeze (the coordinator's re-check, 2026-12-08)
# The product's own files are held by the pin (board_fx_run.PINNED, 0.7.133); learn/board.py is left out on purpose
# (every read adds to it): the setter uses only its preset_doc, time_effects_on and file_sha there (the dev score its
# song_parts and judge_truth).


def frozen_files(root=PLUGIN_ROOT):
    """{path: sha256} of every file the setter runs through (the code review's binding 2)."""
    return {p: B.file_sha(pathlib.Path(root) / p) for p in FROZEN_FILES}


def freeze_refusal(freeze, root=PLUGIN_ROOT):
    """(Zero renders.) Why the code here is not the frozen setter's, or None: every FROZEN_FILES sha256 must equal
    freeze.json's. Every later stage that applies the setter (Phase 3) calls it."""
    want = (freeze or {}).get("files") or {}
    if set(want) != set(FROZEN_FILES):
        return "freeze.json does not name the frozen files"
    now = frozen_files(root)
    bad = sorted(p for p in FROZEN_FILES if now[p] != want[p])
    return f"the setter's files changed since the freeze: {bad}" if bad else None


def freeze_doc(set_dev, set_dev_sha, thresholds_doc_, thresholds_sha, entry, root=PLUGIN_ROOT):
    """(Pure apart from the files' hashes.) freeze.json's body, or a refusal: set-dev.json sealed at
    phase_board_fx_dev_outcome, its cell SET-lean, its thresholds and their sha256 thresholds.json's (binding 1);
    effects leaning worse frozen off (non-binding 6); every frozen file's sha256 (binding 2)."""
    from learn import product_parity as PP

    why = PP.seal_refusal(entry, F.KEY_DEV_OUT, set_dev_sha)
    if why:
        raise SystemExit(f"set-dev.json: {why}")
    if set_dev.get("code") != "SET-lean":
        raise SystemExit(f"the dev cell is {set_dev.get('code')}: SET-none stops here, no freeze and no page")
    if set_dev.get("thresholds_sha256") != thresholds_sha:
        raise SystemExit("set-dev.json scored other thresholds than thresholds.json's (sha256)")
    th = {e: r["threshold"] for e, r in thresholds_doc_["thresholds"].items()}
    if set_dev.get("thresholds") != th:
        raise SystemExit("set-dev.json's thresholds are not thresholds.json's")
    frozen, off = freeze_thresholds({e: th_in(v) for e, v in th.items()}, set_dev.get("effect_rows") or {})
    return {"schema": F.SCHEMAS["freeze"], "thresholds": {e: th_out(t) for e, t in frozen.items()}, "frozen_off": off,
            "files": frozen_files(root), "set_dev_sha256": set_dev_sha, "thresholds_sha256": thresholds_sha,
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}


def cmd(a, entry=None):
    from learn import board_fx_run as RUN

    plan = RUN.load_plan(a.data_dir)
    if a.cmd == "measure":
        print(f"setter renders {do_measure(plan, a.shard or (0, 1), a.data_dir)}")
        return
    recs = {p.stem: json.loads(p.read_text()) for p in sorted((set_root(a.data_dir) / "measure").glob("*.json"))}
    dropped = {k: r["dropped"] for k, r in recs.items() if r.get("dropped")}      # counted (binding 3), never read
    recs = {k: r for k, r in recs.items() if not r.get("dropped")}
    tp = set_root(a.data_dir) / "thresholds.json"
    if a.cmd == "thresholds":
        doc = {"schema": F.SCHEMAS["set"], "thresholds": thresholds_doc(plan, recs), "forms": sorted(recs),
               "dropped": dropped, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        RUN.save_once(tp, doc)                               # binding 1: written once
        for e, r in doc["thresholds"].items():
            print(f"{e}: threshold {r['threshold']} over {r['forms']} forms ({r['true']} true)")
    elif a.cmd == "score":
        doc = do_score(plan, recs, tp, a.data_dir, entry=entry, dropped=dropped)
        print(f"SET: {doc['code']} (in-sample on dev); for the ledger's {F.KEY_DEV_OUT}: set-dev.json sha256 "
              f"{B.file_sha(set_root(a.data_dir) / 'set-dev.json')}")
    elif a.cmd == "freeze":
        from learn import product_parity as PP

        sp = set_root(a.data_dir) / "set-dev.json"
        if not sp.exists() or not tp.exists():
            raise SystemExit("freeze needs thresholds.json and set-dev.json (`thresholds`, then `score`)")
        doc = freeze_doc(json.loads(sp.read_text()), B.file_sha(sp), json.loads(tp.read_text()), B.file_sha(tp),
                         PP.main_entry() if entry is None else entry)
        p = set_root(a.data_dir) / "freeze.json"
        RUN.save_once(p, doc)
        print(f"for the ledger's {F.KEY_FREEZE}: freeze.json sha256 {B.file_sha(p)}")


def main(argv=None):
    from learn import board_build as BB

    ap = argparse.ArgumentParser(prog="learn.board_fx_set", description=__doc__.split("\n\n")[0])
    ap.add_argument("cmd", choices=("measure", "thresholds", "score", "freeze"))
    ap.add_argument("--data-dir", default=None)
    ap.add_argument("--shard", type=BB.shard, default=None)
    cmd(ap.parse_args(argv))


if __name__ == "__main__":
    main()
