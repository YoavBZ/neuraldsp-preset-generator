"""brd-delay's fit and freeze (unit U4; `docs/board-plan.md`, section "brd-delay"; ledger `board` `phase_board_delay`,
`phase_board_delay_freeze`). The declared rules are `learn/board_delay.py` (FIT_RULE, OPERATING_RULE, FREEZE_RULE,
LEVEL_PRIOR); the measure is `learn/echo_asym.py`.

A row is one recording form with its truth: {"id", "source", "session", "di", "wet" (a delay in the truth), "true_ms",
"true_mix", "true_fb", "reverb", "stem": {"time_ms", "features"}, "mix": {...}, "exposure_db"}. The detector's inputs
are INPUTS (the stem's and the mix's FEATURES, the stem-to-mix time agreement, the exposure). On/off is an L2 logistic
regression (CLASSIFIER), the time is the stem's one-way peak, the levels are ridge regressors kept only when they beat
the prior under the declared cross-validation, else LEVEL_PRIOR.

    $MAIN -m learn.board_delay_fit fit --data-dir ~/ndsp-presets        # after DLT-freeze: weights.json and report.json
    $MAIN -m learn.board_delay_fit freeze --data-dir ~/ndsp-presets     # freeze.json (sha256 of weights, report, code)

CPU only, zero renders. numpy inside the functions (nothing at import). Tested in tests/test_board_delay_fit.py.
"""

from __future__ import annotations

import argparse
import json
import math
import pathlib
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_delay as D  # noqa: E402  (stdlib at import)
from learn import echo_asym as EA  # noqa: E402  (stdlib at import: numpy inside its functions)

FROZEN_FILES = ("learn/echo_asym.py", "learn/board_delay_fit.py")   # the detector's code: freeze.json holds their sha256
READ_FILES = ("learn/board_delay.py", "learn/board_delay_screen.py", "learn/board_delay_page.py", "learn/song_aug.py",
              "learn/board_fx.py")       # what builds the held-out read's inputs and decides its cell (review fix 1)
READ_FUNCTIONS = (("learn.board", "table_code"), ("learn.board", "cells_of"), ("learn.board", "matches"))
# board.py changes with every board step, so only the functions that pick a table's cell are pinned, by their source
VERSIONS = ("numpy",)                    # the numeric library's version, recorded and checked
CLASSIFIER = {"family": "L2 logistic regression", "ridge": 1.0, "iterations": 100, "tol": 1e-10,
              "class_weight": "balanced (each class weighs half)", "standardise": "the training rows' mean and sd"}
RIDGE = 1.0                              # the level regressors' ridge on standardised inputs
INPUTS = tuple([f"stem.{f}" for f in EA.FEATURES] + [f"mix.{f}" for f in EA.FEATURES] + ["time_agree", "exposure_db"])
MIX_INPUTS = ("stem.rep_db", "mix.rep_db", "stem.rep_sd", "stem.excess", "exposure_db")
FB_INPUTS = ("stem.fb_db", "mix.fb_db", "stem.second", "mix.second")
LEVEL_KEYS = {"mix": "delay/delayMix", "feedback": "delay/delayFeedback"}
SCHEMES = ("session", "di")              # leave one backing session out (deciding), one DI file out (beside)


# --- inputs ------------------------------------------------------------------------------------------------------------------

def time_agree(stem_ms, mix_ms, tol=D.TIME_TOL):
    """(Pure.) 1.0 when the stem's and the mix's one-way peaks agree within tol, else 0.0."""
    return 1.0 if EA.time_hit(mix_ms, stem_ms, tol) else 0.0


def value(row, name):
    """(Pure.) One input of a row by name ("stem.excess", "mix.rep_db", "time_agree", "exposure_db")."""
    if name == "time_agree":
        return time_agree((row.get("stem") or {}).get("time_ms"), (row.get("mix") or {}).get("time_ms"))
    if name == "exposure_db":
        return float(row.get("exposure_db") if row.get("exposure_db") is not None else 0.0)
    part, f = name.split(".", 1)
    return float(((row.get(part) or {}).get("features") or {}).get(f, EA.FILL.get(f, 0.0)))


