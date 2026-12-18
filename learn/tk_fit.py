"""Tone King X groundwork, unit U3 (`learn/board_tk.py` holds every rule, schema, signature and guard used here; ledger
`board` `phase_board_tk`): the unit census, the fits' draw, the fits to real recordings and their report.

    $MAIN -m learn.tk_fit census --data-dir ~/ndsp-presets             # -> fit/census.json (zero renders)
    $MAIN -m learn.tk_fit draw --data-dir D                            # -> fit/draw.json; its sha256 is KEY_FIT_DRAW's
    $MAIN -m learn.tk_fit fit [--shard k/n] --data-dir D               # HELD: Phase C's fits in draw order; resumes
    $MAIN -m learn.tk_fit fit --rerun | --more clean=3 [--shard k/n]   # HELD: TKC-thin's and TKC-open's next steps
    $MAIN -m learn.tk_fit report --data-dir D                          # HELD: TKC, the channel cell, the centres

The fits are labels, not a measurement. Only the draw's first unit of each class on Rhythm (and TKS-more's one) runs before
brdi-1 is read, as part of A2 (`tk_route.check` calls `fit_one`); `board_tk.require_fit` holds every other one.

The census's inputs are read only: brd-dial's sealed census (its kept labels), `stem_pairs.labels_by_key` and
`full_controls_c3r.read_units`, which read one data root, `pipeline_fix.DATA`; another `data` is refused. The draw is
rebuilt whenever its command runs again: the same body is accepted, another one refused, and nothing is overwritten.

A fit's run folder keeps its two fresh renders (`KEPT`, float64, about 4 MB each), so the held half is read from the very
audio the search judged: a kept render counts only while its sha256 is the stored record's, else it is rendered again,
fresh, and counted.

Standard library at import. No song path, setting or centre is printed or stored here. Tests: tests/test_tk_fit.py.
"""

from __future__ import annotations

import argparse
import functools
import hashlib
import json
import math
import os
import pathlib
import random
import sys

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board_tk as T  # noqa: E402  (stdlib at import)

UNIT_SETS = ("cap1", "n12", "goat")                # FIT_UNIT_RULE: two sets of amp captures and GOAT; never BKS
SEARCH_HALF, HELD_HALF = "A", "B"                  # FIT_RULE
FRESH = ("start", "final")                         # the two fresh renders `keep` hands over
KEPT = "kept-{which}.npy"                          # in a fit's run folder, beside board_tk.RUN_FILES


def dumps(doc):
    return json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False, default=float) + "\n"


def sha_text(text):
    return hashlib.sha256(text.encode()).hexdigest()


def write_once(path, doc):
    """Writes a record atomically; the same body already there is accepted, another one refused. -> its sha256."""
    from learn import stem_pairs as SP

    text = dumps(doc)
    if path.exists():
        if path.read_text() != text:
            raise SystemExit(f"{path.name} is written once, and the one there is not this one")
    else:
        SP.write_atomic(path, text)
    return sha_text(text)


# --- the census (zero renders; read only) -------------------------------------------------------------------------------

@functools.lru_cache(maxsize=1)
def _all_read_units():
    from learn import full_controls_c3r as R

    return R.read_units(R.state())


def read_rows(data=None):
    """`full_controls_c3r.read_units` (cached). It reads one data root only: another `data` is refused."""
    from learn import pipeline_fix as P

    if T.data_root(data).resolve() != pathlib.Path(P.DATA).expanduser().resolve():
        raise SystemExit("the units' recordings are read from pipeline_fix.DATA only: give that data root")
    return _all_read_units()


