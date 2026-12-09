"""brd-delay's screen (unit U2; `docs/board-plan.md`, section "brd-delay"; ledger `board` `phase_board_delay`): the
feature table, Phase 1's report (screen part A, zero renders and zero separations) and Phase 3's one held-out read.

    $MAIN -m learn.board_delay_screen features --source dev  --data-dir ~/ndsp-presets   # brd-fx dev (in-sample, B4)
    $MAIN -m learn.board_delay_screen features --source e1e  --data-dir ~/ndsp-presets   # E1e, filtered by B2
    $MAIN -m learn.board_delay_screen features --source bank [--shard k/n] --data-dir ~/ndsp-presets   # the bank's dry stems
    $MAIN -m learn.board_delay_screen features --source twins --data-dir ~/ndsp-presets  # Phase 2's twins (after `separate`)
    $MAIN -m learn.board_delay_screen screen-a --data-dir ~/ndsp-presets                 # screen-a.json, once (B3: a report)
    $MAIN -m learn.board_delay_screen held-out --data-dir ~/ndsp-presets                 # refused: stopped (amendment 1)

Sources (SOURCES): `dev` (brd-fx dev's 36 forms: in-sample for the measure's constants, beside only), `e1e` (B2's filter
applied: the clips outside every pool DI file and session; the rest are counted, never read), `bank` (the stem-pairs
bank's usable dry stems; their mixes recomputed by `stem_pairs.mix_of`), `twins` (Phase 2's), `held-out` (the 28 brd-fx
page forms; only after the freeze, once). A row's features are `echo_asym.measure` on the stem and the mix (and the
rebuilt guitar where the product made one, beside), with the window's exposure (lufs stem - lufs mix). D1 (the
product's `--delay-reader`) is beside on the same forms where its library allows.

The held-out loader refuses while `phase_board_delay_stopped` is sealed (amendment 1, 2026-12-09: the user's park;
the 28 songs stay unread). Otherwise (B1) it refuses unless the freeze is sealed and unchanged, and refuses a second
read. It reads the page draw's truth and the work folders' audio; it never opens brd-fx's set/*.json. No numpy at
import.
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
from learn import echo_asym as EA  # noqa: E402  (stdlib at import)

SOURCES = ("dev", "e1e", "bank", "twins", "held-out")
TRAIN_SOURCES = ("e1e", "bank", "twins")  # FIT_RULE: dev and the held-out set never train or tune
SIGNALS = ("stem", "mix", "rebuilt")
D1_LABEL_HELD_OUT = "already computed by brd-fx (its setter read these stems' cepstrum): beside, deciding nothing (B1)"
D1_NOT_E1E = "not computed: D1's neighbour library is E1e's own items"


def screen_root(data=None):
    return D.part_root("screen", data)


def features_path(source, data=None, shard=None):
    s = f"-{shard[0]}of{shard[1]}" if shard else ""
    return screen_root(data) / "features" / f"{source}{s}.jsonl"


# --- one row ------------------------------------------------------------------------------------------------------------------

def summary(m):
    """(Pure.) echo_asym.measure's record without its curve."""
    return {"time_ms": m["time_ms"], "features": {k: float(v) for k, v in m["features"].items()},
            "starts": m["starts"]}


def exposure_db(stem, mix):
    """The window's exposure as the product records it: lufs(stem) - lufs(mix)."""
    import numpy as np

    from learn import song_aug as SA

    return float(SA.lufs(np.asarray(stem, np.float64))) - float(SA.lufs(np.asarray(mix, np.float64)))


def features_row(stem, mix, rebuilt=None, measure=None, exposure=None):
    """A form's reads: the measure on the stem, the mix and (beside) the rebuilt guitar; the exposure. -> {"stem",
    "mix", "rebuilt", "exposure_db"}."""
    measure = measure or EA.measure
    exposure = exposure or exposure_db
    return {"stem": summary(measure(stem)), "mix": summary(measure(mix)),
            "rebuilt": summary(measure(rebuilt)) if finite(rebuilt) else None,
            "exposure_db": float(exposure(stem, mix))}