def matrix(rows, names=INPUTS):
    import numpy as np

    return np.array([[value(r, n) for n in names] for r in rows], np.float64)


def standardise(X):
    import numpy as np

    mu = X.mean(0)
    sd = X.std(0)
    sd = np.where(sd > 1e-12, sd, 1.0)
    return mu, sd


# --- the models ----------------------------------------------------------------------------------------------------------------

def fit_logistic(X, y, ridge=CLASSIFIER["ridge"], iters=CLASSIFIER["iterations"], tol=CLASSIFIER["tol"]):
    """CLASSIFIER: L2 logistic regression by Newton's method (IRLS) on standardised inputs, classes weighted equally
    (the intercept not penalised). -> {"mu", "sd", "coef", "intercept"}."""
    import numpy as np

    X = np.asarray(X, np.float64)
    y = np.asarray(y, np.float64)
    mu, sd = standardise(X)
    Z = np.hstack([np.ones((len(X), 1)), (X - mu) / sd])
    npos, nneg = max(1.0, y.sum()), max(1.0, (1 - y).sum())
    w = np.where(y > 0.5, 0.5 * len(y) / npos, 0.5 * len(y) / nneg)
    beta = np.zeros(Z.shape[1])
    pen = np.full(Z.shape[1], ridge)
    pen[0] = 0.0
    for _ in range(iters):
        eta = np.clip(Z @ beta, -35, 35)
        p = 1.0 / (1.0 + np.exp(-eta))
        g = Z.T @ (w * (p - y)) + pen * beta
        H = (Z * (w * p * (1 - p))[:, None]).T @ Z + np.diag(pen) + 1e-9 * np.eye(Z.shape[1])
        step = np.linalg.solve(H, g)
        beta = beta - step
        if float(np.max(np.abs(step))) < tol:
            break
    return {"mu": mu.tolist(), "sd": sd.tolist(), "coef": beta[1:].tolist(), "intercept": float(beta[0])}


def predict_logistic(model, X):
    import numpy as np

    X = np.asarray(X, np.float64)
    z = (X - np.asarray(model["mu"])) / np.asarray(model["sd"])
    eta = np.clip(z @ np.asarray(model["coef"]) + model["intercept"], -35, 35)
    return 1.0 / (1.0 + np.exp(-eta))


def fit_ridge(X, y, ridge=RIDGE):
    """Ridge regression on standardised inputs (the intercept the target's mean). -> {"mu", "sd", "coef", "intercept"}."""
    import numpy as np

    X = np.asarray(X, np.float64)
    y = np.asarray(y, np.float64)
    mu, sd = standardise(X)
    Z = (X - mu) / sd
    coef = np.linalg.solve(Z.T @ Z + ridge * np.eye(Z.shape[1]), Z.T @ (y - y.mean()))
    return {"mu": mu.tolist(), "sd": sd.tolist(), "coef": coef.tolist(), "intercept": float(y.mean())}


def predict_ridge(model, X):
    import numpy as np

    X = np.asarray(X, np.float64)
    return ((X - np.asarray(model["mu"])) / np.asarray(model["sd"])) @ np.asarray(model["coef"]) + model["intercept"]


# --- the cross-validation (FIT_RULE) ----------------------------------------------------------------------------------------------

def group_of(row, scheme):
    """(Pure.) A row's group under a scheme: its backing session or its DI file (comparable names)."""
    return D.session_name(row["session"]) if scheme == "session" else D.di_name(row["di"])


