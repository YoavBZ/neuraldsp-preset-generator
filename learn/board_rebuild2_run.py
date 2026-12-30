"""brdr-2's run, page and read (ledger `board` `phase_board_rebuild_page2`, `_plan`, `_stop`, `_entry`,
`phase_board_read_brdr-2`, `_outcome`; the rules in `learn/board_rebuild2.py`). brd-rebuild's own steps
(`learn/board_rebuild_run.py`) on the 20 screen songs, then a page over two roots (the screen songs and the board's 3
spares).

    $MAIN -m learn.board_rebuild2_run folds --data-dir ~/ndsp-presets                    # zero renders, once
    OMP_NUM_THREADS=2 $TORCH_PY -m learn.board_rebuild2_run rebuild-di --data-dir ~/ndsp-presets   # demucs venv, CPU
    $MAIN -m learn.board_rebuild2_run carriers --data-dir ~/ndsp-presets                 # the pinned gate
    $MAIN -m learn.board_rebuild2_run plan --data-dir ~/ndsp-presets                     # then seal _page2_plan
    $MAIN -u -m learn.board_rebuild2_run search --shard 0/1 --first 2 --data-dir ~/ndsp-presets
    $MAIN -u -m learn.board_rebuild2_run search --shard k/3 --data-dir ~/ndsp-presets    # k = 0, 1, 2; --rerun
    $MAIN -m learn.board_rebuild2_run answers --data-dir ~/ndsp-presets                  # then seal _page2_entry
    $MAIN -u -m learn.board_rebuild2_run render --shard k/3 --data-dir ~/ndsp-presets    # both entries, 2 renders each
    $MAIN -m learn.board_rebuild2_run score --data-dir ~/ndsp-presets
    $MAIN -m learn.board_rebuild2_run hold [--user-yes "WORDS"] --data-dir ~/ndsp-presets
    $MAIN -m learn.board_rebuild2_run page --data-dir ~/ndsp-presets                     # then seal phase_board_read_brdr-2
    $MAIN -m learn.board_rebuild2_run read --answers FILE --data-dir ~/ndsp-presets
    $MAIN -m learn.board_rebuild2_run outcome --data-dir ~/ndsp-presets

The working files live under <screen root>/rebuild/ (as brd-rebuild's under <board root>/rebuild/), the two screen
entries under <screen root>/entries/, and the page, its key, hold.json and read.json under <board root>/reads/brdr-2/
(the board's reads.jsonl). The search reads only the screen draw, each song's X-LANCE window and brd-model's preset (the
transfer start, checked against the sealed transfer records), D0's records, the nets and the average: never truth/, a
score or a clip (tests/test_board_rebuild2_run.py patches those readers to raise). No numpy or torch at import.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys
import time

PLUGIN_ROOT = pathlib.Path(__file__).resolve().parents[1]
if str(PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(PLUGIN_ROOT))

from learn import board as B  # noqa: E402  (stdlib at import)
from learn import board_rebuild as RB  # noqa: E402
from learn import board_rebuild2 as R2  # noqa: E402
from learn import board_rebuild_run as R  # noqa: E402
from learn import board_search_run as BSR  # noqa: E402
from learn import board_split as SPL  # noqa: E402  (stdlib at import)
from learn import carrier_placement as CP  # noqa: E402

ABOUT_REBUILD = R.ABOUT + "; page 2 (brdr-2): the screen songs, under the screen root"
ABOUT_MODEL = ("brd-model on the screen songs: the product's model path at 0.7.130 (product_path render then pick, the "
               "stock-DI amp pick and the shipped loudness step), each preset the screen's transfer start "
               "(phase_board_search_transfer)")
FIRST = 2
save_once, read_json = R.save_once, R.read_json


# --- paths -----------------------------------------------------------------------------------------------------------------

def wroot(data=None, pg=None):
    return (pg or PAGE2).work_root(data)


def folds_path(data=None, pg=None):
    return wroot(data, pg) / "folds.json"


def rebuild_json(data=None, pg=None):
    return wroot(data, pg) / "rebuild.json"


def di_path(t, data=None, pg=None):
    return wroot(data, pg) / "di" / f"{t}.npy"


def carriers_json(data=None, pg=None):
    return wroot(data, pg) / "carriers.json"


def carrier_path(t, data=None, pg=None):
    return wroot(data, pg) / "carriers" / f"{t}.npy"


def plan_path(data=None, pg=None):
    return wroot(data, pg) / "plan.json"


def start_path(t, data=None, pg=None):
    return wroot(data, pg) / "runs" / t / "start.json"


def search_path(t, data=None, pg=None):
    return wroot(data, pg) / "runs" / t / "search.json"


def rerun_path(t, data=None, pg=None):
    return wroot(data, pg) / "runs" / t / "search-rerun.json"


def answers_path(data=None, pg=None):
    return wroot(data, pg) / "answers.json"


def stop_path(data=None, pg=None):
    return wroot(data, pg) / "stop.json"


def window_path(t, sroot):
    return pathlib.Path(sroot) / "screen" / t / "model" / "window.npz"


def preset_path(t, sroot):
    return pathlib.Path(sroot) / "screen" / t / "model" / "preset.json"


def hold_path(broot, pg=None):
    return B.read_dir((pg or PAGE2).READ, broot) / "hold.json"


# --- the context --------------------------------------------------------------------------------------------------------------

class Ctx(R.Ctx):
    """brd-rebuild's run context plus the page (`pg`, a page adapter: page 2's `Page2` by default) and its songs' root
    (`sroot`)."""

    def __init__(self, *a, pg=None, **k):
        super().__init__(*a, **k)
        self.pg = pg or PAGE2
        self.sroot = self.pg.screen_root(self.data)

    def carrier_checks(self, x, gin):
        """The carrier check: an injected one first (the tests), else the page's own where it supplies one (brd-dyn's
        brdd-1: the levelling a declared parameter), else the board's (`board_build.carrier_checks`). Default-preserving:
        no earlier page supplies one."""
        if self._carrier_checks is None and hasattr(self.pg, "carrier_checks"):
            return self.pg.carrier_checks(x, gin)
        return super().carrier_checks(x, gin)

    def placement(self):
        return placement_of(self.pg)


def placement_of(pg):
    """A page's reading of a carrier's place (`carrier_placement`): the one its own adapter names, else PHASE. Never
    inherited: the sealed pages name ENVELOPE, and a new page's adapter often extends one of them."""
    return vars(type(pg)).get("PLACEMENT", CP.PHASE)


def no_rebuild_allowed(ctx):
    """Whether the page counts a near-silent stem's non-finite rebuild as the entry's fallback (brdd-1's preview
    amendment); every earlier page stops on it."""
    return bool(getattr(_pg(ctx), "NO_REBUILD_FALLBACK", False))


def _pg(ctx):
    """The context's page adapter: `ctx.pg` where it has one (this module's Ctx), else page 2's (a context of another
    module calling these helpers, as board_retrain_run's)."""
    return getattr(ctx, "pg", None) or PAGE2


def _ctx(args):
    return Ctx(data=args.data_dir, log=lambda m: print(m, flush=True))


# --- the stop ---------------------------------------------------------------------------------------------------------------

def require_no_stop(ctx):
    p = stop_path(ctx.data, _pg(ctx))
    s = read_json(p)
    if s is not None:
        raise SystemExit(f"{s.get('code')} ({_pg(ctx).READ}) at {s.get('step')}: {s.get('reason')}; seal it under "
                         f"{_pg(ctx).KEY_STOP} (sha256 {B.file_sha(p)}). {s.get('next')}")