def finite(y):
    """A beside signal is read only when present and finite (a non-finite rebuild is the product's fallback, not a
    data fault of the read)."""
    if y is None:
        return False
    import numpy as np

    return bool(np.isfinite(np.asarray(y, np.float64)).all())


def truth_of(settings):
    """(Pure.) A form's delay truth from its settings: (wet, time ms, mix, feedback, reverb on)."""
    from learn import product_rebuild as PR

    on = PR.effect_on(settings.get("delay/delayActive"))
    rv = PR.effect_on(settings.get("reverb/reverbActive"))
    if not on:
        return False, None, None, None, rv
    return True, float(settings["delay/delayTime"]), float(settings["delay/delayMix"]), \
        float(settings["delay/delayFeedback"]), rv


def row_problems(row):
    """(Pure.) A data fault in a row (DLS-broken's 'non-finite, misaligned, missing'), or None."""
    for sig in ("stem", "mix"):
        r = row.get(sig)
        if not r:
            return f"{row.get('id')}: no {sig} read"
        bad = [k for k, v in r["features"].items() if not math.isfinite(v)]
        if bad:
            return f"{row.get('id')}: non-finite {sig} features {bad}"
    if row.get("exposure_db") is None or not math.isfinite(row["exposure_db"]):
        return f"{row.get('id')}: no exposure"
    return None


# --- D1 beside (the product's --delay-reader, read without writing its folder) -----------------------------------------------

_D1 = {}


def d1_lib():
    """D1's neighbour library (product_path.cmd_delay's: T0's items and features), loaded once."""
    import numpy as np

    from learn import fx_t0 as T0

    if not _D1:
        z = np.load(T0.out_dir() / "features.npz")
        its, _ = T0.items()
        if [it["i"] for it in its] != list(z["i"]):
            raise SystemExit("T0's items differ from its features")
        L = [T0.labels(it["settings"]) for it in its]
        _D1.update({"z": z["target"], "Y": {c: np.array([x[c] for x in L]) for c in L[0]},
                    "amps": np.array([it["amp"] for it in its]),
                    "j": [T0.FEATURES.index(f) for f in T0.OWN["delay"]]})
    return _D1


def d1_read(stem, amp, lib=None):
    """D1's on/off and time on a stem (product_path.cmd_delay's computation, its delay_rule; no file written)."""
    import numpy as np

    from learn import fx_reader as FX
    from learn import fx_t0 as T0
    from learn import product_path as PPATH

    lib = lib or d1_lib()
    stem = np.asarray(stem, np.float64)
    j, Y = lib["j"], lib["Y"]
    sel = np.where(lib["amps"] == amp)[0]
    q = np.asarray(T0.features(stem), np.float64)[j][None]
    nb = sel[T0.neighbours(lib["z"][sel][:, j], q)[0]]
    vote = float(np.mean(Y["don"][nb]))
    t = Y["dtime"][nb]
    t = t[np.isfinite(t)]
    knn = float(2 ** np.median(t)) if len(t) else float(2 ** np.nanmedian(Y["dtime"]))
    half = len(stem) // 2
    halves = (FX.cep_pick(FX.cepstrum(stem[:half]))[0], FX.cep_pick(FX.cepstrum(stem[half:]))[0])
    whole = FX.cep_pick(FX.cepstrum(stem))[0]
    on, ms, which = PPATH.delay_rule(vote, halves, whole, knn)
    return {"on": bool(on), "time_ms": ms, "vote": vote, "time_from": which}


# --- the sources (zero renders) -------------------------------------------------------------------------------------------------