def cv_scores(rows, scheme="session", extra=()):
    """Each row's on/off score from a fit without its group (leave one group out). extra: rows added to every fold's
    training rows, less those of the left-out group (DLT's check, TWIN_RULE stop_rule); they are never scored. -> [score]
    in the rows' order. A group whose removal leaves one class only keeps its rows' scores None."""
    import numpy as np

    X = matrix(rows)
    y = np.array([1.0 if r["wet"] else 0.0 for r in rows])
    g = [group_of(r, scheme) for r in rows]
    extra = list(extra)
    Xe = matrix(extra) if extra else np.zeros((0, X.shape[1]))
    ye = np.array([1.0 if r["wet"] else 0.0 for r in extra])
    ge = [group_of(r, scheme) for r in extra]
    out = [None] * len(rows)
    for grp in sorted(set(g)):
        test = [i for i, x in enumerate(g) if x == grp]
        train = [i for i, x in enumerate(g) if x != grp]
        etrain = [i for i, x in enumerate(ge) if x != grp]
        Xt = np.vstack([X[train], Xe[etrain]])
        yt = np.concatenate([y[train], ye[etrain]])
        if len(set(yt.tolist())) < 2:
            continue
        m = fit_logistic(Xt, yt)
        for i, s in zip(test, predict_logistic(m, X[test])):
            out[i] = float(s)
    return out


def auc(pos, neg):
    """(Pure.) board_fx.auc: the share of (positive, negative) pairs ranked right, ties half."""
    from learn import board_fx as F

    return F.auc(pos, neg)


def auc_rows(rows, scores):
    pos = [s for r, s in zip(rows, scores) if s is not None and r["wet"]]
    neg = [s for r, s in zip(rows, scores) if s is not None and not r["wet"]]
    return auc(pos, neg)


def auc_interval(rows, scores, scheme="session"):
    """The AUC with its 90% delete-one-group jackknife t interval. -> {"auc", "lo90", "hi90", "groups"}."""
    from learn import pretrain_set as PS

    a = auc_rows(rows, scores)
    groups = sorted({group_of(r, scheme) for r in rows})
    if a is None or len(groups) < 3:
        return {"auc": a, "lo90": None, "hi90": None, "groups": len(groups)}
    pv = []
    for grp in groups:
        keep = [(r, s) for r, s in zip(rows, scores) if group_of(r, scheme) != grp]
        ai = auc_rows([r for r, _ in keep], [s for _, s in keep])
        if ai is not None:
            pv.append(len(groups) * a - (len(groups) - 1) * ai)
    if len(pv) < 3:
        return {"auc": a, "lo90": None, "hi90": None, "groups": len(groups)}
    m = sum(pv) / len(pv)
    se = math.sqrt(sum((v - m) ** 2 for v in pv) / (len(pv) - 1) / len(pv))
    t = PS.t90(len(pv) - 1)
    return {"auc": a, "lo90": a - t * se, "hi90": a + t * se, "groups": len(groups)}


def op_rows(rows, scores):
    """(Pure.) OPERATING_RULE's rows from scored rows: the read time is the stem's peak."""
    out = []
    for r, s in zip(rows, scores):
        if s is None:
            continue
        out.append({"score": s, "wet": bool(r["wet"]),
                    "time_ok": bool(r["wet"]) and EA.time_hit((r.get("stem") or {}).get("time_ms"), r.get("true_ms"))})
    return out


# --- the levels -------------------------------------------------------------------------------------------------------------------

def level_target(row, which):
    """(Pure.) A level's regression target: log of the mix, the feedback as is."""
    v = row.get("true_mix") if which == "mix" else row.get("true_fb")
    if v is None:
        return None
    return math.log(max(float(v), 1e-3)) if which == "mix" else float(v)


def level_value(pred, which):
    """(Pure.) A regression output back in the knob's units, clipped to 0..1."""
    v = math.exp(pred) if which == "mix" else pred
    return min(1.0, max(0.0, float(v)))