def dial_labels(data=None):
    """brd-dial's kept label keys and their counts, from its census as sealed on main, each still a stored label
    (`stem_pairs.labels_by_key`). -> ([key], {"amp|cls": n})."""
    from learn import board_dial as D
    from learn import dial_fans as F
    from learn import stem_pairs as SP

    text = F.census_path(data).read_text()
    if sha_text(text) != ((T.board_entry() or {}).get(D.KEY_CENSUS) or {}).get("sha256"):
        raise SystemExit(f"brd-dial's census is not the one {D.KEY_CENSUS} sealed")
    doc, stored = json.loads(text), SP.labels_by_key()
    gone = [k for k in doc["labels"] if k not in stored]
    if gone:
        raise SystemExit(f"{len(gone)} of brd-dial's kept labels are no longer stored")
    return list(doc["labels"]), dict(doc["counts"]["labels"]["by_amp_cls"])


def unit_row(label, ru):
    """(Pure.) One census row in brd-dial's comparable names (`dial_fans.pool_side`'s form). label: the label's key; ru:
    its `read_units` row. The band is the one that recorded the DI, never the capture's creator."""
    from learn import board_dial as D
    from learn import full_controls_c3r as R

    prt = ru["prt"]
    di = D.norm_di(prt["di"])
    return {"unit": ru["unit"], "set": ru["set"], "cls": prt["cls"], "label": label, "di": di,
            "session": di if di.startswith("goat/") else D.norm_session(str(prt["di"]).split("@")[0].rsplit("/", 1)[0]),
            "band": D.norm_band(R.player_of(ru["set"], prt)) or None, "creator": prt.get("creator"), "lag": ru["lag"]}


def rows_of_labels(labels, counts, units):
    """(Pure.) FIT_UNIT_RULE: each kept label matched to its one read unit. Refuses a label without exactly one, a unit of
    another set (BKS is a held-out set), a unit without a lag, and classes that are not brd-dial's counts."""
    by, rows, tally = {}, [], {}
    for ru in units:
        by.setdefault((ru["unit"], ru["amp"]), []).append(ru)
    for key in labels:
        unit, amp = key.rsplit("|", 1)
        got = by.get((unit, amp), [])
        if len(got) != 1:
            raise SystemExit(f"{key}: {len(got)} read units, not one")
        if got[0]["set"] not in UNIT_SETS:
            raise SystemExit(f"{key}: a {got[0]['set']} unit; the fits take {', '.join(UNIT_SETS)} only")
        if got[0]["lag"] is None:
            raise SystemExit(f"{key}: no lag")
        rows.append(unit_row(key, got[0]))
        cell = f"{amp}|{rows[-1]['cls']}"
        tally[cell] = tally.get(cell, 0) + 1
    if tally != {k: n for k, n in counts.items() if n}:
        raise SystemExit("the units' classes are not brd-dial's census counts")
    return rows


def kept_units(data=None):
    labels, counts = dial_labels(data)
    return rows_of_labels(labels, counts, read_rows(data))


def protected_songs(data=None):
    """brd-dial's own loaders: the 32 built songs and the released ones (`board_tk.leak_table` refuses another count)."""
    from learn import dial_fans as F

    return F.built_songs(data) + F.released(data)


def census_body(rows, songs):
    """(Pure.) LEAK_RULE, then DISTINCT_RULE. -> the census record; refuses if a leak is left."""
    why, kinds = {}, {}
    of_label = {r["label"]: r["unit"] for r in rows}
    for h in T.leak_table(songs, rows):
        unit = of_label[h["pool"]] if h["what"] == "label" else h["pool"]
        why.setdefault(unit, set()).add(h["kind"])
    for k in (k for ks in why.values() for k in ks):
        kinds[k] = kinds.get(k, 0) + 1
    kept, twins = T.distinct_units([r for r in rows if r["unit"] not in why])
    left = T.leak_table(songs, kept)
    if left:
        raise SystemExit(f"{len(left)} leaks are left in the census")
    counts, creators = {}, {}
    for c in T.CLASSES:
        of = {}
        for r in kept:
            if r["cls"] == c:
                of.setdefault(r["set"], []).append(r["creator"])
        counts[c] = {s: len(v) for s, v in sorted(of.items())}
        creators[c] = {s: len({x for x in v if x}) for s, v in sorted(of.items())}
    return {"schema": T.SCHEMAS["census"][0], "units": kept,
            "dropped": [{"unit": u, "why": "leak: " + ", ".join(sorted(ks))} for u, ks in sorted(why.items())] + twins,
            "leaks": left, "leak_kinds": dict(sorted(kinds.items())), "counts": counts, "creators": creators, "renders": 0}