def dev_forms(data=None):
    """brd-fx dev's forms with their truth (wet twins, dry songs, the out-of-family digital twins) and folders."""
    from learn import board_fx as F
    from learn import board_fx_run as RUN

    draw = json.loads((F.part_root("dev", data) / "draw.json").read_text())
    plan = json.loads((RUN.run_root(data) / "plan.json").read_text())
    songs = {s["tag"]: s for s in draw["songs"]}
    out = []
    for f in plan["forms"]:
        s = songs[f["tag"]]
        blk = s.get("block") or {}
        has = "delay" in (f.get("effects") or [])
        wet = f["of"] in ("wet", "oof") and has
        row = {"id": f["form"], "source": "dev", "of": f["of"], "session": s["session"], "di": s["di"],
               "cls": s["cls"], "amp": s.get("amp"), "wet": wet, "reverb": f["of"] == "wet" and
               "reverb" in (f.get("effects") or []), "true_ms": float(blk["delay/delayTime"]) if wet else None,
               "true_mix": float(blk["delay/delayMix"]) if wet else None,
               "true_fb": float(blk["delay/delayFeedback"]) if wet else None, "level": s.get("level"),
               "tempo": s.get("tempo"), "dir": str(RUN.form_dir(f, data))}
        if f["of"] == "oof":
            row["note"] = "an out-of-family digital twin (pedalboard's Delay at the in-family block's settings)"
        out.append(row)
    return out


def e1e_clips():
    """E1e's 770 clips with their truth and keys (fx_t0.items: the wide draws' settings)."""
    from learn import fx_t0 as T0

    its, _ = T0.items()
    out = []
    for it in its:
        wet, t, mx, fb, rv = truth_of(it["settings"])
        out.append({"i": it["i"], "id": f"e1e-{it['i']}", "source": "e1e", "session": it["song"],
                    "di": it["section"].split("@")[0], "amp": it["amp"], "cls": it.get("base"), "wet": wet,
                    "true_ms": t, "true_mix": mx, "true_fb": fb, "reverb": rv})
    return out


def e1e_rows(data=None):
    """E1e as B2 filters it. -> (kept clips, counts left out)."""
    from learn import board_delay_page as PG

    pool = PG.pool_units(data)
    return D.e1e_keep(e1e_clips(), [r["di"] for r in pool], [r["session"] for r in pool])


def bank_pairs():
    """The stem-pairs bank's usable pairs (data.json's, P3 and P4 drops out) with their plan rows."""
    from learn import stem_pairs as SP

    root = pathlib.Path(B.DATA) / "learn" / "stem-pairs"
    pth = SP.paths(root)
    plan = SP.load(pth["plan"])
    usable = {p["id"] for p in SP.load(pth["data"])["pairs"]}
    wins = {w["id"]: w for w in plan["windows"]}
    out = []
    for p in plan["pairs"]:
        if p["id"] not in usable:
            continue
        w = wins[p["window"]]
        out.append({"id": f"bank-{p['id']}", "pair": p, "source": "bank", "session": p["backing"]["session"],
                    "di": w["di"], "amp": p["label"]["amp"], "cls": p["label"]["cls"], "wet": False,
                    "true_ms": None, "true_mix": None, "true_fb": None, "reverb": False})
    return out, root


# --- the feature table (zero renders) -------------------------------------------------------------------------------------------

def done_ids(source, data=None):
    d = screen_root(data) / "features"
    out = set()
    for p in sorted(d.glob(f"{source}*.jsonl")) if d.exists() else []:
        out |= {json.loads(x)["id"] for x in p.read_text().splitlines() if x.strip()}
    return out


def append(p, row):
    p = pathlib.Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a") as fh:
        fh.write(json.dumps(row, default=float) + "\n")