def level_test(rows, which, scheme="session", prior=None):
    """FIT_RULE's level test on the true-on rows (wet, the stem's time within 10%): each row's level from a ridge fit
    without its group against LEVEL_PRIOR. -> {"kept", "mae_model", "mae_prior", "diff": jk row, "rows"}."""
    import numpy as np

    from learn import board_search as S

    prior = D.LEVEL_PRIOR[LEVEL_KEYS[which]] if prior is None else prior
    names = MIX_INPUTS if which == "mix" else FB_INPUTS
    use = [r for r in rows if r["wet"] and level_target(r, which) is not None
           and EA.time_hit((r.get("stem") or {}).get("time_ms"), r.get("true_ms"))]
    if len(use) < 3:
        return {"kept": False, "why": f"{len(use)} true-on rows", "rows": len(use)}
    X = matrix(use, names)
    y = np.array([level_target(r, which) for r in use])
    g = [group_of(r, scheme) for r in use]
    pairs, em, ep = [], [], []
    for grp in sorted(set(g)):
        test = [i for i, x in enumerate(g) if x == grp]
        train = [i for i, x in enumerate(g) if x != grp]
        if len(train) < 3:
            continue
        m = fit_ridge(X[train], y[train])
        for i, pr in zip(test, predict_ridge(m, X[test])):
            truth = float(use[i]["true_mix"] if which == "mix" else use[i]["true_fb"])
            a, b = abs(level_value(pr, which) - truth), abs(prior - truth)
            em.append(a)
            ep.append(b)
            pairs.append((grp, a - b))
    row = S.jk_row(pairs)
    kept = bool(row and row.get("hi90") is not None and row["hi90"] < 0)
    return {"kept": kept, "mae_model": (sum(em) / len(em)) if em else None,
            "mae_prior": (sum(ep) / len(ep)) if ep else None, "diff": row, "rows": len(use), "prior": prior}


# --- the fit, the detector, the freeze -------------------------------------------------------------------------------------------

def fit_all(rows, wet_share=D.WET_SHARE):
    """FIT_RULE and OPERATING_RULE on the training rows. -> (weights, report)."""
    import numpy as np

    rows = [r for r in rows if r["source"] not in ("dev", "held-out")]
    if not any(r["wet"] for r in rows) or all(r["wet"] for r in rows):
        raise SystemExit("the fit needs delay-on and delay-off rows")
    scores = {s: cv_scores(rows, s) for s in SCHEMES}
    th, best, curve = D.operating_point(op_rows(rows, scores["session"]), wet_share)
    beside = {f"{a}/{b}": D.operating_point(op_rows(rows, scores["session"]), a / b)[1]
              for a, b in ((4, 5), (2, 3))}
    X = matrix(rows)
    y = np.array([1.0 if r["wet"] else 0.0 for r in rows])
    clf = fit_logistic(X, y)
    levels, tests = {}, {}
    for which in LEVEL_KEYS:
        tests[which] = level_test(rows, which)
        if tests[which]["kept"]:
            use = [r for r in rows if r["wet"] and level_target(r, which) is not None
                   and EA.time_hit((r.get("stem") or {}).get("time_ms"), r.get("true_ms"))]
            names = MIX_INPUTS if which == "mix" else FB_INPUTS
            levels[which] = {"model": fit_ridge(matrix(use, names), [level_target(r, which) for r in use]),
                             "inputs": list(names)}
        else:
            levels[which] = {"prior": D.LEVEL_PRIOR[LEVEL_KEYS[which]]}
    bank = [(r, s) for r, s in zip(rows, scores["session"]) if r["source"] == "bank" and s is not None]
    false_on_bank = (sum(1 for _, s in bank if s >= th) / len(bank)) if bank else None
    weights = {"schema": D.SCHEMAS["weights"], "inputs": list(INPUTS), "classifier": clf, "threshold": th,
               "levels": levels, "time": "the stem's one-way peak (echo_asym.measure)", "classifier_rule": CLASSIFIER,
               "fixed": D.F.FIXED["delay"]}
    report = {"rows": len(rows), "by_source": {s: {"rows": sum(1 for r in rows if r["source"] == s),
                                                     "wet": sum(1 for r in rows if r["source"] == s and r["wet"])}
                                                 for s in sorted({r["source"] for r in rows})},
              "auc": {s: auc_interval(rows, scores[s], s) for s in SCHEMES}, "operating_point": best,
              "curve": curve, "beside_wet_shares": beside, "wet_share": wet_share, "level_tests": tests,
              "false_on_bank": false_on_bank, "bank_rows": len(bank)}
    return weights, report