def write_stop(ctx, reason, numbers, step):
    rec = {**_pg(ctx).stop_record(reason, numbers, step), "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(stop_path(ctx.data, _pg(ctx)), rec)
    raise SystemExit(f"{RB.STOP_CODE} ({_pg(ctx).READ}): {reason} ({step}); for the ledger's {_pg(ctx).KEY_STOP}: "
                     f"{json.dumps({'code': RB.STOP_CODE, 'reason': reason, 'sha256': B.file_sha(stop_path(ctx.data, _pg(ctx)))})}")


# --- the songs and their sources -----------------------------------------------------------------------------------------------

def screen_draw(ctx):
    """The page's draw.json (the screen's for page 2), refused unless its sha256 is the page's draw seal's draw_sha256
    on origin/board. -> {tag: draw row}, in tag order."""
    p = pathlib.Path(ctx.sroot) / "draw.json"
    why = B.seal_refusal(ctx.ledger(), _pg(ctx).KEY_DRAW, B.file_sha(p), "draw_sha256")
    if why:
        raise SystemExit(f"the page's draw: {why}")
    return {s["tag"]: s for s in sorted(json.loads(p.read_text())["songs"], key=lambda s: s["tag"])}


def start_presets(ctx, tags):
    """brd-model's preset for each song: the page's (`_pg(ctx).start_presets`)."""
    return _pg(ctx).start_presets(ctx, tags)


def transfer_start_presets(ctx, tags):
    """Page 2: brd-model's preset for each screen song: model/preset.json, equal to the start_preset of the song's transfer
    record, whose sha256 transfer/records.json names, itself sealed as phase_board_search_transfer. -> {tag: preset}."""
    rp = pathlib.Path(ctx.sroot) / "transfer" / "records.json"
    why = B.seal_refusal(ctx.ledger(), R2.KEY_TRANSFER, B.file_sha(rp), "sha256")   # page 2's own source
    if why:
        raise SystemExit(f"the transfer records: {why}")
    recs = json.loads(rp.read_text())["songs"]
    out = {}
    for t in tags:
        tr = pathlib.Path(ctx.sroot) / "transfer" / t / "record.json"
        if B.file_sha(tr) != recs.get(t):
            raise SystemExit(f"{t}: the transfer record is not the one records.json names")
        pre = json.loads(preset_path(t, ctx.sroot).read_text())
        if pre != json.loads(tr.read_text())["start_preset"]:
            raise SystemExit(f"{t}: model/preset.json is not the transfer's sealed start")
        out[t] = pre
    return out


def model_doc(pre):
    """(Pure.) brd-model's board preset for a screen song from its preset.json."""
    return {**B.preset_doc(int(pre["select"]), pre["settings"]), "amp": pre["amp"]}


def stem_of(t, ctx):
    import numpy as np

    p = window_path(t, ctx.sroot)
    return np.asarray(np.load(p)["stem"], np.float64), B.file_sha(p)


def d0_screen_file(ctx, record, t, fold):
    """Page 2: D0's saved rebuild of a screen song and fold, checked against D0's record."""
    import numpy as np

    p = R.d0_dir(ctx.data) / "screen" / t / RB.D0_FILES[fold]
    want = (((record.get(t) or {}).get("folds") or {}).get(str(fold)) or {}).get("sha256")
    if not p.exists() or B.file_sha(p) != want:
        raise SystemExit(f"{t}: D0's fold-{fold} rebuild is missing or not the one D0's record names")
    return np.load(p)


def screen_board(draw):
    """(Pure.) A board dict over the screen songs for `board.write_entry` and `board.score_doc` (open, built)."""
    return {"songs": [{"tag": t, "kind": "built", "status": "open", "class": s["cls"]} for t, s in sorted(draw.items())]}


def spare_songs(board):
    """(Pure.) The board's live spare built songs."""
    return [s for s in board["songs"] if s.get("status") == "spare" and s.get("kind") == "built"]


# --- folds, rebuild-di, carriers ------------------------------------------------------------------------------------------------

def do_folds(ctx):
    """folds.json for the 20 screen songs (zero renders), once: brd-rebuild's fold rule on D0's leak table and saved
    rebuilds; refused (a stop) unless the counts are the declared ones."""
    require_no_stop(ctx)
    ctx.code_check()
    out = folds_path(ctx.data, _pg(ctx))
    if out.exists():
        raise SystemExit(f"{out} exists: the folds are written once")
    draw = screen_draw(ctx)
    leak = _pg(ctx).leak_rows(ctx)
    rec = _pg(ctx).d0_record(ctx)
    songs = {}
    for t in draw:
        if t not in leak or t not in rec:
            raise SystemExit(f"{t}: not in D0's leak table or record")
        clean, clean_di = leak[t]["folds_clean_di_and_session"], leak[t]["folds_clean_di"]
        checks, f0, f2 = {}, None, None
        if RB.preferred_fold(clean) == 0:
            stem, wsha = stem_of(t, ctx)
            if wsha != rec[t].get("stem_npz_sha256"):
                raise SystemExit(f"{t}: the window is not the one D0 rebuilt")
            for f in (0, 2):
                x = _pg(ctx).d0_file(ctx, rec, t, f)
                if x is None and no_rebuild_allowed(ctx):
                    chk = R2.no_rebuild_check()
                else:
                    _, chk = ctx.carrier_checks(R.silence_plus(x), R.silence_plus(stem))
                checks[str(f)] = {k: chk.get(k) for k in ("why", "activity", "placement_ms")}
            f0, f2 = checks["0"]["why"], checks["2"]["why"]
        r = RB.fold_choice(clean, clean_di, f0, f2)
        if checks:
            r["d0_checks"] = checks
        songs[t] = r
    doc = {"schema": _pg(ctx).SCHEMAS["folds"], "rule": RB.FOLD_RULE, "sources": _pg(ctx).fold_sources(ctx),
           "songs": songs}
    doc["counts"] = RB.fold_counts(doc)
    why = RB.folds_refusal(doc, list(draw))
    if why:
        raise SystemExit(why)
    if doc["counts"] != _pg(ctx).fold_counts(ctx):
        write_stop(ctx, _pg(ctx).STOP_REASONS[0], {"folds": f"counts {doc['counts']}; declared "
                                                         f"{_pg(ctx).fold_counts(ctx)}"}, "folds")
    doc["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    save_once(out, doc)
    return doc, B.file_sha(out)


def folds_checked(ctx, tags):
    doc = read_json(folds_path(ctx.data, _pg(ctx)))
    if doc is None:
        raise SystemExit(f"{folds_path(ctx.data, _pg(ctx))}: no folds (`folds` first)")
    why = RB.folds_refusal(doc, tags)
    if why:
        raise SystemExit(why)
    return doc, B.file_sha(folds_path(ctx.data, _pg(ctx)))


def do_rebuild_di(ctx):
    """The 20 screen songs' rebuilt DIs (CPU forward passes, zero renders), each written once, then rebuild.json; every
    refusal before the first write."""
    import numpy as np

    from learn import scratch_search as SS

    require_no_stop(ctx)
    ctx.code_check()
    out = rebuild_json(ctx.data, _pg(ctx))
    if out.exists():
        raise SystemExit(f"{out} exists: the rebuilds are written once")
    draw = screen_draw(ctx)
    folds, fsha = folds_checked(ctx, list(draw))
    rec = _pg(ctx).d0_record(ctx)
    if any(di_path(t, ctx.data, _pg(ctx)).exists() for t in draw):
        raise SystemExit("a rebuilt DI exists already: they are written once")
    for f in sorted({folds["songs"][t]["fold"] for t in draw}):
        R.net_checked(f, ctx.data)
    R.average_checked(ctx.data)
    d0s = {t: _pg(ctx).d0_file(ctx, rec, t, folds["songs"][t]["fold"]) for t in draw}
    songs = {}
    for t in draw:
        ctx.disk_guard()
        f = folds["songs"][t]["fold"]
        stem, wsha = stem_of(t, ctx)
        if wsha != rec[t].get("stem_npz_sha256"):
            raise SystemExit(f"{t}: the window is not the one the preview rebuilt")
        t0 = time.time()
        x = np.asarray(ctx.recipe(f, stem), np.float64)
        secs = time.time() - t0
        if d0s[t] is None and no_rebuild_allowed(ctx):   # the preview's no-rebuild fallback, reproduced
            why = R2.no_rebuild_refusal(len(x) == len(stem), bool(np.isfinite(x).all()), stem_rms_db(stem))
            if why:
                raise SystemExit(f"{t}: the preview had no rebuild, but {why}")
            songs[t] = {"fold": f, "net_sha256": RB.NETS[f], "window_sha256": wsha, "stem_sha256": SS.npy_sha(stem),
                        "di_sha256": None, "samples": int(len(x)), "seconds": round(secs, 3), "max_abs_diff_d0": None,
                        "no_rebuild": R2.NO_REBUILD}
            ctx.log(f"{t}: fold {f}; no rebuild (the stem at {stem_rms_db(stem):.1f} dB rms): the entry's fallback")
            continue
        if len(x) != len(stem) or not np.isfinite(x).all():
            raise SystemExit(f"{t}: the rebuild is not finite or not the stem's length")
        p = di_path(t, ctx.data, _pg(ctx))
        p.parent.mkdir(parents=True, exist_ok=True)
        np.save(p, x)
        songs[t] = {"fold": f, "net_sha256": RB.NETS[f], "window_sha256": wsha, "stem_sha256": SS.npy_sha(stem),
                    "di_sha256": B.file_sha(p), "samples": int(len(x)), "seconds": round(secs, 3),
                    "max_abs_diff_d0": float(np.max(np.abs(x - np.asarray(d0s[t], np.float64))))}
        ctx.log(f"{t}: fold {f}; {secs:.3f} s; largest difference from D0's file {songs[t]['max_abs_diff_d0']:.3g}")
    doc = {"schema": _pg(ctx).SCHEMAS["rebuild"], "commit": ctx.commit(), "folds_sha256": fsha, "recipe": RB.RECIPE_RULE,
           "nets": {str(k): v for k, v in RB.NETS.items()}, "average_sha256": RB.AVERAGE_SHA,
           "versions": getattr(ctx._recipe, "versions", None), "songs": songs,
           "max_abs_diff_d0": max(s["max_abs_diff_d0"] for s in songs.values() if s["max_abs_diff_d0"] is not None),
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


def stem_rms_db(stem):
    import numpy as np

    x = np.asarray(stem, np.float64)
    return float(20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12))


def di_refusal(ctx, t, r):
    """Whether song t's rebuilt DI is not the one its rebuild.json row names (True: refuse). A no-rebuild row (the
    page's fallback) names no file, and none may exist."""
    p = di_path(t, ctx.data, _pg(ctx))
    if r.get("di_sha256") is None:
        return not (no_rebuild_allowed(ctx) and r.get("no_rebuild") == R2.NO_REBUILD and not p.exists())
    return B.file_sha(p) != r["di_sha256"]


def do_carriers(ctx, offsets=True):
    """The carriers (zero renders), once: the board's carrier rule, compared with page 2's pinned preview; any
    difference writes stop.json and nothing else; the songs the preview fails keep no carrier (they fall back)."""
    import numpy as np

    from learn import scratch_search as SS

    require_no_stop(ctx)
    ctx.code_check()
    out = carriers_json(ctx.data, _pg(ctx))
    if out.exists():
        raise SystemExit(f"{out} exists: the carriers are written once")
    draw = screen_draw(ctx)
    folds, fsha = folds_checked(ctx, list(draw))
    rb = read_json(rebuild_json(ctx.data, _pg(ctx)))
    if rb is None or rb.get("folds_sha256") != fsha or sorted(rb["songs"]) != sorted(draw):
        raise SystemExit("rebuild.json is missing, or not made from these folds and songs (`rebuild-di` first)")
    cars, rows = {}, {}
    for t in draw:
        r = rb["songs"][t]
        if di_refusal(ctx, t, r):
            raise SystemExit(f"{t}: the rebuilt DI is not the one rebuild.json names")
        stem, wsha = stem_of(t, ctx)
        if wsha != r["window_sha256"]:
            raise SystemExit(f"{t}: the window is not the one rebuilt")
        if r["di_sha256"] is None:                    # no rebuild: no carrier, the entry's fallback
            car, chk = None, R2.no_rebuild_check()
        else:
            car, chk = ctx.carrier_checks(R.silence_plus(np.load(di_path(t, ctx.data, _pg(ctx)))),
                                          R.silence_plus(stem))
        cars[t] = car
        rows[t] = {"fold": r["fold"], "flag": folds["songs"][t]["flag"], "cls": draw[t]["cls"],
                   "check": {**{k: chk.get(k) for k in ("why", "finite", "samples", "activity", "placement_ms")},
                             **CP.fields(chk)},
                   "preview": _pg(ctx).preview_problems(t, chk, _pg(ctx).preview(ctx)),
                   "carrier_sha256": None if car is None else SS.npy_sha(car),
                   "carrier_offset_db": R.balance_offset_db(car) if (offsets and car is not None) else None}
    stop = _pg(ctx).carrier_stop({t: r["check"] for t, r in rows.items()}, _pg(ctx).preview(ctx))
    if stop:
        write_stop(ctx, stop["reason"], {**stop["numbers"], "checks": {t: r["check"] for t, r in rows.items()}},
                   "carriers")
    for t, car in cars.items():
        if car is not None:
            p = carrier_path(t, ctx.data, _pg(ctx))
            if p.exists():
                raise SystemExit(f"{p} exists: never overwritten")
            p.parent.mkdir(parents=True, exist_ok=True)
            np.save(p, np.asarray(car, np.float32))
            if SS.npy_sha(np.load(p)) != rows[t]["carrier_sha256"]:
                raise SystemExit(f"{t}: the stored carrier is not the checked one")
    doc = {"schema": _pg(ctx).SCHEMAS["carriers"], "commit": ctx.commit(), "folds_sha256": fsha,
           "rebuild_sha256": B.file_sha(rebuild_json(ctx.data, _pg(ctx))), "songs": rows,
           "fallbacks": sorted(t for t, c in cars.items() if c is None), "stop": None,
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    save_once(out, doc)
    return doc, B.file_sha(out)


# --- the plan -------------------------------------------------------------------------------------------------------------------

def declaration_refusal(led, pg=None):
    """(Pure.) Why the page may not be planned, or None: origin/board holds the page's declaration equal to the code's,
    and the earlier read's sealed outcome the page follows (`pg.prior_refusal`)."""
    pg = pg or PAGE2
    d = (led or {}).get(pg.KEY)
    if not isinstance(d, dict):
        return f"{B.BOARD_REF} has no {pg.KEY}: the declaration first"
    diff = sorted(k for k, v in pg.declaration().items() if d.get(k) != v)
    if diff:
        return f"{pg.KEY} on {B.BOARD_REF} is not the code's declaration ({diff})"
    return pg.prior_refusal(led)


def product_refusal(ctx):
    """Why the page's brd-model presets may not stand for brd-model, or None: product_path.py and model_preset.py
    unchanged between d0f6f87b (0.7.130) and the commit the presets were made at (git diff)."""
    if not ctx.guard:
        return None
    mc = _pg(ctx).model_commit(ctx)
    r = B.git("diff", "--quiet", R2.PRODUCT_COMMIT, mc, "--", *R2.GUARD_FILES)
    return None if r.returncode == 0 else f"{R2.GUARD_FILES} differ between {R2.PRODUCT_COMMIT[:12]} and {mc[:12]}"


def do_plan(ctx):
    """Page 2's run plan (zero renders), written once. -> (plan, sha256)."""
    import numpy as np

    from learn import scratch_search as SS

    require_no_stop(ctx)
    out = plan_path(ctx.data, _pg(ctx))
    if out.exists():
        raise SystemExit(f"{out} exists: the run plan is written once")
    why = declaration_refusal(ctx.ledger(), _pg(ctx)) or product_refusal(ctx)
    if why:
        raise SystemExit(why)
    ctx.code_check()
    for name in _pg(ctx).PAIR:
        if B.entry_dir(name, ctx.sroot).exists():
            raise SystemExit(f"{name} exists under the screen root: an entry is never overwritten")
    draw = screen_draw(ctx)
    tags = list(draw)
    folds, fsha = folds_checked(ctx, tags)
    rb, cj = read_json(rebuild_json(ctx.data, _pg(ctx))), read_json(carriers_json(ctx.data, _pg(ctx)))
    if rb is None or cj is None:
        raise SystemExit("rebuild.json or carriers.json is missing (`rebuild-di`, then `carriers`)")
    rsha, csha = B.file_sha(rebuild_json(ctx.data, _pg(ctx))), B.file_sha(carriers_json(ctx.data, _pg(ctx)))
    if rb.get("folds_sha256") != fsha or cj.get("folds_sha256") != fsha or cj.get("rebuild_sha256") != rsha:
        raise SystemExit("folds.json, rebuild.json and carriers.json are not one chain")
    if rb.get("commit") != ctx.commit() or cj.get("commit") != ctx.commit():
        raise SystemExit("rebuild.json or carriers.json was made at another commit than the plan's")
    if cj["fallbacks"] != list(_pg(ctx).fallbacks(ctx)):
        raise SystemExit(f"the carriers' fallbacks {cj['fallbacks']} are not the pinned {list(_pg(ctx).fallbacks(ctx))}")
    _pg(ctx).check_sources(ctx)
    for f in sorted({r["fold"] for r in folds["songs"].values()}):
        R.net_checked(f, ctx.data)
    R.average_checked(ctx.data)
    pres = start_presets(ctx, tags)
    songs = {}
    for t in tags:                                   # the song-side hashes only: truth/ is checked at the page
        stem, wsha = stem_of(t, ctx)
        r, c = rb["songs"][t], cj["songs"][t]
        if di_refusal(ctx, t, r) or wsha != r["window_sha256"]:
            raise SystemExit(f"{t}: the rebuilt DI or the window changed since rebuild-di")
        car = None
        if c["carrier_sha256"] is not None:
            if SS.npy_sha(np.load(carrier_path(t, ctx.data, _pg(ctx)))) != c["carrier_sha256"]:
                raise SystemExit(f"{t}: the stored carrier is not the checked one")
            car = {"sha256": c["carrier_sha256"], "check": c["check"]}
        doc = model_doc(pres[t])
        sd = B.song_dir(t, ctx.sroot)
        songs[t] = {"cls": draw[t]["cls"], "amp": doc["amp"], "select": doc["select"],
                    "start_sha256": hashlib.sha256(B.preset_bytes(doc)).hexdigest(),   # as the brd-model entry holds it
                    "preset_file_sha256": B.file_sha(preset_path(t, ctx.sroot)),
                    "files": {"window.npz": wsha, "place.json": B.file_sha(sd / B.SONG_FILES["place"]),
                              "ref.npy": B.file_sha(sd / B.SONG_FILES["ref"])},
                    "stem_sha256": SS.npy_sha(stem), "fold": r["fold"], "flag": folds["songs"][t]["flag"],
                    "why": folds["songs"][t].get("why"), "di_sha256": r["di_sha256"], "carrier": car,
                    "fallback": None if car else RB.FALLBACK_REASONS[0]}
    spare_presets = {}
    if _pg(ctx).SPARES:
        board = ctx.load_board()
        spares = sorted(s["tag"] for s in spare_songs(board))
        e1, _ = BSR.model_entry(ctx)                                    # brd-model's sealed board entry
        er, ersha, _ = B.load_entry(RB.REBUILD, ctx.root)
        why = B.entry_seal_refusal(ctx.ledger(), er, ersha)
        if why or len(spares) != _pg(ctx).SPARES or any(t not in er["presets"] or t not in e1["presets"] for t in spares):
            raise SystemExit(f"the spares are not in both sealed board entries ({why or spares})")
        spare_presets = {t: {"rebuild": er["presets"][t], "model": e1["presets"][t]} for t in spares}
    first = [t for t in tags if songs[t]["carrier"]][:FIRST]
    plan = {"schema": _pg(ctx).SCHEMAS["plan"], "plan": f"{_pg(ctx).READ} (docs/board-plan.md, T4b)", "commit": ctx.commit(),
            "search_rule": RB.SEARCH_RULE, "budgets": {"step1": 200, "rooms": 16, "mics_eq": 48},
            "tolerance": SS.START_TOL, "lag": RB.LAG, "half": B.SEARCH_HALF, "order": tags, "first": first,
            "songs": songs, "spares": spare_presets,
            "inputs": {"folds": fsha, "rebuild": rsha, "carriers": csha,
                       "nets": {str(k): v for k, v in RB.NETS.items()}, "average": RB.AVERAGE_SHA,
                       "draw": B.file_sha(pathlib.Path(ctx.sroot) / "draw.json"), **_pg(ctx).plan_inputs(ctx)},
            "fallbacks": list(_pg(ctx).fallbacks(ctx)), "versions": rb.get("versions"),
            "time": time.strftime("%Y-%m-%d %H:%M:%S"), "ledger": f"{B.LEDGER_ID} {_pg(ctx).KEY_PLAN}"}
    save_once(out, plan)
    return plan, B.file_sha(out)


def require_plan_seal(ctx):
    p = plan_path(ctx.data, _pg(ctx))
    if not p.exists():
        raise SystemExit(f"{p}: no run plan (`plan` first)")
    sha = B.file_sha(p)
    why = B.seal_refusal(ctx.ledger(), _pg(ctx).KEY_PLAN, sha)
    if why:
        raise SystemExit(why)
    plan = json.loads(p.read_text())
    plan["sha256"] = sha
    return plan, sha


# --- the search -------------------------------------------------------------------------------------------------------------------

def song_inputs(ctx, t, plan):
    """One screen song's search inputs, every hash checked against plan.json: (part, carrier, the stem blanked outside
    half A, brd-model's preset doc, the stem)."""
    import numpy as np

    from learn import board_ceil as BCE
    from learn import scratch_search as SS

    sr = plan["songs"][t]
    if not sr.get("carrier"):
        raise SystemExit(f"{t}: no carrier (a fallback): not searched")
    if B.file_sha(preset_path(t, ctx.sroot)) != sr["preset_file_sha256"]:
        raise SystemExit(f"{t}: brd-model's preset is not the plan's start")
    if B.file_sha(window_path(t, ctx.sroot)) != sr["files"]["window.npz"]:
        raise SystemExit(f"{t}: the window is not the plan's")
    stem, _ = stem_of(t, ctx)
    if SS.npy_sha(stem) != sr["stem_sha256"]:
        raise SystemExit(f"{t}: the stem is not the plan's")
    x32 = np.load(carrier_path(t, ctx.data, _pg(ctx))).astype(np.float32)
    if SS.npy_sha(x32) != sr["carrier"]["sha256"]:
        raise SystemExit(f"{t}: the carrier is not the plan's")
    ref = BCE.blank_truth(stem)                              # the stem, blanked outside half A
    why = BCE.blank_refusal(ref)
    if why:
        raise SystemExit(f"{t}: {why}")
    doc = model_doc(json.loads(preset_path(t, ctx.sroot).read_text()))
    return {"pkey": t, "amp": sr["amp"], "select": sr["select"]}, x32, ref, doc, stem


def start_reference(ctx, t, plan, part, x32, judge, start, stem):
    """brd-rebuild's start reference (`board_rebuild_run.start_reference`) at page 2's path."""
    import numpy as np

    from learn import audibility_measure as AM
    from learn import local_objective as LO
    from learn import pretrain_set as PS
    from learn import scratch_search as SS

    path = start_path(t, ctx.data, _pg(ctx))
    sha = SS.npy_sha(x32)
    if path.exists():
        rec = json.loads(path.read_text())
        if rec["input_sha256"] != sha or rec["plan_sha256"] != plan["sha256"]:
            raise SystemExit(f"{t}: start.json was made for another carrier or plan")
        return rec["value"], 0, rec.get("lag_estimate")
    xs = BSR.first_evaluation(start, part["amp"])
    if xs != LO.tdict(LO.sdict(start)):
        raise SystemExit(f"{t}: the first evaluation is not the priming sx1(start)")
    y = np.asarray(AM.fresh_render(ctx.renderer(), x32, part["select"], xs, xs), np.float64)
    v, pk, rsha = judge(y, xs)
    trim = (int(PS.TRIM_S * PS.SR), int((PS.TRIM_S + PS.SEC_S) * PS.SR))
    lag, err = None, None
    try:
        from analysis.aligned import estimate_lag

        lag = int(estimate_lag(np.asarray(stem, np.float64), [y[trim[0]:trim[1]]]))
    except Exception as ex:                       # noqa: BLE001  (beside only: an estimate that refuses is flagged)
        err = repr(ex)[:300]
    save_once(path, {"tag": t, "plan_sha256": plan["sha256"], "input_sha256": sha, "value": v, "peak_dbfs": pk,
                     "render_sha256": rsha, "renders": 2, "lag_estimate": lag, "lag_error": err,
                     "lag_flagged": RB.lag_flag(lag), "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    return v, 2, lag


def search_song(ctx, t, plan, out):
    """One screen song's search: brd-rebuild's (`board_search_run.stage`, the J0 judge on the carrier against the
    blanked stem, lag 0, START_TOL, budget 200). -> the record, written once."""
    from learn import scratch_search as SS

    part, x32, ref, start_doc, stem = song_inputs(ctx, t, plan)
    sr = plan["songs"][t]
    base = {"schema": _pg(ctx).SCHEMAS["run"], "tag": t, "plan_sha256": plan["sha256"], "carrier_sha256": SS.npy_sha(x32),
            "fold": sr["fold"], "flag": sr["flag"], "lag": RB.LAG}
    form, start, bad = BSR.choose_start(start_doc["settings"], part["amp"])
    if form is None:
        rec = {**base, "part": t, "refused": {"start_changes_what_sounds": bad}, "renders": 0, "start_renders": 0}
        save_once(out, rec)
        return rec
    judge = BSR.j0_judge(x32, ref, RB.LAG, B.SEARCH_HALF)
    sref, used, lag = start_reference(ctx, t, plan, part, x32, judge, start, stem)
    rec = BSR.stage(part, x32, judge, ctx.renderer(), ctx.lists(), start, sref, SS.START_TOL, log=ctx.log,
                    **{"budget": SS.BUDGET, **_pg(ctx).search_kw(ctx)})
    rec = {**base, **rec, "start_form": form, "start_form_changes": bad, "start_renders": used, "lag_estimate": lag,
           "lag_flagged": RB.lag_flag(lag)}
    save_once(out, rec)
    return rec


def record_of(ctx, t):
    return BSR.chosen_record(read_json(search_path(t, ctx.data, _pg(ctx))), read_json(rerun_path(t, ctx.data, _pg(ctx))))


def first_lag_stop(ctx, plan):
    bad = {}
    for t in plan["first"]:
        s = read_json(start_path(t, ctx.data, _pg(ctx)))
        if s is not None and RB.lag_flag(s.get("lag_estimate")):
            bad[t] = {"lag_estimate": s.get("lag_estimate"), "lag_error": s.get("lag_error")}
    if bad:
        write_stop(ctx, _pg(ctx).STOP_REASONS[1], bad, "search --first 2")


def do_search(ctx, shard=(0, 1), first=0, rerun=False):
    """One shard of page 2's searches (renders). -> (renders, refused tags)."""
    plan, _ = require_plan_seal(ctx)
    ctx.code_check(plan)
    require_no_stop(ctx)
    todo = R.mine(plan["order"], shard)
    if first:
        todo = [t for t in plan["first"] if t in todo][:first]
    elif not rerun:
        recs = {t: record_of(ctx, t)[0] for t in plan["first"]}
        why = BSR.first_refusal(plan["first"], recs)
        if why:
            raise SystemExit(why)
        first_lag_stop(ctx, plan)
    ctx.machine_check()
    total, refused, t0 = 0, [], time.time()
    for t in todo:
        if not plan["songs"][t].get("carrier"):
            continue
        out = search_path(t, ctx.data, _pg(ctx))
        if rerun:
            main = read_json(out)
            if main is None or not main.get("refused") or rerun_path(t, ctx.data, _pg(ctx)).exists():
                continue
            out = rerun_path(t, ctx.data, _pg(ctx))
        if out.exists():
            continue
        ctx.disk_guard()
        rec = search_song(ctx, t, plan, out)
        n = (rec.get("renders") or 0) + (rec.get("start_renders") or 0)
        total += n
        if rec.get("refused"):
            refused.append(t)
            ctx.log(f"{t}: REFUSED ({R.refusal_reason(rec)}): {json.dumps(rec['refused'], default=str)[:300]}")
        ctx.log(f"{t}: {n} renders (lag estimate {rec.get('lag_estimate')}{', FLAGGED' if rec.get('lag_flagged') else ''}"
                f"); shard total {total} in {time.time() - t0:.0f} s ({total / max(1.0, time.time() - t0) * 3600:.0f} "
                "an hour)")
    if first:
        first_lag_stop(ctx, plan)
    return total, refused


# --- the entries ----------------------------------------------------------------------------------------------------------------

def do_answers(ctx):
    """Page 2's two screen entries (zero renders), written once: brd-rebuild (the searched answers, or brd-model's
    preset for a fallback) and brd-model (the transfer starts), both scope built under the screen root."""
    plan, plan_sha = require_plan_seal(ctx)
    ctx.code_check(plan)
    require_no_stop(ctx)
    if answers_path(ctx.data, _pg(ctx)).exists():
        raise SystemExit(f"{answers_path(ctx.data, _pg(ctx))} exists: the answers are written once")
    draw = screen_draw(ctx)
    if list(draw) != plan["order"]:
        raise SystemExit("the screen draw's songs are not the plan's")
    board2 = screen_board(draw)
    pres = start_presets(ctx, list(draw))
    mdocs, rdocs, fallbacks, report = {}, {}, {}, {}
    for t in draw:
        sr = plan["songs"][t]
        if B.file_sha(preset_path(t, ctx.sroot)) != sr["preset_file_sha256"]:
            raise SystemExit(f"{t}: brd-model's preset is not the plan's start")
        mdocs[t] = model_doc(pres[t])
        rec, how, why = None, None, sr["fallback"]
        if sr.get("carrier"):
            rec, how = record_of(ctx, t)
            if rec is None:
                raise SystemExit(f"{t}: not searched")
            if rec.get("plan_sha256") != plan_sha:
                raise SystemExit(f"{t}: searched under another plan")
            why = R.refusal_reason(rec)
            if why and how == "first" and any(k in rec["refused"] for k in R.TECHNICAL):
                raise SystemExit(f"{t}: a technical refusal not yet rerun once: `search --rerun` first")
        if why:
            fallbacks[t] = RB.fallback_record(why, sr["start_sha256"])
            rdocs[t] = B.preset_doc(mdocs[t]["select"], mdocs[t]["settings"])
        else:
            rdocs[t] = B.preset_doc(rec["answer"]["select"], rec["answer"]["settings"])
            bad = _pg(ctx).answer_problems(ctx, rec, mdocs[t]["amp"])
            if bad:
                raise SystemExit(f"{t}: the answer moved a held key {bad[:4]}: stop, for the orchestrator")
        for d in (rdocs[t], mdocs[t]):
            on = B.time_effects_on(d["settings"])
            if on:
                raise SystemExit(f"{t}: time effects on {on}: stop, for the orchestrator")
        report[t] = {"cls": sr["cls"], "fold": sr["fold"], "record": how, "fallback": (fallbacks.get(t) or {}).get(
            "reason"), "renders": int((rec or {}).get("renders") or 0) + int((rec or {}).get("start_renders") or 0),
            "start_value": (((rec or {}).get("step1") or {}).get("start") or {}).get("value"),
            "final": ((rec or {}).get("final_fresh") or {}).get("value"),
            "lag_estimate": (rec or {}).get("lag_estimate"), "lag_flagged": (rec or {}).get("lag_flagged"),
            "moved": R.moved(rdocs[t]["settings"], mdocs[t]["settings"])}
        if _pg(ctx).TALLY:                        # amendment 11: the move tally, beside
            report[t]["tally"] = SPL.tally(rdocs[t]["settings"], mdocs[t]["settings"], mdocs[t]["amp"])
    stop = _pg(ctx).entry_stop(fallbacks, _pg(ctx).fallbacks(ctx))
    if stop:
        write_stop(ctx, stop["reason"], stop["numbers"], "answers")
    em, _ = B.write_entry(B.MODEL, mdocs, _pg(ctx).ABOUT_MODEL, _pg(ctx).model_commit(ctx), "built", True, board2,
                          ctx.sroot)
    msha = B.file_sha(B.entry_json(B.MODEL, ctx.sroot))
    er, _ = B.write_entry(_pg(ctx).ENTRY, rdocs, _pg(ctx).ABOUT_REBUILD, plan["commit"], "built", True, board2,
                          ctx.sroot, rebuilds_di=_pg(ctx).RECIPE)
    full = {**er, "fallbacks": {t: fallbacks[t] for t in sorted(fallbacks)},
            "flagged": {t: plan["songs"][t]["why"] for t in draw if plan["songs"][t]["flag"]},
            "folds": {t: plan["songs"][t]["fold"] for t in draw},
            "lag_samples": {t: report[t]["lag_estimate"] for t in draw}}
    why = B.entry_refusal(full, board2)
    if why:
        raise SystemExit(f"the entry with its beside fields: {why}")
    B.entry_json(_pg(ctx).ENTRY, ctx.sroot).write_text(json.dumps(full, indent=1) + "\n")
    rsha = B.file_sha(B.entry_json(_pg(ctx).ENTRY, ctx.sroot))
    rep = {"schema": _pg(ctx).SCHEMAS["run"], "plan_sha256": plan_sha, "songs": report,
           "renders": sum(r["renders"] for r in report.values()), "fallbacks": sorted(fallbacks),
           "searched": len(draw) - len(fallbacks),
           _pg(ctx).ENTRY_FIELD: {"presets_sha256": full["presets_sha256"], "sha256": rsha},
           "model": {"presets_sha256": em["presets_sha256"], "sha256": msha},
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    if _pg(ctx).TALLY:
        from learn import board_realamp as RA

        rep["tally"] = RA.tally_rows({t: r["tally"] for t, r in report.items() if t not in fallbacks})
    save_once(answers_path(ctx.data, _pg(ctx)), rep)
    return rep


def entries_seal_refusal(led, sroot, pg=None):
    """(Pure apart from reading the two entry.json files.) Why the screen entries may not be rendered or read, or
    None: phase_board_rebuild_page2_entry holds both entries' presets_sha256 and entry.json sha256."""
    pg = pg or PAGE2
    key = pg.KEY_ENTRY
    rec = (led or {}).get(key)
    if not isinstance(rec, dict):
        return f"{B.BOARD_REF} has no {key}: seal the page's entries first"
    for name, field in ((pg.ENTRY, pg.ENTRY_FIELD), (B.MODEL, "model")):
        p = B.entry_json(name, sroot)
        if not p.exists():
            return f"{name}: no entry.json under the screen root"
        e = json.loads(p.read_text())
        want = rec.get(field) or {}
        if want.get("presets_sha256") != e.get("presets_sha256") or want.get("sha256") != B.file_sha(p):
            return f"{name} under the page's root is not the one {key} seals"
    return None


# --- render, score ------------------------------------------------------------------------------------------------------------

def do_render(ctx, shard=(0, 1)):
    """One shard of the screen entries' clips (renders): both entries' presets through each song's true DI
    (`board.render_song`, 2 renders each; the truth controls exist). -> renders."""
    require_no_stop(ctx)
    why = entries_seal_refusal(ctx.ledger(), ctx.sroot, _pg(ctx))
    if why:
        raise SystemExit(why)
    draw = screen_draw(ctx)
    docs = {name: B.load_entry(name, ctx.sroot)[2] for name in _pg(ctx).PAIR}
    ctx.machine_check()
    total, t0 = 0, time.time()
    for t in R.mine(list(draw), shard):
        for name in _pg(ctx).PAIR:
            if B.clip_paths(name, t, ctx.sroot)[2].exists():
                continue
            ctx.disk_guard()
            rec = B.render_song(name, t, docs[name][t], ctx.sroot)
            total += rec["renders"]
            ctx.log(f"{name} {t}: J0 A {rec['j0']['A']:.4f} B {rec['j0']['B']:.4f}; renders so far {total}")
    ctx.log(f"{_pg(ctx).READ} RENDER DONE {shard[0]}/{shard[1]}: {total} renders in {time.time() - t0:.0f} s")
    return total


def do_score(ctx):
    """Both screen entries' score.json (zero renders), each written once. -> {name: sha256}."""
    why = entries_seal_refusal(ctx.ledger(), ctx.sroot, _pg(ctx))
    if why:
        raise SystemExit(why)
    board2 = screen_board(screen_draw(ctx))
    out = {}
    for name in _pg(ctx).PAIR:
        e, _, _ = B.load_entry(name, ctx.sroot)
        p = B.score_json(name, ctx.sroot)
        if p.exists():
            raise SystemExit(f"{p} exists: written once")
        recs = {t: json.loads(B.clip_paths(name, t, ctx.sroot)[2].read_text()) for t in e["presets"]
                if B.clip_paths(name, t, ctx.sroot)[2].exists()}
        p.write_text(json.dumps(B.score_doc(e, recs, board2), indent=1, default=float) + "\n")
        out[name] = B.file_sha(p)
    return out


# --- the hold, the page, the read ---------------------------------------------------------------------------------------------

def page_songs(ctx):
    """The page's songs and their roots: the 20 screen songs (screen root) and the board's 3 spares (board root).
    -> (songs, {tag: root}, the board, the screen draw)."""
    board = ctx.load_board()
    draw = screen_draw(ctx)
    songs = [{"tag": t, "kind": "built", "class": s["cls"], "status": "open"} for t, s in draw.items()]
    if _pg(ctx).SPARES:
        songs += [dict(s) for s in spare_songs(board)]
    roots = {t: ctx.sroot for t in draw}
    return songs, roots, board, draw


def scores_of(ctx, roots, tags):
    """Both entries' score.json songs over the page's songs, each from its own root. -> {name: {tag: row}}."""
    out = {}
    for name in _pg(ctx).PAIR:
        rows = {}
        for root in {roots.get(t, ctx.root) for t in tags}:
            p = B.score_json(name, root)
            if not p.exists():
                raise SystemExit(f"{name}: no score.json under {root.name}")
            rows.update(json.loads(p.read_text()).get("songs") or {})
        out[name] = {t: rows[t] for t in tags if t in rows}
    return out


def entries_sealed(ctx):
    """Both screen entries and both board entries (the spares) sealed on origin/board, or refuse."""
    led = ctx.ledger()
    why = entries_seal_refusal(led, ctx.sroot, _pg(ctx))
    for name in _pg(ctx).PAIR if _pg(ctx).SPARES else ():
        e, sha, _ = B.load_entry(name, ctx.root)
        why = why or B.entry_seal_refusal(led, e, sha)
    if why:
        raise SystemExit(why)


FLAGGED_GROUP = "flagged (amendment 1)"


def hold_beside(ctx, songs, roots, scores, draw, board):
    """The hold's beside groups by the score and per song (`board_page.beside_hold_lines`' form)."""
    import math

    import numpy as np

    a, b = _pg(ctx).PAIR
    roots_used = {ctx.sroot, *((ctx.root,) if _pg(ctx).SPARES else ())}
    ent = {root: json.loads(B.entry_json(a, root).read_text()) for root in roots_used}
    ent.setdefault(ctx.root, {})
    car = {ctx.root: read_json(B._r(ctx.root) / RB.REBUILD_DIR / "carriers.json"), ctx.sroot: read_json(
        carriers_json(ctx.data, _pg(ctx)))}
    cls = {s["tag"]: s["class"] for s in songs}
    tags = [s["tag"] for s in songs]
    fb = {**(ent[ctx.root].get("fallbacks") or {}), **(ent[ctx.sroot].get("fallbacks") or {})}
    folds = {**(ent[ctx.root].get("folds") or {}), **(ent[ctx.sroot].get("folds") or {})}
    lags = {**(ent[ctx.root].get("lag_samples") or {}), **(ent[ctx.sroot].get("lag_samples") or {})}
    flg = {**(ent[ctx.root].get("flagged") or {}), **(ent[ctx.sroot].get("flagged") or {})} if _pg(ctx).FLAGGED_OUT \
        else {}
    groups = {"screen": [t for t in tags if t in draw], "spares": [t for t in tags if t not in draw],
              "clean": [t for t in tags if cls[t] == "clean"], "crunch": [t for t in tags if cls[t] == "crunch"],
              "fold 0": [t for t in tags if folds.get(t) == 0], "fold 2": [t for t in tags if folds.get(t) == 2],
              "deciding": [t for t in tags if t not in fb and t not in flg], "fallbacks": [t for t in tags if t in fb]}
    if flg:                                                   # amendment 1's songs: beside, never deciding (page 3)
        groups[FLAGGED_GROUP] = [t for t in tags if t in flg]
    docs = {}
    for root in {ctx.root, ctx.sroot}:
        if root not in roots_used:
            docs[root] = {n: {} for n in (a, b)}
            continue
        try:
            docs[root] = {n: B.load_entry(n, root)[2] for n in (a, b)}
        except (SystemExit, OSError, KeyError, ValueError):
            docs[root] = {n: {} for n in (a, b)}

    def ln(t, h):
        x = ((scores[a].get(t) or {}).get("j0_by_half") or {}).get(h)
        y = ((scores[b].get(t) or {}).get("j0_by_half") or {}).get(h)
        return math.log(x / y) if isinstance(x, (int, float)) and isinstance(y, (int, float)) and x > 0 and y > 0 \
            else None

    per = {}
    for t in tags:
        root = roots.get(t, ctx.root)
        tp = B.truth_dir(t, root) / B.TRUTH_FILES["preset"]
        truth_amp = json.loads(tp.read_text()).get("amp") if tp.exists() else None
        rd, md = docs[root][a].get(t), docs[root][b].get(t)
        di = B.truth_dir(t, root) / B.TRUTH_FILES["di"]
        per[t] = {"status": "screen" if t in draw else "spare", "cls": cls[t], "ln_A": ln(t, "A"), "ln_B": ln(t, "B"),
                  "fold": folds.get(t), "flagged": t in flg, "fallback": (fb.get(t) or {}).get("reason"),
                  "lag_samples": lags.get(t), "moved": R.moved(rd["settings"], md["settings"]) if rd and md else None,
                  "amp_is_truth": (md.get("amp") == truth_amp) if (md and truth_amp) else None,
                  "true_di_offset_db": R.balance_offset_db(np.load(di)) if di.exists() else None,
                  "carrier_offset_db": (((car[root] or {}).get("songs") or {}).get(t) or {}).get("carrier_offset_db")}
    groups.update({"picked amp is the truth's": [t for t in tags if per[t]["amp_is_truth"] is True],
                   "picked amp is not the truth's": [t for t in tags if per[t]["amp_is_truth"] is False]})
    if _pg(ctx).SESSION_GROUPS:                               # beside, by the score: class x session (names stay private)
        for t in tags:
            ses = (draw.get(t) or {}).get("lender", {}).get("session") or "spare"
            groups.setdefault(f"session {ses} | {cls[t]}", []).append(t)
    groups.update(_pg(ctx).extra_groups(ctx, tags, draw))     # a page's own beside groups (brdr-4: amp, former session)
    out = {"groups": RB.hold_groups(scores[a], scores[b], groups), "group_tags": groups, "spares": None,
           "per_song": per, "real_line": RB.REAL_LINE}
    if _pg(ctx).TALLY:                                        # amendment 11: the move tally, zero renders, beside
        from learn import board_realamp as RA

        tl = {}
        for t in tags:
            rd, md = docs[roots.get(t, ctx.root)][a].get(t), docs[roots.get(t, ctx.root)][b].get(t)
            if rd and md and t not in fb:
                tl[t] = SPL.tally(rd["settings"], md["settings"], md.get("amp"))
                per[t]["tally"] = tl[t]
        out["move_tally"] = {"all": RA.tally_rows(tl), **{c: RA.tally_rows({t: v for t, v in tl.items() if cls[t] == c})
                                                           for c in sorted({cls[t] for t in tl})}}
    return out


def do_hold(ctx, user_yes=None):
    """The score's hold before page brdr-2 (zero renders): reads/brdr-2/hold.json, once; with user_yes, on a hold, the
    user's ask recorded."""
    hp = hold_path(ctx.root, _pg(ctx))
    rid = _pg(ctx).READ
    if user_yes:
        if not hp.exists():
            raise SystemExit(f"{hp}: no hold check yet: run `hold` first")
        doc = json.loads(hp.read_text())
        if not doc.get("hold"):
            raise SystemExit("the score does not hold the page: there is nothing to override")
        if doc.get("user_yes"):
            raise SystemExit(f"the user's ask is recorded already: {doc['user_yes']}")
        if B.read_json(rid, ctx.root).exists() or B.key_path(rid, ctx.root).exists():
            raise SystemExit(f"{rid} has a page or a read already: the ask comes before either")
        doc["user_yes"] = {"said": user_yes, "time": time.strftime("%Y-%m-%d %H:%M:%S")}
        hp.write_text(json.dumps(doc, indent=1, default=str) + "\n")
        B.append_read({"read": rid, "event": "hold-yes", "hold_sha256": B.file_sha(hp)}, ctx.root)
        return doc
    if hp.exists():
        raise SystemExit(f"{hp} exists: the hold is checked once")
    entries_sealed(ctx)
    songs, roots, board, draw = page_songs(ctx)
    tags = [s["tag"] for s in songs]
    scores = scores_of(ctx, roots, tags)
    h = S_hold(scores, tags, _pg(ctx).PAIR)
    if h["missing"]:
        raise SystemExit(f"no half-{h['half']} score for {h['missing']}: score both entries first")
    doc = {"schema": _pg(ctx).SCHEMAS["hold"], "read": rid, "first": _pg(ctx).ENTRY, "second": B.MODEL,
           "tags": sorted(tags),
           "fallbacks": sorted(json.loads(B.entry_json(_pg(ctx).ENTRY, ctx.sroot).read_text()).get("fallbacks") or {}),
           **h, "rule": _pg(ctx).HOLD_RULE, "user_yes": None,
           "beside": hold_beside(ctx, songs, roots, scores, draw, board),
           "scores_sha256": {f"{name}|{root.name}": B.file_sha(B.score_json(name, root))
                             for name in _pg(ctx).PAIR for root in sorted({ctx.sroot, *(
                                 (ctx.root,) if _pg(ctx).SPARES else ())})},
           "time": time.strftime("%Y-%m-%d %H:%M:%S")}
    hp.parent.mkdir(parents=True, exist_ok=True)
    hp.write_text(json.dumps(doc, indent=1, default=str) + "\n")
    B.append_read({"read": rid, "event": "hold", "hold": doc["hold"], "row": doc["row"], "songs": doc["songs"],
                   "hold_sha256": B.file_sha(hp)}, ctx.root)
    return doc


def S_hold(scores, tags, pair=RB.REBUILD_PAIR):
    from learn import board_search as S

    return S.hold_rule(scores[pair[0]], scores[pair[1]], tags)


def page_refusal(ctx, hold):
    """Why page brdr-2 may not be built, or None: day one BRD-heard, model-1 made brd-model the current best, brdr-1's
    outcome sealed as BRDR-unknown with the second page's decision, the entries sealed, the hold checked and not holding
    (or the user's ask recorded)."""
    from learn import board_page as P
    from learn import board_search as S

    why = B.model_page_refusal(P.day1_code(ctx.root))
    if why:
        return f"page {_pg(ctx).READ}: {why}"
    cell = B.coded_cell(*B.MODEL_PAIR, P.model1_code(ctx.root))
    if not cell or cell["best"] != B.MODEL:
        return f"{_pg(ctx).READ} reads against brd-model as the current best"
    why = _pg(ctx).prior_refusal(ctx.ledger())
    if why:
        return why
    if hold is None:
        return f"{_pg(ctx).READ}: the hold is not checked: run `hold` first (zero renders)"
    if S.held_state(hold, bool(hold.get("user_yes"))):
        table = B.READ_TABLES.get(_pg(ctx).READ) or B.READ_TABLES[_pg(ctx).PAIR]   # by read id, then by pair
        held = next(c["code"] for c in table if isinstance(c["match"], dict) and c["match"].get("held") is True)
        e = _pg(ctx).ENTRY
        return (f"{held} ({_pg(ctx).READ}): by the score {e} reads decided worse than brd-model on half "
                f"{hold.get('half')}: ln(J0 {e} / J0 brd-model) {P._iv(hold.get('row'))}. The page is not built "
                "unless the user asks to hear it (`hold --user-yes \"WORDS\"`)")
    return None


def leak_words2(draw):
    """(Pure.) What page brdr-2 may not show beyond the board's words: every screen song's tag, unit, DI file, player,
    label key and lender session, band and example."""
    words = set()
    for s in draw.values():
        words |= {str(s.get("tag") or ""), str(s.get("unit") or ""), str(s.get("cluster") or ""), str(s.get("who") or ""),
                  str((s.get("label") or {}).get("key") or ""), str((s.get("lender") or {}).get("session") or ""),
                  str((s.get("lender") or {}).get("band") or ""), str((s.get("lender") or {}).get("example") or "")}
    return {w for w in words if len(w) > 2}


def do_page(ctx):
    """Page brdr-2 (zero renders): the 23 songs once and 2 repeats over the two roots, the fallbacks on one letter."""
    from learn import board_build as BB
    from learn import board_page as P

    hp = hold_path(ctx.root, _pg(ctx))
    hold = json.loads(hp.read_text()) if hp.exists() else None
    entries_sealed(ctx)
    why = page_refusal(ctx, hold)
    if why:
        raise SystemExit(why)
    P.sealed_board(ctx.root)
    plan, _ = require_plan_seal(ctx)
    songs, roots, board, draw = page_songs(ctx)
    for t in draw:                                           # the screen songs' files are the plan's
        why = BB.song_files_refusal(t, ctx.sroot)
        sd = B.song_dir(t, ctx.sroot)
        if why or B.file_sha(sd / B.SONG_FILES["place"]) != plan["songs"][t]["files"]["place.json"] or \
                B.file_sha(sd / B.SONG_FILES["ref"]) != plan["songs"][t]["files"]["ref.npy"]:
            raise SystemExit(f"{t}: the song's files are not the plan's ({why})")
    if sorted(s["tag"] for s in songs) != hold.get("tags"):
        raise SystemExit("hold.json was checked on other songs than the page's: stop and audit")
    fb = sorted(json.loads(B.entry_json(_pg(ctx).ENTRY, ctx.sroot).read_text()).get("fallbacks") or {})
    if _pg(ctx).SPARES:
        fb += sorted(json.loads(B.entry_json(RB.REBUILD, ctx.root).read_text()).get("fallbacks") or {})
    extra = {"fallbacks": fb, "hold_sha256": B.file_sha(hp), "board_version": P.SEARCH_BOARD_VERSION,
             "roots": {t: "screen" for t in roots}, "page": _pg(ctx).READ}
    if _pg(ctx).FLAGGED_OUT:                      # brdr-3's amendment 1: the moved songs' tags in the key, read beside
        extra["flagged"] = sorted(json.loads(B.entry_json(_pg(ctx).ENTRY, ctx.sroot).read_text()).get("flagged") or {})
    if _pg(ctx).BALANCE_LETTERS:                  # brdr-3: the letters balanced within class x session (build_read_page_n)
        strata = {t: (draw.get(t) or {}).get("lender", {}).get("session") or "spare" for t in roots}
        pair = _pg(ctx).PAIR
        return P.build_read_page_n(_pg(ctx).READ, pair, pair, songs, board, ctx.root, roots=roots,
                                   shared={t: [list(pair)] for t in fb}, extra=extra, words=leak_words2(draw),
                                   strata=strata, **({"restart": True} if _pg(ctx).LETTERS_PER_STRATUM else {}))
    P.build_read_page(None, _pg(ctx).READ, _pg(ctx).ENTRY, B.MODEL, songs, board, ctx.root, one_letter=fb, extra=extra,
                      roots=roots, words=leak_words2(draw))
    return json.loads(B.key_path(_pg(ctx).READ, ctx.root).read_text())


def brdr1_deciding_cards(ctx):
    """brdr-1's deciding cards (its sealed key and stored answers, the flagged song out), for the pooled row."""
    from learn import board_page as P
    from learn import ear_eat as EE

    k1 = json.loads(B.key_path(RB.READ_REBUILD, ctx.root).read_text())
    a1 = EE.stored_answers(B.answers_path(RB.READ_REBUILD, ctx.root).read_text())["answers"]
    fl = set(k1.get("flagged") or [])
    return [c for c in P.read_cards(k1, a1, P.j0_of(k1, ctx.root)) if c["tag"] not in fl]


def do_read(ctx, answers_file, sim_draws=B.POWER_DRAWS):
    """brdr-2's read (zero renders), once: the deciding row (brdr-2 alone, 90%, BRDR_TABLE), the pooled row at 95%,
    the clustered rows and the groups beside. -> read.json's body."""
    from learn import board_page as P
    from learn import ear_eat as EE

    rid, broot = _pg(ctx).READ, ctx.root
    kp = B.key_path(rid, broot)
    if not kp.exists():
        raise SystemExit(f"{rid}: no key")
    if B.read_json(rid, broot).exists():
        raise SystemExit(f"{rid}: read.json exists: a page is read once")
    why = B.read_once_refusal(B.read_log(broot), rid)
    if why:
        raise SystemExit(why)
    B.require_seal(_pg(ctx).KEY_READ, kp)
    key = json.loads(kp.read_text())
    why = B.read_path_refusal(key, [broot, ctx.sroot])
    if why:
        raise SystemExit(f"{rid}: {why}: stop (amendment 1)")
    raw = pathlib.Path(answers_file).read_text()
    ex = EE.stored_answers(raw)
    if ex.get("build") != key["build"]:
        raise SystemExit(f"{answers_file}: build {ex.get('build')}, this page's is {key['build']}")
    answers = ex.get("answers") or {}
    j0s = {**P.j0_of(key, broot), **P.j0_of(key, ctx.sroot)}
    cards = P.read_cards(key, answers, j0s)
    n_first = P.first_hearings(key["items"])
    got, need = B.answered(cards), B.min_read(n_first)
    if got < need:
        B.append_read({"read": rid, "event": "void", "first": key["first"], "second": key["second"],
                       "key_sha256": B.file_sha(kp), "first_hearings": n_first, "answered": got,
                       "cant_judge": B.cant_judge(cards), "unanswered": B.unanswered(cards)}, broot)
        raise SystemExit(f"BRDR-void ({rid}): {got} of {n_first} first hearings answered, under {need}: finish the "
                         "page")
    hp = hold_path(broot, _pg(ctx))
    hold = json.loads(hp.read_text()) if hp.exists() else None
    if hold is None or B.file_sha(hp) != key.get("hold_sha256"):
        raise SystemExit(f"{rid}: hold.json is not the one the page was built on: stop and audit")
    board = ctx.load_board()
    draw = screen_draw(ctx)
    bd = {s["tag"]: s for s in board["songs"]}
    bdraw = {s["tag"]: s for s in json.loads(B.draw_json(broot).read_text()).get("songs") or []} \
        if B.draw_json(broot).exists() else {}
    session = {t: (s.get("lender") or {}).get("session") for t, s in draw.items()}
    session.update({t: (s.get("seen_by") or {}).get("lender_session") for t, s in bd.items()})
    truth = {t: (s.get("label") or {}).get("cluster") or (s.get("label") or {}).get("unit") for t, s in draw.items()}
    truth.update({t: (s.get("label") or {}).get("cluster") or (s.get("label") or {}).get("unit")
                  for t, s in bdraw.items()})
    groups = {k: [t for t in v if t in {it["tag"] for it in key["items"]}]
              for k, v in (hold.get("beside") or {}).get("group_tags", {}).items()
              if k not in ("deciding", "fallbacks")}             # the fallbacks play on one letter: no ear row
    B.answers_path(rid, broot).write_text(raw)
    out = _pg(ctx).outcome(cards, n_first, held=False, hold=hold, cards1=_pg(ctx).pooled_cards(ctx),
                           clusters={"lender session": session, "truth source": truth}, groups=groups,
                           offsets={t: {"true_di_db": r.get("true_di_offset_db"), "carrier_db": r.get(
                               "carrier_offset_db")} for t, r in ((hold.get("beside") or {}).get("per_song") or
                                                                    {}).items()}, sim_draws=sim_draws,
                           **_pg(ctx).outcome_kw(ctx, key))
    out.setdefault("beside", {}).update({"deciding_songs": out["rows"]["all"]["cards"] if out["rows"].get("all") else 0,
                                         "flagged_tags": sorted(key.get("flagged") or [])})
    out.update({"read": rid, "build": key["build"], "first": key["first"], "second": key["second"],
                "fallbacks": key.get("fallbacks") or [], "hold_sha256": key.get("hold_sha256"),
                "real_line": RB.REAL_LINE, "key_sha256": B.file_sha(kp),
                "answers_sha256": B.file_sha(B.answers_path(rid, broot)), "device": answers.get("device"),
                "loader": answers.get("_loader"), "repeats": P.repeats_agree(key, answers),
                "scored_songs": sorted(j0s), "time": time.strftime("%Y-%m-%d %H:%M:%S")})
    B.read_json(rid, broot).write_text(json.dumps(out, indent=1, default=str) + "\n")
    B.append_read({"read": rid, "event": "read", "first": key["first"], "second": key["second"],
                   "key_sha256": out["key_sha256"], "cards": len(key["items"]), "first_hearings": n_first,
                   "answered": got, "code": out["code"], "rows": out["rows"]["all"]}, broot)
    return out


def outcome_lines(r):
    """(Pure.) brdr-2's lines beside the board's outcome text: the pooled row at 95%, the clustered rows, the power."""
    out = []
    bs = r.get("beside") or {}
    p = bs.get("pooled_brdr1_brdr2") or bs.get("pooled_clean")
    if p:
        out.append(f"{p.get('label', 'pooled brdr-1 + brdr-2')}, beside, never deciding (95%): share {p['share']:.3f} [{p['lo95']}, "
                   f"{p['hi95']}] on {p['cards']} songs; above/ties/below {p['above']}/{p['ties']}/{p['below']}; "
                   f"{p['reading']}")
    for name, row in (bs.get("clustered") or {}).items():
        if row:
            out.append(f"clustered by {name} (beside, 90%): share {row.get('share')} [{row.get('lo90')}, "
                       f"{row.get('hi90')}]; {row.get('reading')}")
    if bs.get("flagged"):
        f = bs["flagged"]
        out.append(f"flagged (amendment 1), beside, never deciding: {len(bs.get('flagged_tags') or [])} songs, "
                   f"share {f.get('share')} [{f.get('lo90')}, {f.get('hi90')}]; the page with them: share "
                   f"{(bs.get('with_flagged') or {}).get('share')}")
    for name, row in (bs.get("groups_95") or {}).items():
        if row:
            out.append(f"{name} (beside, 95%): share {row['share']:.3f} [{row['lo95']}, {row['hi95']}] on {row['cards']} "
                       f"songs; {row['reading']}")
    if "true_presets_shared_with_screen" in bs:
        out.append(f"confound 3, true presets also a screen song's: {bs['true_presets_shared_with_screen']} songs")
    out.append(f"power (declared): {r.get('power_statement')}")
    return out


def do_outcome(ctx):
    from learn import board_page as P

    rj = B.read_json(_pg(ctx).READ, ctx.root)
    if not rj.exists():
        raise SystemExit(f"{_pg(ctx).READ} is not read yet")
    r = json.loads(rj.read_text())
    cell = B.coded_cell(r["first"], r["second"], r["code"], rid=_pg(ctx).READ)    # brdr-4: by its read id
    extra = getattr(_pg(ctx), "outcome_lines", None)                              # a page's own beside lines (brdd-1)
    return P.outcome_text(r, cell, B.file_sha(rj), _pg(ctx).KEY_READ_OUT) + "\n" + "\n".join(
        outcome_lines(r) + (extra(r) if extra else []))


# --- the command line -----------------------------------------------------------------------------------------------------------

class Page2:
    """Page 2's adapter (brdr-2): its keys, root, pinned preview, stops, sources and outcome, read by every step through
    `_pg(ctx)`. A later page (brdr-3, `learn/board_rebuild3_run.py`) passes its own adapter with the same names."""
    READ, KEY, KEY_PLAN, KEY_STOP, KEY_ENTRY = R2.READ2, R2.KEY2, R2.KEY2_PLAN, R2.KEY2_STOP, R2.KEY2_ENTRY
    KEY_READ, KEY_READ_OUT, KEY_DRAW = R2.KEY2_READ, R2.KEY2_READ_OUT, R2.KEY_SCREEN_DRAW
    SCHEMAS, SPARES, HOLD_RULE, STOP_REASONS = R2.SCHEMAS2, R2.SPARES, R2.HOLD_RULE2, R2.STOP_REASONS2
    BALANCE_LETTERS, SESSION_GROUPS, FLAGGED_OUT = False, False, False
    ABOUT_REBUILD, ABOUT_MODEL = ABOUT_REBUILD, ABOUT_MODEL
    screen_root, work_root = staticmethod(R2.screen_root), staticmethod(R2.work_root)
    # The searched entry, its pair, entry.json's rebuilds_di and its field in the entries' seal (B1; brd-rebuild's by
    # default). brd-split's page (`learn/board_split_run.py`) supplies its own, with its space (`search_kw`).
    ENTRY, PAIR, RECIPE, ENTRY_FIELD = RB.REBUILD, RB.REBUILD_PAIR, RB.RECIPE, "rebuild"
    TALLY = False                                  # amendment 11's move tally beside (the pages after 2026-12-05)
    LETTERS_PER_STRATUM = False                    # brdr-4: the letters balanced within each session on its own
    NO_REBUILD_FALLBACK = False                    # brdd-1: a near-silent stem's non-finite rebuild is a fallback
    PLACEMENT = CP.ENVELOPE                        # the reading of a carrier's place, as sealed (`placement_of`)

    def search_kw(self, ctx):
        """`board_search_run.stage`'s extra arguments: none (C1a's space, the pinned step 1, step 2 and the final)."""
        return {}

    def answer_problems(self, ctx, rec, amp):
        """Why a searched answer may not stand (a held key moved): none for brd-rebuild (nothing is held)."""
        return []

    def extra_groups(self, ctx, tags, draw):
        """The page's own beside groups by the score and by ear ({name: tags}): none on pages 2 and 3."""
        return {}

    def preview(self, ctx):
        return R2.PREVIEW2

    def fallbacks(self, ctx):
        return R2.FALLBACKS2

    def fold_counts(self, ctx):
        return R2.FOLD_COUNTS2

    def preview_problems(self, t, rec, preview):
        return R2.preview2_problems(t, rec, preview)

    def carrier_stop(self, checks, preview):
        return R2.carrier_stop2(checks, preview)

    def entry_stop(self, fallbacks, pinned):
        return R2.entry_stop2(fallbacks, pinned)

    def stop_record(self, reason, numbers, step):
        return R2.stop_record2(reason, numbers, step)

    def declaration(self):
        return R2.declaration2()

    def prior_refusal(self, led):
        o = (led or {}).get(RB.KEY_READ_OUT) or {}
        if o.get("code") != "BRDR-unknown" or "brdr-2" not in str(o.get("decision")):
            return f"page 2 follows brdr-1's sealed BRDR-unknown and its decision; {RB.KEY_READ_OUT} holds {o.get('code')!r}"
        return None

    def model_commit(self, ctx):
        return R2.SCREEN_MODEL_COMMIT

    def start_presets(self, ctx, tags):
        return transfer_start_presets(ctx, tags)

    def leak_rows(self, ctx):
        return {r["tag"]: r for r in R.d0_checked(ctx, "leak.json") if r.get("which") == "screen"}

    def d0_record(self, ctx):
        return {s["tag"]: s for s in R.d0_checked(ctx, "record.json")["songs"] if s.get("which") == "screen"}

    def d0_file(self, ctx, record, t, fold):
        return d0_screen_file(ctx, record, t, fold)

    def fold_sources(self, ctx):
        return {"leak_sha256": RB.D0_HASHES["leak.json"], "d0_record_sha256": RB.D0_HASHES["record.json"]}

    def check_sources(self, ctx):
        for name in RB.D0_HASHES:
            R.d0_checked(ctx, name)

    def plan_inputs(self, ctx):
        return {"d0": RB.D0_HASHES, "transfer": B.file_sha(pathlib.Path(ctx.sroot) / "transfer" / "records.json")}

    def pooled_cards(self, ctx):
        return brdr1_deciding_cards(ctx)

    def outcome(self, cards, n_first, **kw):
        return R2.brdr2_outcome(cards, n_first, **kw)

    def outcome_kw(self, ctx, key):
        """The page's own arguments to `outcome` beyond the shared ones (page 2: none; its key holds no flagged song)."""
        if key.get("flagged"):
            raise SystemExit(f"{self.READ}'s key holds flagged songs: page 2 reads none")
        return {}


PAGE2 = Page2()
STEPS = ("folds", "rebuild-di", "carriers", "plan", "search", "answers", "render", "score", "hold", "page", "read",
         "outcome")


def add_step_args(sub, names=STEPS):
    """The shared steps' subcommands and their flags."""
    from learn import board_build as BB

    for name in names:
        p = sub.add_parser(name)
        p.add_argument("--data-dir", default=str(B.DATA))
        if name in ("search", "render"):
            p.add_argument("--shard", type=BB.shard, default=(0, 1))
        if name == "search":
            p.add_argument("--first", type=int, default=0)
            p.add_argument("--rerun", action="store_true")
        if name == "hold":
            p.add_argument("--user-yes", default=None)
        if name == "read":
            p.add_argument("--answers", required=True)


def run_step(a, pg):
    """One shared step on the page `pg` (`_pg(ctx)`)."""
    from learn import board_page as P

    ctx = Ctx(data=a.data_dir, log=lambda m: print(m, flush=True), pg=pg)
    tag = pg.READ.upper()
    if a.cmd == "folds":
        doc, sha = do_folds(ctx)
        print(f"{tag} FOLDS DONE: {doc['counts']}; folds.json sha256 {sha}")
    elif a.cmd == "rebuild-di":
        doc, sha = do_rebuild_di(ctx)
        print(f"{tag} REBUILD-DI DONE: {len(doc['songs'])} songs, torch {(doc['versions'] or {}).get('torch')}, "
              f"largest difference from the preview's files {doc['max_abs_diff_d0']:.3g}; rebuild.json sha256 {sha}")
    elif a.cmd == "carriers":
        doc, sha = do_carriers(ctx)
        print(f"{tag} CARRIERS DONE: the pinned preview matched; fallbacks {doc['fallbacks']}; carriers.json sha256 {sha}")
    elif a.cmd == "plan":
        plan, sha = do_plan(ctx)
        print(f"{tag} PLAN DONE: {len(plan['songs'])} songs ({len(plan['fallbacks'])} fallbacks), first {plan['first']}; "
              f"for {pg.KEY_PLAN}: sha256 {sha}, commit {plan['commit']}")
    elif a.cmd == "search":
        n, refused = do_search(ctx, a.shard, a.first, a.rerun)
        print(f"{tag} SEARCH DONE {a.shard[0]}/{a.shard[1]}: {n} renders; refused {refused}", flush=True)
    elif a.cmd == "answers":
        rep = do_answers(ctx)
        print(f"{tag} ANSWERS: {rep['searched']} searched, fallbacks {rep['fallbacks']}, {rep['renders']} renders; for "
              f"{pg.KEY_ENTRY}: {json.dumps({pg.ENTRY_FIELD: rep[pg.ENTRY_FIELD], 'model': rep['model'], 'plan_sha256': rep['plan_sha256']})}")
        if rep.get("tally"):
            print(f"{tag} MOVE TALLY (amendment 11, beside): {json.dumps(rep['tally'])}")
    elif a.cmd == "render":
        do_render(ctx, a.shard)
    elif a.cmd == "score":
        print(f"{tag} SCORE DONE: {do_score(ctx)}")
    elif a.cmd == "hold":
        doc = do_hold(ctx, a.user_yes)
        print(f"{tag} HOLD: ln(J0 {pg.ENTRY} / J0 brd-model), half B, by the score: {P._iv(doc['row'])}; holds: "
              f"{doc['hold']}")
        for line in P.beside_hold_lines(doc.get("beside")):
            print(line)
        print(f"hold.json sha256 {B.file_sha(hold_path(ctx.root, _pg(ctx)))}")
    elif a.cmd == "page":
        key = do_page(ctx)
        print(f"{tag} PAGE DONE: build {key['build']}, {len(key['items'])} cards; for {pg.KEY_READ}: key.json sha256 "
              f"{B.file_sha(B.key_path(pg.READ, ctx.root))}")
    elif a.cmd == "read":
        out = do_read(ctx, a.answers)
        print(f"{tag} READ DONE: {out['code']}; read.json sha256 {B.file_sha(B.read_json(pg.READ, ctx.root))}")
    elif a.cmd == "outcome":
        print(do_outcome(ctx))


def main(argv=None):
    ap = argparse.ArgumentParser(prog="learn.board_rebuild2_run", description=__doc__.split("\n\n")[0])
    add_step_args(ap.add_subparsers(dest="cmd", required=True))
    run_step(ap.parse_args(argv), PAGE2)


if __name__ == "__main__":
    main()