def do_features(source, data=None, shard=None, log=print):
    """One source's rows (resumable: a row written is done). Zero renders, zero separations."""
    import numpy as np

    done = done_ids(source, data)
    out = features_path(source, data, shard)
    k, n = shard or (0, 1)
    t0 = time.time()
    if source == "dev":
        for i, r in enumerate(dev_forms(data)):
            if r["id"] in done or i % n != k:
                continue
            d = pathlib.Path(r.pop("dir"))
            w = np.load(d / "window.npz")
            rb = np.load(d / "rebuilt.npy") if (d / "rebuilt.npy").exists() else None
            row = {**r, **features_row(w["stem"], w["mix"], rb)}
            fp = d.parents[1] / "features" / f"{r['id']}.json"
            if fp.exists() and "d1" in json.loads(fp.read_text()):
                d1 = json.loads(fp.read_text())["d1"]
                row["d1"] = {"on": bool(d1.get("on")), "time_ms": d1.get("time_ms"), "vote": d1.get("vote"),
                             "from": "brd-fx's stored D1 read"}
            append(out, row)
    elif source == "e1e":
        from learn import fx_t1 as T1

        kept, left = e1e_rows(data)
        log(f"e1e: {len(kept)} clips kept by B2, left out {left}")
        for i, c in enumerate(kept):
            if c["id"] in done or i % n != k:
                continue
            z = np.load(pathlib.Path(T1.e1e()) / "audio" / f"{c['i']:07d}.npz")
            append(out, {**c, **features_row(z["stem"], z["mix"]), "d1": {"note": D1_NOT_E1E}})
    elif source == "bank":
        from learn import stem_pairs as SP

        pairs, root = bank_pairs()
        pth = SP.paths(root)
        for i, r in enumerate(pairs):
            if r["id"] in done or i % n != k:
                continue
            p = r.pop("pair")
            stem = np.load(pth["stems"] / f"{p['id']}.npy")
            mid, _ = SP.mix_of(np.load(pth["renders"] / f"{p['id']}.npy"), np.load(pth["bank"] /
                                                                                     f"{p['backing']['sid']}.npy"), p)
            row = {**r, **features_row(stem, mid)}
            row["d1"] = d1_read(stem, r["amp"])
            append(out, row)
            if i % 200 == 0:
                log(f"bank {k}/{n}: {i + 1}/{len(pairs)} ({time.time() - t0:.0f} s)")
    elif source == "twins":
        from learn import board_delay_twins as TW

        for r in TW.built_forms(data):
            if r["id"] in done or i_skip(r, k, n):
                continue
            stem, mix = TW.form_audio(r, data)
            append(out, {**{x: r[x] for x in r if x not in ("paths",)}, **features_row(stem, mix)})
    else:
        raise SystemExit(f"no source {source!r} here (the held-out set reads only through `held-out`)")
    log(f"FEATURES {source} {k}/{n} DONE ({time.time() - t0:.0f} s)")


def i_skip(r, k, n):
    """(Pure.) A twin form's shard: by its twin's index."""
    return int(r.get("index", 0)) % n != k


def load_rows(source, data=None):
    d = screen_root(data) / "features"
    rows = []
    for p in sorted(d.glob(f"{source}*.jsonl")) if d.exists() else []:
        rows += [json.loads(x) for x in p.read_text().splitlines() if x.strip()]
    return rows


def training_rows(data=None):
    """FIT_RULE's training rows: the twins, the bank's dry stems and E1e as B2 filters it (its kept clips only)."""
    kept = {c["id"] for c in e1e_rows(data)[0]}
    rows = [r for r in load_rows("e1e", data) if r["id"] in kept] + load_rows("bank", data) + load_rows("twins", data)
    bad = [why for why in (row_problems(r) for r in rows) if why]
    if bad:
        raise SystemExit(f"{len(bad)} rows with a data fault, e.g. {bad[:3]}")
    return rows


# --- Phase 1: screen part A (a report; B3) ---------------------------------------------------------------------------------------

def time_rows(rows, signals=SIGNALS):
    """(Pure.) Time within 10% and within 5% on the delay-on rows with a true time in 60 to 800 ms, per signal."""
    lo, hi = EA.LAG_MS
    wet = [r for r in rows if r["wet"] and r.get("true_ms") and lo <= r["true_ms"] <= hi]
    out = {"delay_rows": len(wet), "out_of_range": sum(1 for r in rows if r["wet"] and r.get("true_ms")
                                                       and not lo <= r["true_ms"] <= hi)}
    for sig in signals:
        have = [r for r in wet if r.get(sig)]
        out[sig] = {"rows": len(have),
                    "within_10": sum(1 for r in have if EA.time_hit(r[sig]["time_ms"], r["true_ms"], D.TIME_TOL)),
                    "within_5": sum(1 for r in have if EA.time_hit(r[sig]["time_ms"], r["true_ms"],
                                                                   D.TIME_TOL_TIGHT))}
    return out