def census(data=None):
    T.require_phase("C0")
    rec = census_body(kept_units(data), protected_songs(data))
    write_once(T.path_of("census", data), rec)
    return rec


# --- the draw ---------------------------------------------------------------------------------------------------------------

def fit_rows(units):
    """(Pure.) {class: [unit]} -> the fits in order: unit by unit, the classes in turn, both channels. So the first
    FIRST_FITS, which set the budget, hold both classes equally."""
    n = max((len(us) for us in units.values()), default=0)
    return [{"unit": units[c][i], "cls": c, "channel": ch} for i in range(n) for c in T.CLASSES
            if i < len(units.get(c, ())) for ch in T.CHANNELS]


def draw(census, seed=T.TK_SEED):
    """(Pure.) FIT_DRAW_RULE on a census record. -> the draw record's fields, less `census_sha256`."""
    drawn, reserve = {}, {}
    for c in T.CLASSES:
        piles = {}
        for r in census["units"]:
            if r["cls"] == c:
                piles.setdefault(r["set"], []).append(r["unit"])
        for s, us in piles.items():
            us.sort()
            random.Random(f"{seed}|{c}|{s}").shuffle(us)
        order = [us[i] for i in range(max(map(len, piles.values()), default=0)) for _, us in sorted(piles.items())
                 if i < len(us)]
        if len(order) < T.FITS_PER_CLASS:
            raise SystemExit(f"{c}: {len(order)} units, under {T.FITS_PER_CLASS}")
        drawn[c], reserve[c] = order[:T.FITS_PER_CLASS], order[T.FITS_PER_CLASS:]
    return {"schema": T.SCHEMAS["draw"][0], "seed": seed, "drawn": drawn, "reserve": reserve, "fits": fit_rows(drawn),
            "a2": [{"unit": drawn[c][0], "cls": c, "channel": "rhythm"} for c in T.CLASSES]}


def write_draw(data=None):
    T.require_phase("C0")
    path = T.path_of("census", data)
    if not path.exists():
        raise SystemExit("there is no census")
    text = path.read_text()
    doc = json.loads(text)
    bad = T.record_problems("census", doc)
    if bad or doc["leaks"]:
        raise SystemExit(f"the census cannot be drawn from: {bad or 'it holds leaks'}")
    rec = {**draw(doc), "census_sha256": sha_text(text)}
    write_once(T.path_of("draw", data), rec)
    return rec


# --- one fit -----------------------------------------------------------------------------------------------------------------

def unit_inputs(unit, data=None):
    """The labels' own inputs (`full_controls_c3r.cmd_render`'s): the DI section with the judge's trim lead, measured
    (`song_bank.measure`), and the recording's trimmed section."""
    import numpy as np

    from learn import pipeline_fix as P
    from learn import pretrain_set as PS
    from learn import song_bank as SB

    got = [r for r in read_rows(data) if r["unit"] == unit and r["set"] in UNIT_SETS]
    if len(got) != 1:
        raise SystemExit(f"{unit}: {len(got)} read units, not one")
    prt = got[0]["prt"]
    di32 = SB.measure(PS.section_audio(prt["di_path"], prt["start_s"])).astype(np.float32)
    ref = np.asarray(P.real_amp_track(prt["sd"], prt["track"], prt["start_s"]), np.float64)
    return di32, ref, int(got[0]["lag"])


def _positive(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) and v > 0


class Fault(RuntimeError):
    """A fit that gives no label: a record with its `why`, never a stop (FIT_RULE, TKS-fault's list)."""