def detect(row, weights):
    """The frozen detector on one form's measured row (its stem and mix reads and exposure). Zero renders. -> {"on",
    "p", "time_ms", "mix", "feedback", "level_from"}."""
    import numpy as np

    x = np.array([[value(row, n) for n in weights["inputs"]]])
    p = float(predict_logistic(weights["classifier"], x)[0])
    t = (row.get("stem") or {}).get("time_ms")
    on = bool(p >= weights["threshold"] and t is not None and math.isfinite(t))
    out = {"on": on, "p": p, "time_ms": t if on else None, "level_from": {}}
    for which, lv in weights["levels"].items():
        if "model" in lv:
            v = level_value(float(predict_ridge(lv["model"], np.array([[value(row, n) for n in lv["inputs"]]]))[0]),
                            which)
            out["level_from"][which] = "regressor"
        else:
            v = float(lv["prior"])
            out["level_from"][which] = "prior"
        out[which] = v
    return out


def delay_settings(result, base):
    """(Pure.) DETECTOR_RULE's output: brd-prod's settings with the delay block set when the detector is on (else
    unchanged). base: brd-prod's {"module/key": str} with every time effect off."""
    from learn import board_fx as F

    out = dict(base)
    if not result["on"]:
        return out
    blk = {"delay/delayActive": "true", "delay/delayTime": F.fmt(result["time_ms"]),
           "delay/delayMix": F.fmt(result["mix"]), "delay/delayFeedback": F.fmt(result["feedback"])}
    blk.update(F.FIXED["delay"])
    miss = sorted(k for k in blk if k not in base)
    if miss:
        raise SystemExit(f"brd-prod's preset lacks delay keys {miss}")
    out.update(blk)
    return out


def frozen_files(root=PLUGIN_ROOT, files=FROZEN_FILES):
    return {p: B.file_sha(pathlib.Path(root) / p) for p in files}


def function_shas(functions=READ_FUNCTIONS):
    """{"module.name": sha256 of the function's source} (the pinned functions of shared modules)."""
    import hashlib
    import importlib
    import inspect

    out = {}
    for mod, name in functions:
        src = inspect.getsource(getattr(importlib.import_module(mod), name))
        out[f"{mod}.{name}"] = hashlib.sha256(src.encode()).hexdigest()
    return out


def versions_now():
    import importlib

    return {m: getattr(importlib.import_module(m), "__version__", None) for m in VERSIONS}


def census_record(census):
    """(Pure.) The census as the freeze records it (N8: the held-out read takes its supply from here, never recomputed)."""
    import hashlib

    body = {"supply": census["supply"], "tiers": census["tiers"]}
    return {**body, "sha256": hashlib.sha256(json.dumps(body, sort_keys=True).encode()).hexdigest()}


def freeze_doc(weights_path, report_path, root=PLUGIN_ROOT, census=None):
    """freeze.json's body: the sha256 of weights.json, report.json, every frozen code file, every read file and pinned
    function, the numeric library's version, and the census (its supply)."""
    return {"schema": D.SCHEMAS["freeze"], "weights_sha256": B.file_sha(weights_path),
            "report_sha256": B.file_sha(report_path), "files": frozen_files(root),
            "read_files": frozen_files(root, READ_FILES), "functions": function_shas(), "versions": versions_now(),
            "census": census_record(census) if census else None, "rule": D.FREEZE_RULE,
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}