def rule_rows(rows, on_of):
    """(Pure.) A fixed rule's catch (per delay-on row, any on-call), true-on (time within 10%) and false-on rates."""
    wet = [r for r in rows if r["wet"]]
    dry = [r for r in rows if not r["wet"]]
    ons = [(r, on_of(r)) for r in rows]
    return {"wet": len(wet), "dry": len(dry),
            "catch": sum(1 for r, o in ons if r["wet"] and o["on"]),
            "true_on": sum(1 for r, o in ons if r["wet"] and o["on"] and EA.time_hit(o.get("time_ms"), r["true_ms"])),
            "false_on": sum(1 for r, o in ons if not r["wet"] and o["on"])}


def classic(r):
    return {"on": EA.classic_on(r["stem"]["features"]), "time_ms": r["stem"]["time_ms"]}


def d1_of(r):
    d1 = r.get("d1") or {}
    return {"on": bool(d1.get("on")), "time_ms": d1.get("time_ms")}


def by_session(rows, scores, threshold, held_sessions):
    """(Pure.) Per backing session: rows, delay rows, on-calls, true-ons; the held-out set's sessions apart (B2)."""
    out = {"held_out_sessions": {}, "other": {}}
    hs = {D.session_name(s) for s in held_sessions}
    for s in sorted({D.session_name(r["session"]) for r in rows}):
        sub = [(r, x) for r, x in zip(rows, scores) if D.session_name(r["session"]) == s and x is not None]
        rec = {"rows": len(sub), "delay": sum(1 for r, _ in sub if r["wet"]),
               "on": sum(1 for _, x in sub if x >= threshold),
               "true_on": sum(1 for r, x in sub if r["wet"] and x >= threshold
                              and EA.time_hit(r["stem"]["time_ms"], r["true_ms"]))}
        out["held_out_sessions" if s in hs else "other"][s] = rec
    return out


def transfer_row(weights, rows, note):
    """B2's transfer row: a fit's scores on rows it never saw (X forms): the AUC, and at its threshold the true-ons,
    wrong times and false-ons."""
    from learn import board_delay_fit as FIT

    ds = FIT.predict_logistic(weights["classifier"], FIT.matrix(rows)).tolist()
    dr = FIT.op_rows(rows, ds)
    th = weights["threshold"]
    return {"note": note, "auc": FIT.auc_rows(rows, ds), "threshold": th, "at_threshold": {
        "true_on": sum(1 for x in dr if x["wet"] and x["score"] >= th and x["time_ok"]),
        "wrong_time": sum(1 for x in dr if x["wet"] and x["score"] >= th and not x["time_ok"]),
        "false_on": sum(1 for x in dr if not x["wet"] and x["score"] >= th),
        "wet": sum(1 for x in dr if x["wet"]), "dry": sum(1 for x in dr if not x["wet"])}}