def _kept(folder, which, stored, judge, render):
    """One kept render: the folder's while its sha256 is the stored record's, else rendered again (`render`: a zero-argument
    call) and held to the stored score by the start tolerance. stored: {"value", "render_sha256"}. -> the audio."""
    import numpy as np

    from learn import stem_pairs as SP

    path = folder / KEPT.format(which=which)
    if path.exists():
        y = np.load(path)
        if judge(y)[2] == stored["render_sha256"]:
            return y
    y = render()
    SP.save_array(path, y)
    v = judge(y)[0]
    if not (_positive(v) and _positive(stored["value"])) or T.beyond(math.log(v / stored["value"])):
        raise Fault(f"the {which} did not render back within the tolerance")
    return y


def _run_fit(row, data, make, factory, config, budget, log, out):
    """`fit_one`'s work; fills `out` as it goes, so that a fault keeps what was reached."""
    import numpy as np

    from learn import board_ceil as BC
    from learn import stem_pairs as SP
    from learn import tk_render, tk_route

    out["start"], given = tk_render.factory_start(row["cls"], row["channel"])
    if T.channel_of(given) != row["channel"]:
        raise SystemExit(f"{row['cls']}: the {row['channel']} start is on the other channel")
    code = T.start_refusal(given)
    form, start, _ = (None, None, None) if code else tk_render.choose_start(given, factory)
    if start is None:
        raise Fault(T.FALLBACKS[code or "start_forms"])
    x32, ref, lag = unit_inputs(row["unit"], data)
    blank = BC.blank_truth(ref)
    if not np.any(blank):
        raise Fault(T.FALLBACKS["reference"])
    judge = tk_route.j0_judge(x32, blank, lag, SEARCH_HALF, config["latency"])
    folder = T.path_of("fit_run", data, **row)
    p = {"pkey": row["unit"], "channel": row["channel"], "given_sha256": T.settings_sha(given)}

    def keep(which, y):
        SP.save_array(folder / KEPT.format(which=which), np.asarray(y, np.float64))
    rec = out["search"] = tk_route.search(p, x32, judge, make, factory, start, config, folder, lag, log=log, budget=budget,
                                          keep=keep)
    out["renders"] = rec["renders"]
    if rec["refused"]:
        raise Fault("the search refused: " + ", ".join(sorted(rec["refused"])))
    step1 = rec["step1"]
    out["checkpoints"] = {str(c): (step1["checkpoints"].get(str(c)) or {}).get("value") if c <= rec["budget"] else None
                          for c in T.CHECKPOINTS}
    if rec["final_fresh"]["unusable"]:
        raise Fault(f"the final render is unusable: {rec['final_fresh']['unusable']}")

    def again(which):
        def render():
            x = tk_route.first_evaluation(start, factory) if which == "start" else T.to_x(rec["answer"]["settings"])
            session = T.Session(make, x32, x, "fresh")
            try:
                return session.render(x)
            finally:
                out["renders"] += session.renders
                out["rendered_again"].append(which)
                session.close()
        return render
    stored = {"start": json.loads((folder / T.RUN_FILES["start"]).read_text()), "final": rec["final_fresh"]}
    half = tk_route.half_judge(x32, ref, lag, config["latency"])
    for which in FRESH:
        v = half(_kept(folder, which, stored[which], judge, again(which)), HELD_HALF)
        if not _positive(v):
            raise Fault(f"the held half of the {which} has no finite J0 above 0")
        out["held"][which] = float(v)
    out["held"]["d"] = math.log(out["held"]["final"] / out["held"]["start"])