def freeze_refusal(freeze, weights_path, root=PLUGIN_ROOT, report_path=None, functions=None, versions=None):
    """(Zero renders.) Why the detector and the read here are not the frozen ones, or None: weights.json, report.json
    (beside weights.json unless given), every FROZEN_FILES and READ_FILES sha256, every pinned function's source and the
    numeric library's version must equal freeze.json's, and the census must be recorded."""
    fz = freeze or {}
    if set(fz.get("files") or {}) != set(FROZEN_FILES):
        return "freeze.json does not name the frozen files"
    if set(fz.get("read_files") or {}) != set(READ_FILES):
        return "freeze.json does not name the read's files"
    now = frozen_files(root)
    diff = sorted(p for p in FROZEN_FILES if now[p] != fz["files"][p])
    if diff:
        return f"the detector's code differs from the frozen code: {diff}"
    now = frozen_files(root, READ_FILES)
    diff = sorted(p for p in READ_FILES if now[p] != fz["read_files"][p])
    if diff:
        return f"the read's code differs from the frozen code: {diff}"
    fn = function_shas() if functions is None else functions
    if fn != fz.get("functions"):
        return f"a pinned function differs: {sorted(k for k in fn if fn[k] != (fz.get('functions') or {}).get(k))}"
    vs = versions_now() if versions is None else versions
    if vs != fz.get("versions"):
        return f"the numeric library's version differs: {vs} against {fz.get('versions')}"
    if not pathlib.Path(weights_path).exists() or B.file_sha(weights_path) != fz.get("weights_sha256"):
        return "weights.json is not the frozen weights"
    rp = pathlib.Path(report_path) if report_path else pathlib.Path(weights_path).with_name("report.json")
    if not rp.exists() or B.file_sha(rp) != fz.get("report_sha256"):
        return "report.json is not the frozen report"
    c = fz.get("census")
    if not c or census_record(c) != c:
        return "freeze.json holds no census, or a changed one"
    return None


def sealed_freeze(data=None, entry=None):
    """freeze.json and weights.json, refused unless freeze.json's sha256 is phase_board_delay_freeze's on origin/main
    and freeze_refusal passes. -> (freeze, weights, freeze sha256)."""
    from learn import product_parity as PP

    d = D.part_root("freeze", data)
    p, w = d / "freeze.json", d / "weights.json"
    if not p.exists():
        raise SystemExit(f"{p}: no freeze (`freeze` first)")
    why = PP.seal_refusal(PP.main_entry() if entry is None else entry, D.KEY_FREEZE, B.file_sha(p))
    if why:
        raise SystemExit(why)
    fz = json.loads(p.read_text())
    why = freeze_refusal(fz, w)
    if why:
        raise SystemExit(why)
    return fz, json.loads(w.read_text()), B.file_sha(p)


# --- the command line ---------------------------------------------------------------------------------------------------------

def write_once(p, obj):
    p = pathlib.Path(p)
    if p.exists():
        raise SystemExit(f"{p} exists: written once")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(obj, indent=1, default=float) + "\n")


def cmd_fit(a):
    from learn import board_delay_screen as SC
    from learn import board_delay_twins as TW

    rep = TW.twin_report(a.data_dir)
    if rep["dlt"]["code"] != "DLT-freeze":
        raise SystemExit(f"the twins read {rep['dlt']['code']}: no fit before DLT-freeze (B3)")
    rows = SC.training_rows(a.data_dir)
    weights, report = fit_all(rows)
    d = D.part_root("freeze", a.data_dir)
    report["twins"] = rep
    write_once(d / "weights.json", weights)
    write_once(d / "report.json", report)
    print(f"threshold {weights['threshold']}; AUC {report['auc']['session']}; levels "
          f"{ {k: ('regressor' if 'model' in v else 'prior') for k, v in weights['levels'].items()} }")


def cmd_freeze(a):
    d = D.part_root("freeze", a.data_dir)
    for n in ("weights.json", "report.json"):
        if not (d / n).exists():
            raise SystemExit(f"{d / n}: `fit` first")
    from learn import board_delay_page as PG

    cen = PG.census(a.data_dir)
    write_once(d / "freeze.json", freeze_doc(d / "weights.json", d / "report.json", census=cen))
    print(f"for the ledger's {D.KEY_FREEZE}: freeze.json sha256 {B.file_sha(d / 'freeze.json')}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_delay_fit", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name, fn in (("fit", cmd_fit), ("freeze", cmd_freeze)):
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=None)
        p.set_defaults(fn=fn)
    a = ap.parse_args(argv)
    a.fn(a)


if __name__ == "__main__":
    main()