def screen_a(rows, held_sessions=()):
    """Phase 1's report (SCREEN_A_RULE) from the feature rows (dev, e1e kept, bank). -> the report; never a cell (B3)."""
    from learn import board_delay_fit as FIT

    train = [r for r in rows if r["source"] in ("e1e", "bank")]
    dev = [r for r in rows if r["source"] == "dev"]
    rep = {"schema": D.SCHEMAS["screen-a"], "rule": D.SCREEN_A_RULE, "then": D.SCREEN_A_RULE["then"],
           "counts": {s: {"rows": sum(1 for r in rows if r["source"] == s),
                          "delay": sum(1 for r in rows if r["source"] == s and r["wet"])} for s in ("dev", "e1e", "bank")},
           "time": {s: time_rows([r for r in rows if r["source"] == s]) for s in ("dev", "e1e")}}
    rep["time"]["dev"]["note"] = "in-sample for the measure's constants (B4): beside only"
    if any(r["wet"] for r in train) and not all(r["wet"] for r in train):
        weights, fit = FIT.fit_all(train)
        rep["cv"] = {k: fit[k] for k in ("auc", "operating_point", "beside_wet_shares", "level_tests", "false_on_bank",
                                         "bank_rows", "wet_share")}
        rep["cv"]["curve"] = fit["curve"]
        sc = FIT.cv_scores(train, "session")
        rep["by_session"] = by_session(train, sc, weights["threshold"], held_sessions)
        if dev:
            rep["transfer_e1e_to_x"] = transfer_row(
                weights, dev, "fitted on E1e (filtered) and the bank (original plugin); read on brd-fx dev (X), "
                              "in-sample for the measure's constants (B4): beside, never a projection")
    rep["classic_beside"] = {s: rule_rows([r for r in rows if r["source"] == s], classic) for s in ("dev", "e1e", "bank")}
    rep["d1_beside"] = {"dev": rule_rows(dev, d1_of), "bank": rule_rows([r for r in rows if r["source"] == "bank"],
                                                                       d1_of), "e1e": D1_NOT_E1E}
    rep["limits"] = list(D.LIMITS)
    return rep


# --- Phase 3: the one held-out read (B1, B5) -------------------------------------------------------------------------------------

def held_out_path(data=None):
    return screen_root(data) / "held-out-read.json"


def broken_paths(data=None):
    """The DLS-broken records so far, in order (each holds the fault and the freeze's sha256 only)."""
    d = screen_root(data)
    return sorted(d.glob("held-out-broken-*.json"), key=lambda x: int(x.stem.rsplit("-", 1)[1])) if d.exists() else []


def stop_refusal(entry):
    """(Pure.) Amendment 1: while phase_board_delay_stopped is sealed, the held-out set stays unread. -> why, or None."""
    s = D.stopped(entry)
    if s:
        return (f"{D.KEY_STOPPED} is in the ledger ({s.get('code')}, decided by the user on "
                f"{(s.get('decided') or {}).get('date')}): the held-out set stays unread; it reopens only by a sealed "
                "amendment naming the reopen condition met (board_delay.REOPEN)")
    return None


def held_out_refusal(entry, path, freeze_sha=None, broken=()):
    """(Pure apart from the paths.) Why the held-out set may not be read now, or None. Refused while the stop is sealed
    (amendment 1). Read once (B1): refused when the read exists or is sealed; a rerun follows only DLS-broken records,
    each under this same freeze (review fix 3)."""
    why = stop_refusal(entry)
    if why:
        return why
    if pathlib.Path(path).exists():
        return f"{path} exists: the held-out set is read once (B1)"
    if (entry or {}).get(D.KEY_SCREEN_OUT):
        return f"{D.KEY_SCREEN_OUT} is in the ledger: the held-out set is read once (B1)"
    for b in broken:
        r = json.loads(pathlib.Path(b).read_text())
        if r.get("code") != "DLS-broken" or r.get("freeze_sha256") != freeze_sha:
            return f"{b}: an earlier read under another freeze or not DLS-broken: no rerun (B1)"
    return None


def held_out_kind(song):
    """(Pure.) A held-out form's kind (B6): 'delay', 'reverb-only' (a wet form with no delay) or 'dry'."""
    if song["form"] == "dry":
        return "dry"
    return "delay" if "delay" in (song.get("effects") or []) else "reverb-only"