def fit_one(row, data=None, make=None, factory=None, config=None, budget=None, log=print):
    """FIT_RULE for one {'unit', 'cls', 'channel'}. A RuntimeError (a renderer's crash or silence, a Fault) is written as
    an unusable record; a refusal (SystemExit) and any other error stop the run and write none."""
    T.require_fit(row, data)
    from learn import stem_pairs as SP
    from learn import tk_render

    row = {k: row[k] for k in ("unit", "cls", "channel")}
    path = T.path_of("fit", data, **row)
    if path.exists():
        return load_fit(row, path)
    config = tk_render.load_config(data) if config is None else config
    factory = tk_render.load_factory(data) if factory is None else factory
    SP.disk_guard(T.root(data), "fit")
    made, open_one = [], make or tk_render.new_renderer

    def counted():
        made.append(open_one())
        return made[-1]
    out = {"start": None, "search": {}, "held": {"start": None, "final": None, "d": None},
           "checkpoints": {str(c): None for c in T.CHECKPOINTS}, "renders": None, "rendered_again": []}
    why = None
    try:
        _run_fit(row, data, counted, factory, config, budget, log, out)
    except RuntimeError as e:
        why = str(e) or type(e).__name__
        out["held"]["d"] = None
    if out["renders"] is None:                     # stopped inside the search: what this call rendered
        out["renders"] = sum(r.renders for r in made)
    rec = {"schema": T.SCHEMAS["fit"][0], **row, **out, "usable": why is None, "why": why}
    write_once(path, rec)
    log(f"{row['cls']} {row['channel']} {row['unit']}: {'usable' if why is None else why}; {rec['renders']} renders")
    return rec


def load_fit(row, path):
    """A stored fit record, held to its schema and its file's name."""
    rec = json.loads(path.read_text())
    bad = T.record_problems("fit", rec) + [f"another {k}" for k in row if rec.get(k) != row[k]]
    if bad:
        raise SystemExit(f"{path.name}: {', '.join(bad)}")
    return rec


# --- Phase C's fits (HELD) --------------------------------------------------------------------------------------------------

def stored_fit(row, data=None):
    path = T.path_of("fit", data, **row)
    return load_fit(row, path) if path.exists() else None


def rerun_used(row, data=None):
    """Has this fit's first, faulted record already been moved aside?"""
    return T.aside_path(T.path_of("fit", data, **row)).exists()


def first_usable(row, data=None):
    """Was the fit's first attempt usable (None: not fitted yet)? It does not change while reruns come in, so every shard
    of a rerun picks the same classes."""
    if rerun_used(row, data):
        return False
    rec = stored_fit(row, data)
    return None if rec is None else rec["usable"]


def attempted_rows(d, data=None):
    """The fits a report reads: the draw's 60 and every reserve unit begun, on both channels."""
    def begun(row):
        return any(p.exists() for p in (T.path_of("fit", data, **row), T.path_of("fit_run", data, **row))) or \
            rerun_used(row, data)
    more = fit_rows(d["reserve"])
    units = {(r["cls"], r["unit"]) for r in more if begun(r)}
    return d["fits"] + [r for r in more if (r["cls"], r["unit"]) in units]


def budget_after(first, rest=()):
    """(Pure.) The budget of every fit after the first FIRST_FITS (`board_tk.fit_budget`, on their usable records): None
    while one is missing. One already used by a later fit stands, whatever a rerun of the first ones says. first, rest:
    fit records or None."""
    used = {r["search"]["budget"] for r in rest if r and r["search"]}
    if len(used) > 1:
        raise SystemExit(f"the later fits hold {len(used)} budgets")
    if used:
        return used.pop()
    if any(r is None for r in first):
        return None
    ok = [r for r in first if r["usable"] and all(_positive(v) for v in r["checkpoints"].values())]
    if not ok:
        raise SystemExit("none of the first fits is usable: no budget can be read")
    return T.fit_budget({c: sum(-math.log(r["checkpoints"][str(c)] / r["search"]["step1"]["start"]["value"]) for r in ok)
                         / len(ok) for c in T.CHECKPOINTS})