def held_out(data=None, entry=None):
    """The held-out forms with their truth and audio folders, after the freeze, once (B1). -> (forms, freeze, freeze
    sha256, weights)."""
    from learn import board_delay_fit as FIT
    from learn import board_fx_page as FP
    from learn import product_parity as PP

    entry = PP.main_entry() if entry is None else entry
    why = stop_refusal(entry)                       # amendment 1: before the freeze or any file
    if why:
        raise SystemExit(why)
    fz, weights, fz_sha = FIT.sealed_freeze(data, entry)
    why = held_out_refusal(entry, held_out_path(data), fz_sha, broken_paths(data))
    if why:
        raise SystemExit(why)
    draw = FP.sealed_page_draw(data, entry)
    plan = FP.load_plan(data, entry)
    songs = {s["page_tag"]: s for s in draw["songs"]}
    forms = []
    for f in plan["forms"]:
        s = songs[f["form"]]
        blk = s.get("block") or {}
        kind = held_out_kind(s)
        forms.append({"id": f["form"], "source": "held-out", "session": s["session"], "di": s["di"], "cls": s["cls"],
                      "amp": s.get("amp"), "kind": kind, "wet": kind == "delay",
                      "true_ms": float(blk["delay/delayTime"]) if kind == "delay" else None,
                      "level": s.get("level"), "tempo": s.get("tempo"), "dir": str(FP.form_dir(f, data))})
    return forms, fz, fz_sha, weights


def read_held_out(forms, weights, measure_row, supply, d1=None):
    """(Pure apart from the measure.) The held-out read. Every form is measured first; a data fault returns the fault
    alone (DLS-broken: no detector output, count or form is kept, review fix 3). Else the detector on each form, the
    counts (B6), D1 beside (B1's label), the projection (SIZE_RULE) and the DLS cell. measure_row(form) -> features_row's
    dict (with its window's sha256); d1(form) -> D1's read. -> the read's body."""
    from learn import board_delay_fit as FIT

    rows = []
    for f in forms:
        try:
            r = {**f, **measure_row(f)}
        except (OSError, KeyError, ValueError) as e:
            return {"code": "DLS-broken", "broken": f"{f['id']}: {type(e).__name__}: {e}"}
        why = row_problems(r)
        if why:
            return {"code": "DLS-broken", "broken": why}
        rows.append(r)
    for r in rows:
        det = FIT.detect(r, weights)
        r.update({"detector": det, "on": det["on"],
                  "time_ok": bool(r["wet"] and det["on"] and EA.time_hit(det["time_ms"], r["true_ms"])),
                  "on_beat": D.on_beat(r["true_ms"], r.get("tempo")) if r["wet"] else None})
        if d1 is not None:
            try:
                r["d1"] = d1(r)
            except (OSError, KeyError, ValueError, SystemExit) as e:
                r["d1"] = {"on": False, "error": f"{type(e).__name__}: {e}"}
    counts = D.held_out_counts(rows)
    proj = D.projection(counts["catch"] or 0.0, supply["false_on_bank"], supply["supply"],
                        catch_k=sum(1 for r in rows if r["wet"] and r["on"]), catch_n=counts["wet"])
    out = D.dls_outcome(counts, proj["cards_after_cj"])
    out.update({"schema": D.SCHEMAS["held-out-read"], "wording": D.HELD_OUT_WORDING, "projection": proj,
                "supply": supply, "forms": [{k: r.get(k) for k in ("id", "kind", "cls", "session", "on", "time_ok",
                                                                    "on_beat", "detector", "d1", "true_ms", "level",
                                                                    "window_sha256")}
                                            for r in rows],
                "d1_beside": {"label": D1_LABEL_HELD_OUT,
                              "rows": rule_rows(rows, d1_of) if d1 is not None and rows else None},
                "time_tight": sum(1 for r in rows if r["wet"] and r["on"]
                                  and EA.time_hit(r["detector"]["time_ms"], r["true_ms"], D.TIME_TOL_TIGHT)),
                "rebuilt_beside": time_rows(rows, ("rebuilt",)) if rows else None})
    return out


def broken_record(out, fz_sha, attempt):
    """(Pure.) A DLS-broken record: the fault and the freeze's sha256 only (B1: nothing of the read itself)."""
    return {"schema": D.SCHEMAS["held-out-broken"], "code": "DLS-broken", "broken": out["broken"],
            "freeze_sha256": fz_sha, "attempt": attempt, "then": next(c["then"] for c in D.DLS_TABLE
                                                                      if c["code"] == "DLS-broken"),
            "time": time.strftime("%Y-%m-%d %H:%M:%S")}