def thin_classes(rows, data=None):
    """The classes whose first attempts are under USABLE_SHARE (TKC-thin's rerun). Refuses while a fit is missing."""
    ok = {c: [first_usable(r, data) for r in rows if r["cls"] == c] for c in T.CLASSES}
    if any(v is None for vs in ok.values() for v in vs):
        raise SystemExit("a rerun waits for every fit's first attempt")
    return [c for c, vs in ok.items() if sum(vs) < T.USABLE_SHARE * len(vs)]


def more_rows(d, more, data=None):
    """TKC-open's next step: the first n reserve units of a class that reads TKC-open on the draw's fits. more: {class: n}, n
    counted from the reserve's start, so that every shard takes the same units."""
    recs = [stored_fit(r, data) for r in d["fits"]]
    if None in recs:
        raise SystemExit("the reserve waits for the draw's own fits")
    if T.path_of("fit_report", data).exists():
        raise SystemExit("the report is written: no more units")
    rows = class_rows(recs)
    for c, n in more.items():
        code = T.code_of(T.tkc_class(rows[c]), T.TKC_TABLE)
        if code != "TKC-open":
            raise SystemExit(f"{c} reads {code}: the reserve is TKC-open's")
        if not 0 < n <= len(d["reserve"][c]):
            raise SystemExit(f"{c}: the reserve holds {len(d['reserve'][c])} units, not {n}")
    return fit_rows({c: d["reserve"][c][:n] for c, n in more.items()})


def fit(data=None, shard=(0, 1), make=None, log=print, rerun=False, more=None):
    """Phase C's fits in draw order, one shard, resumed from what is written. The first FIRST_FITS run at the full budget;
    the rest wait until all of those are written (a shard that gets there first stops and says so: run it again). rerun:
    TKC-thin's one rerun of each refused fit (`set_aside`); more: TKC-open's reserve units (`more_rows`)."""
    T.require_phase("C")
    from learn import local_objective as LO
    from learn import tk_render

    if rerun and more:
        raise SystemExit("a rerun and more units are two steps")
    d = T.sealed_draw(data)
    first, (k, n) = d["fits"][:T.FIRST_FITS], shard
    rows = more_rows(d, more, data) if more else attempted_rows(d, data) if rerun else d["fits"]
    mine = rows[k::n]
    if rerun:
        thin = thin_classes(rows, data)
        mine = [r for r in mine if r["cls"] in thin and not first_usable(r, data)]
        for r in mine:
            if not rerun_used(r, data):            # the folder first: the moved record is what says both are moved
                T.set_aside(T.path_of("fit_run", data, **r))
                T.set_aside(T.path_of("fit", data, **r))
    todo = [r for r in mine if stored_fit(r, data) is None]
    if todo:
        config, factory = tk_render.load_config(data), tk_render.load_factory(data)
        if make is None:
            LO._wait_cap()
    log(f"FIT shard {k}/{n}, pid {os.getpid()}: {len(todo)} of {len(mine)} to run")
    for i, r in enumerate(todo):
        budget = None
        if r not in first:
            budget = budget_after([stored_fit(x, data) for x in first],
                                  [stored_fit(x, data) for x in attempted_rows(d, data) if x not in first])
            if budget is None:
                log(f"FIT WAITS {k}/{n}: the first {T.FIRST_FITS} fits are not all written; {len(todo) - i} left, run again")
                return
        fit_one(r, data, make, factory, config, budget, log)
    log(f"FIT DONE {k}/{n}")


# --- the report (HELD; records only) ----------------------------------------------------------------------------------------

def _interval(pairs):
    """(unit, value) pairs -> {"mean", "lo90", "hi90"} (`ladder_ear.mean_interval`; no interval under 3 units)."""
    from learn import ladder_ear as L

    iv = (L.mean_interval(pairs) if pairs else None) or {}
    return {"mean": iv.get("mean"), "lo90": iv.get("lo"), "hi90": iv.get("hi")}


def class_rows(fits):
    """(Pure.) {class: `board_tk.tkc_class`'s row with its mean} from fit records: d by TKC_RULE, clustered by unit."""
    out = {}
    for c in T.CLASSES:
        mine = [f for f in fits if f["cls"] == c]
        ok = [f for f in mine if f["usable"]]
        out[c] = {"drawn": len(mine), "usable": len(ok), "cells": {ch: sum(f["channel"] == ch for f in ok) for ch in T.CHANNELS},
                  **_interval([(f["unit"], f["held"]["d"]) for f in ok])}
    return out


def channel_row(fits):
    """(Pure.) CH_RULE on the units with both channels usable. The blind pick is the mean of the two channels' logs, as in
    the earlier blind picks (note_replay's)."""
    by = {}
    for f in fits:
        if f["usable"]:
            by.setdefault(f["unit"], {})[f["channel"]] = f
    vals = []
    for u, two in sorted(by.items()):
        if len(two) == len(T.CHANNELS):
            ln = {ch: math.log(two[ch]["held"]["final"]) for ch in T.CHANNELS}
            pick = min(T.CHANNELS, key=lambda ch: two[ch]["search"]["final_fresh"]["value"])
            vals.append((u, ln[pick] - sum(ln.values()) / len(ln)))
    iv = _interval(vals)
    return {**iv, "units": len(vals), "code": T.code_of(T.ch_state(iv["lo90"], iv["hi90"]), T.CH_TABLE),
            "note": T.LEAD_START_RULE}


def centres(fits):
    """(Pure.) {"class|channel": {"n", "settings"}} over the usable fits' answers, by brd-dial's own centre
    (`board_dial.centre_of`, `centre_cat`): a continuous control's median over the fits where it can sound, in its range's
    unit space, and the commonest value of a switch or choice. Any other key stays at the cell's one start."""
    from learn import board_dial as D
    from learn import scratch_search as SS

    dims = {k: SS.dim_of(T.spec(k)) for k in T.SEARCHED}
    out = {}
    for c in T.CLASSES:
        for ch in T.CHANNELS:
            mine = [f["search"] for f in fits if f["usable"] and (f["cls"], f["channel"]) == (c, ch)]
            if len(mine) < T.MIN_CELL:
                continue
            base = mine[0]["start_settings"]
            if any(s["start_settings"] != base for s in mine):
                raise SystemExit(f"{c}, {ch}: the fits hold more than one start")
            rows = []
            for s in (s["answer"]["settings"] for s in mine):
                on = [k for k in T.SEARCHED if T.sounds(k, s)]
                rows.append({"cont": {k: dims[k].to_unit(s[k]) for k in on if dims[k].kind in ("cont", "log")},
                             "sw": {k: T.is_on(s, k) for k in on if dims[k].kind == "switch"},
                             "cat": {k: int(s[k]) for k in on if dims[k].kind == "cat"}})
            cen = D.centre_of(rows)
            out[f"{c}|{ch}"] = {"n": len(mine), "settings": {
                **base, **{k: f"{dims[k].from_unit(u):.6g}" for k, u in cen["cont"].items()},
                **{k: "true" if v else "false" for k, v in cen["sw"].items()},
                **{k: str(v) for k, v in D.centre_cat(rows).items()}}}
    return out


def still_to_run(code, classes, d, rows, data=None):
    """What TKC's table asks for before this read is the last one, or None. classes: {class: code}; rows: the fits read."""
    if code == "TKC-thin":
        left = [r for r in rows if classes[r["cls"]] == code and not stored_fit(r, data)["usable"] and not rerun_used(r, data)]
        return f"rerun {len(left)} refused fits, once" if left else None
    if code == "TKC-open":
        read = {r["unit"] for r in rows}
        left = {c: sum(u not in read for u in d["reserve"][c]) for c in T.CLASSES if classes[c] == code}
        if any(left.values()):
            return "more units from the reserve, left: " + ", ".join(f"{c} {n}" for c, n in left.items())
    return None