def do_held_out(data=None, entry=None, log=print):
    """Phase 3: the held-out read -> held-out-read.json (written once; sealed next as phase_board_delay_screen_outcome),
    or on a data fault held-out-broken-<k>.json (the fault only; fix the data and rerun under the same freeze)."""
    import numpy as np

    from learn import product_parity as PP

    entry = PP.main_entry() if entry is None else entry
    forms, fz, fz_sha, weights = held_out(data, entry)
    report = json.loads((D.part_root("freeze", data) / "report.json").read_text())   # checked by the freeze
    supply = {"supply": fz["census"]["supply"]["fresh"], "false_on_bank": report["false_on_bank"],
              "tiers": fz["census"]["tiers"], "census_sha256": fz["census"]["sha256"]}

    def measure_row(f):
        d = pathlib.Path(f["dir"])
        w = np.load(d / "window.npz")
        rb = np.load(d / "rebuilt.npy") if (d / "rebuilt.npy").exists() else None
        return {**features_row(w["stem"], w["mix"], rb), "window_sha256": B.file_sha(d / "window.npz")}

    def d1(f):
        w = np.load(pathlib.Path(f["dir"]) / "window.npz")
        return d1_read(np.asarray(w["stem"], np.float64), f["amp"])

    out = read_held_out(forms, weights, measure_row, supply, d1)
    if out["code"] == "DLS-broken":
        k = len(broken_paths(data))
        p = screen_root(data) / f"held-out-broken-{k}.json"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(broken_record(out, fz_sha, k), indent=1) + "\n")
        log(f"DLS-broken: {out['broken']} ({p.name}); fix the data and rerun with freeze.json unchanged")
        return out
    out.update({"freeze_sha256": fz_sha, "broken_before": len(broken_paths(data)),
                "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    p = held_out_path(data)
    if p.exists():
        raise SystemExit(f"{p} exists: read once")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, indent=1, default=float) + "\n")
    log(f"{out['code']}: {json.dumps(out.get('counts'))[:400]}; for the ledger's {D.KEY_SCREEN_OUT}: sha256 "
        f"{B.file_sha(p)}")
    return out


# --- the command line ---------------------------------------------------------------------------------------------------------

def cmd(a):
    if a.cmd == "features":
        do_features(a.source, a.data_dir, a.shard)
    elif a.cmd == "screen-a":
        from learn import board_delay_page as PG

        p = screen_root(a.data_dir) / "screen-a.json"
        if p.exists():
            raise SystemExit(f"{p} exists: written once")
        rows = load_rows("dev", a.data_dir) + load_rows("e1e", a.data_dir) + load_rows("bank", a.data_dir)
        kept = {c["id"] for c in e1e_rows(a.data_dir)[0]}
        rows = [r for r in rows if r["source"] != "e1e" or r["id"] in kept]
        bad = [why for why in (row_problems(r) for r in rows) if why]
        if bad:
            raise SystemExit(f"{len(bad)} rows with a data fault (DLS-broken's kind), e.g. {bad[:3]}")
        held = sorted({u["session"] for u in PG.pool_units(a.data_dir)})
        rep = screen_a(rows, held)
        rep["time_written"] = time.strftime("%Y-%m-%d %H:%M:%S")
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(rep, indent=1, default=float) + "\n")
        print(f"screen-a.json sha256 {B.file_sha(p)} (after its audit: {D.KEY_SCREEN_A})")
    elif a.cmd == "held-out":
        do_held_out(a.data_dir)


def main(argv=None):
    from learn import board_build as BB

    ap = argparse.ArgumentParser(prog="learn.board_delay_screen", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("features")
    p.add_argument("--source", required=True, choices=SOURCES[:4])
    p.add_argument("--shard", type=BB.shard, default=None)
    p.add_argument("--data-dir", default=None)
    for name in ("screen-a", "held-out"):
        q = sub.add_parser(name)
        q.add_argument("--data-dir", default=None)
    a = ap.parse_args(argv)
    cmd(a)


if __name__ == "__main__":
    main()