def _renders(row, data):
    """One fit's renders, a faulted first attempt's included."""
    paths = [T.path_of("fit", data, **row)]
    return sum(json.loads(p.read_text())["renders"] for p in paths + [T.aside_path(paths[0])] if p.exists() and p.stat().st_size)


def report(data=None):
    """The fit report, from the fit records alone. While TKC's table still asks for fits (`to_run`) it is returned and not
    written; the last read is written once, after centres.json, which holds `centre_classes`' cells only."""
    T.require_phase("C")
    d = T.sealed_draw(data)
    rows = attempted_rows(d, data)
    fits = [stored_fit(r, data) for r in rows]
    if None in fits:
        raise SystemExit(f"{fits.count(None)} of {len(rows)} fits are not written yet: nothing is read")
    classes = class_rows(fits)
    codes = {c: T.code_of(T.tkc_class(classes[c]), T.TKC_TABLE) for c in T.CLASSES}
    cell = T.cell_of(T.tkc_pool(classes), T.TKC_TABLE)
    first = len(d["fits"][:T.FIRST_FITS])
    rec = {"schema": T.SCHEMAS["fit_report"][0], "classes": classes, "tkc": cell["code"], "tkc_by_class": codes,
           "when": cell["when"], "then": cell["then"], "to_run": still_to_run(cell["code"], codes, d, rows, data),
           "channel": channel_row(fits), "budget": budget_after(fits[:first], fits[first:]),
           "renders": sum(_renders(r, data) for r in rows), "centres_sha256": None}
    if rec["to_run"]:
        return rec
    ok = T.centre_classes(classes)
    if ok:
        use = [(r, f) for r, f in zip(rows, fits) if f["usable"] and r["cls"] in ok]
        shas = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in (T.path_of("fit", data, **r) for r, _ in use)}
        rec["centres_sha256"] = write_once(T.path_of("centres", data), {
            "schema": T.SCHEMAS["centres"][0], "cells": centres([f for _, f in use]), "fits_sha256": shas})
    write_once(T.path_of("fit_report", data), rec)
    return rec


# --- the command line (counts and codes only) ---------------------------------------------------------------------------------

def _shard(s):
    k, n = (int(x) for x in s.split("/"))
    if not 0 <= k < n:
        raise argparse.ArgumentTypeError(f"{s}: not k/n with 0 <= k < n")
    return k, n


def _more(s):
    c, n = s.split("=")
    if c not in T.CLASSES:
        raise argparse.ArgumentTypeError(f"{c}: not a class")
    return c, int(n)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.tk_fit", description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    for c in ("census", "draw", "fit", "report"):
        p = sub.add_parser(c)
        p.add_argument("--data-dir", default=None)
        if c == "fit":
            p.add_argument("--shard", type=_shard, default=(0, 1))
            p.add_argument("--rerun", action="store_true")
            p.add_argument("--more", type=_more, action="append", default=[], metavar="CLASS=N")
    a = ap.parse_args(argv)
    if a.cmd == "census":
        rec = census(a.data_dir)
        print(f"CENSUS: {json.dumps(rec['counts'])}; creators {json.dumps(rec['creators'])}; dropped {len(rec['dropped'])}, "
              f"by leak {json.dumps(rec['leak_kinds'])}")
    elif a.cmd == "draw":
        rec = write_draw(a.data_dir)
        print(f"DRAW: {len(rec['fits'])} fits, reserve { {c: len(u) for c, u in rec['reserve'].items()} }; for the ledger's "
              f"{T.KEY_FIT_DRAW}: sha256 {sha_text(dumps(rec))}")
    elif a.cmd == "fit":
        fit(a.data_dir, a.shard, rerun=a.rerun, more=dict(a.more) or None)
    else:
        rec = report(a.data_dir)
        print(f"{rec['tkc']} {json.dumps(rec['tkc_by_class'])}: {rec['then']}; {rec['channel']['code']}; "
              + (f"not the last read, not written: {rec['to_run']}" if rec["to_run"] else "written"))


if __name__ == "__main__":
    main()
